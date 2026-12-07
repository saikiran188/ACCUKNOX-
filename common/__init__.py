"""Shared utilities for configuration, logging, and custom exceptions."""

from common.config import PROJECT_ROOT, SharedConfig, get_shared_config, resolve_project_path, validate_trusted_url
from common.exceptions import (
    APIClientError,
    APIResponseError,
    AssignmentError,
    ConfigurationError,
    DatabaseError,
    FileImportError,
    ValidationError,
    VisualizationError,
)
from common.logger import sanitize_url_for_log, setup_logger

__all__ = [
    "APIClientError",
    "APIResponseError",
    "AssignmentError",
    "ConfigurationError",
    "DatabaseError",
    "FileImportError",
    "PROJECT_ROOT",
    "SharedConfig",
    "ValidationError",
    "VisualizationError",
    "get_shared_config",
    "resolve_project_path",
    "sanitize_url_for_log",
    "setup_logger",
    "validate_trusted_url",
]
