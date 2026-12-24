# BUG-46 · Refresh the development invitation fixture after it expires

Severity: low
Category: prd
Status: open

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that the local fixture command reuses the original queued event after expiry or after the sample inbox is cleared.

## Acceptance and ownership

- When STR-4 extends the invitation fixture, rerun it after expiry or local inbox cleanup. A new usable sample invitation appears in the local inbox. Existing real-event deduplication stays in place.
