# STR-13: Save and revisit watched lots
Requirements: REQ-6, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/watches.py api/app/listings/watches.py api/app/fixtures/watches.py api/tests/test_watches.py web/app/(account)/watchlist/** web/components/catalog/lot-card.tsx web/components/auction/lot-detail.tsx web/components/watch-toggle.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/watchlist.spec.ts

## What

- A member can watch or unwatch from a card or lot detail and see the same state in Watchlist. Saving survives reload and removal updates all views.
- An empty Watchlist explains how to find lots. Protected watch actions ask a visitor to sign in.
- Pending deletion still permits tracking under the account’s existing access.
- Mockup screens include [browse](../docs/mockup.html#browse), [leica lot](../docs/mockup.html#leica-lot), [watchlist](../docs/mockup.html#watchlist), [watchlist filled](../docs/mockup.html#watchlist-filled).

## Out of scope

My bids and reminder delivery.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Save from card, reload and remove in Watchlist | works | Persistence and every visible watch state agree. |
| Signed-out or cross-account operation | fails properly | No other watch state is visible or changed. |
| Repeated save or removal and empty list | edge | There is at most one saved lot per member and the last removal returns the empty state. |
| Unwatch Hasselblad from Watchlist | works | Save Hasselblad from the catalog, reload, unwatch it with the Watchlist card control, then open its catalog card and lot detail. It disappears from Watchlist and both public-lot surfaces show the same unsaved state. |
| REQ-7 AC1: Watch and unwatch from lot detail | works | Watch an unsaved lot using its detail control. After reload, the detail and catalog card both show it saved and Watchlist contains the lot. Unwatch using the same detail control and reload again. The detail and card both show it unsaved and Watchlist omits it. |

## Notes

Needs STR-1, STR-5 and STR-7.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.
