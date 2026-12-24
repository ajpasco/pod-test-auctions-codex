# Rules: Next.js

Based on the Next.js project structure guide and this project's PRD. A reviewer checks each rule against the diff.

## Layers
1. `app/` holds routes only: page, layout, loading, error and route files. Shared code lives in `components/` and `lib/`.
2. Every call to the API goes through `lib/api.ts`, the client generated from the API's OpenAPI schema.
3. Pages are server components by default. Use `'use client'` only where a component needs state, events or the live connection.
4. The live connection lives only in `lib/live.ts`, and verification only in `lib/verify/`.
5. No business rules in the front end. Prices, increments, end times and permissions come from the API. The verifier recomputes them only to check a closed auction's log.

## Data and display
6. Money arrives in cents. Format money and times only in `lib/format.ts`.
7. Read environment variables only in `lib/env.ts`.

## Errors
8. Failed actions show the shared "That didn't go through. Try again." message and keep the form's input. A bid shows a receipt only after the API accepts it.

## Enforced by CI
- ESLint with the Next.js config, `npm run lint`.
- TypeScript in strict mode, `tsc --noEmit`.
- npm audit at high severity, `npm audit --audit-level=high`.
- The generated-client check: `lib/api.ts` must match the API's OpenAPI schema (rule 2).
- `bin/rules` fails when:
  - `fetch(` appears with an `/api/` path outside `lib/api.ts` (rule 2);
  - `new WebSocket(` appears outside `lib/live.ts` (rule 4);
  - `Intl.NumberFormat`, `Intl.DateTimeFormat` or `toFixed(` appears outside `lib/format.ts` (rule 6);
  - `process.env` appears outside `lib/env.ts` and `next.config.ts` (rule 7).

Reviewers check rules 1, 3, 5 and 8.
