"""
Uygulamanın giriş noktası.

Kullanım (planlanan):
    python main.py              -> Komut satırı menüsünü açar (varsayılan)
    python main.py menu         -> Komut satırı menüsünü açar
    python main.py collect      -> OpenAlex + web scraping ile veri toplar
    python main.py benchmark    -> Benzerlik hesaplama performans testini çalıştırır
    python main.py visualize    -> Genel ağ görsellerini üretir
    python main.py gui          -> Streamlit arayüzünü başlatır

Bu dosya yalnızca argümanları ayrıştırır ve ilgili modüle yönlendirir;
iş mantığı içermez.
"""

import argparse
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None  # python-dotenv kurulu değilse .env yüklemeden devam et

from src import sabitler
from src.ui.bicimlendiriciler import print_error, print_header
from src.utils.exceptions import ProjectError


def build_arg_parser() -> argparse.ArgumentParser:
    """Alt komutları (menu, collect, benchmark, visualize, gui) tanımlar."""
    parser = argparse.ArgumentParser(description="Akademik Uzmanlık Ağı — BTÜ Python Dönem Projesi")
    subparsers = parser.add_subparsers(dest="command")  # Alt komut yazılmazsa command=None olur

    # --data bayrağını paylaşan alt komutlar için ortak şablon (tekrarı önler)
    data_parent = argparse.ArgumentParser(add_help=False)
    data_parent.add_argument("--data", type=Path, default=sabitler.ACADEMICS_JSON, help="Veri dosyası yolu (JSON/CSV)")

    subparsers.add_parser("menu", parents=[data_parent], help="Komut satırı menüsünü başlatır")

    collect_p = subparsers.add_parser("collect", help="OpenAlex ve web sayfalarından veri toplar")
    collect_p.add_argument("--limit", type=int, default=None, help="İşlenecek maksimum üniversite sayısı")
    collect_p.add_argument("--no-web", action="store_true", help="Web scraping'i atla, yalnızca OpenAlex kullan")
    collect_p.add_argument("--resume", action="store_true", help="data/raw altındaki tamamlanmış üniversiteleri atla")

    bench_p = subparsers.add_parser("benchmark", parents=[data_parent], help="Benzerlik performans testini çalıştırır")
    bench_p.add_argument("--repeat", type=int, default=sabitler.BENCHMARK_REPEAT, help="Her boyut için tekrar sayısı")

    vis_p = subparsers.add_parser("visualize", parents=[data_parent], help="Genel ağ görsellerini üretir")
    vis_p.add_argument("--max-nodes", type=int, default=100, help="Tam ağ çizimindeki maksimum düğüm")  # TODO: Gerçek veri boyutuna göre değiştirilebilir

    subparsers.add_parser("gui", help="(Bonus) Streamlit grafik arayüzünü başlatır")
    return parser


def _run_menu(data_path: Path) -> None:
    # Tembel import: yalnızca ilgili komut çalıştırıldığında modülleri yükler
    from src.ui.komut_satiri_menusu import CLIApp
    # TODO: uygulama_baglami.py içindeki GraphSet importu (graf_olusturucu) ve gövdesi tamamlanınca çalışır
    from src.uygulama_baglami import create_app_context

    context = create_app_context(data_path)
    CLIApp(context).run()


def _run_collect(limit: int | None, use_web: bool, resume: bool = False) -> None:
    from src.collectors.openalex_client import OpenAlexClient
    from src.collectors.openalex_nesne_donusturucu import OpenAlexCollector
    from src.collectors.veri_toplama_yonetimi import CollectionPipeline

    client = OpenAlexClient()
    try:
        pipeline = CollectionPipeline(OpenAlexCollector(client), use_web=use_web, resume=resume)
        summary = pipeline.run(limit=limit)
        print_header("Veri Toplama Tamamlandı")
        print(f"Üniversite: {summary.university_count} | Akademisyen: {summary.academic_count} | Alan: {summary.area_count}")
        if summary.failed_universities:
            print(f"Başarısız: {', '.join(summary.failed_universities)}")
    finally:
        client.close()  # Hata oluşsa bile HTTP oturumunu temiz kapat
    if summary.academic_count == 0:
        sys.exit(1)  # Hiç veri yoksa komut başarısız sayılsın


def _run_benchmark(data_path: Path, repeat: int) -> None:
    from src.analysis.performans import results_to_markdown, run_similarity_benchmark, save_results_csv
    from src.uygulama_baglami import create_app_context

    context = create_app_context(data_path)
    results = run_similarity_benchmark(context.academics, repeat=repeat)
    sabitler.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    save_results_csv(results, sabitler.BENCHMARK_RESULTS_FILE)
    print(results_to_markdown(results))
    print(f"\nCSV kaydedildi: {sabitler.BENCHMARK_RESULTS_FILE}")


def _run_visualize(data_path: Path, max_nodes: int) -> None:
    from src.uygulama_baglami import create_app_context
    from src.visualization.static_plots import draw_full_graph

    context = create_app_context(data_path)
    sabitler.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = draw_full_graph(context.graphs.academic_area, sabitler.FIGURES_DIR / "full_graph.png", max_nodes=max_nodes)
    print(f"Görsel kaydedildi: {out_path}")


def _run_gui() -> None:
    app_path = Path(__file__).resolve().parent / "src" / "ui" / "streamlit_arayuz.py"
    # Aktif Python ortamındaki (venv) streamlit modülünü başlatır
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=True)


def main() -> None:
    """Argümanları okuyup ilgili işlemi başlatır."""
    if load_dotenv is not None: load_dotenv(override=True)  # .env güncellendiğinde yeni API anahtarını kesin yükler
    args = build_arg_parser().parse_args()
    command = args.command or "menu"  # Alt komut verilmezse varsayılan olarak menüyü aç
    # Alt komutsuz (python main.py) çalışmada args.data olmayacağı için varsayılanı güvenli al
    data_path: Path = getattr(args, "data", sabitler.ACADEMICS_JSON)

    try:
        if command == "menu": _run_menu(data_path)
        elif command == "collect": _run_collect(args.limit, not args.no_web, args.resume)
        elif command == "benchmark": _run_benchmark(data_path, args.repeat)
        elif command == "visualize": _run_visualize(data_path, args.max_nodes)
        elif command == "gui": _run_gui()
    except ProjectError as exc: print_error(str(exc))
    except NotImplementedError: print_error("Bu komutun arka plan modülleri henüz tamamlanmadı.")
    except KeyboardInterrupt: print("\nİşlem iptal edildi.")


if __name__ == "__main__":
    main()
