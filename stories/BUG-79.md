# BUG-79 · Match confirmation error responses to the generated contract

Severity: medium
Category: prd
Status: open
Owner: STR-6

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that the active confirmation POST advertises array-shaped 422 details while its handler returns string detail. The recipient endpoint also has an undocumented confirmed-member 404. The merged BUG-38 result concerned sign-in.

## Acceptance

When STR-6 extends shared account contracts, verify generated and live confirmation error shapes and preserve the approved private recovery responses.
