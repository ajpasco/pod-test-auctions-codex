# BUG-40 · Assert feature-specific migration invariants

Severity: medium
Category: test
Status: open

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the migration round-trip tests would not catch removal of settlement uniqueness or the auction status/end index. The reviewer did not report those schema objects missing.

## Acceptance and ownership

- STR-7 verifies that the migrated auction status/end index exists for its catalog queries.
- STR-23 verifies that the database refuses multiple settlements for the same order, including after the migration round trip.
