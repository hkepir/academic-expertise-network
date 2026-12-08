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

import json
from dataclasses import dataclass, field
from pathlib import Path

from src import sabitler
from src.collectors.openalex_nesne_donusturucu import OpenAlexCollector
from src.collectors.web_sayfasindan_toplama import create_scraper
from src.data_layer.veri_kaydetme import save_all, save_json
from src.data_layer.veri_temizleme import AreaNormalizer, DataCleaner
from src.models import Academic, University
from src.utils.loglama_ayari import get_logger
from src.utils.metin_isleme import slugify

logger = get_logger(__name__)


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
        self.openalex = openalex
        self.use_web = use_web

    def load_universities(self, path: Path) -> list[University]:
        """data/universities.json dosyasını okur."""
        raw_list = json.loads(path.read_text(encoding="utf-8"))
        return [
            University.from_dict(item)
            for item in raw_list
            if item.get("name") and not str(item["name"]).startswith("ÖRNEK:")
        ]

    def collect_university(self, university: University) -> list[Academic]:
        """Tek bir üniversite için adım 1-3'ü uygular. Hata olursa loglar, boş liste döner."""
        try:
            academics: list[Academic] = []
            # 1. Web sayfası seçicisi tanımlıysa önce kadroyu web'den kazı ve OpenAlex ile zenginleştir
            if self.use_web and university.department_url and university.scraper.list_selector:
                scraper = create_scraper(university)
                try:
                    academics = scraper.collect(university)
                except Exception as exc:
                    # Web kazıma başarısız olursa üniversiteyi kaybetme, OpenAlex yedeğine düş
                    logger.warning("%s web kazıma başarısız, OpenAlex yedeğine geçiliyor: %s", university.name, exc)
                finally:
                    if hasattr(scraper, "close"): scraper.close()
                for acc in academics:
                    try:
                        self.openalex.enrich(acc, university)
                    except Exception as exc:
                        # Tek bir hocanın eşleştirme hatası tüm üniversiteyi boşa çıkarmasın
                        logger.warning("%s (%s) OpenAlex ile zenginleştirilemedi: %s", acc.name, university.name, exc)

            # 2. Web sayfası yoksa veya boş döndüyse doğrudan OpenAlex CS filtresiyle çek
            if not academics:
                academics = self.openalex.collect(university)

            # 3. Ham sonucu data/raw/<universite>.json olarak yedekle
            if academics:
                self.save_raw(university, academics)
            return academics
        except Exception as exc:
            logger.error("%s toplanırken hata oluştu: %s", university.name, exc)
            return []

    def run(self, universities: list[University] | None = None, limit: int | None = None) -> CollectionSummary:
        """Tüm süreci çalıştırır ve özet döndürür."""
        uni_list = list(universities) if universities is not None else self.load_universities(sabitler.UNIVERSITIES_FILE)
        if limit is not None: uni_list = uni_list[:limit]

        summary = CollectionSummary()
        all_raw: list[Academic] = []

        for uni in uni_list:
            records = self.collect_university(uni)
            if records:
                summary.per_university[uni.name] = len(records)
                all_raw.extend(records)
            else:
                summary.failed_universities.append(uni.name)

        cleaner = DataCleaner(AreaNormalizer())
        # Ham kadro (yayını olmayan Arş. Gör. dahil) data/raw/<universite>.json altında zaten saklanıyor.
        # İşlenmiş analiz/graf verisinde (academics.json / academics.csv) bağlantısız (0 kenarlı) kopuk
        # düğüm ve boş alan uyarısı oluşmaması için alanı olmayan kayıtları eliyoruz.
        cleaned = cleaner.clean_all(all_raw, drop_without_areas=True)
        if cleaned:
            save_all(cleaned, sabitler.ACADEMICS_JSON, sabitler.ACADEMICS_CSV)
        else:
            # Hiç veri gelmediyse (ör. internet yok) önceki iyi çıktıyı boş listeyle ezme
            logger.error("Hiç veri toplanamadı; mevcut academics.json korunuyor.")

        summary.university_count = len({a.university for a in cleaned})
        summary.academic_count = len(cleaned)
        summary.area_count = len({area for a in cleaned for area in a.areas})
        return summary

    def save_raw(self, university: University, academics: list[Academic]) -> None:
        """Ara sonuçları data/raw altına kaydeder (süreç yarıda kesilirse tekrar kullanmak için)."""
        raw_path = sabitler.RAW_DATA_DIR / f"{slugify(university.name)}.json"
        save_json(academics, raw_path)
