"""Use a fresh migrated worktree test database. Run the rush separately with -s."""

from collections import Counter
from uuid import uuid4

import httpx
import pytest
from app.db import features as db
from app.settings import Settings
from database_test_support import guard_test_connections
from sqlalchemy import select, text
from test_bid_races import test_final_second as locked_rush
from test_bidding import create_account, database, sale, submit
from test_checkout import order
from test_invites import client_for, csrf
from test_password_reset import complete, issue, member
from test_publication import lot
from test_publish import VALID

__all__ = ["create_account", "database", "sale", "order", "member"]


@pytest.fixture(autouse=True)
def guarded():
    with guard_test_connections():
        yield


async def test_permissions(database, order, create_account):
    row, token, _ = order[:3]
    owner = row.buyer_id
    key = await lot(database, owner)
    _, other = await create_account(admin=False)
    _, admin = await create_account(admin=True)
    settings = Settings.load()
    email = f"{owner}@lotline.test"
    public = f"/api/auctions/{key}"
    private = f"/api/seller/listings/{key}"
    prefs = "/api/settings/preferences"
    path = f"/api/orders/{row.id}"
    async with (
        client_for(database, settings, token) as a,
        client_for(database, settings, other) as b,
        client_for(database, settings, admin) as staff,
    ):
        await csrf(a)
        await csrf(b)
        before = [
            (await a.get(p)).raise_for_status().json()
            for p in (private, prefs, path, "/api/session/email")
        ]
        assert before[0]["can_edit"] and before[-1] == {"email": email}
        assert (
            email
            in (await staff.get("/api/admin/accounts", params={"q": email}))
            .raise_for_status()
            .text
        )
        for read in [public, f"/api/profiles/{owner}"]:
            response = await b.get(read)
            assert response.status_code == 200 and email not in response.text
        assert (await b.get(public)).json()["title"] == "Lamp"
        draft = (await a.post("/api/listings", json=VALID)).raise_for_status().json()
        draft_url = "/api/listings/" + draft["id"]
        from load.snapshot import draft_state

        saved = await draft_state(database, draft["id"], owner)
        assert saved["revision"] == draft["revision"]
        assert saved["title"] == VALID["title"]
        for method, url, body in [
            ("GET", private, None),
            ("DELETE", private, None),
            (
                "PATCH",
                private,
                before[0]["fields"] | {"duration": "1", "title": "Changed"},
            ),
            ("GET", path, None),
            ("POST", path + "/checkout", None),
            ("GET", prefs + f"?user_id={owner}", None),
            (
                "PUT",
                prefs + f"?user_id={owner}",
                {k: not v for k, v in before[1].items()},
            ),
            ("GET", f"/api/admin/accounts?q={owner}", None),
            ("PATCH", f"/api/admin/accounts/{owner}", dict(suspended=True, revision=0)),
            (
                "PUT",
                "/api/session/email",
                {"user_id": str(owner), "email": "change@lotline.test"},
            ),
            ("PATCH", draft_url, VALID | {"title": "Changed"}),
            ("POST", draft_url + "/preview", None),
            ("POST", draft_url + "/publish", {"revision": draft["revision"]}),
        ]:
            response = await b.request(method, url, json=body)
            assert response.status_code in (
                (400, 422) if url.startswith(prefs) else (403, 404, 405)
            ), (method, url, response.status_code)
            assert email not in response.text and "Lamp" not in response.text
        assert (await b.get(f"/api/session/email?user_id={owner}")).json() == (
            await b.get("/api/session/email")
        ).json()
        assert email not in (await b.get("/api/session/email")).text
        assert [
            (await a.get(p)).json()
            for p in (private, prefs, path, "/api/session/email")
        ] == before
        assert (await b.get(public)).json()["title"] == "Lamp"
        assert (await b.get("/api/auctions/" + draft["id"])).status_code == 404
        assert await draft_state(database, draft["id"], owner) == saved


