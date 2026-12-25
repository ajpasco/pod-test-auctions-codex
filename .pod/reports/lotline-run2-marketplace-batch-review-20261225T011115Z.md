role: batch-review
story: lotline-run2-marketplace
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-25T01:11:15Z
finished: 2026-12-25T01:17:44Z
exit: 0
tokens: input=5689100 cached=5391182 cache_write=0 output=10610
turns: 1
cost_usd: 4.96
verdict: pass
commits:
tests:
screenshots:
---
Reviewed STR-6, STR-7, STR-8, STR-9, STR-13, STR-18 and BUG-142 against the supplied batch diff, trusted requirements, architecture, mockup, stack rules, backlog and independent review and QA reports. This was a static review. No commands ran tests or started services.

Every initial test commit preceded its implementation. All nine outstanding locked-test changes are valid. The launcher verified the exact restoration of 97b3132 by dc58953.

The combined batch supplies working seller-management destinations, resolves the ordinary photo-worker starvation issue and restores sign-in after a pause. The founder’s STR-18 ruling resolves the earlier same-action moderation blocker. No open batch bug requires a higher rating under the approved severity rules.

No critical or high defect was established. The following findings remain for the backlog and founder review.

## Backlog findings

fix — STR-8, STR-9 — api/app/auctions/lifecycle.py:175–223, api/app/listings/manage.py:15–22 and web/components/sell/manage-listing.tsx:54–80.

A seller retry after a lost edit response submits every original field without a reviewed revision. If another tab has since changed the price or started the scheduled lot early, the retry can undo that decision, including returning a Live lot to Scheduled. An identical retry also appends another permanent edit event. Check the reviewed revision under the auction lock and make repeated submissions harmless. Cover both outcomes under REQ-12 AC1.

Severity: medium
Category: core-flow
Workaround: Reload Seller listings and check the current terms before resubmitting an uncertain edit.

fix — STR-7, STR-9, STR-13 — api/app/auctions/lifecycle.py:226–229, api/app/listings/catalog.py:67–69 and web/components/catalog/gallery.tsx:33–54,125–126.

Cancel a watched lot before its deadline and reload Watchlist. Cancellation records closed_at while preserving ends_at. The shared card displays Cancelled alongside “Closed” and the original future deadline. Return the actual cancellation time or omit that timestamp for cancelled lots.

Severity: medium
Category: prd

fix — STR-8, STR-9 — api/app/auctions/lifecycle.py:52–61 and web/components/sell/preview.tsx:68–79.

After publication succeeds but its response is lost, cancellation through another tab leaves the original publication revision valid. Retrying Publish returns the cancelled auction. Confirmation labels every non-scheduled status Live and displays a start time. Render the returned lifecycle state explicitly and cover this sequence.

Severity: medium
Category: prd

fix — STR-8, STR-9, BUG-134 — web/components/sell/draft-form.tsx:65–78 and web/lib/format.ts:30–32.

Refreshing a changed preview duplicates local-time conversion outside the shared formatter. setMinutes applies local daylight-saving rules during conversion. A New York scheduled start of March 14, 2027 at 3:30 AM can reappear as 4:30 AM in Edit. Extend BUG-134 to cover this spring transition and reuse localDateInput under Next.js rule 6.

Severity: medium
Category: prd

fix — STR-8 — web/components/sell/draft-form.tsx:124–132 and api/app/listings/drafts.py:217–250.

A lost response after initial draft creation leaves the browser without the committed draft ID. Retry creates another draft and another set of waiting photo records. The first draft becomes unreachable through the form. Give repeated creation attempts a stable submission identifier and verify that one uncertain submission leaves one draft.

Severity: low
Category: prd

fix — STR-18 — web/e2e/admin-accounts.spec.ts:30–37.

The browser regression covers sequential suspension and restoration. Both widths omit the two prepared confirmations producing one audit row and the stale reversal showing “Account access changed” followed by Back. Preserve the founder-approved same-action behavior and automate the remaining browser cases required by STR-18.

Severity: medium
Category: test

