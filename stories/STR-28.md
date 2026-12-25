# STR-28: Match live bid and closing states
Requirements: REQ-3, REQ-4, REQ-5, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/lots/** web/components/auction/bid-*.tsx web/components/auction/live-status.tsx web/components/auction/result.tsx web/e2e/bidding.spec.ts web/e2e/live.spec.ts web/e2e/close.spec.ts

## What

Compare the approved [bid review](../docs/mockup.html#bid-review), [accepted bid](../docs/mockup.html#bid-leading), [reconnecting](../docs/mockup.html#reconnecting), [pending close](../docs/mockup.html#pending-close), [unsold](../docs/mockup.html#unsold) states.

- **[BUG-162](BUG-162.md)** The layout shows the reviewed lot and amount, then styled position, alternate label and a working Copy receipt action. The same private receipt, price, count and deadline persist.
- **[BUG-173](BUG-173.md)** The reconnecting view aligns the last-known price and bid count, distinguishes the stale timer and catches up on reconnect. Any Unsold change follows the actual captured difference without introducing a settlement price.
- **[BUG-178](BUG-178.md)** Pending close shows the approved inert bid action and required pending wording. Unsold follows the approved secondary action styling. The firm cutoff and required public result path still work.

## Out of scope

Bid consent, pricing, timing, settlement and log behavior stay governed by their existing requirements. BUG-160 stays on its own worktree.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-162](BUG-162.md) · Review and confirm a bid, including an approved alternate example where applicable | works | The layout shows the reviewed lot and amount, then styled position, alternate label and a working Copy receipt action. The same private receipt, price, count and deadline persist. |
| [BUG-173](BUG-173.md) · Interrupt live updates and reconnect, then inspect the separately drawn Unsold state | edge | The reconnecting view aligns the last-known price and bid count, distinguishes the stale timer and catches up on reconnect. Any Unsold change follows the actual captured difference without introducing a settlement price. |
| [BUG-178](BUG-178.md) · Open pending close and then the Unsold result | edge | Pending close shows the approved inert bid action and required pending wording. Unsold follows the approved secondary action styling. The firm cutoff and required public result path still work. |

## Notes

Needs STR-10, STR-11, STR-12. The separate BUG-160 repair precedes this story.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write one regression assertion per bug before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. Close only individually verified bugs after this story merges.
