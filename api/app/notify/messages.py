"""Recheck current state and render links using trusted identifiers."""

from datetime import datetime
from html import escape
from typing import Any
from urllib.parse import urlencode
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncConnection

from app.accounts.invites import ENROLLMENT_ISSUER
from app.auctions.eligibility import eligible_lot
from app.db import features as db
from app.notify.eligibility import recipient_email
from app.notify.outbox import ACCOUNT_TOKENS, account_token, token_hash
from app.notify.providers import Message
from app.settings import ConfigurationError, Settings, email

INVITE_TERMS = "This invitation can be used once within seven days."
ACCOUNT_MESSAGES = {
    "invite": (
        "/join",
        "You’re invited to Lotline",
        f"You’ve been invited to join Lotline. {INVITE_TERMS}",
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
ORDER_KINDS = {"won", "sold", "payment_received", "unpaid"}
CLOSE_KINDS = ORDER_KINDS | {"lost", "unsold"}


def ending_subject(title: str, seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes == 60:
        remaining = "One hour"
    elif seconds < 60:
        remaining = "Less than a minute"
    elif minutes == 1:
        remaining = "One minute"
    else:
        remaining = f"{minutes} minutes"
    return f"{remaining} left on {title}"


async def eligible_message(
    conn: AsyncConnection, settings: Settings, notice: Row[Any]
) -> Message | None:
    kind = notice.kind
    invitation: str | None = None
    heading = None
    card_heading = None
    action = None
    if kind in ACCOUNT_MESSAGES:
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
        path, subject, description = ACCOUNT_MESSAGES[kind]
        if is_invite:
            invitation = address
            if notice.user_id != ENROLLMENT_ISSUER:
                inviter = await conn.scalar(
                    select(db.users.c.display_name).where(
                        db.users.c.id == notice.user_id, db.users.c.is_admin
                    )
                )
                if inviter:
                    description = (
                        f"{inviter} invited you to join Lotline. {INVITE_TERMS}"
                    )
        action = {
            "invite": "Accept invite",
            "confirmation": "Confirm email",
            "reset": "Reset password",
        }[kind]
        path = f"{path}?{urlencode({'token': token})}"
    else:
        if notice.target_id is None:
            return None
        if kind not in ORDER_KINDS:
            if kind not in {"ending", "outbid", "listing_removed", "lost", "unsold"}:
                return None
            lot = await eligible_lot(conn, kind, notice.user_id, notice.target_id)
            if lot is None:
                return None
            if kind == "ending":
                if lot.remaining is None:
                    return None
                subject = ending_subject(lot.title, lot.remaining.total_seconds())
                description = (
                    "Follow the current price and closing time on the lot page."
                )
                action = "View auction"
            elif kind == "outbid":
                subject = "You’ve been outbid"
                description = f"{lot.title} · Lot {lot.lot_number}"
                action = "View auction"
            elif kind == "listing_removed":
                subject = "Listing removed"
                heading = f"{lot.title} was removed"
                description = (
                    "Listing removed by an administrator. "
                    "The cancellation appears in the public auction record."
                )
                action = "View cancellation"

        destination = await auction_path(conn, kind, notice.user_id, notice.target_id)
        if destination is None:
            return None
        path = destination
        if kind in CLOSE_KINDS:
            subject, description, action = await close_message(
                conn, kind, notice.target_id
            )
            if kind == "unpaid":
                card_heading = subject
                subject = "Your order is unpaid"

    # Read access and preferences together after the last awaited event lookup.
    member: str | None
    if invitation is not None and notice.user_id == ENROLLMENT_ISSUER:
        # This issuer has no mailbox. The single-use invite supplies the address.
        member = invitation
    else:
        member = await recipient_email(conn, notice.user_id, kind)
    if not member:
        return None
    try:
        recipient = email(
            invitation if invitation is not None else member,
            "mail recipient",
            production=settings.production,
        )
    except ConfigurationError:
        return None
    destination = f"{settings.app_host}{path}"
    body = f"{description}\n\n{destination}"
    if heading or card_heading:
        body = f"{heading or card_heading}\n\n{body}"
    if action:
        sender = settings.mail_from or "notifications@lotline.test"
        return Message(
            recipient,
            subject[:120],
            body,
            message_html(
                heading or subject,
                description,
                destination,
                sender,
                action,
                card_heading=card_heading,
            ),
        )
    return Message(recipient, subject, body)


def dollars(price: int) -> str:
    return f"${price // 100:,}.{price % 100:02}"


def mail_deadline(instant: datetime, separator: str = ", ") -> str:
    # Static mail has no viewer time zone. Label the Eastern offset for this date.
    local = instant.astimezone(ZoneInfo("America/New_York"))
    return local.strftime("%b %-d") + separator + local.strftime("%-I:%M %p %Z")


async def close_message(
    conn: AsyncConnection, kind: str, target: UUID
) -> tuple[str, str, str]:
    statement = select(
        db.listings.c.title, db.auctions.c.current_price_cents
    ).select_from(db.auctions.join(db.listings))
    if kind in ORDER_KINDS:
        order = (
            await conn.execute(
                statement.join(db.orders)
                .add_columns(db.orders.c.final_price_cents, db.orders.c.due_at)
                .where(db.orders.c.id == target)
            )
        ).one()
        price = dollars(order.final_price_cents)
        if kind == "payment_received":
            return (
                "Test payment received",
                f"The {order.title} order has a confirmed test payment of {price}.",
                "View paid order",
            )
        if kind == "unpaid":
            deadline = mail_deadline(order.due_at, " at ")
            return (
                f"The {order.title} order is unpaid",
                f"The test payment window for {price} ended on {deadline}.",
                "View order",
            )
        if kind == "sold":
            return (
                f"Your {order.title} sold",
                f"The accepted winning price is {price}. The test payment window is 48 hours.",
                "View seller order",
            )
        deadline = mail_deadline(order.due_at)
        return (
            f"You won {order.title}",
            f"The final price is {price}. Complete test checkout by {deadline}.",
            "Open order",
        )
    lot = (await conn.execute(statement.where(db.auctions.c.id == target))).one()
    if kind == "lost":
        return (
            f"You didn’t win {lot.title}",
            f"The {lot.title} sold for {dollars(lot.current_price_cents)}.",
            "Verify result",
        )
    return (
        f"Your {lot.title} auction ended",
        "The auction closed without any accepted bids.",
        "View result",
    )


def message_html(
    subject: str,
    description: str,
    destination: str,
    sender: str,
    action: str,
    card_heading: str | None = None,
) -> str:
    title = ""
    if card_heading:
        title = (
            '<h2 style="margin:0 0 16px;font-size:20px;line-height:1.25;'
            'letter-spacing:-.02em;overflow-wrap:anywhere">'
            f"{escape(card_heading)}</h2>"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(subject)}</title>
  <style>
    a:hover {{ box-shadow: inset 0 0 0 2px currentColor; }}
    a:focus-visible {{ outline: 3px solid #164da8; outline-offset: 3px; }}
    @media (max-width: 670px) {{
      .shell {{ padding: 24px 16px !important; }}
      .card {{ padding: 16px !important; }}
    }}
    @media (prefers-color-scheme: dark) {{
      body {{ background: #151516 !important; color: #fbf8f4 !important; }}
      .card {{ background: #222224 !important; border-color: #626068 !important; }}
      .sender {{ color: #c2bec0 !important; }}
      a:focus-visible {{ outline-color: #b3cdff; }}
    }}
  </style>
</head>
<body style="margin:0;background:#f5f4f1;color:#171719;font:16px/1.5 Geist,system-ui,sans-serif">
  <div class="shell" style="box-sizing:border-box;max-width:1440px;margin:0 auto;padding:32px 16px;padding-inline:clamp(16px,5.4vw,78px)">
    <h1 style="margin:0 0 16px;font-size:32px;line-height:1.1;letter-spacing:-.045em;overflow-wrap:anywhere">{escape(subject)}</h1>
    <div class="card" style="box-sizing:border-box;max-width:472px;margin:0 auto;padding:24px;background:#fff;border:1px solid #d5d2ce;border-radius:16px">
      <p class="sender" style="margin:0 0 16px;color:#69696e;font-size:14px;overflow-wrap:anywhere">From Lotline · {escape(sender)}</p>
      {title}<p style="margin:0 0 16px;overflow-wrap:anywhere">{escape(description)}</p>
      <a href="{escape(destination)}"
         style="display:block;border-radius:999px;background:#f44223;color:#171719;font-weight:650;line-height:44px;text-align:center;text-decoration:none">{escape(action)}</a>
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

    return (
        f"/verify/lots/{target_id}"
        if kind == "listing_removed"
        else f"/lots/{target_id}"
    )
