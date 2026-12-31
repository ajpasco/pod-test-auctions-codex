role: batch-review
story: lotline-final-check
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-31T11:16:29Z
finished: 2026-12-31T11:25:26Z
exit: 0
tokens: input=5309349 cached=4976801 cache_write=0 output=16680
turns: 1
cost_usd: 5.32
verdict: pass
commits:
tests:
screenshots:
---
Conflicts: none

## Batch review

Reviewed STR-43 through STR-48 and BUG-405 against the supplied batch diff ending at 0fdf0af, the trusted stories, PRD, spec, mockup, stack rules, and independent review and QA reports.

Both blockers from the previous batch review are resolved. The seller-edit repair covers the first bid overtaking an edit, and the launcher confirms the exact scheduler restorations.

All eight remaining locked-test changes are valid. No open finding requires `When: now`. No protected-file or bug-record change requires `When: ask`.

There is one additional release finding concerning Watchlist accessibility and additional scope for BUG-399 concerning seller edits. The previously reported release and later findings remain applicable.

## Locked-test rulings

test-change: 1bb0e02 valid The isolated database check advances the exact expected revision to 0006_final_check_invite and retains the database identity assertion. Stopping at 0005 would retain the invitation-deleting foreign key.

test-change: 963b5ca valid The fresh development setup retains its exact database name, revision and hook checks. Installing only 0005 would leave setup below the required migration head.

test-change: f748d14 valid The browser fixture moves byte for byte into the existing publishing group. The API assertions replace the superseded cancellation field contract with exact default response keys, the exact linked removal target, unchanged unrelated rows and authorization checks for both reads. Returning the old extra field would violate STR-47’s approved response-shape and generated-client ownership decision.

test-change: 86dbc46 valid The founder-approved relative selector preserves the lot-specific article, Watch button role and exact unpressed assertion. The restored selector found no button at either width. Adding nested articles would break the existing one-card catalog checks.

test-change: 3d16c82 valid The temporary directory and guaranteed cleanup preserve all verifier assertions. The previous fixture left an incomplete TypeScript copy inside the web project and broke the following build. Duplicating the verifier’s shared API type would leave the fixture cleanup defect.

test-change: ce271f0 valid The unchanged auction-view regression moves into the existing live.spec.ts publishing layout after the scheduler restoration. Keeping the former placement would permit competing catalog writes. Favoring the seeded lot over an earlier deadline would violate REQ-6 AC2.

test-change: 647a0fc valid The dedicated single-worker project isolates the short Featured auctions after catalog readers and before competing publishers. The exclusions prevent duplicate selection. The publishing list and assertions remain intact.

test-change: 8189332 valid The phone layout fixture supplies the same 80-character title to the initial document and authoritative live read. It preserves the heading, font, geometry, coordinate-click and destination assertions. Retaining the original HTML title after an authoritative update would reintroduce BUG-405.

The launcher verified these exact restorations, which need no further ruling.

| Original change | Restoration | Result |
| --- | --- | --- |
| 352b30f | e3b0a8e | Original Watch assertion restored before the approved correction |
| 748ad27 | 97849d4 | STR-47 scheduler change restored |
| 0b30034 | d3640ad | Pre-isolation scheduler blob b1b7d60 restored |
| 2e4deba | 64875b3 | Original scheduler blob 45b2b1e restored in its own commit |

The separate fixture relocation and isolation commits retain the required ordering without the previously invalid registration.

## Findings

### 1. Watchlist links can announce an active auction after bidding has ended

STR-44 and BUG-405  
web/components/catalog/gallery.tsx:93–96, 109–131  
web/components/catalog/catalog.css:513–520  
web/lib/live.ts:89–91, 150–172  
api/app/auctions/live.py:40–48

Severity: medium  
Category: prd  
Breaks: REQ-4 AC3 requires “Bidding ended. Result pending.” REQ-5 AC2 requires “On interruption show ‘Reconnecting,’ treat the displayed price as last known and catch up upon reconnection.”  
Chance: occasional. A member navigates Watchlist links with assistive technology during an interruption or while the auction awaits settlement.  
Proof: read. `CardStatus` handles reconnecting and pending states in the visible summary. The View link separately includes the raw `lot.status` and price in its accessible name. The visually clipped span remains accessible. A pending auction can still have database status `live`, and interruption retains the previous live snapshot. The link can therefore announce “View Oak speaker · live · $60.00” while its summary says bidding ended or identifies the price as last known. The seller-edit regression checks the recovered accessible name and the interrupted visible text separately.  
Flow: works. The correct lot opens and the adjacent summary provides the correct information. The link itself gives conflicting status information.  
Live with it: no (MISLED). A member navigating by links can hear that bidding is live or that an old price is current.  
When: release

