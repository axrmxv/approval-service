"""Small shared helpers used across models and services."""

from datetime import UTC, datetime
from uuid import uuid4


def new_id() -> str:
    """Generate a new opaque identifier (uuid4 hex)."""
    return uuid4().hex


def utcnow() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)
