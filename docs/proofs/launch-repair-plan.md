# Launch batch repair plan

Allan’s December 25 instruction in Orca `msg_129f3eade76c` was “lets have them match the mockup.  If the founder agreed to it, we should match it” and “fix all the critical high and have them match the mockup”.

The starting batch is `2148d33`, after the reviewed re-rating merged in [PR #68](https://github.com/ajpasco/pod-test-auctions-codex/pull/68). This plan covers all 34 critical and high defects and the 15 selected low visual defects at their current ratings.

## Repair order

Each group is a sequence of individual bug repairs. Keep each bug’s tests, review, QA, GitHub evidence and closure tied to that bug’s record. Use the latest verified launch batch as the base for the next repair.

| Order | Area | Critical or high | Selected low | Focus |
| --- | --- | --- | --- | --- |
| 1 | Hosted regression | BUG-272 | | Find and remove the cause of the pre-bid CSRF setup failures so the same authenticated rush checks can gate subsequent repairs. |
| 2 | Payments and account privacy | BUG-266, BUG-255, BUG-186, BUG-250, BUG-261, BUG-263 | | Preserve payment recovery across schema operations, remove replaced private assets during erasure, keep My bids bound to the current member, prevent identifying feedback, and preserve unrelated text and audit reasons. |
| 3 | Bid review and live lot | BUG-160, BUG-162, BUG-173, BUG-178 | | Repair bid consent first. Then match the review, accepted bid, connection and closing states while preserving the firm cutoff, receipts and useful result navigation. |
| 4 | Account entry and invitation mail | BUG-60, BUG-76 | BUG-54, BUG-74, BUG-75, BUG-77, BUG-100, BUG-101, BUG-145 | Match invitation attribution within the approved privacy rules. Align sign-in, registration, confirmation and password recovery against their drawn states. |
| 5 | Browse, Watchlist and seller listings | BUG-108, BUG-110, BUG-115, BUG-124, BUG-125, BUG-138 | BUG-126 | Match filters, timers, watch and View actions, listing controls, publication feedback and seller cancellation. Check the phone layout before changing shared controls. |
| 6 | Settings and administration | BUG-132, BUG-185, BUG-191, BUG-220, BUG-260 | BUG-59, BUG-85, BUG-129, BUG-184, BUG-190, BUG-253 | Match the drawn settings, tracking, invitations, account search, moderation and notice states. Preserve privacy, deletion restrictions and accessible actions. |
| 7 | Receipts and public verification | BUG-207, BUG-209, BUG-210, BUG-215, BUG-221, BUG-228, BUG-280 | | Match receipt labels, deadline and error states, verification and publication. Preserve the agreed release of evidence and the permanent seal on cancelled lots. |
| 8 | Checkout and ratings | BUG-239, BUG-243, BUG-249 | BUG-248 | Align order, payment and public rating summaries, notices and keyboard behavior. Preserve amounts, deadlines and rating privacy. |

If BUG-272 needs a founder decision about protected kit or workflows, bring that decision forward. Continue eligible work with the existing checks and their normal merge gates.

## Mockup and PRD decisions

Use [the approved mockup](../mockup.html) as the visual reference and [the PRD](../prd.md) for behavior, access and data. Sample names, prices and dates may vary. Confirm the exact screen and state before implementation. If the mockup lacks a comparable state for a selected low bug, record the missing reference and leave that bug open. Verify whether the exact account-search validation, rating removal and post-dismissal focus states are drawn before changing those flows.

If matching a drawn state would break a PRD requirement, stop that bug and bring the exact conflict and recommendation to Allan. Keep existing mockup-only defects open. The [re-rating report](../../.pod/reports/lotline-run2-launch-batch-review-20261225T202558Z.md#4-complete-visual-re-rating) lists the original local screenshot pairs and evidence gaps.

## Evidence and gates

- For each bug use a trusted planning base, its own `story/BUG-<n>` worktree, a tests-first commit with `Tests: BUG-<n>`, independent review and independent QA. Merge into the launch batch after the exact GitHub checks. Preserve every locked test and follow the existing process for any justified addition or change. Close a bug when the verified repair reaches the batch.
- For BUG-272 retain the existing concurrency, timing, CSRF authentication, accepted-bid, cutoff and receipt assertions. Preserve failed job records. Establish the cause and then verify it is removed on normal hosted runs of the exact repaired candidate without a retry. A successful retry alone leaves the bug open. Escalate any submitted bid that returns 503 as critical.
- For each visual repair, independent QA cites the app and mockup evidence for the same state at desktop and phone widths where applicable. Verify required keyboard and accessibility behavior directly when a screenshot alone cannot show it.
- After the repairs are in the launch batch and any reference gaps or PRD conflicts are reported, refresh the severity check and run independent batch review and fresh-clone full QA. The [external release evidence](founder.md), the merge into main and the release decision each have their existing gates.
