"""Recheck current state and render links using trusted identifiers."""

from datetime import timedelta
from html import escape
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncConnection

from app.db import features as db
from app.notify.outbox import ACCOUNT_TOKENS, OPTIONAL_KINDS, account_token, token_hash
from app.notify.providers import Message
from app.settings import ConfigurationError, Settings, email

ACCOUNT_MESSAGES = {
    "invite": (
        "/join",
        "You’re invited to Lotline",
        "You’ve been invited to join Lotline. This invitation can be used once within seven days.",
    ),
    "confirmation": (
        "/confirm",
        "Confirm your Lotline email",
        "Confirm this address to start bidding and selling.",
    ),
    "reset": (
        "/reset/complete",
        "Reset your Lotline password",
        "Use this link to reset your password within one hour.",
    ),
}
AUCTION_MESSAGES = {
    "outbid": ("You’ve been outbid", "View the current lot."),
    "ending": (
        "One hour left",
        "Follow the current price and closing time on the lot page.",
    ),
    "lost": ("Auction result", "The auction ended and you did not win."),
    "unsold": ("Your lot did not sell", "View the result on the lot page."),
    "listing_removed": (
        "Listing removed",
        "Listing removed by an administrator. View the public cancellation record.",
    ),
    "won": (
        "You won the auction",
        "Open your order to see the current status and next steps.",
    ),
    "sold": ("Your lot sold", "Open your seller order to see the current status."),
    "payment_received": (
        "Test payment received",
        "Open your order to see the payment status.",
    ),
    "unpaid": (
        "Your order is unpaid",
        "The test payment window ended. Open the order for details.",
    ),
}
ORDER_KINDS = {"won", "sold", "payment_received", "unpaid"}


async def eligible_message(
    conn: AsyncConnection, settings: Settings, notice: Row[Any]
) -> Message | None:
    kind = notice.kind
    member = (
        await conn.execute(
            select(db.users.c.email, db.users.c.confirmed_at).where(
                db.users.c.id == notice.user_id, db.users.c.suspended_at.is_(None)
            )
        )
    ).one_or_none()
    if member is None or not member.email:
        return None

    recipient: str = member.email
    if kind in ACCOUNT_MESSAGES:
        if kind == "confirmation" and member.confirmed_at is not None:
            return None
        token = account_token(settings, kind, notice.id)
        table = ACCOUNT_TOKENS[kind]
        is_invite = kind == "invite"
        address = await conn.scalar(
            select(table.c.email if is_invite else table.c.token_hash).where(
                table.c.token_hash == token_hash(token),
                (table.c.invited_by if is_invite else table.c.user_id)
                == notice.user_id,
                table.c.used_at.is_(None),
                table.c.expires_at > func.clock_timestamp(),
            )
        )
        if address is None:
            return None
        if is_invite:
            recipient = address
        path, subject, description = ACCOUNT_MESSAGES[kind]
        path = f"{path}?{urlencode({'token': token})}"
    else:
        if kind not in AUCTION_MESSAGES or notice.target_id is None:
            return None
        if kind in OPTIONAL_KINDS:
            enabled = await conn.scalar(
                select(db.preferences.c.enabled).where(
                    db.preferences.c.user_id == notice.user_id,
                    db.preferences.c.kind == kind,
                )
            )
            if enabled is False:
                return None
        destination = await auction_path(conn, kind, notice.user_id, notice.target_id)
        if destination is None:
            return None
        path = destination
        subject, description = AUCTION_MESSAGES[kind]

    try:
        recipient = email(recipient, "mail recipient", production=settings.production)
    except ConfigurationError:
        return None
    destination = f"{settings.app_host}{path}"
    body = f"{description}\n\n{destination}"
    if kind in ACCOUNT_MESSAGES:
        sender = settings.mail_from or "notifications@lotline.test"
        return Message(
            recipient,
            subject,
            body,
            account_html(
                subject,
                description,
                destination,
                sender,
                {
                    "invite": "Accept invite",
                    "confirmation": "Confirm email",
                    "reset": "Reset password",
                }[kind],
            ),
        )
    return Message(recipient, subject, body)


