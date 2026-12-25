# BUG-62 · Verify a configured alert address is absent from browser payloads

Severity: medium
Category: test
Status: open
Owner: STR-27

## Evidence

The [STR-0-only batch review](../.pod/reports/lotline-run2-baseline-batch-review-20261224T153821Z.md) found that the browser test searches for the setting’s name while test mode leaves its value undefined. The check would miss a serialized address. The review did not observe an actual disclosure.

## Acceptance

In the launch proof, use a synthetic configured alert address and verify that its value is absent from browser payloads while approved operator alert routing still works. Keep real addresses and credentials out of test artifacts.

[STR-27 independent review](../.pod/reports/STR-27-review-20261225T165607Z.md) checked that the added synthetic sentinel is absent on the test-mode path. That path still discards the configured alert setting. Exercise the production settings path with the synthetic address before counting the payload check as verified.

[STR-27 independent QA](../.pod/reports/STR-27-qa-20261225T165851Z.md) tested production-mode settings with a synthetic configured address. It was absent from all 58 sampled bodies. Monitored alert routing is still outstanding.
