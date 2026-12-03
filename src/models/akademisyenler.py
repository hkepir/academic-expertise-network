"""
Akademisyen modeli.

Sadece kamuya açık bilgiler tutulur: ad, unvan, birim ve çalışma alanları.
E-posta, telefon, fotoğraf vb. kişisel bilgiler KESİNLİKLE saklanmaz.
"""

from dataclasses import dataclass, field

from src.utils.metin_isleme import normalize_whitespace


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
        return len(self.areas)

    def add_area(self, area: str) -> None:
        """Alan kümesine yeni bir (normalleştirilmiş) alan ekler."""
        area = normalize_whitespace(area or "")
        if area:
            self.areas.add(area)

    def to_dict(self) -> dict:
        """JSON'a yazılabilir sözlüğe dönüştürür (set -> sıralı liste)."""
        return {
            "id": self.id,
            "name": self.name,
            "university": self.university,
            "title": self.title,
            "department": self.department,
            "areas": sorted(self.areas),
            "openalex_id": self.openalex_id,
            "sources": list(self.sources),
        }

    def to_csv_row(self, separator: str = ";") -> dict:
        """CSV satırına dönüştürür; alanlar `separator` ile birleştirilir."""
        row = self.to_dict()
        row["areas"] = separator.join(sorted(self.areas))
        row["sources"] = separator.join(self.sources)
        row["openalex_id"] = self.openalex_id or ""
        return row

    @classmethod
    def from_dict(cls, data: dict) -> "Academic":
        """JSON/CSV kaydından nesne oluşturur.

        Not: Doğrulama src.data_layer.veri_dogrulama içinde yapılır; burası sadece dönüştürür.
        """
        return cls(
            id=str(data.get("id", "")),
            name=data.get("name", ""),
            university=data.get("university", ""),
            title=data.get("title") or "",
            department=data.get("department") or "",
            areas=set(data.get("areas") or []),
            openalex_id=data.get("openalex_id") or None,
            sources=list(data.get("sources") or []),
        )

    def __hash__(self) -> int:
        return hash(self.id)
