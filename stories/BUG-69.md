# BUG-69 · Offer usable sign-in recovery after an uncertain registration

Severity: medium
Category: core-flow
Status: open
Owner: STR-6
Workaround: Open Sign in and use the credentials entered during registration.

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that if registration commits and the response is lost, retry can show the consumed-invite message and suggest a new invitation even though the new account exists. This was static review.

## Acceptance

When STR-6 connects account recovery to sign-in, verify that someone retrying an uncertain registration has a reachable sign-in recovery action. Preserve neutral recovery messaging and single-use invitation behavior.
