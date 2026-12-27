import asyncio
from collections import Counter
from datetime import timedelta

import pytest
from sqlalchemy import String, func, select
from test_bidding import sale, submit
from test_invites import client_for, create_account, csrf, database
from test_mail_delivery import auction, bidder, order

from app.db import features as db
from app.db.models import BaselineMail
from app.notify import jobs, messages, outbox
from app.notify.providers import LocalMail
from app.settings import Settings

__all__ = ["create_account", "database", "sale"]
PATH = "/api/settings/preferences"
DEFAULTS = dict(
    outbid=True,
    ending_soon=True,
    lost=True,
    unsold=True,
    payment_received=True,
    unpaid=True,
)


async def save(database, token, **changes):
    async with client_for(database, Settings.load(), token) as client:
        await csrf(client)
        values = DEFAULTS | changes
        assert (await client.put(PATH, json=values)).status_code == 204
        assert (await client.get(PATH)).json() == values


async def test_private_preferences(database, create_account):
    owner, first = await create_account(admin=False)
    _, other = await create_account(admin=True)
    settings = Settings.load()
    async with client_for(database, settings) as visitor:
        assert (await visitor.get(PATH)).status_code == 401
        assert (await visitor.put(PATH, json=DEFAULTS)).status_code == 401

    await save(database, first, ending_soon=False)
    async with client_for(database, settings, other) as client:
        assert (await client.get(PATH)).json() == DEFAULTS
        assert (await client.put(PATH, json=DEFAULTS)).status_code == 403
        await csrf(client)
        target = f"{PATH}?user_id={owner}"
        assert (await client.get(target)).status_code in (400, 422)
        assert (await client.put(target, json=DEFAULTS)).status_code in (400, 422)
        for field in [
            "user_id",
            "won",
            "sold",
            "listing_removed",
            "invite",
            "confirmation",
            "reset",
        ]:
            value = str(owner) if field == "user_id" else False
            assert (
                await client.put(PATH, json=DEFAULTS | {field: value})
            ).status_code == 422
        assert (await client.put(PATH, json={"outbid": False})).status_code == 422
    async with client_for(database, settings, first) as client:
        assert (await client.get(PATH)).json() == DEFAULTS | {"ending_soon": False}


async def test_opt_out_preserves_required_and_account_mail(database, create_account):
    member, token = await create_account(admin=False)
    other, _ = await create_account(admin=False)
    disabled = dict.fromkeys(DEFAULTS, False)
    await save(database, token, **disabled)
    await save(database, token, **disabled)
    settings = Settings.load()
    async with database.begin() as conn:
        rows = (
            await conn.execute(
                select(db.preferences.c.kind, db.preferences.c.enabled).where(
                    db.preferences.c.user_id == member
                )
            )
        ).all()
        assert dict(rows) == dict.fromkeys(outbox.OPTIONAL_KINDS, False)
        live = await auction(conn, other)
        removed = await auction(conn, other, "cancelled")
        await bidder(conn, live, member)
        await bidder(conn, removed, member)
        bought = await order(
            conn, await auction(conn, other, "sold"), other, member, "paid"
        )
        sold = await order(
            conn, await auction(conn, member, "sold"), member, other, "paid"
        )
        queued = {
            kind: await outbox.enqueue_auction(conn, member, kind, str(target), target)
            for kind, target in [
                ("outbid", live),
                ("ending", live),
                ("won", bought),
                ("sold", sold),
                ("listing_removed", removed),
                ("payment_received", sold),
            ]
        }
        queued["reset"] = await outbox.enqueue_account(
            conn, settings, member, "reset", "reset", func.now() + timedelta(hours=1)
        )
    provider = LocalMail(database)
    for kind, identifier in queued.items():
        await jobs.deliver_notification(database, settings, provider, identifier)
        assert bool(await provider.find(identifier)) == (
            kind in {"won", "sold", "listing_removed", "reset"}
        )


