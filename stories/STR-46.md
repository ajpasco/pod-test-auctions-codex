# STR-46: Make all sale fields reachable on phones
Requirements: REQ-2, REQ-13
Visible: yes
Product: yes
Files: web/app/(sell)/sell/** web/components/sell/draft-form.tsx web/components/sell/form.module.css web/e2e/final-check-phone-sell.spec.ts

## What

- [BUG-389](BUG-389.md) On the phone [Sell](../docs/mockup.html#sell) and [Listing errors](../docs/mockup.html#listing-errors) states, use normal page flow. The full Starting price field, Duration, Start, Scheduled start and Preview listing remain reachable.

## Out of scope

Listing money syntax, draft membership binding, desktop redesign, changes to publishing and seller-management behavior.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-2 AC1 · open Sell at 390 × 844 and 390 × 900 | works | Ordinary page scrolling reaches every field and Preview listing. No fixed-height inner box clips one of them. |
| REQ-2 AC2 · validate incomplete scheduled listing on a phone then correct it | edge | Full Starting price input and error, Duration, Start and Scheduled start are reachable while keeping entered fields, photos and correction behavior. |
| REQ-13 · desktop and keyboard check | works | At 1280, normal form layout and keyboard access to Preview and fields continue to work. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

Use normal local fictional seller actions. Capture before and after for blank Sell and invalid Listing errors at the affected widths.
