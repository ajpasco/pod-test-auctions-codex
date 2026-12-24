# STR-15: Choose auction emails and send ending reminders
Requirements: REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/preferences.py api/app/accounts/preferences.py api/app/notify/reminders.py api/app/notify/eligibility.py api/app/notify/jobs.py api/app/worker.py api/app/fixtures/preferences.py api/tests/test_preferences_reminders.py web/app/(account)/settings/** web/components/account/email-preferences.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/preferences.spec.ts

## What

- In Settings a member can change each optional auction email. Won, Sold and Listing removed remain required. Invitations, confirmation and reset stay account actions.
- Send one Ending in one hour reminder for a lot a member watches or bid on, even with both qualifications. Auction mail links to the right lot or order.
- Show save progress and preserve preferences on failure with a retry. Apply the current preferences and account access at message dispatch.
- Mockup screens include [settings](../docs/mockup.html#settings), [preferences saved](../docs/mockup.html#preferences-saved), [preferences failed](../docs/mockup.html#preferences-failed), [email ending](../docs/mockup.html#email-ending), [email outbid](../docs/mockup.html#email-outbid).

## Out of scope

Additional notification types or fixing the deferred mockup preference bug.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Save an opt-out and follow a qualification | works | Optional notices obey the saved setting. Required notices still send. |
| Settings timeout or another account | fails properly | Keep all local selections on timeout and refuse cross-account access. |
| Watch and bid, repeat scan, and a later distinct outbid | edge | One ending reminder per lot and member, one mail per qualifying outbid event, and a fresh event can notify again. |

## Notes

Needs STR-1, STR-2, STR-10 and STR-13.
