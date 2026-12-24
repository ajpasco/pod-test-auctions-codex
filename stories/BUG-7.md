# BUG-7 · Continue from accepted raises on the updated lot

Severity: medium
Category: visual
Status: open

## Finding

The Porsche observer and the desk lamp bidder return from their accepted raises to live views showing earlier bid states.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-3 AC4](../docs/prd.md#req-3--automatic-bidding), [REQ-4 AC1](../docs/prd.md#req-4--extended-close).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `observer-raise-accepted` | 1 | [390 px](../.pod/screenshots/prd/observer-raise-accepted-390.png), [1280 px](../.pod/screenshots/prd/observer-raise-accepted-1280.png) | 29, 30 |
| `lamp-raise-accepted` | 1 | [390 px](../.pod/screenshots/prd/lamp-raise-accepted-390.png), [1280 px](../.pod/screenshots/prd/lamp-raise-accepted-1280.png) | 31, 32 |

## Acceptance

- After Porsche Lot 1308 accepts bid 50 while the bidder remains outbid, continue to that same live lot. Show 50 bids, the committed $129,075.00 public price, the extended Dec 23 at 7:32:15 PM EST deadline, the recorded $129,050.00 private maximum and Outbid position in the illustrated case. Keep the receipt available and let the eligible bidder review another valid increase.
- After the Vintage Studio Desk Lamp accepts bid 4 from the leader, continue to that same live lot. Show four bids, the unchanged $105.00 public price and current deadline, the $115.00 private maximum and Leading position. Keep the receipt available and let the eligible bidder review another valid increase.
