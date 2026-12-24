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
| REQ-1 AC2: Registration name and email boundaries | fails properly | Accept 2 and 30 letters, numbers or spaces. Empty, 1 and 31 characters or forbidden characters show “Enter 2–30 letters, numbers or spaces.” A duplicate name shows “This name is already taken.” Accept a valid invited email up to 254 characters after normalization. Invalid and overlong addresses show “Enter a valid email address,” a nonmatch shows “Enter the email address on your invite,” and an unavailable registration email gives neutral recovery. |
| REQ-1 AC1: Registration passwords and unused invite deadline | edge | Accept lengths 12 and 128. Lengths 11 and 129 show “Enter 12–128 characters”, and unequal entries show “Passwords must match.” A valid unused invite works just before seven days. At expiry and following use show “This invite is unavailable. Ask an admin for a new one.” |
| REQ-1 AC3: Unconfirmed actions and unusable confirmation | fails properly | Browse and public detail remain reachable. Bid and sell attempts show “Confirm your email to bid or sell” with resend. An unusable link prompts sign-in when needed and then offers resend. A successful confirmation enters Browse signed in. |
| Phone registration correction | works | At 390 × 844 CSS pixels Create account is visibly reachable with fields and errors. Correct invalid input in place and submit with other editable values preserved. |

## Notes

Needs STR-1, STR-2, STR-3 and STR-4.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Use catalog fixtures when exercising the confirmation redirect before STR-7 builds browse.

### Related backlog evidence

- [BUG-20](BUG-20.md), phone registration. Use the existing phone registration row at 390 × 844 CSS pixels to confirm the account action stays reachable before and after correction and other editable fields survive.
- [BUG-37](BUG-37.md), confirmation resend. Verify that the assembled resend operation matches the generated client contract and that the approved recovery path reaches it. Other contract fields retain their stories.
- [BUG-45](BUG-45.md), confirmation mail only. Use synthetic signing configuration to verify mail queued before rotation either sends a usable link or reaches the authorized resend recovery. Preserve local substitutes and keep raw tokens out of persisted data. Reset remains STR-6.
- [BUG-52](BUG-52.md), shared first-use CSRF during account entry. Check simultaneous first-use requests in isolated tabs wherever join and sign-in share initialization. Verify a legitimate submission can proceed or recover while existing unauthorized refusals remain enforced. Keep the work scoped to the shared mechanism.
- [BUG-58](BUG-58.md), shared local mail proof. Add provider-call counts alongside existing inbox assertions for the invitation delivery exercised by this story. Keep the concurrency and exactly-once checks, and put any additive change to locked tests in a separate test-only commit.
