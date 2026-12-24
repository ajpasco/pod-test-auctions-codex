# BUG-37 · Complete the feature contract fields as their routes activate

Severity: medium
Category: prd
Status: open

## Evidence

The [STR-1 independent review](../.pod/reports/STR-1-review-20261224T044632Z.md) found four missing or incorrectly required values in the reserved client contracts. The features are still disabled, so the current impact is on implementation and generated-client completeness.

## Acceptance and ownership

- STR-5 registers and generates the documented confirmation resend operation.
- STR-7 registers and generates the approved catalog status filter and sort choices.
- STR-8 keeps listing draft location optional in the request contract.
- STR-18 exposes audit actor, target and any restricted reason to authorized admins only. Confirm the generated client has the same shape.

## Independent QA evidence

Independently confirmed the dormant contract field gaps. Product stories keep the existing individual owners. [STR-1 independent QA](../.pod/reports/STR-1-qa-20261224T050135Z.md)

## Merged confirmation evidence

[Independent STR-5 QA](../.pod/reports/STR-5-qa-20261224T164725Z.md) confirmed that the assembled confirmation resend route returns 204 and agrees with the generated client, with recovery reachable from an unusable link. [PR #20](https://github.com/ajpasco/pod-test-auctions-codex/pull/20) merged it into foundation. Catalog, draft and audit fields retain their owners.
