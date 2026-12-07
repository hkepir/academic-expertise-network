"""
Performans ölçümü.  (Ödev 4.4)

Benzerlik hesabının iki yöntemi (brute force vs inverted index) farklı veri
boyutlarında `time.perf_counter()` ile ölçülür; sonuçlar tablo (CSV + Markdown)
olarak kaydedilir ve raporda kullanılır. Grafik: visualization.static_plots.plot_benchmark
"""
import csv
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from src import sabitler
from src.analysis.benzerlik_hesabi import brute_force_similarities, inverted_index_similarities
from src.models import Academic


@dataclass
class BenchmarkResult:
    """Tek bir ölçüm satırı."""

    n_academics: int
    brute_force_seconds: float
    inverted_index_seconds: float
    brute_force_comparisons: int
    inverted_index_comparisons: int
    results_match: bool

    @property
    def speedup(self) -> float:
        """Hızlı yöntemin kaba kuvvete göre kaç kat hızlı olduğunu döndürür.

        Formül: brute_force_seconds / inverted_index_seconds.
        Örnek : 0.18 sn / 0.06 sn = 3.0 (3 kat hızlanma).
        Sıfıra bölme hatasını önlemek için payda <= 0 ise 0.0 döner.
        """
        if self.inverted_index_seconds <= 0.0:                
            return 0.0
        return self.brute_force_seconds / self.inverted_index_seconds


def time_function(func: Callable, *args, repeat: int = 3, **kwargs) -> tuple[float, object]:
    """Verilen fonksiyonu `repeat` kez çalıştırıp ortalama çalışma süresini ölçer.

    Neden birden fazla kez (`repeat`) çalıştırılır?
        Tek seferlik ölçümler işletim sisteminin anlık arka plan yükünden
        etkilenebilir. Fonksiyonu birkaç kez çalıştırıp ortalamasını almak
        rapor için daha güvenilir bir süre (saniye cinsinden) verir.

    Returns:
        (ortalama_sure_saniye, fonksiyonun_urettigi_sonuc) ikilisi.
    """
    # Tekrar sayısı yanlışlıkla 0 veya negatif verilirse en az 1 kez çalıştır
    run_count = max(1, repeat)
    total_seconds = 0.0
    last_result: object = None

    for _ in range(run_count):
        start_time = time.perf_counter()
        last_result = func(*args, **kwargs)
        end_time = time.perf_counter()
        total_seconds += end_time - start_time

    average_seconds = total_seconds / run_count
    return average_seconds, last_result


def run_similarity_benchmark(
    academics: list[Academic],
    sample_sizes: tuple[int, ...] | None = None,
    repeat: int = 3,
) -> list[BenchmarkResult]:
    """Farklı akademisyen sayılarında kaba kuvvet ve ters indeks yöntemlerini yarıştırır.

    Çalışma şekli:
        1) Denenecek kişi sayılarını belirler (ör. 100, 250, 500 ve tüm veri olan 776 kişi).
        2) Her kişi sayısı için listeden o kadar akademisyen kesip (`subset`) iki yöntemin
           ortalama çalışma süresini `time_function` ile ölçer.
        3) Kaç çift karşılaştırıldığını ve iki yöntemin aynı sonucu üretip üretmediğini
           (`results_match`) BenchmarkResult listesi olarak döndürür.

    Projede kullanım yeri:
        `python main.py benchmark` komutu ve CLI Menü 14 ("Performans testi").
    """
    if not academics:
        return []

    total_academics = len(academics)
    requested_sizes = sample_sizes if sample_sizes is not None else sabitler.BENCHMARK_SAMPLE_SIZES

    # Elimizdeki toplam kişi sayısını aşmayan dilimleri seç ve sonuna tam listeyi de ekle
    sizes_to_test: set[int] = set()
    for size in requested_sizes:
        if 0 < size <= total_academics:
            sizes_to_test.add(size)
    sizes_to_test.add(total_academics)

    results: list[BenchmarkResult] = []
    for size in sorted(sizes_to_test):
        # Listeden ilk `size` kadar akademisyeni kesip al (ör. ilk 100 kişi)
        subset = academics[:size]

        # Yavaş ve hızlı yöntemi kronometreyle ölçüp ortalama sürelerini ve sonuçlarını al
        brute_force_seconds, brute_force_scores = time_function(
            brute_force_similarities, subset, repeat=repeat
        )
        inverted_index_seconds, inverted_index_scores = time_function(
            inverted_index_similarities, subset, repeat=repeat
        )

        # Kaba kuvvet tüm n*(n-1)/2 çifte bakar; ters indeks yalnızca ortak alanı olan çiftleri hesaplar
        brute_force_comparisons = size * (size - 1) // 2
        inverted_index_comparisons = len(inverted_index_scores)

        result_row = BenchmarkResult(
            n_academics=size,
            brute_force_seconds=brute_force_seconds,
            inverted_index_seconds=inverted_index_seconds,
            brute_force_comparisons=brute_force_comparisons,
            inverted_index_comparisons=inverted_index_comparisons,
            results_match=(brute_force_scores == inverted_index_scores),
        )
        results.append(result_row)

    return results


