import hashlib
import re
import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from fastapi import Response
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import sessions, users
from app.db.models import BaselineAccount, BaselineSession

SESSION_COOKIE = "lotline_session"
SESSION_LIFETIME = timedelta(days=30)
SUSPENDED = "This account is suspended."
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


@dataclass(frozen=True)
class Principal:
    id: UUID
    token_hash: str
    is_admin: bool
    suspended: bool = False
    baseline: bool = False
    confirmed: bool = False
    email: str | None = None


def session_response(raw: str | None = None) -> Response:
    response = Response(status_code=204)
    if raw is not None:
        response.set_cookie(
            SESSION_COOKIE,
            raw,
            max_age=int(SESSION_LIFETIME.total_seconds()),
            secure=True,
            httponly=True,
            samesite="lax",
        )
    return response


def valid_token(raw: str) -> bool:
    return _TOKEN.fullmatch(raw) is not None


def token_hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def issue_session(session: AsyncSession, user_id: UUID) -> str:
    raw = secrets.token_urlsafe(32)
    issued_at = func.statement_timestamp()
    await session.execute(
        insert(sessions).values(
            token_hash=token_hash(raw),
            user_id=user_id,
            created_at=issued_at,
            expires_at=issued_at + SESSION_LIFETIME,
        )
    )
    return raw


async def find_session(
    session: AsyncSession, raw: str, *, allow_baseline: bool, lock_user: bool = False
) -> Principal | None:
    if not valid_token(raw):
        return None
    digest = token_hash(raw)
    statement = (
        select(
            users.c.id,
            users.c.is_admin,
            users.c.suspended_at,
            users.c.confirmed_at,
            users.c.email,
        )
        .join(sessions, sessions.c.user_id == users.c.id)
        .where(
            sessions.c.token_hash == digest,
            sessions.c.revoked_at.is_(None),
            sessions.c.expires_at > func.clock_timestamp(),
            users.c.email.is_not(None),
            users.c.password_hash.is_not(None),
        )
    )
    # Serialize protected writes against suspension and recheck after a wait.
    if lock_user:
        # FOR NO KEY UPDATE lets outbid notifications reference a waiting bidder.
        statement = statement.with_for_update(of=users, key_share=True)
    member = (await session.execute(statement)).one_or_none()
    if member is not None:
        return Principal(
            member.id,
            digest,
            member.is_admin,
            member.suspended_at is not None,
            confirmed=member.confirmed_at is not None,
            email=member.email,
        )
    if not allow_baseline:
        return None

    # Local worked-example cookies predate the feature tables.
    baseline = (
        await session.execute(
            select(BaselineAccount.id, BaselineAccount.is_admin)
            .join(BaselineSession, BaselineSession.account_id == BaselineAccount.id)
            .where(
                BaselineSession.token_hash == digest,
                BaselineSession.expires_at > func.clock_timestamp(),
            )
        )
    ).one_or_none()
    if baseline is None:
        return None
    return Principal(
        baseline.id, digest, baseline.is_admin, baseline=True, confirmed=True
    )


async def revoke_session(session: AsyncSession, principal: Principal) -> None:
    if principal.baseline:
        await session.execute(
            delete(BaselineSession).where(
                BaselineSession.token_hash == principal.token_hash
            )
        )
    else:
        await session.execute(
            update(sessions)
            .where(
                sessions.c.token_hash == principal.token_hash,
                sessions.c.user_id == principal.id,
                sessions.c.revoked_at.is_(None),
            )
            .values(revoked_at=func.clock_timestamp())
        )
    await session.commit()
