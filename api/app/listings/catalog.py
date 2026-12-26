from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import case, exists, func, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import Principal
from app.auctions.clock import db_now
from app.auctions.lifecycle import latest_edit
from app.db.features import (
    auctions,
    listing_photos,
    listings,
    published_fingerprints,
    users,
    watches,
)
from app.listings.search import PAGE_SIZE, PRICE_ERROR, Search, cents, matches
from app.routers.contracts import PublicLot


class CatalogLot(PublicLot):
    edit_id: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    description: str
    condition: str
    starts_at: datetime
    start_price_cents: int
    photo: str | None
    images: list[str] | None
    duration_seconds: int | None
    is_owner: bool
    can_manage: bool
    watching: bool
    can_bid: bool
    winner_number: int | None
    final_fingerprint: str | None


class Results(BaseModel):
    lots: list[CatalogLot]
    has_next: bool
    query_error: str | None = None
    price_error: str | None = None


async def read(
    session: AsyncSession,
    viewer: Principal | None,
    ids: list[object],
    *,
    now: datetime | None = None,
    include_edit: bool = False,
) -> list[CatalogLot]:
    if not ids:
        return []
    now = now or await db_now(session)
    a, listing, p = auctions.c, listings.c, listing_photos.c
    photo = (
        select(p.public_key)
        .where(p.listing_id == listing.id, p.public_key.is_not(None))
        .order_by(p.position)
        .limit(1)
        .scalar_subquery()
    )
    images = (
        select(func.array_agg(aggregate_order_by(p.public_key, p.position)))
        .where(p.listing_id == listing.id, p.public_key.is_not(None))
        .scalar_subquery()
    )
    member = viewer.id if viewer and not viewer.suspended else None
    watching = exists().where(watches.c.user_id == member, watches.c.auction_id == a.id)
    eligible = exists().where(
        users.c.id == member,
        users.c.is_admin.is_(False),
        users.c.suspended_at.is_(None),
        users.c.deletion_requested_at.is_(None),
        users.c.confirmed_at.is_not(None),
    )
    query = (
        select(
            a.id,
            a.lot_number,
            a.status,
            case((a.status == "sold", a.leader_number)).label("winner_number"),
            published_fingerprints.c.fingerprint.label("final_fingerprint"),
            a.starts_at,
            a.ends_at,
            a.current_price_cents,
            a.bid_count,
            listing.title,
            listing.category,
            listing.description,
            listing.condition,
            listing.location,
            listing.start_price_cents,
            images.label("images"),
            listing.duration_seconds,
            (
                listing.seller_id.is_not(None)
                & listing.seller_id.is_not_distinct_from(member)
            ).label("is_owner"),
            (
                listing.seller_id.is_not(None)
                & listing.seller_id.is_not_distinct_from(member)
                & (a.bid_count == 0)
                & a.status.in_(("scheduled", "live"))
                & (a.ends_at > now)
            ).label("can_manage"),
            photo.label("photo"),
            watching.label("watching"),
            (
                eligible
                & listing.seller_id.is_distinct_from(member)
                & (a.status == "live")
                & (a.ends_at > now)
            ).label("can_bid"),
        )
        .join_from(auctions, listings)
        .outerjoin(published_fingerprints, published_fingerprints.c.auction_id == a.id)
        .where(
            a.id.in_(ids),
            listing.status == "published",
            a.status.in_(
                ("scheduled", "live", "sold", "unsold", "closed", "cancelled")
            ),
        )
    )
    if include_edit:
        query = query.add_columns(latest_edit)
    by_id = {
        row.id: CatalogLot.model_validate(row._mapping)
        for row in await session.execute(query)
    }
    return [by_id[key] for key in ids if key in by_id]


async def browse(
    session: AsyncSession, viewer: Principal | None, search: Search
) -> Results:
    result = Results(lots=[], has_next=False)
    if len(search.q) > 100:
        result.query_error = "Enter up to 100 characters."
    try:
        low, high = cents(search.minimum), cents(search.maximum)
    except ValueError:
        result.price_error = PRICE_ERROR
        return result
    if low is not None and high is not None and low > high:
        result.price_error = PRICE_ERROR
    if result.price_error or result.query_error:
        return result
    ids = list(await session.scalars(matches(search, await db_now(session), low, high)))
    result.has_next = len(ids) > PAGE_SIZE
    result.lots = await read(session, viewer, ids[:PAGE_SIZE])
    return result
