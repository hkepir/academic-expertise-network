"""
Çıktı biçimlendirme yardımcıları (CLI ve rapor için ortak).

Sorgu sonuçlarının ekrana nasıl yazılacağı burada tanımlanır; böylece
QueryService saf veri döndürür, sunum ayrı kalır.
"""

import textwrap

from src.analysis.sorgu_sinifi import PathStep
from src.models import Academic


def _wrap_cell(value: object, max_width: int) -> list[str]:
    """Hücre değerini tek boşluklu hale getirir ve `max_width`'e göre satırlara böler."""
    text = "-" if value is None else (" ".join(str(value).split()) or "-")  # None/boş değerleri "-" yap
    if max_width <= 0 or len(text) <= max_width: return [text]  # Sınır kapalıysa veya metin sığıyorsa bölme
    return textwrap.wrap(text, width=max_width, break_long_words=True, break_on_hyphens=True) or ["-"]


def _render_wrapped_row(cells: list[list[str]], widths: list[int]) -> list[str]:
    """Birden fazla satıra sarılmış bir tablo satırını hizalı metin satırlarına çevirir."""
    # En çok satıra bölünen sütun kadar alt satır üret; kısa sütunları boşlukla doldur
    return [
        " | ".join((cells[c][i] if i < len(cells[c]) else "").ljust(widths[c]) for c in range(len(widths)))
        for i in range(max(len(cell) for cell in cells))
    ]


def format_path(steps: list[PathStep]) -> str:
    """"Ayşe Yılmaz → Machine Learning → John Smith → Robotics → Can Demir" """
    return " → ".join(step.label for step in steps) if steps else ""


def format_academic(academic: Academic, show_areas: bool = False) -> str:
    """"Prof. Dr. Ayşe Yılmaz (Bursa Teknik Üniversitesi)" """
    full_name = f"{academic.title} {academic.name}".strip() if academic.title else academic.name
    base = f"{full_name} ({academic.university})" if academic.university else full_name
    if not show_areas: return base
    areas_text = ", ".join(sorted(academic.areas)) if academic.areas else "-"  # set sırasız olduğu için alfabetik sırala
    return f"{base} — Alanlar: {areas_text}"


def format_table(headers: list[str], rows: list[list], max_col_width: int = 40) -> str:
    """Basit, hizalı ve uzun hücreleri alt satıra saran metin tablosu."""
    if not headers: return ""

    col_count = len(headers)
    wrapped_headers = [_wrap_cell(h, max_col_width) for h in headers]
    # Eksik hücreli satırlarda IndexError olmaması için sütun sayısına göre "" ile tamamla
    wrapped_rows = [[_wrap_cell(row[i] if i < len(row) else "", max_col_width) for i in range(col_count)] for row in rows]
    # Her sütunun genişliğini, başlık ve tüm sarılmış hücre satırlarının en uzunu olarak belirle
    widths = [max(len(line) for line in wrapped_headers[i] + [l for r in wrapped_rows for l in r[i]]) for i in range(col_count)]

    lines = _render_wrapped_row(wrapped_headers, widths) + ["=+=".join("=" * w for w in widths)]
    if not wrapped_rows: return "\n" + "\n".join(lines + ["(kayıt bulunamadı)"])

    row_sep = "-+-".join("-" * w for w in widths)
    has_multiline = any(len(cell) > 1 for row in wrapped_rows for cell in row)  # En az bir satır sarıldıysa ara çizgi koy
    for idx, row in enumerate(wrapped_rows):
        if has_multiline and idx > 0: lines.append(row_sep)
        lines.extend(_render_wrapped_row(row, widths))

    return "\n" + "\n".join(lines)


def print_header(title: str) -> None:
    """Bölüm başlığını ayırıcı çizgilerle ekrana yazdırır."""
    border = "=" * max(len(title) + 4, 40)  # Çerçeve en az 40 karakter, uzun başlıklarda başlık+4
    print(f"\n{border}\n  {title}\n{border}")


def print_error(message: str, suggestions: list[str] | None = None) -> None:
    """Hata mesajı + varsa "Bunu mu demek istediniz?" önerileri."""
    print(f"\n[HATA] {message}")
    if suggestions:
        print("Bunu mu demek istediniz?")
        for item in suggestions: print(f"  - {item}")
