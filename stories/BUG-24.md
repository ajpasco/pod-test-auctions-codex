# BUG-24 · Identify the order after checkout is cancelled

Severity: low
Category: visual
Status: open

## Finding

After checkout is cancelled, the amount and item are missing from the payment-due view.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-8 AC1 and AC5](../docs/prd.md#req-8--payment-in-test-mode).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `checkout-cancelled` | 8 | [390 px](../.pod/screenshots/prd/checkout-cancelled-390.png), [1280 px](../.pod/screenshots/prd/checkout-cancelled-1280.png) | 121, 122 |

## Acceptance

- Return the authorized winner from cancelled checkout to a state showing the same order’s lot and amount due. The next payment action follows the current payment window and status.
