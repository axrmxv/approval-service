"""Seed the database with realistic demo data.

Drives the real service layer (``ApprovalService`` + ``OutboxEventPublisher``),
so every seeded request also produces the matching audit/outbox events - the
data looks exactly like it would in production use.

Usage (after ``alembic upgrade head``)::

    python -m approval_service.seed            # load demo data (idempotent)
    python -m approval_service.seed --reset    # wipe demo data, then reload

Idempotency: each request carries a stable ``Idempotency-Key``, so re-running
returns the existing request instead of duplicating; decisions are only applied
to still-pending requests, so re-runs are safe.
"""

import argparse
import asyncio
from dataclasses import dataclass

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from approval_service.auth.context import CANCEL, CREATE, DECIDE, READ, AuthContext
from approval_service.db.session import async_session_factory
from approval_service.events.publisher import OutboxEventPublisher
from approval_service.models.approval_event import ApprovalEvent
from approval_service.models.approval_request import ApprovalRequest
from approval_service.models.enums import ApprovalStatus, SourceType
from approval_service.repositories.approval_repository import ApprovalRepository
from approval_service.schemas.approval import (
    ApproveDecision,
    CancelDecision,
    CreateApprovalRequest,
    RejectDecision,
)
from approval_service.services.approval_service import ApprovalService

# --- Demo tenants and users (auth-stub identities) ---------------------------

WS_MARKETING = "ws_marketing"
WS_CONTENT = "ws_content"
DEMO_WORKSPACES = (WS_MARKETING, WS_CONTENT)

USR_CREATOR = "usr_creator"
USR_REVIEWER = "usr_reviewer"
USR_MANAGER = "usr_manager"


@dataclass(frozen=True)
class DemoRequest:
    """A demo approval request and the optional decision applied to it."""

    key: str
    workspace_id: str
    creator: str
    source_type: SourceType
    source_id: str
    title: str
    description: str
    reviewers: list[str]
    decision: str | None = None  # "approve" | "reject" | "cancel" | None
    actor: str | None = None
    note: str | None = None  # comment (approve) or reason (reject/cancel)


DEMO_REQUESTS: tuple[DemoRequest, ...] = (
    # --- ws_marketing: covers all four statuses and source types -----------
    DemoRequest(
        key="seed-mkt-01",
        workspace_id=WS_MARKETING,
        creator=USR_CREATOR,
        source_type=SourceType.PUBLICATION,
        source_id="pub_reel_summer",
        title="Instagram reel - summer launch",
        description="Teaser reel for the summer collection drop.",
        reviewers=[USR_REVIEWER, USR_MANAGER],
    ),
    DemoRequest(
        key="seed-mkt-02",
        workspace_id=WS_MARKETING,
        creator=USR_CREATOR,
        source_type=SourceType.SCENARIO,
        source_id="scn_q3_email_drip",
        title="Q3 email drip scenario",
        description="Three-step nurture sequence for new subscribers.",
        reviewers=[USR_REVIEWER],
        decision="approve",
        actor=USR_REVIEWER,
        note="Flow looks solid - approved.",
    ),
    DemoRequest(
        key="seed-mkt-03",
        workspace_id=WS_MARKETING,
        creator=USR_CREATOR,
        source_type=SourceType.EDIT,
        source_id="edit_blog_tone",
        title="Blog post edit - tone pass",
        description="Revised call-to-action and headline wording.",
        reviewers=[USR_REVIEWER],
        decision="reject",
        actor=USR_REVIEWER,
        note="Brand tone is off; please revise the headline.",
    ),
    DemoRequest(
        key="seed-mkt-04",
        workspace_id=WS_MARKETING,
        creator=USR_CREATOR,
        source_type=SourceType.EXTERNAL,
        source_id="ext_partner_banner",
        title="Partner banner - external campaign",
        description="Co-marketing banner supplied by a partner.",
        reviewers=[USR_MANAGER],
        decision="cancel",
        actor=USR_MANAGER,
        note="Campaign was pulled by the partner.",
    ),
    # --- ws_content: separate tenant to demonstrate isolation --------------
    DemoRequest(
        key="seed-cnt-01",
        workspace_id=WS_CONTENT,
        creator=USR_CREATOR,
        source_type=SourceType.PUBLICATION,
        source_id="pub_yt_tutorial",
        title="YouTube short - tutorial series",
        description="Episode 1 of the product tutorial series.",
        reviewers=[USR_REVIEWER, USR_MANAGER],
    ),
    DemoRequest(
        key="seed-cnt-02",
        workspace_id=WS_CONTENT,
        creator=USR_CREATOR,
        source_type=SourceType.PUBLICATION,
        source_id="pub_landing_hero",
        title="Landing hero image",
        description="New hero visual for the product landing page.",
        reviewers=[USR_MANAGER],
        decision="approve",
        actor=USR_MANAGER,
        note="On brand - ship it.",
    ),
    DemoRequest(
        key="seed-cnt-03",
        workspace_id=WS_CONTENT,
        creator=USR_CREATOR,
        source_type=SourceType.SCENARIO,
        source_id="scn_onboarding",
        title="Onboarding flow scenario",
        description="Welcome sequence for first-time users.",
        reviewers=[USR_REVIEWER],
    ),
)


