# STR-36: Match Admin account search states
Requirements: REQ-1, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/admin/accounts/** web/components/admin/account-search.tsx web/e2e/admin-accounts.spec.ts

## What

Compare the approved [account search](../docs/mockup.html#admin-accounts), [empty Admin result](../docs/mockup.html#admin-empty), [suspension confirmation](../docs/mockup.html#admin-suspend), [Admin search validation reference](../docs/mockup.html#admin-search-error) states.

- **[BUG-132](BUG-132.md)** The empty state and confirmation use the drawn headings and section placement, with the selected target, correct action and retry or return path.
- **[BUG-129](BUG-129.md)** If drawn, match the invalid-field outline without losing the accessible error and correction. A listing-search illustration alone leaves this account-specific bug open.

## Out of scope

Keep account access, search validation, suspension and audit semantics. Use only a corresponding approved mockup state when matching account-specific validation.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-132](BUG-132.md) · Search for no accounts and open an eligible suspension confirmation in separate checks | works | The empty state and confirmation use the drawn headings and section placement, with the selected target, correct action and retry or return path. |
| [BUG-129](BUG-129.md) · Enter an overlong account query by phone and compare the exact account-search state | fails properly | If drawn, match the invalid-field outline without losing the accessible error and correction. A listing-search illustration alone leaves this account-specific bug open. |

## Notes

Needs STR-18.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
