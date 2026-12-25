# Founder checklist for release

All rows remain open. Work only in authorized isolation. Store private evidence with the operator, publish redacted outcomes and include failed attempts. Stop on any missing, ambiguous or failed proof. No live charge, cap change, split charge, public deployment or invitation is authorized by this record.

| Owner and access needed | Evidence required to clear the hold |
| --- | --- |
| Repository operator after independent review and QA | Open the story PR into the launch batch. Record exact head, jobs and links for the full GitHub regression including password recovery, types, lint, secret scan and test lock. Record CSRF setup separately under BUG-272. Escalate any **bid** 503 immediately to the founder as critical. Preserve artifacts on each attempt. |
| Founder and maintainer with an empty migrated staging database and controlled admin inbox | Finish BUG-83 separately. Demonstrate operator invitation to ADMIN_EMAIL only when no admin exists, normal single-use acceptance and confirmation, no automatic promotion, explicit operator rerun, logged promotion and refusal with any existing admin. Never use the sample seed to bootstrap production. Resolve or explicitly disposition the [open checklist](README.md#carryovers) and complete the mockup pass. |
| Payment operator with an authorized Stripe sandbox, hosted test cards, event delivery controls and authoritative confirmation timestamps | Complete both protocols below. Record even a rejected Checkout creation. Escalate an unsupported amount or inconclusive clock to the founder before relying on either. |
| Deployment operator with compatible artifacts and separate staging network, database, keys, media and private R2 access | Use [operations](../runbooks/operations.md) before launch and monthly. Restore last night's private dump with matching keys, private originals, staged and public variants. Compare inventory and bytes. Disable outbound actions, reconcile subsequent erasures, prove startup and verify every closed lot. Record backup time, checksum, revision, counts, exceptions and elapsed time. |
| Same operator with staging traffic controls, telemetry and two releases | Use [launch](../runbooks/launch.md). Retain old processes through the actual compatible migration, replacement heartbeats, readiness, live socket catch-up and traffic switch. Record continuous successful traffic and bid receipts. Deliberately break a candidate, revert binaries within 600 seconds and reconcile all accepts and results across versions. Repeat load on that environment. |
| Monitoring owner with Sentry routing, team mailbox, test mail service and uptime monitor | Run each launch probe separately before launch and after routing changes. Capture trigger and inbox UTC times and service tags for web, API and worker. Each must arrive within 300 seconds. Demonstrate overdue claim and staged-photo alerts, restore the referenced photo and verify the listing appears. Confirm mail refusal and uncertain acceptance recovery. Record monthly availability against 99.5%. |
| Release owner with approved scan reports and isolated independent publication target | Attach clean candidate web, dependency and secret reports showing zero high findings. Keep BUG-127 visible until resolved. Confirm the independently hosted copy is public, unique on retry, and matches each required fingerprint without exposing private data. |
| Event organizer with an authorized staging host, invited seller, bidders and observer | Complete a live event. Record invitation count, attendance, lot numbers, receipt reconciliation, updates, closure and verification outcomes. Export all terminal IDs from the same database snapshot, compare with the verified set, and retain the signed-off event report. |

## Hosted card protocol

Use two independent lots with two confirmed bidders apiece and low opening prices. Enter equal maxima on each, let the extended deadline expire and confirm the earlier bidder wins. Open the buyer order through hosted USD test Checkout, submit a provider-approved test card and inspect the signed success, provider ledger and seller view. Replay the same event three times. Expect one charge, one settlement and one Paid order per lot. Record creation, submission and confirmation outcomes separately, including the stage of any refusal.

| Equal maxima in cents | Single charge | Rounded fee | Seller |
| ---: | ---: | ---: | ---: |
| 99,999,999 | 99,999,999 | 5,000,000 | 94,999,999 |
| 100,000,000 | 100,000,000 | 5,000,000 | 95,000,000 |

## Confirmation clock protocol

Create distinct orders at a whole UTC second and at .750 seconds. Availability rounds up to the first whole second at or after creation. Expiry is exactly 172,800 seconds later. Repeat for original and renewed Checkout. For each combination obtain provider-confirmed payments at expiry offsets −1, 0, +0.25 and +1 seconds. Use provider-supported timing controls. If precise evidence is unavailable, leave the case unproven. Never synthesize a provider timestamp.

Hold delivery until after expiry and Unpaid processing. Record authoritative confirmation, signed event creation and arrival independently. Only −1 may correct to Paid once, even after duplicate delivery. Confirm fee, seller amount, unpaid count, notices and deleted-account behavior against the delayed payment row. Check whether the signed whole second equals the second containing actual confirmation and distinguishes the two sides of expiry. A signed event alone cannot establish this.

## Recording the result

Copy [record.json](record.json) for the exact candidate. Use milliseconds for latency, seconds for alerts and rollback, and integer cents. Attach redacted evidence for every status changed to `pass`. Replace the sample lot inventory with the complete event inventory. Use the field names in [the decision checks](../../load/proof.py). For cards record maximum, second, hosted, charges, fee and seller in table order. For each of the sixteen clock rows record renewed and fractional flags, confirmed, signed and arrival offsets, correction count and final paid flag. Retain raw UTC times in the private operator record. Enter the three measured inbox delays and recovery checks only after the real rehearsals. The event requires a positive invited count and completed flag. Run the decision check again. A passing record still requires explicit founder approval.
