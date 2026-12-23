# Demo

Ask "Would you like a demo of this story?" or "Before you approve, would you like to see a demo of what was built?" Add "It takes about [time] to prepare and [time] to watch." `./cost` does not count it.

On a yes, replay live at pause-each or share the recording otherwise. For screenless products, use the end list as text.

- Use trusted PRD and story criteria in order, core flow first for a batch. Start the batch per README with no role running. Use Story 0 sample data, signup and the local message viewer. Never edit data by hand or use real accounts or messages.
- Script with project test tools, simulator or terminal. Match QA's screen sizes. Rehearse unseen; restart clean and retry once. Demo failure alone is no product defect. Show QA screenshots if needed.
- Send plain steps and sample sign-ins. Warn before opening a window. Replay slowly. Stop only what you started and clear its data.

## Label the demo

- Record only the app, one video per story in `.pod/demo/`. GIF only as a preview. On Windows, if Playwright saves no video, record with the system `ffmpeg`. On a phone, record as `guides/mobile.md` says.
- Caption each part `DEMO · STR-4 · REQ-24 · AC2: place in line shown`. Use a scripted bar on web or a title card on mobile or CLI.
- Show every AC once, including errors. Group simultaneous errors under all their ACs.
- Show off-screen AC evidence on a card marked ✓ evidence.
- End with each AC ✓ shown, ✓ evidence or ✗ not met. Never mark what you did not see. Rate each ✗ and follow `mid-batch` after the demo. If the PRD was met, record requested changes and plan off the batch.

Next: return to the calling flow.
