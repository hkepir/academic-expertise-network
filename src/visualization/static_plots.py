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

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx

from src.analysis.performans import BenchmarkResult
from src.graph.graf_sozlugu import Graph, NodeType

# Her düğüm türünün grafikte görüneceği sabit renk kodu
NODE_COLORS: dict[NodeType, str] = {
    NodeType.ACADEMIC: "#4C72B0",    # Mavi
    NodeType.AREA: "#DD8452",        # Turuncu
    NodeType.UNIVERSITY: "#55A868",  # Yeşil
}

# Sağ köşedeki renk açıklamasında (legend) görünecek Türkçe isimler
_NODE_TYPE_LABELS: dict[NodeType, str] = {
    NodeType.ACADEMIC: "Akademisyen",
    NodeType.AREA: "Çalışma Alanı",
    NodeType.UNIVERSITY: "Üniversite",
}


def _compute_layout(networkx_graph: nx.Graph, layout: str) -> dict:
    """Seçilen yerleşim algoritmasına göre her düğümün (x, y) koordinatını hesaplar."""
    chosen_layout = layout.strip().lower()
    if chosen_layout == "kamada_kawai":
        return nx.kamada_kawai_layout(networkx_graph)
    if chosen_layout == "circular":
        return nx.circular_layout(networkx_graph)
    # Varsayılan: Yaylı yerleşim (seed=42 sayesinde her çalıştırmada aynı düzen çıkar)
    return nx.spring_layout(networkx_graph, seed=42, k=0.6)


def _add_legend(axes: plt.Axes, graph: Graph) -> None:
    """Grafikte gerçekten bulunan düğüm türleri için sağ üst köşeye renk açıklaması ekler."""
    present_types = {graph.node_type(node_id) for node_id in graph.nodes()}
    legend_items: list[Line2D] = []

    for node_type in NodeType:
        if node_type in present_types:
            legend_item = Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                label=_NODE_TYPE_LABELS.get(node_type, node_type.value),
                markerfacecolor=NODE_COLORS.get(node_type, "#888888"),
                markersize=9,
            )
            legend_items.append(legend_item)

    if legend_items:
        axes.legend(handles=legend_items, loc="upper right", frameon=True)


def draw_full_graph(
    graph: Graph,
    output_path: Path,
    max_nodes: int | None = None,
    show_labels: bool = False,
    layout: str = "spring",
) -> Path:
    """Tüm grafı PNG olarak çizer; düğüm boyutu bağlantı sayısı (derece) ile orantılıdır.

    Çok büyük graflarda `max_nodes` ile en yüksek dereceli düğümler seçilerek
    alt graf çizilir; böylece görsel okunabilir kalır.
    """
    # 1) Kayıt klasörü (ör. output/figures) henüz yoksa oluştur
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 2) Çok büyük graflarda en çok bağlantısı olan ilk `max_nodes` düğümü seç
    target_graph = graph
    if max_nodes is not None and max_nodes > 0 and graph.node_count > max_nodes:
        ranked_nodes = sorted(
            graph.nodes(),
            key=lambda node_id: (-graph.degree(node_id), node_id),
        )
        target_graph = graph.subgraph(ranked_nodes[:max_nodes])

    # 3) Kendi Graph nesnemizi çizim kütüphanesi NetworkX formatına çevir ve tuvali aç
    networkx_graph = target_graph.to_networkx()
    figure, axes = plt.subplots(figsize=(12, 9))

    if networkx_graph.number_of_nodes() == 0:
        axes.text(0.5, 0.5, "Çizilecek düğüm yok", ha="center", va="center", fontsize=12)
        axes.axis("off")
        figure.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return output_path

    # 4) Her düğümün ekrandaki konumunu, tür rengini ve derecesine göre boyutunu belirle
    positions = _compute_layout(networkx_graph, layout)
    node_list = list(networkx_graph.nodes())
    node_colors = [NODE_COLORS.get(target_graph.node_type(node_id), "#888888") for node_id in node_list]
    node_sizes = [80 + target_graph.degree(node_id) * 25 for node_id in node_list]

    # 5) Önce kenar çizgilerini, ardından düğüm yuvarlaklarını çiz
    nx.draw_networkx_edges(networkx_graph, positions, ax=axes, alpha=0.25, edge_color="#888888", width=0.8)
    nx.draw_networkx_nodes(
        networkx_graph,
        positions,
        ax=axes,
        nodelist=node_list,
        node_color=node_colors,
        node_size=node_sizes,
        alpha=0.9,
    )

    if show_labels:
        node_labels = {node_id: target_graph.label(node_id) for node_id in node_list}
        nx.draw_networkx_labels(networkx_graph, positions, labels=node_labels, ax=axes, font_size=7)

    # 6) Renk açıklamasını ve başlığı ekleyip PNG olarak kaydet
    _add_legend(axes, target_graph)
    axes.set_title(f"{target_graph.name} ({target_graph.node_count} düğüm, {target_graph.edge_count} kenar)")
    axes.axis("off")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path


