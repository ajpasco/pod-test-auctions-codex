# BUG-16 · Align desktop form headings with their forms

Severity: low
Category: visual
Status: fixed

## Finding

Desktop bid-review and sign-in headings sit at the far left of their centered forms.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-3 AC4](../docs/prd.md#req-3--automatic-bidding), [REQ-1 AC4](../docs/prd.md#req-1--invite-only-accounts), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `bid-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-review-1280.png) | 87 |
| `bid-1233-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1233-review-1280.png) | 88 |
| `bid-1237-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1237-review-1280.png) | 89 |
| `bid-1242-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1242-review-1280.png) | 90 |
| `bid-1248-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1248-review-1280.png) | 91 |
| `bid-1252-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1252-review-1280.png) | 92 |
| `bid-1254-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1254-review-1280.png) | 93 |
| `bid-1262-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1262-review-1280.png) | 94 |
| `bid-1268-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1268-review-1280.png) | 95 |
| `bid-1285-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1285-review-1280.png) | 96 |
| `bid-1291-review` | 3 | [1280 px](../.pod/screenshots/prd/bid-1291-review-1280.png) | 97 |
| `rolex-review` | 3 | [1280 px](../.pod/screenshots/prd/rolex-review-1280.png) | 98 |
| `sign-in` | 3 | [1280 px](../.pod/screenshots/prd/sign-in-1280.png) | 113 |

## Acceptance

- At 1280 CSS pixels, align the heading with the corresponding lot review or sign-in form so the action and its context read as one group.

## Partial verification

STR-3 QA confirmed that the sign-in heading and form both begin at x=404 at 1280 CSS pixels and the reset link is reachable. [QA report](../.pod/reports/STR-3-qa-20261224T142811Z.md). This portion merged in [PR #7](https://github.com/ajpasco/pod-test-auctions-codex/pull/7). [STR-10 QA](../.pod/reports/STR-10-qa-20261225T030811Z.md) confirmed the desktop bid-review alignment on all thirteen eligible live lots.
