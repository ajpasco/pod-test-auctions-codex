# STR-1: Reserve feature routes and durable data
Requirements: REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: no
Product: no
Files: api/alembic/versions/0001_features.py api/app/db/** api/app/main.py api/app/routers/** api/app/seed.py api/app/fixtures/** api/app/worker.py api/app/**/jobs.py api/tests/test_skeleton.py web/app/** web/components/navigation.tsx web/components/shared/** web/app/globals.css web/next.config.ts web/lib/api-proxy.ts web/lib/action-state.ts web/lib/api.ts web/lib/format.ts web/lib/feature-availability.ts web/e2e/skeleton.spec.ts web/e2e/shared-ui.spec.ts tests/vectors/format.test.mjs

## What

- Provide the reversible feature schema, registered HTTP and WebSocket contracts and hidden page, menu and action stubs for each feature. Each feature gets its own route and local sample-data module.
- Register each feature contract in FastAPI OpenAPI and the generated client. A stub refuses a direct request without changing data, scheduling jobs or exposing private values. The menu and links reveal a feature when its story enables it.
- Reserve separate files for feature UI, routers, worker handlers, seeded examples and test cases. Use the Lotline typography, palette and shared formatting across the shell as specified.
- Keep public records separate from private owner data. Lay down the constraints for retry, one settlement, immutable history and anonymous retention before any feature can write.

## Out of scope

Completed feature behavior, real provider traffic and sample data for features still hidden.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Fresh and baseline databases | works | Upgrade and downgrade cover all feature tables, indexes, keys and job tables. |
| REQ-10 AC1: Attempt to alter immutable history with a controlled fixture | fails properly | PostgreSQL refuses edits to bid evidence and admin history. |
| Stubs and generated contract | edge | The planner can inspect registered routes, feature fixture entry points, and deterministic generation. Permanent tests check schema, access boundaries and registration rather than transient stubs or menu visibility. |
| REQ-12 AC1: Unexpected failure and the ten-second cutoff | fails properly | A shared form action that fails unexpectedly shows “That didn’t go through. Try again.” A held response shows progress before 10 seconds and the same message at 10 seconds. Typed values, selected options and files the browser retains survive, and retry can succeed with them. |
| REQ-12 AC2: Pending confirmation and validation recovery | edge | Click and repeat by keyboard during a held action. Progress is perceptible and one confirmation is sent. For a known validation or business refusal, show its specific message, place the next submit or review action beside the retained editable values and let a corrected submission succeed. |
| Keyboard, focus and reduced motion | works | Tab and Shift+Tab move through named controls in reading order with visible focus. Enter and Space activate appropriate controls. Escape dismisses an open dialog or menu and restores trigger focus. An announced pending or validation state is understandable without color. Reduced-motion preference removes nonessential animation. |
| REQ-13 AC2: Device theme and Lotline typography | works | The device’s light and dark preferences select the corresponding Lotline palette on load and update when preference changes. Geist is used and price and timer digits have equal advance widths. |
| Standalone actions at phone width | edge | At 390 × 844 CSS pixels, standalone action hit areas measure at least 44 × 44 CSS pixels, with at least 8 CSS pixels between adjacent actions. |
| REQ-13 AC1: USD, counts, local time and countdowns | edge | Format 123450 cents as $1,234.50 and 1234 as 1,234. The same December instant displays Dec 20, 7:05 PM EST in New York and Dec 20, 4:05 PM PST in Los Angeles. Show 2d 4h for a multi-day countdown and 12m 30s below one hour, including seconds just below the hour boundary. |
| BUG-34 isolated setup revision | works | Run documented fresh setup against the story worktree’s isolated PostgreSQL database. Query the database to confirm the actual Alembic revision is current and hooks remain active. Preserve the existing installer-failure and migration rollback checks. |
| BUG-35 safe development logs on the forwarding path | edge | Use synthetic query values in requests through the documented local development start. Development logging keeps safe metadata without raw sensitive query values. The production upstream-failure redaction assertions still pass. |
| BUG-36 registered API methods reach FastAPI | works | Exercise the methods in the registered API contract, including those beyond GET and POST, through the same-origin forwarding route. The correct FastAPI response reaches the client with the existing authentication and request handling. Safe upstream-failure behavior remains intact. |

## Notes

Needs STR-0.

Include users, invites, confirmation and reset tokens, sessions, rate limits, preferences, listings and photos, auctions, watches, auction bidders and standings, bids, seals, receipts, log entries, orders and Checkout session references, payment events and settlements, ratings, admin actions with separable private data, notifications, published fingerprints, worker heartbeat and Procrastinate state. Include the uniqueness and indexes in [the durable data design](../docs/spec.md#durable-data-and-transitions). Reserve durable close/cancel/payment/deletion handoff records and feature-local jobs. The launch fixtures grow in their owning feature stories. STR-1 owns stable shared action, formatting and accessibility checks on the shell and the baseline example. Feature stories reuse these conventions and test their own state transitions. In each visible slice check keyboard and focus through the changed controls, device theme and phone target sizes through the changed layout, and shared formatting on the values it displays.


Founder overlap policy from Orca `msg_8bfac820ac0b`: carry [BUG-34](BUG-34.md) with the feature migration and setup verification, [BUG-36](BUG-36.md) with the registered route contracts, and [BUG-35](BUG-35.md) with the authenticated forwarding path and its development request data. These three items share existing STR-1 surfaces. Keep [BUG-32](BUG-32.md) open for work touching alert settings. Include the three matched IDs and results in the report and PR. Close an item only after merged evidence covers its acceptance. Extend locked tests by the required test-change procedure or use new tests. Existing disabled features stay hidden and refuse writes.

### Locked-test restoration after independent review

The [first independent STR-1 review](../.pod/reports/STR-1-review-20261224T044632Z.md) ruled the locked STR-1 setup revision change in `3d3d5a2` invalid. Preserve the original assertion of `0001_features` and correct code that satisfies it. The separate STR-0 temporary-table adjustment was substantively valid, but the launcher recognizes put-backs by whole commit. Use its exact put-back process for the mixed commit, including the `Test-change: STR-1 put back 3d3d5a2` and `Restores: 3d3d5a2` lines. Reapply the correct implementation and any independently justified fixture changes separately with truthful trailers. Preserve every original assertion except a specific justified change for separate review. Do not weaken the pin or treat its restoration as a backlog item.

While restoring this authorized story, keep the already assigned BUG-34 acceptance explicit. The automated regression must invoke documented setup on an isolated database that has not already been migrated, then verify its real resulting revision and executable hooks. Preserve BUG-35 and BUG-36 coverage. The other medium findings in BUG-37–40 have later owners under the founder's backlog policy. No new scope, kit changes or outside services.
