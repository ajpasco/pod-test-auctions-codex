# BUG-61 · Isolate the baseline append-only trigger fixture from migrated tables

Severity: medium
Category: test
Status: fixed
Owner: STR-1

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the baseline trigger fixture creates permanent `log_entries` and `admin_actions` tables after migrations. The fixture can conflict once STR-1 creates its own migrated tables. The isolated STR-0 baseline is unaffected.

## Acceptance

In the STR-1 integration, isolate the fixture tables and independently verify migrated mutation refusals. Check the already-completed foundation STR-1 report for the temporary-table change before assigning any additional work.

## Verified STR-1 resolution

Commit `8822f50` isolates the baseline fixture in temporary PostgreSQL tables and preserves both mutation-refusal assertions. [Independent STR-1 review](../.pod/reports/STR-1-review-20261224T045828Z.md) ruled the change valid. [Independent STR-1 QA](../.pod/reports/STR-1-qa-20261224T050135Z.md) verified migration round trips and that migrated PostgreSQL tables refuse log and admin-history mutations. [STR-1 PR #4](https://github.com/ajpasco/pod-test-auctions-codex/pull/4) merged into foundation at `3453977`. The baseline finding required no additional implementation in foundation.
