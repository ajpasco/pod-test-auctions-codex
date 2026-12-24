# STR-18: Suspend or restore an account and view the audit
Requirements: REQ-1, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/admin_accounts.py api/app/routers/admin_audit.py api/app/admin/accounts.py api/app/admin/audit.py api/app/accounts/sessions.py api/app/fixtures/admin_accounts.py api/tests/test_admin_accounts.py web/app/admin/accounts/** web/app/admin/audit/** web/components/admin/account-search.tsx web/components/admin/audit-list.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/admin-accounts.spec.ts

## What

- Admins search accounts, inspect a matching result and suspend or restore access. Suspended members see the restriction and cannot make protected changes.
- Admins can read the append-only history of actions with actor, target, time and the required private reason when applicable.
- Search shows a helpful empty state only when there are no matches. Reject input above 100 characters with the documented validation.
- Mockup screens include [admin](../docs/mockup.html#admin), [admin empty](../docs/mockup.html#admin-empty), [admin accounts](../docs/mockup.html#admin-accounts), [admin suspend](../docs/mockup.html#admin-suspend), [admin restore](../docs/mockup.html#admin-restore), [admin audit](../docs/mockup.html#admin-audit), [admin search error](../docs/mockup.html#admin-search-error).

## Out of scope

Listing and rating moderation decisions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-11 AC1: Find, suspend and restore a member | works | Only the chosen account changes and each action is audited. |
| Member reads Admin or suspended member makes a protected request | fails properly | Refuse access and expose no restricted history or account data. |
| Concurrent action and already-issued session | edge | Suspension takes effect on protected paths and does not undo accepted bids. Retry creates no duplicate state change or audit. |
| Admin results, no match and maximum query length | works | A query matching Dylan shows only Dylan when Avery is also seeded, with usable actions on Dylan’s row. An unmatched query shows the empty state instead of results. An empty or 100-character query is accepted, and 101 characters shows “Enter up to 100 characters” with editable input. Check at 390 and 1280 CSS pixels. |
| REQ-11 AC3: Admin audit fields and access | works | Suspend and restore the selected account. Each immutable audit row contains actor, action, target and time, plus the entered reason when required. The holder or an authorized admin can see the account email, and a public profile or other member cannot. |

## Notes

Needs STR-1, STR-3 and STR-5.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

- [BUG-37](BUG-37.md), audit portion. Verify that actor, target and any restricted reason have the same shape in the authorized audit response and generated client.
- [BUG-55](BUG-55.md). In the restricted audit reader, check that an authorized admin can resolve the invite target before and after synthetic rotation. Preserve append-only history and keep tokens and private details out of public views.
- [BUG-66](BUG-66.md). In the shared session code already in scope, verify the active identity after overlapping account transitions. Preserve revocation, account isolation and admin guards.

Opus 5.6 for the founder accepted implementation `9869d0c` in `msg_fee718a67c2a`, relayed in `msg_a74c9bf4b888`. Review the implementation as committed and rule on `7cef4a3` under the usual locked-test rules.

- Carry the reviewed moderation revision in each admin action. Compare it with the recorded decisions under the existing account lock. An older revision shows “Account access changed” with no state change or audit row. Back and completed actions refresh the list and its current revision.
- Keep the restricted invitation target lookup across signing-key rotation, including unambiguous legacy records. Preserve an opaque target for ambiguous records and keep audit details restricted.
- Keep registration confirmation and resend tied to the joined account when the browser’s active session changes. Preserve protected-path access rules and existing recovery.

At both browser widths, suspend and then restore the same account without a page reload. In separate admin sessions, leave one confirmation screen open and have the other admin change that account. Confirm from the older screen, verify “Account access changed” and check that Back presents the current state.

The approved recheck reproduced one high finding at both widths. When two admins choose the same suspension or restoration from the same starting revision, the older confirmation closes as a 204 even though its revision is stale. Correct only this case. Check the reviewed revision under the account lock before treating the current state as a no-op. A stale confirmation must show “Account access changed,” create no state change or additional audit row, and leave Back available to load the current state. Prove both same-action cases and preserve the working opposite-state stale recovery. Keep other findings filed.
