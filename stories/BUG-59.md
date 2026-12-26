# BUG-59 · Review the validation heading on the Admin invite form

Severity: low
Category: visual
Status: fixed

## Evidence

The [independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T151247Z.md) submitted an invalid address. The [app capture](../.pod/screenshots/STR-4/qa-admin-invite-error-390.png) keeps the heading “Invite a member.” The [mockup capture](../.pod/screenshots/STR-4/qa-mockup-admin-invite-error-390.png) uses “Invite member · Invalid email.” The inline validation and ability to correct the address worked.

## Acceptance

Show the comparison at the batch stop. If the founder chooses to align the heading, maintain inline accessible error feedback.

## Closure

At both widths the invalid email state uses the approved heading and an accessible inline alert. It retains the address for keyboard correction and a successful retry. See [independent STR-29 QA](../.pod/reports/STR-29-qa-20261226T040209Z.md). [PR #76](https://github.com/ajpasco/pod-test-auctions-codex/pull/76) merged at `c93af96` after all five checks passed on their first hosted run for `37c5521`.

[1280 app](../.pod/screenshots/STR-29/qa-app-admin-invite-error-1280.png) · [1280 mockup](../.pod/screenshots/STR-29/qa-mockup-admin-invite-error-1280.png) · [390 app](../.pod/screenshots/STR-29/qa-app-admin-invite-error-390.png) · [390 mockup](../.pod/screenshots/STR-29/qa-mockup-admin-invite-error-390.png)
