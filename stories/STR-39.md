# STR-39: Match auction verification and publication presentation
Requirements: REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/verify/lots/** web/components/verify/** web/e2e/verify-closed.spec.ts web/e2e/verify-cancelled.spec.ts web/e2e/publication.spec.ts

## What

Compare the approved [sold verification](../docs/mockup.html#verify-porsche), [published verification](../docs/mockup.html#published-copy), [standalone verifier](../docs/mockup.html#standalone-verifier), [cancelled verification](../docs/mockup.html#cancelled), [unsold verification](../docs/mockup.html#verify-unsold), [mismatch verification](../docs/mockup.html#verify-mismatch), [revealed history](../docs/mockup.html#revealed-log) and [published cancellation](../docs/mockup.html#published-cancellation) states.

- **[BUG-215](BUG-215.md)** Show the recorded close time on the sold result, the compact Unsold layout and the dedicated mismatch and history panels. Preserve working evidence access and the existing recorded checks and results.
- **[BUG-228](BUG-228.md)** Status and the applicable values use their shared column alignment in both states. Keep readable fingerprints, navigation and accessible download controls. The cancelled copy stays sealed.
- **[BUG-280](BUG-280.md)** Standalone verification, publication and history actions appear in the approved sections. A completed publication remains linked when an illustrative mockup shows a pending state. The two outcomes and all checks remain correct.

## Out of scope

Keep the approved checks, replay, export, recorded fingerprint and publication behavior. Preserve cancellation sealing and keep verification links safe for public access.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-215](BUG-215.md) · Compare sold Porsche, an Unsold auction and mismatch and history states | works | Show the recorded close time on the sold result, the compact Unsold layout and the dedicated mismatch and history panels. Preserve working evidence access and the existing recorded checks and results. |
| [BUG-228](BUG-228.md) · Compare independently published sold and cancelled results at desktop and phone widths | works | Status and the applicable values use their shared column alignment in both states. Keep readable fingerprints, navigation and accessible download controls. The cancelled copy stays sealed. |
| [BUG-280](BUG-280.md) · Open the Leica cancellation and Porsche verification walkthroughs | edge | Standalone verification, publication and history actions appear in the approved sections. A completed publication remains linked when an illustrative mockup shows a pending state. The two outcomes and all checks remain correct. |

## Notes

Needs STR-17, STR-20, STR-21, STR-27.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.

## First review corrections

Address the three findings in `.pod/reports/STR-39-review-20261226T124622Z.md` within BUG-215 and the remaining BUG-280 scope. In the revealed event log, align the return action to the full content width at 1280 and 390 CSS pixels. In the Porsche and Leica standalone panels, place the return action at the content width drawn in the approved state. Preserve an accessible Download JSON action and ordinary keyboard focus.

Keep the authoritative recorded Sold summary and close time visible when the existing functional check reports a cutoff-only failure but recorded winner and price remain available. Clearly preserve each check's actual result and its error presentation. Use the existing fictional regression case and do not alter verifier algorithms, evidence visibility, publication behavior or sealed downloads. Preserve the published cancellation link after history from STR-37, plus all approved directions for standalone actions. Commit regressions first without weakening locked assertions. In independent review and QA, compare fresh pairs at both widths and exercise keyboard returns, visible failure labels and recorded summary directly.
