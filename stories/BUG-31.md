# BUG-31 · Label revealed maximums in a failed closed log

Severity: low
Category: visual
Status: open

## Finding

In the failed example, bid amounts are shown alongside events without indicating that they are revealed maximums.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-10 AC3 and AC4](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `failing-log` | 8 | [390 px](../.pod/screenshots/prd/failing-log-390.png), [1280 px](../.pod/screenshots/prd/failing-log-1280.png) | 137, 138 |

## Acceptance

- In a closed sale or unsold log with a failed check, label the disclosed amounts as revealed maximums. Keep the event sequence and its local inspection and download available. Cancellation continues to keep amounts and salts sealed.
