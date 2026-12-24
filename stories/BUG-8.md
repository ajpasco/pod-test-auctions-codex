# BUG-8 · Show the desk lamp’s closed verification evidence

Severity: medium
Category: visual
Status: open

## Finding

The lamp’s closed result shows a price replay and narrative, without the full record or other applicable checks.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-10 AC4 and AC5](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `leader-settled` | 1 | [390 px](../.pod/screenshots/prd/leader-settled-390.png), [1280 px](../.pod/screenshots/prd/leader-settled-1280.png) | 33, 34 |

## Acceptance

- Show the closed auction title, recorded final fingerprint and separate pass or fail outcomes for order and integrity, reveals matching seals, winner and price replay, cutoff compliance and absence of seller bids. The ordered tie and leader-raise fixture replays the $105.00 price.
- Make the corresponding local log available for inspection and JSON download, including when a check fails or independent publication is unavailable. The standalone verifier returns the same results for the same log.
