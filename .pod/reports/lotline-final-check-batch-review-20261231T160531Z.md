role: batch-review
story: lotline-final-check
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-31T16:05:32Z
finished: 2026-12-31T16:15:27Z
exit: 0
tokens: input=6138087 cached=5847382 cache_write=0 output=20487
turns: 1
cost_usd: 5.48
verdict: changes
commits:
tests:
screenshots:
---
Conflicts: none

## Batch review

Reviewed STR-43 through STR-49 and BUG-405 against the supplied batch diff ending at 78d92dd, the trusted stories, PRD, spec, mockup, stack rules and independent review and QA reports.

**One locked-test change blocks the batch.** Commit 2c21bbd adds independent Browse and confirmation assertions inside an existing STR-43 test. The approved change to the home page justifies replacing its superseded sample-record assertions. The additional coverage needs its own test.

The application redirect, owner isolation and registration behavior agree with the approved STR-49 requirements. The previous seller-edit and scheduler blockers are resolved.

The remaining 18 open findings comprise 16 release findings and two later test findings. No additional application finding requires immediate repair. No protected-file or bug-record change requires a founder decision.

## Locked-test rulings

test-change: 1bb0e02 valid STR-1 retains the exact isolated database identity and revision assertions while advancing the expected revision to 0006_final_check_invite. Staying at 0005 would retain the invitation-deleting foreign key.

test-change: 963b5ca valid STR-1 retains the exact development database name, migration revision and hook checks. Stopping fresh setup at 0005 would leave it below the required migration head.

test-change: f748d14 valid STR-47 moves the browser fixture unchanged into the publishing group. The replacement API checks enforce the approved six-field response, exact linked auction UUID, unchanged invitation row and both authorization denials. Adding cancellation_auction_id would violate the approved response contract and generated-client ownership.

test-change: 86dbc46 valid STR-44 retains the lot-specific article, button role and exact unpressed assertion. The approved relative anchor selector corrects a descendant search that found no Watch button. Nesting articles would break existing catalog assertions.

test-change: 3d16c82 valid STR-48 preserves the verifier assertions and cleans up the isolated source fixture outside the web project. The previous location left an incomplete TypeScript copy that broke the following build.

test-change: ce271f0 valid STR-44 relocates the unchanged auction-view regression into an existing publishing glob after the scheduler restoration. Leaving competing publishers active could displace the expected Featured lot under the required ordering.

test-change: 647a0fc valid STR-26 isolates the short-deadline Featured fixtures in one worker after catalog readers and before other publishers. The exclusions prevent duplicate test selection and preserve the existing assertions.

test-change: 8189332 valid STR-32 supplies the same 80-character title to the initial document and authoritative live response. The heading, geometry, coordinate-click and destination assertions remain. Retaining stale initial HTML after a live update would reintroduce BUG-405.

test-change: 2c21bbd valid STR-0 replaces the superseded home visibility assertions with the exact typed example results and the approved absence of the private title from home. The security headers, rewrite authorization, token-redaction and health checks remain.

test-change: 2c21bbd valid STR-1 mounts the real sample component in an isolated Chromium document. It preserves the existing keyboard, pending, failure, retry and duplicate-prevention checks without publishing a replacement sample page.

test-change: 2c21bbd invalid STR-43 adds independent HTTP status, Browse destination, Featured and confirmation assertions inside an existing locked test. The necessary replacement of the old home paragraph does not authorize these additions under AGENTS.md.

real code: 2c21bbd The original Home implementation used `const message = await exampleMessage((await cookies()).get("lotline_session")?.value)` and returned `<main className="stack"><h1>Lotline</h1><p>{message}</p><SampleRecordForm /></main>`. That implementation passes the original session and preview checks but violates REQ-6 AC5. Preserve `redirect("/browse")`, replace the superseded checks and put the independent new assertions in a separate test.

### Exact restorations

The supplied launcher output verifies all four restorations. They require no further ruling.

| Original change | Restoration | Result |
| --- | --- | --- |
| 352b30f | e3b0a8e | Original Watch assertion restored before its approved correction |
| 748ad27 | 97849d4 | STR-47 scheduler registration restored |
| 0b30034 | d3640ad | Scheduler before the initial isolation change restored |
| 2e4deba | 64875b3 | Original scheduler restored in its own commit |

## Blocking finding

### 1. STR-49 adds new behavior checks inside a locked STR-43 test

STR-49 and STR-43  
web/e2e/final-check-home-join.spec.ts:45–73, particularly 57 and 59–67  
web/e2e/home-browse.spec.ts:7–55  
stories/STR-49.md:31  
AGENTS.md:23–29  
Supplied diff:247–253, 291–341

