"""
Uygulama bağlamı (facade).

Veriyi yükleme -> 4 grafı kurma -> QueryService oluşturma adımlarını tek
noktada toplar. CLI, Streamlit ve benchmark aynı fonksiyonu kullanır;
böylece başlatma mantığı tekrar yazılmaz.
"""

from dataclasses import dataclass
from pathlib import Path

from src import sabitler
from src.analysis.sorgu_sinifi import QueryService
from src.data_layer.veri_dogrulama import LoadReport
from src.graph.graf_olusturucu import GraphSet
from src.models import Academic


@dataclass
class AppContext:
    """Çalışan uygulamanın ihtiyaç duyduğu her şey."""

    academics: list[Academic]
    graphs: GraphSet
    queries: QueryService
    load_report: LoadReport


def create_app_context(data_path: Path = sabitler.ACADEMICS_JSON) -> AppContext:
    """Veriyi okur (hatalı satırları raporlar), grafları kurar, servisleri hazırlar.

    Raises:
        DataLoadError: Veri dosyası okunamazsa.
    """
    # TODO: DataLoader().load(path) -> build_all_graphs(...) -> QueryService(...)
    raise NotImplementedError
