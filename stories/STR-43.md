# STR-43: Correct signed-in home and inline sign-up feedback
Requirements: REQ-1, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/page.tsx web/app/(account)/join/** web/components/account/registration-form.tsx web/components/account/sign-in-form.module.css web/components/shared/sample-record-form.tsx api/app/accounts/registration.py api/app/routers/join.py api/tests/test_final_check_registration_feedback.py web/e2e/final-check-home-join.spec.ts

## What

- [BUG-386](BUG-386.md) A signed-in member sees an accurate sample-record state on the home page. Keep the baseline owner-scoped example and the signed-out behavior.
- [BUG-394](BUG-394.md) The [sign-up validation screen](../docs/mockup.html#join-errors) shows each applicable error and marks each corresponding field on the same submit. Follow the approved labels and keep normal correction and joining.

## Out of scope

Session authorization, invite policy, account access, email delivery and existing sign-in flows.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Baseline · ordinary signed-in and signed-out home visits | works | The sample-record prompt matches the current member session, with the member’s own example when available. |
| REQ-1 AC1 · invalid name, email, password and confirmation together | fails properly | All applicable inline errors and invalid states appear together at 390 and 1280 CSS pixels, including the invited email message where applicable. |
| REQ-1 AC1 · correct fields with an ordinary fictional invite | works | Errors clear when corrected through the normal resubmission path, and valid sign-up still completes. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

Use a single ordinary fictional signed-in member for the home proof. Check invite and field validation with authorized generated fixtures and existing defensive contracts. Preserve all owner-scoping checks.

### Later home-entry decision

The sample-record home behavior describes the result originally delivered by STR-43. [REQ-6 AC5](../docs/prd.md#req-6--search-and-browse) and [STR-49](STR-49.md) replace that home behavior at the founder’s request. The sign-up validation requirements continue to apply.
