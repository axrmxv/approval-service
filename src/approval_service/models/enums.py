"""Enumerations shared across models, schemas, and services."""

from enum import StrEnum


class SourceType(StrEnum):
    """Type of the external content an approval request refers to."""

    PUBLICATION = "publication"
    SCENARIO = "scenario"
    EDIT = "edit"
    EXTERNAL = "external"


class ApprovalStatus(StrEnum):
    """Lifecycle status of an approval request.

    ``PENDING`` is the only non-terminal state; the others are final.
    """

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class EventType(StrEnum):
    """Type of a recorded approval event (audit trail + outbox)."""

    CREATED = "created"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
