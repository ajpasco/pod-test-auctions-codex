# BUG-40 · Assert feature-specific migration invariants

Severity: medium
Category: test
Status: open

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the migration round-trip tests would not catch removal of settlement uniqueness or the auction status/end index. The reviewer did not report those schema objects missing.

## Acceptance and ownership

- [STR-27](STR-27.md) verifies the migrated auction status/end index alongside the catalog test improvements in [BUG-107](BUG-107.md).
- STR-23 verifies that the database refuses multiple settlements for the same order, including after the migration round trip.
