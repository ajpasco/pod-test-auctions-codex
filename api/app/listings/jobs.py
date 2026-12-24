import asyncio
from io import BytesIO
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.features import listing_photos as photos
from app.db.features import listings
from app.listings.photos import LIMIT, TYPES, Storage, variant
from app.monitoring import record
from app.settings import Settings

register_heif_opener()


def convert(raw: bytes, mime: str, size: int) -> bytes:
    if not 0 < len(raw) <= LIMIT or size != len(raw):
        raise ValueError
    try:
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "HEIF"]) as image:
            if image.format != TYPES[mime] or image.width * image.height > (
                Image.MAX_IMAGE_PIXELS or 89478485
            ):
                raise ValueError
            image.draft("RGB", (2000, 2000))
            image.thumbnail((2000, 2000))
            clean = ImageOps.exif_transpose(image).convert("RGB")
            clean.info.clear()
            buf = BytesIO()
            clean.save(buf, format="WEBP", quality=88)
            return buf.getvalue()
    except (OSError, SyntaxError, Image.DecompressionBombError, EOFError) as error:
        raise ValueError from error


def process_photo(settings: Settings, id: UUID, key: str, release: bool) -> str:
    storage = Storage(settings)
    target = variant(id)
    if release:
        storage.save(target, storage.load(target), public=True)
        return "public"
    _, _, size, kind = key.split("/")
    try:
        data = storage.load(key)
    except FileNotFoundError:
        return "invalid"
    except ClientError as error:
        if error.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return "invalid"
        raise
    try:
        result = convert(data, "image/" + kind, int(size))
    except ValueError:
        return "invalid"
    storage.save(target, result)
    return "ready"


PENDING = photos.c.state.in_(("queued", "releasing"))


async def drain(database: AsyncEngine, settings: Settings) -> None:
    for _ in range(8):
        async with database.begin() as conn:
            row = (
                await conn.execute(
                    select(photos)
                    .where(PENDING)
                    .order_by(photos.c.position)
                    .limit(1)
                    .with_for_update(skip_locked=True)
                )
            ).first()
            if not row:
                return
            try:
                state = await asyncio.to_thread(
                    process_photo,
                    settings,
                    row.id,
                    row.original_key,
                    row.state == "releasing",
                )
            except (
                OSError,
                BotoCoreError,
                ClientError,
                RuntimeError,
                ValueError,
                LookupError,
                ArithmeticError,
                TypeError,
            ):
                record(
                    "worker",
                    "photo_processing_failed",
                    request_id=str(row.id),
                    status=500,
                    duration_ms=0,
                )
                state = "failed"
                if row.state == "releasing":
                    await conn.execute(
                        update(listings)
                        .where(listings.c.id == row.listing_id)
                        .values(status="repair")
                    )
            await conn.execute(
                update(photos)
                .where(photos.c.id == row.id)
                .values(
                    state=state,
                    public_key=variant(row.id) if state == "public" else None,
                )
            )
            if state == "public":
                await conn.execute(
                    select(listings.c.id)
                    .where(listings.c.id == row.listing_id)
                    .with_for_update()
                )
                if not await conn.scalar(
                    select(photos.c.id).where(
                        photos.c.listing_id == row.listing_id,
                        photos.c.state != "public",
                    )
                ):
                    await conn.execute(
                        update(listings)
                        .where(listings.c.id == row.listing_id)
                        .values(status="published")
                    )
