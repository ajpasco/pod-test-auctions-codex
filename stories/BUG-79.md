# BUG-79 · Match confirmation and listing error responses to generated contracts

Severity: medium
Category: prd
Status: open

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that the active confirmation POST advertises array-shaped 422 details while its handler returns string detail. The recipient endpoint also has an undocumented confirmed-member 404. The merged BUG-38 result concerned sign-in.

## Acceptance

Verify generated and live confirmation error shapes and preserve the approved private recovery responses.

The [marketplace batch review](../.pod/reports/lotline-run2-marketplace-batch-review-20261225T011115Z.md) found that active listing and seller listing routes also advertise array-shaped validation errors while actual failures include strings and field dictionaries. Compare the generated shapes with real local responses for those routes.

The [bidding batch review](../.pod/reports/lotline-run2-bidding-batch-review-20261225T063732Z.md) found mismatches on active bid, private position and order routes. Compare actual and generated failures for a stale submission, ended auction, quota refusal, validation and an unavailable private record.
