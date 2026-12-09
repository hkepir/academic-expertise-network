"""
OpenAlex verisini Academic nesnelerine dönüştüren toplayıcı.

İki kullanım şekli vardır:
    1. collect(university): Kurumdaki CS yazarlarını doğrudan OpenAlex'ten çeker.
    2. enrich(academic, university): Web'den gelen bir hocayı OpenAlex'te bulur
       ve çalışma alanlarını (topics / keywords) ekler.
"""

import difflib
import re

from src import sabitler
from src.collectors.openalex_client import OpenAlexClient
from src.collectors.veriler_ortak_arayuz import BaseCollector
from src.models import Academic, University
from src.utils.loglama_ayari import get_logger
from src.utils.metin_isleme import to_search_key

logger = get_logger(__name__)
_CS_FIELD_SUFFIX = f"fields/{sabitler.OPENALEX_CS_FIELD_ID}"  # "fields/17" (Computer Science)


def _is_cs_topic(topic: dict) -> bool:
    """Konunun üst alanı Computer Science (fields/17) mi kontrol eder."""
    field_id = str((topic.get("field") or {}).get("id", ""))
    return field_id.endswith(_CS_FIELD_SUFFIX)


def _is_cs_author(author: dict) -> bool:
    """Yan daldan tek yayını olan diğer bölüm hocalarını elemek için:
    1. ana konunun veya ilk 3 konudan en az 2'sinin CS (fields/17) olmasını şart koşar."""
    topics = author.get("topics") or []
    if not topics: return False
    if _is_cs_topic(topics[0]): return True
    return sum(1 for t in topics[:3] if _is_cs_topic(t)) >= 2


# Web kadrolarında ismin başında kalabilen Almanca/akademik derece kısaltmaları ve yabancı kelime kalıbı
_DEGREE_PREFIX_RE = re.compile(
    r"^(?:(?:dr\.?-?ing\.?|ing\.?|m\.?sc\.?|b\.?sc\.?|ph\.?d\.?)\s+)+",
    re.IGNORECASE,
)
_FOREIGN_NAME_RE = re.compile(r"(?:[wxq]|ch|sch|th|ei)", re.IGNORECASE)
_TA_TITLE_RE = re.compile(
    r"ar[sş]\.?\s*g[oö]r|ara[sş]t[iı]rma\s+g[oö]revlisi|research\s+assistant|teaching\s+assistant|res\.?\s*asst",
    re.IGNORECASE,
)


def _name_variants(name: str) -> list[str]:
    """OpenAlex aramasında sırayla denenecek ad biçimleri (önce tam ad, sonra sadeleştirilmiş varyantlar).

    Kapsanan durumlar:
      - Evlilik soyadı / çift ad: "Ayşe Tosun Kühn" -> "Ayşe Tosun", "Ayşe Kühn"
      - Tek harfli ön ad kısaltması: "F. Serhan Daniş" -> "Serhan Daniş"
      - Almanca unvan/derece kalıntısı: "Ing. Christian Braune" -> "Christian Braune"
      - Yabancı soyadında Türkçe 'ı' dönüşümü: "Peter Steınınger" -> "Peter Steininger"
    """
    # 1. Derece ön ekini ("Ing.", "MSc") ve yabancı kelimelerdeki hatalı 'ı' harfini temizle
    stripped = _DEGREE_PREFIX_RE.sub("", name).strip() or name
    fixed = " ".join(
        w.replace("ı", "i") if _FOREIGN_NAME_RE.search(w.replace("ı", "i")) else w
        for w in stripped.split()
    )
    # 2. Tek harfli kısaltmaları ("F.", "Z.") çıkararak yalın ad oluştur
    no_initials = " ".join(t for t in fixed.split() if len(t.rstrip(".")) > 1) or fixed

    variants: list[str] = [name, fixed, no_initials]
    for base in (fixed, no_initials):
        tokens = base.split()
        if len(tokens) >= 3:
            variants.append(" ".join(tokens[:-1]))        # son parçayı at  -> "Ayşe Tosun"
            variants.append(f"{tokens[0]} {tokens[-1]}")  # ortayı at       -> "Begüm Bilge"
    return list(dict.fromkeys(v.strip() for v in variants if v.strip()))


def _name_score(target_key: str, cand: dict) -> float:
    """Hedef ad ile adayın tüm ad yazımları arasındaki en yüksek benzerlik (0-1).

    best_match içindeki hesaplamanın aynısı; iki yerde kullanılabilsin diye ayrıldı.
    Puan = %60 harf dizisi benzerliği + %40 ortak kelime oranı.
    """
    target_tokens = set(target_key.split())
    names = [cand.get("display_name", "")] + list(cand.get("display_name_alternatives") or [])
    score = 0.0
    for raw_name in names:
        cand_key = to_search_key(raw_name)
        if not cand_key: continue
        seq_ratio = difflib.SequenceMatcher(None, target_key, cand_key).ratio()
        token_overlap = len(target_tokens & set(cand_key.split())) / max(len(target_tokens), 1)
        score = max(score, 0.6 * seq_ratio + 0.4 * token_overlap)
    return score


