"""
Aynı veriden 4 farklı grafı kuran oluşturucular.  (Ödev bölüm 3)

| Graf                     | Düğümler                | Kenar                               | Ağırlık                       |
|--------------------------|-------------------------|-------------------------------------|-------------------------------|
| 1. Akademisyen–Alan      | Akademisyen + Alan      | Akademisyen -> çalıştığı alan       | Yok (1.0)                     |
| 2. Akademisyen Benzerlik | Akademisyen             | En az 1 ortak alanı olan iki kişi   | Jaccard (ve ortak alan sayısı)|
| 3. Alan                  | Alan                    | Aynı hocada birlikte görülen alanlar| Birlikte görülme sayısı       |
| 4. Üniversite–Alan       | Üniversite + Alan       | Üniversite -> hocalarının alanları  | O alandaki hoca sayısı        |
"""

from collections import Counter  # Ortak alan sayılarını çift bazında hızlı saymak için
from dataclasses import dataclass  # 4 grafı tek bir veri kapsülünde (GraphSet) toplamak için
from itertools import combinations  # Bir listedeki tüm tekrarsız 2'li kombinasyonları üretmek için

from src import sabitler  # "A:", "F:", "U:" önek sabitleri
from src.graph.graf_sozlugu import Graph, NodeType  # Kendi graf sınıfımız ve düğüm türleri
from src.models import Academic  # Akademisyen veri modeli

# Düğüm kimliklerinden önek temizlerken kontrol edilecek bilinen önekler ("A:", "F:", "U:")
_KNOWN_PREFIXES: tuple[str, ...] = (
    sabitler.ACADEMIC_PREFIX,
    sabitler.AREA_PREFIX,
    sabitler.UNIVERSITY_PREFIX,
)


# ---------------------------------------------------------------------- #
# Düğüm kimliği yardımcıları (farklı türdeki aynı isimlerin çakışmasını önler)
# ---------------------------------------------------------------------- #
def academic_node(academic_id: str) -> str:
    """Akademisyen kimliğine 'A:' öneki ekler ("A123" -> "A:A123")."""
    return f"{sabitler.ACADEMIC_PREFIX}{academic_id}"  # Örn. "T1" -> "A:T1"


def area_node(area: str) -> str:
    """Çalışma alanı adına 'F:' öneki ekler ("Machine Learning" -> "F:Machine Learning")."""
    return f"{sabitler.AREA_PREFIX}{area}"  # Alan (Field) düğümü kimliği üretir


def university_node(university: str) -> str:
    """Üniversite adına 'U:' öneki ekler ("BTÜ" -> "U:BTÜ")."""
    return f"{sabitler.UNIVERSITY_PREFIX}{university}"  # Üniversite düğümü kimliği üretir


def strip_prefix(node_id: str) -> str:
    """Önekli düğüm kimliğinden ('A:', 'F:', 'U:') baştaki öneki söküp asıl değeri döndürür.

    Not: Alan veya kurum adının içinde ':' geçebileceği için split(':') yerine
    yalnızca baştaki bilinen önek dilimlenerek kaldırılır.
    """
    for prefix in _KNOWN_PREFIXES:  # "A:", "F:", "U:" öneklerini sırayla dene
        if node_id.startswith(prefix):  # Kimlik bu önekle başlıyorsa
            return node_id[len(prefix):]  # Sadece baştaki öneki kesip gerçek değeri döndür
    return node_id  # Bilinen bir önek yoksa metni bozmadan döndür


