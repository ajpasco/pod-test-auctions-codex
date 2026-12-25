"""Account deletion spans the auction, checkout and account transactions."""

from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from test_bidding import create_account, database, sale, submit
from test_checkout import attempts, checkout, order
from test_closing import cutoff
from test_invites import client_for, csrf
from test_payment_expiry import (
    isolate_payment_clock,  # noqa: F401
    post,
    signing_key,
    success,
    sweep,
)

from app.accounts import jobs
from app.accounts.sessions import issue_session
from app.auctions.jobs import close_due_auction
from app.db import features as d
from app.settings import Settings

__all__ = ["database", "sale", "create_account", "order", "signing_key"]

PATH = "/api/settings/deletion"
DRAFT = dict(
    title="Lamp",
    category="Design",
    description="Private draft",
    price="100",
    duration="1",
    start="now",
    photos=[dict(content_type="image/jpeg", size_bytes=500)],
)


async def status(database, raw, *, request=False):
    async with client_for(database, Settings.load(), raw) as client:
        if request:
            await csrf(client)
            response = await client.post(PATH)
        else:
            response = await client.get(PATH)
        assert response.status_code == 200, response.text
        return response.json()


async def revoked(database, raw):
    async with client_for(database, Settings.load(), raw) as client:
        for path in (PATH, "/api/session/csrf", "/api/my-bids"):
            assert (await client.get(path)).status_code == 401


async def test_immediate_erases_private_draft_and_all_sessions(
    database, create_account
):
    user, raw = await create_account(admin=False)
    async with AsyncSession(database) as session, session.begin():
        second = await issue_session(session, user)
    async with client_for(database, Settings.load(), raw) as client:
        assert (await client.post(PATH)).status_code == 403
        await csrf(client)
        draft = (await client.post("/api/listings", json=DRAFT)).json()
        assert draft["uploads"]
        assert (await client.get(PATH)).json()["state"] == "active"
        assert (await client.post(PATH)).json() == {
            "state": "deleted",
            "obligations": [],
        }
    for token in (raw, second):
        await revoked(database, token)
    async with database.connect() as conn:
        assert not await conn.scalar(
            select(d.listings.c.id).where(d.listings.c.id == draft["id"])
        )
        assert not await conn.scalar(
            select(d.users.c.email).where(d.users.c.id == user)
        )


async def test_pending_refuses_publication_bid_and_raise_but_replays(
    database, sale, create_account
):
    lot, _, _ = sale
    _, raw = await create_account(admin=False)
    async with client_for(database, Settings.load(), raw) as client:
        await csrf(client)
        draft = (await client.post("/api/listings", json=DRAFT)).json()
        token = uuid4()
        accepted = await submit(database, lot, raw, 12000, token)
        assert accepted.is_success
        pending = await status(database, raw, request=True)
        assert pending["state"] == "pending"
        assert pending == await status(database, raw, request=True)
        assert pending["obligations"][0]["id"] == str(lot)
        assert (
            await submit(database, lot, raw, 12000, token)
        ).json() == accepted.json()
        assert (await submit(database, lot, raw, 13000)).status_code == 403
        assert (await client.post("/api/listings", json=DRAFT)).status_code == 403
        path = "/api/listings/" + draft["id"]
        assert (await client.patch(path, json=DRAFT)).status_code == 403
        assert (await client.post(path + "/preview")).status_code == 403
        assert (
            await client.post(path + "/publish", json={"revision": draft["revision"]})
        ).status_code == 403
        assert (await client.get(f"/api/auctions/{lot}")).json()["bid_count"] == 1
        await cutoff(database, lot)
        assert (await status(database, raw))["obligations"][0][
            "status"
        ] == "pending_result"
        assert await close_due_auction(database, Settings.load().seal_key, lot)
        await jobs.sweep(database)
        obligations = (await status(database, raw))["obligations"]
        assert len(obligations) == 1 and obligations[0]["kind"] == "buyer"
        assert (await client.get("/api/orders/" + obligations[0]["id"])).json()["buyer"]


