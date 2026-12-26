# STR-35: Match email preferences and reminder presentation
Requirements: REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/tests/test_preferences_reminders.py web/app/(account)/settings/** web/components/account/email-preferences.tsx web/e2e/preferences.spec.ts

## What

Compare the approved [email preferences](../docs/mockup.html#settings), [saved preferences](../docs/mockup.html#preferences-saved), [failed save](../docs/mockup.html#preferences-failed), [ending reminder](../docs/mockup.html#email-ending) states.

- **[BUG-191](BUG-191.md)** Settings identity and save feedback use the drawn presentation and return action. Show only authorized identity. The reminder wording accurately reflects the event and timing.
- **[BUG-190](BUG-190.md)** At desktop the preference card matches the approved alignment. On phone all rows, actions and feedback remain reachable.

## Out of scope

Notification choices, timing, deduplication and private email scope follow the PRD. Preserve mandatory notices and account actions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-191](BUG-191.md) · Open Settings, save preferences, check any drawn failure feedback and read the local ending reminder | works | Settings identity and save feedback use the drawn presentation and return action. Show only authorized identity. The reminder wording accurately reflects the event and timing. |
| [BUG-190](BUG-190.md) · Open Settings at 1280 and 390 CSS pixels | edge | At desktop the preference card matches the approved alignment. On phone all rows, actions and feedback remain reachable. |

## Notes

Needs STR-15, STR-26.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
