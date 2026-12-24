# STR-1: Reserve feature routes and durable data
Requirements: REQ-1, REQ-2, REQ-3, REQ-4, REQ-5, REQ-6, REQ-7, REQ-8, REQ-9, REQ-10, REQ-11, REQ-12, REQ-13, REQ-14
Visible: no
Product: no
Files: api/alembic/versions/0001_features.py api/app/db/** api/app/main.py api/app/routers/** api/app/seed.py api/app/fixtures/** api/app/worker.py api/app/**/jobs.py api/tests/test_skeleton.py web/app/** web/components/navigation.tsx web/lib/api.ts web/lib/format.ts web/lib/feature-availability.ts web/e2e/skeleton.spec.ts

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
| Attempt to alter immutable history with a controlled fixture | fails properly | PostgreSQL refuses edits to bid evidence and admin history. |
| Stubs and generated contract | edge | The planner can inspect registered routes, feature fixture entry points, and deterministic generation. Permanent tests check schema, access boundaries and registration rather than transient stubs or menu visibility. |

## Notes

Needs STR-0.

Include users, invites, confirmation and reset tokens, sessions, rate limits, preferences, listings and photos, auctions, watches, auction bidders and standings, bids, seals, receipts, log entries, orders and Checkout session references, payment events and settlements, ratings, admin actions with separable private data, notifications, published fingerprints, worker heartbeat and Procrastinate state. Include the uniqueness and indexes in [the durable data design](../docs/spec.md#durable-data-and-transitions). Reserve durable close/cancel/payment/deletion handoff records and feature-local jobs. The launch fixtures grow in their owning feature stories.
