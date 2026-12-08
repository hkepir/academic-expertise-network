"""`src/utils/` paketindeki yardımcı modüllerin birim testleri."""

import logging

import pytest

from src.utils.exceptions import (
    AcademicNotFoundError,
    AreaNotFoundError,
    CollectorError,
    DataLoadError,
    EntityNotFoundError,
    GraphError,
    NodeNotFoundError,
    ProjectError,
    UniversityNotFoundError,
    ValidationError,
)
from src.utils.loglama_ayari import get_logger
from src.utils.metin_isleme import (
    fuzzy_find,
    normalize_whitespace,
    slugify,
    split_title_and_name,
    to_search_key,
)


def _clear_logger_handlers(logger_name: str) -> None:
    """Test sonrasında logger handler'larını kapatıp temizler."""
    logger = logging.getLogger(logger_name)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)


# ---------------------------------------------------------------------------
# metin_isleme.py testleri
# ---------------------------------------------------------------------------
def test_normalize_whitespace():
    assert normalize_whitespace("  Ayşe   Yılmaz \n\t ") == "Ayşe Yılmaz"
    assert normalize_whitespace("   ") == ""
    assert normalize_whitespace("") == ""


def test_to_search_key_turkish_and_accents():
    assert to_search_key("Ayşe YILMAZ") == "ayse yilmaz"
    assert to_search_key("İSTANBUL ÇAĞRI ÖĞÜT") == "istanbul cagri ogut"
    assert to_search_key("IŞIK") == "isik"
    assert to_search_key("José Müller") == "jose muller"
    assert to_search_key("   ") == ""


@pytest.mark.parametrize(
    ("raw_name", "expected"),
    [
        ("Prof. Dr. Ayşe Yılmaz", ("Prof. Dr.", "Ayşe Yılmaz")),
        ("Prof.Dr.Ayşe Yılmaz", ("Prof. Dr.", "Ayşe Yılmaz")),
        ("Doç. Dr. Mehmet Öz", ("Doç. Dr.", "Mehmet Öz")),
        ("Dr. Öğr. Üyesi Can Demir", ("Dr. Öğr. Üyesi", "Can Demir")),
        ("Yrd. Doç. Dr. Ali Veli", ("Yrd. Doç. Dr.", "Ali Veli")),
        ("Öğr. Gör. Fatma Kaya", ("Öğr. Gör.", "Fatma Kaya")),
        ("Arş. Gör. Emre Ak", ("Arş. Gör.", "Emre Ak")),
        ("Assoc. Prof. John Smith", ("Assoc. Prof.", "John Smith")),
        ("Assistant Professor Jane Doe", ("Assistant Professor", "Jane Doe")),
        ("Dr. Deniz Kurt", ("Dr.", "Deniz Kurt")),
        ("Doktor Öğr. Üyesi Emine Ekin", ("Dr. Öğr. Üyesi", "Emine Ekin")),
        ("Dr. Öğretim Üyesi İsmail Aktürk", ("Dr. Öğr. Üyesi", "İsmail Aktürk")),
        ("Res. Asst. Yusuf Kayıpmaz", ("Res. Asst.", "Yusuf Kayıpmaz")),
        ("Araştırma Görevlisi Berk Hayırlı", ("Arş. Gör.", "Berk Hayırlı")),
        ("Araş.Gör. Begüm Şener", ("Arş. Gör.", "Begüm Şener")),
        ("Öğr. Grv. Dr. Yusuf Aykaç", ("Öğr. Gör. Dr.", "Yusuf Aykaç")),
        ("Doçent", ("Doç.", "")),
        ("Ayşe Yılmaz", ("", "Ayşe Yılmaz")),
        ("Dragon Slayer", ("", "Dragon Slayer")),
        ("   ", ("", "")),
    ],
)
def test_split_title_and_name(raw_name, expected):
    assert split_title_and_name(raw_name) == expected