async def test_index(database):
    async with database.connect() as c:
        assert "(status, ends_at)" in await c.scalar(
            text(
                "select pg_get_indexdef(indexrelid) from pg_index where indisvalid and "
                "indrelid='auctions'::regclass and indexrelid='ix_auctions_status_end'::regclass"
            )
        )


async def test_reset_equality(member, monkeypatch):
    from app.accounts import password_reset

    token = await issue(member)
    client, engine, uid, _ = member
    async with engine.connect() as c:
        expiry = await c.scalar(
            select(db.reset_tokens.c.expires_at).where(db.reset_tokens.c.user_id == uid)
        )
    monkeypatch.setattr(password_reset.func, "clock_timestamp", lambda: expiry)
    assert (await complete(client, token, "replacement passphrase")).status_code == 410


async def test_lost_reset(member):
    token = await issue(member)
    client, _, _, email = member
    value = "replacement passphrase"
    await complete(client, token, value)
    assert (await complete(client, token, value)).status_code == 410
    assert (
        await client.post(
            "/api/session/sign-in", json={"email": email, "password": value}
        )
    ).status_code == 204


async def test_rush(database, create_account, sale, monkeypatch):
    # Observe the unchanged concurrent requests and compare receipts individually.
    responses = Counter()
    setup = Counter()
    setup_ms = []
    accepted = []
    request = httpx.AsyncClient.request

    async def record(client, method, url, **kwargs):
        result = await request(client, method, url, **kwargs)
        if url.endswith("/bids"):
            responses[result.status_code] += 1
            if result.status_code == 200:
                accepted.append(
                    (result.json()["receipt_code"], kwargs["json"]["maximum_cents"])
                )
        if url.endswith("/csrf"):
            setup[result.status_code] += 1
            setup_ms.append(result.elapsed.total_seconds() * 1000)
        return result

    monkeypatch.setattr(httpx.AsyncClient, "request", record)
    try:
        await locked_rush(database, create_account, sale)
    finally:
        async with database.connect() as c:
            stored = (
                await c.execute(
                    select(db.receipts.c.code, db.bids.c.maximum_cents)
                    .join(db.bids)
                    .where(db.bids.c.auction_id == sale[0])
                )
            ).all()
        print(
            "CSRF",
            dict(setup),
            "max ms",
            round(max(setup_ms, default=0), 2),
            "submissions",
            dict(responses),
            "durable",
            len(stored),
            "matched",
            sorted(stored) == sorted(accepted),
        )
    assert setup == {200: 50} and sum(responses.values()) == 200
    assert sorted(stored) == sorted(accepted)

    from load.settle import settle_rush

    key = sale[0]
    async with database.connect() as c:
        best = (
            await c.execute(
                select(db.bids, db.receipts.c.code, db.receipts.c.user_id)
                .join(db.receipts)
                .where(db.bids.c.auction_id == key)
                .order_by(db.bids.c.maximum_cents.desc(), db.bids.c.sequence)
                .limit(1)
            )
        ).one()
        end = await c.scalar(
            select(db.auctions.c.ends_at).where(db.auctions.c.id == key)
        )
    assert (best.code, best.maximum_cents) in accepted
    await settle_rush(database, key)
    async with database.connect() as c:
        result = (
            await c.execute(
                select(db.auctions, db.orders.c.buyer_id, db.orders.c.final_price_cents)
                .join(db.orders)
                .where(db.auctions.c.id == key)
            )
        ).one()
        assert (
            result.ends_at == end and 0 <= (result.closed_at - end).total_seconds() <= 1
        )
        assert (
            result.leader_number == best.bidder_number
            and result.buyer_id == best.user_id
        )
    async with client_for(database, Settings.load()) as visitor:
        lot = (await visitor.get(f"/api/auctions/{key}")).raise_for_status().json()
        assert lot["status"] == result.status == "sold"
        assert lot["winner_number"] == best.bidder_number
        assert lot["current_price_cents"] == result.final_price_cents
        assert lot["bid_count"] == len(accepted)
        print(
            "settled winner", lot["winner_number"], "cents", lot["current_price_cents"]
        )


