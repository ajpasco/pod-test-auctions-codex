from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from app.auctions.lifecycle import Published, PublishRequest, publish
from app.dependencies import (
    CurrentUser,
    DatabaseSession,
    expected_member,
    require_confirmed,
    settings_for,
)
from app.listings import drafts
from app.listings.photos import TYPES, Storage
from app.routers._reserved import member_write

router = APIRouter(prefix="/api", tags=["listings"])
write = [*member_write, Depends(require_confirmed)]


@router.post("/listings", operation_id="createDraft", dependencies=member_write)
async def create_draft(
    body: drafts.Draft, request: Request, session: DatabaseSession, user: CurrentUser
) -> drafts.Saved:
    # A retained form needs the account-change notice before any confirmation prompt.
    await expected_member(request, user)
    await require_confirmed(user)
    return await drafts.save(session, settings_for(request), user.id, body)


@router.patch("/listings/{id}", operation_id="updateDraft", dependencies=write)
async def update_draft(
    id: UUID,
    body: drafts.UpdateDraft,
    request: Request,
    session: DatabaseSession,
    user: CurrentUser,
) -> drafts.Saved:
    return await drafts.save(session, settings_for(request), user.id, body, id)


@router.post("/listings/{id}/preview", operation_id="previewDraft", dependencies=write)
async def preview_draft(
    id: UUID, request: Request, session: DatabaseSession, user: CurrentUser
) -> drafts.Preview:
    return await drafts.preview(session, settings_for(request), user.id, id)


@router.post(
    "/listings/{id}/publish", operation_id="publishListing", dependencies=write
)
async def publish_listing(
    id: UUID, body: PublishRequest, session: DatabaseSession, user: CurrentUser
) -> Published:
    return await publish(session, user.id, id, body.revision)


# Isolated local substitute for the two R2 buckets. No original GET route.
def local(request: Request) -> Storage:
    settings = settings_for(request)
    if settings.production:
        raise HTTPException(404)
    return Storage(settings)


@router.api_route(
    "/local-media/original/{id}/{size}/{kind}",
    methods=["OPTIONS", "PUT"],
    include_in_schema=False,
)
async def put_local(
    request: Request, id: UUID, size: int, kind: str, expires: int, signature: str
) -> Response:
    store = local(request)
    origin = store.settings.app_host
    if request.headers.get("origin") != origin or "image/" + kind not in TYPES:
        raise HTTPException(403)
    if request.method == "PUT":
        await run_in_threadpool(
            store.local,
            f"original/{id}/{size}/{kind}",
            expires,
            signature,
            await request.body(),
        )
    return Response(
        status_code=204,
        headers={
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "PUT",
            "Access-Control-Allow-Headers": "content-type",
        },
    )


@router.get("/local-media/{id}.webp", include_in_schema=False)
async def private_photo(
    request: Request, id: UUID, expires: int, signature: str
) -> Response:
    data = await run_in_threadpool(
        local(request).local, f"{id}.webp", expires, signature, None
    )
    return Response(
        data,
        media_type="image/webp",
        headers={"Access-Control-Allow-Origin": settings_for(request).app_host},
    )


@router.get("/local-media/public/{id}.webp", include_in_schema=False)
async def public_photo(request: Request, id: UUID) -> Response:
    data = await run_in_threadpool(
        local(request).local, f"public/{id}.webp", 0, "", None
    )
    return Response(
        data,
        media_type="image/webp",
        headers={"Access-Control-Allow-Origin": settings_for(request).app_host},
    )


@router.get("/listings/eligibility", operation_id="canSell")
async def can_sell(session: DatabaseSession, user: CurrentUser) -> bool:
    return await drafts.eligible(session, user.id)
