role: batch-review
story: lotline-run2-launch
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-25T20:25:58Z
finished: 2026-12-25T20:40:33Z
exit: 0
tokens: input=10068434 cached=9747388 cache_write=0 output=28108
turns: 1
cost_usd: 7.59
verdict: changes
commits:
tests:
screenshots:
---

## Batch review

Changes required. The review covered STR-27, BUG-83, their independent reviews and QA, the supplied batch diff and all 243 open bugs in the trusted stories.

The proposed ratings include one additional critical data defect, one additional high PRD defect and 26 high visual defects. The latter include all nine cases Allan identified. The six previously accepted defects retain their recorded labels and separate before-release decisions.

The launch evidence also needs stronger checks for browser-origin continuity, the highest valid bid, restart cutoff behavior and complete workload evidence. Both locked-test changes are valid.

The local evidence supports the repaired walkthroughs, repeated isolated load results and ordinary first-administrator enrollment. The release remains on HOLD pending the outstanding proofs and founder decisions.

This was a read-only review. I inspected existing captures, reports and source files. I ran no tests, started no services and took no screenshots. No bug files or application files were changed. The ratings below are recommendations for Allan’s disposition.

## 1. Blocking nonvisual findings

### fix — BUG-266 — STR-23, STR-27

Severity: critical
Category: data

Current rating — medium prd.

Evidence — stories/BUG-266.md:3, api/alembic/versions/0005_payment_event_order.py:21–22, api/app/payments/reconciliation.py:194–217 and 235–243.

A timely verified payment can be committed before its Checkout session is known. Downgrading the schema discards its saved order reference. After upgrading again, the reconciliation worker needs the missing association or both provider references. Replaying the event encounters the existing event ID and returns without repairing the association.

A confirmed payment can consequently remain unresolved and its order incorrectly Unpaid. The recorded payment association cannot be recovered by the ordinary retry path. This meets the guide’s critical data-loss criterion.

The documented compatible binary rollback avoids this operation. Retain that procedure and protect populated downgrades against discarding unresolved payment associations. Add an isolated round-trip regression with an outstanding verified payment before allowing the downgrade.

### fix — BUG-255 — STR-8, STR-26, STR-27

Severity: high
Category: prd

Current rating — medium prd.

Evidence — stories/BUG-255.md:3, api/app/listings/drafts.py:192–214 and 238–248, api/app/accounts/deletion.py:85–121, docs/prd.md:163.

Replacing a gallery deletes the old photo rows and allocates new object keys. Account erasure subsequently enumerates only the surviving photo rows. Previously uploaded private originals and previews can survive completed erasure with no remaining account association for the normal cleanup worker to follow.

This breaks REQ-14 AC7 on an ordinary draft-edit and deletion path. The member has no effective recovery procedure. The evidence establishes incomplete erasure, without demonstrating unauthorized access to the retained objects.

Queue cleanup of replaced private assets transactionally, retain enough information to retry it and verify replacement followed by account deletion against isolated storage. Preserve released public assets.

## 2. Batch integration and proof findings

### fix — STR-27, STR-11, BUG-282 — Routed deployment rehearsal changes browser origin

Severity: medium
Category: test

Evidence — load/handoff.py:73–79, 169–174, 185–198 and 215–244, api/app/dependencies.py:81, api/app/routers/live.py:69.

The rehearsal exposes a stable routed web address but configures each application generation with its direct address. The socket and bid clients then supply the direct generation’s Origin. A browser visiting the routed address would supply the routed Origin throughout the switch.

The existing checks can pass while a real browser encounters refused authenticated writes or reconnects. A successful Browse HTTP response also does not establish that its fixture content rendered.

Configure one canonical browser origin across both generations. Verify a known listing, authenticated submission and socket catch-up through the same browser-facing address before and after handoff and rollback.

### fix — STR-27, STR-10, BUG-156, BUG-276, BUG-281 — Rush and load evidence can establish less than the published result

Severity: medium
Category: test

Evidence — api/tests/test_bid_races.py:30–32, tests/proofs/test_local.py:151–197 and 203–236, load/proof.py:114–139, docs/proofs/record.json:11–22.

The new settlement assertions establish that the greatest stored accepted bid wins. They still derive the expected winner from accepted rows. An erroneous refusal of the greatest valid submitted maximum can escape that comparison. The workload’s greatest submitted maximum is 110,000 cents.

The decision check also permits a rush with very few accepted bids and does not validate the recorded winner, price or successful CSRF setup count. Its load checks omit viewer catch-up, dropped iterations and observed replica counts.

Keep the existing concurrency and timing assertions. Independently establish valid submitted maxima, assert the resulting winner and price, and validate the complete recorded workload before clearing these proof rows.

### fix — STR-27, STR-12, STR-17, BUG-212, BUG-283 — Published proof status exceeds the repeatable coverage

Severity: medium
Category: test

Evidence — docs/proofs/record.json:3–7, load/restart.py:35–106, web/e2e/verify-closed.spec.ts:69–75, api/tests/test_closed_export.py:57–94, docs/prd.md:188 and 192.

The process restart rehearsal checks a stored outcome and notifications but does not submit bids during the outage and after restart. Separately controlled cutoff tests cannot establish that the real combined rehearsal exercised those requests.

The browser tamper regression substitutes evidence in the response. Earlier QA separately demonstrated an inconsistent database fixture, but the committed proof does not reproduce the full database-to-export-to-browser comparison.

Keep the affected proof statuses partial until the published commands exercise those cases. Retain the successful individual observations.

