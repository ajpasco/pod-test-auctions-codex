from uuid import uuid4

import httpx
from sqlalchemy import func, insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import SESSION_COOKIE, issue_session, token_hash
from app.db.engine import create_database
from app.db.features import users
from app.dependencies import csrf_token
from app.main import create_app
from app.seed import seed_local
from app.settings import Settings


async def test_private_idempotent_watches_during_deletion():
    settings = Settings.load()
    db = create_database(settings)
    try:
        await seed_local(settings, db)
        async with AsyncSession(db) as session:
            tokens = []
            for pending in [True, False]:
                uid = uuid4()
                await session.execute(
                    insert(users).values(
                        id=uid,
                        email=f"{uid}@lotline.test",
                        password_hash=str(uuid4()),
                        confirmed_at=func.now(),
                        deletion_requested_at=func.now() if pending else None,
                    )
                )
                tokens.append(await issue_session(session, uid))
            await session.commit()

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(settings, db)),
            base_url=settings.app_host,
        ) as client:
            path = "/api/watchlist"
            lot = (await client.get("/api/catalog?q=Leica")).json()["lots"][0]["id"]
            item = f"{path}/{lot}"
            assert (await client.get(path)).status_code == 401
            assert (await client.put(item)).status_code == 401
            assert (await client.delete(item)).status_code == 401

            def login(token):
                client.cookies.set(SESSION_COOKIE, token)
                client.headers.update(
                    {
                        "Origin": settings.app_host,
                        "X-CSRF-Token": csrf_token(settings, token_hash(token)),
                    }
                )

            login(tokens[0])
            assert (
                await client.put(item, headers={"X-CSRF-Token": "bad"})
            ).status_code == 403
            assert (await client.put(f"{path}/{uuid4()}")).status_code == 404
            for _ in range(2):
                assert (await client.put(item)).status_code == 204
            login(tokens[1])
            assert (await client.get(path)).json() == []
            assert not (await client.get(f"/api/auctions/{lot}")).json()["watching"]
            assert (await client.delete(item)).status_code == 204
            login(tokens[0])
            saved = (await client.get(path)).json()
            assert [row["id"] for row in saved] == [lot]
            assert saved[0]["watching"] and not saved[0]["can_bid"]
            for _ in range(2):
                assert (await client.delete(item)).status_code == 204
            assert (await client.get(path)).json() == []
    finally:
        await db.dispose()
