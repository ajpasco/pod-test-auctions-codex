role: batch-review
story: lotline-final-check
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-31T18:50:01Z
finished: 2026-12-31T19:00:19Z
exit: 0
tokens: input=5785627 cached=5478753 cache_write=0 output=21841
turns: 1
cost_usd: 5.52
verdict: pass
commits:
tests:
screenshots:
---
Conflicts: none

## Batch review

Reviewed STR-43 through STR-49 and BUG-405 against the supplied batch diff ending at `eec98ab`, the trusted stories, PRD, specification, mockup, stack rules and independent review and QA reports.

**No unresolved finding requires immediate repair. All 13 active locked-test changes are valid.** The launcher verified six exact restorations, including both previously disputed STR-49 changes.

There are 20 open findings, comprising 17 release findings and three later test findings. One release finding is new. Deleting the issuing administrator before invitation dispatch can remove the pending email while leaving the invitation itself valid.

No protected-file change, unsupported bug closure or bug-record alteration requires a founder decision.

The latest recorded full regression passed 726 tests. Independent STR-49 QA subsequently passed 42 focused checks. This review used static inspection only and relied on those reports for execution evidence.

## Locked-test rulings

test-change: 1bb0e02 valid STR-1 preserves the isolated database identity and exact revision check in `api/tests/test_skeleton.py:332`. The expected head advances to 0006. Installing only 0005 would retain the invitation-deleting foreign key.

test-change: 963b5ca valid STR-1 preserves the fresh development database name, setup hooks and exact revision check in `api/tests/test_skeleton.py:441`. Stopping setup at 0005 would violate the approved migration requirement.

test-change: f748d14 valid STR-47 relocates the browser fixture unchanged. The API assertions replace the superseded cancellation field with the approved response representation, retaining exact auction identity, unrelated invitation behavior and authorization coverage for the data now obtained through separate reads. Returning the original seventh field would violate STR-47’s response-shape and generated-client ownership requirements.

test-change: 86dbc46 valid STR-44 changes only the inner lot-anchor selector in the filtered Watch assertion. The restored selector found zero buttons at both widths. The replacement retains the matching article, button role and exact unpressed state. Nesting another article would break the existing single-card assertions. The founder explicitly approved the locator correction.

test-change: 3d16c82 valid STR-48 moves the isolated verifier fixture outside the web TypeScript project and removes it afterward. The original location left an incomplete TypeScript copy that broke a subsequent build. Source paths, downloaded JSON, command and result assertions remain intact.

test-change: ce271f0 valid STR-44 moves the auction-view browser regression byte for byte into the existing publishing layout. Concurrent earlier-deadline fixtures could displace the intended Featured lot. Changing application ordering to prevent that displacement would violate REQ-6 AC2.

test-change: 647a0fc valid STR-26 serializes the auction-view fixtures between catalog readers and competing publishers. The existing publishing list remains intact, overlapping matches are excluded, and the recorded collection evidence shows each retained case selected once.

test-change: 8189332 valid STR-32 supplies the same 80-character title through the initial HTML and subsequent live read. It waits for that read before measuring the layout and retains the heading, font, geometry, coordinate-click and destination assertions. Keeping obsolete HTML after an authoritative refresh would reintroduce BUG-405.

test-change: a6a7fbd valid STR-43 appends a complete separate browser test for the missing-record response and member-with-record Browse entry at both widths. Existing tests and their fixture remain unchanged in this commit.

test-change: d3ea220 valid STR-1 mounts the actual sample form in a same-origin browser fixture. The existing failure, retry, pending, duplicate-submission and keyboard checks remain. Rendering the form on the home entry would violate REQ-6 AC5.

test-change: 5ee1733 valid STR-43 replaces the three superseded home paragraph assertions with the same exact typed messages using the current browser session. The real form still exercises authenticated preview. Sign-out visibility and registration correction coverage remain intact. Independent Browse checks are in a separate test.

test-change: 3ed63d2 valid STR-0 replaces only the retired visitor and administrator home text assertions with exact typed results. The browser still checks security headers, authorization, rewrite behavior, redaction, readiness and sign-out. The build reproduced the original home implementation and demonstrated its conflict with REQ-6 AC5.

test-change: 49e57db valid STR-49 appends a whole administrator Browse regression. It obtains a fresh session, confirms the owner’s record through the existing same-origin endpoint, checks its absence from Browse at both widths and revokes the session during cleanup.

### Exact restorations

The launcher’s verified restoration list in the supplied diff at lines 1000–1015 requires no further rulings.

| Original change | Exact restoration | Coverage preserved |
| --- | --- | --- |
| 352b30f | e3b0a8e | Original STR-44 Watch assertion before the approved correction |
| 748ad27 | 97849d4 | Original scheduler before the STR-47 registration |
| 0b30034 | d3640ad | Scheduler before the first Featured isolation change |
| 2e4deba | 64875b3 | Original scheduler before the additional publishing registration |
| 2c21bbd | f15bb83 | STR-43 home, preview and shared-control tests before relocation |
| bf48eae | 7b69775 | STR-0 baseline test before message relocation |

## Open release findings

### 1. New finding — Pending invitation email disappears when its issuer is deleted

STR-47, STR-2, STR-4 and STR-26  
`api/app/admin/invites.py:73–86`  
`api/app/notify/outbox.py:100–125`  
`api/app/db/features.py:93–97,395–400`  
`api/app/accounts/deletion.py:167–169,188–194`  
`api/app/notify/jobs.py:55–88`  
`api/app/notify/messages.py:66–79`  
`api/tests/test_final_check_admin_invites.py:35–44,67–90`  
`web/components/admin/invite-form.tsx:41–46`

