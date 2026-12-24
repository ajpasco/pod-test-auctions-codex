# STR-5: Join by invitation and confirm email
Requirements: REQ-1, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/join.py api/app/routers/confirmation.py api/app/accounts/registration.py api/app/accounts/confirmation.py api/app/accounts/sessions.py api/app/dependencies.py api/app/fixtures/join.py api/tests/test_join.py web/app/(account)/join/** web/app/(account)/confirm/** web/components/account/registration-form.tsx web/lib/api.ts web/e2e/join.spec.ts

## What

- A visitor opens a valid invite and registers with a unique display name, the invited email and a password entered twice. A confirmation message is sent and the member can browse while unconfirmed.
- An unconfirmed action to bid or sell points to the confirmation notice and resend. A successful link opens Browse signed in. An unusable link offers a sign-in and resend path as appropriate.
- Use the PRD’s field limits, exact messages and neutral unavailable-email recovery. Create a revocable session with a host-only Secure, HttpOnly, SameSite=Lax cookie and CSRF protection.
- Mockup screens include [join](../docs/mockup.html#join), [join errors](../docs/mockup.html#join-errors), [invalid invite](../docs/mockup.html#invalid-invite), [confirm email](../docs/mockup.html#confirm-email), [confirm invalid](../docs/mockup.html#confirm-invalid), [confirmation resent](../docs/mockup.html#confirmation-resent), [confirmation sign in](../docs/mockup.html#confirmation-sign-in), [email confirm](../docs/mockup.html#email-confirm).

## Out of scope

Returning sign-in and password recovery.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid invitation then confirmation | works | One member is created and a single confirmation changes their eligibility and opens Browse. |
| Expired, consumed, wrong-address or duplicate registration | fails properly | Refuse the write with the specific or neutral recovery message and keep editable input. |
| Concurrent redemption or replay of an old confirmation | edge | Only one redemption succeeds. An unconfirmed member can browse and a stale confirmation link reaches resend without exposing private data. |

## Notes

Needs STR-1, STR-2, STR-3 and STR-4.

Use catalog fixtures when exercising the confirmation redirect before STR-7 builds browse.
