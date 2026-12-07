"""Unit tests for Problem 3: CSV user import and SQLite persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from common.exceptions import FileImportError
from problem_3_csv_database.csv_import import import_users_from_csv


def test_valid_csv_import(tmp_path: Path) -> None:
    csv_file = tmp_path / "users.csv"
    csv_file.write_text(
        "name,email\nRahul,rahul@example.com\nPriya,priya@example.com\nArjun,arjun@example.com\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "users.db"
    rejected_file = tmp_path / "rejected.csv"

    summary, stored = import_users_from_csv(csv_file, db_file, rejected_file)

    assert summary.total_rows == 3
    assert summary.inserted_rows == 3
    assert summary.duplicate_rows == 0
    assert summary.invalid_rows == 0
    assert summary.failed_rows == 0
    assert summary.rejected_csv_path is None
    assert len(stored) == 3
    assert [u.email for u in stored] == [
        "rahul@example.com",
        "priya@example.com",
        "arjun@example.com",
    ]


def test_invalid_email_and_missing_name_preserve_valid_rows(tmp_path: Path) -> None:
    csv_file = tmp_path / "users.csv"
    csv_file.write_text(
        "name,email\n"
        "Rahul,rahul@example.com\n"
        "Bad Email,not-an-email\n"
        ",missingname@example.com\n"
        "Priya,PRIYA@EXAMPLE.COM\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "users.db"
    rejected_file = tmp_path / "rejected.csv"

    summary, stored = import_users_from_csv(csv_file, db_file, rejected_file)

    assert summary.total_rows == 4
    assert summary.inserted_rows == 2
    assert summary.invalid_rows == 2
    assert summary.duplicate_rows == 0
    assert summary.rejected_csv_path == rejected_file
    assert rejected_file.exists()
    assert len(stored) == 2
    assert stored[1].email == "priya@example.com"


def test_duplicate_email_in_batch_and_across_runs(tmp_path: Path) -> None:
    csv_file = tmp_path / "users.csv"
    csv_file.write_text(
        "name,email\n"
        "Rahul,rahul@example.com\n"
        "Rahul Again,RAHUL@example.com\n",
        encoding="utf-8",
    )
    db_file = tmp_path / "users.db"
    rejected_file = tmp_path / "rejected.csv"

    first_summary, first_stored = import_users_from_csv(csv_file, db_file, rejected_file)
    assert first_summary.inserted_rows == 1
    assert first_summary.duplicate_rows == 1
    assert len(first_stored) == 1

    # Re-running the same CSV against the existing DB should treat the row as duplicate.
    second_summary, second_stored = import_users_from_csv(csv_file, db_file, rejected_file)
    assert second_summary.inserted_rows == 0
    assert second_summary.duplicate_rows == 2
    assert len(second_stored) == 1


def test_missing_csv_file_raises_error(tmp_path: Path) -> None:
    with pytest.raises(FileImportError, match="does not exist"):
        import_users_from_csv(tmp_path / "nonexistent.csv", tmp_path / "users.db")


def test_missing_required_columns_raises_error(tmp_path: Path) -> None:
    csv_file = tmp_path / "bad_header.csv"
    csv_file.write_text("full_name,contact\nRahul,rahul@example.com\n", encoding="utf-8")

    with pytest.raises(FileImportError, match="missing required columns"):
        import_users_from_csv(csv_file, tmp_path / "users.db")


def test_empty_csv_file_raises_error(tmp_path: Path) -> None:
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("", encoding="utf-8")

    with pytest.raises(FileImportError, match="empty"):
        import_users_from_csv(csv_file, tmp_path / "users.db")


def test_rejected_csv_sanitizes_formula_injection(tmp_path: Path) -> None:
    csv_file = tmp_path / "formula.csv"
    csv_file.write_text("name,email\n=CMD|calc,bad-email\n", encoding="utf-8")
    rejected_file = tmp_path / "rejected.csv"

    summary, _ = import_users_from_csv(csv_file, tmp_path / "users.db", rejected_file)

    assert summary.invalid_rows == 1
    content = rejected_file.read_text(encoding="utf-8")
    assert "'=CMD|calc" in content
