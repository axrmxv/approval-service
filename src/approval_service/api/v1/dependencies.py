"""Shared dependencies for API v1 routers."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from approval_service.db.session import get_db
from approval_service.events.publisher import OutboxEventPublisher
from approval_service.repositories.approval_repository import ApprovalRepository
from approval_service.services.approval_service import ApprovalService


async def get_approval_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApprovalService:
    """Assemble the approval service bound to the request-scoped session."""
    repository = ApprovalRepository(db)
    publisher = OutboxEventPublisher(repository)
    return ApprovalService(repository, publisher)