Severity: medium  
Category: core-flow  
Breaks: REQ-1 AC1 says “An invite is sent to one email address.” STR-2 requires “Committed unsent mail is recovered.” STR-47 requires the recipient to remain able to use a valid invitation after issuer deletion.  
Chance: occasional. An administrator sends a valid invitation and completes account deletion before the worker dispatches the message, including during a delivery delay.  
Proof: read. Invitation creation commits the notice under the issuing administrator’s user ID. Migration 0006 preserves the invitation by detaching its issuer. The notification foreign key still deletes the notice when that administrator is erased. The worker requires the notice to claim and deliver the message, and the message lookup also matches the invitation issuer to the notice owner. The new invitation regression explicitly delivers the email before deleting the issuer.  
Flow: broken. The administrator receives “Invite sent” while the recipient can receive no link. Neither person receives an indication that this particular delivery was lost. No simple workaround is available for the undetected failure.  
Live with it: no (MISLED). The administrator receives an incorrect success outcome and the intended recipient cannot use the otherwise valid invitation.  
When: release

Preserve outstanding invitation delivery independently of the deleted issuer’s identity. Retain the existing recipient, expiry, single-use behavior and delivery deduplication. Add a regression that commits the invitation, deletes the issuer before dispatch, then delivers the original link exactly once and exercises normal registration.

BUG-267 correctly addresses the validity of an already delivered invitation. This finding concerns a separate pending delivery record and should be tracked separately.

### 2. BUG-399 — Live Browse results can violate active filters and ordering

STR-44, STR-49, STR-7 and BUG-405  
`web/app/(public)/browse/page.tsx:32–49,128–155`  
`web/components/catalog/gallery.tsx:75–90,143–148`  
`web/lib/live.ts:150–159`  
`api/app/listings/search.py:36–76`

Severity: medium  
Category: prd  
Breaks: REQ-6 AC1 specifies filtering by “optional nonnegative USD min and max” and category. AC2 specifies the selected ordering and pagination.  
Chance: normal. A shopper leaves a filtered catalog open while a bid changes the price or a seller edits an unbid listing under REQ-2 AC3.  
Proof: seen. STR-44 QA observed a $125 card remaining under a $120 maximum at both widths. The live callback replaces a card at its existing index without reconsidering result membership or ordering. A changed title or category can likewise leave a listing in an obsolete search result.  
Flow: works. The individual listing displays its current values, and reapplying the search obtains the correct result set.  
Live with it: no (PRD). Shoppers can receive results inconsistent with their selected criteria.  
When: release

Include title, category, price bounds, bid count, deadline ordering, pagination and empty-result transitions in the existing finding. STR-49 makes this shared catalog the home destination.

### 3. BUG-169 — A coalesced bid and cancellation can leave a cancelled auction appearing Live

STR-44, STR-47, STR-11, STR-19 and BUG-405  
`api/app/auctions/live.py:89–94,159–162,176–185`  
`web/lib/live.ts:166–176,372–392`

Severity: medium  
Category: core-flow  
Breaks: STR-44 requires cards to “keep price, bid count, deadline and status current while the page is open.” REQ-11 AC2 requires an open lot with bids to become Cancelled upon removal.  
Chance: occasional. A slow public subscriber has already received a positive bid count and then receives a combined snapshot following another bid and an administrator’s removal.  
Proof: read. The single-entry delivery queue can replace an undelivered bid snapshot with the cancellation snapshot. The first-bid repair requests a complete read when the previous count was zero. A later increased count can still merge only the public frame fields into a previous Live record. STR-19 QA separately reproduced the signed-out detail failure.  
Flow: broken. The viewer can silently retain a Live status for a cancelled lot. There is no visible warning or simple workaround.  
Live with it: no (MISLED). A shopper can believe that an unavailable auction remains active. The server continues to enforce cancellation.  
When: release

Retain the positive-count case for Browse, Featured, Watchlist and public detail in BUG-169. Preserve the restricted public socket payload.

### 4. BUG-406 — Bid review can omit the live accepted-bid count

STR-44, STR-45 and STR-11  
`web/components/auction/bid-review.tsx:40,67–93`  
`web/components/auction/bid-form.tsx:225–237`  
`web/components/auction/live-status.tsx:263–273`

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 says “Every open view gets the same public price, bid count and deadline within one second of a committed change.”  
Chance: normal. A leader reviews an increase without an extension, or a member opens a first-bid review without an existing position.  
Proof: read. The count is conditional on `position && (!raising || extended)`. Both ordinary paths can hide it while the review replaces the normal detail panel. A subsequent accepted bid can update the price without exposing the revised count.  
Flow: works. The bidder can review the maximum, price and deadline and complete confirmation correctly.  
Live with it: no (PRD). The bidder lacks the required public bid count during confirmation.  
When: release

Keep the current count visible independently of the standing-specific explanation. Cover both affected review paths.

### 5. BUG-407 — A seller duration edit can be mistaken for a bid extension

STR-44, STR-9, STR-11 and BUG-405  
`web/lib/live.ts:199–217,227–245,379–389`  
`api/app/auctions/live.py:48–70`  
`api/app/auctions/lifecycle.py:210–246`

Severity: medium  
Category: prd  
Breaks: BUG-391 requires the notice to appear “without showing the extension on a lot that has not extended.” REQ-4 AC1 defines the bid timing that produces an extension.  
Chance: occasional. An observer misses an unbid seller duration increase and receives an ordinary first bid with the later deadline.  
Proof: read. The complete response can contain `extended: false` alongside an increased count and later deadline. The client combines the recorded flag with its earlier state and a count-and-deadline inference. The latter can incorrectly set and retain the extension notice.  
Flow: works. The auction uses the correct deadline and accepts bids under the proper rules.  
Live with it: no (MISLED). The viewer can receive an incorrect explanation of why the deadline changed.  
When: release

Use the recorded extension state when the authoritative response supplies it. Preserve immediate genuine-extension updates and compatibility with older responses.

### 6. BUG-408 — Watch state can remain stale in a second tab

STR-44, STR-13, STR-32 and BUG-405  
`web/lib/live.ts:26–48,141–172`  
`web/components/watch-toggle.tsx:40–54`  
`web/components/catalog/gallery.tsx:118–131,192–212`

