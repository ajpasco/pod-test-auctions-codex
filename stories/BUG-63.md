# BUG-63 · Exercise recurring worker heartbeats in the readiness proof

Severity: medium
Category: test
Status: open
Owner: STR-27

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that direct heartbeat insertion and manual aging cover readiness freshness but do not establish recurring worker heartbeats. The review did not observe a missed heartbeat in operation.

## Acceptance

In the deployment readiness proof, observe at least two successive heartbeats from the same running worker and verify the configured cadence and stale-worker refusal. Preserve replacement deployment identity coverage.

The [STR-0-only batch QA](../.pod/reports/lotline-run2-baseline-qa-20261224T154415Z.md) confirmed ten-second updates with a running worker. The finding concerns recurring automated coverage rather than an observed cadence failure.