def test_name_variants():
    from src.collectors.openalex_nesne_donusturucu import _name_variants

    # 3+ parçalı adlarda kısaltılmış biçimler de denenir, önce tam ad gelir
    assert _name_variants("Begüm MUTLU BİLGE") == ["Begüm MUTLU BİLGE", "Begüm MUTLU", "Begüm BİLGE"]
    # 2 parçalı adlar olduğu gibi kalır
    assert _name_variants("Alican Akman") == ["Alican Akman"]


def test_fuzzy_find():
    candidates = ["Ayşe Yılmaz", "Can Demir", "Elif Kaya", "Machine Learning", "Deep Learning"]

    assert fuzzy_find("ayse yilmz", candidates) == ["Ayşe Yılmaz"]
    matches = fuzzy_find("machne lerning", candidates)
    assert matches[0] == "Machine Learning"
    assert fuzzy_find("machne lerning", candidates, limit=1) == ["Machine Learning"]
    assert fuzzy_find("learning", candidates, limit=2, cutoff=0.5) == [
        "Deep Learning",
        "Machine Learning",
    ]
    assert fuzzy_find("zzzzzzzz", candidates) == []
    assert fuzzy_find("", candidates) == []
    assert fuzzy_find("ayse", []) == []


def test_slugify():
    assert slugify("Ayşe Yılmaz") == "ayse-yilmaz"
    assert slugify("Bursa Teknik Üniversitesi (BTÜ)") == "bursa-teknik-universitesi-btu"
    assert slugify("C++ / AI") == "c-ai"
    assert slugify("   ") == ""


# ---------------------------------------------------------------------------
# loglama_ayari.py testleri
# ---------------------------------------------------------------------------
def test_get_logger_does_not_duplicate_handlers():
    logger_name = "test.utils.no_duplicate"
    _clear_logger_handlers(logger_name)
    try:
        logger1 = get_logger(logger_name)
        logger2 = get_logger(logger_name)

        assert logger1 is logger2
        assert len(logger1.handlers) == 1
        assert logger1.level == logging.INFO
    finally:
        _clear_logger_handlers(logger_name)


def test_get_logger_writes_to_file(tmp_path):
    logger_name = "test.utils.file_log"
    log_path = tmp_path / "logs" / "test.log"
    _clear_logger_handlers(logger_name)
    try:
        logger = get_logger(logger_name, level=logging.DEBUG, log_file=log_path)
        # Aynı dosya yoluyla tekrar çağrı ikinci FileHandler eklememeli
        get_logger(logger_name, level=logging.DEBUG, log_file=log_path)

        assert len(logger.handlers) == 2
        logger.debug("Türkçe karakter testi: ğüşiöç")
        for handler in logger.handlers:
            handler.flush()

        content = log_path.read_text(encoding="utf-8")
        assert "[DEBUG] test.utils.file_log: Türkçe karakter testi: ğüşiöç" in content
    finally:
        _clear_logger_handlers(logger_name)


# ---------------------------------------------------------------------------
# exceptions.py testleri
# ---------------------------------------------------------------------------
def test_exception_hierarchy_and_suggestions():
    err = AcademicNotFoundError("ayse yilmz", ["Ayşe Yılmaz"])
    assert isinstance(err, EntityNotFoundError)
    assert isinstance(err, ProjectError)
    assert err.entity_type == "Akademisyen"
    assert err.query == "ayse yilmz"
    assert err.suggestions == ["Ayşe Yılmaz"]
    assert str(err) == "Akademisyen bulunamadı: 'ayse yilmz'"

    area_err = AreaNotFoundError("ML")
    assert area_err.suggestions == []
    assert "Alan bulunamadı" in str(area_err)

    uni_err = UniversityNotFoundError("BTU")
    assert "Üniversite bulunamadı" in str(uni_err)

    for exc_cls in (DataLoadError, ValidationError, CollectorError, GraphError, NodeNotFoundError):
        with pytest.raises(ProjectError):
            raise exc_cls("test hatası")
