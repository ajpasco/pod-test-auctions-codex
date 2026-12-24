# BUG-34 · Verify successful setup activates hooks and migrates the database

Severity: medium
Category: test
Status: open

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that automated setup coverage checks installation failure and leaves the successful hook and migration outcomes unasserted.

## Acceptance

- Run the documented fresh-clone setup in an isolated fixture. Verify the repository hooks are active and its database has reached the expected Alembic revision. Preserve the installation failure assertions.
