"""
Veri temizleme ve normalizasyon.  (Değerlendirme: "normalizasyon kalitesi")

Örnekler:
    "machine learning", "Machine-Learning", "ML"  -> "Machine Learning"
    "Prof. Dr. AYŞE YILMAZ"                       -> name="Ayşe Yılmaz", title="Prof. Dr."
    Aynı hocanın web + OpenAlex kayıtları         -> tek kayıtta birleştirilir
"""

import json
import re
from pathlib import Path

from src import sabitler
from src.models import Academic
from src.utils.metin_isleme import normalize_whitespace, split_title_and_name, to_search_key

# Türkçe ses uyumunda bulunmayan yabancı harf/hece kalıpları (Steininger, Meinel, Wilde, Smith vb.)
# Bu kelimelerde büyük 'I' harfi noktasız 'ı' yerine 'i' olarak küçültülmelidir.
_FOREIGN_WORD_RE = re.compile(r"(?:[wxq]|ch|sch|th|ei)", re.IGNORECASE)

# split_title_and_name sonrası ismin başında kalabilen Almanca/akademik derece ön ekleri (ör. "Dr.-Ing." -> "Ing.")
_EXTRA_PREFIX_RE = re.compile(
    r"^(?:(?:dr\.?-?ing\.?|ing\.?|m\.?sc\.?|b\.?sc\.?|ph\.?d\.?)\s+)+",
    re.IGNORECASE,
)

# İngilizce/eksik yazılmış unvanları tek Türkçe biçime indirger (tablolarda "Professor", "Prof." ve
# "Prof. Dr." karışık görünmesin). Anahtarlar split_title_and_name'in ürettiği standart yazımlardır.
_TURKISH_TITLES = {
    "Professor": "Prof. Dr.", "Prof.": "Prof. Dr.",
    "Associate Professor": "Doç. Dr.", "Assoc. Prof.": "Doç. Dr.", "Assoc. Prof. Dr.": "Doç. Dr.", "Doç.": "Doç. Dr.",
    "Assistant Professor": "Dr. Öğr. Üyesi", "Asst. Prof.": "Dr. Öğr. Üyesi", "Asst. Prof. Dr.": "Dr. Öğr. Üyesi",
    "Yrd. Doç.": "Dr. Öğr. Üyesi", "Yrd. Doç. Dr.": "Dr. Öğr. Üyesi",
    "Research Assistant": "Arş. Gör.", "Res. Asst.": "Arş. Gör.", "Res. Asst. Dr.": "Arş. Gör. Dr.", "Teaching Assistant": "Arş. Gör.",
    "Lecturer": "Öğr. Gör.", "Senior Lecturer": "Öğr. Gör.", "Instructor": "Öğr. Gör.", "Ph.D.": "Dr.",
}


def _turkish_title(text: str) -> str:
    """Tamamı BÜYÜK veya küçük harfli Türkçe/yabancı isimleri standart 'Ad Soyad' biçimine çevirir."""
    words = []
    for w in text.split():
        # Yabancı kökenli soyadlarında (STEININGER -> Steininger) I -> ı dönüşümünü engelle
        if _FOREIGN_WORD_RE.search(w):
            words.append(w[0].upper() + w[1:].replace("İ", "i").lower())
            continue
        first = "İ" if w[0] in ("i", "İ") else ("I" if w[0] in ("ı", "I") else w[0].upper())
        rest = w[1:].replace("İ", "i").replace("I", "ı").lower()
        words.append(first + rest)
    return " ".join(words)


class AreaNormalizer:
    """Çalışma alanı adlarını standart forma getirir."""

    def __init__(self, synonyms_path: Path | None = None) -> None:
        """data/area_synonyms.json dosyasındaki eş anlamlılar sözlüğünü yükler."""
        path = synonyms_path or sabitler.AREA_SYNONYMS_FILE
        self._lookup: dict[str, str] = {}
        if path.exists():
            raw_map = json.loads(path.read_text(encoding="utf-8"))
            for canonical, aliases in raw_map.items():
                if canonical.startswith("_") or not isinstance(aliases, list): continue
                self._lookup[self._key(canonical)] = canonical
                for alias in aliases:
                    self._lookup[self._key(str(alias))] = canonical

    @staticmethod
    def _key(text: str) -> str:
        return to_search_key(text.replace("-", " ").replace("_", " "))

    def normalize(self, raw_area: str) -> str | None:
        """Tek bir alanı normalleştirir. Anlamsız/boş girdiler için None döner."""
        cleaned = normalize_whitespace((raw_area or "").strip(" .,;:|•-/"))
        if len(cleaned) < 2: return None

        key = self._key(cleaned)
        if key in self._lookup: return self._lookup[key]
        # IoT/EEG gibi kısaltmaları bozmamak için yalnızca tamamı küçük/büyükse Title Case yap
        if cleaned.islower() or cleaned.isupper(): return cleaned.title()
        return cleaned

    def normalize_many(self, raw_areas: list[str] | set[str]) -> set[str]:
        """Bir alan listesini normalleştirir ve tekrarları kaldırır."""
        return {norm for item in raw_areas if (norm := self.normalize(item))}


