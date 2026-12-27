# BUG-41 · Isolate the fresh-setup fixture port from local development

Severity: medium
Category: prd
Status: open

Workaround: Stop this worktree’s development database before running the regression.

## Evidence

The [STR-1 restoration review](../.pod/reports/STR-1-review-20261224T045828Z.md) found that the fresh-setup fixture can choose the same port as the worktree’s development database. The trigger is running regression with that database still active. Clean CI runners and worktrees with the development database stopped avoid the conflict.

## Acceptance and ownership

- The next setup or migration fixture change owns allocating a separate unused fixture port with deterministic cleanup. Confirm that isolated setup and regression run with the worktree’s development database still active without changing or stopping that database. STR-27 retains the setup proof if no earlier story overlaps.

## Independent QA evidence

Independently confirmed a port collision only when this same worktree’s development database is already active. Stopping that database is the usable local workaround. [STR-1 independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md)

[STR-27 independent QA](../.pod/reports/STR-27-qa-20261225T165851Z.md) reproduced a same-worktree collision on port 20275. Setting base 20271 passed the full regression while the original development database remained running.
