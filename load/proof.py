"""Check a redacted operator record. Never authorizes release."""

import json
import math
import sys
from pathlib import Path

PROOFS = [
    "rush",
    "restart",
    "seller",
    "repeated",
    "delayed",
    "tamper",
    "permissions",
    "privacy",
    "tie",
    "identity",
    "cancel",
    "deletion",
    "load",
    "search",
    "restore",
    "rollback",
    "scans",
    "mockup",
    "github",
    "admin",
]


def within(value, limit):
    return type(value) in (int, float) and 0 <= value <= limit


def recovery_ok(record):
    required = (
        "private previous_night isolated keys photos deletions compatible ready "
        "heartbeat catch_up uninterrupted broken_release bids_equal results_equal"
    )
    return (
        all(record.get(key) is True for key in required.split())
        and record.get("outbound") is False
        and within(record.get("rollback_seconds"), 600)
    )


def cards_ok(cards):
    expected = [
        {
            "maximum": n,
            "second": n,
            "hosted": True,
            "charges": [n],
            "fee": 5000000,
            "seller": n - 5000000,
        }
        for n in (99999999, 100000000)
    ]
    return cards == expected


def clock_ok(rows):
    # All times are offsets from that order's whole-second UTC expiry.
    # Event creation alone is never evidence of provider confirmation.
    expected = {
        (renewed, fractional, t)
        for renewed in (False, True)
        for fractional in (False, True)
        for t in (-1, 0, 0.25, 1)
    }
    if len(rows) != len(expected):
        return False
    for row in rows:
        t = row.get("confirmed")
        case = (row.get("renewed"), row.get("fractional"), t)
        if case not in expected:
            return False
        expected.remove(case)
        arrival = row.get("arrival")
        if (
            row.get("signed") != math.floor(t)
            or not within(arrival, math.inf)
            or not math.isfinite(arrival)
            or arrival <= max(0, t)
            or row.get("corrections") != int(t < 0)
            or row.get("paid") is not (t < 0)
        ):
            return False
    return not expected


def holds(record):
    failures = [name for name in PROOFS if record.get("proofs", {}).get(name) != "pass"]
    event = record.get("event", {})
    if not (event.get("completed") is True and event.get("invited", 0) > 0):
        failures.append("invited event")
    closed = record.get("closed", [])
    if (
        not closed
        or len(set(closed)) != len(closed)
        or sorted(closed) != sorted(record.get("verified", []))
    ):
        failures.append("closed lots")
    if record.get("high") != 0:
        failures.append("high severity scan")
    for source in ("web", "api", "worker"):
        if not within(record.get("alerts", {}).get(source), 300):
            failures.append(source + " inbox")
    if not within(record.get("page_p95"), 2000):
        failures.append("page p95")
    if record.get("listings") != 100000 or not within(record.get("search_p95"), 1000):
        failures.append("search p95")
    for name, total in (("load", 3000), ("rush", 200)):
        run = record.get(name, {})
        codes = run.get("responses", {})
        if codes.get("503"):
            failures.append(name + " bid 503 critical, founder decision")
        if (
            run.get("reconciled") is not True
            or not codes.get("200")
            or codes.get("200") != run.get("accepted")
            or sum(codes.values()) != total
            or set(codes) - {"200", "409", "422"}
            or any(type(v) is not int or v < 0 for v in codes.values())
        ):
            failures.append(name + " submissions")
    if record.get("rush", {}).get("accounts") != 50:
        failures.append("rush accounts")
    load = record.get("load", {})
    if (
        load.get("viewers") != 1000
        or load.get("replicas") != 2
        or load.get("seconds") != 60
        or load.get("accepted") != 3000
        or not within(load.get("bid_p95"), 500)
        or not all(within(load.get(k), 1000) for k in ("public_max", "private_max"))
    ):
        failures.append("two-replica load")
    if not recovery_ok(record.get("recovery", {})):
        failures.append("restore and rollback")
    if not cards_ok(record.get("cards")):
        failures.append("founder review of hosted card limits")
    if not clock_ok(record.get("clock", [])):
        failures.append("founder review of provider clock")
    return failures


if __name__ == "__main__":
    try:
        reasons = holds(json.loads(Path(sys.argv[1]).read_text()))
    except (AttributeError, TypeError, ValueError, IndexError, OSError):
        sys.exit("HOLD — invalid or missing record")
    if reasons:
        sys.exit("HOLD — " + ", ".join(reasons))
    print("Evidence checks passed. Separate founder approval required.")