Severity: medium  
Category: prd  
Breaks: REQ-7 AC1 says “Watchlist and other views reflect the same saved state.”  
Chance: occasional. A member watches or unwatches a lot while another tab remains open under the same authenticated session.  
Proof: read. The initiating tab refreshes its router. The other tab retains the unchanged session token, and complete public lot updates preserve the card’s original watch value and list membership.  
Flow: broken. The second tab silently presents obsolete saved state, with no visible indication or simple workaround.  
Live with it: no (MISLED). Members can believe a removed lot remains saved or that a recently watched lot is absent.  
When: release

Reconcile watch state within the same authenticated session while retaining the existing protection against adopting another session’s permissions.

### 7. BUG-410 — Watchlist links can announce an obsolete auction state

STR-44 and BUG-405  
`web/components/catalog/gallery.tsx:93–96,109–131`  
`web/components/catalog/catalog.css:513–520`  
`web/lib/live.ts:89–91,150–172`  
`api/app/auctions/live.py:40–48`

Severity: medium  
Category: prd  
Breaks: REQ-4 AC3 requires “Bidding ended. Result pending.” REQ-5 AC2 requires an interrupted view to identify the displayed price as last known.  
Chance: occasional. A member navigates Watchlist by accessible links during an interruption or pending settlement.  
Proof: read. The visible summary derives the pending and reconnecting states. The View link builds its accessible name separately using the raw status and price. An interrupted view retains its previous snapshot, and a pending lot can still have the stored status `live`.  
Flow: works. The link opens the correct auction and the adjacent summary supplies the appropriate qualification.  
Live with it: no (MISLED). Members navigating by links can hear that bidding remains active or that a previous price is current.  
When: release

Use the same status and price wording for the summary and accessible link. Include interruption, pending settlement, recovery and completed settlement.

### 8. BUG-395 — API rollback can remove inline registration feedback

STR-43  
`web/components/account/registration-form.tsx:42–51`  
`docs/spec.md:262`

Severity: medium  
Category: prd  
Breaks: REQ-1 AC2 requires the applicable validation messages. STR-43 requires each corresponding field to be marked on the same submission.  
Chance: occasional. A registration page remains open while an API rollback restores the previous string-based validation response.  
Proof: read. The current form handles the new field mapping and the existing duplicate response. A legacy string validation detail can reach the general alert without restoring the corresponding invalid-field state.  
Flow: works. The user receives an error, can correct the entry and can complete registration.  
Live with it: no (PRD). The approved field-specific correction experience is lost during a supported deployment transition.  
When: release

Map known legacy validation messages to their associated fields while retaining the structured response handling and general-error behavior.

### 9. BUG-396 — A competing bid before confirmation can hide the accepted-increase explanation

STR-45  
`web/components/auction/bid-form.tsx:238–245`  
`web/components/auction/bid-outcome.tsx:95–114`  
`stories/BUG-396.png`

Severity: medium  
Category: visual  
Breaks: BUG-390 requires “the approved maximum-increase review and accepted messaging, including the actual unchanged price.”  
Chance: occasional. Another bidder moves the price after the leader opens review and before the leader’s browser receives that update.  
Proof: seen. At 390 CSS pixels, STR-45 QA reviewed an increase when the price was $3,136.23. A competing bid moved it to $3,325. The leader’s accepted increase used ordinary bid wording and omitted the price-kept explanation. The client compares the accepted price with the earlier captured terms.  
Flow: works. The accepted maximum, actual price and receipt remain correct.  
Live with it: no (MOCKUP). The appropriate increase explanation disappears for a correctly accepted leader increase.  
When: release

### 10. BUG-397 — A later bid replaces the original increase explanation

STR-45  
`web/components/auction/bid-form.tsx:195–203`  
`web/components/auction/bid-outcome.tsx:95–114,163–168`  
`stories/BUG-397.png`

Severity: medium  
Category: visual  
Breaks: BUG-390 requires the accepted maximum-increase explanation and actual price.  
Chance: occasional. A competing bid arrives while the leader keeps the accepted-increase view open.  
Proof: seen. STR-45 QA observed an increase accepted at $3,325 followed by a competing bid moving the live price to $3,525. The initial increase heading and price explanation disappeared as live standing updated.  
Flow: works. The original receipt, acceptance price and current standing remain available.  
Live with it: no (MOCKUP). The original acceptance explanation is lost from the approved result presentation.  
When: release

### 11. BUG-398 — The reviewed maximum uses heavier text than the approved design

STR-45  
`web/components/auction/bid-review.tsx:85`  
`docs/mockup.html:2186–2192`, `#lamp-raise-review`  
`stories/BUG-398.png`

Severity: medium  
Category: visual  
Breaks: The approved increase review displays the amount in the “Your new private maximum” row at regular weight.  
Chance: normal. A leading bidder reviews an increased maximum under REQ-3 AC4.  
Proof: seen. Independent QA measured weight 700 in the built application and 400 in the approved mockup at both widths. Placement and amount agreed.  
Flow: works, looks different. The amount remains readable and confirmation uses the reviewed value.  
Live with it: no (MOCKUP). The reviewed amount has different emphasis from the approved presentation.  
When: release

### 12. BUG-400 — Card countdowns can disagree with the authoritative clock

STR-44  
`web/components/catalog/gallery.tsx:34–55,109–113,201`  
`web/lib/live.ts:125–135,161–170`

Severity: medium  
Category: prd  
Breaks: STR-44 requires the cards to “reflect the extended deadline and recorded close rather than settling early.” REQ-5 AC1 requires consistent deadlines.  
Chance: occasional. A shopper’s device clock differs sufficiently from the database clock.  
Proof: seen. STR-44 QA observed Watchlist displaying Checking deadline while detail continued counting down at both widths. Both views held the same deadline timestamp. The card presentation uses the device clock while detail uses the server sample.  
Flow: broken. The shopper cannot reliably determine remaining bidding time from the saved card. Reopening it with the same device clock reproduces the discrepancy. There is no simple workaround for the undetected clock error.  
Live with it: no (MISLED). The card can imply that bidding time has elapsed while bidding remains open.  
When: release

