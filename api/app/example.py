from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BaselineRecord, BaselineSession


class Example(BaseModel):
    id: UUID
    title: str


async def read_example(
    session: AsyncSession, owner: UUID, record_id: UUID | None = None
) -> Example | None:
    query = select(BaselineRecord).where(BaselineRecord.owner_id == owner)
    if record_id is not None:
        query = query.where(BaselineRecord.id == record_id)
    record = await session.scalar(query)
    return Example(id=record.id, title=record.title) if record else None


async def revoke_session(session: AsyncSession, token_hash: str) -> None:
    await session.execute(
        delete(BaselineSession).where(BaselineSession.token_hash == token_hash)
    )
    await session.commit()
