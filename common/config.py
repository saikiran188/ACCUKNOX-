"""Shared configuration loader and URL/path security helpers."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

from common.exceptions import ConfigurationError

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Load environment variables from .env if present in project root.
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class SharedConfig:
    """Shared application settings loaded from environment variables."""

    log_level: str
    log_file: Path
    connect_timeout: float
    read_timeout: float


def _parse_positive_float(raw_value: str, setting_name: str) -> float:
    """Parse a positive float setting or raise ConfigurationError."""
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ConfigurationError(f"{setting_name} must be a valid number, got {raw_value!r}.") from exc
    if not math.isfinite(value) or value <= 0:
        raise ConfigurationError(f"{setting_name} must be a finite number greater than zero, got {value}.")
    return value


def resolve_project_path(raw_path: str | Path) -> Path:
    """Resolve a relative path against PROJECT_ROOT, or return an absolute path as-is."""
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def validate_trusted_url(
    url: str,
    allowed_hosts: tuple[str, ...],
    allow_local_http: bool = False,
) -> str:
    """Validate that a URL uses an allowed scheme and belongs to a trusted host.

    Args:
        url: The candidate URL string.
        allowed_hosts: Tuple of permitted hostnames (lowercase).
        allow_local_http: Whether plain HTTP is allowed for localhost/127.0.0.1.

    Returns:
        The validated URL string stripped of surrounding whitespace.

    Raises:
        ConfigurationError: If the URL is malformed, uses an unsafe scheme,
            contains embedded credentials, or targets an untrusted host.
    """
    cleaned = url.strip()
    if not cleaned:
        raise ConfigurationError("API URL must not be empty.")

    parsed = urlparse(cleaned)
    if not parsed.scheme or not parsed.netloc or not parsed.hostname:
        raise ConfigurationError(f"Malformed API URL: {cleaned!r}")

    if parsed.username or parsed.password:
        raise ConfigurationError("API URL must not contain embedded credentials.")

    hostname = parsed.hostname.lower()
    normalized_allowed = tuple(h.lower() for h in allowed_hosts)
    if hostname not in normalized_allowed:
        raise ConfigurationError(
            f"Untrusted API host {hostname!r}. Allowed hosts: {', '.join(normalized_allowed)}."
        )

    scheme = parsed.scheme.lower()
    is_local = hostname in ("localhost", "127.0.0.1")
    if scheme == "https":
        return cleaned
    if scheme == "http" and allow_local_http and is_local:
        return cleaned

    raise ConfigurationError(f"Unsupported or insecure URL scheme {scheme!r} for host {hostname!r}.")


def get_shared_config() -> SharedConfig:
    """Build and return the validated SharedConfig instance."""
    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
    if log_level not in valid_levels:
        raise ConfigurationError(f"Invalid LOG_LEVEL {log_level!r}. Expected one of {sorted(valid_levels)}.")

    log_file = resolve_project_path(os.getenv("LOG_FILE", "logs/app.log"))
    connect_timeout = _parse_positive_float(os.getenv("HTTP_CONNECT_TIMEOUT", "5"), "HTTP_CONNECT_TIMEOUT")
    read_timeout = _parse_positive_float(os.getenv("HTTP_READ_TIMEOUT", "10"), "HTTP_READ_TIMEOUT")

    return SharedConfig(
        log_level=log_level,
        log_file=log_file,
        connect_timeout=connect_timeout,
        read_timeout=read_timeout,
    )