fix — STR-8, STR-9, BUG-79 — api/app/routers/listings.py:21–52, api/app/routers/seller_listings.py:27–48 and api/app/main.py:183–193.

The activated listing operations retain FastAPI’s default array-shaped validation contract. Actual failures return string details or field dictionaries, including api/app/auctions/lifecycle.py:182. The generated client handles these through generic parsing. Extend the existing contract correction to document the actual error shapes and verify them against live responses.

Severity: medium
Category: prd

fix — STR-6, STR-8, STR-18, BUG-81 — api/app/routers/contracts.py:28–29,50–68,118–120.

Obsolete PasswordReset, ListingDraft, PhotoUpload, PhotoUploadTarget and AuditAction definitions remain after their routes acquired separate active models. Their incompatible field shapes extend the existing unused-contract problem. Remove the unused definitions while preserving the active generated contracts.

Severity: low
Category: prd

fix — STR-7, STR-8 — api/app/fixtures/catalog.py:225–236, api/app/db/features.py:174 and api/app/auctions/lifecycle.py:78–86.

Catalog fixtures insert explicit unique lot numbers without advancing the PostgreSQL identity sequence. Repeated publication in a persistent seeded database eventually collides with a fixture number and fails. Reserve a separate fixture range or advance the sequence safely after seeding. This concerns local fixtures.

Severity: low
Category: prd

## Founder findings

founder — STR-0, STR-8, BUG-127 — checks/lint:10–11.

Commit 7b9c34a exempts CVE-2026-137940 from pip-audit. The founder approved this single Pillow exception while a fixed release is unavailable. Retain BUG-127 and its ImageMath restriction until STR-27 updates the dependency and restores the plain audit.

Severity: medium
Category: deploy

founder — STR-0, STR-8 — checks/lint:8.

Commit e820cd4 adds --no-cache to Ruff. The configured checks remain enabled. Reported because AGENTS.md requires founder visibility for check-script changes.

Severity: low
Category: test

## Locked-test rulings

test-change: acd63b6 valid The active PATCH correctly refuses a missing draft with 404. Owned-draft forwarding and readback preserve body coverage.

test-change: 1085078 valid The original terminal storage failure and seller repair expectations contradict the approved internal publication retry. Pre-publication correction remains covered.

test-change: 4eaf81a valid Scoping the alert to its affected card preserves the retry assertion and accommodates the accessible Next.js route announcer.

test-change: b0c4114 valid Pure additions establish fixture chronology and verify the active identity after overlapping account entry.

test-change: eb8579d valid Required Ruff import sorting changes no assertion or behavior.

test-change: 7cef4a3 valid The reviewed revision prevents delayed moderation reversals. The revised tests retain successful operations and explicitly reject unversioned changes.

test-change: 6b9ab10 valid Numeric loopback preserves actual query-host delivery under the database isolation guard. Separate assertions retain localhost parsing coverage.

test-change: 338c08e valid Pure additions exercise photo queue recovery after worker pruning.

test-change: 8b40f9e valid Pure additions exercise open-tab sign-in recovery at both required widths.

## Findings set aside

set aside — STR-18 — api/app/admin/accounts.py:84–93.

An already-satisfied moderation request succeeds without changing state or appending another audit row. The founder expressly approved this behavior in STR-18.md:44–50. A stale request reversing a later decision still encounters the revision check.

Severity: low
Category: prd

set aside — STR-1, STR-7 — api/app/routers/catalog.py:14–20 and docs/spec.md:262.

The catalog response changes from an array to paginated results. The previous production handler refused service, and the supplied evidence establishes no deployed catalog consumer requiring that placeholder shape. Reassess compatibility when rolling between operational releases.

Severity: low
Category: deploy

## Existing findings and batch checks

BUG-119 retains its founder-approved operator recovery and STR-27 alerting requirement. BUG-133 and BUG-134 retain their existing seller retry and scheduling work. BUG-139 and BUG-140 retain the worker recovery edge cases. BUG-143 and BUG-144 retain sign-in feedback and keyboard-focus work.

The supplied diff contains no migration, kit, stack-rule, agent-configuration, workflow, release.config or Full tests on change requiring another founder finding.
