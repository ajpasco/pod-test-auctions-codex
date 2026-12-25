# STR-23: Expire orders and reconcile confirmed test payments
Requirements: REQ-7, REQ-8, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/stripe_events.py api/app/routers/orders.py api/app/routers/profiles.py api/app/payments/reconciliation.py api/app/payments/expiry.py api/app/payments/jobs.py api/app/payments/stripe_client.py api/app/worker.py api/app/fixtures/payment_outcomes.py api/tests/test_payment_reconciliation.py api/tests/test_payment_expiry.py web/app/(account)/orders/** web/app/(public)/profiles/** web/components/orders/order-status.tsx web/components/profile/unpaid-count.tsx web/lib/api.ts web/e2e/payment-outcomes.spec.ts

## What

- An order shows Paid only after confirmed test payment. At expiry without timely confirmation it shows Unpaid, closes Checkout and updates the existing buyer’s public unpaid count without linking any lot.
- Record each payment once and calculate the 5% fee with half cents rounded up. A before-deadline confirmation reported late corrects Unpaid exactly once, with the confirmation and arrival times shown separately.
- Suppress unsent Unpaid notices after correction. A previously sent link shows the latest authorized seller outcome. Notify the active opted-in seller once and preserve privacy when an account has already been deleted.
- Mockup screens include [buyer paid](../docs/mockup.html#buyer-paid), [seller paid](../docs/mockup.html#seller-paid), [buyer unpaid](../docs/mockup.html#buyer-unpaid), [seller unpaid](../docs/mockup.html#seller-unpaid), [seller paid late](../docs/mockup.html#seller-paid-late), [seller order link](../docs/mockup.html#seller-order-link), [profile unpaid](../docs/mockup.html#profile-unpaid), [profile corrected](../docs/mockup.html#profile-corrected), [email paid](../docs/mockup.html#email-paid), [email unpaid](../docs/mockup.html#email-unpaid), [email unpaid reconciled](../docs/mockup.html#email-unpaid-reconciled).

## Out of scope

Payouts, rating and the account deletion workflow.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Signed confirmation and duplicate event thrice | works | Record one Paid outcome and reconcile price, fee and seller amount to the cent. Browser return alone stays pending. |
| Bad signature, wrong order/currency/amount or authorized checkout window closed | fails properly | Reject invalid input and expire remaining sessions even after an outage. No unauthorized record changes. |
| REQ-8 AC2: Fractional and integral order creation, timely/at/late confirmations delivered twice after expiry | edge | For 12:00:00.750 UTC, checkout availability is 12:00:01 UTC and expiry is exactly 172,800 seconds later. An exact-second creation opens checkout at that same second. Test immediately before and at opening, then confirmation before, at and after expiry. Only confirmation strictly before expiry reconciles, including after session renewal or close recovery. Compare arrival and confirmation separately. |
| REQ-8 AC3: Porsche seller expiry and unpaid total | works | The buyer can no longer open Checkout at expiry. The authorized seller sees Unpaid, the Porsche title, $129,025.00 and local due time. An existing buyer’s public profile shows only the unpaid total with no lot links. Verify $6,451.25 fee and $122,573.75 seller amount on payment and a half-cent example ($1.10 yields a $0.06 fee and $1.04 seller amount). |
| REQ-8 AC4: Delayed timely payment and the same seller link | edge | Deliver the verified timely event after the Unpaid transition, twice and reordered. One correction yields Paid with separate confirmation and arrival times. Decrement the existing buyer count once, suppress any unsent Unpaid message and send Payment received once to an active opted-in seller and zero to an opted-out seller. An already-sent Unpaid link shows the current Paid order to the seller, prompts sign-in for visitors and returns no details to unrelated accounts. |
| Delayed confirmation after deletion of either party | edge | Repeat with the buyer deleted and with the seller deleted. Keep the exact order amounts and reconciliation result, with no profile recreation, new access, restored identity link or mail to a deleted account. |
| Unpaid email preference at initial expiry and on retry | edge | Expire orders with no timely confirmation for an active opted-in seller and an active opted-out seller. The opted-in seller receives one Unpaid email with a link that opens that exact Unpaid order when signed in as that seller. The opted-out seller receives zero. Retry expiry processing and notification delivery and verify the respective totals are still one and zero. |

## Notes

Needs STR-1, STR-2, STR-12 and STR-22.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Validate the signed raw Stripe test event before parsing and persist the minimum reconciliation fields. Use the signed success event’s `created` second provisionally per the spec. Its validity as confirmation time is a required provider proof, including the exact-cutoff boundary.

**Approved batch scope.** Use the local Stripe test adapter for development, CI and QA. Provider proof of confirmation timing remains with STR-27. Complete the STR-23 portion of [BUG-40](BUG-40.md) by verifying database settlement uniqueness after a migration round trip. The separate index check stays with STR-27. Keep the approved matrix and the STR-22 checkout recovery rules.

**Proposed payment recovery correction.** Resolve high [BUG-240](BUG-240.md) before QA. Preserve the first arrival time and the minimum verified event fields before acknowledging receipt. Use the existing durable reconciliation path to recover the session after an unavailable provider lookup, without requiring another inbound delivery. Keep all order, amount, currency, session, expiry and privacy assertions. Exercise recovery after worker restart with the local Stripe adapter. The scope includes the smallest required storage or migration adjustment and focused regression coverage under the normal test-lock rules. Keep the approved matrix and leave unrelated medium and low findings in the backlog. Provider confirmation-time proof remains with STR-27.
