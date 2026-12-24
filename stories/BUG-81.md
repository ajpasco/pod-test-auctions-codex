# BUG-81 · Retire unused account entry request models

Severity: low
Category: prd
Status: open
Owner: STR-6

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found unused SignIn and Join request models with field limits and shapes that differ from the assembled routes.

## Acceptance

When STR-6 extends account request schemas, remove obsolete definitions if they have no callers and retain the active generated and live contracts.
