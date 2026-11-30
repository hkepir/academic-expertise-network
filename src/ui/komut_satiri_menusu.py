"""
Komut satırı menü uygulaması.  (Ödev 4.6 - zorunlu)

Tüm sorgulara menüden erişilir. Hatalı girişlerde (olmayan akademisyen adı,
sayı yerine harf vb.) program ÇÖKMEZ; ProjectError türevleri yakalanıp
anlaşılır mesaj (+ "Bunu mu demek istediniz?" önerileri) gösterilir.

Planlanan menü:
    ===== Akademik Uzmanlık Ağı =====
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

from collections.abc import Callable

from src.uygulama_baglami import AppContext


class CLIApp:
    """Menü tabanlı komut satırı uygulaması."""

    def __init__(self, context: AppContext) -> None:
        """Menü seçeneklerini {anahtar: (açıklama, handler)} sözlüğüne kaydeder."""
        # TODO
        raise NotImplementedError

    def run(self) -> None:
        """Ana döngü: menüyü göster -> seçimi al -> handler'ı güvenli şekilde çalıştır."""
        # TODO
        raise NotImplementedError

    def _safe_call(self, handler: Callable[[], None]) -> None:
        """Handler'ı çalıştırır; ProjectError, ValueError, KeyboardInterrupt'ı yakalar."""
        # TODO
        raise NotImplementedError

    def _print_menu(self) -> None:
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Girdi yardımcıları
    # ------------------------------------------------------------------ #
    def _ask(self, prompt: str, allow_empty: bool = False) -> str:
        # TODO
        raise NotImplementedError

    def _ask_int(self, prompt: str, default: int | None = None, min_value: int = 1) -> int:
        # TODO
        raise NotImplementedError

    def _ask_list(self, prompt: str, separator: str = ",") -> list[str]:
        """"machine learning, nlp" -> ["machine learning", "nlp"]"""
        # TODO
        raise NotImplementedError

    def _choose_academic(self, prompt: str):
        """Ad sorar; aynı adda birden fazla kişi varsa üniversiteye göre seçtirir."""
        # TODO
        raise NotImplementedError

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
