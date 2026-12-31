# Scorecard for the finished code

Does the code do what the approved spec and rules say? This card is fixed: nobody changes it during a review.

| # | Area | What belongs here |
| --- | --- | --- |
| 1 | Architecture | The parts, who talks to whom, and where outside services are called. |
| 2 | Structure | Where files go, thin endpoints, and where business rules live. |
| 3 | Conventions | The rule files: naming, formats, settings, and what may be used where. |
| 4 | Data | Tables, constraints, indexes, what must never change, and undoing a schema change. |
| 5 | The hard parts | What the spec calls difficult or risky. |
| 6 | Access and privacy | Sign-in, sessions, who can see and do what, limits, private keys, and what stays out of logs and public pages. |
| 7 | Errors and logging | How failures are handled, the promised messages, logs and monitoring. |
| 8 | Tests and checks | The promised kinds of test, and the automatic checks. |
| 9 | Running it | Setup, health checks, backup, restore, rollback and their instructions. |
| 10 | Tools | The picks and versions the spec names. |

## Counting

For each area, count its promises: `kept`, `partly`, `broken` and `not checked`. An area with no promises says so. Give no points and no total.
