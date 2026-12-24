# STR-8: Preview and publish a seller listing
Requirements: REQ-2, REQ-5, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/listings.py api/app/listings/drafts.py api/app/listings/photos.py api/app/listings/jobs.py api/app/auctions/lifecycle.py api/app/log/entries.py api/app/log/encoding.py api/app/fixtures/sell.py api/tests/test_publish.py web/app/(sell)/sell/** web/components/sell/draft-form.tsx web/components/sell/preview.tsx web/lib/api.ts web/e2e/publish.spec.ts tests/vectors/log-encoding*

## What

- A confirmed seller enters the required details, selects up to eight supported photos and chooses a start and duration. The preview shows the exact draft as buyers will see it.
- Return from preview or validation to the same draft, preserving details, photos and schedule. Publishing confirms and links to that exact public lot, marked Scheduled or Live.
- Original photos remain private. The worker validates actual type and size and publishes metadata-stripped WebP variants. Publication records one auction with its opening terms and exposes only public data.
- Mockup screens include [sell](../docs/mockup.html#sell), [listing errors](../docs/mockup.html#listing-errors), [listing preview](../docs/mockup.html#listing-preview), [scheduled preview](../docs/mockup.html#scheduled-preview), [scheduled published](../docs/mockup.html#scheduled-published).

## Out of scope

Editing or cancelling a published listing, bidding and close.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Immediate and scheduled publication | works | Persist the right fields and photo order, record opening terms and link to the correct public lot. |
| Invalid field, unreadable or oversized photo, wrong owner or unconfirmed member | fails properly | Keep the draft and offer correction. No invalid listing or original photo becomes public. |
| Edited scheduled draft and duplicate publish | edge | The title, details, photos and revised time survive the round trip. One listing produces one auction on retry. |

## Notes

Needs STR-1, STR-5 and STR-7.

Apply all REQ-2 AC1 limits and messages. Use short-lived private R2 PUTs, origin restriction and JPEG/PNG/HEIC validation with Pillow and pillow-heif in jobs. Freeze canonical event evidence per [engineering](../docs/spec.md#durable-data-and-transitions). Use the approved lifecycle exception to FastAPI rule 3.
