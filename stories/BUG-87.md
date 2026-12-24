# BUG-87 · Revisit test isolation after deliberate address retargeting

Severity: low
Category: test
Status: open
Owner: STR-27

## Evidence

The [first BUG-82 review](../.pod/reports/BUG-82-review-20261224T180847Z.md) described the effect of a database target being deliberately redirected after acceptance. The [superseded fix report](../.pod/reports/BUG-82-fix-20261224T181158Z.md) reproduced a connection gap using disposable PostgreSQL. No existing data was used or lost.

The founder rated this low because it requires deliberate retargeting during the run. The ordinary test target is protected by BUG-82’s approved boundary guard.

## Acceptance

Keep this case in the proof-suite backlog. If selected later, exercise any additional protection using disposable fixtures only.
