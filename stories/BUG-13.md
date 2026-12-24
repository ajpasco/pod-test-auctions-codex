# BUG-13 · Keep closed results within the browse flow

Severity: low
Category: visual
Status: open

## Finding

Closed Browse reads like a single Technics detail and offers only Verify result.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-6 AC1 and AC2](../docs/prd.md#req-6--search-and-browse).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `closed-browse` | 5 | [390 px](../.pod/screenshots/prd/closed-browse-390.png), [1280 px](../.pod/screenshots/prd/closed-browse-1280.png) | 45, 46 |

## Acceptance

- The Closed filter shows a catalog result for each matching lot and keeps the existing browse navigation, including returning to Live. The Technics result still links to its own verification.
