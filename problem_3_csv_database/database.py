"""SQLite database operations for Problem 3 (users table)."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from common.exceptions import DatabaseError
from common.logger import setup_logger
from problem_3_csv_database.validators import ValidatedUser

logger = setup_logger(__name__)

CREATE_USERS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

INSERT_USER_SQL = """
INSERT INTO users (name, email)
VALUES (?, ?);
"""

SELECT_ALL_USERS_SQL = """
SELECT id, name, email, created_at
FROM users
ORDER BY id ASC;
"""


@dataclass(frozen=True)
class StoredUser:
    """User record retrieved from SQLite."""

    id: int
    name: str
    email: str
    created_at: str


class UsersDatabase:
    """Encapsulates SQLite persistence for imported user records."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection with foreign keys enabled and transaction safety."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
        except sqlite3.Error as exc:
            logger.error("Failed to connect to users database at %s: %s", self.db_path, exc)
            raise DatabaseError(f"Cannot connect to users database: {exc}") from exc

        try:
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            logger.error("Users database transaction rolled back: %s", exc)
            raise DatabaseError(f"Users database transaction failed: {exc}") from exc
        finally:
            conn.close()

    def initialize_schema(self) -> None:
        """Create the users table if it does not already exist."""
        with self._connection() as conn:
            conn.execute(CREATE_USERS_TABLE_SQL)
        logger.info("Initialized users schema in %s", self.db_path)

    def insert_user(self, user: ValidatedUser) -> str:
        """Insert a single validated user inside a transaction.

        Returns:
            ``"inserted"`` if the row was inserted, or ``"duplicate"`` if the email
            already exists in the ``users`` table.
        """
        with self._connection() as conn:
            try:
                conn.execute(INSERT_USER_SQL, (user.name, user.email))
                return "inserted"
            except sqlite3.IntegrityError as exc:
                if "unique" in str(exc).lower():
                    return "duplicate"
                raise

    def fetch_all_users(self) -> list[StoredUser]:
        """Retrieve all users stored in SQLite ordered by ID."""
        with self._connection() as conn:
            rows = conn.execute(SELECT_ALL_USERS_SQL).fetchall()

        users = [
            StoredUser(
                id=int(row["id"]),
                name=str(row["name"]),
                email=str(row["email"]),
                created_at=str(row["created_at"]),
            )
            for row in rows
        ]
        logger.info("Retrieved %d user records from %s", len(users), self.db_path)
        return users
