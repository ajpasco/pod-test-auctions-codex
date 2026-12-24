# BUG-48 · Use the same PostgreSQL host and port for mail and readiness

Severity: medium
Category: deploy
Status: open
Owner: STR-9

## Evidence

The [fifth independent STR-2 review](../.pod/reports/STR-2-review-20261224T060159Z.md) found at `api/app/worker.py:96` and `:182` that SQLAlchemy splits a query-form host and port for the heartbeat, while the mail queue passes the combined value to Psycopg as a hostname. The review predicts a healthy readiness response alongside permanent mail queue retries. This is static evidence, not an observed runtime result.

## Local reproduction to verify

1. Use the README setup in the story worktree with its own local PostgreSQL and synthetic mail fixtures. Confirm a control invitation reaches the local inbox with the default URL.
2. Use the same local database and credentials but express the endpoint in the URL query as `host=localhost%3A<isolated-port>`, substituting that worktree’s actual PostgreSQL port. Start the API and worker with that URL and queue a fresh fixture invitation. Use no live mail provider.
3. Check API `/healthz`, the worker’s pool retries, and the local inbox after the poll and retry interval. The predicted defect is healthy readiness and the absence of the queued message.

## Expected outcome

Readiness and the queue connect to the same host and port. The fresh invitation reaches the local inbox exactly once. Preserve ordinary host syntax and recovery after transient database outages. Address in [STR-9](STR-9.md), the next planned change to the worker entry point.
