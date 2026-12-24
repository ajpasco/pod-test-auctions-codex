# STR-6: Reset a forgotten password
Requirements: REQ-1, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/password_reset.py api/app/accounts/password_reset.py api/app/fixtures/password_reset.py api/tests/test_password_reset.py web/app/(account)/reset/** web/components/account/reset-form.tsx web/lib/api.ts web/e2e/password-reset.spec.ts

## What

- A user requests a reset from sign-in and receives the same acknowledgment for any valid email. An eligible account gets a one-hour single-use reset link.
- Set a new 12–128 character password with matching confirmation. Keep a usable retry beside corrections and offer a fresh link for an unusable token.
- The user can then sign in with the new password.
- Mockup screens include [reset request](../docs/mockup.html#reset-request), [reset sent](../docs/mockup.html#reset-sent), [reset email error](../docs/mockup.html#reset-email-error), [reset](../docs/mockup.html#reset), [reset password error](../docs/mockup.html#reset-password-error), [reset expired](../docs/mockup.html#reset-expired), [email reset](../docs/mockup.html#email-reset).

## Out of scope

Invite or account deletion behavior.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid reset then sign-in | works | The new password authenticates and the former password fails. |
| Malformed email, mismatched confirmation or unusable token | fails properly | Show the PRD’s corrective message and preserve the appropriate editable values. |
| Unknown email, concurrent redemption and exact expiry | edge | Acknowledgment stays neutral, only one use is accepted and an expired token cannot change the password. |
| REQ-1 AC5: Reset form validation and links | fails properly | Empty, malformed or over-254-character email shows “Enter a valid email address.” Correcting it can submit. Accept matching 12- and 128-character passwords. Short, long and mismatched entries get the same checks and messages as registration. An expired, consumed or malformed link shows “Request a new reset link.” |

## Notes

Needs STR-1, STR-2 and STR-3.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.
