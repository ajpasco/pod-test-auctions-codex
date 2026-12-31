# STR-48: Restore receipt navigation and make verifier source obtainable
Requirements: REQ-10, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/app/(account)/receipts/** web/app/(public)/verify/** web/components/verify/receipt-lookup.tsx web/components/verify/result-checks.tsx tools/verifier/README.md tools/verifier/LICENSE web/e2e/final-check-receipts-verifier.spec.ts

## What

- [BUG-388](BUG-388.md) The [located receipt](../docs/mockup.html#bid-1268-receipt) has View lot in the common receipt presentation, covering the four reported entry contexts.
- [BUG-213](BUG-213.md) An auditor can follow a source link directly from the verifier instructions, obtain the needed source from the existing public repository, and use the documented offline command on a public download. Publish the founder-approved MIT license scoped to the standalone verifier and its required source files.

## Out of scope

Cryptographic code, versioned verification rules, which data receipts reveal, JSON schema, publication credentials, repo-wide licensing and deployment.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-10 AC6 · open located receipts from a live lot, new bid, existing receipt history and a lookup context | works | View lot points to the matched receipt’s actual lot. Existing receipt actions, applicable disclosures and explicit return behavior stay intact. |
| REQ-10 AC6 · invalid or missing receipt | fails properly | Existing error stays and no unrelated lot action appears. |
| REQ-10 AC5 · follow the source instructions with a public fixture on Node LTS | works | The visitor can identify necessary source and run the documented offline command. Results match the existing verifier on an ordinary unmodified public fixture. |
| REQ-10 AC5 · license is founder-approved | edge | The declared license matches the founder’s choice and specifies the covered verifier source files. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

Allan approved “MIT license scoped to the standalone verifier and its required source files” at 23:31 EST in Orca msg_516d9f4b239f. Identify the required source files in the scoped license notice. Keep BUG-213 open until its full recorded acceptance is met. Use the existing verifier and known valid fixtures; do not modify the verifier or its security checks.
