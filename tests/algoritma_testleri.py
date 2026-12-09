"""BFS, derece ve bağlantılı bileşen algoritmalarının testleri."""

from src.graph.graf_algoritmalari import (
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


def test_bfs_shortest_path_example(sample_academics):
    """Ayşe (T1) -> Machine Learning -> John (T2) -> Robotics -> Can (T3)."""
    graph = build_academic_area_graph(sample_academics)
    path = bfs_shortest_path(graph, academic_node("T1"), academic_node("T3"))

    assert path == [
        academic_node("T1"),
        area_node("Machine Learning"),
        academic_node("T2"),
        area_node("Robotics"),
        academic_node("T3"),
    ]


def test_bfs_no_path_returns_none(sample_academics):
    """Ayşe (T1) ile Elif (T4) arasında ortak alan zinciri yoktur; None dönmeli."""
    graph = build_academic_area_graph(sample_academics)
    assert bfs_shortest_path(graph, academic_node("T1"), academic_node("T4")) is None


def test_degree_ranking():
    """Dereceye göre sıralama en çok bağlantılı düğümü en üste koymalı."""
    graph = Graph("Test", weighted=False)
    graph.add_node("A:1", NodeType.ACADEMIC, label="Hoca 1")
    graph.add_node("A:2", NodeType.ACADEMIC, label="Hoca 2")
    graph.add_node("F:ML", NodeType.AREA, label="ML")
    graph.add_node("F:CV", NodeType.AREA, label="CV")
    graph.add_edge("A:1", "F:ML")
    graph.add_edge("A:1", "F:CV")
    graph.add_edge("A:2", "F:ML")

    top_academics = degree_ranking(graph, node_type=NodeType.ACADEMIC, top_n=2)
    assert top_academics == [("A:1", 2), ("A:2", 1)]


def test_connected_components(sample_academics):
    """Benzerlik grafında T1-T2-T3 tek bileşen, T4 Elif ayrı (izole) bileşen olmalı."""
    area_graph = build_academic_area_graph(sample_academics)
    sim_graph = build_academic_similarity_graph(area_graph, sample_academics)

    components = connected_components(sim_graph)
    assert len(components) == 2
    assert components[0] == {academic_node("T1"), academic_node("T2"), academic_node("T3")}
    assert components[1] == {academic_node("T4")}

    stats = component_stats(sim_graph)
    assert stats["component_count"] == 2
    assert stats["isolated_count"] == 1
