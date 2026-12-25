# BUG-64 · Verify the browser permits approved upload and WebSocket origins

Severity: medium
Category: prd
Status: fixed
Owner: STR-8, STR-11

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the same-origin baseline CSP would block the separate API WebSocket and private R2 upload origins specified by the approved architecture when those features activate.

## Acceptance

At STR-8 and STR-11, allow the respective configured upload and WebSocket origins through the browser policy and independently prove the real browser flows using isolated fixtures. Keep other origins excluded.

[Independent STR-11 QA](../.pod/reports/STR-11-qa-20261225T042722Z.md) preserved the original STR-8 upload check and verified the browser WebSocket after navigating from Sell. The API refused invalid origins.
