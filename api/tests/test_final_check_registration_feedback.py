# ruff: noqa: F811 - pytest injects the imported setup fixture
import asyncio
import json
import sys
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, insert, select

from app.db.engine import create_database
from app.db.features import users
from app.db.models import BaselineAccount, BaselineMail, BaselineRecord
from app.settings import Settings
from tests.test_join import (
    UNAVAILABLE,
    client_for,
    csrf,
    invite,
    notice_for,
    setup,  # noqa: F401
)


@pytest.mark.parametrize(
    ("email", "message"),
    [
        ("other@example.test", "Enter the email address on your invite."),
        ("bad@", "Enter a valid email address."),
    ],
)
async def test_join_field_feedback_is_safe_and_retryable(setup, email, message):
    payload = await invite(setup)
    async with client_for(setup) as client:
        await csrf(client)
        client.headers["X-Field-Errors"] = "true"
        invalid = {
            **payload,
            "display_name": "D!",
            "email": email,
            "password": "sample",
            "repeat_password": "other",
        }
        response = await client.post("/api/join", json=invalid)
        assert response.status_code == 422
        assert response.json() == {
            "detail": {
                "display_name": "Enter 2–30 letters, numbers or spaces.",
                "email": message,
                "password": "Enter 12–128 characters.",
                "repeat_password": "Passwords must match.",
            }
        }
        assert "set-cookie" not in response.headers
        assert not await notice_for(setup[1], payload["email"])
        assert (await client.post("/api/join", json=payload)).status_code == 204
        assert len(await notice_for(setup[1], payload["email"])) == 1
        used = await client.post("/api/join", json=invalid)
        assert used.status_code == 410
        assert used.json() == {"detail": UNAVAILABLE}


async def browser_fixture(action: str, issuer: UUID) -> None:
    """Isolate one local invitation and its optional owner-scoped example."""
    settings = Settings.load()
    settings.require_local()
    engine = create_database(settings)
    email = f"join-{issuer.hex[:16]}@lotline.test"
    try:
        async with engine.begin() as conn:
            if action == "invite":
                await conn.execute(insert(users).values(id=issuer))
            elif action == "record":
                owner = (
                    await conn.execute(select(users.c.id).where(users.c.email == email))
                ).scalar_one()
                await conn.execute(
                    insert(BaselineAccount).values(
                        id=owner, email=email, is_admin=False
                    )
                )
                await conn.execute(
                    insert(BaselineRecord).values(
                        id=uuid4(), owner_id=owner, title="Member sample record"
                    )
                )
            elif action == "cleanup":
                owner_id = select(BaselineAccount.id).where(
                    BaselineAccount.email == email
                )
                await conn.execute(
                    delete(BaselineRecord).where(BaselineRecord.owner_id.in_(owner_id))
                )
                await conn.execute(
                    delete(BaselineAccount).where(BaselineAccount.email == email)
                )
                await conn.execute(
                    delete(BaselineMail).where(BaselineMail.recipient == email)
                )
                await conn.execute(
                    delete(users).where(
                        (users.c.id == issuer) | (users.c.email == email)
                    )
                )
        if action == "invite":
            print(json.dumps(await invite((settings, engine, issuer, []), email)))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(browser_fixture(sys.argv[1], UUID(sys.argv[2])))
