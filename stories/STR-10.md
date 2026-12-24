# STR-10: Review, accept and retry a proxy bid
Requirements: REQ-3, REQ-4, REQ-7, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/bids.py api/app/auctions/bidding.py api/app/auctions/price.py api/app/auctions/clock.py api/app/log/seals.py api/app/log/receipts.py api/app/log/entries.py api/app/fixtures/bidding.py api/tests/test_bidding.py api/tests/test_bid_races.py web/app/(public)/lots/** web/components/auction/bid-form.tsx web/components/auction/bid-review.tsx web/components/auction/bid-outcome.tsx web/lib/api.ts web/e2e/bidding.spec.ts tests/vectors/price* load/last-second.js

## What

- An eligible bidder reviews the same live lot, amount, price, deadline and sealed-maximum notice before confirming. Edit restores the reviewed amount. After acceptance, show the bidder’s own maximum, position, updated public price/count, any extension and the private receipt.
- An eligible leader or outbid member can raise again, including during an extension. Calculate exact cents in acceptance order, prioritize earlier equal maxima, cap price at the leader’s maximum and keep public price fixed on a leader raise.
- Accept only before the database-clock cutoff while holding the lot lock. Strictly under two minutes, set the deadline to acceptance plus two minutes. Retry an uncertain confirm with the same token without duplicating the bid, receipt, extension or outbid event.
- Keep every competing maximum and salt out of live outputs. A late bidder sees the public result path. At 390 × 844 the first lot viewport includes the photo, maximum and Review bid.
- Mockup screens include [bid review](../docs/mockup.html#bid-review), [bid error](../docs/mockup.html#bid-error), [bid retry](../docs/mockup.html#bid-retry), [bid leading](../docs/mockup.html#bid-leading), [bid outbid](../docs/mockup.html#bid-outbid), [extended](../docs/mockup.html#extended), [porsche raise review](../docs/mockup.html#porsche-raise-review), [porsche leading 48](../docs/mockup.html#porsche-leading-48), [porsche leading 49](../docs/mockup.html#porsche-leading-49), [bid stale](../docs/mockup.html#bid-stale), [seller own bid](../docs/mockup.html#seller-own-bid), [rolex review](../docs/mockup.html#rolex-review).

## Out of scope

Recording the final result, subscription delivery and public receipt lookup.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| First bid, ties, leader raise and later competition | works | First bid leaves start price. At $100 with two $105 maxima the earlier leads at $105. Raising to $110 keeps $105 until a competing $110 is accepted, then the earlier $110 leads at $110. |
| Porsche review and continuation fixtures | works | Bid 48 changes $129,000 to $129,025 with $131,000. Bid 49 preserves edited $131,025, leading position and price and extends to 7:32 PM EST. $129,000.01 caps at that amount and later raises keep it. A separate alternate is labeled. |
| Seller, unconfirmed, suspended, pending deletion, invalid amount, stale minimum, over limit or late bid | fails properly | No acceptance, receipt, accepted event or extension. Show the specific reason and retain input where applicable. |
| Exactly 120 seconds, less than 120 seconds, exact cutoff and repeated extensions | edge | Extend only below 120 seconds on timely acceptance. No bidding at or past cutoff. |
| Timeout, simultaneous changes and rush | edge | Identical replay returns the same result and a changed payload under the token is refused. Test first-bid versus edit/cancel, 20/minute across replicas, and 200 final-second submissions from 50 accounts. |
| Increment boundaries and privacy | edge | Cover $10, $100 and $1,000 bands, the entry/runner-up distinction, no lowering, exact million ceiling and role-specific JSON, email and screen payloads. |

## Notes

Needs STR-1, STR-2, STR-5, STR-7, STR-8 and STR-9.

Use `auctions.bidding.place`, full database-clock precision and one transaction for ordered bid, seal, receipt, price, extension, outbid intent and change signal. Keep original outcomes for authorized retries. Include all REQ-3 AC3 amount limits and messages.
