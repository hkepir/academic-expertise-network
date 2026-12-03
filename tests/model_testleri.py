"""src/models için testler."""

import json
from pathlib import Path

from src.models import Academic, ResearchArea, University

FIXTURE = Path(__file__).parent / "fixtures" / "sample_academics.json"


def test_academic_gidis_donus():
    for kayit in json.loads(FIXTURE.read_text(encoding="utf-8")):
        akademisyen = Academic.from_dict(kayit)
        sonuc = akademisyen.to_dict()
        assert sonuc["id"] == kayit["id"]
        assert sonuc["areas"] == sorted(kayit.get("areas", []))
        assert Academic.from_dict(sonuc).to_dict() == sonuc


def test_academic_alan_ekleme_ve_csv():
    a = Academic(id="x", name="Test", university="U")
    a.add_area("  Machine   Learning ")
    a.add_area("")
    a.add_area("Machine Learning")
    assert a.area_count == 1
    assert a.to_csv_row()["areas"] == "Machine Learning"


def test_university_gidis_donus():
    veri = {
        "name": "Bursa Teknik Üniversitesi",
        "country": "TR",
        "aliases": ["BTÜ"],
        "scraper": {"type": "static", "list_selector": "div.card"},
    }
    uni = University.from_dict(veri)
    assert uni.scraper.list_selector == "div.card"
    assert University.from_dict(uni.to_dict()) == uni


def test_research_area_matches():
    alan = ResearchArea("Machine Learning", aliases={"ML", "Makine Öğrenmesi"})
    assert alan.matches("machine-learning")
    assert alan.matches("ml")
    assert alan.matches("MAKİNE ÖĞRENMESİ")
    assert not alan.matches("Robotics")
    assert not alan.matches("")