### 13. BUG-401 — Modified navigation loses Back to My bids

STR-44  
`web/components/auction/my-bids-list.tsx:107–118`  
`web/components/auction/live-status.tsx:130–131`  
`stories/BUG-401.png`

Severity: medium  
Category: visual  
Breaks: BUG-392 says “Show Back to My bids and return to that list when the closed lot was opened from My bids.”  
Chance: occasional. A bidder uses a modified click to open a closed result in another tab.  
Proof: seen. At both widths, STR-44 QA observed the canonical lot URL without the return action in the new tab. An ordinary click retained the action. The new-tab path bypasses the navigation callback that records the return context.  
Flow: works, looks different. The closed result remains available and My bids is reachable through the main navigation.  
Live with it: no (MOCKUP). The expected contextual return action is absent.  
When: release

### 14. BUG-403 — The extension notice omits the combined outbid wording

STR-44  
`web/components/auction/live-status.tsx:284–296`  
`web/components/auction/bid-form.tsx:279`  
`docs/mockup.html:2273`, `#observer-extended`  
`stories/BUG-403.png`

Severity: low  
Category: visual  
Breaks: The approved updated-lot notice reads “Bidding extended · You’re outbid.”  
Chance: normal. An outbid member opens or reloads an already extended lot under STR-44.  
Proof: seen. Independent QA observed the extension notice and the correct outbid position separately at both widths. The recorded comparison shows the missing combined wording.  
Flow: works, looks different. Both the extension and the member’s actual position are visible.  
Live with it: no (MOCKUP). The same information appears with a small wording difference.  
When: release

### 15. BUG-404 — Preview moves between form sections during phone scrolling

STR-46  
`web/components/sell/draft-form.tsx:26–60`  
`web/components/sell/form.module.css:80–98`  
`docs/mockup.html:741–782`  
`stories/BUG-404.png`

Severity: medium  
Category: visual  
Breaks: The approved Sell form places Preview listing after the listing fields and schedule controls.  
Chance: normal. A seller scrolls through the phone form while completing REQ-2 AC1.  
Proof: seen. At 390 × 844, independent review and QA observed Preview between Starting price and Duration near the top. It returned below Scheduled start during scrolling. The scroll-dependent layout controls the position.  
Flow: works, looks different. The repaired form keeps its fields, validation feedback and Preview control reachable without overlap.  
Live with it: no (MOCKUP). The action changes position relative to the approved form sequence.  
When: release

### 16. BUG-411 — The unconfirmed Browse reminder lacks the approved warning treatment

STR-49  
`web/app/(public)/browse/page.tsx:71–78`  
`docs/mockup.html:2715–2718`, `#unconfirmed-browse`  
`stories/BUG-411.png`

Severity: medium  
Category: visual  
Breaks: STR-49 requires reuse of the approved unconfirmed Browse state. The mockup emphasizes “Confirm your email to bid or sell.” as a warning.  
Chance: normal. A member awaiting confirmation opens the site under REQ-6 AC5.  
Proof: seen. Independent STR-49 QA measured neutral weight-400 text on a transparent background in the application and dark-orange weight-650 text on a tinted panel in the mockup. The difference appeared on both entry routes at 390 and 1280 CSS pixels.  
Flow: works, looks different. Members can browse, open public lots and reach the confirmation resend action.  
Live with it: no (MOCKUP). The eligibility reminder has less emphasis than the approved warning.  
When: release

### 17. BUG-213 — The published verifier archive still needs license verification

STR-48 and STR-17  
`web/components/verify/result-checks.tsx:249–258`  
`tools/verifier/LICENSE:1–27`  
`stories/BUG-213.md:10–18`

Severity: medium  
Category: prd  
Breaks: REQ-10 AC5 requires “A separate open-source verifier.” BUG-213 requires obtaining the verifier under the approved license and running the documented command on the downloaded log.  
Chance: normal. An auditor follows the public source link while the published archive contains the earlier revision observed by QA.  
Proof: seen. STR-48 QA downloaded public revision `15ed1f5` and successfully ran the documented command on the unmodified download. The archive lacked the scoped license notice. Independent batch QA confirmed the outstanding publication condition. The candidate includes the approved MIT notice covering the two required source files.  
Flow: works. The recorded source acquisition and offline verification succeeded. Acceptance of the licensed distribution is still outstanding.  
Live with it: no (PRD). Auditors need the approved license alongside the obtainable source.  
When: release

Keep BUG-213 open as STR-48 directs. Verify the scoped notice and documented command together from the published archive before closing it. This review made no external request.

## Later findings

### 18. BUG-402 — The automated update timer excludes fixture execution

STR-44  
`web/e2e/final-check-auction-views/live.spec.ts:34–50,70–83`

Severity: medium  
Category: test  
Breaks: REQ-5 AC1 specifies updates “within one second of a committed change.”  
Chance: normal. The auction-view regression invokes its synchronous update fixture before beginning the one-second browser assertion.  
Proof: read. The fixture can commit the change before its process exits. The assertion timer begins after that exit, leaving part of the committed-change interval unmeasured. Independent QA separately observed the sampled updates within the required window.  
Flow: works. The regression still checks the updated values and continued presence of the original open views.  
Live with it: yes (TEST). The automated measurement can miss some excessive latency. No failing live timing was established.  
When: later

### 19. BUG-409 — The seasonal Won fixture can exhaust its inbox buffer

BUG-405, STR-40 and STR-22  
`web/e2e/checkout.spec.ts:357–365`

Severity: medium  
Category: test  
Breaks: The seasonal Won regression requires the notification checks to reach “the exact Pacific order at both widths.”  
Chance: occasional. The shared local fixture inbox accumulates enough messages to exceed the helper’s output buffer during a full browser run.  
Proof: seen. The BUG-405 fix report recorded `ENOBUFS` at the inbox read in both seasonal cases. The unchanged suite passed on a clean full run.  
Flow: works. The recorded failure occurred in the fixture reader. The application notification and order steps passed on rerun.  
Live with it: yes (TEST). The local fixture can interrupt these assertions without establishing a product failure.  
When: later

