import hmac
import secrets
from datetime import timedelta
from enum import Enum

from email_validator import EmailNotValidError, validate_email
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.sessions import SUSPENDED, issue_session
from app.db.features import rate_limits, users
from app.errors import SAFE_FAILURE

INVALID_CREDENTIALS = "Email or password is incorrect."
LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_FAILURE = "sign-in-failure"
LOGIN_PAUSE = "sign-in-pause"
password_hash = PasswordHash.recommended()
_DUMMY_HASH = password_hash.hash(secrets.token_urlsafe(32))


class LoginFailure(Enum):
    INCORRECT = INVALID_CREDENTIALS
    PAUSED = "Try signing in again in 15 minutes."
    SUSPENDED = SUSPENDED
    UNAVAILABLE = SAFE_FAILURE


def normalized_email(value: str, *, production: bool) -> str | None:
    try:
        return validate_email(
            value, check_deliverability=False, test_environment=not production
        ).normalized.lower()
    except EmailNotValidError:
        return None


async def authenticate(
    session: AsyncSession, email: str, password: str, *, rate_secret: str
) -> str | LoginFailure:
    key = hmac.digest(rate_secret.encode(), f"sign-in:{email}".encode(), "sha256")
    lock = int.from_bytes(key[:8], "big", signed=True)
    address_key = rate_limits.c.key == key.hex()
    failures = address_key & (rate_limits.c.kind == LOGIN_FAILURE)
    pause = address_key & (rate_limits.c.kind == LOGIN_PAUSE)

    async with session.begin():
        # This lock also covers unknown addresses and spans every API process.
        await session.execute(select(func.pg_advisory_xact_lock(lock)))
        started_at = (
            await session.execute(select(func.clock_timestamp()))
        ).scalar_one()
        await session.execute(
            delete(rate_limits).where(
                failures | pause,
                rate_limits.c.window_start <= started_at - LOGIN_WINDOW,
            )
        )
        if await session.scalar(select(rate_limits.c.count).where(pause)):
            return LoginFailure.PAUSED
        count = (
            await session.execute(
                select(func.coalesce(func.sum(rate_limits.c.count), 0)).where(failures)
            )
        ).scalar_one()

        member = (
            await session.execute(
                select(users.c.id, users.c.password_hash, users.c.suspended_at)
                .where(func.lower(func.btrim(users.c.email)) == email)
                .with_for_update()
            )
        ).one_or_none()
        stored = member.password_hash if member is not None else None
        try:
            verified = await run_in_threadpool(
                password_hash.verify, password, stored or _DUMMY_HASH
            )
        except HashVerificationError, UnknownHashError:
            return LoginFailure.UNAVAILABLE
        if not stored or not verified or member is None:
            await session.execute(
                insert(rate_limits)
                .values(
                    kind=LOGIN_PAUSE if count >= 4 else LOGIN_FAILURE,
                    key=key.hex(),
                    window_start=func.clock_timestamp() if count >= 4 else started_at,
                    count=1,
                )
                .on_conflict_do_update(
                    index_elements=[
                        rate_limits.c.kind,
                        rate_limits.c.key,
                        rate_limits.c.window_start,
                    ],
                    set_={"count": rate_limits.c.count + 1},
                )
            )
            return LoginFailure.INCORRECT
        if member.suspended_at is not None:
            return LoginFailure.SUSPENDED
        return await issue_session(session, member.id)
