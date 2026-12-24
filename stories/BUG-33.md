# BUG-33 · Check CSRF token validation with an otherwise valid request

Severity: medium
Category: test
Status: open

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that the CSRF regression is also rejected by origin validation, leaving token checks unverified by that case.

## Acceptance

- With the allowed origin and an authenticated fixture session, verify missing and different-session CSRF tokens are refused. The legitimate token succeeds. Preserve the independent origin and account isolation assertions.
