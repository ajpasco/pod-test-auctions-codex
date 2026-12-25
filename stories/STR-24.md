# STR-24: Rate the other party after payment
Requirements: REQ-8, REQ-9, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/ratings.py api/app/routers/profiles.py api/app/ratings/submit.py api/app/ratings/privacy.py api/app/ratings/public_profile.py api/app/fixtures/ratings.py api/tests/test_ratings.py web/app/(account)/orders/** web/app/(public)/profiles/** web/components/profile/ratings.tsx web/components/orders/rating-form.tsx web/lib/api.ts web/e2e/ratings.spec.ts

## What

- After payment each party can give the other one permanent 1–5 star rating with an optional plain-text comment up to 500 characters. Show confirmation and preserve fields for correction.
- Reject a comment linking a bidder or pseudonym to a lot or an account. Show the documented prompt and let the user retry or submit stars alone.
- Public profiles show the visible average, count and latest 20 visible comments without links to pseudonyms or private orders.
- Mockup screens include [rate seller](../docs/mockup.html#rate-seller), [rate buyer](../docs/mockup.html#rate-buyer), [rating error](../docs/mockup.html#rating-error), [rating private comment](../docs/mockup.html#rating-private-comment), [rated](../docs/mockup.html#rated), [profile](../docs/mockup.html#profile).

## Out of scope

Removing ratings as an admin and delaying deletion for optional ratings.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-9 AC1: Paid parties each rate once | works | Show confirmation and update the correct public aggregates. |
| Unpaid, unrelated, duplicate, bad stars, too-long or identifying comment | fails properly | Refuse the prohibited write, preserve input and allow retry or stars alone as appropriate. |
| REQ-9 AC2: Two tab submits and more than 20 visible comments | edge | Keep one rating per party and show accurate count and average with only the latest 20. |
| REQ-14 AC4: Ratings validation, permanence and discreet retry | fails properly | Empty, fractional, zero or six stars show “Choose 1–5 stars.” A 501-character comment shows “Enter up to 500 characters.” Allow 1 and 5 stars and an absent or 500-character plain-text comment. Reject bidder name/lot associations, receipt codes and pseudonym-account links with “Remove bidder names, receipt codes and details that identify a bidder in an auction.” Keep the draft private and allow correction or stars alone. A member cannot change or remove an accepted rating. |

## Notes

Needs STR-1 and STR-23.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

**Founder decision on rating privacy.** Resolve critical [BUG-245](BUG-245.md) in one correction round before QA. Apply the new paid-order title check only to a seller's rating of the buyer. Before publication, reject a comment using a recognizable identifying word or number from the relevant lot title. Ordinary praise using only everyday title words such as “with” must still go through. Preserve the existing checks for both directions and allow a buyer's otherwise non-identifying comment about the item on the seller's profile.

Use fictional local fixtures to exercise the private draft, approved warning, correction and stars-only paths, and confirm absence of identifying text and aggregate changes before a safe submission. Keep the approved PRD and matrix. Treat findings about nicknames, misspellings and vague descriptions as medium backlog under this scope. STR-25 provides the approved Admin removal workflow. Keep the remaining medium and low findings in the backlog. Decision `msg_5e72f0352163` approves plan `65a4f6a` with these limits.

**Founder disposition after the second review.** Test the existing correction in QA. The original BUG-245 disclosure is fixed if QA confirms the refusal and private retry. The spacing variant is medium, category core-flow, and remains in BUG-250. The ordinary praise case remains medium under BUG-246. The founder treats further wording variants as medium backlog within this correction. Review accepted the locked-test addition. Continue to the normal story merge when independent QA passes with no critical or high. Follow with STR-25. Decision `msg_7a271384ea45`.
