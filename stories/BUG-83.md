# BUG-83 · Provide a controlled first administrator enrollment path

Severity: medium
Category: deploy
Status: fixed
Owner: STR-27 release prerequisite

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) found an enrollment loop on a fresh migrated installation. Enrollment requires an invitation, only an admin can issue one, and ordinary enrollment creates a regular account. The launch runbook keeps initial authority as a gate. No approved deployed system was tested.

## Approved future flow

One operator command handles initial administrator enrollment. If no administrator exists, the command sends the normal single-use invitation to `ADMIN_EMAIL`. The recipient joins and confirms through the ordinary account flow. An explicit rerun promotes only that confirmed account and records the action in the audit history. Any existing administrator makes the command refuse. Promotion never happens automatically. There is no screen or public route.

Verify the full flow from an empty migrated database with isolated local fixtures before release.

## Notes

The founder rated this medium deploy while release is disabled, under the approved deploy severity rule. Keep this as a separate bug story and an STR-27 release prerequisite. This foundation repair does not implement the command or change the launch runbook.

[PR #66](https://github.com/ajpasco/pod-test-auctions-codex/pull/66) merged the local repair into the launch batch. [Independent QA](../.pod/reports/BUG-83-qa-20261225T181814Z.md) passed from an empty migrated database. Use a lowercase ASCII mailbox for staging while [BUG-284](BUG-284.md) remains open. The authorized staging demonstration is still required before release.
