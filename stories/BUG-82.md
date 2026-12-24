# BUG-82 · Require verified disposable database isolation for destructive tests

Severity: critical
Category: data
Status: open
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

The founder rated deliberate address retargeting and deliberate alternate Compose volume selection low, tracked in BUG-87 and BUG-88. Do not add retargeting or volume-ownership mechanisms here. BUG-84 fixture-owned cleanup and BUG-86 minimum Compose version remain deferred. Keep this repair outside the six-story builder trial.
