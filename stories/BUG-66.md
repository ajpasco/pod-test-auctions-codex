# BUG-66 · Verify the active identity after overlapping account entry

Severity: medium
Category: core-flow
Status: open
Owner: STR-18
Workaround: Sign out and sign in with the newly registered credentials.

## Evidence

The [first independent STR-5 review](../.pod/reports/STR-5-review-20261224T163332Z.md) found that registration and sign-in requests sharing one browser cookie jar can issue sessions for different accounts. The registration can finish and land in the other account’s Browse if its cookie response arrives last. This was static inspection of an existing local test with both valid fixture accounts. No unauthorized access was observed.

## Acceptance

When STR-18 checks concurrent updates to shared session state, verify the active identity explicitly after overlapping account transitions. Preserve session revocation, account isolation and admin guards.
