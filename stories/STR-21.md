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
| REQ-10 AC7: Sold, unsold and cancellation with accepted bids | works | Each eligible auction has one copy with the same fingerprint and public log as the site. |
| Unavailable provider or conflicting existing record | fails properly | Show unavailable or pending, preserve the local evidence and alert without overwriting the record. |
| Retry after provider write, concurrent jobs and no-bid cancellation | edge | Accept the identical deterministic path, store one commit link and avoid publishing ineligible cancellations. |
| Pending publication keeps matching local evidence | works | While an eligible publication is pending, show the auction title, recorded fingerprint, event history and download for that lot with a separate pending status. |
| Failed local checks across publication states | edge | With one failed closed check, exercise a reachable matching independent copy, pending and unavailable separately. Show the corresponding link or status and retain the failed local checks, named lot, fingerprint and download in every case. |
| Readable cancellation fingerprints in both views | works | At 1280 CSS pixels on-site and published cancellation views show the full matching comparison value with readable wrapping and no isolated last character. Public JSON and independent copy omit bidder identities, maximums, salts and the private reason. |
| Auction-scoped pseudonyms in independent copies of ordinary closes | works | Publish two ordinary closes with the same bidder making multiple accepted bids in each using the local adapter fixture. For each auction the independent copy uses the same local pseudonym for that bidder's entries as the public result and downloaded JSON. Across those surfaces, bidder names, emails, account IDs and persistent cross-auction bidder identifiers are absent. A local label such as Bidder 1 may repeat across auctions. |

## Notes

Needs STR-1, STR-12, STR-17, STR-19 and STR-20.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Serialize GitHub writes and use an adapter fixture for regression. Use the existing `FINGERPRINT_REPO` and `FINGERPRINT_REPO_TOKEN` settings at release.

**Founder decision for this batch.** Use the approved local publication adapter fixture for all development, tests, QA and demos. Exercise publication, retries, conflicts and public verification locally. Live GitHub publication waits for separate founder authorization at release. This scope follows decision `msg_6bdc56ef40f1` relayed in `msg_6a366d5e0285`.
