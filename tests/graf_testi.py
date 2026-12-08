"""Graph sınıfı ve 4 graf oluşturucusunun testleri.

Dosya iki bölümden oluşur:
    1) Graph sınıfının birim testleri     -> Elle kurulan küçük graflarla çalışır.
    2) Graf oluşturucu (builder) testleri -> tests/conftest.py içindeki sample_academics
       (sample_academics.json) örnek verisiyle 4 grafın tamamını doğrular.

Örnek veri (sample_academics.json) içindeki geçerli kayıtlar:
    T1 Ayşe Yılmaz  (Üniversite A) : Machine Learning, Computer Vision, Natural Language Processing
    T2 John Smith   (Üniversite B) : Machine Learning, Natural Language Processing, Robotics
    T3 Can Demir    (Üniversite A) : Robotics
    T4 Elif Kaya    (Üniversite C) : Cryptography
(T5 ve T6 hatalı kayıtlardır; loader tarafından elenir, graflara girmez.)
"""

import pytest

from src.graph.graf_sozlugu import Graph, NodeType
from src.utils.exceptions import GraphError, NodeNotFoundError


# ====================================================================== #
# Ortak test grafı
# ====================================================================== #
@pytest.fixture
def small_graph() -> Graph:
    """Testlerde tekrar tekrar kullanılan küçük Akademisyen–Alan grafı.

    Yapı (yönsüz):
        A:1 (Ayşe) ── F:ML ── A:2 (John) ── F:Robotics ── A:3 (Can)
        A:1 (Ayşe) ── F:CV
        A:4 (Elif) ── F:Crypto            (diğerlerinden kopuk parça)
    """
    g = Graph("Test Grafı")

    # Akademisyen düğümleri: etiket (label) olarak kişinin adı verilir
    g.add_node("A:1", NodeType.ACADEMIC, "Ayşe Yılmaz")
    g.add_node("A:2", NodeType.ACADEMIC, "John Smith")
    g.add_node("A:3", NodeType.ACADEMIC, "Can Demir")
    g.add_node("A:4", NodeType.ACADEMIC, "Elif Kaya")

    # Alan düğümleri: etiket verilmez, kimlikteki "F:" öneki atılarak otomatik üretilir
    for area_id in ("F:ML", "F:CV", "F:Robotics", "F:Crypto"):
        g.add_node(area_id, NodeType.AREA)

    # Hoca -> çalıştığı alan kenarları (ağırlıksız graf, varsayılan ağırlık 1.0)
    g.add_edge("A:1", "F:ML")
    g.add_edge("A:1", "F:CV")
    g.add_edge("A:2", "F:ML")
    g.add_edge("A:2", "F:Robotics")
    g.add_edge("A:3", "F:Robotics")
    g.add_edge("A:4", "F:Crypto")
    return g


# ====================================================================== #
# 1) Graph sınıfı birim testleri
# ====================================================================== #
def test_add_edge_is_undirected():
    """add_edge(u, v) sonrası u, v'nin; v de u'nun komşusu olmalı."""
    g = Graph("Yönsüz")
    g.add_node("A:1", NodeType.ACADEMIC)
    g.add_node("F:ML", NodeType.AREA)

    g.add_edge("A:1", "F:ML", weight=0.7)

    # Kenar iki yönden de görünmeli...
    assert g.neighbors("A:1") == ["F:ML"]
    assert g.neighbors("F:ML") == ["A:1"]
    assert g.has_edge("A:1", "F:ML") and g.has_edge("F:ML", "A:1")
    # ...ve ağırlık her iki yönde aynı olmalı
    assert g.weight("A:1", "F:ML") == g.weight("F:ML", "A:1") == 0.7
    # Yönsüz bir kenar yine de TEK kenar sayılır
    assert g.edge_count == 1


def test_add_edge_overwrites_weight():
    """add_edge mevcut kenarın ağırlığını toplamaz, yeni değere AYARLAR."""
    g = Graph("Ayarla", weighted=True)
    g.add_node("A:1", NodeType.ACADEMIC)
    g.add_node("A:2", NodeType.ACADEMIC)

    g.add_edge("A:1", "A:2", 0.5)
    g.add_edge("A:2", "A:1", 0.25)  # Ters yönden yazmak da aynı kenarı günceller

    assert g.weight("A:1", "A:2") == 0.25
    assert g.edge_count == 1


