"""Unit tests ensuring no sensitive data leaks into events or responses."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from approval_service.auth.context import CANCEL, CREATE, DECIDE, READ, AuthContext
from approval_service.models.approval_event import ApprovalEvent
from approval_service.schemas.approval import ApprovalResponse, CreateApprovalRequest
from approval_service.services.approval_service import ApprovalService

AUTH = AuthContext("ws1", "usr_1", frozenset({READ, CREATE, DECIDE, CANCEL}))

SAFE_PAYLOAD_KEYS = {
    "id",
    "workspaceId",
    "sourceType",
    "sourceId",
    "title",
    "status",
    "reviewerUserIds",
    "createdBy",
}


def _payload() -> CreateApprovalRequest:
    return CreateApprovalRequest(
        source_type="external",
        source_id="ext_1",
        title="Draft",
        description="internal reviewer note",
        reviewer_user_ids=["u1"],
    )


@pytest.mark.unit
async def test_event_payload_contains_only_safe_fields(
    service: ApprovalService, db_session: AsyncSession
) -> None:
    # Arrange / Act
    await service.create_request(AUTH, _payload(), "idem-secret-key")

    # Assert
    events = (await db_session.execute(select(ApprovalEvent))).scalars().all()
    assert events
    keys = set(events[0].payload.keys())
    assert keys <= SAFE_PAYLOAD_KEYS
    for forbidden in ("idempotencyKey", "idempotency_key", "description", "token"):
        assert forbidden not in keys


@pytest.mark.unit
async def test_response_schema_excludes_idempotency_key(
    service: ApprovalService,
) -> None:
    # Arrange
    created = await service.create_request(AUTH, _payload(), "idem-1")

    # Act
    dumped = ApprovalResponse.model_validate(created).model_dump(by_alias=True)

    # Assert
    assert "idempotencyKey" not in dumped
    assert "idempotency_key" not in dumped
