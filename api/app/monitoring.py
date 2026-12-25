import json
import logging
import sys
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import sentry_sdk

from app.build_info import load_artifact_settings
from app.settings import Settings

if TYPE_CHECKING:
    from sentry_sdk._types import Event

logger = logging.getLogger("lotline")


def _uvicorn_metadata_only(entry: logging.LogRecord) -> bool:
    # Starlette re-raises after the error handler sends its safe response.
    return not entry.exc_info


def configure_monitoring(settings: Settings) -> None:
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("uvicorn.error").addFilter(_uvicorn_metadata_only)
    if settings.sentry_dsn:
        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            release=settings.build_sha,
            environment=settings.environment,
            send_default_pii=False,
            default_integrations=False,
            before_send=_before_send,
        )


def safe_event(event: Mapping[str, object], service: str, operation: str) -> Event:
    event_id = event.get("event_id")
    return {
        "event_id": event_id if isinstance(event_id, str) else uuid4().hex,
        "level": "error",
        "message": f"Lotline {service}: {operation}",
        "fingerprint": ["lotline", service, operation],
        "tags": {"service": service, "operation": operation},
    }


def _before_send(event: Event, _hint: dict[str, Any]) -> Event:
    tags = event.get("tags") or {}
    service = tags.get("service", "")
    if service not in {"api", "worker"}:
        service = "api"
    operation = tags.get("operation", "")
    if operation not in {
        "alert_probe",
        "request_failed",
        "readiness_failed",
        "heartbeat_failed",
        "publication_failed",
        "publication_conflict",
        "mail_claim_overdue",
        "mail_worker_failed",
        "mail_reconciliation_failed",
        "mail_send_refused",
        "mail_send_uncertain",
    }:
        operation = "request_failed"
    filtered = safe_event(event, service, operation)
    filtered["timestamp"] = event.get("timestamp")
    filtered["release"] = event.get("release")
    filtered["environment"] = event.get("environment")
    return filtered


def record(
    service: str, operation: str, *, request_id: str, status: int, duration_ms: int
) -> None:
    logger.log(
        logging.ERROR if status >= 500 else logging.INFO,
        json.dumps(
            {
                "service": service,
                "operation": operation,
                "request_id": request_id,
                "status": status,
                "duration_ms": duration_ms,
            }
        ),
    )
    if status >= 500:
        sentry_sdk.capture_event(safe_event({}, service, operation))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=["api", "worker"])
    args = parser.parse_args()
    configure_monitoring(load_artifact_settings())
    record(
        args.service, "alert_probe", request_id=str(uuid4()), status=500, duration_ms=0
    )
    sentry_sdk.flush(timeout=5)
