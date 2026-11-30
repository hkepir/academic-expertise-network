"""
Projeye özel istisna sınıfları.

Arayüz (CLI) bu istisnaları yakalayıp kullanıcıya anlaşılır mesaj gösterir;
böylece hatalı girişlerde program çökmez.
"""


class ProjectError(Exception):
    """Projedeki tüm özel hataların temel sınıfı."""


# --- Veri katmanı ---------------------------------------------------------
class DataLoadError(ProjectError):
    """Veri dosyası hiç okunamadığında (dosya yok, bozuk JSON vb.)."""


class ValidationError(ProjectError):
    """Tek bir kaydın doğrulaması başarısız olduğunda."""


# --- Veri toplama ---------------------------------------------------------
class CollectorError(ProjectError):
    """API isteği veya scraping sırasında oluşan hatalar."""


# --- Sorgular -------------------------------------------------------------
class EntityNotFoundError(ProjectError):
    """Aranan varlık bulunamadığında. `suggestions` benzer adları içerir."""

    def __init__(self, entity_type: str, query: str, suggestions: list[str] | None = None):
        self.entity_type = entity_type
        self.query = query
        self.suggestions = suggestions or []
        super().__init__(f"{entity_type} bulunamadı: '{query}'")


class AcademicNotFoundError(EntityNotFoundError):
    def __init__(self, query: str, suggestions: list[str] | None = None):
        super().__init__("Akademisyen", query, suggestions)


class AreaNotFoundError(EntityNotFoundError):
    def __init__(self, query: str, suggestions: list[str] | None = None):
        super().__init__("Alan", query, suggestions)


class UniversityNotFoundError(EntityNotFoundError):
    def __init__(self, query: str, suggestions: list[str] | None = None):
        super().__init__("Üniversite", query, suggestions)


# --- Graf -----------------------------------------------------------------
class GraphError(ProjectError):
    """Graf işlemlerindeki hatalar (olmayan düğüm vb.)."""


class NodeNotFoundError(GraphError):
    """Grafta bulunmayan bir düğüme erişilmeye çalışıldığında."""
