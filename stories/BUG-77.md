# BUG-77 · Review the resend acknowledgment emphasis

Severity: low
Category: visual
Status: fixed
Owner: STR-7

## Evidence

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) observed regular dark success text where the [mockup](../.pod/screenshots/STR-5/qa-mockup-confirmation-resent-390.png) uses green emphasis. The [app](../.pod/screenshots/STR-5/qa-app-confirmation-resent-390.png) shows the success heading and a new email reaches the local inbox.

## Acceptance

Show the comparison at batch stop. If chosen by the founder, apply the agreed status emphasis during STR-7 confirmation notice integration and retain the existing success message and status semantics.

## Closure

The resend acknowledgment kept its accessible status and message with the approved success emphasis. One local email arrived and the link opened signed-in Browse. See [independent STR-30 QA](../.pod/reports/STR-30-qa-20261226T043656Z.md). [PR #77](https://github.com/ajpasco/pod-test-auctions-codex/pull/77) merged at `1e8289e` after all five checks passed on their first hosted run for `1365e33`.

[1280 app](../.pod/screenshots/STR-30/qa-app-confirmation-resent-1280.png) · [1280 mockup](../.pod/screenshots/STR-30/qa-mockup-confirmation-resent-1280.png) · [390 app](../.pod/screenshots/STR-30/qa-app-confirmation-resent-390.png) · [390 mockup](../.pod/screenshots/STR-30/qa-mockup-confirmation-resent-390.png)
