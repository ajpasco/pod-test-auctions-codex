from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.accounts.sessions import Principal, issue_session
from app.db.features import confirmation_tokens, users
from app.notify.outbox import enqueue_account, token_hash
from app.settings import Settings

CONFIRM_LIFETIME = timedelta(hours=24)
CONFIRM_REQUIRED = "Confirm your email to bid or sell"
CONFIRM_UNAVAILABLE = "This confirmation link is unavailable."
tokens = confirmation_tokens.c


async def queue_confirmation(
    conn: AsyncConnection, settings: Settings, member_id: UUID
) -> None:
    await enqueue_account(
        conn,
        settings,
        member_id,
        "confirmation",
        str(uuid4()),
        func.clock_timestamp() + CONFIRM_LIFETIME,
    )


def eligible_member(member_id: UUID) -> tuple[ColumnElement[bool], ...]:
    return (
        users.c.id == member_id,
        users.c.suspended_at.is_(None),
        users.c.email.is_not(None),
        users.c.password_hash.is_not(None),
        users.c.confirmed_at.is_(None),
    )


async def confirmation_owner(
    session: AsyncSession, token: str, principal: Principal | None
) -> UUID | None:
    if len(token) != 64 or any(
        character not in "0123456789abcdef" for character in token
    ):
        return None
    member_id: UUID | None = await session.scalar(
        select(tokens.user_id).where(
            tokens.token_hash == token_hash(token),
            tokens.used_at.is_(None),
            tokens.expires_at > func.clock_timestamp(),
        )
    )
    if member_id is None or (principal is not None and principal.id != member_id):
        return None
    result: UUID | None = await session.scalar(
        select(users.c.id).where(*eligible_member(member_id))
    )
    return result


async def confirm(
    session: AsyncSession, token: str, principal: Principal | None
) -> tuple[bool, str | None]:
    # Resolving the current session may already have opened the transaction.
    member_id = await confirmation_owner(session, token, principal)
    if member_id is None:
        return False, None
    if not await session.scalar(
        select(users.c.id).where(*eligible_member(member_id)).with_for_update()
    ):
        return False, None

    consumed = await session.scalar(
        update(confirmation_tokens)
        .where(
            tokens.token_hash == token_hash(token),
            tokens.user_id == member_id,
            tokens.used_at.is_(None),
            tokens.expires_at > func.clock_timestamp(),
        )
        .values(used_at=func.clock_timestamp())
        .returning(tokens.used_at)
    )
    if consumed is None:
        return False, None
    await session.execute(
        update(users).where(users.c.id == member_id).values(confirmed_at=consumed)
    )
    raw = await issue_session(session, member_id) if principal is None else None
    await session.commit()
    return True, raw


async def resend(session: AsyncSession, settings: Settings, member_id: UUID) -> bool:
    if not await session.scalar(
        select(users.c.id).where(*eligible_member(member_id)).with_for_update()
    ):
        return False
    await session.execute(
        update(confirmation_tokens)
        .where(tokens.user_id == member_id, tokens.used_at.is_(None))
        .values(used_at=func.clock_timestamp())
    )
    await queue_confirmation(await session.connection(), settings, member_id)
    await session.commit()
    return True
