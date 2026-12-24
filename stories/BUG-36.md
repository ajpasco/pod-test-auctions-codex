# BUG-36 · Preserve the approved API forwarding contract

Severity: medium
Category: prd
Status: fixed

## Evidence

The [STR-0 third independent review](../.pod/reports/STR-0-review-20261224T035643Z.md) found that the route used for sanitized outage handling forwards only GET and POST. Requests using other methods under the approved API contract can be refused before reaching FastAPI.

## Acceptance

- Verify the browser-facing route forwards authorized API methods in the approved contract to FastAPI and preserves the expected response. Keep authentication, headers, and sanitized upstream failure behavior intact.

## Review follow-up

The forwarding route exports GET and POST. The reviewer found other methods can return a 405 at the web boundary. Review reported no current STR-0 core user flow blocked. [STR-0 formal review](../.pod/reports/STR-0-review-20261224T041618Z.md)

Owning step is STR-1 API contract registration, before a dependent product route uses another HTTP method.

## Independent QA evidence

Confirmed all 41 registered operations, including authenticated PUT, PATCH and DELETE, reached the expected FastAPI boundary. [STR-1 independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md)

## Resolution

The browser-facing API forwarded all 41 registered operations to FastAPI, including authenticated PUT, PATCH and DELETE, with session, origin, CSRF and JSON behavior verified. The sanitized upstream-failure assertion passed. [Independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md) verified these outcomes. [STR-1 PR #4](https://github.com/ajpasco/pod-test-auctions-codex/pull/4) passed all required checks and merged into the foundation batch at `3453977`.
