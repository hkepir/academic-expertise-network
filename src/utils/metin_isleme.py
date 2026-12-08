"""
Metin işleme yardımcıları.

Ad eşleştirme (web <-> OpenAlex), kullanıcı girdisi arama ve alan
normalizasyonu bu fonksiyonları kullanır.
"""

import difflib
import re
import unicodedata

# Türkçe karakterleri arama anahtarı için ASCII karşılıklarına indirgeyen tablo
_TURKISH_CHAR_MAP = str.maketrans({
    "ı": "i",
    "İ": "i",
    "I": "i",
    "ş": "s",
    "Ş": "s",
    "ğ": "g",
    "Ğ": "g",
    "ü": "u",
    "Ü": "u",
    "ö": "o",
    "Ö": "o",
    "ç": "c",
    "Ç": "c",
})

# Uzun/özel olandan kısa olana doğru (regex_kalibi, standart_unvan) listesi
_TITLE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^yrd\.?\s*do[cç]\.?\s*dr\.?(?:\s+|$)", re.IGNORECASE), "Yrd. Doç. Dr."),
    (re.compile(r"^yrd\.?\s*do[cç]\.?(?:\s+|$)", re.IGNORECASE), "Yrd. Doç."),
    # "Dr. Öğr. Üyesi", "Dr. Öğretim Üyesi", "Doktor Öğr. Üyesi", "Doktor Öğretim Üyesi"
    (re.compile(r"^(?:dr\.?|doktor)\s*[oö][gğ]r(?:\.|etim)?\s*[uü]yesi(?:\s+|$)", re.IGNORECASE), "Dr. Öğr. Üyesi"),
    # "Öğr. Gör." ve "Öğr. Grv." yazımları
    (re.compile(r"^[oö][gğ]r\.?\s*g(?:[oö]r|rv)\.?\s*dr\.?(?:\s+|$)", re.IGNORECASE), "Öğr. Gör. Dr."),
    (re.compile(r"^[oö][gğ]r\.?\s*g(?:[oö]r|rv)\.?(?:\s+|$)", re.IGNORECASE), "Öğr. Gör."),
    (re.compile(r"^[oö][gğ]retim\s+g[oö]revlisi(?:\s+|$)", re.IGNORECASE), "Öğr. Gör."),
    # "Arş. Gör." ve "Araş. Gör." yazımları
    (re.compile(r"^ara?[sş]\.?\s*g[oö]r\.?\s*dr\.?(?:\s+|$)", re.IGNORECASE), "Arş. Gör. Dr."),
    (re.compile(r"^ara?[sş]\.?\s*g[oö]r\.?(?:\s+|$)", re.IGNORECASE), "Arş. Gör."),
    (re.compile(r"^ara[sş]t[iı]rma\s+g[oö]revlisi(?:\s+|$)", re.IGNORECASE), "Arş. Gör."),
    (re.compile(r"^res\.?\s*asst\.?\s*dr\.(?:\s*|$)", re.IGNORECASE), "Res. Asst. Dr."),
    (re.compile(r"^res\.?\s*asst\.(?:\s*|$)", re.IGNORECASE), "Res. Asst."),
    (re.compile(r"^teaching\s+assistant(?:\s+|$)", re.IGNORECASE), "Teaching Assistant"),
    (re.compile(r"^instructor(?:\s+|$)", re.IGNORECASE), "Instructor"),
    (re.compile(r"^prof\.?\s*dr\.(?:\s*|$)", re.IGNORECASE), "Prof. Dr."),
    (re.compile(r"^do[cç]\.?\s*dr\.(?:\s*|$)", re.IGNORECASE), "Doç. Dr."),
    (re.compile(r"^do[cç]ent(?:\s+|$)", re.IGNORECASE), "Doç."),
    (re.compile(r"^assoc\.?\s*prof\.?\s*dr\.(?:\s*|$)", re.IGNORECASE), "Assoc. Prof. Dr."),
    (re.compile(r"^assoc\.?\s*prof\.(?:\s*|$)", re.IGNORECASE), "Assoc. Prof."),
    (re.compile(r"^associate\s+professor(?:\s+|$)", re.IGNORECASE), "Associate Professor"),
    (re.compile(r"^asst\.?\s*prof\.?\s*dr\.(?:\s*|$)", re.IGNORECASE), "Asst. Prof. Dr."),
    (re.compile(r"^asst\.?\s*prof\.(?:\s*|$)", re.IGNORECASE), "Asst. Prof."),
    (re.compile(r"^assistant\s+professor(?:\s+|$)", re.IGNORECASE), "Assistant Professor"),
    (re.compile(r"^senior\s+lecturer(?:\s+|$)", re.IGNORECASE), "Senior Lecturer"),
    (re.compile(r"^research\s+assistant(?:\s+|$)", re.IGNORECASE), "Research Assistant"),
    (re.compile(r"^professor(?:\s+|$)", re.IGNORECASE), "Professor"),
    (re.compile(r"^profes[oö]r(?:\s+|$)", re.IGNORECASE), "Prof."),
    (re.compile(r"^lecturer(?:\s+|$)", re.IGNORECASE), "Lecturer"),
    (re.compile(r"^prof\.(?:\s*|$)", re.IGNORECASE), "Prof."),
    (re.compile(r"^do[cç]\.(?:\s*|$)", re.IGNORECASE), "Doç."),
    (re.compile(r"^dr\.(?:\s*|$)", re.IGNORECASE), "Dr."),
]


