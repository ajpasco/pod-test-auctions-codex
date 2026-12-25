"""Queue a single durable reminder per member and lot, including after restart."""

from datetime import timedelta

from sqlalchemy import String, func, literal, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from app.auctions.clock import db_now
from app.db.features import (
    auction_bidders,
    auction_standings,
    auctions,
    notifications,
    watches,
)


async def enqueue_due(conn: AsyncConnection) -> None:
    now = await db_now(conn)
    due = (
        select(auctions.c.id)
        .where(
            auctions.c.status == "live",
            auctions.c.ends_at > now,
            auctions.c.ends_at <= now + timedelta(hours=1),
        )
        .cte("due")
    )
    recipients = (
        select(watches.c.user_id, watches.c.auction_id)
        .join(due, due.c.id == watches.c.auction_id)
        .union(
            select(auction_bidders.c.user_id, auction_bidders.c.auction_id)
            .join(auction_standings)
            .join(due, due.c.id == auction_bidders.c.auction_id)
            .where(auction_bidders.c.user_id.is_not(None))
        )
        .subquery()
    )
    member, lot = recipients.c.user_id, recipients.c.auction_id
    await conn.execute(
        insert(notifications)
        .from_select(
            ["id", "user_id", "kind", "event_key", "target_id"],
            select(
                func.gen_random_uuid(), member, literal("ending"), lot.cast(String), lot
            ).order_by(lot, member),
        )
        .on_conflict_do_nothing(constraint="uq_notifications_event")
    )
