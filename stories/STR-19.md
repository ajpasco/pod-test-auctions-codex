# STR-19: Remove an open listing as Admin
Requirements: REQ-2, REQ-4, REQ-7, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/admin_listings.py api/app/admin/listings.py api/app/auctions/lifecycle.py api/app/log/entries.py api/app/log/export.py api/app/fixtures/admin_cancellation.py api/tests/test_admin_cancellation.py web/app/admin/listings/** web/app/(public)/lots/** web/components/admin/remove-listing.tsx web/components/auction/result.tsx web/lib/api.ts web/e2e/admin-cancellation.spec.ts

## What

- An admin finds the lot, supplies the required 1–500 character private reason and removes it. The public status and timeline say Listing removed by an administrator, with no private reason.
- Before cutoff, removal with bids records one cancellation, keeps seals closed permanently and sends Listing removed once per bidder with a public record link.
- After cutoff, removal preserves the pending or recorded outcome. A cancelled lot has no winner, settlement price or order.
- Mockup screens include [admin remove](../docs/mockup.html#admin-remove), [admin reason error](../docs/mockup.html#admin-reason-error), [cancelled](../docs/mockup.html#cancelled), [cancelled receipt](../docs/mockup.html#cancelled-receipt), [email removed](../docs/mockup.html#email-removed).

## Out of scope

Independent publication and the standalone verifier’s cancellation checks.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Remove open lot with bids | works | One sealed cancellation, private audit reason, one mail per bidder and one eligible publication intent. |
| Non-admin or missing, empty or overlong reason | fails properly | No action is applied. Preserve typed values for correction. |
| Remove concurrently with bids or after cutoff during closer recovery | edge | Respect row-lock ordering and the firm cutoff. No mutation of bids, no duplicate mail, and no reason, maximums, salts or identities in the public record or email. |
| Admin cancellation has no settlement | edge | Cancel a lot with accepted bids before the firm cutoff and repeat the action. The exact accepted bids remain, one cancellation event and one Listing removed email per bidder exist, and no winner, settlement price or order is created. Check the same request at the cutoff while the closer is down and preserve the eventual normal result. |
| REQ-11 AC2: Removal reason boundaries and public cancellation wording | fails properly | Accept 1 and 500 plain-text characters. Empty or 501 characters show “Enter a reason up to 500 characters” with editable input. A valid removal retains the exact reason in the restricted audit. Public history, JSON and each bidder email say “Listing removed by an administrator,” and the email opens the matching cancellation record. |
| Admin listing search and empty state | works | Open a matching lot from search and see its removal action. With no matches show the empty state. A query over 100 characters shows “Enter up to 100 characters” and can be corrected. |

## Notes

Needs STR-1, STR-2, STR-9, STR-10, STR-12 and STR-18.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Call `auctions.lifecycle.cancel` under the approved scoped FastAPI rule 3 exception. Queue the committed cancellation signal for viewers and deletion recheck.

The STR-19 activation owns the `Test-change` for its corresponding administrative removal write that currently expects 503 in `web/e2e/skeleton.spec.ts`. Preserve authenticated forwarding and response-equivalence assertions. Follow the normal locked-test rules when activating the route.
