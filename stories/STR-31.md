# STR-31: Match sign-in and password recovery presentation
Requirements: REQ-1, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/sign-in/** web/app/(account)/reset/** web/components/account/sign-in-form.tsx web/components/account/reset-form.tsx web/components/navigation.tsx web/e2e/sign-in.spec.ts web/e2e/password-reset.spec.ts

## What

Compare the approved [sign-in](../docs/mockup.html#sign-in), [sign-in error](../docs/mockup.html#sign-in-error), [request reset](../docs/mockup.html#reset-request), [request validation](../docs/mockup.html#reset-email-error), [choose a new password](../docs/mockup.html#reset), [password validation](../docs/mockup.html#reset-password-error) states.

- **[BUG-54](BUG-54.md)** The navigation presentation around the form matches the drawn sign-in state while both public destinations remain reachable.
- **[BUG-100](BUG-100.md)** The invalid outlines match the approved corresponding fields, with inline readable errors, visible keyboard focus and an available retry.
- **[BUG-101](BUG-101.md)** Headings, form placement and surrounding navigation match the corresponding approved states. Recovery guidance and continuation remain readable.
- **[BUG-145](BUG-145.md)** The request heading reads “Request a password reset” as in the approved mockup. The request action and neutral acknowledgment remain usable at both widths.

## Out of scope

Keep shared public Browse and Verify access, authorization, neutral reset responses, and the normal sign-in and reset outcomes.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-54](BUG-54.md) · Open sign-in from navigation and reach public Browse and Verify by keyboard | works | The navigation presentation around the form matches the drawn sign-in state while both public destinations remain reachable. |
| [BUG-100](BUG-100.md) · Enter invalid reset email and new-password values | fails properly | The invalid outlines match the approved corresponding fields, with inline readable errors, visible keyboard focus and an available retry. |
| [BUG-101](BUG-101.md) · Follow the request, sent and new-password sequence | works | Headings, form placement and surrounding navigation match the corresponding approved states. Recovery guidance and continuation remain readable. |
| [BUG-145](BUG-145.md) · Open the password-reset request screen | works | The request heading reads “Request a password reset” as in the approved mockup. The request action and neutral acknowledgment remain usable at both widths. |

## Notes

Needs STR-3, STR-6.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
