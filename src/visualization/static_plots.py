"""
Statik çizimler (NetworkX + Matplotlib).  (Ödev 4.5)

    - draw_full_graph : Tüm ağın genel görünümü, düğüm boyutu dereceye göre
    - draw_ego_graph  : Seçilen akademisyen/alan/üniversitenin yakın çevresi (alt graf)
    - plot_benchmark  : Performans karşılaştırma grafiği
    - plot_top_degrees: En yüksek dereceli düğümlerin çubuk grafiği

Düğüm renkleri türe göre (akademisyen / alan / üniversite) belirlenir.
Çizimler output/figures altına PNG olarak kaydedilir.
"""

from pathlib import Path

from src.analysis.performans import BenchmarkResult
from src.graph.graf_sozlugu import Graph, NodeType

NODE_COLORS: dict[NodeType, str] = {
    NodeType.ACADEMIC: "#4C72B0",
    NodeType.AREA: "#DD8452",
    NodeType.UNIVERSITY: "#55A868",
}


def draw_full_graph(
    graph: Graph,
    output_path: Path,
    max_nodes: int | None = None,
    show_labels: bool = False,
    layout: str = "spring",
) -> Path:
    """Tüm grafı çizer; düğüm boyutu dereceyle orantılıdır.

    Çok büyük graflarda `max_nodes` ile en yüksek dereceli düğümler seçilebilir.
    """
    # TODO: graph.to_networkx() -> nx.spring_layout -> nx.draw_networkx_*
    raise NotImplementedError


def draw_ego_graph(
    graph: Graph,
    center: str,
    output_path: Path,
    radius: int = 1,
    show_weights: bool = True,
) -> Path:
    """`center` düğümünün `radius` komşuluğundaki alt grafı etiketli olarak çizer."""
    # TODO: graph.ego_subgraph(center, radius) -> çiz, merkez düğümü vurgula
    raise NotImplementedError


def draw_path(graph: Graph, path: list[str], output_path: Path) -> Path:
    """(İsteğe bağlı) BFS en kısa yolunu çevresiyle birlikte vurgulayarak çizer."""
    # TODO
    raise NotImplementedError


def plot_benchmark(results: list[BenchmarkResult], output_path: Path) -> Path:
    """n'e karşı çalışma süresi (iki yöntem) çizgi grafiği."""
    # TODO
    raise NotImplementedError


def plot_top_degrees(items: list[tuple[str, float]], title: str, output_path: Path) -> Path:
    """En merkezi düğümlerin yatay çubuk grafiği."""
    # TODO
    raise NotImplementedError
