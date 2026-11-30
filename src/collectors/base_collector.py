"""
Tüm veri toplayıcıların ortak arayüzü (soyut sınıf).

OpenAlexCollector ve WebScraperCollector bu sınıftan türer; pipeline
hangi kaynakla çalıştığını bilmeden `collect()` çağırabilir (polimorfizm).
"""

from abc import ABC, abstractmethod

from src.models import Academic, University


class BaseCollector(ABC):
    """Bir üniversite için akademisyen verisi toplayan soyut sınıf."""

    source_name: str = "base"

    @abstractmethod
    def collect(self, university: University) -> list[Academic]:
        """Verilen üniversitenin CS/CENG akademisyenlerini toplar.

        Hata durumunda tüm süreci durdurmak yerine CollectorError fırlatmalı;
        pipeline bu hatayı loglayıp sonraki üniversiteye geçer.
        """
        raise NotImplementedError
