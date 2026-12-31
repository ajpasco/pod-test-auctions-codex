import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.accounts.confirmation import queue_confirmation
from app.accounts.login import normalized_email, password_hash
from app.accounts.sessions import issue_session
from app.db.features import invites, users
from app.notify.outbox import token_hash
from app.settings import Settings

MAIL_TOKEN = re.compile(r"[a-f0-9]{64}")


class RegistrationFailure(Enum):
    INVITE = (410, "This invite is unavailable. Ask an admin for a new one.")
    NAME = (422, "Enter 2–30 letters, numbers or spaces.")
    EMAIL = (422, "Enter a valid email address.")
    ADDRESS = (422, "Enter the email address on your invite.")
    PASSWORD = (422, "Enter 12–128 characters.")
    REPEAT = (422, "Passwords must match.")
    DUPLICATE_NAME = (409, "This name is already taken.")
    UNAVAILABLE_EMAIL = (409, "Try signing in or ask an admin for a new invite.")


@dataclass(frozen=True)
class Invitation:
    email: str
    expires_at: datetime


def valid_mail_token(token: str) -> bool:
    return MAIL_TOKEN.fullmatch(token) is not None


async def read_invitation(session: AsyncSession, token: str) -> Invitation | None:
    if not valid_mail_token(token):
        return None
    row = (
        await session.execute(
            select(invites.c.email, invites.c.expires_at).where(
                invites.c.token_hash == token_hash(token),
                invites.c.used_at.is_(None),
                invites.c.expires_at > func.clock_timestamp(),
            )
        )
    ).one_or_none()
    return Invitation(row.email, row.expires_at) if row else None


async def register(
    session: AsyncSession,
    settings: Settings,
    *,
    token: str,
    display_name: str,
    email: str,
    password: str,
    repeat_password: str,
) -> str | RegistrationFailure | dict[str, RegistrationFailure]:
    if not valid_mail_token(token):
        return RegistrationFailure.INVITE
    errors: dict[str, RegistrationFailure] = {}
    if not (
        2 <= len(display_name) <= 30
        and display_name.strip()
        and all(character.isalnum() or character == " " for character in display_name)
    ):
        errors["display_name"] = RegistrationFailure.NAME
    address = normalized_email(email.strip(), production=settings.production)
    if not address or len(address) > 254:
        errors["email"] = RegistrationFailure.EMAIL
    if not 12 <= len(password) <= 128:
        errors["password"] = RegistrationFailure.PASSWORD
    if password != repeat_password:
        errors["repeat_password"] = RegistrationFailure.REPEAT
    elif "password" in errors:
        errors["repeat_password"] = RegistrationFailure.PASSWORD

    invitation = invites.c.token_hash == token_hash(token)
    async with session.begin():
        invite = (
            await session.execute(select(invites).where(invitation).with_for_update())
        ).one_or_none()
        now = await session.scalar(select(func.clock_timestamp()))
        if invite is None or invite.used_at is not None or invite.expires_at <= now:
            return RegistrationFailure.INVITE
        if (
            "email" not in errors
            and normalized_email(invite.email, production=settings.production)
            != address
        ):
            errors["email"] = RegistrationFailure.ADDRESS
        if errors:
            # This submission won't reach the insert that normally checks uniqueness.
            if "display_name" not in errors:
                taken = select(users.c.id).where(
                    func.lower(func.btrim(users.c.display_name))
                    == func.lower(func.btrim(display_name))
                )
                if await session.scalar(select(taken.exists())):
                    errors["display_name"] = RegistrationFailure.DUPLICATE_NAME
            return errors

        hashed = await run_in_threadpool(password_hash.hash, password)
        existing_address = func.lower(func.btrim(users.c.email)) == address
        member_id = await session.scalar(
            insert(users)
            .values(
                id=uuid4(),
                email=address,
                display_name=display_name,
                password_hash=hashed,
            )
            .on_conflict_do_nothing()
            .returning(users.c.id)
        )
        if member_id is None:
            if await session.scalar(select(users.c.id).where(existing_address)):
                return RegistrationFailure.UNAVAILABLE_EMAIL
            return RegistrationFailure.DUPLICATE_NAME

        await session.execute(update(invites).where(invitation).values(used_at=now))
        await queue_confirmation(await session.connection(), settings, member_id)
        return await issue_session(session, member_id)
