# BUG-50 · Avoid a listener traceback during normal worker startup

Severity: low
Category: prd
Status: fixed
Owner: STR-9

## Verification

[Independent STR-9 QA](../.pod/reports/STR-9-qa-20261225T002119Z.md) verified the fix. Normal local worker startup produced no listener traceback, delivered one invitation, and recovered from a simulated outage.

## Evidence

The [first independent STR-2 QA](../.pod/reports/STR-2-qa-20261224T064039Z.md) saw Procrastinate log a `TypeError` and traceback during normal local worker startup. Polling delivered the committed fixture. QA did not identify a failed delivery or a production incident.

## Local reproduction

Use the README setup in the isolated story worktree. Start the worker with the ordinary local PostgreSQL configuration, queue a fresh synthetic invitation and capture startup logs through delivery. Compare listener startup and local inbox delivery.

## Expected outcome

The worker starts with no listener traceback and delivers the fixture exactly once. Preserve the existing polling and outage recovery. Address when [STR-9](STR-9.md) next changes the worker entry point.
