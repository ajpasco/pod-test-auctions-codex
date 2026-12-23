# Stories stop

Run `<main checkout>/run-role stories product --base main`, then `./run-role --steps`, rerunning `stories` once if refused. Show the order and changes.

Per plan, give ranges for cost and time from merged stories. Without history, use 30 minutes to 2 AI hours per story, as the spec does, and `pod.config` prices; name any missing.

If a step holds two stories, paste run-role's lines unchanged; ask "Do you want to build one by one, or as a graph? I recommend one by one. A graph may finish sooner, but I can't promise it." On graph, paste its `Usage:` line, ask "How many stories at once? I recommend two." then show `./run-role --steps <N>` and revised ranges. Put costs and recommendations in the message that asks.

Ask "How would you like to follow the build?"

- **Build straight through** (recommended for speed). No planned stops while a batch builds.
- **Show me each story.** Screenshots after each merge; building continues.
- **Pause after each story.** Choose this to try each story yourself.

Ask "Where should the full test suite run?"

- **On GitHub, for every pull request.** Recommended; free if public.
- **On this computer, before each merge.** Recommended for private phone apps.

Put `Full tests on: GitHub` or `Full tests on: this computer` at the top of `docs/spec.md`. Save both in memory. The founder can change either any time. Ask "Data and security stay critical. Want custom bug severity rules?" Wait; on yes, follow `guides/defects.md`. Then ask "Do you approve this story order? Say build when you're ready." Paste `./run-role --findings` output unchanged before each order question.

Story 0's checks include database or toolchain setup. With a chosen host, deliver deploy settings in Story 0.

Handoff: after "build", record it, rewrite `.pod/memory/now.md` with `Flow: story-loop`, `Plan: one by one` or `Plan: graph, <N> at once`, and reply only "Saved. Type /clear, then: continue." with no role running. Begin `story-loop` only after the founder says continue, in any words.

Next: `story-loop`.