Use the same derived status and price qualification for the visible summary and accessible link name. Check the interrupted, pending, recovered and settled states.

### 2. BUG-399 also covers seller edits that invalidate an open search

STR-44, STR-7 and BUG-405  
web/app/(public)/browse/page.tsx:32–49, 128–155  
web/components/catalog/gallery.tsx:75–90, 143–148  
web/lib/live.ts:150–159  
api/app/listings/search.py:36–76  
api/app/auctions/lifecycle.py:210–258

Severity: medium  
Category: prd  
Breaks: REQ-6 AC1 says “Search title, description, category, lot number and location” and “Filter by one category.”  
Chance: normal. A shopper leaves a category search open while a seller edits an unbid listing under REQ-2 AC3.  
Proof: read. The initial Browse request applies the selected category. A seller can change Oak chair in Design to Oak speaker in Audio. The repaired live callback correctly applies the new title and category, but `LiveCatalog` replaces the row at the same index. It neither receives the active filters nor obtains a revised result set. The Audio lot remains in the Design search. BUG-405 QA exercised this edit on unfiltered Browse. STR-44 QA separately confirmed the equivalent membership defect when a price exceeded the selected maximum.  
Flow: works. The current item and price are visible. Submitting the search again obtains the correct matching results.  
Live with it: no (PRD). Shoppers can receive current listings that no longer satisfy their selected category or search criteria.  
When: release

Extend BUG-399’s acceptance to include seller edits that change category or searchable text. Check the resulting empty state and pagination as well as the existing price and ordering cases. This remains separate from BUG-405’s requirement to display the current listing identity.

### 3. BUG-169 still affects combined bid and cancellation updates after the first bid

STR-44, STR-47, STR-11, STR-19 and BUG-405  
api/app/auctions/live.py:89–94, 159–162, 176–185  
web/lib/live.ts:166–176, 372–392

Severity: medium  
Category: core-flow  
Breaks: STR-44 requires that cards “keep price, bid count, deadline and status current while the page is open.” REQ-11 AC2 says “An open lot with bids becomes Cancelled.”  
Chance: occasional. A slow public subscriber misses an intermediate bid frame when an administrator subsequently removes the lot.  
Proof: read. The one-entry mailbox can replace the undelivered bid snapshot with the removal snapshot. BUG-405 now forces a complete read when the previous public count was zero. With one previously delivered bid and a combined second-bid and removal snapshot, the increased count can still take the direct three-field update path. The previous Live status survives. Cards use the non-bidder path even for signed-in watchers. BUG-169 records the independent signed-out detail reproduction.  
Flow: broken. The viewer can continue seeing an already cancelled auction presented as Live. There is no indication that the status is stale and no simple workaround.  
Live with it: no (MISLED). Shoppers can believe an already removed auction remains available. Server-side cancellation still prevents bidding.  
When: release

Retain BUG-169 and exercise the case with an already positive bid count. Preserve the restricted public WebSocket payload.

### 4. BUG-406 remains applicable to reviews without a displayed standing

STR-44, STR-45 and STR-11  
web/components/auction/bid-review.tsx:40, 67–93  
web/components/auction/bid-form.tsx:225–237  
web/components/auction/live-status.tsx:263–273

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 says “Every open view gets the same public price, bid count and deadline within one second of a committed change.”  
Chance: normal. A leading bidder reviews a maximum increase outside an extension. A bidder without a previous position can also open an ordinary review.  
Proof: read. The accepted-bid count is conditional on `position && (!raising || extended)`. A non-extended leader increase therefore loses the count previously shown for a bidder with a position. A first-time bidder’s review also omits it. The review replaces the normal detail panel, so a subsequent accepted bid can update the review price without displaying its new count.  
Flow: works. The bidder can review the price, deadline and maximum and confirm correctly.  
Live with it: no (PRD). The bidder lacks the current public activity count while deciding whether to confirm.  
When: release

Keep the count independent of the position-specific wording. Include the no-previous-position case when verifying BUG-406.

