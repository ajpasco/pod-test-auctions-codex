# BUG-15 · Allow members to unwatch a lot from Watchlist

Severity: low
Category: visual
Status: open

## Finding

The Hasselblad Watchlist entry has an open-lot action and no visible watch control.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-7 AC1](../docs/prd.md#req-7--watchlist-and-email).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `watchlist-filled` | 1 | [390 px](../.pod/screenshots/prd/watchlist-filled-390.png), [1280 px](../.pod/screenshots/prd/watchlist-filled-1280.png) | 85, 86 |

## Acceptance

- Use the watch control on the Hasselblad card to unwatch it from Watchlist. Its updated saved state is reflected on the lot and catalog card.
