"""Veri katmanı (okuma, doğrulama, temizleme) testleri."""

import pytest

pytestmark = pytest.mark.skip(reason="Veri katmanı henüz yazılmadı")


def test_load_json_reports_invalid_rows(sample_json_path):
    """T5 (boş ad) ve T6 (areas yok) hatalı olarak raporlanmalı; 4 geçerli kayıt kalmalı."""
    ...  # TODO


def test_load_missing_file_raises():
    """Olmayan dosya -> DataLoadError"""
    ...  # TODO


def test_json_csv_roundtrip(tmp_path):
    """save_csv -> load_csv aynı veriyi geri vermeli (çoklu alanlar dahil)."""
    ...  # TODO


def test_area_normalizer_synonyms():
    """"ML", "machine-learning" -> "Machine Learning" """
    ...  # TODO


def test_split_title_and_name():
    """"Prof. Dr. Ayşe Yılmaz" -> ("Prof. Dr.", "Ayşe Yılmaz")"""
    ...  # TODO