Severity: medium  
Category: test  
Breaks: AGENTS.md says “Never edit a locked test to add checks. Write a new test instead.” STR-49 authorizes a reviewed replacement of the superseded home assertions while preserving the remaining coverage.  
Chance: normal. The test lock applies to every change to the STR-43 regression established in 08aefa2.  
Proof: read. Commit 2c21bbd replaces the three original paragraph assertions with exact typed results and mounts the real form for the existing preview action. It also adds a same-origin 404 assertion and a two-width loop checking the Browse URL, Featured region, Email confirmation link and absence of sample UI. The previous test contained no catalog or confirmation assertions. The commit explicitly describes these additions.  
Flow: works. The application reaches Browse, and the independent QA report verifies the intended session and owner behavior. The defect concerns how the locked test was changed.  
Live with it: no (TEST LOCK). An invalid locked-test change always blocks review under guides/defects.md.  
When: now

The STR-49 review correctly identifies why the original paragraph checks cannot remain on the new home page. Its ruling overlooks the independent additions to the existing test. In particular, removing the Featured and Email confirmation assertions would leave every replacement for the original session and preview assertions intact.

The new STR-49 regression already covers the general Browse destination and session-specific navigation at both widths. The additional owner-with-record case remains useful and should retain its coverage.

Put back 2c21bbd through the exact restoration process in AGENTS.md, including the required `Test-change:` and `Restores:` trailers. Reapply the necessary test adaptations in independently reviewable test-only commits. Preserve the original STR-43 session, sign-out, registration and preview checks. Put the additional missing-record HTTP response and member-with-record Browse assertions in a new whole test using the invitation fixture.

Keep the approved application redirect and the existing owner-scoped request behavior. This finding requires no product decision and must not become a backlog bug.

## Open release findings

### 2. BUG-411 — Unconfirmed Browse reminder lacks the approved warning treatment

STR-49  
web/app/(public)/browse/page.tsx:71–78  
docs/mockup.html:2715, #unconfirmed-browse  
stories/BUG-411.png

Severity: medium  
Category: visual  
Breaks: STR-49 requires the approved unconfirmed Browse state. The mockup emphasizes “Confirm your email to bid or sell.” as a warning.  
Chance: normal. An unconfirmed member opens the site under REQ-6 AC5.  
Proof: seen. Independent STR-49 QA measured regular-weight 400 neutral text on a transparent background in the app and weight 650 dark-orange text on a tinted panel in the mockup. Both entry routes reproduced the difference at 390 and 1280 CSS pixels.  
Flow: works, looks different. Browsing, public lot navigation and the confirmation resend action remain available.  
Live with it: no (MOCKUP). The eligibility reminder has less emphasis than the approved warning.  
When: release

Apply the approved warning treatment in the shared Browse implementation. Preserve the working confirmation link.

### 3. BUG-399 — Live Browse results retain obsolete membership and ordering

STR-44, STR-49, STR-7 and BUG-405  
web/app/(public)/browse/page.tsx:32–49, 128–155  
web/components/catalog/gallery.tsx:75–90, 143–148  
web/lib/live.ts:150–159  
api/app/listings/search.py:36–76

Severity: medium  
Category: prd  
Breaks: REQ-6 AC1 requires search, category and price filtering. AC2 requires the selected ordering and pagination.  
Chance: normal. A shopper leaves Browse open while another member bids or a seller edits an unbid listing under REQ-2 AC3.  
Proof: seen. STR-44 QA observed a $125 card under a $120 maximum at both widths. Inspection shows the live callback replaces the card at its original index without reconsidering search membership or ordering. A seller changing Oak chair in Design to Oak speaker in Audio can leave that updated listing in a Design search.  
Flow: works. Current listing values appear. Submitting the search again obtains the correct matching results.  
Live with it: no (PRD). Shoppers can see listings or ordering inconsistent with their selected criteria.  
When: release

Include changed titles, categories, price bounds, bid counts, deadline ordering, empty results and page membership in BUG-399. STR-49 now directs every home visitor through this shared catalog. BUG-405 correctly updates the item identity and price but leaves this separate result-set issue.

### 4. BUG-169 — A combined bid and cancellation can leave an auction Live

STR-44, STR-47, STR-11, STR-19 and BUG-405  
api/app/auctions/live.py:89–94, 159–162, 176–185  
web/lib/live.ts:166–176, 372–392

Severity: medium  
Category: core-flow  
Breaks: STR-44 requires cards to “keep price, bid count, deadline and status current while the page is open.” REQ-11 AC2 requires an open lot with bids to become Cancelled upon removal.  
Chance: occasional. A slow public subscriber has already received a positive bid count, then misses a subsequent bid immediately followed by an administrator removing the lot.  
Proof: read. The one-entry delivery queue can replace the pending bid frame with the cancellation snapshot. The BUG-405 repair obtains a complete read for the first bid. A subsequent increased count can still take the three-field update path and preserve the previous Live status. STR-19 QA previously reproduced the signed-out detail case.  
Flow: broken. A viewer can continue seeing a cancelled auction as Live. There is no indication of stale status and no simple workaround.  
Live with it: no (MISLED). A shopper can believe an unavailable auction remains active. Server-side removal still prevents bidding.  
When: release

