# BUG-1 · Retain every email preference on retry

Severity: low
Category: visual
Status: open

## Finding

The mockup’s `preferences-failed` screen shows two of the six optional email settings after a failed save. A member cannot verify the other four values before retrying. Hold this finding in the backlog per the founder’s December 23 decision.

## Evidence

- `.pod/reports/product-prd-check-20261224T003124Z.md`, REQ-7 AC4 and REQ-12 AC1.
- `.pod/screenshots/prd/preferences-failed-390.png` and `.pod/screenshots/prd/preferences-failed-1280.png`.

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `preferences-failed` | 7 | [390 px](../.pod/screenshots/prd/preferences-failed-390.png), [1280 px](../.pod/screenshots/prd/preferences-failed-1280.png) | 125, 126 |

## Acceptance

- After a save failure, show all six optional settings with the user’s selected values retained. Retry uses those six values.
