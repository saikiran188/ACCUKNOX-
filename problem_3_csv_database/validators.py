"""Validation helpers for Problem 3 (CSV user import)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from common.exceptions import ValidationError

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}$"
)
NAME_REGEX = re.compile(r"^[A-Za-z][A-Za-z .'-]{1,119}$")


@dataclass(frozen=True)
class ValidatedUser:
    """Normalized and validated user record."""

    name: str
    email: str


def normalize_whitespace(value: str | None) -> str:
    """Trim leading/trailing whitespace and collapse internal spaces."""
    if value is None:
        return ""
    return " ".join(value.strip().split())


def validate_name(raw_name: str | None) -> str:
    """Validate and normalize a user's display name."""
    cleaned = normalize_whitespace(raw_name)
    if not cleaned:
        raise ValidationError("Name is required and cannot be empty.")
    if len(cleaned) < 2 or len(cleaned) > 120:
        raise ValidationError("Name must be between 2 and 120 characters.")
    if not NAME_REGEX.match(cleaned):
        raise ValidationError(
            "Name contains invalid characters (allowed: letters, spaces, '.', '-', \"'\")."
        )
    return cleaned


def validate_email(raw_email: str | None) -> str:
    """Validate and normalize an email address (lowercased)."""
    cleaned = (raw_email or "").strip().lower()
    if not cleaned:
        raise ValidationError("Email is required and cannot be empty.")
    if len(cleaned) > 254:
        raise ValidationError("Email exceeds maximum length of 254 characters.")
    if ".." in cleaned or not EMAIL_REGEX.match(cleaned):
        raise ValidationError(f"Invalid email format: {cleaned!r}.")
    return cleaned


def validate_user_row(raw_name: str | None, raw_email: str | None) -> ValidatedUser:
    """Validate both name and email for a single CSV row."""
    errors: list[str] = []
    name = ""
    email = ""

    try:
        name = validate_name(raw_name)
    except ValidationError as exc:
        errors.append(str(exc))

    try:
        email = validate_email(raw_email)
    except ValidationError as exc:
        errors.append(str(exc))

    if errors:
        raise ValidationError("; ".join(errors))

    return ValidatedUser(name=name, email=email)
