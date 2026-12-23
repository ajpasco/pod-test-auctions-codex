# Guide: the engineering for the chosen tier

For the spec role on its second run, after the founder has picked a tier, and for spec-check as the standard. Write it for the chosen tier only, so that an engineer new to the project could start from it.

## Check current practice first

Follow the short search and citation instructions in `guides/spec.md` for the chosen stack. Use the framework's own conventions for the engineering and rules files.

## The engineering section

Add `## Engineering: <tier>` to `docs/spec.md`, after the tiers. It has three parts.

### Architecture diagram

One diagram in Mermaid, in a fenced `mermaid` block: it is kept as text, and GitHub draws it. Show every part the tier has: each app, database, store and outside service, and where each runs. Draw an arrow for each call and label it with what crosses. Show nothing the tier does not have.

### Code structure

The folder tree, down to the level where a builder decides where a new file goes, with one line for each folder: what lives there. Then the path one request takes through the code, from the entry point to the stored data and back. Use the layout of the framework's official docs or starter template, in the tier's architecture style, and cite it. Keep entry points (routes, controllers, views) thin; say where business rules live. Defend any departure in one sentence.

### Production practices

What an engineer expects before real users arrive. One line each: what is done, and with which tool or setting in this stack.

- Configuration and secrets. List required founder-only settings by name. Production refuses to start when any is missing, with no placeholder value. The deploy config passes through the real settings. Keep secret values out of the repository.
- Errors, logging and monitoring.
- Data: migrations, backup and restore.
- Security: sign-in and sessions, access checks, input checks, dependency updates.
- Tests: the kinds, where they live, and what CI runs.
- Deploy and rollback.

Leave out a line the product has no use for, and say so.

## Then the rules files

Write `rules/<stack>.md` from this section, as `guides/spec.md` says: the same structure, turned into rules a reviewer can check. The two must agree.
