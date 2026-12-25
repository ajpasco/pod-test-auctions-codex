# STR-14: Follow personal bid positions
Requirements: REQ-5, REQ-7, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/my_bids.py api/app/auctions/my_bids.py api/app/fixtures/my_bids.py api/tests/test_my_bids.py web/app/(account)/my-bids/** web/components/auction/my-bids-list.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/my-bids.spec.ts

## What

- A member opens My bids to see each auction they entered and their own Leading, Outbid, Won or Lost status. Links open the same current lot.
- Use existing private-position updates so a live change appears on open bidder views. An empty list gives a route back to Browse.
- After a failed or stale request keep the account boundary and show a usable retry.
- Mockup screens include [my bids](../docs/mockup.html#my-bids), [no bids](../docs/mockup.html#no-bids), [deletion leica](../docs/mockup.html#deletion-leica).

## Out of scope

Saved-receipt lookup and other members’ bid collections.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Live and finished participation | works | Each entered auction appears once with the right status and lot link. |
| Other member or expired session | fails properly | No private entries or maximums leak. |
| A missed change and empty account | edge | Status catches up when reopened or reconnected, and an empty account sees the specified empty state. |
| One entry per entered auction and empty My bids | works | Seed several accepted bids on one lot and other lots that are live or finished. Show each entered auction once with the member’s correct Leading, Outbid, Won or Lost state and a link to that lot. No entries shows the empty state with Browse. |

## Notes

Needs STR-1, STR-10, STR-11 and STR-12.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

The founder deferred the shared-browser account-switch timing case as [BUG-186](BUG-186.md), rated medium in decision `msg_c42b4c23fec0`. The independent review and QA stand for the unchanged application. BUG-180 through BUG-185 remain open.
