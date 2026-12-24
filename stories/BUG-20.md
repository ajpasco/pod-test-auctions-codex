# BUG-20 · Keep mobile account correction and retry together

Severity: low
Category: visual
Status: fixed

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

## Merged product verification

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) verified Create account stays reachable at 390 × 844 before and after validation. The applicant corrected the form in place with other values preserved. [PR #20](https://github.com/ajpasco/pod-test-auctions-codex/pull/20) merged the product result into foundation.
