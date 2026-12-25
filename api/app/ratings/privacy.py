"""Screen public text without consulting private bidder-to-account mappings."""

import re
import unicodedata

from sqlalchemy import RowMapping, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import auctions, listings, orders

# An alias or a lot number alone on a buyer's profile can identify the bidder.
REFERENCE = re.compile(
    r"\d+[\s‐‑‒–—−-]+[a-f0-9]{12}"
    r"|\b(?:bidder|lot|auction|order)[\W_]*(?:no\.?\s*|number\s*)?\d"
    r"|#\s*\d+|@|/(?:profiles|orders|lots|auctions|receipts)/"
    r"|\b[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\b"
)
ASSOCIATION = re.compile(
    r"\b(?:bidder|bidders|alias|pseudonym|winner|winning bid|outbid|bids?|bidding on"
    r"|won|receipt code|went to|winning buyer|buyer (?:is|was)"
    r"|bought (?:the |this )?(?:lot|auction)|sold (?:the lot )?to)\b"
)


# A shortened listing title can still identify the lot in a sale description.
SALE = re.compile(r"\b(?:bought|purchased|paid for|took home|auction|lot)\b")

# Only join numbers to measurement units. A word in a brand like "5Star"
# does not make "5 star service" a reference to the item.
# NFKC folds the micro sign in µm to Greek mu.
MEASUREMENT = re.compile(
    r"\b(\d+(?:[.,]\d+)?)\s*("
    r"\u03bcm|mm|cm|m|km|in|ft|yd|mi|mg|g|kg|oz|lbs?|ml|cl|l|gal|"
    r"(?:milli|centi|kilo)?met(?:er|re)s?|inch(?:es)?|foot|feet|yards?|miles?|"
    r"(?:milli|kilo)?grams?|ounces?|pounds?|(?:milli)?lit(?:er|re)s?|gallons?|"
    r"v|w|kw|mah|hz|khz|mhz|ghz|mb|gb|tb|mp|px|rpm|ct|mmhg"
    r")\b"
)

# Exclude feedback quantities from partial title matches. In a category
# score, "in" is a preposition. Keep any separate inch measurement intact.
FEEDBACK_AMOUNT = re.compile(
    r"\b\d+(?:[.,]\d+)?(?:"
    r"[\s‐‑-]+(?=(?:stars?|seconds?|secs?|minutes?|mins?|"
    r"hours?|hrs?|days?|weeks?|months?|years?)\b)"
    r"|\s+(?=in\s+(?:(?:each|every)\s+category|all\s+categories)\b))"
)

# These common words in listing titles also occur in ordinary feedback.
COMMON_WORDS = frozenset(
    "a an and as at by for from in into of on or the to with without "
    "i it s this that was is were are very good great excellent new".split()
)


def normalized(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def words(text: str) -> str:
    return " " + " ".join(re.findall(r"[^\W_]+", text)) + " "


def identifying(comment: str, title: str, number: int, *, rating_buyer: bool) -> bool:
    text = normalized(comment)
    tokens = words(re.sub(r"\bwon['’]t\b", "wont", text))
    name = normalized(title)
    lot = words(name)
    shared = set(lot.split()).intersection(tokens.split())
    item_text = FEEDBACK_AMOUNT.sub(" ", text)
    return bool(
        REFERENCE.search(text)
        or ASSOCIATION.search(tokens)
        or (lot.strip() and lot in tokens)
        or (SALE.search(tokens) and any(len(term) >= 4 for term in shared))
        # On the buyer's profile even a pickup note can identify the winner.
        or (
            rating_buyer
            and (shared - COMMON_WORDS).intersection(words(item_text).split())
        )
        or (
            rating_buyer
            and set(MEASUREMENT.findall(name)).intersection(
                MEASUREMENT.findall(item_text)
            )
        )
        or (number >= 100 and f" {number} " in tokens)
    )


def displayed_title_text(text: str) -> str:
    return MEASUREMENT.sub(r"\1 \2", " ".join(text.split()))


async def identifies_other_purchase(
    session: AsyncSession, order: RowMapping, comment: str
) -> bool:
    """On a buyer's profile, check only full titles and numbers of other shared sales."""
    purchases = await session.execute(
        select(listings.c.title, auctions.c.lot_number)
        .select_from(orders)
        .join(auctions)
        .join(listings)
        .where(
            orders.c.seller_id == order["seller_id"],
            orders.c.buyer_id == order["buyer_id"],
            orders.c.status == "paid",
            orders.c.id != order["id"],
        )
    )
    comment = normalized(comment)
    tokens = words(comment)
    text = displayed_title_text(comment)
    for title, number in purchases:
        if f" {number} " in tokens:
            return True
        name = displayed_title_text(normalized(title))
        if (
            name
            and name in text
            and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text)
        ):
            return True
    return False
