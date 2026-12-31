# STR-47: Preserve valid invitations and link audit cancellations
Requirements: REQ-1, REQ-10, REQ-11, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/accounts/deletion.py api/app/accounts/invites.py api/app/db/features.py api/app/admin/invites.py api/app/admin/audit.py api/app/routers/admin_audit.py api/alembic/versions/*final_check_invite*.py api/tests/test_final_check_admin_invites.py api/tests/test_final_check_admin_audit.py web/app/admin/audit/** web/components/admin/audit-list.tsx web/e2e/final-check-admin-audit.spec.ts web/e2e/final-check-admin-audit/**

## What

- [BUG-267](BUG-267.md) When an issuing admin is deleted, an unused, valid invitation continues through its original expiry. Remove the former admin identity link while preserving invite policy.
- [BUG-393](BUG-393.md) The [Admin audit log](../docs/mockup.html#admin-audit) offers Public cancellation record for the applicable removal and points at that exact lot’s canonical public record.

## Out of scope

New account-access behavior, changes to invite lifetime or issuer limits, cancellation data exposure, unrelated admin features and other deletion bugs.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-1 AC1 and REQ-14 AC3 · delete a fictional issuer with a still-valid invite | works | The invited recipient can use the valid invitation through normal registration until its original expiry. Stored issuer association is removed and any existing deletion constraints are retained. |
| REQ-1 AC1 · expired or already-used invite after issuer deletion | fails properly | The invite keeps its original invalidity. The migration preserves existing usable invitations and removes no unrelated records. |
| REQ-11 AC3 · view audit after ordinary authorized removal | works | At 390 and 1280 the applicable audit event links to its correct public cancellation record. The public destination exposes only existing public record data. |
| REQ-11 AC3 · unrelated audit entries | edge | They retain their existing content and do not get cancellation links. |

## Notes

Needs none.

Allan confirmed this scope in the 2026-12-31T04:21:23Z final-check memory entry and requested step 3 in Orca msg_5a944a7c2df4. Use one tests-first commit, new regression files, independent review and QA, and the trusted batch launcher. Use disposable local fixtures and ordinary authorized actions. Keep external mail, payment, deployments, live account-switch exercises and broader final-check reruns out of this story. If a required file outside the declared scope would overlap another lane, report it before making that change.

Use reversible migration engineering and isolated fixture tests. Document migration verification, the existing authorization boundaries and any residual risk. Review this story independently before QA.

### Graph file ownership

Allan’s approval keeps the implementation files disjoint across graph stories. STR-44’s reviewer approved its scheduler entry in `web/playwright.config.ts`. STR-47 must leave that file identical to the trusted base. Replace this story’s scheduler change with a story-local spec path or fixture arrangement that uses the repository’s existing test collection and avoids competing with catalog readers. Keep every regression case and its assertions. Use the test lock process for any change to a locked file, and prove the moved coverage is selected and passes in the normal suite. If the existing test grouping cannot support this, report why before changing a shared file.

The build reports also show both lanes changing the generated `web/lib/api.ts`. STR-44 owns that file for its published extension field. Preserve STR-47’s existing API response shapes and use established authorized audit data to link the public cancellation record where possible. Keep the generated type check passing and do not change authorization, data disclosure, or any migration acceptance to avoid the overlap. If both approved fixes genuinely require that shared generated file, report the dependency as blocked and recommend the smallest sequencing change for Allan.
