"""BFS, derece ve bağlantılı bileşen algoritmalarının testleri (src/graph/graf_algoritmalari.py).

Testler tests/conftest.py içindeki `sample_academics` örnek verisiyle kurulan GERÇEK graflar
üzerinde çalışır. Örnek verideki geçerli kayıtlar:
    T1 Ayşe Yılmaz : Machine Learning, Computer Vision, Natural Language Processing
    T2 John Smith  : Machine Learning, Natural Language Processing, Robotics
    T3 Can Demir   : Robotics
    T4 Elif Kaya   : Cryptography   (kimseyle ortak alanı yok -> kopuk / izole)

Akademisyen–Alan grafının şekli (yönsüz):
    Ayşe ── ML ── John ── Robotics ── Can          Elif ── Cryptography
    Ayşe ── CV         (Ayşe ve John ayrıca NLP ile de bağlı)
"""

import pytest

from src.graph.graf_algoritmalari import (
    bfs_distances,
    bfs_shortest_path,
    component_stats,
    connected_components,
    degree_ranking,
)
from src.graph.graf_olusturucu import (
    academic_node,
    area_node,
    build_academic_area_graph,
    build_academic_similarity_graph,
)
from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import NodeNotFoundError

# Testlerde sık kullanılan düğüm kimlikleri ("A:T1" gibi önekli kodlar)
AYSE, JOHN, CAN, ELIF = (academic_node(i) for i in ("T1", "T2", "T3", "T4"))


# ====================================================================== #
# Ortak test grafları
# ====================================================================== #
@pytest.fixture
def aa_graph(sample_academics) -> Graph:
    """Örnek veriden kurulan Akademisyen–Alan grafı (4 hoca + 5 alan)."""
    return build_academic_area_graph(sample_academics)


@pytest.fixture
def sim_graph(aa_graph, sample_academics) -> Graph:
    """Akademisyen–Alan grafından türetilen Akademisyen Benzerlik grafı (ağırlık = Jaccard)."""
    return build_academic_similarity_graph(aa_graph, sample_academics)


# ====================================================================== #
# 1) bfs_shortest_path — En kısa bağlantı yolu (Ödev 4.2 / 2)
# ====================================================================== #
def test_bfs_shortest_path_example(aa_graph):
    """Ayşe → Machine Learning → John → Robotics → Can"""
    path = bfs_shortest_path(aa_graph, AYSE, CAN)

    # Ödevdeki örnek yol birebir bulunmalı (hoca, alan, hoca, alan, hoca şeklinde ilerler)
    assert path == [AYSE, area_node("Machine Learning"), JOHN, area_node("Robotics"), CAN]
    # 5 düğümlük yol = 4 adım (kenar)
    assert len(path) - 1 == 4


def test_bfs_shortest_path_is_symmetric(aa_graph):
    """Graf yönsüz olduğu için Can → Ayşe yolu da aynı uzunlukta (4 adım) olmalı."""
    reverse_path = bfs_shortest_path(aa_graph, CAN, AYSE)

    assert reverse_path[0] == CAN and reverse_path[-1] == AYSE  # Doğru uçlardan başlayıp bitmeli
    assert len(reverse_path) == 5


def test_bfs_no_path_returns_none(aa_graph):
    """Ayşe ile Elif arasında yol yok."""
    # Elif'in tek alanı (Cryptography) başka kimseyle ortak değil -> farklı bileşendeler
    assert bfs_shortest_path(aa_graph, AYSE, ELIF) is None


def test_bfs_same_start_and_goal(aa_graph):
    """Başlangıç = hedef ise 0 adımlık, tek düğümlü yol döner."""
    assert bfs_shortest_path(aa_graph, AYSE, AYSE) == [AYSE]


def test_bfs_missing_node_raises(aa_graph):
    """Grafta olmayan bir düğüm verilirse sessizce None değil, NodeNotFoundError fırlatılmalı."""
    with pytest.raises(NodeNotFoundError):
        bfs_shortest_path(aa_graph, "A:YOK", CAN)   # Olmayan başlangıç
    with pytest.raises(NodeNotFoundError):
        bfs_shortest_path(aa_graph, AYSE, "A:YOK")  # Olmayan hedef


# ====================================================================== #
# 2) bfs_distances — Adım uzaklıkları (ego alt graf için)
# ====================================================================== #
def test_bfs_distances_all_reachable(aa_graph):
    """Sınır verilmezse Ayşe'nin bileşenindeki tüm düğümler doğru adım sayısıyla gelmeli."""
    distances = bfs_distances(aa_graph, AYSE)

    assert distances[AYSE] == 0                                    # Kendisine uzaklık 0
    assert distances[area_node("Computer Vision")] == 1            # Doğrudan çalıştığı alan
    assert distances[JOHN] == 2                                    # Ortak alan (ML/NLP) üzerinden
    assert distances[area_node("Robotics")] == 3
    assert distances[CAN] == 4                                     # En kısa yol örneğiyle tutarlı
    assert ELIF not in distances                                   # Kopuk bileşene ulaşılamaz
    assert len(distances) == 7                                     # 3 hoca + 4 alan


