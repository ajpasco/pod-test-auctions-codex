# BUG-33 · Check CSRF token validation with an otherwise valid request

Severity: medium
Category: test
Status: fixed

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that the CSRF regression is also rejected by origin validation, leaving token checks unverified by that case.

## Acceptance

- With the allowed origin and an authenticated fixture session, verify missing and different-session CSRF tokens are refused. The legitimate token succeeds. Preserve the independent origin and account isolation assertions.


## Resolution

[STR-0 PR #3](https://github.com/ajpasco/pod-test-auctions-codex/pull/3) merged into the foundation batch at `102d189`. The tests cover refusal with an allowed origin and both a missing token and a token from another fixture session. Existing isolation and origin coverage remained. The [formal review](../.pod/reports/STR-0-review-20261224T041618Z.md) validated the additive tests and [independent QA](../.pod/reports/STR-0-qa-20261224T041850Z.md) passed on the corrected baseline. Required CI passed.
