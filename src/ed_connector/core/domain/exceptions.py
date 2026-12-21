"""Pure domain exception hierarchy for business rule violations."""

from __future__ import annotations


class DomainError(Exception):
    """Base domain exception. All domain errors must inherit from this root."""


class DomainValidationError(DomainError):
    """Raised when an entity or value object fails invariant self-validation."""


class HealthCheckFailedError(DomainError):
    """Raised when an assertive operational health check fails."""


class ConnectorError(DomainError):
    """Base error for third-party provider orchestration failures."""


class UnknownProviderError(ConnectorError, DomainError):
    """Raised when an unregistered provider or endpoint is requested."""


class ConnectorValidationError(ConnectorError, DomainError):
    """Raised when an assembled wire envelope fails schema or contract validation."""


class ConnectorTimeoutError(ConnectorError, DomainError):
    """Raised when async job polling exceeds configured attempts or timeout."""
