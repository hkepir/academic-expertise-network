"""
Streamlit grafik arayüzü.

Çalıştırma:  streamlit run src/ui/streamlit_arayuz.py   (veya: python main.py gui)

CLI ile aynı AppContext / QueryService kullanılır (`st.cache_resource` ile önbellek).
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import streamlit as st

# `streamlit run src/ui/streamlit_arayuz.py` ile doğrudan açılınca proje kökü Python yolunda olmaz;
# `src` modülleri bulunsun diye eklenir (python main.py gui ile açılınca zaten vardır)
_PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from src import sabitler
from src.analysis.alanlar_arasi_iliski import AreaHierarchy
from src.analysis.community import analyze_communities, detect_communities
from src.analysis.performans import run_similarity_benchmark, save_results_csv
from src.models import Academic
from src.ui.bicimlendiriciler import format_academic, format_number, format_path
from src.utils.exceptions import EntityNotFoundError, ProjectError
from src.utils.metin_isleme import slugify, to_search_key
from src.visualization.interactive import build_interactive_html, build_university_view
from src.visualization.static_plots import draw_ego_graph, draw_full_graph, draw_path, plot_benchmark, plot_top_degrees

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
            "Alanlar": sorted(a.areas),  # Liste: tabloda virgüllü uzun metin yerine etiketler halinde görünür
        }
        for a in academics
    ]


# Liste sütunları etiket (chip) olarak, puanlar hep 3 ondalıkla gösterilir; tabloda olmayan sütunun ayarı yok sayılır
_COLUMNS = {
    **{name: st.column_config.ListColumn(name, width="large") for name in ("Alanlar", "Akademisyenler", "Üniversiteler")},
    **{name: st.column_config.NumberColumn(name, format="%.3f") for name in ("Jaccard", "Skor")},
}


def _table(rows: list[dict]) -> None:
    """Tüm tablolar aynı biçimde çizilsin diye ortak st.dataframe çağrısı."""
    st.dataframe(rows, width="stretch", hide_index=True, column_config=_COLUMNS)


_PLACEHOLDER = "Yazarak arayın..."


def _fmt_academic(acc: Academic) -> str:
    """Seçim kutusundaki görünüm: "Elif Kartal (İstanbul Üniversitesi)"."""
    return f"{acc.name} ({acc.university})"


def _pick_academic(ctx: AppContext, label: str, key: str) -> Academic | None:
    """Akademisyenler arasından yazarak aranabilir seçim kutusu; seçim yoksa None döner."""
    options = sorted(ctx.academics, key=lambda a: (a.name, a.university))
    return st.selectbox(label, options, index=None, format_func=_fmt_academic, placeholder=_PLACEHOLDER, key=key)


def _query_key(acc: Academic) -> str:
    """Sorgulara gönderilen anahtar: ad yerine id, böylece aynı isimli hocalar (ör. iki "Elif Kartal") karışmaz."""
    return acc.id


def _run_safe(action: Callable[[], None]) -> None:
    """Sorgu veya çizim sırasındaki hataları kırmızı traceback yerine kullanıcı dostu gösterir."""
    try:
        action()
    except EntityNotFoundError as exc:
        st.error(str(exc))
        if exc.suggestions: st.info("Bunu mu demek istediniz? " + ", ".join(exc.suggestions))
    except ProjectError as exc: st.error(str(exc))
    except NotImplementedError: st.warning("Bu özelliğin arka plan modülü henüz tamamlanmadı.")


@st.cache_data(show_spinner=False)
def _bar_chart_png(items: tuple[tuple[str, int], ...], title: str, file_name: str) -> bytes:
    """Çubuk grafiği aynı veri için yalnızca bir kez çizer (her tıklamada yeniden çizilmesin diye önbellek).

    PNG baytları döndürülür; böylece dosya sonradan başka bir çizimle değişse de ekrandaki görsel doğru kalır.
    """
    return plot_top_degrees(list(items), title, sabitler.FIGURES_DIR / file_name).read_bytes()


def _show_interactive(html: str, file_name: str) -> None:
    """Etkileşimli grafı sayfaya gömer ve altına indirme düğmesi koyar (diske dosya yazılmaz)."""
    st.iframe(html, height=665)
    # on_click="ignore": indirince sayfa yeniden çalışmaz, graf ekranda kalır
    st.download_button("HTML olarak indir", html, file_name=file_name, mime="text/html", on_click="ignore", key=f"dl_{file_name}")


# ------------------------------------------------------------------ #
# 4 Ana Ekran (Her ekran kendi alt sorgularını sekmelerde toplar)
# ------------------------------------------------------------------ #
def _view_search(ctx: AppContext) -> None:
    """Akademisyen, üniversite ve alanlarda tek kutudan arama (Türkçe karakter / büyük-küçük harf duyarsız)."""
    text = st.text_input("Aranacak kelime", placeholder="ör. kartal, teknik, derin öğrenme", key="q_search")
    key = to_search_key(text)
    if not key:
        st.caption("Akademisyen adı, üniversite veya çalışma alanı yazıp Enter'a basın.")
        return

    academics = sorted((a for a in ctx.academics if key in to_search_key(a.name)), key=lambda a: a.name)
    universities = [u for u in ctx.queries.list_universities() if key in to_search_key(u)]
    areas = [area for area in ctx.queries.list_areas() if key in to_search_key(area)]
    try:  # Eş anlamlı eşleşme: "derin öğrenme" -> "Deep Learning", "nlp" -> "Natural Language Processing"
        synonym = ctx.queries.find_area(text)
        if synonym not in areas: areas.insert(0, synonym)
    except EntityNotFoundError:
        pass

    t1, t2, t3 = st.tabs([f"Akademisyenler ({len(academics)})", f"Üniversiteler ({len(universities)})", f"Alanlar ({len(areas)})"])
    with t1:
        _table(_academics_rows(academics))
    with t2:
        rows = [{"Üniversite": u, "Akademisyen Sayısı": len(ctx.queries.academics_in_university(u))} for u in universities]
        _table(rows)
    with t3:
        rows = [{"Alan": area, "Akademisyen Sayısı": len(ctx.queries.academics_in_area(area))} for area in areas]
        _table(rows)


def _view_academic(ctx: AppContext) -> None:
    t1, t2, t3, t4 = st.tabs(["Alandaki Akademisyenler", "Akademisyenin Alanları", "Benzer Akademisyenler", "Danışman Önerisi"])

    with t1:
        area = st.selectbox("Araştırma alanı", ctx.queries.list_areas(), index=None, placeholder=_PLACEHOLDER, key="q_area")
        if st.button("Sorgula", key="btn_area") and area:
            results = ctx.queries.academics_in_area(area)
            st.caption(f"{len(results)} akademisyen bulundu")
            _table(_academics_rows(results))

    with t2:
        acc = _pick_academic(ctx, "Akademisyen", key="q_acad_areas")
        if st.button("Alanları Göster", key="btn_acad_areas") and acc:
            areas = ctx.queries.areas_of_academic(_query_key(acc))
            _table([{"#": i, "Çalışma Alanı": a} for i, a in enumerate(areas, 1)])

    with t3:
        col1, col2 = st.columns([3, 1])
        with col1: acc = _pick_academic(ctx, "Akademisyen", key="q_sim_acad")
        top_n = col2.number_input("Kişi sayısı", min_value=1, max_value=20, value=sabitler.DEFAULT_TOP_N, key="n_sim_acad")
        if st.button("Benzerleri Bul", key="btn_sim_acad") and acc:
            results = ctx.queries.similar_academics(_query_key(acc), top_n=int(top_n))
            rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Jaccard": round(s, 3)} for a, s in results]
            _table(rows)

    with t4:
        interests = st.multiselect("İlgi alanlarınız", ctx.queries.list_areas(), accept_new_options=True,
                                   placeholder="Listeden seçin veya yazın (ör. derin öğrenme, nlp)", key="q_adv_int")
        col1, col2, col3 = st.columns([2, 1, 1])
        uni = col1.selectbox("Üniversite filtresi", ctx.queries.list_universities(), index=None, placeholder="Tüm üniversiteler", key="q_adv_uni")
        top_n = col2.number_input("Öneri sayısı", min_value=1, max_value=30, value=10, key="n_adv")
        use_hierarchy = col3.checkbox("Alan hiyerarşisini kullan", value=False, key="chk_hier")
        if st.button("Danışman Öner", key="btn_adv"):
            if not interests: st.warning("En az bir ilgi alanı seçin veya yazın.")
            else:
                results = ctx.queries.recommend_advisors(interests, university=uni, top_n=int(top_n), use_hierarchy=use_hierarchy)
                rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Skor": round(s, 3), "Alanlar": sorted(a.areas)} for a, s in results]
                _table(rows)


def _view_university(ctx: AppContext) -> None:
    t1, t2, t3, t4, t5 = st.tabs(["Üniversitedeki Akademisyenler", "Güçlü Alanlar", "Benzer Üniversiteler", "İşbirliği Önerisi", "Nadir Alanlar"])

    with t1:
        uni = st.selectbox("Üniversite", ctx.queries.list_universities(), index=None, placeholder=_PLACEHOLDER, key="q_uni")
        if st.button("Listele", key="btn_uni") and uni:
            results = ctx.queries.academics_in_university(uni)
            st.caption(f"{len(results)} akademisyen bulundu")
            _table(_academics_rows(results))

    with t2:
        uni_filter = st.selectbox("Üniversite filtresi", ctx.queries.list_universities(), index=None, placeholder="Tüm üniversiteler", key="q_top_uni")
        if st.button("Güçlü Alanları Göster", key="btn_top_uni"):
            data = ctx.queries.university_top_areas(university=uni_filter, top_n=5)  # TODO: Varsayılan 5 nihai yapıya göre ayarlanabilir
            rows = []
            for u, items in data.items():
                uni_academics = ctx.queries.academics_in_university(u)
                for area, cnt in items:
                    names = [a.name for a in uni_academics if area in a.areas]
                    rows.append({"Üniversite": u, "Alan": area, "Hoca Sayısı": cnt, "Akademisyenler": names})
            _table(rows)

    with t3:
        method = st.selectbox("Benzerlik yöntemi", ["cosine", "jaccard"], key="sel_uni_sim")
        if st.button("Üniversiteleri Karşılaştır", key="btn_uni_sim"):
            rows = [{"1. Üniversite": u1, "2. Üniversite": u2, "Skor": round(s, 3)} for u1, u2, s in ctx.queries.similar_universities(top_n=10, method=method)]
            _table(rows)

    with t4:
        top_n = st.number_input("Çift sayısı", min_value=1, max_value=30, value=10, key="n_cross")
        if st.button("İşbirliği Önerilerini Göster", key="btn_cross"):
            rows = [{"1. Akademisyen": format_academic(a), "2. Akademisyen": format_academic(b), "Jaccard": round(s, 3)} for a, b, s in ctx.queries.cross_university_pairs(top_n=int(top_n))]
            _table(rows)

    with t5:
        max_uni = st.number_input("En fazla üniversite sayısı", min_value=1, max_value=10, value=2, key="n_rare")
        if st.button("Nadir Alanları Listele", key="btn_rare"):
            rows = [{"Alan": area, "Üniversite Sayısı": len(unis), "Üniversiteler": list(unis)} for area, unis in ctx.queries.rare_areas(max_universities=int(max_uni))]
            _table(rows)


def _view_graph_analysis(ctx: AppContext) -> None:
    t1, t2, t3, t4, t5 = st.tabs(["En Kısa Yol (BFS)", "Merkezi Düğümler", "Bağlantılı Bileşenler", "Performans Testi", "Görselleştirme"])

    with t1:
        col1, col2 = st.columns(2)
        with col1: acc_a = _pick_academic(ctx, "1. Akademisyen", key="q_path_a")
        with col2: acc_b = _pick_academic(ctx, "2. Akademisyen", key="q_path_b")
        if st.button("En Kısa Yolu Bul", key="btn_path") and acc_a and acc_b:
            steps = ctx.queries.shortest_path(_query_key(acc_a), _query_key(acc_b))
            if not steps:
                st.session_state["res_path"] = None
            else:
                image = draw_path(ctx.graphs.academic_area, [s.node_id for s in steps], sabitler.FIGURES_DIR / "shortest_path.png")
                st.session_state["res_path"] = (f"Mesafe ({len(steps) - 1} adım): {format_path(steps)}", image.read_bytes())
        # Sonuç saklanır: başka bir ayara dokununca (sayfa yeniden çalışınca) kaybolmaz
        if "res_path" in st.session_state:
            if st.session_state["res_path"] is None: st.warning("Bu iki akademisyen arasında bağlantı yolu bulunamadı.")
            else:
                text, image_bytes = st.session_state["res_path"]
                st.success(text)
                st.image(image_bytes, width="stretch")

    with t2:
        top_n = st.slider("Listelenecek kayıt sayısı", min_value=3, max_value=30, value=10, key="s_central")
        acads = ctx.queries.central_academics(top_n)
        areas = ctx.queries.central_areas(top_n)
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("En Çok Alanda Çalışanlar")
            rows = [{"Akademisyen": a.name, "Üniversite": a.university, "Alan Sayısı": deg} for a, deg in acads]
            _table(rows)
            acad_chart = _bar_chart_png(tuple((a.name, deg) for a, deg in acads), f"En Çok Alanda Çalışan İlk {top_n} Akademisyen", "top_academics.png")
            st.image(acad_chart, width="stretch")
        with col2:
            st.subheader("En Popüler Alanlar")
            rows = [{"Alan": area, "Akademisyen Sayısı": deg} for area, deg in areas]
            _table(rows)
            area_chart = _bar_chart_png(tuple(areas), f"En Popüler İlk {top_n} Alan", "top_areas.png")
            st.image(area_chart, width="stretch")

    with t3:
        summary = ctx.queries.component_summary()
        _table([{"Özellik": k, "Değer": str(v)} for k, v in summary.items()])

    with t4:
        repeat = st.number_input("Her boyut için tekrar sayısı", min_value=1, max_value=10, value=sabitler.BENCHMARK_REPEAT, key="n_bench")
        if st.button("Performans Testini Çalıştır", key="btn_bench"):
            with st.spinner("Ölçülüyor..."):
                results = run_similarity_benchmark(ctx.academics, repeat=int(repeat))
            save_results_csv(results, sabitler.BENCHMARK_RESULTS_FILE)
            rows = [
                {
                    "Akademisyen": r.n_academics,
                    "Brute Force (sn)": round(r.brute_force_seconds, 6),
                    "Inverted Index (sn)": round(r.inverted_index_seconds, 6),
                    "Hızlanma": f"{r.speedup:.2f}x",
                    "Eşleşme": "Evet" if r.results_match else "Hayır",
                }
                for r in results
            ]
            _table(rows)
            st.caption(f"Sonuçlar kaydedildi: {sabitler.BENCHMARK_RESULTS_FILE}")
            chart = plot_benchmark(results, sabitler.FIGURES_DIR / "benchmark.png")
            st.image(str(chart), width="stretch")

    with t5:
        graph_map = {
            "Akademisyen–Alan": (ctx.graphs.academic_area, "full_academic_area.png"),
            "Akademisyen Benzerlik": (ctx.graphs.academic_similarity, "full_academic_similarity.png"),
            "Alan Birliktelik": (ctx.graphs.area, "full_area.png"),
            "Üniversite–Alan": (ctx.graphs.university_area, "full_university_area.png"),
        }
        kind = st.radio("Çizim türü", ["Genel ağ", "Akademisyen", "Alan", "Üniversite"], horizontal=True, key="r_vis")
        target = None
        if kind == "Genel ağ":
            g_col, n_col = st.columns([2, 1])
            graph_choice = g_col.selectbox("Çizilecek graf", list(graph_map.keys()), key="vis_graph_kind")
            node_choice = n_col.select_slider("En fazla düğüm", options=[50, 100, 200, 300, 500, "Tümü"], value=100, key="vis_max_nodes")
            max_nodes = None if node_choice == "Tümü" else int(node_choice)
        elif kind == "Akademisyen":
            target = _pick_academic(ctx, "Akademisyen", key="vis_acc")
        elif kind == "Alan":
            target = st.selectbox("Alan", ctx.queries.list_areas(), index=None, placeholder=_PLACEHOLDER, key="vis_area")
        elif kind == "Üniversite":
            target = st.selectbox("Üniversite", ctx.queries.list_universities(), index=None, placeholder=_PLACEHOLDER, key="vis_uni")
        radius = 1 if kind == "Genel ağ" else st.radio("Komşuluk yarıçapı", [1, 2], horizontal=True, key="r_radius")

        if st.button("Çiz", key="btn_vis") and (kind == "Genel ağ" or target):
            sabitler.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
            # Ekranda koyu temalı etkileşimli graf gösterilir; rapor için yalnızca statik PNG kaydedilir
            if kind == "Genel ağ":
                selected_graph, fname = graph_map[graph_choice]
                path = draw_full_graph(selected_graph, sabitler.FIGURES_DIR / fname, max_nodes=min(max_nodes or 300, 300))
                edge_limit = 1000 if selected_graph is ctx.graphs.academic_similarity else 4000  # Benzerlik grafı çok yoğun
                html = build_interactive_html(selected_graph, max_nodes=max_nodes, max_edges=edge_limit)
            elif kind == "Akademisyen":
                center_id = f"{sabitler.ACADEMIC_PREFIX}{target.id}"
                path = draw_ego_graph(ctx.graphs.academic_area, center_id, sabitler.FIGURES_DIR / f"ego_{target.id}.png", radius=radius)
                html = build_interactive_html(ctx.graphs.academic_area, center=center_id, radius=radius)
            elif kind == "Alan":
                center_id = f"{sabitler.AREA_PREFIX}{target}"
                path = draw_ego_graph(ctx.graphs.academic_area, center_id, sabitler.FIGURES_DIR / f"area_{slugify(target)}.png", radius=radius)
                html = build_interactive_html(ctx.graphs.academic_area, center=center_id, radius=radius)
            else:
                path = draw_ego_graph(ctx.graphs.university_area, f"{sabitler.UNIVERSITY_PREFIX}{target}", sabitler.FIGURES_DIR / f"uni_{slugify(target)}.png", radius=radius)
                # Üniversite–Alan grafında hoca olmadığı için: üniversite -> tüm hocaları -> hocaların alanları
                academic_ids = [f"{sabitler.ACADEMIC_PREFIX}{a.id}" for a in ctx.queries.academics_in_university(target)]
                view = build_university_view(ctx.graphs.academic_area, target, academic_ids)
                html = build_interactive_html(view, center=f"{sabitler.UNIVERSITY_PREFIX}{target}", radius=2, full_graph=ctx.graphs.academic_area)
            # İndirilen dosya PNG ile aynı adı taşır
            st.session_state["res_vis"] = (html, f"{Path(path).stem}.html", Path(path).read_bytes(), str(path))

        # Son çizim saklanır: başka bir ayara dokununca (sayfa yeniden çalışınca) graf kaybolmaz
        if "res_vis" in st.session_state:
            html, file_name, png_bytes, png_path = st.session_state["res_vis"]
            st.caption(f"Son çizim: {file_name.removesuffix('.html')}")
            _show_interactive(html, file_name)
            with st.expander("Rapor için kaydedilen statik PNG görseli"):
                st.image(png_bytes, width="stretch")
                st.caption(f"Kayıt yeri: {png_path}")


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


def _view_community_network(ctx: AppContext) -> None:
    t1, t2, t3 = st.tabs(["Etkileşimli Graf (pyvis)", "Topluluk Tespiti", "Alan Hiyerarşisi"])

    with t1:
        col1, col2 = st.columns([3, 1])
        with col1: acc = _pick_academic(ctx, "Merkez akademisyen (boş = tüm benzerlik grafı)", key="q_pyvis")
        count = col2.slider("Gösterilecek hoca sayısı", min_value=10, max_value=150, value=60, key="n_pyvis")
        if st.button("Grafı Oluştur", key="btn_pyvis"):
            center, out_name = None, "streamlit_similarity.html"
            if acc:
                center, out_name = f"{sabitler.ACADEMIC_PREFIX}{acc.id}", f"streamlit_{acc.id}.html"
            html = build_interactive_html(ctx.graphs.academic_similarity, center=center, max_nodes=int(count), max_edges=500)
            st.session_state["res_pyvis"] = (html, out_name)
        if "res_pyvis" in st.session_state:  # Başka bir ayara dokununca graf kaybolmasın
            _show_interactive(*st.session_state["res_pyvis"])

    with t2:
        method = st.selectbox("Yöntem", ["louvain", "greedy"], key="sel_comm")
        if st.button("Toplulukları Bul", key="btn_comm"):
            communities = detect_communities(ctx.graphs.academic_similarity, method=method)
            infos = analyze_communities(communities, ctx.academics)
            rows = [{"Topluluk": c.index, "Kişi": c.size, "Üniversite": c.university_count, "Baskın Alanlar": ", ".join(f"{a} ({n})" for a, n in c.top_areas[:3])} for c in infos]
            _table(rows)
            cross_count = sum(1 for c in infos if c.university_count > 1)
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


def _show_data_report(ctx: AppContext) -> None:
    """Kenar çubuğu: dar alana sığan özet + küçük tablolar (satır satır uyarılar rapor dosyasında kalır)."""
    report = ctx.load_report
    with st.sidebar.expander("Veri Raporu ve Graf Özetleri"):
        st.caption(
            f"{Path(report.source).name} · {format_number(report.valid_rows)} geçerli · "
            f"{report.invalid_rows} atlanan · {format_number(len(report.warnings))} uyarı"
        )
        st.markdown("**Eksik bilgi** (kayıtlar atlanmadı)")
        missing = [("Unvan", report.missing_title), ("Bölüm", report.missing_department), ("Çalışma alanı", report.missing_areas)]
        _table([
            {"Bilgi": name, "Boş": count, "Oran": f"%{round(100 * count / max(report.valid_rows, 1))}"}
            for name, count in missing
        ])
        if report.openalex_only_universities:
            st.markdown(f"**Yalnızca OpenAlex verisi olanlar** ({len(report.openalex_only_universities)})")
            st.caption("Web kadro sayfası okunamadığı için unvan/bölüm yok.")
            st.markdown("\n".join(f"- {university}" for university in report.openalex_only_universities))
        graphs = [ctx.graphs.academic_area, ctx.graphs.academic_similarity, ctx.graphs.area, ctx.graphs.university_area]
        st.markdown("**Graflar**")
        _table([{"Graf": g.name, "Düğüm": format_number(g.node_count), "Kenar": format_number(g.edge_count)} for g in graphs])
        st.caption(f"Satır satır uyarılar: {sabitler.LOAD_REPORT_FILE.relative_to(sabitler.BASE_DIR).as_posix()}")


_VIEWS: dict[str, Callable[[AppContext], None]] = {
    "Arama": _view_search,
    "Akademisyen": _view_academic,
    "Üniversite": _view_university,
    "Ağ Analizi": _view_graph_analysis,
    "Topluluk ve Etkileşimli Ağ": _view_community_network,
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

    _show_data_report(ctx)

    # Üst özet metrikleri
    m1, m2, m3 = st.columns(3)
    m1.metric("Akademisyen", len(ctx.academics))
    m2.metric("Üniversite", len({a.university for a in ctx.academics}))
    m3.metric("Çalışma Alanı", len({area for a in ctx.academics for area in a.areas}))

    st.header(selected_view)
    _run_safe(lambda: _VIEWS[selected_view](ctx))


if __name__ == "__main__":
    main()
