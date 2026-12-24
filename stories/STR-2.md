# STR-2: Deliver queued messages reliably
Requirements: REQ-1, REQ-7, REQ-12, REQ-14
Visible: no
Product: no
Files: api/app/notify/** api/app/fixtures/mail.py api/app/worker.py api/tests/test_mail_delivery.py docs/runbooks/operations.md

## What

- Account and auction actions can queue durable mail by event, kind and recipient. A worker sends via Postmark and local runs expose the delivered fixture through the baseline inspection command.
- On retry, reconcile any uncertain send before dispatching it again. Recheck the recipient, required versus optional rules and whether the event still applies immediately before sending.
- Operators can see safe failure details and recover interrupted work without seeing private message contents in logs.

## Out of scope

Feature-specific trigger rules and screens are covered by the producer stories.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Committed notification | works | One qualifying message with the right link is delivered. |
| Provider timeout or ambiguous send | fails properly | Reconcile via provider records before a resend, retain unresolved work and alert after ten minutes if unresolved. |
| Crash or concurrent worker plus suppression | edge | Committed unsent mail is recovered, a sent event is not repeated, and deleted recipients and stale unsent notices are suppressed. |
| Mandatory, optional and account message dispatch | works | A qualifying Won, Sold or Listing removed message is delivered regardless of optional preferences. The current setting controls each optional type. Invite, confirmation and reset mail bypass auction preferences and the link points to the same account action, lot or order. |
| Claim unresolved after a send | edge | If the provider may have accepted an attempt, reconcile metadata and keep the claim without a second send while the outcome is unknown. Alert after ten minutes if unresolved. Recovered delivery is recorded once. |

## Notes

Needs STR-1.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

Use the [send claim and reconciliation contract](../docs/spec.md#checkout-and-email-in-both-tiers). Producers enqueue transactionally and the worker retries, using local provider substitutes during ordinary regression.
