# STR-38: Match saved receipt and receipt lookup states
Requirements: REQ-4, REQ-5, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/receipts/** web/app/(public)/verify/receipt/** web/components/verify/receipt-lookup.tsx web/e2e/receipts.spec.ts

## What

Compare the approved [saved receipts](../docs/mockup.html#saved-receipts), [extended live receipt](../docs/mockup.html#porsche-live-receipt-49), [malformed receipt](../docs/mockup.html#receipt-malformed) and [unknown receipt](../docs/mockup.html#receipt-unknown) states.

- **[BUG-207](BUG-207.md)** The saved row identifies Maximum increase as drawn and opens the exact original receipt.
- **[BUG-209](BUG-209.md)** The live match shows the distinct committed extended deadline with the live countdown. After close the same receipt leads to the recorded result.
- **[BUG-210](BUG-210.md)** Each error uses its own approved heading, red field border and wider action. The submitted code is retained, the error is accessible and correcting the field allows another lookup.

## Out of scope

Keep visibility of the member’s own saved receipts, live and closed evidence rules, and exact code validation. A pre-close lookup uses the existing privacy rules.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-207](BUG-207.md) · Open a saved maximum increase and select its receipt code | works | The saved row identifies Maximum increase as drawn and opens the exact original receipt. |
| [BUG-209](BUG-209.md) · Check a saved receipt after the lot extends and recheck the same code after close | edge | The live match shows the distinct committed extended deadline with the live countdown. After close the same receipt leads to the recorded result. |
| [BUG-210](BUG-210.md) · Submit malformed and well-formed unknown receipt codes, then correct each entry | fails properly | Each error uses its own approved heading, red field border and wider action. The submitted code is retained, the error is accessible and correcting the field allows another lookup. |

## Notes

Needs STR-16.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First QA corrections

The independent `.pod/reports/STR-38-qa-20261226T114530Z.md` `changes` verdict verifies the functional cases and identifies one high visual issue within the approved live receipt layout. Compare the extended live result with `#porsche-live-receipt-49` at 1280 and 390 CSS pixels. Place the receipt heading above the card and provide an accessible Check another receipt action beside Copy receipt as drawn. The generic entry form should be reachable through that action with visible keyboard focus and the previous result must remain available when appropriate. Preserve the live countdown and committed deadline, the existing Copy receipt and Save live log paths, public sealing, owner scope and STR-37 cancelled receipt behavior.

Extend the regression to use a recorded fictional settlement, freshly submit the same receipt after close and verify the recorded sale at its verification destination. Commit regressions before the code. Preserve locked checks and their intended behavior through the approved states. If a locked test conflicts with the PRD or an approved story, return blocked with the conflict. In independent QA take new pairs at both widths, repeat the post-close lookup and verify the new return action by keyboard.