def _creator_auth(spec: DemoRequest) -> AuthContext:
    return AuthContext(spec.workspace_id, spec.creator, frozenset({READ, CREATE}))


def _actor_auth(spec: DemoRequest) -> AuthContext:
    actor = spec.actor or spec.creator
    return AuthContext(spec.workspace_id, actor, frozenset({READ, DECIDE, CANCEL}))


async def _apply_decision(service: ApprovalService, spec: DemoRequest, request_id: str) -> None:
    """Apply the demo decision, mapping the decision name to a service call."""
    auth = _actor_auth(spec)
    if spec.decision == "approve":
        await service.approve(auth, request_id, ApproveDecision(comment=spec.note))
    elif spec.decision == "reject":
        await service.reject(auth, request_id, RejectDecision(reason=spec.note or "n/a"))
    elif spec.decision == "cancel":
        await service.cancel(auth, request_id, CancelDecision(reason=spec.note or "n/a"))


async def _seed_one(service: ApprovalService, spec: DemoRequest) -> str:
    """Create (idempotently) one request and apply its decision if pending."""
    payload = CreateApprovalRequest(
        source_type=spec.source_type,
        source_id=spec.source_id,
        title=spec.title,
        description=spec.description,
        reviewer_user_ids=spec.reviewers,
    )
    entity = await service.create_request(_creator_auth(spec), payload, spec.key)
    if spec.decision and entity.status == ApprovalStatus.PENDING:
        await _apply_decision(service, spec, entity.id)
    return entity.status.value if not spec.decision else spec.decision


async def _reset(session: AsyncSession) -> None:
    """Delete demo-workspace data (events first for the FK)."""
    await session.execute(
        delete(ApprovalEvent).where(ApprovalEvent.workspace_id.in_(DEMO_WORKSPACES))
    )
    await session.execute(
        delete(ApprovalRequest).where(ApprovalRequest.workspace_id.in_(DEMO_WORKSPACES))
    )
    await session.commit()


async def run(reset: bool) -> None:
    """Load the demo dataset (optionally wiping demo data first)."""
    async with async_session_factory() as session:
        if reset:
            await _reset(session)
            print(f"Reset: cleared demo data for {', '.join(DEMO_WORKSPACES)}")
        repository = ApprovalRepository(session)
        service = ApprovalService(repository, OutboxEventPublisher(repository))
        for spec in DEMO_REQUESTS:
            outcome = await _seed_one(service, spec)
            print(f"  [{spec.workspace_id}] {spec.title} -> {outcome}")
    print(
        f"Seeded {len(DEMO_REQUESTS)} approval requests across "
        f"{len(DEMO_WORKSPACES)} workspaces."
    )


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Seed demo approval data.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing demo data before seeding.",
    )
    args = parser.parse_args()
    asyncio.run(run(args.reset))


if __name__ == "__main__":
    main()
