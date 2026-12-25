# STR-34: Match My bids and pending-deletion tracking
Requirements: REQ-4, REQ-5, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/my-bids/** web/app/(account)/settings/** web/app/(public)/lots/** web/components/account/delete-account.tsx web/components/auction/my-bids-list.tsx web/components/auction/lot-detail.tsx web/components/auction/bid-form.tsx web/e2e/my-bids.spec.ts web/e2e/deletion.spec.ts

## What

Compare the approved [empty My bids](../docs/mockup.html#no-bids), [pending deletion](../docs/mockup.html#deletion-pending), [lot tracking](../docs/mockup.html#deletion-leica) states.

- **[BUG-185](BUG-185.md)** The tracking view matches the drawn layout, return action and unavailable bid and raise controls. Public auction updates continue and the controls cannot submit.
- **[BUG-260](BUG-260.md)** The drawn unavailable Place bid, Raise maximum and Create listing controls and explanation are visible. The actions stay blocked and obligation-clearing actions remain available.
- **[BUG-184](BUG-184.md)** The empty heading, explanation and Browse action match the approved empty state. Browse opens normally.

## Out of scope

Preserve authorized obligation-clearing actions and server restrictions. Keep account-switch isolation, deletion state and the existing auction and order outcomes.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-185](BUG-185.md) · Open an accepted bid from My bids while deletion is pending | works | The tracking view matches the drawn layout, return action and unavailable bid and raise controls. Public auction updates continue and the controls cannot submit. |
| [BUG-260](BUG-260.md) · Open pending-deletion Settings and follow the relevant links | fails properly | The drawn unavailable Place bid, Raise maximum and Create listing controls and explanation are visible. The actions stay blocked and obligation-clearing actions remain available. |
| [BUG-184](BUG-184.md) · Open My bids for an account with no bids | works | The empty heading, explanation and Browse action match the approved empty state. Browse opens normally. |

## Notes

Needs STR-14, STR-26.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write one regression assertion per bug before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. Close only individually verified bugs after this story merges.
