"""Benzerlik, performans, alan hiyerarşisi ve topluluk analizi testleri."""

from pathlib import Path

from src.analysis.alanlar_arasi_iliski import AreaHierarchy
from src.analysis.benzerlik_hesabi import (
    brute_force_similarities,
    cosine_similarity,
    inverted_index_similarities,
    jaccard,
    top_similar,
)
from src.analysis.community import analyze_communities
from src.analysis.performans import results_to_markdown, run_similarity_benchmark
from src.models import Academic


def _build_sample_academics() -> list[Academic]:
    """Ödevdeki örnek senaryoyu içeren geçerli akademisyen listesi."""
    return [
        Academic(
            id="T1",
            name="Ayşe Yılmaz",
            university="Üniversite A",
            areas={"Machine Learning", "Computer Vision", "Natural Language Processing"},
        ),
        Academic(
            id="T2",
            name="John Smith",
            university="Üniversite B",
            areas={"Machine Learning", "Natural Language Processing", "Robotics"},
        ),
        Academic(
            id="T3",
            name="Can Demir",
            university="Üniversite A",
            areas={"Robotics"},
        ),
        Academic(
            id="T4",
            name="Elif Kaya",
            university="Üniversite C",
            areas={"Cryptography"},
        ),
    ]


def test_jaccard_example():
    """{ML, CV, NLP} ve {ML, NLP, Robotics} -> 2 / 4 = 0.5"""
    set_a = {"Machine Learning", "Computer Vision", "Natural Language Processing"}
    set_b = {"Machine Learning", "Natural Language Processing", "Robotics"}
    assert jaccard(set_a, set_b) == 0.5


def test_jaccard_empty_sets():
    """İki boş kümenin Jaccard benzerliği sıfıra bölünmeden 0.0 dönmelidir."""
    assert jaccard(set(), set()) == 0.0
    assert jaccard({"Robotics"}, set()) == 0.0


def test_brute_force_equals_inverted_index():
    """İki yöntem birebir aynı çift/skorları üretmeli."""
    academics = _build_sample_academics()
    bf_scores = brute_force_similarities(academics)
    ii_scores = inverted_index_similarities(academics)

    assert bf_scores == ii_scores
    assert bf_scores[("T1", "T2")] == 0.5
    assert ("T1", "T4") not in bf_scores


def test_cosine_similarity():
    """Oranları aynı olan iki üniversite profili 1.0, ortak alanı olmayanlar 0.0 dönmeli."""
    uni_a = {"Machine Learning": 10.0, "Robotics": 2.0}
    uni_b = {"Machine Learning": 5.0, "Robotics": 1.0}
    uni_c = {"Cryptography": 4.0}

    assert abs(cosine_similarity(uni_a, uni_b) - 1.0) < 1e-9
    assert cosine_similarity(uni_a, uni_c) == 0.0


def test_top_similar_and_benchmark():
    """top_similar ve performans ölçümü örnek veride tutarlı çalışmalı."""
    academics = _build_sample_academics()
    similar = top_similar(academics[0], academics, top_n=2)
    assert len(similar) == 1
    assert similar[0][0].id == "T2"
    assert similar[0][1] == 0.5

    bench = run_similarity_benchmark(academics, sample_sizes=(2, 4), repeat=1)
    assert all(row.results_match for row in bench)
    assert "Evet" in results_to_markdown(bench)


def test_area_hierarchy_and_community_analysis():
    """Alan hiyerarşisi kısmi eşleşmeye >0 puan vermeli ve topluluk özeti doğru çıkmalı."""
    json_path = Path(__file__).resolve().parents[1] / "data" / "ust_alanlar.json"
    hierarchy = AreaHierarchy.from_json(json_path)

    assert hierarchy.ancestors("Deep Learning") == ["Machine Learning", "Artificial Intelligence"]
    assert "Deep Learning" in hierarchy.descendants("Artificial Intelligence")
    # Normal Jaccard 0.0 verirken hiyerarşik benzerlik 0'dan büyük puan vermeli
    partial_score = hierarchy.weighted_similarity({"Deep Learning"}, {"Machine Learning"})
    assert 0.0 < partial_score < 1.0

    academics = _build_sample_academics()
    infos = analyze_communities([{"A:T1", "A:T2", "A:T3"}, {"A:T4"}], academics)
    assert infos[0].size == 3
    assert infos[0].university_count == 2
    assert infos[1].size == 1
