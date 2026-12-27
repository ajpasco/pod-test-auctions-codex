"""Local, published snapshots for the public catalog and search proof."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.concurrency import run_in_threadpool

from app.accounts.login import password_hash
from app.db.features import auctions, listings, users
from app.fixtures.login import PASSPHRASE
from app.fixtures.porsche import seed_porsche
from app.fixtures.verification import seed as seed_closed
from app.settings import Settings

# Number, title, category, location, dollars, accepted bids, seconds to close, description.
LOTS = [
    (
        1308,
        "1989 Porsche 911 Turbo",
        "Cars",
        "Scottsdale, AZ",
        128500,
        47,
        750,
        "Guards Red paint, black sport seats and a six-year service file. Includes the original tool roll and manuals.",
    ),
    (
        1294,
        "Rolex GMT-Master II “Pepsi”",
        "Watches",
        "Brooklyn, NY",
        10875,
        29,
        1722,
        "Stainless steel GMT with a red and blue bezel and original bracelet.",
    ),
    (
        1291,
        "Eames Lounge Chair and Ottoman in Santos Palisander",
        "Design",
        "Portland, OR",
        3650,
        17,
        2590,
        "Matched Santos Palisander shells with black leather cushions.",
    ),
    (
        1285,
        "Hasselblad 500C/M",
        "Cameras",
        "Boulder, CO",
        2500,
        22,
        3492,
        "Medium format camera with waist-level finder and A12 film back.",
    ),
    (
        1268,
        "Leica M6 Classic",
        "Cameras",
        "Boston, MA",
        2875,
        19,
        4260,
        "Black chrome 35mm rangefinder with bright frame lines and a working light meter.",
    ),
    (
        1262,
        "Pioneer SX-1250 Receiver",
        "Audio",
        "Chicago, IL",
        1925,
        13,
        7440,
        "Silver face stereo receiver with walnut case and original knobs.",
    ),
    (
        1254,
        "Omega Speedmaster Professional",
        "Watches",
        "Austin, TX",
        4350,
        8,
        12000,
        "Hand-wound chronograph with a black dial and hesalite crystal.",
    ),
    (
        1252,
        "1967 Alfa Romeo Giulia Sprint GT",
        "Cars",
        "San Diego, CA",
        48250,
        23,
        15000,
        "Twin-cam coupe with period wheels and a five-speed gearbox.",
    ),
    (
        1248,
        "Danish Teak Lounge Chair",
        "Design",
        "Denver, CO",
        1150,
        5,
        23400,
        "Oiled teak frame with blue wool cushions.",
    ),
    (
        1242,
        "Nikon F3 HP with 50mm Lens",
        "Cameras",
        "Seattle, WA",
        2625,
        14,
        93600,
        "Late-serial Nikon F3 HP, tested with fresh batteries. Includes an AI-S Nikkor 50mm f/1.4 and original strap.",
    ),
    (
        1237,
        "Marantz 2270 Receiver",
        "Audio",
        "Detroit, MI",
        1450,
        12,
        115200,
        "Restored stereo receiver with blue dial illumination.",
    ),
    (
        1233,
        "Heuer Carrera 1153",
        "Watches",
        "Oakland, CA",
        5700,
        6,
        187200,
        "Automatic chronograph with contrasting registers and a racing strap.",
    ),
    (
        1220,
        "Vintage Studio Desk Lamp",
        "Design",
        "Boston, MA",
        100,
        0,
        200000,
        "Adjustable brass shade and weighted base.",
    ),
    (
        1310,
        "Danish Teak Lounge Chair",
        "Design",
        "Portland, OR",
        1150,
        0,
        345600,
        "Solid teak frame with refinished arms and new oatmeal upholstery. Light wear on the rear legs.",
    ),
]


async def seed(
    settings: Settings, database: AsyncEngine, *, load_test: bool = False
) -> None:
    settings.require_local()
    await seed_closed(settings, database)
    hashed = await run_in_threadpool(password_hash.hash, PASSPHRASE)
    async with database.begin() as conn:
        for role in ("confirmed", "unconfirmed"):
            await conn.execute(
                insert(users)
                .values(
                    id=func.gen_random_uuid(),
                    email=f"catalog-{role}@lotline.test",
                    password_hash=hashed,
                    confirmed_at=func.now() if role == "confirmed" else None,
                )
                .on_conflict_do_nothing()
            )
        now = (await conn.execute(select(func.clock_timestamp()))).scalar_one()
        for (
            number,
            title,
            category,
            location,
            price,
            bids,
            seconds,
            description,
        ) in LOTS:
            key = UUID(int=2**100 + number)
            ends = now + timedelta(seconds=seconds)
            starts = ends - timedelta(days=3)
            status = "scheduled" if starts > now else "sold" if ends < now else "live"
            await conn.execute(
                insert(listings)
                .values(
                    id=key,
                    title=title,
                    category=category,
                    location=location,
                    description=description,
                    condition="Used",
                    status="published",
                    created_at=now - timedelta(minutes=1400 - number),
                    start_price_cents=(2425 if number == 1268 else min(price, 10000))
                    * 100,
                )
                .on_conflict_do_nothing()
            )
            # Browser tests need a settleable history. Keep the anonymous
            # development snapshot and its refreshable deadline independent.
            if settings.environment == "test" and number == 1308:
                await seed_porsche(conn, settings, key, title, starts, ends, hashed)
                continue
            fields = dict(
                starts_at=starts,
                ends_at=ends,
                status=status,
                closed_at=ends if status == "sold" else None,
            )
            await conn.execute(
                insert(auctions)
                .values(
                    id=key,
                    listing_id=key,
                    lot_number=number,
                    **fields,
                    current_price_cents=price * 100,
                    bid_count=bids,
                    seller_number=1,
                )
                .on_conflict_do_update(index_elements=[auctions.c.id], set_=fields)
            )
        if load_test:
            await conn.execute(
                text("""
                WITH generated AS (
                    INSERT INTO listings (id,title,description,category,location,condition,start_price_cents,status)
                    SELECT gen_random_uuid(), 'Sampler ' || n, 'Studio instrument ' || n,
                           'Audio', 'Boston, MA', 'Used', 100, 'published'
                    FROM generate_series(1,100000-(SELECT count(*) FROM listings)) n
                    RETURNING id
                )
                INSERT INTO auctions (id,listing_id,lot_number,status,starts_at,ends_at,current_price_cents,seller_number)
                SELECT id,id,1000000+row_number() OVER (), 'live',now(),now()+interval '5 days',100,1 FROM generated
            """)
            )
