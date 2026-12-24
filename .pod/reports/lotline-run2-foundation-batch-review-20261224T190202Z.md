role: batch-review
story: lotline-run2-foundation
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-24T19:02:07Z
finished: 2026-12-24T19:06:34Z
exit: 0
tokens: input=3858075 cached=3631088 cache_write=0 output=10270
turns: 1
cost_usd: 3.68
verdict: changes
commits:
tests:
screenshots:
---
Reviewed STR-1 through STR-5 and BUG-82 against the supplied batch diff, trusted requirements, architecture, mockup, stack rules, backlog and independent reports. Each initial test commit preceded its implementation. The launcher verified ten exact restorations. This review was static. Independent BUG-82 QA recorded 145 passing regression tests.

The earlier database isolation blocker is resolved within the founder-approved scope. The invitation delivery limit now applies before connection checkout, and the restored regression exercises forty concurrent calls across distinct providers.

One locked-test change still requires restoration. Its additional coverage is valuable, but the commit changes an existing line despite demonstrating that correct application code passes the original test.

BUG-83 remains a founder-approved medium deploy finding and an STR-27 release prerequisite. No open bug requires a higher rating under the trusted founder decisions. No new critical or high product defect was established.

## Blocking finding

fix — STR-2, STR-4, STR-5, BUG-58 — api/tests/test_invites.py:204–205 and :233–253, api/app/notify/jobs.py:38–44.

test-change: 8f9e5a3 invalid The commit replaces the existing fixture parameter line to add monkeypatch. The additions-only exception in AGENTS.md:24 requires that no existing line change. Its “To pass as written” explanation identifies the correct implementation already present in a7addd4 and gives no reason that implementation would violate a requirement or another test. The STR-4 build report dated 20261224T173307Z confirms both revisions passed the full regression.

The previous story review accepted the strengthened assertions without addressing this lock requirement. Restore 8f9e5a3 exactly through the put-back procedure. Reintroduce provider-call and notification-ID coverage through pure additions in a separate test-only commit. Preserve all forty concurrent calls, distinct providers and existing assertions.

real code: 8f9e5a3 Keep the engine-scoped semaphore map and the following delivery wrapper already implemented in a7addd4. The existing delivery body retains the durable claim and provider transaction.

async def deliver_notification(
    database: AsyncEngine, settings: Settings, provider: MailProvider, identifier: UUID
) -> None:
    slots = _delivery_slots.setdefault(database, asyncio.Semaphore(PARALLEL_DELIVERIES))
    async with slots:
        await _deliver_notification(database, settings, provider, identifier)

Likely: 100%
Severity: medium
Category: test

## Additional finding

fix — STR-1, STR-3, STR-15 — web/lib/feature-availability.ts:12, web/components/navigation.tsx:19, web/app/(account)/settings/page.tsx:3 and web/components/shared/reserved-page.tsx:6–7.

Signed-in members receive an Account link that opens an otherwise empty Settings heading. STR-1 requires unreleased features to remain hidden. STR-3’s browser test requires the Account link but never follows it. Give that link a usable account destination while keeping future preference controls hidden until STR-15.

Likely: 100%
Severity: low
Category: prd

## Founder findings

founder — STR-0, BUG-82 — checks/test:19.

The check script now exports PGHOSTADDR=127.0.0.1 immediately after loading test settings. This matches the founder-approved correction and protects the root migration sequence from an inherited address. Every check-script change requires founder visibility.

Likely: 100%
Severity: low
Category: test

founder — STR-1 — web/next.config.ts:8–9.

The batch disables Next.js coding-agent rules, upgrade notices and agent feedback. These settings affect agent configuration. The required manual inspection found no direct environment reads.

Likely: 100%
Severity: low
Category: prd

founder — STR-1, STR-8, STR-15, STR-19 — web/e2e/skeleton.spec.ts:37–46.

The locked forwarding regression requires HTTP 503 from three reserved writes. STR-1 explicitly excludes transient stub behavior from permanent tests. Activating these operations will conflict with that assertion. Resolve the conflict through the founder’s test-lock process while preserving authenticated forwarding and response-equivalence coverage.

Likely: 100%
Severity: medium
Category: test

## Remaining locked-test rulings

test-change: 8822f50 valid STR-0 temporary tables prevent collisions with migrated history tables and retain both mutation refusals.

test-change: 8822f50 valid STR-1 corrects the tuple lookup, registered DELETE endpoint and ambiguous alerts while preserving the revision pin and adding fresh setup coverage.

test-change: 4701bb3 valid The exact installed revision must include the mail migration.

test-change: 9df2054 valid Fresh setup must install the mail migration and preserve database identity.

test-change: 39dafc7 valid Distinct synthetic addresses preserve uniqueness and both recipient-redaction assertions.

