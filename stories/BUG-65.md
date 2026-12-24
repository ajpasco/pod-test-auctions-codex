# BUG-65 · Cover request bodies and parameter locations in client generation

Severity: medium
Category: prd
Status: open
Owner: STR-1

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the baseline client generator rejects request bodies and parameters outside the path. The baseline’s own thin sample contract is unaffected.

## Acceptance

Verify request bodies and approved parameter locations against the generated contracts as STR-1 feature route shapes activate. Check the already-completed foundation STR-1 report for its contract generator work before assigning any additional implementation.
