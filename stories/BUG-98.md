# BUG-98 · Apply the specified request size limits to password reset input

Severity: low
Category: prd
Status: open
Owner: STR-27

## Evidence

The [independent STR-6 review](../.pod/reports/STR-6-review-20261224T202539Z.md) recorded this finding. The review found that the reset request models omit the Pydantic size limits required by the spec, including a bound on confirmation input.

## Acceptance

Verify bounded reset request fields against the spec and retain the existing corrective feedback for supported inputs.
