"""
OpenAlex verisini Academic nesnelerine dönüştüren toplayıcı.

İki kullanım şekli vardır:
    1. collect(university): Kurumdaki CS yazarlarını doğrudan OpenAlex'ten çeker.
    2. enrich(academic, university): Web'den gelen bir hocayı OpenAlex'te bulur
       ve çalışma alanlarını (topics / keywords) ekler.
"""

import difflib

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


class OpenAlexCollector(BaseCollector):
    """OpenAlex tabanlı akademisyen toplayıcı."""

    source_name = "openalex"

    def __init__(
        self,
        client: OpenAlexClient,
        max_topics: int = sabitler.OPENALEX_MAX_TOPICS_PER_AUTHOR,
        max_authors: int = 80,  # Üniversite başına çekilecek üst aday sınırı (ihtiyaca göre değiştirilebilir)
    ) -> None:
        self.client = client
        self.max_topics = max_topics
        self.max_authors = max_authors

    def collect(self, university: University) -> list[Academic]:
        """Üniversitenin OpenAlex kurum kimliğiyle CS yazarlarını toplar."""
        if not university.openalex_id:
            logger.warning("%s için openalex_id tanımlı değil, atlanıyor.", university.name)
            return []

        academics: list[Academic] = []
        for author in self.client.get_authors_by_institution(university.openalex_id, max_results=self.max_authors):
            if not _is_cs_author(author): continue  # Birincil alanı CS olmayan diğer bölüm hocalarını ele
            academic = self.author_to_academic(author, university)
            if academic.areas: academics.append(academic)

        logger.info("%s: OpenAlex üzerinden %d CS akademisyeni toplandı.", university.name, len(academics))
        return academics

    def enrich(self, academic: Academic, university: University) -> Academic:
        """Web'den gelen akademisyeni OpenAlex'te arar, eşleşirse alanlarını ekler."""
        candidates = self.client.search_author(academic.name, university.openalex_id)
        matched = self.best_match(academic, candidates)
        if not matched: return academic

        for area in self.extract_areas(matched): academic.add_area(area)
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

    def extract_areas(self, author: dict) -> set[str]:
        """Yazar JSON'undan çalışma alanlarını çıkarır.

        Kaynaklar (öncelik sırasıyla):
            - author["topics"][*]["display_name"]  (+ subfield / field bilgisi)
            - author["x_concepts"]                 (eski, yedek olarak)
        """
        areas: set[str] = set()
        # Yalnızca CS (fields/17) konularının başlığını (display_name) ve alt alanını (subfield) çıkarır
        for topic in (author.get("topics") or [])[: self.max_topics]:
            if not _is_cs_topic(topic): continue
            if topic.get("display_name"): areas.add(topic["display_name"].strip())
            subfield = (topic.get("subfield") or {}).get("display_name", "").strip()
            if subfield: areas.add(subfield)

        # topics boşsa yedek olarak eski x_concepts alanına bakar
        if not areas:
            for concept in (author.get("x_concepts") or [])[: self.max_topics]:
                if concept.get("display_name"): areas.add(concept["display_name"].strip())
        return areas

    def best_match(self, academic: Academic, candidates: list[dict]) -> dict | None:
        """Aday OpenAlex yazarları arasından ad + kurum benzerliğine göre en iyisini seçer.

        Yanlış eşleşmeleri önlemek için eşik değerinin altındaki adaylar reddedilir.
        """
        # to_search_key ile Türkçe karakterleri sadeleştirir; ana ad ve alternatif yazımları karşılaştırır
        target_key = to_search_key(academic.name)
        if not target_key or not candidates: return None
        target_tokens = set(target_key.split())

        best_candidate: dict | None = None
        best_score = 0.0

        for cand in candidates:
            names = [cand.get("display_name", "")] + list(cand.get("display_name_alternatives") or [])
            score = 0.0
            for raw_name in names:
                cand_key = to_search_key(raw_name)
                if not cand_key: continue
                seq_ratio = difflib.SequenceMatcher(None, target_key, cand_key).ratio()
                cand_tokens = set(cand_key.split())
                token_overlap = len(target_tokens & cand_tokens) / max(len(target_tokens), 1)
                score = max(score, 0.6 * seq_ratio + 0.4 * token_overlap)

            if score > best_score:
                best_score, best_candidate = score, cand

        return best_candidate if best_score >= 0.65 else None  # 0.65 altındaki zayıf eşleşmeleri reddet
