"""
(BONUS) Topluluk tespiti.

Akademisyen benzerlik grafında NetworkX topluluk tespiti fonksiyonlarıyla
(ör. networkx.algorithms.community.louvain_communities / greedy_modularity_communities)
grupları bulur ve grupların üniversite sınırlarını aşıp aşmadığını inceler.
"""

from dataclasses import dataclass

from src.graph.graf_sozlugu import Graph
from src.models import Academic


@dataclass
class CommunityInfo:
    """Bir topluluğun özeti."""

    index: int
    size: int
    universities: dict[str, int]   # üniversite -> topluluktaki hoca sayısı
    top_areas: list[tuple[str, int]]

    @property
    def university_count(self) -> int:
        """Topluluk kaç farklı üniversiteyi kapsıyor? (>1 ise sınır aşıyor)"""
        # TODO
        raise NotImplementedError


def detect_communities(similarity_graph: Graph, method: str = "louvain") -> list[set[str]]:
    """Graph.to_networkx() + NetworkX topluluk algoritması."""
    # TODO
    raise NotImplementedError


def analyze_communities(communities: list[set[str]], academics: list[Academic]) -> list[CommunityInfo]:
    """Her topluluğun üniversite dağılımını ve baskın alanlarını çıkarır."""
    # TODO
    raise NotImplementedError
