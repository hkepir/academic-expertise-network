"""
Statik çizimler (NetworkX + Matplotlib).  (Ödev 4.5)

    - draw_full_graph : Tüm ağın genel görünümü, düğüm boyutu dereceye göre
    - draw_ego_graph  : Seçilen akademisyen/alan/üniversitenin yakın çevresi (alt graf)
    - plot_benchmark  : Performans karşılaştırma grafiği
    - plot_top_degrees: En yüksek dereceli düğümlerin çubuk grafiği

Düğüm renkleri türe göre (akademisyen / alan / üniversite) belirlenir.
Çizimler output/figures altına PNG olarak kaydedilir.
"""

import math
from itertools import zip_longest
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


# İsimlerin arkasına konan yarı saydam beyaz kutu (yazı çizgilerin üstünde de okunur)
_LABEL_BOX = {"facecolor": "white", "edgecolor": "none", "alpha": 0.75, "pad": 0.6}

# Kalabalık çizimlerde adı yazılacak en çok bağlantılı düğüm sayısı
_LABEL_TOP = 15


def _spring_positions(networkx_graph: nx.Graph, k: float | None = None) -> dict:
    """Düğüm konumlarını hesaplar; ağırlık yerleşimi etkilemez.

    - weight=None: güçlü kenarlar (ör. 30 ortak hoca) düğümleri merkeze yığıp üst üste bindiriyordu.
    - 500+ düğüm: NetworkX bu boyutta spring_layout için scipy ister (projede yok); yalnızca
      numpy kullanan ForceAtlas2 yerleşimine geçilir.
    """
    node_count = networkx_graph.number_of_nodes()
    if node_count >= 500:
        # strong_gravity: düğümleri dengeli bir daireye yayar; merkez düğümler (ör. AI alanı) seçilebilir kalır
        return nx.forceatlas2_layout(networkx_graph, seed=42, scaling_ratio=10, strong_gravity=True)
    if k is None:
        k = 2.0 / math.sqrt(max(node_count, 1))  # Düğüm sayısı arttıkça aralık daralır, tuvale sığar
    return nx.spring_layout(networkx_graph, seed=42, k=k, weight=None, iterations=150)


def _compute_layout(networkx_graph: nx.Graph, layout: str) -> dict:
    """Seçilen yerleşim algoritmasına göre her düğümün (x, y) koordinatını hesaplar."""
    chosen_layout = layout.strip().lower()
    if chosen_layout == "kamada_kawai":
        return nx.kamada_kawai_layout(networkx_graph)
    if chosen_layout == "circular":
        return nx.circular_layout(networkx_graph)
    # Varsayılan: Yaylı yerleşim (seed=42 sayesinde her çalıştırmada aynı düzen çıkar)
    return _spring_positions(networkx_graph)


def _scaled_sizes(values: list[float], low: float = 60, high: float = 700) -> list[float]:
    """Dereceleri sabit bir boyut aralığına yayar; en büyük düğüm bile tuvali kaplamaz."""
    lowest, highest = min(values), max(values)
    span = (highest - lowest) or 1
    return [low + (value - lowest) / span * (high - low) for value in values]


def _strongest_edges(graph: Graph, per_node: int = 3) -> set[tuple[str, str]]:
    """Her düğümün en güçlü `per_node` kenarını seçer (yoğun ağırlıklı graflarda kenar yumağını önler)."""
    keep: set[tuple[str, str]] = set()
    for node_id in graph.nodes():
        strongest = sorted(graph.neighbors(node_id), key=lambda other: (-graph.weight(node_id, other), other))
        keep.update(tuple(sorted((node_id, other))) for other in strongest[:per_node])
    return keep


def _short_label(text: str) -> str:
    """Çizimde yer kaplamasın diye 'Bursa Teknik Üniversitesi' -> 'Bursa Teknik' (renk zaten türü gösterir)."""
    return text.removesuffix(" Üniversitesi")


