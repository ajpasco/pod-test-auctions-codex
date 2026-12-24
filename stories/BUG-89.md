# BUG-89 · Verify PostgreSQL targets in test-launched child processes

Severity: medium
Category: test
Status: open
Owner: STR-27

## Evidence

The [BUG-82 trim review](../.pod/reports/BUG-82-review-20261224T183142Z.md) found two child processes outside the shared test connection guard. The standalone mail inspection child can read a different inbox if it inherits connection settings that redirect it. The isolation regression checks its sentinel connection separately from the child that seeds the schema, so the seed connection lacks the same verification. The review used source inspection.

## Acceptance

Verify targets at connection opening for the test-launched mail inspection and schema-seeding children. Exercise refusal against disposable local substitutes and preserve the mail, sentinel and revision assertions.
