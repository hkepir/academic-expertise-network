"""
(BONUS) Etkileşimli graf görünümü (pyvis).

Tarayıcıda açılan, yakınlaştırılabilir, koyu temalı HTML ağ çıktısı üretir
(output/interactive/*.html). Sağdaki arama kutulu isim listesinden bir isme (veya
bir daireye) tıklanınca o düğüm ve bağlantıları parlar, diğerleri soluklaşır.
Panelin altında kaç düğümün ve bağlantının gösterildiği yazar.
"""

import os
import re
from pathlib import Path
import webbrowser

from src.graph.graf_olusturucu import university_node
from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import ProjectError
from src.visualization.static_plots import NODE_COLORS

# Tarayıcının donmaması için varsayılan üst sınırlar (Akademisyen–Alan grafının tamamı, 3.500 kenar, sığar)
_DEFAULT_MAX_NODES = 500
_DEFAULT_MAX_EDGES = 4000

# Panelin altındaki bilgi yazısında kullanılan Türkçe tür adları
_TYPE_NAMES: dict[NodeType, str] = {
    NodeType.ACADEMIC: "Hoca",
    NodeType.AREA: "Alan",
    NodeType.UNIVERSITY: "Üniversite",
}

# pyvis sayfasına eklenen koyu tema + sağ yan panel (renk açıklaması, arama, isim listesi, bilgi yazısı)
# ve listeden/daireden tıklanınca o düğümü ve bağlantılarını parlatan JavaScript
_SIDE_PANEL_HTML = """
<style>
  center { display: none !important; }
  html, body {
    margin: 0 !important; padding: 0 !important; height: 650px; overflow: hidden;
    background: #0F1117 !important; color: #F3F4F6; font-family: 'Segoe UI', system-ui, sans-serif;
  }
  body { display: flex; flex-direction: row; }
  .card {
    flex: 1; min-width: 0; width: auto !important; margin: 0 !important;
    border: none !important; background: #0F1117 !important;
  }
  #mynetwork {
    width: 100% !important; height: 650px !important; float: none !important;
    background-color: #0F1117 !important; border: 1px solid #262A36 !important;
    border-radius: 8px 0 0 8px; box-sizing: border-box;
  }
  #loadingBar { background-color: rgba(15, 17, 23, 0.78) !important; }
  #side-panel {
    width: 295px; height: 650px; background: #161922; border: 1px solid #262A36;
    border-left: none; border-radius: 0 8px 8px 0; display: flex; flex-direction: column;
    box-sizing: border-box; user-select: none;
  }
  .sp-head { padding: 10px 12px 8px; border-bottom: 1px solid #262A36; }
  .sp-legend { display: flex; gap: 10px; font-size: 11px; color: #9CA3AF; margin-bottom: 8px; flex-wrap: wrap; }
  .sp-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; }
  .sp-controls { display: flex; gap: 6px; }
  #sp-search {
    flex: 1; min-width: 0; padding: 6px 8px; border-radius: 6px; border: 1px solid #2E3344;
    background: #0F1117; color: #F3F4F6; font-size: 12px; outline: none;
  }
  #sp-search:focus { border-color: #D8B4FE; }
  #sp-reset {
    padding: 6px 9px; border-radius: 6px; border: 1px solid #2E3344; background: #1F2430;
    color: #D8B4FE; font-size: 11px; cursor: pointer; display: none; white-space: nowrap;
  }
  #sp-reset:hover { background: #2A3042; }
  .sp-status { padding: 5px 12px; font-size: 11px; color: #9CA3AF; border-bottom: 1px solid #202432; }
  #sp-list { flex: 1; overflow-y: auto; padding: 4px 6px; }
  .sp-item {
    display: flex; align-items: center; gap: 8px; padding: 6px 8px; margin: 2px 0;
    border-radius: 6px; font-size: 12.5px; color: #D1D5DB; cursor: pointer;
    border: 1px solid transparent; transition: background 0.12s;
  }
  .sp-item:hover { background: #222736; color: #FFFFFF; }
  .sp-item.active {
    background: rgba(216, 180, 254, 0.16); border-color: #D8B4FE; color: #FFFFFF; font-weight: 600;
  }
  .sp-item.neighbor { background: rgba(255, 255, 255, 0.05); color: #F3F4F6; }
  .sp-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sp-deg { font-size: 10.5px; color: #6B7280; }
  .sp-footer { padding: 8px 12px; border-top: 1px solid #262A36; font-size: 11px; color: #9CA3AF; line-height: 1.55; }
  .sp-footer b { color: #E5E7EB; font-weight: 600; }
</style>

<div id="side-panel">
  <div class="sp-head">
    <div class="sp-legend">
      <span><i class="sp-dot" style="background:#4C72B0"></i>Akademisyen</span>
      <span><i class="sp-dot" style="background:#DD8452"></i>Alan</span>
      <span><i class="sp-dot" style="background:#55A868"></i>Üniversite</span>
    </div>
    <div class="sp-controls">
      <input id="sp-search" type="text" placeholder="Listede isim ara..." />
      <button id="sp-reset" type="button">Tümü</button>
    </div>
  </div>
  <div id="sp-status" class="sp-status">Bir isme tıklayarak bağlantılarını parlatın</div>
  <div id="sp-list"></div>
  <div class="sp-footer">__OZET__</div>
</div>

<script>
(function initSidePanel() {
  if (typeof nodes === "undefined" || typeof edges === "undefined" || typeof network === "undefined") return;

  const listEl = document.getElementById("sp-list");
  const searchEl = document.getElementById("sp-search");
  const resetEl = document.getElementById("sp-reset");
  const statusEl = document.getElementById("sp-status");
  let activeId = null;

  // Liste sırası: merkez (★) -> hocalar -> alanlar -> üniversiteler, her grup kendi içinde alfabetik
  const typeOrder = { academic: 1, area: 2, university: 3 };
  const allItems = nodes.get().slice().sort((a, b) => {
    if (a.is_center !== b.is_center) return a.is_center ? -1 : 1;
    const ta = typeOrder[a.node_type] || 9, tb = typeOrder[b.node_type] || 9;
    if (ta !== tb) return ta - tb;
    return (a.full_label || "").localeCompare(b.full_label || "", "tr");
  });

  const rowMap = {};
  allItems.forEach((n) => {
    const row = document.createElement("div");
    row.className = "sp-item";
    row.dataset.search = (n.full_label || "").toLocaleLowerCase("tr-TR");
    row.innerHTML =
      '<span class="sp-dot" style="background:' + n.base_color + ';flex-shrink:0"></span>' +
      '<span class="sp-name" title="' + (n.full_label || "") + '">' + (n.is_center ? "★ " : "") + (n.full_label || n.id) + "</span>" +
      '<span class="sp-deg">' + (n.deg_count || 0) + "</span>";
    row.addEventListener("click", () => toggleNode(n.id, true));
    listEl.appendChild(row);
    rowMap[n.id] = row;
  });

  function resetHighlight(refit) {
    activeId = null;
    resetEl.style.display = "none";
    statusEl.textContent = "Bir isme tıklayarak bağlantılarını parlatın (" + allItems.length + " düğüm)";
    nodes.update(nodes.get().map((n) => ({
      id: n.id,
      label: " ",
      size: n.base_size,
      borderWidth: n.is_center ? 2.5 : 1.2,
      color: { background: n.base_color, border: n.is_center ? "#FFFFFF" : n.base_color },
      shadow: { enabled: false }
    })));
    edges.update(edges.get().map((e) => ({
      id: e.id,
      color: { color: "rgba(165, 175, 195, 0.22)", opacity: 0.22 },
      width: 1.0
    })));
    Object.values(rowMap).forEach((r) => r.classList.remove("active", "neighbor"));
    if (refit) network.fit({ animation: { duration: 400 } });
  }

  function toggleNode(nodeId, fromList) {
    if (!nodeId || activeId === nodeId) {
      resetHighlight(true);
      return;
    }
    activeId = nodeId;
    resetEl.style.display = "inline-block";

    const connNodes = new Set(network.getConnectedNodes(nodeId));
    const connEdges = new Set(network.getConnectedEdges(nodeId));
    const chosen = nodes.get(nodeId);
    statusEl.textContent = (chosen.full_label || nodeId) + " — " + connNodes.size + " doğrudan bağlantı";

    nodes.update(nodes.get().map((n) => {
      if (n.id === nodeId) {
        return {
          id: n.id,
          label: n.full_label,
          size: n.base_size + 5,
          borderWidth: 3,
          color: { background: n.base_color, border: "#FFFFFF" },
          shadow: { enabled: true, color: n.base_color, size: 22, x: 0, y: 0 }
        };
      }
      if (connNodes.has(n.id)) {
        return {
          id: n.id,
          label: " ",
          size: n.base_size + 1.5,
          borderWidth: 2,
          color: { background: n.base_color, border: "#D8B4FE" },
          shadow: { enabled: true, color: n.base_color, size: 12, x: 0, y: 0 }
        };
      }
      return {
        id: n.id,
        label: " ",
        size: Math.max(4, n.base_size - 1.5),
        borderWidth: 1,
        color: { background: "rgba(120, 125, 140, 0.08)", border: "rgba(120, 125, 140, 0.10)" },
        shadow: { enabled: false }
      };
    }));

    edges.update(edges.get().map((e) => (
      connEdges.has(e.id)
        ? { id: e.id, color: { color: "#D8B4FE", opacity: 0.92 }, width: 2.3 }
        : { id: e.id, color: { color: "rgba(120, 125, 140, 0.025)", opacity: 0.025 }, width: 0.4 }
    )));

    Object.entries(rowMap).forEach(([id, r]) => {
      r.classList.toggle("active", id === nodeId);
      r.classList.toggle("neighbor", id !== nodeId && connNodes.has(id));
    });
    if (!fromList && rowMap[nodeId]) {
      rowMap[nodeId].scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
    // Seçilen düğümü ve komşularını ekrana sığdır; böylece seçilenin adı okunur boyutta görünür
    network.fit({ nodes: [nodeId, ...connNodes], animation: { duration: 400 } });
  }

  searchEl.addEventListener("input", () => {
    const q = searchEl.value.trim().toLocaleLowerCase("tr-TR");
    Object.values(rowMap).forEach((r) => {
      r.style.display = !q || r.dataset.search.includes(q) ? "flex" : "none";
    });
  });

  resetEl.addEventListener("click", () => resetHighlight(true));
  network.on("click", (params) => {
    if (params.nodes && params.nodes.length > 0) toggleNode(params.nodes[0], false);
    else if (activeId !== null) resetHighlight(true);
  });

  // Yerleşim oturunca fiziği kapat: daireler sürekli titremez, tarayıcı kasmaz
  const stopPhysics = () => network.setOptions({ physics: false });
  network.once("stabilizationIterationsDone", stopPhysics);
  network.once("stabilized", stopPhysics);
  resetHighlight(false);
})();
</script>
"""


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


