from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import clock
from app.db.features import orders, ratings, users
from app.routers.contracts import PublicProfile


async def profile(session: AsyncSession, key: UUID) -> PublicProfile:
    now = await clock.db_now(session)
    unpaid = (
        select(func.count())
        .select_from(orders)
        .where(
            orders.c.buyer_id == key,
            (orders.c.status == "unpaid")
            | ((orders.c.status == "due") & (orders.c.due_at <= now)),
        )
    )
    # One snapshot for the totals and the (separately limited) comments.
    r = ratings.c
    visible = (r.rated_user_id == key) & r.removed_at.is_(None)
    totals = (
        select(
            func.count().label("rating_count"),
            func.avg(r.stars).label("rating_average"),
        )
        .where(visible)
        .subquery()
    )
    latest = (
        select(r.comment)
        .where(visible, r.comment.is_not(None))
        .order_by(r.created_at.desc(), r.id.desc())
        .limit(20)
        .subquery()
    )
    comments = select(func.array_agg(latest.c.comment)).scalar_subquery()
    row = (
        (
            await session.execute(
                select(
                    users.c.id,
                    func.coalesce(users.c.display_name, "Lotline member").label(
                        "display_name"
                    ),
                    unpaid.scalar_subquery().label("unpaid_count"),
                    totals.c.rating_count,
                    totals.c.rating_average,
                    comments.label("comments"),
                )
                .select_from(users.join(totals, true()))
                .where(users.c.id == key, users.c.email.is_not(None))
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise HTTPException(404, "Profile unavailable.")
    return PublicProfile.model_validate(
        dict(row, comments=(row["comments"] or []) if row["rating_count"] else None)
    )
