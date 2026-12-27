# Launch batch repair plan

Allan’s December 25 instruction in Orca `msg_129f3eade76c` was “lets have them match the mockup.  If the founder agreed to it, we should match it” and “fix all the critical high and have them match the mockup”.

The starting batch is `2148d33`, after the reviewed re-rating merged in [PR #68](https://github.com/ajpasco/pod-test-auctions-codex/pull/68). The initial plan covered all 34 critical and high defects and the 15 selected low visual defects at their current ratings. The approved additions of BUG-291 and BUG-297 bring the plan to 51 bug records, including the two subsequently deferred erasure findings.

## Repair order

BUG-272, group 2 and BUG-160 use individual bug repairs. Opus 5.6 approved the screen and flow stories below for the original 41 visual repairs in Orca `msg_e320f620e379` and added BUG-291 to STR-34 in `msg_b0478f1ef0ee` and BUG-297 to STR-35 in `msg_48db8a231ad3`. Keep each bug’s tests, review, QA, GitHub evidence and closure tied to that bug’s record. Use the latest verified launch batch as the base for the next repair.

| Order | Area | Critical or high | Selected low | Focus |
| --- | --- | --- | --- | --- |
| 1 | Hosted regression | BUG-272 | | Find and remove the cause of the pre-bid CSRF setup failures so the same authenticated rush checks can gate subsequent repairs. |
| 2 | Payments and account privacy | BUG-266, BUG-255, BUG-186, BUG-250, BUG-261, BUG-263 | | Preserve payment recovery across schema operations, remove replaced private assets during erasure, keep My bids bound to the current member, prevent identifying feedback, and preserve unrelated text and audit reasons. |
| 3 | Bid review and live lot | BUG-160, BUG-162, BUG-173, BUG-178 | | Repair bid consent first. Then match the review, accepted bid, connection and closing states while preserving the firm cutoff, receipts and useful result navigation. |
| 4 | Account entry and invitation mail | BUG-60, BUG-76 | BUG-54, BUG-74, BUG-75, BUG-77, BUG-100, BUG-101, BUG-145 | Match invitation attribution within the approved privacy rules. Align sign-in, registration, confirmation and password recovery against their drawn states. |
| 5 | Browse, Watchlist and seller listings | BUG-108, BUG-110, BUG-115, BUG-124, BUG-125, BUG-138 | BUG-126 | Match filters, timers, watch and View actions, listing controls, publication feedback and seller cancellation. Check the phone layout before changing shared controls. |
| 6 | Settings and administration | BUG-132, BUG-185, BUG-191, BUG-220, BUG-260, BUG-291, BUG-297 | BUG-59, BUG-85, BUG-129, BUG-184, BUG-190, BUG-253 | Match the drawn settings, tracking, invitations, invitation email title, account search, moderation and notice states. Preserve privacy, deletion restrictions and accessible actions. |
| 7 | Receipts and public verification | BUG-207, BUG-209, BUG-210, BUG-215, BUG-221, BUG-228, BUG-280 | | Match receipt labels, deadline and error states, verification and publication. Preserve the agreed release of evidence and the permanent seal on cancelled lots. |
| 8 | Checkout and ratings | BUG-239, BUG-243, BUG-249 | BUG-248 | Align order, payment and public rating summaries, notices and keyboard behavior. Preserve amounts, deadlines and rating privacy. |

If BUG-272 needs a founder decision about protected kit or workflows, bring that decision forward. Continue eligible work with the existing checks and their normal merge gates.

Allan deferred BUG-261 and BUG-263 at low priority in Orca `msg_f197499460fe`. Both stay open for the main merge stop. [BUG-160](../../stories/BUG-160.md) closed through PR #74. The mixed-version correction is part of that repair. [BUG-162](../../stories/BUG-162.md) retains the review heading and card in STR-28, and [BUG-294](../../stories/BUG-294.md) holds the replay finding in the medium backlog under `msg_ac22d2229665`.

## Approved screen and flow stories

Show the planning diff before building the first visual story. Start STR-28 after the individual BUG-160 repair.

| Story | Screen or flow | Bug records |
| --- | --- | --- |
| [STR-28](../../stories/STR-28.md) | Match live bid and closing states | [BUG-162](../../stories/BUG-162.md), [BUG-173](../../stories/BUG-173.md), [BUG-178](../../stories/BUG-178.md) |
| [STR-29](../../stories/STR-29.md) | Match Admin invitation form and delivery | [BUG-60](../../stories/BUG-60.md), [BUG-59](../../stories/BUG-59.md), [BUG-85](../../stories/BUG-85.md) |
| [STR-30](../../stories/STR-30.md) | Match registration and email confirmation states | [BUG-76](../../stories/BUG-76.md), [BUG-74](../../stories/BUG-74.md), [BUG-75](../../stories/BUG-75.md), [BUG-77](../../stories/BUG-77.md) |
| [STR-31](../../stories/STR-31.md) | Match sign-in and password recovery presentation | [BUG-54](../../stories/BUG-54.md), [BUG-100](../../stories/BUG-100.md), [BUG-101](../../stories/BUG-101.md), [BUG-145](../../stories/BUG-145.md) |
| [STR-32](../../stories/STR-32.md) | Match Browse, watch controls and Watchlist | [BUG-108](../../stories/BUG-108.md), [BUG-124](../../stories/BUG-124.md), [BUG-125](../../stories/BUG-125.md), [BUG-126](../../stories/BUG-126.md) |
| [STR-33](../../stories/STR-33.md) | Match seller listing forms, confirmation and cancellation | [BUG-110](../../stories/BUG-110.md), [BUG-115](../../stories/BUG-115.md), [BUG-138](../../stories/BUG-138.md) |
| [STR-34](../../stories/STR-34.md) | Match My bids and pending-deletion tracking | [BUG-185](../../stories/BUG-185.md), [BUG-260](../../stories/BUG-260.md), [BUG-184](../../stories/BUG-184.md), [BUG-291](../../stories/BUG-291.md), [BUG-302](../../stories/BUG-302.md), [BUG-304](../../stories/BUG-304.md) |
| [STR-35](../../stories/STR-35.md) | Match email preferences and reminder presentation | [BUG-191](../../stories/BUG-191.md), [BUG-190](../../stories/BUG-190.md), [BUG-297](../../stories/BUG-297.md) |
| [STR-36](../../stories/STR-36.md) | Match Admin account search states | [BUG-132](../../stories/BUG-132.md), [BUG-129](../../stories/BUG-129.md) |
| [STR-37](../../stories/STR-37.md) | Match listing removal notices and cancelled receipt states | [BUG-220](../../stories/BUG-220.md), [BUG-221](../../stories/BUG-221.md) |
| [STR-38](../../stories/STR-38.md) | Match saved receipt and receipt lookup states | [BUG-207](../../stories/BUG-207.md), [BUG-209](../../stories/BUG-209.md), [BUG-210](../../stories/BUG-210.md) |
| [STR-39](../../stories/STR-39.md) | Match auction verification and publication presentation | [BUG-215](../../stories/BUG-215.md), [BUG-228](../../stories/BUG-228.md), [BUG-280](../../stories/BUG-280.md) |
| [STR-40](../../stories/STR-40.md) | Match order summaries and payment outcome notices | [BUG-239](../../stories/BUG-239.md), [BUG-243](../../stories/BUG-243.md) |
| [STR-41](../../stories/STR-41.md) | Match rating, public profile and moderation states | [BUG-249](../../stories/BUG-249.md), [BUG-248](../../stories/BUG-248.md), [BUG-253](../../stories/BUG-253.md) |

## Mockup and PRD decisions

Use [the approved mockup](../mockup.html) as the visual reference and [the PRD](../prd.md) for behavior, access and data. Sample names, prices and dates may vary. Confirm the exact screen and state before implementation. If the mockup lacks a comparable state for a selected low bug, record the missing reference and leave that bug open. Verify whether the exact account-search validation, rating removal and post-dismissal focus states are drawn before changing those flows.

If matching a drawn state would break a PRD requirement, stop that bug and bring the exact conflict and recommendation to Allan. Keep existing mockup-only defects open. The [re-rating report](../../.pod/reports/lotline-run2-launch-batch-review-20261225T202558Z.md#4-complete-visual-re-rating) lists the original local screenshot pairs and evidence gaps.

## Evidence and gates

- Each individual bug uses a trusted planning base, a `story/BUG-<n>` worktree and a tests-first `Tests: BUG-<n>` commit. Each screen story uses its own `story/STR-<n>` worktree and a tests-first `Tests: STR-<n>` commit covering every mapped defect. Both use independent review, independent QA and exact GitHub checks before merging into the launch batch. Preserve every locked test and follow the existing process for any justified addition or change. Close only the bug records independently verified and merged.
- For BUG-272 retain the existing concurrency, timing, CSRF authentication, accepted-bid, cutoff and receipt assertions. Preserve failed job records. Establish the cause and then verify it is removed on normal hosted runs of the exact repaired candidate without a retry. A successful retry alone leaves the bug open. Escalate any submitted bid that returns 503 as critical.
- For each visual repair, independent QA cites the app and mockup evidence for the same state at desktop and phone widths where applicable. Verify required keyboard and accessibility behavior directly when a screenshot alone cannot show it.
- After the repairs are in the launch batch and any reference gaps or PRD conflicts are reported, refresh the severity check and run independent batch review and fresh-clone full QA. The [external release evidence](founder.md), the merge into main and the release decision each have their existing gates.

Orca `msg_4863b06496a9` adds the medium BUG-302 viewport requirement to STR-34 for this batch. BUG-303 remains in the medium session-display backlog alongside BUG-229 and BUG-289.

Orca `msg_4adc67847ef9` assigns the medium BUG-304 deletion-completion notice to STR-34 with a separate matrix row and proof.