def build_university_view(academic_area: Graph, university: str, academic_node_ids: list[str]) -> Graph:
    """Üniversite -> hocaları -> hocaların çalışma alanları görünümünü Akademisyen–Alan grafından kurar.

    Üniversite–Alan grafında hoca düğümü olmadığı için, etkileşimli grafta bir üniversitenin
    tüm hocalarını göstermek amacıyla kullanılır. Asıl graflar değişmez; yeni bir alt graf döner.
    """
    visible_nodes = set(academic_node_ids)
    for node_id in academic_node_ids:
        visible_nodes.update(academic_area.neighbors(node_id))  # Hocanın çalıştığı alanlar

    view = academic_area.subgraph(visible_nodes)
    university_id = university_node(university)
    view.add_node(university_id, NodeType.UNIVERSITY, label=university)
    for node_id in academic_node_ids:
        view.add_edge(university_id, node_id)  # Üniversite -> hocası
    view.name = f"{university} — hocaları ve çalışma alanları"
    return view


def _format_count(value: int) -> str:
    """1090 -> '1.090' (Türkçe binlik ayıracı)."""
    return f"{value:,}".replace(",", ".")


def _info_text(full_graph: Graph, pool: Graph, shown: Graph, edge_count: int) -> str:
    """Panelin altındaki 'gösterilen / bu görünümün tamamı' bilgi yazısını HTML olarak üretir.

    Args:
        full_graph: Asıl graf (son satırdaki "Tüm ... grafı" bilgisi için).
        pool:       Sınırlamadan önceki tüm aday küme (ör. seçilen hocanın 2 adım çevresi).
        shown:      Ekranda gösterilen alt graf.
        edge_count: Ekrana çizilen kenar sayısı.
    """
    lines = ["Gösterilen / bu görünümün tamamı:"]
    for node_type, type_name in _TYPE_NAMES.items():
        total = len(pool.nodes(node_type))
        if total:
            lines.append(f"{type_name}: <b>{_format_count(len(shown.nodes(node_type)))}</b> / {_format_count(total)}")
    lines.append(f"Bağlantı: <b>{_format_count(edge_count)}</b> / {_format_count(pool.edge_count)}")
    lines.append(
        f"Tüm {full_graph.name} grafı: {_format_count(full_graph.node_count)} düğüm, "
        f"{_format_count(full_graph.edge_count)} bağlantı"
    )
    return "<br>".join(lines)


