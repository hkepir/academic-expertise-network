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

from src import sabitler
from src.utils.exceptions import GraphError, NodeNotFoundError

# Okunabilir ad üretirken kaldırılacak tür önekleri ("A:", "F:", "U:")
_KNOWN_PREFIXES: tuple[str, ...] = (
    sabitler.ACADEMIC_PREFIX,
    sabitler.AREA_PREFIX,
    sabitler.UNIVERSITY_PREFIX,
)


class NodeType(Enum):
    """Düğüm türleri."""

    ACADEMIC = "academic"
    AREA = "area"
    UNIVERSITY = "university"


def _strip_known_prefix(node_id: str) -> str:
    """"F:Robotics" -> "Robotics"; bilinen önek yoksa kimliği aynen döndürür."""
    for prefix in _KNOWN_PREFIXES:
        if node_id.startswith(prefix):
            return node_id[len(prefix):]
    return node_id


class Graph:
    """Yönsüz (ağırlıklı) graf."""

    def __init__(self, name: str, weighted: bool = False) -> None:
        """
        Args:
            name:     Grafın adı (ör. "Akademisyen–Alan").
            weighted: Kenar ağırlıkları anlamlı mı?
        """
        self.name = name
        self.weighted = weighted
        self._adj: dict[str, dict[str, float]] = {}
        self._nodes: dict[str, dict] = {}

    # ------------------------------------------------------------------ #
    # İç yardımcılar
    # ------------------------------------------------------------------ #
    def _require_node(self, node_id: str) -> None:
        """Düğüm yoksa NodeNotFoundError fırlatır."""
        if node_id not in self._nodes:
            raise NodeNotFoundError(f"'{self.name}' grafında düğüm bulunamadı: '{node_id}'")

    def _require_edge_endpoints(self, u: str, v: str) -> None:
        """Kenar uçlarının varlığını ve kenarın kendi kendine döngü olmadığını doğrular."""
        self._require_node(u)
        self._require_node(v)
        if u == v:
            raise GraphError(f"Kendi kendine kenar (self-loop) eklenemez: '{u}'")

    # ------------------------------------------------------------------ #
    # Düğüm işlemleri
    # ------------------------------------------------------------------ #
    def add_node(self, node_id: str, node_type: NodeType, label: str | None = None, **attrs) -> None:
        """Düğüm ekler (zaten varsa niteliklerini günceller).

        Args:
            node_id:   Önekli düğüm kimliği (ör. "A:T1", "F:Robotics").
            node_type: Düğüm türü.
            label:     Okunabilir ad; verilmezse kimlikten önek kaldırılarak üretilir.
                       Var olan düğümde None verilirse mevcut etiket korunur.
            **attrs:   Ek nitelikler (ör. university="BTÜ").
        Raises:
            GraphError: Kimlik boşsa veya `node_type` bir NodeType değilse.
        """
        if not isinstance(node_id, str) or not node_id.strip():
            raise GraphError(f"Geçersiz düğüm kimliği: {node_id!r}")
        if not isinstance(node_type, NodeType):
            raise GraphError(f"Geçersiz düğüm türü: {node_type!r} (NodeType bekleniyordu)")

        data = self._nodes.get(node_id)
        if data is None:
            data = {"label": label if label is not None else _strip_known_prefix(node_id)}
            self._nodes[node_id] = data
            self._adj[node_id] = {}
        elif label is not None:
            data["label"] = label

        data.update(attrs)
        data["type"] = node_type  # attrs içindeki olası "type" anahtarı türü bozmasın

    def has_node(self, node_id: str) -> bool:
        return node_id in self._nodes

    def node_type(self, node_id: str) -> NodeType:
        """Raises: NodeNotFoundError"""
        self._require_node(node_id)
        return self._nodes[node_id]["type"]

    def label(self, node_id: str) -> str:
        """Düğümün okunabilir adını döndürür (önek olmadan).

        Raises: NodeNotFoundError
        """
        self._require_node(node_id)
        return self._nodes[node_id]["label"]

    def nodes(self, node_type: NodeType | None = None) -> list[str]:
        """Tüm düğümler veya yalnızca belirli türdekiler (ekleme sırasıyla)."""
        if node_type is None:
            return list(self._nodes)
        return [node_id for node_id, data in self._nodes.items() if data["type"] is node_type]

    # ------------------------------------------------------------------ #
    # Kenar işlemleri
    # ------------------------------------------------------------------ #
    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        """Yönsüz kenar ekler / ağırlığını AYARLAR. Düğümler önceden eklenmiş olmalı.

        Raises:
            NodeNotFoundError: u veya v grafta yoksa.
            GraphError:        u == v ise (self-loop).
        """
        self._require_edge_endpoints(u, v)
        w = float(weight)
        self._adj[u][v] = w
        self._adj[v][u] = w

    def increment_edge(self, u: str, v: str, amount: float = 1.0) -> None:
        """Kenar yoksa `amount` ağırlıkla oluşturur, varsa ağırlığını `amount` artırır.

        Alan grafı ve Üniversite–Alan grafı bu metotla kurulur.

        Raises:
            NodeNotFoundError: u veya v grafta yoksa.
            GraphError:        u == v ise (self-loop).
        """
        self._require_edge_endpoints(u, v)
        w = self._adj[u].get(v, 0.0) + float(amount)
        self._adj[u][v] = w
        self._adj[v][u] = w

    def has_edge(self, u: str, v: str) -> bool:
        return u in self._adj and v in self._adj[u]

    def weight(self, u: str, v: str) -> float:
        """Kenar ağırlığı.

        Raises:
            NodeNotFoundError: u veya v grafta yoksa.
            GraphError:        İki düğüm arasında kenar yoksa.
        """
        self._require_node(u)
        self._require_node(v)
        try:
            return self._adj[u][v]
        except KeyError:
            raise GraphError(f"'{u}' ile '{v}' arasında kenar yok.") from None

    def edges(self) -> Iterator[tuple[str, str, float]]:
        """Her yönsüz kenarı YALNIZCA BİR KEZ (u, v, w) olarak üretir.

        u, düğüm ekleme sırasına göre v'den önce gelen uçtur.
        """
        visited: set[str] = set()
        for u, nbrs in self._adj.items():
            visited.add(u)
            for v, w in nbrs.items():
                if v not in visited:
                    yield u, v, w

    # ------------------------------------------------------------------ #
    # Komşuluk / derece
    # ------------------------------------------------------------------ #
    def neighbors(self, node_id: str) -> list[str]:
        """Raises: NodeNotFoundError"""
        self._require_node(node_id)
        return list(self._adj[node_id])

    def degree(self, node_id: str) -> int:
        """Komşu sayısı. Raises: NodeNotFoundError"""
        self._require_node(node_id)
        return len(self._adj[node_id])

    def weighted_degree(self, node_id: str) -> float:
        """Kenar ağırlıkları toplamı. Raises: NodeNotFoundError"""
        self._require_node(node_id)
        return float(sum(self._adj[node_id].values()))

    # ------------------------------------------------------------------ #
    # Özet / alt graf / dönüşüm
    # ------------------------------------------------------------------ #
    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        # Her yönsüz kenar iki komşuluk listesinde birer kez görünür (self-loop yasak)
        return sum(len(nbrs) for nbrs in self._adj.values()) // 2

    def subgraph(self, node_ids: Iterable[str]) -> "Graph":
        """Verilen düğümler ve aralarındaki kenarlardan yeni bir Graph üretir.

        Düğüm nitelikleri kopyalanır; özgün graf değişmez.

        Raises:
            NodeNotFoundError: Verilen düğümlerden biri grafta yoksa.
        """
        selected: dict[str, None] = {}  # Sırayı koruyan, tekrarları eleyen küme
        for node_id in node_ids:
            self._require_node(node_id)
            selected[node_id] = None

        sub = Graph(f"{self.name} (alt graf)", weighted=self.weighted)
        for node_id in selected:
            data = dict(self._nodes[node_id])
            node_type, label = data.pop("type"), data.pop("label")
            sub.add_node(node_id, node_type, label, **data)

        for u in selected:
            for v, w in self._adj[u].items():
                if v in selected:
                    sub._adj[u][v] = w  # Her iki yön de döngüde ayrı ayrı yazılır
        return sub

    def ego_subgraph(self, center: str, radius: int = 1) -> "Graph":
        """`center` düğümünden en fazla `radius` adım uzaklıktaki düğümlerin alt grafı.

        Seçilen akademisyen/alan/üniversitenin "yakın çevresi" çizimi için (Ödev 4.5).

        Raises:
            NodeNotFoundError: `center` grafta yoksa.
            ValueError:        `radius` negatifse.
        """
        # Döngüsel import'u önlemek için yerel import (graf_algoritmalari bu modülü import eder)
        from src.graph.graf_algoritmalari import bfs_distances

        sub = self.subgraph(bfs_distances(self, center, max_depth=radius))
        sub.name = f"{self.name} — {self.label(center)} çevresi (r={radius})"
        return sub

    def to_networkx(self):
        """NetworkX Graph nesnesine dönüştürür (YALNIZCA görselleştirme / bonus için).

        Düğüm nitelikleri: "type" (NodeType.value, ör. "academic"), "label" ve ek nitelikler.
        Kenar niteliği: "weight".

        Raises:
            ImportError: networkx kurulu değilse.
        """
        import networkx as nx  # Opsiyonel bağımlılık: yalnızca gerektiğinde yüklenir

        nx_graph = nx.Graph(name=self.name, weighted=self.weighted)
        for node_id, data in self._nodes.items():
            attrs = dict(data)
            attrs["type"] = data["type"].value  # Serileştirilebilir (pyvis/GraphML) değer
            nx_graph.add_node(node_id, **attrs)
        nx_graph.add_weighted_edges_from(self.edges())
        return nx_graph

    def summary(self) -> str:
        """"Akademisyen–Alan: 1200 düğüm, 3400 kenar" gibi kısa özet."""
        return f"{self.name}: {self.node_count} düğüm, {self.edge_count} kenar"

    def __contains__(self, node_id: str) -> bool:
        return self.has_node(node_id)

    def __len__(self) -> int:
        return self.node_count

    def __repr__(self) -> str:
        return f"Graph(name={self.name!r})"
