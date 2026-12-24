# STR-17: Verify ordinary closes in the browser and offline
Requirements: REQ-3, REQ-4, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/verification.py api/app/log/export.py api/app/fixtures/verification.py api/tests/test_closed_export.py web/app/(public)/verify/lots/** web/components/verify/result-checks.tsx web/lib/verify/** web/lib/api.ts web/e2e/verify-closed.spec.ts tools/verifier/verify.mjs tools/verifier/README.md tools/verifier/closed.test.mjs tests/vectors/closed*

## What

- Visitors can open a sold or unsold lot’s evidence page and download the public JSON. Show title, recorded final fingerprint and separate results for sequence/integrity, reveal matching, winner/price replay, cutoff and seller exclusion.
- Run the same versioned checks in the browser and open-source Node verifier. If any applicable check fails, show Check failed and keep the log inspectable and downloadable.
- Show outside publication status independently of local results. Explain the scope of accepted-record evidence using the PRD’s verification language.
- Mockup screens include [verify closed](../docs/mockup.html#verify-closed), [verify porsche](../docs/mockup.html#verify-porsche), [verify unsold](../docs/mockup.html#verify-unsold), [verify mismatch](../docs/mockup.html#verify-mismatch), [revealed log](../docs/mockup.html#revealed-log), [standalone verifier](../docs/mockup.html#standalone-verifier), [failing log](../docs/mockup.html#failing-log).

## Out of scope

Cancellation-specific checks and actual GitHub publication.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid sold and unsold vectors | works | Browser and Node results agree. The Technics nine-entry fixture closes at $775 from $790 and $770 maxima. The Porsche and lamp replay their recorded prices. |
| One changed bid in an isolated fixture | fails properly | Both verifiers identify the affected check and entry. All required result rows and recorded fingerprint remain visible and the JSON remains accessible. |
| Tie, leader raise, cutoff and seller marker vectors | edge | Use the rule version in the record. Replay caps and extensions and report separate checks, without exposing identity links. |

## Notes

Needs STR-1, STR-10, STR-12 and STR-16.

Use the canonical encoding and established hash APIs as specified. The controlled changed-record fixture exercises integrity verification.