async def test_seller_cancel_last_listing_completes(database, sale):
    lot, _, raw = sale
    assert (await status(database, raw, request=True))["state"] == "pending"
    async with client_for(database, Settings.load(), raw) as client:
        await csrf(client)
        assert (await client.delete(f"/api/seller/listings/{lot}")).is_success
    await jobs.sweep(database)
    await revoked(database, raw)


async def evidence(database, lot):
    async with client_for(database, Settings.load()) as client:
        result = await client.get(f"/api/verify/lots/{lot}")
        assert result.is_success
        return result.text


async def test_moderation_detaches_bidder_and_erases_identifying_reason(
    database, sale, create_account
):
    lot, _, _ = sale
    bidder, raw = await create_account(admin=False)
    _, admin = await create_account(admin=True)
    assert (await submit(database, lot, raw, 14567)).is_success
    await status(database, raw, request=True)
    reason = f"Bidder 1 is {bidder}@lotline.test"
    async with client_for(database, Settings.load(), admin) as client:
        await csrf(client)
        assert (
            await client.request(
                "DELETE", f"/api/admin/listings/{lot}", json={"reason": reason}
            )
        ).is_success
    before = await evidence(database, lot)
    assert "Listing removed by an administrator" in before
    assert str(bidder) not in before and "maximum_cents" not in before
    await jobs.sweep(database)
    await revoked(database, raw)
    assert await evidence(database, lot) == before
    async with database.connect() as conn:
        action = await conn.scalar(
            select(d.admin_actions.c.id).where(d.admin_actions.c.target_ref == lot)
        )
        assert action and not await conn.scalar(
            select(d.admin_action_private.c.reason).where(
                d.admin_action_private.c.action_id == action
            )
        )
        assert not await conn.scalar(
            select(d.notifications.c.id).where(d.notifications.c.user_id == bidder)
        )


@pytest.mark.parametrize("remove", ["buyer", "seller", "both"])
@pytest.mark.parametrize("delayed", [True, False])
async def test_paid_or_expired_then_timely_correction(database, order, remove, delayed):
    row, buyer, seller, now = order
    deleted = []
    for kind, token, user in [
        ("buyer", buyer, row.buyer_id),
        ("seller", seller, row.seller_id),
    ]:
        if remove in (kind, "both"):
            data = await status(database, token, request=True)
            assert data["state"] == "pending" and data["obligations"][0]["kind"] == kind
            deleted.append(user)
            assert (
                await submit(database, row.auction_id, token, 15000)
            ).status_code == 403
    assert (await checkout(database, row, buyer)).is_success
    attempt = (await attempts(database, row))[0]
    event = success(row, attempt, now[0])
    before = await evidence(database, row.auction_id)
    if delayed:
        now[0] = row.due_at
        await sweep(database)
    else:
        assert (await post(database, event, now[0])).is_success
    async with database.connect() as conn:
        assert await conn.scalar(
            select(d.orders.c.status).where(d.orders.c.id == row.id)
        ) == ("unpaid" if delayed else "paid")
    await jobs.sweep(database)
    for user in deleted:
        await revoked(database, buyer if user == row.buyer_id else seller)
    for _ in range(2):
        assert (await post(database, event, now[0])).is_success
        await jobs.sweep(database)
    assert before == await evidence(database, row.auction_id)
    async with database.connect() as conn:
        for col in [
            d.users.c.id,
            d.receipts.c.user_id,
            d.auction_bidders.c.user_id,
            d.notifications.c.user_id,
            d.sessions.c.user_id,
            d.deletion_handoffs.c.user_id,
        ]:
            assert not await conn.scalar(select(col).where(col.in_(deleted)))
        saved = (
            await conn.execute(select(d.orders).where(d.orders.c.id == row.id))
        ).one()
        assert saved.status == "paid" and saved.buyer_id == (
            row.buyer_id if remove == "seller" else None
        )
        assert saved.seller_id == (row.seller_id if remove == "buyer" else None)
        assert (
            await conn.scalar(
                select(d.settlements.c.provider_payment_id).where(
                    d.settlements.c.order_id == row.id
                )
            )
            == "pi_" + attempt.idempotency_key.hex
        )
        notices = (
            await conn.scalars(
                select(d.notifications.c.user_id).where(
                    d.notifications.c.target_id == row.id,
                    d.notifications.c.kind == "payment_received",
                )
            )
        ).all()
        assert notices == ([row.seller_id] if remove == "buyer" else [])


