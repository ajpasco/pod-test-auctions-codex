# BUG-58 · Count provider calls in invitation delivery regression evidence

Severity: medium
Category: test
Status: fixed
Owner: STR-5

## Evidence

The [independent STR-4 review](../.pod/reports/STR-4-review-20261224T145641Z.md) found that the local inbox deduplicates repeated calls, so the invitation test can pass with one inbox row even if the worker calls the provider twice. No repeated provider call was observed.

## Acceptance

When [STR-5](STR-5.md) tests invite redemption and confirmation mail through the shared worker, count local provider calls as well as inbox rows for invitation delivery. Preserve the existing concurrency and exactly-once checks. Keep additive locked-test coverage in a separate test-only commit.

## Merged verification

Separate test-only commit `3efde6c` adds provider-call counts alongside the concurrent invitation inbox assertions. [Independent STR-5 review](../.pod/reports/STR-5-review-20261224T164513Z.md) accepted the change and [independent QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) verified one provider call and one inbox entry. [PR #20](https://github.com/ajpasco/pod-test-auctions-codex/pull/20) merged it into foundation.
