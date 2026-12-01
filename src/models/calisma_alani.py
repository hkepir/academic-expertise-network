"""
Çalışma alanı modeli.

Temel kullanımda alanlar yalnızca string olarak (Academic.areas) tutulur.
Bu sınıf; alan eş anlamlıları ve (bonus) alan hiyerarşisi için kullanılır.
OpenAlex topic yapısı zaten hiyerarşiktir: domain -> field -> subfield -> topic.
"""

from dataclasses import dataclass, field

from src.utils.metin_isleme import to_search_key


@dataclass
class ResearchArea:
    """Bir çalışma alanını temsil eder.

    Attributes:
        name:     Standart (canonical) alan adı, ör. "Machine Learning".
        parent:   Üst alan adı, ör. "Artificial Intelligence" (bonus hiyerarşi).
        level:    Hiyerarşi seviyesi (0 = en üst).
        aliases:  Eş anlamlılar, ör. {"ML", "machine-learning"}.
    """

    name: str
    parent: str | None = None
    level: int = 0
    aliases: set[str] = field(default_factory=set)

    def matches(self, text: str) -> bool:
        """Verilen metin bu alanın adı veya eş anlamlısı mı?"""
        key = self._key(text)
        if not key:
            return False
        return key == self._key(self.name) or key in {self._key(a) for a in self.aliases}

    @staticmethod
    def _key(text: str) -> str:
        """Karşılaştırma anahtarı: küçük harf, aksansız, '-' ve '_' boşluk sayılır."""
        return to_search_key(text.replace("-", " ").replace("_", " "))
