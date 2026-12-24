# BUG-26 · Show the admin search empty state only on no match

Severity: low
Category: visual
Status: open

## Finding

The admin view presents an empty-search affordance as a primary-looking action while a search result is visible.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-11 AC1](../docs/prd.md#req-11--administration), [REQ-12 AC2](../docs/prd.md#req-12--failures).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `admin` | 2 | [390 px](../.pod/screenshots/prd/admin-390.png), [1280 px](../.pod/screenshots/prd/admin-1280.png) | 127, 128 |

## Acceptance

- A matching query shows its results and usable moderation actions. A query with no matches shows the existing empty state in place of results.