@pytest.mark.parametrize("change", ["opt_out", "suspend"])
async def test_last_lookup(database, create_account, monkeypatch, change):
    member, token = await create_account(admin=False)
    seller, _ = await create_account(admin=False)
    async with database.begin() as conn:
        lot = await auction(conn, seller)
        await bidder(conn, lot, member)
        identifier = await outbox.enqueue_auction(conn, member, "outbid", str(lot), lot)
    lookup = messages.auction_path

    async def during_lookup(*args, **kwargs):
        destination = await lookup(*args, **kwargs)
        assert destination == f"/lots/{lot}"
        if change == "opt_out":
            await save(database, token, outbid=False)
        else:
            async with database.begin() as conn:
                await conn.execute(
                    db.users.update()
                    .where(db.users.c.id == member)
                    .values(suspended_at=func.now())
                )
        return destination

    monkeypatch.setattr(messages, "auction_path", during_lookup)
    provider = LocalMail(database)
    await jobs.deliver_notification(database, Settings.load(), provider, identifier)
    assert await provider.find(identifier) is None
    async with database.connect() as conn:
        assert await conn.scalar(
            select(db.notifications.c.cancelled_at).where(
                db.notifications.c.id == identifier
            )
        )


async def test_window_and_event_identity(database, sale, create_account):
    lot, _, _ = sale
    watcher, _ = await create_account(admin=False)
    both, a = await create_account(admin=False)
    bidder_only, b = await create_account(admin=False)
    muted, token = await create_account(admin=False)
    settings = Settings.load()
    await save(database, token, ending_soon=False)
    await save(database, b, outbid=False)

    async def deadline(seconds):
        async with database.begin() as conn:
            await conn.execute(
                db.auctions.update()
                .where(db.auctions.c.id == lot)
                .values(ends_at=func.now() + timedelta(seconds=seconds))
            )

    await deadline(3900)
    async with database.begin() as conn:
        await conn.execute(
            db.watches.insert(),
            [{"user_id": u, "auction_id": lot} for u in [watcher, both, muted]],
        )

    async def bid(raw, amount):
        assert (await submit(database, lot, raw, amount)).status_code == 200

    await bid(a, 11000)
    await bid(b, 12000)
    notices = db.notifications.c

    async def events():
        async with database.connect() as conn:
            return (
                await conn.execute(
                    select(db.notifications).where(notices.target_id == lot)
                )
            ).all()

    await jobs.scan_ending_reminders(database)
    assert [e.kind for e in await events()] == ["outbid"]
    await deadline(3600)
    await asyncio.gather(*(jobs.scan_ending_reminders(database) for _ in range(2)))
    provider = LocalMail(database)

    async def dispatch():
        for event in await events():
            await jobs.deliver_notification(database, settings, provider, event.id)

    await dispatch()
    await bid(a, 13000)
    await dispatch()
    await bid(b, 14000)
    await jobs.scan_ending_reminders(database)
    await dispatch()
    await dispatch()
    ending = [e for e in await events() if e.kind == "ending"]
    assert Counter(e.user_id for e in ending) == Counter(
        [watcher, both, bidder_only, muted]
    )
    assert len({e.event_key for e in ending}) == 1
    async with database.connect() as conn:
        delivered = (
            await conn.execute(
                select(
                    notices.user_id,
                    notices.kind,
                    BaselineMail.body,
                    BaselineMail.html_body,
                )
                .join(BaselineMail, BaselineMail.id == notices.id.cast(String))
                .where(notices.target_id == lot)
            )
        ).all()
    assert Counter((row.user_id, row.kind) for row in delivered) == {
        (watcher, "ending"): 1,
        (bidder_only, "ending"): 1,
        (both, "ending"): 1,
        (both, "outbid"): 2,
    }
    for row in delivered:
        link = f"{settings.app_host}/lots/{lot}"
        assert link in row.body and link in row.html_body
        assert "Test lamp" in row.html_body


