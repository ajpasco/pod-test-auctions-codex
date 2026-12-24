# BUG-73 · Require an explicit confirmation after signing out

Severity: medium
Category: core-flow
Status: open
Owner: STR-6
Workaround: Close pending confirmation tabs before signing out.

## Evidence

The [second independent STR-5 review](../.pod/reports/STR-5-review-20261224T164513Z.md) found that a confirmation page opened before sign-out can automatically submit after sign-out. A fresh pre-login context then allows the confirmation response to start a session again without another click. The finding was static and depends on a pending valid confirmation link in the same browser.

## Acceptance

When STR-6 verifies that password recovery and account-action transitions preserve sign-out and revocation, cover the case of a pending confirmation tab. Completion after sign-out must require an explicit action before starting another session. Preserve the normal authenticated and signed-out confirmation paths.

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) reproduced this at both widths by delaying a pending confirmation tab through sign-out. The tab created a new session for the same fixture account. Normal sign-out and session revocation passed the separate test.
