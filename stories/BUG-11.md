# BUG-11 · Place email confirmation alongside its notice

Severity: low
Category: visual
Status: open

## Finding

The unconfirmed catalog’s confirmation action is below the results and detached from its notice.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-1 AC3](../docs/prd.md#req-1--invite-only-accounts).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `unconfirmed-browse` | 3 | [390 px](../.pod/screenshots/prd/unconfirmed-browse-390.png), [1280 px](../.pod/screenshots/prd/unconfirmed-browse-1280.png) | 39, 40 |

## Acceptance

- Show the existing email confirmation action next to its notice at both widths. Members awaiting confirmation can find it before browsing the results and retain access to the public catalog.
