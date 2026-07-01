"""Unit tests for the approval status state machine."""

import pytest

from approval_service.auth.context import CANCEL, CREATE, DECIDE, READ, AuthContext
from approval_service.models.enums import ApprovalStatus
from approval_service.schemas.approval import (
    ApproveDecision,
    CancelDecision,
    CreateApprovalRequest,
    RejectDecision,
)
from approval_service.services.approval_service import ApprovalService
from approval_service.services.errors import ConflictError

AUTH = AuthContext("ws1", "usr_1", frozenset({READ, CREATE, DECIDE, CANCEL}))


def _create_payload() -> CreateApprovalRequest:
    return CreateApprovalRequest(
        source_type="publication",
        source_id="pub_1",
        title="Reel draft",
        reviewer_user_ids=["u1"],
    )


@pytest.mark.unit
async def test_approve_moves_pending_to_approved(service: ApprovalService) -> None:
    # Arrange
    created = await service.create_request(AUTH, _create_payload(), None)

    # Act
    updated = await service.approve(AUTH, created.id, ApproveDecision(comment="ok"))

    # Assert
    assert updated.status == ApprovalStatus.APPROVED
    assert updated.decision_actor == "usr_1"
    assert updated.decided_at is not None


@pytest.mark.unit
async def test_reject_moves_pending_to_rejected(service: ApprovalService) -> None:
    created = await service.create_request(AUTH, _create_payload(), None)

    updated = await service.reject(AUTH, created.id, RejectDecision(reason="tone"))

    assert updated.status == ApprovalStatus.REJECTED
    assert updated.decision_reason == "tone"


@pytest.mark.unit
async def test_cancel_moves_pending_to_cancelled(service: ApprovalService) -> None:
    created = await service.create_request(AUTH, _create_payload(), None)

    updated = await service.cancel(AUTH, created.id, CancelDecision(reason="removed"))

    assert updated.status == ApprovalStatus.CANCELLED
    assert updated.decision_reason == "removed"


@pytest.mark.unit
async def test_terminal_state_rejects_further_transition(
    service: ApprovalService,
) -> None:
    # Arrange
    created = await service.create_request(AUTH, _create_payload(), None)
    await service.approve(AUTH, created.id, ApproveDecision(comment="ok"))

    # Act / Assert
    with pytest.raises(ConflictError):
        await service.reject(AUTH, created.id, RejectDecision(reason="too late"))
