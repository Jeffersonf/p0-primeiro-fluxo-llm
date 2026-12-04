"""Configuração de logs simples e seguros (sem expor segredos ou dados pessoais)."""

import logging
from pathlib import Path
import re
from typing import Optional

_GEMINI_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z\-_]{10,}")


class SecretRedactionFilter(logging.Filter):
    """Mascara chaves de API e tokens caso apareçam acidentalmente nos registros."""

    def __init__(self, secrets: Optional[list[str]] = None) -> None:
        super().__init__()
        self._secrets = [s for s in (secrets or []) if s]

    def _sanitize(self, value: str) -> str:
        sanitized = _GEMINI_KEY_PATTERN.sub("[REDACTED_API_KEY]", value)
        for secret in self._secrets:
            if secret in sanitized:
                sanitized = sanitized.replace(secret, "[REDACTED_SECRET]")
        return sanitized

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._sanitize(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    self._sanitize(arg) if isinstance(arg, str) else arg
                    for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: self._sanitize(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


def configure_logger(
    level_name: str = "INFO",
    log_file: Optional[str] = None,
    log_to_console: bool = False,
    secrets: Optional[list[str]] = None,
) -> logging.Logger:
    """Inicializa o logger da aplicação com filtro de redação de segredos."""
    logger = logging.getLogger("triador")
    logger.handlers.clear()
    logger.propagate = False

    numeric_level = getattr(logging, level_name.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    redactor = SecretRedactionFilter(secrets=secrets)

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.addFilter(redactor)
        logger.addHandler(file_handler)

    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.addFilter(redactor)
        logger.addHandler(console_handler)

    if not logger.handlers:
        logger.addHandler(logging.NullHandler())

    return logger


def close_logger(logger: logging.Logger) -> None:
    """Libera handlers de arquivo abertos ao encerrar a execução."""
    for handler in list(logger.handlers):
        try:
            handler.flush()
            handler.close()
        except Exception:
            pass
    logger.handlers.clear()
