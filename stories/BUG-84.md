# BUG-84 · Narrow integration-test cleanup to fixture-owned records

Severity: low
Category: test
Status: open
Owner: STR-27

## Evidence

The [foundation batch review](../.pod/reports/lotline-run2-foundation-batch-review-20261224T170505Z.md) identified broad mail and registration teardown. BUG-82 prevents test access to a database that is not the verified disposable database. The founder deferred this separate cleanup improvement.

## Acceptance

When STR-27 extends the proof suite, restrict individual cleanup to records created by each fixture and verify other synthetic records in the same isolated database remain. Keep the independent disposable database guard and the existing cleanup and regression assertions.
