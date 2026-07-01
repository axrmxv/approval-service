"""Domain-level exceptions raised by the service layer.

These are transport-agnostic; the HTTP layer (P6) maps them to status codes:
``NotFoundError`` → 404, ``ConflictError`` → 409, ``ValidationError`` → 422.
"""


class DomainError(Exception):
    """Base class for domain errors."""


class NotFoundError(DomainError):
    """A requested entity does not exist within the caller's workspace."""


class ConflictError(DomainError):
    """A state conflict: terminal-state transition or duplicate request."""


class ValidationError(DomainError):
    """Input violates a business rule not enforced at the schema boundary."""
