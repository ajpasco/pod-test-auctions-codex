# BUG-27 · Keep admin account search results relevant

Severity: low
Category: visual
Status: open

## Finding

The query for Dylan also displays a restore action for Avery Brooks without a visible matching reason.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-11 AC1](../docs/prd.md#req-11--administration).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `admin-accounts` | 8 | [390 px](../.pod/screenshots/prd/admin-accounts-390.png), [1280 px](../.pod/screenshots/prd/admin-accounts-1280.png) | 129, 130 |

## Acceptance

- With the supplied names and a query that matches only Dylan, show matching accounts and keep each moderation action attached to its matching account.