Retain the positive-count case in BUG-169 for public detail, Browse, Featured and Watchlist. Preserve the restricted public WebSocket payload.

### 5. BUG-406 — Bid review omits the public bid count

STR-44, STR-45 and STR-11  
web/components/auction/bid-review.tsx:40, 67–93  
web/components/auction/bid-form.tsx:225–237  
web/components/auction/live-status.tsx:263–273

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 says “Every open view gets the same public price, bid count and deadline within one second of a committed change.”  
Chance: normal. A leader reviews an increase without an extension, or a bidder without a previous position opens a review.  
Proof: read. The accepted-bid count depends on `position && (!raising || extended)`. Both paths can hide the count while the review replaces the normal detail panel. Later accepted bids can change the review price without exposing the new count.  
Flow: works. The bidder can review the maximum, price and deadline and complete confirmation correctly.  
Live with it: no (PRD). The bidder lacks the required public activity count while deciding whether to confirm.  
When: release

Keep the count independent of standing-specific wording. Cover both first-time and ordinary leader-increase reviews.

### 6. BUG-407 — A seller duration change can produce a false extension notice

STR-44, STR-9, STR-11 and BUG-405  
web/lib/live.ts:199–217, 227–245, 379–389  
api/app/auctions/live.py:48–70  
api/app/auctions/lifecycle.py:210–246

Severity: medium  
Category: prd  
Breaks: BUG-391 requires the notice to appear “without showing the extension on a lot that has not extended.” REQ-4 AC1 defines when a bid extends the deadline.  
Chance: occasional. A seller lengthens an unbid auction and an ordinary first bid follows while an observer misses the seller-edit update.  
Proof: read. A complete response can contain `extended: false`, a later deadline and an increased count. The client infers an extension from the latter two values and can retain it through the existing extended state. The first-bid refresh still reaches this calculation.  
Flow: works. The operative deadline and bidding decision remain correct.  
Live with it: no (MISLED). The observer can receive a false explanation for the changed deadline.  
When: release

Honor the recorded extension state supplied by authoritative complete reads while retaining compatibility with older responses and genuine immediate extensions.

### 7. BUG-408 — Watch changes remain stale in another tab using the same session

STR-44, STR-13, STR-32 and BUG-405  
web/lib/live.ts:26–48, 141–172  
web/components/watch-toggle.tsx:40–54  
web/components/catalog/gallery.tsx:118–131, 192–212

Severity: medium  
Category: prd  
Breaks: REQ-7 AC1 says “Watchlist and other views reflect the same saved state.”  
Chance: occasional. A member changes the saved state while another tab using the same session remains open.  
Proof: read. The initiating tab refreshes its router. The other tab retains the same session token, and complete public card updates preserve the original watching value and Watchlist membership.  
Flow: broken. The second tab silently displays obsolete saved state. There is no simple workaround for the undetected discrepancy.  
Live with it: no (MISLED). A member can believe a removed lot remains saved or a newly saved lot is absent.  
When: release

Reconcile saved state within an unchanged authenticated session while retaining the protection against adopting a different session’s privileges.

### 8. BUG-410 — Watchlist links can announce an obsolete live state

STR-44 and BUG-405  
web/components/catalog/gallery.tsx:93–96, 109–131  
web/components/catalog/catalog.css:513–520  
web/lib/live.ts:89–91, 150–172  
api/app/auctions/live.py:40–48

Severity: medium  
Category: prd  
Breaks: REQ-4 AC3 requires “Bidding ended. Result pending.” REQ-5 AC2 requires interrupted views to identify the price as last known.  
Chance: occasional. A member navigates Watchlist links using assistive technology during an interruption or while settlement is pending.  
Proof: read. The visible summary derives the reconnecting and pending states. The accessible View link separately uses the raw database status and price. An interrupted view retains the old snapshot, and an unsettled auction can still have database status `live`.  
Flow: works. The correct lot opens, and the adjacent summary contains the appropriate qualification. The link can announce conflicting information.  
Live with it: no (MISLED). A member navigating by links can hear that bidding remains live or that an old price is current.  
When: release

Use the same status and price qualification for the accessible link and visible summary. Check interrupted, pending, recovered and settled states.

### 9. BUG-395 — Rollback responses lose inline registration feedback

STR-43  
web/components/account/registration-form.tsx:42–51  
docs/spec.md:262

Severity: medium  
Category: prd  
Breaks: BUG-394 requires inline errors and invalid field styling. The spec requires compatibility with previous-release endpoints.  
Chance: occasional. An invitation page remains open while the API rolls back to the previous release.  
Proof: read. The form recognizes field dictionaries and the specific display-name conflict. The older string-valued 422 response reaches the general alert without identifying the affected input.  
Flow: works. The invitee can correct the preserved values and resubmit.  
Live with it: no (PRD). Known validation failures lose the required field-level feedback.  
When: release

### 10. BUG-396 — A competing bid can suppress the accepted-increase wording

STR-45  
web/components/auction/bid-form.tsx:241–245

