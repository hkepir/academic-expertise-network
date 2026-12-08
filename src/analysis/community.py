"""
(BONUS) Topluluk tespiti.

Akademisyen benzerlik grafında NetworkX topluluk tespiti fonksiyonlarıyla
(ör. networkx.algorithms.community.louvain_communities / greedy_modularity_communities)
grupları bulur ve grupların üniversite sınırlarını aşıp aşmadığını inceler.
"""

from dataclasses import dataclass

from src import sabitler
from src.graph.graf_sozlugu import Graph
from src.models import Academic


@dataclass
class CommunityInfo:
    """Tespit edilen bir akademisyen topluluğunun (grubunun) özet bilgileri."""

    index: int
    size: int
    universities: dict[str, int]   # üniversite -> topluluktaki hoca sayısı
    top_areas: list[tuple[str, int]]

    @property
    def university_count(self) -> int:
        """Topluluğun kaç farklı üniversiteyi kapsadığını döndürür (>1 ise kurum sınırını aşıyor)."""
        return len(self.universities)


def detect_communities(similarity_graph: Graph, method: str = "louvain") -> list[set[str]]:
    """Akademisyen Benzerlik grafında NetworkX algoritmalarıyla toplulukları (alt grupları) bulur.

    Parametreler:
        similarity_graph : Akademisyen benzerlik grafı (`Graph.to_networkx()` ile dönüştürülür).
        method           : "louvain" (varsayılan) veya "greedy" (modülerlik maksimizasyonu).

    Returns:
        Kişi sayısına göre büyükten küçüğe sıralanmış düğüm kimliği kümeleri (`list[set[str]]`).
    """
    import networkx as nx

    nx_graph = similarity_graph.to_networkx()
    if nx_graph.number_of_nodes() == 0:
        return []

    # Grafta hiç kenar yoksa her düğüm tek kişilik ayrı bir topluluktur
    if nx_graph.number_of_edges() == 0:
        singletons = [{str(node)} for node in nx_graph.nodes()]
        return singletons

    chosen_method = method.strip().lower()
    if chosen_method == "louvain":
        # seed=42 sayesinde her çalıştırmada aynı kararlı topluluk bölünmesi üretilir
        raw_communities = nx.algorithms.community.louvain_communities(
            nx_graph, weight="weight", seed=42
        )
    elif chosen_method in ("greedy", "greedy_modularity"):
        raw_communities = nx.algorithms.community.greedy_modularity_communities(
            nx_graph, weight="weight"
        )
    else:
        raise ValueError(f"Geçersiz topluluk tespiti yöntemi: '{method}'. 'louvain' veya 'greedy' olmalı.")

    communities = [set(group) for group in raw_communities]
    # En kalabalık topluluk en üstte görünecek şekilde sırala
    communities.sort(key=len, reverse=True)
    return communities


def analyze_communities(communities: list[set[str]], academics: list[Academic]) -> list[CommunityInfo]:
    """Bulunan her topluluğun üniversite dağılımını ve en baskın çalışma alanlarını çıkarır.

    Çalışma şekli:
        1) Her topluluktaki düğüm kodlarının ("A:T1") başındaki "A:" önekini söküp Academic nesnelerini bulur.
        2) Topluluk içinde hangi üniversiteden kaç hoca olduğunu (`universities`) sayar.
        3) Topluluktaki hocaların en çok çalıştığı ortak alanları (`top_areas`) büyükten küçüğe sıralar.
        4) Sonuçları 1'den başlayan sıra numarasıyla (`CommunityInfo`) liste olarak döndürür.
    """
    academics_by_id: dict[str, Academic] = {}
    for academic in academics:
        academics_by_id[academic.id] = academic

    # Gelen toplulukları kişi sayısına göre büyükten küçüğe sırala
    sorted_communities = sorted(communities, key=len, reverse=True)
    summaries: list[CommunityInfo] = []

    for idx, node_set in enumerate(sorted_communities, start=1):
        university_counts: dict[str, int] = {}
        area_counts: dict[str, int] = {}
        member_count = 0

        for raw_node_id in node_set:
            academic_id = str(raw_node_id).removeprefix(sabitler.ACADEMIC_PREFIX)
            academic = academics_by_id.get(academic_id)
            if academic is None:
                continue

            member_count += 1
            if academic.university:
                university_counts[academic.university] = university_counts.get(academic.university, 0) + 1

            for area in academic.areas:
                area_counts[area] = area_counts.get(area, 0) + 1

        # Üniversite ve alan dağılımlarını kişi sayısına göre büyükten küçüğe sırala
        sorted_universities = dict(
            sorted(university_counts.items(), key=lambda item: (-item[1], item[0]))
        )
        sorted_areas = sorted(area_counts.items(), key=lambda item: (-item[1], item[0]))

        info = CommunityInfo(
            index=idx,
            size=member_count,
            universities=sorted_universities,
            top_areas=sorted_areas,
        )
        summaries.append(info)

    return summaries