@pytest.mark.parametrize("maximum", [99999999, 100000000])
async def test_ceiling(database, create_account, sale, maximum):
    from test_publication import close

    for _ in range(2):
        _, raw = await create_account(admin=False)
        assert (
            await submit(database, sale[0], raw, maximum, uuid4())
        ).status_code == 200
    await close(database, sale[0])
    async with database.connect() as c:
        assert (
            await c.scalar(
                select(db.auctions.c.current_price_cents).where(
                    db.auctions.c.id == sale[0]
                )
            )
            == maximum
        )


async def test_search(database, create_account):
    seller, _ = await create_account(admin=False)
    newer, older = await lot(database, seller), await lot(database, seller)
    from datetime import timedelta

    from sqlalchemy import func

    async with database.begin() as c:
        await c.execute(
            db.listings.update()
            .where(db.listings.c.id == newer)
            .values(
                title="Flintlock",
                description="Inkstand",
                location="Corvallis",
                category="Collectibles",
                created_at=func.now(),
            )
        )
        await c.execute(
            db.listings.update()
            .where(db.listings.c.id == older)
            .values(title="Flintlock", created_at=func.now() - timedelta(minutes=2))
        )
        number = await c.scalar(
            select(db.auctions.c.lot_number).where(db.auctions.c.id == newer)
        )
    async with client_for(database, Settings.load()) as visitor:
        for term in ("Flintlock", "Inkstand", "Corvallis", "Collectibles", str(number)):
            result = (
                (
                    await visitor.get(
                        "/api/catalog", params={"q": term, "sort": "newest"}
                    )
                )
                .raise_for_status()
                .json()
            )
            assert [x["id"] for x in result["lots"]] == (
                [str(newer), str(older)] if term == "Flintlock" else [str(newer)]
            )


@pytest.mark.parametrize("table", [db.receipts, db.orders], ids=["receipts", "orders"])
async def test_recovery_detects_loss_or_edit(database, order, table):
    from load.snapshot import recovery_state

    async with database.connect() as c:
        before = await recovery_state(c)
        if table is db.orders:
            target = table.c.id == order[0].id
            change = {"status": "unpaid"}
        else:
            target = table.c.user_id == order[0].buyer_id
            change = {"code": "1-123456789abc"}
        assert before[table.name] > 0
        await c.execute(table.update().where(target).values(**change))
        edited = await recovery_state(c)
        assert edited[table.name] == before[table.name]
        assert edited["digest"] != before["digest"]
        await c.execute(table.delete().where(target))
        missing = await recovery_state(c)
        assert missing[table.name] == before[table.name] - 1
        assert missing["digest"] != before["digest"]
        # The connection rolls back both changes on exit.


def test_live_workload_diagnostics():
    from load.reconcile import workload

    rows = [[200, 100000 + n * 5000, str(n), n % 2, False] for n in range(3000)]
    assert workload(rows) == {
        "per_replica": [1500, 1500],
        "missing": 0,
        "unexpected": 0,
        "minimum_refusals": 0,
    }
    rows[1] = rows[0]
    rows[2] = [422, 110000, None, 0, True]
    stats = workload(rows)
    assert stats["missing"] == stats["unexpected"] == stats["minimum_refusals"] == 1
    assert stats["per_replica"] == [1501, 1499]


def test_switch_uses_one_address_across_releases():
    from contextlib import ExitStack
    from socket import create_connection, create_server

    from app.settings import setting
    from load.handoff import traffic

    port = int(setting("WEB_PORT"))
    with ExitStack() as stack:
        servers = [
            stack.enter_context(create_server(("127.0.0.1", port + i)))
            for i in range(2)
        ]
        switch = stack.enter_context(traffic(port + 2, port))
        for i in (0, 1, 0):
            switch(port + i)
            with create_connection(("127.0.0.1", port + 2), timeout=2) as client:
                client.sendall(b"request")
                servers[i].settimeout(2)
                with servers[i].accept()[0] as origin:
                    origin.settimeout(2)
                    assert origin.recv(7) == b"request"
                    origin.sendall(b"reply")
                    assert client.recv(5) == b"reply"
