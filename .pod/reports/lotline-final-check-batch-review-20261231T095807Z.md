role: batch-review
story: lotline-final-check
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-31T09:58:08Z
finished: 2026-12-31T10:07:12Z
exit: 0
tokens: input=6105759 cached=5773228 cache_write=0 output=16449
turns: 1
cost_usd: 5.63
verdict: changes
commits:
tests:
screenshots:
---
Conflicts: none

## Batch review

Reviewed STR-43 through STR-48 against the supplied batch diff, trusted stories, PRD, spec, mockup, stack rules, and the independent review and QA reports.

Two findings block the batch. Live auction cards can combine a seller’s old listing title with the newly edited price. The initial STR-44 scheduler registration also fails the locked-test rule. The later fixture isolation remains justified.

Five additional findings need release decisions, including extensions of BUG-169 and BUG-399.

## Locked-test rulings

test-change: 2e4deba invalid The added glob changes an existing locked scheduler outside a whole new test or its own helper. The existing publishing glob could already schedule this fixture after catalog readers.

real code: 2e4deba Leave the original publishing list intact and put the unchanged regression in web/e2e/final-check-auction-views/live.spec.ts, selected by the existing **/live.spec.ts glob. Preserve the application’s ascending deadline order. Retain the separately justified isolation from 0b30034 through the locked-test process.

test-change: 1bb0e02 valid The isolated database check retains exact revision and database identity assertions. Installing only revision 0005 would omit the required invitation migration.

test-change: 963b5ca valid The fresh development setup still checks the exact database name, revision and hooks. The previous revision pin would require stopping setup below head.

test-change: 0b30034 valid The dedicated single-worker project prevents concurrent publishing fixtures from displacing the Featured test lot. It preserves test selection and assertions. Prioritizing that lot in production would violate REQ-6 AC2.

test-change: f748d14 valid The browser test moves byte for byte into an existing publishing glob. The API tests retain authorization, privacy and exact auction identity checks while enforcing the approved six-field default response. The original additional field contradicts STR-47’s approved API ownership decision.

test-change: 86dbc46 valid The founder-approved relative anchor selector retains the matching article, Watch button role and exact pressed-state assertion. The restored selector found zero buttons at both widths. Adding nested articles would break the existing single-result catalog checks.

test-change: 3d16c82 valid The temporary directory and guaranteed cleanup preserve every verifier assertion. The old fixture stranded an incomplete TypeScript source copy inside the web project, breaking the next build.

The launcher verified exact restorations of 352b30f by e3b0a8e and 748ad27 by 97849d4. Neither requires another ruling.

## Findings

### 1. Live cards show the edited price under the previous listing title

STR-44, STR-9 and STR-32  
web/lib/live.ts:150–167  
web/components/catalog/gallery.tsx:118–129, 143–156, 193–211  
api/app/auctions/lifecycle.py:202–258

Severity: critical  
Category: core-flow  
Breaks: REQ-2 AC3 permits the owner to “edit or cancel an open listing before the first accepted bid.” REQ-6 AC3 requires “Cards show image, title, current price, bid count, deadline and watch state.” REQ-5 AC2 requires “Show the latest state without requiring a reload.”  
Chance: normal. A shopper follows a live unbid listing while its seller corrects the title and starting price through the ordinary Edit listing flow.  
Proof: read. The seller can change the title and starting price together. The live endpoint reads the updated title and category in api/app/listings/catalog.py:92–93. An unchanged bid count triggers a complete read in web/lib/live.ts:372–383. The card update then spreads `initial` and copies only the price, count, dates and status. For example, a seller correcting “Pair of chairs” at $100 to “One chair” at $60 leaves the open card advertising “Pair of chairs” at $60. Featured, Browse, Watchlist and their accessible labels consume that stale title. Successful reconnects repeat the same merge.  
Flow: broken. The live catalog gives incorrect information about the item offered at the displayed price. The detail page can show the corrected title, but nothing warns the shopper that the card is wrong. No simple workaround for the silently stale view.  
Live with it: no (MISLED). Shoppers can evaluate or save a materially different item from the one described by its current public listing. The existing bid-review protections do not correct the catalog representation.  
When: now

