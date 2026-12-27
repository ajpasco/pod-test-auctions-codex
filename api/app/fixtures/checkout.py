"""Development-only hosted provider on the API origin. No card input is transmitted."""

from datetime import UTC
from html import escape
from uuid import UUID

from fastapi import HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.auctions import clock
from app.db.features import auctions, listings, orders
from app.db.features import checkout_sessions as sessions
from app.payments.order_creation import checkout_open
from app.payments.stripe_client import Attempt, Hosted
from app.settings import Settings


async def seed(settings: Settings, _database: AsyncEngine) -> None:
    # The closing walkthrough creates the sample order.
    settings.require_local()


class LocalCheckout:
    def __init__(self, settings: Settings, session: AsyncSession):
        settings.require_local()
        self.host = settings.api_host
        self.session = session

    def link(self, attempt: Attempt) -> Hosted:
        # Same key, same simulated reference, including after a lost response.
        ref = "cs_test_" + attempt.idempotency_key.hex
        return Hosted(id=ref, status="open", url=f"{self.host}/__local/checkout/{ref}")

    async def create(self, attempt: Attempt) -> Hosted:
        return self.link(attempt)

    async def recover(self, attempt: Attempt) -> Hosted:
        return await self.retrieve(attempt)

    async def retrieve(self, attempt: Attempt) -> Hosted:
        hosted = self.link(attempt)
        if attempt.provider_session_id and attempt.provider_session_id != hosted.id:
            raise ValueError("Unexpected checkout session")
        if (await clock.db_now(self.session)).astimezone(UTC) >= attempt.expires_at:
            return await self.expire(attempt)
        return hosted

    async def expire(self, attempt: Attempt) -> Hosted:
        return Hosted(id="cs_test_" + attempt.idempotency_key.hex, status="expired")


async def hosted_page(
    settings: Settings,
    session: AsyncSession,
    user: UUID,
    ref: str,
    *,
    submit: bool,
    origin: str | None,
) -> HTMLResponse | RedirectResponse:
    if settings.production:
        raise HTTPException(404)
    if submit and origin != settings.api_host:
        raise HTTPException(403)
    # Same lock order as open/renew. A stale tab cannot submit twice.
    row = (
        await session.execute(
            select(
                orders,
                listings.c.title,
                sessions.c.expires_at,
                sessions.c.status.label("state"),
            )
            .select_from(orders.join(sessions).join(auctions).join(listings))
            .where(orders.c.buyer_id == user, sessions.c.provider_session_id == ref)
            .with_for_update(of=[orders, sessions])
        )
    ).one_or_none()
    if not row:
        raise HTTPException(404)
    back = f"{settings.app_host}/orders/{row.id}"
    now = (await clock.db_now(session)).astimezone(UTC)
    if (
        row.state != "open"
        or now >= row.expires_at
        or not checkout_open(row.status, row.available_at, row.due_at, now)
    ):
        return RedirectResponse(back, 303)
    if submit:
        await session.execute(
            sessions.update()
            .where(sessions.c.provider_session_id == ref)
            .values(status="complete")
        )
        await session.commit()
        return RedirectResponse(back + "?checkout=submitted", 303)
    amount = f"${row.final_price_cents // 100:,}.{row.final_price_cents % 100:02}"
    return HTMLResponse(
        PAGE.replace("TOTAL", amount)
        .replace("CANCEL", escape(back) + "?checkout=cancelled")
        .replace("TITLE", escape(row.title)),
        headers={"Referrer-Policy": "same-origin", "X-Frame-Options": "DENY"},
    )


# The inputs deliberately have no names. Only an empty POST leaves the page.
PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hosted test checkout</title>
<style>
*{box-sizing:border-box}body{color-scheme:light dark;margin:0;padding:32px 16px;
background:light-dark(#f5f4f1,#151516);color:light-dark(#171719,#fbf8f4);
font:16px/1.5 system-ui;font-variant-numeric:tabular-nums}
main{max-width:520px;margin:auto}h1,h2,p{margin:0;line-height:1.25;overflow-wrap:anywhere}
h1{margin-bottom:24px;letter-spacing:-.045em}form,label{display:grid;gap:6px;min-width:0}
form{background:light-dark(white,#222224);border:1px solid #aaa8;border-radius:16px;padding:20px;gap:16px}
.row{display:flex;flex-wrap:wrap;gap:12px}.row label{flex:1 1 120px}
label,button,a{font-weight:650}small{font-weight:400}input,button,a{font:inherit;
min-height:44px;min-width:0;border-radius:8px;padding:8px 12px;border:1px solid #888}
input{width:100%}button,a{display:flex;align-items:center;justify-content:center;
color:inherit;text-decoration:none;border-radius:32px;font-weight:650;cursor:pointer}
button{background:#f44223;color:#171719;border:none}a:hover,button:hover{box-shadow:inset 0 0 0 2px}
:focus-visible{outline:3px solid #478bff;outline-offset:3px}
.notice{padding:12px;border-radius:8px;background:#9992}#error{color:light-dark(#9a2819,#ff9a85)}
</style>
<main><h1>Hosted test checkout</h1>
<form method="post" autocomplete="off">
<h2>Stripe Checkout · Test mode</h2>
<p>TITLE</p><strong>Order total · TOTAL</strong>
<p class="notice">Offline checkout preview · Use the sample test details.</p>
<label>Card number <small>Sample test card</small><input readonly value="4242 4242 4242 4242"></label>
<div class="row"><label>Expiration <small>Required · MM / YY</small>
<input id="expiry" maxlength="7" aria-describedby="error"></label>
<label>Security code <small>Sample test code</small><input readonly value="123"></label></div>
<p id="error" role="alert" hidden>Enter a future expiration date.</p>
<div class="row"><button disabled>Pay TOTAL in test mode</button><a href="CANCEL">Cancel and return</a></div></form></main>
<script>
const expiry=document.querySelector('#expiry'), error=document.querySelector('#error'), pay=document.querySelector('button');
expiry.value='12 / '+String(new Date().getFullYear()+4).slice(-2);
pay.disabled=false;
document.querySelector('form').onsubmit=e=>{
 const match=/^(0[1-9]|1[0-2])\s*\/\s*(\d\d)$/.exec(expiry.value.trim());
 if(!match || new Date(2000+Number(match[2]),Number(match[1]),1)<=new Date()){
   e.preventDefault();error.hidden=false;expiry.setAttribute('aria-invalid','true');
   pay.textContent='Retry test payment';expiry.focus();return;
 }
 error.hidden=true;pay.disabled=true;pay.textContent='Submitting…';
};
</script></html>"""
