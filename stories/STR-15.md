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

Additional notification types and changes to the offline prototype.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Save an opt-out and follow a qualification | works | Optional notices obey the saved setting. Required notices still send. |
| Another account’s settings | fails properly | Refuse cross-account reads and writes. |
| REQ-7 AC3: Watch and bid, repeat scan, and a later distinct outbid | edge | One ending reminder per lot and member, one mail per qualifying outbid event, and a fresh event can notify again. |
| REQ-7 AC4: All six preferences survive retry | fails properly | Set distinct selections for Outbid, Ending in one hour, Lost, Unsold, Payment received and Unpaid. Fail save and keep all six labeled controls visible at 390 and 1280 CSS pixels with those selections. Retry sends the same six values and persists them once. No account action or mandatory email category becomes optional. |
| REQ-7 AC2: One-hour timing and event identity | edge | A watcher and a bidder each qualify. A member who both watches and bid gets one reminder when the lot enters its one-hour window even after a repeat scan. A later distinct loss of the lead can send a new Outbid message. Each mail opens the affected lot and respects its own preference. |

## Notes

Needs STR-1, STR-2, STR-10 and STR-13.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

The STR-15 activation owns the `Test-change` for its corresponding preference write that currently expects 503 in `web/e2e/skeleton.spec.ts`. Preserve authenticated forwarding and response-equivalence assertions. Follow the normal locked-test rules when activating the route.

- [BUG-44](BUG-44.md). Commit an opt-out during the last event lookup before dispatch. Suppress the optional email using the latest preference and preserve required notices and account-action mail.
- [BUG-92](BUG-92.md). Exercise the existing signed-in Account link and verify it opens usable Settings with only the controls released in this story.
