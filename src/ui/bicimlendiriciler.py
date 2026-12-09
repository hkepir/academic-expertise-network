"""
Çıktı biçimlendirme yardımcıları (CLI ve rapor için ortak).

Sorgu sonuçlarının ekrana nasıl yazılacağı burada tanımlanır; böylece
QueryService saf veri döndürür, sunum ayrı kalır.
"""

import os
import sys
import textwrap

from src.analysis.sorgu_sinifi import PathStep
from src.graph.graf_algoritmalari import component_stats
from src.graph.graf_sozlugu import Graph, NodeType
from src.models import Academic

_TYPE_NAMES = {NodeType.ACADEMIC: "Hoca", NodeType.AREA: "Alan", NodeType.UNIVERSITY: "Üniversite"}

# Graf adına göre kenar ağırlığının anlamı (metin görünümünde açıklama satırı için)
_WEIGHT_MEANINGS = {
    "Akademisyen Benzerlik": "iki hocanın alanlarının Jaccard benzerliği (0-1)",
    "Alan": "iki alanda birlikte çalışan hoca sayısı",
    "Üniversite–Alan": "o üniversitede o alanda çalışan hoca sayısı",
}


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


def format_number(value: float) -> str:
    """Türkçe sayı yazımı: 3041 -> '3.041', 0.041 -> '0,041'."""
    if float(value).is_integer():
        return f"{int(value):,}".replace(",", ".")
    return f"{value:.3f}".replace(".", ",")


def format_graph_overview(graph: Graph, top_n: int = 10) -> str:
    """Grafın PNG yerine metin özeti (CLI menü 13).

    Boyut, yoğunluk ve bileşenler; her düğüm türünün en çok bağlantılı `top_n` düğümü;
    ağırlıklı graflarda en güçlü `top_n` bağlantı.
    """
    node_count, edge_count = graph.node_count, graph.edge_count
    density = 2 * edge_count / (node_count * (node_count - 1)) if node_count > 1 else 0.0
    stats = component_stats(graph)
    type_counts = ", ".join(
        f"{format_number(len(graph.nodes(node_type)))} {name.lower()}"
        for node_type, name in _TYPE_NAMES.items()
        if graph.nodes(node_type)
    )
    lines = [
        f"\nDüğüm: {format_number(node_count)} ({type_counts}) | Bağlantı: {format_number(edge_count)}",
        f"Yoğunluk: {format_number(density)} | Bileşen: {stats['component_count']} "
        f"(en büyüğü {format_number(stats['largest_component_size'])} düğüm)",
    ]

    # Her türün en çok bağlantılı düğümleri (ör. Üniversite–Alan grafında hem üniversiteler hem alanlar)
    for node_type, name in _TYPE_NAMES.items():
        typed_nodes = graph.nodes(node_type)
        if not typed_nodes:
            continue
        top = sorted(typed_nodes, key=lambda node_id: (-graph.degree(node_id), graph.label(node_id)))[:top_n]
        lines.append(f"\nEn çok bağlantısı olan {len(top)} {name.lower()}:")
        rows = [[index, graph.label(node_id), graph.degree(node_id)] for index, node_id in enumerate(top, start=1)]
        lines.append(format_table(["#", name, "Bağlantı"], rows))

    # Ağırlıklı graflarda en güçlü bağlantılar
    if graph.weighted and edge_count:
        strongest = sorted(graph.edges(), key=lambda edge: -edge[2])[:top_n]
        meaning = _WEIGHT_MEANINGS.get(graph.name)
        lines.append(f"\nEn güçlü {len(strongest)} bağlantı" + (f" (ağırlık = {meaning}):" if meaning else ":"))
        rows = [[graph.label(u), graph.label(v), format_number(weight)] for u, v, weight in strongest]
        lines.append(format_table(["1. Düğüm", "2. Düğüm", "Ağırlık"], rows))
    return "\n".join(lines)


