"""
(BONUS) Etkileşimli graf görünümü (pyvis).

Tarayıcıda açılan, yakınlaştırılabilir ve düğümlerine tıklanabilen HTML ağ
çıktısı üretir (output/interactive/*.html). Düğüm üzerine gelince bağlantı
sayısı veya kenar ağırlığı gibi bilgiler tooltip olarak gösterilir.
"""

import os
from pathlib import Path
import webbrowser

from src.graph.graf_sozlugu import Graph
from src.utils.exceptions import ProjectError
from src.visualization.static_plots import NODE_COLORS

# Tarayıcının donmaması ve ağın okunabilir kalması için üst sınırlar
_MAX_FULL_NODES = 80
_MAX_EGO_NEIGHBORS = 35
_MAX_EDGES = 350


def _open_in_default_browser(file_path: Path) -> None:
    """Üretilen HTML dosyasını işletim sisteminin varsayılan tarayıcısında doğrudan açar."""
    resolved = file_path.resolve()
    try:
        # Windows'ta boşluklu ve Türkçe karakterli yollarda en güvenilir yöntem os.startfile'dır
        if hasattr(os, "startfile"):
            os.startfile(str(resolved))  # type: ignore[attr-defined]
            return
    except OSError:
        pass
    webbrowser.open(resolved.as_uri())


def export_interactive(
    graph: Graph,
    output_path: Path,
    center: str | None = None,
    radius: int = 1,
    open_browser: bool = False,
) -> Path:
    """Grafı (veya `center` verilirse yakın çevresini) tek başına çalışan pyvis HTML'i olarak kaydeder.

    Çalışma şekli:
        1) Benzerlik grafı çok yoğun (100.000+ kenar) olabildiği için tarayıcının kilitlenmesini
           önlemek adına en güçlü bağlantılara sahip düğüm ve kenar alt kümesini seçer.
        2) `cdn_resources="in_line"` kullanarak tüm JavaScript/CSS kodunu tek HTML dosyasına
           gömer; böylece harici `lib/` klasörü hatası olmaz ve çevrimdışı da açılır.
        3) `open_browser=True` ise dosya kaydedildiği anda varsayılan tarayıcıda otomatik açar.
    """
    try:
        from pyvis.network import Network
    except ImportError as exc:
        raise ProjectError("Etkileşimli graf için 'pyvis' paketi gerekli (pip install pyvis).") from exc

    # 1) Kayıt klasörü (ör. output/interactive) yoksa oluştur
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 2) Tarayıcıda akıcı açılması için görüntülenecek düğüm alt kümesini belirle
    if center is not None:
        ego = graph.ego_subgraph(center, radius=radius)
        if ego.node_count > _MAX_EGO_NEIGHBORS + 1:
            # Merkez düğüme en yüksek ağırlıkla (Jaccard) bağlı ilk 35 komşuyu seç
            other_nodes = [n for n in ego.nodes() if n != center]
            other_nodes.sort(
                key=lambda n: (
                    -(ego.weight(center, n) if ego.has_edge(center, n) else 0.0),
                    -ego.degree(n),
                    n,
                )
            )
            target_graph = ego.subgraph([center] + other_nodes[:_MAX_EGO_NEIGHBORS])
        else:
            target_graph = ego
    elif graph.node_count > _MAX_FULL_NODES:
        ranked_nodes = sorted(
            graph.nodes(),
            key=lambda node_id: (-graph.degree(node_id), node_id),
        )
        target_graph = graph.subgraph(ranked_nodes[:_MAX_FULL_NODES])
    else:
        target_graph = graph

    # 3) cdn_resources="in_line" ile dış klasöre veya internete bağımlı olmayan tek parça HTML üret
    network = Network(
        height="700px",
        width="100%",
        bgcolor="#FFFFFF",
        font_color="#222222",
        cdn_resources="in_line",
    )
    network.barnes_hut(gravity=-3500, central_gravity=0.3, spring_length=130)

    # 4) Düğümleri ekle (merkez düğümü farklı renk ve boyutta vurgula)
    for node_id in target_graph.nodes():
        label = target_graph.label(node_id)
        # Orijinal graftaki gerçek bağlantı sayısını tooltip'te göster
        total_degree = graph.degree(node_id) if graph.has_node(node_id) else target_graph.degree(node_id)
        is_center = (node_id == center)
        node_color = "#D62728" if is_center else NODE_COLORS.get(target_graph.node_type(node_id), "#888888")
        node_size = 32 if is_center else 14 + min(target_graph.degree(node_id), 22)
        tooltip = f"{label}\nToplam bağlantı: {total_degree}"

        network.add_node(
            node_id,
            label=label,
            title=tooltip,
            color=node_color,
            size=node_size,
        )

    # 5) Kenarları ağırlığa göre en güçlüden başlayarak ekle (aşırı kenar yumağını sınırla)
    all_edges = list(target_graph.edges())
    all_edges.sort(key=lambda edge: -edge[2])
    if center is not None:
        # Merkez düğümün doğrudan kenarlarının tamamını koru, kalanlardan en güçlüleri ekle
        center_edges = [e for e in all_edges if e[0] == center or e[1] == center]
        other_edges = [e for e in all_edges if e[0] != center and e[1] != center]
        selected_edges = center_edges + other_edges[: max(0, _MAX_EDGES - len(center_edges))]
    else:
        selected_edges = all_edges[:_MAX_EDGES]

    for source_node, target_node, weight in selected_edges:
        edge_title = f"Benzerlik / Ağırlık: {weight:.3f}" if target_graph.weighted else None
        network.add_edge(source_node, target_node, value=weight, title=edge_title)

    # 6) UTF-8 kodlamasıyla diske kaydet ve istenirse tarayıcıda doğrudan aç
    html_content = network.generate_html()
    output_path.write_text(html_content, encoding="utf-8")

    if open_browser:
        _open_in_default_browser(output_path)

    return output_path
