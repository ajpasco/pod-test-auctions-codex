# ruff: noqa: F811 - pytest injects the imported fixtures
import asyncio
from dataclasses import replace
from uuid import uuid4

from sqlalchemy import insert, text
from test_invites import client_for, create_account, csrf, database, submission  # noqa: F401
from test_join import client_for as entry_client
from test_join import csrf as entry_csrf
from test_join import invite, setup  # noqa: F401
from test_sessions import FIXTURE_PASSWORD, SHORT_HASH

from app.db import features
from app.generate_client import generate
from app.settings import Settings

ACCOUNTS = "/api/admin/accounts"
AUDIT = "/api/admin/audit"


async def test_moderation(database, create_account):
    actor, admin_cookie = await create_account(admin=True)
    member, cookie = await create_account(admin=False)
    other, _ = await create_account(admin=False)
    settings = Settings.load()
    async with database.begin() as conn:
        listing, auction = uuid4(), uuid4()
        await conn.execute(
            insert(features.listings).values(
                id=listing,
                title="Fixture",
                # Keep this low-numbered lot older than the sample catalog.
                created_at=text("now() - interval '1 day'"),
                description="Fixture",
                category="Design",
                location="NY",
                condition="Used",
                start_price_cents=1000,
                status="published",
            )
        )
        await conn.execute(
            insert(features.auctions).values(
                id=auction,
                listing_id=listing,
                status="live",
                starts_at=text("now()"),
                ends_at=text("now() + interval '1 hour'"),
                current_price_cents=1000,
                seller_number=0,
            )
        )
        await conn.execute(
            insert(features.auction_bidders).values(
                user_id=member,
                id=uuid4(),
                auction_id=auction,
                bidder_number=1,
            )
        )
        await conn.execute(
            insert(features.bids).values(
                id=uuid4(),
                auction_id=auction,
                bidder_number=1,
                sequence=1,
                client_token=uuid4(),
                maximum_cents=1500,
                accepted_price_cents=1000,
                accepted_at=text("now()"),
                end_at_acceptance=text("now() + interval '1 hour'"),
                lead_at_acceptance=True,
            )
        )
    async with (
        client_for(database, settings, admin_cookie) as admin,
        client_for(database, settings, cookie) as reader,
    ):
        await csrf(admin)
        await csrf(reader)
        path = f"{ACCOUNTS}/{member}"
        assert (await reader.get("/api/session/email")).json() == {
            "email": f"{member}@lotline.test"
        }
        assert (
            f"{other}@lotline.test"
            not in (await reader.get(f"/api/profiles/{other}")).text
        )
        for url in (ACCOUNTS, AUDIT):
            response = await reader.get(url)
            assert response.status_code == 403 and "@lotline.test" not in response.text
        assert (await reader.patch(path, json={"suspended": True})).status_code == 403
        for size in (0, 100, 101):
            response = await admin.get(ACCOUNTS, params={"q": "x" * size})
            assert response.status_code == (422 if size == 101 else 200)
            if size == 101:
                assert response.json()["detail"] == "Enter up to 100 characters"

        async def change(value, revision):
            return await admin.patch(
                path, json={"suspended": value, "revision": revision}
            )

        for value in (True, False):
            current = (await admin.get(ACCOUNTS, params={"q": str(member)})).json()
            revision = current[0]["revision"]
            results = await asyncio.gather(
                change(value, revision), change(value, revision)
            )
            assert all(r.status_code == 204 for r in results)
            assert (await reader.get("/api/session")).status_code == (
                403 if value else 200
            )
            if value:
                response = await reader.delete(f"/api/watchlist/{auction}")
                assert (
                    response.status_code == 403
                    and response.json()["detail"] == "This account is suspended."
                )
            rows = (await admin.get(ACCOUNTS)).json()
            assert {
                r["id"]: r["suspended"]
                for r in rows
                if r["id"] in {str(member), str(other)}
            } == {str(member): value, str(other): False}
        rows = [
            r for r in (await admin.get(AUDIT)).json() if r["actor"] == actor.hex[:30]
        ]
        assert [r["action"] for r in rows] == ["restore", "suspend"]
        assert all(
            r["target"] == member.hex[:30] and r["occurred_at"] and r["reason"] is None
            for r in rows
        )
        async with database.connect() as conn:
            assert (
                await conn.scalar(
                    features.bids.select()
                    .with_only_columns(features.bids.c.maximum_cents)
                    .where(features.bids.c.auction_id == auction)
                )
                == 1500
            )


