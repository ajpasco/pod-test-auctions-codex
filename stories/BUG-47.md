# BUG-47 · Keep auction eligibility rules in the auction domain

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-2 second independent review](../.pod/reports/STR-2-review-20261224T053642Z.md) found that the notification package applies auction lifecycle and deadline rules directly. No wrong notification outcome was reproduced, but future auction changes can diverge from this copy.

## Acceptance and ownership

- In STR-12, use the approved auction domain for notification eligibility relating to auction state and close deadlines. Preserve the existing notification outcomes and keep preference and dispatch handling in the notification package.

The [STR-12 build](../.pod/reports/STR-12-build-20261225T044229Z.md) moved the auction eligibility rules into the auction domain. [Independent QA](../.pod/reports/STR-12-qa-20261225T051542Z.md) verified the expected notices, working links, opt-out behavior and no duplicate delivery.

The [STR-15 review](../.pod/reports/STR-15-review-20261225T062100Z.md) reopened this item because the ending-reminder scan duplicates deadline and qualification rules outside the auction domain. Keep scan and dispatch eligibility consistent and preserve current preferences and notices.