def _choose_labels(
    graph: Graph, node_list: list[str], positions: dict, figure_size: tuple[float, float], first: str | None = None
) -> dict[str, str]:
    """Adı yazılacak en fazla 15 düğümü seçer; birbirinin üstüne binecek yazıları atlar.

    - `first` (ör. alt grafın merkezi) verilirse onun adı her zaman yazılır.
    - Sonra en çok bağlantılı düğümler denenir; birden fazla düğüm türü varsa türler sırayla
      (ör. üniversite, alan, üniversite, alan...) gelir, böylece hepsi tek türden olmaz.
    - Bir yazı daha önce yerleştirilmiş bir yazıyla çakışacaksa atlanır.
    """
    groups: dict[NodeType, list[str]] = {}
    for node_id in sorted(node_list, key=lambda node_id: (-graph.degree(node_id), node_id)):
        if node_id != first:
            groups.setdefault(graph.node_type(node_id), []).append(node_id)
    candidates = [node_id for batch in zip_longest(*groups.values()) for node_id in batch if node_id is not None]
    if first is not None:
        candidates.insert(0, first)

    # Yazı boyutunu grafın koordinat birimine çevir (8 punto + kutu payı: inç başına ~11 karakter, ~3,5 satır;
    # başlık ve kenar boşlukları tuvalden yer yediği için cömert tahmin)
    xs = [x for x, _ in positions.values()]
    ys = [y for _, y in positions.values()]
    char_width = ((max(xs) - min(xs)) or 1.0) / (figure_size[0] * 11)
    line_height = ((max(ys) - min(ys)) or 1.0) / (figure_size[1] * 3.5)

    chosen: dict[str, str] = {}
    placed: list[tuple[float, float, float]] = []  # (x, y, yazının yarı genişliği)
    for node_id in candidates:
        text = _short_label(graph.label(node_id))
        x, y = positions[node_id]
        half_width = len(text) * char_width / 2
        if all(abs(x - px) >= half_width + ph or abs(y - py) >= line_height for px, py, ph in placed):
            chosen[node_id] = text
            placed.append((x, y, half_width))
            if len(chosen) == _LABEL_TOP:
                break
    return chosen