def test_increment_edge_accumulates_weight():
    """increment_edge: kenar yoksa oluşturur, varsa ağırlığı üstüne ekler (Alan grafı mantığı)."""
    g = Graph("Alan", weighted=True)
    g.add_node("F:ML", NodeType.AREA)
    g.add_node("F:NLP", NodeType.AREA)

    g.increment_edge("F:ML", "F:NLP")              # İlk çağrı kenarı 1.0 ağırlıkla oluşturur
    g.increment_edge("F:NLP", "F:ML")              # Ters yön de aynı kenarı artırır -> 2.0
    g.increment_edge("F:ML", "F:NLP", amount=0.5)  # Özel artış miktarı -> 2.5

    assert g.weight("F:ML", "F:NLP") == g.weight("F:NLP", "F:ML") == 2.5
    assert g.weighted_degree("F:ML") == 2.5  # Ağırlıklı derece = kenar ağırlıkları toplamı
    assert g.degree("F:ML") == 1             # Ama komşu sayısı hâlâ 1
    assert g.edge_count == 1


def test_edges_listed_once(small_graph):
    """edges() her yönsüz kenarı yalnızca BİR KEZ üretmeli (u-v ve v-u ayrı ayrı gelmemeli)."""
    edges = list(small_graph.edges())

    # Kenarları yönsüz çift (frozenset) olarak topla: aynı kenar iki kez gelirse küme küçülür
    unique_pairs = {frozenset((u, v)) for u, v, _ in edges}

    assert len(edges) == len(unique_pairs) == small_graph.edge_count == 6
    assert frozenset(("A:1", "F:ML")) in unique_pairs
    assert all(w == 1.0 for _, _, w in edges)  # Ağırlıksız grafta tüm ağırlıklar 1.0


def test_node_queries(small_graph):
    """Düğüm sayısı, tür filtresi, tür ve etiket sorguları."""
    assert small_graph.node_count == len(small_graph) == 8
    assert small_graph.nodes(NodeType.ACADEMIC) == ["A:1", "A:2", "A:3", "A:4"]  # Ekleme sırası korunur
    assert len(small_graph.nodes(NodeType.AREA)) == 4
    assert small_graph.nodes(NodeType.UNIVERSITY) == []  # Bu grafta üniversite yok

    assert small_graph.node_type("F:ML") is NodeType.AREA
    assert small_graph.label("A:1") == "Ayşe Yılmaz"   # Elle verilen etiket
    assert small_graph.label("F:Robotics") == "Robotics"  # Önek atılarak üretilen etiket
    assert "A:1" in small_graph and "A:99" not in small_graph  # __contains__ desteği


def test_add_node_updates_existing_node(small_graph):
    """Var olan düğüm tekrar eklenirse nitelikleri güncellenir; etiket ve kenarlar korunur."""
    small_graph.add_node("A:1", NodeType.ACADEMIC, university="BTÜ")  # label verilmedi

    assert small_graph.label("A:1") == "Ayşe Yılmaz"  # Eski etiket silinmedi
    assert small_graph.degree("A:1") == 2              # Kenarları kaybolmadı
    assert small_graph.to_networkx().nodes["A:1"]["university"] == "BTÜ"  # Yeni nitelik eklendi


def test_degree_and_neighbors(small_graph):
    """Derece = komşu sayısı; neighbors() komşu düğüm kimliklerini döndürür."""
    assert small_graph.degree("A:2") == 2
    assert set(small_graph.neighbors("A:2")) == {"F:ML", "F:Robotics"}
    assert small_graph.degree("F:ML") == 2  # Ayşe ve John bu alanda çalışıyor
    assert small_graph.weighted_degree("A:2") == 2.0


def test_invalid_operations_raise_errors(small_graph):
    """Hatalı işlemler sessizce geçmemeli; projeye özel istisnalar fırlatılmalı."""
    # Olmayan düğüme erişim / olmayan düğüme kenar ekleme
    with pytest.raises(NodeNotFoundError):
        small_graph.neighbors("A:99")
    with pytest.raises(NodeNotFoundError):
        small_graph.add_edge("A:1", "F:Olmayan")
    with pytest.raises(NodeNotFoundError):
        small_graph.label("A:99")

    # Düğümler var ama aralarında kenar yok -> GraphError
    with pytest.raises(GraphError):
        small_graph.weight("A:1", "A:2")

    # Bir düğümün kendisine kenarı (self-loop) yasak
    with pytest.raises(GraphError):
        small_graph.add_edge("A:1", "A:1")

    # Boş kimlik veya NodeType olmayan tür kabul edilmez
    with pytest.raises(GraphError):
        small_graph.add_node("", NodeType.AREA)
    with pytest.raises(GraphError):
        small_graph.add_node("F:X", "area")

    # has_edge ise hata fırlatmaz, sadece False döndürür
    assert small_graph.has_edge("A:99", "A:1") is False


