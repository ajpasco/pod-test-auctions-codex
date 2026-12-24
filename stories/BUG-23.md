# BUG-23 · Keep seller actions next to their listings

Severity: low
Category: visual
Status: open

## Finding

The Nikon and scheduled chair edit and cancel actions appear beneath unrelated listing rows.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-2 AC3](../docs/prd.md#req-2--listings), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `seller-listings` | 3 | [390 px](../.pod/screenshots/prd/seller-listings-390.png), [1280 px](../.pod/screenshots/prd/seller-listings-1280.png) | 119, 120 |

## Acceptance

- Show each eligible lot’s Edit and Cancel actions with its own row or card at both widths. Selecting either action identifies the same lot before a change is made.
