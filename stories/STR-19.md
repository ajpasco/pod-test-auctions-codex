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

## Notes

Needs STR-1, STR-2, STR-9, STR-10, STR-12 and STR-18.

Call `auctions.lifecycle.cancel` under the approved scoped FastAPI rule 3 exception. Queue the committed cancellation signal for viewers and deletion recheck.
