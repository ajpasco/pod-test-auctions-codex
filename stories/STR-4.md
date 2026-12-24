# STR-4: Invite a member from Admin
Requirements: REQ-1, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/admin_invites.py api/app/admin/invites.py api/app/accounts/invites.py api/app/fixtures/invites.py api/tests/test_invites.py web/app/admin/invites/** web/components/admin/invite-form.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/invites.spec.ts

## What

- An admin enters a valid email, sends an invite and sees confirmation. The message links to a single-use invitation for that address, expiring after seven days.
- Validate email up to 254 characters, preserve it on failure and enforce the shared 20-invites-per-account daily limit across replicas.
- Record the administrative action in the restricted append-only history.
- Mockup screens include [admin invite](../docs/mockup.html#admin-invite), [admin invited](../docs/mockup.html#admin-invited), [admin invite error](../docs/mockup.html#admin-invite-error), [email invite](../docs/mockup.html#email-invite).

## Out of scope

Redeeming an invitation and other admin actions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid admin invite | works | A single logged invite and message identify the intended address and expiry. |
| Member access, invalid email or timed-out submission | fails properly | No unauthorized invite. Validation or retry stays beside the retained email. |
| Concurrent invitations at daily limit and replayed send | edge | Only the permitted invites are recorded and the same notification is delivered once. |
| Invite address validation | fails properly | Empty, malformed and longer-than-254-character addresses show “Enter a valid email address” beside the retained input. Correction can send an invite. The 20th invite in the day is allowed and the 21st is refused with no mail or audit for it. |

## Notes

Needs STR-1, STR-2 and STR-3.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

Use the normal sign-in flow for the development admin and local sent-message inspection for the invite.

### Related backlog evidence

- [BUG-39](BUG-39.md), admin portion. Verify the assembled admin invitation endpoint refuses a signed-in non-admin and records no invite, notification or audit row. Keep signed-out refusal as a separate check. Live WebSocket registration stays with STR-11.
- [BUG-45](BUG-45.md), invite portion. Use a local synthetic signing configuration to exercise mail queued before rotation and dispatched afterward. Verify the pending invite is delivered safely or is recoverable by the existing authorized reissue flow. Keep invalid links out of the local inbox and raw tokens out of persisted data. Confirmation and reset remain with STR-5 and STR-6.
- [BUG-46](BUG-46.md), development invite fixture. Rerun the invitation fixture after expiry and after clearing the isolated inbox. Verify a fresh usable local invitation and preserve real-event deduplication.
