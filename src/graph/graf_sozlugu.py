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

from collections.abc import Iterable, Iterator  # Tip bildirimleri: gezilebilir koleksiyon ve üreteç
from enum import Enum  # Sabit düğüm türlerini güvenli tanımlamak için Enum

from src import sabitler  # "A:", "F:", "U:" düğüm önek sabitleri
from src.utils.exceptions import GraphError, NodeNotFoundError  # Graf katmanına özel hata sınıfları

# Okunabilir ad üretirken kimliğin başından silinecek bilinen önekler ("A:", "F:", "U:")
_KNOWN_PREFIXES: tuple[str, ...] = (
    sabitler.ACADEMIC_PREFIX,
    sabitler.AREA_PREFIX,
    sabitler.UNIVERSITY_PREFIX,
)


class NodeType(Enum):
    """Graftaki her düğümün hangi varlığı temsil ettiğini belirten türler."""

    ACADEMIC = "academic"      # Akademisyen düğümü
    AREA = "area"              # Çalışma alanı düğümü
    UNIVERSITY = "university"  # Üniversite düğümü


def _strip_known_prefix(node_id: str) -> str:
    """"F:Robotics" -> "Robotics"; bilinen önek yoksa kimliği olduğu gibi döndürür."""
    for prefix in _KNOWN_PREFIXES:  # Tanımlı üç öneki sırayla kontrol et
        if node_id.startswith(prefix):  # Kimlik bu önekle başlıyorsa
            return node_id[len(prefix):]  # Önek uzunluğu kadar baştan kesip kalan metni ver
    return node_id  # Önek yoksa metne dokunma


