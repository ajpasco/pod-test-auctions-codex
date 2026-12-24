# BUG-5 · Show consistent public cancellation during account deletion

Severity: medium
Category: prd
Status: open

## Finding

Cancelling the scheduled chair during account deletion clears the seller’s deletion blocker, but the public chair page still shows Scheduled.

The founder deferred this correction to the frozen mockup. The production app must satisfy [REQ-2 AC3](../docs/prd.md#req-2--listings) and [REQ-14 AC5](../docs/prd.md#req-14--data-and-access).

## Evidence

- [Independent PRD check, cancellation during deletion](../.pod/reports/product-prd-check-20261224T004626Z.md#req-2-ac3-and-req-14-ac5--cancellation-during-deletion).
- [Pending deletion listings](../.pod/screenshots/prd/deletion-listings-390.png) and [Scheduled public detail](../.pod/screenshots/prd/scheduled-390.png) at 390 px.

## Acceptance

- From a pending deletion account, cancel the seller’s scheduled chair before it has an accepted bid. Clear the chair’s deletion blocker and retain any other outstanding obligations.
- Open the same public chair URL as a visitor and as a member. Both show Cancelled with bidding unavailable after the cancellation.
