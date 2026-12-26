# BUG-60 · Review whether the invitation email names the inviter

Severity: high
Category: visual
Status: fixed
Owner: STR-5

## Evidence

The [independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T151247Z.md) compared the [delivered email](../.pod/screenshots/STR-4/qa-delivered-email-390.png) with the [approved mockup](../.pod/screenshots/STR-4/qa-mockup-email-invite-390.png). The mockup names the inviter. The delivered local email says “You’ve been invited to join Lotline.” Delivery, correct destination and expiry passed.

## Acceptance

Show the difference at the batch stop. If the founder chooses to show an inviter, review the approved copy and authorization in the shared account email work in [STR-5](STR-5.md). Preserve privacy, delivery and the invitation action.

## Closure

Both locally delivered formats named the authorized inviter and omitted private account data. Keyboard access, the invitation destination, single use, seven-day expiry and operator enrollment passed. The separate high email title issue is [BUG-297](BUG-297.md). See [independent STR-29 QA](../.pod/reports/STR-29-qa-20261226T040209Z.md). [PR #76](https://github.com/ajpasco/pod-test-auctions-codex/pull/76) merged at `c93af96` after all five checks passed on their first hosted run for `37c5521`.

[1280 app](../.pod/screenshots/STR-29/qa-app-email-invite-1280.png) · [1280 mockup](../.pod/screenshots/STR-29/qa-mockup-email-invite-1280.png) · [390 app](../.pod/screenshots/STR-29/qa-app-email-invite-390.png) · [390 mockup](../.pod/screenshots/STR-29/qa-mockup-email-invite-390.png)
