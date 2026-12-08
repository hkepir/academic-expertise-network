"""
Temel graf algoritmaları (kendi Graph sınıfımız üzerinde, NetworkX KULLANMADAN).

    - bfs_shortest_path     : En kısa bağlantı yolu (Ödev 4.2 / 2)
    - bfs_distances         : Başlangıç düğümünden adım uzaklıkları (ego alt graf için - Ödev 4.5)
    - degree_ranking        : Merkezi düğümler / derece sıralaması (Ödev 4.2 / 3)
    - connected_components  : Bağlantılı bileşenler (Ödev 4.2 / 4)
    - component_stats       : Bağlantılı bileşen istatistikleri (Ödev 4.2 / 4)
"""

from collections import Counter, deque  # Counter: frekans sayımı, deque: O(1) hızlı FIFO kuyruğu

from src.graph.graf_sozlugu import Graph, NodeType  # Kendi graf sınıfımız ve düğüm türü enum'ı
from src.utils.exceptions import NodeNotFoundError  # Olmayan düğüm istisnası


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
    # Başlangıç veya hedef düğüm grafta yoksa aramaya başlamadan hata fırlat
    if not graph.has_node(start):
        raise NodeNotFoundError(f"Başlangıç düğümü grafta bulunamadı: '{start}'")
    if not graph.has_node(goal):
        raise NodeNotFoundError(f"Hedef düğüm grafta bulunamadı: '{goal}'")

    # Başlangıç ve hedef aynıysa adım atmaya gerek yok; tek düğümlük yolu döndür
    if start == goal:
        return [start]

    parent: dict[str, str | None] = {start: None}    # parent sözlüğü: {düğüm: ona_geldiğimiz_önceki_düğüm}; start'ın öncesi olmadığı için None

    queue: deque[str] = deque([start])    # BFS kuyruğu: ilk giren ilk çıkar 


    while queue:  # Kuyrukta incelenecek düğüm kaldığı sürece katman katman ilerle
        current = queue.popleft()  # Sıradaki en yakın düğümü kuyruğun başından çek

        # Komşuları alfabetik sırayla gez (eşit uzunluktaki yollarda her zaman aynı yol seçilsin)
        for neighbor in sorted(graph.neighbors(current)):
            if neighbor in parent:  # Daha önce ziyaret edildiyse tekrar kuyruğa ekleme (döngüyü önler)
                continue

            parent[neighbor] = current  # Bu komşuya 'current' düğümü üzerinden ulaştığımızı kaydet

            if neighbor == goal:  # Hedefi ilk gördüğümüz an BFS gereği en kısa yol kesinleşmiştir
                path: list[str] = []  # Yolu tutacak boş liste
                step: str | None = goal  # Hedeften başlayıp geriye doğru yürüyeceğiz
                while step is not None:  # Başlangıç düğümünün parent'ı olan None'a gelene kadar dön
                    path.append(step)  # Mevcut adımı listeye ekle
                    step = parent[step]  # Bir önceki (ebeveyn) düğüme geç
                path.reverse()  # Hedeften başlangıca dizilen listeyi ters çevir (başlangıç -> hedef)
                return path  # En kısa yolu döndür

            queue.append(neighbor)  # Hedef değilse kendi komşularını gezmek üzere kuyruğun sonuna ekle

    # Kuyruk tamamen boşaldıysa iki düğüm arasında hiçbir bağlantı yolu yoktur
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
    if not graph.has_node(start):  # Merkez düğüm grafta mevcut değilse hata fırlat
        raise NodeNotFoundError(f"Düğüm grafta bulunamadı: '{start}'")
    if max_depth is not None and max_depth < 0:  # Negatif adım sayısı mantıksız olduğundan reddet
        raise ValueError(f"max_depth negatif olamaz: {max_depth}")

    distances: dict[str, int] = {start: 0}  # Başlangıç düğümünün kendisine uzaklığı 0 adımdır
    if max_depth == 0:  # Yarıçap 0 istendiyse yalnızca merkez düğümü döndür
        return distances

    queue: deque[str] = deque([start])  # BFS kuyruğunu merkez düğümle başlat
    while queue:  # Kuyruk boşalana kadar gez
        current = queue.popleft()  # Sıradaki düğümü al
        next_dist = distances[current] + 1  # Komşularının uzaklığı mevcut düğümün 1 fazlasıdır

        for neighbor in sorted(graph.neighbors(current)):  # Tüm komşuları sırayla kontrol et
            if neighbor in distances:  # Zaten daha kısa/eşit adımda görüldüyse atla
                continue
            distances[neighbor] = next_dist  # Komşunun başlangıca olan en kısa adım sayısını kaydet
            # Sınır yoksa veya henüz maksimum derinlik sınırına dayanmadıysak kuyruğa ekle
            if max_depth is None or next_dist < max_depth:
                queue.append(neighbor)

    return distances  # Erişilen tüm düğümleri adım uzaklıklarıyla döndür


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
    if top_n is not None and top_n <= 0:  # 0 veya negatif adet istendiyse boş liste döndür
        return []

    # weighted=True ise kenar ağırlıkları toplamını, False ise komşu sayısını hesaplayan metodu seç
    degree_fn = graph.weighted_degree if weighted else graph.degree

    # İstenen türdeki her düğüm için (düğüm_kodu, derece_değeri) ikililerini oluştur
    scores: list[tuple[str, float]] = [
        (node_id, degree_fn(node_id))
        for node_id in graph.nodes(node_type)
    ]

    # -item[1]: dereceye göre büyükten küçüğe; item[0]: derece eşitse düğüm koduna göre A->Z sırala
    scores.sort(key=lambda item: (-item[1], item[0]))
    return scores if top_n is None else scores[:top_n]  # Sınır yoksa tümünü, varsa ilk top_n kaydı ver