### 20. BUG-412 — Catalog Watch and deletion browser checks can time out locally

STR-49, STR-44 and STR-26  
`web/e2e/catalog.spec.ts:284–287`  
`web/e2e/deletion.spec.ts:176–177`

Severity: medium  
Category: test  
Breaks: `guides/tests.md` says “Let each step finish before the next.” The affected local browser checks have produced inconsistent results.  
Chance: occasional. A full local Chromium run times out waiting for the Watch request at either width or for the desktop deletion dialog to respond to Escape.  
Proof: seen. The STR-49 build reports record failures in unchanged cases, successful isolated repetitions and a passing full rerun. The latest build recorded 20 isolated passes at each Watch width. The underlying trigger remains unconfirmed.  
Flow: works. Recorded passing runs completed the Watch and deletion interactions.  
Live with it: yes (TEST). The evidence establishes intermittent local test failures. It does not establish repeated hosted CI failures or a broken production interaction.  
When: later

The three later findings concern distinct test limitations. Their combined evidence does not establish a release failure or a critical or high application defect.

## Earlier findings verified fixed

The following entries retain their original timing and describe resolved findings. None remains an open blocker.

### BUG-386 — Incorrect signed-in sample-record prompt

STR-43 and STR-49  
`web/lib/example.ts:5–20`  
`web/app/page.tsx:3–5`

Severity: medium  
Category: prd  
Breaks: BUG-386 records a signed-in member being told to sign in when their sample record was absent.  
Chance: normal. A signed-in member without a record opened the former home page.  
Proof: read. The typed example distinguishes authenticated 404 responses from signed-out denial. Independent QA confirmed both cases. The subsequent approved home decision redirects visitors to Browse.  
Flow: works. The typed example now reports the correct account state and the home entry reaches the intended catalog.  
Live with it: no (MISLED). The previous prompt incorrectly described an authenticated member’s session.  
When: release, fixed

### BUG-394 — Sign-up omitted simultaneous validation feedback

STR-43 and STR-49  
`api/app/accounts/registration.py:67–110`  
`web/components/account/registration-form.tsx:35–99`  
`docs/mockup.html#join-errors`

Severity: high  
Category: visual  
Breaks: STR-43 requires the sign-up screen to show “each applicable error” and mark “each corresponding field on the same submit.”  
Chance: normal. An invitee submits multiple invalid fields under REQ-1 AC2.  
Proof: seen. Independent QA verified four simultaneous messages and their field associations, partial correction leaving two password messages, then successful registration. STR-49 QA repeated the sequence at both widths.  
Flow: works, looks different. The previous form omitted required feedback. The repaired form presents the applicable messages together.  
Live with it: no (MOCKUP). Required field messages and invalid styling were missing.  
When: now, fixed

### STR-43 follow-up — A taken display name was omitted alongside other errors

STR-43  
`api/app/accounts/registration.py:101–110`

Severity: medium  
Category: prd  
Breaks: REQ-1 AC2 requires “This name is already taken” when applicable. BUG-394 requires simultaneous applicable feedback.  
Chance: normal. An invitee submits an existing display name along with other invalid fields.  
Proof: read. The corrected registration path checks the applicable display-name conflict alongside the other validation results. The corrective regression precedes the implementation. Independent QA confirmed the combined feedback.  
Flow: works. The user can now identify and correct the name together with the other invalid entries.  
Live with it: no (PRD). The first repair left one required field error undisclosed.  
When: now, fixed during the original repair

### BUG-194 — Open auction cards retained their initial values

STR-44  
`web/lib/live.ts:143–181`  
`web/components/catalog/gallery.tsx:75–90,143–148`

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 requires consistent public price, bid count and deadline across open views. BUG-194 also requires recorded status through close.  
Chance: normal. A bidder changes an auction while a shopper watches its open cards.  
Proof: seen. Independent QA verified ordinary bid, extension, reconnect and recorded settlement across Browse, Featured, Watchlist and detail. Integrated batch QA observed ordinary updates in 430 and 468 ms at the two widths.  
Flow: works. The repaired ordinary update paths keep the relevant auction values current.  
Live with it: no (PRD). The former card implementation retained obsolete auction values.  
When: release, fixed for the recorded ordinary paths

The remaining filter, clock, cancellation and accessibility cases are independently recorded above.

### BUG-391 — Fresh entry lost the recorded extension notice

STR-44  
`api/app/auctions/live.py:48–70`  
`web/components/auction/live-status.tsx:284–296`  
`docs/mockup.html#observer-extended`

Severity: high  
Category: visual  
Breaks: BUG-391 requires “Bidding extended” on fresh entry and reload while an actual extension applies.  
Chance: normal. A viewer opens an already extended auction.  
Proof: seen. Independent QA verified the notice and correct deadline on fresh entry and reload. A control lot with an unchanged deadline lacked the notice. The API compares the recorded extension with the operative deadline.  
Flow: works, looks different. The missing notice is restored on the ordinary entry paths.  
Live with it: no (MOCKUP). The previous presentation omitted a required message.  
When: now, fixed

### BUG-392 — The ordinary My bids return action was missing

STR-44  
`web/components/auction/my-bids-list.tsx:109–115`  
`web/components/auction/result.tsx:67`  
`docs/mockup.html#hasselblad-closed`

Severity: high  
Category: visual  
Breaks: BUG-392 requires “Back to My bids” on a closed lot entered from the member’s bid list.  
Chance: normal. A bidder follows the ordinary closed-lot link from My bids.  
Proof: seen. Independent QA followed that link, used the restored return action and separately verified the Browse entry behavior.  
Flow: works, looks different. Ordinary navigation now retains the correct return context.  
Live with it: no (MOCKUP). The required contextual action was previously absent.  
When: now, fixed

BUG-401 records the remaining modified-click case.

### STR-44 — Watch locator and scheduler corrections

