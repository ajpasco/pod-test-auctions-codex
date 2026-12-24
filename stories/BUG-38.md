# BUG-38 · Match request validation errors to the generated contract

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the app's validation handler emits a string detail while reserved routes describe FastAPI's array detail for a 422 response. Client handling can diverge when parameterized routes activate.

## Acceptance and ownership

- With the first account story that exercises typed request validation, verify the generated contract and the actual 422 response agree for a malformed request. Preserve the established validation messages and expected status.
