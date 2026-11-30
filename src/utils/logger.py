"""Merkezi loglama ayarı. Tüm modüller `get_logger(__name__)` kullanır."""

import logging


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Biçimlendirilmiş bir logger döndürür (konsol + isteğe bağlı dosya)."""
    # TODO: handler'ı yalnızca bir kez ekle, format: "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    raise NotImplementedError