### fix — BUG-83, BUG-45, STR-4, STR-27 — First administrator invitation can become undeliverable

Severity: medium
Category: deploy

Evidence — api/app/admin/enroll.py:40–59, api/app/notify/messages.py:54–68, api/app/notify/jobs.py:85–92, README.md:164–172, docs/runbooks/launch.md:7.

If account-token configuration rotates before dispatch, the worker can cancel an invitation whose reconstructed token no longer matches. Enrollment still sees the unexpired invitation and refuses another attempt. On a fresh installation there is no administrator available to use the ordinary reissue procedure.

Workaround: Keep the approved mailbox and signing configuration stable through delivery. If delivery has conclusively been cancelled, wait for the seven-day invitation expiry and rerun operator enrollment.

Support an audited recovery for conclusively cancelled first-administrator invitations. Preserve the restriction against duplicate issuance when delivery is uncertain. Update the launch runbook to include the explicit second invocation and audit verification documented in the README.

The deploy severity range in pod.config permits this medium rating. BUG-83 remains locally verified for the ordinary path.

### fix — STR-27, STR-16, STR-17, BUG-204 — Walkthrough repeats an unapproved auction writer

Severity: medium
Category: prd

Evidence — load/walkthrough.py:78–92, rules/fastapi.md:7–8, docs/spec.md:201.

The walkthrough creates an auction row directly and separately constructs its opening event. This extends the existing fixture exception beyond the approved auction writers. Consequently the proof can establish behavior for opening records produced differently from the application’s approved publication transition.

Use the authorized publication lifecycle for fixture creation, with controlled fixture inputs for the approved timeline. Preserve the Porsche and Leica outcomes and verification evidence.

## 3. Previously accepted defects — founder decisions before release

All six retain their original labels under stories/STR-27.md:54–61 and decision msg_84842d1347b2. Acceptance applies to this batch. Each requires an explicit disposition before release.

### founder — BUG-160 — STR-9, STR-10

Severity: critical
Category: data

stories/BUG-160.md:3. A bidder can become bound after a material seller edit without freshly reviewing the changed terms. Preserve the requirement for a fresh review before a binding submission.

### founder — BUG-186 — STR-14

Severity: critical
Category: security

stories/BUG-186.md:3. Rapid session changes can mix private My bids results across accounts. Require verified account isolation before release.

### founder — BUG-250 — STR-24

Severity: critical
Category: security

stories/BUG-250.md:3. Seller feedback wording can identify the buyer associated with a lot. Preserve the buyer anonymity requirement.

### founder — BUG-261 — STR-26

Severity: critical
Category: data

stories/BUG-261.md:3. Account erasure can delete ordinary rating text that should remain. Require preservation of unrelated feedback.

### founder — BUG-263 — STR-26

Severity: critical
Category: data

stories/BUG-263.md:3. Account erasure can remove a moderation reason about another person on the same lot. Preserve that independent record.

### founder — BUG-272 — STR-27

Severity: high
Category: deploy

stories/BUG-272.md:3 and .pod/reports/STR-27-ci-20261225T181015Z.md. Hosted bid-race setup has repeatedly returned HTTP 503 during CSRF setup, including the first attempt at 7b35c9f. Retry passed. The cause remains unresolved.

Preserve all authenticated setup, concurrency, timing and acceptance assertions. Require a disposition against the exact release candidate. The recorded failures preceded bid submission. A bid-submission 503 remains a separate critical escalation.

## 4. Complete visual re-rating

All 68 open visual bugs are listed below. Each BUG identifier refers to its trusted stories/BUG-<number>.md:3 rating and the evidence in that story. The named STR identifies the relevant product story or comparison surface.

The first screenshot in each pair is the app. The second is the mockup. The following directory prefixes expand to the existing absolute file paths.

- STR-<n>/ = /Users/jay/orca/workspaces/auctions-codex-run2/story-STR-<n>/.pod/screenshots/STR-<n>/
- BUG-142/ = /Users/jay/orca/workspaces/auctions-codex-run2/story-BUG-142/.pod/screenshots/BUG-142/
- prd/ = /Users/jay/orca/workspaces/pod-test/auctions-codex-run2/.pod/screenshots/prd/
- M/ = /private/tmp/lotline-run2-marketplace-qa.19c2JF/.pod/screenshots/lotline-run2-marketplace/
- B/ = /private/tmp/lotline-run2-bidding-qa.19iwtC/.pod/screenshots/lotline-run2-bidding/
- P/ = /private/tmp/lotline-run2-payments-final-qa.qGsGwq/.pod/screenshots/lotline-run2-payments/

The named widths refer to the captured CSS viewport. Some mockup screenshots contain only the relevant section. All listed files were located. Where a still image cannot establish a keyboard transition or announcement, the missing evidence is identified separately.

### 4.1. High visual findings identified by Allan

### fix — BUG-110 — STR-8 — medium → high

Severity: high
Category: visual

The sticky Preview action covers the starting-price label on the 390-pixel listing form. The mockup separates those parts. Guide condition 1 applies even though scrolling can expose the label.

App — M/06-sell-form-390.png
Mockup — M/mockup-sell-390.png

### fix — BUG-124 — STR-13 — low → high

Severity: high
Category: visual

The featured Browse card omits its watch heart. Watching through another catalog card remains available. The missing featured control meets condition 5.

App — STR-13/qa-browse-default-390.png
Mockup — STR-13/qa-mockup-browse-390.png

### fix — BUG-125 — STR-13 — low → high

