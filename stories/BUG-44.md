# BUG-44 · Honor an opt-out committed just before mail dispatch

Severity: medium
Category: prd
Status: fixed

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that optional preference is read before an awaited lot or order lookup. A member changing preference during that interval could receive the optional notice.

## Acceptance and ownership

- In STR-15, commit an opt-out during the last event lookup before the delivery call. The optional mail is suppressed using the current preference. Required notices and account action mail keep their existing rules.

[Independent STR-15 QA](../.pod/reports/STR-15-qa-20261225T062407Z.md) verified the opt-out timing and confirmed that required and account-action mail still sends.
