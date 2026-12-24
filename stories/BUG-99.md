# BUG-99 · Verify password reset at the exact expiration deadline

Severity: low
Category: test
Status: open
Owner: STR-27

## Evidence

The [independent STR-6 review](../.pod/reports/STR-6-review-20261224T202539Z.md) recorded this finding. The expiry test redeems only after the stored deadline. It would not distinguish an inclusive deadline check at exact equality.

## Acceptance

Use a deterministic test clock to check redemption at exact equality with the stored expiry, while retaining the existing malformed and expired cases.