async def test_private_history_and_rotation(database, create_account):
    actor, cookie = await create_account(admin=True)
    settings = Settings.load()
    invite = submission()
    action = uuid4()
    async with database.begin() as conn:
        await conn.execute(
            insert(features.admin_actions).values(
                id=action,
                action="remove_listing",
                actor_ref=uuid4(),
                target_ref=uuid4(),
            )
        )
        await conn.execute(
            insert(features.admin_action_private).values(
                action_id=action, actor_id=actor, reason="private evidence"
            )
        )
    async with client_for(database, settings, cookie) as admin:
        await csrf(admin)
        assert (await admin.post("/api/admin/invites", json=invite)).status_code == 204
    for config in (settings, replace(settings, csrf_secret=uuid4().hex)):
        async with client_for(database, config, cookie) as admin:
            response = await admin.get(AUDIT)
            assert response.status_code == 200
            rows = [r for r in response.json() if r["actor"] == actor.hex[:30]]
            assert rows[0]["target"] == invite["email"]
            assert rows[1]["reason"] == "private evidence"
            assert "token_hash" not in response.text
    contract = generate().split("export type AuditAction = ")[1].split("\n")[0]
    for field in ('"actor": string;', '"target": string;', '"reason": string | null;'):
        assert field in contract


async def test_overlapping_sessions(database, create_account):
    first, second = await asyncio.gather(
        create_account(admin=True), create_account(admin=False)
    )
    async with client_for(database, Settings.load()) as browser:
        for identity, raw in (first, second):
            browser.cookies.set("lotline_session", raw)
            assert (await browser.get("/api/session")).json()["id"] == str(identity)
            assert (await browser.get("/api/session/email")).json()[
                "email"
            ] == f"{identity}@lotline.test"
            assert (await browser.get(AUDIT)).status_code == (
                200 if identity == first[0] else 403
            )
        await csrf(browser)
        assert (await browser.post("/api/session/sign-out")).status_code == 204
        browser.cookies.set("lotline_session", second[1])
        assert (await browser.get("/api/session")).status_code == 401


async def test_join_and_admin_sign_in_share_one_cookie_jar(setup):
    _, engine, issuer, _ = setup
    admin = f"{issuer}@lotline.test"
    async with engine.begin() as conn:
        await conn.execute(
            features.users.update()
            .where(features.users.c.id == issuer)
            .values(is_admin=True, password_hash=SHORT_HASH)
        )
    registration = await invite(setup)
    async with entry_client(setup) as browser:
        await entry_csrf(browser)
        joined, signed_in = await asyncio.gather(
            browser.post("/api/join", json=registration),
            browser.post(
                "/api/session/sign-in",
                json={"email": admin, "password": FIXTURE_PASSWORD},
            ),
        )
        assert joined.status_code == signed_in.status_code == 204
        active = browser.cookies["lotline_session"]
        accounts = {
            joined.cookies["lotline_session"]: registration["email"],
            signed_in.cookies["lotline_session"]: admin,
        }
        assert len(accounts) == 2
        assert (await browser.get("/api/session/email")).json() == {
            "email": accounts[active]
        }
        is_admin = accounts[active] == admin
        assert (await browser.get("/api/session")).json()["is_admin"] is is_admin
        assert (await browser.get(AUDIT)).status_code == (200 if is_admin else 403)


async def test_restore_retry_after_later_suspension(database, create_account):
    _, first = await create_account(admin=True)
    _, second = await create_account(admin=True)
    member, cookie = await create_account(admin=False)
    settings = Settings.load()
    path = f"{ACCOUNTS}/{member}"
    async with (
        client_for(database, settings, first) as admin,
        client_for(database, settings, second) as colleague,
        client_for(database, settings, cookie) as reader,
    ):
        await csrf(admin)
        await csrf(colleague)
        for revision, suspended in enumerate((True, False, True)):
            writer = admin if revision == 1 else colleague
            body = {"suspended": suspended, "revision": revision}
            assert (await writer.patch(path, json=body)).status_code == 204
        assert (await admin.patch(path, json={"suspended": False})).status_code == 422
        retry = await admin.patch(path, json={"suspended": False, "revision": 1})
        assert retry.status_code == 409
        assert (await reader.get("/api/session")).status_code == 403
        rows = (await admin.get(ACCOUNTS, params={"q": str(member)})).json()
        assert rows[0]["revision"] == 3 and rows[0]["suspended"]
        assert rows[0]["email"] == f"{member}@lotline.test"
        history = (await admin.get(AUDIT)).json()
        assert [r["action"] for r in history if r["target"] == member.hex[:30]] == [
            "suspend",
            "restore",
            "suspend",
        ]


async def test_pre_reference_invites_after_rotation(database, create_account):
    actor, cookie = await create_account(admin=True)
    settings = Settings.load()
    invitations = [submission(), submission()]
    async with client_for(database, settings, cookie) as admin:
        await csrf(admin)
        for body in invitations:
            assert (
                await admin.post("/api/admin/invites", json=body)
            ).status_code == 204
    async with database.begin() as conn:
        await conn.execute(
            features.notifications.update()
            .where(features.notifications.c.user_id == actor)
            .values(target_id=None)
        )
    for config in (settings, replace(settings, csrf_secret=uuid4().hex)):
        async with client_for(database, config, cookie) as admin:
            rows = (await admin.get(AUDIT)).json()
            assert [r["target"] for r in rows if r["actor"] == actor.hex[:30]] == [
                body["email"] for body in reversed(invitations)
            ]
