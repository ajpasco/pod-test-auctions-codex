"""Queue a fresh local invitation when the previous example is unusable."""

from uuid import UUID, uuid4

from sqlalchemy import String, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.accounts.invites import issue_invitation
from app.db.features import invites, notifications, users
from app.db.models import BaselineMail
from app.notify.outbox import account_token, token_hash
from app.settings import Settings

FIXTURE_EVENT_KEY = "local-mail-fixture"
FIXTURE_ISSUER = "mail-fixture-issuer@lotline.test"
FIXTURE_RECIPIENT = "lotline-mail-fixture@lotline.test"


async def seed(settings: Settings, database: AsyncEngine) -> UUID:
    settings.require_local()
    async with database.begin() as conn:
        # The upsert locks the fixture account until this transaction ends.
        issuer: UUID = (
            await conn.execute(
                insert(users)
                .values(id=uuid4(), email=FIXTURE_ISSUER)
                .on_conflict_do_update(
                    index_elements=[func.lower(func.btrim(users.c.email))],
                    set_={"email": FIXTURE_ISSUER},
                )
                .returning(users.c.id)
            )
        ).scalar_one()
        latest = (
            await conn.execute(
                select(
                    notifications.c.id,
                    notifications.c.cancelled_at,
                    notifications.c.sent_at,
                    BaselineMail.id.is_not(None).label("in_inbox"),
                )
                .outerjoin(
                    BaselineMail,
                    BaselineMail.id == notifications.c.id.cast(String),
                )
                .where(
                    notifications.c.user_id == issuer,
                    notifications.c.kind == "invite",
                )
                .order_by(notifications.c.created_at.desc(), notifications.c.id.desc())
                .limit(1)
            )
        ).one_or_none()
        if latest is not None and latest.cancelled_at is None:
            usable = await conn.scalar(
                select(invites.c.token_hash).where(
                    invites.c.token_hash
                    == token_hash(account_token(settings, "invite", latest.id)),
                    invites.c.invited_by == issuer,
                    invites.c.email == FIXTURE_RECIPIENT,
                    invites.c.used_at.is_(None),
                    invites.c.expires_at > func.clock_timestamp(),
                )
            )
            if usable and (latest.sent_at is None or latest.in_inbox):
                identifier: UUID = latest.id
                return identifier
        event_key = (
            FIXTURE_EVENT_KEY if latest is None else f"{FIXTURE_EVENT_KEY}:{uuid4()}"
        )
        return await issue_invitation(
            conn, settings, issuer, FIXTURE_RECIPIENT, event_key
        )
