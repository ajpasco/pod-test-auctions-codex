import hashlib
import json
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import create_database
from app.db.features import auctions, listing_photos, listings, log_entries, users
from app.settings import Settings

NOW = datetime(2026, 1, 1, tzinfo=UTC)
PHOTO = {"content_type": "image/png", "size_bytes": 10000000}
VALID = dict(
    title="A",
    description="B",
    category="Design",
    photos=[PHOTO],
    price="1.00",
    duration="1",
    start="now",
)
BAD_PHOTO = "Add 1–8 JPEG, PNG or HEIC photos, up to 10 MB each"


@pytest.mark.parametrize(
    ("key", "values", "message"),
    [
        ("title", ["", " " * 3, "a" * 81], "Enter a title up to 80 characters"),
        ("description", ["", "a" * 2001], "Enter a description up to 2,000 characters"),
        ("category", ["", "Other"], "Choose a category"),
        ("location", ["a" * 81], "Enter up to 80 characters"),
        (
            "photos",
            [
                [],
                [PHOTO] * 9,
                [dict(PHOTO, size_bytes=10000001)],
                [dict(PHOTO, content_type="image/gif")],
            ],
            BAD_PHOTO,
        ),
        ("price", ["", "0.99", "10000.01", "1.001"], "Enter $1.00 to $10,000.00"),
        ("duration", ["", "2"], "Choose a duration"),
        (
            "start",
            [
                "",
                "scheduled",
                (NOW - timedelta(seconds=1)).isoformat(),
                (NOW + timedelta(days=7, seconds=1)).isoformat(),
            ],
            "Choose now or a time within seven days",
        ),
    ],
)
def test_invalid(key, values, message):
    from app.listings.drafts import Draft

    for value in values:
        assert Draft(**(VALID | {key: value})).errors(NOW) == {key: message}
    if key != "location":
        assert Draft(**{k: v for k, v in VALID.items() if k != key}).errors(NOW) == {
            key: message
        }


def test_bounds():
    from app.listings.drafts import Draft

    assert not Draft(**VALID).errors(NOW)
    for n in range(1, 9):
        body = VALID | dict(
            title="a" * 80,
            description="b" * 2000,
            location="x" * 80,
            price="10000.00",
            photos=[PHOTO] * n,
            duration=str([1, 3, 5, 7][n % 4]),
            start=(NOW + timedelta(days=7)).isoformat(),
        )
        assert not Draft(**body).errors(NOW)


@pytest.mark.parametrize(
    ("fmt", "mime"),
    [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("HEIF", "image/heic")],
)
def test_process(fmt, mime):
    from PIL import Image

    from app.listings.jobs import convert

    buf = BytesIO()
    img = Image.new("RGB", (40, 40), "blue")
    exif = Image.Exif()
    exif[270] = "private"
    img.save(buf, format=fmt, exif=exif)
    raw = buf.getvalue()
    out = convert(raw, mime, len(raw))
    with Image.open(BytesIO(out)) as clean:
        assert clean.format == "WEBP" and not clean.getexif() and b"private" not in out
    for bad in (b"garbage", raw + bytes(10000001)):
        with pytest.raises(ValueError):
            convert(bad, mime, len(bad))
    with pytest.raises(ValueError):
        convert(raw, "image/jpeg" if fmt == "PNG" else "image/png", len(raw))
    with pytest.raises(ValueError):
        convert(raw, mime, len(raw) + 1)


def test_encoding():
    from app.log.encoding import canonical, fingerprint

    vector = json.loads(
        (Path(__file__).parents[2] / "tests/vectors/log-encoding.json").read_text()
    )
    assert canonical(vector["event"]) == vector["canonical"].encode()
    assert fingerprint("0" * 64, vector["event"]) == vector["digest"]


@pytest.mark.parametrize("scheduled", [True, False])
async def test_publish_once(scheduled):
    from app.auctions.lifecycle import publish
    from fastapi import HTTPException

    from app.auctions.clock import db_now

    db = create_database(Settings.load())
    seller, listing = uuid4(), uuid4()
    try:
        async with db.connect() as conn:
            async with conn.begin() as tx:
                async with AsyncSession(conn) as session:
                    starts = (
                        await db_now(session) + timedelta(days=2) if scheduled else None
                    )
                    await session.execute(
                        insert(users).values(id=seller, confirmed_at=func.now())
                    )
                    await session.execute(
                        insert(listings).values(
                            id=listing,
                            seller_id=seller,
                            status="draft",
                            title="Chair",
                            description="Teak",
                            location="",
                            category="Design",
                            condition="",
                            start_price_cents=12345,
                            starts_at=starts,
                            duration_seconds=86400,
                        )
                    )
                    with pytest.raises(HTTPException):
                        await publish(session, seller, listing)
                    await session.execute(
                        insert(listing_photos).values(
                            id=uuid4(),
                            position=0,
                            state="ready",
                            listing_id=listing,
                            original_key="private",
                        )
                    )
                    with pytest.raises(HTTPException):
                        await publish(session, uuid4(), listing)
                    result = await publish(session, seller, listing)
                    assert await publish(session, seller, listing) == result
                    a = (
                        await session.execute(
                            select(auctions).where(auctions.c.listing_id == listing)
                        )
                    ).one()
                    assert result.id == a.id and a.status == (
                        "scheduled" if scheduled else "live"
                    )
                    assert a.ends_at - a.starts_at == timedelta(days=1)
                    if scheduled:
                        assert a.starts_at == starts
                    e = (
                        await session.execute(
                            select(log_entries).where(log_entries.c.auction_id == a.id)
                        )
                    ).one()
                    assert (
                        e.payload["start_price_cents"] == a.current_price_cents == 12345
                    )
                    assert e.payload["seller_number"] == a.seller_number
                    encoded = json.dumps(
                        e.payload,
                        sort_keys=True,
                        separators=(",", ":"),
                        ensure_ascii=False,
                    )
                    assert str(seller) not in encoded and "private" not in encoded
                    assert (
                        e.fingerprint
                        == hashlib.sha256(("0" * 64 + encoded).encode()).hexdigest()
                    )
                await tx.rollback()
    finally:
        await db.dispose()
