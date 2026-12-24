# BUG-30 · Show publication status on a failed verification

Severity: low
Category: visual
Status: open

## Finding

The mismatch view shows failed checks and a local log without identifying the independently published copy or its availability.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-10 AC4 and AC7](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `verify-mismatch` | 7 | [390 px](../.pod/screenshots/prd/verify-mismatch-390.png), [1280 px](../.pod/screenshots/prd/verify-mismatch-1280.png) | 135, 136 |

## Acceptance

- On failed verification, link to the corresponding independent copy when available. Otherwise show its pending or unavailable status. Keep the failed local checks and download visible in each case.