def build_interactive_html(
    graph: Graph,
    center: str | None = None,
    radius: int = 1,
    max_nodes: int | None = _DEFAULT_MAX_NODES,
    max_edges: int = _DEFAULT_MAX_EDGES,
    full_graph: Graph | None = None,
) -> str:
    """Grafı (veya `center` verilirse yakın çevresini) koyu temalı, yan listeli tek parça HTML metni olarak üretir.

    Diske yazmaz: Streamlit bu metni doğrudan sayfaya gömer, CLI ise `export_interactive` ile dosyaya kaydeder.

    Çalışma şekli:
        1) Gösterilecek düğümleri seçer. `center` verilirse: merkez, ona en güçlü bağlı komşular
           (ör. en yüksek Jaccard), sonra çevredeki en bağlantılı düğümler. Verilmezse en çok
           bağlantısı olan düğümler. En fazla `max_nodes` düğüm (None = sınırsız).
        2) Kenarları ağırlığa göre en güçlüden başlayarak en fazla `max_edges` tane seçer;
           merkezin kenarlarını her zaman korur.
        3) `cdn_resources="in_line"` ile vis.js'i HTML'e gömer (internet veya `lib/` klasörü gerekmez),
           yan paneli ve bilgi yazısını ekler.

    Args:
        full_graph: Bilgi yazısı ve listedeki toplam bağlantı sayısı için asıl graf
                    (ör. üniversite görünümünde Akademisyen–Alan grafı). Verilmezse `graph`.
    """
    try:
        from pyvis.network import Network
    except ImportError as exc:
        raise ProjectError("Etkileşimli graf için 'pyvis' paketi gerekli (pip install pyvis).") from exc

    reference_graph = full_graph or graph

    # 1) Gösterilecek düğümleri seç; `pool` sınırlamadan önceki tüm aday kümedir (bilgi yazısı bununla kıyaslar)
    pool = graph.ego_subgraph(center, radius=radius) if center is not None else graph
    limit = pool.node_count if max_nodes is None else max_nodes
    if pool.node_count <= limit:
        target_graph = pool
    elif center is not None:
        # Önce merkeze en güçlü bağlı komşular, sonra çevrede en çok bağlantısı olan düğümler
        first_ring = sorted(graph.neighbors(center), key=lambda n: (-graph.weight(center, n), -graph.degree(n), n))
        first_ring_set = set(first_ring)
        others = sorted(
            (n for n in pool.nodes() if n != center and n not in first_ring_set),
            key=lambda n: (-pool.degree(n), n),
        )
        target_graph = pool.subgraph(([center] + first_ring + others)[:limit])
    else:
        ranked_nodes = sorted(pool.nodes(), key=lambda node_id: (-pool.degree(node_id), node_id))
        target_graph = pool.subgraph(ranked_nodes[:limit])

    # 2) Kenarları ağırlığa göre en güçlüden başlayarak seç; merkezin kenarlarının tamamını koru
    all_edges = sorted(target_graph.edges(), key=lambda edge: -edge[2])
    center_edges = [edge for edge in all_edges if center in (edge[0], edge[1])]
    other_edges = [edge for edge in all_edges if center not in (edge[0], edge[1])]
    selected_edges = center_edges + other_edges[: max(0, max_edges - len(center_edges))]

    # 3) Koyu temalı, tek parça (in_line) pyvis ağını kur
    network = Network(height="650px", width="100%", bgcolor="#0F1117", font_color="#F3F4F6", cdn_resources="in_line")
    network.barnes_hut(gravity=-3600, central_gravity=0.25, spring_length=145, overlap=0.7)
    # Kasmayı önle: eğri kenarlar her kenar için ek fizik düğümü demek; kalabalık grafta yerleşim adımı kısalır
    network.options.edges.smooth.enabled = False
    network.options.physics.stabilization.iterations = 300 if target_graph.node_count > 300 else 1000

    # 4) Düğümleri küçük ve isimsiz ekle (isim yalnızca listeden veya daireden seçilince görünür)
    for node_id in target_graph.nodes():
        label = target_graph.label(node_id)
        node_type = target_graph.node_type(node_id)
        node_color = NODE_COLORS.get(node_type, "#888888")
        is_center = node_id == center
        # Listede ve tooltip'te asıl graftaki toplam bağlantı sayısı gösterilir
        total_degree = (
            reference_graph.degree(node_id) if reference_graph.has_node(node_id) else target_graph.degree(node_id)
        )
        node_size = 15.0 if is_center else round(6.0 + min(target_graph.degree(node_id), 14) * 0.45, 1)

        network.add_node(
            node_id,
            label=" ",  # pyvis boş etikette düğüm kimliğini (ör. "A:A50...") yazdığı için tek boşluk
            full_label=label,
            base_color=node_color,
            base_size=node_size,
            node_type=node_type.value,
            is_center=is_center,
            deg_count=total_degree,
            title=f"{label} | Toplam bağlantı: {total_degree}",
            color={"background": node_color, "border": "#FFFFFF" if is_center else node_color},
            borderWidth=2.5 if is_center else 1.2,
            size=node_size,
            font={"color": "#FFFFFF", "size": 15, "strokeWidth": 4, "strokeColor": "#0F1117"},
        )

    # 5) Kenarları ince ve yarı saydam ekle (seçilen düğümün kenarları tıklanınca lila parlar)
    for source_node, target_node, weight in selected_edges:
        edge_title = f"Benzerlik / Ağırlık: {weight:.3f}" if target_graph.weighted else None
        network.add_edge(
            source_node,
            target_node,
            width=1.0,
            color={"color": "rgba(165, 175, 195, 0.22)", "opacity": 0.22},
            title=edge_title,
        )

    # 6) Yan paneli ve bilgi yazısını ekle; dış Bootstrap bağlantılarını sil (ağ engelliyse sayfa açılışını bekletiyordu)
    info = _info_text(reference_graph, pool, target_graph, len(selected_edges))
    html_content = network.generate_html().replace("</body>", _SIDE_PANEL_HTML.replace("__OZET__", info) + "\n</body>")
    return re.sub(r"<(?:link|script)[^>]+cdn\.jsdelivr\.net[^>]*>(?:\s*</script>)?", "", html_content)


def export_interactive(
    graph: Graph,
    output_path: Path,
    center: str | None = None,
    radius: int = 1,
    open_browser: bool = False,
    max_nodes: int | None = _DEFAULT_MAX_NODES,
    max_edges: int = _DEFAULT_MAX_EDGES,
    full_graph: Graph | None = None,
) -> Path:
    """`build_interactive_html` çıktısını UTF-8 dosya olarak kaydeder ve istenirse tarayıcıda açar (CLI için).

    Terminalde grafı gösterecek ekran olmadığından CLI, HTML dosyasını varsayılan tarayıcıda açar.
    """
    html_content = build_interactive_html(graph, center, radius, max_nodes, max_edges, full_graph)
    output_path.parent.mkdir(parents=True, exist_ok=True)  # ör. output/interactive yoksa oluştur
    output_path.write_text(html_content, encoding="utf-8")
    if open_browser:
        _open_in_default_browser(output_path)
    return output_path