Severity: medium  
Category: visual  
Breaks: BUG-390 requires the approved maximum-increase acceptance message with the actual price.  
Chance: occasional. A competing bid moves the price immediately before a still-leading member confirms an increase.  
Proof: seen. STR-45 QA observed the ordinary acceptance heading on the phone. The classification compares the accepted price with the earlier review price.  
Flow: works. The accepted maximum, actual price and receipt remain correct.  
Live with it: no (MOCKUP). The bidder loses the explanation associated with the accepted increase.  
When: release

### 11. BUG-397 — A later bid replaces the original increase explanation

STR-45  
web/components/auction/bid-outcome.tsx:95–114, 163–168

Severity: medium  
Category: visual  
Breaks: BUG-390 requires the approved accepted-increase explanation and unchanged-price information.  
Chance: occasional. Another bid arrives while the original increase receipt remains open.  
Proof: seen. STR-45 QA captured the change at 390 CSS pixels. The subsequent standing branch changes the heading and suppresses the original increase explanation.  
Flow: works. The original receipt figures and current standing remain available.  
Live with it: no (MOCKUP). The member loses the explanation of what the original increase did to the price.  
When: release

### 12. BUG-398 — The reviewed maximum has the wrong font weight

STR-45  
web/components/auction/bid-review.tsx:85  
docs/mockup.html, #lamp-raise-review

Severity: medium  
Category: visual  
Breaks: The approved increase review uses regular weight for the new private maximum.  
Chance: normal. A leading bidder reviews a maximum increase under REQ-3 AC4.  
Proof: seen. STR-45 QA measured weight 700 in the application and 400 in the mockup at both widths.  
Flow: works, looks different. The amount is readable and confirmation retains the reviewed value.  
Live with it: no (MOCKUP). The typography differs from the approved review.  
When: release

### 13. BUG-400 — Card countdowns can follow an incorrect device clock

STR-44  
web/components/catalog/gallery.tsx:34–55  
web/lib/live.ts:161–170

Severity: medium  
Category: prd  
Breaks: STR-44 requires cards to reflect the extended deadline and recorded close without settling early.  
Chance: occasional. A viewer’s device clock runs ahead of the authoritative clock.  
Proof: seen. STR-44 QA observed a Watchlist card displaying Checking deadline while the detail view continued counting down. The card calculation uses the device clock.  
Flow: broken. The shopper cannot determine the correct remaining time from that card. There is no reliable correction within the card.  
Live with it: no (MISLED). The card suggests an active bidding window has already reached its deadline.  
When: release

### 14. BUG-401 — Opening a closed lot in another tab loses Back to My bids

STR-44  
web/components/auction/my-bids-list.tsx:109–116  
docs/mockup.html, #hasselblad-closed

Severity: medium  
Category: visual  
Breaks: BUG-392 requires “Back to My bids” when entering a closed lot from that list.  
Chance: occasional. A bidder uses modified navigation to open the result in another tab.  
Proof: seen. STR-44 QA reproduced the canonical URL without the return action at both widths. Modified navigation bypasses the `onNavigate` callback.  
Flow: works, looks different. My bids remains reachable through the normal navigation.  
Live with it: no (MOCKUP). This entry path loses the approved return action.  
When: release

### 15. BUG-403 — The extension notice omits the combined outbid wording

STR-44  
web/components/auction/live-status.tsx:284–295  
docs/mockup.html, #observer-extended

Severity: low  
Category: visual  
Breaks: The approved notice reads “Bidding extended · You’re outbid.”  
Chance: normal. An outbid bidder opens an extended auction under REQ-4 AC1.  
Proof: seen. STR-44 QA observed the extension notice and the correct position separately on direct entry and reload at both widths.  
Flow: works, looks different. Both pieces of information remain visible.  
Live with it: no (MOCKUP). The combined approved wording is absent.  
When: release

### 16. BUG-404 — Preview changes position during phone scrolling

STR-46  
web/components/sell/draft-form.tsx:26–48  
web/components/sell/form.module.css:93–95

Severity: medium  
Category: visual  
Breaks: STR-46 requires ordinary page scrolling. The approved Sell form places Preview listing after Scheduled start.  
Chance: normal. A seller scrolls the 390 × 844 form under REQ-2 AC1.  
Proof: seen. Independent STR-46 re-review and QA documented Preview moving between Starting price and Duration and returning to its later position during scrolling.  
Flow: works, looks different. The controls, errors and Preview action remain reachable and unobscured.  
Live with it: no (MOCKUP). The action changes its visual order as the seller scrolls.  
When: release

### 17. BUG-213 — Licensed verifier acquisition still needs publication verification

STR-48  
web/components/verify/result-checks.tsx:249–258  
tools/verifier/LICENSE:1–24  
stories/BUG-213.md:10–18

