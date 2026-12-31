# STR-28: Match live bid and closing states
Requirements: REQ-3, REQ-4, REQ-5, REQ-7, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/lots/** web/components/auction/bid-*.tsx web/components/auction/live-status.tsx web/components/auction/result.tsx web/e2e/bidding.spec.ts web/e2e/live.spec.ts web/e2e/close.spec.ts api/app/notify/messages.py api/tests/test_closing.py api/tests/test_mail_delivery.py

## What

Compare the approved [bid review](../docs/mockup.html#bid-review), [accepted bid](../docs/mockup.html#bid-leading), [reconnecting](../docs/mockup.html#reconnecting), [pending close](../docs/mockup.html#pending-close), [unsold](../docs/mockup.html#unsold) and [Lost email](../docs/mockup.html#email-lost) states.

- **[BUG-162](BUG-162.md)** The layout shows the reviewed lot and amount, then styled position, alternate label and a working Copy receipt action. The same private receipt, price, count and deadline persist.
- **[BUG-173](BUG-173.md)** Live notices appear in the approved inset treatment. Reconnecting aligns the last-known price and count, identifies stale values and catches up. The Unsold panel matches the drawn fields without a closing price.
- **[BUG-178](BUG-178.md)** Pending close shows the approved inert bid action and pending wording. Unsold uses the approved action hierarchy. The Lost email uses Verify result and links to the same public result. Preserve the firm cutoff and required result path.

## Out of scope

Bid consent, pricing, timing, settlement and log behavior stay governed by their existing requirements. BUG-160 stays on its own worktree.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-162](BUG-162.md) · Review and confirm a bid, including an approved alternate example where applicable | works | The layout shows the reviewed lot and amount, then styled position, alternate label and a working Copy receipt action. The same private receipt, price, count and deadline persist. |
| [BUG-173](BUG-173.md) · Interrupt live updates, reconnect and inspect the Unsold result | edge | Live notices appear in the approved inset treatment. Reconnecting aligns the last-known price and count, identifies stale values and catches up. The Unsold panel matches the drawn fields without a closing price. |
| [BUG-178](BUG-178.md) · Compare pending close, Unsold and the locally delivered Lost email | edge | Pending close shows the approved inert bid action and pending wording. Unsold uses the approved action hierarchy. The Lost email uses Verify result and links to the same public result. Preserve the firm cutoff and required result path. |

## Notes

Needs STR-10, STR-11 and STR-12.

The separate BUG-160 repair precedes this story.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First QA corrections

The independent first QA report on the story branch supplies paired app and approved mockup evidence for all three bug records. Complete the approved scope at both 1280 and 390 CSS pixels. The accepted extension card must show Time left against the current deadline. An earlier receipt's private maximum and receipt code belong to that accepted bid. Keep any separately presented live standing coherent with its own values. Reconnecting should retain the latest values the bidder was shown, including acceptance, then catch up normally. Keep the approved Unsold card's status, count and Check log action, and retain the surrounding published gallery and description required by REQ-13 AC2 for direct lot visits. Preserve keyboard focus when Escape returns to the lot's bid controls. Do not change bid acceptance, pricing, extensions, receipts, settlement, or result link behavior. Verify the existing cutoff and Lost mail proofs. Write regression coverage before implementation and preserve every locked assertion. If a drawn detail cannot coexist with a PRD requirement, report the exact conflict before changing that bug. Stop and report any actual bid submission HTTP 503 as critical. Use fictional local bids and mail only.

## Round three approval

Orca decision `msg_5222659b30e5` authorizes two fixes. At 1280 CSS pixels, align the Unsold heading with the public page content edge and keep the approved result card centered. Keep the published gallery and description on the public lot page while reconnecting, during pending close and after a late refusal, per REQ-13 AC2. Preserve the approved cards at both widths and all earlier fixes. Write tests before the correction and preserve all locked assertions. Independent QA needs paired app and approved mockup captures at 1280 and 390 CSS pixels for each of BUG-162, BUG-173 and BUG-178. Close each bug only if its own acceptance passes. Use fictional local auctions and mail. Stop and report any bid submission HTTP 503 as critical. Bring any new review changes back to the founder before a fourth round.

[BUG-295](BUG-295.md) and [BUG-296](BUG-296.md) retain the other two findings in the medium backlog. The founder deferred both fixes. Continue the approved story order with STR-29 after this story passes its gates.