# ---------------------------------------------------------------------- #
# Graf oluşturucular
# ---------------------------------------------------------------------- #
def build_academic_area_graph(academics: list[Academic]) -> Graph:
    """1. Akademisyen–Alan grafı: her hoca ve her farklı alan bir düğüm; hoca -> çalıştığı alanlar.

    Ağırlıksız (iki parçalı / bipartite) graftır; tüm kenarların ağırlığı 1.0'dır.
    """
    graph = Graph("Akademisyen–Alan", weighted=False)  # Ağırlıksız boş graf oluştur

    for acc in academics:  # Veri setindeki her akademisyeni sırayla işle
        acc_id = academic_node(acc.id)  # Hocanın benzersiz graf düğüm kodunu üret ("A:...")
        # Akademisyen düğümünü ve görselleştirmede işe yarayacak kamuya açık bilgilerini ekle
        graph.add_node(
            acc_id,
            NodeType.ACADEMIC,
            label=acc.name,
            university=acc.university,
            title=acc.title,
            department=acc.department,
        )

        # set sırası rastgele olabildiği için alanları alfabetik sıralayarak ekle (her çalışmada aynı sıra)
        for area in sorted(acc.areas):
            f_id = area_node(area)  # Alan düğüm kodunu üret ("F:...")
            graph.add_node(f_id, NodeType.AREA, label=area)  # Alan düğümü yoksa oluştur, varsa koru
            graph.add_edge(acc_id, f_id, weight=1.0)  # Akademisyeni çalıştığı bu alana bağla

    return graph


def build_academic_similarity_graph(academic_area_graph: Graph, academics: list[Academic]) -> Graph:
    """2. Akademisyen benzerlik grafı.

    Algoritma (ödevde tarif edildiği gibi - ters indeks / ortak komşu yaklaşımı):
        1. Tüm akademisyenler düğüm olarak eklenir (ortak alanı olmayanlar izole düğüm kalır).
        2. Akademisyen–Alan grafında her alan düğümünün komşuları = o alanda çalışan hocalardır.
        3. Her alan için bu listedeki her (A, B) hoca çiftinin ortak alan sayacı +1 artırılır.
        4. Jaccard benzerliği = ortak / (|alan(A)| + |alan(B)| - ortak) formülüyle kenar ağırlığı atanır.
    """
    graph = Graph("Akademisyen Benzerlik", weighted=True)  # Kenar ağırlığı = Jaccard skoru olan graf

    # 1. Adım: Tüm hocaları düğüm olarak ekle (kimseyle ortak alanı olmayan hocalar da izole düğüm olarak bulunsun)
    area_counts: dict[str, int] = {}  # {hoca_düğüm_id: toplam_alan_sayısı} tablosu
    for acc in academics:
        acc_id = academic_node(acc.id)
        graph.add_node(
            acc_id,
            NodeType.ACADEMIC,
            label=acc.name,
            university=acc.university,
            title=acc.title,
            department=acc.department,
        )
        area_counts[acc_id] = len(acc.areas)  # Jaccard paydası için hocanın alan sayısını sakla

    # 2-3. Adım: Tüm hoca çiftlerini O(n^2) gezmek yerine, sadece aynı alana bağlı hoca çiftlerini say
    common_counts: Counter[tuple[str, str]] = Counter()  # {(hoca1, hoca2): ortak_alan_sayısı}
    for f_id in academic_area_graph.nodes(NodeType.AREA):  # Akademisyen–Alan grafındaki her alanı gez
        # Bu alanda çalışan hocaları sıralı al ki (A, B) ve (B, A) ayrı sayılmasın, hep u < v olsun
        workers = sorted(
            nbr for nbr in academic_area_graph.neighbors(f_id)
            if graph.has_node(nbr)
        )
        for u, v in combinations(workers, 2):  # Aynı alandaki her 2'li hoca eşleşmesi için
            common_counts[(u, v)] += 1  # Ortak alan sayacını 1 artır

    # 4. Adım: En az 1 ortak alanı olan her çift için Jaccard benzerliğini hesaplayıp kenar kur
    for (u, v), common in common_counts.items():
        size_u = area_counts.get(u, academic_area_graph.degree(u))  # 1. hocanın alan sayısı |A|
        size_v = area_counts.get(v, academic_area_graph.degree(v))  # 2. hocanın alan sayısı |B|
        union_size = size_u + size_v - common  # Birleşim kümesi boyutu: |A ∪ B| = |A| + |B| - |A ∩ B|
        if union_size > 0:  # Sıfıra bölünme koruması
            jaccard_score = common / union_size  # Jaccard = kesişim / birleşim (0.0 - 1.0 arası)
            graph.add_edge(u, v, weight=jaccard_score)  # İki akademisyen arasına ağırlıklı kenarı ekle

    return graph


