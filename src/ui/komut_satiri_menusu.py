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
from src.ui.bicimlendiriciler import format_academic, print_error, print_header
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
    def handle_academics_in_area(self) -> None: raise NotImplementedError        # TODO
    def handle_areas_of_academic(self) -> None: raise NotImplementedError        # TODO
    def handle_academics_in_university(self) -> None: raise NotImplementedError  # TODO
    def handle_shortest_path(self) -> None: raise NotImplementedError            # TODO
    def handle_central_nodes(self) -> None: raise NotImplementedError            # TODO
    def handle_components(self) -> None: raise NotImplementedError               # TODO
    def handle_similar_academics(self) -> None: raise NotImplementedError        # TODO
    def handle_university_top_areas(self) -> None: raise NotImplementedError     # TODO
    def handle_similar_universities(self) -> None: raise NotImplementedError     # TODO
    def handle_cross_university(self) -> None: raise NotImplementedError         # TODO
    def handle_rare_areas(self) -> None: raise NotImplementedError               # TODO
    def handle_advisor_recommendation(self) -> None: raise NotImplementedError   # TODO
    def handle_visualization(self) -> None: raise NotImplementedError            # TODO
    def handle_benchmark(self) -> None: raise NotImplementedError                # TODO
    def handle_report(self) -> None: raise NotImplementedError                   # TODO
    def handle_bonus(self) -> None: raise NotImplementedError                    # TODO
