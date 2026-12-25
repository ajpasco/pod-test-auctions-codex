"""Only the two paid parties can write, once each, even after moderation."""

from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import ratings
from app.payments.orders import find, rating_target
from app.ratings.privacy import identifies_other_purchase, identifying
from app.routers.contracts import Rating

ALREADY_RATED = "You already submitted a rating for this order."


async def submit(session: AsyncSession, user: UUID, key: UUID, body: Rating) -> None:
    order = await find(session, user, key)
    buyer = order["buyer_id"] == user
    other = await rating_target(session, order, buyer)
    if other is None:
        raise HTTPException(
            409, "Rating unavailable. Both accounts and a paid order are required."
        )
    if other.submitted:
        raise HTTPException(409, ALREADY_RATED)
    comment = body.comment if body.comment and body.comment.strip() else None
    if comment and "\x00" in comment:
        raise HTTPException(422, {"comment": "Enter plain text."})
    if comment and (
        identifying(
            comment, order["title"], order["lot_number"], rating_buyer=not buyer
        )
        or (not buyer and await identifies_other_purchase(session, order, comment))
    ):
        raise HTTPException(
            422,
            {
                "comment": "Remove bidder names, receipt codes and details that identify a bidder in an auction."
            },
        )

    saved = await session.scalar(
        insert(ratings)
        .values(
            id=uuid4(),
            order_id=key,
            rater_id=user,
            rater_role="buyer" if buyer else "seller",
            rated_user_id=other.id,
            stars=body.stars,
            comment=comment,
        )
        .on_conflict_do_nothing(constraint="uq_ratings_party")
        .returning(ratings.c.id)
    )
    if saved is None:
        raise HTTPException(409, ALREADY_RATED)
    await session.commit()
