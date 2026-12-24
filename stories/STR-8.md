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
| REQ-2 AC1: Listing text and category bounds | fails properly | Accept title lengths 1 and 80, description lengths 1 and 2,000, and absent or 80-character location. An absent location omits the label. Empty required fields or values above those limits show “Enter a title up to 80 characters,” “Enter a description up to 2,000 characters” or “Enter up to 80 characters” as applicable. Missing or invalid category shows “Choose a category.” |
| Listing photo bounds | fails properly | Accept one through eight JPEG, PNG or HEIC photos up to 10 MB each. Zero, nine, oversize, mismatched file content or unsupported type shows “Add 1–8 JPEG, PNG or HEIC photos, up to 10 MB each.” Original bytes stay private and approved WebP variants omit metadata. |
| Listing price, duration and start bounds | fails properly | Accept $1.00 and $10,000.00 in USD, 1/3/5/7 days, and now or a local start within seven days including the upper boundary. Missing or invalid values show “Enter $1.00 to $10,000.00,” “Choose a duration” or “Choose now or a time within seven days” as applicable. Refuse over-two-decimal, below-minimum and above-maximum prices. |
| Phone preview and retained photos | works | At 390 × 844 CSS pixels Preview listing is reachable in the initial and invalid states with fields and errors available. After a different field fails, identify which photo selections were retained and whether reselection is needed. Correct and preview with the same photos in order. |
| REQ-2 AC2: Full draft correction, edit and publication | works | Validate, preview, edit and publish the scheduled draft through the publish action. Preview and the resulting public URL reflect the same title, description, location when present, category, ordered photos, start price, duration and edited local start. The published lot is Scheduled and linked to its own eligible management actions. Repeat with immediate publication and expect Live. |

## Notes

Needs STR-1, STR-5 and STR-7.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Apply all REQ-2 AC1 limits and messages. Use short-lived private R2 PUTs, origin restriction and JPEG/PNG/HEIC validation with Pillow and pillow-heif in jobs. Freeze canonical event evidence per [engineering](../docs/spec.md#durable-data-and-transitions). Use the approved lifecycle exception to FastAPI rule 3.

The STR-8 activation owns the `Test-change` for its corresponding listing write that currently expects 503 in `web/e2e/skeleton.spec.ts`. Preserve authenticated forwarding and response-equivalence assertions. Follow the normal locked-test rules when activating the route.

- [BUG-64](BUG-64.md), upload portion. Allow the configured upload origin in the browser policy and verify a real browser upload with isolated fixtures. Keep other origins excluded.
- [BUG-42](BUG-42.md). Verify every retained draft field and attachment after timeout retry, the corrected field after validation retry, and accessible feedback and duplicate prevention.

### Founder-approved repair

Opus 5.6 approved one repair round for the founder in `msg_d99467740e5b`, relayed in `msg_e0e403fc8ee6`. Use the independent STR-8 review and QA reports as evidence.

- Keep REQ-12’s ten-second limit on ordinary calls. Let an upload continue while it is making progress. On retry, send only the photos that did not arrive.
- Publish the version the seller previewed. If the draft has changed, refuse to publish and show the updated preview. Keep the change limited to that check and recovery.
- Record an unexpected photo processing failure, let the seller replace that photo, and allow later jobs to proceed.

Keep the current management link destinations for STR-9 to exercise. STR-9 owns the destination pages. BUG-109 through BUG-115 stay in the backlog. Keep the dependency audit and `checks/lint` intact while the founder considers Pillow.

1. Exactly put back `97b3132` in its own commit. Use the normal `Test-change:` and `Restores:` trailers and verify `web/e2e/skeleton.spec.ts` matches blob `e4f2fe1a0042c42d03d82a06d46b49e10ca6f1e8`.
2. Follow the put-back with a single separate activation `Test-change:` that changes only what cannot hold for the live PATCH route. Keep the other locked checks. The `Why:` line must explain that request body coverage moves and name the new proof. Follow the repository’s remaining trailer requirements.
3. Put the forwarding proof in a new test file. Send a distinctive update to an owned draft through each host and read back the saved fields. Keep existing authenticated forwarding and response-equivalence checks. Commit any new tests before the corresponding application repairs.

Run targeted and full verification. Report the Pillow audit result separately from product evidence for the one independent review and QA that follow.
