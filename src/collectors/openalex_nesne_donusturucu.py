"""
OpenAlex verisini Academic nesnelerine dönüştüren toplayıcı.

İki kullanım şekli vardır:
    1. collect(university): Kurumdaki CS yazarlarını doğrudan OpenAlex'ten çeker.
    2. enrich(academic, university): Web'den gelen bir hocayı OpenAlex'te bulur
       ve çalışma alanlarını (topics / keywords) ekler.
"""

from src.collectors.veriler_ortak_arayuz import BaseCollector
from src.collectors.openalex_client import OpenAlexClient
from src.models import Academic, University


class OpenAlexCollector(BaseCollector):
    """OpenAlex tabanlı akademisyen toplayıcı."""

    source_name = "openalex"

    def __init__(self, client: OpenAlexClient, max_topics: int = 10) -> None:
        # TODO
        raise NotImplementedError

    def collect(self, university: University) -> list[Academic]:
        """Üniversitenin OpenAlex kurum kimliğiyle CS yazarlarını toplar."""
        # TODO: client.get_authors_by_institution(...) -> author_to_academic(...)
        raise NotImplementedError

    def enrich(self, academic: Academic, university: University) -> Academic:
        """Web'den gelen akademisyeni OpenAlex'te arar, eşleşirse alanlarını ekler."""
        # TODO: client.search_author(...) -> best_match(...) -> extract_areas(...)
        raise NotImplementedError

    def author_to_academic(self, author: dict, university: University) -> Academic:
        """OpenAlex author JSON -> Academic (yalnızca kamuya açık alanlar)."""
        # TODO
        raise NotImplementedError

    def extract_areas(self, author: dict) -> set[str]:
        """Yazar JSON'undan çalışma alanlarını çıkarır.

        Kaynaklar (öncelik sırasıyla):
            - author["topics"][*]["display_name"]  (+ subfield / field bilgisi)
            - author["x_concepts"]                 (eski, yedek olarak)
        """
        # TODO
        raise NotImplementedError

    def best_match(self, academic: Academic, candidates: list[dict]) -> dict | None:
        """Aday OpenAlex yazarları arasından ad + kurum benzerliğine göre en iyisini seçer.

        Yanlış eşleşmeleri önlemek için eşik değerinin altındaki adaylar reddedilir.
        """
        # TODO
        raise NotImplementedError