Severity: high
Category: visual

The filled Watchlist card omits the explicit View action. The linked card provides navigation, but the drawn action itself is missing. Condition 5 applies.

App — STR-13/qa-watchlist-filled-390.png
Mockup — STR-13/qa-mockup-watchlist-filled-390.png

### fix — BUG-162 — STR-10 — low → high

Severity: high
Category: visual

The successful bid panel lacks the mockup’s Copy receipt control. Receipt lookup elsewhere does not restore this action to the acceptance panel. Condition 5 applies.

App — STR-10/qa-rush-recheck-bid-leading-390.png
Mockup — STR-10/qa-rush-recheck-mockup-bid-leading-390.png

### fix — BUG-178 — STR-12 — low → high

Severity: high
Category: visual

The pending-close panel substitutes View public result for the disabled Confirm bid control. Condition 5 applies. Preserve the firm cutoff and the useful result navigation.

App — STR-12/qa-recheck-pending-close-390.png
Mockup — STR-12/qa-recheck-mock-pending-close-390.png

### fix — BUG-185 — STR-14, STR-26 — low → high

Severity: high
Category: visual

Pending-deletion tracking uses an ordinary lot page without the drawn disabled Place bid and Raise maximum controls. Later evidence shows the return link, but the disabled controls remain absent. Condition 5 applies.

App — P/deletion-leica-390.png
Mockup — P/mockup-deletion-leica-390.png

Earlier app — STR-14/qa-deletion-tracking-390.png
Earlier mockup — STR-14/qa-mockup-deletion-leica-390.png

### fix — BUG-207 — STR-16 — low → high

Severity: high
Category: visual

Saved maximum increases lack their identifying Maximum increase label. The omission makes the receipt type less evident. Condition 5 applies.

App — STR-16/qa-saved-390.png
Mockup — STR-16/qa-mock-saved-receipts-390.png

### fix — BUG-209 — STR-16 — low → high

Severity: high
Category: visual

The live Porsche receipt shows the countdown but omits the separately drawn extended deadline. Condition 5 applies.

App — STR-16/qa-porsche-live-390.png
Mockup — STR-16/qa-mock-porsche-live-receipt-49-390.png

### fix — BUG-243 — STR-23 — low → high

Severity: high
Category: visual

The expired buyer order lacks the mockup’s disabled Pay control. Condition 5 applies. The control must remain disabled after expiry.

App — STR-23/qa-buyer-unpaid-390.png
Mockup — STR-23/qa-mock-buyer-unpaid-390.png

### 4.2. Additional high visual findings

### fix — BUG-60 — STR-4 — low → high

Severity: high
Category: visual

The invitation email omits the inviter attribution altogether. The generic template at api/app/notify/messages.py:21–25 confirms this is independent of the sample name. Condition 5 applies. Preserve the approved identity disclosure boundary when restoring attribution.

App — STR-4/qa-193249-delivered-email-390.png
Mockup — STR-4/qa-193249-mockup-email-invite-390.png

### fix — BUG-76 — STR-5 — low → high

Severity: high
Category: visual

The stacked full-width Sign in and Forgot password controls share the password field’s edges in the mockup. The compact side-by-side controls break those alignments by substantially more than four pixels. Condition 4 applies.

App — STR-5/qa-app-confirmation-sign-in-390.png
Mockup — STR-5/qa-mockup-confirmation-sign-in-390.png

### fix — BUG-108 — STR-7, STR-13 — low → high

Severity: high
Category: visual

The Search, filter and sort disclosure is absent. The permanently expanded form occupies the catalog space, and ordinary timed cards move their countdown from the photograph into the metadata section. Condition 5 applies.

App — STR-13/qa-browse-default-390.png
Mockup — STR-13/qa-mockup-browse-390.png

### fix — BUG-115 — STR-8 — low → high

Severity: high
Category: visual

The scheduled publication confirmation draws Status and Bidding opens values at a common horizontal position in the mockup. The app starts those values at approximately x98 and x155 in the same image. Condition 4 applies independently of the sample listing and date.

App — STR-8/qa-final-repair-scheduled-published-390.png
Mockup — STR-8/qa-final-repair-mock-scheduled-published-390.png

### fix — BUG-132 — STR-18 — low → high

Severity: high
Category: visual

The standalone No admin matches heading is missing. The empty result and suspension confirmation are embedded in the broader Administration section. Condition 5 applies.

App — STR-18/qa-admin-empty-390.png
Mockup — STR-18/qa-mockup-admin-empty-390.png

Confirmation app — STR-18/qa-admin-suspend-390.png
Confirmation mockup — STR-18/qa-mockup-admin-suspend-390.png

### fix — BUG-138 — STR-9 — low → high

Severity: high
Category: visual

The cancellation confirmation moves from its own section into the Manage listing card. The selected lot and actions remain usable. The section change meets condition 5.

App — STR-9/qa-cancel-confirm-390.png
Mockup — STR-9/qa-mock-seller-cancel-390.png

Listing app — STR-9/qa-seller-listings-390.png
Listing mockup — STR-9/qa-mock-seller-listings-390.png

### fix — BUG-173 — STR-11 — low → high

Severity: high
Category: visual

The reconnecting state moves the last-known count into the running countdown text. The mockup places the last-known price and bid-count values in one aligned column. The app separates those edges by more than four pixels and wraps the count. Conditions 4 and 5 apply.

App — B/app-reconnecting-390.png
Mockup — B/mockup-reconnecting-390.png

