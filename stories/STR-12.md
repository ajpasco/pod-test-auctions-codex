# STR-12: Record one final auction result
Requirements: REQ-3, REQ-4, REQ-5, REQ-7, REQ-8, REQ-10, REQ-12, REQ-14
Visible: yes
Product: yes
Files: api/app/auctions/closing.py api/app/auctions/jobs.py api/app/worker.py api/app/payments/order_creation.py api/app/log/reveals.py api/app/log/entries.py api/app/routers/catalog.py api/app/routers/position.py api/app/fixtures/closing.py api/tests/test_closing.py api/tests/test_close_recovery.py web/app/(public)/lots/** web/components/auction/result.tsx web/lib/api.ts web/e2e/close.spec.ts

## What

- At the final deadline bidding stops on the database clock, including during an outage. Show result pending until close commits and link late refusals to the public result.
- Replay accepted bids in order and record Sold with the final price and one private buyer order, or Unsold with none. Append the ordinary-close evidence and pseudonymous reveals. Mark bidder outcomes Won or Lost.
- Send one Won and Sold per qualifying sold result and queue Lost or Unsold as applicable. Commit the result, change signal, notice intents and publication/deletion work together.
- Mockup screens include [pending close](../docs/mockup.html#pending-close), [late](../docs/mockup.html#late), [sold](../docs/mockup.html#sold), [unsold](../docs/mockup.html#unsold), [leader settled](../docs/mockup.html#leader-settled), [email won](../docs/mockup.html#email-won), [email sold](../docs/mockup.html#email-sold), [email lost](../docs/mockup.html#email-lost), [email unsold](../docs/mockup.html#email-unsold).

## Out of scope

Taking payment, viewing the verifier checks and operating the independent repository.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-4 AC5: Healthy sold or unsold close | works | One result within one second, agreed price and winner, applicable revealed records, one sold order or none for Unsold, and correct notices. |
| REQ-4 AC2: Bid or admin action at or after the final cutoff | fails properly | Bidding stays closed and no cancellation overwrites the pending or recorded result. |
| REQ-4 AC4: Restart across an extended close and repeated or concurrent workers | edge | Before/exactly/after-cutoff requests during the outage and on return preserve only timely accepted bids. Record within one second of resumption, with the same winner, price and exactly one email each to winner and seller. |
| Leader tie raise and order window | edge | Replay $105 where the earlier $105 bidder raises to $110 with no further competitor. Record the result and order immediately at full auction precision. Checkout opens at the first whole UTC second at or after order creation and expires exactly 172,800 seconds later. |
| REQ-4 AC3: Porsche result pending and late refusal | fails properly | At cutoff show the Porsche title and “Bidding ended. Result pending.” Keep that state until the result commits. A late bid shows the same lot and “This auction has ended.” No receipt is issued. Its result link opens the corresponding public sale and verification with no checkout or private order fields for the late bidder. |
| Result precision and immediate deletion obligation | edge | Record the full database instant and sold order in the close transaction. The buyer and seller deletion obligations exist immediately, even when checkout must wait until the first whole UTC second at or after order creation. That checkout window lasts 172,800 seconds and excludes its final instant. |
| Close notices and consistent replay | works | On an ordinary sold lot send one Won to the winner and one Sold to the seller even after a repeat job, and one Lost to each qualifying opted-in losing bidder. On an unsold lot send the opted-in seller Unsold with no order. Each link opens the affected lot or authorized order. |

## Notes

Needs STR-1, STR-2, STR-8, STR-9, STR-10 and STR-11.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Scan immediately on worker startup and every 250 ms independently of slow jobs. Use one locked due lot per transaction, skip locked rows, preserve full auction timestamp precision and enqueue durable follow-ups. Keep public results free of buyer identity or order details. Close uses the committed change signal for STR-11’s open observers and private position views.

- [BUG-147](BUG-147.md). Cancel a watched lot before its deadline and reload Watchlist. The shared card shows Cancelled with the actual cancellation time or no timestamp.
- [BUG-104](BUG-104.md). At the deadline, verify consistent status, countdown and available actions for a visitor and an eligible member. A visitor reaches the ended or recorded result path from the same lot.
- [BUG-47](BUG-47.md). Use the auction domain for close and auction-state notification eligibility. Preserve notification outcomes and keep preference and dispatch handling in the notification package.

The founder rated the checkout-window clock change finding medium and assigned it to STR-22 as [BUG-179](BUG-179.md). Decision `msg_493a4181c180` applies to the same failure reproduced by the first independent QA on March 12, 2027 in an `America/New_York` PostgreSQL session. Standard UTC sessions settle correctly. Preserve the reproduced evidence and report any separate issue on its own evidence. An application change requires fresh review.
