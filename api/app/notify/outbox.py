"""Transaction-scoped producer entry points for mail."""

import hmac
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql.elements import ColumnElement

from app.db.features import confirmation_tokens, invites, notifications, reset_tokens
from app.settings import Settings, email

ACCOUNT_TOKENS = {
    "invite": invites,
    "confirmation": confirmation_tokens,
    "reset": reset_tokens,
}
REQUIRED_KINDS = {"won", "sold", "listing_removed"}
OPTIONAL_KINDS = {"outbid", "ending", "lost", "unsold", "payment_received", "unpaid"}


def account_token(settings: Settings, kind: str, identifier: UUID) -> str:
    # Derive a purpose-bound code for the worker to render. The account tables
    # persist only its hash and retain the authority to expire or consume it.
    return hmac.digest(
        settings.csrf_secret.encode(),
        b"lotline:account-mail:v1:" + kind.encode() + b":" + identifier.bytes,
        "sha256",
    ).hex()


def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def invite_event_key(event_key: str, recipient: str) -> str:
    return sha256(event_key.encode() + b"\x00" + recipient.lower().encode()).hexdigest()


async def _enqueue(
    conn: AsyncConnection,
    user_id: UUID,
    kind: str,
    event_key: str,
    target_id: UUID | None,
) -> tuple[UUID, bool]:
    identifier: UUID | None = await conn.scalar(
        insert(notifications)
        .values(
            id=uuid4(),
            user_id=user_id,
            kind=kind,
            event_key=event_key,
            target_id=target_id,
        )
        .on_conflict_do_nothing(constraint="uq_notifications_event")
        .returning(notifications.c.id)
    )
    if identifier is not None:
        return identifier, True
    existing = (
        await conn.execute(
            select(notifications.c.id, notifications.c.target_id).where(
                notifications.c.user_id == user_id,
                notifications.c.kind == kind,
                notifications.c.event_key == event_key,
            )
        )
    ).one()
    if existing.target_id != target_id:
        raise ValueError("Mail event already belongs to another destination")
    return existing.id, False


async def enqueue_auction(
    conn: AsyncConnection, user_id: UUID, kind: str, event_key: str, target_id: UUID
) -> UUID:
    """Queue inside the producer's transaction. The target is a lot or order ID."""
    if kind not in REQUIRED_KINDS | OPTIONAL_KINDS:
        raise ValueError("Unknown auction notification kind")
    identifier, _ = await _enqueue(conn, user_id, kind, event_key, target_id)
    return identifier


async def enqueue_account(
    conn: AsyncConnection,
    settings: Settings,
    user_id: UUID,
    kind: str,
    event_key: str,
    expires_at: datetime | ColumnElement[datetime],
    *,
    invite_email: str | None = None,
) -> UUID:
    """Queue an account link and issue its single-use record in the same transaction.

    An invite belongs to the issuing user and its event identifies one invitation.
    The invite record supplies the recipient address. Other actions belong to the
    account receiving the email.
    """
    if kind not in ACCOUNT_TOKENS or (kind == "invite") != (invite_email is not None):
        raise ValueError("Invalid account notification")
    if invite_email is not None:
        invite_email = email(
            invite_email, "invite address", production=settings.production
        )
        # An invitation may target an address with no users row. Keep the address
        # in the invite and qualify its outbox event key by that recipient.
        event_key = invite_event_key(event_key, invite_email)
    identifier, created = await _enqueue(conn, user_id, kind, event_key, None)
    if created:
        owner = (
            {"invited_by": user_id, "email": invite_email}
            if kind == "invite"
            else {"user_id": user_id}
        )
        await conn.execute(
            insert(ACCOUNT_TOKENS[kind]).values(
                token_hash=token_hash(account_token(settings, kind, identifier)),
                expires_at=expires_at,
                **owner,
            )
        )
    return identifier
