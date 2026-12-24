# BUG-32 · Reject invalid alert-recipient domains at startup

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-0 second independent review](../.pod/reports/STR-0-review-20261224T034424Z.md) found that the web settings validator accepts an email domain label longer than 63 characters. Production can start with an unusable alert address.

## Acceptance

- Production web startup rejects a syntactically invalid `SENTRY_ALERT_EMAIL`, including a domain label over 63 characters. A valid configured address remains accepted.
- The [third review](../.pod/reports/STR-0-review-20261224T035643Z.md) confirmed the label-length fix and found a separate invalid top-level domain accepted in the web validator. Reject all-numeric top-level domains consistently in both startup validators.

## Review follow-up

The web validator accepts an all-numeric top-level domain. It can let an operator enter an unusable mailbox, while Python rejects the same value. The current run has no configured production alert mailbox. [STR-0 formal review](../.pod/reports/STR-0-review-20261224T041618Z.md)

Owning step is STR-0 production settings validation, before the operator enables alert routing.

Reproduced the web/API rejection mismatch for an invalid numeric top-level domain using synthetic settings. The founder rated the current configuration medium. [STR-0 independent QA](../.pod/reports/STR-0-qa-20261224T041850Z.md)

The [STR-0-only batch QA](../.pod/reports/lotline-run2-baseline-qa-20261224T154415Z.md) reproduced the numeric-domain mismatch with a synthetic value. The API refused it and the web accepted it.
