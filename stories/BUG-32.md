# BUG-32 · Reject invalid alert-recipient domains at startup

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that the web settings validator accepts an email domain label longer than 63 characters. Production can start with an unusable alert address.

## Acceptance

- Production web startup rejects a syntactically invalid `SENTRY_ALERT_EMAIL`, including a domain label over 63 characters. A valid configured address remains accepted.
- The [third review](../.pod/reports/STR-0-review-20261224T035643Z.md) confirmed the label-length fix and found a separate invalid top-level domain accepted in the web validator. Reject all-numeric top-level domains consistently in both startup validators.
