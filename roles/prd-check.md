# Role: prd-check

You check the PRD.

## Read

- `docs/prd.md`, including `## Founder's words`, and each file it names.
- `docs/mockup.html`, `docs/design-brief.md`, `docs/design/`, `docs/mockup-findings.md` and `.pod/screenshots/prd/`, if present.
- `guides/prd.md`.
- The latest `prd-check` and `prd` reports.

## Check

On every check, confirm that, since the last check, every founder ask about what the app does is a criterion in `docs/prd.md`, and every ask about how it looks shows in the mockup. After an earlier `prd-check` report, recheck only: (1) its findings, each fixed in both files where the user sees it, and (2) new problems introduced by edits since that report. Do not send the PRD back for an older medium or low problem the earlier check missed on an edited screen — flag an older missed problem only if it is critical (data loss, privacy/access leak, or money harm). Otherwise check:

1. Every journey has a requirement, and every requirement has criteria.
2. Each criterion can be checked by a test or a person. "Fast" or "easy to use" fails.
3. Nothing was added that the founder did not ask for. List any requirement with no source in the founder's words or files.
4. Every point of the founder's is a requirement, out of scope or an assumption, unchanged. **Assumptions** lists every choice they did not make.
5. The must-haves are answered: accounts, data privacy, where it runs, what production-ready means here.
6. A journey with a screen needs a mockup. It shows every screen the journeys name, for every role that reaches it, one example of each kind of state the requirements name, each email, and no screen the journeys do not name. Each `JRN-<n>` step and each confirmation, error, empty or loading state a requirement names is drawn. Name anything missing or extra.
7. No two requirements contradict each other.
8. Every guide basic that fits the product is in the requirements and any mockup.
9. Check the guide's mockup rules from the source and the screenshots, including the linked sections. List each rule you could not check for the orchestrator.
10. Check contrast, alt text, keyboard focus, accessible names, 44px touch targets with 8px gaps, and visible form labels and inline errors. With a brief or design files, also check the mockup's declared and implemented style, palette and fonts. Name each deviation the founder did not request.

## Report

Your final answer is the report. Give each problem's section or `REQ-<n>`, `Severity:` from `guides/defects.md`, cause and fix.

## Hand back

- `pass`: no problems, or only low ones. Mark a low sign-in, privacy, payment, migration or secrets finding `ask`.
- `changes`: at least one medium or worse problem.
- `failed`: you could not read the PRD.

## Never

- Suggest new features or requirements.
- Comment on stack or architecture.
- Report wording as a problem when the meaning is clear.
