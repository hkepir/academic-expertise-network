"""Merkezi loglama ayarı. Tüm modüller `get_logger(__name__)` kullanır."""

import logging
from pathlib import Path

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s" #Log Formatı = Olayın gerçekleştiği Tarih ve Saat, Log seviyesinin adı, Log modülünün adı, yazdırılacak mesaj
DATE_FORMAT = "%Y-%m-%d %H:%M:%S" # tarih formatı = Yıl - Ay - Gün Saat:Dakika:Saniye


def get_logger(
    name: str, # Loglama yapılacak modülün adı
    level: int = logging.INFO, # Loglama seviyesi
    log_file: Path | str | None = None, # Log dosyası
) -> logging.Logger:
    """Biçimlendirilmiş bir logger döndürür (konsol + isteğe bağlı dosya)."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    # Aynı modül için get_logger tekrar çağrıldığında çift log basılmasını önle
    has_stream = any(
        type(h) is logging.StreamHandler for h in logger.handlers # StreamHandler = Logları konsola yazdırır.
    )
    if not has_stream:
        stream_handler = logging.StreamHandler() # Logları konsola yazdırır.
        stream_handler.setFormatter(formatter) # Log formatını ayarlar.
        logger.addHandler(stream_handler) # Logları konsola ekler.

    if log_file is not None:
        log_path = Path(log_file).resolve()
        has_file = any(
            isinstance(h, logging.FileHandler) and Path(h.baseFilename).resolve() == log_path
            for h in logger.handlers # Log dosyası olup olmadığını kontrol eder.
        )
        if not has_file:
            log_path.parent.mkdir(parents=True, exist_ok=True) # Log dosyasının klasörünü oluşturur.
            file_handler = logging.FileHandler(log_path, encoding="utf-8") # Log dosyasını oluşturur.
            file_handler.setFormatter(formatter) # Log formatını ayarlar.
            logger.addHandler(file_handler) # Logları dosyaya ekler.

    return logger
