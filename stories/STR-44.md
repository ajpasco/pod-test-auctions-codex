# STR-44: Keep auction views current and restore the My bids return
Requirements: REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-13
Visible: yes
Product: yes
Files: web/app/(public)/browse/** web/app/(account)/watchlist/** web/app/(account)/my-bids/** web/app/(public)/lots/** web/components/catalog/** web/components/auction/live-controls.tsx web/components/auction/live-status.tsx web/components/auction/my-bids-list.tsx web/components/auction/result.tsx web/lib/live.ts api/app/listings/catalog.py api/app/auctions/live.py api/app/routers/live.py api/app/routers/catalog.py api/tests/test_final_check_catalog_live.py web/e2e/final-check-auction-views.spec.ts

## What

- [BUG-194](BUG-194.md) Browse, Featured and Watchlist cards keep price, bid count, deadline and status current while the page is open, including extensions and close, within the REQ-5 update window.
- [BUG-391](BUG-391.md) The [extended lot](../docs/mockup.html#observer-extended) retains Bidding extended on direct entry and reload while the recorded extension applies.
- [BUG-392](BUG-392.md) A [closed lot](../docs/mockup.html#hasselblad-closed) entered from My bids offers Back to My bids. Other entry paths retain their established return behavior.

## Out of scope

Bid input, review and outcome, scheduled layout changes, unrelated catalog redesign, auction decision rules and receipt actions.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-5 AC1 · keep Browse, Featured, Watchlist and detail open on the same fictional lot | works | A normal accepted bid and updated deadline refresh actual current price, count and deadline within the approved window without reload. |
| REQ-4 AC1 and REQ-5 AC1 · extension, reconnect and recorded close | edge | Cards reflect the extended deadline and recorded close rather than settling early, and retain ordinary filtering and Watchlist actions. |
| REQ-4 AC1 · open an already-extended lot fresh or reload | works | Bidding extended and the actual deadline appear both ways. A lot with an unchanged deadline has no extension message. |
| REQ-7 AC1 · follow a closed lot from My bids and from Browse | works | The My bids path returns to My bids, and the Browse path retains the proper return plus result actions. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

For Featured on the home route, prefer the existing shared gallery path, which is this story’s surface. Coordinate before touching the home entry file owned by STR-43. Authoritative public values only, with the existing private bidder state semantics.

### Founder decision on the restored Watchlist locator

At 03:01 EST, Allan said “Yes — approve locator-only Test-change on STR-44 and independent re-review.” Orca `msg_e43ca822cbe2` answers the question in `msg_cf8ff51494c9`.

The restored check in `e3b0a8e` found zero buttons at both 390 and 1280 CSS pixels in the STR-44 build report dated 2026-12-31T055130Z. The correct card and its button were present, and that button became unpressed. Make the one approved correction to the inner selector for the lot-specific anchor in `web/e2e/final-check-auction-views.spec.ts`. Keep the matching article, scoped Watch button role and exact `aria-pressed` assertion. The restored test remains in history. Use a separate test-only `Test-change:` commit with the required `Why:` and `To pass as written:` lines. Cite the observed failure and the approved one-card structure. Keep the existing fixture-isolation change and all app behavior. Run the focused repeats and the ordinary test gates, and hand back the evidence for independent review.
