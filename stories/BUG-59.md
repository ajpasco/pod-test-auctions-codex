# BUG-59 · Review the validation heading on the Admin invite form

Severity: low
Category: visual
Status: open
Owner: STR-18

## Evidence

The [independent STR-4 QA](../.pod/reports/STR-4-qa-20261224T151247Z.md) submitted an invalid address. The [app capture](../.pod/screenshots/STR-4/qa-admin-invite-error-390.png) keeps the heading “Invite a member.” The [mockup capture](../.pod/screenshots/STR-4/qa-mockup-admin-invite-error-390.png) uses “Invite member · Invalid email.” The inline validation and ability to correct the address worked.

## Acceptance

Show the comparison at the batch stop. If the founder chooses to align the heading, carry the decision into [STR-18](STR-18.md) when reviewing shared Admin presentation and maintain inline accessible error feedback.
