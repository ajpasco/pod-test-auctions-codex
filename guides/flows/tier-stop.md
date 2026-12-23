# Tier stop

Start after PRD approval in words.

1. Ask each question below word for word, skipping only those `## Founder's words` fully answer. Ask "Do you already have a hosting provider for this app?" If not: "Would you like us to recommend one based on your monthly budget?" If yes, ask the budget; if not: "Shall we just build the app and you handle deployment?" Nothing to host? Skip these. For a phone app ask "Will people install it by hand for now, or from an app store?" Then ask "Do you have a tech stack in mind — languages, frameworks, database? If not, I'll recommend one." Record the answers under `## Founder's words`. Run `<main checkout>/run-role spec product --base main`, then `spec-check` likewise. Each time `spec-check` finds problems, rerun `spec` once, rechecking a changed stack once; give the founder what is left. Show the choices. Ask "Which architecture tier and stack do you choose?", adding any recommended host. Paste `./run-role --findings` output unchanged before each tier question. If the founder picks a non-recommended tier or stack, say in one sentence what it adds in build time and cost, then ask "Would you like to continue with your preferred solution?" If yes, go.
2. Put `Chosen tier:`, `Chosen stack:` and `Chosen host:` (or `none yet`) atop `docs/spec.md`. Ask for settings only the founder can supply. Accept "later", record pending settings in memory and ask again before release. Put supplied values in the required settings and secrets in the host's secret settings.
3. Rerun `spec` and `spec-check` for the chosen tier. Show the engineering section and any changes. Ask "Does this look right, and are you ready for the next step?"

Handoff: after a yes to that question, record it, rewrite `.pod/memory/now.md` with `Flow: stories-stop` and reply only "Saved. Type /clear, then: continue." with no role running. Put costs and recommendations in the message that asks. Begin `stories-stop` only after the founder says continue, in any words.

Next: `stories-stop`.
