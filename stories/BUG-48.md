# BUG-48 · Use the same PostgreSQL host and port for mail and readiness

Severity: medium
Category: deploy
Status: fixed
Owner: STR-9

## Verification

[Independent STR-9 QA](../.pod/reports/STR-9-qa-20261225T002119Z.md) verified the fix. Ordinary and query-form PostgreSQL URLs passed readiness and delivered one invitation through the local worker.

## Evidence

The [fifth independent STR-2 review](../.pod/reports/STR-2-review-20261224T060159Z.md) found at `api/app/worker.py:96` and `:182` that SQLAlchemy splits a query-form host and port for the heartbeat, while the mail queue passes the combined value to Psycopg as a hostname. The static review predicted healthy readiness alongside repeated mail queue retries.

The [first independent STR-2 QA](../.pod/reports/STR-2-qa-20261224T064039Z.md) reproduced the case with isolated PostgreSQL and a synthetic invitation. API readiness returned HTTP 200 while DNS retries continued and the invitation was still pending after 32 seconds.

## Local reproduction

1. Use the README setup in the story worktree with its own local PostgreSQL and synthetic mail fixtures. Confirm a control invitation reaches the local inbox with the default URL.
2. Use the same local database and credentials but express the endpoint in the URL query as `host=localhost%3A<isolated-port>`, substituting that worktree’s actual PostgreSQL port. Start the API and worker with that URL and queue a fresh fixture invitation. Use no live mail provider.
3. Check API `/healthz`, the worker’s pool retries, and the local inbox after the poll and retry interval. Compare readiness with whether the queued message reaches the inbox.

## Expected outcome

Readiness and the queue connect to the same host and port. The fresh invitation reaches the local inbox exactly once. Preserve ordinary host syntax and recovery after transient database outages. Address in [STR-9](STR-9.md), the next planned change to the worker entry point.
