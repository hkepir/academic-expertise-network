"""
Bölüm web sayfalarından akademik kadro listesini kazıyan toplayıcılar.

Tasarım: Her üniversite için ayrı kod yazmak yerine `universities.json`
içindeki CSS seçicileri (ScraperConfig) ile çalışan GENEL scraper'lar.
    - StaticPageScraper : requests + BeautifulSoup (sunucu tarafında üretilen sayfalar)
    - DynamicPageScraper: Selenium (JavaScript ile yüklenen sayfalar)

Yalnızca ad, unvan, birim ve anahtar kelimeler alınır. E-posta/telefon/fotoğraf ALINMAZ.
"""

import re
import time
from abc import abstractmethod
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from src import sabitler
from src.collectors.veriler_ortak_arayuz import BaseCollector
from src.models import Academic, University
from src.utils.exceptions import CollectorError
from src.utils.loglama_ayari import get_logger
from src.utils.metin_isleme import normalize_whitespace, slugify, split_title_and_name

logger = get_logger(__name__)

# Bir metnin unvan olabileceğini gösteren ipuçları (bölüm adı, görev vb. metinleri elemek için)
_TITLE_HINT = re.compile(
    r"prof|do[çc]|\bdr\b|ar[şs]\.|g[öo]r\.|g[öo]revlisi|[öo][ğg]retim|[üu]yesi|assist|assoc|asst|"
    r"lecturer|instructor|ph\.?\s?d|research|teaching|uzman|okutman|postdoc",
    re.IGNORECASE,
)
# Tablo başlığı gibi kişi olmayan satırlar ("Araştırma Görevlileri", "Önceki Araştırma Görevlileri")
_NOT_A_PERSON = re.compile(
    r"g[öo]revlileri|[üu]yeleri|personel|kadro|ileti[şs]im|[öo]nceki|members|staff",
    re.IGNORECASE,
)


def _pick_title(label: str, name: str) -> str:
    """Unvan etiketinden asıl unvanı seçer. Etiket yoksa ya da unvana benzemiyorsa boş döner."""
    if not label:
        return ""
    # Bazı sayfalarda etiket adı da içerir ("Ad Soyad, Prof."): adı çıkar
    if name in label:
        label = normalize_whitespace(label.replace(name, "")).strip(" ,-")
    # Etiket fazladan bilgi taşıyabilir ("Dr. Öğretim Üyesi, Bilgisayar Mimarisi"): tanınan unvanı al
    known_title, _ = split_title_and_name(label.replace(",", " "))
    if known_title:
        return known_title
    # Tanınmayan uzun metin unvan sayılmaz (görev, telefon, e-posta vb. içerebilir)
    return label if len(label) <= 40 else ""


