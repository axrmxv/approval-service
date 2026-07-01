"""Auth stub dependencies: build the context and gate actions.

Local development stub — no real JWT/secret verification. The caller identifies
itself through headers:

- ``X-Workspace-Id``: the workspace the request operates on
- ``X-User-Id``: the acting user
- ``X-Actions``: comma-separated granted scopes (e.g. ``approval:read,approval:create``)

Errors are deliberately generic and never echo header values, to avoid leaking
sensitive data.
"""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Path, status

from approval_service.auth.context import AuthContext


def _parse_actions(raw: str) -> frozenset[str]:
    """Parse the comma-separated ``X-Actions`` header into a set of scopes."""
    return frozenset(item.strip() for item in raw.split(",") if item.strip())


async def get_auth_context(
    x_workspace_id: Annotated[str | None, Header(alias="X-Workspace-Id")] = None,
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
    x_actions: Annotated[str | None, Header(alias="X-Actions")] = None,
) -> AuthContext:
    """Build an ``AuthContext`` from request headers or raise 401."""
    workspace_id = (x_workspace_id or "").strip()
    user_id = (x_user_id or "").strip()
    actions = _parse_actions(x_actions or "")

    if not workspace_id or not user_id or not actions:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication headers",
        )

    return AuthContext(workspace_id=workspace_id, user_id=user_id, actions=actions)


def require_action(action: str) -> Callable[..., Awaitable[AuthContext]]:
    """Build a dependency that enforces workspace match and a required action."""

    async def dependency(
        workspace_id: Annotated[str, Path()],
        auth: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        if auth.workspace_id != workspace_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Workspace access denied",
            )
        if not auth.has_action(action):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return auth

    return dependency
