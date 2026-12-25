import argparse
import asyncio
import hashlib
import json
import secrets
from uuid import UUID, uuid4

from sqlalchemy import String, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.engine import create_database
from app.db.features import notifications, users
from app.db.models import BaselineAccount, BaselineMail, BaselineRecord, BaselineSession
from app.fixtures.admin_accounts import seed as seed_admin_accounts
from app.fixtures.bidding import seed as seed_bidding
from app.fixtures.catalog import seed as seed_catalog
from app.fixtures.invites import FIXTURE_ISSUER, FIXTURE_RECIPIENT
from app.fixtures.preferences import seed as seed_preferences
from app.fixtures.receipts import seed as seed_receipts
from app.fixtures.watches import seed as seed_watches
from app.settings import ConfigurationError, Settings

READER = "reader@lotline.test"


async def seed_local(
    settings: Settings, database: AsyncEngine, *, load_test: bool = False
) -> None:
    settings.require_local()
    if settings.admin_email == READER:
        raise ConfigurationError("ADMIN_EMAIL must differ from the sample reader")
    await seed_catalog(settings, database, load_test=load_test)
    await seed_watches(settings, database)
    await seed_preferences(settings, database)
    await seed_bidding(settings, database)
    await seed_receipts(settings, database)
    await seed_admin_accounts(settings, database)
    async with database.begin() as conn:
        for address, is_admin, title in (
            (settings.admin_email, True, "Sample admin record"),
            (READER, False, "Sample reader record"),
        ):
            account_id = await conn.scalar(
                insert(BaselineAccount)
                .values(id=uuid4(), email=address, is_admin=is_admin)
                .on_conflict_do_update(
                    index_elements=[BaselineAccount.email], set_={"is_admin": is_admin}
                )
                .returning(BaselineAccount.id)
            )
            await conn.execute(
                insert(BaselineRecord)
                .values(id=uuid4(), owner_id=account_id, title=title)
                .on_conflict_do_nothing(index_elements=[BaselineRecord.owner_id])
            )
        await conn.execute(
            insert(BaselineMail)
            .values(
                id="welcome",
                recipient=settings.admin_email,
                subject="Lotline sample message",
                body="The isolated developer inbox is ready.",
            )
            .on_conflict_do_update(
                index_elements=[BaselineMail.id],
                set_={"recipient": settings.admin_email},
            )
        )


async def inspect_mail(
    settings: Settings, database: AsyncEngine
) -> list[dict[str, str]]:
    settings.require_local()
    async with database.connect() as conn:
        rows = await conn.execute(
            select(
                BaselineMail.recipient,
                BaselineMail.subject,
                BaselineMail.body,
                BaselineMail.html_body,
                (users.c.email == FIXTURE_ISSUER).label("is_fixture"),
            )
            .outerjoin(
                notifications,
                (BaselineMail.id == notifications.c.id.cast(String))
                & (notifications.c.kind == "invite")
                & (BaselineMail.recipient == FIXTURE_RECIPIENT),
            )
            .outerjoin(users, users.c.id == notifications.c.user_id)
            .order_by(BaselineMail.id)
        )
        messages = []
        for row in rows:
            message = {
                "recipient": row.recipient,
                "subject": row.subject,
                "body": row.body,
            }
            if row.html_body is not None:
                message["html_body"] = row.html_body
            if row.is_fixture:
                message["label"] = "Lotline mail fixture"
            messages.append(message)
        return messages


async def issue_session(settings: Settings, database: AsyncEngine, address: str) -> str:
    settings.require_local()
    raw = secrets.token_urlsafe(32)
    async with database.begin() as conn:
        account_id: UUID | None = await conn.scalar(
            select(BaselineAccount.id).where(BaselineAccount.email == address)
        )
        if account_id is None:
            raise ConfigurationError("Run the local seed before issuing a session")
        await conn.execute(
            insert(BaselineSession).values(
                token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                account_id=account_id,
                expires_at=func.now() + text("interval '30 days'"),
            )
        )
    return raw


async def run(args: argparse.Namespace) -> None:
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        if args.mail:
            print(json.dumps(await inspect_mail(settings, database), indent=2))
        elif args.session is not None:
            address = args.session or settings.admin_email
            print(await issue_session(settings, database, address))
        else:
            await seed_local(settings, database, load_test=args.load_test)
    finally:
        await database.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--load-test", action="store_true")
    modes.add_argument("--mail", action="store_true")
    modes.add_argument("--session", nargs="?", const="")
    try:
        asyncio.run(run(parser.parse_args()))
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
