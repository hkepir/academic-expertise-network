"""
(BONUS) Alan hiyerarşisi.

Alanlar arasında üst-alt ilişkisi kurar:
    Artificial Intelligence → Machine Learning → Deep Learning
Kaynak: data/area_hierarchy.json ve/veya OpenAlex topic yapısı
        (domain → field → subfield → topic).

Danışman önerisinde kullanımı: Kullanıcı "Deep Learning" girdiyse, yalnızca
"Machine Learning" çalışan bir hocaya da (daha düşük ağırlıkla) puan verilir.
"""

from collections import deque
import json
from pathlib import Path

from src.models import ResearchArea


class AreaHierarchy:
    """Alanların üst-alt ağaç yapısını (çocuk -> ebeveyn ve ebeveyn -> çocuklar) tutar."""

    def __init__(self) -> None:
        """Boş bir alan hiyerarşisi başlatır."""
        # Her alanın doğrudan üst alanını tutar (kök alanların üst alanı None'dır)
        self._parent: dict[str, str | None] = {}
        # Her alanın doğrudan alt alanlarını (çocuklarını) küme olarak tutar
        self._children: dict[str, set[str]] = {}

    @classmethod
    def from_json(cls, path: Path) -> "AreaHierarchy":
        """`data/ust_alanlar.json` dosyasından üst-alt alan ağacını okuyup kurar.

        JSON formatı: {"Machine Learning": "Artificial Intelligence", "Artificial Intelligence": null, ...}
        "_" ile başlayan açıklama satırları (`_aciklama`) otomatik atlanır.
        """
        hierarchy = cls()
        raw_data = json.loads(path.read_text(encoding="utf-8"))

        for area_name, parent_name in raw_data.items():
            if area_name.startswith("_"):
                continue
            hierarchy.add(ResearchArea(name=area_name, parent=parent_name))

        return hierarchy

    def add(self, area: ResearchArea) -> None:
        """Hiyerarşiye yeni bir `ResearchArea` düğümü ve üst-alt bağlantısını ekler."""
        self._parent[area.name] = area.parent
        if area.name not in self._children:
            self._children[area.name] = set()

        # Üst alanı varsa, üst alanın çocukları listesine bu alanı ekle
        if area.parent is not None:
            if area.parent not in self._children:
                self._children[area.parent] = set()
            self._children[area.parent].add(area.name)
            if area.parent not in self._parent:
                self._parent[area.parent] = None

    def ancestors(self, area: str) -> list[str]:
        """Verilen alanın tüm üst alanlarını yakından uzağa doğru liste olarak döndürür.

        Örnek: `ancestors("Deep Learning")` -> `["Machine Learning", "Artificial Intelligence"]`.
        """
        result: list[str] = []
        visited: set[str] = {area}
        current_parent = self._parent.get(area)

        # Kök alana (None) ulaşana kadar yukarı doğru tırman
        while current_parent is not None and current_parent not in visited:
            result.append(current_parent)
            visited.add(current_parent)
            current_parent = self._parent.get(current_parent)

        return result

    def descendants(self, area: str) -> set[str]:
        """Verilen alanın altındaki tüm alt alanları (çocuklar, torunlar) küme olarak döndürür.

        Örnek: `descendants("Machine Learning")` -> `{"Deep Learning"}`.
        """
        result: set[str] = set()
        queue: deque[str] = deque(self._children.get(area, set()))

        # Kuyruk (BFS) ile tüm alt dalları gez
        while queue:
            child = queue.popleft()
            if child not in result:
                result.add(child)
                for grandchild in self._children.get(child, set()):
                    if grandchild not in result:
                        queue.append(grandchild)

        return result

    def expand(self, areas: set[str], decay: float = 0.5) -> dict[str, float]:
        """Alan kümesini üst ve alt alanlarla genişletir; her adımda ağırlık `decay` çarpanıyla azalır.

        Örnek (`decay=0.5` iken `{"Deep Learning"}` için):
            - "Deep Learning"           -> 1.0  (kendisi, 0 adım)
            - "Machine Learning"        -> 0.5  (1 adım üstü)
            - "Artificial Intelligence" -> 0.25 (2 adım üstü)
        """
        if not (0.0 <= decay <= 1.0):
            raise ValueError("decay değeri 0.0 ile 1.0 arasında olmalıdır.")

        weights: dict[str, float] = {}

        for start_area in areas:
            # Başlangıç alanının kendisi tam ağırlık (1.0) alır
            weights[start_area] = 1.0
            if decay == 0.0:
                continue

            # Ağaçta hem yukarı (parent) hem aşağı (children) komşulara BFS ile yayıl
            distances: dict[str, int] = {start_area: 0}
            queue: deque[str] = deque([start_area])

            while queue:
                current = queue.popleft()
                next_distance = distances[current] + 1
                next_weight = decay ** next_distance

                # Komşu düğümler: varsa üst alanı + varsa alt alanları
                neighbors: list[str] = []
                parent = self._parent.get(current)
                if parent is not None:
                    neighbors.append(parent)
                neighbors.extend(self._children.get(current, set()))

                for neighbor in neighbors:
                    if neighbor not in distances:
                        distances[neighbor] = next_distance
                        # Birden fazla başlangıç alanından ulaşılıyorsa en yüksek ağırlığı koru
                        if next_weight > weights.get(neighbor, 0.0):
                            weights[neighbor] = next_weight
                        queue.append(neighbor)

        return weights

    def weighted_similarity(self, interests: set[str], academic_areas: set[str]) -> float:
        """Hiyerarşiyi hesaba katan ağırlıklı Jaccard benzerliği (0.0 - 1.0) hesaplar.

        Formül (Genelleştirilmiş Ağırlıklı Jaccard):
            Pay   = Ortak/akraba alanların min(agirlik_a, agirlik_b) toplamı
            Payda = Tüm genişletilmiş alanların max(agirlik_a, agirlik_b) toplamı

        Neden kullanılır?
            Öğrenci "Deep Learning" aradığında yalnızca üst alanı olan "Machine Learning"
            çalışan bir hocaya normal Jaccard 0.0 verirken, bu metot akrabalık sayesinde
            kısmi puan verir (tam eşleşen hocalar yine daha yüksek puan alır).
        """
        if not interests or not academic_areas:
            return 0.0

        weights_a = self.expand(interests)
        weights_b = self.expand(academic_areas)

        all_areas = set(weights_a.keys()) | set(weights_b.keys())
        min_sum = 0.0
        max_sum = 0.0

        for area in all_areas:
            weight_a = weights_a.get(area, 0.0)
            weight_b = weights_b.get(area, 0.0)
            min_sum += min(weight_a, weight_b)
            max_sum += max(weight_a, weight_b)

        if max_sum == 0.0:
            return 0.0
        return min_sum / max_sum
