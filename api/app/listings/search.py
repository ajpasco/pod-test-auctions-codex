import re
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import Select, select

from app.db.features import auctions, listings

a = auctions.c
listing = listings.c
PAGE_SIZE = 24
PRICE_ERROR = "Enter a valid price range."


class Search(BaseModel):
    q: str = ""
    category: str = ""
    minimum: str = ""
    maximum: str = ""
    status: Literal["live", "ending", "scheduled", "closed"] = "live"
    sort: Literal["ending", "newest", "most", "lowest", "highest"] = "ending"
    page: int = Field(default=1, ge=1, le=100000000)


def cents(value: str) -> int | None:
    if not value:
        return None
    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]{0,2})?|\.[0-9]{1,2})", value):
        raise ValueError(PRICE_ERROR)
    dollars, _, fraction = value.partition(".")
    # Bounds above any possible bigint price still have a well-defined ordering.
    return int((dollars or "0") + fraction.ljust(2, "0"))


def matches(
    search: Search, now: datetime, low: int | None, high: int | None
) -> Select[tuple[object]]:
    status = search.status
    query = select(a.id).join(listings).where(listing.status == "published")
    if status == "closed":
        query = query.where(a.status.in_(("sold", "unsold", "closed")))
    elif status == "ending":
        query = query.where(
            a.status == "live", a.ends_at > now, a.ends_at <= now + timedelta(hours=1)
        )
    else:
        query = query.where(a.status == status)
    if term := search.q.strip():
        if term.isascii() and term.isdigit() and int(term) < 2**63:
            query = query.where(
                (a.lot_number == int(term))
                | listing.search_vector.match(term, postgresql_regconfig="english")
            )
        else:
            query = query.where(
                listing.search_vector.match(term, postgresql_regconfig="english")
            )
    if search.category:
        query = query.where(listing.category == search.category)
    if low is not None:
        query = query.where(a.current_price_cents >= low)
    if high is not None:
        query = query.where(a.current_price_cents <= high)
    order = {
        "ending": a.ends_at,
        "newest": listing.created_at.desc(),
        "most": a.bid_count.desc(),
        "lowest": a.current_price_cents,
        "highest": a.current_price_cents.desc(),
    }[search.sort]
    return (
        query.order_by(order, a.id)
        .offset((search.page - 1) * PAGE_SIZE)
        .limit(PAGE_SIZE + 1)
    )
