# STR-33: Match seller listing forms, confirmation and cancellation
Requirements: REQ-2, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(sell)/sell/** web/app/(sell)/seller-listings/** web/components/sell/** web/e2e/publish.spec.ts web/e2e/seller-management.spec.ts

## What

Compare the approved [listing form](../docs/mockup.html#sell), [listing validation](../docs/mockup.html#listing-errors), [scheduled confirmation](../docs/mockup.html#scheduled-published), [Seller listings](../docs/mockup.html#seller-listings), [seller cancellation](../docs/mockup.html#seller-cancel) states.

- **[BUG-110](BUG-110.md)** The sticky Preview action leaves the labels, guidance and controls visible in both states, with the approved access to Preview.
- **[BUG-115](BUG-115.md)** The form, error and scheduled confirmation match the approved presentation. Status and Bidding opens values share the drawn alignment, and photos and the public lot link survive.
- **[BUG-138](BUG-138.md)** The confirmation occupies its drawn section with the correct listing and actions. Edit and cancel restrictions, cancel confirmation and public status still work.

## Out of scope

Keep the complete draft and publication transition. Seller edits and cancellation retain the first-bid and ownership restrictions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-110](BUG-110.md) · Open the phone listing form with price guidance and invalid photo input | edge | The sticky Preview action leaves the labels, guidance and controls visible in both states, with the approved access to Preview. |
| [BUG-115](BUG-115.md) · Correct an invalid draft and publish it with an approved scheduled start | works | The form, error and scheduled confirmation match the approved presentation. Status and Bidding opens values share the drawn alignment, and photos and the public lot link survive. |
| [BUG-138](BUG-138.md) · Select an eligible listing and open its cancellation confirmation | works | The confirmation occupies its drawn section with the correct listing and actions. Edit and cancel restrictions, cancel confirmation and public status still work. |

## Notes

Needs STR-8, STR-9.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write one regression assertion per bug before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. Close only individually verified bugs after this story merges.
