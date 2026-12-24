# BUG-14 · Show published descriptions across lot detail views

Severity: low
Category: visual
Status: open

## Finding

The sampled public lot views omit the published description or condition information.

The founder deferred this correction to the frozen mockup. The applicable product criteria remain binding. [REQ-2 AC2](../docs/prd.md#req-2--listings), [REQ-6 AC1](../docs/prd.md#req-6--search-and-browse), [REQ-13 AC2](../docs/prd.md#req-13--display).

## Evidence

[Independent design check](../.pod/reports/product-design-check-20261224T020319Z.md). Report line numbers and captures identify every finding in this item.

| Section | Check | Width and capture | Report lines |
| --- | --- | --- | --- |
| `other-featured` | 8 | [390 px](../.pod/screenshots/prd/other-featured-390.png), [1280 px](../.pod/screenshots/prd/other-featured-1280.png) | 49, 50 |
| `leica-lot` | 8 | [390 px](../.pod/screenshots/prd/leica-lot-390.png), [1280 px](../.pod/screenshots/prd/leica-lot-1280.png) | 51, 52 |
| `lot-1291` | 8 | [390 px](../.pod/screenshots/prd/lot-1291-390.png), [1280 px](../.pod/screenshots/prd/lot-1291-1280.png) | 53, 54 |
| `lot-1285` | 8 | [390 px](../.pod/screenshots/prd/lot-1285-390.png), [1280 px](../.pod/screenshots/prd/lot-1285-1280.png) | 55, 56 |
| `lot-1262` | 8 | [390 px](../.pod/screenshots/prd/lot-1262-390.png), [1280 px](../.pod/screenshots/prd/lot-1262-1280.png) | 57, 58 |
| `lot-1254` | 8 | [390 px](../.pod/screenshots/prd/lot-1254-390.png), [1280 px](../.pod/screenshots/prd/lot-1254-1280.png) | 59, 60 |
| `lot-1252` | 8 | [390 px](../.pod/screenshots/prd/lot-1252-390.png), [1280 px](../.pod/screenshots/prd/lot-1252-1280.png) | 61, 62 |
| `lot-1248` | 8 | [390 px](../.pod/screenshots/prd/lot-1248-390.png), [1280 px](../.pod/screenshots/prd/lot-1248-1280.png) | 63, 64 |
| `lot-1242` | 8 | [390 px](../.pod/screenshots/prd/lot-1242-390.png), [1280 px](../.pod/screenshots/prd/lot-1242-1280.png) | 65, 66 |
| `lot-1237` | 8 | [390 px](../.pod/screenshots/prd/lot-1237-390.png), [1280 px](../.pod/screenshots/prd/lot-1237-1280.png) | 67, 68 |
| `lot-1233` | 8 | [390 px](../.pod/screenshots/prd/lot-1233-390.png), [1280 px](../.pod/screenshots/prd/lot-1233-1280.png) | 69, 70 |
| `visitor-porsche` | 8 | [390 px](../.pod/screenshots/prd/visitor-porsche-390.png), [1280 px](../.pod/screenshots/prd/visitor-porsche-1280.png) | 71, 72 |
| `visitor-public-lot` | 8 | [390 px](../.pod/screenshots/prd/visitor-public-lot-390.png), [1280 px](../.pod/screenshots/prd/visitor-public-lot-1280.png) | 73, 74 |
| `visitor-rolex` | 8 | [390 px](../.pod/screenshots/prd/visitor-rolex-390.png), [1280 px](../.pod/screenshots/prd/visitor-rolex-1280.png) | 75, 76 |
| `visitor-hasselblad` | 8 | [390 px](../.pod/screenshots/prd/visitor-hasselblad-390.png), [1280 px](../.pod/screenshots/prd/visitor-hasselblad-1280.png) | 77, 78 |
| `unconfirmed-public-lot` | 8 | [390 px](../.pod/screenshots/prd/unconfirmed-public-lot-390.png), [1280 px](../.pod/screenshots/prd/unconfirmed-public-lot-1280.png) | 79, 80 |
| `unconfirmed-rolex` | 8 | [390 px](../.pod/screenshots/prd/unconfirmed-rolex-390.png), [1280 px](../.pod/screenshots/prd/unconfirmed-rolex-1280.png) | 81, 82 |
| `unconfirmed-hasselblad` | 8 | [390 px](../.pod/screenshots/prd/unconfirmed-hasselblad-390.png), [1280 px](../.pod/screenshots/prd/unconfirmed-hasselblad-1280.png) | 83, 84 |

## Acceptance

- Each listed detail shows its own published description, including condition when supplied. The same lot shows the same description to signed-out, unconfirmed and confirmed viewers with their appropriate bid controls. Check phone and desktop placement under REQ-13 AC2.
