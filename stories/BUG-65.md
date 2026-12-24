# BUG-65 · Cover request bodies and parameter locations in client generation

Severity: medium
Category: prd
Status: fixed
Owner: STR-1

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the baseline client generator rejects request bodies and parameters outside the path. The baseline’s own thin sample contract is unaffected.

## Acceptance

Verify request bodies and approved parameter locations against the generated contracts as STR-1 feature route shapes activate. Check the already-completed foundation STR-1 report for its contract generator work before assigning any additional implementation.

## Merged verification

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) confirmed that the generator now handles request bodies and query parameters, with registered invitation and confirmation contracts demonstrating both. [Independent STR-1 QA](../.pod/reports/STR-1-qa-20261224T050135Z.md) verified stable generation and [PR #4](https://github.com/ajpasco/pod-test-auctions-codex/pull/4) merged the STR-1 generator into foundation. Feature-specific gaps remain in BUG-37 and BUG-79.
