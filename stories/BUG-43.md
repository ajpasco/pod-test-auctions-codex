# BUG-43 · Check overdue mail alerts independently of dispatch backlog

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that overdue-claim alerts wait behind the same limited sweep as dispatch. A crash between the persisted alert marker and sending the report can also leave the claim permanently unreported. This is an operator visibility issue for unresolved mail while it remains held for reconciliation.

## Acceptance and ownership

- In the next story that touches overdue reconciliation or alert scheduling, check an unresolved claim independently of a queue of slow sends. Assert there is no alert before ten minutes and the overdue claim is reported at the threshold without requiring a new send.
- Preserve a retryable record through an interruption between the alert decision and dispatch. Include the boundary and interruption in the regression. STR-27 retains the monitoring proof if no earlier story touches this path.