The later Unsold capture does not establish that the earlier extra closing-price field persists. The reconnecting comparison independently supports this rating.

Unsold app — B/app-unsold-390.png
Unsold mockup — B/mockup-unsold-390.png

### fix — BUG-191 — STR-15 — low → high

Severity: high
Category: visual

Settings replaces the display-name field with the account email. The successful-save confirmation moves into the form and omits the dedicated Back to Settings action. Condition 5 applies. The reminder wording alone would support a lower rating.

App — STR-15/qa-settings-initial-390.png
Mockup — STR-15/qa-mockup-settings-390.png

Saved app — STR-15/qa-settings-saved-390.png
Saved mockup — STR-15/qa-mockup-preferences-saved-390.png

### fix — BUG-210 — STR-16 — low → high

Severity: high
Category: visual

The malformed-receipt mockup aligns Check receipt with the full input width. The compact app control leaves the right edges separated by considerably more than four pixels. Condition 4 applies.

App — STR-16/qa-malformed-390.png
Mockup — STR-16/qa-mock-receipt-malformed-390.png

### fix — BUG-215 — STR-17 — low → high

Severity: high
Category: visual

The Porsche verification summary omits the recorded close time beside the winner. The app supplies the bid count there. The missing timing information meets condition 5.

App — STR-17/qa-porsche-390.png
Mockup — STR-17/qa-mock-verify-porsche-390.png

### fix — BUG-220 — STR-19 — low → high

Severity: high
Category: visual

The removal email omits the affected listing title. The template at api/app/notify/messages.py:37–41 confirms the omission for every listing. Recipients with several removals cannot distinguish them from the email alone. Condition 5 applies.

App — STR-19/qa-email-removed-390.png
Mockup — STR-19/qa-mock-email-removed-390.png

### fix — BUG-221 — STR-19, STR-20 — low → high

Severity: high
Category: visual

The cancelled receipt identifies permanently sealed maximums but omits the mockup’s explicit salts identification. Condition 5 applies. Preserve the underlying sealed evidence and disclose no values.

App — STR-20/qa-cancelled-receipt-390.png
Mockup — STR-20/qa-mock-cancelled-receipt-390.png

### fix — BUG-228 — STR-21 — low → high

Severity: high
Category: visual

The independent publication’s value column starts at approximately x184 throughout the mockup. The app’s status and sale-value starts are approximately x276, x287 and x253. The shared left edge is lost by more than four pixels. Condition 4 applies.

App — STR-21/qa-published-sold-390.png
Mockup — STR-21/qa-mock-published-copy-390.png

### fix — BUG-239 — STR-22 — low → high

Severity: high
Category: visual

The winning-order summary omits the Status label and separates the status and payment deadline from their aligned value layout. The checkout control also loses its shared right edge. Conditions 4 and 5 apply.

App — STR-22/qa-recheck-buyer-due-390.png
Mockup — STR-22/qa-recheck-mock-order-due-390.png

### fix — BUG-249 — STR-24 — low → high

Severity: high
Category: visual

The public profile’s average-rating and unpaid-order values start at approximately x183 and x184 in the mockup. The app’s corresponding values start at x238 and x342. The common value-column edge is lost. Condition 4 applies.

App — P/profile-rating-390.png
Mockup — P/mockup-profile-390.png

### fix — BUG-260 — STR-26 — low → high

Severity: high
Category: visual

Pending-deletion Settings explains the restrictions but omits the three drawn disabled actions for Place bid, Raise maximum and Create listing. Condition 5 applies. Retain the restrictions and the obligation-clearing actions.

App — STR-26/qa-deletion-pending-390.png
Mockup — STR-26/qa-mock-deletion-pending-390.png

### fix — BUG-280 — STR-27 — low → high

Severity: high
Category: visual

The standalone verifier moves from a distinct visible action into a collapsed section. The published-copy control moves beside the status. The links work, but the section changes meet condition 5.

App — STR-27/follow-up-1268-app-390.png
Mockup — STR-27/follow-up-1268-mockup-390.png

### 4.3. Remaining built-app visual findings

Each entry retains the visual category. The severity shown after the arrow is proposed. These are backlog findings.

### fix — BUG-105 — STR-7 — medium → medium

Severity: medium
Category: visual

Keyboard order can return to earlier featured controls, and the timer can cause repeated announcements. The captures establish the page and first focused control. The paired evidence does not establish that a mockup-drawn focus state never appears. QA should verify the complete sequence and announcements.

App — STR-7/qa-first-tab-1280.png
Mockup — STR-7/qa-ref-browse-1280.png

### fix — BUG-137 — STR-9 — low → medium

Severity: medium
Category: visual

Independent QA reproduced focus falling to the document body and Escape failing when a listing action opens. This affects keyboard operation. The available pair establishes the confirmation layout. Paired screenshots demonstrating the opening and restored focus states are missing, so condition 6 remains for QA.

App — STR-9/qa-cancel-confirm-390.png
Mockup — STR-9/qa-mock-seller-cancel-390.png

### fix — BUG-168 — STR-11 — medium → medium

Severity: medium
Category: visual

Position and outcome changes need accessible announcements. Static captures establish the extended-lot state but cannot establish announcement behavior. Retain interactive assistive-technology verification.

Workaround: Navigate to the position or outcome text and read its current value.

App — STR-11/qa-extended-390.png
Mockup — STR-11/qa-mock-extended-390.png

### Unchanged low visual findings

Severity: low
Category: visual