STR-44, STR-26 and BUG-405  
`web/e2e/final-check-auction-views/live.spec.ts:109–112`  
`web/playwright.config.ts:25–35`  
Supplied diff lines 93–110, 175–214 and 1000–1010

Severity: medium  
Category: test  
Breaks: AGENTS.md requires preservation of locked assertions. STR-44 requires the specific unpressed Watch button, and BUG-405 requires each regression to remain selected once with publishing fixtures isolated.  
Chance: normal. The original restored locator runs against the approved single-article structure, or competing catalog writers publish an earlier Featured lot.  
Proof: seen. The restored selector found zero buttons at both widths. The launcher verified the relevant exact restorations. The founder-approved anchor correction preserves the scoped assertion. Recorded collection and full runs verify the isolated scheduling order.  
Flow: works. The application retains the approved card structure and auction ordering.  
Live with it: no (TEST LOCK). The earlier test changes required exact restoration and an independently justified replacement.  
When: now, fixed

### BUG-387 — Valid formatted USD bid amounts were refused

STR-45  
`web/components/auction/bid-form.tsx:46–50,128,142`

Severity: high  
Category: core-flow  
Breaks: BUG-387 requires acceptance of valid dollar amounts containing a dollar sign, grouping commas or both.  
Chance: normal. A bidder enters a valid formatted maximum such as `$4,400.00`.  
Proof: seen. Earlier QA reproduced rejection of formatted values and successful plain-digit entry. STR-45 QA verified the corrected normalization and retained currency, precision and amount restrictions.  
Flow: broken. The original field rejected valid input. The repaired field accepts the approved formats.  
Workaround: Retype the amount with plain digits and a decimal point if needed. tried  
Live with it: no (PRD). Valid maximums were incorrectly refused.  
When: now, fixed

### BUG-390 — The ordinary leader increase lacked its explanation

STR-45  
`web/components/auction/bid-review.tsx:67–101`  
`web/components/auction/bid-outcome.tsx:89–168`  
`docs/mockup.html#lamp-raise-review`

Severity: high  
Category: visual  
Breaks: BUG-390 requires the approved maximum-increase review and acceptance explanation, including the actual unchanged price.  
Chance: normal. A leading bidder increases their maximum under REQ-3 AC4.  
Proof: seen. Independent QA verified the ordinary leader-increase explanation, actual acceptance price and receipt. Integrated QA also observed the increase explanation alongside a genuine extension.  
Flow: works, looks different. The earlier omission is corrected on the ordinary increase path.  
Live with it: no (MOCKUP). The approved explanation was absent.  
When: now, fixed

BUG-396 and BUG-397 cover the remaining competing-bid cases.

### BUG-389 and STR-46 follow-up — Phone Sell content was clipped or covered

STR-46  
`web/components/sell/draft-form.tsx:26–60,321–330,494`  
`web/components/sell/form.module.css:80–101`

Severity: high  
Category: visual  
Breaks: BUG-389 requires ordinary page scrolling to reach every Sell control, validation message and Preview action.  
Chance: normal. A seller completes or corrects the phone form under REQ-2 AC1.  
Proof: seen. Independent QA verified removal of the clipped inner scrolling area. The later corrective regression and phone grid reserve space for Preview so it does not cover inputs or errors.  
Flow: works, looks different. The repaired form provides ordinary scrolling and keeps controls and validation feedback accessible.  
Live with it: no (COVERED). The earlier layouts clipped or covered required form content.  
When: now, fixed

BUG-404 retains the separate remaining movement during scrolling.

### BUG-267 — Issuer deletion invalidated already delivered invitations

STR-47  
`api/alembic/versions/0006_final_check_invite.py:13–38`  
`api/app/db/features.py:93–97`  
`api/tests/test_final_check_admin_invites.py:67–105`

Severity: medium  
Category: core-flow  
Breaks: BUG-267 requires preserving “the recipient’s valid invitation until its original expiry” after issuer deletion.  
Chance: occasional. An administrator is erased while an unused invitation remains within its seven-day validity period.  
Proof: seen. Independent QA exercised issuer deletion, use of the previously delivered invitation, rejection of expired and used invitations, and a populated migration round trip. The new foreign key removes the issuer association.  
Flow: broken. The former cascading constraint revoked a valid invitation. The repaired schema preserves its original validity and single-use behavior.  
Workaround: Request a replacement invitation from another administrator. read  
Live with it: no (PRD). A valid link could become unusable before its stated expiry.  
When: release, fixed

Finding 1 records the separate dispatch-before-deletion coverage gap.

### BUG-393 — Administrator audit omitted the public cancellation link

STR-47  
`api/app/admin/audit.py:50–60,88–92`  
`web/components/admin/audit-list.tsx:11–44`  
`docs/mockup.html#admin-audit`

Severity: high  
Category: visual  
Breaks: STR-47 requires “Public cancellation record” on the applicable audit entry, pointing to that exact lot’s canonical public record.  
Chance: normal. An administrator opens the audit history after an authorized removal under REQ-11 AC3.  
Proof: seen. Independent QA opened the action by keyboard at both widths and reached the correct public record. The API regression uses distinct listing and auction identifiers, retains authorization denials and checks the private reason and sealed information remain absent from the public record.  
Flow: works, looks different. The audit entry now provides the required link and unrelated entries remain unchanged.  
Live with it: no (MOCKUP). The required navigation action was missing.  
When: now, fixed

### STR-47 — Audit fixture registration conflicted with scheduler ownership

STR-47 and STR-44  
`web/playwright.config.ts:8–35`  
`web/e2e/final-check-admin-audit/admin-cancellation.spec.ts:1`  
`stories/STR-47.md:33–37`

Severity: medium  
Category: test  
Breaks: STR-47 requires the story to “leave that file identical to the trusted base” while retaining all regression cases and assertions.  
Chance: normal. The original audit registration changed the scheduler already owned by the auction-view story.  
Proof: read. The launcher verified `748ad27` was restored exactly by `97849d4`. Commit `f748d14` relocates the unchanged audit browser file into the existing publishing group. Recorded selection and full runs retain the case.  
Flow: works. The authorized audit and cancellation application behavior remains covered.  
Live with it: no (TEST LOCK). The original scheduler registration violated the approved ownership arrangement.  
When: now, fixed

