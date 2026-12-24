# BUG-49 · Reject invalid PostgreSQL SSL mode without logging its value

Severity: medium
Category: deploy
Status: open
Owner: STR-9

## Evidence

The [fifth independent STR-2 review](../.pod/reports/STR-2-review-20261224T060159Z.md) found at `api/app/worker.py:82` and `:98` that an invalid `sslmode` survives initial validation. The review predicts that libpq rejects the setting during connection, Psycopg logs the supplied value, and the worker retries the permanent configuration failure. This is static evidence. No runtime disclosure or real credential was observed.

## Local reproduction to verify

1. Use the README setup in the story worktree with its own local PostgreSQL and run the worker once with valid local settings as a control.
2. Stop that worker and start a fresh instance with `sslmode=lotline-invalid-ssl-fixture` in its local `DATABASE_URL`. Use only synthetic configuration and the local inbox. Capture the worker's stdout and stderr and check whether a fresh heartbeat appears.
3. Check whether the worker stops promptly with a configuration error or keeps retrying, and search the captured output for the synthetic marker. The review predicts indefinite retry with the marker visible.

## Expected outcome

Worker startup fails before a fresh heartbeat. Diagnostics identify the invalid option without printing its value. A valid local configuration still starts, and temporary database outages still retry. Address in [STR-9](STR-9.md), the next planned change to the worker entry point.