The following findings are set aside as additional batch blockers. Each remains an open visual backlog item for Allan. The cited evidence establishes the described difference without establishing a mandatory high condition.

BUG-54 · STR-3 · low → low — Additional shared navigation below sign-in leaves the form and heading intact.
App — STR-3/qa-sign-in-1280.png
Mockup — STR-3/qa-mockup-sign-in-1280.png

BUG-59 · STR-4 · low → low — The invitation heading retains ordinary wording. The invalid-address message and correction remain visibly associated with the field.
App — STR-4/qa-193249-admin-invite-error-390.png
Mockup — STR-4/qa-193249-mockup-admin-invite-error-390.png

BUG-74 · STR-5 · low → low — Registration validation uses ordinary heading text and a neutral field outline. The inline correction remains visible. The border-color difference alone does not establish a missing focus state.
App — STR-5/qa-app-join-errors-390.png
Mockup — STR-5/qa-mockup-join-errors-390.png

BUG-75 · STR-5 · low → low — The account heading follows the centered form instead of the page margin. The comparison shows a changed heading position without separating a pair of previously aligned controls.
App — STR-5/qa-app-join-1280.png
Mockup — STR-5/qa-mockup-join-1280.png

BUG-77 · STR-5 · low → low — The resend acknowledgment loses green emphasis. The confirmation remains readable and delivery was verified. The illustrative email-preview shortcut is demonstration navigation.
App — STR-5/qa-app-confirmation-resent-390.png
Mockup — STR-5/qa-mockup-confirmation-resent-390.png

BUG-85 · STR-4 · low → low — The desktop invite heading follows the centered form. The heading and form remain intact, with no demonstrated separation of paired form edges.
App — STR-4/qa-193249-admin-invite-1280.png
Mockup — STR-4/qa-193249-mockup-admin-invite-1280.png

BUG-100 · STR-6 · low → low — The password-reset error border is neutral. Inline validation remains visible. The screenshot shows validation styling rather than the disappearance of a drawn keyboard focus treatment.
App — STR-6/qa-reset-email-error-390.png
Mockup — STR-6/qa-mockup-reset-email-error-390.png

BUG-101 · STR-6 · low → low — Shorter recovery headings, centered heading placement and shared navigation change presentation. The recovery fields and actions remain present.
App — STR-6/qa-reset-request-1280.png
Mockup — STR-6/qa-mockup-reset-request-1280.png

BUG-126 · STR-13 · low → low — The longer Unwatch label causes wrapping and vertical displacement. The recorded screen does not establish clipping or sideways overflow. Recheck the current saved live-lot state against the first-viewport requirement because the capture predates later bidding work.
App — STR-13/qa-detail-saved-390.png
Mockup — STR-13/qa-mockup-leica-lot-390.png

BUG-129 · STR-18 · low → low — The account query’s validation outline differs. The reference depicts listing search, so it does not independently establish a missing account-search focus state. The inline correction remains present.
App — STR-18/qa-admin-search-error-390.png
Mockup — STR-18/qa-mockup-admin-search-error-390.png

BUG-145 · BUG-142, STR-6 · low → low — Reset password abbreviates the request heading without removing the request action or acknowledgment.
App — BUG-142/qa-recheck-reset-390.png
Mockup — BUG-142/qa-recheck-mockup-reset-request-390.png

BUG-184 · STR-14 · low → low — My bids shortens the empty-state heading. The explanatory message and Browse action remain.
App — STR-14/qa-empty-390.png
Mockup — STR-14/qa-mockup-no-bids-390.png

BUG-190 · STR-15 · low → low — The preferences card moves as a unit from centered to left-aligned. The reported card positioning does not separate the aligned settings rows. The separate missing feedback controls are assessed under BUG-191.
App — STR-15/qa-settings-initial-1280.png
Mockup — STR-15/qa-mockup-settings-1280.png

BUG-248 · STR-24 · low → low — Focus restoration after closing the rating form needs correction. The available captures show the open form. Paired post-dismissal focus screenshots are missing, so QA must establish any condition 6 violation.
App — STR-24/qa-rate-seller-390.png
Mockup — STR-24/qa-mock-rate-seller-390.png

BUG-253 · STR-25 · low → low — The desktop moderation card moves as a unit. The inspected phone preview shows adjacent Keep rating and Remove rating actions. The reported stacked state needs a matching removal-form comparison before escalating.
App — STR-25/qa-preview-1280.png
Mockup — STR-25/qa-mockup-admin-rating-1280.png
Phone app — STR-25/qa-preview-390.png
Phone mockup — STR-25/qa-mockup-admin-rating-390.png

### 4.4. Existing mockup-only visual findings

These 24 stories describe defects in the frozen mockup. The app screenshots provide corresponding product context. Where sample lots or states differ, that difference is excluded from the severity decision. The guide caps mockup defects at medium. Retain the founder’s deferred mockup decisions.

Severity: medium
Category: visual

BUG-7 · STR-10 · medium → medium — Accepted raises can continue to an earlier illustrated bid state, undermining the walkthrough’s continuity.
App — STR-10/qa-rush-recheck-true-observer-raise-accepted-390.png
Mockup — prd/observer-raise-accepted-390.png

BUG-8 · STR-17 · medium → medium — The closed lamp example lacks the complete verification evidence and applicable checks.
App — STR-17/qa-lamp-390.png
Mockup — prd/leader-settled-390.png

Severity: low
Category: visual

