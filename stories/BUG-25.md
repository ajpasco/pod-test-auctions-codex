# BUG-25 · Keep paired checkout fields aligned in the error example

Severity: low
Category: visual
Status: open

## Finding

The expiration error pushes the security-code field out of alignment in the offline checkout illustration.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-8 AC5](../docs/prd.md#req-8--payment-in-test-mode), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `checkout-error` | 3 | [390 px](../.pod/screenshots/prd/checkout-error-390.png), [1280 px](../.pod/screenshots/prd/checkout-error-1280.png) | 123, 124 |

## Acceptance

- Check that the hosted checkout handoff and return stay usable after a provider validation error. If the offline example is used as a reference, keep each label aligned with its field, the error associated with expiration and the security-code field legible at both widths. Card validation stays with the provider.
