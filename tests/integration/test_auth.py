"""Integration tests for the auth stub gating endpoints."""

from collections.abc import Callable

import pytest
from httpx import AsyncClient

from approval_service.auth.context import READ

BASE = "/api/v1/workspaces/ws1/approval-requests"

CREATE_BODY = {
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Reel draft",
    "reviewerUserIds": ["usr_1"],
}

Headers = Callable[..., dict[str, str]]


@pytest.mark.integration
async def test_missing_headers_returns_401(client: AsyncClient) -> None:
    response = await client.get(BASE)

    assert response.status_code == 401


@pytest.mark.integration
async def test_missing_scope_returns_403(
    client: AsyncClient, auth_headers: Headers
) -> None:
    # Caller has only read, tries to create
    response = await client.post(
        BASE, json=CREATE_BODY, headers=auth_headers(actions=(READ,))
    )

    assert response.status_code == 403


@pytest.mark.integration
async def test_workspace_mismatch_returns_403(
    client: AsyncClient, auth_headers: Headers
) -> None:
    # Authenticated for ws2 but requesting a ws1 path
    response = await client.get(
        BASE, headers=auth_headers(workspace_id="ws2", user_id="usr_9")
    )

    assert response.status_code == 403
