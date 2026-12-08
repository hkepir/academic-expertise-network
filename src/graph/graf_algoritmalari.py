"""
Temel graf algoritmaları (kendi Graph sınıfımız üzerinde, NetworkX KULLANMADAN).

    - bfs_shortest_path     : En kısa bağlantı yolu (Ödev 4.2 / 2)
    - bfs_distances         : Başlangıç düğümünden adım uzaklıkları (ego alt graf için - Ödev 4.5)
    - degree_ranking        : Merkezi düğümler / derece sıralaması (Ödev 4.2 / 3)
    - connected_components  : Bağlantılı bileşenler (Ödev 4.2 / 4)
    - component_stats       : Bağlantılı bileşen istatistikleri (Ödev 4.2 / 4)
"""

from collections import Counter, deque

from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import NodeNotFoundError


def bfs_shortest_path(graph: Graph, start: str, goal: str) -> list[str] | None:
    """İki düğüm arasındaki en kısa yolu (adım sayısı olarak) BFS ile bulur.

    collections.deque kuyruğu + parent sözlüğü ile yol geri izlenir.

    Akademisyen–Alan grafında örnek çıktı:
        ["A:T1", "F:Machine Learning", "A:T2", "F:Robotics", "A:T3"]
        -> Ayşe Yılmaz → Machine Learning → John Smith → Robotics → Can Demir

    Returns:
        Başlangıçtan hedefe düğüm kimlikleri listesi; yol yoksa None.
    Raises:
        NodeNotFoundError: start veya goal grafta yoksa.
    """
    # 1) Başlangıç ve hedef düğümlerin grafta var olduğunu doğrula
    if not graph.has_node(start):
        raise NodeNotFoundError(f"Başlangıç düğümü grafta bulunamadı: '{start}'")
    if not graph.has_node(goal):
        raise NodeNotFoundError(f"Hedef düğüm grafta bulunamadı: '{goal}'")

    # Başlangıç ve hedef aynı düğümse 0 adımlı yol olarak tek elemanlı liste döndür
    if start == goal:
        return [start]

    # 2) parent sözlüğü hem ziyaret edilen düğümleri (visited) tutar hem de önceki düğümü saklar
    parent: dict[str, str | None] = {start: None}
    queue: deque[str] = deque([start])

    # 3) Katman katman (BFS) ilerleyerek hedefe giden en az adımlı yolu ara
    while queue:
        current = queue.popleft()
        # Eşit uzunluktaki yollarda her çalıştırmada aynı sonucu üretmek için komşuları sıralı gez
        for neighbor in sorted(graph.neighbors(current)):
            if neighbor in parent:
                continue

            parent[neighbor] = current
            if neighbor == goal:
                # Hedefe ilk ulaşıldığı an en kısa yol bulunmuştur; parent zinciriyle yolu geriye sar
                path: list[str] = []
                step: str | None = goal
                while step is not None:
                    path.append(step)
                    step = parent[step]
                path.reverse()
                return path

            queue.append(neighbor)

    # Kuyruk bittiği halde hedefe ulaşılamadıysa iki düğüm farklı bileşenlerdedir
    return None


def bfs_distances(graph: Graph, start: str, max_depth: int | None = None) -> dict[str, int]:
    """`start`'tan erişilebilen düğümlere olan adım uzaklıkları (`Graph.ego_subgraph` için de kullanılır).

    Args:
        graph:     Üzerinde arama yapılacak graf.
        start:     Başlangıç (merkez) düğüm kimliği.
        max_depth: Maksimum adım sınırı (None ise tüm erişilebilir düğümler taranır).

    Returns:
        {düğüm_id: adım_uzaklığı} sözlüğü (`start` düğümü 0 uzaklıkla dahildir).
    Raises:
        NodeNotFoundError: `start` grafta yoksa.
        ValueError:        `max_depth` negatifse.
    """
    if not graph.has_node(start):
        raise NodeNotFoundError(f"Düğüm grafta bulunamadı: '{start}'")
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
            # Maksimum derinliğe henüz ulaşılmadıysa komşuyu da kuyruğa ekle
            if max_depth is None or next_dist < max_depth:
                queue.append(neighbor)

    return distances


