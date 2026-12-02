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
    13) Görselleştirme (genel ağ / alt graf)
    14) Performans testi
    15) Veri yükleme raporu ve graf özetleri
    16) (Bonus) Etkileşimli graf / topluluk tespiti
     0) Çıkış
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from src.models import Academic
from src.ui.bicimlendiriciler import format_academic, format_path, format_table, print_error, print_header
from src.utils.exceptions import EntityNotFoundError, ProjectError

if TYPE_CHECKING:
    from src.uygulama_baglami import AppContext


class CLIApp:
    """Menü tabanlı komut satırı uygulaması."""

    def __init__(self, context: AppContext) -> None:
        """Menü seçeneklerini {anahtar: (açıklama, handler)} sözlüğüne kaydeder."""
        self.context = context
        self._running = True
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
            "13": ("Görselleştirme (genel ağ / alt graf)", self.handle_visualization),
            "14": ("Performans testi", self.handle_benchmark),
            "15": ("Veri yükleme raporu ve graf özetleri", self.handle_report),
            "16": ("(Bonus) Etkileşimli graf / topluluk tespiti", self.handle_bonus),
            "0": ("Çıkış", self._exit),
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
        print("\nProgramdan çıkılıyor. İyi çalışmalar!")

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

    def _choose_academic(self, prompt: str) -> Academic:
        """Ad sorar; aynı adda birden fazla kişi varsa üniversiteye göre seçtirir."""
        name = self._ask(prompt)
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
        # Academic.area_count henüz # TODO iken sorun çıkmaması için len(a.areas) kullanıldı
        rows = [[a.name, a.title, a.university, len(a.areas)] for a in results]
        print(format_table(["Ad", "Unvan", "Üniversite", "Alan Sayısı"], rows))

    def handle_areas_of_academic(self) -> None:
        acc = self._choose_academic("Akademisyen adı")
        areas = self.context.queries.areas_of_academic(acc.name)
        print_header(format_academic(acc))
        rows = [[idx, area] for idx, area in enumerate(areas, start=1)]
        print(format_table(["#", "Çalışma Alanı"], rows))

    def handle_academics_in_university(self) -> None:
        uni = self._ask("Üniversite adı")
        results = self.context.queries.academics_in_university(uni)
        print_header(f"{uni} Akademisyenleri ({len(results)})")
        rows = [[a.name, a.title, a.department, ", ".join(sorted(a.areas))] for a in results]
        print(format_table(["Ad", "Unvan", "Bölüm", "Alanlar"], rows))

    def handle_shortest_path(self) -> None:
        acc_a = self._choose_academic("1. akademisyen adı")
        acc_b = self._choose_academic("2. akademisyen adı")
        steps = self.context.queries.shortest_path(acc_a.name, acc_b.name)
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
        top_n = self._ask_int("Kaç benzer akademisyen gösterilsin", default=5)  # TODO: default=5 değeri nihai yapıya göre değiştirilecek
        results = self.context.queries.similar_academics(acc.name, top_n=top_n)
        print_header(f"{acc.name} İçin En Benzer {top_n} Akademisyen")
        rows = [[other.name, other.university, f"{score:.3f}"] for other, score in results]
        print(format_table(["Akademisyen", "Üniversite", "Jaccard Skoru"], rows))

    def handle_university_top_areas(self) -> None:
        uni = self._ask("Üniversite adı (tümü için boş bırakın)", allow_empty=True) or None
        top_n = self._ask_int("Üniversite başına kaç alan gösterilsin", default=5)  # TODO: default=5 değeri nihai yapıya göre değiştirilecek
        data = self.context.queries.university_top_areas(university=uni, top_n=top_n)
        print_header("Üniversitelerin Güçlü Olduğu Alanlar")
        rows = [[u, area, count] for u, items in data.items() for area, count in items]
        print(format_table(["Üniversite", "Alan", "Akademisyen Sayısı"], rows))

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
        results = self.context.queries.recommend_advisors(interests, university=uni, top_n=top_n)
        print_header("Danışman Önerileri")
        rows = [[a.name, a.university, f"{score:.3f}", ", ".join(sorted(a.areas))] for a, score in results]
        print(format_table(["Akademisyen", "Üniversite", "Benzerlik", "Alanlar"], rows))

    # ------------------------------------------------------------------ #
    # Menü işleyicileri (13-16: Görselleştirme, performans, rapor, bonus)
    # ------------------------------------------------------------------ #
    def handle_visualization(self) -> None: raise NotImplementedError            # TODO
    def handle_benchmark(self) -> None: raise NotImplementedError                # TODO
    def handle_report(self) -> None: raise NotImplementedError                   # TODO
    def handle_bonus(self) -> None: raise NotImplementedError                    # TODO
