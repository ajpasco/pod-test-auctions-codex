# BUG-53 · Verify exact sign-in pause and session expiry boundaries

Severity: medium
Category: test
Status: open
Owner: STR-6

## Evidence

The [independent STR-3 review](../.pod/reports/STR-3-review-20261224T142503Z.md) found the test checks the pause immediately and after shifting time by 15 minutes, so it cannot rule out a shorter pause. It also expires the session before a later request, so it cannot distinguish an inclusive expiry comparison. The review found a test coverage gap.

## Acceptance

When [STR-6](STR-6.md) verifies password recovery into sign-in and session invalidation, cover the last instant before the pause ends and the instant the server permits retry. Check the session boundary at exact expiry and preserve the existing assertions. Add the coverage in a separate locked-test commit.

Independent QA bracketed the pause with 429 at 14m55s and recovery at 15m01s and bracketed session expiry. The exact boundary assertions are still open. [STR-3 QA](../.pod/reports/STR-3-qa-20261224T142811Z.md).
