# BUG-43 · Check overdue mail alerts independently of dispatch backlog

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that overdue-claim alerts wait behind the same limited sweep as dispatch. A crash between the persisted alert marker and sending the report can also leave the claim permanently unreported. This is an operator visibility issue for unresolved mail while it remains held for reconciliation.

## Acceptance and ownership

- In the next story that touches overdue reconciliation or alert scheduling, check an unresolved claim independently of a queue of slow sends. Assert there is no alert before ten minutes and the overdue claim is reported at the threshold without requiring a new send.
- Preserve a retryable record through an interruption between the alert decision and dispatch. Include the boundary and interruption in the regression. STR-27 retains the monitoring proof if no earlier story touches this path.

[STR-27 independent QA](../.pod/reports/STR-27-qa-20261225T165851Z.md) reproduced an overdue claim that appeared only on the second sweep after a batch of 24 sends. Interrupting after the marker persisted but before reporting suppressed the retry.

[STR-27 follow-up review](../.pod/reports/STR-27-review-20261225T174240Z.md) found that the scorecard still calls the underlying behavior unproved. Bring the two independent QA observations above into the scorecard and keep the operator alert confirmation open.
