"""
Ödevdeki tüm sorguların tek bir servis sınıfında toplandığı modül.  (Ödev 4.2)

CLI ve Streamlit arayüzleri yalnızca bu sınıfı çağırır; graf/benzerlik
detaylarını bilmez. Bulunamayan girdiler için EntityNotFoundError türevleri
fırlatılır (öneri listesiyle birlikte), arayüz bunları yakalar.

| #  | Sorgu                                   | Metot                          | Kullanılan graf / yapı      |
|----|-----------------------------------------|--------------------------------|-----------------------------|
| 1a | Bir alandaki akademisyenler             | academics_in_area              | Akademisyen–Alan            |
| 1b | Bir akademisyenin alanları              | areas_of_academic              | Akademisyen–Alan            |
| 1c | Bir üniversitedeki akademisyenler       | academics_in_university        | Academic listesi (indeks)   |
| 2  | En kısa bağlantı yolu (BFS)             | shortest_path                  | Akademisyen–Alan            |
| 3  | Merkezi düğümler (derece)               | central_academics/central_areas| Akademisyen–Alan            |
| 4  | Bağlantılı bileşenler                   | component_summary              | Akademisyen Benzerlik       |
| 5  | En benzer 5 akademisyen                 | similar_academics              | Akademisyen Benzerlik       |
| 6  | Üniversitenin güçlü 5 alanı             | university_top_areas           | Üniversite–Alan             |
| 7  | Benzer üniversite çiftleri              | similar_universities           | Üniversite–Alan             |
| 8  | Üniversiteler arası işbirliği önerisi   | cross_university_pairs         | Akademisyen Benzerlik       |
| 9  | Nadir alanlar (1-2 üniversite)          | rare_areas                     | Üniversite–Alan             |
| 10 | Danışman önerisi (+ üniversite filtresi)| recommend_advisors             | Academic listesi + Jaccard  |
"""

import json
from dataclasses import dataclass
from itertools import combinations

from src import sabitler
from src.analysis.alanlar_arasi_iliski import AreaHierarchy
from src.analysis.benzerlik_hesabi import cosine_similarity, jaccard
from src.data_layer.veri_temizleme import AreaNormalizer
from src.graph.graf_algoritmalari import bfs_shortest_path, component_stats, degree_ranking
from src.graph.graf_olusturucu import GraphSet
from src.graph.graf_sozlugu import NodeType
from src.models import Academic
from src.utils.exceptions import AcademicNotFoundError, AreaNotFoundError, UniversityNotFoundError
from src.utils.metin_isleme import fuzzy_find, split_title_and_name, to_search_key


@dataclass
class PathStep:
    """En kısa yoldaki bir adım (gösterim için)."""

    node_id: str
    label: str
    kind: str  # "academic" | "area"


