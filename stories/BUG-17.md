# BUG-17 · Identify the lot on bid, interruption and close status screens

Severity: low
Category: visual
Status: open

## Finding

Error, retry and auction status views show amounts, timing or a result link without identifying the lot.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-3 AC4](../docs/prd.md#req-3--automatic-bidding), [REQ-4 AC2 and AC3](../docs/prd.md#req-4--extended-close), [REQ-5 AC2](../docs/prd.md#req-5--live-updates), [REQ-12 AC1](../docs/prd.md#req-12--failures).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `bid-error` | 8 | [390 px](../.pod/screenshots/prd/bid-error-390.png), [1280 px](../.pod/screenshots/prd/bid-error-1280.png) | 99, 100 |
| `bid-retry` | 8 | [390 px](../.pod/screenshots/prd/bid-retry-390.png), [1280 px](../.pod/screenshots/prd/bid-retry-1280.png) | 101, 102 |
| `reconnecting` | 8 | [390 px](../.pod/screenshots/prd/reconnecting-390.png), [1280 px](../.pod/screenshots/prd/reconnecting-1280.png) | 107, 108 |
| `pending-close` | 8 | [390 px](../.pod/screenshots/prd/pending-close-390.png), [1280 px](../.pod/screenshots/prd/pending-close-1280.png) | 109, 110 |
| `late` | 8 | [390 px](../.pod/screenshots/prd/late-390.png), [1280 px](../.pod/screenshots/prd/late-1280.png) | 111, 112 |

## Acceptance

- Show the same lot identity on invalid-maximum and uncertain-acceptance retry views with input preserved. Show it on reconnecting, result-pending and late-refusal views. The late-refusal result link leads to the identified lot.
