"""Event publication: outbox publisher and its Protocol."""

from approval_service.events.publisher import EventPublisher, OutboxEventPublisher

__all__ = ["EventPublisher", "OutboxEventPublisher"]
