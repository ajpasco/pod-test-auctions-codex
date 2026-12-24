# BUG-52 · Keep concurrent first-use CSRF initialization consistent

Severity: medium
Category: core-flow
Status: open
Owner: STR-5
Workaround: Retry sign-in in one tab.

## Evidence

The [independent STR-3 review](../.pod/reports/STR-3-review-20261224T142503Z.md) found that simultaneous first sign-in requests in separate tabs can receive different tokens for the same cookie. If the second response wins before the first submission, a legitimate submission receives a CSRF error. No unauthorized action was observed.

## Acceptance

When [STR-5](STR-5.md) adds the account entry flow with shared sessions and CSRF protection, verify legitimate concurrent first-use submissions can recover or use a consistent initialization. Preserve all required CSRF refusals and isolate the test in the local account fixtures.
