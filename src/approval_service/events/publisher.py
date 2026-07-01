"""Event publication abstraction (transactional outbox).

Events are appended to the ``approval_events`` table with ``published_at=None``,
making that table an outbox: a row is "pending publication" until a relay marks
it published.

Swapping to a real broker (Kafka, NATS, …) means providing another
``EventPublisher`` implementation — typically a background relay that reads
unpublished rows, emits them to the broker, and stamps ``published_at``. The
service layer depends only on this Protocol, so no business code changes.
"""

from typing import Protocol

from approval_service.models.approval_event import ApprovalEvent
from approval_service.repositories.approval_repository import ApprovalRepository


class EventPublisher(Protocol):
    """Publishes a domain event as part of the current unit of work."""

    async def publish(self, event: ApprovalEvent) -> None:
        """Publish ``event`` (implementation decides the transport)."""
        ...


class OutboxEventPublisher:
    """Persist events to the ``approval_events`` outbox via the repository.

    Writes within the caller's transaction (``published_at`` left ``None``), so
    an event is committed atomically with the state change that produced it.
    """

    def __init__(self, repository: ApprovalRepository) -> None:
        self._repo = repository

    async def publish(self, event: ApprovalEvent) -> None:
        """Append the event to the outbox (flushed, not yet published)."""
        await self._repo.add_event(event)
