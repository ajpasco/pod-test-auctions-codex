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
| Fractional and integral order creation, timely/at/late confirmations delivered twice after expiry | edge | For 12:00:00.750, availability is 12:00:01 and due 172,800 seconds later. An exact-second creation is unchanged. Only confirmation strictly before expiry reconciles, including after session renewal or close recovery. Compare arrival and confirmation separately. |
| Reordered event, sent and unsent Unpaid, deleted-party fixtures | edge | Update count only on an existing profile, suppress stale unsent mail, reuse the authorized seller link, honor preferences and never recreate or notify a deleted participant. |

## Notes

Needs STR-1, STR-2, STR-12 and STR-22.

Validate the signed raw Stripe test event before parsing and persist the minimum reconciliation fields. Use the signed success event’s `created` second provisionally per the spec. Its validity as confirmation time is a required provider proof, including the exact-cutoff boundary.
