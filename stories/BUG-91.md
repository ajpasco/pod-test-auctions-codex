# BUG-91 · Clarify the environment for focused tests with custom database settings

Severity: low
Category: test
Status: open
Owner: STR-27
Workaround: Export the same POD_PORT and POD_DATABASE overrides before loading the test environment and keep them exported for focused pytest.

## Evidence

The [final BUG-82 review](../.pod/reports/BUG-82-review-20261224T184632Z.md) found that a developer can supply overrides only to `bin/setup env test`. Focused pytest subsequently derives the default target because it cannot see those overrides and refuses the valid disposable endpoint.

## Acceptance

Give developers a clear way to run focused pytest against an approved disposable target with custom port or database settings. Preserve refusal for targets that do not match the worktree test environment.
