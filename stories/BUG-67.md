# BUG-67 · Refresh a confirmation notice when the active account changes

Severity: medium
Category: core-flow
Status: fixed
Owner: STR-7
Workaround: Reload the confirmation page after changing accounts.

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that a notice left open through an account switch submits with the current session while showing the previous address. With two unconfirmed accounts, the action can replace the current account’s link and show misleading feedback. This was static review.

## Acceptance

When STR-7 places the confirmation notice on Browse, verify that the screen and resend action refer to the same currently authorized member, or refresh the notice before accepting the action. Use only isolated fixtures.

[Marketplace browser QA](../.pod/reports/BUG-142-qa-20261225T003851Z.md) verified the STR-18 behavior at both widths. Stale resend returned 409 with an account-change warning and queued no mail. Reloading showed the current account, its fresh resend went to the correct inbox, and the first account's original link remained usable.
