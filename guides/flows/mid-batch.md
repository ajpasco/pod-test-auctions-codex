# Mid-batch

Start for a founder decision or defect during a batch.

Use `guides/defects.md`. Keep `release` and `later` bug stories on the batch and build in order, except fixes the founder chooses now.

Use a trusted `planning/<id>` branch off the batch for `now` bugs, chosen fixes and founder edits. A new or changed requirement goes into `docs/prd.md` as a criterion (REQ-<n> AC<m>) before any story uses it; a feature file linked from its `## Features` may hold the detail. A story's `## Notes` never changes or overrides the PRD, a kit rule or a severity. Commit the story's `## Notes` and update the mockup when affected. Stage only affected files.

For a new bug worktree, start at the planning tip. For an existing story worktree, merge the planning branch. Use the batch launcher with `--base planning/<id>` for author, review and QA. Use `fix BUG-<n>` for a bug; tiny mockup differences share one STR story listing them, through `build`, `review` and `qa`.

When the spec or stories change, show the change and ask "Does this look right, and are you ready for the next step?" Wait for the answer.

Handoff: after a yes to that question, record it, rewrite `.pod/memory/now.md` with `Flow: story-loop` and reply only "Saved. Type /clear, then: continue." with no role running. Put costs and recommendations in the message that asks. Begin `story-loop` only after the founder says continue, in any words.

Next: `story-loop` to check and merge, then return to the interrupted flow.
