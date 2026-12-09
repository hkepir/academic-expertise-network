"""Veri katmanı (okuma, doğrulama, temizleme) testleri."""

from pathlib import Path

import pytest

from src.data_layer.veri_dogrulama import DataLoader
from src.data_layer.veri_kaydetme import save_csv
from src.data_layer.veri_temizleme import AreaNormalizer
from src.models import Academic
from src.utils.exceptions import DataLoadError
from src.utils.metin_isleme import split_title_and_name


def test_load_json_reports_invalid_rows(sample_json_path):
    """T5 (boş ad) ve T6 (areas yok) hatalı olarak raporlanmalı; 4 geçerli kayıt kalmalı."""
    academics, report = DataLoader().load(sample_json_path)

    assert len(academics) == 4
    assert report.total_rows == 6
    assert report.valid_rows == 4
    assert len(report.errors) == 2


def test_load_missing_file_raises(tmp_path):
    """Olmayan dosya okunmaya çalışıldığında DataLoadError fırlatılmalı."""
    missing = Path(tmp_path) / "olmayan_dosya.json"
    with pytest.raises(DataLoadError):
        DataLoader().load(missing)


def test_json_csv_roundtrip(tmp_path):
    """save_csv -> load_csv aynı veriyi geri vermeli (çoklu alanlar dahil)."""
    academics = [
        Academic(
            id="A1",
            name="Ayşe Yılmaz",
            university="Bursa Teknik Üniversitesi",
            title="Prof. Dr.",
            department="Bilgisayar Mühendisliği",
            areas={"Machine Learning", "Computer Vision"},
        )
    ]
    csv_path = Path(tmp_path) / "academics.csv"
    save_csv(academics, csv_path)

    loaded, report = DataLoader().load(csv_path)
    assert report.valid_rows == 1
    assert loaded[0].id == "A1"
    assert loaded[0].areas == {"Machine Learning", "Computer Vision"}


def test_area_normalizer_synonyms():
    """"ML", "machine-learning" -> "Machine Learning" """
    normalizer = AreaNormalizer()
    assert normalizer.normalize("ML") == "Machine Learning"
    assert normalizer.normalize("machine-learning") == "Machine Learning"


def test_split_title_and_name():
    """"Prof. Dr. Ayşe Yılmaz" -> ("Prof. Dr.", "Ayşe Yılmaz")"""
    assert split_title_and_name("Prof. Dr. Ayşe Yılmaz") == ("Prof. Dr.", "Ayşe Yılmaz")
