# STR-25: Remove an abusive rating with an audit record
Requirements: REQ-9, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/admin_ratings.py api/app/admin/ratings.py api/app/ratings/public_profile.py api/app/fixtures/admin_ratings.py api/tests/test_admin_ratings.py web/app/admin/ratings/** web/components/admin/remove-rating.tsx web/components/profile/ratings.tsx web/lib/api.ts web/e2e/admin-ratings.spec.ts

## What

- An admin sees the selected rating’s identifier, rater, rated account, date, stars and exact comment, where supplied, before removal.
- Removing the rating updates the public average, count and comment list and appends the administrative action. This is also the path for an existing comment that identifies an auction bidder.
- An unavailable or already-removed rating has a clear outcome. Restricted details stay in Admin.
- Mockup screens include [admin rating](../docs/mockup.html#admin-rating), [admin audit](../docs/mockup.html#admin-audit), [profile](../docs/mockup.html#profile), [rating private comment](../docs/mockup.html#rating-private-comment).

## Out of scope

Member edits, member deletion of ratings and any changing of bids.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Remove the selected abusive rating | works | Private preview identifies it precisely, the public aggregates exclude it and one audit entry is saved. |
| Non-admin attempt or unavailable record | fails properly | Return the authorized refusal or unavailable state without exposing the restricted preview. |
| Concurrent removals and mixed public evidence | edge | Only one removal is recorded. Profiles, public logs, downloads and emails together disclose no bidder identity link through the moderated material. |
| REQ-9 AC3: Moderation preview and public recalculation | works | Before removal show the exact rating ID, rater, rated account, date, stars and supplied comment. Remove the identifying rating and verify the recomputed public average, count and latest 20 visible comments, plus a single audit record. Public profile links and metadata do not disclose the bidder/lot association. |

## Notes

Needs STR-1, STR-18 and STR-24.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
