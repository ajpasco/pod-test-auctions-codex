# STR-7: Browse and search the public catalog
Requirements: REQ-2, REQ-5, REQ-6, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/catalog.py api/app/listings/catalog.py api/app/listings/search.py api/app/fixtures/catalog.py api/app/seed.py api/tests/test_catalog.py web/app/(public)/browse/** web/app/(public)/lots/** web/components/catalog/** web/components/auction/lot-detail.tsx web/components/navigation.tsx web/lib/feature-availability.ts web/lib/api.ts web/e2e/catalog.spec.ts load/search.js

## What

- Visitors, unconfirmed members and confirmed members browse the same public lots and open the same lot details. Preserve the viewer’s role when returning. Show status, price, countdown, image and bid count, with an Ending soon warning under 15 minutes.
- Search title, description, category, lot number and location. Apply category, price and status filters and five sort choices. Page 24 at a time with stable ordering. Only unfiltered Live shows featured lots with previous and next controls.
- Clear all filters to the default Live catalog. Keep invalid range and query inputs visible beside their messages. Show empty and unavailable states. Use the Lotline desktop and phone layouts and formats.
- Mockup screens include [browse](../docs/mockup.html#browse), [visitor](../docs/mockup.html#visitor), [unconfirmed browse](../docs/mockup.html#unconfirmed-browse), [visitor results](../docs/mockup.html#visitor-results), [leica lot](../docs/mockup.html#leica-lot), [closed browse](../docs/mockup.html#closed-browse), [scheduled results](../docs/mockup.html#scheduled-results), [no results](../docs/mockup.html#no-results), [filter error](../docs/mockup.html#filter-error), [hasselblad closed](../docs/mockup.html#hasselblad-closed).

## Out of scope

Creating, watching or bidding on lots and subscribing to live updates.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Search Leica in all three roles | works | Each finds Leica M6 Classic at $2,875, with role-appropriate actions. |
| Cameras and $2,600 ceiling | works | Only the $2,500 Hasselblad remains. Nikon at $2,625 is excluded. |
| Invalid filters, no matches or missing lot | fails properly | Preserve invalid fields, show the specified validation/empty copy or explain the lot state. |
| Reset, equal sort values, exact hour boundary and 24/25 results | edge | Default featured state returns, ordering stays stable, Ending soon follows the one-hour rule and pagination stays correct. |
| Responsive browse and search scale | edge | Show 4/3/2 columns at 1,440/768/390 widths and a non-featured lot in the first 390 × 844 viewport. The seeded 100,000-listing proof measures search p95 ≤ 1 s. |

## Notes

Needs STR-1 and STR-5.

Use one catalog read model across roles, with an explicit public allowlist, stable lot-ID tie break and indexes in [the spec](../docs/spec.md#durable-data-and-transitions). Seed status variants before their transition stories. Extend `uv run python -m app.seed --load-test` to the 100,000-listing fixture and verify the production refusal.