test-change: 867ced1 valid Adds recipient, subject and invitation-link checks alongside the original fixture marker.

test-change: 7938dc5 valid Adds worker recovery after failed sweep deferral with exact send counts.

test-change: 726f524 valid Adds worker recovery after interrupted PostgreSQL queue polling.

test-change: 0864a82 valid Adds initial pool timeout, heartbeat recovery and delivery assertions.

test-change: 49ed7dd valid Adds malformed configuration rejection, redaction and heartbeat checks.

test-change: b565238 valid Scoped sign-in selectors retain every message and alert-role assertion.

test-change: 97b6fe9 valid Scoped invitation selectors preserve both exact feedback messages.

test-change: 51914a2 valid Adds delivered HTML action and matching plain-text destination checks.

test-change: 7fb346c valid The installed revision must include invitation HTML storage.

test-change: 57cfbd4 valid Fresh setup must include invitation HTML storage.

test-change: 628048d valid Adds delivered invitation hover and keyboard focus assertions.

test-change: c955d48 valid Corrects Chromium shorthand serialization while preserving width, style, color and focus.

test-change: 0e2d826 valid Adds confirmation state while retaining both existing session identity assertions.

test-change: 8f13d3e valid HTTPS transport permits required Secure cookies to accompany subsequent requests.

test-change: 610a465 valid Scoped registration alerts preserve exact messages and the original competing-context request.

test-change: 820dc87 valid Isolates fixture-owned notifications and recipients while retaining the forty concurrent deliveries.

test-change: 1088e07 valid Protects substitute provisioning against inherited connection settings and adds migration refusal evidence.

test-change: 53d029a valid Verifies the actual maintenance connection while preserving outage and recovery checks.

test-change: 6b4f193 valid Covered the then-required ownership launcher while retaining migration, build, browser and cleanup checks.

test-change: a00d100 valid Corrects the substitute’s worktree identity and adds foreign-marker and reconnect coverage under the earlier scope.

test-change: 767d6e3 valid Guards schema seeding under the earlier scope and preserves the refusal assertions.

test-change: e1822b9 valid The founder superseded runtime and operator marker enforcement. The regression retains four mismatch cases, sentinel preservation and revision checks.

test-change: 9d861b2 valid Executes the development hook assertion in disposable development setup and preserves both revision checks.

test-change: da5e0af valid Installs the test guard in the migration subprocess without changing operator behavior.

test-change: 65897cb valid Moves maintenance verification into test code and retains the outage assertions.

test-change: d19ceb1 valid Restores the original Compose command contract after the founder deferred volume ownership.

test-change: a3fd9e0 valid Verifies the disposable container before ordinary setup and retains the original hook and revision assertions.

test-change: 723bbfd valid Reapplies guarded migration subprocess coverage after exact restoration.

test-change: b3d36e4 valid Reapplies test-only maintenance verification while preserving worker recovery evidence.

test-change: 0d37eb7 valid Exercises an actual PostgreSQL authentication failure on the approved disposable endpoint while retaining healthy readiness, heartbeat and exact 503 assertions.

## Findings set aside

set aside — STR-1, STR-2 — api/alembic/versions/0001_procrastinate.sql:1 and api/alembic/env.py:17–29.

The additional files directly support the required frozen queue schema and migration metadata integration. The independent upgrade and downgrade evidence supports their inclusion.

Severity: low
Category: prd

set aside — BUG-82, BUG-86 — compose.yaml:1–17 and api/tests/test_skeleton.py:400–401.

The inline Compose configuration cited by the earlier review is absent from the final implementation. The remaining fixture override specifies bridge networking. The supplied evidence establishes no current failure caused by the previously cited inline configuration requirement. STR-27 retains minimum-version verification.

Severity: low
Category: prd

## Existing backlog and prior corrections

BUG-82’s guard checks test mode, worktree-derived database name, port and loopback address at connection opening. The migration subprocess and outage maintenance connection use the guard. The development hook assertion executes after ordinary disposable setup. Independent QA confirmed refusal without sentinel or revision changes and genuine driver-level readiness failure.

BUG-41 retains the development-port collision. BUG-84 and BUG-87 through BUG-91 retain their founder-approved or independently reviewed dispositions. The remaining child-process verification gaps are recorded in BUG-89.

BUG-48 and BUG-49 retain the founder-approved medium deploy ratings and STR-9 ownership. BUG-66 through BUG-73 and BUG-78 through BUG-81 retain their existing account-flow and contract owners. The overlapping account-entry failure occurred once during the STR-4 repair regression and passed on rerun. The supplied evidence does not establish repeated CI failures or unauthorized access.

The invitation action and hover corrections remain present. Existing visual differences retain their recorded ratings and founder review paths.

No other protected kit, rule, workflow, release configuration, check-script or Full tests on setting change appears in the supplied batch diff.
