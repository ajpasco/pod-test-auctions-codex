# BUG-97 · Verify neutral reset acknowledgments across account states

Severity: medium
Category: prd
Status: open
Owner: STR-27

## Evidence

The [independent STR-6 review](../.pod/reports/STR-6-review-20261224T202539Z.md) recorded this finding. The review found a potential difference in acknowledgment timing for eligible and ineligible addresses. This finding came from inspection of the operations before acknowledgment.

## Acceptance

Use disposable account fixtures to verify that acknowledgment behavior does not disclose reset eligibility. Document the result and preserve correct delivery for eligible accounts.
