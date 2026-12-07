"""Custom exception hierarchy for the AccuKnox Python Data Engineering Assignment."""


class AssignmentError(Exception):
    """Base exception for all application-level errors."""


class ConfigurationError(AssignmentError):
    """Raised when configuration values or endpoint URLs are invalid or untrusted."""


class APIClientError(AssignmentError):
    """Raised when an external HTTP request fails, times out, or returns an error status."""


class APIResponseError(AssignmentError):
    """Raised when an API response cannot be parsed or violates expected structure."""


class DatabaseError(AssignmentError):
    """Raised when a SQLite connection, schema, or transaction operation fails."""


class ValidationError(AssignmentError):
    """Raised when input data fails validation rules."""


class FileImportError(AssignmentError):
    """Raised when a required input file is missing, unreadable, or malformed."""


class VisualizationError(AssignmentError):
    """Raised when chart generation or saving fails."""