def connected_components(graph: Graph) -> list[set[str]]:
    """Tüm bağlantılı bileşenleri kişi/düğüm sayısına göre büyükten küçüğe sıralı döndürür.

    Büyük ağlarda Python özyineleme (recursion) sınırına takılmamak için iteratif BFS kullanılır.
    """
    visited: set[str] = set()  # Hangi düğümlerin bir bileşene dahil edildiğini tutan küme
    components: list[set[str]] = []  # Bulunan her bağımsız grubu (küme olarak) tutacak liste

    for start_node in graph.nodes():  # Graftaki tüm düğümleri tek tek kontrol et
        if start_node in visited:  # Bu düğüm daha önce bulunan bir grubun parçasıysa atla
            continue

        # Ziyaret edilmemiş düğüm bulundu: yeni bir bağlantılı bileşen (alt grup) başlat
        component: set[str] = {start_node}  # Bu gruba ait düğümleri tutacak küme
        visited.add(start_node)  # Başlangıç düğümünü genel ziyaret kümesine işle
        queue: deque[str] = deque([start_node])  # Bu grubun tamamını taramak için BFS kuyruğu kur

        while queue:  # Bu gruptan erişilebilen tüm düğümler bitene kadar dön
            current = queue.popleft()  # Kuyruktan sıradaki düğümü çek
            for neighbor in graph.neighbors(current):  # Komşularına bak
                if neighbor not in visited:  # Henüz keşfedilmemiş bir komşuysa aynı gruba kat
                    visited.add(neighbor)  # Tekrar bakmamak için ziyaret edildi işaretle
                    component.add(neighbor)  # Mevcut bileşen kümesine ekle
                    queue.append(neighbor)  # Onun da komşularını bulmak için kuyruğa at

        components.append(component)  # Tamamlanan bileşeni ana listeye kaydet

    # Bileşenleri eleman sayısına göre büyükten küçüğe (-len), eşitse en küçük kimliğe göre sırala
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
    components = connected_components(graph)  # Önce tüm bağlantılı bileşenleri büyükten küçüğe bul
    sizes = [len(comp) for comp in components]  # Her bileşenin düğüm sayısını listeye çıkar
    counts = Counter(sizes)  # Hangi boyuttan kaç adet bileşen olduğunu say (ör. {678: 1, 1: 98})

    # Boyut dağılım sözlüğünü büyük gruptan küçük gruba doğru sıralı oluştur
    size_distribution = {size: counts[size] for size in sorted(counts, reverse=True)}

    return {
        "node_count": sum(sizes),  # Tüm bileşenlerdeki toplam düğüm sayısı
        "component_count": len(components),  # Birbirinden kopuk toplam grup (bileşen) adedi
        "largest_component_size": sizes[0] if sizes else 0,  # sizes sıralı olduğu için ilk eleman en büyüktür
        "smallest_component_size": sizes[-1] if sizes else 0,  # Son eleman en küçük bileşen boyutudur
        "isolated_count": counts.get(1, 0),  # Boyutu 1 olan (kimseyle bağı olmayan) tekil düğüm sayısı
        "is_connected": len(components) <= 1,  # Tek bileşen varsa (veya boşsa) kopuk grup yoktur
        "component_sizes": sizes,  # Tüm grupların kişi sayıları listesi
        "size_distribution": size_distribution,  # Boyut -> grup adedi özeti
    }
