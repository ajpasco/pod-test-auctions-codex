from uuid import uuid4

import pytest
from test_admin_cancellation import PUBLIC, remove
from test_bidding import create_account, sale, submit
from test_first_admin import fresh
from test_invites import ENDPOINT, client_for, csrf, submission

from app.db import features as db

__all__ = ["create_account", "fresh", "sale"]
LINKS = {"X-Audit-Links": "true"}
FIELDS = {"id", "action", "actor", "target", "occurred_at", "reason"}


@pytest.fixture
def database(fresh):
    return fresh[1]


async def test_private_removal_points_to_auction_not_listing(
    fresh, database, sale, create_account
):
    listing, _, member = sale
    actor, admin = await create_account(admin=True)
    _, bidder = await create_account(admin=False)
    auction = uuid4()
    async with database.begin() as conn:
        number = await conn.scalar(
            db.auctions.update()
            .where(db.auctions.c.listing_id == listing)
            .values(id=auction)
            .returning(db.auctions.c.lot_number)
        )
    assert (await submit(database, auction, bidder, 14238)).is_success
    reason = "Private evidence of a description mismatch"
    assert (await remove(database, admin, listing, reason)).status_code == 204
    async with client_for(database, fresh[0], admin) as client:
        (row,) = (await client.get("/api/admin/audit")).json()
        assert row["action"] == "remove_listing"
        assert row["target"] == f"Lot {number}"
        assert row["actor"] == actor.hex[:30] and row["reason"] == reason
        assert set(row) == FIELDS
        (linked,) = (await client.get("/api/admin/audit", headers=LINKS)).json()
        assert linked == {**row, "target": f"Lot {number} · /verify/lots/{auction}"}
    for token, expected in ((None, 401), (member, 403)):
        async with client_for(database, fresh[0], token) as client:
            assert (await client.get("/api/admin/audit")).status_code == expected
            denied = await client.get("/api/admin/audit", headers=LINKS)
            assert denied.status_code == expected
            public = await client.get(f"/api/verify/lots/{auction}")
            assert public.status_code == 200
            assert public.json()["entries"][-1]["message"] == PUBLIC
            for secret in (reason, actor.hex[:30], "maximum_cents", "salt"):
                assert secret not in public.text


async def test_unrelated_invite_has_no_cancellation(fresh, database, create_account):
    actor, admin = await create_account(admin=True)
    invite = submission("member@lotline.test")
    async with client_for(database, fresh[0], admin) as client:
        await csrf(client)
        assert (await client.post(ENDPOINT, json=invite)).status_code == 204
        (row,) = (await client.get("/api/admin/audit")).json()
        assert row["action"] == "invite"
        assert row["target"] == invite["email"]
        assert row["actor"] == actor.hex[:30] and row["reason"] is None
        assert set(row) == FIELDS
        (linked,) = (await client.get("/api/admin/audit", headers=LINKS)).json()
        assert linked == row
