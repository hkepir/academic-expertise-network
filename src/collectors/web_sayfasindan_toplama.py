"""
Bölüm web sayfalarından akademik kadro listesini kazıyan toplayıcılar.

Tasarım: Her üniversite için ayrı kod yazmak yerine `universities.json`
içindeki CSS seçicileri (ScraperConfig) ile çalışan GENEL scraper'lar.
    - StaticPageScraper : requests + BeautifulSoup (sunucu tarafında üretilen sayfalar)
    - DynamicPageScraper: Selenium (JavaScript ile yüklenen sayfalar)

Yalnızca ad, unvan, birim ve anahtar kelimeler alınır. E-posta/telefon/fotoğraf ALINMAZ.
"""

from abc import abstractmethod

from src.collectors.veriler_ortak_arayuz import BaseCollector
from src.models import Academic, University


class WebScraperCollector(BaseCollector):
    """Web scraper'ların ortak soyut sınıfı."""

    source_name = "web"

    def collect(self, university: University) -> list[Academic]:
        """Sayfayı indirir, ayrıştırır ve Academic listesine dönüştürür (şablon metot)."""
        # TODO: html = self.fetch(url) -> records = self.parse(html, university.scraper)
        #       -> sayfalama varsa devam et -> self.to_academics(records, university)
        raise NotImplementedError

    @abstractmethod
    def fetch(self, url: str) -> str:
        """Sayfanın HTML içeriğini döndürür."""
        raise NotImplementedError

    def parse(self, html: str, university: University) -> list[dict]:
        """HTML'den {name, title, keywords} sözlükleri listesi çıkarır (BeautifulSoup)."""
        # TODO
        raise NotImplementedError

    def to_academics(self, records: list[dict], university: University) -> list[Academic]:
        """Ham kayıtları Academic nesnelerine çevirir (unvan/ad ayrımı burada yapılır)."""
        # TODO
        raise NotImplementedError


class StaticPageScraper(WebScraperCollector):
    """requests + BeautifulSoup ile statik sayfa kazıyıcı."""

    def __init__(self, delay: float | None = None) -> None:
        # TODO: requests.Session, User-Agent
        raise NotImplementedError

    def fetch(self, url: str) -> str:
        # TODO
        raise NotImplementedError


class DynamicPageScraper(WebScraperCollector):
    """Selenium ile JavaScript gerektiren sayfa kazıyıcı (headless Chrome)."""

    def __init__(self, headless: bool = True, wait_seconds: int = 10) -> None:
        # TODO: webdriver.Chrome(options=...)
        raise NotImplementedError

    def fetch(self, url: str) -> str:
        # TODO: driver.get(url) -> bekle -> driver.page_source
        raise NotImplementedError

    def close(self) -> None:
        """Tarayıcıyı kapatır."""
        # TODO
        raise NotImplementedError


def create_scraper(university: University) -> WebScraperCollector:
    """Üniversitenin scraper tipine göre uygun scraper'ı döndürür (factory)."""
    # TODO: "static" -> StaticPageScraper, "dynamic" -> DynamicPageScraper
    raise NotImplementedError
