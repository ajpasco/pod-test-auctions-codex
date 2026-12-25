role: batch-review
story: lotline-run2-bidding
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-25T06:37:33Z
finished: 2026-12-25T06:46:33Z
exit: 0
tokens: input=5976046 cached=5664137 cache_write=0 output=15568
turns: 1
cost_usd: 5.38
verdict: changes
commits:
tests:
screenshots:
---
Reviewed STR-10, STR-11, STR-12, STR-14 and STR-15 against the supplied batch diff, trusted requirements, architecture, mockup, stack rules, backlog and independent review and QA reports. This was a static review. No tests or services were started.

Two findings require changes and the founder’s rating decision. An account switch can turn a maximum increase into another member’s binding competing bid. A daylight-saving clock change can extend bidding by an extra hour. Both can change the auction result.

Every initial test commit preceded its implementation. All twelve outstanding locked-test changes are valid. The launcher verified the exact restoration of 3e33906 by 1c6676f.

No protected configuration or listed check script changed. No existing batch bug requires a higher rating under the recorded founder decisions. The additional defects below include interactions between bidding, live views, closing and notification delivery.

## Blocking findings

fix — STR-10, STR-11, STR-14 — web/app/(public)/lots/[id]/page.tsx:39–46,62–66, web/components/auction/bid-form.tsx:46–50,75–90,137, web/components/auction/bid-review.tsx:26–33 and web/lib/live.ts:73–105.

An open lot retains the previous member’s private terms and draft across an account switch. Review obtains a fresh CSRF token for whichever member is currently signed in. When the public bid count is unchanged, the form continues displaying the original member’s terms even after the new review succeeds. Confirmation records the bid against the new member at api/app/routers/bids.py:54–55.

For example, A leads at $100 with a private maximum of $150 and prepares a $155 increase. Another tab signs out A and signs in eligible member B. With no intervening auction event, the original tab still offers A’s increase. Reviewing and confirming records B’s competing $155 bid, raises the price to $155 and changes the leader. A’s own increase would have left the price at $100.

This requires one ordinary account switch before review. It is separate from BUG-186, which concerns two closely timed changes during My bids reads.

Chance in real use. Uncommon on individual devices, plausible on shared browsers and during account switching. The failure follows directly when the original lot remains open and unchanged.

Can the business live with it? No. A member can incur an irrevocable obligation under the wrong account and change the winner and price.

Bind the form and private updates to the session that loaded the lot. On a change, discard the previous private state and require a fresh review under the current member. Cover the two-tab example, including the stored bidder, price and receipt.

Severity: critical
Category: data

fix — STR-10, STR-12 — api/app/auctions/clock.py:7–9, api/app/auctions/price.py:18–21, api/app/auctions/bidding.py:287–289,342,358–361,380–387 and api/app/db/engine.py:11–17.

The extension calculation adds 120 seconds to a session-local datetime. Python performs wall-clock arithmetic across a daylight-saving transition. The engine does not enforce UTC.

In an America/New_York session on November 7, 2027, accept a bid at 01:59:00 EDT with 30 seconds remaining. The calculation produces 02:01:00 EST, or 07:01 UTC. Two elapsed minutes after acceptance is 06:01 UTC. The auction, accepted bid and permanent extension entry can therefore carry a deadline an hour too late. Subsequent bids can change the winner after the legitimate cutoff.

STR-12-qa-20261225T050741Z.md:30 establishes the session-local arithmetic problem for checkout. This finding concerns the bidding deadline itself. BUG-179 addresses the separate checkout-window rejection.

Chance in real use. Rare. Standard UTC sessions avoid it. An affected deployment accepting a bid in the applicable interval at the autumn transition encounters the arithmetic error directly.

Can the business live with it? No. The extra bidding time can admit an invalid winning bid and permanently record an incorrect auction history.

Normalize database instants to UTC before arithmetic and comparisons, or enforce UTC consistently on database connections. Cover the repeated hour, the exact elapsed extension and refusal at the legitimate cutoff.

Severity: critical
Category: data

## Backlog findings

fix — STR-10, STR-11, STR-12, STR-15 — api/app/worker.py:32,150–157,193–210, api/app/notify/jobs.py:22–23,85–92,209–232, api/app/auctions/bidding.py:364–378 and api/app/auctions/eligibility.py:42–49.

The mail worker processes at most 24 due notifications every ten seconds. The supplied closing load at load/close-live.js:19–20,31–38,61–69 submits 3,000 increasing bids across rotating accounts. In acceptance order, those bids can generate 2,999 distinct Outbid intents.

