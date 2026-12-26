"""Operator-only first administrator enrollment."""

import argparse
import asyncio
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

from app.accounts.invites import ENROLLMENT_ISSUER
from app.admin.invites import queue_audited_invitation
from app.db.engine import create_database
from app.db.features import admin_action_private, admin_actions, invites, users
from app.settings import ConfigurationError, Settings


class EnrollmentRefused(Exception):
    pass


async def enroll(conn: AsyncConnection, settings: Settings) -> str:
    # No administrator row exists to lock on the first run. Serialize all
    # invocations, even when operators have configured different mailboxes.
    await conn.execute(
        select(func.pg_advisory_xact_lock(func.hashtext("lotline:first-admin")))
    )
    if await conn.scalar(select(users.c.id).where(users.c.is_admin).limit(1)):
        raise EnrollmentRefused("An administrator already exists.")

    address = settings.admin_email.lower()
    member = (
        await conn.execute(
            select(users)
            .where(func.lower(func.btrim(users.c.email)) == address)
            .with_for_update()
        )
    ).one_or_none()
    issued = select(invites.c.token_hash).where(
        invites.c.invited_by == ENROLLMENT_ISSUER,
        func.lower(invites.c.email) == address,
    )
    if member is None:
        # A join may have committed since the member lookup.
        pending = issued.where(
            invites.c.used_at.is_not(None)
            | (invites.c.expires_at > func.clock_timestamp())
        )
        if await conn.scalar(pending):
            raise EnrollmentRefused(
                "Invitation pending. Join and confirm before rerunning."
            )
        await conn.execute(
            insert(users).values(id=ENROLLMENT_ISSUER).on_conflict_do_nothing()
        )
        await queue_audited_invitation(
            conn, settings, ENROLLMENT_ISSUER, settings.admin_email, uuid4()
        )
        return "Invitation queued. Rerun after joining and confirming the email."

    # Registration consumes the matching invitation atomically with account
    # creation. Erasure removes those invites before an email can be reused.
    if not await conn.scalar(issued.where(invites.c.used_at.is_not(None))):
        raise EnrollmentRefused(
            "This account did not join through operator enrollment."
        )
    if member.suspended_at or member.deletion_requested_at or not member.password_hash:
        raise EnrollmentRefused("This account is not active.")
    if member.confirmed_at is None:
        raise EnrollmentRefused("Confirm the email before rerunning.")

    await conn.execute(
        update(users).where(users.c.id == member.id).values(is_admin=True)
    )
    action = uuid4()
    await conn.execute(
        insert(admin_actions).values(
            id=action,
            actor_ref=uuid4(),
            target_ref=uuid4(),
            action="promote_first_admin",
            created_at=func.clock_timestamp(),
        )
    )
    await conn.execute(
        insert(admin_action_private).values(
            action_id=action, actor_id=ENROLLMENT_ISSUER, target_user_id=member.id
        )
    )
    return "First administrator promoted. Verify access and the audit log."


async def main() -> None:
    settings = Settings.load()
    database = create_database(settings)
    try:
        async with database.begin() as conn:
            message = await enroll(conn, settings)
        print(message)
    finally:
        await database.dispose()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        asyncio.run(main())
    except (ConfigurationError, EnrollmentRefused) as error:
        raise SystemExit(str(error)) from None
    except SQLAlchemyError:
        raise SystemExit(
            "Enrollment failed. Check the database and migrations."
        ) from None