def build_area_graph(academics: list[Academic]) -> Graph:
    """3. Alan grafı: aynı akademisyende birlikte görülen her (alan1, alan2) çifti için ağırlık +1.

    Tek başına çalışılan (hiçbir başka alanla birlikte görülmeyen) alanlar da
    derecesi 0 olan düğüm olarak grafta yer alır.
    """
    graph = Graph("Alan", weighted=True)  # Kenar ağırlığı = birlikte görülme sayısı olan graf

    for acc in academics:  # Her akademisyenin çalışma alanlarını incele
        sorted_areas = sorted(acc.areas)  # Kombinasyonların kararlı üretilmesi için alanları sırala

        # Önce hocanın tüm alanlarını düğüm olarak ekle (tek alanı olan hocanın alanı da grafta yer alsın)
        for area in sorted_areas:
            graph.add_node(area_node(area), NodeType.AREA, label=area)

        # Hocanın alan listesindeki her 2'li alan çifti arasındaki kenarın ağırlığını +1 artır
        for area_1, area_2 in combinations(sorted_areas, 2):
            graph.increment_edge(area_node(area_1), area_node(area_2), amount=1.0)

    return graph


def build_university_area_graph(academics: list[Academic]) -> Graph:
    """4. Üniversite–Alan grafı: her hocanın her alanı için (üniversite, alan) ağırlığı +1.

    Kenar ağırlığı, ilgili üniversitede o alanda çalışan toplam akademisyen sayısını verir.
    """
    graph = Graph("Üniversite–Alan", weighted=True)  # Kenar ağırlığı = o alandaki hoca sayısı olan graf

    for acc in academics:  # Her akademisyeni gez
        if not acc.university:  # Üniversite bilgisi boşsa atla
            continue

        u_id = university_node(acc.university)  # Üniversite düğüm kimliği ("U:...")
        graph.add_node(u_id, NodeType.UNIVERSITY, label=acc.university)  # Üniversite düğümünü ekle

        # acc.areas bir küme (set) olduğundan bir hoca aynı alana en fazla 1 kez katkı sağlar
        for area in sorted(acc.areas):
            f_id = area_node(area)  # Alan düğüm kimliği ("F:...")
            graph.add_node(f_id, NodeType.AREA, label=area)  # Alan düğümünü ekle
            graph.increment_edge(u_id, f_id, amount=1.0)  # Üniversite-Alan kenarındaki hoca sayısını +1 artır

    return graph


# ---------------------------------------------------------------------- #
# Hepsini bir arada tutan yapı
# ---------------------------------------------------------------------- #
@dataclass
class GraphSet:
    """Uygulamadaki 4 farklı grafı tek bir nesne altında bir arada taşır."""

    academic_area: Graph        # 1. Akademisyen–Alan grafı
    academic_similarity: Graph  # 2. Akademisyen Benzerlik grafı
    area: Graph                 # 3. Alan–Alan birlikte görülme grafı
    university_area: Graph      # 4. Üniversite–Alan uzmanlık yoğunluğu grafı

    def summaries(self) -> list[str]:
        """4 grafın düğüm ve kenar sayısı özetlerini liste halinde döndürür."""
        return [
            self.academic_area.summary(),
            self.academic_similarity.summary(),
            self.area.summary(),
            self.university_area.summary(),
        ]


def build_all_graphs(academics: list[Academic]) -> GraphSet:
    """4 grafı doğru bağımlılık sırasıyla kurar (benzerlik grafı, Akademisyen–Alan grafını kullanır)."""
    academic_area = build_academic_area_graph(academics)  # Önce 1. graf kurulur
    academic_similarity = build_academic_similarity_graph(academic_area, academics)  # 1. graftan 2. graf türetilir
    area = build_area_graph(academics)  # 3. graf (Alan–Alan) kurulur
    university_area = build_university_area_graph(academics)  # 4. graf (Üniversite–Alan) kurulur

    # Kurulan 4 grafı tek paket halinde döndür
    return GraphSet(
        academic_area=academic_area,
        academic_similarity=academic_similarity,
        area=area,
        university_area=university_area,
    )
