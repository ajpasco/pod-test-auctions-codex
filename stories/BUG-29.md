# BUG-29 · Name the auction while verification publication is pending

Severity: low
Category: visual
Status: open

## Finding

The pending-publication view shows a fingerprint, history and download with no auction name.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-10 AC4 and AC7](../docs/prd.md#req-10--public-log-and-verification).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `verify-pending` | 8 | [390 px](../.pod/screenshots/prd/verify-pending-390.png), [1280 px](../.pod/screenshots/prd/verify-pending-1280.png) | 133, 134 |

## Acceptance

- During pending publication, show the auction title with the corresponding recorded fingerprint, event history and local download, alongside the separate publication status.
