"""Data-access layer for approval requests and events.

Every read is scoped by ``workspace_id`` — the repository offers no way to reach
another workspace's data. Transaction control (commit/rollback) is exposed for
the service layer, which owns the unit of work.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from approval_service.models.approval_event import ApprovalEvent
from approval_service.models.approval_request import ApprovalRequest


class ApprovalRepository:
    """Persistence for ``ApprovalRequest`` and ``ApprovalEvent`` over a session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @property
    def session(self) -> AsyncSession:
        """The underlying async session (for transaction control)."""
        return self._session

    async def create(self, entity: ApprovalRequest) -> ApprovalRequest:
        """Persist a new request (flush assigns defaults like id/timestamps)."""
        self._session.add(entity)
        await self._session.flush()
        return entity

    async def get(self, workspace_id: str, request_id: str) -> ApprovalRequest | None:
        """Return a request by id, scoped to ``workspace_id``."""
        stmt = select(ApprovalRequest).where(
            ApprovalRequest.workspace_id == workspace_id,
            ApprovalRequest.id == request_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self, workspace_id: str, page: int, limit: int
    ) -> tuple[list[ApprovalRequest], int]:
        """Return a page of requests plus the total count, scoped to workspace."""
        base = select(ApprovalRequest).where(
            ApprovalRequest.workspace_id == workspace_id
        )
        total = await self._session.scalar(
            select(func.count()).select_from(base.subquery())
        )
        offset = (page - 1) * limit
        stmt = (
            base.order_by(ApprovalRequest.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), int(total or 0)

    async def get_by_idempotency_key(
        self, workspace_id: str, key: str
    ) -> ApprovalRequest | None:
        """Return a request matching an idempotency key within the workspace."""
        stmt = select(ApprovalRequest).where(
            ApprovalRequest.workspace_id == workspace_id,
            ApprovalRequest.idempotency_key == key,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def add_event(self, event: ApprovalEvent) -> ApprovalEvent:
        """Persist an approval event (audit trail + outbox)."""
        self._session.add(event)
        await self._session.flush()
        return event

    async def commit(self) -> None:
        """Commit the current unit of work."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Roll back the current unit of work."""
        await self._session.rollback()
