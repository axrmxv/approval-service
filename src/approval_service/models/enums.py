"""Enumerations shared across models, schemas, and services."""

from enum import Enum


class SourceType(str, Enum):
    """Type of the external content an approval request refers to."""

    PUBLICATION = "publication"
    SCENARIO = "scenario"
    EDIT = "edit"
    EXTERNAL = "external"


class ApprovalStatus(str, Enum):
    """Lifecycle status of an approval request.

    ``PENDING`` is the only non-terminal state; the others are final.
    """

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class EventType(str, Enum):
    """Type of a recorded approval event (audit trail + outbox)."""

    CREATED = "created"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
