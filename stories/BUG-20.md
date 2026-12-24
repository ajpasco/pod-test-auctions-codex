# BUG-20 · Keep mobile account correction and retry together

Severity: low
Category: visual
Status: open

## Finding

On the phone, Create account reaches below the first viewport after all four validation messages.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-1 AC2](../docs/prd.md#req-1--invite-only-accounts), [REQ-12 AC2](../docs/prd.md#req-12--failures), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `join-errors` | 6 | [390 px](../.pod/screenshots/prd/join-errors-390.png) | 114 |

## Acceptance

- At 390 × 844 CSS pixels, keep Create account visibly reachable with the failed form and its validation messages. Preserve typed values as required and let the applicant submit the corrected form.
