# BUG-85 · Review desktop heading alignment on the Admin invite form

Severity: low
Category: visual
Status: fixed

## Evidence

[Independent foundation STR-4 QA](../.pod/reports/STR-4-qa-20261224T174259Z.md) found that the desktop heading aligns with the centered card. The [mockup](../.pod/screenshots/STR-4/qa-174259-mockup-admin-invite-1280.png) places it at the page’s left margin. The [app capture](../.pod/screenshots/STR-4/qa-174259-admin-invite-1280.png) shows the heading and form remain visible.

## Acceptance

Show the difference at batch stop. If chosen by the founder, align the heading and preserve routing and form feedback.

## Closure

The heading follows the approved margins on desktop and phone. Admin, Invite member, Invite sent and Back to Admin routing passed. See [independent STR-29 QA](../.pod/reports/STR-29-qa-20261226T040209Z.md). [PR #76](https://github.com/ajpasco/pod-test-auctions-codex/pull/76) merged at `c93af96` after all five checks passed on their first hosted run for `37c5521`.

[1280 app](../.pod/screenshots/STR-29/qa-app-admin-invite-1280.png) · [1280 mockup](../.pod/screenshots/STR-29/qa-mockup-admin-invite-1280.png) · [390 app](../.pod/screenshots/STR-29/qa-app-admin-invite-390.png) · [390 mockup](../.pod/screenshots/STR-29/qa-mockup-admin-invite-390.png)
