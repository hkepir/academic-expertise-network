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

from dataclasses import dataclass

from src.graph.graf_olusturucu import GraphSet
from src.models import Academic


@dataclass
class PathStep:
    """En kısa yoldaki bir adım (gösterim için)."""

    node_id: str
    label: str
    kind: str  # "academic" | "area"


class QueryService:
    """Tüm sorguların giriş noktası."""

    def __init__(self, academics: list[Academic], graphs: GraphSet) -> None:
        """Hızlı arama için indeksleri kurar:
        id -> Academic, arama anahtarı (to_search_key(ad)) -> [Academic],
        üniversite -> [Academic], alan arama anahtarı -> standart alan adı.
        """
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # Varlık bulma (kullanıcı girdisini çözümleme)
    # ------------------------------------------------------------------ #
    def find_academic(self, name: str) -> Academic:
        """Ada göre akademisyen bulur (büyük/küçük harf ve Türkçe karakter duyarsız).

        Raises:
            AcademicNotFoundError: Bulunamazsa (fuzzy öneri listesiyle).
        Not: Aynı adda birden fazla kişi varsa arayüz kullanıcıya seçim yaptırmalı.
        """
        # TODO
        raise NotImplementedError

    def find_academics_by_name(self, name: str) -> list[Academic]:
        """Aynı ada sahip tüm akademisyenleri döndürür (farklı üniversiteler)."""
        # TODO
        raise NotImplementedError

    def find_area(self, area: str) -> str:
        """Raises: AreaNotFoundError"""
        # TODO
        raise NotImplementedError

    def find_university(self, university: str) -> str:
        """Raises: UniversityNotFoundError"""
        # TODO
        raise NotImplementedError

    def list_universities(self) -> list[str]:
        # TODO
        raise NotImplementedError

    def list_areas(self) -> list[str]:
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 1. Temel sorgular
    # ------------------------------------------------------------------ #
    def academics_in_area(self, area: str) -> list[Academic]:
        # TODO
        raise NotImplementedError

    def areas_of_academic(self, name: str) -> list[str]:
        # TODO
        raise NotImplementedError

    def academics_in_university(self, university: str) -> list[Academic]:
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 2. En kısa yol
    # ------------------------------------------------------------------ #
    def shortest_path(self, name_a: str, name_b: str) -> list[PathStep] | None:
        """Akademisyen–Alan grafında BFS ile en kısa yol. Yol yoksa None."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 3. Merkezi düğümler
    # ------------------------------------------------------------------ #
    def central_academics(self, top_n: int = 10) -> list[tuple[Academic, int]]:
        """En çok alanda çalışan akademisyenler."""
        # TODO
        raise NotImplementedError

    def central_areas(self, top_n: int = 10) -> list[tuple[str, int]]:
        """En çok akademisyenin çalıştığı alanlar."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 4. Bağlantılı bileşenler
    # ------------------------------------------------------------------ #
    def component_summary(self) -> dict:
        """Benzerlik grafında bileşen sayısı, en büyük bileşenin boyutu vb."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 5. Benzer akademisyenler
    # ------------------------------------------------------------------ #
    def similar_academics(self, name: str, top_n: int = 5) -> list[tuple[Academic, float]]:
        """Jaccard'a göre en benzer `top_n` akademisyen."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 6. Üniversitelerin güçlü olduğu alanlar
    # ------------------------------------------------------------------ #
    def university_top_areas(self, university: str | None = None, top_n: int = 5) -> dict[str, list[tuple[str, int]]]:
        """Her üniversite (veya yalnızca verilen) için en çok hoca barındıran `top_n` alan."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 7. Benzer üniversiteler
    # ------------------------------------------------------------------ #
    def similar_universities(self, top_n: int = 10, method: str = "cosine") -> list[tuple[str, str, float]]:
        """Alan profili en çok benzeyen üniversite çiftleri ("cosine" veya "jaccard")."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 8. Üniversiteler arası işbirliği önerisi
    # ------------------------------------------------------------------ #
    def cross_university_pairs(self, top_n: int = 10) -> list[tuple[Academic, Academic, float]]:
        """Farklı üniversitelerdeki en benzer akademisyen çiftleri."""
        # TODO
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # 9. Nadir alanlar
    # ------------------------------------------------------------------ #
    def rare_areas(self, max_universities: int = 2) -> list[tuple[str, list[str]]]:
        """Yalnızca 1 veya 2 üniversitede çalışılan alanlar ve o üniversiteler."""
        # TODO
        raise NotImplementedError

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
        """Kullanıcının ilgi alanlarına göre akademisyenleri benzerlik skoruyla sıralar.

        - İlgi alanları önce AreaNormalizer ile normalleştirilir.
        - Skor: Jaccard(ilgi_kümesi, hoca_alanları) (+ bonus: hiyerarşi ile kısmi eşleşme).
        - `university` verilirse sonuçlar o üniversiteyle filtrelenir.
        """
        # TODO
        raise NotImplementedError
