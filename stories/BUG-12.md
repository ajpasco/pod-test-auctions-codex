# BUG-12 · Keep lot metadata in public search results

Severity: low
Category: visual
Status: open

## Finding

The live Porsche result omits bid count and time left. The scheduled chair result omits the image and starting price.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-6 AC3](../docs/prd.md#req-6--search-and-browse), [REQ-2 AC2](../docs/prd.md#req-2--listings).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `visitor-results` | 8 | [390 px](../.pod/screenshots/prd/visitor-results-390.png), [1280 px](../.pod/screenshots/prd/visitor-results-1280.png) | 43, 44 |
| `scheduled-results` | 8 | [390 px](../.pod/screenshots/prd/scheduled-results-390.png), [1280 px](../.pod/screenshots/prd/scheduled-results-1280.png) | 47, 48 |

## Acceptance

- Show the live Porsche result with its current price, bid count and remaining time. Show the scheduled chair with its photo, starting price and start time. Each card opens its own public lot.
