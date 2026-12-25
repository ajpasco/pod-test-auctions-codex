# STR-9: Manage a listing before its first bid
Requirements: REQ-2, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/seller_listings.py api/app/listings/manage.py api/app/auctions/lifecycle.py api/app/auctions/activation.py api/app/auctions/jobs.py api/app/fixtures/seller_management.py api/app/worker.py api/tests/test_seller_management.py web/app/(sell)/seller-listings/** web/app/(public)/lots/** web/components/sell/manage-listing.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/seller-management.spec.ts

## What

- From Seller listings or the matching public lot, an owner can edit or cancel a Scheduled or Live listing before its first accepted bid. The existing details and photos are carried into edit.
- Scheduled lots become Live when due. Changing a listing to Start now affects only the selected draft or lot. Cancellation updates that public lot to Cancelled and makes bidding unavailable.
- After the first accepted bid, show the admin-only cancellation message. Record changes to binding opening terms so later checks can replay the correct start and price.
- Mockup screens include [seller listings](../docs/mockup.html#seller-listings), [seller cancel](../docs/mockup.html#seller-cancel), [seller cancelled](../docs/mockup.html#seller-cancelled), [seller bids](../docs/mockup.html#seller-bids), [scheduled published](../docs/mockup.html#scheduled-published).

## Out of scope

Admin moderation and settlement.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Activate, edit and cancel eligible lots | works | Only the selected lot changes and its correct public state and terms persist. |
| Non-owner, after first bid or at and after cutoff | fails properly | No terms or outcome change. Show the applicable refusal. |
| Conflicting locks for first bid or close | edge | Edits or cancellation and competing transitions have one consistent outcome. Cover real bid/close integration in the stories that implement them. |
| Start now on the selected scheduled lot | works | Put the Nikon and another Scheduled listing under the same seller. Open the other listing and verify its own published fields and photos. Save Start now before its first bid. That listing goes Live in Seller listings and at its original public URL. The Nikon’s details, photos, status and scheduled start remain unchanged. |
| REQ-2 AC3: Seller actions stay with their listing | works | At 390 and 1280 CSS pixels each eligible lot’s Edit and Cancel actions sit with its own row or card. Either action identifies the selected lot before changing it. Cancel an eligible lot and confirm the same URL is Cancelled and bidding is unavailable. After the first accepted bid show “This auction has bids and can only be cancelled by an admin.” |

## Notes

Needs STR-1 and STR-8.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Use `auctions.lifecycle.activate`, `edit` and `cancel` with the auction row lock and the database clock. Reserve after-commit update and deletion work for the relevant consumers. Bind the worker’s scheduled activation separately from final close so due lots open before bidding and can safely activate under the bid lock.

- Follow both STR-8 publication confirmation management links and the owner link on the public lot. Verify that each opens the right listing and shows its eligible actions. If STR-9 is omitted from this batch, hide those links before the batch goes to main.
- [BUG-120](BUG-120.md). In the existing worker change, limit photo processing to one running job as well as keeping the queueing lock. Verify that account email can use the other slot while photo storage is slow.
- [BUG-48](BUG-48.md). With isolated PostgreSQL and a synthetic invitation, verify that query-form host and port give readiness and the queue the same endpoint and deliver the fixture once. Preserve ordinary URL syntax and transient outage recovery.
- [BUG-49](BUG-49.md). Use a synthetic invalid SSL mode and a valid control to verify that startup rejects the invalid option before a fresh heartbeat, identifies the option without logging its value, and preserves transient outage retries.
- [BUG-50](BUG-50.md). Verify that ordinary local worker startup has no listener traceback and delivers a synthetic invitation once while preserving polling and outage recovery.

Opus 5.6 for the founder directed in `msg_4553c2f3d623`, relayed in `msg_59ce8b1265dc`, to leave BUG-48, BUG-49 and BUG-50 filed if the first build or review leaves any of them open. They do not gate this story or warrant a repair round on their own. BUG-120 remains in scope. Prioritize proof that edit, cancel and Start now affect only the selected listing, and that seller changes stop after the first bid.
