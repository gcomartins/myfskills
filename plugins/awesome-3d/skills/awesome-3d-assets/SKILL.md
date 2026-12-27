---
name: awesome-3d-assets
description: >
  Make a 3D asset from request to final file, for any business or niche: product
  shots, hero images, app icons, objects, packaging, key art, a phone with a real
  screen, short 3D films. Use whenever someone asks to "make a 3D image / render /
  icon / mockup / asset", "do this in 3D", "a product shot of ...", "3D for my post
  / site / store / game", or wants a premium object without having a photo. This is
  the ENTRY POINT and runs the whole path: check the computer, ask the few things that
  belong to the business, apply the house art direction, get real materials, build the scene, show a still, and render the final
  only after a yes. It calls awesome-3d-art-direction, awesome-3d-materials,
  awesome-3d-scene and awesome-3d-motion at the right moment. For interactive 3D
  inside a React page, use a WebGL skill instead; for CAD or 3D printing, neither.
---

# 3D assets, from request to final

The standard is a photograph from a good studio. What gives 3D away is almost never the model: it is wrong
scale, razor-sharp edges, one flat roughness, hard shadows, and nobody having decided what the picture is
about. This workflow removes those one by one, in the cheapest order.

**The style comes ready; the business is theirs.** The plugin works in its own art direction, written in
`awesome-3d-art-direction/references/house-style.md`: daylight, real matter, one idea, an empty upper third, no toy look. The user brings what
to show, for whom, the format, their colour and their logo. Another style only when they ask for one. Never ask about light or lens.

## The tool

Everything runs through one command, from the user's project folder. It writes only inside `./3d/`.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py" doctor
```

Below and in the other skills, `r3d` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py"`. `r3d -h` lists
every command.

**Where the script is.** If the path above was not filled in with a real folder, as happens in Codex, the script is
`../../scripts/r3d.py`, resolved from the folder of this SKILL.md. Work out the absolute path once and use it in every command.

**If your commands run in a sandbox**, `search`, `get`, `starter` and `setup` need the network, `setup` also writes a private folder outside the
project, and everything else writes in `./3d/`. Ask for that permission first. A download the sandbox refused is not a dead link, and not a reason to fall back to procedural materials.

## The path

Do the steps in order. Each one is cheap and protects the next, more expensive one.

| # | Step | Command | Done when |
|---|---|---|---|
| 1 | What this computer can do | `r3d doctor` | Blender is found, or the user picked how to install it |
| 2 | Art direction: the house style plus their answers | `r3d new PIECE`, then skill **awesome-3d-art-direction** | `r3d check PIECE` says ready |
| 3 | Materials and light | skill **awesome-3d-materials** | each one is in the library, seen, and licensed; a procedural one, seen in the preview |
| 4 | Shape only, in grey | skill **awesome-3d-scene**, `r3d still PIECE --clay` | you can tell what it is at thumbnail size |
| 5 | Light, material, camera | `r3d still PIECE` | it passes your own review below |
| 6 | **Stop. Show the still.** | then `r3d approve PIECE FILE --words "..."` | the user said yes to this exact image |
| 7 | Final | still: `r3d still PIECE --quality final`; moving: skill **awesome-3d-motion** | the file was opened and looked at |
| 8 | Close | `r3d credits`, `r3d log PIECE ...` | the user has the file, the credits and the lesson is written |

**Step 1.** If Blender is missing, tell the user the two ways and let them choose: the free app from
blender.org, or `r3d setup --yes`, which downloads about 400 MB into a private folder. Don't install
anything before they answer. Without a graphics card everything still works: a still takes minutes, an
animation takes hours, so say that before promising a video.

**Step 2 is not optional**, even when the request looks complete: a clear request only means no questions. If the user says "you choose",
choose, write it down as `(proposed)`, and move on.

**Renders outlast the default command limit.** On a computer without a graphics card a preview takes 15 to 40 s, a draft 2 to 3
minutes, a final 5 to 10. Give drafts and finals a timeout of 600000 ms, or run them in the background.

**Step 6 is a real stop.** Show the draft image itself (attach it, or give its path if you can't) with one line on what you would still improve. The tool
refuses the final until `approve` has the user's own words, and refuses again if the scene or any file it uses changed after.
Never write their words for them. No answer means it waits.

## Your review before anyone sees it

Open the image and look at it at full size and at 160 px wide (every preview and draft also writes a `_small.png`), then enlarge the parts that matter:
`r3d look FILE X0 Y0 X1 Y1`, in pixels or in fractions from 0 to 1, which
also tells the average colour there. Put it next to a real photograph of the same kind of object: ask the user for one, or
find one. If you could not see one, say so. Then go through this list.

Blockers. One is enough to go back:
- in the house style: a dark or flat background, an even hard shadow, the upper third occupied, the accent on more than one thing, or
  anything in the "Refused before" table
- looks like a toy or a miniature: wrong scale, or too little in focus
- an edge without a highlight; a surface with no variation at all
- the object floats, or its shadow has the same softness everywhere
- the main thing is not the first thing you see
- a brand colour came out different from the one they gave
- it shows something that does not exist, promises what they can't prove, or uses someone else's logo,
  character or design
- text or interface that can't be read at the size where it will be seen

Then give 0, 1 or 2 to each: the idea is clear in three seconds; it belongs to this brand with the logo
covered; light; materials; composition; it fits its format; restraint; you would stop scrolling. From 13 to
16, show it. From 10 to 12, fix the weakest first. Below 10, the idea is the problem: go back to step 2.

Score from the image, never from memory of what the code should do. Tell the user the weakest point yourself.

## When they ask for changes

Change only what they pointed at, and keep the previous file. Write the preference in `3d/TASTE.md` with
their words and the date, so that the next piece starts from it. A newer message always beats the file.

## What to say at the end

The file, its size, what it cost in time, and any credit that must appear where it is published. If a check
was skipped or a material is procedural because a site could not be reached, say so. `renders/` and
`library/` stay out of git; the scene, the art direction and `catalog.json` go in.

## Never
- Spend the user's money or credits (AI models, paid libraries) without showing the price and getting a yes.
- Publish or send the piece. Hand over the file.
- Build a real person's likeness, or a known character, product or logo that is not theirs.