Severity: medium  
Category: prd  
Breaks: REQ-10 AC5 requires “A separate open-source verifier.” BUG-213 requires obtaining the source under the founder-approved license and running the documented offline command.  
Chance: normal. An auditor follows the source ZIP while public main still contains the earlier revision observed by QA.  
Proof: seen. STR-48 QA downloaded public revision 15ed1f5 and successfully ran the documented verifier. That archive lacked the license notice. Independent batch QA confirmed the same outstanding publication condition. The candidate includes the approved scoped MIT notice.  
Flow: broken. Licensed acquisition from the observed public archive was incomplete. No alternative licensed public source was verified.  
Live with it: no (PRD). Auditors need the approved license with the obtainable verifier source.  
When: release

Keep BUG-213 open as STR-48 explicitly requires. After publication, verify that the linked archive contains the scoped notice and that its documented command runs on the downloaded public log. This review made no external request.

## Later findings

### 18. BUG-402 — The automated update timer starts after the fixture exits

STR-44  
web/e2e/final-check-auction-views/live.spec.ts:35–49, 65–83

Severity: medium  
Category: test  
Breaks: REQ-5 AC1 specifies “within one second of a committed change.”  
Chance: normal. The synchronous fixture finishes before the browser assertion starts its timeout.  
Proof: read. Time between the committed database change and fixture completion is excluded from the automated limit. Independent STR-44 QA separately measured 132 ms for the ordinary bid, 157 ms for extension and 38 ms for settlement.  
Flow: works. The regression verifies updated values on the original open pages.  
Live with it: yes (TEST COVERAGE). A slow update before fixture completion could escape the automated timing assertion.  
When: later

### 19. BUG-409 — The seasonal Won fixture can exhaust its inbox buffer

BUG-405 and STR-44  
web/e2e/checkout.spec.ts:357–368

Severity: medium  
Category: test  
Breaks: The seasonal Won cases must verify that the notification opens the correct Pacific order at both widths.  
Chance: occasional. The accumulated shared local inbox exceeds the subprocess output buffer.  
Proof: seen. The BUG-405 build recorded ENOBUFS in both seasonal cases during one run. The unchanged cases passed in the clean full run. The supplied evidence does not establish repeated CI failure.  
Flow: works. The failure occurs in the test fixture before its notification assertions.  
Live with it: yes (TEST COVERAGE). Excessive local fixture output can interrupt the two checks.  
When: later

The two later findings address separate regression weaknesses. Together they do not establish an application failure or a repeatedly failing CI check.

## Earlier findings verified fixed

The following dispositions record the original problems and the evidence that resolves them. Their earlier timing classifications are retained.

### BUG-386 — Incorrect signed-in sample-record prompt

STR-43 and STR-49  
web/lib/example.ts:5–20  
web/app/page.tsx:3–5

Severity: medium  
Category: prd  
Breaks: BUG-386 records a signed-in member being told to sign in.  
Chance: normal. A signed-in member without a sample record opened home.  
Proof: read. The typed helper distinguishes the authenticated 404 from signed-out responses. STR-49 subsequently superseded the home sample panel with Browse. Independent QA verified both the new entry and the missing-record response.  
Flow: works. The approved home now opens the correct catalog.  
Live with it: no (MISLED). The original prompt incorrectly described the member’s session.  
When: release, fixed

### BUG-394 — Simultaneous sign-up validation

STR-43  
web/components/account/registration-form.tsx:35–93  
api/app/accounts/registration.py:67–110

Severity: high  
Category: visual  
Breaks: BUG-394 requires all applicable inline errors and invalid field styling together.  
Chance: normal. An invitee submits several invalid fields under REQ-1 AC2.  
Proof: seen. Independent QA verified four simultaneous errors, their input associations, partial correction and successful registration. STR-49 QA repeated the correction flow.  
Flow: works, looks different in the original finding. The repaired form displays the required feedback.  
Live with it: no (MOCKUP). Required field messages were previously missing.  
When: now, fixed

### Taken display name was omitted alongside other errors

STR-43  
api/app/accounts/registration.py:101–110

Severity: medium  
Category: prd  
Breaks: BUG-394 requires all applicable validation errors together.  
Chance: normal. An invitee supplies an occupied display name and another invalid field.  
Proof: read. Corrective regression 15927a5 precedes 3639149. Registration checks the normalized name following invitation validation and retains insert-time uniqueness enforcement.  
Flow: works. The repaired form supplies the simultaneous errors.  
Live with it: no (PRD). The earlier implementation omitted an applicable validation failure.  
When: now, fixed during the original repair

### BUG-194 — Open catalog cards retained their initial auction values

STR-44  
web/lib/live.ts:143–181  
web/components/catalog/gallery.tsx:75–115

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 requires consistent current price, count and deadline across open views.  
Chance: normal. Another bidder changes the auction while a shopper watches an open card.  
Proof: seen. Independent QA verified ordinary bids, extensions, reconnect and recorded settlement across Browse, Featured, Watchlist and detail.  
Flow: works. The repaired ordinary update path displays current auction values.  
Live with it: no (PRD). The original cards retained obsolete values.  
When: release, fixed for the recorded ordinary cases

