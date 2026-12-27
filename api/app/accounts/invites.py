from datetime import timedelta
from uuid import NIL, UUID

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncConnection

from app.notify.outbox import enqueue_account
from app.settings import ConfigurationError, Settings, email

# Both invitation and outbox rows require an issuer. Reserve the nil UUID
# for the operator, with no email, password, session or administrator rights.
ENROLLMENT_ISSUER = NIL
INVITE_LIFETIME = timedelta(days=7)
INVALID_INVITE_EMAIL = "Enter a valid email address."


def invitation_email(settings: Settings, address: str) -> str | None:
    try:
        return email(address, "invite address", production=settings.production)
    except ConfigurationError:
        return None


async def issue_invitation(
    conn: AsyncConnection,
    settings: Settings,
    actor: UUID,
    address: str,
    event_key: str,
) -> UUID:
    return await enqueue_account(
        conn,
        settings,
        actor,
        "invite",
        event_key,
        func.clock_timestamp() + INVITE_LIFETIME,
        invite_email=address,
    )
