"""
Proje genelindeki sabitler ve ayarlar.

Tüm dosya yolları, API ayarları ve varsayılan parametreler burada tutulur;
diğer modüller sabit değerleri doğrudan buradan import eder.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Dosya yolları
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"                  # API / scraping ham çıktıları
PROCESSED_DATA_DIR = DATA_DIR / "processed"      # Temizlenmiş teslim verisi

UNIVERSITIES_FILE = DATA_DIR / "universiteler.json"    # Taranacak üniversiteler
AREA_SYNONYMS_FILE = DATA_DIR / "alan_cagristirma_kelimeleri.json"  # Alan adı normalizasyonu
AREA_HIERARCHY_FILE = DATA_DIR / "ust_alanlar.json"  # (Bonus) alan hiyerarşisi

ACADEMICS_JSON = PROCESSED_DATA_DIR / "academics.json"
ACADEMICS_CSV = PROCESSED_DATA_DIR / "academics.csv"

OUTPUT_DIR = BASE_DIR / "output"
FIGURES_DIR = OUTPUT_DIR / "figures"
INTERACTIVE_DIR = OUTPUT_DIR / "interactive"
REPORTS_DIR = OUTPUT_DIR / "reports"
BENCHMARK_RESULTS_FILE = REPORTS_DIR / "benchmark_results.csv"
LOAD_REPORT_FILE = REPORTS_DIR / "load_report.txt"

# ---------------------------------------------------------------------------
# OpenAlex API
# ---------------------------------------------------------------------------
OPENALEX_BASE_URL = "https://api.openalex.org"
OPENALEX_MAILTO = os.getenv("OPENALEX_MAILTO", "")
OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY", "")
OPENALEX_PER_PAGE = 200            # API'nin izin verdiği en büyük sayfa boyutu
OPENALEX_CS_FIELD_ID = "17"        # OpenAlex topic hiyerarşisinde "Computer Science" alanı
OPENALEX_MAX_TOPICS_PER_AUTHOR = 10  # Bir akademisyenden alınacak en fazla konu sayısı

# ---------------------------------------------------------------------------
# HTTP / scraping
# ---------------------------------------------------------------------------
REQUEST_TIMEOUT_SECONDS = 30
REQUEST_DELAY_SECONDS = 0.2        # İstekler arası bekleme (nezaket / rate limit)
MAX_RETRIES = 3
USER_AGENT = "BTU-Python-Donem-Projesi/1.0 (academic research)"

# ---------------------------------------------------------------------------
# Veri formatı
# ---------------------------------------------------------------------------
CSV_AREA_SEPARATOR = ";"           # CSV'de çoklu alanları ayırmak için
REQUIRED_FIELDS = ("id", "name", "university", "areas")
MIN_UNIVERSITY_COUNT = 30          # Ödev gereksinimi

# ---------------------------------------------------------------------------
# Algoritma varsayılanları
# ---------------------------------------------------------------------------
DEFAULT_TOP_N = 5
RARE_AREA_MAX_UNIVERSITIES = 2
BENCHMARK_REPEAT = 3
BENCHMARK_SAMPLE_SIZES = (100, 250, 500, 1000)  # Ek olarak tüm veri de ölçülür

# ---------------------------------------------------------------------------
# Graf düğüm kimliği önekleri (farklı türdeki düğümlerin isim çakışmasını önler)
# ---------------------------------------------------------------------------
ACADEMIC_PREFIX = "A:"
AREA_PREFIX = "F:"
UNIVERSITY_PREFIX = "U:"
