"""
Veri toplama sürecini uçtan uca yöneten pipeline.

Adımlar (her üniversite için):
    1. Web sayfasından kadro listesi (varsa)            -> WebScraperCollector
    2. Her hocayı OpenAlex'te eşleştir, alanları ekle   -> OpenAlexCollector.enrich
       (Web sayfası yoksa doğrudan OpenAlexCollector.collect)
    3. Ham sonuçları data/raw/<üniversite>.json olarak kaydet
Tüm üniversiteler bitince:
    4. Birleştir + temizle + tekrarları kaldır          -> data_layer.cleaner
    5. JSON ve CSV olarak kaydet                        -> data_layer.storage
    6. Özet istatistikleri yazdır (üniversite/akademisyen/alan sayısı)
"""

from dataclasses import dataclass, field
from pathlib import Path

from src.collectors.openalex_nesne_donusturucu import OpenAlexCollector
from src.models import Academic, University


@dataclass
class CollectionSummary:
    """Toplama sonucunun özeti (rapor için)."""

    university_count: int = 0
    academic_count: int = 0
    area_count: int = 0
    failed_universities: list[str] = field(default_factory=list)
    per_university: dict[str, int] = field(default_factory=dict)


class CollectionPipeline:
    """Veri toplama sürecinin orkestratörü."""

    def __init__(self, openalex: OpenAlexCollector, use_web: bool = True) -> None:
        # TODO
        raise NotImplementedError

    def load_universities(self, path: Path) -> list[University]:
        """data/universities.json dosyasını okur."""
        # TODO
        raise NotImplementedError

    def collect_university(self, university: University) -> list[Academic]:
        """Tek bir üniversite için adım 1-3'ü uygular. Hata olursa loglar, boş liste döner."""
        # TODO
        raise NotImplementedError

    def run(self, universities: list[University] | None = None, limit: int | None = None) -> CollectionSummary:
        """Tüm süreci çalıştırır ve özet döndürür."""
        # TODO
        raise NotImplementedError

    def save_raw(self, university: University, academics: list[Academic]) -> None:
        """Ara sonuçları data/raw altına kaydeder (süreç yarıda kesilirse tekrar kullanmak için)."""
        # TODO
        raise NotImplementedError
