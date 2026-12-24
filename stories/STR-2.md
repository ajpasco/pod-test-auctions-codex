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

### Mail scheduler recovery and locked-test restoration

The [first independent STR-2 review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that a recoverable PostgreSQL defer failure can stop mail scheduling for the worker’s lifetime while readiness recovers. Repair this active background-worker failure. Add a test first through the worker entry point showing that one transient failed sweep deferral recovers after PostgreSQL returns, without a worker restart or duplicated dispatch. Test with isolated local fixtures.

The review ruled `c469de7` invalid. Preserve the original “Lotline mail fixture” assertion using local inbox inspection metadata, with no change to production mail content. Follow the exact put-back convention. Because valid `731653b` subsequently modifies the same test file, exactly put back `731653b` before exactly putting back `c469de7` if needed to restore each historical file state. Reapply the valid distinct-recipient fixture and any additive recipient/subject/link checks in separate test-only commits, with the restored original assertion intact. Keep each locked test change in its own commit and include no application code in it.

Preserve existing mail behavior and local-only provider substitutes. Other medium and low findings are recorded in BUG-43–46 under their affected owners. No separate repair loop for them.

The [second independent STR-2 review](../.pod/reports/STR-2-review-20261224T053642Z.md) accepted the exact test restorations and confirmed recovery from a failed sweep deferral. It found that losing PostgreSQL during the enabled queue fetch still exits the worker, and mail cannot resume until an operator restarts it. Add a worker-entry regression first using isolated PostgreSQL that interrupts polling, verifies the same worker recovers after the database is available, and verifies queued notifications are handled once. Preserve the separate prior deferral, lock, readiness and inbox evidence. Scope this correction to actual blocking worker recovery. BUG-43 through BUG-47 remain assigned to their affected owners. Put any changes to locked tests in separate test-only commits and use only local provider substitutes.

### Mail worker startup recovery

The [third independent STR-2 review](../.pod/reports/STR-2-review-20261224T054518Z.md) confirmed established-connection recovery and all test rulings. Initial queue pool startup can time out while PostgreSQL is unavailable, exit the worker and stop heartbeats. An operator restart is currently required. Treat this enabled worker startup failure as high, category deploy. Add a worker-entry regression first that exhausts the initial database connection wait, makes isolated PostgreSQL available, and verifies the same worker resumes and handles queued mail exactly once. Cover expected database unavailability during startup as well as established polling and sweep recovery without weakening existing tests. Use local fixtures, preserve safe handling of real configuration errors and cancellation, and keep any locked test changes in a separate test-only commit. This narrows verification of the existing delivery contract and does not change product behavior or backlog ownership.

### Mail worker malformed connection configuration

The [fourth independent STR-2 review](../.pod/reports/STR-2-review-20261224T055539Z.md) accepted real startup outage recovery and all lock rulings. A nonnumeric PostgreSQL `connect_timeout` passes initial DSN parsing, leaks its raw value in the pool log and leaves the worker retrying with healthy readiness. This is an enabled high deploy failure for an invalid startup configuration. Write a worker-entry regression first with a synthetic marker in this malformed option. Require a clear configuration failure with no marker in captured logs or exception and no healthy heartbeat from an unusable mail queue. Preserve transient startup, established poll and sweep recovery, cancellation, normal connection options, and all original test assertions. Check how the enabled worker, heartbeat and pool distinguish permanent configuration failures from temporary database unavailability. Use isolated local fixtures only and keep each locked-test change in a separate test-only commit. The product contract and backlog ownership do not change.

### Founder decision after review five

Allan’s decision, relayed through Claude in `msg_b56af6ebdaa9`, was “file bugs and continue”. The [fifth independent review](../.pod/reports/STR-2-review-20261224T060159Z.md) remains `changes` with all eight test rulings. [BUG-48](BUG-48.md) and [BUG-49](BUG-49.md) remain open deploy findings, assigned to STR-9. In `msg_c535c5734ccf`, Allan rated both medium based on the absence of demonstrated harm from these operator configuration cases. The reviewer’s original severity remains recorded in the review. The decision authorizes independent QA and the ordinary test-lock and CI path, with any gate refusal reported. The two findings are exceptions to further repair within STR-2. All story criteria and independent checks remain in force.

The [first independent QA](../.pod/reports/STR-2-qa-20261224T064039Z.md) ran before the medium ratings and standing review guidance were in its trusted base. It reproduced [BUG-48](BUG-48.md) and [BUG-49](BUG-49.md) in the isolated fixture environment and observed the low [BUG-50](BUG-50.md) listener traceback. The QA report and verdict remain as written. The coordinator authorized one independent recheck with the current trusted founder guidance if the normal flow permits. Recheck both configuration cases and normal evidence for this story, keeping the requirements and every matrix row in force.
