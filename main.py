"""
Uygulamanın giriş noktası.

Kullanım (planlanan):
    python main.py              -> Komut satırı menüsünü açar (varsayılan)
    python main.py menu         -> Komut satırı menüsünü açar
    python main.py collect      -> OpenAlex + web scraping ile veri toplar
    python main.py benchmark    -> Benzerlik hesaplama performans testini çalıştırır
    python main.py visualize    -> Genel ağ görsellerini üretir
    python main.py gui          -> (Bonus) Streamlit arayüzünü başlatır

Bu dosya yalnızca argümanları ayrıştırır ve ilgili modüle yönlendirir;
iş mantığı içermez.
"""

import argparse


def build_arg_parser() -> argparse.ArgumentParser:
    """Alt komutları (menu, collect, benchmark, visualize, gui) tanımlar."""
    # TODO: argparse ile alt komutları ve seçenekleri (--data, --limit vb.) tanımla
    raise NotImplementedError


def main() -> None:
    """Argümanları okuyup ilgili işlemi başlatır.

    - menu      -> src.ui.cli.CLIApp(...).run()
    - collect   -> src.collectors.pipeline.CollectionPipeline(...).run()
    - benchmark -> src.analysis.performance.run_similarity_benchmark(...)
    - visualize -> src.visualization.static_plots
    - gui       -> streamlit run src/ui/streamlit_app.py
    """
    # TODO
    raise NotImplementedError


if __name__ == "__main__":
    main()
