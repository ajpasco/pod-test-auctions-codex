# BUG-55 · Keep invitation audit records traceable through rotation

Severity: medium
Category: prd
Status: open
Owner: STR-18

## Evidence

The [independent STR-4 review](../.pod/reports/STR-4-review-20261224T145641Z.md) found that the audit target is a notification without an invitation reference. After signing configuration changes, the restricted history cannot resolve the invited address from that record. This was a static finding.

## Acceptance

When [STR-18](STR-18.md) adds restricted audit history, verify that an authorized admin can resolve the invite target from its recorded action before and after synthetic rotation. Preserve append-only history and keep tokens and private details out of public surfaces.