Copy the current public listing fields needed by the card from the authoritative read, including title and category. Preserve the session-specific permission and watch boundaries. Cover an ordinary pre-bid seller edit with Browse, Featured, Watchlist and detail already open, followed by reconnection.

### 2. The initial STR-44 publishing registration changes a locked shared scheduler unnecessarily

STR-44 and STR-26  
web/playwright.config.ts:13 in 2e4deba  
Supplied diff, lines 3–23

Severity: medium  
Category: test  
Breaks: AGENTS.md requires that “If correct code could pass the test as written, the test is right” and that an invalid locked-test change is put back. The additions-only instruction requires every added line to belong to a whole new test or a helper it brings.  
Chance: normal. The launcher evaluates this commit whenever it reviews the supplied batch history.  
Proof: read. The sole added line inserts `**/final-check-auction-views.spec.ts` into the shared `publishing` array. The trusted configuration has no registry exemption for that file. The existing `**/live.spec.ts` glob already runs matching story-local specs after catalog readers, as demonstrated by STR-45’s web/e2e/final-check-bid-presentation/live.spec.ts. The same reasoning led to the exact put-back of STR-47’s 748ad27. The later 0b30034 addresses the separate problem of competing publishing workers. It removes the original array entry while also changing project ordering and does not record an exact restoration of 2e4deba.  
Flow: works. The final scheduler isolates the Featured fixture and retains the assertions. The unresolved defect concerns the locked-test history.  
Live with it: no (TEST LOCK). The original registration remains an invalid listed change under the kit rule.  
When: now

Use the exact put-back process for 2e4deba. Preserve the independently justified fixture isolation, the founder-approved locator and all regression coverage in separate test-only changes.

### 3. A leader’s increase review loses the live accepted-bid count

STR-44, STR-45 and STR-11  
web/components/auction/bid-review.tsx:40, 70–75, 88–93  
web/components/auction/bid-form.tsx:225–237  
web/components/auction/live-status.tsx:239–249

Severity: medium  
Category: prd  
Breaks: REQ-5 AC1 says “Every open view gets the same public price, bid count and deadline within one second of a committed change.”  
Chance: normal. A leading bidder reviews an increase while more than two minutes remain, as permitted by REQ-3 AC4.  
Proof: read. The previous review rendered Accepted bids whenever a position existed. STR-45 now gates the count on `position && (!raising || extended)`. A leader reviewing an ordinary increase has a position, `raising` is true and `extended` is false. The review replaces the regular detail panel. Another accepted bid can increase the public count and price while leaving the reviewer in the lead. The fresh price reaches the review, but the count remains absent. The new leader regression checks the acceptance count only after confirmation.  
Flow: works. The bidder can review the maximum, price and time and confirm correctly. The required live count is missing while deciding whether to confirm.  
Live with it: no (PRD). The leader loses public activity information required by REQ-5 AC1. The approved increase wording can coexist with the count.  
When: release

Separate the count’s visibility from the leader-specific standing presentation. Exercise a competing bid that leaves the reviewing bidder in the lead, without extending the deadline.

### 4. An interrupted detail view can report an extension that never occurred

STR-44, STR-9 and STR-11  
web/lib/live.ts:196–214, 224–240  
api/app/auctions/live.py:48–70  
api/app/auctions/lifecycle.py:210–246

Severity: medium  
Category: prd  
Breaks: BUG-391 acceptance requires preserving live behavior “without showing the extension on a lot that has not extended.” REQ-4 AC1 defines an extension as a bid accepted with less than two minutes remaining.  
Chance: occasional. An observer loses the connection while the seller lengthens an unbid auction and a member subsequently places its first ordinary bid.  
Proof: read. A seller can change a one-day listing to three days before its first bid. A subsequent ordinary bid increases the count without creating an extension event. The full reconnect read correctly returns `extended: false`, the later deadline and the increased count. The client nevertheless infers an extension from the two changed values. It retains that result through `view.extended` on later reads. web/components/auction/live-status.tsx:260–270 displays Bidding extended. A fresh visitor gets the correct unextended state.  
Flow: works. The actual deadline, price and bid acceptance remain correct. The observer receives an incorrect explanation of the deadline.  
Live with it: no (MISLED). Observers can be told that bidding triggered an extension when a seller edit changed the schedule.  
When: release