def test_bfs_distances_max_depth(aa_graph):
    """max_depth verilirse o adımdan uzak düğümler sonuçta yer almamalı."""
    # max_depth=0 -> yalnızca merkez düğüm
    assert bfs_distances(aa_graph, AYSE, max_depth=0) == {AYSE: 0}

    # max_depth=2 -> Ayşe, alanları (1 adım) ve aynı alanlardaki John (2 adım)
    within_two = bfs_distances(aa_graph, AYSE, max_depth=2)
    assert set(within_two) == {
        AYSE,
        area_node("Machine Learning"),
        area_node("Computer Vision"),
        area_node("Natural Language Processing"),
        JOHN,
    }
    assert max(within_two.values()) == 2  # Hiçbir düğüm sınırı aşmamalı


def test_bfs_distances_invalid_input(aa_graph):
    """Negatif derinlik ValueError, olmayan düğüm NodeNotFoundError fırlatmalı."""
    with pytest.raises(ValueError):
        bfs_distances(aa_graph, AYSE, max_depth=-1)
    with pytest.raises(NodeNotFoundError):
        bfs_distances(aa_graph, "A:YOK")


# ====================================================================== #
# 3) degree_ranking — Merkezi düğümler (Ödev 4.2 / 3)
# ====================================================================== #
def test_degree_ranking(aa_graph):
    """En çok alanda çalışan hocalar ve en çok hocanın çalıştığı alanlar doğru sıralanmalı."""
    # Hocalar: Ayşe 3, John 3, Can 1, Elif 1 alan -> eşit derecede kimliğe göre alfabetik (A:T1 < A:T2)
    academics = degree_ranking(aa_graph, node_type=NodeType.ACADEMIC, top_n=None)
    assert academics == [(AYSE, 3), (JOHN, 3), (CAN, 1), (ELIF, 1)]

    # Alanlar: ML, NLP, Robotics 2'şer hoca; CV ve Cryptography 1'er hoca
    areas = degree_ranking(aa_graph, node_type=NodeType.AREA, top_n=3)
    assert areas == [
        (area_node("Machine Learning"), 2),
        (area_node("Natural Language Processing"), 2),
        (area_node("Robotics"), 2),
    ]


def test_degree_ranking_top_n_limits(aa_graph):
    """top_n sonuç sayısını sınırlar; 0 veya negatif değer boş liste döndürür."""
    assert len(degree_ranking(aa_graph, top_n=2)) == 2                      # İlk 2 kayıt
    assert len(degree_ranking(aa_graph, top_n=None)) == aa_graph.node_count  # None -> tüm düğümler
    assert degree_ranking(aa_graph, top_n=0) == []
    assert degree_ranking(aa_graph, top_n=-5) == []


def test_degree_ranking_weighted(sim_graph):
    """weighted=True iken komşu sayısı yerine kenar ağırlıkları (Jaccard) toplamı kullanılmalı."""
    ranking = degree_ranking(sim_graph, weighted=True, top_n=None)

    # John: Ayşe ile 0.5 + Can ile 1/3 = 0.833 -> en yüksek ağırlıklı derece
    assert ranking[0][0] == JOHN
    assert ranking[0][1] == pytest.approx(0.5 + 1 / 3)
    # Ayşe (0.5) ikinci, Can (1/3) üçüncü, Elif (0.0) son sırada
    assert [node for node, _ in ranking] == [JOHN, AYSE, CAN, ELIF]
    assert ranking[-1][1] == 0.0


# ====================================================================== #
# 4) connected_components / component_stats — Bağlantılı bileşenler (Ödev 4.2 / 4)
# ====================================================================== #
def test_connected_components(sim_graph):
    """Benzerlik grafında Elif ayrı bir bileşen olmalı."""
    components = connected_components(sim_graph)

    # Büyükten küçüğe: {Ayşe, John, Can} (John üzerinden bağlı) ve tek kişilik {Elif}
    assert components == [{AYSE, JOHN, CAN}, {ELIF}]


def test_connected_components_cover_all_nodes(aa_graph):
    """Bileşenler birbirinden ayrık olmalı ve birleşimleri graftaki tüm düğümleri kapsamalı."""
    components = connected_components(aa_graph)

    assert [len(c) for c in components] == [7, 2]  # 3 hoca + 4 alan | Elif + Cryptography
    all_nodes = set().union(*components)
    assert all_nodes == set(aa_graph.nodes())                       # Hiçbir düğüm dışarıda kalmadı
    assert sum(len(c) for c in components) == len(all_nodes)        # Hiçbir düğüm iki kez sayılmadı


def test_component_stats(sim_graph):
    """İstatistik sözlüğü QueryService.component_summary()'nin beklediği anahtarlarla dolu olmalı."""
    stats = component_stats(sim_graph)

    assert stats == {
        "node_count": 4,
        "component_count": 2,
        "largest_component_size": 3,
        "smallest_component_size": 1,
        "isolated_count": 1,            # Elif
        "is_connected": False,          # İki ayrı parça var
        "component_sizes": [3, 1],
        "size_distribution": {3: 1, 1: 1},
    }


def test_component_stats_empty_graph():
    """Boş grafta sıfıra bölme / IndexError olmadan tüm sayılar 0 dönmeli."""
    stats = component_stats(Graph("Boş"))

    assert stats["component_count"] == 0
    assert stats["largest_component_size"] == 0
    assert stats["isolated_count"] == 0
    assert stats["component_sizes"] == []
