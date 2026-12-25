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
| Failed or unavailable outside copy | edge | Local logs remain readable and sealed, with no maximums, salts, bidder identities or private reason. |
| REQ-10 AC8: Browser and standalone download the same failed sealed JSON | fails properly | Both offline mismatch views export the distinct failed Leica sample with the same recorded fingerprint and cancellation result. Differences from the passing sample include the failed final fingerprint check. In both views show “Check failed,” separate cancellation and integrity outcomes and “Not applicable” for reveal, winner and price. Local history and JSON remain readable even when the independent copy is unavailable. No maximum or salt is in either downloaded record. |

## Notes

Needs STR-1, STR-16, STR-17 and STR-19.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use [the offline failed sample](../docs/leica-cancellation-failed-sample.json). Keep any independent-publication test substitute local.
