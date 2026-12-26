# STR-33: Match seller listing forms, confirmation and cancellation
Requirements: REQ-2, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(sell)/sell/** web/app/(sell)/seller-listings/** web/components/sell/** web/e2e/publish.spec.ts web/e2e/seller-management.spec.ts

## What

Compare the approved [listing form](../docs/mockup.html#sell), [listing validation](../docs/mockup.html#listing-errors), [scheduled confirmation](../docs/mockup.html#scheduled-published), [Seller listings](../docs/mockup.html#seller-listings), [seller cancellation](../docs/mockup.html#seller-cancel) states.

- **[BUG-110](BUG-110.md)** The sticky Preview action leaves the labels, guidance and controls visible in both states, with the approved access to Preview.
- **[BUG-115](BUG-115.md)** The form, error and scheduled confirmation match the approved presentation. Status and Bidding opens values share the drawn alignment, and photos and the public lot link survive.
- **[BUG-138](BUG-138.md)** The list uses the drawn rows and the cancellation confirmation is in its own approved section. Both retain the selected listing and accessible actions, and the normal edit, cancellation and public outcome rules still work.

## Out of scope

Keep the complete draft and publication transition. Seller edits and cancellation retain the first-bid and ownership restrictions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-110](BUG-110.md) · Open the phone listing form with price guidance and invalid photo input | edge | The sticky Preview action leaves the labels, guidance and controls visible in both states, with the approved access to Preview. |
| [BUG-115](BUG-115.md) · Correct an invalid draft and publish it with an approved scheduled start | works | The form, error and scheduled confirmation match the approved presentation. Status and Bidding opens values share the drawn alignment, and photos and the public lot link survive. |
| [BUG-138](BUG-138.md) · Compare Seller listings and open cancellation for an eligible listing | works | The list uses the drawn rows and the cancellation confirmation is in its own approved section. Both retain the selected listing and accessible actions, and the normal edit, cancellation and public outcome rules still work. |

## Notes

Needs STR-8, STR-9.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First review correction

Keep the phone listing status beneath and left-aligned with its title as shown in the approved Seller listings state. Preserve the approved phone photo-picker placement in both normal and validation states, with Preview clear of controls, guidance and errors. Keep automatic deletion completion feedback available when an eligible cancellation confirmation is open and the account's final obligation clears. The separate confirmation must always identify the selected lot clearly, including direct Manage listing and identical-title cases. Preserve the existing first-bid and ownership restrictions, normal cancellation, focus and public outcome. Add fail-before tests before the correction and retain all locked checks. Use local fictional accounts and lots. Independent QA compares each bug at 1280 and 390 and verifies ordinary keyboard, phone and allowed cancellation behavior. Stop and report any actual bid submission HTTP 503 as critical.

## Third build approval

Orca decision `msg_4adc67847ef9` authorizes two corrections only. At 390 CSS pixels, align Starting price with the approved field edge above it in the normal and validation states. Keep Preview clear of labels, inputs, guidance and errors. Make the selected listing title and lot number available to assistive technology as cancellation confirmation opens and when its actions receive focus. Verify both direct Manage listing and Seller listings, including identical-title fixtures and keyboard focus. Preserve first-bid and ownership restrictions and the public outcome. Write tests first and preserve all locked assertions.

The separate missed completion notice when deletion starts in another tab during an open cancellation confirmation is proposed for STR-34, with its own bug and proof. Keep the earlier fixes for deletion already pending before the confirmation opens. Independent review, paired QA at 1280 and 390 for each of BUG-110, BUG-115 and BUG-138, and all five hosted checks on the exact candidate are required. A pass with medium or low findings continues with those findings filed. A review or QA changes verdict or hosted failure returns to the founder. Use fictional local accounts and lots. Stop and report any bid submission HTTP 503 as critical.