async def test_anonymous_publication_and_rating_survive_deletion(database, order):
    from app.log.jobs import publish_fingerprint

    row, buyer, seller, now = order
    settings = Settings.load()
    assert (await checkout(database, row, buyer)).is_success
    attempt = (await attempts(database, row))[0]
    assert (await post(database, success(row, attempt, now[0]), now[0])).is_success
    async with client_for(database, settings, buyer) as client:
        await csrf(client)
        assert (
            await client.post(
                f"/api/orders/{row.id}/ratings",
                json={"stars": 5, "comment": "Excellent service"},
            )
        ).is_success
    before = await evidence(database, row.auction_id)
    assert (await status(database, buyer, request=True))["state"] == "deleted"
    assert await publish_fingerprint(database, settings, row.auction_id)
    async with client_for(database, settings, seller) as client:
        profile = await client.get(f"/api/profiles/{row.seller_id}")
        assert profile.json()["rating_count"] == 1
        assert (await client.get(f"/api/profiles/{row.buyer_id}")).status_code == 404
        base = f"/api/verify/lots/{row.auction_id}"
        url = (await client.get(base + "/publication")).json()["url"]
        for path in [base, "/api" + url, f"/api/auctions/{row.auction_id}/log"]:
            data = await client.get(path)
            assert data.json() == (await client.get(base)).json()
            assert str(row.buyer_id) not in data.text
        assert (await client.get(base)).text == before
        assert str(row.buyer_id) not in profile.text
        assert (await client.get(f"/api/orders/{row.id}")).json()["rating"] is None


async def test_erasure_scopes_moderation_to_linked_records(
    database, sale, create_account
):
    from test_admin_cancellation import remove
    from test_publication import lot

    listing, other, _ = sale
    member, raw = await create_account(admin=False)
    actor, admin = await create_account(admin=True)
    auction = uuid4()
    other_name = f"May Fields {other.hex[:6]}"
    async with database.begin() as conn:
        # Published auctions have a different ID from the listing in the audit.
        await conn.execute(
            d.auctions.update().where(d.auctions.c.id == listing).values(id=auction)
        )
        for user, name in [(member, "May"), (other, other_name)]:
            await conn.execute(
                d.users.update().where(d.users.c.id == user).values(display_name=name)
            )

    owned = await lot(database, member)
    neutral = await lot(database, member)
    unrelated = await lot(database, other)
    assert (await submit(database, auction, raw, 15000)).is_success
    reasons = {
        listing: "Bidder 1 is MAY",
        owned: "Seller May supplied the image",
        neutral: "Duplicate photograph",
        unrelated: f"  {other_name} — check the May invoice.\nKeep original.  ",
    }
    for target, reason in reasons.items():
        assert (await remove(database, admin, target, reason)).status_code == 204

    async def audit():
        async with database.connect() as conn:
            actions = (
                await conn.execute(
                    select(d.admin_actions)
                    .where(d.admin_actions.c.target_ref.in_(reasons))
                    .order_by(d.admin_actions.c.id)
                )
            ).all()
            private = dict(
                (
                    await conn.execute(
                        select(
                            d.admin_actions.c.target_ref,
                            d.admin_action_private.c.reason,
                        )
                        .join(d.admin_action_private)
                        .where(d.admin_action_private.c.actor_id == actor)
                    )
                ).all()
            )
            return actions, private

    actions, saved = await audit()
    assert len(actions) == len(reasons) and saved == reasons
    public = {
        key: await evidence(database, key)
        for key in [auction, owned, neutral, unrelated]
    }
    assert (await status(database, raw, request=True))["state"] == "deleted"
    expected = {**reasons, listing: None, owned: None}
    for retry in (False, True):
        if retry:
            await jobs.sweep(database)
        await revoked(database, raw)
        assert await audit() == (actions, expected)
        for key, before in public.items():
            assert await evidence(database, key) == before
