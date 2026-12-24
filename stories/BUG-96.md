# BUG-96 · Prevent duplicate reset email after an uncertain response

Severity: medium
Category: prd
Status: open
Owner: STR-15

## Evidence

The [independent STR-6 review](../.pod/reports/STR-6-review-20261224T202539Z.md) recorded this finding. Retrying a reset request after its response is lost can issue a second usable link and enqueue another email. The review identified this as a REQ-12 AC1 retry issue.

## Acceptance

Verify that retrying an uncertain reset request leaves one effective request and one email, while preserving the neutral acknowledgment and normal later reset requests.