Even with immediate provider responses, only about 450 notifications can be processed during that minute and the final two-minute extension. The remaining live notices become ineligible at close and are cancelled. Won and Sold messages also wait behind the accumulated work. This fails REQ-7 AC2–3 under the specified load with an otherwise healthy worker.

Drain successive ready batches with bounded delivery concurrency, preserve the existing durable claims and eligibility checks, and exercise the closing burst through actual notification processing. Check delivery before expiry and timely processing of mandatory settlement messages.

Severity: medium
Category: prd

fix — STR-9, STR-11 — api/app/auctions/live.py:67–75, api/app/worker.py:120–125, api/app/routers/live.py:72–92 and web/components/auction/bid-form.tsx:138.

The new PostgreSQL listener passes the rendered SQLAlchemy URL directly to Psycopg. A supported query-form endpoint such as host=localhost%3A5432 is split into host and port by SQLAlchemy but reaches the listener as a combined hostname. Readiness and the corrected mail worker can succeed while live subscriptions repeatedly fail. Reconnecting disables the bidding controls.

BUG-48 documents the same URL handling failure in the former worker implementation. The regression at api/tests/test_seller_management.py:195–216 covers the worker alone.

Share the normalized connection argument construction with the listener and cover an actual subscription using both URL forms.

Severity: medium
Category: deploy
Workaround: Express the PostgreSQL hostname and port in the URL authority and restart the services.

fix — STR-7, STR-11, STR-12, STR-13 — web/components/catalog/gallery.tsx:34–56,89–96,121–135, web/app/(public)/browse/page.tsx:137 and web/app/(account)/watchlist/page.tsx:24.

Browse, Featured and Watchlist retain their original lot values. Their timers advance locally without refreshing the public price, count, deadline or status. A card can show “Awaiting result” throughout an extension while the detail page continues accepting bids.

REQ-5 AC1 requires every open view to receive the committed public values within one second. Extend the shared live-update behavior to open catalog cards and cover the same lot simultaneously in Browse, Watchlist and detail through an extension and close.

Severity: medium
Category: prd

fix — STR-10, STR-11, STR-12 — web/components/auction/bid-form.tsx:58–60,126–129,139–147 and api/app/auctions/bidding.py:204–231.

The server correctly replays the original accepted receipt. The form replaces it with the latest private bid whenever that bid has a higher count.

Lose the response to an accepted submission, raise the same member’s maximum from another tab, let the original tab receive that update and retry the first submission. The confirmation can display the second bid’s maximum and receipt alongside the first bid’s extension indicator. The bidder cannot establish which submission the retry recovered.

Keep the original confirmation outcome and receipt visible separately from the current live position. Cover an intervening accepted raise before replay under REQ-3 AC6.

Severity: medium
Category: prd

fix — STR-10, STR-11 — api/app/auctions/bidding.py:111–140 and web/components/auction/bid-form.tsx:175–176,215–222.

At the approved $1,000,000 maximum, the leader still receives a Review increase form with a minimum of at least $1,000,000.01. Once competing equal maxima take the public price to the ceiling, every bidder can receive a required minimum of $1,000,025 against a $1,000,000 ceiling. No entered amount can succeed.

Expose the reason an additional bid is unavailable whenever the required minimum exceeds the ceiling. Preserve the previous receipt and position. Cover both a leader at the ceiling and the exact-ceiling public price.

Severity: medium
Category: prd

fix — STR-10 — web/components/auction/bid-form.tsx:69–105 and web/lib/api.ts:46–55.

Review waits for a CSRF request and then a bid-review request. Each receives a separate ten-second timeout. Two eight-second responses leave the bidder waiting sixteen seconds without the required failure feedback. Near cutoff, that delay can consume the remaining opportunity to confirm.

Use one ten-second deadline for the complete review action, retain the typed amount and cover sequential slow responses under REQ-12 AC1.

Severity: medium
Category: core-flow
Workaround: Wait for Checking to finish and retry the retained amount while bidding remains open.

fix — STR-10, STR-11, STR-12, BUG-155 — web/app/(public)/lots/[id]/page.tsx:44–47, web/lib/live.ts:111–121 and web/components/auction/result.tsx:23–38.

A failed private terms read on an already sold lot silently produces the public result for a signed-in bidder. The sold view starts no further subscription or refresh. The winner receives neither their Won outcome nor the order action, and the page offers no indication that the private request failed.

