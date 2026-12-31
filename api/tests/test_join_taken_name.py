# ruff: noqa: F811 - pytest injects the imported setup fixture
import pytest
from sqlalchemy import update

from app.db.features import users
from tests.test_join import (
    UNAVAILABLE,
    client_for,
    csrf,
    invite,
    notice_for,
    setup,  # noqa: F401
)


@pytest.mark.parametrize(
    ("changes", "messages"),
    [
        (
            {"password": "short", "repeat_password": "other"},
            {
                "password": "Enter 12–128 characters.",
                "repeat_password": "Passwords must match.",
            },
        ),
        ({"email": "bad@"}, {"email": "Enter a valid email address."}),
        (
            {"email": "other@example.test"},
            {"email": "Enter the email address on your invite."},
        ),
        (
            {"repeat_password": "different"},
            {"repeat_password": "Passwords must match."},
        ),
    ],
)
async def test_taken_name_appears_with_other_join_errors(setup, changes, messages):
    _, engine, issuer, _ = setup
    taken = f"River {issuer.hex[:12]}"
    async with engine.begin() as conn:
        await conn.execute(
            update(users).where(users.c.id == issuer).values(display_name=taken)
        )
    payload = await invite(setup)
    invalid = {**payload, **changes, "display_name": f" {taken.upper()} "}
    async with client_for(setup) as client:
        await csrf(client)
        client.headers["X-Field-Errors"] = "true"
        response = await client.post("/api/join", json=invalid)
        assert response.status_code == 422
        assert response.json() == {
            "detail": {"display_name": "This name is already taken.", **messages}
        }
        assert "set-cookie" not in response.headers
        assert not await notice_for(engine, payload["email"])

        corrected = await client.post("/api/join", json={**payload, **changes})
        assert corrected.status_code == 422
        assert corrected.json() == {"detail": messages}
        assert (await client.post("/api/join", json=payload)).status_code == 204
        used = await client.post("/api/join", json=invalid)
        assert used.status_code == 410
        assert used.json() == {"detail": UNAVAILABLE}