def _format_weight(weight: float) -> str:
    """Tam sayı ağırlıkları (ör. ortak hoca sayısı) '3', ondalıklıları (Jaccard) '0.42' biçiminde yazar."""
    return f"{weight:.0f}" if float(weight).is_integer() else f"{weight:.2f}"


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

    Okunabilirlik için:
        - `max_nodes` verilirse en çok bağlantısı olan düğümler çizilir.
        - Daire boyutları 60-700 aralığına sığdırılır (büyük düğümler tuvali kaplamaz).
        - Ağırlıklı graflarda her düğümün yalnızca en güçlü 3 kenarı çizilir; kalınlık ağırlığı gösterir.
        - En çok bağlantılı 15 düğümün adı yazılır (`show_labels=True` ise hepsinin).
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
    if target_graph.weighted:
        # Yoğun ağırlıklı graflarda (ör. Benzerlik: 109.400 kenar) her düğümün en güçlü 3 kenarını bırak
        keep = _strongest_edges(target_graph)
        networkx_graph.remove_edges_from(
            [(u, v) for u, v in list(networkx_graph.edges()) if tuple(sorted((u, v))) not in keep]
        )
    figure, axes = plt.subplots(figsize=(13, 10))

    if networkx_graph.number_of_nodes() == 0:
        axes.text(0.5, 0.5, "Çizilecek düğüm yok", ha="center", va="center", fontsize=12)
        axes.axis("off")
        figure.savefig(output_path, dpi=150, bbox_inches="tight")
        plt.close(figure)
        return output_path

    # 4) Her düğümün ekrandaki konumunu, tür rengini ve derecesine göre (sınırlı) boyutunu belirle
    positions = _compute_layout(networkx_graph, layout)
    node_list = list(networkx_graph.nodes())
    node_colors = [NODE_COLORS.get(target_graph.node_type(node_id), "#888888") for node_id in node_list]
    node_sizes = _scaled_sizes([graph.degree(node_id) for node_id in node_list])

    # 5) Önce kenar çizgilerini (ağırlıklıysa kalınlık = ağırlık), ardından düğüm yuvarlaklarını çiz
    edge_widths: float | list[float] = 0.6
    if target_graph.weighted and networkx_graph.number_of_edges() > 0:
        weights = [data.get("weight", 1.0) for _, _, data in networkx_graph.edges(data=True)]
        edge_widths = _scaled_sizes(weights, low=0.4, high=3.4)
    nx.draw_networkx_edges(networkx_graph, positions, ax=axes, alpha=0.35, edge_color="#888888", width=edge_widths)
    nx.draw_networkx_nodes(
        networkx_graph,
        positions,
        ax=axes,
        nodelist=node_list,
        node_color=node_colors,
        node_size=node_sizes,
        edgecolors="white",
        linewidths=0.8,
        alpha=0.95,
    )

    # İsimler: hepsi yazılırsa üst üste biner; varsayılan olarak çakışmayan en çok bağlantılı 15 düğüm
    if show_labels:
        node_labels = {node_id: target_graph.label(node_id) for node_id in node_list}
    else:
        node_labels = _choose_labels(graph, node_list, positions, figure.get_size_inches())
    nx.draw_networkx_labels(
        networkx_graph, positions, labels=node_labels, ax=axes, font_size=8, bbox=_LABEL_BOX, clip_on=False
    )

    # 6) Renk açıklamasını ve başlığı ekleyip PNG olarak kaydet
    _add_legend(axes, target_graph)
    if target_graph.node_count < graph.node_count:
        title = f"{graph.name} — en çok bağlantılı {target_graph.node_count} / {graph.node_count} düğüm"
    else:
        title = f"{graph.name} ({graph.node_count} düğüm, {graph.edge_count} kenar)"
    if target_graph.weighted:
        title += "\nHer düğümün en güçlü 3 bağlantısı çizildi (kalın çizgi = güçlü bağlantı)"
    axes.set_title(title)
    axes.axis("off")
    figure.savefig(output_path, dpi=130, bbox_inches="tight")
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
    # Küçük çevrede geniş aralık (k=0.8); kalabalık çevrede (ör. AI alanı 2 adım) tuvale sığacak aralık
    positions = _spring_positions(networkx_graph, k=0.8 if networkx_graph.number_of_nodes() <= 30 else None)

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

    # Kalabalık alt graflarda yazılar üst üste binmesin: merkez + çakışmayan en çok bağlantılı düğümlerin adı
    if len(node_list) > 30:
        node_labels = _choose_labels(graph, node_list, positions, figure.get_size_inches(), first=center)
    else:
        node_labels = {node_id: _short_label(subgraph.label(node_id)) for node_id in node_list}
    nx.draw_networkx_labels(
        networkx_graph, positions, labels=node_labels, ax=axes, font_size=8, bbox=_LABEL_BOX, clip_on=False
    )

    # 4) Graf ağırlıklıysa (ör. Jaccard veya hoca sayısı) kenarların üzerine ağırlık değerini yaz (kalabalıkta yazma)
    edge_count = networkx_graph.number_of_edges()
    if show_weights and subgraph.weighted and 0 < edge_count <= 40:
        edge_labels = {
            (source_node, target_node): _format_weight(edge_data.get("weight", 1.0))
            for source_node, target_node, edge_data in networkx_graph.edges(data=True)
        }
        nx.draw_networkx_edge_labels(networkx_graph, positions, edge_labels=edge_labels, ax=axes, font_size=7)

    _add_legend(axes, subgraph)
    title = subgraph.name
    if len(node_list) > 30:
        title += f"\n{len(node_list)} düğüm; merkezin ve en çok bağlantılı düğümlerin adı yazıldı"
    axes.set_title(title)
    axes.axis("off")
    figure.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return output_path


