# BUG-47 · Keep auction eligibility rules in the auction domain

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-2 second independent review](../.pod/reports/STR-2-review-20261224T053642Z.md) found that the notification package applies auction lifecycle and deadline rules directly. No wrong notification outcome was reproduced, but future auction changes can diverge from this copy.

## Acceptance and ownership

- In STR-12, use the approved auction domain for notification eligibility relating to auction state and close deadlines. Preserve the existing notification outcomes and keep preference and dispatch handling in the notification package.
