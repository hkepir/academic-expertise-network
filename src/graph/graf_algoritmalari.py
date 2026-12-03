"""
Temel graf algoritmaları (kendi Graph sınıfımız üzerinde, NetworkX KULLANMADAN).

    - bfs_shortest_path     : En kısa bağlantı yolu (Ödev 4.2 / 2)
    - bfs_distances         : Başlangıç düğümünden adım uzaklıkları (ego alt graf için)
    - degree_ranking        : Merkezi düğümler / derece sıralaması (Ödev 4.2 / 3)
    - connected_components  : Bağlantılı bileşenler (Ödev 4.2 / 4)
    - component_stats       : Bağlantılı bileşen istatistikleri
"""

from collections import Counter, deque

from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import NodeNotFoundError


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
    if not graph.has_node(start):
        raise NodeNotFoundError(f"Başlangıç düğümü grafta bulunamadı: '{start}'")
    if not graph.has_node(goal):
        raise NodeNotFoundError(f"Hedef düğüm grafta bulunamadı: '{goal}'")

    if start == goal:
        return [start]

    # parent sözlüğü hem ziyaret edilen düğümleri tutar hem de yolu geri izlemeyi sağlar
    parent: dict[str, str | None] = {start: None}
    queue: deque[str] = deque([start])

    while queue:
        current = queue.popleft()
        for neighbor in graph.neighbors(current):
            if neighbor not in parent:
                parent[neighbor] = current
                if neighbor == goal:
                    # Hedefe ulaşıldı; parent üzerinden geriye doğru yolu oluştur
                    path: list[str] = []
                    step: str | None = goal
                    while step is not None:
                        path.append(step)
                        step = parent[step]
                    path.reverse()
                    return path
                queue.append(neighbor)

    return None


def bfs_distances(graph: Graph, start: str, max_depth: int | None = None) -> dict[str, int]:
    """`start`'tan erişilebilen düğümlere olan adım uzaklıkları (ego graf için de kullanılır).

    Raises:
        NodeNotFoundError: start grafta yoksa.
        ValueError: max_depth negatifse.
    """
    if not graph.has_node(start):
        raise NodeNotFoundError(f"Düğüm grafta bulunamadı: '{start}'")
    if max_depth is not None and max_depth < 0:
        raise ValueError("max_depth negatif olamaz.")

    distances: dict[str, int] = {start: 0}
    queue: deque[str] = deque([start])

    while queue:
        current = queue.popleft()
        current_dist = distances[current]

        # İstenen maksimum derinliğe ulaşıldıysa komşularına daha fazla inme
        if max_depth is not None and current_dist >= max_depth:
            continue

        for neighbor in graph.neighbors(current):
            if neighbor not in distances:
                distances[neighbor] = current_dist + 1
                queue.append(neighbor)

    return distances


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
    if top_n <= 0:
        return []

    candidate_nodes = graph.nodes(node_type)
    scores: list[tuple[str, float]] = [
        (
            node_id,
            graph.weighted_degree(node_id) if weighted else graph.degree(node_id),
        )
        for node_id in candidate_nodes
    ]

    # Önce dereceye göre büyükten küçüğe, eşitlikte düğüm kimliğine göre alfabetik sırala
    scores.sort(key=lambda item: (-item[1], item[0]))
    return scores[:top_n]


def connected_components(graph: Graph) -> list[set[str]]:
    """Tüm bağlantılı bileşenleri büyükten küçüğe sıralı döndürür (iteratif BFS ile)."""
    visited: set[str] = set()
    components: list[set[str]] = []

    for node in graph.nodes():
        if node in visited:
            continue

        # Ziyaret edilmemiş her düğümden yeni bir bileşen başlat
        component: set[str] = {node}
        visited.add(node)
        queue: deque[str] = deque([node])

        while queue:
            current = queue.popleft()
            for neighbor in graph.neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    component.add(neighbor)
                    queue.append(neighbor)

        components.append(component)

    # En kalabalık bileşen ilk sırada olacak şekilde sırala
    components.sort(key=len, reverse=True)
    return components


def component_stats(graph: Graph) -> dict:
    """Bileşen istatistikleri: bileşen sayısı, en büyük bileşen boyutu,
    tekil (izole) düğüm sayısı, boyut dağılımı."""
    components = connected_components(graph)
    sizes = [len(comp) for comp in components]

    return {
        "component_count": len(components),
        "largest_component_size": sizes[0] if sizes else 0,
        "smallest_component_size": sizes[-1] if sizes else 0,
        "isolated_count": sum(1 for size in sizes if size == 1),
        "is_connected": len(components) <= 1,
        "component_sizes": sizes,
        "size_distribution": dict(Counter(sizes)),
    }
