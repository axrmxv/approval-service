"""Integration tests for the full approval request lifecycle."""

from collections.abc import Callable

import pytest
from httpx import AsyncClient

BASE = "/api/v1/workspaces/ws1/approval-requests"

CREATE_BODY = {
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Instagram reel draft",
    "description": "Needs final approval",
    "reviewerUserIds": ["usr_1", "usr_2"],
}

Headers = Callable[..., dict[str, str]]


async def _create(client: AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post(BASE, json=CREATE_BODY, headers=headers)
    assert response.status_code == 201
    return response.json()["data"]["id"]


@pytest.mark.integration
async def test_create_returns_pending_request(
    client: AsyncClient, auth_headers: Headers
) -> None:
    response = await client.post(BASE, json=CREATE_BODY, headers=auth_headers())

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["status"] == "pending"
    assert data["sourceType"] == "publication"
    assert data["createdBy"] == "usr_1"


@pytest.mark.integration
async def test_list_and_get_single_request(
    client: AsyncClient, auth_headers: Headers
) -> None:
    request_id = await _create(client, auth_headers())

    listed = await client.get(BASE, headers=auth_headers())
    fetched = await client.get(f"{BASE}/{request_id}", headers=auth_headers())

    assert listed.status_code == 200
    assert listed.json()["meta"]["total"] == 1
    assert fetched.status_code == 200
    assert fetched.json()["data"]["id"] == request_id


@pytest.mark.integration
async def test_approve_request(client: AsyncClient, auth_headers: Headers) -> None:
    request_id = await _create(client, auth_headers())

    response = await client.post(
        f"{BASE}/{request_id}/approve",
        json={"comment": "Approved"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "approved"
    assert data["decisionComment"] == "Approved"


@pytest.mark.integration
async def test_reject_request(client: AsyncClient, auth_headers: Headers) -> None:
    request_id = await _create(client, auth_headers())

    response = await client.post(
        f"{BASE}/{request_id}/reject",
        json={"reason": "Brand tone is wrong"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "rejected"


@pytest.mark.integration
async def test_cancel_request(client: AsyncClient, auth_headers: Headers) -> None:
    request_id = await _create(client, auth_headers())

    response = await client.post(
        f"{BASE}/{request_id}/cancel",
        json={"reason": "Draft was removed"},
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "cancelled"


@pytest.mark.integration
async def test_decision_on_terminal_request_conflicts(
    client: AsyncClient, auth_headers: Headers
) -> None:
    request_id = await _create(client, auth_headers())
    await client.post(
        f"{BASE}/{request_id}/approve", json={"comment": "ok"}, headers=auth_headers()
    )

    response = await client.post(
        f"{BASE}/{request_id}/reject",
        json={"reason": "too late"},
        headers=auth_headers(),
    )

    assert response.status_code == 409
    assert response.json()["success"] is False
