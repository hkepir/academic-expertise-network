"""
Temel graf algoritmaları (kendi Graph sınıfımız üzerinde, NetworkX KULLANMADAN).

    - bfs_shortest_path     : En kısa bağlantı yolu (Ödev 4.2 / 2)
    - bfs_distances         : Adım uzaklıkları / ego alt graf yardımcısı (Ödev 4.5)
    - degree_ranking        : Merkezi düğümler / derece (Ödev 4.2 / 3)
    - connected_components  : Bağlantılı bileşenler (Ödev 4.2 / 4)
    - component_stats       : Bağlantılı bileşen istatistikleri (Ödev 4.2 / 4)
"""

from collections import Counter, deque

from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import NodeNotFoundError


def _ensure_node_exists(graph: Graph, node_id: str) -> None:
    """Verilen düğüm kimliği grafta yoksa NodeNotFoundError fırlatır."""
    if not graph.has_node(node_id):
        raise NodeNotFoundError(f"Düğüm grafta bulunamadı: '{node_id}'")


def bfs_shortest_path(graph: Graph, start: str, goal: str) -> list[str] | None:
    """İki düğüm arasındaki en kısa yolu (adım sayısı olarak) BFS ile bulur.

    collections.deque kuyruğu + parent sözlüğü ile yol geri izlenir.

    Akademisyen–Alan grafında örnek çıktı:
        ["A:1", "F:Machine Learning", "A:2", "F:Robotics", "A:3"]
        -> Ayşe Yılmaz → Machine Learning → John Smith → Robotics → Can Demir

    Returns:
        Başlangıçtan hedefe düğüm kimlikleri listesi; yol yoksa None.
    Raises:
        NodeNotFoundError: start veya goal grafta yoksa.
    """
    _ensure_node_exists(graph, start)
    _ensure_node_exists(graph, goal)

    if start == goal:
        return [start]

    queue: deque[str] = deque([start])
    # parent sözlüğü hem ziyaret edilen düğümleri tutar hem de yolu geri izlemeyi sağlar
    parent: dict[str, str | None] = {start: None}

    while queue:
        current = queue.popleft()
        # Eşit uzunluktaki yollarda deterministik sonuç üretmek için komşular sıralı gezilir
        for neighbor in sorted(graph.neighbors(current)):
            if neighbor in parent:
                continue
            parent[neighbor] = current
            if neighbor == goal:
                path: list[str] = []
                node: str | None = goal
                while node is not None:
                    path.append(node)
                    node = parent[node]
                path.reverse()
                return path
            queue.append(neighbor)

    return None


def bfs_distances(graph: Graph, start: str, max_depth: int | None = None) -> dict[str, int]:
    """`start`'tan erişilebilen düğümlere olan adım uzaklıkları (ego graf için de kullanılır).

    Args:
        graph:     Üzerinde arama yapılacak graf.
        start:     Başlangıç (merkez) düğüm kimliği.
        max_depth: İsteğe bağlı maksimum adım sınırı (None ise sınırsız).

    Returns:
        {düğüm_id: adım_uzaklığı} sözlüğü (`start` düğümü 0 uzaklıkla dahildir).
    Raises:
        NodeNotFoundError: `start` grafta yoksa.
        ValueError:        `max_depth` negatif verilirse.
    """
    _ensure_node_exists(graph, start)
    if max_depth is not None and max_depth < 0:
        raise ValueError(f"max_depth negatif olamaz: {max_depth}")

    distances: dict[str, int] = {start: 0}
    if max_depth == 0:
        return distances

    queue: deque[str] = deque([start])
    while queue:
        current = queue.popleft()
        next_dist = distances[current] + 1

        for neighbor in sorted(graph.neighbors(current)):
            if neighbor in distances:
                continue
            distances[neighbor] = next_dist
            if max_depth is None or next_dist < max_depth:
                queue.append(neighbor)

    return distances


