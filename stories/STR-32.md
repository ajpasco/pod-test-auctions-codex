# STR-32: Match Browse, watch controls and Watchlist
Requirements: REQ-5, REQ-6, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/browse/** web/app/(public)/lots/** web/app/(account)/watchlist/** web/components/catalog/** web/components/auction/lot-detail.tsx web/components/watch-toggle.tsx web/e2e/catalog.spec.ts web/e2e/watchlist.spec.ts

## What

Compare the approved [featured Browse](../docs/mockup.html#browse), [filled Watchlist](../docs/mockup.html#watchlist-filled), [Leica lot](../docs/mockup.html#leica-lot), [live lot](../docs/mockup.html#live-lot) states.

- **[BUG-108](BUG-108.md)** The filter disclosure, countdown placement and featured artwork match the approved layouts, including the phone artwork arrangement and accessible price inputs. A regular lot remains reachable in the first phone viewport. Search and filters still return the correct public records.
- **[BUG-124](BUG-124.md)** The featured card has the drawn watch action and accurately reflects the same saved state in all views.
- **[BUG-125](BUG-125.md)** The drawn explicit View action opens the correct lot and has keyboard and phone access.
- **[BUG-126](BUG-126.md)** The matching watch label and back action fit without obscuring the photo, maximum input or Review bid. Retain the open record if the comparable approved state is absent.

## Out of scope

Continue to expose the same public catalog across roles. Keep watch changes authorized and preserve search/filter behavior and the 390 × 844 first-viewport requirements.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-108](BUG-108.md) · Open Browse on desktop and phone, use the filter disclosure and inspect a timed card | works | The filter disclosure, countdown placement and featured artwork match the approved layouts, including the phone artwork arrangement and accessible price inputs. A regular lot remains reachable in the first phone viewport. Search and filters still return the correct public records. |
| [BUG-124](BUG-124.md) · Watch and unwatch the featured lot, then check its ordinary card and Watchlist | works | The featured card has the drawn watch action and accurately reflects the same saved state in all views. |
| [BUG-125](BUG-125.md) · Open a saved lot from the filled Watchlist | works | The drawn explicit View action opens the correct lot and has keyboard and phone access. |
| [BUG-126](BUG-126.md) · Open the same lot from search in saved and unsaved states at 390 × 844 | edge | The matching watch label and back action fit without obscuring the photo, maximum input or Review bid. Retain the open record if the comparable approved state is absent. |

## Notes

Needs STR-7, STR-13.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First review correction

The first independent review identifies four corrections within the approved scope. Align the desktop filter row through the Sort control with the approved catalog edge. Keep price guidance next to the corresponding inputs on phones. A regular lot remains reachable in the first 390 × 844 viewport with an allowed long featured title. Keep the title accessible and preserve the other responsive Browse requirements. The filled Watchlist card exposes the approved explicit View action with a clear focus target, correct lot routing and keyboard and phone access. Preserve the watch error and retry when a member changes the featured item during a save request and then returns. Keep watch state bound to its authorized member and the correct lot. Write tests before implementation and preserve locked assertions. Leave BUG-126 open because the comparable approved state is missing. Verify both widths per mapped bug, using the existing local fictional catalog and accounts.

## Independent QA guard

Verify watch controls reflect the active authorized member using only local fictional accounts and ordinary UI session changes. For the separate-account review finding, use an isolated mocked request fixture or inspect the read-only state around session changes. Keep writes suppressed during the account-change check. Do not execute a write against a different principal or reproduce an unauthorized modification. Other authorized one-account watch, retry and gallery proofs can use normal local flows. Verify each mapped bug at both required widths. The saved Leica search-return comparison remains open without an approved mockup reference.

## Third build approval

Orca decision `msg_0977fbce66fc` authorizes only the three QA findings below. Put their regression tests before the app changes and preserve locked assertions.

- BUG-108. Show the approved Ends within one hour checkbox at desktop and phone widths. Use the existing one-hour Ending soon behavior and preserve the PRD status controls, inclusive boundary, search and pagination.
- BUG-124. Clear a stale featured retry when the same lot is saved successfully through the ordinary card. Keep the featured action and saved state consistent with the ordinary card and Watchlist.
- BUG-124. When the active member changes, refresh or withhold personal watch controls until they match the active member. Use synthetic local session notifications or read-only checks with writes suppressed for transitions. Verify authorized writes with matching fixtures only.

BUG-125 can close if its own approved View action passes, including keyboard and phone access. BUG-126 remains open because the comparable saved search-return mockup state is absent. [BUG-301](BUG-301.md) records the separate closed-label issue for the backlog. Independent review and paired local QA at 1280 and 390 must pass on the candidate. Run all five hosted checks on the exact head. If review or QA asks for changes or hosted CI fails, stop and bring the options back to the founder.
