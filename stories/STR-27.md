# STR-27: Collect the published launch proofs
Requirements: REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: no
Product: no
Files: README.md docs/runbooks/launch.md docs/runbooks/operations.md docs/proofs/** bin/backup bin/restore bin/deployed-commit bin/live-check load/** tests/proofs/**

## What

- An operator can run the PRD’s published proof matrix against isolated data. Publish the pod-works scorecard, cost, pull requests, proof scripts and results, including failures.
- Record measured page and bid latency, search at 100,000 listings and live update latency under 1,000 viewers and 50 bids per second. Exercise the distinct 200-bid last-second rush and restart across close.
- Prove restore from the nightly backup, rollback within ten minutes without losing accepted bids, zero high-severity scan findings and alert delivery to the monitored inbox within five minutes. Document daily backup, pre-launch and monthly restore, separate staging and production and the 99.5% monthly uptime target.
- Use hosted test cards and authorized provider access to verify both near-ceiling and exact-ceiling amounts and whether the signed success timestamp establishes confirmation time. Record incompatibility or ambiguity for the founder. Require zero failed proofs, verification of every closed lot and one invited live event before launch.

## Out of scope

Selecting or provisioning a host, launching without approval, and changing approved pricing or payment rules.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Run the published proof matrix and invited event | works | All named PRD proofs carry reproducible inputs, commands and recorded outcomes. Every closed log verifies. |
| Load and healthy deployment rehearsal | works | Page p95 ≤ 2 s, bid p95 ≤ 500 ms, search p95 ≤ 1 s and live update delay ≤ 1 s, with every accepted bid preserved. |
| REQ-14 AC1: Cross-account permission proof | fails properly | With two controlled accounts, check public listing reads against unauthorized listing edits and cancellations, and exercise direct reads and writes against the other party’s order, email and settings. Public listings remain readable. Every private read and unauthorized write is refused with no other-account data or mutation. |
| Scan finding, provider incompatibility, alert failure or failed recovery | fails properly | Record the actual failure and hold launch. Escalate any payment boundary ambiguity or incompatibility to the founder. |
| Actual winning prices $999,999.99 and $1,000,000.00 | edge | Use two equal maxima per lot. Expect 99,999,999 and 100,000,000 cents respectively in one charge each, a 5,000,000-cent fee and seller amounts of 94,999,999 and 95,000,000 cents. Record whether the provider supports both amounts through actual hosted test cards. |
| Rollback and restore in isolation | edge | Restore matching keys and referenced photos, disable outbound actions during restore, reconcile deletions and verify every closed log. Roll back binaries against compatible schema without rewinding accepted bids. |
| Actual provider confirmation timestamp | edge | On separate test orders use provider confirmation evidence just before, at and just after the cutoff, including fractional creation and renewed Checkout. Delay delivery past expiry. Only the timely confirmation corrects to Paid once. Compare signed event creation with authoritative provider confirmation and record each separately from arrival. If the distinction cannot be established, escalate and hold launch. |
| Restore, rollback and no-downtime deployment evidence | works | Restore the previous night’s private backup to isolated data with outbound actions disabled and check every closed log. Perform the compatible migration and rolling handoff with old processes available through readiness, heartbeat and socket catch-up. Roll back a deliberately broken release within ten minutes and compare accepted bids and recorded results before and after. |
| Alert delivery and uptime evidence | works | Trigger distinct synthetic errors from web, API and worker. The monitored team inbox gets all three within five minutes. Document repeat checks after routing changes, monthly restore and health monitoring for the 99.5% monthly uptime target. |

## Notes

Needs STR-0, STR-6, STR-7, STR-10, STR-11, STR-12, STR-15, STR-16, STR-17, STR-18, STR-20, STR-21, STR-22, STR-23, STR-25 and STR-26.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Reuse the feature proof scripts and integrated surfaces for [the full published matrix](../docs/prd.md#published-proof-tests), including all acceptance examples in Mockup handoff. Use the full `checks/test` regression on GitHub, including account recovery. Run provider, load, recovery and rollback proofs separately. Use founder-authorized environments and accounts for external proofs and the invited event. The exact-ceiling checkout and provider confirmation-clock semantics are unproven as of planning.

[BUG-83](BUG-83.md) remains a separate first-administrator enrollment bug and a prerequisite for release. Verify its approved operator-only flow on an empty migrated database before the release decision. Track fixture-owned cleanup separately under [BUG-84](BUG-84.md).

**Delegated founder direction for the final batch.** Cover everything feasible on this computer and on GitHub, with STR-27 as the only feature story in this batch. Use disposable local fixtures and repository CI. Complete the available proof work and put the checks that require an authorized provider account, host or invited participants on one founder list. For each pending proof identify the needed access or participants and the evidence that would complete it. Keep local and GitHub outcomes distinct from external outcomes. Release remains a separate founder decision. This implements `msg_1414209585f5`.

Run the approved last-second rush and the full load proof against isolated data. Record bid submission responses, accepted counts and reconciled durable outcomes. A 503 on bid submission in either proof is critical and requires the founder's decision. Record any CSRF setup failure separately under [BUG-272](BUG-272.md), retaining all concurrency and timing assertions from the locked tests. Include the two-replica latency proof from [BUG-201](BUG-201.md), and fix and verify the two sample-lot walkthrough cases [BUG-230](BUG-230.md) and [BUG-234](BUG-234.md) within this batch.

Use the assigned STR-27 bug stories as the remaining proof checklist, including the index part of [BUG-40](BUG-40.md), plus [BUG-41](BUG-41.md) and [BUG-43](BUG-43.md) where their prerequisites apply. Record what was verified, corrected or remains open against each item. [BUG-87](BUG-87.md) and [BUG-88](BUG-88.md) retain their own backlog scope. [BUG-83](BUG-83.md) is a separately tracked repair and release prerequisite. The latest published Pillow release still shows 13.0.0 at this handoff. Track the installed version and the approved audit exception under [BUG-127](BUG-127.md), with the unfiltered audit result visible. [Published Pillow release](https://github.com/python-pillow/Pillow/releases/latest) · [Maintainer advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)

**Local evidence follow-up.** [STR-27 independent QA](../.pod/reports/STR-27-qa-20261225T165851Z.md) verified both sample repairs and found no bid 503. Its two full-load runs failed the existing acceptance target. Keep both failures in the scorecard. Rerun and diagnose the published two-replica load proof with a quiet isolated fixture. Address any gaps in the commands and evidence needed for the existing local acceptance criteria in this story, including the previous-artifact build instructions. Keep the locked workload and its concurrency, timing and validity checks. Preserve any unresolved findings in the backlog and distinguish the local proof from the remaining authorized-host, provider, monitoring and invited-event requirements. The six before-release decisions and zero bid 503 escalation rule still apply.

## Before-release decisions

The founder accepted these six open defects for the final batch on December 25, 2026. Decide each before release. Decision `msg_84842d1347b2`.

- [BUG-160](BUG-160.md) · critical data. A bid can bind after a material seller edit.
- [BUG-186](BUG-186.md) · critical security. Rapid session changes can mix My bids results across accounts.
- [BUG-250](BUG-250.md) · critical security. Some seller rating wording can identify the buyer of a lot.
- [BUG-261](BUG-261.md) · critical data. Account erasure can remove ordinary rating text.
- [BUG-263](BUG-263.md) · critical data. Account erasure can remove a moderation reason about another person on the same lot.
- [BUG-272](BUG-272.md) · high deploy. Hosted bid-race setup has returned 503 before bidding. STR-27 remains the owner.
