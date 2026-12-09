"""
JSON / CSV veri dosyasını okuyan ve doğrulayan modül.  (Ödev 4.1 - zorunlu)

Hatalı ya da eksik satırlar programı DURDURMAZ; atlanır ve LoadReport içinde
satır numarası + sebep ile raporlanır.
"""

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from src import sabitler
from src.models import Academic
from src.utils.exceptions import DataLoadError
from src.utils.metin_isleme import normalize_whitespace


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
    warnings: list[RowError] = field(default_factory=list)   # ör. alanı, unvanı veya bölümü boş hoca
    missing_title: int = 0           # Unvanı boş geçerli kayıt sayısı
    missing_department: int = 0      # Bölümü boş geçerli kayıt sayısı
    missing_areas: int = 0           # Çalışma alanı boş geçerli kayıt sayısı
    openalex_only_universities: list[str] = field(default_factory=list)  # Web sayfasından hiç veri gelmeyenler

    @property
    def invalid_rows(self) -> int:
        return len(self.errors)

    def _overview_lines(self) -> list[str]:
        """Özet ve dosya raporunun ortak başı: sayılar + eksik bilgi dökümü."""
        lines = [
            f"Veri Kaynağı   : {self.source or '-'}",
            f"Toplam Kayıt   : {self.total_rows}",
            f"Geçerli Kayıt  : {self.valid_rows}",
            f"Hatalı (Atlanan): {self.invalid_rows}",
            f"Uyarı Sayısı   : {len(self.warnings)}",
            "",
            "Eksik Bilgi (kayıtlar atlanmadı, uyarı olarak raporlandı):",
            f"  Unvanı boş         : {self.missing_title} / {self.valid_rows}",
            f"  Bölümü boş         : {self.missing_department} / {self.valid_rows}",
            f"  Çalışma alanı boş  : {self.missing_areas} / {self.valid_rows}",
        ]
        if self.openalex_only_universities:
            lines.append(
                f"  Yalnızca OpenAlex verisi olan üniversiteler ({len(self.openalex_only_universities)}; "
                "web sayfası okunamadığı için unvan/bölüm yok):"
            )
            lines.extend(f"    - {university}" for university in self.openalex_only_universities)
        return lines

    def summary(self) -> str:
        """Kullanıcıya gösterilecek okunabilir özet metni."""
        lines = self._overview_lines()
        if self.errors:
            lines.append("\nAtlanan Hatalı Satırlar:")
            for err in self.errors:
                lines.append(f"  - Satır {err.row_number}: {err.reason}")
        if self.warnings:
            lines.append(f"\nUyarılar (ilk 15 / toplam {len(self.warnings)}):")
            for warn in self.warnings[:15]:
                lines.append(f"  - Satır {warn.row_number}: {warn.reason}")
        return "\n".join(lines)

    def save(self, path: Path) -> None:
        """Raporu metin dosyasına yazar (output/reports/load_report.txt)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Dosyaya yazarken tüm uyarıları da tam liste olarak kaydet
        lines = self._overview_lines()
        if self.errors:
            lines.append("\nAtlanan Hatalı Satırlar:")
            lines.extend(f"  - Satır {e.row_number}: {e.reason}" for e in self.errors)
        if self.warnings:
            lines.append("\nUyarılar:")
            lines.extend(f"  - Satır {w.row_number}: {w.reason}" for w in self.warnings)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class DataLoader:
    """Akademisyen verisini dosyadan okur, doğrular ve Academic listesine çevirir."""

    def load(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """Dosya uzantısına göre load_json / load_csv çağırır.

        Raises:
            DataLoadError: Dosya yoksa veya tamamen okunamıyorsa.
        """
        path = Path(path)
        if not path.exists() or not path.is_file():
            raise DataLoadError(f"Veri dosyası bulunamadı: {path}")

        suffix = path.suffix.lower()
        if suffix == ".json":
            return self.load_json(path)
        if suffix == ".csv":
            return self.load_csv(path)
        raise DataLoadError(f"Desteklenmeyen veri dosyası uzantısı: '{suffix}' ({path})")

    def load_json(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """JSON dosyasını okur (kök: akademisyen listesi)."""
        path = Path(path)
        if not path.exists() or not path.is_file():
            raise DataLoadError(f"JSON dosyası bulunamadı: {path}")

        try:
            raw_data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DataLoadError(f"JSON dosyası okunamadı ({path}): {exc}") from exc

        if not isinstance(raw_data, list):
            raise DataLoadError(f"JSON kök elemanı liste olmalı ({path}).")

        return self._process_records(raw_data, source=str(path), start_row=1)

    def load_csv(self, path: Path) -> tuple[list[Academic], LoadReport]:
        """CSV dosyasını okur (csv.DictReader). `areas` sütunu ';' ile ayrılmıştır."""
        path = Path(path)
        if not path.exists() or not path.is_file():
            raise DataLoadError(f"CSV dosyası bulunamadı: {path}")

        try:
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    raise DataLoadError(f"CSV başlık satırı (header) bulunamadı: {path}")
                sep = sabitler.CSV_AREA_SEPARATOR
                records: list[dict] = []
                for row in reader:
                    rec: dict = dict(row)
                    # CSV'de 'areas' sütunu varsa ';' ile böl; sütun hiç yoksa None bırak (validate yakalar)
                    raw_areas = row.get("areas")
                    if raw_areas is not None:
                        rec["areas"] = [a.strip() for a in raw_areas.split(sep) if a.strip()]
                    raw_sources = row.get("sources")
                    rec["sources"] = (
                        [s.strip() for s in raw_sources.split(sep) if s.strip()]
                        if raw_sources
                        else []
                    )
                    rec["openalex_id"] = (row.get("openalex_id") or "").strip() or None
                    records.append(rec)
        except DataLoadError:
            raise
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise DataLoadError(f"CSV dosyası okunamadı ({path}): {exc}") from exc

        # CSV'de 1. satır başlık olduğu için veri satırları 2'den başlar
        return self._process_records(records, source=str(path), start_row=2)

    def validate_record(self, record: dict) -> list[str]:
        """Bir kaydı doğrular, hata mesajları listesi döndürür (boş liste = geçerli).

        Kontroller: zorunlu alanlar (config.REQUIRED_FIELDS), boş ad/üniversite,
        `areas` tipi ve boşluğu, tekrar eden id.
        """
        if not isinstance(record, dict):
            return ["Kayıt sözlük (dict) formatında değil."]

        errors: list[str] = []
        for req in sabitler.REQUIRED_FIELDS:
            if req not in record or record[req] is None:
                errors.append(f"Eksik zorunlu alan: '{req}'")

        # Zorunlu metin alanlarının boşluk kontrolü (id, name, university)
        for text_field in ("id", "name", "university"):
            if text_field in record and record[text_field] is not None:
                if not isinstance(record[text_field], str) or not record[text_field].strip():
                    errors.append(f"'{text_field}' alanı boş veya geçersiz.")

        # 'areas' alanı mevcutsa liste/küme tipinde ve elemanları metin olmalı
        if "areas" in record and record["areas"] is not None:
            areas = record["areas"]
            if not isinstance(areas, (list, set, tuple)):
                errors.append("'areas' alanı liste tipinde olmalı.")
            elif any(not isinstance(a, str) for a in areas):
                errors.append("'areas' içindeki tüm elemanlar metin (str) olmalı.")

        return errors

    def _process_records(
        self, records: list, source: str, start_row: int = 1
    ) -> tuple[list[Academic], LoadReport]:
        """Ham kayıt listesini doğrular, tekrar eden ID'leri ayıklar ve rapor üretir."""
        report = LoadReport(source=source, total_rows=len(records))
        academics: list[Academic] = []
        seen_ids: set[str] = set()

        for idx, rec in enumerate(records, start=start_row):
            reasons = self.validate_record(rec)
            if reasons:
                report.errors.append(RowError(row_number=idx, reason="; ".join(reasons), raw=rec))
                continue

            rec_id = normalize_whitespace(rec["id"])
            if rec_id in seen_ids:
                report.errors.append(
                    RowError(row_number=idx, reason=f"Tekrar eden id: '{rec_id}'", raw=rec)
                )
                continue
            seen_ids.add(rec_id)

            cleaned_areas = {
                normalize_whitespace(a) for a in rec["areas"] if normalize_whitespace(a)
            }
            academic = Academic(
                id=rec_id,
                name=normalize_whitespace(rec["name"]),
                university=normalize_whitespace(rec["university"]),
                title=normalize_whitespace(str(rec.get("title") or "")),
                department=normalize_whitespace(str(rec.get("department") or "")),
                areas=cleaned_areas,
                openalex_id=normalize_whitespace(str(rec.get("openalex_id") or "")) or None,
                sources=[
                    normalize_whitespace(str(s))
                    for s in (rec.get("sources") or [])
                    if normalize_whitespace(str(s))
                ],
            )

            # Alanı, unvanı veya bölümü boş olan akademisyenler geçerli sayılır; eksikler tek uyarıda raporlanır
            missing = [
                name
                for name, is_missing in (
                    ("çalışma alanı", not academic.areas),
                    ("unvan", not academic.title),
                    ("bölüm", not academic.department),
                )
                if is_missing
            ]
            report.missing_areas += not academic.areas
            report.missing_title += not academic.title
            report.missing_department += not academic.department
            if missing:
                report.warnings.append(
                    RowError(
                        row_number=idx,
                        reason=f"Boş bilgi ({', '.join(missing)}): {academic.name} ({academic.university})",
                        raw=rec,
                    )
                )

            academics.append(academic)

        report.valid_rows = len(academics)
        report.openalex_only_universities = self._openalex_only_universities(academics)
        return academics, report

    @staticmethod
    def _openalex_only_universities(academics: list[Academic]) -> list[str]:
        """Tüm hocalarının kaynağı yalnızca OpenAlex olan (web sayfasından veri gelmemiş) üniversiteler."""
        sources_by_university: dict[str, set[str]] = {}
        for academic in academics:
            sources_by_university.setdefault(academic.university, set()).update(academic.sources or ["-"])
        return sorted(university for university, sources in sources_by_university.items() if sources == {"openalex"})