### 5. BUG-407 can still report an extension after a seller changes duration

STR-44, STR-9, STR-11 and BUG-405  
web/lib/live.ts:199–217, 227–245, 379–389  
api/app/auctions/live.py:48–70  
api/app/auctions/lifecycle.py:210–246

Severity: medium  
Category: prd  
Breaks: BUG-391 requires the extension notice to appear “without showing the extension on a lot that has not extended.” REQ-4 AC1 defines the qualifying bid timing.  
Chance: occasional. A seller lengthens an unbid auction and a member places an ordinary first bid while an observer is interrupted or misses the edit snapshot.  
Proof: read. A complete read can correctly return `extended: false`, a later deadline and a higher count. The client nevertheless infers an extension from the changed count and deadline and retains that inference through `view.extended`. The first-bid refresh fixes the listing identity but still reaches this calculation.  
Flow: works. The actual deadline and bid acceptance remain correct.  
Live with it: no (MISLED). An observer can be told that a bid extended an auction when the seller changed its duration.  
When: release

Honor the recorded extension state on complete reads while preserving compatibility with older responses and genuine immediate extension updates.

### 6. BUG-408 still leaves same-session watch changes stale in other tabs

STR-44, STR-13, STR-32 and BUG-405  
web/lib/live.ts:26–48, 141–172  
web/components/watch-toggle.tsx:40–54  
web/components/catalog/gallery.tsx:118–131, 192–212

Severity: medium  
Category: prd  
Breaks: REQ-7 AC1 says “Watchlist and other views reflect the same saved state.”  
Chance: occasional. A member has two views open in the same session and changes a saved lot in one of them.  
Proof: read. The watch operation refreshes the initiating router. The other tab checks the unchanged session token. A complete public card update copies selected current public fields onto the initial card and retains the old `watching` value. It also retains the original Watchlist membership.  
Flow: broken. The second view silently reports an obsolete saved state. No simple workaround applies to the silently stale view.  
Live with it: no (MISLED). A member can believe a removed lot remains saved.  
When: release

Reconcile saved state and Watchlist membership within the same authenticated session while retaining the protection against adopting another session’s permissions.

## Previously filed findings still open

The following entries retain their existing dispositions. Evidence identified as observed comes from the supplied independent QA or build reports.

### BUG-395 · Legacy registration errors lose inline feedback

STR-43, web/components/account/registration-form.tsx:42–51

Severity: medium  
Category: prd  
Breaks: BUG-394 requires “inline errors and invalid field styling.” The spec requires compatible previous-release endpoints.  
Chance: occasional. An invitation page remains open during an API rollback.  
Proof: read. Legacy 422 string details reach the general alert because the form recognizes field dictionaries and the specific 409 name conflict.  
Flow: works. The invitee can correct the preserved values and resubmit.  
Live with it: no (PRD). Known validation errors lose their corresponding field markers.  
When: release

### BUG-396 · A competing bid can suppress the accepted-increase wording

STR-45, web/components/auction/bid-form.tsx:241–245

Severity: medium  
Category: visual  
Breaks: BUG-390 requires “the approved maximum-increase review and accepted messaging, including the actual unchanged price.”  
Chance: occasional. Another bid moves the price immediately before a still-leading member confirms.  
Proof: seen. STR-45 QA captured the ordinary acceptance heading at 390 pixels. The result classification compares the accepted price with the earlier review price.  
Flow: works. The maximum, actual price and receipt remain correct.  
Live with it: no (MOCKUP). The leader loses the explanation of the accepted increase.  
When: release

### BUG-397 · Later standing replaces the original increase explanation

STR-45, web/components/auction/bid-outcome.tsx:95–114, 163–168

Severity: medium  
Category: visual  
Breaks: BUG-390 requires the approved increase acceptance and unchanged-price explanation.  
Chance: occasional. A subsequent bid arrives while the original increase receipt is still open.  
Proof: seen. STR-45 QA captured the change at 390 pixels. The `standing` branch changes the heading and suppresses the raise explanation.  
Flow: works. The original receipt, acceptance figures and current standing remain visible.  
Live with it: no (MOCKUP). The member loses the explanation of what the earlier increase did to the price.  
When: release

### BUG-398 · Reviewed maximum has the wrong font weight

STR-45, web/components/auction/bid-review.tsx:85

