# BUG-38 · Match request validation errors to the generated contract

Severity: medium
Category: prd
Status: fixed

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the app's validation handler emits a string detail while reserved routes describe FastAPI's array detail for a 422 response. Client handling can diverge when parameterized routes activate.

## Acceptance and ownership

- With the first account story that exercises typed request validation, verify the generated contract and the actual 422 response agree for a malformed request. Preserve the established validation messages and expected status.

## Independent QA evidence

Independently confirmed the generated schema and current 422 response shape disagree. Retained medium with the assigned account API owner. [STR-1 independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md)

## Merged verification

STR-3 exercised the first active typed account route. Independent QA verified that a numeric password receives 422 with a string error detail matching the generated sign-in contract and that wrong credentials receive 401. [QA report](../.pod/reports/STR-3-qa-20261224T142811Z.md). Merged into the foundation batch in [PR #7](https://github.com/ajpasco/pod-test-auctions-codex/pull/7).
