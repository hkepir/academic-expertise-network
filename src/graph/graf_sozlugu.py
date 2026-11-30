"""
Yönsüz, ağırlıklı, komşuluk sözlüğü (adjacency dict) tabanlı graf sınıfı.

Veri yapısı:
    _adj   : dict[str, dict[str, float]]   # düğüm -> {komşu: ağırlık}
    _nodes : dict[str, dict]               # düğüm -> {"type": NodeType, "label": str, ...}

Düğüm kimlikleri tür önekiyle tutulur (config.*_PREFIX):
    "A:<academic_id>"  akademisyen
    "F:<alan adı>"     alan (field)
    "U:<üniversite>"   üniversite
Böylece "Robotics" adlı bir alan ile aynı adlı bir düğüm çakışmaz.

Yönsüzlük: add_edge(u, v) hem _adj[u][v] hem _adj[v][u] günceller.
Ağırlıksız graflarda (Akademisyen–Alan) ağırlık 1.0 kabul edilir.
"""

from collections.abc import Iterable, Iterator
from enum import Enum


class NodeType(Enum):
    """Düğüm türleri."""

    ACADEMIC = "academic"
    AREA = "area"
    UNIVERSITY = "university"


class Graph:
    """Yönsüz (ağırlıklı) graf."""

    def __init__(self, name: str, weighted: bool = False) -> None:
        """
        Args:
            name:     Grafın adı (ör. "Akademisyen–Alan").
            weighted: Kenar ağırlıkları anlamlı mı?
        """
        # TODO: self.name, self.weighted, self._adj = {}, self._nodes = {}
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Düğüm işlemleri
    # ------------------------------------------------------------------ #
    def add_node(self, node_id: str, node_type: NodeType, label: str | None = None, **attrs) -> None:
        """Düğüm ekler (zaten varsa niteliklerini günceller)."""
        # TODO
        raise NotImplementedError

    def has_node(self, node_id: str) -> bool:
        # TODO
        raise NotImplementedError

    def node_type(self, node_id: str) -> NodeType:
        """Raises: NodeNotFoundError"""
        # TODO
        raise NotImplementedError

    def label(self, node_id: str) -> str:
        """Düğümün okunabilir adını döndürür (önek olmadan)."""
        # TODO
        raise NotImplementedError

    def nodes(self, node_type: NodeType | None = None) -> list[str]:
        """Tüm düğümler veya yalnızca belirli türdekiler."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Kenar işlemleri
    # ------------------------------------------------------------------ #
    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        """Yönsüz kenar ekler / ağırlığını AYARLAR. Düğümler önceden eklenmiş olmalı."""
        # TODO
        raise NotImplementedError

    def increment_edge(self, u: str, v: str, amount: float = 1.0) -> None:
        """Kenar yoksa `amount` ağırlıkla oluşturur, varsa ağırlığını `amount` artırır.

        Alan grafı ve Üniversite–Alan grafı bu metotla kurulur.
        """
        # TODO
        raise NotImplementedError

    def has_edge(self, u: str, v: str) -> bool:
        # TODO
        raise NotImplementedError

    def weight(self, u: str, v: str) -> float:
        """Kenar ağırlığı. Raises: GraphError (kenar yoksa)."""
        # TODO
        raise NotImplementedError

    def edges(self) -> Iterator[tuple[str, str, float]]:
        """Her yönsüz kenarı YALNIZCA BİR KEZ (u, v, w) olarak üretir."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Komşuluk / derece
    # ------------------------------------------------------------------ #
    def neighbors(self, node_id: str) -> list[str]:
        """Raises: NodeNotFoundError"""
        # TODO
        raise NotImplementedError

    def degree(self, node_id: str) -> int:
        """Komşu sayısı."""
        # TODO
        raise NotImplementedError

    def weighted_degree(self, node_id: str) -> float:
        """Kenar ağırlıkları toplamı."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Özet / alt graf / dönüşüm
    # ------------------------------------------------------------------ #
    @property
    def node_count(self) -> int:
        # TODO
        raise NotImplementedError

    @property
    def edge_count(self) -> int:
        # TODO
        raise NotImplementedError

    def subgraph(self, node_ids: Iterable[str]) -> "Graph":
        """Verilen düğümler ve aralarındaki kenarlardan yeni bir Graph üretir."""
        # TODO
        raise NotImplementedError

    def ego_subgraph(self, center: str, radius: int = 1) -> "Graph":
        """`center` düğümünden en fazla `radius` adım uzaklıktaki düğümlerin alt grafı.

        Seçilen akademisyen/alan/üniversitenin "yakın çevresi" çizimi için (Ödev 4.5).
        """
        # TODO: BFS ile radius'a kadar düğüm topla -> subgraph(...)
        raise NotImplementedError

    def to_networkx(self):
        """NetworkX Graph nesnesine dönüştürür (YALNIZCA görselleştirme / bonus için)."""
        # TODO: import networkx as nx (fonksiyon içinde, opsiyonel bağımlılık)
        raise NotImplementedError

    def summary(self) -> str:
        """"Akademisyen–Alan: 1200 düğüm, 3400 kenar" gibi kısa özet."""
        # TODO
        raise NotImplementedError

    def __contains__(self, node_id: str) -> bool:
        return self.has_node(node_id)

    def __len__(self) -> int:
        return self.node_count

    def __repr__(self) -> str:
        return f"Graph(name={self.name!r})"
