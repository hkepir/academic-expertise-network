"""
(BONUS) Alan hiyerarşisi.

Alanlar arasında üst-alt ilişkisi kurar:
    Artificial Intelligence → Machine Learning → Deep Learning
Kaynak: data/area_hierarchy.json ve/veya OpenAlex topic yapısı
        (domain → field → subfield → topic).

Danışman önerisinde kullanımı: Kullanıcı "Deep Learning" girdiyse, yalnızca
"Machine Learning" çalışan bir hocaya da (daha düşük ağırlıkla) puan verilir.
"""

from pathlib import Path

from src.models import ResearchArea


class AreaHierarchy:
    """Alanların ağaç yapısı (çocuk -> ebeveyn sözlüğü)."""

    def __init__(self) -> None:
        # TODO: self._parent: dict[str, str], self._children: dict[str, set[str]]
        raise NotImplementedError

    @classmethod
    def from_json(cls, path: Path) -> "AreaHierarchy":
        # TODO
        raise NotImplementedError

    def add(self, area: ResearchArea) -> None:
        # TODO
        raise NotImplementedError

    def ancestors(self, area: str) -> list[str]:
        """Alanın tüm üst alanları (yakından uzağa)."""
        # TODO
        raise NotImplementedError

    def descendants(self, area: str) -> set[str]:
        """Alanın tüm alt alanları."""
        # TODO
        raise NotImplementedError

    def expand(self, areas: set[str], decay: float = 0.5) -> dict[str, float]:
        """Alan kümesini üst/alt alanlarla genişletir; uzaklaştıkça ağırlık `decay` ile azalır."""
        # TODO
        raise NotImplementedError

    def weighted_similarity(self, interests: set[str], academic_areas: set[str]) -> float:
        """Hiyerarşiyi hesaba katan (ağırlıklı Jaccard benzeri) skor."""
        # TODO
        raise NotImplementedError
