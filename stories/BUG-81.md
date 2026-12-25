# BUG-81 · Retire unused account entry request models

Severity: low
Category: prd
Status: open

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found unused SignIn and Join request models with field limits and shapes that differ from the assembled routes.

## Acceptance

Remove obsolete definitions after checking for callers and retain the active generated and live contracts.

The [marketplace batch review](../.pod/reports/lotline-run2-marketplace-batch-review-20261225T011115Z.md) identified additional unused PasswordReset, ListingDraft, PhotoUpload, PhotoUploadTarget and AuditAction definitions after the active routes introduced separate models. Check these definitions alongside the original sign-in and join cases.

[Payments batch review](../.pod/reports/lotline-run2-payments-batch-review-20261225T150325Z.md) identified an unused order reader that duplicates authorization and an obsolete deletion status type that declares strings where the live route returns structured obligations.
