"""
Temizlenmiş veriyi JSON ve CSV olarak kaydeder.  (Ödev: veri hem JSON hem CSV'de tutulmalı)

JSON örneği:
    [{"id": "A123", "name": "Ayşe Yılmaz", "title": "Prof. Dr.",
      "university": "Bursa Teknik Üniversitesi", "department": "Bilgisayar Mühendisliği",
      "areas": ["Computer Vision", "Machine Learning"], "openalex_id": "A123",
      "sources": ["web", "openalex"]}]

CSV örneği:
    id,name,title,university,department,areas,openalex_id,sources
    A123,Ayşe Yılmaz,Prof. Dr.,Bursa Teknik Üniversitesi,...,Computer Vision;Machine Learning,A123,web;openalex
"""

from pathlib import Path

from src.models import Academic

CSV_COLUMNS = ["id", "name", "title", "university", "department", "areas", "openalex_id", "sources"]


def save_json(academics: list[Academic], path: Path) -> None:
    """Listeyi UTF-8, girintili JSON olarak kaydeder (ensure_ascii=False)."""
    # TODO
    raise NotImplementedError


def save_csv(academics: list[Academic], path: Path) -> None:
    """Listeyi UTF-8 CSV olarak kaydeder (Excel uyumu için utf-8-sig)."""
    # TODO
    raise NotImplementedError


def save_all(academics: list[Academic], json_path: Path, csv_path: Path) -> None:
    """Hem JSON hem CSV kaydeder; klasörler yoksa oluşturur."""
    # TODO
    raise NotImplementedError
