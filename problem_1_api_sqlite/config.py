"""Configuration for Problem 1: Open Library API and SQLite book storage."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from common.config import get_shared_config, resolve_project_path, validate_trusted_url
from common.exceptions import ConfigurationError

ALLOWED_OPEN_LIBRARY_HOSTS: tuple[str, ...] = ("openlibrary.org", "www.openlibrary.org")


@dataclass(frozen=True)
class BooksConfig:
    """Configuration settings for fetching and storing books."""

    base_url: str
    search_query: str
    limit: int
    db_path: Path
    connect_timeout: float
    read_timeout: float


def get_books_config(
    query: str | None = None,
    limit: int | None = None,
    db_path: str | Path | None = None,
) -> BooksConfig:
    """Load and validate configuration for Problem 1."""
    shared = get_shared_config()

    raw_base_url = os.getenv("OPEN_LIBRARY_BASE_URL", "https://openlibrary.org")
    base_url = validate_trusted_url(raw_base_url, ALLOWED_OPEN_LIBRARY_HOSTS).rstrip("/")

    resolved_query = (query if query is not None else os.getenv("OPEN_LIBRARY_SEARCH_QUERY", "python programming")).strip()
    if not resolved_query:
        raise ConfigurationError("Search query for Open Library API must not be empty.")

    if limit is not None:
        resolved_limit = limit
    else:
        raw_limit = os.getenv("BOOKS_API_LIMIT", "10")
        try:
            resolved_limit = int(raw_limit)
        except ValueError as exc:
            raise ConfigurationError(f"BOOKS_API_LIMIT must be an integer, got {raw_limit!r}.") from exc

    if resolved_limit < 1 or resolved_limit > 100:
        raise ConfigurationError(f"BOOKS_API_LIMIT must be between 1 and 100, got {resolved_limit}.")

    raw_db_path = db_path if db_path is not None else os.getenv("BOOKS_DB_PATH", "database/books.db")
    resolved_db_path = resolve_project_path(raw_db_path)

    return BooksConfig(
        base_url=base_url,
        search_query=resolved_query,
        limit=resolved_limit,
        db_path=resolved_db_path,
        connect_timeout=shared.connect_timeout,
        read_timeout=shared.read_timeout,
    )