def draw_ego_graph(
    graph: Graph,
    center: str,
    output_path: Path,
    radius: int = 1,
    show_weights: bool = True,
) -> Path:
    """Seçtiğin tek bir akademisyenin, alanın veya üniversitenin 1–2 adım yakınındaki komşularını kesip çıkarır.
       Seçilen merkez düğümü büyük ve kalın çerçeveli çizer, tüm düğümlerin üzerine isimlerini yazar (ağırlıklı grafsa çizgilerin üzerine benzerlik skorunu da ekler)."""
    # 1) Klasörü hazırla ve merkez düğümün yakın çevresini alt graf olarak kesip al
    output_path.parent.mkdir(parents=True, exist_ok=True)
    subgraph = graph.ego_subgraph(center, radius=radius)
    networkx_graph = subgraph.to_networkx()

    figure, axes = plt.subplots(figsize=(10, 8))
    positions = nx.spring_layout(networkx_graph, seed=42, k=0.8)

    # 2) Merkez düğümü belirgin ama abartısız çiz; yüksek dereceli düğümlerin aşırı şişmesini sınırla
    node_list = list(networkx_graph.nodes())
    node_colors = [NODE_COLORS.get(subgraph.node_type(node_id), "#888888") for node_id in node_list]
    node_sizes = [320 if node_id == center else min(220, 70 + subgraph.degree(node_id) * 8) for node_id in node_list]
    border_widths = [2.2 if node_id == center else 0.8 for node_id in node_list]

    # 3) Kenarları, düğümleri ve düğüm üzerindeki okunabilir isim etiketlerini çiz
    nx.draw_networkx_edges(networkx_graph, positions, ax=axes, alpha=0.45, edge_color="#666666", width=1.2)
    nx.draw_networkx_nodes(
        networkx_graph,
        positions,
        ax=axes,
        nodelist=node_list,
        node_color=node_colors,
        node_size=node_sizes,
        edgecolors="#111111",
        linewidths=border_widths,
    )

    # Kalabalık alt graflarda dairelerin üstünü yazıyla kapatma; yalnızca merkez düğümün adını göster
    node_labels = (
        {center: subgraph.label(center)}
        if len(node_list) > 30 and center in networkx_graph
        else {node_id: subgraph.label(node_id) for node_id in node_list}
    )
    nx.draw_networkx_labels(networkx_graph, positions, labels=node_labels, ax=axes, font_size=8)

    # 4) Graf ağırlıklıysa (ör. Jaccard veya hoca sayısı) kenarların üzerine ağırlık değerini yaz
    if show_weights and subgraph.weighted and networkx_graph.number_of_edges() > 0:
        edge_labels = {
            (source_node, target_node): f"{edge_data.get('weight', 1.0):.2f}"
            for source_node, target_node, edge_data in networkx_graph.edges(data=True)
        }
        nx.draw_networkx_edge_labels(networkx_graph, positions, edge_labels=edge_labels, ax=axes, font_size=7)

    _add_legend(axes, subgraph)
    axes.set_title(subgraph.name)
    axes.axis("off")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path


