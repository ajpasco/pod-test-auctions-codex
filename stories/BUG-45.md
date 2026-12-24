# BUG-45 · Handle key rotation for already-queued account action mail

Severity: medium
Category: core-flow
Status: open

Workaround: Reissue the invitation or request a new confirmation or reset link after rotation.

## Evidence

The [STR-2 independent review](../.pod/reports/STR-2-review-20261224T052552Z.md) found that the worker cannot recover the expected invitation, confirmation or reset token when the signing configuration changes between enqueue and dispatch. This requires an operator rotation during that interval. The current local fixtures do not rotate production credentials.

## Acceptance and ownership

- In the account-action stories STR-4, STR-5 and STR-6, exercise mail queued before a simulated rotation with isolated secret fixtures. Pending actions complete safely or remain recoverable by the approved account retry path, with no invalid link or raw token stored in the database.
