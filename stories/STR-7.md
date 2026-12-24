# STR-7: Browse and search the public catalog
Requirements: REQ-2, REQ-5, REQ-6, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/catalog.py api/app/listings/catalog.py api/app/listings/search.py api/app/fixtures/catalog.py api/app/seed.py api/tests/test_catalog.py web/app/(public)/browse/** web/app/(public)/lots/** web/components/catalog/** web/components/auction/lot-detail.tsx web/components/navigation.tsx web/lib/feature-availability.ts web/lib/api.ts web/e2e/catalog.spec.ts load/search.js

## What

- Visitors, unconfirmed members and confirmed members browse the same public lots and open the same lot details. Preserve the viewer’s role when returning. Show status, price, countdown, image and bid count, with an Ending soon warning under 15 minutes.
- Search title, description, category, lot number and location. Apply category, price and status filters and five sort choices. Page 24 at a time with stable ordering. Only unfiltered Live shows featured lots with previous and next controls.
- Clear all filters to the default Live catalog. Keep invalid range and query inputs visible beside their messages. Show empty and unavailable states. Use the Lotline desktop and phone layouts and formats.
- Mockup screens include [browse](../docs/mockup.html#browse), [visitor](../docs/mockup.html#visitor), [unconfirmed browse](../docs/mockup.html#unconfirmed-browse), [visitor results](../docs/mockup.html#visitor-results), [leica lot](../docs/mockup.html#leica-lot), [closed browse](../docs/mockup.html#closed-browse), [Technics verification](../docs/mockup.html#verify-closed), [scheduled results](../docs/mockup.html#scheduled-results), [no results](../docs/mockup.html#no-results), [filter error](../docs/mockup.html#filter-error), [hasselblad closed](../docs/mockup.html#hasselblad-closed).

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
| Scheduled return by viewer role | works | As a visitor, unconfirmed member and confirmed member, open the same Scheduled lot, return through Scheduled results and then Browse. The role survives each hop. Visitor protected actions lead to sign-in, unconfirmed bid and sell actions lead to confirmation, and confirmed members can reach eligible bid and sell entry points. |
| REQ-6 AC3: Public cards and warning | works | Porsche shows its current price, accepted count and readable remaining time. The scheduled chair shows its photo, start price and local start time. Each opens its own lot. On the signed-out card compare 15 minutes with less than 15 minutes. Only the latter adds warning color and text describing the urgency at 390 and 1280 CSS pixels. |
| Public catalog grouping and confirmation | works | At 390 and 1280 CSS pixels visitors and unconfirmed members see grouped navigation and filters and distinct cards without an extra outer card. The email confirmation action sits with the notice before the unconfirmed results and leaves browsing available. |
| Closed results and return to Live | works | Closed shows all matching cards with the same navigation. Technics opens its corresponding closed verification and Live returns to the Live catalog. |
| Published descriptions and detail layout | works | Across the published Porsche, Leica, Rolex, Hasselblad and other listed detail fixtures, the lot’s own description and condition when supplied appear to visitors, unconfirmed and confirmed members with their role-appropriate actions. Phone layout stacks photo, bidding area and description. Desktop puts photo and description beside bidding. Featured composition appears only in Browse. |
| REQ-6 AC1: Search fields, sorting and filters | works | Independently match title, description, category, lot number and location. Empty and 100-character queries work. Compare Ending soon, Newest, Most bids, Lowest price and Highest price on lots with distinct values. Live defaults to Ending soon. Walk featured previous and next, then search, filter or switch to Closed and check featured is hidden. Clear visitor query, category, both bounds and status to restore default results. |
| REQ-6 AC2: Catalog pagination and time boundaries | edge | With 25 matches show 24 on page one and one on page two. Previous and Next appear only where applicable. Include a Live lot exactly one hour from closing in Ending soon, exclude one just over the hour, and exclude Scheduled lots. |
| REQ-6 AC4: Invalid catalog input and empty results | fails properly | A 101-character query shows “Enter up to 100 characters.” Negative, over-two-decimal or reversed bounds show “Enter a valid price range” beside the retained bounds. Valid zero, two decimals and equal bounds work. Zero matches show “No auctions match. Try fewer words or another category.” A missing or unavailable lot explains its state. |
| Search and price guidance before submission | works | Before submitting or triggering validation, the guidance beside the query states the 100-character limit. Guidance beside the price inputs states that both USD bounds are nonnegative, allow up to two decimal places and require the minimum to be no greater than the maximum when both are entered. |

## Notes

Needs STR-1 and STR-5.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Use one catalog read model across roles, with an explicit public allowlist, stable lot-ID tie break and indexes in [the spec](../docs/spec.md#durable-data-and-transitions). Seed status variants before their transition stories. Extend `uv run python -m app.seed --load-test` to the 100,000-listing fixture and verify the production refusal.
