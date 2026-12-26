# STR-34: Match My bids and pending-deletion tracking
Requirements: REQ-4, REQ-5, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/my-bids/** web/app/(account)/settings/** web/app/(public)/lots/** web/components/account/delete-account.tsx web/components/auction/my-bids-list.tsx web/components/auction/lot-detail.tsx web/components/auction/bid-form.tsx web/e2e/my-bids.spec.ts web/e2e/deletion.spec.ts web/e2e/catalog.spec.ts web/e2e/watchlist.spec.ts web/app/(sell)/seller-listings/** web/app/(account)/orders/** web/components/sell/manage-listing.tsx web/components/orders/order-status.tsx web/components/orders/order-summary.tsx

## What

Compare the approved [populated My bids](../docs/mockup.html#my-bids), [empty My bids](../docs/mockup.html#no-bids), [pending deletion](../docs/mockup.html#deletion-pending), [lot tracking](../docs/mockup.html#deletion-leica), [pending deletion listings](../docs/mockup.html#deletion-listings), [seller cancellation confirmation](../docs/mockup.html#seller-cancel), [pending-deletion seller order](../docs/mockup.html#deletion-seller-order), [live Leica lot](../docs/mockup.html#leica-lot) and [completed deletion](../docs/mockup.html#deletion-complete) states.

- **[BUG-185](BUG-185.md)** The tracking view matches the drawn layout, return action and unavailable bid and raise controls. Public auction updates continue and the controls cannot submit.
- **[BUG-260](BUG-260.md)** The unavailable Place bid, Raise maximum and Create listing actions and the restriction explanation match the approved states. The eligible cancellation confirmation and seller order status use their drawn layouts. The blocked actions remain unavailable and authorized obligation-clearing paths stay reachable.
- **[BUG-184](BUG-184.md)** The empty heading, explanation and Browse action match the approved empty state. Browse opens normally.
- **[BUG-291](BUG-291.md)** The approved Your saved receipts action appears immediately beneath the populated bid list at desktop and phone widths. It opens the current member's own collection through the existing authorized route.
- **[BUG-302](BUG-302.md)** In the eligible live bidder view at 390 × 844, keep the photo, maximum input and Review bid in the initial viewport after returning from search with an allowed long title. Preserve the full accessible title, watch and return actions and the desktop layout.
- **[BUG-304](BUG-304.md)** An already-open cancellation confirmation follows ordinary account deletion changes and automatically shows the approved signed-out completion when the last obligation clears. Preserve the eligible cancellation and its selected lot.

## Out of scope

Preserve authorized obligation-clearing actions and server restrictions. Keep account-switch isolation, deletion state and the existing auction and order outcomes.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-185](BUG-185.md) · Open an accepted bid from My bids while deletion is pending | works | The tracking view matches the drawn layout, return action and unavailable bid and raise controls. Public auction updates continue and the controls cannot submit. |
| [BUG-260](BUG-260.md) · Open pending-deletion Settings, preview an eligible listing cancellation and inspect a pending order | fails properly | The unavailable Place bid, Raise maximum and Create listing actions and the restriction explanation match the approved states. The eligible cancellation confirmation and seller order status use their drawn layouts. The blocked actions remain unavailable and authorized obligation-clearing paths stay reachable. |
| [BUG-184](BUG-184.md) · Open My bids for an account with no bids | works | The empty heading, explanation and Browse action match the approved empty state. Browse opens normally. |
| [BUG-291](BUG-291.md) · Open populated My bids and follow Your saved receipts | works | The approved Your saved receipts action appears immediately beneath the populated bid list at desktop and phone widths. It opens the current member's own collection through the existing authorized route. |
| [BUG-302](BUG-302.md) · Open a fictional live lot with a wide 80-character title from search in saved and unsaved states | edge | At 390 × 844 CSS pixels, the photo, maximum input and Review bid are present in the initial viewport. The title, watch and return remain accessible. Verify the ordinary desktop layout at 1280 px. |
| [BUG-304](BUG-304.md) · Open eligible seller cancellation in one tab before requesting deletion in a second tab | edge | With a fictional account, clear the final obligation through an allowed action. The first tab automatically shows Account deleted and clears the actionable seller confirmation at 1280 and 390 CSS pixels. The already-pending scenario and authorization rules still pass. |

## Notes

Needs STR-14, STR-26, STR-32, STR-33.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

Opus 5.6 approved adding BUG-291 to this story for Allan in Orca `msg_b0478f1ef0ee`. Capture the populated app and approved mockup separately at both widths and cite both when closing BUG-291.

Orca `msg_4863b06496a9` assigns BUG-302 to STR-34. Add the viewport regression before the app change. Capture fresh long-title app proofs and pair the standard eligible lot view with the approved Leica reference at both widths. The approved mockup does not draw the exact saved search-return state. Keep BUG-126 open for that separate visual comparison. Close BUG-302 only after its PRD requirement passes independently and the exact candidate merges.

Orca `msg_4adc67847ef9` assigns medium BUG-304 to this story. Put its regression before app changes. Independent QA uses the same fictional account in both tabs, captures the app cancellation and completed-deletion states and the corresponding approved mockup at 1280 and 390, and verifies the automatic transition through the supported local flow. Close BUG-304 on its own verified acceptance and exact hosted merge.
