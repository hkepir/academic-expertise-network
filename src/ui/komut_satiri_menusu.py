"""
Komut satırı menü uygulaması.  (Ödev 4.6 - zorunlu)

Tüm sorgulara menüden erişilir. Hatalı girişlerde (olmayan akademisyen adı,
sayı yerine harf vb.) program ÇÖKMEZ; ProjectError türevleri yakalanıp
anlaşılır mesaj (+ "Bunu mu demek istediniz?" önerileri) gösterilir.

Menü:
    ========================================
      Akademik Uzmanlık Ağı
    ========================================
     1) Bir alanda çalışan akademisyenler
     2) Bir akademisyenin alanları
     3) Bir üniversitedeki akademisyenler
     4) İki akademisyen arasındaki en kısa yol
     5) Merkezi düğümler (en çok alan / en popüler alanlar)
     6) Bağlantılı bileşenler
     7) En benzer 5 akademisyen
     8) Üniversitelerin güçlü olduğu alanlar
     9) Benzer üniversiteler
    10) Üniversiteler arası işbirliği önerisi
    11) Nadir alanlar
    12) Danışman önerisi
    13) Graf görünümü (metin: genel / yakın çevre)
    14) Performans testi
    15) Veri yükleme raporu ve graf özetleri
    16) Etkileşimli graf / topluluk tespiti
     0) Çıkış
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from src import sabitler
from src.analysis.alanlar_arasi_iliski import AreaHierarchy
from src.analysis.community import analyze_communities, detect_communities
from src.analysis.performans import run_similarity_benchmark, save_results_csv
from src.models import Academic
from src.graph.graf_olusturucu import academic_node, area_node, university_node
from src.ui.bicimlendiriciler import (
    format_academic,
    format_graph_overview,
    format_neighborhood_tree,
    format_number,
    format_path,
    format_table,
    print_error,
    print_header,
)
from src.utils.exceptions import EntityNotFoundError, ProjectError
from src.utils.metin_isleme import slugify
from src.visualization.interactive import build_university_view, export_interactive

if TYPE_CHECKING:
    from src.uygulama_baglami import AppContext


class CLIApp:
    """Menü tabanlı komut satırı uygulaması."""

    def __init__(self, context: AppContext, from_start_screen: bool = False) -> None:
        """Menü seçeneklerini {anahtar: (açıklama, handler)} sözlüğüne kaydeder.

        `from_start_screen=True` ise (python main.py giriş ekranından açıldıysa) "0" programı
        kapatmak yerine giriş ekranına döner.
        """
        self.context = context
        self._running = True
        self._from_start_screen = from_start_screen
        self._menu: dict[str, tuple[str, Callable[[], None]]] = {
            "1": ("Bir alanda çalışan akademisyenler", self.handle_academics_in_area),
            "2": ("Bir akademisyenin alanları", self.handle_areas_of_academic),
            "3": ("Bir üniversitedeki akademisyenler", self.handle_academics_in_university),
            "4": ("İki akademisyen arasındaki en kısa yol", self.handle_shortest_path),
            "5": ("Merkezi düğümler (en çok alan / en popüler alanlar)", self.handle_central_nodes),
            "6": ("Bağlantılı bileşenler", self.handle_components),
            "7": ("En benzer 5 akademisyen", self.handle_similar_academics),
            "8": ("Üniversitelerin güçlü olduğu alanlar", self.handle_university_top_areas),
            "9": ("Benzer üniversiteler", self.handle_similar_universities),
            "10": ("Üniversiteler arası işbirliği önerisi", self.handle_cross_university),
            "11": ("Nadir alanlar", self.handle_rare_areas),
            "12": ("Danışman önerisi", self.handle_advisor_recommendation),
            "13": ("Graf görünümü (metin: genel / yakın çevre)", self.handle_visualization),
            "14": ("Performans testi", self.handle_benchmark),
            "15": ("Veri yükleme raporu ve graf özetleri", self.handle_report),
            "16": ("(Bonus) Etkileşimli graf / topluluk tespiti", self.handle_bonus),
            "0": ("Giriş ekranına dön" if from_start_screen else "Çıkış", self._exit),
        }

    def run(self) -> None:
        """Ana döngü: menüyü göster -> seçimi al -> handler'ı güvenli şekilde çalıştır."""
        while self._running:
            self._print_menu()
            try:
                choice = input("\nSeçiminiz: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nÇıkış yapılıyor...")
                break

            item = self._menu.get(choice)
            if not item:
                print_error(f"Geçersiz menü seçimi: '{choice}'. Lütfen 0-16 arası bir numara girin.")
                continue
            self._safe_call(item[1])  # Seçilen işleyiciyi hata korumalı çalıştır

    def _exit(self) -> None:
        self._running = False
        print("\nGiriş ekranına dönülüyor..." if self._from_start_screen else "\nProgramdan çıkılıyor. İyi çalışmalar!")

    def _safe_call(self, handler: Callable[[], None]) -> None:
        """Handler'ı çalıştırır; hatalarda programın çökmesini engeller."""
        try:
            handler()
        except EntityNotFoundError as exc: print_error(str(exc), exc.suggestions)  # "Bunu mu demek istediniz?" önerileriyle bas
        except ProjectError as exc: print_error(str(exc))
        except NotImplementedError: print_error("Bu özellik henüz tamamlanmadı.")
        except ValueError as exc: print_error(f"Geçersiz değer: {exc}")
        except (KeyboardInterrupt, EOFError): print("\nİşlem iptal edildi.")

    def _print_menu(self) -> None:
        print_header("Akademik Uzmanlık Ağı")
        for key, (label, _) in self._menu.items(): print(f"  {key:>2}) {label}")

    # ------------------------------------------------------------------ #
    # Girdi yardımcıları
    # ------------------------------------------------------------------ #
    def _ask(self, prompt: str, allow_empty: bool = False) -> str:
        """Kullanıcıdan metin alır; allow_empty=False iken boş girişi kabul etmez."""
        while True:
            value = input(f"{prompt}: ").strip()
            if value or allow_empty: return value
            print_error("Bu alan boş bırakılamaz. Lütfen tekrar deneyin.")

    def _ask_int(self, prompt: str, default: int | None = None, min_value: int = 1) -> int:
        """Tam sayı alır; harf veya aralık dışı sayıda çökmeden tekrar sorar."""
        suffix = f" [{default}]" if default is not None else ""
        while True:
            raw = input(f"{prompt}{suffix}: ").strip()
            if not raw and default is not None: return default
            try:
                val = int(raw)
                if val >= min_value: return val
                print_error(f"Değer en az {min_value} olmalıdır.")
            except ValueError:
                print_error("Lütfen geçerli bir tam sayı girin.")

    def _ask_list(self, prompt: str, separator: str = ",") -> list[str]:
        """"machine learning, nlp" -> ["machine learning", "nlp"]"""
        while True:
            raw = self._ask(prompt)
            items = [part.strip() for part in raw.split(separator) if part.strip()]
            if items: return items
            print_error("En az bir geçerli öğe girmelisiniz.")

    def _choose_academic(self, prompt: str, name: str = "") -> Academic:
        """Ad sorar (veya verilen `name`i kullanır); aynı adda birden fazla kişi varsa üniversiteye göre seçtirir."""
        name = name or self._ask(prompt)
        matches = self.context.queries.find_academics_by_name(name)
        if not matches: return self.context.queries.find_academic(name)  # Öneri listeli AcademicNotFoundError fırlatır
        if len(matches) == 1: return matches[0]

        print(f"\n'{name}' adıyla {len(matches)} akademisyen bulundu:")
        for idx, acc in enumerate(matches, start=1): print(f"  {idx}) {format_academic(acc)}")
        while True:
            selected = self._ask_int("Seçiminiz (sıra no)", min_value=1)
            if selected <= len(matches): return matches[selected - 1]
            print_error(f"Lütfen 1 ile {len(matches)} arasında bir numara girin.")

    # ------------------------------------------------------------------ #
    # Menü işleyicileri (her biri QueryService'teki bir metodu çağırır)
    # ------------------------------------------------------------------ #

    # Menü 1-12 zorunlu sorgular
    def handle_academics_in_area(self) -> None:
        area = self._ask("Araştırma alanı")
        results = self.context.queries.academics_in_area(area)
        print_header(f"'{area}' Alanındaki Akademisyenler ({len(results)})")
        rows = [[a.name, a.title, a.university, a.area_count] for a in results]
        print(format_table(["Ad", "Unvan", "Üniversite", "Alan Sayısı"], rows))

    def handle_areas_of_academic(self) -> None:
        acc = self._choose_academic("Akademisyen adı")
        areas = self.context.queries.areas_of_academic(acc.id)  # id: aynı isimli hocalar karışmasın
        print_header(format_academic(acc))
        rows = [[idx, area] for idx, area in enumerate(areas, start=1)]
        print(format_table(["#", "Çalışma Alanı"], rows))

    def handle_academics_in_university(self) -> None:
        # Kısa yazımı ("BTÜ", "Bursa Teknik") başlıkta tam ada çevir
        uni = self.context.queries.find_university(self._ask("Üniversite adı (ör. Bursa Teknik, BTÜ)"))
        results = self.context.queries.academics_in_university(uni)
        print_header(f"{uni} Akademisyenleri ({len(results)})")
        rows = [[a.name, a.title, a.department, ", ".join(sorted(a.areas))] for a in results]
        
        print(format_table(["Ad", "Unvan", "Bölüm", "Alanlar"], rows))

    def handle_shortest_path(self) -> None:
        acc_a = self._choose_academic("1. akademisyen adı")
        acc_b = self._choose_academic("2. akademisyen adı")
        steps = self.context.queries.shortest_path(acc_a.id, acc_b.id)
        print_header("En Kısa Bağlantı Yolu")
        
        if not steps:
            print("\nBu iki akademisyen arasında bağlantı yolu bulunamadı.")
            return
        print(f"\nMesafe ({len(steps) - 1} adım): {format_path(steps)}")

    def handle_central_nodes(self) -> None:
        top_n = self._ask_int("Kaç merkezi düğüm listelensin", default=10)
        print_header(f"En Çok Alanda Çalışan İlk {top_n} Akademisyen")
        acad_rows = [[a.name, a.university, deg] for a, deg in self.context.queries.central_academics(top_n)]
        print(format_table(["Akademisyen", "Üniversite", "Alan Sayısı"], acad_rows))

        print_header(f"En Popüler İlk {top_n} Alan")
        area_rows = [[area, deg] for area, deg in self.context.queries.central_areas(top_n)]
        print(format_table(["Alan", "Akademisyen Sayısı"], area_rows))

    def handle_components(self) -> None:
        summary = self.context.queries.component_summary()
        print_header("Bağlantılı Bileşen Özeti")
        rows = [[k, v] for k, v in summary.items()]  # Sözlük anahtarları değiştikçe dinamik basar
        print(format_table(["Özellik", "Değer"], rows))

    def handle_similar_academics(self) -> None:
        acc = self._choose_academic("Akademisyen adı")
        top_n = self._ask_int("Kaç benzer akademisyen gösterilsin", default=sabitler.DEFAULT_TOP_N)
        results = self.context.queries.similar_academics(acc.id, top_n=top_n)
        print_header(f"{acc.name} İçin En Benzer {top_n} Akademisyen")
        rows = [[other.name, other.university, f"{score:.3f}"] for other, score in results]
        print(format_table(["Akademisyen", "Üniversite", "Jaccard Skoru"], rows))

    def handle_university_top_areas(self) -> None:
        uni = self._ask("Üniversite adı (tümü için boş bırakın)", allow_empty=True) or None
        top_n = self._ask_int("Üniversite başına kaç alan gösterilsin", default=sabitler.DEFAULT_TOP_N)
        data = self.context.queries.university_top_areas(university=uni, top_n=top_n)
        print_header("Üniversitelerin Güçlü Olduğu Alanlar")

        rows = []
        for u, items in data.items():
            # O üniversitedeki akademisyenleri alıp her güçlü alanda çalışanların adlarını ekle
            uni_academics = self.context.queries.academics_in_university(u)
            for area, count in items:
                names = ", ".join(acc.name for acc in uni_academics if area in acc.areas)
                rows.append([u, area, count, names])

        print(format_table(["Üniversite", "Alan", "Akademisyen Sayısı", "Akademisyenler"], rows))

    def handle_similar_universities(self) -> None:
        top_n = self._ask_int("Kaç üniversite çifti listelensin", default=10)
        method = (self._ask("Benzerlik yöntemi (cosine/jaccard) [cosine]", allow_empty=True) or "cosine").lower()
        if method not in ("cosine", "jaccard"):
            print_error("Geçersiz yöntem. 'cosine' veya 'jaccard' girin.")
            return
        pairs = self.context.queries.similar_universities(top_n=top_n, method=method)
        print_header(f"En Benzer Üniversite Çiftleri ({method})")
        rows = [[u1, u2, f"{score:.3f}"] for u1, u2, score in pairs]
        print(format_table(["1. Üniversite", "2. Üniversite", "Benzerlik"], rows))

    def handle_cross_university(self) -> None:
        top_n = self._ask_int("Kaç işbirliği çifti listelensin", default=10)
        pairs = self.context.queries.cross_university_pairs(top_n=top_n)
        print_header("Üniversiteler Arası İşbirliği Önerileri")
        rows = [[format_academic(a), format_academic(b), f"{score:.3f}"] for a, b, score in pairs]
        print(format_table(["1. Akademisyen", "2. Akademisyen", "Jaccard"], rows))

    def handle_rare_areas(self) -> None:
        max_uni = self._ask_int("En fazla kaç üniversitede çalışılsın", default=2)
        items = self.context.queries.rare_areas(max_universities=max_uni)
        print_header(f"Nadir Alanlar (≤ {max_uni} üniversite)")
        rows = [[area, len(unis), ", ".join(unis)] for area, unis in items]
        print(format_table(["Alan", "Üniversite Sayısı", "Üniversiteler"], rows))

    def handle_advisor_recommendation(self) -> None:
        interests = self._ask_list("İlgi alanlarınız (virgülle ayırın)")
        uni = self._ask("Üniversite filtresi (tümü için boş bırakın)", allow_empty=True) or None
        top_n = self._ask_int("Kaç danışman önerilsin", default=10)
        hierarchy_answer = self._ask("Alan hiyerarşisi (Bonus) kullanılsın mı? (e/H)", allow_empty=True).lower()
        use_hierarchy = hierarchy_answer in ("e", "evet", "y", "yes")
        results = self.context.queries.recommend_advisors(
            interests,
            university=uni,
            top_n=top_n,
            use_hierarchy=use_hierarchy,
        )
        print_header("Danışman Önerileri")
        rows = [[a.name, a.university, f"{score:.3f}", ", ".join(sorted(a.areas))] for a, score in results]

        print(format_table(["Akademisyen", "Üniversite", "Benzerlik", "Alanlar"], rows))

    # ------------------------------------------------------------------ #
    # Menü işleyicileri (13-16: Görselleştirme, performans, rapor, bonus)
    # ------------------------------------------------------------------ #
    def handle_visualization(self) -> None:
        """Grafları PNG kaydetmeden terminalde metin olarak gösterir (PNG için: python main.py visualize)."""
        print_header("Graf Görünümü (metin)")
        print("  1) Genel görünüm (4 graftan biri)")
        print("  2) Akademisyen yakın çevresi")
        print("  3) Alan yakın çevresi")
        print("  4) Üniversite yakın çevresi")
        choice = self._ask("Seçiminiz (1-4)")
        graphs = self.context.graphs

        if choice == "1":
            options = {"1": graphs.academic_area, "2": graphs.academic_similarity, "3": graphs.area, "4": graphs.university_area}
            for key, graph in options.items(): print(f"  {key}) {graph.name} grafı ({format_number(graph.node_count)} düğüm, {format_number(graph.edge_count)} bağlantı)")
            graph = options.get(self._ask("Graf (1-4)"))
            if graph is None:
                print_error("Geçersiz graf seçimi. Lütfen 1-4 arası bir numara girin.")
                return
            print_header(f"{graph.name} Grafı — Genel Görünüm")
            print(format_graph_overview(graph))
            return

        if choice == "2":
            acc = self._choose_academic("Akademisyen adı")
            graph, center, title, unit = graphs.academic_area, academic_node(acc.id), format_academic(acc), ""
        elif choice == "3":
            area = self.context.queries.find_area(self._ask("Alan adı"))
            graph, center, title, unit = graphs.academic_area, area_node(area), area, ""
        elif choice == "4":
            uni = self.context.queries.find_university(self._ask("Üniversite adı (ör. Bursa Teknik, BTÜ)"))
            graph, center, title, unit = graphs.university_area, university_node(uni), uni, "hoca"
        else:
            print_error("Geçersiz seçim. Lütfen 1-4 arası bir numara girin.")
            return

        radius = min(self._ask_int("Komşuluk yarıçapı (1 veya 2)", default=1), 2)
        print_header(f"{title} — Yakın Çevre ({radius} adım, {graph.name} grafı)")
        print(format_neighborhood_tree(graph, center, radius=radius, unit=unit))

    def handle_benchmark(self) -> None:
        repeat = self._ask_int("Her boyut için tekrar sayısı", default=sabitler.BENCHMARK_REPEAT)
        results = run_similarity_benchmark(self.context.academics, repeat=repeat)
        sabitler.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        save_results_csv(results, sabitler.BENCHMARK_RESULTS_FILE)

        print_header("Benzerlik Hesaplama Performans Testi")
        rows = [
            [
                r.n_academics,
                f"{r.brute_force_seconds:.6f}",
                f"{r.inverted_index_seconds:.6f}",
                f"{r.speedup:.2f}x",
                "Evet" if r.results_match else "Hayır",
            ]
            for r in results
        ]
        print(format_table(["Akademisyen", "Brute Force (sn)", "Inverted Index (sn)", "Hızlanma", "Eşleşme"], rows))
        print(f"\nSonuçlar kaydedildi: {sabitler.BENCHMARK_RESULTS_FILE}")

    def handle_report(self) -> None:
        print_header("Veri Yükleme Raporu")
        print(f"\n{self.context.load_report.summary()}")
        print(f"\nRapor dosyası: {sabitler.LOAD_REPORT_FILE}")

        print_header("Graf Özetleri")
        for line in self.context.graphs.summaries(): print(f"  - {line}")

    def _print_area_tree(self, hierarchy: AreaHierarchy, area: str, prefix: str = "", is_last: bool = True, is_root: bool = True) -> None:
        """Alan hiyerarşisini terminalde ağaç yapısı olarak yazdırır."""
        if is_root:
            print(f"  {area}")
            child_prefix = "  "
        else:
            branch = "└── " if is_last else "├── "
            print(f"{prefix}{branch}{area}")
            child_prefix = prefix + ("    " if is_last else "│   ")

        children = sorted(hierarchy._children.get(area, set()))
        for idx, child in enumerate(children):
            self._print_area_tree(
                hierarchy,
                child,
                prefix=child_prefix,
                is_last=(idx == len(children) - 1),
                is_root=False,
            )

    def _interactive_graph(self) -> None:
        """Koyu temalı, yan listeli etkileşimli grafı (pyvis HTML) üretip tarayıcıda açar."""
        print_header("Etkileşimli Graf")
        print("  1) Benzer akademisyenler (benzerlik grafı)")
        print("  2) Akademisyen yakın çevresi (alanları ve aynı alandaki hocalar)")
        print("  3) Alan yakın çevresi (o alandaki hocalar)")
        print("  4) Üniversite (tüm hocaları ve çalışma alanları)")
        print("  5) Genel ağ (Akademisyen–Alan, tüm düğümler)")
        choice = self._ask("Seçiminiz (1-5)")
        graphs = self.context.graphs
        sabitler.INTERACTIVE_DIR.mkdir(parents=True, exist_ok=True)
        # NOT: Test veya sunucu ortamında tarayıcı açılmasın istenirse open_browser=False yapılabilir

        if choice == "1":
            name = self._ask("Merkez akademisyen adı (tüm benzerlik grafı için boş bırakın)", allow_empty=True)
            center, out_name = None, "interactive_similarity.html"
            if name:
                acc = self._choose_academic("", name=name)  # Aynı adda birden fazla kişi varsa seçtirir
                center, out_name = academic_node(acc.id), f"interactive_{acc.id}.html"
            count = self._ask_int("Kaç hoca gösterilsin", default=60)
            path = export_interactive(graphs.academic_similarity, sabitler.INTERACTIVE_DIR / out_name, center=center, open_browser=True, max_nodes=count, max_edges=500)
        elif choice == "2":
            acc = self._choose_academic("Akademisyen adı")
            radius = self._ask_int("Komşuluk yarıçapı (1 veya 2)", default=2)
            center = academic_node(acc.id)
            path = export_interactive(graphs.academic_area, sabitler.INTERACTIVE_DIR / f"interactive_ego_{acc.id}.html", center=center, radius=radius, open_browser=True)
        elif choice == "3":
            area = self.context.queries.find_area(self._ask("Alan adı"))
            center = area_node(area)
            path = export_interactive(graphs.academic_area, sabitler.INTERACTIVE_DIR / f"interactive_area_{slugify(area)}.html", center=center, open_browser=True)
        elif choice == "4":
            uni = self.context.queries.find_university(self._ask("Üniversite adı (ör. Bursa Teknik, BTÜ)"))
            academic_ids = [academic_node(a.id) for a in self.context.queries.academics_in_university(uni)]
            view = build_university_view(graphs.academic_area, uni, academic_ids)
            path = export_interactive(view, sabitler.INTERACTIVE_DIR / f"interactive_uni_{slugify(uni)}.html", center=university_node(uni), radius=2, open_browser=True, full_graph=graphs.academic_area)
        elif choice == "5":
            path = export_interactive(graphs.academic_area, sabitler.INTERACTIVE_DIR / "interactive_full.html", open_browser=True, max_nodes=None)
        else:
            print_error("Geçersiz seçim. Lütfen 1-5 arası bir numara girin.")
            return

        print(f"\nEtkileşimli graf kaydedildi: {path}")

    def handle_bonus(self) -> None:
        print_header("Bonus Özellikler")
        print("  1) Etkileşimli graf oluştur (pyvis HTML)")
        print("  2) Topluluk tespiti (akademisyen benzerlik grafı)")
        print("  3) Alan hiyerarşisini göster")
        choice = self._ask("Seçiminiz (1-3)")

        if choice == "1":
            self._interactive_graph()
        elif choice == "2":
            communities = detect_communities(self.context.graphs.academic_similarity)
            infos = analyze_communities(communities, self.context.academics)
            print_header(f"Topluluk Tespiti ({len(infos)} topluluk)")
            rows = [
                [c.index, c.size, c.university_count, ", ".join(f"{area} ({cnt})" for area, cnt in c.top_areas[:3])]
                for c in infos
            ]
            print(format_table(["Topluluk", "Kişi", "Üniversite", "Baskın Alanlar"], rows))
            cross_count = sum(1 for c in infos if c.university_count > 1)
            print(f"\nÜniversite sınırlarını aşan topluluk sayısı: {cross_count} / {len(infos)}")
        elif choice == "3":
            if not sabitler.AREA_HIERARCHY_FILE.exists():
                print_error(f"Alan hiyerarşisi dosyası bulunamadı: {sabitler.AREA_HIERARCHY_FILE}")
                return
            hierarchy = AreaHierarchy.from_json(sabitler.AREA_HIERARCHY_FILE)
            roots = sorted(area for area, parent in hierarchy._parent.items() if parent is None)
            print_header(f"Çalışma Alanı Hiyerarşisi ({len(hierarchy._parent)} alan)")
            for root in roots:
                self._print_area_tree(hierarchy, root)
        else:
            print_error("Geçersiz seçim. Lütfen 1, 2 veya 3 girin.")
