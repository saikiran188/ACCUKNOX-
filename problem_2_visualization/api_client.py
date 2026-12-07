"""API client and JSON loader for Problem 2 (student test scores)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests

from common.config import validate_trusted_url
from common.exceptions import APIClientError, APIResponseError, FileImportError
from common.logger import sanitize_url_for_log, setup_logger

logger = setup_logger(__name__)

DEFAULT_ALLOWED_STUDENT_HOSTS: tuple[str, ...] = (
    "localhost",
    "127.0.0.1",
    "raw.githubusercontent.com",
    "gist.githubusercontent.com",
    "jsonplaceholder.typicode.com",
)


def extract_student_records(payload: Any) -> list[dict[str, Any]]:
    """Validate and extract the list of student score dicts from a JSON payload."""
    if isinstance(payload, list):
        raw_records = payload
    elif isinstance(payload, dict):
        raw_records = None
        for key in ("students", "records", "data"):
            if key in payload:
                raw_records = payload[key]
                break
        if raw_records is None:
            raise APIResponseError(
                "JSON object must contain a 'students', 'records', or 'data' list."
            )
    else:
        raise APIResponseError("Student scores payload must be a JSON array or object.")

    if not isinstance(raw_records, list):
        raise APIResponseError("Student records container must be a JSON list.")

    records: list[dict[str, Any]] = []
    for index, item in enumerate(raw_records):
        if not isinstance(item, dict):
            logger.warning("Skipping non-object student entry at index %d.", index)
            continue
        records.append(item)
    return records


def fetch_student_scores_from_api(
    api_url: str,
    connect_timeout: float = 5.0,
    read_timeout: float = 10.0,
    allowed_hosts: tuple[str, ...] = DEFAULT_ALLOWED_STUDENT_HOSTS,
) -> list[dict[str, Any]]:
    """Fetch student test scores from a configured trusted HTTP/HTTPS endpoint."""
    validated_url = validate_trusted_url(
        api_url,
        allowed_hosts=allowed_hosts,
        allow_local_http=True,
    )
    logger.info("Fetching student scores from API: %s", sanitize_url_for_log(validated_url))

    try:
        response = requests.get(
            validated_url,
            timeout=(connect_timeout, read_timeout),
            allow_redirects=False,
            headers={"Accept": "application/json", "User-Agent": "AccuKnox-Assignment/1.0"},
        )
        response.raise_for_status()
    except requests.Timeout as exc:
        logger.error("Student scores API request timed out: %s", exc)
        raise APIClientError(f"Student scores API request timed out: {exc}") from exc
    except requests.RequestException as exc:
        logger.error("Student scores API request failed: %s", exc)
        raise APIClientError(f"Student scores API request failed: {exc}") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        logger.error("Student scores API returned invalid JSON: %s", exc)
        raise APIResponseError("Student scores API returned invalid JSON.") from exc

    records = extract_student_records(payload)
    logger.info("Fetched %d raw student records from API.", len(records))
    return records


def load_student_scores_from_file(file_path: Path) -> list[dict[str, Any]]:
    """Load student test scores from a local JSON fixture file."""
    if not file_path.exists():
        raise FileImportError(f"Student scores JSON file not found: {file_path}")

    logger.info("Loading student scores from local JSON fixture: %s", file_path)
    try:
        raw_text = file_path.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except OSError as exc:
        raise FileImportError(f"Unable to read student scores file {file_path}: {exc}") from exc
    except ValueError as exc:
        raise APIResponseError(f"Invalid JSON in student scores file {file_path}: {exc}") from exc

    records = extract_student_records(payload)
    logger.info("Loaded %d raw student records from %s.", len(records), file_path)
    return records
