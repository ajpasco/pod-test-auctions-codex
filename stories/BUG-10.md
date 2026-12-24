# BUG-10 · Remove the redundant frame around public catalogs

Severity: low
Category: visual
Status: open

## Finding

The visitor and unconfirmed catalog pages enclose navigation or search and individual lot cards in an additional bordered card.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `visitor` | 4 | [390 px](../.pod/screenshots/prd/visitor-390.png), [1280 px](../.pod/screenshots/prd/visitor-1280.png) | 37, 38 |
| `unconfirmed-browse` | 4 | [390 px](../.pod/screenshots/prd/unconfirmed-browse-390.png), [1280 px](../.pod/screenshots/prd/unconfirmed-browse-1280.png) | 41, 42 |

## Acceptance

- At both captured widths, give navigation and filters their own grouping and keep lot cards distinguishable without a second card wrapping the catalog.
