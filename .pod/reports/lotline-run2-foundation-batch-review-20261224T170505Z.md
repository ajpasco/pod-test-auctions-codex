role: batch-review
story: lotline-run2-foundation
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-24T17:05:10Z
finished: 2026-12-24T17:11:15Z
exit: 0
tokens: input=5042325 cached=4812948 cache_write=0 output=12434
turns: 1
cost_usd: 4.26
verdict: changes
commits:
tests:
screenshots:
---
Reviewed STR-1 through STR-5 against the supplied batch diff, trusted requirements, architecture, mockup, stack rules, backlog and independent reports. Each initial test commit preceded its implementation. The launcher verified four exact test restorations. Independent STR-5 QA recorded 144 passing regression tests. This review was static and ran no commands beyond reading and searching files.

Two integration blockers remain. Destructive database tests lack independent isolation safeguards, and the documented initial administrator enrollment cannot work on an empty production database. One locked-test change also requires restoration.

The invitation action, hover treatment, setup revision checks, worker recovery corrections, registration feedback and sign-out cookie cleanup remain present. No open bug requires a higher rating under the trusted founder decisions.

## Blocking findings

fix — STR-1, STR-2, STR-5 — api/tests/test_skeleton.py:63–95, api/tests/test_mail_delivery.py:39–50 and api/tests/test_join.py:41–49.

The migration test downgrades the database selected by Settings.load() to 0000_baseline, dropping every feature table and recreating them empty. Mail teardown deletes every notification. Registration teardown deletes accounts by recipient address, including pre-existing accounts when registration fails. The root regression script supplies an isolated database, but focused pytest runs inherit the developer’s configured database. The skeleton suite explicitly supports development mode at line 317. Saved accounts, invitations and history can therefore be erased during ordinary focused testing. Require independently verified disposable database isolation before destructive operations and restrict cleanup to fixture-owned records.

Likely: 99%
Severity: critical
Category: data

fix — STR-0, STR-1, STR-3, STR-4, STR-5 — docs/runbooks/launch.md:7, api/app/admin/invites.py:43–54, api/app/accounts/registration.py:84–107 and api/alembic/versions/0001_features.py:90–92.

The documented initial administrator procedure depends on enrollment and confirmation. Enrollment requires an existing invitation, issuing that invitation requires an existing administrator, and registration creates ordinary accounts by default. Only local fixtures assign administrator privileges. Setting ADMIN_EMAIL cannot initialize a fresh production installation. No later trusted story supplies this missing step. Provide a controlled initial enrollment procedure and verify it from an empty migrated database using isolated substitutes.

Likely: 100%
Severity: high
Category: core-flow

fix — STR-2, STR-4, STR-5 — api/tests/test_invites.py:234–245, api/app/notify/jobs.py:36–82 and api/app/notify/providers.py:123–135.

Commit df8ced0 reduces forty simultaneous delivery calls across twenty notifications to sequential pairs. The previous review accepted the pool-exhaustion justification. The delivery function holds one connection while LocalMail acquires another. The existing concurrency limit applies only to the sweep caller. Applying that limit at the delivery entry point permits the original concurrent test without increasing the connection pool or discarding valid notifications. Restore the original concurrency exercise, separately retain justified fixture isolation, and preserve the later provider-call assertions.

Likely: 95%
Severity: medium
Category: test

## Locked-test rulings

test-change: 8822f50 valid STR-0 temporary tables avoid migrated-table collisions while preserving mutation refusals.

test-change: 8822f50 valid STR-1 corrects the tuple lookup, registered endpoint and ambiguous selectors while retaining the revision assertion.

test-change: 4701bb3 valid The exact installed revision must include the new mail migration.

test-change: 9df2054 valid Fresh setup must install the new mail migration.

test-change: 39dafc7 valid Distinct fixture addresses preserve uniqueness and both redaction checks.

test-change: 867ced1 valid Adds recipient, subject and link checks alongside the restored fixture marker.

test-change: 7938dc5 valid Adds worker recovery coverage for failed sweep deferral.

test-change: 726f524 valid Adds recovery coverage for interrupted PostgreSQL polling.

test-change: 0864a82 valid Adds startup pool timeout and subsequent delivery coverage.

test-change: 49ed7dd valid Adds malformed configuration, diagnostic redaction and heartbeat assertions.

test-change: b565238 valid Scoped alert selectors retain the exact sign-in feedback assertions.

test-change: df8ced0 invalid Serializing distinct deliveries weakens concurrent coverage when the delivery implementation can enforce its existing concurrency limit.

real code: df8ced0 Move the existing delivery body into _deliver_notification. Share one asyncio.Semaphore(PARALLEL_DELIVERIES) per database engine and acquire it before the first connection checkout. The following wrapper preserves the existing transaction and provider behavior.

from weakref import WeakKeyDictionary

_delivery_slots: WeakKeyDictionary[AsyncEngine, asyncio.Semaphore] = WeakKeyDictionary()

async def deliver_notification(
    database: AsyncEngine, settings: Settings, provider: MailProvider, identifier: UUID
) -> None:
    slots = _delivery_slots.setdefault(
        database, asyncio.Semaphore(PARALLEL_DELIVERIES)
    )
    async with slots:
        await _deliver_notification(database, settings, provider, identifier)

