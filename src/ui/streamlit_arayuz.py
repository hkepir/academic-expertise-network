"""
Streamlit grafik arayüzü.

Çalıştırma:  streamlit run src/ui/streamlit_arayuz.py   (veya: python main.py gui)

CLI ile aynı AppContext / QueryService kullanılır (`st.cache_resource` ile önbellek).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import streamlit as st
import streamlit.components.v1 as components

from src import sabitler
from src.analysis.alanlar_arasi_iliski import AreaHierarchy
from src.analysis.community import analyze_communities, detect_communities
from src.models import Academic
from src.ui.bicimlendiriciler import format_academic, format_path
from src.utils.exceptions import EntityNotFoundError, ProjectError
from src.visualization.interactive import export_interactive

if TYPE_CHECKING:
    from src.uygulama_baglami import AppContext


@st.cache_resource
def load_context(data_path_str: str) -> AppContext:
    """AppContext'i veri yoluna göre bir kez oluşturup önbellekte tutar."""
    # TODO: uygulama_baglami.py gövdesi tamamlanınca çalışır
    from src.uygulama_baglami import create_app_context

    return create_app_context(Path(data_path_str))


def _academics_rows(academics: list[Academic]) -> list[dict]:
    """Academic listesini sade Streamlit tablo satırlarına (list[dict]) çevirir."""
    return [
        {
            "Ad": a.name,
            "Unvan": a.title or "-",
            "Üniversite": a.university,
            "Bölüm": a.department or "-",
            "Alanlar": ", ".join(sorted(a.areas)) or "-",
        }
        for a in academics
    ]


def _run_safe(action: Callable[[], None]) -> None:
    """Sorgu veya çizim sırasındaki hataları kırmızı traceback yerine kullanıcı dostu gösterir."""
    try:
        action()
    except EntityNotFoundError as exc:
        st.error(str(exc))
        if exc.suggestions: st.info("Bunu mu demek istediniz? " + ", ".join(exc.suggestions))
    except ProjectError as exc: st.error(str(exc))
    except NotImplementedError: st.warning("Bu özelliğin arka plan modülü henüz tamamlanmadı.")


# ------------------------------------------------------------------ #
# 4 Ana Ekran (Her ekran kendi alt sorgularını sekmelerde toplar)
# ------------------------------------------------------------------ #
def _view_academic(ctx: AppContext) -> None:
    t1, t2, t3, t4 = st.tabs(["Alandaki Akademisyenler", "Akademisyenin Alanları", "Benzer Akademisyenler", "Danışman Önerisi"])

    with t1:
        area = st.text_input("Araştırma alanı", key="q_area")
        if st.button("Sorgula", key="btn_area") and area.strip():
            results = ctx.queries.academics_in_area(area.strip())
            st.caption(f"{len(results)} akademisyen bulundu")
            st.dataframe(_academics_rows(results), use_container_width=True, hide_index=True)

    with t2:
        name = st.text_input("Akademisyen adı", key="q_acad_areas")
        if st.button("Alanları Göster", key="btn_acad_areas") and name.strip():
            areas = ctx.queries.areas_of_academic(name.strip())
            st.dataframe([{"#": i, "Çalışma Alanı": a} for i, a in enumerate(areas, 1)], use_container_width=True, hide_index=True)

    with t3:
        col1, col2 = st.columns([3, 1])
        name = col1.text_input("Akademisyen adı", key="q_sim_acad")
        top_n = col2.number_input("Kişi sayısı", min_value=1, max_value=20, value=5, key="n_sim_acad")  # TODO: Varsayılan 5 nihai yapıya göre ayarlanabilir
        if st.button("Benzerleri Bul", key="btn_sim_acad") and name.strip():
            results = ctx.queries.similar_academics(name.strip(), top_n=int(top_n))
            rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Jaccard": round(s, 3)} for a, s in results]
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with t4:
        interests_raw = st.text_input("İlgi alanlarınız (virgülle ayırın)", placeholder="Machine Learning, NLP", key="q_adv_int")
        col1, col2, col3 = st.columns([2, 1, 1])
        uni = col1.text_input("Üniversite filtresi (opsiyonel)", key="q_adv_uni").strip() or None
        top_n = col2.number_input("Öneri sayısı", min_value=1, max_value=30, value=10, key="n_adv")
        use_hierarchy = col3.checkbox("Alan hiyerarşisi (Bonus)", value=False, key="chk_hier")
        if st.button("Danışman Öner", key="btn_adv"):
            interests = [p.strip() for p in interests_raw.split(",") if p.strip()]
            if not interests: st.warning("En az bir ilgi alanı girin.")
            else:
                results = ctx.queries.recommend_advisors(interests, university=uni, top_n=int(top_n), use_hierarchy=use_hierarchy)
                rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Skor": round(s, 3), "Alanlar": ", ".join(sorted(a.areas))} for a, s in results]
                st.dataframe(rows, use_container_width=True, hide_index=True)


