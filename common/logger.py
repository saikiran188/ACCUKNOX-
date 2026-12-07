"""Centralized logging configuration for all assignment modules."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlparse

from common.config import get_shared_config

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def sanitize_url_for_log(url: str) -> str:
    """Return a log-safe representation of a URL without query parameters or credentials."""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.hostname:
        return "<invalid-url>"
    port_part = f":{parsed.port}" if parsed.port else ""
    return f"{parsed.scheme}://{parsed.hostname}{port_part}{parsed.path}"


def setup_logger(
    name: str,
    log_file: Path | None = None,
    level: str | None = None,
) -> logging.Logger:
    """Configure and return a logger with console and rotating file handlers.

    Args:
        name: Logger name (typically ``__name__``).
        log_file: Optional override for the log file path.
        level: Optional override for the logging level string.

    Returns:
        Configured ``logging.Logger`` instance.
    """
    shared_cfg = get_shared_config()
    resolved_level = getattr(logging, (level or shared_cfg.log_level).upper(), logging.INFO)
    resolved_file = log_file or shared_cfg.log_file

    logger = logging.getLogger(name)
    logger.setLevel(resolved_level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(resolved_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    resolved_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        filename=resolved_file,
        maxBytes=1_048_576,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
