from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.login import normalized_email, password_hash
from app.accounts.registration import valid_mail_token
from app.db.features import reset_tokens, users
from app.notify.outbox import enqueue_account, token_hash
from app.settings import Settings

UNAVAILABLE = "Request a new reset link."
eligible = (
    users.c.suspended_at.is_(None),
    users.c.email.is_not(None),
    users.c.password_hash.is_not(None),
)
tokens = reset_tokens.c


async def request_reset(session: AsyncSession, settings: Settings, email: str) -> bool:
    if len(email) > 254:
        return False
    address = normalized_email(email.strip(), production=settings.production)
    if not address or len(address) > 254:
        return False
    async with session.begin():
        owner = await session.scalar(
            select(users.c.id)
            .where(*eligible, func.lower(func.btrim(users.c.email)) == address)
            .with_for_update()
        )
        if owner is not None:
            await enqueue_account(
                await session.connection(),
                settings,
                owner,
                "reset",
                str(uuid4()),
                func.clock_timestamp() + timedelta(hours=1),
            )
    return True


async def reset_owner(session: AsyncSession, token: str) -> UUID | None:
    if not valid_mail_token(token):
        return None
    owner: UUID | None = await session.scalar(
        select(users.c.id)
        .join(reset_tokens, tokens.user_id == users.c.id)
        .where(
            *eligible,
            tokens.token_hash == token_hash(token),
            tokens.used_at.is_(None),
            tokens.expires_at > func.clock_timestamp(),
        )
    )
    return owner


async def complete_reset(
    session: AsyncSession, token: str, password: str, repeat_password: str
) -> str | None:
    async with session.begin():
        owner = await reset_owner(session, token)
        if owner is None:
            return UNAVAILABLE
        if not 12 <= len(password) <= 128:
            return "Enter 12–128 characters."
        if password != repeat_password:
            return "Passwords must match."

        hashed = await run_in_threadpool(password_hash.hash, password)
        if not await session.scalar(
            select(users.c.id).where(users.c.id == owner, *eligible).with_for_update()
        ):
            return UNAVAILABLE
        # Recheck after hashing and waiting for any competing account change.
        used = await session.scalar(
            update(reset_tokens)
            .where(
                tokens.user_id == owner,
                tokens.token_hash == token_hash(token),
                tokens.used_at.is_(None),
                tokens.expires_at > func.clock_timestamp(),
            )
            .values(used_at=func.clock_timestamp())
            .returning(tokens.used_at)
        )
        if used is None:
            return UNAVAILABLE
        await session.execute(
            update(users).where(users.c.id == owner).values(password_hash=hashed)
        )
    return None