def test_subgraph_keeps_only_inner_edges(small_graph):
    """subgraph: yalnızca seçilen düğümler ve AYNI ANDA seçili iki uç arasındaki kenarlar alınır."""
    sub = small_graph.subgraph(["A:1", "F:ML", "A:2", "A:1"])  # Tekrarlanan "A:1" bir kez sayılır

    assert sub.node_count == 3
    assert sub.edge_count == 2                 # A:1–F:ML ve A:2–F:ML (A:1–F:CV dışarıda kaldı)
    assert sub.label("A:1") == "Ayşe Yılmaz"   # Düğüm nitelikleri kopyalandı

    # Alt grafa yapılan değişiklik özgün grafı ETKİLEMEMELİ
    sub.add_node("U:BTÜ", NodeType.UNIVERSITY)
    assert "U:BTÜ" not in small_graph

    # Grafta olmayan düğüm istenirse hata
    with pytest.raises(NodeNotFoundError):
        small_graph.subgraph(["A:99"])


def test_ego_subgraph_radius(small_graph):
    """ego_subgraph: merkezden en fazla `radius` adım uzaktaki düğümler alınır."""
    # radius=0 -> yalnızca merkez düğümün kendisi
    assert small_graph.ego_subgraph("A:1", radius=0).nodes() == ["A:1"]

    # radius=1 -> Ayşe + çalıştığı alanlar (ML, CV)
    ego1 = small_graph.ego_subgraph("A:1", radius=1)
    assert set(ego1.nodes()) == {"A:1", "F:ML", "F:CV"}
    assert ego1.edge_count == 2

    # radius=2 -> alanlar üzerinden aynı alanda çalışan John da eklenir
    ego2 = small_graph.ego_subgraph("A:1", radius=2)
    assert set(ego2.nodes()) == {"A:1", "F:ML", "F:CV", "A:2"}

    # Kopuk parçadaki Elif hiçbir yarıçapta Ayşe'nin çevresine girmez
    assert "A:4" not in small_graph.ego_subgraph("A:1", radius=10)

    # Hatalı girdiler
    with pytest.raises(ValueError):
        small_graph.ego_subgraph("A:1", radius=-1)
    with pytest.raises(NodeNotFoundError):
        small_graph.ego_subgraph("A:99")


def test_summary(small_graph):
    """summary(): '<ad>: <n> düğüm, <m> kenar' biçiminde kısa özet."""
    assert small_graph.summary() == "Test Grafı: 8 düğüm, 6 kenar"


def test_to_networkx(small_graph):
    """to_networkx(): düğüm/kenar sayıları ve nitelikler korunarak dönüştürülmeli."""
    pytest.importorskip("networkx")  # networkx kurulu değilse bu test atlanır

    nx_graph = small_graph.to_networkx()

    assert nx_graph.number_of_nodes() == small_graph.node_count
    assert nx_graph.number_of_edges() == small_graph.edge_count
    # Tür bilgisi serileştirilebilir metin olarak ("academic") aktarılır
    assert nx_graph.nodes["A:1"]["type"] == "academic"
    assert nx_graph.nodes["A:1"]["label"] == "Ayşe Yılmaz"
    assert nx_graph["A:1"]["F:ML"]["weight"] == 1.0
    # Dönüşüm özgün grafın verisini bozmamalı (tür hâlâ NodeType)
    assert small_graph.node_type("A:1") is NodeType.ACADEMIC


# ====================================================================== #
# 2) Graf oluşturucu (builder) testleri
# ====================================================================== #
def test_prefix_helpers():
    """Önek ekleme ve önek kaldırma yardımcıları doğru çalışmalı (içeride ':' olsa bile)."""
    from src.graph.graf_olusturucu import academic_node, area_node, strip_prefix, university_node

    assert academic_node("T1") == "A:T1"
    assert area_node("ISO:27001") == "F:ISO:27001"
    assert university_node("BTÜ") == "U:BTÜ"

    # strip_prefix yalnızca baştaki bilinen öneki kaldırmalı, metin içindeki ':' karakterini bozmamalı
    assert strip_prefix("F:ISO:27001") == "ISO:27001"
    assert strip_prefix("ÖneksizMetin") == "ÖneksizMetin"


