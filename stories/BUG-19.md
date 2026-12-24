# BUG-19 · Offer a live receipt check from the lamp acceptance

Severity: low
Category: visual
Status: open

## Finding

The lamp’s acceptance directs the bidder to check the receipt at close while the auction is still live.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-3 AC4](../docs/prd.md#req-3--automatic-bidding), [REQ-10 AC6](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `leader-raised` | 1 | [390 px](../.pod/screenshots/prd/leader-raised-390.png), [1280 px](../.pod/screenshots/prd/leader-raised-1280.png) | 105, 106 |

## Acceptance

- Check the accepted lamp receipt directly from the leader’s acceptance while the lot is live. The linked record identifies the accepted bid, current auction state and time left, and keeps maximums and salts sealed.
