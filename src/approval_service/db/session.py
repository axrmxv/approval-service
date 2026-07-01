"""Async engine, session factory, and the ``get_db`` dependency."""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from approval_service.config import get_settings

_settings = get_settings()

engine: AsyncEngine = create_async_engine(_settings.database_url, future=True)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    """Yield an ``AsyncSession`` and guarantee it is closed afterwards.

    Intended to be used as a FastAPI dependency (``Depends(get_db)``). Tests
    override this dependency to bind a session to a throwaway database.
    """
    async with async_session_factory() as session:
        yield session
