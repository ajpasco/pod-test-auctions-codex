import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from test_bidding import create_account, database, sale, submit
from test_closing import delivered
from test_invites import client_for, csrf
from test_receipts import sealed

from app.auctions import closing, jobs
from app.db import features as d
from app.db.models import BaselineMail
from app.log.encoding import fingerprint
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]
PATH = "/api/admin/listings"
PUBLIC = "Listing removed by an administrator"


async def remove(database, token, listing, reason):
    async with client_for(database, Settings.load(), token) as client:
        await csrf(client)
        return await client.request(
            "DELETE", f"{PATH}/{listing}", json={"reason": reason}
        )


async def accepted(database, key):
    async with database.connect() as conn:
        return (
            await conn.execute(
                select(d.bids)
                .where(d.bids.c.auction_id == key)
                .order_by(d.bids.c.sequence)
            )
        ).all()


@pytest.mark.parametrize("length", [1, 500])
async def test_sealed_removal(database, sale, create_account, length):
    key, seller, _ = sale
    admin, token = await create_account(admin=True)
    buyer, a = await create_account(admin=False)
    rival, b = await create_account(admin=False)
    listing = uuid4()
    async with database.begin() as conn:
        # Published listings and their auctions have distinct keys.
        fields = dict(
            (await conn.execute(select(d.listings).where(d.listings.c.id == key)))
            .mappings()
            .one()
        )
        fields.pop("search_vector")
        fields["id"] = listing
        await conn.execute(d.listings.insert().values(**fields))
        await conn.execute(
            d.auctions.update().where(d.auctions.c.id == key).values(listing_id=listing)
        )
    for raw, amount in [(a, 19123), (b, 13847), (a, 21123)]:
        bid = await submit(database, key, raw, amount)
        assert bid.is_success
    before = await accepted(database, key)
    async with database.begin() as conn:
        await conn.execute(
            d.users.update()
            .where(d.users.c.id.in_([seller, buyer]))
            .values(deletion_requested_at=func.now())
        )
    reason = (
        "é"
        if length == 1
        else f"  Bidder 1 = {buyer}@lotline.test <private>\n".ljust(500)
    )
    for _ in range(2):
        result = await remove(database, token, listing, reason)
        assert result.status_code == 204
    assert (await submit(database, key, b, 26123)).status_code == 410
    assert await accepted(database, key) == before
    async with database.connect() as conn:
        lot = (
            await conn.execute(select(d.auctions).where(d.auctions.c.id == key))
        ).one()
        assert lot.status == "cancelled" and lot.leader_number is None
        assert lot.bid_count == 3 and lot.closed_at < lot.ends_at
        assert not await conn.scalar(
            select(d.orders.c.id).where(d.orders.c.auction_id == key)
        )
        assert (
            await conn.scalar(
                select(d.auction_handoffs.c.kind).where(
                    d.auction_handoffs.c.auction_id == key
                )
            )
            == "cancel"
        )
        assert set(
            await conn.scalars(
                select(d.deletion_handoffs.c.user_id).where(
                    d.deletion_handoffs.c.user_id.in_([seller, buyer])
                )
            )
        ) == {seller, buyer}
        intent = (
            await conn.execute(
                select(d.published_fingerprints).where(
                    d.published_fingerprints.c.auction_id == key
                )
            )
        ).one()
        assert intent.commit_sha is None
    async with client_for(database, Settings.load(), token) as client:
        audit = (await client.get("/api/admin/audit")).json()
        assert [
            (r["actor"], r["target"], r["reason"])
            for r in audit
            if r["actor"] == admin.hex[:30] and r["action"] == "remove_listing"
        ] == [(admin.hex[:30], f"Lot {lot.lot_number}", reason)]
    async with client_for(database, Settings.load()) as client:
        receipt, events = await sealed(client, bid.json()["receipt_code"], "cancelled")
        assert receipt["lot"]["winner_number"] is None
        assert [e["kind"] for e in events].count("cancelled") == 1
        last = events[-1]
        assert last["kind"] == "cancelled" and PUBLIC in last.values()
        assert not {"final_price_cents", "winner_number", "reason"}.intersection(last)
        assert last["previous_fingerprint"] == events[-2]["fingerprint"]
        assert (
            intent.fingerprint
            == last["fingerprint"]
            == fingerprint(
                last["previous_fingerprint"],
                {
                    k: v
                    for k, v in last.items()
                    if k not in ("fingerprint", "previous_fingerprint")
                },
            )
        )
        public = await client.get(f"/api/verify/lots/{key}")
        assert public.json()["entries"] == events
    assert await delivered(database, key) == {
        ("listing_removed", user): f"/verify/lots/{key}" for user in [buyer, rival]
    }
    async with database.connect() as conn:
        mails = (
            await conn.execute(
                select(BaselineMail).where(
                    BaselineMail.subject == "Listing removed",
                    BaselineMail.recipient.in_(
                        [f"{user}@lotline.test" for user in (buyer, rival)]
                    ),
                )
            )
        ).all()
        assert len(mails) == 2
        for mail in mails:
            for body in (mail.body, mail.html_body):
                assert PUBLIC in body and f"/verify/lots/{key}" in body
                for secret in [
                    reason,
                    str(buyer),
                    str(rival),
                    str(admin),
                    "maximum_cents",
                    "salt",
                    "$211.23",
                    "$191.23",
                    buyer.hex[:30],
                    rival.hex[:30],
                ]:
                    assert secret not in body and secret not in public.text


