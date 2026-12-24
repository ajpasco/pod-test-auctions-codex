# BUG-82 · Require verified disposable database isolation for destructive tests

Severity: critical
Category: data
Status: open
Owner: Foundation batch

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that focused test runs can inherit the developer database. The migration test performs a downgrade and rebuild, mail teardown can delete unrelated notifications, and registration cleanup can delete pre-existing accounts by address. The normal root regression provides an isolated database. No actual data loss was observed.

## Proposed acceptance

Use only disposable local databases for verification. Require an independently verified test database identity before destructive operations, and prove focused tests refuse a database that is not designated disposable without mutating it. Restrict cleanup to records the fixture created. Preserve the current migration round trip and production safeguards.