def format_neighborhood_tree(graph: Graph, center: str, radius: int = 1, unit: str = "") -> str:
    """Bir düğümün yakın çevresini PNG yerine ağaç olarak yazar (CLI menü 13).

    radius=1: en güçlü/en bağlantılı 20 komşu. radius=2: 8 komşu ve her birinin 5 komşusu.
    Gösterilmeyenler "... +N daha" satırıyla belirtilir. `unit` ağırlığın birimidir (ör. "hoca").
    """
    first_limit, second_limit = (20, 0) if radius < 2 else (8, 5)

    def ranked(parent: str, exclude: str | None) -> list[str]:
        # Önce ağırlığı (ör. Jaccard) yüksek, sonra bağlantısı çok olan komşular
        others = [node_id for node_id in graph.neighbors(parent) if node_id != exclude]
        return sorted(others, key=lambda node_id: (-graph.weight(parent, node_id), -graph.degree(node_id), graph.label(node_id)))

    def describe(parent: str, node_id: str, with_degree: bool) -> str:
        parts = [graph.label(node_id)]
        if graph.weighted:
            weight = format_number(graph.weight(parent, node_id))
            parts.append(f"{weight} {unit}" if unit else f"ağırlık {weight}")
        if with_degree:
            parts.append(f"{format_number(graph.degree(node_id))} bağlantı")
        return " · ".join(parts)

    lines = [f"\n{graph.label(center)} · {format_number(graph.degree(center))} bağlantı"]
    first_ring = ranked(center, None)
    shown = first_ring[:first_limit]
    for index, node_id in enumerate(shown):
        is_last = index == len(shown) - 1 and len(first_ring) <= first_limit
        lines.append(f"{'└── ' if is_last else '├── '}{describe(center, node_id, with_degree=True)}")
        if not second_limit:
            continue
        prefix = "    " if is_last else "│   "
        children = ranked(node_id, center)
        for child_index, child in enumerate(children[:second_limit]):
            child_last = child_index == second_limit - 1 or child_index == len(children) - 1
            child_last = child_last and len(children) <= second_limit
            lines.append(f"{prefix}{'└── ' if child_last else '├── '}{describe(node_id, child, with_degree=False)}")
        if len(children) > second_limit:
            lines.append(f"{prefix}└── ... +{len(children) - second_limit} daha")
    if len(first_ring) > first_limit:
        lines.append(f"└── ... +{len(first_ring) - first_limit} daha")
    return "\n".join(lines)


# ------------------------------------------------------------------ #
# Giriş ekranı (python main.py) — yalnızca ASCII çizgi + Türkçe harf: her terminalde hizalı görünür
# ------------------------------------------------------------------ #
_BANNER_ROWS = [  # Her satır: (sol kutu satırları, sol renk), (sağ kutu satırları, sağ renk); renkler ANSI kodu
    (
        (["     _______________", "    (_______________)", "    |    OpenAlex   |", "    | web sayfaları |",
          "    (_______________)", "            VERİ"], "33"),
        (["    (A)-----(Alan)-----(A)", "      \\      /  \\      /", "       \\    /    \\    /",
          "        (Ü)--------(A)", "", "             GRAF"], "36"),
    ),
    (
        (["      .-----.", "     /  ara  \\", "     \\       /", "      '-----'\\\\", "              \\\\",
          "           SORGU"], "32"),
        (["     |               ___", "     |         ___  |   |", "     |   ___  |   | |   |",
          "     |  |   | |   | |   |", "     |__|___|_|___|_|___|___", "           GÖRSEL"], "35"),
    ),
]


def enable_colors() -> bool:
    """Terminal renk destekliyorsa True döner (Windows'ta colorama ile açılır); dosyaya yazılırken renk yok."""
    if not sys.stdout.isatty():
        return False
    try:
        from colorama import just_fix_windows_console
    except ImportError:
        return os.name != "nt"  # colorama yoksa yalnızca Windows dışı terminallerde renk
    just_fix_windows_console()
    return True


def colorize(text: str, code: str, use_color: bool) -> str:
    """Metni ANSI renk koduyla boyar (ör. '33' sarı, '1' kalın, '4' altı çizili); renk kapalıysa aynen döner."""
    return f"\033[{code}m{text}\033[0m" if use_color and code else text


def format_start_banner(stat_lines: list[str], tip: str, use_color: bool = False) -> str:
    """Giriş ekranının çizimini, istatistik satırlarını ve ipucunu tek metin olarak üretir."""
    left_width, right_width = 31, 32
    inner_width = left_width + right_width + 1
    title, subtitle = "  AKADEMİK UZMANLIK AĞI", "BTÜ Python Dönem Projesi  "
    separator = " +" + "-" * left_width + "+" + "-" * right_width + "+"

    lines = [
        " +" + "-" * inner_width + "+",
        " |" + colorize(title, "1", use_color) + " " * (inner_width - len(title) - len(subtitle)) + subtitle + "|",
    ]
    for (left_lines, left_color), (right_lines, right_color) in _BANNER_ROWS:
        lines.append(separator)
        for left, right in zip(left_lines, right_lines):
            # Önce boşlukla hizala, sonra boya: renk kodları sütun genişliğini bozmaz
            lines.append(" |" + colorize(left.ljust(left_width), left_color, use_color)
                         + "|" + colorize(right.ljust(right_width), right_color, use_color) + "|")
    lines.append(separator)

    stat_width = max(len(line) for line in stat_lines)
    lines.append("")
    for index, line in enumerate(stat_lines):
        prefix = "        =[ " if index == 0 else " + -- --=[ "
        lines.append(prefix + colorize(line.ljust(stat_width), "33" if index == 0 else "", use_color) + " ]")
    lines.append("")
    lines.append(" " + colorize("İpucu:", "32", use_color) + " " + tip)
    return "\n".join(lines)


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
