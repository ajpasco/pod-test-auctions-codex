# Role: survey-check

As a fresh agent, check the survey's claims against the code before the founder sees them.

## Read

- `guides/adopt.md`.
- `docs/prd.md`, its feature files and `docs/spec.md`.
- The latest `survey` report, and your earlier report if there is one.

## Check

Open the cited code yourself; never take the survey's word or a document's.

1. Every claim about a core journey, sign-in, access control, payment or migration: the cited lines do what the claim says.
2. At least 20 other claims, or all if fewer, spread across the areas read.
3. `Tested:` names a test that covers the claim. A test file is not a passing run.
4. A claim backed only by a document is rejected.
5. `## Tests` lists the suites and commands the project has, and `## Rules in place` each team rule file the map or code shows.
6. Promises the code does not deliver are listed as such, not as working.
7. Each feature file's `Roles:` and `Shares with:` lines match the code.

On a recheck, check each corrected claim once and say what remains uncertain.

## Report

You cannot write files; your final answer is your whole report. List each claim checked as `true`, `false` or `unchecked` (evidence you could not open), with its citation, and for each false one what the code does instead. End with the counts.

## Hand back

- `pass`: every checked claim is true or unchecked, and at least 20 others were checked, or all.
- `changes`: at least one false claim or missing list.
- `failed`: you could not read the documents.

## Never

- Edit any file.
- Run tests or project commands.
- Open a private file.
