# BUG-4 · Resolve the live Leica receipt to its current auction state

Severity: medium
Category: prd
Status: open

## Finding

The typed receipt lookup always routes `19-539e8ce3500c` to the cancelled Leica example, even when the bidder copies it from the live receipt.

The founder deferred this correction to the frozen mockup. The production app must satisfy [REQ-10 AC6](../docs/prd.md#req-10--public-log-and-verification), including the sealing required by [REQ-10 AC3](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

- [Independent PRD check, live Leica receipt](../.pod/reports/product-prd-check-20261224T004626Z.md#req-10-ac6--live-leica-receipt).
- [Live receipt](../.pod/screenshots/prd/receipt-match-390.png), [lookup form](../.pod/screenshots/prd/verify-receipt-390.png) and [cancelled receipt](../.pod/screenshots/prd/cancelled-receipt-390.png) at 390 px.

## Acceptance

- Type or paste `19-539e8ce3500c` while the Leica is live. Show accepted bid 19 on Lot 1268 with its recorded time, fingerprint check and time left. Keep all maximums and salts sealed.
- Recheck that code after the Leica is cancelled. Show the same accepted bid with the recorded cancellation status in place of the countdown, link to the cancellation checks, and keep all maximums and salts sealed.