### BUG-388 — Located receipts lacked View lot

STR-48  
`web/components/verify/receipt-lookup.tsx:101–112`  
`docs/mockup.html#bid-1268-receipt`

Severity: high  
Category: visual  
Breaks: BUG-388 requires the “View lot” action in the common located-receipt presentation.  
Chance: normal. A visitor or member opens a located receipt under REQ-10 AC6.  
Proof: seen. Independent QA exercised all four specified receipt contexts, verified the matched lot destination and confirmed invalid lookups did not acquire an unrelated lot action.  
Flow: works, looks different. The common receipt presentation now supplies the required navigation.  
Live with it: no (MOCKUP). The previous receipt presentation lacked the required action.  
When: now, fixed

### BUG-405 — A seller edit could pair an obsolete listing identity with a current price

STR-44 and BUG-405  
`web/lib/live.ts:150–159`  
`web/components/catalog/gallery.tsx:75–90`  
`web/components/auction/live-status.tsx:101–124`

Severity: critical  
Category: core-flow  
Breaks: BUG-405 requires “The public card fields and accessible labels agree with the current lot and price within the approved window.”  
Chance: normal. A seller edits an unbid listing’s title, category and starting price under REQ-2 AC3.  
Proof: seen. The earlier callback could update price while retaining the former title. The repaired full update replaces title, category and public pricing together. Independent BUG-405 QA measured all four views updating in 106 and 148 ms, with Watchlist recovery in 213 and 258 ms.  
Flow: broken. The original display silently associated the new price with the previous item description. There was no simple workaround. The repaired path passed independent verification.  
Live with it: no (MISLED). Shoppers could make a bidding decision using an obsolete description of the item.  
When: now, fixed

### BUG-405 follow-up — A first bid could overtake the seller edit

STR-44 and BUG-405  
`api/app/auctions/live.py:89–94,159–162`  
`web/lib/live.ts:372–392`

Severity: medium  
Category: core-flow  
Breaks: BUG-405 requires public card fields and labels to agree with the current listing within the approved update window.  
Chance: occasional. The first accepted bid follows a seller edit before a slow viewer receives the edit snapshot.  
Proof: read. The previous implementation could merge the first bid’s three public fields into the preceding listing. The correction requests the authoritative lot when the locally known count advances from zero. A dedicated regression and subsequent independent QA cover that delivery order.  
Flow: broken. A viewer could silently retain the obsolete item identity. There was no simple workaround. The corrected path refreshes the listing before applying the ordinary bid update behavior.  
Live with it: no (MISLED). The original repair left the same listing-identity failure reachable through coalesced delivery.  
When: now, fixed during the original repair

### BUG-405 follow-up — The long-title phone regression could measure a short title

BUG-405 and STR-32  
`web/e2e/catalog.spec.ts:237–266`  
`web/lib/live.ts:150–171`

Severity: medium  
Category: test  
Breaks: BUG-405 requires preservation of “the long-title layout and regression coverage.”  
Chance: occasional. The initial live response replaces the HTML-only test title between the heading assertion and the layout measurement.  
Proof: read. The fixture now supplies the same long title through both HTML and the authoritative live response. It waits for the matching read and retains the original measurement, coordinate click and destination checks.  
Flow: works. The defect concerned which layout the regression actually measured.  
Live with it: no (TEST COVERAGE). The earlier passing test could miss the precise long-title layout condition.  
When: now, fixed

### STR-49 — Independent Browse checks were added inside a locked STR-43 test

STR-49 and STR-43  
`web/e2e/final-check-home-join.spec.ts:45–65,98–115`  
Supplied diff lines 247–280, 870–916 and 1000–1015

Severity: medium  
Category: test  
Breaks: AGENTS.md says “Never edit a locked test to add checks. Write a new test instead.”  
Chance: normal. The earlier STR-49 change combined replacement of retired home assertions with new missing-record HTTP and Browse checks inside the existing session case.  
Proof: read. The launcher verified `f15bb83` restored `2c21bbd` exactly. Commit `a6a7fbd` introduces the independent member Browse case. Commit `5ee1733` adapts the retired message and form checks while preserving the original registration corrections.  
Flow: works. The approved redirect, owner behavior and registration flow remain covered.  
Live with it: no (TEST LOCK). The original change required restoration and separation of the independent checks.  
When: now, fixed

### STR-49 — The administrator Browse absence assertion was added inside the locked STR-0 test

STR-49 and STR-0  
`web/e2e/baseline.spec.ts:14–30`  
`web/e2e/home-browse.spec.ts:88–112`  
Supplied diff lines 918–999 and 1000–1015

Severity: medium  
Category: test  
Breaks: AGENTS.md says “Never edit a locked test to add checks. Write a new test instead.”  
Chance: normal. The earlier baseline relocation introduced a separate assertion about the administrator’s private title being absent from Browse.  
Proof: read. The launcher verified `7b69775` restored `bf48eae` exactly. Commit `3ed63d2` replaces the two retired visible messages with exact typed results. Commit `49e57db` supplies the independent administrator case with a fresh session and cleanup. The final independent review accepted both replacements.  
Flow: works. Both isolated record access and the absence of private example content from Browse are covered.  
Live with it: no (TEST LOCK). The independent assertion previously appeared inside an existing locked test.  
When: now, fixed

## Batch checks

### Tests-first history

| Story | Initial tests | First implementation | Corrective regression before repair |
| --- | --- | --- | --- |
| STR-43 | 08aefa2 | 90b1143 | 15927a5 before 3639149 |
| STR-44 | a316d9d | e469c03 | Locator and scheduling corrections reviewed separately |
| STR-45 | 83f1546 | 907e7a3 | No subsequent application repair required |
| STR-46 | 6565dbf | e8d109b | 1fbb597 before 0b79ccc |
| STR-47 | 33ddd05 | da15446 | f748d14 before 36cf265 |
| STR-48 | a43b5de | 8c16b79 | Separate verifier fixture correction |
| BUG-405 | 3b7dfb3 | 5434970 | 7f070f5 before 82b5bf9 |
| STR-49 | d7b29d7 | f4a5931 | Separate locked-test restorations and replacements |

