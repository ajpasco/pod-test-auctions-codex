# BUG-6 · Apply Start now only to the selected scheduled listing

Severity: medium
Category: prd
Status: open

## Finding

The scheduled listing links to the correct public lot after publication. Editing the selected listing through `sell` and choosing Start now updates the Nikon row.

The founder deferred this correction to the frozen mockup. The production app must satisfy [REQ-2 AC2 and AC3](../docs/prd.md#req-2--listings).

## Evidence

- [Independent PRD check, scheduled listing edits](../.pod/reports/product-prd-check-20261224T004626Z.md#req-2-ac2ac3--scheduled-listing-edits).
- [Seller listings](../.pod/screenshots/prd/seller-listings-390.png), [edit form](../.pod/screenshots/prd/sell-390.png) and [public Scheduled detail](../.pod/screenshots/prd/scheduled-390.png) at 390 px.

## Acceptance

- With the Nikon and another scheduled listing belonging to the same seller, select the other listing from Seller listings before its first accepted bid. Load that lot’s published details and photos for editing. Choose Start now and save.
- Verify that the selected lot is Live in Seller listings and at the same public URL. Verify that the Nikon’s details, status and scheduled start stay unchanged.
