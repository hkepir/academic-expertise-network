"""
Uygulamanın giriş noktası.

Kullanım:
    python main.py              -> Giriş ekranı: aşağıdaki komutlar numarayla veya yazılarak seçilir
    python main.py menu         -> Komut satırı sorgu menüsünü açar (16 sorgu)
    python main.py collect      -> OpenAlex + web scraping ile veri toplar
    python main.py benchmark    -> Benzerlik hesaplama performans testini çalıştırır
    python main.py visualize    -> Genel ağ görsellerini (PNG) üretir (--graph ile 4 graftan biri)
    python main.py gui          -> Streamlit arayüzünü başlatır

Bu dosya yalnızca argümanları ayrıştırır ve ilgili modüle yönlendirir;
iş mantığı içermez. Giriş ekranı da aynı argümanları üretip aynı yönlendirmeyi kullanır.
"""

import argparse
import random
import shlex
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None  # python-dotenv kurulu değilse .env yüklemeden devam et

from src import sabitler
from src.ui.bicimlendiriciler import colorize, enable_colors, format_number, format_start_banner, print_error, print_header
from src.utils.exceptions import ProjectError

# visualize --graph seçenekleri -> (GraphSet alanı, PNG dosya adı)
_GRAPH_FILES = {
    "akademisyen-alan": ("academic_area", "full_academic_area.png"),
    "benzerlik": ("academic_similarity", "full_academic_similarity.png"),
    "alan": ("area", "full_area.png"),
    "universite-alan": ("university_area", "full_university_area.png"),
}

# Giriş ekranındaki komutlar: (numara, alt komut, açıklama, parametreler)
_START_COMMANDS = [
    ("1", "menu", "Sorgu menüsü (16 sorgu)", ""),
    ("2", "collect", "Veri toplama", "[--limit N] [--no-web] [--resume]"),
    ("3", "benchmark", "Performans testi", "[--repeat N]"),
    ("4", "visualize", "Görseller (PNG)", "[--graph ...] [--max-nodes N]"),
    ("5", "gui", "Streamlit arayüzü", ""),
]

_TIPS = [
    "Üniversiteyi kısa yazabilirsiniz (ör. BTÜ, Bursa Teknik, ODTÜ).",
    "Komutu doğrudan da yazabilirsiniz: collect --limit 2 --no-web",
    "Tüm komut ve parametreleri görmek için: yardım",
    "Alan adlarını Türkçe de yazabilirsiniz (ör. yapay zeka, derin öğrenme).",
    "Sorgu menüsündeki 16) etkileşimli grafı tarayıcıda açar.",
]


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

    vis_p = subparsers.add_parser("visualize", parents=[data_parent], help="Genel ağ görsellerini (PNG) üretir")
    vis_p.add_argument("--graph", choices=[*_GRAPH_FILES, "hepsi"], default="hepsi", help="Çizilecek graf (varsayılan: hepsi)")
    vis_p.add_argument("--max-nodes", type=int, default=100, help="En fazla düğüm; en çok bağlantılılar çizilir (0 = tümü)")

    subparsers.add_parser("gui", help="(Bonus) Streamlit grafik arayüzünü başlatır")
    return parser


def _run_menu(data_path: Path, from_start_screen: bool = False) -> None:
    # Tembel import: yalnızca ilgili komut çalıştırıldığında modülleri yükler
    from src.ui.komut_satiri_menusu import CLIApp
    from src.uygulama_baglami import create_app_context

    context = create_app_context(data_path)
    CLIApp(context, from_start_screen=from_start_screen).run()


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


def _run_visualize(data_path: Path, graph_choice: str, max_nodes: int) -> None:
    from src.uygulama_baglami import create_app_context
    from src.visualization.static_plots import draw_full_graph

    context = create_app_context(data_path)
    sabitler.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    names = list(_GRAPH_FILES) if graph_choice == "hepsi" else [graph_choice]
    for name in names:
        attribute, file_name = _GRAPH_FILES[name]
        # max_nodes=0 -> tüm düğümler (draw_full_graph None bekler)
        out_path = draw_full_graph(getattr(context.graphs, attribute), sabitler.FIGURES_DIR / file_name, max_nodes=max_nodes or None)
        print(f"Görsel kaydedildi: {out_path}")


