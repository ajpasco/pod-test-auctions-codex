# BUG-45 · Handle key rotation for already-queued account action mail

Severity: medium
Category: core-flow
Status: open

Workaround: Reissue the invitation or request a new confirmation or reset link after rotation.

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that the worker cannot recover the expected invitation, confirmation or reset token when the signing configuration changes between enqueue and dispatch. This requires an operator rotation during that interval. The current local fixtures do not rotate production credentials.

## Acceptance and ownership

- In the account-action stories STR-4, STR-5 and STR-6, exercise mail queued before a simulated rotation with isolated secret fixtures. Pending actions complete safely or remain recoverable by the approved account retry path, with no invalid link or raw token stored in the database.

## Merged invitation evidence

The invitation case used isolated synthetic signing configuration. Stale queued mail was suppressed and the admin could reissue the invitation through the approved flow. [Independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T153037Z.md) verified the rotation coverage and [PR #8](https://github.com/ajpasco/pod-test-auctions-codex/pull/8) merged it into the foundation batch. Confirmation and reset remain open in STR-5 and STR-6.

## Merged confirmation evidence

The STR-5 case suppressed the stale queued confirmation under an isolated synthetic signing change and produced a usable replacement through authorized resend. [Independent QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) confirmed the coverage and [PR #20](https://github.com/ajpasco/pod-test-auctions-codex/pull/20) merged it into foundation. Password reset remains open in STR-6.
