# STR-45: Accept formatted bid amounts and explain maximum increases
Requirements: REQ-3, REQ-4, REQ-13
Visible: yes
Product: yes
Files: web/components/auction/bid-form.tsx web/components/auction/bid-review.tsx web/components/auction/bid-panel.tsx web/components/auction/bid-outcome.tsx web/e2e/final-check-bid-presentation.spec.ts

## What

- [BUG-387](BUG-387.md) Users can enter a valid maximum in the same USD format the app displays, including $4,400.00 or 4,400.
- [BUG-390](BUG-390.md) The [increase review](../docs/mockup.html#lamp-raise-review) and [accepted result](../docs/mockup.html#lamp-raise-accepted) use the approved leader-raise wording and clearly identify the actual unchanged price.

## Out of scope

Selling amounts, accepted bid ordering, proxy price calculations, rates, concurrency limits and changes to other lot or receipt views.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-3 AC3 · submit plain, dollar-prefixed and comma-grouped accepted maximums on equivalent fictional fixtures | works | All valid forms map to the same cents, show that amount in review and preserve it through ordinary confirm. |
| REQ-3 AC3 · malformed grouping, extra decimal places and out-of-range amounts | fails properly | Bad values produce the applicable validation and a valid amount below the real minimum still receives the correct minimum message. |
| REQ-3 AC4 · leader increases their own private maximum | works | Review and accepted outcome use leader-specific labels and actual price-kept messages, preserving confirmation and the existing receipt action. |
| REQ-3 AC4 and REQ-4 AC1 · normal bid and leader raise during extension | edge | Ordinary bids retain ordinary wording, and the leader raise and extension cues can both apply without misreporting the price. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

Use local fictional auctions and normal eligible bids. Keep BUG-157 outside this batch. Pair 390 and 1280 screenshots with the approved raise states.
