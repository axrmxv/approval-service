"""Shared pytest fixtures: in-memory DB, async client, service, auth headers."""

from collections.abc import AsyncIterator, Callable

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from approval_service.auth.context import CANCEL, CREATE, DECIDE, READ
from approval_service.db.base import Base
from approval_service.db.session import get_db
from approval_service.events.publisher import OutboxEventPublisher
from approval_service.main import create_app
from approval_service.repositories.approval_repository import ApprovalRepository
from approval_service.services.approval_service import ApprovalService

ALL_ACTIONS = (READ, CREATE, DECIDE, CANCEL)


@pytest_asyncio.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    """A fresh in-memory SQLite engine with the schema created."""
    eng = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Session factory bound to the test engine."""
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """A single session for direct service/unit tests."""
    async with session_factory() as session:
        yield session


@pytest.fixture
def service(db_session: AsyncSession) -> ApprovalService:
    """Approval service bound to the test session with an outbox publisher."""
    repository = ApprovalRepository(db_session)
    return ApprovalService(repository, OutboxEventPublisher(repository))


@pytest_asyncio.fixture
async def client(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    """Async HTTP client over the ASGI app with ``get_db`` overridden."""
    app = create_app()

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> Callable[..., dict[str, str]]:
    """Factory building auth headers (defaults grant all actions in ws1)."""

    def _build(
        workspace_id: str = "ws1",
        user_id: str = "usr_1",
        actions: tuple[str, ...] = ALL_ACTIONS,
        idempotency_key: str | None = None,
    ) -> dict[str, str]:
        headers = {
            "X-Workspace-Id": workspace_id,
            "X-User-Id": user_id,
            "X-Actions": ",".join(actions),
        }
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    return _build