class Graph:
    """Yönsüz (ağırlıklı veya ağırlıksız) komşuluk sözlüğü tabanlı graf sınıfı."""

    def __init__(self, name: str, weighted: bool = False) -> None:
        """
        Args:
            name:     Grafın adı (ör. "Akademisyen–Alan").
            weighted: Kenar ağırlıkları anlamlı mı?
        """
        self.name = name  # Grafın ekranda ve raporlarda görünecek adı
        self.weighted = weighted  # Kenar ağırlıklarının anlamlı olup olmadığı bilgisi
        self._adj: dict[str, dict[str, float]] = {}  # Komşuluk sözlüğü: {düğüm: {komşu: ağırlık}}
        self._nodes: dict[str, dict] = {}  # Düğüm bilgileri sözlüğü: {düğüm: {"type": ..., "label": ...}}

    # ------------------------------------------------------------------ #
    # İç yardımcılar
    # ------------------------------------------------------------------ #
    def _require_node(self, node_id: str) -> None:
        """Verilen düğüm grafta kayıtlı değilse anlaşılır bir NodeNotFoundError fırlatır."""
        if node_id not in self._nodes:  # Sözlükte O(1) sürede varlık kontrolü
            raise NodeNotFoundError(f"'{self.name}' grafında düğüm bulunamadı: '{node_id}'")

    def _require_edge_endpoints(self, u: str, v: str) -> None:
        """Kenar eklemeden önce iki ucun da var olduğunu ve aynı düğüm olmadığını doğrular."""
        self._require_node(u)  # Birinci uç düğüm grafta var mı?
        self._require_node(v)  # İkinci uç düğüm grafta var mı?
        if u == v:  # Bir düğümün kendisine kenar bağlanması (self-loop) graflarımızda yasak
            raise GraphError(f"Kendi kendine kenar (self-loop) eklenemez: '{u}'")

    # ------------------------------------------------------------------ #
    # Düğüm işlemleri
    # ------------------------------------------------------------------ #
    def add_node(self, node_id: str, node_type: NodeType, label: str | None = None, **attrs) -> None:
        """Düğüm ekler (zaten varsa komşuluklarını bozmadan niteliklerini günceller).

        Args:
            node_id:   Önekli düğüm kimliği (ör. "A:T1", "F:Robotics").
            node_type: Düğüm türü.
            label:     Okunabilir ad; verilmezse kimlikten önek kaldırılarak üretilir.
                       Var olan düğümde None verilirse mevcut etiket korunur.
            **attrs:   Ek nitelikler (ör. university="BTÜ").
        Raises:
            GraphError: Kimlik boşsa veya `node_type` bir NodeType değilse.
        """
        if not isinstance(node_id, str) or not node_id.strip():  # Boş veya metin olmayan kimliği reddet
            raise GraphError(f"Geçersiz düğüm kimliği: {node_id!r}")
        if not isinstance(node_type, NodeType):  # Tür mutlaka NodeType enum üyesi olmalı
            raise GraphError(f"Geçersiz düğüm türü: {node_type!r} (NodeType bekleniyordu)")

        data = self._nodes.get(node_id)  # Düğüm daha önce eklenmiş mi kontrol et
        if data is None:  # İlk kez ekleniyorsa
            # Etiket verilmediyse "F:Robotics" -> "Robotics" şeklinde otomatik etiket üret
            data = {"label": label if label is not None else _strip_known_prefix(node_id)}
            self._nodes[node_id] = data  # Düğüm nitelik sözlüğünü kaydet
            self._adj[node_id] = {}  # Bu düğüm için boş komşuluk sözlüğü aç
        elif label is not None:  # Düğüm zaten varsa ve yeni bir etiket gönderildiyse güncelle
            data["label"] = label

        data.update(attrs)  # Üniversite, unvan vb. ek bilgileri düğüm sözlüğüne işle
        data["type"] = node_type  # Düğüm türünü en son yaz (attrs içindeki olası 'type' üzerine yazmasın)

    def has_node(self, node_id: str) -> bool:
        """Düğüm grafta varsa True, yoksa False döndürür."""
        return node_id in self._nodes  # dict anahtar araması O(1) karmaşıklıktadır

    def node_type(self, node_id: str) -> NodeType:
        """Düğümün türünü (ACADEMIC / AREA / UNIVERSITY) döndürür. Raises: NodeNotFoundError"""
        self._require_node(node_id)  # Düğüm yoksa hata fırlat
        return self._nodes[node_id]["type"]  # Kayıtlı NodeType değerini ver

    def label(self, node_id: str) -> str:
        """Düğümün okunabilir adını döndürür (önek olmadan). Raises: NodeNotFoundError"""
        self._require_node(node_id)  # Düğüm yoksa hata fırlat
        return self._nodes[node_id]["label"]  # Kayıtlı okunabilir etiketi ver

    def nodes(self, node_type: NodeType | None = None) -> list[str]:
        """Tüm düğümleri veya yalnızca belirli türdekileri ekleme sırasıyla döndürür."""
        if node_type is None:  # Tür filtresi verilmediyse tüm düğüm kimliklerini kopyala
            return list(self._nodes)
        # Filtre verildiyse yalnızca türü eşleşen düğüm kimliklerini seç
        return [node_id for node_id, data in self._nodes.items() if data["type"] is node_type]

    # ------------------------------------------------------------------ #
    # Kenar işlemleri
    # ------------------------------------------------------------------ #
    def add_edge(self, u: str, v: str, weight: float = 1.0) -> None:
        """Yönsüz kenar ekler veya mevcut kenarın ağırlığını verilen değere AYARLAR.

        Raises:
            NodeNotFoundError: u veya v grafta yoksa.
            GraphError:        u == v ise (self-loop).
        """
        self._require_edge_endpoints(u, v)  # Uç düğümleri ve u != v kuralını doğrula
        w = float(weight)  # Ağırlığı ondalıklı sayıya (float) dönüştür
        self._adj[u][v] = w  # Yönsüz graf: u'nun komşularına v'yi yaz
        self._adj[v][u] = w  # Yönsüz graf: v'nin komşularına da u'yu aynı ağırlıkla yaz

    def increment_edge(self, u: str, v: str, amount: float = 1.0) -> None:
        """Kenar yoksa `amount` ağırlıkla oluşturur, varsa mevcut ağırlığın üstüne `amount` ekler.

        Alan grafı (birlikte görülme sayısı) ve Üniversite–Alan grafı (hoca sayısı) bu metotla kurulur.
        """
        self._require_edge_endpoints(u, v)  # Uç düğümleri ve u != v kuralını doğrula
        w = self._adj[u].get(v, 0.0) + float(amount)  # Eski ağırlığı al (yoksa 0.0), artışı ekle
        self._adj[u][v] = w  # Her iki yöndeki komşuluk kaydını yeni toplamla güncelle
        self._adj[v][u] = w

    def has_edge(self, u: str, v: str) -> bool:
        """İki düğüm arasında kenar varsa True, yoksa (veya düğüm yoksa) False döndürür."""
        return u in self._adj and v in self._adj[u]  # Hata fırlatmadan O(1) kenar kontrolü

    def weight(self, u: str, v: str) -> float:
        """İki düğüm arasındaki kenarın ağırlığını döndürür.

        Raises:
            NodeNotFoundError: u veya v grafta yoksa.
            GraphError:        İki düğüm arasında kenar yoksa.
        """
        self._require_node(u)  # Önce düğümlerin varlığını kontrol et
        self._require_node(v)
        try:
            return self._adj[u][v]  # u -> v kenar ağırlığını oku
        except KeyError:  # Düğümler var ama birbirine bağlı değilse GraphError fırlat
            raise GraphError(f"'{u}' ile '{v}' arasında kenar yok.") from None

    def edges(self) -> Iterator[tuple[str, str, float]]:
        """Her yönsüz kenarı YALNIZCA BİR KEZ (u, v, ağırlık) üçlüsü olarak üretir."""
        visited: set[str] = set()  # Komşuları tamamen taranmış düğümleri tutar
        for u, nbrs in self._adj.items():  # Her u düğümünü ve komşu sözlüğünü gez
            visited.add(u)  # u'yu işlendi olarak işaretle
            for v, w in nbrs.items():  # u'nun her komşusu v için
                if v not in visited:  # v daha önce dış döngüde gezilmediyse kenarı ilk kez görüyoruzdur
                    yield u, v, w  # Bellekte dev liste tutmamak için yield ile tek tek üret

    # ------------------------------------------------------------------ #
    # Komşuluk / derece
    # ------------------------------------------------------------------ #
    def neighbors(self, node_id: str) -> list[str]:
        """Düğümün doğrudan bağlı olduğu komşu kimliklerini liste olarak döndürür."""
        self._require_node(node_id)  # Düğüm yoksa NodeNotFoundError
        return list(self._adj[node_id])  # İç sözlüğün anahtarlarının kopyasını döndür

    def degree(self, node_id: str) -> int:
        """Düğümün komşu (bağlantı) sayısını döndürür."""
        self._require_node(node_id)
        return len(self._adj[node_id])  # Komşu sözlüğündeki eleman sayısı = derece

    def weighted_degree(self, node_id: str) -> float:
        """Düğüme bağlı tüm kenarların ağırlık toplamını döndürür."""
        self._require_node(node_id)
        return float(sum(self._adj[node_id].values()))  # Komşu ağırlıklarının toplamı

    # ------------------------------------------------------------------ #
    # Özet / alt graf / dönüşüm
    # ------------------------------------------------------------------ #
    @property
    def node_count(self) -> int:
        """Graftaki toplam düğüm sayısı."""
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        """Graftaki toplam yönsüz kenar sayısı."""
        # Her kenar hem _adj[u][v] hem _adj[v][u] içinde yer aldığı için toplam komşuluk 2'ye bölünür
        return sum(len(nbrs) for nbrs in self._adj.values()) // 2

    def subgraph(self, node_ids: Iterable[str]) -> "Graph":
        """Verilen düğümlerden ve yalnızca bu düğümler arasındaki kenarlardan yeni bir Graph üretir.

        Düğüm nitelikleri kopyalanır; özgün graf hiçbir şekilde değişmez.
        """
        selected: dict[str, None] = {}  # Hem ekleme sırasını korur hem de tekrar eden kimlikleri eler
        for node_id in node_ids:
            self._require_node(node_id)  # Olmayan bir düğüm istendiyse sessizce geçme, hata ver
            selected[node_id] = None

        sub = Graph(f"{self.name} (alt graf)", weighted=self.weighted)  # Yeni bağımsız alt graf oluştur
        for node_id in selected:  # Seçilen düğümleri nitelikleriyle birlikte alt grafa kopyala
            data = dict(self._nodes[node_id])  # Özgün sözlük bozulmasın diye sığ kopya al
            node_type, label = data.pop("type"), data.pop("label")  # Zorunlu argümanları ayır
            sub.add_node(node_id, node_type, label, **data)  # Kalan ek nitelikleri de aktar

        for u in selected:  # Yalnızca iki ucu da 'selected' içinde kalan kenarları alt grafa taşı
            for v, w in self._adj[u].items():
                if v in selected:
                    sub._adj[u][v] = w  # u ve v döngüde ayrı ayrı gezildiği için iki yön de yazılır
        return sub

    def ego_subgraph(self, center: str, radius: int = 1) -> "Graph":
        """`center` düğümünden en fazla `radius` adım uzaklıktaki düğümlerin alt grafını döndürür.

        Seçilen akademisyen/alan/üniversitenin "yakın çevresi" çizimi için kullanılır (Ödev 4.5).
        """
        # graf_algoritmalari da bu dosyayı import ettiği için döngüsel import'u önlemek adına fonksiyon içi import
        from src.graph.graf_algoritmalari import bfs_distances

        # Merkezden en fazla 'radius' adımda ulaşılabilen düğümleri BFS ile bulup alt grafını kes
        sub = self.subgraph(bfs_distances(self, center, max_depth=radius))
        sub.name = f"{self.name} — {self.label(center)} çevresi (r={radius})"  # Alt grafa açıklayıcı başlık ver
        return sub

    def to_networkx(self):
        """Kendi Graph nesnemizi NetworkX Graph nesnesine dönüştürür (YALNIZCA çizim ve bonus topluluk analizi için)."""
        import networkx as nx  # Algoritmalarda kullanılmaz; yalnızca görselleştirme/bonus çağrısında yüklenir

        nx_graph = nx.Graph(name=self.name, weighted=self.weighted)  # Boş bir yönsüz NetworkX grafı aç
        for node_id, data in self._nodes.items():  # Tüm düğümleri nitelikleriyle aktar
            attrs = dict(data)  # Özgün düğüm sözlüğünü değiştirmemek için kopyala
            attrs["type"] = data["type"].value  # Enum yerine düz metin ("academic") yaz (pyvis/HTML uyumu için)
            nx_graph.add_node(node_id, **attrs)
        nx_graph.add_weighted_edges_from(self.edges())  # Tüm kenarları 'weight' niteliğiyle tek seferde ekle
        return nx_graph

    def summary(self) -> str:
        """"Akademisyen–Alan: 1116 düğüm, 3650 kenar" biçiminde tek satırlık özet döndürür."""
        return f"{self.name}: {self.node_count} düğüm, {self.edge_count} kenar"

    def __contains__(self, node_id: str) -> bool:
        """`'A:T1' in graph` sözdizimini destekler."""
        return self.has_node(node_id)

    def __len__(self) -> int:
        """`len(graph)` çağrıldığında düğüm sayısını döndürür."""
        return self.node_count

    def __repr__(self) -> str:
        """Hata ayıklama ve konsol çıktısı için nesne gösterimi."""
        return f"Graph(name={self.name!r})"
