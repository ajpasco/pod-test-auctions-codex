# STR-40: Match order summaries and payment outcome notices
Requirements: REQ-7, REQ-8, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/tests/test_payment_expiry.py api/tests/test_payment_reconciliation.py web/app/(account)/orders/** web/components/orders/order-summary.tsx web/components/orders/order-status.tsx web/e2e/checkout.spec.ts web/e2e/payment-outcomes.spec.ts

## What

Compare the approved [order due](../docs/mockup.html#order-due), [paid buyer](../docs/mockup.html#buyer-paid), [paid seller](../docs/mockup.html#seller-paid), [expired buyer order](../docs/mockup.html#buyer-unpaid), [unpaid seller](../docs/mockup.html#seller-unpaid), [corrected order](../docs/mockup.html#seller-paid-late), [seller order due](../docs/mockup.html#seller-due), [cancelled checkout](../docs/mockup.html#checkout-cancelled), [pending confirmation](../docs/mockup.html#checkout-pending) [Unpaid email](../docs/mockup.html#email-unpaid) and [Won email](../docs/mockup.html#email-won) states.

- **[BUG-239](BUG-239.md)** Order identity, status, amount, notices and payment actions use the drawn layout and hierarchy in each state. The checkout action stays limited to the authorized winner during the active window.
- **[BUG-243](BUG-243.md)** The headings, cards and notices match the approved states, including an inert Pay control after expiry. The Unpaid email shows the correct instant in America/New_York with EST or EDT by date. Order pages show the deadline in the viewer’s time zone. Preserve authorized links and the existing delayed-payment result.

- **[BUG-324](BUG-324.md)** Use the same labeled Eastern deadline for the locally delivered Won email while preserving the recipient, amount and authorized order link.

## Out of scope

Payment amounts, the 48-hour window, authorized order access and provider reconciliation remain governed by the PRD. Use isolated fixtures without a hosted payment.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-239](BUG-239.md) · Compare buyer due, seller order, cancelled Checkout and pending-confirmation screens | works | Order identity, status, amount, notices and payment actions use the drawn layout and hierarchy in each state. The checkout action stays limited to the authorized winner during the active window. |
| [BUG-243](BUG-243.md) · Compare paid, unpaid and corrected buyer and seller views, and inspect the local Unpaid email | edge | The headings, cards and notices match the approved states, including an inert Pay control after expiry. The Unpaid email shows the correct instant in America/New_York with EST or EDT by date. Order pages show the deadline in the viewer’s time zone. Preserve authorized links and the existing delayed-payment result. |
| [BUG-324](BUG-324.md) · Open a locally delivered fictional Won notice at 1280 and 390 CSS pixels and check each season. | works | The deadline uses the same labeled Eastern format as Unpaid mail, with EST or EDT by date. The correct recipient, amount, authorized order link and viewer-local order page are preserved. |

## Notes

Needs STR-22, STR-23.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First QA corrections

The independent `.pod/reports/STR-40-qa-20261226T140309Z.md` `changes` verdict confirmed the following order presentation issues. Use isolated fictional payment fixtures and preserve amount, window, access, provider reconciliation, pending detection and delayed-payment semantics.

- For BUG-239, keep the authorized Return to order action in the pending card when a submitted order poll cannot reach its provider. The action works at 1280 and 390 CSS pixels.
- For BUG-239, match the approved compact Checkout cancelled card with its Return to order action. Preserve the original authorized retry on the reachable canonical order page during the payment window.
- For BUG-243, preserve the existing local deadline and settlement data while matching the approved normal Paid card hierarchy for buyer and seller. Keep the distinct provider confirmation and notification arrival times in the corrected late-paid view as the PRD requires. There is no separate corrected buyer drawing. Use the nearest approved corrected layout while preserving buyer-only data.

Write the corresponding regression coverage first and preserve locked assertions. Repeat paired QA at both widths and demonstrate keyboard return, active retry, private link scope and late correction using local offline fixtures.

## Email deadline decision

Opus 5.6 set the working default in Orca `msg_fd6e373c9a5e`. A static email has no browser time zone and Lotline stores no account time zone. Both Unpaid and Won mail show the correct instant in Eastern time, explicitly labeled EST or EDT by date. The authorized order page continues to show viewer-local time under REQ-13 AC1. Use the same formatter for the two messages. Cover the illustrated winter deadline, a summer deadline and a Pacific order viewer. This working default can be changed by the founder.

Repeat independent review and paired QA on BUG-239, BUG-243 and BUG-324 after the second build. Keep the corrected buyer timeline and buyer-only information. Stop if this second round asks for changes, or if the exact hosted gate fails.
