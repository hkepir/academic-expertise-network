"""
Ortak pytest fixture'ları (Pytest bu dosyayı otomatik keşfeder ve tüm testlere paylaştırır).

sample_academics.json: Ödevdeki örnekleri içeren küçük test verisi.
    - T1 Ayşe {ML, CV, NLP} ve T2 John {ML, NLP, Robotics} -> Jaccard 0.5
    - Ayşe → ML → John → Robotics → Can : en kısa yol örneği
    - T4 Elif {Cryptography}: diğerlerinden kopuk -> ayrı bileşen
    - T5 (adı boş) ve T6 (areas yok): loader tarafından HATALI satır olarak raporlanmalı
"""

import json
from pathlib import Path

import pytest

from src import sabitler
from src.data_layer.veri_dogrulama import DataLoader
from src.models import Academic

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _is_valid_sample_record(record: dict) -> bool:
    """DataLoader henüz tamamlanmadığında örnek JSON'daki geçerli satırları ayırt eder."""
    # Zorunlu alanların tamamı (id, name, university, areas) dolu olmalı; T5 ve T6 burada elenir
    for field_name in sabitler.REQUIRED_FIELDS:
        value = record.get(field_name)
        if value is None:
            return False
        if isinstance(value, str) and not value.strip():
            return False
        if isinstance(value, list) and len(value) == 0:
            return False
    return True


@pytest.fixture
def sample_json_path() -> Path:
    """Örnek akademisyen JSON dosyasının tam yolunu döndürür."""
    return FIXTURES_DIR / "sample_academics.json"


@pytest.fixture
def sample_academics(sample_json_path: Path) -> list[Academic]:
    """Geçerli kayıtlardan (T1, T2, T3, T4) oluşan Academic listesi döndürür.

    Öncelikle gerçek DataLoader kullanılır; DataLoader henüz tamamlanmamışsa
    graf ve algoritma testlerinin beklememesi için JSON doğrudan okunup filtrelenir.
    """
    try:
        academics, _ = DataLoader().load(sample_json_path)
        return academics
    except NotImplementedError:
        raw_records = json.loads(sample_json_path.read_text(encoding="utf-8"))
        return [Academic.from_dict(rec) for rec in raw_records if _is_valid_sample_record(rec)]
