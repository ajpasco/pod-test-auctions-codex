# STR-35: Match email preferences and reminder presentation
Requirements: REQ-1, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/tests/test_preferences_reminders.py api/tests/test_invite_presentation.py web/app/(account)/settings/** web/components/account/email-preferences.tsx web/e2e/preferences.spec.ts

## What

Compare the approved [email preferences](../docs/mockup.html#settings), [saved preferences](../docs/mockup.html#preferences-saved), [failed save](../docs/mockup.html#preferences-failed), [ending reminder](../docs/mockup.html#email-ending) and [invitation email](../docs/mockup.html#email-invite) states.

- **[BUG-191](BUG-191.md)** Settings identity and save feedback use the drawn presentation and return action. Show only authorized identity. The reminder wording accurately reflects the event and timing.
- **[BUG-190](BUG-190.md)** At desktop the preference card matches the approved alignment. On phone all rows, actions and feedback remain reachable.
- **[BUG-297](BUG-297.md)** Align the title of a locally delivered invitation with the approved desktop content margin and retain the centered card, phone layout, inviter attribution and keyboard-accessible Accept invite action.

## Out of scope

Notification choices, timing, deduplication and private email scope follow the PRD. Preserve mandatory notices and account actions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-191](BUG-191.md) · Open Settings, save preferences, check any drawn failure feedback and read the local ending reminder | works | Settings identity and save feedback use the drawn presentation and return action. Show only authorized identity. The reminder wording accurately reflects the event and timing. |
| [BUG-190](BUG-190.md) · Open Settings at 1280 and 390 CSS pixels | edge | At desktop the preference card matches the approved alignment. On phone all rows, actions and feedback remain reachable. |
| [BUG-297](BUG-297.md) · Open a locally delivered fictional ordinary invitation and ending reminder at 1280 and 390 CSS pixels | works | At desktop the invitation title aligns with the approved page margin and the card remains centered. The phone layout and invitation action remain usable. Verify inviter attribution. Compare both messages with their approved mockup states at both widths because they share the layout. |

## Notes

Needs STR-15, STR-26, STR-29.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379` and added BUG-297 as high in `msg_48db8a231ad3`. STR-29 established the invitation baseline. Preserve the frozen api/tests/test_invites.py exactly. Use separate new tests for invitation presentation and record fresh app/mockup pairs for BUG-297 at both widths. Keep BUG-297 open until independent QA verifies its own acceptance and the exact candidate merges.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

Orca `msg_1209a7d38bf3` approves that plan and adds the ending reminder to the BUG-297 row. Just before starting STR-35, ask the founder's delegate once whether the title position still stands. Proceed with the approved mockup position if no new direction arrives. STR-30 through STR-34 precede this story in the approved order.
