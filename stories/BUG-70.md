# BUG-70 · Preserve field feedback for oversized account input

Severity: low
Category: prd
Status: open
Owner: STR-6

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that a registration value above the schema request cap can receive generic “Invalid request” feedback before field validation. This was static review of inputs well above the product field bounds.

## Acceptance

When STR-6 verifies shared account form validation, exercise oversized synthetic fields and verify appropriately specific recovery feedback while preserving the bounded request envelope.
