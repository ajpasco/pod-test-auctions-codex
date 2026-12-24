# BUG-90 · Validate the disposable probe port before checking isolation mismatches

Severity: medium
Category: test
Status: open
Owner: STR-27

## Evidence

The [final BUG-82 review](../.pod/reports/BUG-82-review-20261224T184632Z.md) found that Docker can choose a probe port whose ten-port block overlaps a port reserved by setup. The database-name and host mismatch cases can then pass on setup rejection before the guard evaluates the mismatch. The reviewer found this by inspection.

## Acceptance

Validate the disposable probe's base port against `bin/setup env test` before exercising the host and database-name mismatches. Verify that each mismatch reaches the guard and preserve the sentinel and revision assertions.