def _view_university(ctx: AppContext) -> None:
    t1, t2, t3, t4, t5 = st.tabs(["Üniversitedeki Akademisyenler", "Güçlü Alanlar", "Benzer Üniversiteler", "İşbirliği Önerisi", "Nadir Alanlar"])

    with t1:
        uni = st.text_input("Üniversite adı", key="q_uni")
        if st.button("Listele", key="btn_uni") and uni.strip():
            results = ctx.queries.academics_in_university(uni.strip())
            st.caption(f"{len(results)} akademisyen bulundu")
            st.dataframe(_academics_rows(results), use_container_width=True, hide_index=True)

    with t2:
        uni_filter = st.text_input("Üniversite filtresi (boş = tümü)", key="q_top_uni").strip() or None
        if st.button("Güçlü Alanları Göster", key="btn_top_uni"):
            data = ctx.queries.university_top_areas(university=uni_filter, top_n=5)  # TODO: Varsayılan 5 nihai yapıya göre ayarlanabilir
            rows = []
            for u, items in data.items():
                uni_academics = ctx.queries.academics_in_university(u)
                for area, cnt in items:
                    names = ", ".join(a.name for a in uni_academics if area in a.areas)
                    rows.append({"Üniversite": u, "Alan": area, "Hoca Sayısı": cnt, "Akademisyenler": names})
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with t3:
        method = st.selectbox("Benzerlik yöntemi", ["cosine", "jaccard"], key="sel_uni_sim")
        if st.button("Üniversiteleri Karşılaştır", key="btn_uni_sim"):
            rows = [{"1. Üniversite": u1, "2. Üniversite": u2, "Skor": round(s, 3)} for u1, u2, s in ctx.queries.similar_universities(top_n=10, method=method)]
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with t4:
        top_n = st.number_input("Çift sayısı", min_value=1, max_value=30, value=10, key="n_cross")
        if st.button("İşbirliği Önerilerini Göster", key="btn_cross"):
            rows = [{"1. Akademisyen": format_academic(a), "2. Akademisyen": format_academic(b), "Jaccard": round(s, 3)} for a, b, s in ctx.queries.cross_university_pairs(top_n=int(top_n))]
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with t5:
        max_uni = st.number_input("En fazla üniversite sayısı", min_value=1, max_value=10, value=2, key="n_rare")
        if st.button("Nadir Alanları Listele", key="btn_rare"):
            rows = [{"Alan": area, "Üniversite Sayısı": len(unis), "Üniversiteler": ", ".join(unis)} for area, unis in ctx.queries.rare_areas(max_universities=int(max_uni))]
            st.dataframe(rows, use_container_width=True, hide_index=True)


def _view_graph_analysis(ctx: AppContext) -> None:
    t1, t2, t3 = st.tabs(["En Kısa Yol (BFS)", "Merkezi Düğümler", "Bağlantılı Bileşenler"])

    with t1:
        col1, col2 = st.columns(2)
        name_a = col1.text_input("1. Akademisyen", key="q_path_a")
        name_b = col2.text_input("2. Akademisyen", key="q_path_b")
        if st.button("En Kısa Yolu Bul", key="btn_path") and name_a.strip() and name_b.strip():
            steps = ctx.queries.shortest_path(name_a.strip(), name_b.strip())
            if not steps: st.warning("Bu iki akademisyen arasında bağlantı yolu bulunamadı.")
            else: st.success(f"Mesafe ({len(steps) - 1} adım): {format_path(steps)}")

    with t2:
        top_n = st.slider("Listelenecek kayıt sayısı", min_value=3, max_value=30, value=10, key="s_central")
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("En Çok Alanda Çalışanlar")
            rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Alan Sayısı": deg} for a, deg in ctx.queries.central_academics(top_n)]
            st.dataframe(rows, use_container_width=True, hide_index=True)
        with col2:
            st.subheader("En Popüler Alanlar")
            rows = [{"Alan": area, "Akademisyen Sayısı": deg} for area, deg in ctx.queries.central_areas(top_n)]
            st.dataframe(rows, use_container_width=True, hide_index=True)

    with t3:
        summary = ctx.queries.component_summary()
        st.dataframe([{"Özellik": k, "Değer": v} for k, v in summary.items()], use_container_width=True, hide_index=True)


