"""
JSON / CSV veri dosyasını okuyan ve doğrulayan modül.  (Ödev 4.1 - zorunlu)

Hatalı ya da eksik satırlar programı DURDURMAZ; atlanır ve LoadReport içinde
satır numarası + sebep ile raporlanır.
"""

from dataclasses import dataclass, field
from pathlib import Path

from src.models import Academic


@dataclass
class RowError:
    """Tek bir hatalı satırın bilgisi."""

    row_number: int
    reason: str
    raw: dict | str | None = None


@dataclass
class LoadReport:
    """Veri yükleme raporu."""

    source: str = ""
    total_rows: int = 0
    valid_rows: int = 0
    errors: list[RowError] = field(default_factory=list)
    warnings: list[RowError] = field(default_factory=list)   # ör. alanı olmayan hoca, tekrar kayıt

    @property
    def invalid_rows(self) -> int:
        # TODO
        raise NotImplementedError

    def summary(self) -> str:
        """Kullanıcıya gösterilecek okunabilir özet metni."""
        # TODO
        raise NotImplementedError

    def save(self, path: Path) -> None:
        """Raporu metin dosyasına yazar (output/reports/load_report.txt)."""
        # TODO
        raise NotImplementedError


class DataLoader:
    """Akademisyen verisini dosyadan okur, doğrular ve Academic listesine çevirir."""

    def load(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """Dosya uzantısına göre load_json / load_csv çağırır.

        Raises:
            DataLoadError: Dosya yoksa veya tamamen okunamıyorsa.
        """
        # TODO
        raise NotImplementedError

    def load_json(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """JSON dosyasını okur (kök: akademisyen listesi)."""
        # TODO
        raise NotImplementedError

    def load_csv(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """CSV dosyasını okur (csv.DictReader). `areas` sütunu ';' ile ayrılmıştır."""
        # TODO
        raise NotImplementedError

    def validate_record(self, record: dict) -> list[str]:
        """Bir kaydı doğrular, hata mesajları listesi döndürür (boş liste = geçerli).

        Kontroller: zorunlu alanlar (config.REQUIRED_FIELDS), boş ad/üniversite,
        `areas` tipi ve boşluğu, tekrar eden id.
        """
        # TODO
        raise NotImplementedError
