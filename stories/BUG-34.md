# BUG-34 · Verify successful setup activates hooks and migrates the database

Severity: medium
Category: test
Status: fixed

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that automated setup coverage checks installation failure and leaves the successful hook and migration outcomes unasserted.

## Acceptance

- Run the documented fresh-clone setup in an isolated fixture. Verify the repository hooks are active and its database has reached the expected Alembic revision. Preserve the installation failure assertions.
- The [third review](../.pod/reports/STR-0-review-20261224T035643Z.md) confirmed hook setup and Alembic invocation coverage. The fixture still substitutes the database command. Assert the revision on the actual isolated setup database.

## Review follow-up

The test fixture observes the Alembic invocation but leaves the resulting database revision unverified. Running QA against the local database can verify the behavior independently of the automated assertion. [STR-0 formal review](../.pod/reports/STR-0-review-20261224T041618Z.md)

Owning step is STR-0 fresh-clone setup regression.

[STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found the current database assertion can pass after a separate regression setup migration. Keep STR-1 ownership and assert the real resulting revision and enabled executable hooks in the same isolated documented setup fixture.

## Independent QA evidence

Confirmed fresh documented setup reached 0001_features in PostgreSQL, hooks were executable, and installer-failure and rollback checks passed. Concurrent use of this worktree’s development database is separately tracked in BUG-41. [STR-1 independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md)

## Resolution

Documented fresh setup migrated the actual isolated PostgreSQL database to 0001_features and enabled executable hooks. The installation-failure and rollback assertions passed. The condition of running regression while the same worktree's development database is active is tracked separately in BUG-41. [Independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md) verified these outcomes. [STR-1 PR #4](https://github.com/ajpasco/pod-test-auctions-codex/pull/4) passed all required checks and merged into the foundation batch at `3453977`.
