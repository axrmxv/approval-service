"""ORM model for approval events (audit trail + integration outbox)."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from approval_service.db.base import Base
from approval_service.models.enums import ApprovalStatus, EventType


def _new_id() -> str:
    """Generate a new opaque event identifier."""
    return uuid4().hex


def _utcnow() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class ApprovalEvent(Base):
    """An append-only record of a state change on an approval request.

    Doubles as the audit trail (who did what, when) and the integration outbox:
    rows with ``published_at IS NULL`` are pending publication to a broker.
    """

    __tablename__ = "approval_events"
    __table_args__ = (
        Index("ix_approval_events_ws_request", "workspace_id", "request_id"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    workspace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    request_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("approval_requests.id"), nullable=False
    )
    event_type: Mapped[EventType] = mapped_column(
        Enum(
            EventType,
            native_enum=False,
            length=32,
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    )
    actor_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    from_status: Mapped[ApprovalStatus | None] = mapped_column(
        Enum(
            ApprovalStatus,
            native_enum=False,
            length=32,
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=True,
    )
    to_status: Mapped[ApprovalStatus] = mapped_column(
        Enum(
            ApprovalStatus,
            native_enum=False,
            length=32,
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
