"""Integration tests for cross-workspace isolation."""

from collections.abc import Callable

import pytest
from httpx import AsyncClient

WS1_BASE = "/api/v1/workspaces/ws1/approval-requests"
WS2_BASE = "/api/v1/workspaces/ws2/approval-requests"

CREATE_BODY = {
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Reel draft",
    "reviewerUserIds": ["usr_1"],
}

Headers = Callable[..., dict[str, str]]


@pytest.mark.integration
async def test_other_workspace_cannot_read_request(
    client: AsyncClient, auth_headers: Headers
) -> None:
    # Arrange: create in ws1
    created = await client.post(WS1_BASE, json=CREATE_BODY, headers=auth_headers())
    request_id = created.json()["data"]["id"]

    # Act: fetch the same id under ws2 with a ws2-scoped caller
    response = await client.get(
        f"{WS2_BASE}/{request_id}",
        headers=auth_headers(workspace_id="ws2", user_id="usr_9"),
    )

    # Assert: not found within ws2
    assert response.status_code == 404


@pytest.mark.integration
async def test_list_does_not_leak_other_workspace_requests(
    client: AsyncClient, auth_headers: Headers
) -> None:
    await client.post(WS1_BASE, json=CREATE_BODY, headers=auth_headers())

    response = await client.get(
        WS2_BASE, headers=auth_headers(workspace_id="ws2", user_id="usr_9")
    )

    assert response.status_code == 200
    assert response.json()["meta"]["total"] == 0


@pytest.mark.integration
async def test_path_workspace_must_match_caller_workspace(
    client: AsyncClient, auth_headers: Headers
) -> None:
    # Caller authenticated for ws2 but hitting a ws1 path -> forbidden
    response = await client.get(
        WS1_BASE, headers=auth_headers(workspace_id="ws2", user_id="usr_9")
    )

    assert response.status_code == 403
