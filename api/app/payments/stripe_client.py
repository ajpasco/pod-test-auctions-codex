"""Hosted Stripe Checkout in test mode. Browser returns are never proof of payment."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel

from app.settings import Settings


class Attempt(BaseModel):
    order_id: UUID
    idempotency_key: UUID
    created_at: datetime
    expires_at: datetime
    final_price_cents: int
    title: str
    provider_session_id: str | None


class Hosted(BaseModel):
    id: str
    status: Literal["open", "expired", "complete"]
    url: str | None = None
    payment_intent: str | None = None


class StripeCheckout:
    def __init__(self, settings: Settings):
        key = settings.stripe_secret_key
        if not key or not key.startswith(("sk_test_", "rk_test_")):
            raise ValueError("Test credentials required")
        self.headers = {"Authorization": f"Bearer {key}"}
        self.app_host = settings.app_host

    async def request(
        self,
        method: str,
        suffix: str = "",
        *,
        data: dict[str, str] | None = None,
        key: UUID | None = None,
        params: dict[str, str] | None = None,
    ) -> dict[str, object]:
        headers = dict(self.headers)
        if key:
            headers["Idempotency-Key"] = str(key)
        async with httpx.AsyncClient(timeout=4) as client:
            response = await client.request(
                method,
                "https://api.stripe.com/v1/checkout/sessions" + suffix,
                headers=headers,
                data=data,
                params=params,
            )
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict):
            raise ValueError("Invalid Stripe response")
        return body

    def validate(self, attempt: Attempt, body: dict[str, object]) -> Hosted:
        hosted = Hosted.model_validate(body)
        if (
            body.get("livemode") is not False
            or not hosted.id.startswith("cs_test_")
            or (
                attempt.provider_session_id and hosted.id != attempt.provider_session_id
            )
            or body.get("client_reference_id") != str(attempt.order_id)
            or (hosted.status == "expired" and body.get("payment_status") != "unpaid")
            or body.get("currency") != "usd"
            or body.get("amount_total") != attempt.final_price_cents
            or body.get("expires_at") != int(attempt.expires_at.timestamp())
            or (
                hosted.status == "open"
                and not (hosted.url or "").startswith("https://checkout.stripe.com/")
            )
        ):
            raise ValueError("Unexpected checkout session")
        return hosted

    async def create(self, attempt: Attempt) -> Hosted:
        order = str(attempt.order_id)
        back = f"{self.app_host}/orders/{order}"
        data = {
            "mode": "payment",
            "payment_method_types[0]": "card",
            "client_reference_id": order,
            "metadata[attempt]": str(attempt.idempotency_key),
            "payment_intent_data[metadata][order_id]": order,
            "success_url": back + "?checkout=submitted",
            "cancel_url": back + "?checkout=cancelled",
            "expires_at": str(int(attempt.expires_at.timestamp())),
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][unit_amount]": str(attempt.final_price_cents),
            "line_items[0][price_data][currency]": "usd",
            "line_items[0][price_data][product_data][name]": attempt.title,
        }
        return self.validate(
            attempt, await self.request("POST", data=data, key=attempt.idempotency_key)
        )

    async def recover(self, attempt: Attempt) -> Hosted | None:
        # After an ambiguous response, search before retrying. Stripe can prune
        # idempotency keys after 24h, even though the order is still due.
        params = {
            "created[gte]": str(
                int(attempt.created_at.astimezone(UTC).timestamp()) - 60
            ),
            "limit": "100",
        }
        while True:
            page = await self.request("GET", params=params)
            items = page.get("data")
            if not isinstance(items, list) or not isinstance(
                page.get("has_more"), bool
            ):
                raise ValueError("Invalid Stripe history")
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("Invalid Stripe session")
                metadata = item.get("metadata")
                if isinstance(metadata, dict) and metadata.get("attempt") == str(
                    attempt.idempotency_key
                ):
                    return self.validate(attempt, item)
            if not page["has_more"]:
                return None
            if not items or not isinstance(items[-1].get("id"), str):
                raise ValueError("Invalid Stripe pagination")
            params["starting_after"] = items[-1]["id"]

    async def retrieve(self, attempt: Attempt) -> Hosted:
        return self.validate(
            attempt, await self.request("GET", f"/{attempt.provider_session_id}")
        )

    async def expire(self, attempt: Attempt) -> Hosted:
        return self.validate(
            attempt,
            await self.request("POST", f"/{attempt.provider_session_id}/expire"),
        )

    async def payment_session(self, payment: str) -> dict[str, object]:
        # PaymentIntent metadata identifies the order, not the Checkout attempt.
        page = await self.request("GET", params={"payment_intent": payment})
        items = page.get("data")
        if (
            not isinstance(items, list)
            or len(items) != 1
            or not isinstance(items[0], dict)
        ):
            raise ValueError("Missing payment session")
        return items[0]
