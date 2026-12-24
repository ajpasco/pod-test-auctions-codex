# BUG-58 · Count provider calls in invitation delivery regression evidence

Severity: medium
Category: test
Status: open
Owner: STR-5

## Evidence

The [independent STR-4 review](../.pod/reports/STR-4-review-20261224T145641Z.md) found that the local inbox deduplicates repeated calls, so the invitation test can pass with one inbox row even if the worker calls the provider twice. No repeated provider call was observed.

## Acceptance

When [STR-5](STR-5.md) tests invite redemption and confirmation mail through the shared worker, count local provider calls as well as inbox rows for invitation delivery. Preserve the existing concurrency and exactly-once checks. Keep additive locked-test coverage in a separate test-only commit.
