"""BFS, derece ve bağlantılı bileşen algoritmalarının testleri."""

import pytest

pytestmark = pytest.mark.skip(reason="Algoritmalar henüz yazılmadı")


def test_bfs_shortest_path_example(sample_academics):
    """Ayşe → Machine Learning → John → Robotics → Can"""
    ...  # TODO


def test_bfs_no_path_returns_none(sample_academics):
    """Ayşe ile Elif arasında yol yok."""
    ...  # TODO


def test_degree_ranking():
    ...  # TODO


def test_connected_components(sample_academics):
    """Benzerlik grafında Elif ayrı bir bileşen olmalı."""
    ...  # TODO
