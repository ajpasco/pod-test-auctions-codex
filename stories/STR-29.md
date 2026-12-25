# STR-29: Match Admin invitation form and delivery
Requirements: REQ-1, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/admin/invites.py api/app/notify/messages.py api/tests/test_invites.py web/app/admin/invites/** web/components/admin/invite-form.tsx web/e2e/invites.spec.ts

## What

Compare the approved [invitation form](../docs/mockup.html#admin-invite), [invalid email](../docs/mockup.html#admin-invite-error), [invitation email](../docs/mockup.html#email-invite) states.

- **[BUG-60](BUG-60.md)** The approved inviter display attribution and invitation action appear. The message omits the administrator’s email, private account data and credentials. Initial enrollment continues through its operator-only flow.
- **[BUG-59](BUG-59.md)** The validation heading matches the drawn state, and the inline address error remains accessible with a reachable correction action.
- **[BUG-85](BUG-85.md)** The desktop heading matches the approved placement. The existing phone form and routing remain usable.

## Out of scope

Invitation authorization, token rules and initial administrator enrollment behavior follow the approved flows. Use the existing pending and sent states.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-60](BUG-60.md) · Send an ordinary invitation as an authorized administrator and inspect the local delivered message | works | The approved inviter display attribution and invitation action appear. The message omits the administrator’s email, private account data and credentials. Initial enrollment continues through its operator-only flow. |
| [BUG-59](BUG-59.md) · Submit an invalid invitation address at the approved form | fails properly | The validation heading matches the drawn state, and the inline address error remains accessible with a reachable correction action. |
| [BUG-85](BUG-85.md) · Open Admin invitations on desktop and phone | works | The desktop heading matches the approved placement. The existing phone form and routing remain usable. |

## Notes

Needs STR-4, STR-5.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