class QueryService:
    """Tüm sorguların giriş noktası."""

    def __init__(self, academics: list[Academic], graphs: GraphSet) -> None:
        """Sorguların hızlı çalışması için başlangıç arama sözlüklerini (indeksleri) kurar.

        Kurulan sözlükler:
            - _by_id            : Hoca ID'si -> Academic nesnesi
            - _by_name_key      : Küçük/düz ad ("ayse yilmaz") -> o addaki Academic listesi
            - _by_university    : Standart üniversite adı -> o üniversitedeki Academic listesi
            - _by_area          : Standart alan adı -> o alandaki Academic listesi
            - _university_lookup: Küçük/düz üniversite adı -> standart üniversite adı
            - _area_lookup      : Küçük/düz alan adı -> standart alan adı
        """
        self.academics = list(academics)
        self.graphs = graphs
        self._area_normalizer = AreaNormalizer()

        self._by_id: dict[str, Academic] = {}
        self._by_name_key: dict[str, list[Academic]] = {}
        self._by_university: dict[str, list[Academic]] = {}
        self._by_area: dict[str, list[Academic]] = {}
        self._university_lookup: dict[str, str] = {}
        self._area_lookup: dict[str, str] = {}

        for academic in self.academics:
            # 1) ID rehberi
            self._by_id[academic.id] = academic

            # 2) İsim rehberi ("Ayşe Yılmaz" -> "ayse yilmaz" anahtarıyla)
            name_key = to_search_key(academic.name)
            if name_key:
                if name_key not in self._by_name_key:
                    self._by_name_key[name_key] = []
                self._by_name_key[name_key].append(academic)

            # 3) Üniversite rehberi
            if academic.university:
                if academic.university not in self._by_university:
                    self._by_university[academic.university] = []
                self._by_university[academic.university].append(academic)
                self._university_lookup[to_search_key(academic.university)] = academic.university

            # 4) Çalışma alanı rehberi
            for area in academic.areas:
                if area not in self._by_area:
                    self._by_area[area] = []
                self._by_area[area].append(academic)
                self._area_lookup[to_search_key(area)] = area

        # 5) Üniversite kısaltmaları ve İngilizce adları ("btu", "odtu", "bursa technical university")
        self._university_aliases = self._load_university_aliases()

    def _load_university_aliases(self) -> dict[str, str]:
        """data/universiteler.json'daki `aliases` alanlarından kısaltma -> standart ad sözlüğü kurar.

        Dosya okunamazsa boş sözlük döner (arama yalnızca tam ad ve kısa yazımla çalışır).
        """
        try:
            entries = json.loads(sabitler.UNIVERSITIES_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

        aliases: dict[str, str] = {}
        for entry in entries:
            name = entry.get("name")
            if name not in self._by_university:
                continue  # Veri setinde hocası olmayan üniversiteyi atla
            for alias in entry.get("aliases", []):
                aliases.setdefault(to_search_key(alias), name)
        return aliases

    def find_academic(self, name: str) -> Academic:
        """Ada göre akademisyen bulur (büyük/küçük harf, unvan ve Türkçe karakter duyarsız).

        Bulunamazsa yazılışı en çok benzeyen isim önerileriyle birlikte
        `AcademicNotFoundError` fırlatır; arayüz bunu yakalayıp önerileri gösterir.
        Arayüz, aynı isimli hocaları (ör. iki "Elif Kartal") ayırt etmek için ad yerine
        doğrudan akademisyen kimliğini (id) de gönderebilir.
        """
        if name in self._by_id:
            return self._by_id[name]

        matches = self.find_academics_by_name(name)
        if matches:
            return matches[0]

        unused_title, clean_name = split_title_and_name(name)
        all_names = sorted({academic.name for academic in self.academics})
        suggestions = fuzzy_find(clean_name or name, all_names)
        raise AcademicNotFoundError(name, suggestions)

    def find_academics_by_name(self, name: str) -> list[Academic]:
        """Aynı ada sahip tüm akademisyenleri döndürür (farklı üniversitelerde olabilir).

        Kullanıcı unvanla birlikte yazdıysa (ör. "Prof. Dr. Ayşe Yılmaz") unvanı
        ayıklayıp yalnızca ad-soyad üzerinden arama yapar. Bulunamazsa boş liste döner.
        """
        unused_title, clean_name = split_title_and_name(name)
        search_key = to_search_key(clean_name)
        if not search_key:
            return []
        return list(self._by_name_key.get(search_key, []))

    def find_area(self, area: str) -> str:
        """Kullanıcının girdiği alan adını (ör. 'bilgisayarlı görü', 'dl') standart alan adına çevirir.

        Veri setinde böyle bir alan yoksa benzer alan önerileriyle `AreaNotFoundError` fırlatır.
        """
        # Önce doğrudan küçük/düz harf rehberinde ara
        direct_key = to_search_key(area.replace("-", " ").replace("_", " "))
        if direct_key in self._area_lookup:
            return self._area_lookup[direct_key]

        # Eş anlamlılar sözlüğünden geçirip ("bilgisayarlı görü" -> "Computer Vision") tekrar ara
        normalized = self._area_normalizer.normalize(area)
        if normalized:
            normalized_key = to_search_key(normalized)
            if normalized_key in self._area_lookup:
                return self._area_lookup[normalized_key]

        suggestions = fuzzy_find(normalized or area, self.list_areas())
        raise AreaNotFoundError(area, suggestions)

    def find_university(self, university: str) -> str:
        """Kullanıcının girdiği üniversite adını standart üniversite adına çözümler.

        Tam ad ("Bursa Teknik Üniversitesi"), kısaltma ("BTÜ"), İngilizce ad veya kısa yazım
        ("Bursa Teknik", "Ege") kabul edilir. Bulunamazsa benzer üniversite önerileriyle
        `UniversityNotFoundError` fırlatır.
        """
        search_key = to_search_key(university)
        if search_key in self._university_lookup:
            return self._university_lookup[search_key]

        # Kısaltma ve İngilizce ad: "BTÜ", "ODTÜ", "Bursa Technical University"
        if search_key in self._university_aliases:
            return self._university_aliases[search_key]

        # Kısa yazım: "Bursa Teknik", "Ege" -> kelimeleri böyle başlayan TEK üniversite varsa onu seç
        words = search_key.split()
        matches = [
            name
            for key, name in self._university_lookup.items()
            if words and all(any(part.startswith(word) for part in key.split()) for word in words)
        ]
        if len(matches) == 1:
            return matches[0]

        suggestions = sorted(matches)[:5] or fuzzy_find(university, self.list_universities())
        raise UniversityNotFoundError(university, suggestions)

    def list_universities(self) -> list[str]:
        """Veri setindeki tüm üniversitelerin alfabetik sıralı listesini döndürür."""
        return sorted(self._by_university.keys())

    def list_areas(self) -> list[str]:
        """Veri setindeki tüm çalışma alanlarının alfabetik sıralı listesini döndürür."""
        return sorted(self._by_area.keys())

    # ------------------------------------------------------------------ #
    # 1. Temel sorgular
    # ------------------------------------------------------------------ #
    def academics_in_area(self, area: str) -> list[Academic]:
        """Sorgu 1a (Menü 1): Verilen çalışma alanındaki tüm akademisyenleri döndürür.

        Akademisyen–Alan grafındaki alan düğümünün ("F:<alan>") komşularını alıp
        akademisyen nesnelerine dönüştürür ve isme göre alfabetik sıralar.
        """
        # 1) Kullanıcının girdisini resmi alan adına çevir (ör. "robotik" -> "Robotics")
        standard_area = self.find_area(area)

        # 2) Grafta aramak için alan adının başına "F:" etiketi ekle -> "F:Robotics"
        area_node_id = f"{sabitler.AREA_PREFIX}{standard_area}"

        # 3) Akademisyen–Alan grafından bu alana bağlı komşu hoca düğümlerini al (ör. ["A:T1", "A:T2"])
        neighbor_ids = self.graphs.academic_area.neighbors(area_node_id)

        # 4) Her düğüm kodunun başındaki "A:" etiketini sök ve sözlükten Academic nesnesini getir
        results: list[Academic] = []
        for node_id in neighbor_ids:
            academic_id = node_id.removeprefix(sabitler.ACADEMIC_PREFIX)
            if academic_id in self._by_id:
                results.append(self._by_id[academic_id])

        # 5) Hocaları adına göre A'dan Z'ye sıralayıp döndür
        results.sort(key=lambda academic: academic.name)
        return results

    def areas_of_academic(self, name: str) -> list[str]:
        """Sorgu 1b (Menü 2): Verilen akademisyenin tüm çalışma alanlarını alfabetik döndürür.

        Akademisyen–Alan grafındaki hoca düğümünün ("A:<id>") komşu alanlarını
        alıp başındaki "F:" önekini temizleyerek sıralı liste döndürür.
        """
        # 1) Kullanıcının yazdığı isimden akademisyeni bul (bulunamazsa önerili hata fırlatır)
        academic = self.find_academic(name)

        # 2) Hocanın ID'sinin başına "A:" etiketi takarak graf düğüm kodunu oluştur
        academic_node_id = f"{sabitler.ACADEMIC_PREFIX}{academic.id}"

        # 3) Graftan bu hocaya bağlı olan tüm komşu alan düğümlerini al (ör. ["F:Robotics", "F:ML"])
        neighbor_ids = self.graphs.academic_area.neighbors(academic_node_id)

        # 4) Her alan düğümünün başındaki "F:" etiketini sökerek temiz alan adlarını topla
        areas: list[str] = []
        for node_id in neighbor_ids:
            clean_area_name = node_id.removeprefix(sabitler.AREA_PREFIX)
            areas.append(clean_area_name)

        # 5) Alan adlarını alfabetik sıralı döndür
        return sorted(areas)

    def academics_in_university(self, university: str) -> list[Academic]:
        """Sorgu 1c (Menü 3): Verilen üniversitedeki tüm akademisyenleri ada göre sıralı döndürür."""
        # 1) Üniversite adını resmi yazılışına çevir (yoksa önerili hata fırlatır)
        standard_university = self.find_university(university)

        # 2) Başlangıçta kurduğumuz üniversite rehberinden o üniversitenin hocalarını al
        results = list(self._by_university.get(standard_university, []))

        # 3) Hocaları adına göre alfabetik sıralayıp döndür
        results.sort(key=lambda academic: academic.name)
        return results

    # ------------------------------------------------------------------ #
    # 2. En kısa yol
    # ------------------------------------------------------------------ #
    def shortest_path(self, name_a: str, name_b: str) -> list[PathStep] | None:
        """Sorgu 2 (Menü 4): İki akademisyen arasındaki en kısa bağlantı yolunu BFS ile bulur.

        Akademisyen–Alan grafında yol bir hoca, bir ortak alan şeklinde sırayla ilerler:
        Ayşe Yılmaz -> Machine Learning -> John Smith -> Robotics -> Can Demir.
        Bağlantı yoksa `None` döndürür.
        """
        # 1) İki akademisyeni de adından bul ve graf düğüm kodlarını ("A:<id>") hazırla
        academic_a = self.find_academic(name_a)
        academic_b = self.find_academic(name_b)
        start_node = f"{sabitler.ACADEMIC_PREFIX}{academic_a.id}"
        goal_node = f"{sabitler.ACADEMIC_PREFIX}{academic_b.id}"

        # 2) BFS algoritmasıyla en kısa düğüm zincirini bul (ör. ["A:T1", "F:ML", "A:T2"])
        raw_node_ids = bfs_shortest_path(self.graphs.academic_area, start_node, goal_node)
        if raw_node_ids is None:
            return None

        # 3) Düğüm kodlarını ekranda okunacak PathStep(node_id, label, kind) adımlarına çevir
        steps: list[PathStep] = []
        for node_id in raw_node_ids:
            if node_id.startswith(sabitler.ACADEMIC_PREFIX):
                # "A:" ile başlıyorsa bu adım bir akademisyendir -> etiket olarak adını koy
                academic_id = node_id.removeprefix(sabitler.ACADEMIC_PREFIX)
                academic_obj = self._by_id.get(academic_id)
                label = academic_obj.name if academic_obj else self.graphs.academic_area.label(node_id)
                steps.append(PathStep(node_id=node_id, label=label, kind="academic"))
            else:
                # "F:" ile başlıyorsa bu adım bir çalışma alanıdır -> etiket olarak alan adını koy
                area_label = node_id.removeprefix(sabitler.AREA_PREFIX)
                steps.append(PathStep(node_id=node_id, label=area_label, kind="area"))

        return steps

    # ------------------------------------------------------------------ #
    # 3. Merkezi düğümler
    # ------------------------------------------------------------------ #
    def central_academics(self, top_n: int = 10) -> list[tuple[Academic, int]]:
        """Sorgu 3a (Menü 5): En çok farklı alanda çalışan ilk `top_n` akademisyeni döndürür."""
        if top_n <= 0:
            return []

        # 1) Akademisyen–Alan grafında yalnızca ACADEMIC türündeki düğümleri komşu sayısına (derece) göre sırala
        node_degrees = degree_ranking(
            self.graphs.academic_area,
            node_type=NodeType.ACADEMIC,
            top_n=top_n,
        )

        # 2) Gelen ("A:T1", 8.0) çiftlerindeki "A:" etiketini söküp (Academic, alan_sayisi) listesine çevir
        results: list[tuple[Academic, int]] = []
        for node_id, degree_value in node_degrees:
            academic_id = node_id.removeprefix(sabitler.ACADEMIC_PREFIX)
            if academic_id in self._by_id:
                results.append((self._by_id[academic_id], int(degree_value)))
        return results

    def central_areas(self, top_n: int = 10) -> list[tuple[str, int]]:
        """Sorgu 3b (Menü 5): En çok akademisyenin çalıştığı ilk `top_n` popüler alanı döndürür."""
        if top_n <= 0:
            return []

        # 1) Akademisyen–Alan grafında yalnızca AREA türündeki düğümleri komşu sayısına göre sırala
        node_degrees = degree_ranking(
            self.graphs.academic_area,
            node_type=NodeType.AREA,
            top_n=top_n,
        )

        # 2) Gelen ("F:Artificial Intelligence", 316.0) çiftlerindeki "F:" etiketini söküp döndür
        results: list[tuple[str, int]] = []
        for node_id, degree_value in node_degrees:
            area_name = node_id.removeprefix(sabitler.AREA_PREFIX)
            results.append((area_name, int(degree_value)))
        return results

    # ------------------------------------------------------------------ #
    # 4. Bağlantılı bileşenler
    # ------------------------------------------------------------------ #
    def component_summary(self) -> dict:
        """Sorgu 4 (Menü 6): Akademisyen Benzerlik grafındaki bağlantılı bileşen (grup) özetini döndürür."""
        # 1) Benzerlik grafındaki kopuk alt ağların istatistiklerini hesapla
        stats = component_stats(self.graphs.academic_similarity)

        # 2) En kalabalık ilk 5 grubun kişi sayılarını okunabilir metin yap (ör. "750, 4, 2, 1, 1")
        top_sizes = stats["component_sizes"][:5]
        top_sizes_text = ", ".join(str(size) for size in top_sizes) if top_sizes else "-"

        # 3) Arayüzün doğrudan tabloya basacağı anlaşılır Türkçe anahtarlarla döndür
        return {
            "Toplam Bileşen (Grup) Sayısı": stats["component_count"],
            "En Büyük Bileşendeki Akademisyen Sayısı": stats["largest_component_size"],
            "En Küçük Bileşendeki Akademisyen Sayısı": stats["smallest_component_size"],
            "İzole (Tek Kişilik) Akademisyen Sayısı": stats["isolated_count"],
            "Ağ Tek Parça Halinde Bağlantılı mı?": "Evet" if stats["is_connected"] else "Hayır",
            "En Büyük İlk 5 Bileşen Boyutu": top_sizes_text,
        }

    # ------------------------------------------------------------------ #
    # 5. Benzer akademisyenler
    # ------------------------------------------------------------------ #
    def similar_academics(self, name: str, top_n: int = 5) -> list[tuple[Academic, float]]:
        """Sorgu 5 (Menü 7): Verilen akademisyene Jaccard skoruna göre en çok benzeyen `top_n` kişiyi bulur."""
        if top_n <= 0:
            return []

        # 1) Hedef akademisyeni bul ve benzerlik grafındaki düğüm kodunu ("A:<id>") oluştur
        target = self.find_academic(name)
        similarity_graph = self.graphs.academic_similarity
        target_node = f"{sabitler.ACADEMIC_PREFIX}{target.id}"
        if not similarity_graph.has_node(target_node):
            return []

        # 2) Benzerlik grafında hedef hocaya bağlı tüm komşuları ve aralarındaki kenar ağırlığını (Jaccard) al
        scored_neighbors: list[tuple[Academic, float]] = []
        for neighbor_node in similarity_graph.neighbors(target_node):
            neighbor_id = neighbor_node.removeprefix(sabitler.ACADEMIC_PREFIX)
            if neighbor_id in self._by_id:
                score = similarity_graph.weight(target_node, neighbor_node)
                scored_neighbors.append((self._by_id[neighbor_id], score))

        # 3) Önce Jaccard skoruna göre büyükten küçüğe (-item[1]), eşitlikte ada göre sıralayıp ilk top_n kişiyi ver
        scored_neighbors.sort(key=lambda item: (-item[1], item[0].name))
        return scored_neighbors[:top_n]

    # ------------------------------------------------------------------ #
    # 6. Üniversitelerin güçlü olduğu alanlar
    # ------------------------------------------------------------------ #
    def _build_university_profiles(self) -> dict[str, dict[str, int]]:
        """Yardımcı metot: Üniversite–Alan grafından her üniversite için {alan: hoca_sayisi} sözlüğü çıkarır."""
        profiles: dict[str, dict[str, int]] = {}
        uni_graph = self.graphs.university_area

        for uni_name in self.list_universities():
            uni_node = f"{sabitler.UNIVERSITY_PREFIX}{uni_name}"
            area_counts: dict[str, int] = {}
            if uni_graph.has_node(uni_node):
                # Üniversite düğümüne bağlı her alan kenarının ağırlığı = o alandaki hoca sayısıdır
                for area_node in uni_graph.neighbors(uni_node):
                    area_name = area_node.removeprefix(sabitler.AREA_PREFIX)
                    area_counts[area_name] = int(uni_graph.weight(uni_node, area_node))
            profiles[uni_name] = area_counts

        return profiles

    def university_top_areas(
        self, university: str | None = None, top_n: int = 5
    ) -> dict[str, list[tuple[str, int]]]:
        """Sorgu 6 (Menü 8): Üniversitelerin en çok akademisyen barındıran ilk `top_n` güçlü alanını döndürür."""
        # 1) Her üniversitenin {alan: hoca_sayisi} tablosunu al
        profiles = self._build_university_profiles()

        # 2) Tek bir üniversite istendiyse sadece onu, boş bırakıldıysa tüm üniversiteleri seç
        if university is not None:
            standard_uni = self.find_university(university)
            target_universities = [standard_uni]
        else:
            target_universities = self.list_universities()

        # 3) Her üniversitenin alanlarını hoca sayısına göre büyükten küçüğe sıralayıp ilk top_n alanı al
        result: dict[str, list[tuple[str, int]]] = {}
        for uni_name in target_universities:
            area_counts = profiles.get(uni_name, {})
            ranked_areas = list(area_counts.items())
            ranked_areas.sort(key=lambda item: (-item[1], item[0]))
            result[uni_name] = ranked_areas[: max(0, top_n)]

        return result

    # ------------------------------------------------------------------ #
    # 7. Benzer üniversiteler
    # ------------------------------------------------------------------ #
    def similar_universities(
        self, top_n: int = 10, method: str = "cosine"
    ) -> list[tuple[str, str, float]]:
        """Sorgu 7 (Menü 9): Araştırma alanı profili birbirine en çok benzeyen üniversite çiftlerini bulur."""
        if top_n <= 0:
            return []

        chosen_method = method.strip().lower()
        if chosen_method not in ("cosine", "jaccard"):
            raise ValueError(f"Geçersiz benzerlik yöntemi: '{method}'. 'cosine' veya 'jaccard' olmalı.")

        # 1) Tüm üniversitelerin {alan: hoca_sayisi} profillerini hazırla
        profiles = self._build_university_profiles()
        universities = self.list_universities()

        # 2) Tüm ikili üniversite çiftlerini seçilen yöntemle ("cosine" veya "jaccard") karşılaştır
        scored_pairs: list[tuple[str, str, float]] = []
        for uni_a, uni_b in combinations(universities, 2):
            profile_a = profiles.get(uni_a, {})
            profile_b = profiles.get(uni_b, {})

            if chosen_method == "cosine":
                # Kosinüs benzerliği hoca sayılarını ağırlık olarak kullanır
                float_a = {area: float(count) for area, count in profile_a.items()}
                float_b = {area: float(count) for area, count in profile_b.items()}
                score = cosine_similarity(float_a, float_b)
            else:
                # Jaccard yalnızca hangi alanların var olduğuna (küme olarak) bakar
                score = jaccard(set(profile_a.keys()), set(profile_b.keys()))

            if score > 0.0:
                scored_pairs.append((uni_a, uni_b, score))

        # 3) En yüksek benzerlik skoruna göre sıralayıp ilk top_n çifti döndür
        scored_pairs.sort(key=lambda item: (-item[2], item[0], item[1]))
        return scored_pairs[:top_n]

    # ------------------------------------------------------------------ #
    # 8. Üniversiteler arası işbirliği önerisi
    # ------------------------------------------------------------------ #
    def cross_university_pairs(self, top_n: int = 10) -> list[tuple[Academic, Academic, float]]:
        """Sorgu 8 (Menü 10): Farklı üniversitelerde çalışıp alanları en çok örtüşen akademisyen çiftlerini önerir."""
        if top_n <= 0:
            return []

        # 1) Akademisyen Benzerlik grafındaki tüm kenarları gez; yalnızca FARKLI üniversitede olan çiftleri seç
        candidates: list[tuple[Academic, Academic, float]] = []
        for node_u, node_v, score in self.graphs.academic_similarity.edges():
            id_u = node_u.removeprefix(sabitler.ACADEMIC_PREFIX)
            id_v = node_v.removeprefix(sabitler.ACADEMIC_PREFIX)
            academic_u = self._by_id.get(id_u)
            academic_v = self._by_id.get(id_v)

            if academic_u and academic_v and academic_u.university != academic_v.university:
                # Sıralama tutarlılığı için alfabetik olarak önce gelen ismi sola koy
                if academic_u.name <= academic_v.name:
                    candidates.append((academic_u, academic_v, score))
                else:
                    candidates.append((academic_v, academic_u, score))

        # 2) Jaccard skoruna göre büyükten küçüğe sıralayıp ilk top_n işbirliği adayını döndür
        candidates.sort(key=lambda item: (-item[2], item[0].name, item[1].name))
        return candidates[:top_n]

    # ------------------------------------------------------------------ #
    # 9. Nadir alanlar
    # ------------------------------------------------------------------ #
    def rare_areas(self, max_universities: int = 2) -> list[tuple[str, list[str]]]:
        """Sorgu 9 (Menü 11): Yalnızca en fazla `max_universities` (ör. 1 veya 2) üniversitede çalışılan nadir alanları bulur."""
        if max_universities <= 0:
            return []

        rare_list: list[tuple[str, list[str]]] = []
        uni_graph = self.graphs.university_area

        # 1) Üniversite–Alan grafında her alan düğümünün kaç farklı üniversiteye bağlı olduğuna bak
        for area_name in self.list_areas():
            area_node = f"{sabitler.AREA_PREFIX}{area_name}"
            if not uni_graph.has_node(area_node):
                continue

            # Alan düğümünün komşuları o alanda en az 1 hocası bulunan üniversitelerdir ("U:<üniversite>")
            universities: list[str] = []
            for node_id in uni_graph.neighbors(area_node):
                universities.append(node_id.removeprefix(sabitler.UNIVERSITY_PREFIX))
            universities.sort()

            # 2) Üniversite sayısı 1 ile max_universities arasındaysa nadir alan listesine ekle
            if 1 <= len(universities) <= max_universities:
                rare_list.append((area_name, universities))

        # 3) Önce en nadir olanlar (1 üniversiteli, sonra 2 üniversiteli), eşitlikte alan adına göre sırala
        rare_list.sort(key=lambda item: (len(item[1]), item[0]))
        return rare_list

    # ------------------------------------------------------------------ #
    # 10. Danışman önerisi
    # ------------------------------------------------------------------ #
    def recommend_advisors(
        self,
        interests: list[str],
        university: str | None = None,
        top_n: int = 10,
        use_hierarchy: bool = False,
    ) -> list[tuple[Academic, float]]:
        """Sorgu 10 (Menü 12): Öğrencinin ilgi alanlarına en uygun tez/proje danışmanı akademisyenleri önerir."""
        if top_n <= 0 or not interests:
            return []

        # 1) Öğrencinin girdiği ilgi alanlarını ("derin öğrenme", "nlp" vb.) resmi alan adlarına çevir
        normalized_interests: set[str] = set()
        for raw_interest in interests:
            cleaned = raw_interest.strip()
            if not cleaned:
                continue
            direct_key = to_search_key(cleaned.replace("-", " ").replace("_", " "))
            if direct_key in self._area_lookup:
                normalized_interests.add(self._area_lookup[direct_key])
            else:
                norm = self._area_normalizer.normalize(cleaned)
                if norm:
                    norm_key = to_search_key(norm)
                    normalized_interests.add(self._area_lookup.get(norm_key, norm))

        if not normalized_interests:
            return []

        # 2) Üniversite filtresi verildiyse adayları sadece o üniversitedeki hocalarla sınırla
        if university is not None:
            standard_uni = self.find_university(university)
            candidate_academics = self._by_university.get(standard_uni, [])
        else:
            candidate_academics = self.academics

        # 3) Bonus hiyerarşi seçeneği açıksa üst-alt alan ağacını yükle
        hierarchy: AreaHierarchy | None = None
        if use_hierarchy and sabitler.AREA_HIERARCHY_FILE.exists():
            hierarchy = AreaHierarchy.from_json(sabitler.AREA_HIERARCHY_FILE)

        # 4) Her aday hoca için öğrencinin ilgi kümesiyle benzerlik skorunu hesapla
        recommendations: list[tuple[Academic, float]] = []
        for academic in candidate_academics:
            if not academic.areas:
                continue
            if hierarchy is not None:
                score = hierarchy.weighted_similarity(normalized_interests, academic.areas)
            else:
                score = jaccard(normalized_interests, academic.areas)

            if score > 0.0:
                recommendations.append((academic, score))

        # 5) Skora göre büyükten küçüğe sıralayıp ilk top_n danışmanı döndür
        recommendations.sort(key=lambda item: (-item[1], item[0].name))
        return recommendations[:top_n]