test-change: 97b6fe9 valid Scoped invitation feedback retains both exact message assertions.

test-change: 51914a2 valid Adds delivered HTML action and matching destination assertions.

test-change: 7fb346c valid The installed revision must include the invitation HTML migration.

test-change: 57cfbd4 valid Fresh setup must include the invitation HTML migration.

test-change: 628048d valid Adds delivered email hover and keyboard focus coverage.

test-change: c955d48 valid Chromium serialization order changes while the outline properties remain exact.

test-change: 3efde6c valid Adds provider-call counts and notification identifiers alongside inbox assertions.

test-change: 0e2d826 valid Adds confirmation state while retaining both session identity checks.

test-change: 8f13d3e valid HTTPS transport allows the client to return required Secure cookies.

test-change: 610a465 valid Scoped registration alerts preserve exact messages and the restored competing-context request.

## Additional findings

fix — STR-2, STR-5 — api/app/accounts/confirmation.py:27 and :97–108, web/components/account/confirmation-form.tsx:22–26.

Every confirmation resend generates a new event and consumes all previous unused tokens. If the first resend commits and its response is lost, retrying the same action can deliver a second message and invalidate the first delivered link. The outbox cannot deduplicate these distinct event keys. Preserve a request identifier across uncertain retries and check replay before invalidating tokens. Cover accepted-but-unacknowledged resend through the worker.

Likely: 95%
Severity: medium
Category: core-flow
Workaround: Request a fresh confirmation and use the newest link.

fix — STR-1, STR-5 — api/app/routers/confirmation.py:47–65 and api/app/main.py:183–193.

The active confirmation POST still advertises FastAPI’s default array-shaped 422 validation response while the application returns a string detail. The recipient endpoint also returns an undocumented 404 for confirmed members. BUG-38 verified the sign-in correction only. Declare the actual confirmation responses and check their OpenAPI contracts against the assembled endpoints.

Likely: 100%
Severity: medium
Category: prd

fix — STR-1, STR-5 — web/app/(account)/confirm/page.tsx:20–39.

A failed confirmation preview with a transient 503 becomes invalid=false. If the recipient lookup succeeds, the page returns the ordinary confirmation notice before handling the preview failure. A member who followed a valid link sees instructions to check their mailbox again without the required failure feedback. Handle unexpected preview failures before returning the notice.

Likely: 99%
Severity: medium
Category: core-flow
Workaround: Reload the original confirmation link after the service recovers.

fix — STR-1, STR-3, STR-5 — api/app/routers/contracts.py:12–25, api/app/routers/sessions.py:37–38 and api/app/routers/join.py:20–25.

The original SignIn and Join request models remain unused alongside their active replacements. Their password limits and registration fields disagree with the active contracts. Remove the obsolete definitions to prevent future routes from adopting the wrong request shape.

Likely: 100%
Severity: low
Category: prd

## Founder findings

founder — STR-1 — web/next.config.ts:8–9.

The batch disables Next.js coding-agent rules, upgrade notices and agent feedback. The change affects agent configuration and requires founder visibility. The manual environment-read check passes.

Likely: 100%
Severity: low
Category: prd

founder — STR-1, STR-8, STR-15, STR-19 — web/e2e/skeleton.spec.ts:37–46.

The locked forwarding regression requires HTTP 503 for three currently reserved writes. STR-1 explicitly requires permanent tests to avoid transient stub behavior. Activating listing edits, preference saves and administrative removal will require different outcomes. Resolve the conflict through the founder’s test-lock process while retaining authenticated forwarding and response-equivalence coverage.

Likely: 100%
Severity: medium
Category: test

## Findings set aside

set aside — STR-1, STR-2 — api/alembic/versions/0001_procrastinate.sql:1 and api/alembic/env.py:17–29.

These files extend beyond the explicit story lists. The frozen queue schema and migration metadata integration directly support the required PostgreSQL queue and reversible migration. Their inclusion is justified.

Severity: low
Category: prd

set aside — STR-1, STR-2 — api/app/generate_client.py:52–86 and web/lib/api.ts:140–169.

BUG-65 remains open from the baseline review, but the foundation generator now supports request bodies and query parameters. Registered confirmation and invitation operations demonstrate both. The remaining feature-specific contract gaps have separate ownership in BUG-37.

Severity: low
Category: prd

## Existing backlog

BUG-48 and BUG-49 retain the founder-approved medium deploy ratings and STR-9 ownership. BUG-50 remains low. The independent QA recheck confirmed ordinary delivery and reproduced the two configuration cases.

BUG-66 through BUG-73 retain their existing ratings. The overlapping account-entry and pending-confirmation cases warrant their assigned corrections. The evidence establishes same-browser state and recovery defects without demonstrating unauthorized access to another account.

The remaining mockup differences retain their existing visual ratings. The latest invitation QA confirms the previously blocking email action and hover corrections.

No other protected kit, rule, workflow, release configuration, check-script or Full tests on setting change appears in the supplied batch diff.
