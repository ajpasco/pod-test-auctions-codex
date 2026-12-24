# BUG-35 · Keep sensitive query values out of development logs

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-0 third independent review](../.pod/reports/STR-0-review-20261224T035643Z.md) found the documented development start still logs unredacted request URLs. The corrected production upstream failure path uses safe metadata.

## Acceptance

- Under the documented local development start, confirm request logging keeps its supported metadata and omits synthetic sensitive query values. Preserve the separately verified production outage behavior.
