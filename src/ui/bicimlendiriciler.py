"""
Çıktı biçimlendirme yardımcıları (CLI ve rapor için ortak).

Sorgu sonuçlarının ekrana nasıl yazılacağı burada tanımlanır; böylece
QueryService saf veri döndürür, sunum ayrı kalır.
"""

from analysis.sorgu_sinifi import PathStep
from src.models import Academic


def format_path(steps: list[PathStep]) -> str:
    """"Ayşe Yılmaz → Machine Learning → John Smith → Robotics → Can Demir" """
    # TODO
    raise NotImplementedError


def format_academic(academic: Academic, show_areas: bool = False) -> str:
    """"Prof. Dr. Ayşe Yılmaz (Bursa Teknik Üniversitesi)" """
    # TODO
    raise NotImplementedError


def format_table(headers: list[str], rows: list[list], max_col_width: int = 40) -> str:
    """Basit, hizalı metin tablosu (harici kütüphane olmadan)."""
    # TODO
    raise NotImplementedError


def print_header(title: str) -> None:
    # TODO
    raise NotImplementedError


def print_error(message: str, suggestions: list[str] | None = None) -> None:
    """Hata mesajı + varsa "Bunu mu demek istediniz?" önerileri."""
    # TODO
    raise NotImplementedError
