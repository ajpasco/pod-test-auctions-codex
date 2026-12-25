# STR-27 launch scorecard · 25 December 2026

**HOLD.** Release needs zero failed or missing proofs, verification of every closed lot, a completed invited live event and a separate founder decision. Keep [the operator record](record.json) with the redacted artifacts for each build. Run `python3 load/proof.py docs/proofs/record.json` from the root. A nonzero exit lists the holds. This checks supplied measurements and attestations. Review their original evidence before approving any status.

## Scope and cost

Run 2 through base `2d9889a`. [52 merged PRs](https://github.com/ajpasco/pod-test-auctions-codex/pulls?q=is%3Apr+is%3Amerged) include [baseline #9](https://github.com/ajpasco/pod-test-auctions-codex/pull/9), [foundation #27](https://github.com/ajpasco/pod-test-auctions-codex/pull/27), [marketplace #38](https://github.com/ajpasco/pod-test-auctions-codex/pull/38), [bidding #48](https://github.com/ajpasco/pod-test-auctions-codex/pull/48), [verification #55](https://github.com/ajpasco/pod-test-auctions-codex/pull/55) and [payments #64](https://github.com/ajpasco/pod-test-auctions-codex/pull/64). See [the reports](../../.pod/reports/) for independent findings, failures and retries. `./cost` before the initial build reported $318.30 and before the local follow-up reported $333.74 with one unknown and two unrecorded costs. Refresh at the batch PR. The architecture's $15 per month is an estimate.

| Environment | Evidence |
| --- | --- |
| GitHub | [PR #64 checks](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51813219625) at head `903a42c` passed test, lint, types and secret scan. [Lock](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51813219790) passed. On STR-27 [draft #65](https://github.com/ajpasco/pod-test-auctions-codex/pull/65), all five checks passed at `7b35c9f` on [the exact retry](https://github.com/ajpasco/pod-test-auctions-codex/actions/runs/51826567563/attempts/2). The [first attempt](../../.pod/reports/STR-27-ci-20261225T181015Z.md) stopped on a CSRF setup 503 before bidding. [BUG-83 #66](https://github.com/ajpasco/pod-test-auctions-codex/pull/66) passed all five on `b062029` and merged into the launch batch. Recheck the combined candidate at its own exact head. |
| Local | Apple Silicon, Compose 5.8.1, PostgreSQL 18.7, Python 3.14.10, Node 22.23.5, Chromium and k6 1.5.0. `checks/test` passed 276 Python, 15 Node and 96 browser tests including account recovery. `checks/lint` and `checks/types` passed with the approved Pillow exception. |
| External | No host, credentials, monitoring inbox or participants used. [Remaining evidence and access](founder.md). |

## How to reproduce

Use a clean worktree with the README prerequisites, default local settings and no preloaded production values. Run commands from its root. Except for the web-only payload check, each `load/run` mode starts a new worktree-specific test project, round-trips migrations, then removes only its own database. Run sequentially with the full ten-port allocation free. The scripts use the existing locked feature tests and the [new tests](../../tests/proofs/). Keep k6 on PATH and allow at least 4,096 open files. Never publish the scratch files or request headers.

```sh
checks/lint
checks/types
checks/test
load/run local
load/run rush
load/run restart
load/run live
load/run scale
load/run samples
load/run payload
```

The last web build must match `git rev-parse HEAD`. For rollback, use a clean candidate checkout after `checks/test` and the previous compatible revision. The rehearsal loads each API and worker from its own source root with the candidate's locked Python interpreter. Verify identical Python dependencies first. Build each Next.js app with its own locked install. Turbopack rejected an external symlink in [QA](../../.pod/reports/STR-27-qa-20261225T165851Z.md). The archived build passed using the commands below (BUG-279). Use a fresh worktree if the old artifact already exists.

```sh
set -e
export OLD_SHA=$(git rev-parse 2d9889a)
git diff --exit-code "$OLD_SHA" HEAD -- api/uv.lock api/pyproject.toml
mkdir -p .pod/baseline
mkdir .pod/baseline/old
git archive "$OLD_SHA" api/app web | tar -xf - -C .pod/baseline/old
npm --prefix .pod/baseline/old/web ci --no-audit
(eval "$(bin/setup env test)" && BUILD_SHA="$OLD_SHA" npm --prefix .pod/baseline/old/web run build)
npm --prefix web ci --no-audit
(eval "$(bin/setup env test)" && npm --prefix web run build)
load/run handoff
```

## Published matrix

Paths below are relative to `api/tests/test_*.py` or `web/e2e/*.spec.ts` in `checks/test` unless an additional command is named. Local passes use synthetic accounts and local mail, publication and payment adapters.

| PRD proof | Input, execution and observed outcome |
| --- | --- |
| Last-second rush | `load/run rush` observes the unchanged `bid_races::test_final_second`. Fifty concurrent authenticated CSRF setups returned 200. Four submissions per account in the last second produced 184 HTTP 200 and 16 HTTP 422. All 184 receipt and maximum pairs matched storage. No 503. In the follow-up the slowest CSRF response took 1,080.73 ms. The same lot settled once after its final two-minute extension, within one second. The highest accepted maximum (earliest acceptance breaks a tie) matched the stored winner, buyer order and public sale to Bidder 50 for $1,100 (BUG-276). |
| Restart at the close | `load/run local` runs `close_recovery` with two extensions, exact equality, +1 μs, downtime, three racing closers and retry. Both controls settled once at $125 with the same two accepts and one message each. `load/run restart` stopped the real worker across the final extension. Porsche closed 0.385 s after process launch with 49 bids unchanged, Bidder 16, $129,025, one order and one Won and Sold each after another restart. Seven terminal logs passed. With Leica also allowed to settle, the full snapshot contained 68 bids, 68 receipts and two orders. |
| Seller’s own bid | `bidding::test_gates_and_shared_limits` refused the seller's $105 request with 403. No acceptance. |
| Near and exact ceiling | `load/run local`, `test_ceiling` twice. Two equal maxima produced final prices of 99,999,999 and 100,000,000 cents. Hosted charges, splits and provider confirmation clock are [founder holds](founder.md). |
| Repeated payment event | `payment_reconciliation::test_three_signed_confirmations` submitted local Checkout and delivered three copies. One settlement, including $129,025 split into $6,451.25 fee and $122,573.75 net, and $1.10 split into $0.06 and $1.04. |
| Delayed timely payment | `payment_expiry`, `payment_reconciliation`, `deletion` and browser `payment-outcomes` passed. Whole and fractional starts, renewal and −1/0/+1 second events, repeat correction, profile counts, seller authorization, unsent suppression, opted-in/out delivery and both detached parties. Provider semantics remain open. |
| Tampered log | `closed_export` and browser `verify-closed` changed isolated evidence. Both verifiers rejected the changed bid and retained separate outcomes. |
| Cross-account permissions | `load/run local`, `test_permissions`. Two confirmed members. Public lamp and profile returned 200. Other-member seller controls, draft update/preview/publish, checkout, order, admin contact and targeted preferences were refused. Session email is self-only even with another ID. Owner reads unchanged, including persisted draft fields, ordered photos and recomputed revision (BUG-277). Admin contact search authorized. |
| Live maximum privacy | `bidding`, `receipts`, `live` and `closed_export` covered bidder, rival, admin, seller and visitor. Only owner views showed the private cap. Public frames, receipt and log stayed sealed until legitimate reveal. |
| Leader raises after a tie | `bidding`, `closing`, `live`, `verify-closed`. $100 lamp, $105 twice then $110 stayed at $105. Separate competition at $110 retained earlier leader. Both replays agreed on lot 1198. Observer extension and reconnect were checked separately. |
| Public identity disclosures | `ratings`, `admin_cancellation`, `publication` and browser `ratings`. Identifying comment rejected with draft retained. Private reason retained in audit, absent from public record and mail. |
| Cancel an auction with bids | `admin_cancellation`, `publication`, `verify-cancelled` and `load/run samples`. One event and one message per bidder, no sale, matched local copy on retry. Leica 1268 retained title and 19 seals. Both verifiers passed cancellation and integrity, remaining checks inapplicable. Recovery preserved the sale at cutoff. |
| Account deletion | `deletion` in both suites. Immediate and deferred erasure, blocked new obligations, retained tracking, cancellation, sale, Paid and Unpaid, session revocation, pseudonym unlinking and delayed reconciliation passed. |
| Load at the close | `load/run live` runs [the locked workload](../../load/close-live.js) through [a response recorder](../../load/record.js). Two Uvicorn replicas, 1,000 subscribed viewers, 200 accounts, 50 submissions/s for 60 s. 3,000 HTTP 200, zero dropped iterations, 3,000 durable matches by receipt and cents. Initial local bid p95 **40.73 ms**, maximum public **47 ms**, sampled private **73 ms**. Delay uses the extension timestamp as a conservative bound. See [the repeats](#two-replica-repeats) for the follow-up measurements and both QA failures. |
| Search at scale | `load/run scale`. Exactly 100,000 listings. 100/100 k6 responses passed across seven queries, follow-up p95 **74.77 ms**. Chromium Browse navigation through 24 rendered cards, 30 samples, follow-up nearest-rank p95 **109.45 ms**. Next and Previous across 390/768/1440 passed. |
| Backup restore | `load/run samples` invokes `bin/restore --rehearse`. Local custom dump digest matched. Fresh project, matching seal key, private PNG and public WebP, synthetic post-dump deletion reconciled, restored services healthy. The follow-up matched all columns of 68 bids, 68 receipts and one order by identity and digest. Seven terminal histories verified before and after. Private nightly backup outstanding. |
| Rollback | `load/run handoff` used [two builds and loopback traffic switching](../../load/handoff.py) (BUG-274). Old `2d9889a` stayed available through a no-op upgrade at compatible head, replacement `70ce23c` readiness and a 10.007 s heartbeat interval. A bid routed to the new build reached the old socket. The reconnected WebSocket caught up. Stopped the candidate worker, observed a routed **health** 503, then switched both routes back. Verified SHA, health, Browse, WebSocket catch-up, receipt, 69 bids, 69 receipts, one order and seven terminal results in **29.967 s** from interruption. All 156 periodic Browse probes succeeded. The first 30.014 s rehearsal measured the old origin alone. Hosted traffic switch and real migration remain open. |
| Security scans | `checks/lint` and `checks/types` passed. npm reported zero vulnerabilities. Unfiltered `(cd api && uv run pip-audit)` failed with one result, Pillow 13.0.0 CVE-2026-137940, no fix version listed. PyPI still reported 13.0.0. Only this warning is excepted for development under BUG-127. No clean release attestation. |
| Mockup handoff | Partial. See below. |

### Mockup handoff

Run `checks/test` and `load/run samples`. The following map separates integrated checks from manual confirmation still required. Use the README seed for Browse and the complete-history seed for settlement.

* Browser `catalog`, `watchlist` and API `catalog` passed Leica at $2,875 for visitor, unconfirmed and confirmed gates, clear filters, Cameras at $2,600 leaving Hasselblad at $2,500, and watch persistence. An additional Chromium search for Nikon confirmed $2,625. Responsive four/three/two columns passed at 1440/768/390.
* `bidding::test_porsche` replayed regular and alternate bid 48, including $129,000.01 and later raises. The fixed-clock bid 49 deadline was Dec 23, 7:32 PM EST. `live`, `receipts`, `checkout`, `payment-outcomes` and the complete-history run checked live status, extended leader, final receipt, public result and buyer/seller views. In Chromium on ordinary 1308, enter $131,000, $131,025 and $131,050 in turn. At 1440, 768 and 390 respectively, use Edit, confirm and View updated lot for each bid. Values persisted, Confirm bid fit without clipping, and bids 48–50 continued at $129,025 Leading. **Alternate bid 48** on fresh complete-history 1308 used $129,000.01, then $131,000 and $131,025. Each acceptance and continuation stayed at $129,000.01 Leading, advancing count and deadline. Both live rechecks matched. The main bid 49 settled 0.073 s after deadline in the restore rehearsal and 0.068 s after deadline in the handoff rehearsal. Rechecking the closed code, late bidder, winner Checkout and seller $129,025 Unpaid paths used separate regression fixtures. Repeat as one continuous walkthrough during the invited event.
* `verify-closed` checked nine Technics bids, $790/$770 maxima, $775 result and mismatch checks. `verify-cancelled` checked exact failed Leica download bytes, final fingerprint mismatch and permanent sealing. `deletion` covered Leica tracking, disabled bidding, accepted-bid navigation, existing obligations and cancellation. `publish`, `draft-forwarding` and `seller-management` covered correction, photo retention, scheduled preview, edit, public link and pre-bid management. After View listings and tracking, both orders opened from Settings at 390. Repeat at the other widths and check remaining primary actions for readability during the invited walkthrough.

### Two-replica repeats

For BUG-201 and BUG-278, run `GOMAXPROCS=4 load/run live` twice with a free port block, no other project jobs and a fresh database each time. The launcher now defaults the k6 scheduler to four logical CPUs to leave headroom for the apps and PostgreSQL. The unchanged [scenario](../../load/close-live.js) starts 1,000 WebSocket viewers and 40 bid VUs. After eight seconds of warmup it schedules 50 bids/s for 60 seconds. The recorder checks the expected cents and replica of each attempt and reports minimum-price refusals separately. A refusal, drop, missing viewer, unmatched receipt or threshold breach still fails the run. Escalate any bid 503 immediately.

| Local attempt | HTTP 200 / 422 | Durable matches | k6 drops | Bid p95 ms | Public / private max ms | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Independent QA](../../.pod/reports/STR-27-qa-20261225T165851Z.md) 1 | 2,998 / 2 | 2,998 | 0 | 34.02 | 41 / 78 | Failed acceptance and catch-up |
| Independent QA 2 | 2,674 / 1 | 2,674 | 326 | 1,040 | 84 / 118 | Failed count, drops and latency |
| Follow-up baseline, shared workstation | 2,768 / 41 | 2,768 | 192 | 1,020 | 113 / 126 | Failed count, catch-up, drops and latency |
| Isolated repeat 1 | 3,000 / 0 | 3,000 | 0 | 76 | 67 / 87 | Passed, 1,000 caught up |
| Isolated repeat 2 | 3,000 / 0 | 3,000 | 0 | 51.86 | 56 / 75 | Passed, 1,000 caught up |
| [Independent QA recheck](../../.pod/reports/STR-27-qa-20261225T174518Z.md) 1 | 3,000 / 0 | 3,000 | 0 | 17.49 | 49 / 59 | Passed, 1,000 caught up |
| Independent QA recheck 2 | 3,000 / 0 | 3,000 | 0 | 16.80 | 41 / 49 | Passed, 1,000 caught up |

Zero bid 503 across these runs. The drops above are raw k6 counts. k6 can schedule an extra boundary iteration, while the locked script caps submissions at 3,000. Count actual HTTP responses separately. In the baseline the 40 bid VUs filled, with median bid time 745.3 ms and a peak of 1.24 s. A PostgreSQL sample during the slowdown showed transaction and tuple waits on a lot with serialized writes. Other workloads were active. There is no single established cause.

Each successful repeat sent 1,500 requests per replica with no missing or unexpected amount/replica pairs. Acceptance order differed from submission order, with 57 and 20 adjacent decreases in maximum respectively. One overtaking bid can leave the prior bid valid. If two larger maxima are accepted first, the minimum can already exceed the delayed offer. QA observed $27,000 refused against $27,100. The repeat passes establish local capacity under these conditions. They cannot guarantee ordered arrivals or performance on the launch host. Retain both issues for staging and keep the locked thresholds.

### Failures retained

* After the k6 run, the new router test failed to bind a recently used listener port. Enabling address reuse for the loopback test router resolved it. The focused test and all 21 `load/run local` cases then passed, including the negative recovery checks for edited and deleted receipts and orders (BUG-275).

* The earlier [two-replica QA](../../.pod/reports/lotline-run2-bidding-qa-20261225T064945Z.md) accepted 2,175 and 2,185 with 1.41/1.60 s p95. Here the first k6 run passed thresholds (21.70 ms p95, 46/70 ms maxima, 3,000 distinct stored receipts), but prefixed console lines failed JSON parsing. Raw output fixed reconciliation in the repeat above.
* Initial Chromium runs lost prefetched response bodies on navigation. Added checks before navigating, after timing, without removing assertions. Repeats read 941 scale and 81 walkthrough text responses. A first restore invocation inherited the wrong local port and stopped on connection refusal before any writes. Loading the correct source environment resolved it.
* Reusing the same database URL left earlier create-only publication files for the same lot IDs. A later walkthrough timed out waiting for publication. A unique application name now isolates those fixture directories on each run. Both published copies matched on repeat, followed by a successful restore.
* [PR #59](../../.pod/reports/STR-25-ci-20261225T135514Z.md) and [PR #61](../../.pod/reports/BUG-264-ci-20261225T153438Z.md) had hosted setup 503s before bidding. Exact-app retries passed. No root cause established. Keep separate from submission counts.

### Carryovers

| BUG | Disposition for this build |
| --- | --- |
| 40, 107 | Verified valid status/end index after migration round trip, exact field match sets and Newest in reverse lot order in `test_index` and `test_search`. |
| 41, 91, 94 | Verified full regression at base 20271 with the same running development container at 20275 before and after. Focused tests passed with exported overrides. Verified the README bridge override in the proof project. Automatic fixture port allocation remains open. |
| 43, 93 | Open. Mail recovery tests passed. Overdue detection still follows the limited dispatch batch and persists its marker before reporting. Independent QA saw a ten-minute claim reported on the second sweep after a batch of 24 sends. An interruption before emission left the marker set and suppressed the retry. Invitation replay still uses gather without joining siblings on failure. |
| 62, 63 | `load/run payload` built and started a disposable production web artifact with synthetic settings and loopback endpoints. Chromium verified HSTS and found no configured alert address in headers or 32 text bodies on Sign in and Reset. The SDK warned about unavailable tracing integrations. Error delivery to the monitored inbox remains open. Recurring heartbeat, identity and stale refusal passed. |
| 80, 95 | Confirmation still prioritizes a healthy recipient over preview failure. Retain the original link for reload. `test_lost_reset` ignored a successful change response, confirmed consumed-link refusal and signed in with the new password. Browser recovery guidance remains open. |
| 83, 84 | BUG-83 was verified on an empty migrated local database and merged in PR #66. The staging demonstration remains a release prerequisite. Use a lowercase ASCII mailbox while BUG-284 is open. Proof databases are disposable. Existing broad fixture cleanup remains separate work. |
| 86 | [Compose 2.1.1](https://github.com/docker/compose/releases/tag/v2.1.1) added the required wait flag. This checkout's compose.yaml contains no inline config. Use 2.23.1 or later for overrides using inline config. Tested 5.8.1. |
| 87, 88 | Separate backlog scope retained. |
| 89, 90 | Open in prior child fixtures. Proof tools use the worktree connection guard and explicit base. The original random probe still needs port validation and independent verification at each child connection. |
| 97, 98, 99 | Neutral 204 responses passed in `password_reset`. Equal timing remains unproved. Business validation passed, Pydantic field bounds still absent. Deterministic equality refusal passed in `test_reset_equality`. |
| 106 | Pagination and responsive catalog passed. Role and scheduled navigation and closed details passed at the regression widths. Remaining combinations belong to the mockup check above. |
| 113, 128 | Confirmed second-member draft update/preview/publish refusal, unavailable draft, successful public profile without email, authorized owner and admin contact reads. `photo_recovery` passed invalid conversion, replacement, hidden pending lot and recovery. |
| 114, 119 | Preflight rejected missing and malformed upload account IDs and accepted a 32-hex fixture. Web startup alone still reads lazily. Staged-photo failure logging and retry passed locally. Monitored inbox delivery outstanding. |
| 127 | Approved single warning retained. Avoid ImageMath. Upgrade to a published fixed version, remove the exception, rerun unfiltered audit and regression. |
| 201, 230, 234 | Two-replica target met on both isolated repeats. See the failed runs above. [Dedicated sample seed](../../load/walkthrough.py) fixes both walkthroughs using complete histories without changing the supplied legacy receipt. Only use that seed for cancellation and settlement. |
| 272 | No local reproduction. Six logged setup 503s across #59 and #61 took 3,134–3,372 ms. This is consistent with the three-second connection or pool timeouts. The sanitized SQLAlchemy failure response does not distinguish them. Retain the exact candidate’s hosted test and runner diagnosis. No locked concurrency or timing assertions changed. |
| 274–279 | See routed rollback, recovery, rush, permissions, two-replica repeats and the previous artifact commands above. |
| 281–283 | Open, medium test. The operator gate omits viewer catch-up, drops and replica counts. The routed Browse probe accepts a catalog error with HTTP 200. The real restart rehearsal verifies settlement and recovery without placing cutoff bids during downtime. See the [independent QA recheck](../../.pod/reports/STR-27-qa-20261225T174518Z.md#findings). |
| 280 | Open, low visual. QA reached all actions at 1280 and 390. Standalone verifier is collapsed. Leica prioritizes event history and places the published link beside publication status. The Porsche-specific mockup shows pending publication and a close time, whereas the completed fixture links to the published copy and shows the bid count. |