def draw_path(graph: Graph, path: list[str], output_path: Path, neighbors_per_node: int = 6) -> Path:
    """BFS ile bulunan en kısa yolu (Hoca → Alan → Hoca) soldan sağa düz bir çizgide, kalın kırmızıyla çizer.

    Yol üzerindeki her düğümün yalnızca en çok bağlantılı `neighbors_per_node` komşusu bağlam için
    gösterilir (ör. "Artificial Intelligence" alanının 309 hocasının hepsi değil).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not path:
        raise ValueError("Çizilecek yol boş olamaz.")

    # 1) Yol düğümleri + her birinin en çok bağlantılı birkaç komşusundan alt graf oluştur
    visible_nodes: list[str] = list(path)
    for node_id in path:
        if graph.has_node(node_id):
            extra = sorted(
                (other for other in graph.neighbors(node_id) if other not in visible_nodes),
                key=lambda other: (-graph.degree(other), other),
            )
            visible_nodes.extend(extra[:neighbors_per_node])

    subgraph = graph.subgraph(visible_nodes)
    networkx_graph = subgraph.to_networkx()
    figure, axes = plt.subplots(figsize=(13, 7))
    # Yol düğümleri yatay bir çizgiye sabitlenir; komşular etraflarına yerleşir
    fixed_positions = {node_id: (index * 2.0, 0.0) for index, node_id in enumerate(path)}
    positions = nx.spring_layout(
        networkx_graph, pos=fixed_positions, fixed=list(path), seed=42, k=0.9, weight=None, iterations=200
    )

    # 2) Yol üzerindeki kenarları ve normal arka plan kenarlarını birbirinden ayır
    path_edges = {(path[index], path[index + 1]) for index in range(len(path) - 1)}
    path_edges.update({(target_node, source_node) for source_node, target_node in path_edges})
    path_node_set = set(path)

    background_edges = [(u, v) for u, v in networkx_graph.edges() if (u, v) not in path_edges]
    highlighted_edges = [(u, v) for u, v in networkx_graph.edges() if (u, v) in path_edges]

    # 3) Önce soluk arka plan kenarlarını, üstüne kalın kırmızı yol kenarlarını çiz
    nx.draw_networkx_edges(networkx_graph, positions, edgelist=background_edges, ax=axes, alpha=0.25, edge_color="#999999")
    nx.draw_networkx_edges(networkx_graph, positions, edgelist=highlighted_edges, ax=axes, width=3.5, edge_color="#D62728")

    # 4) Yol düğümlerini büyük çiz; komşuların adını küçük gri, yol düğümlerinin adını kalın ve kutulu yaz
    node_list = list(networkx_graph.nodes())
    node_colors = [NODE_COLORS.get(subgraph.node_type(node_id), "#888888") for node_id in node_list]
    node_sizes = [700 if node_id in path_node_set else 140 for node_id in node_list]
    nx.draw_networkx_nodes(
        networkx_graph, positions, nodelist=node_list, node_color=node_colors, node_size=node_sizes,
        edgecolors="white", ax=axes,
    )

    # Yazılar dairenin üstüne değil hemen üstüne (yukarısına) konur; kenarda kesilmesin diye clip_on=False
    y_span = (max(y for _, y in positions.values()) - min(y for _, y in positions.values())) or 1.0
    other_positions = {node_id: (x, y + 0.03 * y_span) for node_id, (x, y) in positions.items()}
    other_labels = {node_id: subgraph.label(node_id) for node_id in node_list if node_id not in path_node_set}
    nx.draw_networkx_labels(
        networkx_graph, other_positions, labels=other_labels, ax=axes, font_size=6.5, font_color="#555555",
        verticalalignment="bottom", clip_on=False,
    )
    path_positions = {node_id: (x, y + 0.06 * y_span) for node_id, (x, y) in positions.items()}
    path_labels = {node_id: subgraph.label(node_id) for node_id in path}
    nx.draw_networkx_labels(
        networkx_graph, path_positions, labels=path_labels, ax=axes, font_size=10, font_weight="bold",
        bbox=_LABEL_BOX, verticalalignment="bottom", clip_on=False,
    )

    _add_legend(axes, subgraph)
    axes.set_title(f"En Kısa Bağlantı Yolu ({len(path) - 1} adım)")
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
