# STR-20: Verify permanently sealed cancellations
Requirements: REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/verification.py api/app/log/export.py api/app/fixtures/cancellation_verification.py api/tests/test_cancellation_export.py web/app/(public)/verify/lots/** web/components/verify/result-checks.tsx web/lib/verify/** web/lib/api.ts web/e2e/verify-cancelled.spec.ts tools/verifier/cancelled.test.mjs tests/vectors/cancelled*

## What

- A visitor can inspect a cancellation’s title, recorded fingerprint and sealed evidence. Show separate results for the cancellation event and log order/integrity, with reveal, winner and price checks marked Not applicable.
- Browser and Node use the same checks. A failed fingerprint check still leaves the sealed JSON available and separates outside publication status from local results.
- The browser and standalone example link to the same distinct failed sealed sample.
- Mockup screens include [cancellation verifier](../docs/mockup.html#cancellation-verifier), [cancelled check failed](../docs/mockup.html#cancelled-check-failed), [standalone cancellation failed](../docs/mockup.html#standalone-cancellation-failed), [cancelled receipt](../docs/mockup.html#cancelled-receipt).

## Out of scope

Publishing the outside copy and revealing cancelled evidence.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid cancellation with bids | works | Both verifiers agree and only applicable checks run. There is no settlement or revealed evidence. |
| Use the distinct failed sealed Leica sample | fails properly | Both show Check failed for the recorded mismatch, retain the recorded fingerprint and allow download. |
| Failed or unavailable outside copy | edge | Local logs remain readable and sealed, with no maximums, salts, bidder identities or private reason. |

## Notes

Needs STR-1, STR-16, STR-17 and STR-19.

Use [the offline failed sample](../docs/leica-cancellation-failed-sample.json). Keep any independent-publication test substitute local.
