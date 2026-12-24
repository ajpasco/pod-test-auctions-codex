# BUG-83 · Provide a controlled first administrator enrollment path

Severity: high
Category: core-flow
Status: open
Owner: Foundation batch

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found an enrollment loop on a fresh migrated installation. Enrollment requires an invitation, only an admin can issue one, and ordinary enrollment creates a regular account. The launch runbook keeps initial authority as a gate. No approved deployed system was tested.

## Proposed acceptance

Obtain founder approval of the bootstrap flow before implementation. Verify it on an empty, migrated, isolated database with local delivery and the approved administrator mailbox fixture. Require explicit operator authorization, audit the action, and preserve ordinary invitation and confirmation, server-side admin checks, and neutral public access. Keep live credentials and deployment outside this work.
