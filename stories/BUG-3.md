# BUG-3 · Preserve the viewer’s role when returning to the catalog

Severity: medium
Category: prd
Status: open

## Finding

The shared Scheduled detail routes signed-out visitors and members awaiting email confirmation through Scheduled results to the confirmed-member Browse view.

The founder deferred this correction to the frozen mockup. The production app must satisfy [REQ-6 AC1](../docs/prd.md#req-6--search-and-browse).

## Evidence

- [Independent PRD check, public catalog return](../.pod/reports/product-prd-check-20261224T004626Z.md#req-6-ac1--public-catalog-return).
- [Shared Scheduled detail at 390 px](../.pod/screenshots/prd/scheduled-390.png) and [Scheduled results at 390 px](../.pod/screenshots/prd/scheduled-results-390.png).

## Acceptance

- As a signed-out visitor, an unconfirmed member and a confirmed member, find and open the same Scheduled public lot. Follow the detail’s catalog return through Scheduled results back to Browse.
- At each return, show the catalog and available actions for the viewer’s current account status. Apply the applicable bidding and selling gates.