def _build_area_tree_lines(hierarchy: AreaHierarchy, area: str, prefix: str = "", is_last: bool = True, is_root: bool = True) -> list[str]:
    """Alan hiyerarşisini Streamlit'te gösterilecek ağaç satırlarına çevirir."""
    lines: list[str] = []
    if is_root:
        lines.append(area)
        child_prefix = ""
    else:
        branch = "└── " if is_last else "├── "
        lines.append(f"{prefix}{branch}{area}")
        child_prefix = prefix + ("    " if is_last else "│   ")

    children = sorted(hierarchy._children.get(area, set()))
    for idx, child in enumerate(children):
        lines.extend(
            _build_area_tree_lines(
                hierarchy,
                child,
                prefix=child_prefix,
                is_last=(idx == len(children) - 1),
                is_root=False,
            )
        )
    return lines


def _view_bonus(ctx: AppContext) -> None:
    t1, t2, t3 = st.tabs(["Etkileşimli Graf (pyvis)", "Topluluk Tespiti", "Alan Hiyerarşisi"])

    with t1:
        name = st.text_input("Merkez akademisyen (boş = tüm benzerlik grafı)", key="q_pyvis").strip()
        if st.button("Grafı Oluştur", key="btn_pyvis"):
            center, out_name = None, "streamlit_similarity.html"
            if name:
                acc = ctx.queries.find_academic(name)
                center, out_name = f"{sabitler.ACADEMIC_PREFIX}{acc.id}", f"streamlit_{acc.id}.html"
            sabitler.INTERACTIVE_DIR.mkdir(parents=True, exist_ok=True)
            html_path = export_interactive(ctx.graphs.academic_similarity, sabitler.INTERACTIVE_DIR / out_name, center=center, open_browser=False)
            components.html(Path(html_path).read_text(encoding="utf-8"), height=620, scrolling=True)

    with t2:
        communities = detect_communities(ctx.graphs.academic_similarity)
        infos = analyze_communities(communities, ctx.academics)
        # TODO: CommunityInfo.university_count tamamlandığında len(c.universities) yerine kullanılabilir
        rows = [{"Topluluk": c.index, "Kişi": c.size, "Üniversite": len(c.universities), "Baskın Alanlar": ", ".join(f"{a} ({n})" for a, n in c.top_areas[:3])} for c in infos]
        st.dataframe(rows, use_container_width=True, hide_index=True)
        cross_count = sum(1 for c in infos if len(c.universities) > 1)
        st.info(f"Üniversite sınırlarını aşan topluluk sayısı: {cross_count} / {len(infos)}")

    with t3:
        if not sabitler.AREA_HIERARCHY_FILE.exists():
            st.warning("Alan hiyerarşisi dosyası bulunamadı.")
        else:
            hierarchy = AreaHierarchy.from_json(sabitler.AREA_HIERARCHY_FILE)
            roots = sorted(area for area, parent in hierarchy._parent.items() if parent is None)
            st.caption(f"Toplam {len(hierarchy._parent)} çalışma alanı ({len(roots)} ana dal)")
            tree_lines: list[str] = []
            for root in roots:
                tree_lines.extend(_build_area_tree_lines(hierarchy, root))
            st.code("\n".join(tree_lines), language="text")


_VIEWS: dict[str, Callable[[AppContext], None]] = {
    "Akademisyen": _view_academic,
    "Üniversite": _view_university,
    "Ağ Analizi": _view_graph_analysis,
    "Bonus": _view_bonus,
}


def main() -> None:
    """Streamlit sayfasını çizer."""
    st.set_page_config(page_title="Akademik Uzmanlık Ağı", layout="wide")
    st.title("Akademik Uzmanlık Ağı")

    data_path_str = st.sidebar.text_input("Veri dosyası", value=str(sabitler.ACADEMICS_JSON))
    selected_view = st.sidebar.radio("Ekran", list(_VIEWS.keys()))

    try:
        ctx = load_context(data_path_str)
    except (ProjectError, NotImplementedError, ImportError) as exc:
        st.error(f"Uygulama bağlamı yüklenemedi: {exc}")
        st.stop()

    # Üst özet metrikleri
    m1, m2, m3 = st.columns(3)
    m1.metric("Akademisyen", len(ctx.academics))
    m2.metric("Üniversite", len({a.university for a in ctx.academics}))
    m3.metric("Çalışma Alanı", len({area for a in ctx.academics for area in a.areas}))

    st.header(selected_view)
    _run_safe(lambda: _VIEWS[selected_view](ctx))


if __name__ == "__main__":
    main()
