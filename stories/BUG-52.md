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

Independent QA submitted valid credentials from two fresh tabs at both viewport widths. Six of twelve submissions per width returned a 403 CSRF error. Single-tab retry remained available. [STR-3 QA](../.pod/reports/STR-3-qa-20261224T142811Z.md).
