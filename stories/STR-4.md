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

### Foundation review put-back

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) overruled the earlier ruling on `df8ced0`. Restore its full forty-call concurrent delivery exercise and its original assertions under the exact locked-test put-back convention. Later `3efde6c` touches the same file. If necessary for an exact historical file state, put that commit back first, then put back `df8ced0`. Retain the approved fixture isolation and the provider-call and notification ID assertions from `3efde6c` in their own separate test-only commits. Do not weaken concurrency or existing checks.

As approved by the founder through Opus 5.6, enforce the existing shared delivery concurrency limit at the delivery entry point before the first connection checkout. Keep the correction scoped to that placement, preserving transaction, provider and delivery behavior. Use disposable local fixtures. Complete this restoration before BUG-82.