async def test_rejected_and_search(database, sale, create_account):
    key, _, member = sale
    _, admin = await create_account(admin=True)
    settings = Settings.load()
    async with client_for(database, settings, member) as client:
        for path in (PATH, "/api/admin/audit"):
            assert (await client.get(path)).status_code == 403
    assert (await remove(database, member, key, "No")).status_code == 403
    async with client_for(database, settings, admin) as client:
        assert (
            await client.request("DELETE", f"{PATH}/{key}", json={"reason": "No"})
        ).status_code == 403
        await csrf(client)
        for body in [{}, {"reason": ""}, {"reason": "  "}, {"reason": "x" * 501}]:
            response = await client.request("DELETE", f"{PATH}/{key}", json=body)
            assert (
                response.status_code == 422
                and response.json()["detail"] == "Enter a reason up to 500 characters"
            )
        for q in ("", "test LAMP"):
            rows = (await client.get(PATH, params={"q": q})).json()
            assert any(r["id"] == str(key) for r in rows)
        assert (await client.get(PATH, params={"q": "q" * 100})).json() == []
        assert (await client.get(PATH, params={"q": "q" * 101})).json()[
            "detail"
        ] == "Enter up to 100 characters"
    async with database.connect() as conn:
        assert (
            await conn.scalar(select(d.auctions.c.status).where(d.auctions.c.id == key))
            == "live"
        )
        assert not await conn.scalar(
            select(d.admin_actions.c.id).where(d.admin_actions.c.target_ref == key)
        )


async def test_bid_races_removal(database, sale, create_account):
    key, _, _ = sale
    _, admin = await create_account(admin=True)
    buyer, member = await create_account(admin=False)
    bid, removal = await asyncio.gather(
        submit(database, key, member, 17429), remove(database, admin, key, "Review")
    )
    assert removal.status_code == 204 and bid.status_code in (200, 410)
    won_lock = bid.status_code == 200
    assert [r.maximum_cents for r in await accepted(database, key)] == (
        [17429] if won_lock else []
    )
    assert await delivered(database, key) == (
        {("listing_removed", buyer): f"/verify/lots/{key}"} if won_lock else {}
    )
    async with database.connect() as conn:
        assert (
            bool(
                await conn.scalar(
                    select(d.published_fingerprints.c.auction_id).where(
                        d.published_fingerprints.c.auction_id == key
                    )
                )
            )
            == won_lock
        )
        assert list(
            await conn.scalars(
                select(d.log_entries.c.kind)
                .where(d.log_entries.c.auction_id == key)
                .order_by(d.log_entries.c.sequence)
            )
        ) == (["bid", "extension"] if won_lock else []) + ["cancelled"]