Severity: medium  
Category: visual  
Breaks: The approved `#lamp-raise-review` mockup uses regular weight for the new private maximum.  
Chance: normal. A leader reviews an increase under REQ-3 AC4.  
Proof: seen. STR-45 QA measured 700 in the application and 400 in the mockup at both widths.  
Flow: works, looks different. The amount is readable and confirmation uses the reviewed value.  
Live with it: no (MOCKUP). The approved review typography differs.  
When: release

### BUG-399 · Current prices and ordering drift from selected Browse criteria

STR-44, web/components/catalog/gallery.tsx:80–90, 143–148

Severity: medium  
Category: prd  
Breaks: REQ-6 AC1 requires price bounds. AC2 requires Ending soon, Most bids and price ordering.  
Chance: normal. A bid changes the price or count, or a qualifying bid changes a deadline.  
Proof: seen. STR-44 QA observed a $125 card remaining under a $120 maximum at both widths. The fixed-index callback also retains former price, bid-count and deadline order.  
Flow: works. The current values display and a newly submitted search applies the selected criteria.  
Live with it: no (PRD). Open results can disagree with the selected bounds and ordering.  
When: release

Include the category and search membership case in finding 2.

### BUG-400 · Catalog countdowns use the device clock

STR-44, web/components/catalog/gallery.tsx:34–55

Severity: medium  
Category: prd  
Breaks: STR-44 requires cards to “reflect the extended deadline and recorded close rather than settling early.”  
Chance: occasional. A viewer’s device clock is ahead of the authoritative clock.  
Proof: seen. STR-44 QA observed a Watchlist card showing Checking deadline while detail continued counting down. Card timing falls back to `Date.now()`.  
Flow: broken. The shopper cannot determine the correct remaining time from that card. There is no reliable recovery within the card.  
Live with it: no (MISLED). The card suggests the deadline has arrived during an active bidding window.  
When: release

### BUG-401 · New-tab navigation loses Back to My bids

STR-44, web/components/auction/my-bids-list.tsx:109–115

Severity: medium  
Category: visual  
Breaks: BUG-392 requires “Back to My bids” when entering a closed lot from that list.  
Chance: occasional. The bidder opens the result in another tab.  
Proof: seen. STR-44 QA observed the canonical URL without the return action at both widths. Modified navigation bypasses `onNavigate`.  
Flow: works, looks different. My bids remains reachable through the main navigation.  
Live with it: no (MOCKUP). The intended return control is absent on this entry path.  
When: release

### BUG-402 · The automated update timer starts after the fixture exits

STR-44, web/e2e/final-check-auction-views/live.spec.ts:65–83

Severity: medium  
Category: test  
Breaks: REQ-5 AC1 specifies “within one second of a committed change.”  
Chance: normal. The synchronous fixture completes before the browser assertions start.  
Proof: read. The fixture-exit interval is omitted from the automated limit. Independent STR-44 QA separately measured 132 ms for the ordinary bid, 157 ms for the extension and 38 ms for settlement.  
Flow: works. The regression checks the resulting values and continued presence of the original pages.  
Live with it: yes (TEST COVERAGE). The automated timing assertion can miss an excessive delay before fixture exit.  
When: later

### BUG-403 · The extension notice omits the outbid wording

STR-44, web/components/auction/live-status.tsx:284–295

Severity: low  
Category: visual  
Breaks: The approved `#observer-extended` notice reads “Bidding extended · You’re outbid.”  
Chance: normal. An outbid bidder opens an extended lot under REQ-4 AC1.  
Proof: seen. STR-44 QA observed the extension and separate correct position on direct entry and reload at both widths.  
Flow: works, looks different. Both pieces of information remain visible.  
Live with it: no (MOCKUP). The position is missing from the approved combined notice.  
When: release

### BUG-404 · Preview changes position during phone scrolling

STR-46, web/components/sell/draft-form.tsx:26–48

Severity: medium  
Category: visual  
Breaks: STR-46 requires normal page flow. The approved Sell form places Preview listing after Scheduled start.  
Chance: normal. A seller scrolls the 390 × 844 form under REQ-2 AC1.  
Proof: seen. Independent re-review and QA documented Preview moving between the fields and returning to its later position during scrolling.  
Flow: works, looks different. The fields, feedback and Preview action remain reachable and unobscured.  
Live with it: no (MOCKUP). The control changes its visual order as the seller scrolls.  
When: release

