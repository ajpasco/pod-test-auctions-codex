# BUG-93 · Wait for invitation replay attempts before test cleanup

Severity: low
Category: test
Status: open
Owner: STR-27

## Evidence

The [STR-4 review](../.pod/reports/STR-4-review-20261224T193044Z.md) found that a failed delivery can return control to fixture cleanup while sibling deliveries are still running. A sibling can then write synthetic mail after cleanup has deleted matching rows. The reviewer found this by inspection.

## Acceptance

Exercise a delivery failure against disposable fixtures. Wait for every concurrent attempt to finish or be cancelled before cleaning up. Verify that no synthetic rows from the test remain and preserve the provider call and notification ID assertions.
