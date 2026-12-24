# BUG-28 · Keep cancellation fingerprints readable for comparison

Severity: low
Category: visual
Status: open

## Finding

The local and independently published cancellation fingerprints each leave a lone final character on its own line at desktop width.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-10 AC7 and AC8](../docs/prd.md#req-10--public-log-and-verification), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `cancelled` | 8 | [1280 px](../.pod/screenshots/prd/cancelled-1280.png) | 131 |
| `published-cancellation` | 8 | [1280 px](../.pod/screenshots/prd/published-cancellation-1280.png) | 132 |

## Acceptance

- At 1280 CSS pixels, show the entire recorded fingerprint in both cancellation views with readable wrapping and no isolated final character. Each view displays its complete underlying value for comparison.
