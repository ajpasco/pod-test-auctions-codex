# STR-37: Match listing removal notices and cancelled receipt states
Requirements: REQ-2, REQ-4, REQ-7, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/tests/test_admin_cancellation.py web/app/admin/listings/** web/app/(public)/verify/** web/components/admin/remove-listing.tsx web/components/verify/** web/e2e/admin-cancellation.spec.ts web/e2e/verify-cancelled.spec.ts

## What

Compare the approved [Admin listing removal](../docs/mockup.html#admin-remove), [removal email](../docs/mockup.html#email-removed), [cancelled receipt](../docs/mockup.html#cancelled-receipt), [failed cancellation](../docs/mockup.html#cancelled-check-failed), [standalone cancellation failure](../docs/mockup.html#standalone-cancellation-failed) states.

- **[BUG-220](BUG-220.md)** The delivered notice identifies the correct lot and links its public cancellation. It keeps the generic wording, omits the private reason and is sent once per eligible bidder.
- **[BUG-221](BUG-221.md)** Headings, history, receipt controls and inapplicable checks use the drawn presentation. Cancellation shows maximums and salts as permanently sealed without exposing either in public outputs.

## Out of scope

Retain the private removal reason, generic public wording, cutoff behavior and permanent sealing. Independent verifiers continue to use the approved evidence and existing checks.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-220](BUG-220.md) · Remove an open listing with accepted bids as Admin and inspect the local email | works | The delivered notice identifies the correct lot and links its public cancellation. It keeps the generic wording, omits the private reason and is sent once per eligible bidder. |
| [BUG-221](BUG-221.md) · Compare Admin removal and the cancelled receipt, including failed and standalone cancellation states | edge | Headings, history, receipt controls and inapplicable checks use the drawn presentation. Cancellation shows maximums and salts as permanently sealed without exposing either in public outputs. |

## Notes

Needs STR-19, STR-20.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