def _run_gui() -> None:
    app_path = Path(__file__).resolve().parent / "src" / "ui" / "streamlit_arayuz.py"
    # Aktif Python ortamındaki (venv) streamlit modülünü başlatır
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=True)


def _run_command(args: argparse.Namespace, from_start_screen: bool = False) -> None:
    """Ayrıştırılmış argümanlara göre ilgili işlemi başlatır (komut satırı ve giriş ekranı ortak kullanır)."""
    data_path: Path = getattr(args, "data", sabitler.ACADEMICS_JSON)
    if args.command == "menu": _run_menu(data_path, from_start_screen)
    elif args.command == "collect": _run_collect(args.limit, not args.no_web, args.resume)
    elif args.command == "benchmark": _run_benchmark(data_path, args.repeat)
    elif args.command == "visualize": _run_visualize(data_path, args.graph, args.max_nodes)
    elif args.command == "gui": _run_gui()


# ------------------------------------------------------------------ #
# Giriş ekranı (python main.py, parametresiz)
# ------------------------------------------------------------------ #
def _start_stats() -> list[str]:
    """Giriş ekranındaki "=[ ... ]" satırları: gerçek veriden sayılar (yükleme ~0,15 sn)."""
    from src.uygulama_baglami import create_app_context

    try:
        context = create_app_context(sabitler.ACADEMICS_JSON)
    except (ProjectError, OSError, ValueError) as exc:
        return ["Akademik Uzmanlık Ağı v1.0", f"Veri yüklenemedi: {exc}", "Önce 2) Veri toplama komutunu çalıştırın"]
    academics = context.academics
    universities = len({academic.university for academic in academics})
    areas = len({area for academic in academics for area in academic.areas})
    graphs = context.graphs
    return [
        "Akademik Uzmanlık Ağı v1.0",
        f"{format_number(len(academics))} akademisyen - {universities} üniversite - {areas} çalışma alanı",
        f"4 graf - {format_number(graphs.academic_area.edge_count)} hoca-alan - "
        f"{format_number(graphs.academic_similarity.edge_count)} benzerlik bağlantısı",
        "16 sorgu - 5 komut",
    ]


def _ask_value(prompt: str, default: str = "", number: bool = False) -> str:
    """Giriş ekranında soru sorar; boşsa varsayılanı döndürür, sayı bekleniyorsa geçerli sayı girilene kadar sorar."""
    while True:
        value = input(f"  {prompt}{f' [{default}]' if default else ''}: ").strip() or default
        if not number or not value or value.isdigit():
            return value
        print_error("Lütfen geçerli bir tam sayı girin.")


def _ask_yes(prompt: str) -> bool:
    """Evet/hayır sorusu; varsayılan hayır."""
    return _ask_value(f"{prompt} (e/H)").lower().startswith(("e", "y"))


def _ask_command_args(command: str) -> list[str] | None:
    """Numarayla seçilen komutun parametrelerini tek tek sorar ve main.py argüman listesini döndürür.

    Kullanıcı vazgeçerse (ör. veri toplamayı onaylamazsa) None döner.
    """
    tokens = [command]
    if command == "collect":
        print("  Veri toplama internet ve OpenAlex API bütçesi kullanır; data/processed/academics.json güncellenir.")
        if not _ask_yes("Başlatılsın mı?"):
            return None
        limit = _ask_value("Kaç üniversite işlensin (tümü için boş bırakın)", number=True)
        if limit: tokens += ["--limit", limit]
        if _ask_yes("Web sayfaları atlansın mı (yalnızca OpenAlex)?"): tokens.append("--no-web")
        if _ask_yes("Daha önce tamamlanan üniversiteler atlansın mı?"): tokens.append("--resume")
    elif command == "benchmark":
        tokens += ["--repeat", _ask_value("Her boyut için tekrar sayısı", str(sabitler.BENCHMARK_REPEAT), number=True)]
    elif command == "visualize":
        names = list(_GRAPH_FILES)
        for index, name in enumerate(names, start=1): print(f"    {index}) {name}")
        choice = _ask_value("Graf (1-4, hepsi için boş bırakın)", number=True)
        if choice and not 1 <= int(choice) <= len(names):
            print_error("Geçersiz graf seçimi. Lütfen 1-4 arası bir numara girin.")
            return None
        tokens += ["--graph", names[int(choice) - 1] if choice else "hepsi"]
        tokens += ["--max-nodes", _ask_value("En fazla kaç düğüm çizilsin (tümü için 0)", "100", number=True)]
    print(f"  Komut: python main.py {' '.join(tokens)}")  # Aynı işi doğrudan yapmak için
    return tokens


