from uuid import UUID, uuid4

from pydantic import BaseModel
from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import admin_action_private, admin_actions, users


class AdminAccount(BaseModel):
    id: UUID
    email: str
    display_name: str | None
    suspended: bool


async def search(session: AsyncSession, query: str) -> list[AdminAccount]:
    u = users.c
    statement = select(
        u.id, u.email, u.display_name, u.suspended_at.is_not(None).label("suspended")
    ).where(u.email.is_not(None), u.password_hash.is_not(None), u.is_admin.is_(False))
    term = query.strip()
    if term:
        statement = statement.where(
            u.display_name.icontains(term, autoescape=True)
            | u.email.icontains(term, autoescape=True)
        )
    rows = await session.execute(statement.order_by(u.display_name, u.email))
    return [AdminAccount.model_validate(row) for row in rows.mappings()]


async def moderate(
    session: AsyncSession, actor: UUID, target: UUID, suspended: bool
) -> bool:
    u = users.c
    # Lock both accounts in stable order and recheck privileges after waiting.
    rows = await session.execute(
        select(u.id, u.is_admin, u.suspended_at)
        .where(
            u.id.in_([actor, target]),
            u.email.is_not(None),
            u.password_hash.is_not(None),
        )
        .order_by(u.id)
        .with_for_update()
    )
    accounts = {row.id: row for row in rows}
    admin, member = accounts.get(actor), accounts.get(target)
    if (
        not admin
        or not admin.is_admin
        or admin.suspended_at
        or not member
        or member.is_admin
    ):
        return False
    if (member.suspended_at is not None) == suspended:
        return True
    await session.execute(
        update(users)
        .where(u.id == target)
        .values(suspended_at=func.clock_timestamp() if suspended else None)
    )
    action = uuid4()
    await session.execute(
        insert(admin_actions).values(
            id=action,
            actor_ref=uuid4(),
            target_ref=uuid4(),
            action="suspend" if suspended else "restore",
            created_at=func.clock_timestamp(),
        )
    )
    await session.execute(
        insert(admin_action_private).values(
            action_id=action, actor_id=actor, target_user_id=target
        )
    )
    await session.commit()
    return True