class DataCleaner:
    """Akademisyen kayıtlarını temizleyen sınıf."""

    def __init__(self, normalizer: AreaNormalizer) -> None:
        self.normalizer = normalizer

    def clean_academic(self, academic: Academic) -> Academic:
        """Ad, unvan, üniversite ve alanları normalleştirir."""
        parsed_title, clean_name = split_title_and_name(academic.name)
        # "Dr.-Ing. Christian Braune" veya "MSc Adam ..." gibi kayıtlarda ismin başında kalan ön eki sil
        clean_name = normalize_whitespace(_EXTRA_PREFIX_RE.sub("", clean_name))
        title = normalize_whitespace(academic.title or parsed_title)
        title = _TURKISH_TITLES.get(title, title)
        # Soyadı BÜYÜK ("Ali ERKAN") veya tamamı küçük/büyük gelen isimleri standartlaştır
        if clean_name.islower() or any(len(w) > 1 and w.isupper() for w in clean_name.split()):
            clean_name = _turkish_title(clean_name)
        # Daha önce "Steınınger / Meınel / Wılde" şeklinde kaydedilmiş yabancı adlardaki 'ı' harfini düzelt
        clean_name = " ".join(
            w.replace("ı", "i") if _FOREIGN_WORD_RE.search(w.replace("ı", "i")) else w
            for w in clean_name.split()
        )

        return Academic(
            id=academic.openalex_id or academic.id,
            name=clean_name,
            title=title,
            university=normalize_whitespace(academic.university),
            department=normalize_whitespace(academic.department),  # Bilinmiyorsa boş kalır, varsayılan atanmaz
            areas=self.normalizer.normalize_many(academic.areas),
            openalex_id=academic.openalex_id,
            sources=list(dict.fromkeys(academic.sources)),
        )

    def merge(self, primary: Academic, secondary: Academic) -> Academic:
        """Aynı kişiye ait iki kaydı birleştirir (alanlar birleşimi, kaynaklar listesi)."""
        return Academic(
            id=primary.openalex_id or secondary.openalex_id or primary.id,
            name=primary.name or secondary.name,
            title=primary.title or secondary.title,
            university=primary.university or secondary.university,
            department=primary.department or secondary.department,
            areas=primary.areas | secondary.areas,
            openalex_id=primary.openalex_id or secondary.openalex_id,
            sources=list(dict.fromkeys(primary.sources + secondary.sources)),
        )

    def deduplicate(self, academics: list[Academic]) -> list[Academic]:
        """(normalize ad + üniversite) veya openalex_id anahtarına göre tekrarları birleştirir."""
        by_key: dict[str, Academic] = {}
        oa_to_key: dict[str, str] = {}

        for acc in academics:
            name_uni_key = f"{to_search_key(acc.university)}::{to_search_key(acc.name)}"
            existing_key = oa_to_key.get(acc.openalex_id, name_uni_key) if acc.openalex_id else name_uni_key

            if existing_key in by_key:
                merged = self.merge(by_key[existing_key], acc)
                by_key[existing_key] = merged
                if merged.openalex_id: oa_to_key[merged.openalex_id] = existing_key
            else:
                by_key[existing_key] = acc
                if acc.openalex_id: oa_to_key[acc.openalex_id] = existing_key

        return list(by_key.values())

    def clean_all(self, academics: list[Academic], drop_without_areas: bool = True) -> list[Academic]:
        """Tüm temizlik adımlarını sırayla uygular."""
        cleaned = [self.clean_academic(a) for a in academics if a.name.strip()]
        deduped = self.deduplicate(cleaned)
        if drop_without_areas:
            return [a for a in deduped if a.areas]
        return deduped
