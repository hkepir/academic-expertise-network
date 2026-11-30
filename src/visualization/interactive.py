"""
(BONUS) Etkileşimli graf görünümü (pyvis).

Tarayıcıda açılan, yakınlaştırılabilir ve düğümlerine tıklanabilen HTML ağ
çıktısı üretir (output/interactive/*.html). Düğüm üzerine gelince alanlar /
üniversite gibi bilgiler tooltip olarak gösterilir.
"""

from pathlib import Path

from src.graph.graf_sozlugu import Graph

def export_interactive(
    graph: Graph,
    output_path: Path,
    center: str | None = None,
    radius: int = 1,
    open_browser: bool = False,
) -> Path:
    """Grafı (veya `center` verilirse ego alt grafını) pyvis HTML'i olarak kaydeder."""
    # TODO: from pyvis.network import Network
    raise NotImplementedError
