# STR-16: Check a receipt in its current auction state
Requirements: REQ-3, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/receipts.py api/app/log/lookup.py api/app/log/export.py api/app/fixtures/receipts.py api/tests/test_receipts.py web/app/(public)/verify/receipt/** web/app/(account)/receipts/** web/components/auction/bid-outcome.tsx web/components/verify/receipt-lookup.tsx web/components/navigation.tsx web/lib/api.ts web/e2e/receipts.spec.ts

## What

- Anyone can enter a receipt code. A signed-in member can select a saved receipt from their own collection. The acceptance view links back to check the same code.
- While the lot is live, show bid sequence, recorded time, fingerprint check and time left. After close or cancellation, the same code shows the recorded status and links to the corresponding verification checks.
- Keep unknown and malformed input visible with the specified messages. A public receipt never gives access to the bidder’s private collection or maximum.
- Mockup screens include [verify receipt](../docs/mockup.html#verify-receipt), [saved receipts](../docs/mockup.html#saved-receipts), [receipt match](../docs/mockup.html#receipt-match), [receipt match porsche](../docs/mockup.html#receipt-match-porsche), [porsche live receipt 49](../docs/mockup.html#porsche-live-receipt-49), [receipt unknown](../docs/mockup.html#receipt-unknown), [receipt malformed](../docs/mockup.html#receipt-malformed), [cancelled receipt](../docs/mockup.html#cancelled-receipt).

## Out of scope

Full closed and cancelled verification calculations.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Check live Porsche or Leica receipt and recheck after close | works | Resolve to the correct lot and current state, with the live countdown replaced by the recorded result after close. |
| Bad format, unknown record or another account’s saved receipts | fails properly | Keep the entry and show its specific message. No private data is disclosed. |
| Public output while live or cancelled | edge | Code uses bid sequence and 12 hex characters even with different event sequence. Neither lookup nor downloadable sealed record contains a maximum or salt. |

## Notes

Needs STR-1, STR-10 and STR-12.

Use the approved 33-character bound and keep public export as a single allowlisted representation. Seed a cancelled example for link state until STR-19 and STR-20 land.
