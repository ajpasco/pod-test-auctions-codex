# BUG-51 · Make recovery from the sign-in pause reachable on the current screen

Severity: medium
Category: core-flow
Status: fixed
Owner: BUG-142
Workaround: Reload the sign-in page after the pause.

## Evidence

The [independent STR-3 review](../.pod/reports/STR-3-review-20261224T142503Z.md) found that the paused screen only offers password reset. A member who waits the full pause on that screen must leave or reload before trying again. This was found by static review.

## Acceptance

When [STR-6](STR-6.md) connects password recovery back to sign-in, verify the paused screen offers a clear route to retry after the server permits it. The pause stays enforced before expiry, and reset remains reachable throughout.

Independent QA left the paused page open through expiry. The form stayed hidden until reload. [STR-3 QA](../.pod/reports/STR-3-qa-20261224T142811Z.md).

[Marketplace browser QA](../.pod/reports/BUG-142-qa-20261225T003851Z.md) reproduced the stale paused screen at both 390 and 1280 pixels on batch `c7e2b37`. Correct credentials were refused before expiry, the password reset action worked, and reloading after expiry restored sign-in. BUG-142 is the scoped repair.

[Post-fix browser QA](../.pod/reports/BUG-142-qa-20261225T005848Z.md) verified that the same member can reopen sign-in and reach Browse after expiry without reloading at both widths. Correct credentials still receive 429 during the pause. Early warning visibility is tracked in [BUG-143](BUG-143.md).
