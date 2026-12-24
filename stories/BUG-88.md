# BUG-88 · Revisit test cleanup after a deliberate Compose volume override

Severity: low
Category: test
Status: open
Owner: STR-27

## Evidence

The [first BUG-82 review](../.pod/reports/BUG-82-review-20261224T180847Z.md) identified the risk when an operator explicitly overrides the test stack to select a different volume. The [superseded fix report](../.pod/reports/BUG-82-fix-20261224T181158Z.md) tested volume preservation with disposable substitutes only.

The founder rated this low because it requires deliberate Compose reconfiguration. BUG-82 remains limited to the ordinary test database opening guard.

## Acceptance

Keep this case in the proof-suite backlog. If selected later, verify any additional cleanup protection with disposable volumes only.
