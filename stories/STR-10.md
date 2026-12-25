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
- Mockup screens include [bid review](../docs/mockup.html#bid-review), [bid pending](../docs/mockup.html#bid-pending), [observer raise accepted](../docs/mockup.html#observer-raise-accepted), [lamp raise accepted](../docs/mockup.html#lamp-raise-accepted), [bid error](../docs/mockup.html#bid-error), [bid retry](../docs/mockup.html#bid-retry), [bid leading](../docs/mockup.html#bid-leading), [bid outbid](../docs/mockup.html#bid-outbid), [extended](../docs/mockup.html#extended), [porsche raise review](../docs/mockup.html#porsche-raise-review), [porsche leading 48](../docs/mockup.html#porsche-leading-48), [porsche leading 49](../docs/mockup.html#porsche-leading-49), [bid stale](../docs/mockup.html#bid-stale), [seller own bid](../docs/mockup.html#seller-own-bid), [rolex review](../docs/mockup.html#rolex-review).

## Out of scope

Recording the final result, subscription delivery and public receipt lookup.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-3 AC1: First bid, ties, leader raise and later competition | works | First bid leaves start price. At $100 with two $105 maxima the earlier leads at $105. Raising to $110 keeps $105 until a competing $110 is accepted, then the earlier $110 leads at $110. |
| Porsche review and continuation fixtures | works | Bid 48 changes $129,000 to $129,025 with $131,000. Bid 49 preserves edited $131,025, leading position and price and extends to 7:32 PM EST. $129,000.01 caps at that amount and later raises keep it. A separate alternate is labeled. |
| REQ-3 AC5: Seller, unconfirmed, suspended, pending deletion, invalid amount, stale minimum, over limit or late bid | fails properly | No acceptance, receipt, accepted event or extension. Show the specific gate or limit and keep editable input. A new submission over the 20-per-minute account rate is refused across replicas. |
| REQ-4 AC1: Exactly 120 seconds, less than 120 seconds, exact cutoff and repeated extensions | edge | Extend only below 120 seconds on timely acceptance. No bidding at or past cutoff. |
| REQ-3 AC6: Timeout, simultaneous changes and rush | edge | Identical replay returns the same result and a changed payload under the token is refused. Test first-bid versus edit/cancel, 20/minute across replicas, and 200 final-second submissions from 50 accounts across the last-second proof. The highest valid maximum wins once, extensions follow acceptance time and no bid is accepted at or after the resulting final deadline. |
| REQ-14 AC2: Live maximum across viewer roles and outputs | edge | Compare the submitting bidder, another bidder, seller, admin and visitor. Only the submitting bidder can see their maximum in their authorized private view and response. Inspect screens, API responses, subscriptions, emails and public exports for competing maximums, salts or extra hints. Public price stays exact and each bidder’s private position still updates. At ordinary close the pseudonymous reveal becomes public through STR-12. |
| REQ-3 AC2: Bid entry, increments and review | works | At every eligible live lot use the displayed band ($0.50 below $10, $1 below $100, $5 below $1,000, $25 from $1,000) and use the runner-up’s band for competitive pricing. Test both sides of each threshold. Prefill one increment above the greater of public price and previous maximum. Plus/minus use that step. Show the minimum and $1,000,000.00 ceiling. Review the same lot, current price, time left and most payable with the exact sealed-maximum notice. Edit keeps the amount and lot. Include Rolex and the other eligible non-featured lots. |
| REQ-3 AC3: Bid validation and changed minimum | fails properly | Exercise empty, non-USD, more than two decimals, below minimum, equal to or less than own previous maximum, above the ceiling, and a changed minimum after review. Show “Enter at least [minimum] in US dollars,” “Enter more than your previous maximum” or “Enter $1,000,000.00 or less” as applicable. When the minimum changes show “The price changed. Review the new minimum.” Preserve the amount and lot name, expose correction, and issue no receipt or accepted event. |
| Admin cannot create, edit or delete a bid | fails properly | As a signed-in, otherwise eligible admin, submit a direct bid request. Attempt to edit and delete an accepted bid through direct requests, including Admin surfaces. All three writes are denied, Admin offers no bid mutation controls, and the accepted bid, stored outcome, receipt, count, price, deadline and append-only log stay unchanged. |
| Pending and uncertain bid confirmation | edge | Repeated clicks and Enter send one confirmation and the disabled action shows progress. Before acceptance there is no receipt. At ten seconds without a response show “That didn’t go through. Try again.” with the same lot and maximum. If the original committed, retry with the same token returns the same receipt, count and extension. If no bid committed, a successful retry creates exactly one acceptance. |
| REQ-3 AC4: Alternate Porsche bid 48 stays Outbid | works | Under the alternate fixture accept the private $128,975.00 maximum at public $129,000.00 for bid 48 on Porsche Lot 1308. Show Outbid, receipt and any resulting extension. Continue to that same updated live lot with the same private maximum and position, count 48 and the committed price/deadline. The eligible bidder can review another increase. |
| Porsche outbid raise continues after bid 50 | works | From the extended lot, accept $129,050.00 for the Outbid bidder. Continue to Porsche Lot 1308 with 50 bids, public $129,075.00 and Dec 23, 7:32:15 PM EST, private $129,050.00 and Outbid. Keep the new receipt and the next eligible increase. |
| Lamp leader raise continues after bid 4 | works | Accept a $115.00 maximum from the leader. Continue to the Vintage Studio Desk Lamp with four bids, $105.00 public price, the committed deadline, private $115.00 and Leading. Keep its receipt and offer another valid increase. |
| Bid placement on phone and desktop | works | At 390 × 844 CSS pixels the initial live bidder view shows the lot photo, maximum input and Review bid together. At 1280 CSS pixels each reviewed lot heading aligns with its own review form. In live Leading Porsche after bid 49, Review increase is primary and yields an eligible raise. The recorded result becomes available only at close. |
| Leader raise during extension | edge | Continue from accepted bid 49 with the same Porsche, private $131,025.00, 49 accepted bids and Leading at $129,025.00. At strictly under two minutes accept another valid increase. The same leader and public price remain, count advances and deadline becomes acceptance time plus two minutes. Repeat after the capped $129,000.01 case and preserve that price. |
| BUG-56: Shared invitation quota | edge | Use the same shared account rate-limit records as bids. Enforce the existing 20-invite daily quota across replicas, preserve authorized retries and keep audit history independent of quota state. |

## Notes

Needs STR-1, STR-2, STR-5, STR-7, STR-8 and STR-9.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use `auctions.bidding.place`, full database-clock precision and one transaction for ordered bid, seal, receipt, price, extension, outbid intent and change signal. Keep original outcomes for authorized retries. Include all REQ-3 AC3 amount limits and messages.

- [BUG-111](BUG-111.md). On a live lot with multiple photos, the first 390 × 844 CSS pixel viewport must show the lot photo, the maximum input and Review bid together before scrolling. Keep the full gallery available.
- [BUG-16](BUG-16.md). The desktop bid-review portion is covered by the existing 1280 CSS pixel alignment criterion.
- [BUG-56](BUG-56.md). Include the invitation quota when introducing the shared account rate-limit records.

### First independent review follow-up

- Prevent a deadlock between an incoming challenger and the current leader raising while waiting for the same lot lock. Preserve serialization of account restrictions, bid acceptance and outbid intent. Verify that both valid submissions can finish under that overlap.
- The founder approved this repair for the deadlock only. The seller edit race is deferred as [BUG-160](BUG-160.md). The other eight medium findings remain in the backlog.

### Hosted rush follow-up

The [hosted test job](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51715794801/job/159870413224) failed the required 200-submission, 50-account final-second test at commit `286b462`. Its log records 29 HTTP 503 responses around 3.12 seconds. The saved CI log is `.pod/reports/STR-10-ci-20261225T032118Z.md` in the story worktree.

Founder decision `msg_718c404e053e` rates this medium and authorizes one bounded diagnosis and repair for the required rush on Astra high. Preserve the existing rush test unchanged and keep its input size, deadline, result assertions and allowed statuses. Preserve database-clock cutoff, acceptance order, exactly-once receipts and outbid intents, privacy, rate limits and the deadlock regression. Report the observed cause and the checks that reproduce and verify the repair. Leave the earlier deferred findings in the backlog.
