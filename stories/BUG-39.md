# BUG-39 · Exercise assembled socket and admin authorization wiring

Severity: medium
Category: test
Status: fixed

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found that the reserved WebSocket check can pass without app registration and the admin guard fixture checks only a signed-out caller. The review reported coverage gaps, without a demonstrated protection failure in the assembled code.

## Acceptance and ownership

- STR-11 verifies that the assembled API actually registers the expected live WebSocket, in addition to any metadata assertion.
- STR-4 verifies that a signed-in non-admin is refused by the admin boundary without side effects, independently of anonymous access checks.

## Merged admin evidence

The signed-out request returned 401 and a signed-in member received 403. Neither produced an invitation, notification or audit row. [Independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T153037Z.md) verified this result and [PR #8](https://github.com/ajpasco/pod-test-auctions-codex/pull/8) merged it into the foundation batch. [Independent STR-11 QA](../.pod/reports/STR-11-qa-20261225T042722Z.md) verified assembled live upgrades on two API instances.
