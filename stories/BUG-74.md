# BUG-74 · Review the registration validation heading and field outline

Severity: low
Category: visual
Status: fixed
Owner: STR-6

## Evidence

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) compared the [app](../.pod/screenshots/STR-5/qa-app-join-errors-390.png) and [mockup](../.pod/screenshots/STR-5/qa-mockup-join-errors-390.png) at 390 CSS pixels. The heading remains “Join by invite” and the invalid field has a neutral border. The inline correction is readable and the account action stays reachable.

## Acceptance

Show the comparison at batch stop. If chosen by the founder, align the shared account validation presentation when STR-6 adds password recovery, preserving the accessible inline feedback and narrow-viewport action.

## Closure

Invalid registration fields showed the approved heading, field outlines and associated errors. Retained values and the visible submission action supported correction at both widths. See [independent STR-30 QA](../.pod/reports/STR-30-qa-20261226T043656Z.md). [PR #77](https://github.com/ajpasco/pod-test-auctions-codex/pull/77) merged at `1e8289e` after all five checks passed on their first hosted run for `1365e33`.

[1280 app](../.pod/screenshots/STR-30/qa-app-join-errors-1280.png) · [1280 mockup](../.pod/screenshots/STR-30/qa-mockup-join-errors-1280.png) · [390 app](../.pod/screenshots/STR-30/qa-app-join-errors-390.png) · [390 mockup](../.pod/screenshots/STR-30/qa-mockup-join-errors-390.png)