def account_html(
    subject: str, description: str, destination: str, sender: str, action: str
) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(subject)}</title>
  <style>
    a:hover {{ box-shadow: inset 0 0 0 2px currentColor; }}
    a:focus-visible {{ outline: 3px solid #164da8; outline-offset: 3px; }}
    @media (max-width: 670px) {{ .card {{ padding: 16px !important; }} }}
    @media (prefers-color-scheme: dark) {{
      body {{ background: #151516 !important; color: #fbf8f4 !important; }}
      .card {{ background: #222224 !important; border-color: #626068 !important; }}
      .sender {{ color: #c2bec0 !important; }}
      a:focus-visible {{ outline-color: #b3cdff; }}
    }}
  </style>
</head>
<body style="margin:0;background:#f5f4f1;color:#171719;font:16px/1.5 Geist,Arial,sans-serif">
  <div style="max-width:472px;margin:0 auto;padding:32px 16px">
    <h1 style="margin:0 0 16px;font-size:32px;line-height:1.1;letter-spacing:-.045em">{escape(subject)}</h1>
    <div class="card" style="padding:24px;background:#fff;border:1px solid #d5d2ce;border-radius:16px">
      <p class="sender" style="margin:0 0 16px;color:#69696e;font-size:14px;overflow-wrap:anywhere">From Lotline · {escape(sender)}</p>
      <p style="margin:0 0 16px">{escape(description)}</p>
      <a href="{escape(destination)}"
         style="display:block;border-radius:999px;background:#f44223;color:#171719;font-weight:700;line-height:44px;text-align:center;text-decoration:none">{escape(action)}</a>
    </div>
  </div>
</body>
</html>"""


async def auction_path(
    conn: AsyncConnection, kind: str, user_id: UUID, target_id: UUID
) -> str | None:
    if kind in ORDER_KINDS:
        owner = db.orders.c.buyer_id if kind == "won" else db.orders.c.seller_id
        order = select(db.orders.c.id).where(
            db.orders.c.id == target_id, owner == user_id
        )
        if kind == "unpaid":
            order = order.where(db.orders.c.status == "unpaid")
        elif kind == "payment_received":
            order = order.where(db.orders.c.status == "paid")
        return f"/orders/{target_id}" if await conn.scalar(order) else None

    bidder = (
        select(db.auction_bidders.c.bidder_number)
        .where(
            db.auction_bidders.c.auction_id == db.auctions.c.id,
            db.auction_bidders.c.user_id == user_id,
        )
        .scalar_subquery()
    )
    watching = (
        select(db.watches.c.auction_id)
        .where(
            db.watches.c.auction_id == db.auctions.c.id, db.watches.c.user_id == user_id
        )
        .exists()
    )
    lot = select(db.auctions.c.id).where(db.auctions.c.id == target_id)
    if kind == "listing_removed":
        lot = lot.where(db.auctions.c.status == "cancelled", bidder.is_not(None))
        return f"/verify/lots/{target_id}" if await conn.scalar(lot) else None
    if kind == "lost":
        lot = lot.where(
            db.auctions.c.status == "sold", bidder != db.auctions.c.leader_number
        )
    elif kind == "unsold":
        lot = lot.join(db.listings, db.listings.c.id == db.auctions.c.listing_id).where(
            db.auctions.c.status == "unsold", db.listings.c.seller_id == user_id
        )
    else:
        now = func.clock_timestamp()
        lot = lot.where(db.auctions.c.status == "live", db.auctions.c.ends_at > now)
        if kind == "outbid":
            lot = lot.where(bidder != db.auctions.c.leader_number)
        elif kind == "ending":
            lot = lot.where(
                db.auctions.c.ends_at <= now + timedelta(hours=1),
                bidder.is_not(None) | watching,
            )
    return f"/lots/{target_id}" if await conn.scalar(lot) else None
