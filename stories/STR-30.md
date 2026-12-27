# STR-30: Match registration and email confirmation states
Requirements: REQ-1, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/join/** web/app/(account)/confirm/** web/components/account/registration-form.tsx web/components/account/confirm*.tsx web/e2e/join.spec.ts

## What

Compare the approved [join](../docs/mockup.html#join), [registration validation](../docs/mockup.html#join-errors), [sign-in required](../docs/mockup.html#confirmation-sign-in), [resent confirmation](../docs/mockup.html#confirmation-resent) states.

- **[BUG-76](BUG-76.md)** Sign in and Forgot password share the approved field edges and stay keyboard- and touch-accessible at desktop and phone widths.
- **[BUG-74](BUG-74.md)** The heading and invalid field outlines match the approved state. Inline error associations, retained values and the correction action remain available.
- **[BUG-75](BUG-75.md)** Place the heading on the approved desktop alignment while keeping the form readable and responsive.
- **[BUG-77](BUG-77.md)** The acknowledgment uses the approved success emphasis and retains its existing message and programmatic status.

## Out of scope

Registration validation, token consumption, resend limits, session behavior and confirmation destinations keep their existing requirements.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| [BUG-76](BUG-76.md) · Open a confirmation state that requires sign-in | works | Sign in and Forgot password share the approved field edges and stay keyboard- and touch-accessible at desktop and phone widths. |
| [BUG-74](BUG-74.md) · Submit invalid registration fields | fails properly | The heading and invalid field outlines match the approved state. Inline error associations, retained values and the correction action remain available. |
| [BUG-75](BUG-75.md) · Open the invitation registration form on desktop | works | Place the heading on the approved desktop alignment while keeping the form readable and responsive. |
| [BUG-77](BUG-77.md) · Resend confirmation through the allowed action | edge | The acknowledgment uses the approved success emphasis and retains its existing message and programmatic status. |

## Notes

Needs STR-4, STR-5, STR-6, STR-7.

Opus 5.6 approved this screen-story grouping for Allan in Orca `msg_e320f620e379`.

Use the approved screen state and preserve the PRD if they differ. Bring a conflict to Allan before changing that bug. If the comparable mockup state for a selected low bug is missing, document the missing reference and leave that bug open.

Write regression coverage for each bug’s applicable Evidence and Acceptance before the app changes. In independent QA, cite the app and mockup captures for the same state per bug at 1280 and 390 CSS pixels where applicable. Check interactive keyboard behavior directly where a still image cannot establish it. For each bug, verify every applicable item in its Evidence and Acceptance as well as the example in the matrix. Apply the PRD if it conflicts with the mockup. Close the bug after this story merges only when that complete scope has been fixed and checked.
