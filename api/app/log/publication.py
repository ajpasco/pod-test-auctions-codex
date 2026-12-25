"""Use the public export verbatim and pin the link to the file's commit."""

import base64
import json
import re
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import auctions, listings, published_fingerprints
from app.fixtures import publication as fixture
from app.routers.contracts import Publication, PublicEvidence
from app.settings import Settings, required, setting


class Conflict(ValueError):
    """The deterministic path already holds a different record."""


def repository() -> str:
    return required(setting, "FINGERPRINT_REPO", r"[\w.-]+/[\w.-]+")


def client(settings: Settings) -> httpx.AsyncClient:
    if not settings.production:
        return fixture.client(settings)
    token = required(setting, "FINGERPRINT_REPO_TOKEN")
    return httpx.AsyncClient(
        base_url=f"https://api.github.com/repos/{repository()}/",
        headers={"Authorization": f"Bearer {token}"},
        timeout=8,
    )


def commit(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{40}", value):
        raise ValueError("Invalid commit")
    return value


async def publish(settings: Settings, log: PublicEvidence) -> str:
    path = f"auctions/{log.auction_id}.json"
    content = json.dumps(
        log.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, indent=2
    ).encode()
    async with client(settings) as github:
        info = (
            (await github.get(str(github.base_url).rstrip("/")))
            .raise_for_status()
            .json()
        )
        if info["private"] is not False:
            raise ValueError("Public repository required")
        endpoint = f"contents/{path}"
        raw = {"Accept": "application/vnd.github.raw+json"}
        existing = await github.get(endpoint, headers=raw)
        if existing.status_code != 404:
            if existing.raise_for_status().content != content:
                raise Conflict
            history = (
                (await github.get("commits", params={"path": path, "per_page": 1}))
                .raise_for_status()
                .json()
            )
            if not isinstance(history, list) or not history:
                raise ValueError("Invalid commit history")
            sha = commit(history[0]["sha"])
            pinned = await github.get(endpoint, params={"ref": sha}, headers=raw)
            if pinned.raise_for_status().content != content:
                raise Conflict
            return sha
        # Contents requires the existing blob SHA to replace a file. Never send one.
        created = await github.put(
            endpoint,
            json={
                "message": f"Publish auction {log.auction_id}",
                "content": base64.b64encode(content).decode("ascii"),
            },
        )
        if created.raise_for_status().status_code != 201:
            raise ValueError("Unexpected publication response")
        return commit(created.json()["commit"]["sha"])


async def publication(
    session: AsyncSession, settings: Settings, auction: UUID
) -> Publication:
    p = published_fingerprints.c
    row = (
        await session.execute(
            select(p.commit_sha, p.retry_at)
            .select_from(published_fingerprints.join(auctions).join(listings))
            .where(p.auction_id == auction, listings.c.status == "published")
        )
    ).one_or_none()
    unavailable = Publication(status="unavailable", url=None)
    if row is None or row.retry_at:
        return unavailable
    if not row.commit_sha:
        return Publication(status="pending", url=None)
    sha = row.commit_sha
    if settings.production:
        url = f"https://github.com/{repository()}/blob/{sha}/auctions/{auction}.json"
    else:
        if await fixture.read(settings, auction, sha) is None:
            return unavailable
        url = f"/verify/lots/{auction}/published/{sha}"
    return Publication(status="published", url=url)


async def local_copy(
    session: AsyncSession, settings: Settings, auction: UUID, sha: str
) -> PublicEvidence:
    missing = HTTPException(404, "Published copy unavailable.")
    if settings.production:
        raise missing
    stored = await session.scalar(
        select(published_fingerprints.c.commit_sha).where(
            published_fingerprints.c.auction_id == auction
        )
    )
    if not stored or stored != sha:
        raise missing
    data = await fixture.read(settings, auction, sha)
    if data is None:
        raise missing
    return PublicEvidence.model_validate_json(data)
