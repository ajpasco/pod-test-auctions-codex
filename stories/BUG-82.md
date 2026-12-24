# BUG-82 · Require verified disposable database isolation for destructive tests

Severity: critical
Category: data
Status: open
Owner: Foundation batch

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found that focused test runs can inherit the developer database. The migration test performs a downgrade and rebuild, mail teardown can delete unrelated notifications, and registration cleanup can delete pre-existing accounts by address. The normal root regression provides an isolated database. No actual data loss was observed.

## Acceptance

Use one shared guard before any test touches a database. Refuse to proceed unless the target is independently verified as the isolated test database. Add one regression test first using only disposable local substitutes. Demonstrate refusal and no mutation of a target that lacks the required test identity. Preserve focused test use through the isolated database and all existing migration, teardown and regression assertions. Never exercise destructive test operations against existing data.

## Notes

Founder instruction for the builder. Before you hand back done, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

Founder-approved scope via Opus 5.6 in `msg_d1497f6ef097`. Complete the STR-4 locked-test restoration first. Narrowing individual cleanup to fixture-owned rows stays with BUG-84 for later. Put any changes to locked tests in their own test-only commits.

### Correct the isolation and test-lock findings

The [first independent BUG-82 review](../.pod/reports/BUG-82-review-20261224T180847Z.md) ruled `f674cf9` invalid because the existing locked development hook check never runs. Restore the entire commit exactly under the put-back rules for every affected lock owner. `1088e07` remains valid. Reapply only justified fixture changes in separate test-only commits. Run the original development hook and revision assertions against a verified disposable development test stack. Preserve every existing assertion.

The same shared guard must validate the database used by the actual test connections, including reconnects, and verify that it belongs to the current worktree. Refuse before reads, writes or destructive test operations if the verified identity does not match. Before deleting a test volume, require independent verification that the resolved volume belongs to the current disposable test stack. Verify refusals entirely with disposable substitutes and preserve the original one regression's sentinel and migration revision assertions. Keep the one shared guard design. Do not narrow individual cleanup, add new product scope or run destructive operations against existing data. BUG-84 and BUG-86 remain deferred.
