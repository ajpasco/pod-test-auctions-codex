# STR-22: Open a winner’s order and hosted test checkout
Requirements: REQ-4, REQ-8, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/auctions/bidding.py api/app/auctions/closing.py api/app/routers/orders.py api/app/routers/checkout.py api/app/payments/orders.py api/app/payments/checkout.py api/app/payments/stripe_client.py api/app/fixtures/checkout.py api/tests/test_checkout.py web/app/(account)/orders/** web/app/(public)/lots/** web/components/orders/order-summary.tsx web/components/auction/result.tsx web/lib/api.ts web/e2e/checkout.spec.ts

## What

- Only the winner sees the buyer checkout action. The two authorized order parties can see their respective order with lot, closing price and deadline. A visitor sees the public result and verification.
- Open hosted Stripe Checkout in test mode. Invalid payment details are handled there. A cancelled checkout returns to the matching order. A submitted checkout shows pending until provider confirmation or expiry.
- Reuse an open session. Reconcile uncertain creation and renew an expired session while the original order window is open, preserving the price and deadline. Keep card data with the provider.
- Mockup screens include [order due](../docs/mockup.html#order-due), [seller due](../docs/mockup.html#seller-due), [checkout](../docs/mockup.html#checkout), [checkout cancelled](../docs/mockup.html#checkout-cancelled), [checkout error](../docs/mockup.html#checkout-error), [checkout pending](../docs/mockup.html#checkout-pending), [order access required](../docs/mockup.html#order-access-required).

## Out of scope

Marking Paid or Unpaid, rating, payouts and real transactions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-8 AC1: Winner and seller view a sold lot and order | works | Winner can reach hosted test checkout. Seller sees their own order and amount without buyer checkout. Public viewers see no order details. |
| Signed-out, unrelated account, expired order or provider error | fails properly | Prompt sign-in or deny as applicable. No hosted checkout link or protected amount escapes. Keep the order and retry available when eligible. |
| Concurrent open, renewal after 24 hours and first access in last minute | edge | Reuse per-order creation and idempotency. Allow the shorter order window with the provider minimum session lifetime, recheck the cutoff before returning the link, and never move the original deadline. |
| Porsche checkout cancellation keeps its order | works | The authorized winner cancels hosted test checkout and returns to the same Porsche order showing $129,025.00 due. Pay remains available while Due in the active window. When expired show the current expired state with no checkout. Signed-out return prompts sign-in and another account receives no order details. |
| REQ-8 AC5: Hosted validation, correction and pending return | edge | Through the local hosted checkout substitute, submit an invalid expiry, correct the value and retry before the same deadline. Validation and card data stay with the provider. The authorized return names the same Porsche and $129,025.00 amount and shows confirmation pending until a signed confirmation or expiry. No card fields or raw card values enter Lotline. |
| Checkout first eligible instant and viewer deadline | edge | For a fractional result instant the order is recorded immediately. Checkout is unavailable just before the first whole UTC second and opens at that second while Due. At due_at the checkout action disappears. The order shows the same deadline in each viewer’s local time zone. |

## Notes

Needs STR-1, STR-5 and STR-12.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use local Stripe fixtures in regular CI. Keep the $1,000,000 ceiling. Provider evidence belongs to STR-27.

**Founder decision for this batch.** Complete [BUG-179](BUG-179.md) and [BUG-200](BUG-200.md) with STR-22. The scope includes the auction writers, any required database migration and focused regression coverage for the elapsed UTC timing cases in both bug records. Keep the originally approved checkout matrix. Use only Stripe test mode. Use the approved local hosted checkout fixture for development, CI and regular QA; provider evidence remains with STR-27. If a required account, key or sign-in is unavailable, report what is needed. Decision `msg_7688880dcd1e`.

**Founder decision on checkout recovery.** Resolve high [BUG-235](BUG-235.md) using the rules in its revised acceptance. After a failed or unanswered creation with no saved session ID, a successful empty provider lookup permits a new attempt immediately. Reuse a matching session. A failed lookup returns the existing retry error. Keep the saved-session reuse, renewal and completed-session rules and persist the session ID before giving the buyer its link. Preserve the original deadline, buyer and amount.

Remove the operator command introduced in `099cd4b` and its documentation. Only the test from `826efe2` may change under the normal Test-change rules. Keep all other locked assertions and the approved test matrix. Cover the revised outcome for BUG-235 and the test gap in BUG-238. Use the local Stripe adapter in test mode only. This is one build round with independent review and QA focused on the correction. The other medium and low findings stay in the backlog. Decision `msg_2c029ec0ad34` supersedes the prior checkout hold.
