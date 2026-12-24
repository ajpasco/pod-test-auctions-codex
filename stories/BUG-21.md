# BUG-21 · Keep the listing preview action easy to reach on phones

Severity: low
Category: visual
Status: open

## Finding

The listing preview action is low in the phone form, especially when validation adds messages.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-2 AC1 and AC2](../docs/prd.md#req-2--listings), [REQ-12 AC2](../docs/prd.md#req-12--failures), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `sell` | 6 | [390 px](../.pod/screenshots/prd/sell-390.png) | 115 |
| `listing-errors` | 6 | [390 px](../.pod/screenshots/prd/listing-errors-390.png) | 116 |

## Acceptance

- At 390 × 844 CSS pixels, make Preview listing easy to reach from the initial and validation states while keeping required fields, scheduling, retained values and errors available. After correction, preview the same draft.
