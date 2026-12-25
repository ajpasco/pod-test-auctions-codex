# STR-40: Match order summaries and payment outcome notices
Requirements: REQ-7, REQ-8, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/tests/test_payment_expiry.py api/tests/test_payment_reconciliation.py web/app/(account)/orders/** web/components/orders/order-summary.tsx web/components/orders/order-status.tsx web/e2e/checkout.spec.ts web/e2e/payment-outcomes.spec.ts

## What

Compare the approved [order due](../docs/mockup.html#order-due), [paid buyer](../docs/mockup.html#buyer-paid), [paid seller](../docs/mockup.html#seller-paid), [expired buyer order](../docs/mockup.html#buyer-unpaid), [unpaid seller](../docs/mockup.html#seller-unpaid), [corrected order](../docs/mockup.html#seller-paid-late) states.

- **[BUG-239](BUG-239.md)** Status, amount, deadline and Checkout align and use the drawn labels. The checkout action is available to the winner while due.
- **[BUG-243](BUG-243.md)** Use the drawn headings and cards, with an inert Pay control after expiry. Show accurate times and the correct lot, status and amounts. A delayed timely confirmation still updates the same order once.

## Out of scope

Payment amounts, the 48-hour window, authorized order access and provider reconciliation remain governed by the PRD. Use isolated fixtures without a hosted payment.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-239](BUG-239.md) · Open the winning buyer’s order while payment is available | works | Status, amount, deadline and Checkout align and use the drawn labels. The checkout action is available to the winner while due. |
| [BUG-243](BUG-243.md) · Compare the paid, expired and corrected buyer and seller views and their local outcome notices | edge | Use the drawn headings and cards, with an inert Pay control after expiry. Show accurate times and the correct lot, status and amounts. A delayed timely confirmation still updates the same order once. |

## Notes

Needs STR-22, STR-23.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write one regression assertion per bug before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. Close only individually verified bugs after this story merges.
