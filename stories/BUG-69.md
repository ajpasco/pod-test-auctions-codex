# BUG-69 · Offer usable sign-in recovery after an uncertain registration

Severity: medium
Category: core-flow
Status: fixed
Owner: STR-6
Workaround: Open Sign in and use the credentials entered during registration.

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that if registration commits and the response is lost, retry can show the consumed-invite message and suggest a new invitation even though the new account exists. This was static review.

## Acceptance

When STR-6 connects account recovery to sign-in, verify that someone retrying an uncertain registration has a reachable sign-in recovery action. Preserve neutral recovery messaging and single-use invitation behavior.

[Marketplace browser QA](../.pod/reports/BUG-142-qa-20261225T003851Z.md) verified the existing recovery at both widths. After the committed response was dropped, the retry kept a neutral consumed-invite response. Navigation's Sign in reached the existing account, and reopening the invitation showed an inline Sign in action. There was one account and one consumed invitation.