class WebScraperCollector(BaseCollector):
    """Web scraper'ların ortak soyut sınıfı."""

    source_name = "web"

    def collect(self, university: University) -> list[Academic]:
        """Sayfayı indirir, ayrıştırır ve Academic listesine dönüştürür (şablon metot)."""
        if not university.department_url or not university.scraper.list_selector:
            return []

        all_records: list[dict] = []
        visited: set[str] = set()
        current_url: str | None = university.department_url

        while current_url and current_url not in visited and len(visited) < 20:
            visited.add(current_url)
            html = self.fetch(current_url)
            all_records.extend(self.parse(html, university))

            # Sayfalama seçicisi varsa bir sonraki sayfa bağlantısını bul
            next_sel = university.scraper.next_page_selector
            if not next_sel: break
            soup = BeautifulSoup(html, "html.parser")
            next_el = soup.select_one(next_sel)
            href = next_el.get("href") if next_el else None
            current_url = urljoin(current_url, str(href)) if href else None

        academics = self.to_academics(all_records, university)
        logger.info("%s: Web sayfasından %d akademisyen kazındı.", university.name, len(academics))
        return academics

    @abstractmethod
    def fetch(self, url: str) -> str:
        """Sayfanın HTML içeriğini döndürür."""
        raise NotImplementedError

    def parse(self, html: str, university: University) -> list[dict]:
        """HTML'den {name, title, keywords} sözlükleri listesi çıkarır (BeautifulSoup)."""
        soup = BeautifulSoup(html, "html.parser")
        cfg = university.scraper
        records: list[dict] = []

        for card in soup.select(cfg.list_selector):
            name_el = card.select_one(cfg.name_selector) if cfg.name_selector else card
            raw_name = normalize_whitespace(name_el.get_text(" ", strip=True)) if name_el else ""
            if not raw_name: continue

            raw_title = ""
            if cfg.title_selector:
                # Seçici birden çok öğe yakalayabilir (ör. kartın tüm <p>'leri): unvana benzeyen ilkini al
                for title_el in card.select(cfg.title_selector):
                    text = normalize_whitespace(title_el.get_text(" ", strip=True))
                    if _TITLE_HINT.search(text):
                        raw_title = text
                        break

            keywords: list[str] = []
            if cfg.keyword_selector:
                for kw_el in card.select(cfg.keyword_selector):
                    # Virgül, noktalı virgül veya satır sonuyla ayrılmış anahtar kelimeleri parçala
                    for part in re.split(r"[,;\n•|]+", kw_el.get_text(" ", strip=True)):
                        cleaned = normalize_whitespace(part)
                        if cleaned: keywords.append(cleaned)

            records.append({"name": raw_name, "title": raw_title, "keywords": keywords})
        return records

    def to_academics(self, records: list[dict], university: University) -> list[Academic]:
        """Ham kayıtları Academic nesnelerine çevirir (unvan/ad ayrımı burada yapılır)."""
        academics: list[Academic] = []
        seen_ids: set[str] = set()

        for rec in records:
            parsed_title, clean_name = split_title_and_name(rec["name"])
            # Ad yanındaki görev notunu ve işaretleri at: "Ad Soyad (Bölüm Başkanı)", "Ad Soyad*"
            clean_name = normalize_whitespace(re.sub(r"\(.*?\)", " ", clean_name)).strip(" *")
            if not clean_name or _NOT_A_PERSON.search(clean_name): continue
            # Unvan ayrı etiketten geldiyse onu kullan; yoksa ismin başından ayrıştırılanı al
            final_title = _pick_title(rec["title"], clean_name) or parsed_title

            acc_id = slugify(f"{university.name}-{clean_name}")
            if not acc_id or acc_id in seen_ids: continue
            seen_ids.add(acc_id)

            acc = Academic(
                id=acc_id,
                name=clean_name,
                title=final_title,
                university=university.name,
                department="Bilgisayar Mühendisliği",
                sources=[self.source_name],
            )
            for kw in rec.get("keywords") or []: acc.add_area(kw)
            academics.append(acc)
        return academics


class StaticPageScraper(WebScraperCollector):
    """requests + BeautifulSoup ile statik sayfa kazıyıcı."""

    def __init__(self, delay: float | None = None) -> None:
        self.delay = sabitler.REQUEST_DELAY_SECONDS if delay is None else delay
        self.session = requests.Session()
        self.session.headers["User-Agent"] = sabitler.USER_AGENT

    def fetch(self, url: str) -> str:
        try:
            if self.delay > 0: time.sleep(self.delay)
            resp = self.session.get(url, timeout=sabitler.REQUEST_TIMEOUT_SECONDS)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding or "utf-8"  # Türkçe karakter bozulmasını önle
            return resp.text
        except requests.RequestException as exc:
            raise CollectorError(f"Statik sayfa indirilemedi ({url}): {exc}") from exc


class DynamicPageScraper(WebScraperCollector):
    """Selenium ile JavaScript gerektiren sayfa kazıyıcı (headless Chrome)."""

    def __init__(self, headless: bool = True, wait_seconds: int = 10) -> None:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        options = Options()
        if headless: options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument(f"--user-agent={sabitler.USER_AGENT}")
        self.wait_seconds = wait_seconds
        try:
            self.driver = webdriver.Chrome(options=options)
        except Exception as exc:
            raise CollectorError(f"Selenium Chrome başlatılamadı: {exc}") from exc

    def fetch(self, url: str) -> str:
        try:
            self.driver.get(url)
            time.sleep(min(self.wait_seconds, 3))  # JS içeriklerinin DOM'a yerleşmesini bekle
            return self.driver.page_source
        except Exception as exc:
            raise CollectorError(f"Dinamik sayfa yüklenemedi ({url}): {exc}") from exc

    def close(self) -> None:
        """Tarayıcıyı kapatır."""
        self.driver.quit()


def create_scraper(university: University) -> WebScraperCollector:
    """Üniversitenin scraper tipine göre uygun scraper'ı döndürür (factory)."""
    if university.scraper.type.lower() == "dynamic":
        return DynamicPageScraper()
    return StaticPageScraper()
