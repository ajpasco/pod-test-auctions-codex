# BUG-78 · Make confirmation resend safe to retry after an uncertain response

Severity: medium
Category: core-flow
Status: open
Owner: STR-6
Workaround: Request a fresh confirmation and use the newest link.

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that an accepted resend followed by a lost response can create another notification and invalidate the first email's link on retry. Both are different outbox events and ordinary deduplication cannot combine them. This was static review.

## Acceptance

When STR-6 works on shared account email recovery, verify an accepted-but-unacknowledged resend keeps one event and a usable link through retry. Keep explicit fresh resend and older-link invalidation available where intended.
