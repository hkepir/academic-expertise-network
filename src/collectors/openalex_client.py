"""
OpenAlex REST API için ince bir istemci (wrapper).

Sorumlulukları:
    - HTTP isteklerini yapmak (requests.Session)
    - mailto / api_key parametrelerini eklemek
    - Hata durumunda yeniden denemek (retry + backoff), rate limit'e uymak
    - Cursor tabanlı sayfalamayı yönetmek
    - Ham yanıtları isteğe bağlı olarak data/raw altına kaydetmek

Bu sınıf JSON döndürür; JSON -> Academic dönüşümü OpenAlexCollector'ın işidir.
Dokümantasyon: https://docs.openalex.org
"""

import os
import time
from collections.abc import Iterator

import requests

from src import sabitler
from src.utils.exceptions import CollectorError
from src.utils.loglama_ayari import get_logger

logger = get_logger(__name__)


class OpenAlexClient:
    """OpenAlex API istemcisi."""

    def __init__(
        self,
        base_url: str = sabitler.OPENALEX_BASE_URL,
        mailto: str = sabitler.OPENALEX_MAILTO,
        api_key: str = sabitler.OPENALEX_API_KEY,
        per_page: int = sabitler.OPENALEX_PER_PAGE,
        delay: float = sabitler.REQUEST_DELAY_SECONDS,
        max_retries: int = sabitler.MAX_RETRIES,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.per_page = per_page
        self.delay = delay
        self.max_retries = max_retries

        self.session = requests.Session()
        self.session.headers["User-Agent"] = sabitler.USER_AGENT

        resolved_mailto = (mailto or os.getenv("OPENALEX_MAILTO", "")).strip()
        resolved_key = (api_key or os.getenv("OPENALEX_API_KEY", "")).strip()
        self._default_params: dict[str, str] = {}
        if resolved_mailto: self._default_params["mailto"] = resolved_mailto
        if resolved_key: self._default_params["api_key"] = resolved_key

        # Günlük API kotası (HTTP 429) dolduğunda kalan yüzlerce istekte beklememek için devre kesici
        self.quota_exhausted: bool = False
        self._consecutive_429: int = 0

    def _mask(self, text: object) -> str:
        """Log ve hata mesajlarında API anahtarını *** ile gizler (URL'de açıkça görünmesin)."""
        message = str(text)
        key = self._default_params.get("api_key")
        return message.replace(key, "***") if key else message

    # ------------------------------------------------------------------ #
    # Düşük seviye
    # ------------------------------------------------------------------ #
    def _get(self, endpoint: str, params: dict | None = None) -> dict:
        """Tek bir GET isteği yapar; geçici 429/5xx için yeniden dener.

        Günlük kota bittiğinde `quota_exhausted` bayrağını açarak kalan istekleri beklemeden keser.
        """
        if self.quota_exhausted:
            raise CollectorError("OpenAlex günlük API kotası dolduğu için istek beklemeden atlandı.")

        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        merged = {**self._default_params, **(params or {})}
        last_status = 0

        for attempt in range(1, self.max_retries + 1):
            try:
                if self.delay > 0: time.sleep(self.delay)
                resp = self.session.get(url, params=merged, timeout=sabitler.REQUEST_TIMEOUT_SECONDS)
                last_status = resp.status_code

                if resp.status_code == 200:
                    self._consecutive_429 = 0
                    return resp.json()

                # Yanıt metni veya Retry-After günlük kota bittiğini söylüyorsa hiç beklemeden kes
                if resp.status_code == 429:
                    body_lower = resp.text.lower()
                    retry_after = int(resp.headers.get("Retry-After", "0") or 0)
                    if retry_after > 60 or any(w in body_lower for w in ("daily", "credit", "budget", "quota", "insufficient", "per day")):
                        self.quota_exhausted = True
                        logger.error("OpenAlex günlük API kotası doldu! Kalan istekler beklemeden durduruluyor.")
                        raise CollectorError(self._mask(f"OpenAlex günlük API kotası doldu: {resp.text[:200]}"))

                if resp.status_code == 429 or resp.status_code >= 500:
                    wait = 2**attempt
                    logger.warning("HTTP %d (%s) -> %ds sonra denenecek (%d/%d)", resp.status_code, endpoint, wait, attempt, self.max_retries)
                    time.sleep(wait)
                    continue

                raise CollectorError(self._mask(f"OpenAlex API hatası {resp.status_code} ({url}): {resp.text[:200]}"))
            except requests.RequestException as exc:
                if attempt == self.max_retries:
                    raise CollectorError(self._mask(f"OpenAlex bağlantı hatası ({url}): {exc}")) from exc
                wait = 2**attempt
                logger.warning("İstek hatası (%s) -> %ds sonra denenecek", self._mask(exc), wait)
                time.sleep(wait)

        if last_status == 429:
            self._consecutive_429 += 1
            if self._consecutive_429 >= 2:
                self.quota_exhausted = True
                logger.error("Üst üste kalıcı HTTP 429 alındı; günlük kota dolmuş kabul edilerek devre kesici açıldı.")

        raise CollectorError(self._mask(f"OpenAlex isteği tüm denemelerde başarısız oldu: {url}"))

    def paginate(self, endpoint: str, params: dict | None = None, max_results: int | None = None) -> Iterator[dict]:
        """`cursor=*` ile tüm sayfaları dolaşır ve sonuçları tek tek üretir (generator)."""
        query = {**(params or {}), "per-page": self.per_page, "cursor": "*"}
        yielded = 0

        while True:
            data = self._get(endpoint, query)
            results = data.get("results") or []
            if not results: break

            for item in results:
                yield item
                yielded += 1
                if max_results is not None and yielded >= max_results: return

            next_cursor = (data.get("meta") or {}).get("next_cursor")
            if not next_cursor: break
            query["cursor"] = next_cursor

    # ------------------------------------------------------------------ #
    # Kurumlar (institutions)
    # ------------------------------------------------------------------ #
    def search_institution(self, name: str) -> list[dict]:
        """Ada göre kurum arar: GET /institutions?search=<name>"""
        return self._get("institutions", {"search": name}).get("results") or []

    def get_institution(self, institution_id: str) -> dict:
        """GET /institutions/<id>"""
        clean_id = institution_id.rsplit("/", 1)[-1]
        return self._get(f"institutions/{clean_id}")

    # ------------------------------------------------------------------ #
    # Yazarlar (authors)
    # ------------------------------------------------------------------ #
    def get_authors_by_institution(
        self,
        institution_id: str,
        field_id: str | None = sabitler.OPENALEX_CS_FIELD_ID,
        max_results: int | None = None,
        min_works: int = 10,
        use_affiliations: bool = False,
    ) -> Iterator[dict]:
        """Kuruma bağlı (ve isteğe bağlı olarak CS alanında çalışan) yazarları toplu getirir."""
        clean_inst = institution_id.rsplit("/", 1)[-1]
        inst_field = "affiliations.institution.id" if use_affiliations else "last_known_institutions.id"
        filters = [f"{inst_field}:{clean_inst}"]
        if field_id:
            field_ref = field_id if str(field_id).startswith("fields/") else f"fields/{field_id}"
            filters.append(f"topics.field.id:{field_ref}")
        if min_works > 0:
            filters.append(f"works_count:>{min_works}")
        params = {"filter": ",".join(filters), "sort": "cited_by_count:desc"}
        yield from self.paginate("authors", params, max_results=max_results)

    def search_author(
        self,
        name: str,
        institution_id: str | None = None,
        use_affiliations: bool = False,
    ) -> list[dict]:
        """Ad (+ kurum) ile yazar arar. Web'den gelen hocayı OpenAlex'te bulmak için.

        Args:
            name: Aranacak akademisyen adı.
            institution_id: OpenAlex kurum kimliği (ör. "I48912391").
            use_affiliations: False ise yalnızca son yayındaki kuruma (`last_known_institutions.id`),
                True ise yazarın tüm yayın geçmişindeki kurumlara (`affiliations.institution.id`) bakar.
        """
        params: dict[str, str] = {"search": name}
        if institution_id:
            clean_inst = institution_id.rsplit("/", 1)[-1]
            # Son makalesinde TÜBİTAK veya ziyaretçi kurum görünen kadrolu hocaları kaçırmamak için
            # ikinci aşamada affiliations.institution.id filtresi kullanılır.
            inst_field = "affiliations.institution.id" if use_affiliations else "last_known_institutions.id"
            params["filter"] = f"{inst_field}:{clean_inst}"
        return self._get("authors", params).get("results") or []

    def get_author(self, author_id: str) -> dict:
        """GET /authors/<id>"""
        clean_id = author_id.rsplit("/", 1)[-1]
        return self._get(f"authors/{clean_id}")

    def get_author_works_keywords(self, author_id: str, max_works: int = 50) -> list[str]:
        """(İsteğe bağlı) Yazarın makalelerindeki `keywords` alanlarını toplar."""
        clean_id = author_id.rsplit("/", 1)[-1]
        params = {"filter": f"authorships.author.id:{clean_id}", "select": "keywords"}
        keywords: set[str] = set()
        for work in self.paginate("works", params, max_results=max_works):
            for kw in work.get("keywords") or []:
                text = kw.get("display_name") or kw.get("keyword", "") if isinstance(kw, dict) else str(kw)
                if text.strip(): keywords.add(text.strip())
        return sorted(keywords)

    def close(self) -> None:
        """HTTP oturumunu kapatır."""
        self.session.close()
