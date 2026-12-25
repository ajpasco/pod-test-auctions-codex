"""Store only optional notices, defaulting to delivery until a member opts out."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import preferences
from app.notify.outbox import OPTIONAL_KINDS


def field(kind: str) -> str:
    return "ending_soon" if kind == "ending" else kind


async def read(session: AsyncSession, member: UUID) -> dict[str, bool]:
    rows = await session.execute(
        select(preferences.c.kind, preferences.c.enabled).where(
            preferences.c.user_id == member
        )
    )
    saved = {row.kind: row.enabled for row in rows}
    return {field(kind): saved.get(kind, True) for kind in OPTIONAL_KINDS}


async def save(session: AsyncSession, member: UUID, values: dict[str, bool]) -> None:
    statement = insert(preferences).values(
        [
            {"user_id": member, "kind": kind, "enabled": values[field(kind)]}
            for kind in OPTIONAL_KINDS
        ]
    )
    await session.execute(
        statement.on_conflict_do_update(
            index_elements=[preferences.c.user_id, preferences.c.kind],
            set_={"enabled": statement.excluded.enabled},
            where=preferences.c.enabled != statement.excluded.enabled,
        )
    )
    await session.commit()