Extend BUG-155 to distinguish a failed private read from an ordinary public view after settlement. Offer a retry that restores the authorized outcome and order link.

Severity: medium
Category: core-flow
Workaround: Reload the settled lot or open the order from the Won email.

fix — STR-10, STR-11, STR-12, BUG-79 — api/app/routers/bids.py:40,59,69, api/app/routers/position.py:17, api/app/routers/orders.py:29, api/app/routers/_reserved.py:20–24 and api/app/main.py:183–193.

The active routes inherit the generic protected responses. The generated contract consequently omits business failures including stale submission, ended auction, quota refusal and unavailable private records. FastAPI’s default validation schema also advertises array-shaped 422 details while the application returns a string.

Extend BUG-79 to the active auction and order endpoints. Declare their actual error models and statuses and compare generated contracts with the corresponding responses.

Severity: medium
Category: prd

fix — STR-12, STR-14, BUG-177 — api/app/fixtures/my_bids.py:40–49,74–75,89–113.

The My bids seed records an opening deadline several days ahead, places accepted bids and then replaces the stored deadline with the current time before closing two lots. Their recorded results therefore precede the deadlines in their permanent opening evidence. The same inconsistency affects the explicit fixture close command.

Extend BUG-177 to these fixtures. Seed a coherent timeline or use a controlled database clock and verify the resulting histories against their recorded deadlines.

Severity: medium
Category: prd

fix — STR-10, STR-12, STR-16 — web/components/auction/bid-outcome.tsx:14, web/app/(account)/receipts/[code]/page.tsx:3, web/components/shared/reserved-page.tsx:5–6 and web/lib/feature-availability.ts:8.

Every displayed private bid offers Check receipt, including settled outcomes. Its destination unconditionally returns a missing page. STR-16 owns receipt lookup, and STR-1 requires links to become visible when their feature is enabled.

Keep the receipt code visible and gate the action until STR-16 supplies the destination. Exercise the link from both live and settled outcomes when enabled.

Severity: low
Category: prd

## Earlier findings and scope decisions

The founder’s existing ratings for BUG-160, BUG-170, BUG-179 and BUG-186 remain applicable to their documented scenarios. The two blocking findings above have different triggering conditions and consequences.

The batch supplies no additional evidence of sustained overlapping demand or delayed connection cleanup sufficient to increase BUG-163 and BUG-164. BUG-169 remains dependent on an unobserved extended delivery delay. BUG-47 already covers duplicated auction eligibility rules. These items remain in their existing backlog dispositions.

The Playwright configuration moves the live and close suites into the dependent publish project. Both remain selected. No listed check script or Full tests on setting changed.

## Test order

STR-10 committed 1f334d8 before 478be95. Its additional deadlock regression b41371b preceded dcada69. STR-11 committed 94ded45 before c260b51. STR-12 committed c49575a before 3618905. STR-14 committed 7d569bd before 2617fb8. STR-15 committed a5d9d15 before a4cc3f1.

## Locked-test rulings

test-change: 9f2385b valid The required immediate start makes the competing seller edit valid without weakening the race assertions.

test-change: 99307fb valid Scoping both alerts to main preserves the exact validation messages and the accessible framework route announcement.

test-change: f985a41 valid Pure additions cover the phone gallery, step controls, seller privacy and retry before acceptance.

test-change: e850d52 valid Pure additions cover stale confirmation, competing raises, tie behavior and receipt evidence.

test-change: 4e1569e valid Pure additions verify heading alignment and retained amounts across all thirteen seeded live lots.

test-change: b41371b valid The additional forced overlap checks ordered acceptances and outbid recipients before the deadlock repair.

test-change: aa35fdf valid Staggering connections within warmup retains all 1,000 viewers, bid rate, measured duration and latency thresholds while requiring pre-bid snapshots.

test-change: c933f5e valid Additions exercise Sell navigation under the restored document policy and preserve bidding with a skewed client clock.

test-change: e8559df valid Scoping the late refusal to lot content retains the exact error assertion alongside accessible navigation announcements.

test-change: 56eacfb valid Explicitly checking the winning order destination and heading strengthens the subsequent account isolation check.

test-change: 1ac4a4e valid Required Ruff import grouping changes no assertion or application behavior.

test-change: 77a2256 valid Activating preferences replaces the unavailable stub with a missing-settings response for the baseline account. Session, Origin, CSRF, JSON forwarding and response equality remain covered. Real member writes are exercised separately.
