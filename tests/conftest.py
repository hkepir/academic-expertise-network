"""
Ortak pytest fixture'ları.

sample_academics.json: Ödevdeki örnekleri içeren küçük test verisi.
    - T1 Ayşe {ML, CV, NLP} ve T2 John {ML, NLP, Robotics} -> Jaccard 0.5
    - Ayşe → ML → John → Robotics → Can : en kısa yol örneği
    - T4 Elif {Cryptography}: diğerlerinden kopuk -> ayrı bileşen
    - T5 (adı boş) ve T6 (areas yok): loader tarafından HATALI satır olarak raporlanmalı
"""

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_json_path() -> Path:
    return FIXTURES_DIR / "sample_academics.json"


@pytest.fixture
def sample_academics(sample_json_path):
    """Geçerli kayıtlardan oluşan Academic listesi."""
    # TODO: DataLoader().load(sample_json_path)[0]
    pytest.skip("DataLoader henüz yazılmadı")