def degree_ranking(
    graph: Graph,
    node_type: NodeType | None = None,
    top_n: int | None = 10,
    weighted: bool = False,
) -> list[tuple[str, float]]:
    """Dereceye göre azalan sıralı (düğüm_id, derece) listesi döndürür.

    Örn. Akademisyen–Alan grafında:
        node_type=NodeType.ACADEMIC -> en çok alanda çalışan hocalar
        node_type=NodeType.AREA     -> en çok hocanın çalıştığı popüler alanlar

    Args:
        graph:     İncelenecek graf.
        node_type: Yalnızca belirli türdeki düğümleri seçer (None ise tüm düğümler).
        top_n:     Döndürülecek en yüksek dereceli düğüm sayısı (None ise tümü, <=0 ise []).
        weighted:  True ise kenar ağırlıkları toplamı (`weighted_degree`),
                   False ise komşu sayısı (`degree`) kullanılır.
    """
    if top_n is not None and top_n <= 0:
        return []

    # Ağırlıklı veya ağırlıksız derece metodunu seç
    degree_fn = graph.weighted_degree if weighted else graph.degree
    scores: list[tuple[str, float]] = [
        (node_id, degree_fn(node_id))
        for node_id in graph.nodes(node_type)
    ]

    # Önce dereceye göre büyükten küçüğe (-item[1]), eşitlikte düğüm kimliğine göre alfabetik sırala
    scores.sort(key=lambda item: (-item[1], item[0]))
    return scores if top_n is None else scores[:top_n]


def connected_components(graph: Graph) -> list[set[str]]:
    """Tüm bağlantılı bileşenleri kişi/düğüm sayısına göre büyükten küçüğe sıralı döndürür.

    Büyük ağlarda Python özyineleme (recursion) sınırına takılmamak için iteratif BFS kullanılır.
    """
    visited: set[str] = set()
    components: list[set[str]] = []

    for start_node in graph.nodes():
        if start_node in visited:
            continue

        # Henüz ziyaret edilmemiş her düğüm yeni bir bağlantılı bileşen başlatır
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

    # En kalabalık bileşen en başta; eşit boyuttakiler en küçük düğüm kimliğine göre sıralı
    components.sort(key=lambda comp: (-len(comp), min(comp)))
    return components


def component_stats(graph: Graph) -> dict:
    """Bağlantılı bileşen istatistiklerini hesaplar (`QueryService.component_summary` ile tam uyumlu).

    Returns:
        - node_count             : Graftaki toplam düğüm sayısı (int)
        - component_count        : Toplam bağlantılı bileşen / grup sayısı (int)
        - largest_component_size : En büyük bileşendeki düğüm sayısı (int)
        - smallest_component_size: En küçük bileşendeki düğüm sayısı (int)
        - isolated_count         : Tek kişilik / izole düğüm sayısı (int)
        - is_connected           : Ağ tek parça halinde bağlantılı mı? (bool)
        - component_sizes        : Büyükten küçüğe tüm bileşen boyutları (list[int])
        - size_distribution      : {boyut: o_boyuttaki_bileşen_sayısı} dağılımı (dict[int, int])
    """
    components = connected_components(graph)
    sizes = [len(comp) for comp in components]
    counts = Counter(sizes)

    # Boyut dağılımını büyük gruptan küçüğe okunabilir sırada oluştur
    size_distribution = {size: counts[size] for size in sorted(counts, reverse=True)}

    return {
        "node_count": sum(sizes),
        "component_count": len(components),
        "largest_component_size": sizes[0] if sizes else 0,
        "smallest_component_size": sizes[-1] if sizes else 0,
        "isolated_count": counts.get(1, 0),
        "is_connected": len(components) <= 1,
        "component_sizes": sizes,
        "size_distribution": size_distribution,
    }
