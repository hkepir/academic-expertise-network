"""
Performans ölçümü.  (Ödev 4.4)

Benzerlik hesabının iki yöntemi (brute force vs inverted index) farklı veri
boyutlarında `time.perf_counter()` ile ölçülür; sonuçlar tablo (CSV + Markdown)
olarak kaydedilir ve raporda kullanılır. Grafik: visualization.static_plots.plot_benchmark
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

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
        """brute_force / inverted_index oranı."""
        # TODO
        raise NotImplementedError


def time_function(func: Callable, *args, repeat: int = 3, **kwargs) -> tuple[float, object]:
    """Fonksiyonu `repeat` kez çalıştırır; (en iyi/ortalama süre, son sonuç) döndürür."""
    # TODO: time.perf_counter()
    raise NotImplementedError


def run_similarity_benchmark(
    academics: list[Academic],
    sample_sizes: tuple[int, ...] | None = None,
    repeat: int = 3,
) -> list[BenchmarkResult]:
    """Her örnek boyutu için iki yöntemi ölçer ve sonuçların eşit olduğunu doğrular."""
    # TODO
    raise NotImplementedError


def save_results_csv(results: list[BenchmarkResult], path: Path) -> None:
    # TODO
    raise NotImplementedError


def results_to_markdown(results: list[BenchmarkResult]) -> str:
    """Rapora yapıştırılabilir Markdown tablosu üretir."""
    # TODO
    raise NotImplementedError
