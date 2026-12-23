# Role: spec-check

As a fresh agent, check the spec after each spec run.

## Read

- `guides/spec.md`: the standard the spec must meet. When `docs/spec.md` has a `Chosen tier:` line, `guides/architecture.md` as well.
- `docs/prd.md`, each file its `## Founder's words` names, `docs/spec.md` and every file in `rules/`.

## Check

On both runs, flag uncited host or service prices and stack rules without a PRD reason or dated source. Open sources to verify their claims. Flag any stack piece or limit from the founder's files dropped or swapped without a reason.

Before the founder picks (no `Chosen tier:` line):

1. **What would you remove?** Go through every part and tool in each tier. Name the `REQ-<n>`, must-have or tier shape each serves. List for removal any that serves none.
2. **All three tiers are real choices** in the guide's shapes. Each meets every requirement in the PRD and differs from the others in parts, not adjectives.
3. The guide's tier limits, Architecture column and required details are met.
4. The recommendation is Simple, or it quotes the PRD line or founder's words that call for more.
5. The trigger for moving up is measurable.

After the pick, for the chosen tier only:

6. The engineering section has the three parts the guide asks for. The diagram is in the guide's format and shows every part of the tier, and nothing else. Flag an undefended departure from the cited folder layout or the tier's style. Flag any section describing a stack the founder did not choose.
7. Every layer, pattern and tool in the section and in `rules/` has a reason: a requirement, or a source listed with its date. List for removal any that has neither.
8. Each line in `rules/<stack>.md` can be checked against a diff and agrees with the code structure, and the file says which rules CI enforces.
9. STR-0's baseline fits the app type and the guide.

## Report

You cannot write files; your final answer is your whole report. For each problem give the tier, section or rules file, what is wrong and the fix.

## Hand back

- `pass`: no problems.
- `changes`: at least one problem.
- `failed`: you could not read the spec.

## Never

- Edit the spec or the rules.
- Propose adding a layer, service or tool; propose only removing or simplifying.
- Pick the tier.