def degree_ranking(
    graph: Graph,
    node_type: NodeType | None = None,
    top_n: int | None = 10,
    weighted: bool = False,
) -> list[tuple[str, float]]:
    """Dereceye göre azalan sıralı (düğüm, derece) listesi.

    Örn. Akademisyen–Alan grafında:
        node_type=ACADEMIC -> en çok alanda çalışan hocalar
        node_type=AREA     -> en çok hocanın çalıştığı alanlar

    Args:
        graph:     İncelenecek graf.
        node_type: Yalnızca belirli türdeki düğümleri filtreler (None ise tüm düğümler).
        top_n:     Döndürülecek maksimum kayıt sayısı (None ise tümünü döndürür).
        weighted:  True ise kenar ağırlıkları toplamı (`weighted_degree`),
                   False ise komşu sayısı (`degree`) kullanılır.

    Returns:
        Dereceye göre büyükten küçüğe (eşitlikte düğüm kimliğine göre alfabetik) sıralı liste.
    Raises:
        ValueError: `top_n` negatif verilirse.
    """
    if top_n is not None:
        if top_n < 0:
            raise ValueError(f"top_n negatif olamaz: {top_n}")
        if top_n == 0:
            return []

    degree_fn = graph.weighted_degree if weighted else graph.degree
    ranked: list[tuple[str, float]] = [
        (node_id, degree_fn(node_id))
        for node_id in graph.nodes(node_type)
    ]
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return ranked if top_n is None else ranked[:top_n]


def connected_components(graph: Graph) -> list[set[str]]:
    """Tüm bağlantılı bileşenleri büyükten küçüğe sıralı döndürür (BFS ile).

    Derin graflarda özyineleme (recursion) sınırına takılmamak için iteratif BFS kullanılır.
    Eşit boyuttaki bileşenler en küçük düğüm kimliğine göre deterministik sıralanır.
    """
    visited: set[str] = set()
    components: list[set[str]] = []

    for start_node in graph.nodes():
        if start_node in visited:
            continue

        component: set[str] = {start_node}
        visited.add(start_node)
        queue: deque[str] = deque([start_node])

        while queue:
            current = queue.popleft()
            for neighbor in graph.neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    component.add(neighbor)
                    queue.append(neighbor)

        components.append(component)

    components.sort(key=lambda comp: (-len(comp), min(comp)))
    return components


def component_stats(graph: Graph) -> dict:
    """Bileşen istatistikleri: bileşen sayısı, en büyük bileşen boyutu,
    tekil (izole) düğüm sayısı, boyut dağılımı.

    Returns:
        Aşağıdaki anahtarları içeren özet sözlüğü:
            - node_count             : Toplam düğüm sayısı (int)
            - component_count        : Bağlantılı bileşen sayısı (int)
            - is_connected           : Graf tek parça mı? (bool; boş grafta False)
            - largest_component_size : En büyük bileşendeki düğüm sayısı (int)
            - smallest_component_size: En küçük bileşendeki düğüm sayısı (int)
            - isolated_node_count    : Tekil / izole (boyutu 1 olan) düğüm sayısı (int)
            - component_sizes        : Büyükten küçüğe bileşen boyutları (list[int])
            - size_distribution      : {boyut: bileşen_sayısı} dağılımı (dict[int, int])
    """
    components = connected_components(graph)
    sizes = [len(comp) for comp in components]
    counts = Counter(sizes)
    size_distribution = {size: counts[size] for size in sorted(counts, reverse=True)}

    return {
        "node_count": sum(sizes),
        "component_count": len(components),
        "is_connected": len(components) == 1,
        "largest_component_size": sizes[0] if sizes else 0,
        "smallest_component_size": sizes[-1] if sizes else 0,
        "isolated_node_count": counts.get(1, 0),
        "component_sizes": sizes,
        "size_distribution": size_distribution,
    }
