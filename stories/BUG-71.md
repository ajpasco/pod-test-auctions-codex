# BUG-71 · Display the invitation deadline in the viewer’s time zone

Severity: low
Category: prd
Status: open
Owner: STR-7

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that the registration form displays the deadline in UTC. The calendar date may differ in the viewer’s approved local time zone. The stored expiry is unaffected.

## Acceptance

When STR-7 adds presentation of scheduled times, verify that the shared viewer-local time formatting also renders an invite deadline correctly around a date boundary. Keep the underlying expiry instant unchanged.
