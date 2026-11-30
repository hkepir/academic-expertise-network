"""
Aynı veriden 4 farklı grafı kuran oluşturucular.  (Ödev bölüm 3)

| Graf                     | Düğümler                | Kenar                               | Ağırlık                       |
|--------------------------|-------------------------|-------------------------------------|-------------------------------|
| 1. Akademisyen–Alan      | Akademisyen + Alan      | Akademisyen -> çalıştığı alan       | Yok (1.0)                     |
| 2. Akademisyen Benzerlik | Akademisyen             | En az 1 ortak alanı olan iki kişi   | Jaccard (ve ortak alan sayısı)|
| 3. Alan                  | Alan                    | Aynı hocada birlikte görülen alanlar| Birlikte görülme sayısı       |
| 4. Üniversite–Alan       | Üniversite + Alan       | Üniversite -> hocalarının alanları  | O alandaki hoca sayısı        |
"""

from dataclasses import dataclass

from src.graph.graf_sozlugu import Graph
from src.models import Academic


# ---------------------------------------------------------------------- #
# Düğüm kimliği yardımcıları (önekli id üretimi)
# ---------------------------------------------------------------------- #
def academic_node(academic_id: str) -> str:
    """"A123" -> "A:A123" """
    # TODO: config.ACADEMIC_PREFIX
    raise NotImplementedError


def area_node(area: str) -> str:
    """"Machine Learning" -> "F:Machine Learning" """
    # TODO
    raise NotImplementedError


def university_node(university: str) -> str:
    """"BTÜ" -> "U:BTÜ" """
    # TODO
    raise NotImplementedError


def strip_prefix(node_id: str) -> str:
    """Önekli düğüm kimliğinden asıl değeri döndürür."""
    # TODO
    raise NotImplementedError


# ---------------------------------------------------------------------- #
# Graf oluşturucular
# ---------------------------------------------------------------------- #
def build_academic_area_graph(academics: list[Academic]) -> Graph:
    """1. Akademisyen–Alan grafı: her hoca ve her farklı alan bir düğüm; hoca -> alanları."""
    # TODO
    raise NotImplementedError


def build_academic_similarity_graph(academic_area_graph: Graph, academics: list[Academic]) -> Graph:
    """2. Akademisyen benzerlik grafı.

    Algoritma (ödevde tarif edildiği gibi):
        - Akademisyen–Alan grafında her alan düğümünün komşuları = o alandaki hocalar.
        - Her alan için bu listedeki her (A, B) çiftinin ortak alan sayacı +1.
        - Jaccard = ortak / (|alan(A)| + |alan(B)| - ortak)
        - Kenar ağırlığı = Jaccard; ortak alan sayısı kenar niteliği olarak da tutulabilir.
    """
    # TODO
    raise NotImplementedError


def build_area_graph(academics: list[Academic]) -> Graph:
    """3. Alan grafı: her hocanın alan listesindeki her (alan1, alan2) çifti için ağırlık +1."""
    # TODO: itertools.combinations(sorted(areas), 2)
    raise NotImplementedError


def build_university_area_graph(academics: list[Academic]) -> Graph:
    """4. Üniversite–Alan grafı: her hocanın her alanı için (üniversite, alan) ağırlığı +1."""
    # TODO
    raise NotImplementedError


# ---------------------------------------------------------------------- #
# Hepsini bir arada tutan yapı
# ---------------------------------------------------------------------- #
@dataclass
class GraphSet:
    """Uygulamadaki 4 grafı birlikte taşır."""

    academic_area: Graph
    academic_similarity: Graph
    area: Graph
    university_area: Graph

    def summaries(self) -> list[str]:
        """Her grafın düğüm/kenar özetini döndürür."""
        # TODO
        raise NotImplementedError


def build_all_graphs(academics: list[Academic]) -> GraphSet:
    """4 grafı doğru sırayla kurar (benzerlik grafı, Akademisyen–Alan grafına bağımlıdır)."""
    # TODO
    raise NotImplementedError
