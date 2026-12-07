"""Unit tests for Problem 1: Open Library API client and SQLite book storage."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import requests

from common.exceptions import APIClientError, APIResponseError, ConfigurationError
from problem_1_api_sqlite.books_api import fetch_books_from_api, parse_open_library_payload
from problem_1_api_sqlite.config import BooksConfig, get_books_config
from problem_1_api_sqlite.database import BookRecord, BooksDatabase


def _make_config(db_path: Path) -> BooksConfig:
    return BooksConfig(
        base_url="https://openlibrary.org",
        search_query="python",
        limit=5,
        db_path=db_path,
        connect_timeout=2.0,
        read_timeout=5.0,
    )


def test_successful_book_insertion_and_retrieval(tmp_path: Path) -> None:
    db = BooksDatabase(tmp_path / "books.db")
    db.initialize_schema()

    records = [
        BookRecord(title="Fluent Python", author="Luciano Ramalho", publication_year=2015),
        BookRecord(title="Python Crash Course", author="Eric Matthes", publication_year=2019),
    ]
    summary = db.insert_books(records)
    stored = db.fetch_all_books()

    assert summary.inserted_count == 2
    assert summary.duplicate_count == 0
    assert len(stored) == 2
    assert stored[0].title == "Fluent Python"
    assert stored[0].author == "Luciano Ramalho"
    assert stored[0].publication_year == 2015
    assert stored[1].title == "Python Crash Course"


def test_duplicate_book_handling_including_null_year(tmp_path: Path) -> None:
    db = BooksDatabase(tmp_path / "books.db")
    db.initialize_schema()

    first_batch = [
        BookRecord(title="Clean Code", author="Robert C. Martin", publication_year=2008),
        BookRecord(title="Mystery Book", author="Unknown Author", publication_year=None),
    ]
    second_batch = [
        BookRecord(title=" clean code ", author="robert c. martin", publication_year=2008),
        BookRecord(title="Mystery Book", author="Unknown Author", publication_year=None),
        BookRecord(title="Effective Python", author="Brett Slatkin", publication_year=2015),
    ]

    first_summary = db.insert_books(first_batch)
    second_summary = db.insert_books(second_batch)
    stored = db.fetch_all_books()

    assert first_summary.inserted_count == 2
    assert first_summary.duplicate_count == 0
    assert second_summary.inserted_count == 1
    assert second_summary.duplicate_count == 2
    assert len(stored) == 3


def test_parse_payload_handles_missing_attributes() -> None:
    payload = {
        "docs": [
            {"title": "Book Without Year", "author_name": ["Ada Lovelace"]},
            {"title": "Book Without Author", "first_publish_year": 1999},
            {"title": "Invalid Year Book", "author_name": "Single Author", "first_publish_year": "unknown"},
            {"author_name": ["No Title Author"]},
        ]
    }

    records = parse_open_library_payload(payload)

    assert len(records) == 3
    assert records[0] == BookRecord(title="Book Without Year", author="Ada Lovelace", publication_year=None)
    assert records[1] == BookRecord(title="Book Without Author", author="Unknown Author", publication_year=1999)
    assert records[2] == BookRecord(title="Invalid Year Book", author="Single Author", publication_year=None)


def test_empty_api_response(tmp_path: Path) -> None:
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {"docs": []}

    with patch("problem_1_api_sqlite.books_api.requests.get", return_value=mock_response):
        records = fetch_books_from_api(_make_config(tmp_path / "books.db"))

    assert records == []


def test_api_failure_raises_api_client_error(tmp_path: Path) -> None:
    with patch(
        "problem_1_api_sqlite.books_api.requests.get",
        side_effect=requests.Timeout("Connection timed out"),
    ):
        with pytest.raises(APIClientError, match="timed out"):
            fetch_books_from_api(_make_config(tmp_path / "books.db"))


def test_invalid_json_raises_api_response_error(tmp_path: Path) -> None:
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.side_effect = ValueError("No JSON")

    with patch("problem_1_api_sqlite.books_api.requests.get", return_value=mock_response):
        with pytest.raises(APIResponseError, match="invalid JSON"):
            fetch_books_from_api(_make_config(tmp_path / "books.db"))


def test_untrusted_open_library_url_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPEN_LIBRARY_BASE_URL", "https://evil.example.com")
    with pytest.raises(ConfigurationError, match="Untrusted API host"):
        get_books_config()
