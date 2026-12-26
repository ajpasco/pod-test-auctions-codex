from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def queue_private_photo_erasure(
    session: AsyncSession, member: UUID, *, listing_id: UUID | None = None
) -> None:
    # Capture the private keys in the transaction that drops their references.
    # Repeat after outstanding five-minute signed PUTs expire.
    await session.execute(
        text("""
        INSERT INTO procrastinate_jobs (queue_name, task_name, args, scheduled_at)
        SELECT 'photos', 'erase_private_photo',
               jsonb_build_object('original', p.original_key, 'photo', p.id), run.at
        FROM listing_photos p JOIN listings l ON l.id = p.listing_id
        CROSS JOIN (VALUES (statement_timestamp()),
                           (statement_timestamp() + interval '6 minutes')) AS run(at)
        WHERE l.seller_id = :member AND p.original_key IS NOT NULL
          AND (CAST(:listing_id AS uuid) IS NULL OR p.listing_id = :listing_id)
    """),
        {"member": member, "listing_id": listing_id},
    )