def normalize_whitespace(text: str) -> str: 
    """Baştaki/sondaki boşlukları siler, çoklu boşlukları teke indirir."""
    if not text:
        return ""
    return " ".join(text.split())


def to_search_key(text: str) -> str: # 
    # Karşılaştırma anahtarı üretir: Türkçe karakterleri sadeleştirir (ı->i, ş->s ...),
    """
    Örn: "Ayşe YILMAZ" -> "ayse yilmaz"
    """
    cleaned = normalize_whitespace(text)
    if not cleaned:
        return ""

    translated = cleaned.translate(_TURKISH_CHAR_MAP) # Türkçe karakterleri sadeleştirir
    decomposed = unicodedata.normalize("NFKD", translated) # NFKD: Normalization Form Compatibility Decomposition 
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch)) # Aksanları kaldırır
    return normalize_whitespace(without_marks.casefold()) # Casefold uygular
 
def split_title_and_name(raw_name: str) -> tuple[str, str]:
    """"Prof. Dr. Ayşe Yılmaz" -> ("Prof. Dr.", "Ayşe Yılmaz").

    Türkçe ve İngilizce unvanları tanır (Prof. Dr., Doç. Dr., Dr. Öğr. Üyesi,
    Arş. Gör., Assoc. Prof., Assistant Professor, ...).
    """
    cleaned = normalize_whitespace(raw_name) 
    if not cleaned: 
        return "", ""

    for pattern, canonical_title in _TITLE_PATTERNS:
        match = pattern.match(cleaned)
        if match: #Eğer unvan bulunduysa
            remaining_name = cleaned[match.end():].lstrip(" ,.-") #Unvandan sonraki ismi alır
            return canonical_title, normalize_whitespace(remaining_name) # Unvan ve ismi döndürür

    return "", cleaned #Eğer unvan bulunamazsa, ham ismi döndürür


def fuzzy_find(query: str, candidates: list[str], limit: int = 5, cutoff: float = 0.6) -> list[str]:
    """`query`'ye en çok benzeyen adayları döndürür (difflib.get_close_matches).
    
    "Bulunamadı, bunu mu demek istediniz?" önerileri için kullanılır.
    """

    # Eğer query veya candidates boşsa veya limit <= 0 ise, boş liste döndürür
    
    if not query or not candidates or limit <= 0:
        return []

    query_key = to_search_key(query)
    if not query_key:
        return []

    # Türkçe karakter ve büyük/küçük harf duyarsız karşılaştırma için anahtar -> orijinaller eşlemesi
    key_to_originals: dict[str, list[str]] = {}
    for candidate in candidates:
        key = to_search_key(candidate)
        if key:
            key_to_originals.setdefault(key, []).append(candidate)

    # Anahtarları karşılaştırır.
    matched_keys = difflib.get_close_matches(query_key, list(key_to_originals.keys()), n=limit, cutoff=cutoff)

    results: list[str] = [] 
    seen: set[str] = set() 
    for key in matched_keys:
        for original in key_to_originals[key]: #Eşleşen anahtar için özgün adayları al
            if original not in seen: #Eğer özgün aday zaten eklenmemişse
                seen.add(original)
                results.append(original)
                if len(results) == limit: #Limit kadar eşleşme bulunduysa döndür
                    return results

    return results


def slugify(text: str) -> str:
    """Kimlik üretimi için güvenli slug: "Ayşe Yılmaz" -> "ayse-yilmaz"."""
    key = to_search_key(text)
    if not key:
        return ""
    slug = re.sub(r"[^a-z0-9]+", "-", key)
    return slug.strip("-")
