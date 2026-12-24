# BUG-86 · Document the Docker Compose version required by test setup

Severity: low
Category: prd
Status: open
Owner: STR-27

## Evidence

The [first BUG-82 review](../.pod/reports/BUG-82-review-20261224T180847Z.md) reported that inline Compose configuration requires a newer Compose v2 version than the README specifies. This was a static finding. The tested development environment passed setup.

## Acceptance

When STR-27 verifies setup and launch prerequisites, confirm and document the actual minimum Docker Compose version. Preserve the disposable database checks and documented test entry points.
