# BUG-75 · Review desktop heading alignment on account entry screens

Severity: low
Category: visual
Status: fixed
Owner: STR-6

## Evidence

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) found that the registration, confirmation and unavailable-confirmation headings follow the centered form’s edge. Their mockup headings sit at the shell edge. Compare the [registration app](../.pod/screenshots/STR-5/qa-app-join-1280.png) and [mockup](../.pod/screenshots/STR-5/qa-mockup-join-1280.png). The headings and actions are visible.

## Acceptance

Show the comparison at batch stop. If chosen by the founder, carry the selected alignment into the account recovery presentation in STR-6.

## Closure

Registration and confirmation headings aligned with the approved page margins. Forms remained centered and usable at both widths. See [independent STR-30 QA](../.pod/reports/STR-30-qa-20261226T043656Z.md). [PR #77](https://github.com/ajpasco/pod-test-auctions-codex/pull/77) merged at `1e8289e` after all five checks passed on their first hosted run for `1365e33`.

[1280 app](../.pod/screenshots/STR-30/qa-app-join-1280.png) · [1280 mockup](../.pod/screenshots/STR-30/qa-mockup-join-1280.png) · [390 app](../.pod/screenshots/STR-30/qa-app-join-390.png) · [390 mockup](../.pod/screenshots/STR-30/qa-mockup-join-390.png)
