# BUG-76 · Review the resend sign-in action layout

Severity: high
Category: visual
Status: fixed
Owner: STR-6

## Evidence

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) found compact side-by-side Sign in and Forgot password actions after following an unusable confirmation link. The [mockup](../.pod/screenshots/STR-5/qa-mockup-confirmation-sign-in-390.png) shows stacked full-width actions. Both actions are reachable in the [app](../.pod/screenshots/STR-5/qa-app-confirmation-sign-in-390.png).

## Acceptance

Show the comparison at batch stop. If chosen by the founder, align the recovery actions in STR-6 while preserving keyboard and phone access.

## Closure

Both recovery actions aligned with the field edges. At both widths, keyboard, focus and touch activation worked. [BUG-298](BUG-298.md) tracks the remaining automated input combinations. See [independent STR-30 QA](../.pod/reports/STR-30-qa-20261226T043656Z.md). [PR #77](https://github.com/ajpasco/pod-test-auctions-codex/pull/77) merged at `1e8289e` after all five checks passed on their first hosted run for `1365e33`.

[1280 app](../.pod/screenshots/STR-30/qa-app-confirmation-sign-in-1280.png) · [1280 mockup](../.pod/screenshots/STR-30/qa-mockup-confirmation-sign-in-1280.png) · [390 app](../.pod/screenshots/STR-30/qa-app-confirmation-sign-in-390.png) · [390 mockup](../.pod/screenshots/STR-30/qa-mockup-confirmation-sign-in-390.png)
