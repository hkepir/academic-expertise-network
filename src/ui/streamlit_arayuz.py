"""
(BONUS) Streamlit grafik arayüzü.

Çalıştırma:  streamlit run src/ui/streamlit_app.py   (veya: python main.py gui)

Sayfa yapısı (planlanan):
    - Kenar çubuğu: sorgu seçimi, üniversite filtresi
    - Ana alan: sorgu formu + sonuç tablosu + ilgili ego graf (pyvis HTML gömülü)

CLI ile aynı AppContext / QueryService kullanılır (st.cache_resource ile önbellek).
"""


def load_context():
    """@st.cache_resource ile AppContext'i bir kez oluşturur."""
    # TODO
    raise NotImplementedError


def main() -> None:
    """Streamlit sayfasını çizer."""
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    main()
