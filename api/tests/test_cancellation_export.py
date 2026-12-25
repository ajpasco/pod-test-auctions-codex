from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_admin_cancellation import remove
from test_bidding import create_account, database, sale, submit
from test_invites import client_for

from app.db.features import auctions, published_fingerprints
from app.log.entries import opening
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]


async def test_cancellation_export_survives_unavailable_publication(
    database, sale, create_account, monkeypatch
):
    key, seller, _ = sale
    admin, token = await create_account(admin=True)
    bidder, member = await create_account(admin=False)
    async with AsyncSession(database) as session, session.begin():
        row = (
            await session.execute(
                select(auctions).where(auctions.c.id == key).with_for_update()
            )
        ).one()
        await opening(
            session,
            key,
            row.starts_at,
            "Test lamp",
            10000,
            row.starts_at,
            row.ends_at,
            0,
        )
    assert (await submit(database, key, member, 19123)).is_success
    reason = f"Private decision about {bidder}@lotline.test"
    assert (await remove(database, token, key, reason)).status_code == 204

    monkeypatch.delenv("FINGERPRINT_REPO", raising=False)
    path = f"/api/verify/lots/{key}"
    async with client_for(database, Settings.load()) as client:
        assert (await client.get(path + "/publication")).json()["status"] == "pending"
        before = (await client.get(path)).json()
        async with database.begin() as conn:
            await conn.execute(
                published_fingerprints.update()
                .where(published_fingerprints.c.auction_id == key)
                .values(commit_sha="a" * 40)
            )
        assert (await client.get(path + "/publication")).json() == {
            "status": "unavailable",
            "url": None,
        }
        response = await client.get(path)
        download = await client.get(f"/api/auctions/{key}/log")
        assert response.json() == download.json() == before
        entries = before["entries"]
        assert [e["kind"] for e in entries] == [
            "opening",
            "bid",
            "extension",
            "cancelled",
        ]
        assert entries[1]["bidder_number"] == 1 and len(entries[1]["seal"]) == 64
        assert entries[-1]["message"] == "Listing removed by an administrator"
        assert entries[-1]["fingerprint"] == before["fingerprint"]
        for private in (
            "maximum",
            "salt",
            "winner",
            "final_price",
            "Private decision",
            "@",
            ":19123,",
        ):
            assert private not in response.text
        for user in (seller, bidder, admin):
            assert str(user) not in response.text and user.hex[:30] not in response.text