### BUG-409 · The seasonal Won fixture can exhaust its inbox buffer

BUG-405, STR-44, web/e2e/checkout.spec.ts:357–368

Severity: medium  
Category: test  
Breaks: The seasonal Won cases must verify that the notification opens the exact Pacific order at both widths.  
Chance: occasional. The shared local fixture inbox grows beyond the subprocess output buffer.  
Proof: seen. The BUG-405 build recorded ENOBUFS in both cases during one run. The unchanged cases passed on the clean full run. No repeated CI failure is established.  
Flow: works. The interruption occurs in the test helper before its notification assertions.  
Live with it: yes (TEST COVERAGE). An oversized fixture inbox can interrupt the two checks.  
When: later

### BUG-213 · Licensed public verifier acquisition remains outstanding

STR-48, web/components/verify/result-checks.tsx:250–257, tools/verifier/LICENSE:1–24

Severity: medium  
Category: prd  
Breaks: REQ-10 AC5 requires “A separate open-source verifier.” BUG-213 requires the visitor to obtain it under the founder-approved license.  
Chance: normal. An auditor follows the source ZIP link while public main still points to the pre-publication revision checked by QA.  
Proof: seen. STR-48 QA downloaded archive revision 15ed1f5, ran the documented command successfully and found that the scoped notice was absent. The candidate contains the approved MIT notice for the standalone verifier and required source.  
Flow: broken. Licensed acquisition from that observed public archive was incomplete. No alternative licensed public download was verified.  
Live with it: no (PRD). The auditor needs the approved license with the obtainable source.  
When: release

Keep BUG-213 open as STR-48 expressly requires. Verify the licensed public archive and documented offline command after publication. This review made no external request.

## Earlier findings verified fixed

These are the original dispositions of findings resolved by the supplied implementation and its independent verification.

| Story and finding | Severity | Category | Disposition and verification |
| --- | --- | --- | --- |
| STR-43 · BUG-386 | medium | prd | When: release, fixed. web/lib/example.ts:17–18 distinguishes the authenticated missing-record response from sign-in. The example remains owner-scoped. |
| STR-43 · BUG-394 | high | visual | When: now, fixed. web/components/account/registration-form.tsx:35–93 and api/app/accounts/registration.py:67–110 provide simultaneous inline feedback. |
| STR-43 · Taken display name omitted with other failures | medium | prd | When: now, fixed during re-review. api/app/accounts/registration.py:101–110 checks the normalized name after invite validation. Insert-time uniqueness enforcement remains. |
| STR-44 · BUG-194 | medium | prd | When: fixed in this batch. web/lib/live.ts:143–181 and web/components/catalog/gallery.tsx:75–115 update ordinary bid, deadline, extension and settlement information. The separate edge cases remain recorded above. |
| STR-44 · BUG-391 | high | visual | When: now, fixed. api/app/auctions/live.py:48–70 matches the recorded extension event to the current deadline. Direct entry and reload retain the notice. |
| STR-44 · BUG-392 | high | visual | When: now, fixed for ordinary navigation. web/components/auction/my-bids-list.tsx:109–115 and web/components/auction/result.tsx:67 restore the return action. BUG-401 remains separate. |
| STR-44 · Invalid Watch locator change | medium | test | When: now, fixed. The launcher verified e3b0a8e. The founder-approved 86dbc46 correction retains the exact assertion in web/e2e/final-check-auction-views/live.spec.ts:112. |
| STR-44 · Competing Featured fixture | medium | test | When: now, fixed. web/playwright.config.ts:25–35 isolates the fixture and preserves the correct production ordering. |
| STR-45 · BUG-387 | high | core-flow | When: now, fixed. web/components/auction/bid-form.tsx:46–50, 128, 142 accepts correctly grouped USD and plain amounts while retaining server validation. Workaround: Retype the amount using plain digits. Tried in the original QA. |
| STR-45 · BUG-390 | high | visual | When: now, fixed for ordinary leader increases and extension cues. web/components/auction/bid-review.tsx:67–100 and bid-outcome.tsx:89–168 use the accepted price and leader-specific wording. |
| STR-46 · BUG-389 | high | visual | When: now, fixed. web/components/sell/draft-form.tsx:26–59 and form.module.css:80–101 remove the clipped inner scrolling area. |
| STR-46 · Intermediate Preview overlap | high | visual | When: now, fixed. The phone grid reserves space for Preview. Independent QA found reachable controls and unobscured feedback. BUG-404 concerns movement only. |
| STR-47 · BUG-267 | medium | core-flow | When: release, fixed. api/alembic/versions/0006_final_check_invite.py:13–38 detaches issuer identity while preserving usable invitations, expiry and prior use. |
| STR-47 · BUG-393 | high | visual | When: now, fixed. api/app/admin/audit.py:54–58, 87–92 and web/components/admin/audit-list.tsx:11–16, 32–41 link the applicable removal to the distinct auction UUID. |
| STR-47 · Invalid scheduler registration | medium | test | When: now, fixed. The launcher verified 97849d4. The unchanged fixture now uses web/e2e/final-check-admin-audit/admin-cancellation.spec.ts:1. |
| STR-48 · BUG-388 | high | visual | When: now, fixed. web/components/verify/receipt-lookup.tsx:101–112 links located receipts to the actual lot across the four affected contexts. Invalid lookups reveal no unrelated action. |

