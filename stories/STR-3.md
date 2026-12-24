# STR-3: Sign in and sign out
Requirements: REQ-1, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/sessions.py api/app/accounts/login.py api/app/accounts/sessions.py api/app/dependencies.py api/app/fixtures/login.py api/tests/test_sessions.py web/app/(account)/sign-in/** web/components/account/sign-in-form.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/sign-in.spec.ts

## What

- Returning members sign in, see Browse for their role and can sign out. Protected pages prompt signed-out visitors to sign in, while public Browse and verification remain available.
- Keep password reset reachable from the sign-in form and its errors. Show the named lockout message after five wrong passwords in 15 minutes for an email.
- Sessions expire after 30 days or on server-side sign-out. Suspended members see the documented restricted state.
- Mockup screens include [sign in](../docs/mockup.html#sign-in), [sign in error](../docs/mockup.html#sign-in-error), [sign in paused](../docs/mockup.html#sign-in-paused), [suspended](../docs/mockup.html#suspended).

## Out of scope

Changing suspension state and resetting passwords.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Sign-in and sign-out | works | The authorized account is recognized and the signed-out session cannot be reused. |
| Invalid credentials or suspended account | fails properly | Show the applicable PRD message and grant no protected access. |
| Concurrent wrong passwords, expiry and rate window | edge | Shared limits impose a 15-minute pause and a session at its expiry boundary cannot authorize a request. |

## Notes

Needs STR-1.

This slice owns shared session issuance, validation and revocation. Exercise sign-in with the local seeded admin and sample accounts, including a suspended fixture.
