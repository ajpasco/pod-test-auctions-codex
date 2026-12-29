# Tests that don't fail by chance

For every test you add or change:

1. Let each step finish before the next. Wait for the exact thing you use or check next, such as the loaded rows or an enabled button. Never wait for a quiet network, something that shows earlier, or a number of seconds, except as points 2 and 3 say.
2. To prove something didn't happen, first wait for a sign that the work that could cause it has finished, then check. An unrelated screen is no sign. With no such sign, pause and say why in a comment.
3. For a deadline, set the end time or the test's clock. Never rely on today's date or this computer's time zone. Use real time only where the real clock is what you test.
4. Make the data the test changes, and undo what it leaves behind. It passes alone, in any order, twice in a row, and beside other tests.
5. Check the one value you mean. Never search a whole page or file for digits or words that could be there by chance.
6. No random values the test checks, no order the app doesn't promise, no real outside service.
7. Never add a rerun, a skip or a longer time limit to hide a failure. Find the cause: it may be the app. On a slow phone emulator, follow `guides/mobile.md`.
8. Run each new or changed browser test 20 times in a row. One failure means it isn't finished. Put the count in your report.