Use the recorded extension state when a matching complete snapshot supplies it. Preserve immediate handling of genuine extension frames and compatibility with older API responses that omit the field.

### 5. BUG-169 also affects the new live cards after a bid and administrative cancellation

STR-44, STR-47, STR-11 and STR-19  
web/lib/live.ts:163–173, 369–386  
api/app/auctions/live.py:89–94, 127–139, 176–185  
api/app/routers/live.py:79–87

Severity: medium  
Category: core-flow  
Breaks: STR-44 requires “Browse, Featured and Watchlist cards keep price, bid count, deadline and status current while the page is open.” REQ-11 AC2 says “An open lot with bids becomes Cancelled.”  
Chance: occasional. A slow viewer’s queued bid update is replaced by the cancellation update before the socket sends it.  
Proof: read. The per-viewer mailbox holds one frame and replaces an undelivered frame. The public payload contains price, count and deadline. Every card, including a signed-in member’s Watchlist card, uses `isBidder: () => false`. After the initial refresh, a combined increased-count frame can take the direct update path without fetching status. The prior Live status survives even though the administrator’s cancellation record exists. BUG-169 records independent STR-19 QA reproducing this delivery sequence on signed-out detail. STR-44 extends the affected path to the new cards.  
Flow: broken. The shopper can continue seeing a cancelled auction presented as Live until a later boundary or reconnection. No warning identifies the stale state and no simple workaround applies.  
Live with it: no (MISLED). The catalog can advertise a lot that has already been removed. The server still refuses bids against the cancelled lot.  
When: release

Extend BUG-169 to Browse, Featured and Watchlist. Exercise delivery of only the final snapshot after a bid followed by removal. Preserve the approved public WebSocket payload.

### 6. BUG-399 extends to Most bids and Ending soon ordering

STR-44 and STR-7  
web/components/catalog/gallery.tsx:80–90, 143–148  
api/app/listings/search.py:65–76

Severity: medium  
Category: prd  
Breaks: REQ-6 AC2 requires “Live browse initially sorts by Ending soon. Also offer Newest, Most bids, Lowest price and Highest price.”  
Chance: normal. A shopper leaves Most bids selected while another auction receives additional bids, or leaves Ending soon selected while a near-deadline auction extends.  
Proof: read. The server orders by `bid_count` or `ends_at` before pagination. The new live callback replaces each row at its original index. Two auctions originally ordered by three and two bids remain in that order after the second reaches four bids. An extended first auction likewise stays ahead of another auction whose deadline is now earlier. Featured continues consuming the original first three indexes. BUG-399 already records the equivalent price-filter and price-order failure observed by STR-44 QA.  
Flow: works. The current values are visible and submitting the selected search again obtains the correct order.  
Live with it: no (PRD). The selected ordering can disagree with the current public auction values.  
When: release

Expand BUG-399’s acceptance to cover all mutable sort keys and page membership. Reconcile against the server’s ordered results where an off-page lot could enter the current page.

### 7. Open cards retain an outdated saved state after a same-session watch change

STR-44, STR-13 and STR-32  
web/lib/live.ts:26–48, 141–167  
web/components/watch-toggle.tsx:18–25, 40–54  
web/components/catalog/gallery.tsx:118–131, 193–212

Severity: medium  
Category: prd  
Breaks: REQ-7 AC1 says “Watchlist and other views reflect the same saved state.” STR-13 requires that removal updates all views.  
Chance: occasional. A member has Browse and Watchlist open in separate tabs of the same session and unwatches a lot in one tab.  
Proof: read. The watch action refreshes the initiating router. The other tab’s focus check compares the session token, which is unchanged. Even a complete subsequent live refresh reads the current `watching` value from api/app/listings/catalog.py:73, 112 and discards it when rebuilding the card from `initial`. An already-open Watchlist can still show the removed lot as saved, and Browse can retain the pressed heart. The STR-44 regression navigates to a freshly loaded Browse page after unwatching, so it does not exercise this path.  
Flow: broken. The other open view silently reports an obsolete saved state. No simple workaround for the stale view.  
Live with it: no (MISLED). The member can believe a lot remains saved after successfully removing it.  
When: release

