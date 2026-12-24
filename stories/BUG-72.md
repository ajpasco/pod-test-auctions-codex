# BUG-72 · Test the exact invitation expiry boundary

Severity: low
Category: test
Status: open
Owner: STR-6

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that the invitation expiry test makes both relevant requests after its configured deadline. It cannot detect inclusive expiry handling. No incorrect application acceptance was demonstrated.

## Acceptance

When STR-6 exercises account-action token boundaries, verify that an unused invitation works just before its expiry and is refused at the exact deadline. Keep existing persisted-state and single-use assertions.
