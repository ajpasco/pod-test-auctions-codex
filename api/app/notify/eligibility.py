from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from app.db.features import preferences, users
from app.notify.outbox import OPTIONAL_KINDS


async def recipient_email(conn: AsyncConnection, member: UUID, kind: str) -> str | None:
    recipient = select(users.c.email).where(
        users.c.id == member, users.c.suspended_at.is_(None)
    )
    if kind == "confirmation":
        recipient = recipient.where(users.c.confirmed_at.is_(None))
    if kind in OPTIONAL_KINDS:
        opted_out = select(preferences.c.user_id).where(
            preferences.c.user_id == member,
            preferences.c.kind == kind,
            preferences.c.enabled.is_(False),
        )
        recipient = recipient.where(~opted_out.exists())
    address: str | None = await conn.scalar(recipient)
    return address
