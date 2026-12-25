"""Restricted review of permanent ratings and atomic, audited removal."""

from datetime import datetime
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import String, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import admin_action_private, admin_actions, ratings, users

UNAVAILABLE = "Rating unavailable. It may already have been removed."


class AdminRating(BaseModel):
    id: UUID
    rater: str
    rated: str
    created_at: datetime
    stars: int
    comment: str | None


async def search(
    session: AsyncSession, query: str = "", *, key: UUID | None = None, offset: int = 0
) -> list[AdminRating]:
    r = ratings.c
    reviewer, subject = users.alias("reviewer"), users.alias("subject")
    rater = func.coalesce(reviewer.c.display_name, reviewer.c.email, "Deleted account")
    rated = func.coalesce(subject.c.display_name, subject.c.email, "Deleted account")
    statement = (
        select(
            r.id,
            rater.label("rater"),
            rated.label("rated"),
            r.created_at,
            r.stars,
            r.comment,
        )
        .select_from(ratings)
        .outerjoin(reviewer, reviewer.c.id == r.rater_id)
        .outerjoin(subject, subject.c.id == r.rated_user_id)
        .where(r.removed_at.is_(None))
    )
    if key is not None:
        statement = statement.where(r.id == key)
    elif term := query.strip():
        statement = statement.where(
            (r.id.cast(String) == term.lower())
            | rater.icontains(term, autoescape=True)
            | rated.icontains(term, autoescape=True)
            | r.comment.icontains(term, autoescape=True)
        )
    rows = await session.execute(
        statement.order_by(r.created_at.desc(), r.id.desc()).limit(50).offset(offset)
    )
    return [AdminRating.model_validate(row) for row in rows.mappings()]


async def preview(session: AsyncSession, key: UUID) -> AdminRating:
    matches = await search(session, key=key)
    if not matches:
        raise HTTPException(404, UNAVAILABLE)
    return matches[0]


async def remove(session: AsyncSession, actor: UUID, key: UUID) -> None:
    admin = await session.scalar(
        select(users.c.id)
        .where(
            users.c.id == actor,
            users.c.is_admin,
            users.c.suspended_at.is_(None),
            users.c.email.is_not(None),
        )
        .with_for_update(read=True)
    )
    if not admin:
        raise HTTPException(403, "Administrator access required")

    # PostgreSQL rechecks removed_at after waiting for a concurrent writer.
    removed_at = await session.scalar(
        ratings.update()
        .where(ratings.c.id == key, ratings.c.removed_at.is_(None))
        .values(removed_at=func.clock_timestamp())
        .returning(ratings.c.removed_at)
    )
    if removed_at is None:
        raise HTTPException(404, UNAVAILABLE)
    action = uuid4()
    await session.execute(
        admin_actions.insert().values(
            id=action,
            actor_ref=uuid4(),
            action="remove_rating",
            target_ref=key,
            created_at=removed_at,
        )
    )
    await session.execute(
        admin_action_private.insert().values(action_id=action, actor_id=actor)
    )
    await session.commit()
