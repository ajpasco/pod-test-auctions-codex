# BUG-9 · Mark the visitor countdown when a lot is ending soon

Severity: low
Category: visual
Status: open

## Finding

The 12m 30s Porsche countdown reads like ordinary metadata in the visitor catalog.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-6 AC3](../docs/prd.md#req-6--search-and-browse), [REQ-13 AC1](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `visitor` | 2 | [390 px](../.pod/screenshots/prd/visitor-390.png), [1280 px](../.pod/screenshots/prd/visitor-1280.png) | 35, 36 |

## Acceptance

- Show a warning color and descriptive text on the signed-out catalog card when the lot is below 15 minutes. Keep the remaining time readable.
