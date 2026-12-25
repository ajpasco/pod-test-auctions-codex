# BUG-56 · Use shared account rate-limit records for invitations

Severity: medium
Category: prd
Status: fixed
Owner: STR-10

## Evidence

The [independent STR-4 review](../.pod/reports/STR-4-review-20261224T145641Z.md) found that invitation quota counts retained audit records. The [approved Medium account model](../docs/spec.md#durable-data-and-transitions) specifies shared account rate-limit records. The review did not report an observed quota failure.

## Acceptance

When [STR-10](STR-10.md) adds the shared account throttling used for bids, align the invitation quota with the same approved account rate-limit records. Preserve the daily 20-invite quota, authorized retry behavior and cross-replica consistency. Keep audit history independent of quota state.

[STR-10 QA](../.pod/reports/STR-10-qa-20261225T030811Z.md) confirmed the quota and authorized retry across two replicas while preserving 20 independent audit entries. Rollout continuity is tracked in [BUG-153](BUG-153.md).
