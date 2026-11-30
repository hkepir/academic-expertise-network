"""
Temel graf algoritmaları (kendi Graph sınıfımız üzerinde, NetworkX KULLANMADAN).

    - bfs_shortest_path     : En kısa bağlantı yolu (Ödev 4.2 / 2)
    - degree_ranking        : Merkezi düğümler / derece (Ödev 4.2 / 3)
    - connected_components  : Bağlantılı bileşenler (Ödev 4.2 / 4)
"""

from src.graph.graf_sozlugu import Graph, NodeType


def bfs_shortest_path(graph: Graph, start: str, goal: str) -> list[str] | None:
    """İki düğüm arasındaki en kısa yolu (adım sayısı olarak) BFS ile bulur.

    collections.deque kuyruğu + parent sözlüğü ile yol geri izlenir.

    Akademisyen–Alan grafında örnek çıktı:
        ["A:1", "F:Machine Learning", "A:2", "F:Robotics", "A:3"]
        -> Ayşe Yılmaz → Machine Learning → John Smith → Robotics → Can Demir

    Returns:
        Düğüm listesi; yol yoksa None.
    Raises:
        NodeNotFoundError: start veya goal grafta yoksa.
    """
    # TODO
    raise NotImplementedError


def bfs_distances(graph: Graph, start: str, max_depth: int | None = None) -> dict[str, int]:
    """`start`'tan erişilebilen düğümlere olan adım uzaklıkları (ego graf için de kullanılır)."""
    # TODO
    raise NotImplementedError


def degree_ranking(
    graph: Graph,
    node_type: NodeType | None = None,
    top_n: int = 10,
    weighted: bool = False,
) -> list[tuple[str, float]]:
    """Dereceye göre azalan sıralı (düğüm, derece) listesi.

    Örn. Akademisyen–Alan grafında:
        node_type=ACADEMIC -> en çok alanda çalışan hocalar
        node_type=AREA     -> en çok hocanın çalıştığı alanlar
    """
    # TODO
    raise NotImplementedError


def connected_components(graph: Graph) -> list[set[str]]:
    """Tüm bağlantılı bileşenleri büyükten küçüğe sıralı döndürür (BFS/DFS ile)."""
    # TODO
    raise NotImplementedError


def component_stats(graph: Graph) -> dict:
    """Bileşen istatistikleri: bileşen sayısı, en büyük bileşen boyutu,
    tekil (izole) düğüm sayısı, boyut dağılımı."""
    # TODO
    raise NotImplementedError
