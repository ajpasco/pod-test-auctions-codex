# BUG-94 · Explain how to recover when Docker exhausts local subnets

Severity: medium
Category: prd
Status: open
Owner: STR-27
Workaround: Use an available subnet in a temporary Compose override for the isolated local project.

## Evidence

Both [batch QA](../.pod/reports/lotline-run2-foundation-qa-20261224T194322Z.md) and [fresh-clone QA](../.pod/reports/lotline-run2-foundation-qa-20261224T195245Z.md) recorded that Docker refused network creation during `bin/setup` after it exhausted its default subnet pool. The temporary project override allowed PostgreSQL setup and the full regression to complete.

## Acceptance

Document the symptoms and recoverable setup steps for local Docker subnet exhaustion. Verify the recovery on an isolated project without changing or deleting other projects' networks.
