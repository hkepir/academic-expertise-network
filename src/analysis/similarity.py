"""
Benzerlik hesapları.

Jaccard: |A ∩ B| / |A ∪ B|
    {ML, CV, NLP} ve {ML, NLP, Robotics} -> 2 / 4 = 0.5

Performans karşılaştırması için (Ödev 4.4) iki yöntem:
    (a) brute_force_similarities   : tüm n(n-1)/2 çifti karşılaştırır       -> O(n²)
    (b) inverted_index_similarities: alan -> hocalar sözlüğü ile yalnızca
                                     en az bir ortak alanı olan çiftler     -> çok daha hızlı
İki yöntem AYNI sonucu üretmelidir (testlerde doğrulanır).
"""

from collections.abc import Iterable

from src.models import Academic

# (id_a, id_b) -> skor; id_a < id_b olacak şekilde sıralı anahtar
PairScores = dict[tuple[str, str], float]


def jaccard(a: set[str], b: set[str]) -> float:
    """İki küme arasındaki Jaccard benzerliği (ikisi de boşsa 0.0)."""
    # TODO
    raise NotImplementedError


def jaccard_from_counts(common: int, size_a: int, size_b: int) -> float:
    """ortak / (|A| + |B| - ortak) — benzerlik grafı ve inverted index yöntemi için."""
    # TODO
    raise NotImplementedError


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Seyrek vektörler (alan -> ağırlık) arasında kosinüs benzerliği.

    Üniversitelerin alan profillerini (hoca sayılarıyla ağırlıklı) karşılaştırmak için.
    """
    # TODO
    raise NotImplementedError


def build_inverted_index(academics: Iterable[Academic]) -> dict[str, set[str]]:
    """alan -> {o alanda çalışan akademisyen id'leri} sözlüğü."""
    # TODO
    raise NotImplementedError


def brute_force_similarities(academics: list[Academic], min_score: float = 0.0) -> PairScores:
    """(a) Tüm akademisyen çiftlerini karşılaştırarak Jaccard hesaplar."""
    # TODO: itertools.combinations(academics, 2)
    raise NotImplementedError


def inverted_index_similarities(academics: list[Academic], min_score: float = 0.0) -> PairScores:
    """(b) Inverted index ile yalnızca ortak alanı olan çiftleri karşılaştırır."""
    # TODO
    raise NotImplementedError


def top_similar(target: Academic, academics: list[Academic], top_n: int = 5) -> list[tuple[Academic, float]]:
    """Hedef akademisyene en benzer `top_n` akademisyen (kendisi hariç)."""
    # TODO
    raise NotImplementedError