The separate cancellation, filter, countdown and accessibility cases remain recorded above.

### BUG-391 — Fresh entry lost the recorded extension

STR-44  
api/app/auctions/live.py:48–70  
web/components/auction/live-status.tsx:284–295

Severity: high  
Category: visual  
Breaks: BUG-391 requires Bidding extended on direct entry and reload while the recorded extension applies.  
Chance: normal. A viewer opens an already extended auction.  
Proof: seen. Independent QA verified both entry paths. The API checks the recorded extension against the current deadline.  
Flow: works, looks different in the original finding. The repaired view retains the notice.  
Live with it: no (MOCKUP). The required notice was previously missing.  
When: now, fixed

### BUG-392 — Closed-lot navigation lost the ordinary My bids return

STR-44  
web/components/auction/my-bids-list.tsx:109–115  
web/components/auction/result.tsx:67

Severity: high  
Category: visual  
Breaks: BUG-392 requires the Back to My bids action for a closed lot entered from that list.  
Chance: normal. A bidder follows the ordinary closed-lot link.  
Proof: seen. Independent QA verified the return action and the separate Browse entry behavior.  
Flow: works, looks different in the original finding. Ordinary navigation now preserves the return context.  
Live with it: no (MOCKUP). The original action was missing.  
When: now, fixed

BUG-401 separately covers modified navigation.

### STR-44 Watch locator and scheduler corrections

STR-44 and STR-26  
web/e2e/final-check-auction-views/live.spec.ts:112  
web/playwright.config.ts:13, 25–35

Severity: medium  
Category: test  
Breaks: AGENTS.md requires exact restoration of rejected locked-test edits. The auction-view regression must retain its Watch assertion and deterministic Featured selection.  
Chance: normal. The launcher checks the history and the browser project runs with the other catalog readers and publishers.  
Proof: read. The launcher verified e3b0a8e, d3640ad and 64875b3. The subsequent approved locator correction preserves the exact unpressed value. The fixture relocation and single-worker scheduling prevent competing Featured publications.  
Flow: works. The current layout retains the regression and its required ordering.  
Live with it: no (TEST LOCK). The previous invalid changes required restoration before review could pass.  
When: now, fixed

### BUG-387 — Valid grouped USD bid amounts were refused

STR-45  
web/components/auction/bid-form.tsx:46–50, 128, 142

Severity: high  
Category: core-flow  
Breaks: BUG-387 requires accepting valid USD amounts with a dollar sign, grouping commas or both.  
Chance: normal. A bidder enters a formatted maximum such as `$4,400.00`.  
Proof: seen. Earlier QA reproduced rejection of valid formatted values and successful plain-digit entry. STR-45 QA verified the repaired normalization while retaining the currency, precision and amount restrictions.  
Flow: broken in the original finding. Plain-digit entry provided an effective workaround. The repaired field accepts the approved formats.  
Workaround: Retype the amount using plain digits and a decimal point if needed. Tried in the original QA.  
Live with it: no (PRD). Valid maximums were incorrectly refused.  
When: now, fixed

### BUG-390 — Missing leader-increase explanation

STR-45  
web/components/auction/bid-review.tsx:67–100  
web/components/auction/bid-outcome.tsx:89–168

Severity: high  
Category: visual  
Breaks: BUG-390 requires the approved review and acceptance explanation for an increased leading maximum.  
Chance: normal. A leading bidder increases a maximum under REQ-3 AC4.  
Proof: seen. Independent QA verified ordinary leader increases, the accepted unchanged price and extension cues.  
Flow: works, looks different in the original finding. The normal increase explanation is present.  
Live with it: no (MOCKUP). Required wording was originally absent.  
When: now, fixed

BUG-396 and BUG-397 retain the separate competing-bid cases.

### BUG-389 and intermediate Preview overlap — Phone Sell layout

STR-46  
web/components/sell/draft-form.tsx:26–59  
web/components/sell/form.module.css:80–101

Severity: high  
Category: visual  
Breaks: BUG-389 requires ordinary page scrolling to reach every Sell control, validation error and Preview action.  
Chance: normal. A seller completes or corrects the phone form under REQ-2 AC1.  
Proof: seen. Independent QA verified removal of the clipped inner scrolling area. The corrective regression and phone grid reserve space for Preview and prevent it covering inputs and errors.  
Flow: works, looks different in the earlier findings. The repaired layout keeps fields, feedback and Preview reachable and unobscured.  
Live with it: no (COVERED). The earlier layouts clipped or covered required form content.  
When: now, fixed

BUG-404 concerns remaining movement during scrolling.

### BUG-267 — Issuer deletion revoked valid invitations

STR-47  
api/alembic/versions/0006_final_check_invite.py:13–38

