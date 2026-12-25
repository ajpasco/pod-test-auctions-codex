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

[Verification batch review](../.pod/reports/lotline-run2-verification-batch-review-20261225T100844Z.md) and [QA](../.pod/reports/lotline-run2-verification-qa-20261225T101354Z.md) found string details for invalid UUIDs on four receipt and verification routes whose generated contract describes an array. Cover those route responses as well.

[Independent STR-24 review](../.pod/reports/STR-24-review-20261225T125955Z.md) found that rating validation returns a field-message object where the generated contract advertises an array. Cover the actual and generated rating error responses.

[STR-24 independent QA](../.pod/reports/STR-24-qa-20261225T131625Z.md) observed the rating 422 schema mismatch in a live response.

[Payments batch review](../.pod/reports/lotline-run2-payments-batch-review-20261225T150325Z.md) found missing contract descriptions for checkout's 404, 409 and 410 outcomes, rejected webhooks and the unavailable-profile 404. Cover these generated and live responses.