BUG-1 · STR-15 · low → low — The failed-save illustration shows only two optional preferences, reducing the clarity of retry.
App — STR-15/qa-settings-failed-390.png
Mockup — prd/preferences-failed-390.png

BUG-9 · STR-7 · low → low — The visitor’s ending-soon countdown lacks distinct urgency styling.
App — STR-7/qa-visitor-browse-390.png
Mockup — prd/visitor-390.png

BUG-10 · STR-7 · low → low — A redundant outer catalog frame adds visual nesting.
App — STR-7/qa-visitor-browse-390.png
Mockup — prd/visitor-390.png

BUG-11 · STR-7 · low → low — The email confirmation action is detached from its unconfirmed-account notice.
App — STR-7/qa-unconfirmed-browse-390.png
Mockup — prd/unconfirmed-browse-390.png

BUG-12 · STR-7 · low → low — Illustrative search cards omit live timing, bid count or scheduled-listing metadata.
App — STR-7/qa-visitor-leica-results-390.png
Mockup — prd/visitor-results-390.png

BUG-13 · STR-7 · low → low — Closed Browse resembles an individual result and weakens catalog continuity.
App — STR-7/qa-closed-results-390.png
Mockup — prd/closed-browse-390.png

BUG-14 · STR-7 · low → low — Published description or condition information is absent from sampled mockup lot views.
App — STR-7/qa-confirmed-leica-lot-390.png
Mockup — STR-7/qa-ref-leica-lot-390.png

BUG-15 · STR-13 · low → low — The mockup Watchlist lacks an explicit unwatch action. The corresponding built card has a heart.
App — STR-13/qa-watchlist-filled-390.png
Mockup — prd/watchlist-filled-390.png

BUG-17 · STR-10 · low → low — The illustrated bid and interruption states lack sufficient lot identification.
App — B/app-bid-error-390.png
Mockup — prd/bid-error-390.png

BUG-18 · STR-10 · low → low — A future result action competes visually with the appropriate live raise action.
App — STR-10/qa-rush-recheck-porsche-leading-49-390.png
Mockup — prd/porsche-leading-49-390.png

BUG-19 · STR-16 · low → low — The lamp acceptance unnecessarily directs the bidder to wait until close to check a receipt.
App — STR-16/qa-lamp-acceptance-390.png
Mockup — prd/leader-raised-390.png

BUG-21 · STR-8 · low → low — The illustrated Preview action is difficult to reach on a long phone form. The built overlap is evaluated separately under BUG-110.
App — STR-8/qa-final-repair-sell-390.png
Mockup — prd/sell-390.png

BUG-22 · STR-8 · low → low — The validation example inconsistently describes its retained photograph.
App — STR-8/qa-final-repair-validation-390.png
Mockup — prd/listing-errors-390.png

BUG-23 · STR-9 · low → low — The illustrated seller actions are detached from their relevant listings.
App — STR-9/qa-seller-listings-390.png
Mockup — prd/seller-listings-390.png

BUG-24 · STR-22 · low → low — The cancelled checkout illustration omits order identification and amount.
App — STR-22/qa-recheck-cancelled-390.png
Mockup — prd/checkout-cancelled-390.png

BUG-25 · STR-22 · low → low — The mockup expiration error displaces its paired security-code field. The actual offline validation capture provides the comparison.
App — STR-22/qa-recheck-validation-390.png
Mockup — prd/checkout-error-390.png

BUG-26 · STR-19 · low → low — The administrative example offers an empty-search action while displaying a match.
App — STR-19/qa-admin-search-390.png
Mockup — prd/admin-390.png

BUG-27 · STR-18 · low → low — The illustrated account query also displays an unrelated restore action.
App — STR-18/qa-admin-accounts-390.png
Mockup — prd/admin-accounts-390.png

BUG-28 · STR-21 · low → low — The illustrated cancellation fingerprints leave an isolated last character at desktop width.
App — STR-21/qa-published-cancelled-1280.png
Mockup — STR-21/qa-mock-published-cancellation-1280.png

BUG-29 · STR-21 · low → low — The pending-publication illustration omits auction identification.
App — STR-21/qa-pending-390.png
Mockup — prd/verify-pending-390.png

BUG-30 · STR-17 · low → low — The failed-verification illustration leaves independent publication availability unclear.
App — STR-17/qa-technics-failed-390.png
Mockup — prd/verify-mismatch-390.png

BUG-31 · STR-17 · low → low — The failed closed log does not clearly identify revealed maximums.
App — STR-17/qa-technics-failed-history-390.png
Mockup — prd/failing-log-390.png

## 5. Remaining nonvisual re-rating

The following 167 open bugs retain their recorded severity and category. The numbered entries in each group are BUG identifiers. The corresponding trusted story at stories/BUG-<number>.md:3 supplies the current rating.

These groups exclude the six accepted founder decisions, BUG-255 and BUG-266. They include the existing tickets associated with the additional proof findings above.

### Unchanged medium PRD — 64

Severity: medium
Category: prd

BUG-2, BUG-3, BUG-4, BUG-5, BUG-6, BUG-32, BUG-37, BUG-41, BUG-43, BUG-47, BUG-55, BUG-68, BUG-79, BUG-94, BUG-96, BUG-97, BUG-102, BUG-103, BUG-112, BUG-114, BUG-121, BUG-131, BUG-134, BUG-135, BUG-141, BUG-148, BUG-152, BUG-153, BUG-175, BUG-177, BUG-187, BUG-188, BUG-192, BUG-194, BUG-195, BUG-196, BUG-201, BUG-203, BUG-204, BUG-205, BUG-208, BUG-211, BUG-213, BUG-216, BUG-222, BUG-225, BUG-226, BUG-229, BUG-230, BUG-231, BUG-232, BUG-234, BUG-236, BUG-237, BUG-241, BUG-242, BUG-244, BUG-246, BUG-256, BUG-257, BUG-258, BUG-262, BUG-268, BUG-279.

