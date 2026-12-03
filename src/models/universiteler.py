"""
Üniversite modeli.

data/universities.json dosyasındaki her kayıt bir University nesnesine dönüşür.
Scraper ayarları (CSS seçicileri vb.) da burada tutulur; böylece her üniversite
için ayrı kod yazmak yerine yapılandırma ile tek bir genel scraper kullanılabilir.
"""

from dataclasses import asdict, dataclass, field


@dataclass
class ScraperConfig:
    """Bir bölüm web sayfasının nasıl kazınacağını tanımlar.

    Attributes:
        type:            "static" (requests + BeautifulSoup) veya "dynamic" (Selenium).
        list_selector:   Her akademisyen kartını/satırını seçen CSS seçici.
        name_selector:   Kart içindeki ad alanının seçicisi.
        title_selector:  Kart içindeki unvan alanının seçicisi.
        keyword_selector: Kart içindeki anahtar kelime/ilgi alanı seçicisi (varsa).
        next_page_selector: Sayfalama varsa "sonraki" bağlantısının seçicisi.
    """

    type: str = "static"
    list_selector: str = ""
    name_selector: str = ""
    title_selector: str = ""
    keyword_selector: str = ""
    next_page_selector: str = ""


@dataclass
class University:
    """Bir üniversiteyi ve veri kaynaklarını temsil eder.

    Attributes:
        name:            Standart üniversite adı (graf düğümünde kullanılır).
        country:         Ülke kodu (TR, US, ...).
        openalex_id:     OpenAlex kurum kimliği (ör. "I4210149906").
        department_url:  CS/CENG bölümü akademik kadro sayfası.
        scraper:         Web sayfası kazıma ayarları.
        aliases:         Farklı kaynaklarda geçen alternatif adlar.
    """

    name: str
    country: str = ""
    openalex_id: str | None = None
    department_url: str | None = None
    scraper: ScraperConfig = field(default_factory=ScraperConfig)
    aliases: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "University":
        """universities.json kaydından nesne oluşturur."""
        scraper = ScraperConfig(**(data.get("scraper") or {}))
        return cls(
            name=data["name"],
            country=data.get("country", ""),
            openalex_id=data.get("openalex_id"),
            department_url=data.get("department_url"),
            scraper=scraper,
            aliases=list(data.get("aliases") or []),
        )

    def to_dict(self) -> dict:
        """Sözlüğe dönüştürür."""
        return asdict(self)
