from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.invites import ENROLLMENT_ISSUER
from app.db.features import (
    admin_action_private,
    admin_actions,
    auctions,
    invites,
    notifications,
    users,
)
from app.notify.outbox import account_token, invite_event_key, token_hash
from app.settings import Settings


class AuditAction(BaseModel):
    id: UUID
    action: str
    actor: str
    target: str
    occurred_at: datetime
    reason: str | None


async def history(
    session: AsyncSession, settings: Settings, *, links: bool = False
) -> list[AuditAction]:
    actor = users.alias("actor")
    target = users.alias("target")
    private = admin_action_private.c
    a = admin_actions.c
    n = notifications.c
    rows = (
        await session.execute(
            select(
                admin_actions,
                func.coalesce(actor.c.display_name, actor.c.email).label("actor"),
                func.coalesce(target.c.display_name, target.c.email).label("target"),
                auctions.c.lot_number,
                auctions.c.id.label("auction_id"),
                auctions.c.status,
                private.reason,
                private.actor_id,
                n.created_at.label("queued_at"),
                n.event_key,
                n.target_id,
            )
            .outerjoin(admin_action_private, private.action_id == a.id)
            .outerjoin(
                auctions,
                (a.action == "remove_listing")
                & (a.target_ref == auctions.c.listing_id),
            )
            .outerjoin(actor, actor.c.id == private.actor_id)
            .outerjoin(target, target.c.id == private.target_user_id)
            .outerjoin(
                notifications,
                (n.id == a.target_ref)
                & (n.kind == "invite")
                & (n.user_id == private.actor_id),
            )
            .order_by(a.created_at.desc(), a.id.desc())
        )
    ).all()
    issuers = {row.actor_id for row in rows if row.event_key}
    recipients: dict[UUID, dict[str, str]] = {}
    legacy: dict[tuple[UUID, datetime], set[str]] = {}
    if issuers:
        i = invites.c
        for invite in await session.execute(
            select(i.invited_by, i.token_hash, i.email, i.created_at).where(
                i.invited_by.in_(issuers)
            )
        ):
            legacy.setdefault((invite.invited_by, invite.created_at), set()).add(
                invite.email
            )
            recipients.setdefault(invite.invited_by, {})[invite.token_hash] = (
                invite.email
            )
    actions = []
    for row in rows:
        label = f"Lot {row.lot_number}" if row.lot_number is not None else row.target
        # Only the removal join can resolve a lot. Keep the default audit
        # label and the immutable action ID independent of its public record.
        if links and row.status == "cancelled":
            label = f"{label} · /verify/lots/{row.auction_id}"
        if row.action == "invite" and row.event_key:
            addresses = recipients.get(row.actor_id, {})
            if row.target_id:
                key = f"admin-invite:{row.target_id}"
                label = next(
                    (
                        email
                        for email in addresses.values()
                        if invite_event_key(key, email) == row.event_key
                    ),
                    None,
                )
            else:
                # Older notifications predate the request reference.
                label = addresses.get(
                    token_hash(account_token(settings, "invite", row.target_ref))
                )
                # Both rows default to PostgreSQL now() in the same transaction.
                # After key rotation never guess between colliding recipients.
                matches = legacy.get((row.actor_id, row.queued_at))
                if not label and matches and len(matches) == 1:
                    label = next(iter(matches))
        actions.append(
            AuditAction(
                id=row.id,
                action=row.action,
                actor="Enrollment operator"
                if row.actor_id == ENROLLMENT_ISSUER
                else row.actor or str(row.actor_ref),
                target=label or str(row.target_ref),
                occurred_at=row.created_at,
                reason=row.reason,
            )
        )
    return actions
