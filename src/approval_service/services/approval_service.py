"""Business logic for the approval workflow.

Enforces workspace isolation, idempotent creation, the pending→terminal state
machine, and writes an audit/outbox event for every successful change — all in
one transaction. Event payloads are built from a safe public projection only.
"""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError

from approval_service.auth.context import AuthContext
from approval_service.events.publisher import EventPublisher
from approval_service.models.approval_event import ApprovalEvent
from approval_service.models.approval_request import ApprovalRequest
from approval_service.models.enums import ApprovalStatus, EventType
from approval_service.repositories.approval_repository import ApprovalRepository
from approval_service.schemas.approval import (
    ApproveDecision,
    CancelDecision,
    CreateApprovalRequest,
    RejectDecision,
)
from approval_service.services.errors import (
    ConflictError,
    NotFoundError,
    ValidationError,
)

MIN_PAGE = 1
MIN_LIMIT = 1
MAX_LIMIT = 100


def _utcnow() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class ApprovalService:
    """Coordinates approval-request use cases over the repository."""

    def __init__(
        self, repository: ApprovalRepository, publisher: EventPublisher
    ) -> None:
        self._repo = repository
        self._publisher = publisher

    async def create_request(
        self,
        auth: AuthContext,
        data: CreateApprovalRequest,
        idempotency_key: str | None,
    ) -> ApprovalRequest:
        """Create a pending request, or return the existing one on replay."""
        if idempotency_key:
            existing = await self._repo.get_by_idempotency_key(
                auth.workspace_id, idempotency_key
            )
            if existing is not None:
                return existing

        entity = ApprovalRequest(
            workspace_id=auth.workspace_id,
            source_type=data.source_type,
            source_id=data.source_id,
            title=data.title,
            description=data.description,
            status=ApprovalStatus.PENDING,
            reviewer_user_ids=list(data.reviewer_user_ids),
            created_by=auth.user_id,
            idempotency_key=idempotency_key,
        )
        return await self._persist_new(auth, entity, idempotency_key)

    async def _persist_new(
        self,
        auth: AuthContext,
        entity: ApprovalRequest,
        idempotency_key: str | None,
    ) -> ApprovalRequest:
        """Persist a new request + created event, resolving idempotency races."""
        try:
            await self._repo.create(entity)
            event = self._build_event(
                entity, EventType.CREATED, None, ApprovalStatus.PENDING, auth.user_id
            )
            await self._publisher.publish(event)
            await self._repo.commit()
        except IntegrityError:
            await self._repo.rollback()
            if idempotency_key:
                existing = await self._repo.get_by_idempotency_key(
                    auth.workspace_id, idempotency_key
                )
                if existing is not None:
                    return existing
            raise ConflictError("Duplicate approval request") from None
        return entity

    async def list_requests(
        self, auth: AuthContext, page: int, limit: int
    ) -> tuple[list[ApprovalRequest], int]:
        """Return a page of the workspace's requests plus the total count."""
        if page < MIN_PAGE or limit < MIN_LIMIT or limit > MAX_LIMIT:
            raise ValidationError("Invalid pagination parameters")
        return await self._repo.list(auth.workspace_id, page, limit)

    async def get_request(self, auth: AuthContext, request_id: str) -> ApprovalRequest:
        """Return a single request within the workspace or raise NotFoundError."""
        entity = await self._repo.get(auth.workspace_id, request_id)
        if entity is None:
            raise NotFoundError("Approval request not found")
        return entity

    async def approve(
        self, auth: AuthContext, request_id: str, decision: ApproveDecision
    ) -> ApprovalRequest:
        """Approve a pending request."""
        return await self._apply_decision(
            auth,
            request_id,
            ApprovalStatus.APPROVED,
            EventType.APPROVED,
            comment=decision.comment,
            reason=None,
        )

    async def reject(
        self, auth: AuthContext, request_id: str, decision: RejectDecision
    ) -> ApprovalRequest:
        """Reject a pending request."""
        return await self._apply_decision(
            auth,
            request_id,
            ApprovalStatus.REJECTED,
            EventType.REJECTED,
            comment=None,
            reason=decision.reason,
        )

    async def cancel(
        self, auth: AuthContext, request_id: str, decision: CancelDecision
    ) -> ApprovalRequest:
        """Cancel a pending request."""
        return await self._apply_decision(
            auth,
            request_id,
            ApprovalStatus.CANCELLED,
            EventType.CANCELLED,
            comment=None,
            reason=decision.reason,
        )

    async def _apply_decision(
        self,
        auth: AuthContext,
        request_id: str,
        new_status: ApprovalStatus,
        event_type: EventType,
        comment: str | None,
        reason: str | None,
    ) -> ApprovalRequest:
        """Transition a pending request to a terminal state and record an event."""
        entity = await self._repo.get(auth.workspace_id, request_id)
        if entity is None:
            raise NotFoundError("Approval request not found")
        if entity.status != ApprovalStatus.PENDING:
            raise ConflictError("Request is already in a final state")

        from_status = entity.status
        entity.status = new_status
        entity.decision_actor = auth.user_id
        entity.decided_at = _utcnow()
        if comment is not None:
            entity.decision_comment = comment
        if reason is not None:
            entity.decision_reason = reason

        event = self._build_event(
            entity, event_type, from_status, new_status, auth.user_id
        )
        await self._publisher.publish(event)
        await self._repo.commit()
        return entity

    def _build_event(
        self,
        entity: ApprovalRequest,
        event_type: EventType,
        from_status: ApprovalStatus | None,
        to_status: ApprovalStatus,
        actor_user_id: str,
    ) -> ApprovalEvent:
        """Build an event carrying only a safe public projection of the request."""
        return ApprovalEvent(
            workspace_id=entity.workspace_id,
            request_id=entity.id,
            event_type=event_type,
            actor_user_id=actor_user_id,
            from_status=from_status,
            to_status=to_status,
            payload=self._safe_payload(entity),
        )

    @staticmethod
    def _safe_payload(entity: ApprovalRequest) -> dict[str, Any]:
        """Non-sensitive snapshot for events (no secrets/tokens/emails/URLs)."""
        status = entity.status
        source_type = entity.source_type
        return {
            "id": entity.id,
            "workspaceId": entity.workspace_id,
            "sourceType": getattr(source_type, "value", source_type),
            "sourceId": entity.source_id,
            "title": entity.title,
            "status": getattr(status, "value", status),
            "reviewerUserIds": list(entity.reviewer_user_ids),
            "createdBy": entity.created_by,
        }
