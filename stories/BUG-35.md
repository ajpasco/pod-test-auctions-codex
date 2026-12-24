# BUG-35 · Keep sensitive query values out of development logs

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-0 third independent review](../.pod/reports/STR-0-review-20261224T035643Z.md) found the documented development start still logs unredacted request URLs. The corrected production upstream failure path uses safe metadata.

## Acceptance

- Under the documented local development start, confirm request logging keeps its supported metadata and omits synthetic sensitive query values. Preserve the separately verified production outage behavior.

## Review follow-up

The documented local start uses the Next development logger, which can retain raw query values. Current isolated fixtures use synthetic data. The production upstream-outage path has separate redaction evidence. [STR-0 formal review](../.pod/reports/STR-0-review-20261224T041618Z.md)

Owning step is STR-0 development logging, before anyone introduces sensitive data to local fixtures.

Reproduced raw synthetic query data in the development log. The founder rated the current isolated configuration medium. No production outage regression was reported. [STR-0 independent QA](../.pod/reports/STR-0-qa-20261224T041850Z.md)

The [STR-0-only batch QA](../.pod/reports/lotline-run2-baseline-qa-20261224T154415Z.md) reproduced the development access-log behavior with a dummy query value. This refers to the STR-0 baseline; later foundation acceptance is separate.