### Previous batch blockers and repair findings

**BUG-405 · Mixed listing identity and edited price**

STR-44 and BUG-405  
web/lib/live.ts:150–159  
web/components/auction/live-status.tsx:101–124

Severity: critical  
Category: core-flow  
Breaks: BUG-405 requires that “The public card fields and accessible labels agree with the current lot and price within the approved window.”  
Chance: normal. A seller edits an unbid lot under REQ-2 AC3.  
Proof: read. The original callback retained the initial title while replacing the price. The repaired callback copies the current title, category and public price together. Independent BUG-405 QA observed all four views update within 106 ms and 148 ms, with Watchlist recovery within 213 ms and 258 ms.  
Flow: broken in the original finding. There was no visible indication of the stale identity and no simple workaround. The repaired path passed independent QA.  
Live with it: no (MISLED). The original display could associate a materially different item with its new price.  
When: now, fixed

**Initial STR-44 scheduler registration**

STR-44 and STR-26  
web/playwright.config.ts:13 in 2e4deba

Severity: medium  
Category: test  
Breaks: AGENTS.md requires exact restoration of invalid locked-test changes.  
Chance: normal. The launcher evaluates the history on every applicable review.  
Proof: read. The initial scheduler addition was unnecessary because the existing publishing glob supported the fixture. The supplied launcher output confirms d3640ad and 64875b3 restored the preceding scheduler blobs exactly. ce271f0 and 647a0fc then applied the independently justified layout and isolation.  
Flow: works. The final scheduler retains the test coverage and required ordering.  
Live with it: no (TEST LOCK). The previous history required correction before the batch could pass.  
When: now, fixed

**First bid overtaking a seller edit**

BUG-405 and STR-44  
web/lib/live.ts:379–391  
web/e2e/final-check-auction-views/first-bid-edit.spec.ts:1–77

Severity: medium  
Category: core-flow  
Breaks: BUG-405 requires agreement between the current public listing, price and accessible labels.  
Chance: occasional. An undelivered seller edit is replaced by the first bid in the subscriber mailbox.  
Proof: read. The original fast path could apply the price fields to the previous item identity. The follow-up now requests the complete listing on a zero-to-positive count transition. The regression supplies only the combined first-bid snapshot. Independent QA verified the corrected result at both widths.  
Flow: broken in the original repair. There was no simple workaround for the silently stale identity. The corrected path retrieves the authoritative listing.  
Live with it: no (MISLED). A cause of the original stale-title defect remained before the follow-up.  
When: now, fixed

**Long-title phone regression could measure the shorter seeded title**

BUG-405 and STR-32  
web/e2e/catalog.spec.ts:245–266

Severity: medium  
Category: test  
Breaks: BUG-405 requires preserving “the long-title layout and regression coverage.”  
Chance: occasional. The first live response replaced the injected title before the layout measurement.  
Proof: read. The repaired fixture supplies the 80-character title to both responses and waits for the live read. Independent QA also exercised a genuine live edit to an 80-character title and opened a neighboring card by coordinates.  
Flow: works. The defect concerned the reliability of the regression measurement.  
Live with it: no (TEST COVERAGE). A passing measurement could previously miss the required long-title layout.  
When: now, fixed

## Batch checks

### Tests-first history

