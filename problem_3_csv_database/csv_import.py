"""CSV user import pipeline and CLI entry point for Problem 3."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from common.config import resolve_project_path
from common.exceptions import AssignmentError, DatabaseError, FileImportError, ValidationError
from common.logger import setup_logger
from problem_3_csv_database.database import StoredUser, UsersDatabase
from problem_3_csv_database.validators import validate_user_row

logger = setup_logger(__name__)

REQUIRED_COLUMNS: tuple[str, ...] = ("name", "email")


@dataclass(frozen=True)
class RejectedRow:
    """Represents a CSV row that was not inserted, along with its reason."""

    row_number: int
    name: str
    email: str
    status: str
    reason: str


@dataclass(frozen=True)
class ImportSummary:
    """Aggregated counters for a CSV import run."""

    total_rows: int
    inserted_rows: int
    duplicate_rows: int
    invalid_rows: int
    failed_rows: int
    rejected_csv_path: Path | None


def _sanitize_csv_cell(value: str) -> str:
    """Neutralize leading spreadsheet formula characters to prevent CSV formula injection."""
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _write_rejected_rows(rejected: list[RejectedRow], output_path: Path) -> Path:
    """Persist rejected rows and their reasons to a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["row_number", "name", "email", "status", "reason"])
        for item in rejected:
            writer.writerow(
                [
                    item.row_number,
                    _sanitize_csv_cell(item.name),
                    _sanitize_csv_cell(item.email),
                    item.status,
                    _sanitize_csv_cell(item.reason),
                ]
            )
    logger.info("Wrote %d rejected rows to %s", len(rejected), output_path)
    return output_path


def import_users_from_csv(
    csv_path: Path,
    db_path: Path,
    rejected_csv_path: Path | None = None,
) -> tuple[ImportSummary, list[StoredUser]]:
    """Read, validate, and import users from CSV into SQLite."""
    if not csv_path.exists() or not csv_path.is_file():
        raise FileImportError(f"CSV input file does not exist: {csv_path}")

    db = UsersDatabase(db_path)
    db.initialize_schema()

    total_rows = 0
    inserted_rows = 0
    duplicate_rows = 0
    invalid_rows = 0
    failed_rows = 0
    rejected: list[RejectedRow] = []
    seen_emails_in_batch: set[str] = set()

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise FileImportError(f"CSV file is empty or missing header row: {csv_path}")

            normalized_headers = {col.strip().lower() for col in reader.fieldnames if col}
            missing_cols = [col for col in REQUIRED_COLUMNS if col not in normalized_headers]
            if missing_cols:
                raise FileImportError(
                    f"CSV file is missing required columns {missing_cols}. Found: {reader.fieldnames}"
                )

            # Map normalized header names back to exact CSV header keys.
            header_map = {col.strip().lower(): col for col in reader.fieldnames if col}
            name_key = header_map["name"]
            email_key = header_map["email"]

            for row_num, raw_row in enumerate(reader, start=2):
                total_rows += 1
                raw_name = raw_row.get(name_key, "")
                raw_email = raw_row.get(email_key, "")

                try:
                    user = validate_user_row(raw_name, raw_email)
                except ValidationError as exc:
                    invalid_rows += 1
                    logger.warning("CSV row %d failed validation: %s", row_num, exc)
                    rejected.append(
                        RejectedRow(
                            row_number=row_num,
                            name=(raw_name or "").strip(),
                            email=(raw_email or "").strip(),
                            status="INVALID",
                            reason=str(exc),
                        )
                    )
                    continue

                if user.email in seen_emails_in_batch:
                    duplicate_rows += 1
                    reason = f"Duplicate email within CSV batch: {user.email}"
                    logger.warning("CSV row %d skipped: %s", row_num, reason)
                    rejected.append(
                        RejectedRow(
                            row_number=row_num,
                            name=user.name,
                            email=user.email,
                            status="DUPLICATE",
                            reason=reason,
                        )
                    )
                    continue

                try:
                    outcome = db.insert_user(user)
                except DatabaseError as exc:
                    failed_rows += 1
                    logger.error("CSV row %d failed during DB insert: %s", row_num, exc)
                    rejected.append(
                        RejectedRow(
                            row_number=row_num,
                            name=user.name,
                            email=user.email,
                            status="FAILED",
                            reason=str(exc),
                        )
                    )
                    continue

                if outcome == "inserted":
                    inserted_rows += 1
                    seen_emails_in_batch.add(user.email)
                else:
                    duplicate_rows += 1
                    reason = f"Duplicate email already exists in database: {user.email}"
                    logger.warning("CSV row %d skipped: %s", row_num, reason)
                    rejected.append(
                        RejectedRow(
                            row_number=row_num,
                            name=user.name,
                            email=user.email,
                            status="DUPLICATE",
                            reason=reason,
                        )
                    )
    except OSError as exc:
        raise FileImportError(f"Failed to read CSV file {csv_path}: {exc}") from exc

    written_rejected_path: Path | None = None
    if rejected and rejected_csv_path is not None:
        written_rejected_path = _write_rejected_rows(rejected, rejected_csv_path)
    elif rejected_csv_path is not None and rejected_csv_path.exists():
        rejected_csv_path.unlink()

    stored_users = db.fetch_all_users()
    summary = ImportSummary(
        total_rows=total_rows,
        inserted_rows=inserted_rows,
        duplicate_rows=duplicate_rows,
        invalid_rows=invalid_rows,
        failed_rows=failed_rows,
        rejected_csv_path=written_rejected_path,
    )
    logger.info(
        "CSV import summary: total=%d, inserted=%d, duplicates=%d, invalid=%d, failed=%d",
        summary.total_rows,
        summary.inserted_rows,
        summary.duplicate_rows,
        summary.invalid_rows,
        summary.failed_rows,
    )
    return summary, stored_users


