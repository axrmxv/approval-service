"""Integration tests for the demo-data seed script."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import approval_service.seed as seed_module
from approval_service.models.approval_event import ApprovalEvent
from approval_service.models.approval_request import ApprovalRequest
from approval_service.models.enums import ApprovalStatus

ALL_STATUSES = {
    ApprovalStatus.PENDING,
    ApprovalStatus.APPROVED,
    ApprovalStatus.REJECTED,
    ApprovalStatus.CANCELLED,
}


@pytest.mark.integration
async def test_seed_loads_connected_demo_data(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: async_sessionmaker[AsyncSession],
    db_session: AsyncSession,
) -> None:
    # Arrange: point the seed script at the throwaway test database
    monkeypatch.setattr(seed_module, "async_session_factory", session_factory)

    # Act
    await seed_module.run(reset=False)

    # Assert: one request per spec, an event per request, all statuses present
    requests = await db_session.scalar(select(func.count()).select_from(ApprovalRequest))
    events = await db_session.scalar(select(func.count()).select_from(ApprovalEvent))
    statuses = set((await db_session.execute(select(ApprovalRequest.status))).scalars().all())
    assert requests == len(seed_module.DEMO_REQUESTS)
    assert events >= requests
    assert statuses >= ALL_STATUSES


@pytest.mark.integration
async def test_seed_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: async_sessionmaker[AsyncSession],
    db_session: AsyncSession,
) -> None:
    monkeypatch.setattr(seed_module, "async_session_factory", session_factory)

    await seed_module.run(reset=False)
    await seed_module.run(reset=True)

    requests = await db_session.scalar(select(func.count()).select_from(ApprovalRequest))
    assert requests == len(seed_module.DEMO_REQUESTS)