def draw_path(graph: Graph, path: list[str], output_path: Path) -> Path:
    """BFS ile iki akademisyen arasında bulunan en kısa yolu (Hoca → Alan → Hoca) çevre komşularıyla birlikte çizer ve o yolu kalın kırmızı çizgiyle vurgular."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not path:
        raise ValueError("Çizilecek yol boş olamaz.")

    # 1) Yol üzerindeki düğümleri ve 1 adım komşularını kapsayan alt grafı oluştur
    visible_nodes: set[str] = set(path)
    for node_id in path:
        if graph.has_node(node_id):
            visible_nodes.update(graph.neighbors(node_id))

    subgraph = graph.subgraph(visible_nodes)
    networkx_graph = subgraph.to_networkx()
    figure, axes = plt.subplots(figsize=(11, 8))
    positions = nx.spring_layout(networkx_graph, seed=42, k=0.7)

    # 2) Yol üzerindeki kenarları ve normal arka plan kenarlarını birbirinden ayır
    path_edges = {(path[index], path[index + 1]) for index in range(len(path) - 1)}
    path_edges.update({(target_node, source_node) for source_node, target_node in path_edges})
    path_node_set = set(path)

    background_edges = [(u, v) for u, v in networkx_graph.edges() if (u, v) not in path_edges]
    highlighted_edges = [(u, v) for u, v in networkx_graph.edges() if (u, v) in path_edges]

    # 3) Önce soluk arka plan kenarlarını, üstüne kalın kırmızı yol kenarlarını çiz
    nx.draw_networkx_edges(networkx_graph, positions, edgelist=background_edges, ax=axes, alpha=0.2, edge_color="#999999")
    nx.draw_networkx_edges(networkx_graph, positions, edgelist=highlighted_edges, ax=axes, width=2.8, edge_color="#D62728")

    # 4) Yol üzerindeki düğümleri büyük çiz ve yalnızca onların isimlerini yaz
    node_list = list(networkx_graph.nodes())
    node_colors = [NODE_COLORS.get(subgraph.node_type(node_id), "#888888") for node_id in node_list]
    node_sizes = [550 if node_id in path_node_set else 180 for node_id in node_list]
    nx.draw_networkx_nodes(
        networkx_graph, positions, nodelist=node_list, node_color=node_colors, node_size=node_sizes, ax=axes
    )

    path_labels = {node_id: subgraph.label(node_id) for node_id in node_list if node_id in path_node_set}
    nx.draw_networkx_labels(networkx_graph, positions, labels=path_labels, ax=axes, font_size=9, font_weight="bold")

    _add_legend(axes, subgraph)
    axes.set_title("En Kısa Bağlantı Yolu")
    axes.axis("off")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path


def plot_benchmark(results: list[BenchmarkResult], output_path: Path) -> Path:
    """Akademisyen sayısına karşı Brute Force ve Inverted Index çalışma sürelerini çizgi grafiği yapar."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots(figsize=(9, 5))

    if not results:
        axes.text(0.5, 0.5, "Ölçüm verisi yok", ha="center", va="center")
        axes.axis("off")
        figure.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return output_path

    # 1) X ekseni için akademisyen sayılarını, Y ekseni için iki yöntemin sürelerini ayır
    academic_counts = [result.n_academics for result in results]
    brute_force_times = [result.brute_force_seconds for result in results]
    inverted_index_times = [result.inverted_index_seconds for result in results]

    # 2) İki yöntemi farklı renk ve işaretçilerle çiz
    axes.plot(academic_counts, brute_force_times, marker="o", linewidth=2, label="Brute Force O(n²)", color="#D62728")
    axes.plot(academic_counts, inverted_index_times, marker="s", linewidth=2, label="Inverted Index", color="#2CA02C")

    # 3) Başlık, eksen isimleri, ızgara çizgileri ve açıklamayı ekleyip kaydet
    axes.set_title("Benzerlik Hesaplama Performans Karşılaştırması")
    axes.set_xlabel("Akademisyen Sayısı")
    axes.set_ylabel("Çalışma Süresi (sn)")
    axes.grid(True, linestyle="--", alpha=0.4)
    axes.legend()

    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path


def plot_top_degrees(items: list[tuple[str, float]], title: str, output_path: Path) -> Path:
    """En popüler çalışma alanlarını veya en çok alanda çalışan hocaları yatay çubuk grafiği (barh) olarak çizer."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots(figsize=(10, max(4, len(items) * 0.45)))

    if not items:
        axes.text(0.5, 0.5, "Gösterilecek kayıt yok", ha="center", va="center")
        axes.axis("off")
        figure.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return output_path

    # 1) (etiket, derece) çiftlerini iki ayrı listeye böl
    labels = [label for label, _ in items]
    degree_values = [degree_value for _, degree_value in items]

    # 2) Yatay çubukları çiz ve en yüksek çubuk en üstte duracak şekilde Y eksenini ters çevir
    axes.barh(labels, degree_values, color="#4C72B0")
    axes.invert_yaxis()
    axes.set_title(title)
    axes.set_xlabel("Derece / Bağlantı Sayısı")
    axes.grid(axis="x", linestyle="--", alpha=0.4)

    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path
