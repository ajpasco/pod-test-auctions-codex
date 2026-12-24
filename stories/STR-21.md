# STR-21: Publish one independent record per eligible auction
Requirements: REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/log/publication.py api/app/log/jobs.py api/app/routers/verification.py api/app/worker.py api/app/fixtures/publication.py api/tests/test_publication.py web/app/(public)/verify/lots/** web/components/verify/publication-status.tsx web/lib/api.ts web/e2e/publication.spec.ts docs/runbooks/operations.md

## What

- After an ordinary close or a cancellation with bids, publish one final fingerprint and public JSON record to the same independent public GitHub repository.
- Verification shows pending, unavailable or a link to the corresponding published record. Visitors can still inspect the on-site fingerprint and log before the outside copy is ready or when it fails.
- Retries recover an identical existing copy and never overwrite a mismatch. A cancellation copy uses the generic wording and stays sealed.
- Mockup screens include [verify pending](../docs/mockup.html#verify-pending), [verify unavailable](../docs/mockup.html#verify-unavailable), [published copy](../docs/mockup.html#published-copy), [published cancellation](../docs/mockup.html#published-cancellation).

## Out of scope

Provisioning the founder’s repository, credentials or hosting during planning.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Sold, unsold and cancellation with accepted bids | works | Each eligible auction has one copy with the same fingerprint and public log as the site. |
| Unavailable provider or conflicting existing record | fails properly | Show unavailable or pending, preserve the local evidence and alert without overwriting the record. |
| Retry after provider write, concurrent jobs and no-bid cancellation | edge | Accept the identical deterministic path, store one commit link and avoid publishing ineligible cancellations. |

## Notes

Needs STR-1, STR-12, STR-17, STR-19 and STR-20.

Serialize GitHub writes and use an adapter fixture for regression. Use the existing `FINGERPRINT_REPO` and `FINGERPRINT_REPO_TOKEN` settings at release.
