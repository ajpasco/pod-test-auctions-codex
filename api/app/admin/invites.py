from datetime import timedelta
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.invites import (
    INVALID_INVITE_EMAIL,
    invitation_email,
    issue_invitation,
)
from app.db.features import admin_action_private, admin_actions, notifications, users
from app.notify.outbox import invite_event_key
from app.settings import Settings

INVITE_LIMIT = 20
INVITE_WINDOW = timedelta(days=1)
INVITE_ACTION = "invite"


class InviteFailure(Enum):
    INVALID_EMAIL = INVALID_INVITE_EMAIL
    FORBIDDEN = "Administrator access required"
    LIMIT_REACHED = "You can send up to 20 invites in 24 hours. Try again later."
    CANCELLED = "This invitation could not be delivered. Send a new invite."


async def send_invitation(
    session: AsyncSession,
    settings: Settings,
    actor: UUID,
    address: str,
    request_id: UUID,
) -> InviteFailure | None:
    recipient = invitation_email(settings, address)
    if recipient is None:
        return InviteFailure.INVALID_EMAIL

    # Serialize the replay check and quota for this account across API replicas.
    # The lock also orders invitation creation against changes to admin access.
    conn = await session.connection()
    authorized = await conn.scalar(
        select(users.c.id)
        .where(
            users.c.id == actor,
            users.c.is_admin.is_(True),
            users.c.suspended_at.is_(None),
            users.c.email.is_not(None),
        )
        .with_for_update()
    )
    if authorized is None:
        return InviteFailure.FORBIDDEN

    event_key = f"admin-invite:{request_id}"
    replay = (
        await conn.execute(
            select(notifications.c.cancelled_at).where(
                notifications.c.user_id == actor,
                notifications.c.kind == INVITE_ACTION,
                notifications.c.event_key == invite_event_key(event_key, recipient),
            )
        )
    ).one_or_none()
    if replay is not None:
        return InviteFailure.CANCELLED if replay.cancelled_at is not None else None

    count = await conn.scalar(
        select(func.count())
        .select_from(admin_actions.join(admin_action_private))
        .where(
            admin_action_private.c.actor_id == actor,
            admin_actions.c.action == INVITE_ACTION,
            admin_actions.c.created_at > func.clock_timestamp() - INVITE_WINDOW,
        )
    )
    if count is not None and count >= INVITE_LIMIT:
        return InviteFailure.LIMIT_REACHED

    notice = await issue_invitation(conn, settings, actor, recipient, event_key)
    # Preserve the request reference so the private reader can match the
    # recipient-qualified event even after the mail signing key rotates.
    await conn.execute(
        notifications.update()
        .where(notifications.c.id == notice)
        .values(target_id=request_id)
    )
    audit_id = uuid4()
    await conn.execute(
        insert(admin_actions).values(
            id=audit_id,
            actor_ref=uuid4(),
            target_ref=notice,
            action=INVITE_ACTION,
            created_at=func.clock_timestamp(),
        )
    )
    await conn.execute(
        insert(admin_action_private).values(action_id=audit_id, actor_id=actor)
    )
    await session.commit()
    return None
