"""Approval-request HTTP endpoints (thin: delegate to the service)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, status

from approval_service.api.v1.dependencies import get_approval_service
from approval_service.auth.context import CANCEL, CREATE, DECIDE, READ, AuthContext
from approval_service.auth.dependencies import require_action
from approval_service.schemas.approval import (
    ApprovalResponse,
    ApproveDecision,
    CancelDecision,
    CreateApprovalRequest,
    RejectDecision,
)
from approval_service.schemas.common import ApiResponse, PageMeta, PaginatedResponse
from approval_service.services.approval_service import ApprovalService

router = APIRouter(
    prefix="/api/v1/workspaces/{workspace_id}/approval-requests",
    tags=["approval-requests"],
)

ServiceDep = Annotated[ApprovalService, Depends(get_approval_service)]


@router.post(
    "",
    response_model=ApiResponse[ApprovalResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_approval_request(
    payload: CreateApprovalRequest,
    auth: Annotated[AuthContext, Depends(require_action(CREATE))],
    service: ServiceDep,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> ApiResponse[ApprovalResponse]:
    """Create a new approval request (idempotent on ``Idempotency-Key``)."""
    entity = await service.create_request(auth, payload, idempotency_key)
    return ApiResponse(data=ApprovalResponse.model_validate(entity))


@router.get("", response_model=PaginatedResponse[ApprovalResponse])
async def list_approval_requests(
    auth: Annotated[AuthContext, Depends(require_action(READ))],
    service: ServiceDep,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedResponse[ApprovalResponse]:
    """List the workspace's approval requests (paginated)."""
    items, total = await service.list_requests(auth, page, limit)
    data = [ApprovalResponse.model_validate(item) for item in items]
    return PaginatedResponse(
        data=data, meta=PageMeta(total=total, page=page, limit=limit)
    )


@router.get("/{request_id}", response_model=ApiResponse[ApprovalResponse])
async def get_approval_request(
    request_id: str,
    auth: Annotated[AuthContext, Depends(require_action(READ))],
    service: ServiceDep,
) -> ApiResponse[ApprovalResponse]:
    """Fetch a single approval request within the workspace."""
    entity = await service.get_request(auth, request_id)
    return ApiResponse(data=ApprovalResponse.model_validate(entity))


@router.post("/{request_id}/approve", response_model=ApiResponse[ApprovalResponse])
async def approve_approval_request(
    request_id: str,
    payload: ApproveDecision,
    auth: Annotated[AuthContext, Depends(require_action(DECIDE))],
    service: ServiceDep,
) -> ApiResponse[ApprovalResponse]:
    """Approve a pending request."""
    entity = await service.approve(auth, request_id, payload)
    return ApiResponse(data=ApprovalResponse.model_validate(entity))


@router.post("/{request_id}/reject", response_model=ApiResponse[ApprovalResponse])
async def reject_approval_request(
    request_id: str,
    payload: RejectDecision,
    auth: Annotated[AuthContext, Depends(require_action(DECIDE))],
    service: ServiceDep,
) -> ApiResponse[ApprovalResponse]:
    """Reject a pending request."""
    entity = await service.reject(auth, request_id, payload)
    return ApiResponse(data=ApprovalResponse.model_validate(entity))


@router.post("/{request_id}/cancel", response_model=ApiResponse[ApprovalResponse])
async def cancel_approval_request(
    request_id: str,
    payload: CancelDecision,
    auth: Annotated[AuthContext, Depends(require_action(CANCEL))],
    service: ServiceDep,
) -> ApiResponse[ApprovalResponse]:
    """Cancel a pending request."""
    entity = await service.cancel(auth, request_id, payload)
    return ApiResponse(data=ApprovalResponse.model_validate(entity))
