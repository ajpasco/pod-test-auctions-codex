# BUG-36 · Preserve the approved API forwarding contract

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-0 third independent review](../.pod/reports/STR-0-review-20261224T035643Z.md) found that the route used for sanitized outage handling forwards only GET and POST. Requests using other methods under the approved API contract can be refused before reaching FastAPI.

## Acceptance

- Verify the browser-facing route forwards authorized API methods in the approved contract to FastAPI and preserves the expected response. Keep authentication, headers, and sanitized upstream failure behavior intact.