async def test_recovery_preserves_sale(database, sale, create_account, monkeypatch):
    key, _, _ = sale
    _, admin = await create_account(admin=True)
    buyer, member = await create_account(admin=False)
    assert (await submit(database, key, member, 19345)).is_success
    bids = await accepted(database, key)

    async def at_deadline(_):
        return bids[0].end_at_acceptance

    for module in (closing, jobs):
        monkeypatch.setattr(module, "db_now", at_deadline)
    assert (await remove(database, admin, key, "Late")).status_code == 409
    assert await jobs.close_due_auction(database, Settings.load().seal_key, key)
    assert (await remove(database, admin, key, "Later")).status_code == 409
    assert await accepted(database, key) == bids
    async with database.connect() as conn:
        order = (
            await conn.execute(select(d.orders).where(d.orders.c.auction_id == key))
        ).one()
        assert order.buyer_id == buyer and order.final_price_cents == 10000
        assert not await conn.scalar(
            select(d.log_entries.c.id).where(
                d.log_entries.c.auction_id == key, d.log_entries.c.kind == "cancelled"
            )
        )


async def test_scheduled_without_bids(database, sale, create_account):
    key, _, _ = sale
    _, admin = await create_account(admin=True)
    async with database.begin() as conn:
        await conn.execute(
            d.auctions.update()
            .where(d.auctions.c.id == key)
            .values(status="scheduled", starts_at=func.now() + timedelta(seconds=30))
        )
    assert (await remove(database, admin, key, "Wrong item")).status_code == 204
    assert await delivered(database, key) == {}
    async with database.connect() as conn:
        assert (
            await conn.scalar(select(d.auctions.c.status).where(d.auctions.c.id == key))
            == "cancelled"
        )
        assert not await conn.scalar(
            select(d.published_fingerprints.c.auction_id).where(
                d.published_fingerprints.c.auction_id == key
            )
        )


@pytest.fixture(autouse=True)
async def clean_removal_mail(database, sale):
    # The shared sale fixture deletes its notices before account cleanup
    # can use their IDs to remove delivered messages from the local inbox.
    from sqlalchemy import String, delete

    yield
    async with database.begin() as conn:
        identifiers = select(d.notifications.c.id.cast(String)).where(
            d.notifications.c.target_id == sale[0],
            d.notifications.c.kind == "listing_removed",
        )
        await conn.execute(delete(BaselineMail).where(BaselineMail.id.in_(identifiers)))


@pytest.mark.parametrize("title", ["Leica M6 Classic", "Clock & stand <blue>"])
async def test_delivered_removal_identifies_the_lot(
    database, sale, create_account, title
):
    from html import escape

    key, _, _ = sale
    _, admin = await create_account(admin=True)
    buyer, token = await create_account(admin=False)
    async with database.begin() as conn:
        await conn.execute(
            d.listings.update().where(d.listings.c.id == key).values(title=title)
        )
    for amount in (19123, 21123):
        assert (await submit(database, key, token, amount)).is_success
    reason = "Private review of Bidder 1"
    assert (await remove(database, admin, key, reason)).status_code == 204
    assert await delivered(database, key) == {
        ("listing_removed", buyer): f"/verify/lots/{key}"
    }
    async with database.connect() as conn:
        mail = (
            await conn.execute(
                select(BaselineMail).where(
                    BaselineMail.recipient == f"{buyer}@lotline.test"
                )
            )
        ).one()
    assert f">{escape(title)} was removed</h1>" in mail.html_body
    assert f"{title} was removed" in mail.body
    link = f"{Settings.load().app_host}/verify/lots/{key}"
    assert (
        f'href="{link}"' in mail.html_body
        and ">View cancellation</a>" in mail.html_body
    )
    for body in (mail.body, mail.html_body):
        assert (
            PUBLIC + ". The cancellation appears in the public auction record." in body
        )
        assert link in body
        for private in (
            reason,
            "Bidder",
            "salt",
            "maximum",
            "$191.23",
            "$211.23",
            str(buyer),
        ):
            assert private not in body
