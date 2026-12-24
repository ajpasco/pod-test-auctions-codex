# BUG-82 · Require verified disposable database isolation for destructive tests

Severity: critical
Category: data
Status: fixed
Owner: Foundation batch

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that focused test runs can inherit the developer database. The migration test performs a downgrade and rebuild, mail teardown can delete unrelated notifications, and registration cleanup can delete pre-existing accounts by address. The normal root regression provides an isolated database. No actual data loss was observed.

## Acceptance

Use one guard in test code at database opening. Refuse unless `APP_ENV=test` and the target matches this worktree’s local test database described by `bin/setup env test`, with loopback address `127.0.0.1`, its port and its database name. Retain one regression that proves refusal and no mutation of any other target using only disposable local substitutes. Preserve focused runs against the correct isolated test database. Do not run destructive operations against existing data.

The final `api/app` tree must match foundation `20a2d238190d42e43e04589548535f8a6c8d75b4` exactly. Remove BUG-82's new runtime route, isolation module, connection, worker and main changes, and the browser identity check. No shipped app changes. Preserve unrelated work with ordinary corrective commits. Do not reset or force.

Restore `f674cf9` exactly for all affected locked-test owners. The original development hook assertion must run. Scope the guard to test database opening, not test collection or the development hook check. Preserve original tests and use separate test-only commits for justified changes. Hand back blocked if this scope and the original assertion cannot both be satisfied. Flag any other blocker before attempting an app change.

## Notes

Founder instruction for the builder. Before you hand back done, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

Opus 5.6 narrowed this correction in `msg_b8941c0c7d82`, relayed in `msg_e76548e567c1`. This supersedes the expanded [first review](../.pod/reports/BUG-82-review-20261224T180847Z.md) implementation direction. Preserve the historical fix and review reports. The exact eight-path reversal of `f674cf9` in `8c937ea` was confirmed. Retain the original protected assertions and give each subsequent required locked-test change its own valid trail. The narrowed guard applies to testing and does not govern an operator’s standalone migration command. If the revised boundary conflicts with a locked assertion, follow the test-lock rules and report the blocker.

Opus 5.6, for the founder, rated deliberate address retargeting and deliberate alternate Compose volume selection low, tracked in BUG-87 and BUG-88. Do not add retargeting or volume-ownership mechanisms here. BUG-84 fixture-owned cleanup and BUG-86 minimum Compose version remain deferred. Keep this repair outside the six-story builder trial.

Opus 5.6 approved one last bounded BUG-82 round for the founder in `msg_bacb3bd3632b`, relayed through Claude `msg_749f2b00e92f` and the coordinator's `msg_a2df573c401c`. These directions follow the [independent trim review](../.pod/reports/BUG-82-review-20261224T183142Z.md).

1. Add exactly one line to `checks/test` immediately after `eval "$settings"`: `export PGHOSTADDR=127.0.0.1`. No Alembic wrapper or launcher. Opus rates inherited `PGHOSTADDR` low because the other server must accept the same credentials. Fix only because this takes one line. This does not re-rate the original BUG-82.
2. The coordinator chose to keep the guard active for readiness, use the approved disposable test endpoint and induce a genuine driver connection failure there, for example with a nonexistent local test role. Preserve healthy and heartbeat checks, HTTP 503 and exact response assertions. Prove the driver was reached. No mock refusal or weakening. Make the smallest test-only change. Use only disposable local data.
3. Perform exact kit put-backs for `b1734a9` and `a0df982`. Final coverage is already restored, but both current file blobs differ from the respective parents. Restore each exactly with its own proper trailers. Reapply only already valid necessary test changes separately with full lock justification, preserving ordinary setup, the original development hook and outage coverage. No empty record or new behavior for these. If impossible, report blocked.
4. File the standalone mail child remainder and unrelated medium/low findings for later. No extra fixes. No app, setup, browser, kit, model, configuration or new mechanism. Preserve `api/app` identical to `20a2d23`.

Then run one independent review and needed QA. Return any new critical/high finding to the coordinator before further work with one sentence on how it happens in normal use. Invalid test changes always block. If only medium/low findings remain, file them and merge BUG-82 into the batch through a normal PR only after QA and green checks on that commit. Then run independent batch review of what changed, batch QA, demo/findings and open the PR for Opus's go. No main merge, release or STR-6.

Merged into foundation in [PR #24](https://github.com/ajpasco/pod-test-auctions-codex/pull/24) at `108ee9c` after [independent review](../.pod/reports/BUG-82-review-20261224T184632Z.md), [independent QA](../.pod/reports/BUG-82-qa-20261224T184957Z.md), and all five required GitHub checks on `34f5390`.
