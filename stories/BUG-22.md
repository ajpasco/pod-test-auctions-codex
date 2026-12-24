# BUG-22 · Make retained listing photos clear after validation

Severity: low
Category: visual
Status: open

## Finding

The failed form separately says that no file was chosen and that a draft photo was retained.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-2 AC2](../docs/prd.md#req-2--listings), [REQ-12 AC1](../docs/prd.md#req-12--failures).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `listing-errors` | 7 | [390 px](../.pod/screenshots/prd/listing-errors-390.png), [1280 px](../.pod/screenshots/prd/listing-errors-1280.png) | 117, 118 |

## Acceptance

- After a failure in another listing field, show which selected photos remain and whether further selection is required. Preview the corrected draft with the retained photos.
