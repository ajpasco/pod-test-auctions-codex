# BUG-82 · Require verified disposable database isolation for destructive tests

Severity: critical
Category: data
Status: open
Owner: Foundation batch

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that focused test runs can inherit the developer database. The migration test performs a downgrade and rebuild, mail teardown can delete unrelated notifications, and registration cleanup can delete pre-existing accounts by address. The normal root regression provides an isolated database. No actual data loss was observed.

## Acceptance

Use one shared guard before any test touches a database. Refuse to proceed unless the target is independently verified as the isolated test database. Add one regression test first using only disposable local substitutes. Demonstrate refusal and no mutation of a target that lacks the required test identity. Preserve focused test use through the isolated database and all existing migration, teardown and regression assertions. Never exercise destructive test operations against existing data.

## Notes

Founder-approved scope via Opus 5.6 in `msg_d1497f6ef097`. Complete the STR-4 locked-test restoration first. Narrowing individual cleanup to fixture-owned rows stays with BUG-84 for later. Put any changes to locked tests in their own test-only commits.