class OpenAlexCollector(BaseCollector):
    """OpenAlex tabanlı akademisyen toplayıcı."""

    source_name = "openalex"

    def __init__(
        self,
        client: OpenAlexClient,
        max_topics: int = sabitler.OPENALEX_MAX_TOPICS_PER_AUTHOR,
        max_authors: int = 80,
    ) -> None:
        self.client = client
        self.max_topics = max_topics
        self.max_authors = max_authors
        self._inst_pool_cache: dict[str, list[dict]] = {}

    def collect(self, university: University) -> list[Academic]:
        """Üniversitenin OpenAlex kurum kimliğiyle CS yazarlarını toplar."""
        if not university.openalex_id:
            logger.warning("%s için openalex_id tanımlı değil, atlanıyor.", university.name)
            return []

        academics: list[Academic] = []
        for min_works in (10, 0):  # Yeni kurulan üniversitelerde >10 yayınlı yazar çıkmazsa 0 ile tekrar dene
            for author in self.client.get_authors_by_institution(
                university.openalex_id, max_results=self.max_authors, min_works=min_works
            ):
                if not _is_cs_author(author): continue  # Birincil alanı CS olmayan diğer bölüm hocalarını ele
                academic = self.author_to_academic(author, university)
                if academic.areas: academics.append(academic)
            if academics: break

        logger.info("%s: OpenAlex üzerinden %d CS akademisyeni toplandı.", university.name, len(academics))
        return academics

    def _get_institution_pool(self, institution_id: str) -> list[dict]:
        """Üniversitenin CS yazar havuzunu (en fazla 400 yazar, 1-2 API isteği) önbelleğe alıp döndürür."""
        clean_id = institution_id.rsplit("/", 1)[-1]
        if clean_id not in self._inst_pool_cache:
            self._inst_pool_cache[clean_id] = list(
                self.client.get_authors_by_institution(
                    clean_id,
                    field_id=sabitler.OPENALEX_CS_FIELD_ID,
                    max_results=400,
                    min_works=0,
                    use_affiliations=True,
                )
            )
            logger.info("Kurum yazar havuzu (%s): %d CS yazarı belleğe alındı.", clean_id, len(self._inst_pool_cache[clean_id]))
        return self._inst_pool_cache[clean_id]

    def _match_in_pool(self, academic: Academic, pool: list[dict]) -> dict | None:
        """Bellekteki kurum havuzunda (0 API isteği) ön ad + soyad uyumuyla güvenli eşleştirme yapar."""
        if not pool: return None
        full_key = to_search_key(academic.name)
        best_cand: dict | None = None
        best_score = 0.0

        for variant in _name_variants(academic.name):
            v_tokens = to_search_key(variant).split()
            if len(v_tokens) < 2: continue
            first_tok, last_tok = v_tokens[0], v_tokens[-1]
            v_key = " ".join(v_tokens)

            for cand in pool:
                cand_names = [cand.get("display_name", "")] + list(cand.get("display_name_alternatives") or [])
                token_ok = False
                for raw_n in cand_names:
                    c_tokens = [t for t in to_search_key(raw_n).split() if len(t.rstrip(".")) > 1]
                    if len(c_tokens) >= 2:
                        first_sim = max(difflib.SequenceMatcher(None, first_tok, ct).ratio() for ct in c_tokens[:-1])
                        last_sim = difflib.SequenceMatcher(None, last_tok, c_tokens[-1]).ratio()
                        if first_sim >= 0.85 and last_sim >= 0.85:
                            token_ok = True
                            break
                if not token_ok: continue

                score = max(_name_score(full_key, cand), _name_score(v_key, cand))
                if score > best_score:
                    best_score, best_cand = score, cand

        return best_cand if best_score >= 0.75 else None

    def enrich(self, academic: Academic, university: University) -> Academic:
        """Web'den gelen akademisyeni önce bellekteki kurum havuzunda, bulunamazsa API'de arar."""
        matched = None
        variants = _name_variants(academic.name)

        # 1. Aşama (0 ek API isteği): Bellekteki 400 kişilik kurum CS havuzundan eşleştir
        if university.openalex_id:
            matched = self._match_in_pool(academic, self._get_institution_pool(university.openalex_id))

        # Havuzda çıkmayan Arş. Gör. kayıtları için boşuna tekil search= kotası harcama
        if not matched and (_TA_TITLE_RE.search(academic.title or "") or _TA_TITLE_RE.search(academic.name)):
            return academic

        # 2. Aşama: Havuzda çıkmayan disiplinlerarası öğretim üyeleri için kurum içi tekil arama
        if not matched and university.openalex_id:
            for query in variants[:2]:
                matched = self.best_match(academic, self.client.search_author(query, university.openalex_id, use_affiliations=True))
                if matched: break

        # 3. Aşama: Üniversiteye yeni katılmış öğretim üyeleri için kurumsuz sıkı CS araması
        if not matched:
            matched = self._match_without_institution(academic)
        if not matched: return academic

        # Web'de tamamı BÜYÜK ve Türkçe harfsiz yazılmış yabancı adlarda ("YASSINE DRIAS") OpenAlex yazımını kullan;
        # yoksa temizleme adımı Türkçe kurala göre "Yassıne Drıas" yapar. Türkçe harfli adlar web'deki haliyle kalır.
        display_name = str(matched.get("display_name") or "").strip()
        if academic.name.isupper() and academic.name.isascii() and to_search_key(display_name) == to_search_key(academic.name):
            academic.name = display_name

        for area in self.extract_areas(matched, allow_non_cs_fallback=True):
            academic.add_area(area)
        oa_id = str(matched.get("id", "")).rsplit("/", 1)[-1]
        if oa_id: academic.openalex_id = oa_id
        if self.source_name not in academic.sources: academic.sources.append(self.source_name)
        return academic

    def author_to_academic(self, author: dict, university: University) -> Academic:
        """OpenAlex author JSON -> Academic (yalnızca kamuya açık alanlar)."""
        oa_id = str(author.get("id", "")).rsplit("/", 1)[-1]
        return Academic(
            id=oa_id,
            name=str(author.get("display_name", "")).strip(),
            university=university.name,
            department="",  # OpenAlex bölüm bilgisi vermez; bölüm yalnızca web kadro sayfasından doldurulur
            areas=self.extract_areas(author),
            openalex_id=oa_id or None,
            sources=[self.source_name],
        )

    def extract_areas(self, author: dict, allow_non_cs_fallback: bool = False) -> set[str]:
        """Yazar JSON'undan çalışma alanlarını çıkarır.

        Kaynaklar (öncelik sırasıyla):
            - author["topics"][*]["display_name"]  (+ subfield / field bilgisi)
            - (enrich yedeği) resmi bölüm kadrosundaki disiplinlerarası hocalar için CS dışı konular
            - author["x_concepts"]                 (eski, yedek olarak)
        """
        areas: set[str] = set()
        topics = (author.get("topics") or [])[: self.max_topics]

        # Öncelikle CS (fields/17) konularının başlığını (display_name) ve alt alanını (subfield) çıkarır
        for topic in topics:
            if not _is_cs_topic(topic): continue
            if topic.get("display_name"): areas.add(topic["display_name"].strip())
            subfield = (topic.get("subfield") or {}).get("display_name", "").strip()
            if subfield: areas.add(subfield)

        # Resmi bölüm web sayfasından gelen bir hocanın konuları Engineering/Mathematics/Bioinformatics
        # altında sınıflanmışsa alanları tamamen boş kalmasın diye ilk konularını yedek olarak al
        if not areas and allow_non_cs_fallback:
            for topic in topics[:5]:
                if topic.get("display_name"): areas.add(topic["display_name"].strip())
                subfield = (topic.get("subfield") or {}).get("display_name", "").strip()
                if subfield: areas.add(subfield)

        # topics boşsa yedek olarak eski x_concepts alanına bakar (level 0 genel disiplin adlarını alma)
        if not areas:
            for concept in (author.get("x_concepts") or [])[: self.max_topics]:
                if concept.get("level", 0) >= 1 and concept.get("display_name"):
                    areas.add(concept["display_name"].strip())
        return areas

    def _match_without_institution(self, academic: Academic) -> dict | None:
        """Kurum filtresi olmadan ilk 2 ad varyantıyla arar; yalnızca tek ve kesin CS adayını kabul eder."""
        full_key = to_search_key(academic.name)
        for query in _name_variants(academic.name)[:2]:
            query_key = to_search_key(query)
            if len(query_key.split()) < 2: continue
            seen_ids: set[str] = set()
            strong: list[dict] = []
            for cand in self.client.search_author(query):
                cid = str(cand.get("id", ""))
                if not cid or cid in seen_ids: continue
                seen_ids.add(cid)
                if _is_cs_author(cand) and max(_name_score(full_key, cand), _name_score(query_key, cand)) >= 0.9:
                    strong.append(cand)
            if len(strong) == 1:
                institutions = ", ".join(i.get("display_name", "") for i in strong[0].get("last_known_institutions") or [])
                logger.info("%s kurum filtresi olmadan eşleşti (OpenAlex kurum: %s)", academic.name, institutions)
                return strong[0]
        return None

    def best_match(self, academic: Academic, candidates: list[dict], threshold: float = 0.65) -> dict | None:
        """Adaylar arasından adı en çok benzeyeni seçer; eşiğin altındakini reddeder.

        Ad karşılaştırması to_search_key ile Türkçe karakterler sadeleştirilerek yapılır
        (_name_score). 0.65 altındaki zayıf eşleşmeler yanlış kişi riski nedeniyle reddedilir.
        """
        target_key = to_search_key(academic.name)
        if not target_key or not candidates: return None
        best_score, best_candidate = max(((_name_score(target_key, c), c) for c in candidates), key=lambda x: x[0])
        return best_candidate if best_score >= threshold else None