| Story | Initial tests | Implementation | Corrective tests and implementation |
| --- | --- | --- | --- |
| STR-43 | 08aefa2 | 90b1143 | 15927a5 precedes 3639149 |
| STR-44 | a316d9d | e469c03 | Separate locator and scheduler corrections |
| STR-45 | 83f1546 | 907e7a3 | No later locked assertion change |
| STR-46 | 6565dbf | e8d109b | 1fbb597 precedes 0b79ccc |
| STR-47 | 33ddd05 | da15446 | f748d14 precedes 36cf265 |
| STR-48 | a43b5de | 8c16b79 | 3d16c82 isolates the verifier fixture |
| BUG-405 | 3b7dfb3 | 5434970 | 7f070f5 precedes 82b5bf9 |

Every initial tests commit precedes its implementation. The additional regression commits precede the corresponding corrective implementations. I found no story whose first tests arrived after its application code.

### Data, access and compatibility

The invitation migration follows 0005_payment_event_order and agrees with the ORM foreign key. The upgrade preserves invites by setting an erased issuer reference to null. The downgrade creates an anonymous, login-less issuer only when detached invitations require one. Independent STR-47 QA exercised a populated downgrade and re-upgrade.

A re-upgrade can retain the synthetic issuer row. Invitations already erased by the previous cascading schema cannot be recovered through this migration.

Registration retains token validation, expiry, single-use enforcement, invitation-address matching and insert-time uniqueness checks. The member home example remains owner-scoped.

The audit enrichment retains the administrator dependency and the six-field default response. The link uses the matched auction UUID. The public cancellation record retains its generic wording and sealed bid data. No private audit reason is added to that destination.

The public live payload remains limited to price, bid count and deadline. Complete reads supply authoritative listing information. The shared card implementation retains the private permission boundary. BUG-408 records the separate saved-state consequence.

The scoped verifier notice identifies the required standalone source files. No verifier algorithms, evidence rules or cryptographic checks changed.

I found no additional cross-account authorization failure, exposed secret, irreversible loss introduced by the migration, duplicated auction decision logic or incompatible application ownership change.

### Protected paths and bug records

No protected kit, rule, agent configuration, workflow, release configuration, listed check script or `Full tests on:` setting changed.

New BUG-386 through BUG-409 records contain their When lines. BUG-402 and BUG-409 were introduced with their original later dispositions. No existing bug loses its When line, changes to later or gains founder words.

The recorded closures have corresponding implementation changes and independent verification. BUG-213 remains open. The existing BUG-169 and BUG-399 records retain the earlier batch findings.

No newly filed open bug requires an increased severity under the defect guide. The two later test findings do not establish a repeated CI failure or an application failure.

### Independent verification evidence

The latest BUG-405 QA report, `.pod/reports/BUG-405-qa-20261231T105339Z.md`, records 731 passing checks with no failures.

- 356 Python tests, 15 Node tests and 346 Chromium tests through the ordinary test gate.
- Four independent seller-edit and reconnect walkthroughs.
- Ten focused browser repeats.
- The scheduler inventory selected 346 distinct browser tests across 63 spec files exactly once.
- The exact scheduler restorations and test lock passed.
- Both seasonal Won cases passed in the clean full run.

The earlier independent story reports cover the registration, bidding, auction views, phone selling, invitation migration, administrator audit, receipt and offline verifier matrices. Their outstanding qualifications are retained above.

These results are supplied evidence. This read-only review ran no tests.

## Notes

- STR-43 and STR-47 interact in fixture cleanup. api/tests/test_final_check_registration_feedback.py:86–105 and api/tests/test_join.py:38–50 delete fixture users, which can leave detached synthetic invitations after migration 0006. Explicitly remove the owned invitation rows under guides/tests.md rule 4.
- STR-43’s simultaneous sign-up validation matrix identifies REQ-1 AC1. The corresponding validation messages are in REQ-1 AC2.
- The extra regression commits for STR-43, STR-46, STR-47 and BUG-405 cover reviewed corrections and precede those corrections.
- The additional application and test paths outside individual story file lists are explained by the build reports, including response mapping, header forwarding, generated client ownership, fixture isolation and separate regression files.
- The trusted documentation snapshot contained the PRD, spec and mockup. No additional design or feature files were present.
- This review used the supplied diff and read-only file inspection. No browser, server, installation or test command ran. The launcher will save this report to the requested report path.
