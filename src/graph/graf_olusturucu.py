"""
Aynı veriden 4 farklı grafı kuran oluşturucular.  (Ödev bölüm 3)

| Graf                     | Düğümler                | Kenar                               | Ağırlık                       |
|--------------------------|-------------------------|-------------------------------------|-------------------------------|
| 1. Akademisyen–Alan      | Akademisyen + Alan      | Akademisyen -> çalıştığı alan       | Yok (1.0)                     |
| 2. Akademisyen Benzerlik | Akademisyen             | En az 1 ortak alanı olan iki kişi   | Jaccard (ve ortak alan sayısı)|
| 3. Alan                  | Alan                    | Aynı hocada birlikte görülen alanlar| Birlikte görülme sayısı       |
| 4. Üniversite–Alan       | Üniversite + Alan       | Üniversite -> hocalarının alanları  | O alandaki hoca sayısı        |
"""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations

from src import sabitler
from src.graph.graf_sozlugu import Graph, NodeType
from src.models import Academic

# Düğüm kimliklerinden önek temizlerken kontrol edilecek bilinen önekler ("A:", "F:", "U:")
_KNOWN_PREFIXES: tuple[str, ...] = (
    sabitler.ACADEMIC_PREFIX,
    sabitler.AREA_PREFIX,
    sabitler.UNIVERSITY_PREFIX,
)


# ---------------------------------------------------------------------- #
# Düğüm kimliği yardımcıları (önekli id üretimi)
# ---------------------------------------------------------------------- #
def academic_node(academic_id: str) -> str:
    """Akademisyen kimliğine 'A:' öneki ekler ("A123" -> "A:A123")."""
    return f"{sabitler.ACADEMIC_PREFIX}{academic_id}"


def area_node(area: str) -> str:
    """Çalışma alanı adına 'F:' öneki ekler ("Machine Learning" -> "F:Machine Learning")."""
    return f"{sabitler.AREA_PREFIX}{area}"


def university_node(university: str) -> str:
    """Üniversite adına 'U:' öneki ekler ("BTÜ" -> "U:BTÜ")."""
    return f"{sabitler.UNIVERSITY_PREFIX}{university}"


def strip_prefix(node_id: str) -> str:
    """Önekli düğüm kimliğinden ('A:', 'F:', 'U:') asıl değeri döndürür.

    Not: Alan veya kurum adının içinde ':' geçebileceği için split(':') yerine
    yalnızca baştaki bilinen önek dilimlenerek kaldırılır.
    """
    for prefix in _KNOWN_PREFIXES:
        if node_id.startswith(prefix):
            return node_id[len(prefix):]
    return node_id


# ---------------------------------------------------------------------- #
# Graf oluşturucular
# ---------------------------------------------------------------------- #
def build_academic_area_graph(academics: list[Academic]) -> Graph:
    """1. Akademisyen–Alan grafı: her hoca ve her farklı alan bir düğüm; hoca -> alanları.

    Ağırlıksız (iki parçalı / bipartite) graftır; tüm kenarların ağırlığı 1.0'dır.
    """
    graph = Graph("Akademisyen–Alan", weighted=False)

    for acc in academics:
        acc_id = academic_node(acc.id)
        # Görselleştirme (tooltip) için kamuya açık temel nitelikler düğümde saklanır
        graph.add_node(
            acc_id,
            NodeType.ACADEMIC,
            label=acc.name,
            university=acc.university,
            title=acc.title,
            department=acc.department,
        )

        # set sırası çalışmadan çalışmaya değişebileceği için alanları sıralı ekliyoruz
        for area in sorted(acc.areas):
            f_id = area_node(area)
            graph.add_node(f_id, NodeType.AREA, label=area)
            graph.add_edge(acc_id, f_id, weight=1.0)

    return graph


