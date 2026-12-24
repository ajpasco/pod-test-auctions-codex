# BUG-46 · Refresh the development invitation fixture after it expires

Severity: low
Category: prd
Status: fixed

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that the local fixture command reuses the original queued event after expiry or after the sample inbox is cleared.

## Acceptance and ownership

- When STR-4 extends the invitation fixture, rerun it after expiry or local inbox cleanup. A new usable sample invitation appears in the local inbox. Existing real-event deduplication stays in place.

## Merged verification

The fresh synthetic invitation fixture worked after expiry and local inbox cleanup. Existing real-event deduplication passed. [Independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T153037Z.md) verified fixture refresh and [PR #8](https://github.com/ajpasco/pod-test-auctions-codex/pull/8) merged the result into foundation.
