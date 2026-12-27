---
name: awesome-3d-art-direction
description: >
  The art direction of a 3D piece. It comes with a complete house style, ready to use
  (daylight, real matter, one idea, no toy look), so the user only answers what belongs
  to their business: what to show, for whom, format, brand colour and logo. Use at the
  start of any 3D image, icon, product render or film; when someone says "make it
  premium", "it looks generic", "it looks like a toy", "I don't know what style I
  want"; to review a finished piece against the style; and, only when they ask for a
  different style, to define it by interview. Works for any business.
---

# Art direction

The plugin has a style. It is in `references/house-style.md`: **read that file before every piece**. People who ask for a 3D image want it
good, not a questionnaire about light. So the look is decided, and the questions are about them.

`r3d` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py"`, run from the user's project folder. If that path was not filled in (Codex), it is
`../../scripts/r3d.py`, resolved from the folder of this SKILL.md.

## Which way
| They | Do |
|---|---|
| asked for a piece and said nothing of style | **house style**: `r3d new PIECE` |
| said "premium", "beautiful", "like a photo", "you choose" | **house style** |
| named a different look ("dark", "neon", "cartoon", "like this image"), or said no to a still because of the style | **their style**: `r3d new PIECE --blank` |

Don't offer the second way as a menu. Say once, at the end of the first summary: "if you'd rather have another style, tell me and we define it
together".

## The house style way: ask only what is theirs
First look: `3d/TASTE.md`, `3d/HISTORY.md`, and what the project shows (site, colours, logo, photos, packaging). Whatever is there is not a
question. Then ask **one message with what is missing**, in the user's language, five lines at most:

1. **What to show**, and how big it is in real life. A photo helps more than any description.
2. **Who will see it, where, and what they should do or feel next.**
3. **Format**: feed 4:5, story or reel 9:16, square, site; still or moving.
4. **Your colour**, as a hex or from the logo.
5. **Logo or text** on the piece: the file and the exact words, or none.

If the request already answers them all, ask nothing. Don't ask about light, background, lens, material or mood.

Then propose the idea, following the next section: **one, with the reason, and a second one in a line**. If they answered "you choose" or are
clearly in a hurry, take the first and go on. Tell the idea and start building in the same message, without waiting for a yes: the still is where they decide. Before building, do the seven looks at the end of
`house-style.md` on the idea, in your head.

## The idea is where the piece is won
Before proposing, work alone:
1. Write the message in one sentence, without adjectives.
2. List ten images that could carry it. **Throw away the first five**: everyone has those (the coin for money,
   the tooth with a shine for a dentist, the controller for a game).
3. For each one left: does it survive swapping the logo for a competitor's? Then it isn't theirs. Does it need
   an effect or a second sentence to work? Out.
4. Keep the best two or three, each in two lines: what is in the picture, and what it makes people understand. In the house style bring the
   first and mention the second; in the other way bring three. Always say which one is yours, and why.

A good 3D idea makes something visible that can't be photographed, or gives weight to something that has none.
If a phone photo would do the job better, say so.

## Their own style: the interview
Only for `--blank`. Here the house style does not exist: never recommend a colour, background, font or mood from it. Recommend from *this*
business and *this* idea.

- **One question per message, in their vocabulary.** Not "which HDRI?" but "is it morning in this picture?". Use the interface's question
  tool with options when there is one.
- **Two to four options that really differ**, each saying what they would *see*. Your recommendation first, with the reason.
- **Take the answer and move.** "You choose" means: choose, tell them in half a line, write `(proposed)`.
- Six to nine questions is normal. Stop when the next answer would not change the picture.

| # | What you need to know | Ask it like this | Goes to |
|---|---|---|---|
| 1 | The job | Where will people see it, and what should they do or feel next? Still or moving? | 1, `deliverable`, `size` |
| 2 | The one idea | Which of these three pictures is yours? | 2, 3 |
| 3 | The feeling | If it were a place or a moment, which one? | 3, `look` |
| 4 | References | Is there an image, brand or place you like? And one you can't stand? | 4 |
| 5 | The object | What exactly is on stage, and how big is it in real life? | 5 |
| 6 | Materials | What would it be made of, if you could touch it? | 6 |
| 7 | Colour | What is behind it? Where is your colour allowed? | 7, `background`, `accent` |
| 8 | Light | Hard sun, soft window, clean studio, or a dark room? | 8, `look` |
| 9 | Space | Does text, a price or a logo go on top? Where? | 9 |
| 10 | Movement, if any | What is the one thing that moves, and why? | 10, `seconds`, `fps` |
| 11 | Never | What must not appear? | 11 |

### From a word to something you can touch
Adjectives don't render. Turn each one into matter and light before you offer it: calm is linen and side
light; precise is brushed steel and one thin highlight; honest is raw paper and an open shadow; playful is
thick matte plastic and a hard sun. `references/niches.md` has a table by feeling and by niche. It is a list
of doors to open, never of answers.

### References
Ask for theirs first. If they have none, search the web and open three to five pages: photography, product,
architecture, set design, not only other 3D. For each one write in the file: a link that opens, the
technique, and **what not to copy**. Without those two, it does not go in. Look at the pictures, not only at the text (a browser
tool, or the image file itself); if you could only read, write "text only" on that line. Take one thing from each. If the
source can be recognised in the result, redo it.

## Write it down
Fill in every section of `3d/PIECE/ART-DIRECTION.md`, in the user's words where you can, each ending in
`(user)`, `(proposed)` or `(house)`. Then the `settings` block:

- `look`: `desk` (a surface and window sun, with `surface`: `oak`, `linen`, `marble`, `plaster` or a library material), `studio-light`, `studio-dark`, `window`, `overcast`, `gels`, or `custom` to light it by hand
- `background`: a hex colour, or `"transparent"` for icons and cut-outs
- `accent`: their colour, or `null`
- `tone`: `filmic` softens highlights and calms colours, the house choice; `neutral` keeps an accent closer to its hex, for flat bright
  pieces and icons
- `size` in pixels, `lens_mm` (85 is the safe start), `f_stop` (`null` keeps the subject sharp by itself)

Run `r3d check PIECE`. Then show the user a summary of five lines at most and go on without waiting. In their own style, if they
answered "you choose" to the idea itself, wait for a yes to it.

## Two tests before leaving
- **Neighbour:** would a competitor sign this? Change the idea or the material until they wouldn't.
- **Last piece:** put it next to the latest line of `HISTORY.md`. A campaign may change the subject and the
  place; what stays is the brand's own grammar (what each colour means, the light, the surface), if they have
  one. In the house style the hand is the same on purpose; the idea, the hero and the accent must not be. If only the product
  changed since the last piece, start the idea again.

## At the end of the piece
Go back to the file: was it followed? Then `r3d log PIECE --theme "..." --note "..."`, and one line in
`TASTE.md` for each thing they approved or refused, with their words.
