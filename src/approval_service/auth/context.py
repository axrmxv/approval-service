"""Immutable authentication context and action constants."""

from dataclasses import dataclass

# Action scopes gating the API. A request must carry the required action.
READ = "approval:read"
CREATE = "approval:create"
DECIDE = "approval:decide"
CANCEL = "approval:cancel"


@dataclass(frozen=True)
class AuthContext:
    """Authenticated caller: their workspace, identity, and granted actions.

    Frozen — never mutated in place; a new instance is built per request.
    """

    workspace_id: str
    user_id: str
    actions: frozenset[str]

    def has_action(self, action: str) -> bool:
        """Return whether the caller was granted ``action``."""
        return action in self.actions
