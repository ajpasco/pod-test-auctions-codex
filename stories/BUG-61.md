# BUG-61 · Isolate the baseline append-only trigger fixture from migrated tables

Severity: medium
Category: test
Status: open
Owner: STR-1

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the baseline trigger fixture creates permanent `log_entries` and `admin_actions` tables after migrations. The fixture can conflict once STR-1 creates its own migrated tables. The isolated STR-0 baseline is unaffected.

## Acceptance

In the STR-1 integration, isolate the fixture tables and independently verify migrated mutation refusals. Check the already-completed foundation STR-1 report for the temporary-table change before assigning any additional work.