Refresh saved state and Watchlist membership within the same authenticated session. Preserve the protection against adopting another account’s permissions or saved state from an outstanding background request.

## Earlier findings and dispositions

The following findings were already recorded by the independent story reviews or QA. Their original dispositions remain applicable except for the additional scope identified above.

### Fixed during the batch

- STR-43, BUG-386 and BUG-394 — When: now, fixed. The home example remains owner-scoped. The follow-up at api/app/accounts/registration.py:101–110 checks a normalized taken name alongside other invalid fields after validating the invitation. The insert-time uniqueness check remains.
- STR-44, BUG-194 — When: fixed in this batch. The cards now receive ordinary bid, deadline, extension and settlement changes. The independent QA evidence covers connected settlement and recovery from a missed extension. Findings 1, 5–7 identify additional update cases.
- STR-44, BUG-391 and BUG-392 — When: now, fixed for the reported fresh-entry extension and ordinary My bids navigation cases. Finding 4 and BUG-401 remain separate edge cases.
- STR-44, original Watchlist locator and Featured fixture race — When: now, fixed. The original locator was restored, the founder-approved correction was subsequently applied, and the dedicated project prevents competing writers. Finding 2 concerns the earlier registration commit.
- STR-45, BUG-387 and BUG-390 — When: now, fixed for formatted maximums and the ordinary leader-increase presentation. Existing competing-bid presentation issues remain tracked.
- STR-46, BUG-389 and the first review’s Preview overlap — When: now, fixed. web/components/sell/draft-form.tsx:26–48 and web/components/sell/form.module.css:81–97 reserve space for Preview. Re-review and QA documented reachable fields and unobscured errors.
- STR-47, BUG-267 — When: fixed in this batch. Migration 0006 preserves invitations by detaching the issuer. The original email, expiry and used state remain authoritative.
- STR-47, BUG-393 and the earlier scheduler violation — When: now, fixed. The audit link resolves the distinct auction UUID through an authorized removal row. The locked scheduler was restored exactly and the browser regression relocated.
- STR-48, BUG-388 — When: now, fixed. The shared located-receipt presentation links to the matched lot across the four recorded entry paths.

### Previously filed findings still open

| Bug | Story and location | Severity | Category | Disposition |
| --- | --- | --- | --- | --- |
| BUG-395 | STR-43, web/components/account/registration-form.tsx:42–51. An older API’s 422 string loses inline feedback during rollback. | medium | prd | When: release |
| BUG-396 | STR-45, web/components/auction/bid-form.tsx:241–245. A competing price change before confirmation can suppress the accepted-increase wording. | medium | visual | When: release |
| BUG-397 | STR-45, web/components/auction/bid-outcome.tsx:95–114, 163–168. Updated standing removes the original raise explanation. | medium | visual | When: release |
| BUG-398 | STR-45, web/components/auction/bid-review.tsx:85. The private maximum has a different font weight. | medium | visual | When: release |
| BUG-399 | STR-44, web/components/catalog/gallery.tsx:83. Live updates retain the previous filtered results and price order. See finding 6. | medium | prd | When: release |
| BUG-400 | STR-44, web/components/catalog/gallery.tsx:40. Device clock skew can make a live card disagree with detail. | medium | prd | When: release |
| BUG-401 | STR-44, web/components/auction/my-bids-list.tsx:109–115. New-tab navigation bypasses the My bids return context. | medium | visual | When: release |
| BUG-402 | STR-44, web/e2e/final-check-auction-views.spec.ts:70. The automated timing window starts after the fixture exits. | medium | test | When: later |
| BUG-403 | STR-44, web/components/auction/live-status.tsx:260–270. The extension notice omits the outbid wording already shown elsewhere in the panel. | low | visual | When: release |
| BUG-404 | STR-46, web/components/sell/draft-form.tsx:34–48. Preview changes visual position during phone scrolling. | medium | visual | When: release |
| BUG-213 | STR-48, web/components/verify/result-checks.tsx:250–257. The linked public archive predates the approved scoped MIT notice. | medium | prd | When: release |

