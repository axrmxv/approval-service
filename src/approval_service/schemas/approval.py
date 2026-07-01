"""Request and response schemas for approval requests and decisions."""

from datetime import datetime

from pydantic import ConfigDict, Field

from approval_service.models.enums import ApprovalStatus, SourceType
from approval_service.schemas.common import CamelModel


class CreateApprovalRequest(CamelModel):
    """Payload to open a new approval request."""

    model_config = ConfigDict(extra="forbid")

    source_type: SourceType
    source_id: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=512)
    description: str | None = Field(default=None, max_length=4096)
    reviewer_user_ids: list[str] = Field(default_factory=list, max_length=100)


class ApproveDecision(CamelModel):
    """Payload for approving a request."""

    model_config = ConfigDict(extra="forbid")

    comment: str | None = Field(default=None, max_length=4096)


class RejectDecision(CamelModel):
    """Payload for rejecting a request."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=4096)


class CancelDecision(CamelModel):
    """Payload for cancelling a request."""

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=4096)


class ApprovalResponse(CamelModel):
    """Safe public projection of an approval request.

    Contains only non-sensitive fields; never includes secrets, tokens, emails,
    storage keys, signed URLs, provider URLs, or raw provider payloads.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    source_type: SourceType
    source_id: str
    title: str
    description: str | None
    status: ApprovalStatus
    reviewer_user_ids: list[str]
    created_by: str
    decision_actor: str | None
    decision_comment: str | None
    decision_reason: str | None
    created_at: datetime
    updated_at: datetime
    decided_at: datetime | None
