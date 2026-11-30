"""
Akademisyen modeli.

Sadece kamuya açık bilgiler tutulur: ad, unvan, birim ve çalışma alanları.
E-posta, telefon, fotoğraf vb. kişisel bilgiler KESİNLİKLE saklanmaz.
"""

from dataclasses import dataclass, field


@dataclass
class Academic:
    """Bir akademisyeni temsil eder.

    Attributes:
        id:          Benzersiz kimlik (ör. OpenAlex ID "A5023888391" veya üretilmiş slug).
        name:        Normalleştirilmiş ad soyad (unvansız).
        university:  Üniversitenin standart adı.
        title:       Akademik unvan (Prof. Dr., Doç. Dr., Dr. Öğr. Üyesi, ...).
        department:  Birim / bölüm adı.
        areas:       Normalleştirilmiş çalışma alanları kümesi (Jaccard için set).
        openalex_id: OpenAlex yazar kimliği (eşleşme bulunduysa).
        sources:     Verinin geldiği kaynaklar ("openalex", "web").
    """

    id: str
    name: str
    university: str
    title: str = ""
    department: str = ""
    areas: set[str] = field(default_factory=set)
    openalex_id: str | None = None
    sources: list[str] = field(default_factory=list)

    @property
    def area_count(self) -> int:
        """Akademisyenin çalışma alanı sayısı."""
        # TODO
        raise NotImplementedError

    def add_area(self, area: str) -> None:
        """Alan kümesine yeni bir (normalleştirilmiş) alan ekler."""
        # TODO
        raise NotImplementedError

    def to_dict(self) -> dict:
        """JSON'a yazılabilir sözlüğe dönüştürür (set -> sıralı liste)."""
        # TODO
        raise NotImplementedError

    def to_csv_row(self, separator: str = ";") -> dict:
        """CSV satırına dönüştürür; alanlar `separator` ile birleştirilir."""
        # TODO
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict) -> "Academic":
        """JSON/CSV kaydından nesne oluşturur.

        Not: Doğrulama src.data_layer.loader içinde yapılır; burası sadece dönüştürür.
        """
        # TODO
        raise NotImplementedError

    def __hash__(self) -> int:
        return hash(self.id)
