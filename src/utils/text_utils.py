"""
Metin işleme yardımcıları.

Ad eşleştirme (web <-> OpenAlex), kullanıcı girdisi arama ve alan
normalizasyonu bu fonksiyonları kullanır.
"""


def normalize_whitespace(text: str) -> str:
    """Baştaki/sondaki boşlukları siler, çoklu boşlukları teke indirir."""
    # TODO
    raise NotImplementedError


def to_search_key(text: str) -> str:
    """Karşılaştırma anahtarı üretir: Türkçe karakterleri sadeleştirir (ı->i, ş->s ...),
    aksanları kaldırır, casefold uygular.

    Örn: "Ayşe YILMAZ" -> "ayse yilmaz"
    """
    # TODO: unicodedata.normalize("NFKD", ...) + Türkçe özel eşlemeler
    raise NotImplementedError


def split_title_and_name(raw_name: str) -> tuple[str, str]:
    """"Prof. Dr. Ayşe Yılmaz" -> ("Prof. Dr.", "Ayşe Yılmaz").

    Türkçe ve İngilizce unvanları tanır (Prof. Dr., Doç. Dr., Dr. Öğr. Üyesi,
    Arş. Gör., Assoc. Prof., Assistant Professor, ...).
    """
    # TODO
    raise NotImplementedError


def fuzzy_find(query: str, candidates: list[str], limit: int = 5, cutoff: float = 0.6) -> list[str]:
    """`query`'ye en çok benzeyen adayları döndürür (difflib.get_close_matches).

    "Bulunamadı, bunu mu demek istediniz?" önerileri için kullanılır.
    """
    # TODO
    raise NotImplementedError


def slugify(text: str) -> str:
    """Kimlik üretimi için güvenli slug: "Ayşe Yılmaz" -> "ayse-yilmaz"."""
    # TODO
    raise NotImplementedError