def build_academic_similarity_graph(academic_area_graph: Graph, academics: list[Academic]) -> Graph:
    """2. Akademisyen benzerlik grafı.

    Algoritma (ödevde tarif edildiği gibi - ters indeks / ortak komşu yaklaşımı):
        1. Tüm akademisyenler düğüm olarak eklenir (ortak alanı olmayanlar izole düğüm kalır).
        2. Akademisyen–Alan grafında her alan düğümünün komşuları = o alanda çalışan hocalardır.
        3. Her alan için bu listedeki her (A, B) hoca çiftinin ortak alan sayacı +1 artırılır.
        4. Jaccard benzerliği = ortak / (|alan(A)| + |alan(B)| - ortak) formülüyle kenar ağırlığı atanır.
    """
    graph = Graph("Akademisyen Benzerlik", weighted=True)

    # 1. Adım: Her akademisyeni grafa ekle ve toplam alan sayısını hızlı erişim için kaydet
    area_counts: dict[str, int] = {}
    for acc in academics:
        acc_id = academic_node(acc.id)
        graph.add_node(
            acc_id,
            NodeType.ACADEMIC,
            label=acc.name,
            university=acc.university,
            title=acc.title,
            department=acc.department,
        )
        area_counts[acc_id] = len(acc.areas)

    # 2-3. Adım: Alan düğümleri üzerinden yalnızca en az 1 ortak alanı olan çiftleri say
    common_counts: Counter[tuple[str, str]] = Counter()
    for f_id in academic_area_graph.nodes(NodeType.AREA):
        # Sıralama sayesinde her çift (u, v) her alanda tek bir anahtar düzeniyle (u < v) üretilir
        workers = sorted(
            nbr for nbr in academic_area_graph.neighbors(f_id)
            if graph.has_node(nbr)
        )
        for u, v in combinations(workers, 2):
            common_counts[(u, v)] += 1

    # 4. Adım: Ortak alanı bulunan her çift için Jaccard skorunu hesaplayıp kenar ekle
    for (u, v), common in common_counts.items():
        size_u = area_counts.get(u, academic_area_graph.degree(u))
        size_v = area_counts.get(v, academic_area_graph.degree(v))
        union_size = size_u + size_v - common
        if union_size > 0:
            jaccard_score = common / union_size
            graph.add_edge(u, v, weight=jaccard_score)

    return graph


def build_area_graph(academics: list[Academic]) -> Graph:
    """3. Alan grafı: aynı akademisyende birlikte görülen her (alan1, alan2) çifti için ağırlık +1.

    Tek başına çalışılan (hiçbir başka alanla birlikte görülmeyen) alanlar da
    derecesi 0 olan düğüm olarak grafta yer alır.
    """
    graph = Graph("Alan", weighted=True)

    for acc in academics:
        sorted_areas = sorted(acc.areas)

        # Önce tüm alanları düğüm olarak ekle (tek alanlı hocaların alanı kaybolmasın)
        for area in sorted_areas:
            graph.add_node(area_node(area), NodeType.AREA, label=area)

        # Aynı hocanın çalıştığı her 2'li alan kombinasyonunun birlikte görülme ağırlığını +1 artır
        for area_1, area_2 in combinations(sorted_areas, 2):
            graph.increment_edge(area_node(area_1), area_node(area_2), amount=1.0)

    return graph


def build_university_area_graph(academics: list[Academic]) -> Graph:
    """4. Üniversite–Alan grafı: her hocanın her alanı için (üniversite, alan) ağırlığı +1.

    Kenar ağırlığı, ilgili üniversitede o alanda çalışan toplam akademisyen sayısını verir.
    """
    graph = Graph("Üniversite–Alan", weighted=True)

    for acc in academics:
        if not acc.university:
            continue

        u_id = university_node(acc.university)
        graph.add_node(u_id, NodeType.UNIVERSITY, label=acc.university)

        # acc.areas bir set olduğu için her hoca aynı alana en fazla +1 katkı yapar
        for area in sorted(acc.areas):
            f_id = area_node(area)
            graph.add_node(f_id, NodeType.AREA, label=area)
            graph.increment_edge(u_id, f_id, amount=1.0)

    return graph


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
        """Her grafın düğüm/kenar özetini sırasıyla döndürür."""
        return [
            self.academic_area.summary(),
            self.academic_similarity.summary(),
            self.area.summary(),
            self.university_area.summary(),
        ]


def build_all_graphs(academics: list[Academic]) -> GraphSet:
    """4 grafı doğru sırayla kurar (benzerlik grafı, Akademisyen–Alan grafına bağımlıdır)."""
    academic_area = build_academic_area_graph(academics)
    academic_similarity = build_academic_similarity_graph(academic_area, academics)
    area = build_area_graph(academics)
    university_area = build_university_area_graph(academics)

    return GraphSet(
        academic_area=academic_area,
        academic_similarity=academic_similarity,
        area=area,
        university_area=university_area,
    )
