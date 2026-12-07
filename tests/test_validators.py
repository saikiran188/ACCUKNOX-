"""Unit tests for Problem 3 validators and shared URL security checks."""

from __future__ import annotations

import pytest

from common.config import validate_trusted_url
from common.exceptions import ConfigurationError, ValidationError
from problem_3_csv_database.validators import (
    normalize_whitespace,
    validate_email,
    validate_name,
    validate_user_row,
)


def test_normalize_whitespace() -> None:
    assert normalize_whitespace("  Rahul   Sharma  ") == "Rahul Sharma"
    assert normalize_whitespace(None) == ""


def test_validate_name_accepts_valid_names() -> None:
    assert validate_name("  Priya   Nair ") == "Priya Nair"
    assert validate_name("O'Connor-Smith Jr.") == "O'Connor-Smith Jr."


@pytest.mark.parametrize("bad_name", ["", "   ", "A", "12345", "Rahul<script>", None])
def test_validate_name_rejects_invalid_names(bad_name: str | None) -> None:
    with pytest.raises(ValidationError):
        validate_name(bad_name)


def test_validate_email_normalizes_case_and_whitespace() -> None:
    assert validate_email("  Rahul.Sharma@Example.COM ") == "rahul.sharma@example.com"


@pytest.mark.parametrize(
    "bad_email",
    [
        "",
        "   ",
        "plainaddress",
        "user@",
        "@domain.com",
        "user..name@example.com",
        "user@domain",
        "user@-example.com",
        "user@.example.com",
    ],
)
def test_validate_email_rejects_invalid_emails(bad_email: str) -> None:
    with pytest.raises(ValidationError):
        validate_email(bad_email)


def test_validate_user_row_collects_errors() -> None:
    with pytest.raises(ValidationError) as exc_info:
        validate_user_row("", "invalid")
    assert "Name is required" in str(exc_info.value)
    assert "Invalid email format" in str(exc_info.value)


def test_validate_trusted_url_security_checks() -> None:
    assert validate_trusted_url("https://openlibrary.org/search.json", ("openlibrary.org",)) == (
        "https://openlibrary.org/search.json"
    )
    assert (
        validate_trusted_url("http://localhost:8000/scores", ("localhost",), allow_local_http=True)
        == "http://localhost:8000/scores"
    )

    with pytest.raises(ConfigurationError, match="embedded credentials"):
        validate_trusted_url("https://user:pass@openlibrary.org/search.json", ("openlibrary.org",))

    with pytest.raises(ConfigurationError, match="Unsupported or insecure URL scheme"):
        validate_trusted_url("http://openlibrary.org/search.json", ("openlibrary.org",))

    with pytest.raises(ConfigurationError, match="Untrusted API host"):
        validate_trusted_url("https://attacker.com/data.json", ("openlibrary.org",))


def test_nan_timeout_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    from common.config import get_shared_config

    monkeypatch.setenv("HTTP_CONNECT_TIMEOUT", "nan")
    with pytest.raises(ConfigurationError, match="finite number greater than zero"):
        get_shared_config()
