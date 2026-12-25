# BUG-57 · Preserve an uncertain invitation attempt through invalid edits

Severity: medium
Category: core-flow
Status: open
Workaround: Retry the retained address directly after the timeout.

## Evidence

The [independent STR-4 review](../.pod/reports/STR-4-review-20261224T145641Z.md) found that an accepted invite can time out, an invalid edit can discard its request ID, and restoring the original address can create a second invitation. This was a static finding.

## Acceptance

Reproduce a timed-out accepted invite, an invalid edit and a retry of the original address. Require one invitation, notification and audit record for that original attempt, and keep a separate valid invitation possible.