def save_results_csv(results: list[BenchmarkResult], path: Path) -> None:
    """Performans ölçüm sonuçlarını verilen dosya yoluna CSV tablosu olarak kaydeder.

    Çalışma şekli:
        1) Hedef klasör henüz yoksa otomatik oluşturur (`output/reports`).
        2) İlk satıra sütun başlıklarını, sonraki satırlara her ölçümün süre,
           hızlanma (`speedup`), karşılaştırma sayısı ve eşleşme bilgilerini yazar.

    Projede kullanım yeri:
        `python main.py benchmark` komutu ve CLI Menü 14 ("Performans testi").
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        # 1. Satır: Sütun başlıkları
        writer.writerow([
            "n_academics",
            "brute_force_seconds",
            "inverted_index_seconds",
            "speedup",
            "brute_force_comparisons",
            "inverted_index_comparisons",
            "results_match",
        ])

        # Ölçüm satırlarını tek tek dosyaya yaz
        for result_row in results:
            writer.writerow([
                result_row.n_academics,
                f"{result_row.brute_force_seconds:.6f}",
                f"{result_row.inverted_index_seconds:.6f}",
                f"{result_row.speedup:.2f}",
                result_row.brute_force_comparisons,
                result_row.inverted_index_comparisons,
                result_row.results_match,
            ])


def results_to_markdown(results: list[BenchmarkResult]) -> str:
    """Performans ölçüm sonuçlarını rapora yapıştırılabilir Markdown tablosuna çevirir.

    Örnek çıktı:
        | Akademisyen | Brute Force (sn) | Inverted Index (sn) | Hızlanma | BF Çift | II Çift | Eşleşme |
        | --- | --- | --- | --- | --- | --- | --- |
        | 100 | 0.003100 | 0.001050 | 2.95x | 4950 | 1620 | Evet |

    Projede kullanım yeri:
        `python main.py benchmark` çalıştırıldığında ekrana basılır ve raporda kullanılır.
    """
    table_lines = [
        "| Akademisyen | Brute Force (sn) | Inverted Index (sn) | Hızlanma | Brute Force Çift | Inverted Index Çift | Eşleşme |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for result_row in results:
        match_text = "Evet" if result_row.results_match else "Hayır"
        line = (
            f"| {result_row.n_academics} "
            f"| {result_row.brute_force_seconds:.6f} "
            f"| {result_row.inverted_index_seconds:.6f} "
            f"| {result_row.speedup:.2f}x "
            f"| {result_row.brute_force_comparisons} "
            f"| {result_row.inverted_index_comparisons} "
            f"| {match_text} |"
        )
        table_lines.append(line)

    return "\n".join(table_lines)
