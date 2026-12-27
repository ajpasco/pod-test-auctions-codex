# STR-41: Match rating, public profile and moderation states
Requirements: REQ-8, REQ-9, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/orders/** web/app/(public)/profiles/** web/app/admin/ratings/** web/components/orders/rating-form.tsx web/components/profile/ratings.tsx web/components/admin/remove-rating.tsx web/e2e/ratings.spec.ts web/e2e/admin-ratings.spec.ts

## What

Compare the approved [rating form](../docs/mockup.html#rate-seller), [private warning](../docs/mockup.html#rating-private-comment), [confirmation](../docs/mockup.html#rated), [public profile](../docs/mockup.html#profile), [Admin rating preview](../docs/mockup.html#admin-rating) states.

- **[BUG-249](BUG-249.md)** The form, private correction, success and profile summaries match the relevant approved states. Rating values, unpaid count and authorized controls remain accurate and accessible.
- **[BUG-248](BUG-248.md)** Where the approved focus transition is demonstrable, return focus to the same launcher. If the mockup does not draw a comparable post-dismissal state, document the evidence gap and keep this bug open.
- **[BUG-253](BUG-253.md)** The layout and buttons match the drawn state while preserving all six preview values, private comment and action accessibility. Leave any selected low state without a corresponding reference open.

## Out of scope

Preserve buyer anonymity, private form recovery, published profile access, authorized moderation and restricted audit data.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-249](BUG-249.md) · Rate the other paid party, exercise the private warning and open the public profile | works | The form, private correction, success and profile summaries match the relevant approved states. Rating values, unpaid count and authorized controls remain accurate and accessible. |
| [BUG-248](BUG-248.md) · Open rating by keyboard and dismiss with Escape | edge | Where the approved focus transition is demonstrable, return focus to the same launcher. If the mockup does not draw a comparable post-dismissal state, document the evidence gap and keep this bug open. |
| [BUG-253](BUG-253.md) · Inspect the Admin rating preview and confirmation with the corresponding approved state at both widths | works | The layout and buttons match the drawn state while preserving all six preview values, private comment and action accessibility. Leave any selected low state without a corresponding reference open. |

## Notes

Needs STR-24, STR-25, STR-26.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
