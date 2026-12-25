# BUG-80 · Preserve confirmation feedback when preview is temporarily unavailable

Severity: medium
Category: core-flow
Status: open
Owner: STR-27
Workaround: Reload the original confirmation link after service recovery.

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that an unexpected confirmation preview 503 can fall through to the ordinary mailbox notice if the recipient lookup succeeds. This was static review.

## Acceptance

When STR-7 integrates the confirmation notice and recovery links with Browse, distinguish temporary failure from invalid and pending states. Keep a reachable retry for the original link.

[Marketplace browser QA](../.pod/reports/BUG-142-qa-20261225T003851Z.md) reproduced this with an isolated preview 503 while recipient lookup remained healthy. Healthy and invalid-link controls passed, and reloading the original link after recovery worked. STR-27 owns the isolated recovery rehearsal and any follow-up needed for this case.