def format_users_table(users: list[StoredUser]) -> str:
    """Format stored user records as an ASCII table."""
    if not users:
        return "No user records found in the database."

    headers = ("ID", "Name", "Email", "Created At")
    rows = [(str(u.id), u.name, u.email, u.created_at) for u in users]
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


def run_pipeline(
    csv_path: Path | None = None,
    db_path: Path | None = None,
    rejected_path: Path | None = None,
) -> int:
    """Execute Problem 3 end-to-end and print summary and stored users."""
    logger.info("Starting Problem 3: CSV Data Import to SQLite")
    resolved_csv = csv_path or resolve_project_path(os.getenv("USERS_CSV_PATH", "data/users.csv"))
    resolved_db = db_path or resolve_project_path(os.getenv("USERS_DB_PATH", "database/users.db"))
    resolved_rejected = rejected_path or resolve_project_path(
        os.getenv("REJECTED_CSV_PATH", "data/rejected_rows.csv")
    )

    summary, stored_users = import_users_from_csv(
        csv_path=resolved_csv,
        db_path=resolved_db,
        rejected_csv_path=resolved_rejected,
    )

    print("\n" + "=" * 72)
    print("PROBLEM 3: CSV IMPORT -> SQLITE SUMMARY")
    print("=" * 72)
    print(f"CSV Input File       : {resolved_csv}")
    print(f"Database Path        : {resolved_db}")
    print(f"Total CSV Rows       : {summary.total_rows}")
    print(f"Inserted Rows        : {summary.inserted_rows}")
    print(f"Duplicate Rows       : {summary.duplicate_rows}")
    print(f"Invalid Rows         : {summary.invalid_rows}")
    print(f"Failed Rows          : {summary.failed_rows}")
    if summary.rejected_csv_path:
        print(f"Rejected Rows Report : {summary.rejected_csv_path}")
    print("-" * 72)
    print(format_users_table(stored_users))
    print("=" * 72 + "\n")
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate and import users from CSV into SQLite.")
    parser.add_argument("--csv-path", type=str, default=None, help="Path to input CSV file.")
    parser.add_argument("--db-path", type=str, default=None, help="Path to SQLite database file.")
    parser.add_argument("--rejected-path", type=str, default=None, help="Path to rejected rows CSV report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for Problem 3."""
    args = _build_arg_parser().parse_args(argv)
    try:
        csv_p = resolve_project_path(args.csv_path) if args.csv_path else None
        db_p = resolve_project_path(args.db_path) if args.db_path else None
        rej_p = resolve_project_path(args.rejected_path) if args.rejected_path else None
        return run_pipeline(csv_path=csv_p, db_path=db_p, rejected_path=rej_p)
    except AssignmentError as exc:
        logger.error("Problem 3 failed: %s", exc)
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.critical("Unexpected error in Problem 3: %s", exc, exc_info=True)
        print(f"[CRITICAL] Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
