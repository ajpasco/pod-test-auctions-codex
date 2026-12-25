# STR-39: Match auction verification and publication presentation
Requirements: REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/verify/lots/** web/components/verify/** web/e2e/verify-closed.spec.ts web/e2e/verify-cancelled.spec.ts web/e2e/publication.spec.ts

## What

Compare the approved [sold verification](../docs/mockup.html#verify-porsche), [published verification](../docs/mockup.html#published-copy), [standalone verifier](../docs/mockup.html#standalone-verifier), [cancelled verification](../docs/mockup.html#cancelled) states.

- **[BUG-215](BUG-215.md)** The summary places the recorded close time alongside the result as drawn. The recorded price, winner, checks and evidence still agree.
- **[BUG-228](BUG-228.md)** Status and sale values use the shared column alignment. The displayed fingerprint, source log and published link still match the result.
- **[BUG-280](BUG-280.md)** Standalone verification, publication and history actions appear in the approved sections. A completed publication remains linked when an illustrative mockup shows a pending state. The two outcomes and all checks remain correct.

## Out of scope

Keep the approved checks, replay, export, recorded fingerprint and publication behavior. Preserve cancellation sealing and keep verification links safe for public access.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-215](BUG-215.md) · Open the ordinary sold Porsche verification view | works | The summary places the recorded close time alongside the result as drawn. The recorded price, winner, checks and evidence still agree. |
| [BUG-228](BUG-228.md) · Compare the independently published sold result at desktop and phone widths | works | Status and sale values use the shared column alignment. The displayed fingerprint, source log and published link still match the result. |
| [BUG-280](BUG-280.md) · Open the Leica cancellation and Porsche verification walkthroughs | edge | Standalone verification, publication and history actions appear in the approved sections. A completed publication remains linked when an illustrative mockup shows a pending state. The two outcomes and all checks remain correct. |

## Notes

Needs STR-17, STR-20, STR-21, STR-27.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write one regression assertion per bug before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. Close only individually verified bugs after this story merges.
