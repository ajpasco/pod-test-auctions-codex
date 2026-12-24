# BUG-95 · Recover when a password reset succeeds without a response

Severity: medium
Category: core-flow
Status: open
Owner: STR-27
Workaround: Open Sign in and use the password entered on the reset form.

## Evidence

The [independent STR-6 review](../.pod/reports/STR-6-review-20261224T202539Z.md) recorded this finding. A member may see the reset form lose its state if the password change succeeds and the response is lost. Retrying with the consumed link directs them to request another link, although the new password already works.

## Acceptance

Use a disposable account to verify recovery after a lost successful response. Let the member reach sign-in with the new password while preserving single-use link behavior.
