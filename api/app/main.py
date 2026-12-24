from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import monotonic
from typing import Any, cast
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from psycopg import AsyncConnection
from psycopg.rows import TupleRow
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.accounts.invites import INVALID_INVITE_EMAIL
from app.accounts.login import INVALID_CREDENTIALS
from app.build_info import load_artifact_settings
from app.db.engine import create_database
from app.db.isolation import IDENTITY_PATH, TestDatabase
from app.dependencies import database_for, settings_for
from app.errors import SAFE_FAILURE
from app.health import Health, read_health
from app.monitoring import configure_monitoring, record
from app.routers import (
    admin_accounts,
    admin_audit,
    admin_invites,
    admin_listings,
    admin_ratings,
    bids,
    catalog,
    checkout,
    confirmation,
    deletion,
    join,
    listings,
    live,
    my_bids,
    notifications,
    orders,
    password_reset,
    position,
    preferences,
    profiles,
    ratings,
    receipts,
    seller_listings,
    sessions,
    stripe_events,
    verification,
    watches,
)
from app.routers.example import router
from app.settings import ConfigurationError, Settings


class AlertProbe(RuntimeError):
    """A local fault used to exercise the sanitized HTTP error boundary."""


class LotlineAPI(FastAPI):
    def openapi(self) -> dict[str, Any]:
        schema = super().openapi()
        # OpenAPI describes HTTP. Keep the WebSocket contract in a vendor extension.
        schema["x-websockets"] = live.SOCKET_CONTRACTS
        return schema


class Version(BaseModel):
    sha: str


def create_app(
    settings: Settings | None = None, database: AsyncEngine | None = None
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        configured = settings or load_artifact_settings()
        engine = database or create_database(configured)
        application.state.settings = configured
        application.state.database = engine
        configure_monitoring(configured)
        try:
            yield
        finally:
            if database is None:
                await engine.dispose()

    app = LotlineAPI(
        title="Lotline API",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.database = database
    app.include_router(router)
    for feature in (
        admin_accounts,
        admin_audit,
        admin_invites,
        admin_listings,
        admin_ratings,
        bids,
        catalog,
        checkout,
        confirmation,
        deletion,
        join,
        listings,
        live,
        my_bids,
        notifications,
        orders,
        password_reset,
        position,
        preferences,
        profiles,
        ratings,
        receipts,
        seller_listings,
        sessions,
        stripe_events,
        verification,
        watches,
    ):
        app.include_router(feature.router)

    @app.middleware("http")
    async def request_metadata(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = str(uuid4())
        started = monotonic()
        request.state.request_id = request_id
        request.state.started = started
        operation = "request_failed"
        try:
            response = await call_next(request)
            if request.url.path == "/healthz":
                operation = (
                    "readiness_failed" if response.status_code == 503 else "health"
                )
            elif response.status_code < 500:
                operation = "request"
        except AlertProbe:
            operation = "alert_probe"
            response = JSONResponse(status_code=500, content={"detail": SAFE_FAILURE})
        except SQLAlchemyError:
            response = JSONResponse(status_code=503, content={"detail": SAFE_FAILURE})
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "private, no-store"
        record(
            "api",
            operation,
            request_id=request_id,
            status=response.status_code,
            duration_ms=round((monotonic() - started) * 1000),
        )
        return response

    @app.exception_handler(500)
    async def unexpected_failure(request: Request, _error: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", str(uuid4()))
        started = getattr(request.state, "started", monotonic())
        record(
            "api",
            "request_failed",
            request_id=request_id,
            status=500,
            duration_ms=round((monotonic() - started) * 1000),
        )
        return JSONResponse(
            status_code=500,
            content={"detail": SAFE_FAILURE},
            headers={
                "X-Request-ID": request_id,
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, no-store",
            },
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        request: Request, _error: RequestValidationError
    ) -> JSONResponse:
        endpoint = request.scope.get("endpoint")
        detail = "Invalid request"
        if endpoint is sessions.sign_in:
            detail = INVALID_CREDENTIALS
        elif endpoint is admin_invites.invite_member:
            detail = INVALID_INVITE_EMAIL
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.get("/healthz", operation_id="apiHealth", responses={503: {"model": Health}})
    async def health(request: Request, response: Response) -> Health:
        state = await read_health(
            database_for(request), settings_for(request).worker_heartbeat_key
        )
        if state.status != "ok":
            response.status_code = 503
        return state

    @app.get("/version", operation_id="apiVersion")
    async def version(request: Request) -> Version:
        return Version(sha=settings_for(request).build_sha)

    @app.get(IDENTITY_PATH, include_in_schema=False, response_class=PlainTextResponse)
    async def test_database_identity(request: Request) -> str:
        configured = settings_for(request)
        if configured.environment != "test":
            raise HTTPException(404, "Unavailable")
        try:
            target = TestDatabase.load(configured)
            async with database_for(request).connect() as connection:
                raw = await connection.get_raw_connection()
                return await target.verify(
                    cast(AsyncConnection[TupleRow], raw.driver_connection)
                )
        except ConfigurationError, SQLAlchemyError:
            raise HTTPException(503, "Test database unavailable") from None

    @app.get("/__local/error", include_in_schema=False)
    async def local_error(request: Request) -> None:
        if settings_for(request).production:
            raise HTTPException(404, "Unavailable")
        raise AlertProbe("Synthetic error")

    return app


app = create_app()
