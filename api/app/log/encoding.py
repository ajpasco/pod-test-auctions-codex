import hashlib
import json
from datetime import UTC, datetime


def instant(value: datetime) -> str:
    return (
        value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")
    )


def canonical(event: dict[str, object]) -> bytes:
    return json.dumps(
        event,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def fingerprint(previous: str, event: dict[str, object]) -> str:
    return hashlib.sha256(previous.encode("ascii") + canonical(event)).hexdigest()