@pytest.mark.parametrize(
    ("seconds", "heading"),
    [
        (3600, "One hour left on Sample lot"),
        (2700, "45 minutes left on Sample lot"),
        (30, "Less than a minute left on Sample lot"),
    ],
)
async def test_reminder_heading_at_dispatch(database, create_account, seconds, heading):
    member, _ = await create_account(admin=False)
    seller, _ = await create_account(admin=False)
    async with database.begin() as conn:
        lot = await auction(conn, seller)
        await bidder(conn, lot, member)
        notice = await outbox.enqueue_auction(conn, member, "ending", str(lot), lot)
        await conn.execute(
            db.auctions.update()
            .where(db.auctions.c.id == lot)
            .values(ends_at=func.clock_timestamp() + timedelta(seconds=seconds))
        )
    settings = Settings.load()
    await jobs.deliver_notification(database, settings, LocalMail(database), notice)
    async with database.connect() as conn:
        mail = (
            await conn.execute(
                select(BaselineMail).where(BaselineMail.id == str(notice))
            )
        ).one()
    assert mail.subject == heading
    assert f">{heading}</h1>" in mail.html_body
    assert f'href="{settings.app_host}/lots/{lot}"' in mail.html_body
    assert ">View auction</a>" in mail.html_body
    assert "Follow the current price and closing time on the lot page." in mail.body
    assert mail.recipient == f"{member}@lotline.test"
    assert str(seller) not in mail.html_body


@pytest.mark.parametrize("seconds, muted", [(120, False), (3900, False), (120, True)])
async def test_extension_during_dispatch(
    database, create_account, monkeypatch, seconds, muted
):
    from app.auctions import eligibility

    member, token = await create_account(admin=False)
    seller, _ = await create_account(admin=False)
    async with database.begin() as conn:
        lot = await auction(conn, seller)
        await bidder(conn, lot, member)
        await conn.execute(db.watches.insert().values(auction_id=lot, user_id=member))
        deadline = db.auctions.update().where(db.auctions.c.id == lot)
        await conn.execute(
            deadline.values(ends_at=func.clock_timestamp() + timedelta(seconds=30))
        )
    await jobs.scan_ending_reminders(database)
    if muted:
        await save(database, token, ending_soon=False)

    clock = eligibility.db_now
    samples = []

    async def extend_before_check(conn):
        original = await conn.scalar(
            select(db.auctions.c.ends_at).where(db.auctions.c.id == lot)
        )
        async with database.begin() as writer:
            extended = await writer.scalar(
                deadline.values(
                    ends_at=func.clock_timestamp() + timedelta(seconds=seconds)
                ).returning(db.auctions.c.ends_at)
            )
        assert extended > original
        now = await clock(conn)
        samples.append(now)
        return now

    monkeypatch.setattr(eligibility, "db_now", extend_before_check)
    notices = select(db.notifications.c.id).where(
        db.notifications.c.target_id == lot, db.notifications.c.kind == "ending"
    )
    settings = Settings.load()
    for _ in range(2):
        async with database.connect() as conn:
            notice = (await conn.execute(notices)).scalar_one()
        await jobs.deliver_notification(database, settings, LocalMail(database), notice)
        await jobs.scan_ending_reminders(database)
    assert len(samples) == 1
    async with database.connect() as conn:
        mail = (
            await conn.execute(
                select(BaselineMail).where(BaselineMail.id == str(notice))
            )
        ).one_or_none()
    if muted or seconds > 3600:
        assert mail is None
    else:
        assert mail.recipient == f"{member}@lotline.test"
        assert mail.subject == "2 minutes left on Sample lot"
        assert f">{mail.subject}</h1>" in mail.html_body
        link = f"{settings.app_host}/lots/{lot}"
        assert link in mail.body and f'href="{link}"' in mail.html_body


@pytest.fixture(autouse=True)
async def retire_reminder_lots(database, request, monkeypatch):
    # The worker sweeps all live lots, even after the test accounts' mail is gone.
    created = []
    make_lot = auction

    async def tracked_lot(*args, **kwargs):
        lot = await make_lot(*args, **kwargs)
        created.append(lot)
        return lot

    monkeypatch.setattr(request.module, "auction", tracked_lot)
    yield
    if created:
        async with database.begin() as conn:
            await conn.execute(
                db.auctions.update()
                .where(db.auctions.c.id.in_(created), db.auctions.c.status == "live")
                .values(status="cancelled")
            )
