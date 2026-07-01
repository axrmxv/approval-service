"""Integration tests for idempotent creation."""

from collections.abc import Callable

import pytest
from httpx import AsyncClient

BASE = "/api/v1/workspaces/ws1/approval-requests"

CREATE_BODY = {
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Reel draft",
    "reviewerUserIds": ["usr_1"],
}

Headers = Callable[..., dict[str, str]]


@pytest.mark.integration
async def test_replayed_request_returns_same_id(
    client: AsyncClient, auth_headers: Headers
) -> None:
    headers = auth_headers(idempotency_key="idem-key-1")

    # Act: same request sent twice
    first = await client.post(BASE, json=CREATE_BODY, headers=headers)
    second = await client.post(BASE, json=CREATE_BODY, headers=headers)

    # Assert: identical resource, no error
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["data"]["id"] == second.json()["data"]["id"]


@pytest.mark.integration
async def test_replay_does_not_create_duplicate(
    client: AsyncClient, auth_headers: Headers
) -> None:
    headers = auth_headers(idempotency_key="idem-key-2")

    await client.post(BASE, json=CREATE_BODY, headers=headers)
    await client.post(BASE, json=CREATE_BODY, headers=headers)

    listed = await client.get(BASE, headers=auth_headers())
    assert listed.json()["meta"]["total"] == 1
