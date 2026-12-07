"""Open Library API client and CLI entry point for Problem 1."""

from __future__ import annotations

import argparse
import sys
from typing import Any

import requests

from common.exceptions import APIClientError, APIResponseError, AssignmentError
from common.logger import sanitize_url_for_log, setup_logger
from problem_1_api_sqlite.config import BooksConfig, get_books_config
from problem_1_api_sqlite.database import BookRecord, BooksDatabase, StoredBook

logger = setup_logger(__name__)


def _extract_author(doc: dict[str, Any]) -> str:
    """Extract a clean author string from an Open Library document."""
    raw_authors = doc.get("author_name")
    if isinstance(raw_authors, list):
        cleaned = [str(name).strip() for name in raw_authors if isinstance(name, str) and name.strip()]
        if cleaned:
            return ", ".join(cleaned[:3])
    elif isinstance(raw_authors, str) and raw_authors.strip():
        return raw_authors.strip()
    return "Unknown Author"


def _extract_publication_year(doc: dict[str, Any]) -> int | None:
    """Extract a valid publication year without inventing missing values."""
    raw_year = doc.get("first_publish_year")
    if raw_year is None or isinstance(raw_year, bool):
        return None
    if isinstance(raw_year, float) and not raw_year.is_integer():
        return None
    try:
        year = int(raw_year)
    except (TypeError, ValueError):
        return None
    if 1000 <= year <= 2100:
        return year
    return None


def parse_open_library_payload(payload: Any) -> list[BookRecord]:
    """Validate and normalize Open Library search JSON into BookRecord objects."""
    if not isinstance(payload, dict):
        raise APIResponseError("Open Library API response must be a JSON object.")

    docs = payload.get("docs")
    if docs is None:
        raise APIResponseError("Open Library API response is missing the 'docs' field.")
    if not isinstance(docs, list):
        raise APIResponseError("Open Library API 'docs' field must be a list.")

    records: list[BookRecord] = []
    for index, item in enumerate(docs):
        if not isinstance(item, dict):
            logger.warning("Skipping non-object book entry at index %d.", index)
            continue

        raw_title = item.get("title")
        if not isinstance(raw_title, str) or not raw_title.strip():
            logger.warning("Skipping book entry at index %d due to missing title.", index)
            continue

        title = raw_title.strip()
        author = _extract_author(item)
        publication_year = _extract_publication_year(item)
        records.append(BookRecord(title=title, author=author, publication_year=publication_year))

    return records


def fetch_books_from_api(config: BooksConfig) -> list[BookRecord]:
    """Fetch book records from the Open Library Search API."""
    endpoint = f"{config.base_url}/search.json"
    params = {
        "q": config.search_query,
        "limit": config.limit,
        "fields": "title,author_name,first_publish_year",
    }
    timeout = (config.connect_timeout, config.read_timeout)
    logger.info("Requesting Open Library API: %s (query=%r, limit=%d)", sanitize_url_for_log(endpoint), config.search_query, config.limit)

    try:
        response = requests.get(
            endpoint,
            params=params,
            timeout=timeout,
            allow_redirects=False,
            headers={"Accept": "application/json", "User-Agent": "AccuKnox-Assignment/1.0"},
        )
        response.raise_for_status()
    except requests.Timeout as exc:
        logger.error("Open Library API request timed out: %s", exc)
        raise APIClientError(f"Open Library API request timed out: {exc}") from exc
    except requests.RequestException as exc:
        logger.error("Open Library API request failed: %s", exc)
        raise APIClientError(f"Open Library API request failed: {exc}") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        logger.error("Failed to decode JSON from Open Library API: %s", exc)
        raise APIResponseError("Open Library API returned invalid JSON.") from exc

    records = parse_open_library_payload(payload)
    logger.info("Parsed %d book records from Open Library API.", len(records))
    return records


def format_books_table(books: list[StoredBook]) -> str:
    """Format stored book records into a readable ASCII table."""
    if not books:
        return "No book records found in the database."

    headers = ("ID", "Title", "Author", "Year", "Created At")
    rows = [
        (
            str(b.id),
            (b.title[:42] + "...") if len(b.title) > 45 else b.title,
            (b.author[:27] + "...") if len(b.author) > 30 else b.author,
            str(b.publication_year) if b.publication_year is not None else "N/A",
            b.created_at,
        )
        for b in books
    ]

    widths = [
        max(len(headers[col]), *(len(row[col]) for row in rows))
        for col in range(len(headers))
    ]
    separator = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header_line = "| " + " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers))) + " |"
    data_lines = [
        "| " + " | ".join(row[i].ljust(widths[i]) for i in range(len(headers))) + " |"
        for row in rows
    ]
    return "\n".join([separator, header_line, separator, *data_lines, separator])


def run_pipeline(config: BooksConfig) -> int:
    """Execute the Problem 1 pipeline end-to-end and print a structured summary."""
    logger.info("Starting Problem 1: API Data Retrieval and SQLite Storage")
    fetched_books = fetch_books_from_api(config)

    db = BooksDatabase(config.db_path)
    db.initialize_schema()
    insert_summary = db.insert_books(fetched_books)
    stored_books = db.fetch_all_books()

    print("\n" + "=" * 72)
    print("PROBLEM 1: OPEN LIBRARY API -> SQLITE SUMMARY")
    print("=" * 72)
    print(f"Search Query         : {config.search_query}")
    print(f"Database Path        : {config.db_path}")
    print(f"API Records Fetched  : {len(fetched_books)}")
    print(f"New Records Inserted : {insert_summary.inserted_count}")
    print(f"Duplicates Skipped   : {insert_summary.duplicate_count}")
    print(f"Total Stored Records : {len(stored_books)}")
    print("-" * 72)
    print(format_books_table(stored_books))
    print("=" * 72 + "\n")
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch books from Open Library API and store in SQLite.")
    parser.add_argument("--query", type=str, default=None, help="Book search query.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of books to fetch (1-100).")
    parser.add_argument("--db-path", type=str, default=None, help="Path to SQLite database file.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Problem 1."""
    args = _build_arg_parser().parse_args(argv)
    try:
        config = get_books_config(query=args.query, limit=args.limit, db_path=args.db_path)
        return run_pipeline(config)
    except AssignmentError as exc:
        logger.error("Problem 1 failed: %s", exc)
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.critical("Unexpected error in Problem 1: %s", exc, exc_info=True)
        print(f"[CRITICAL] Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