No newly filed open bug requires a severity increase under the defect guide. BUG-402 records a meaningful timing coverage gap. The independent STR-44 QA measurements supplied separate evidence that the sampled updates met the approved window.

BUG-213 remains open as STR-48 expressly requires. STR-48-qa-20261231T092123Z.md reports that the source downloaded from public main ran the documented command, while archive revision 15ed1f5 lacked the approved notice. The candidate includes tools/verifier/LICENSE. Verify the licensed public archive and documented command after publication before closing the bug.

## Batch checks

### Tests-first history

| Story | Initial tests | Implementation | Follow-up |
| --- | --- | --- | --- |
| STR-43 | 08aefa2 | 90b1143 | 15927a5 precedes 3639149 |
| STR-44 | a316d9d | e469c03 | Separate test-only scheduler and locator commits |
| STR-45 | 83f1546 | 907e7a3 | No later locked assertion change |
| STR-46 | 6565dbf | e8d109b | 1fbb597 precedes 0b79ccc |
| STR-47 | 33ddd05 | da15446 | f748d14 precedes 36cf265 |
| STR-48 | a43b5de | 8c16b79 | 3d16c82 isolates the test fixture |

Every story’s first tests commit precedes its implementation. STR-43 and STR-46 added separate regression commits before their corrective implementations. STR-47’s revised audit contract also has a tests-first commit.

### Data, access and compatibility

The invitation upgrade follows 0005_payment_event_order and updates the ORM foreign key consistently. STR-47 QA reports an exercised populated downgrade and re-upgrade. The downgrade assigns detached invitations an anonymous, non-login issuer to satisfy the previous schema. Re-upgrade can retain that synthetic row. Invitations erased before migration cannot be recovered.

The registration changes retain token validity, expiry, single-use and address checks. The audit enrichment retains the admin dependency and default response shape. The canonical cancellation link uses the matched auction UUID. The public record continues to exclude the restricted removal reason.

The WebSocket payload remains limited to the approved public fields. The generated client contains the additive extension state. The shared card refresh preserves the existing account-permission boundary. Findings 1 and 7 address separate consequences of retaining initial card values.

I found no additional cross-account authorization failure, exposed credential, irreversible migration loss or conflicting application ownership in the supplied change.

### Protected files and bug records

No protected kit, rule, agent configuration, workflow, release configuration, listed check script or Full tests on setting changed.

The newly filed BUG-386 through BUG-404 records include their When lines. The supplied change contains implementation support for the recorded closures. BUG-402 is a newly filed test finding with its original later disposition. I found no change requiring an ask finding under the bug-file rules.

## Notes

- STR-43 and STR-47 interact in test cleanup. api/tests/test_final_check_registration_feedback.py:86–105 and api/tests/test_join.py:46–50 delete fixture users. Under 0006 this can leave detached synthetic invitations in the disposable database. Delete the owned invitation rows explicitly to satisfy guides/tests.md rule 4.
- web/e2e/catalog.spec.ts:237–257 substitutes the maximum-length title only in the Browse response. Preserve the long-title layout coverage when implementing authoritative card-title refresh.
- STR-43’s matrix labels simultaneous sign-up validation REQ-1 AC1. The applicable validation messages are in REQ-1 AC2.
- The additional application and test paths outside individual story Files lists are explained by the build reports, including home response mapping, proxy header forwarding, generated client changes, fixture scheduling and separate regression files.
- The trusted documentation snapshot contained the PRD, spec and mockup. No additional design or feature files were present.
- This was a read-only batch review. No browser, server, installation or test command ran. Runtime observations and screenshots cited above come from the supplied independent review and QA reports.
