# BUG-68 · Validate confirmation writes against the active session context

Severity: medium
Category: prd
Status: open
Owner: STR-6

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that an authenticated confirmation write uses the pre-login CSRF context. The approved spec requires active-session writes to validate against that session. A separate confirmation-token ownership check remains. No unauthorized write was demonstrated.

## Acceptance

When STR-6 adds password recovery and checks the shared account-action context, verify that authenticated confirmation validates against the active session, with the intended signed-out confirmation case still usable. Preserve authorization and existing request refusals.
