"""SQLite database operations for Problem 1 (books storage and retrieval)."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Sequence

from common.exceptions import DatabaseError
from common.logger import setup_logger

logger = setup_logger(__name__)

CREATE_BOOKS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    publication_year INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_BOOKS_UNIQUE_INDEX_SQL = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_books_unique_identity
ON books (LOWER(TRIM(title)), LOWER(TRIM(author)), COALESCE(publication_year, -1));
"""

INSERT_BOOK_SQL = """
INSERT OR IGNORE INTO books (title, author, publication_year)
VALUES (?, ?, ?);
"""

SELECT_ALL_BOOKS_SQL = """
SELECT id, title, author, publication_year, created_at
FROM books
ORDER BY id ASC;
"""


@dataclass(frozen=True)
class BookRecord:
    """Normalized book record ready for database persistence."""

    title: str
    author: str
    publication_year: int | None


@dataclass(frozen=True)
class StoredBook:
    """Book record retrieved from SQLite."""

    id: int
    title: str
    author: str
    publication_year: int | None
    created_at: str


@dataclass(frozen=True)
class InsertSummary:
    """Summary of a batch book insertion."""

    inserted_count: int
    duplicate_count: int


class BooksDatabase:
    """Encapsulates SQLite persistence for book records."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured SQLite connection with transaction and FK enforcement."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as exc:
            logger.error("Failed to connect to SQLite database at %s: %s", self.db_path, exc)
            raise DatabaseError(f"Cannot connect to books database: {exc}") from exc

        try:
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            logger.error("SQLite transaction rolled back for %s: %s", self.db_path, exc)
            raise DatabaseError(f"Books database transaction failed: {exc}") from exc
        finally:
            conn.close()

    def initialize_schema(self) -> None:
        """Create the books table and unique index if they do not already exist."""
        with self._connection() as conn:
            conn.execute(CREATE_BOOKS_TABLE_SQL)
            conn.execute(CREATE_BOOKS_UNIQUE_INDEX_SQL)
        logger.info("Initialized books schema in %s", self.db_path)

    def insert_books(self, books: Sequence[BookRecord]) -> InsertSummary:
        """Insert normalized book records using parameterized SQL, skipping duplicates."""
        if not books:
            return InsertSummary(inserted_count=0, duplicate_count=0)

        inserted = 0
        duplicates = 0
        with self._connection() as conn:
            cursor = conn.cursor()
            for book in books:
                cursor.execute(
                    INSERT_BOOK_SQL,
                    (book.title, book.author, book.publication_year),
                )
                if cursor.rowcount == 1:
                    inserted += 1
                else:
                    duplicates += 1

        logger.info(
            "Books insert complete: inserted=%d, duplicates_skipped=%d",
            inserted,
            duplicates,
        )
        return InsertSummary(inserted_count=inserted, duplicate_count=duplicates)

    def fetch_all_books(self) -> list[StoredBook]:
        """Retrieve all stored books ordered by primary key."""
        with self._connection() as conn:
            rows = conn.execute(SELECT_ALL_BOOKS_SQL).fetchall()

        books = [
            StoredBook(
                id=int(row["id"]),
                title=str(row["title"]),
                author=str(row["author"]),
                publication_year=int(row["publication_year"]) if row["publication_year"] is not None else None,
                created_at=str(row["created_at"]),
            )
            for row in rows
        ]
        logger.info("Retrieved %d book records from %s", len(books), self.db_path)
        return books
