"""Postmark and the existing local inbox implement the same delivery contract."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.models import BaselineMail
from app.settings import ConfigurationError, Settings


@dataclass(frozen=True, repr=False)
class Message:
    recipient: str
    subject: str
    body: str
    html_body: str | None = None


class Refused(Exception):
    """Postmark explicitly rejected the submission."""


class Uncertain(Exception):
    """The provider might have accepted the submission."""


class HistoryUnavailable(Exception):
    """Provider history could not be checked conclusively."""


class MailProvider(Protocol):
    async def send(self, identifier: UUID, message: Message) -> str: ...

    async def find(self, identifier: UUID) -> str | None: ...


METADATA_KEY = "notification_id"


def message_id(payload: dict[str, object]) -> str:
    value = payload.get("MessageID")
    if not isinstance(value, str):
        raise ValueError("Missing provider message ID")
    return str(UUID(value))


class Postmark:
    def __init__(self, client: httpx.AsyncClient, sender: str):
        self.client = client
        self.sender = sender

    async def send(self, identifier: UUID, message: Message) -> str:
        payload: dict[str, object] = {
            "From": self.sender,
            "To": message.recipient,
            "Subject": message.subject,
            "TextBody": message.body,
            "MessageStream": "outbound",
            "TrackOpens": False,
            "TrackLinks": "None",
            "Metadata": {METADATA_KEY: str(identifier)},
        }
        if message.html_body is not None:
            payload["HtmlBody"] = message.html_body
        try:
            async with asyncio.timeout(8):
                response = await self.client.post("/email", json=payload)
            # Postmark documents these statuses as request refusals.
            if response.status_code in {401, 413, 415, 422, 429}:
                raise Refused
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict) and payload.get("ErrorCode") == 0:
                    return message_id(payload)
        except httpx.RequestError, ValueError, TimeoutError:
            raise Uncertain from None
        raise Uncertain

    async def find(self, identifier: UUID) -> str | None:
        try:
            async with asyncio.timeout(8):
                response = await self.client.get(
                    "/messages/outbound",
                    params={
                        "count": 2,
                        "offset": 0,
                        "messagestream": "outbound",
                        f"metadata_{METADATA_KEY}": str(identifier),
                    },
                )
            response.raise_for_status()
            payload = response.json()
            if isinstance(payload, dict):
                messages = payload.get("Messages")
                total = payload.get("TotalCount")
                if total == 0 and messages == []:
                    return None
                if total == 1 and isinstance(messages, list) and len(messages) == 1:
                    entry = messages[0]
                    if (
                        isinstance(entry, dict)
                        and isinstance(metadata := entry.get("Metadata"), dict)
                        and metadata.get(METADATA_KEY) == str(identifier)
                    ):
                        return message_id(entry)
        except httpx.HTTPError, ValueError, TimeoutError:
            raise HistoryUnavailable from None
        raise HistoryUnavailable


class LocalMail:
    def __init__(self, database: AsyncEngine):
        self.database = database

    async def send(self, identifier: UUID, message: Message) -> str:
        async with self.database.begin() as conn:
            await conn.execute(
                insert(BaselineMail)
                .values(
                    id=str(identifier),
                    recipient=message.recipient,
                    subject=message.subject,
                    body=message.body,
                    html_body=message.html_body,
                )
                .on_conflict_do_nothing(index_elements=[BaselineMail.id])
            )
        return str(identifier)

    async def find(self, identifier: UUID) -> str | None:
        async with self.database.connect() as conn:
            result: str | None = await conn.scalar(
                select(BaselineMail.id).where(BaselineMail.id == str(identifier))
            )
            return result


@asynccontextmanager
async def mail_provider(
    settings: Settings, database: AsyncEngine
) -> AsyncIterator[MailProvider]:
    if not settings.production:
        yield LocalMail(database)
        return
    if settings.mail_from is None or settings.postmark_token is None:
        raise ConfigurationError("Postmark worker settings are missing")
    async with httpx.AsyncClient(
        base_url="https://api.postmarkapp.com",
        headers={
            "X-Postmark-Server-Token": settings.postmark_token,
            "Accept": "application/json",
        },
        timeout=5.0,
        trust_env=False,
    ) as client:
        yield Postmark(client, settings.mail_from)
