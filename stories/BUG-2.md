# BUG-2 · Continue bidding on the Porsche after an outbid submission

Severity: medium
Category: prd
Status: open

## Finding

The alternate Porsche outcome `bid-outbid` offers receipt checking and ends there. An eligible bidder has no continuation to the updated lot and its raise action.

The founder deferred this correction to the frozen mockup. The production app must satisfy [REQ-3 AC4](../docs/prd.md#req-3--automatic-bidding).

## Evidence

- [Independent PRD check, Porsche outbid continuation](../.pod/reports/product-prd-check-20261224T004626Z.md#req-3-ac4--porsche-outbid-continuation).
- [Outbid outcome at 390 px](../.pod/screenshots/prd/bid-outbid-390.png) and [1280 px](../.pod/screenshots/prd/bid-outbid-1280.png).

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `bid-outbid` | 1 | [390 px](../.pod/screenshots/prd/bid-outbid-390.png), [1280 px](../.pod/screenshots/prd/bid-outbid-1280.png) | 27, 28 |

## Acceptance

- After an accepted submission leaves the bidder outbid, show the current public price, updated bid count, the bidder’s own recorded maximum and Outbid position, and any resulting extension. Keep the accepted bid receipt available.
- Continue from the outcome to the same Porsche, Lot 1308, with the bidder’s recorded maximum and position visible privately. While the auction remains live and the bidder is eligible, allow a valid increase from that lot.
