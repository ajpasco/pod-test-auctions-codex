# BUG-42 · Assert every retained field in the shared-form retry preview

Severity: medium
Category: test
Status: open

## Evidence

The [STR-1 restoration review](../.pod/reports/STR-1-review-20261224T045828Z.md) found that the shared-form retry tests assert only the returned title. A regression dropping the retained label, display choice, attachment or corrected label could pass. No product behavior failure was observed.

## Acceptance and ownership

- STR-8 owns the affected draft-retention coverage. Assert the retained fields and attachment after timeout retry, and the corrected field after validation retry, in the resulting preview. Preserve duplicate-prevention and accessible feedback checks.

The [STR-8 repair review](../.pod/reports/STR-8-review-20261224T215514Z.md) found that the current retry test uses identical attachment bytes and checks only names or image count. Use distinct attachments and verify their identities and order in the resulting preview.
