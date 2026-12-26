# STR-37: Match listing removal notices and cancelled receipt states
Requirements: REQ-2, REQ-4, REQ-7, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/notify/messages.py api/app/notify/reminders.py api/tests/test_admin_cancellation.py api/tests/test_preferences_reminders.py web/app/admin/listings/** web/app/(public)/verify/** web/components/admin/remove-listing.tsx web/components/verify/** web/e2e/admin-cancellation.spec.ts web/e2e/verify-cancelled.spec.ts

## What

Compare the approved [Admin listing removal](../docs/mockup.html#admin-remove), [removal email](../docs/mockup.html#email-removed), [cancelled receipt](../docs/mockup.html#cancelled-receipt), [failed cancellation](../docs/mockup.html#cancelled-check-failed), [standalone cancellation failure](../docs/mockup.html#standalone-cancellation-failed) states.

- **[BUG-220](BUG-220.md)** The delivered notice identifies the correct lot and links its public cancellation. It keeps the generic wording, omits the private reason and is sent once per eligible bidder.
- **[BUG-221](BUG-221.md)** Headings, history, receipt controls and inapplicable checks use the drawn presentation. Cancellation shows maximums and salts as permanently sealed without exposing either in public outputs.

- **[BUG-311](BUG-311.md), remaining [BUG-191](BUG-191.md) acceptance.** When a lot is extended during reminder dispatch, use the same deadline and clock sample to determine eligibility and heading. Keep the already verified Settings and ordinary reminder states.

## Out of scope

Retain the private removal reason, generic public wording, cutoff behavior and permanent sealing. Independent verifiers continue to use the approved evidence and existing checks.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-220](BUG-220.md) · Remove an open listing with accepted bids as Admin and inspect the local email | works | The delivered notice identifies the correct lot and links its public cancellation. It keeps the generic wording, omits the private reason and is sent once per eligible bidder. |
| [BUG-221](BUG-221.md) · Compare Admin removal and the cancelled receipt, including failed and standalone cancellation states | edge | Headings, history, receipt controls and inapplicable checks use the drawn presentation. Cancellation shows maximums and salts as permanently sealed without exposing either in public outputs. |
| [BUG-311](BUG-311.md) · Simulate a late extension after reading the original deadline and before the final eligibility decision. Inspect the local delivered message at 1280 and 390 CSS pixels. | edge | The heading reflects the time remaining under the deadline used for final eligibility. An extension outside the reminder window suppresses this send as before. The eligible case sends one reminder, preserves opt-in and deduplication, and links the correct lot. Capture the delivered concurrent case and compare the ordinary reminder to the approved screenshot at both widths. |

## Notes

Needs STR-19, STR-20.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

Orca `msg_46d29745a30b` directs this scheduling change. Preserve tests and proofs for BUG-220 and BUG-221. Add the reminder regression first and preserve locked assertions. In independent review and QA, report BUG-311 separately. Close BUG-311 and the remaining BUG-191 timing acceptance after both checks pass and the exact candidate merges. The steps use fictional data and simulated deadline changes, without sending mail outside the local worker.

## First review corrections

The `.pod/reports/STR-37-review-20261226T102728Z.md` `changes` verdict found an invalid alteration to a locked reminder test in mixed commit `468e901`. Exact put-back `3af20f7` reverses that full mixed commit, leaving all tests in `917e559` intact. Reapply the independently reviewed app behavior for removal mail, cancelled receipt displays and the shared reminder deadline and clock sample. Use isolated fixture lifecycle and teardown for short-lived reminder tests without dropping or weakening any locked check. If an existing locked test genuinely must change, follow every applicable test-change requirement and explain why correct code cannot legitimately pass the existing checks. Maintain the invitation test byte-for-byte.

For BUG-221, test the manual keyboard submission of a cancelled receipt, then move visible focus to the result when the form disappears. Compare the standalone cancellation failure panel at both widths, keeping the notice and history off this panel as drawn and preserving approved history and publication states elsewhere. Verify all original rows and the dedicated BUG-311 timing proof again. Use only fictional authorized data and existing functional verification.

## Approved third build

Orca decision `msg_371e94b6bd9d` authorizes one final build for the four remaining BUG-221 cases in `.pod/reports/STR-37-qa-20261226T104416Z.md`. Commit tests first and retain every locked check.

- In the published cancellation browser view, show a primary View published copy action after history, as the approved screen draws it. This is the single part of BUG-280 assigned here. Preserve publication behavior and leave the remaining BUG-280 changes to STR-39.
- After a manual cancelled receipt lookup, Check a receipt returns to the entry form and its keyboard path.
- After Escape or Keep listing closes the Admin confirmation, return focus to the originating control or the reachable search control.
- After switching passing and failed examples, visibly focus the new panel or its corresponding action and preserve keyboard navigation.

Use authorized fictional fixtures. Repeat independent review and paired QA at 1280 and 390 CSS pixels for all existing rows and the four corrected cases. BUG-314 remains backlog. Close BUG-220, BUG-221, BUG-311 and the remaining BUG-191 acceptance only after the exact head passes the hosted gate and merges into the launch batch. Stop if review or QA asks for changes again or if hosted CI fails.
