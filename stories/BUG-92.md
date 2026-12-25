# BUG-92 · Give signed-in members a usable Account destination

Severity: low
Category: prd
Status: fixed
Owner: STR-15

## Evidence

The [foundation batch re-review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T190202Z.md) found that the signed-in Account link opens a page with only a Settings heading. The STR-3 navigation check verifies that the link is present. The reviewer found this by inspection.

## Acceptance

During STR-15, verify that the signed-in Account link leads to a usable account page. Keep unreleased preference controls hidden and exercise the destination from the existing signed-in navigation.

[Independent STR-15 QA](../.pod/reports/STR-15-qa-20261225T062407Z.md) verified the Account link and all six released preferences at both widths.