def _run_start_screen() -> None:
    """Giriş ekranı: main.py komutları numarayla (parametreler sorulur) veya komut yazılarak seçilir.

    Her komut bitince (veya Ctrl+C ile kesilince) bu ekrana dönülür; 0 veya "çıkış" programı kapatır.
    """
    use_color = enable_colors()
    print(format_start_banner(_start_stats(), random.choice(_TIPS), use_color))
    parser = build_arg_parser()
    numbers = {number: command for number, command, _, _ in _START_COMMANDS}

    while True:
        print()
        for number, command, label, options in _START_COMMANDS:
            print(f"   {number}) {label:<26} {colorize(command, '36', use_color)} {options}".rstrip())
        print("   0) Çıkış")
        try:
            line = input(f"\n {colorize('aua', '4', use_color)} > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nÇıkış yapılıyor...")
            return
        if not line:
            continue
        if line.lower() in ("0", "çıkış", "cikis", "exit", "quit"):
            print("\nProgramdan çıkılıyor. İyi çalışmalar!")
            return
        if line.lower() in ("yardım", "yardim", "help", "?"):
            parser.print_help()
            continue

        try:
            if line in numbers:
                tokens = _ask_command_args(numbers[line])
            else:
                # Komut yazıldıysa ("collect --limit 2"); Windows yollarındaki \ işaretleri bozulmasın diye posix=False
                tokens = [token.strip("\"'") for token in shlex.split(line, posix=False)]
                if tokens[0] not in numbers.values():
                    print_error(f"Bilinmeyen komut: '{tokens[0]}'. 0-5 arası bir numara veya komut adı yazın (liste için: yardım).")
                    continue
            if tokens is None:
                continue
            args = parser.parse_args(tokens)
            _run_command(args, from_start_screen=True)
            if args.command == "collect":
                print("\n" + "\n".join(f" + -- --=[ {stat}" for stat in _start_stats()[1:]))  # Güncel sayılar
        except SystemExit:
            pass  # Hatalı parametre (argparse mesajını yazdı) veya veri toplamada hiç veri gelmedi
        except KeyboardInterrupt:
            print("\nİşlem iptal edildi, giriş ekranına dönüldü.")
        except subprocess.CalledProcessError as exc:
            print_error(f"Komut hata koduyla bitti ({exc.returncode}).")
        except ValueError as exc:  # ör. kapanmamış tırnak: collect --data "C:\veri
            print_error(f"Komut okunamadı: {exc}")
        except ProjectError as exc:
            print_error(str(exc))
        except NotImplementedError:
            print_error("Bu komutun arka plan modülleri henüz tamamlanmadı.")


def main() -> None:
    """Argümanları okuyup ilgili işlemi başlatır; argüman yoksa giriş ekranını açar."""
    if load_dotenv is not None: load_dotenv(override=True)  # .env güncellendiğinde yeni API anahtarını kesin yükler
    args = build_arg_parser().parse_args()

    try:
        if args.command is None: _run_start_screen()  # python main.py (parametresiz)
        else: _run_command(args)
    except ProjectError as exc: print_error(str(exc))
    except NotImplementedError: print_error("Bu komutun arka plan modülleri henüz tamamlanmadı.")
    except KeyboardInterrupt: print("\nİşlem iptal edildi.")


if __name__ == "__main__":
    main()
