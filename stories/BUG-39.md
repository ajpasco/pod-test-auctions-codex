# BUG-39 · Exercise assembled socket and admin authorization wiring

Severity: medium
Category: test
Status: open

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the reserved WebSocket check can pass without app registration and the admin guard fixture checks only a signed-out caller. The review reported coverage gaps, without a demonstrated protection failure in the assembled code.

## Acceptance and ownership

- STR-11 verifies that the assembled API actually registers the expected live WebSocket, in addition to any metadata assertion.
- STR-4 verifies that a signed-in non-admin is refused by the admin boundary without side effects, independently of anonymous access checks.
