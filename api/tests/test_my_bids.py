from datetime import timedelta

from sqlalchemy import func
from test_bidding import create_account, database, sale, submit
from test_closing import cutoff
from test_invites import client_for

from app.auctions.jobs import close_due_auction
from app.db.features import sessions
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]
PATH = "/api/my-bids"


async def test_personal_positions_through_raises_and_close(
    database, sale, create_account
):
    key, _, seller = sale
    _, first = await create_account(admin=False)
    _, second = await create_account(admin=False)
    settings = Settings.load()

    async def check(token, position):
        async with client_for(database, settings, token) as client:
            response = await client.get(PATH)
            assert response.status_code == 200
            assert "no-store" in response.headers["cache-control"]
            assert response.json() == [
                {"auction_id": str(key), "title": "Test lamp", "position": position}
            ]

    for token, maximum in [(first, 13001), (first, 16123), (second, 16123)]:
        assert (await submit(database, key, token, maximum)).is_success
    await check(first, "Leading")
    await check(second, "Outbid")
    assert (await submit(database, key, second, 19023)).is_success
    await check(first, "Outbid")
    await check(second, "Leading")
    await cutoff(database, key)
    assert await close_due_auction(database, settings.seal_key, key)
    await check(first, "Lost")
    await check(second, "Won")
    async with client_for(database, settings, seller) as client:
        assert (await client.get(PATH)).json() == []


async def test_other_member_and_expired_session(database, sale, create_account):
    key, _, _ = sale
    user, bidder = await create_account(admin=False)
    _, stranger = await create_account(admin=False)
    assert (await submit(database, key, bidder, 17893)).is_success
    settings = Settings.load()
    async with client_for(database, settings, stranger) as client:
        response = await client.get(PATH, params={"user_id": str(user)})
        assert response.status_code == 200
        assert response.json() == []
    async with database.begin() as conn:
        await conn.execute(
            sessions.update()
            .where(sessions.c.user_id == user)
            .values(
                created_at=func.now() - timedelta(days=31),
                expires_at=func.now() - timedelta(days=1),
            )
        )
    for token in (bidder, None):
        async with client_for(database, settings, token) as client:
            response = await client.get(PATH)
            assert response.status_code == 401
            assert response.json() == {"detail": "Sign in required"}
