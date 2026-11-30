"""
Veri temizleme ve normalizasyon.  (Değerlendirme: "normalizasyon kalitesi")

Örnekler:
    "machine learning", "Machine-Learning", "ML"  -> "Machine Learning"
    "Prof. Dr. AYŞE YILMAZ"                       -> name="Ayşe Yılmaz", title="Prof. Dr."
    Aynı hocanın web + OpenAlex kayıtları         -> tek kayıtta birleştirilir
"""

from pathlib import Path

from src.models import Academic


class AreaNormalizer:
    """Çalışma alanı adlarını standart forma getirir."""

    def __init__(self, synonyms_path: Path | None = None) -> None:
        """data/area_synonyms.json dosyasındaki eş anlamlılar sözlüğünü yükler."""
        # TODO
        raise NotImplementedError

    def normalize(self, raw_area: str) -> str | None:
        """Tek bir alanı normalleştirir. Anlamsız/boş girdiler için None döner."""
        # TODO: boşluk/noktalama temizliği -> eş anlamlı eşlemesi -> Title Case
        raise NotImplementedError

    def normalize_many(self, raw_areas: list[str] | set[str]) -> set[str]:
        """Bir alan listesini normalleştirir ve tekrarları kaldırır."""
        # TODO
        raise NotImplementedError


class DataCleaner:
    """Akademisyen kayıtlarını temizleyen sınıf."""

    def __init__(self, normalizer: AreaNormalizer) -> None:
        # TODO
        raise NotImplementedError

    def clean_academic(self, academic: Academic) -> Academic:
        """Ad, unvan, üniversite ve alanları normalleştirir."""
        # TODO
        raise NotImplementedError

    def merge(self, primary: Academic, secondary: Academic) -> Academic:
        """Aynı kişiye ait iki kaydı birleştirir (alanlar birleşimi, kaynaklar listesi)."""
        # TODO
        raise NotImplementedError

    def deduplicate(self, academics: list[Academic]) -> list[Academic]:
        """(normalize ad + üniversite) veya openalex_id anahtarına göre tekrarları birleştirir."""
        # TODO
        raise NotImplementedError

    def clean_all(self, academics: list[Academic], drop_without_areas: bool = True) -> list[Academic]:
        """Tüm temizlik adımlarını sırayla uygular."""
        # TODO
        raise NotImplementedError
