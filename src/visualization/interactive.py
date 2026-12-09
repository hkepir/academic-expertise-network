"""
(BONUS) Etkileşimli graf görünümü (pyvis).

Tarayıcıda açılan, yakınlaştırılabilir ve düğümlerine tıklanabilen HTML ağ
çıktısı üretir (output/interactive/*.html). Düğüm üzerine gelince bağlantı
sayısı veya kenar ağırlığı gibi bilgiler tooltip olarak gösterilir.
"""

from pathlib import Path
import webbrowser

from src.graph.graf_sozlugu import Graph
from src.utils.exceptions import ProjectError
from src.visualization.static_plots import NODE_COLORS


def export_interactive(
    graph: Graph,
    output_path: Path,
    center: str | None = None,
    radius: int = 1,
    open_browser: bool = False,
) -> Path:
    """Grafı (veya `center` verilirse ego alt grafını) etkileşimli pyvis HTML'i olarak kaydeder."""
    try:
        from pyvis.network import Network
    except ImportError as exc:
        raise ProjectError("Etkileşimli graf için 'pyvis' paketi gerekli (pip install pyvis).") from exc

    # 1) Kayıt klasörü (ör. output/interactive) yoksa oluştur
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 2) Merkez düğüm verildiyse yakın çevresini al; tüm graf çok büyükse tarayıcı donmasın diye ilk 120 düğümü seç
    if center is not None:
        target_graph = graph.ego_subgraph(center, radius=radius)
    elif graph.node_count > 120:
        ranked_nodes = sorted(
            graph.nodes(),
            key=lambda node_id: (-graph.degree(node_id), node_id),
        )
        target_graph = graph.subgraph(ranked_nodes[:120])
    else:
        target_graph = graph

    # 3) Pyvis HTML ağ nesnesini oluştur ve fizik yerleşim ayarını ekle
    # cdn_resources="remote": JS/CSS internetten yüklenir; "local" (varsayılan) proje köküne lib/ klasörü kopyalıyordu
    network = Network(height="650px", width="100%", bgcolor="#FFFFFF", font_color="#222222", cdn_resources="remote")
    network.barnes_hut(gravity=-3000, central_gravity=0.3, spring_length=120)

    # 4) Her düğümü türüne göre renklendirip üzerine gelince bilgi gösterecek şekilde ekle
    for node_id in target_graph.nodes():
        label = target_graph.label(node_id)
        degree = target_graph.degree(node_id)
        node_color = NODE_COLORS.get(target_graph.node_type(node_id), "#888888")
        node_size = 28 if node_id == center else 12 + min(degree, 25)
        tooltip = f"{label} | Bağlantı: {degree}"

        network.add_node(
            node_id,
            label=label,
            title=tooltip,
            color=node_color,
            size=node_size,
        )

    # 5) Tüm kenarları ekle (ağırlıklı graflarda çizginin üzerine gelince ağırlığı göster)
    for source_node, target_node, weight in target_graph.edges():
        edge_title = f"Ağırlık: {weight:.3f}" if target_graph.weighted else None
        network.add_edge(source_node, target_node, value=weight, title=edge_title)

    # 6) HTML dosyasını diske yaz; istenirse varsayılan tarayıcıda aç
    network.write_html(str(output_path), notebook=False)
    if open_browser:
        webbrowser.open(output_path.resolve().as_uri())

    return output_path
