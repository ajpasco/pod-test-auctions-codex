# STR-17: Verify ordinary closes in the browser and offline
Requirements: REQ-3, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/verification.py api/app/log/export.py api/app/fixtures/verification.py api/tests/test_closed_export.py web/app/(public)/verify/lots/** web/components/verify/result-checks.tsx web/lib/verify/** web/lib/api.ts web/e2e/verify-closed.spec.ts tools/verifier/verify.mjs tools/verifier/README.md tools/verifier/closed.test.mjs tests/vectors/closed*

## What

- Visitors can open a sold or unsold lot’s evidence page and download the public JSON. Show title, recorded final fingerprint and separate results for sequence/integrity, reveal matching, winner/price replay, cutoff and seller exclusion.
- Run the same versioned checks in the browser and open-source Node verifier. If any applicable check fails, show Check failed and keep the log inspectable and downloadable.
- Show outside publication status independently of local results. Explain the scope of accepted-record evidence using the PRD’s verification language.
- Mockup screens include [verify closed](../docs/mockup.html#verify-closed), [verify porsche](../docs/mockup.html#verify-porsche), [verify unsold](../docs/mockup.html#verify-unsold), [verify mismatch](../docs/mockup.html#verify-mismatch), [revealed log](../docs/mockup.html#revealed-log), [standalone verifier](../docs/mockup.html#standalone-verifier), [failing log](../docs/mockup.html#failing-log), [lamp settlement](../docs/mockup.html#leader-settled).

## Out of scope

Cancellation-specific checks and actual GitHub publication.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid sold and unsold vectors | works | Browser and Node results agree. The Technics nine-entry fixture closes at $775 from $790 and $770 maxima. The Porsche and lamp replay their recorded prices. |
| One changed bid in an isolated fixture | fails properly | Both verifiers identify the affected check and entry. All required result rows and recorded fingerprint remain visible and the JSON remains accessible. |
| Tie, leader raise, cutoff and seller marker vectors | edge | Use the rule version in the record. Replay caps and extensions and report separate checks, without exposing identity links. |
| REQ-10 AC4: Lamp closed evidence at $105.00 | works | Close the three-bid lamp tie and leader-raise fixture. Show Vintage Studio Desk Lamp, recorded final fingerprint and separate results for order and integrity, reveal matches, winner and price replay, cutoff and seller exclusion. Replay $105.00. Browser and standalone agree. With an isolated failed check or unavailable publication, keep the same auction title, recorded fingerprint, all checks and inspectable downloadable local JSON. |
| REQ-10 AC5: Failed closed log labels revealed maximums | fails properly | In a failed Technics closed check show “Check failed,” all applicable check results and the recorded fingerprint. Inspect ordered events and clearly labeled revealed maximums. Download the same local JSON and verify that the standalone tool identifies the affected entry. The cancellation fixture stays sealed under STR-20. |
| Interpretation of closed evidence | works | Browser and standalone documentation identify the original rule version and scope as accepted records and recorded outcome. Explain that the record cannot establish account collusion, refused bids or internal maximum access. |
| REQ-10 AC2: Auction-scoped pseudonyms in ordinary closed results and downloads | works | Close two auctions normally with the same bidder making multiple accepted bids in each. Within each auction the bidder's entries use one consistent local pseudonym in the public result and downloaded JSON. Both surfaces omit bidder names, emails, account IDs and persistent cross-auction bidder identifiers. A local label such as Bidder 1 may repeat across auctions. |

## Notes

Needs STR-1, STR-10, STR-12 and STR-16.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use the canonical encoding and established hash APIs as specified. The controlled changed-record fixture exercises integrity verification.