Every initial tests commit precedes its implementation. The additional regression commits cover independently identified corrections and precede the corresponding application repairs. The active locked-test changes are separated from application changes.

### Story interactions and architecture

The approved STR-49 home decision supersedes the earlier STR-43 presentation. `web/app/page.tsx` redirects to the existing `/browse` implementation. Visitor, unconfirmed, confirmed and administrator entry reuse its established account behavior and catalog.

The typed worked example retains distinct signed-out, missing-record and owner results. The API restricts both collection and record-ID reads to the authenticated owner. The same-origin rewrite retains this boundary.

Registration preserves invitation validity, exact recipient matching, prior-use protections and database uniqueness checks. The form and API now support simultaneous feedback.

Browse, Featured and Watchlist share the public card subscription implementation. Auction decisions remain on the server. The public socket continues to expose price, count and deadline, with complete reads supplying additional public listing state.

The audit response keeps its six-field default contract. The administrator-authorized linked representation uses the distinct auction identifier and retains the private reason within the restricted history. The public cancellation destination preserves generic wording and sealed bidder data.

The selected Medium architecture remains Next.js with TypeScript, FastAPI with Python and PostgreSQL. The changed application paths do not establish a duplicate auction decision engine, cross-account read or write, exposed secret, production debugging facility or additional architecture violation.

### Data changes and reversibility

Migration `0006_final_check_invite` follows `0005_payment_event_order`. The ORM and migration both specify a nullable issuer reference with `SET NULL`.

The downgrade supplies an anonymous, login-less issuer only when detached invitations require one. It avoids the identifier reserved for first-administrator enrollment. Independent QA exercised populated downgrade and re-upgrade paths.

The synthetic issuer can remain after re-upgrade. The migration cannot recover invitations already destroyed by the preceding cascading schema.

The remaining pending-email problem is recorded in finding 1. The migration preserves the token record while the independent notification foreign key can remove an outstanding delivery.

### Coverage and cumulative findings

The integrated regression and independent walkthroughs cover the ordinary registration, auction-update, bidding, selling, administration, receipt and home-entry paths.

The identified gaps concern dispatch after issuer erasure, coalesced cancellation delivery, live result membership, unchanged-session watch reconciliation, notification wording, mixed-version validation and the recorded edge cases.

The card reconnect regression covers a missed extension and connected settlement. The existing detail and My bids evidence supplements missed-close coverage. A separately exercised card disconnection spanning recorded close would provide additional confidence.

No combination of BUG-402, BUG-409 and BUG-412 establishes repeated hosted CI failures. The local failures cleared on unchanged reruns. The release findings retain their individual acceptance criteria and ratings.

### Protected files and bug records

The supplied change contains no protected kit, stack-rule, agent configuration, `.github/`, `release.config`, listed check-script or `Full tests on:` modification.

The trusted specification retains `Full tests on: GitHub`.

The new BUG-386 through BUG-412 records contain their `When:` lines. BUG-402, BUG-409 and BUG-412 were created with later timing.

No existing bug loses its timing, changes to later, gains founder words or acquires a fixed status without a corresponding repair in the batch.

The closed records BUG-194, BUG-267, BUG-386 through BUG-394 and BUG-405 have associated implementation and independent verification evidence.

The supplied diff does not introduce the instruction to re-rate every open bug. I checked the newly filed open findings against the defect guide and project severity configuration. No new open bug requires a critical or high rating.

BUG-213 remains open pending verification of the published archive. Its pre-existing record predates the new-bug timing requirement.

### Independent verification evidence

The integrated batch QA report `.pod/reports/lotline-final-check-qa-20261231T112723Z.md` records 717 passing checks for STR-43 through STR-48 and the integrated BUG-405 repair. It includes 356 Python, 15 Node and 346 Chromium checks. It records the migration round trip, production build and upstream-outage check.

The latest STR-49 build report `.pod/reports/STR-49-build-20261231T181134Z.md` records a clean full rerun of 726 checks, comprising 356 Python, 15 Node and 355 Chromium cases. It also records 20 consecutive passes for each of the two latest browser cases and passing lint, type and test-lock checks.

The independent review `.pod/reports/STR-49-review-20261231T182757Z.md` accepted all five currently active home-related locked-test changes.

The latest independent QA report `.pod/reports/STR-49-qa-20261231T183005Z.md` records 42 passing focused checks at `ca5d12f`. At 390 and 1280 CSS pixels it observed HTTP 307 from `/` to `/browse`, followed by HTTP 200. It verified visitor and member catalog access, administrator navigation, example-record isolation, the absent-record state and registration correction.

The execution reports also record seven moderate npm advisories within the configured audit threshold. They do not establish a failure of the required gate.

These are reported execution results. This read-only review did not independently execute the suite, access the public archive or verify hosted CI.

## Notes

- STR-43 and STR-47 interact in fixture cleanup. `api/tests/test_final_check_registration_feedback.py:86–105` and `api/tests/test_join.py:38–50` can leave detached synthetic invitations after fixture-user deletion under migration 0006. Cleaning up the owned invitation rows would satisfy `guides/tests.md` rule 4.
- STR-43’s simultaneous-validation matrix cites REQ-1 AC1. The corresponding field messages are specified in REQ-1 AC2.
- The supporting paths beyond individual story file lists are accounted for by the response mapping, audit header forwarding, generated-client ownership, fixture isolation, documentation updates and test-only esbuild dependency.
- The trusted snapshot provides the PRD, specification and mockup HTML. It contains no additional design or feature files.
- The review used the supplied batch diff and read-only project inspection. No browser, server, installation, test command or external verification ran during this review.
- The launcher will save this report to `.pod/reports/lotline-final-check-batch-review-20261231T185000Z.md`.
