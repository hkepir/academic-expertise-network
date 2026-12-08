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

import csv
import json
from pathlib import Path

from src import sabitler
from src.models import Academic

CSV_COLUMNS = ["id", "name", "title", "university", "department", "areas", "openalex_id", "sources"]


def save_json(academics: list[Academic], path: Path) -> None:
    """Listeyi UTF-8, girintili JSON olarak kaydeder (ensure_ascii=False)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [acc.to_dict() for acc in academics]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_csv(academics: list[Academic], path: Path) -> None:
    """Listeyi UTF-8 CSV olarak kaydeder (Excel uyumu için utf-8-sig)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for acc in academics:
            writer.writerow(acc.to_csv_row(separator=sabitler.CSV_AREA_SEPARATOR))


def save_all(academics: list[Academic], json_path: Path, csv_path: Path) -> None:
    """Hem JSON hem CSV kaydeder; klasörler yoksa oluşturur."""
    save_json(academics, json_path)
    save_csv(academics, csv_path)