def test_academic_area_graph(sample_academics):
    """Düğüm sayısı = hoca sayısı + farklı alan sayısı; kenar = her hoca-alan eşleşmesi."""
    from src.graph.graf_olusturucu import academic_node, area_node, build_academic_area_graph

    g = build_academic_area_graph(sample_academics)

    distinct_areas = {area for a in sample_academics for area in a.areas}
    assert g.node_count == len(sample_academics) + len(distinct_areas)  # 4 hoca + 5 alan = 9
    assert g.edge_count == sum(len(a.areas) for a in sample_academics)  # 3 + 3 + 1 + 1 = 8
    assert len(g.nodes(NodeType.ACADEMIC)) == 4
    assert len(g.nodes(NodeType.AREA)) == 5

    # Ayşe (T1) Machine Learning düğümüne bağlı olmalı
    assert g.has_edge(academic_node("T1"), area_node("Machine Learning"))


def test_similarity_graph_jaccard(sample_academics):
    """Ayşe–John kenar ağırlığı 0.5 olmalı: {ML, CV, NLP} ∩ {ML, NLP, Robotics} = 2, birleşim = 4."""
    from src.graph.graf_olusturucu import (
        academic_node,
        build_academic_area_graph,
        build_academic_similarity_graph,
    )

    aa_graph = build_academic_area_graph(sample_academics)
    g = build_academic_similarity_graph(aa_graph, sample_academics)

    ayse, john, can, elif_ = (academic_node(i) for i in ("T1", "T2", "T3", "T4"))

    assert g.weight(ayse, john) == pytest.approx(0.5)
    assert g.weight(john, can) == pytest.approx(1 / 3)  # {Robotics} / {ML, NLP, Robotics}
    assert not g.has_edge(ayse, can)  # Ortak alanları yok -> kenar yok
    assert g.degree(elif_) == 0       # Elif kimseyle ortak alana sahip değil (izole)


def test_area_graph_cooccurrence(sample_academics):
    """ML–NLP ağırlığı 2 olmalı: hem Ayşe hem John bu iki alanda birlikte çalışıyor."""
    from src.graph.graf_olusturucu import area_node, build_area_graph

    g = build_area_graph(sample_academics)

    assert g.weight(area_node("Machine Learning"), area_node("Natural Language Processing")) == 2
    assert g.weight(area_node("Machine Learning"), area_node("Computer Vision")) == 1  # Yalnızca Ayşe
    assert g.weight(area_node("Robotics"), area_node("Machine Learning")) == 1         # Yalnızca John
    assert g.node_count == 5                                # Tüm farklı alanlar düğüm olmalı
    assert g.degree(area_node("Cryptography")) == 0         # Elif'in tek alanı -> eşleşmesi yok


def test_university_area_graph(sample_academics):
    """Ağırlık = o üniversitede o alanda çalışan hoca sayısı."""
    from src.graph.graf_olusturucu import area_node, build_university_area_graph, university_node

    g = build_university_area_graph(sample_academics)

    uni_a = university_node("Üniversite A")  # Ayşe + Can
    uni_b = university_node("Üniversite B")  # John
    uni_c = university_node("Üniversite C")  # Elif

    assert len(g.nodes(NodeType.UNIVERSITY)) == 3
    assert g.weight(uni_a, area_node("Robotics")) == 1      # Yalnızca Can
    assert g.weight(uni_b, area_node("Robotics")) == 1      # Yalnızca John
    assert g.weight(uni_c, area_node("Cryptography")) == 1  # Yalnızca Elif
    assert set(g.neighbors(uni_a)) == {
        area_node("Machine Learning"),
        area_node("Computer Vision"),
        area_node("Natural Language Processing"),
        area_node("Robotics"),
    }
    assert g.edge_count == 8  # A: 4 alan, B: 3 alan, C: 1 alan


def test_build_all_graphs_and_summaries(sample_academics):
    """build_all_graphs 4 grafı eksiksiz kurmalı ve summaries() 4 özet satırı üretmeli."""
    from src.graph.graf_olusturucu import build_all_graphs

    graph_set = build_all_graphs(sample_academics)
    summaries = graph_set.summaries()

    assert len(summaries) == 4
    assert summaries[0] == "Akademisyen–Alan: 9 düğüm, 8 kenar"
    assert summaries[1] == "Akademisyen Benzerlik: 4 düğüm, 2 kenar"
    assert summaries[2] == "Alan: 5 düğüm, 5 kenar"
    assert summaries[3] == "Üniversite–Alan: 8 düğüm, 8 kenar"
