"""Benzerlik fonksiyonlarının testleri."""

import pytest

pytestmark = pytest.mark.skip(reason="Benzerlik fonksiyonları henüz yazılmadı")


def test_jaccard_example():
    """{ML, CV, NLP} ve {ML, NLP, Robotics} -> 0.5"""
    ...  # TODO


def test_jaccard_empty_sets():
    ...  # TODO


def test_brute_force_equals_inverted_index(sample_academics):
    """İki yöntem birebir aynı çift/skorları üretmeli."""
    ...  # TODO


def test_cosine_similarity():
    ...  # TODO