Severity: medium  
Category: core-flow  
Breaks: BUG-267 requires an issued invitation to remain usable until its original expiry after issuer deletion.  
Chance: occasional. An administrator is erased while an unused invitation remains valid.  
Proof: seen. Independent STR-47 QA exercised issuer deletion, remaining invitation use and a populated downgrade and re-upgrade. The new foreign key detaches the issuer reference.  
Flow: broken in the original finding. The old invitation failed after issuer deletion. The repaired schema preserves it.  
Workaround: Request a replacement from another administrator. Recorded in BUG-267.  
Live with it: no (PRD). An originally valid invitation could become unusable before expiry.  
When: release, fixed

### BUG-393 — Administrator audit lacked the public cancellation link

STR-47  
api/app/admin/audit.py:54–58, 87–92  
web/components/admin/audit-list.tsx:11–16, 32–41

Severity: high  
Category: visual  
Breaks: BUG-393 requires the administrator to reach the corresponding public cancellation record.  
Chance: normal. An administrator examines an applicable listing removal.  
Proof: seen. Independent QA verified the correct auction UUID, unchanged invitation rows and the public cancellation destination without revealing the private reason.  
Flow: works, looks different in the original finding. The audit entry now supplies the applicable navigation.  
Live with it: no (MOCKUP). The approved control was previously absent.  
When: now, fixed

### STR-47 scheduler registration

STR-47 and STR-26  
web/playwright.config.ts:13 in 748ad27  
web/e2e/final-check-admin-audit/admin-cancellation.spec.ts:1

Severity: medium  
Category: test  
Breaks: AGENTS.md requires restoration of an invalid locked scheduler edit.  
Chance: normal. The launcher checks the original registration change.  
Proof: read. The launcher verified restoration 97849d4. The unchanged browser fixture subsequently moved under the existing publishing selection.  
Flow: works. The final layout keeps the administrator removal regression.  
Live with it: no (TEST LOCK). The rejected registration required exact restoration.  
When: now, fixed

### BUG-388 — Located receipts lacked View lot

STR-48  
web/components/verify/receipt-lookup.tsx:101–112

Severity: high  
Category: visual  
Breaks: BUG-388 requires View lot in the common located-receipt presentation.  
Chance: normal. A member opens a located receipt under REQ-10 AC6.  
Proof: seen. Independent QA verified all four affected entry contexts, the actual matched lot destination and absence of an unrelated action for invalid lookups.  
Flow: works, looks different in the original finding. The repaired presentation supplies the appropriate action.  
Live with it: no (MOCKUP). The original receipt lacked the required navigation.  
When: now, fixed

### BUG-405 — Mixed listing identity and edited price

STR-44 and BUG-405  
web/lib/live.ts:150–159  
web/components/auction/live-status.tsx:101–124

Severity: critical  
Category: core-flow  
Breaks: BUG-405 requires “The public card fields and accessible labels agree with the current lot and price within the approved window.”  
Chance: normal. A seller edits an unbid lot under REQ-2 AC3.  
Proof: read. The original callback could replace the price while retaining the initial title. The repaired complete update replaces the current title, category and public price together. Independent BUG-405 QA measured all four views updating within 106 ms and 148 ms, with Watchlist recovery within 213 ms and 258 ms.  
Flow: broken in the original finding. The silently stale identity gave the shopper no simple workaround. The repaired path passed independent QA.  
Live with it: no (MISLED). The original display could associate a changed item with a different description and price.  
When: now, fixed

### BUG-405 follow-up — First bid overtaking a seller edit

BUG-405 and STR-44  
web/lib/live.ts:379–391  
web/e2e/final-check-auction-views/first-bid-edit.spec.ts:1–77

Severity: medium  
Category: core-flow  
Breaks: BUG-405 requires consistent current listing identity, price and accessible labels.  
Chance: occasional. A first bid replaces the undelivered seller-edit snapshot.  
Proof: read. The original fast update could apply the new bid values to the previous description. The follow-up requests the complete listing on a zero-to-positive bid-count transition. The regression supplies the combined first-bid snapshot, and QA verified the result at both widths.  
Flow: broken in the original repair. An undetected stale identity provided no simple workaround. The repaired transition obtains authoritative data.  
Live with it: no (MISLED). This was a remaining cause of the stale-title failure.  
When: now, fixed

### BUG-405 follow-up — Long-title phone regression

BUG-405 and STR-32  
web/e2e/catalog.spec.ts:245–266

Severity: medium  
Category: test  
Breaks: BUG-405 requires preserving the long-title layout and regression coverage.  
Chance: occasional. The first authoritative live response could replace the injected long title before measurement.  
Proof: read. The corrected fixture supplies the same title to both responses and waits for the live response. Independent QA also exercised a genuine 80-character seller edit and opened a neighboring card by coordinates.  
Flow: works. The corrected regression measures the intended layout.  
Live with it: no (TEST COVERAGE). A passing result could previously measure the shorter seeded title.  
When: now, fixed

## Batch checks

### Tests-first history

