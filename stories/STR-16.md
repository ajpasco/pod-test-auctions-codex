# STR-16: Check a receipt in its current auction state
Requirements: REQ-3, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/receipts.py api/app/log/lookup.py api/app/log/export.py api/app/fixtures/receipts.py api/tests/test_receipts.py web/app/(public)/verify/receipt/** web/app/(account)/receipts/** web/components/auction/bid-outcome.tsx web/components/verify/receipt-lookup.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/receipts.spec.ts

## What

- Anyone can enter a receipt code. A signed-in member can select a saved receipt from their own collection. The acceptance view links back to check the same code.
- While the lot is live, show bid sequence, recorded time, fingerprint check and time left. After close or cancellation, the same code shows the recorded status and links to the corresponding verification checks.
- Keep unknown and malformed input visible with the specified messages. A public receipt never gives access to the bidder’s private collection or maximum.
- Mockup screens include [verify receipt](../docs/mockup.html#verify-receipt), [saved receipts](../docs/mockup.html#saved-receipts), [receipt match](../docs/mockup.html#receipt-match), [receipt match porsche](../docs/mockup.html#receipt-match-porsche), [porsche live receipt 49](../docs/mockup.html#porsche-live-receipt-49), [receipt unknown](../docs/mockup.html#receipt-unknown), [receipt malformed](../docs/mockup.html#receipt-malformed), [cancelled receipt](../docs/mockup.html#cancelled-receipt), [lamp acceptance](../docs/mockup.html#leader-raised), [lamp live receipt](../docs/mockup.html#lamp-live-receipt).

## Out of scope

Full closed and cancelled verification calculations.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-10 AC6: Look up an accepted bid by code or saved receipt | works | Both paths resolve the same lot and accepted sequence. The code uses the bid sequence and first 12 hexadecimal characters of its fingerprint. |
| Public output while live or cancelled | edge | Code uses bid sequence and 12 hex characters even with different event sequence. Neither lookup nor downloadable sealed record contains a maximum or salt. |
| REQ-10 AC3: Leica code across live and cancelled states | works | Enter 19-539e8ce3500c to locate accepted bid 19 on Leica Lot 1268 with its recorded time, matching fingerprint and time left. Recheck the same code while live, then after cancellation. The cancelled check keeps the bid and recorded time, uses Cancelled instead of countdown and links to its checks. Lookup and downloads always omit maximums and salts in both states. |
| Lamp receipt directly from acceptance | works | From the lamp leader’s accepted raise open Check receipt while that lot is live. The record identifies that lot and bid, its recorded time, matching fingerprint and remaining time, with every maximum and salt sealed. |
| Receipt entry and saved access | fails properly | Empty, malformed and over-33-character codes show “Enter a receipt code such as 19-539e8ce3500c.” A well-formed unknown code shows “No matching receipt. Check the code and try again.” Keep the entry visible. A signed-in user can reopen their own saved receipt. Visitors and another account cannot read that collection. |
| Porsche code from live receipt and recorded result | edge | Recheck from the Porsche live receipt and preserve the lot, bid sequence and current countdown while live. Recheck the same code from the closed receipt. Show the accepted record and recorded Sold status, with verification for the same lot. |

## Notes

Needs STR-1, STR-10 and STR-12.

- [BUG-198](BUG-198.md). Keep the receipt code visible and enable Check receipt only with a working lookup destination. Verify the same code from live and settled bid outcomes.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use the approved 33-character bound and keep public export as a single allowlisted representation. Seed a cancelled example for link state until STR-19 and STR-20 land.
