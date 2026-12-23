# Guide: the basics of a PRD

Every product needs these. The founder need not ask for them, and they do not count as added features. Write each that fits into the requirements and the mockup. Say why under **Assumptions** for any left out.

## Keep to the founder's words

- Write and draw only what the founder's words ask for and the basics below. List anything else users might expect, such as editing, undo or syncing open tabs, under **Assumptions** as a question with your recommendation: "Editing a to-do is not included. Add it?" Add it only after the founder says yes.

## Forms

- Each field says: required or optional, the longest value it takes, the format it must have, and the message shown when it is empty or wrong.
- A password is typed twice when it is set or changed. The form states the minimum length. A forgotten password can be reset.

## What users create

- If users create things and the founder's words do not say whether they can change or delete them, ask under **Assumptions**, as above. Say what happens to other people a change or deletion affects.

## Privacy

- For each thing the privacy list hides, check that nothing others can see (a screen, email, name, count or date), alone or put together, reveals it or whose it is.

## Failures

- Each action says what the user sees when it fails, including when the server returns an error or does not answer. One message may cover every action that fails the same way. What the user typed is kept.

## How things read

- Dates, times, numbers and money appear the way the users write them. Name the format. For users in the United States, times use a 12-hour clock with AM and PM.

## The mockup

- With `docs/design/`, link its stylesheets from the mockup (for a built-in look, `design/tokens.css`, then `design/components.css`) and follow the rules written in its files, which win over this guide's type rules. Take every colour, font, type size, radius and shadow from them; write none of your own. Otherwise use `docs/design-brief.md` for the visual direction when it exists. Follow the founder's brand choices.
- Load nothing from another site: no web fonts, scripts, stylesheets or images by URL. Use the device's fonts, or font files in `docs/design/`.
- Make it look like a product consumers would pay for, next to the best apps in its category. At the top of the mockup, name two or three of those apps without links and say what you take from each.
- Finish each screen: one focal point, one inline-SVG icon set, avatars or initials for people, images or styled placeholders for things.
- Use one typeface by default and at most four sizes. Use spacing on a 4/8-pixel scale, text contrast of at least 4.5:1, and touch targets at least 44 pixels in each dimension. Colours are named once and reused on every screen.
- Use one set of buttons, fields and cards. Draw their hover, focus, disabled and loading states where those states apply.
- Its content is realistic: real names, a long name, a busy list.
- It works at the screen sizes the product runs on (a web app: 1280 and 390 wide), with nothing cut off.
- It follows the device's light or dark setting, and both work. Never pin one with `data-theme`.
- It shows one example of each kind of state the requirements name: an empty list, a full or unavailable item, a field's error message, a failure message.
- Show every screen for every role that uses it (for example organizer, member, signed out), each as that role sees it, and each email the product sends.
- For each role, put each screen and state in its own `<section>` with a unique `id`. Give email previews their own sections too. Keep all sections visible without script; the opening list names every role and links to each section. Script may add a role switch to filter them.