These concern bounded product behavior, specification compliance, operational procedures and incomplete evidence. The current support for their underlying defects does not independently establish irreversible loss or an unworkable main path.

Specific decisions:

- BUG-112 retains medium for unnecessary photo replacement during unrelated edits. The resulting failure to erase replaced assets is addressed separately under BUG-255.
- BUG-201 retains medium. The original failed load runs remain relevant. Independent follow-up reported 3,000 accepted and reconciled bids, 1,000 caught-up viewers and zero dropped iterations in both isolated repeats, with bid p95 of 17.49 and 16.80 ms.
- BUG-211 and BUG-222 concern verification consistency. The evidence does not establish an incorrect binding settlement.
- BUG-229 concerns previously authorized content retained in an open tab after sign-out. The guide explicitly distinguishes this case from a newly unauthorized disclosure.
- BUG-230 and BUG-234 have successful walkthrough repair evidence. Their trusted status remains open. Reconcile the records after confirming the merged candidate.
- BUG-236, BUG-237, BUG-241 and BUG-244 require payment-boundary corrections. The reported cases establish checkout visibility, ordering or processing delays. The payment-loss case is separately escalated under BUG-266.
- BUG-256 retains medium because the queued erasure arguments survive the worker interruption and can support recovery.

### Unchanged medium test — 37

Severity: medium
Category: test

BUG-40, BUG-42, BUG-53, BUG-62, BUG-63, BUG-89, BUG-90, BUG-106, BUG-107, BUG-113, BUG-118, BUG-128, BUG-136, BUG-150, BUG-156, BUG-157, BUG-158, BUG-166, BUG-167, BUG-176, BUG-182, BUG-183, BUG-206, BUG-212, BUG-217, BUG-227, BUG-233, BUG-251, BUG-259, BUG-274, BUG-275, BUG-276, BUG-277, BUG-278, BUG-281, BUG-282, BUG-283.

These are coverage, isolation, measurement or evidence defects. The guide caps test-only findings at medium. Recurrent hosted CI failure remains separately recorded as BUG-272.

The follow-up addresses important parts of BUG-274–278. Preserve their open records until the intended coverage is confirmed against the merged revision.

### Unchanged medium core-flow — 37

Severity: medium
Category: core-flow

BUG-45, BUG-57, BUG-66, BUG-73, BUG-78, BUG-80, BUG-95, BUG-109, BUG-116, BUG-117, BUG-119, BUG-130, BUG-133, BUG-139, BUG-140, BUG-143, BUG-146, BUG-154, BUG-155, BUG-159, BUG-163, BUG-164, BUG-165, BUG-169, BUG-170, BUG-171, BUG-172, BUG-174, BUG-180, BUG-181, BUG-197, BUG-202, BUG-247, BUG-267, BUG-270, BUG-271, BUG-273.

Each retains a specific recovery procedure.

Workaround: BUG-45 — Reissue the invitation or request a new confirmation or reset link after rotation. Apply the separate operator guidance above for initial enrollment.

Workaround: BUG-57 — Retry the retained address directly after timeout.

Workaround: BUG-66 — Sign out and sign in with the newly registered credentials.

Workaround: BUG-73 — Close pending confirmation tabs before signing out.

Workaround: BUG-78 — Request a fresh confirmation and use the newest link.

Workaround: BUG-80 — Reload the original confirmation link after service recovery.

Workaround: BUG-95 — Sign in with the password entered on the reset form.

Workaround: BUG-109 — Select a JPEG or PNG copy.

Workaround: BUG-116 — Reselect the complete gallery in order, replacing the failed image.

Workaround: BUG-117 — Retry replacement after the remaining photo jobs finish.

Workaround: BUG-119 — Have an authorized operator restore the missing staged image so release can retry.

Workaround: BUG-130 — Sign out and reopen the original confirmation link.

Workaround: BUG-133 — Reload Seller listings to see the committed cancellation.

Workaround: BUG-139 — Allow the previous photo sweep to finish.

Workaround: BUG-140 — Restart the worker after the slow sweep finishes.

Workaround: BUG-143 — Wait for the stated pause to expire before retrying.

Workaround: BUG-146 — Reload Seller listings and check current terms before resubmitting an uncertain edit.

Workaround: BUG-154 — Reopen the lot after close.

Workaround: BUG-155 — Reload the lot page.

Workaround: BUG-159 — Tab to the review actions, activate Edit bid and tab to the amount.

Workaround: BUG-163 — Retry the same confirmation token to retrieve the stored receipt.

Workaround: BUG-164 — Retry the same confirmation while bidding remains open.

Workaround: BUG-165 — After catch-up, check the latest receipt and re-enter the amount only if another bid is needed.

Workaround: BUG-169, BUG-170, BUG-171, BUG-172 — Reload the lot to obtain the current result, deadline and controls over HTTP.

Workaround: BUG-174 — Reload the lot or open the order from the Won email.

Workaround: BUG-180 — Reload the page after API recovery.

Workaround: BUG-181 — Reload My bids to obtain current positions.

Workaround: BUG-197 — Wait for Checking to finish and retry the retained amount while bidding remains open.

