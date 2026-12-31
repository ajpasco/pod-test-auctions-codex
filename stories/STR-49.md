# STR-49: Open Lotline on the Browse catalog

Requirements: REQ-6 AC5, REQ-1 AC3 and AC6, REQ-12, REQ-13
Visible: yes
Product: yes
Files: web/app/page.tsx web/components/shared/sample-record-form.tsx web/lib/example.ts web/e2e/baseline.spec.ts web/e2e/final-check-home-join.spec.ts web/e2e/home-browse.spec.ts web/e2e/catalog.spec.ts

## What

- Redirect `/` to the existing `/browse` page. Use the existing default live catalog and its normal role-specific navigation. The home entry shows no Story 0 sample-record headings, prompts or controls.
- Reuse the already approved [Browse catalog](../docs/mockup.html#browse), [visitor Browse](../docs/mockup.html#visitor) and [unconfirmed Browse](../docs/mockup.html#unconfirmed-browse) states.
- Preserve the Story 0 typed owner-scoped worked example through the existing web and API request paths. Keep its exact owner-scoping, signed-out denial, and distinct account protections covered. Keep the STR-43 sign-up field feedback.

## Out of scope

A second catalog implementation, a replacement sample page, changes to sign-in or account policy, changes to the example data contract or storage, and changes to Browse filters, sorting or access.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-6 AC5 · visitor opens the site | works | At 390 and 1280 CSS pixels, loading `/` reaches the default live Browse catalog without a sign-in prompt blocking browsing. Featured lots, filters and a public lot link are available through the normal catalog. No Story 0 sample-record UI is present. |
| REQ-6 AC5 · signed-in member opens the site | works | At both widths, confirmed and unconfirmed members reach the same public catalog as a direct `/browse` visit. Navigation and the confirmation prompt reflect the session. No Story 0 sample-record UI is present, including for a member with an example record. |
| Story 0 · existing record isolation | fails properly | The existing web/API request path returns only the requesting member’s own example. Preserve tests for signed-out denial, a different account and the missing-record state. |
| STR-43 · sign-up correction | works | The existing tests for simultaneous inline field errors and successful correction remain valid and pass. |

## Notes

Needs STR-43.

Founder direction in Orca `msg_0baa302abf0a` supersedes the earlier requirement to show the example on `/`. The Browse mockup already depicts the intended destination. Commit the new home-entry regression before changing the application. Keep the original locked coverage for the worked-example authorization, health, sign-up and unrelated behavior. If a locked check requires the old form on `/`, document the superseded assertion and what implementation would pass it in a separately reviewed Test-change, preserving its remaining checks. Use existing fictional test fixtures and the regular Chromium test gate. This story returns to the same held batch and is reviewed and tested independently before the founder’s merge.
