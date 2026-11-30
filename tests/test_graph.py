"""Graph sınıfı ve 4 graf oluşturucusunun testleri."""

import pytest

pytestmark = pytest.mark.skip(reason="Graph henüz yazılmadı")


def test_add_edge_is_undirected():
    """add_edge(u, v) sonrası u, v'nin; v de u'nun komşusu olmalı."""
    ...  # TODO


def test_increment_edge_accumulates_weight():
    ...  # TODO


def test_edges_listed_once():
    ...  # TODO


def test_ego_subgraph_radius():
    ...  # TODO


def test_academic_area_graph(sample_academics):
    ...  # TODO: düğüm sayısı = hoca + farklı alan sayısı


def test_similarity_graph_jaccard(sample_academics):
    ...  # TODO: Ayşe–John kenar ağırlığı 0.5 olmalı


def test_area_graph_cooccurrence(sample_academics):
    ...  # TODO: ML–NLP ağırlığı 2 olmalı


def test_university_area_graph(sample_academics):
    ...  # TODO