Workaround: BUG-202 — Reload the lot after switching accounts. The cited stale display began as an authorized request. The repaired write still refuses the stale confirmation.

Workaround: BUG-247 — Reload the order to see rating confirmation.

Workaround: BUG-267 — Ask another administrator for a replacement invitation.

Workaround: BUG-270, BUG-271 — Use UTC database sessions.

Workaround: BUG-273 — Spell out the quantity or submit stars alone.

### Unchanged medium deploy — 3

Severity: medium
Category: deploy

BUG-127, BUG-193, BUG-284.

The configured severity.deploy=low-critical range applies.

BUG-127 retains Allan’s explicit temporary exception for the documented Pillow advisory. Continue to expose the unfiltered audit result and prevent ImageMath use while the exception remains.

Workaround: BUG-193 — Supply the hostname and port through the PostgreSQL URL authority and restart the services.

Workaround: BUG-284 — Configure the operator mailbox with a lowercase ASCII local part before issuing the invitation. Independent QA verified that configuration on the affected locale.

### Unchanged low PRD — 15

Severity: low
Category: prd

BUG-70, BUG-71, BUG-81, BUG-86, BUG-98, BUG-122, BUG-149, BUG-151, BUG-189, BUG-214, BUG-218, BUG-219, BUG-223, BUG-224, BUG-252.

These remain limited feedback, documentation, fixture, cleanup and presentation issues without demonstrated material loss.

### Unchanged low test — 9

Severity: low
Category: test

BUG-72, BUG-84, BUG-87, BUG-88, BUG-91, BUG-93, BUG-99, BUG-269, BUG-285.

These remain narrow assertion, setup, boundary or cleanup omissions. Preserve BUG-87 and BUG-88’s separate backlog scope.

### Unchanged low core-flow — 2

Severity: low
Category: core-flow

BUG-123, BUG-144.

Workaround: BUG-123 — Reload Watchlist.

Workaround: BUG-144 — Tab to Email and re-enter or autofill the credentials.

## 6. Locked tests, ordering and protected paths

test-change: 77df584 valid Adds response-body checks after navigation timing and preserves every earlier assertion, without skipping or deselecting tests.

test-change: 70ce23c valid Adds persisted-state, settlement, workload, setup, payload and routing coverage. The supplied additions preserve the original assertions and concurrency checks.

Both commits contain additions only. Their Why lines explain the added checks. Neither needs a To pass as written exception.

STR-27 tests in abec44e precede implementation 8415bee. Follow-up coverage 70ce23c precedes 7fa0070. BUG-83 tests in 2324c6d precede implementation 989b4b5.

The protected kit, rule files, agent configuration, GitHub workflows, release configuration, check scripts and Full tests on line have no reportable batch change in the supplied diff. The withdrawn rating instructions were excluded from these decisions.

## 7. Findings addressed or set aside

The following conclusions incorporate the independent review and QA evidence.

- Addressed in the follow-up — The rollback timer covers routed switching. Recovery comparisons include orders and receipts. The rush now checks settlement. Draft revision checks examine persisted state. The production payload checks and previous-artifact instructions were strengthened. The proof gaps in section 2 remain separate.
- Addressed locally — The Leica cancellation and Porsche continuation and settlement walkthroughs passed subsequent independent QA. The two isolated workload repeats met the local numerical targets. Preserve the earlier unsuccessful runs in the published scorecard.
- Addressed locally — BUG-83 independent QA established enrollment on an empty migrated installation, ordinary confirmation, explicit promotion and audit recording with the supported mailbox configuration.
- Set aside — Escalating the ordinary visual wording, color and whole-card positioning differences in section 4.3. The cited comparisons do not demonstrate a mandatory high condition for those specific defects.
- Set aside — Escalating the frozen mockup findings beyond their recorded medium or low labels. The guide explicitly limits defects confined to a mockup.
- Set aside — Treating the recorded hosted setup failure as a lost bid. The evidence identifies the failing request before bid submission. BUG-272 retains its high deploy label and before-release decision.
- Retained — BUG-202 and BUG-229 require corrections for stale authorized displays. Their evidence does not establish a newly unauthorized response. BUG-186 remains the separate critical cross-account finding.
- Retained — The remaining open proof and external evidence gaps require disposition. The reviewed local evidence cannot establish provider or deployed-host behavior.

## 8. Founder handoff and release status

The inventory reconciles to 285 trusted BUG stories, including 42 recorded fixed and 243 open.

| Open inventory | Count |
| --- | ---: |
| Visual, proposed high | 26 |
| Visual, proposed medium | 5 |
| Visual, proposed low | 37 |
| Nonvisual, accepted before-release decisions | 6 |
| Nonvisual, newly escalated | 2 |
| Nonvisual, unchanged | 167 |
| Total open | 243 |

The proposed visual medium group consists of BUG-7, BUG-8, BUG-105, BUG-137 and BUG-168. BUG-137 is the sole proposed low-to-medium visual change. All visual categories remain visual.

Allan should receive the above ratings and paired evidence for disposition under the December 25 instruction. Preserve the six existing before-release decisions separately. Resolve the new critical and high fix findings before passing batch review.

Release remains on HOLD for the exact-candidate GitHub regression, the approved staging and production-host evidence, hosted provider amount and confirmation-clock proofs, deployed recovery and rollback, remaining scan disposition, monitored inbox alert delivery, the complete closed-lot verification inventory and the invited live event. Retain the staging demonstration of first-administrator enrollment.

No release or merge approval is implied by this report.