| Story | Initial tests | Implementation | Corrective tests before implementation |
| --- | --- | --- | --- |
| STR-43 | 08aefa2 | 90b1143 | 15927a5 before 3639149 |
| STR-44 | a316d9d | e469c03 | Separate locator, fixture and scheduler corrections |
| STR-45 | 83f1546 | 907e7a3 | None required |
| STR-46 | 6565dbf | e8d109b | 1fbb597 before 0b79ccc |
| STR-47 | 33ddd05 | da15446 | f748d14 before 36cf265 |
| STR-48 | a43b5de | 8c16b79 | Separate verifier fixture cleanup |
| BUG-405 | 3b7dfb3 | 5434970 | 7f070f5 before 82b5bf9 |
| STR-49 | d7b29d7 | f4a5931 | 2c21bbd reviewed separately above |

Every initial tests commit precedes its implementation. The corrective regression commits precede the corresponding application repairs.

### Story interactions and architecture

STR-49 supersedes the former STR-43 home presentation through the approved REQ-6 AC5 change. The application uses the existing Browse route and its normal navigation, filters and session behavior. There is no second catalog implementation.

The typed example retains its separate signed-out, missing-record and owner results. The API filters by the authenticated owner before resolving an optional record ID. The existing web rewrite and direct API preserve the same access boundary.

The live catalog shares its card and subscription implementation across Browse, Featured and Watchlist. The server retains auction decisions. Public socket messages remain restricted to price, bid count and deadline. The complete read supplies the additional public listing state.

I found no additional duplicated auction decision logic, exposed secret, debug facility, cross-account authorization failure or violation of the selected architecture tier in the changed application paths.

### Data changes and compatibility

Migration 0006 follows 0005_payment_event_order and agrees with the ORM foreign key. The upgrade makes the issuer nullable and uses SET NULL on deletion.

The downgrade creates an anonymous, login-less issuer only when detached invitations require one. It avoids the UUID reserved for first-admin enrollment. A subsequent upgrade can retain the synthetic issuer row. Invitations already deleted by the previous cascading schema cannot be recovered by this migration.

Registration retains invitation token validation, expiry, prior-use enforcement, invitation-address matching and insert-time uniqueness checks. BUG-395 records the separate previous-release response compatibility issue.

Administrator audit enrichment retains administrator authorization and the six-field default response. The linked response uses the distinct auction UUID. The public destination retains generic cancellation wording and sealed bid data.

The standalone verifier notice identifies the approved source files. The verifier implementation and evidence rules remain unchanged. BUG-213 preserves the external publication check.

### Protected files and bug records

No protected kit file, rule file, agent configuration, workflow, release configuration, listed check script or `Full tests on:` setting changed in the batch.

The new BUG-386 through BUG-411 records contain their `When:` lines. BUG-402 and BUG-409 were introduced with their original later dispositions.

I found no existing bug losing its `When:` line, changing it to later, gaining founder words or receiving an unsupported fixed status. The recorded closures have corresponding implementation changes and independent verification.

The batch does not add the instruction to re-rate every open bug. I checked the newly filed open findings against the defect guide and project severity rules. None requires an additional critical or high rating.

The existing BUG-213 remains open pending publication verification. Its earlier record predates the new-bug `When:` requirement in this batch.

### Independent verification evidence

The supplied STR-49 build report records 724 passing checks, comprising 356 Python tests, 15 Node tests and 353 Chromium tests. It also records a timeout in an unchanged catalog Watch case, followed by successful isolated repetitions and a passing full rerun.

The supplied STR-49 QA report records 24 passing focused checks. Its independent walkthroughs verified the six session and viewport combinations, owner-with-record entry, signed-out denial, cross-account 404 responses, registration correction and the confirmation resend destination.

The latest BUG-405 QA report records 731 passing checks across its ordinary regression gate, independent walkthroughs and focused repetitions. It verified the seller-edit and first-bid repairs, scheduler selection and previously rejected scheduler restorations.

The earlier independent reports cover registration, bidding, auction cards, phone selling, invitation migration, administrator audit, receipt navigation and verifier acquisition.

These are results from the supplied reports. This batch review used static inspection only. The passing application checks do not resolve the invalid locked-test change.

## Notes

- STR-43 and STR-47 interact in fixture cleanup. api/tests/test_final_check_registration_feedback.py:86–105 and api/tests/test_join.py:38–50 delete fixture users and can leave detached synthetic invitations after migration 0006. Explicit cleanup of the owned invitation rows would satisfy guides/tests.md rule 4.
- STR-43’s simultaneous validation matrix cites REQ-1 AC1. The corresponding validation messages are in REQ-1 AC2.
- The additional regression commits for STR-43, STR-46, STR-47 and BUG-405 cover independently reviewed corrections and precede their implementations.
- The build reports explain the additional paths outside individual story file lists, including response mapping, header forwarding, generated-client ownership, fixture isolation, README changes and the test-only esbuild dependency.
- The trusted documentation snapshot contains the PRD, spec and mockup. It contains no additional design or feature files.
- The supplied diff and project files were inspected read-only. No browser, server, installation, test command or external verification ran during this review.
- The launcher will save this report to the requested report path.
