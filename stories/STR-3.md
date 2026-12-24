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
| REQ-1 AC6: Sign-in and sign-out | works | The authorized account is recognized and the signed-out session cannot be reused. |
| Invalid credentials or suspended account | fails properly | Show the applicable PRD message and grant no protected access. |
| Concurrent wrong passwords, expiry and rate window | edge | Shared limits impose a 15-minute pause and a session at its expiry boundary cannot authorize a request. |
| Sign-in field bounds, feedback and recovery | fails properly | Accept valid email up to 254 characters and passwords of 12–128 characters. Invalid, empty or wrong credentials show “Email or password is incorrect.” Reset remains reachable on the form and after failure. |
| REQ-1 AC4: Fifth wrong password and 15-minute recovery | edge | Four failures within the window do not pause an otherwise correct sign-in. After five wrong passwords within 15 minutes the next attempt shows “Try signing in again in 15 minutes.” An otherwise eligible account can sign in once that pause ends. |
| Signed-out and suspended view | fails properly | Direct protected requests with a signed-out or revoked session prompt sign-in. Signed-out Browse and verification remain public. A suspended account sees “This account is suspended.” Protected actions are refused. |
| Desktop sign-in heading | works | At 1280 CSS pixels the heading aligns with its form and the reset link is reachable in the same group. |

## Notes

Needs STR-1.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

This slice owns shared session issuance, validation and revocation. Exercise sign-in with the local seeded admin and sample accounts, including a suspended fixture.

### Related backlog evidence

- [BUG-16](BUG-16.md), sign-in portion. Use the existing desktop sign-in matrix row to verify at 1280 CSS pixels that the heading aligns with its form and the reset action remains reachable in the same group. Record the result and desktop capture. The bid-review portion stays open for STR-10.
- [BUG-38](BUG-38.md), typed request validation on the active sign-in route. For a malformed request that reaches request-schema validation, verify its actual 422 response against the generated route contract and correct any divergence within this scope. Preserve the documented sign-in feedback and status behavior for invalid credentials. Record the observed response and contract result.
