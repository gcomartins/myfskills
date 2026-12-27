---
name: awesome-3d-scene
description: >
  Build, light, frame and review a 3D scene in Blender Cycles from Python so that it
  looks photographed: real scale, chamfers, soft contact shadows, studio, window or
  coloured light, product lenses, exact brand colours and app screens on a device. Use
  when writing or fixing a scene.py; when a render has hard shadows, looks flat, fake,
  toy-like or miniature; when choosing light, lens or composition for an object; to put
  a real interface on a phone; or to make a transparent 3D icon.
---

# The scene

`r3d` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py"`, run from the user's project folder. If that path was not filled in (Codex), it is
`../../scripts/r3d.py`, resolved from the folder of this SKILL.md. The scene lives in
`3d/PIECE/scene.py`. Read `ART-DIRECTION.md` first; if something there is missing, ask, don't invent.

Before writing the first scene, read `references/kit.md`: every shape, material, light and camera call, with
examples. The code is in `kit.py`, next to `r3d.py`.

## Work in this order
Material can't save a bad shape and light can't save a bad idea, so go one layer at a time.

1. **What each object stands for**, in half a line. An object that stands for nothing leaves.
2. **Shape, in grey.** Build it at real size, in metres. `r3d still PIECE --clay --quality preview` also writes a
   `_small.png` at 160 px. If you can't tell what it is there, fix the shape, the angle or the crop.
3. **Light**, still judging the grey if in doubt: where is the brightest point, where is the darkest, and is that
   where people should look?
4. **Material.** Render the draft. When the choice is open, make two or three variants with the same light and
   camera (`k.variant` holds what `--variant` said) and put them in one `r3d sheet`.
   A hero that is organic (bread, fruit, a leaf, a face of rock) deserves its own mesh, not a helper: see the end of
   `references/kit.md`.
5. **Finish:** subtraction. Remove one thing at a time until the idea breaks; put the last one back.

`preview` is for you, seconds. `draft` is for the user's yes. `final` comes only after it.

Every still runs an automatic check first. `FIX` lines are real mistakes: solve them. `LOOK` lines are doubts:
look at the picture and decide. The check is not the review; the review is in **awesome-3d-assets**.

## What makes it real
- **Scale.** A cup is 9 cm, a phone 15 cm, a loaf 25 cm. Wrong scale ruins shadow, focus and texture at once.
- **Chamfer on every edge**, 0.2 to 0.5 mm on small products, 1 to 3 mm on furniture. It is what catches light.
- **Nothing perfect.** Roughness always varies by 5 to 10%. Handmade things get `wobble`. Two equal objects never
  stand at the same angle.
- **Contact.** Dark and sharp where it touches, opening as it moves away. `k.rest(object)` after every tilt.
- **Something out of place**, when it is a lived-in scene. Never dirt.

## Light
Choose the look in the settings and start from `k.light()`, which sizes itself to the subject. Then adjust.

`desk` and `studio-light` are the house style (`awesome-3d-art-direction/references/house-style.md`); the rest is for another style.

| `look` | What it is | Good for |
|---|---|---|
| `desk` | **the house look**: a real surface, low window sun from behind with leaves, a room in the reflections | nearly everything |
| `studio-light` | big soft key on one side, weak fill, strips only in reflections | product, app, catalogue |
| `studio-dark` | two long strips from behind, almost no front light | metal, glass, premium, night |
| `window` | sun through a frame and leaves (`k.light(leaves=0)` for a clean wall), warm fill | food, home, morning, human scale |
| `overcast` | one enormous soft light above | cosmetics, health, flat lay |
| `gels` | two coloured lights on a dark ground | games, music, events |
| `custom` | nothing is created; you place each light | everything else |

- Width of the soft edge of a shadow = width of the light x height of the object / distance to the light. A light
  60 cm wide at 1 m, object 2 cm tall: 12 mm. Use it to decide, not to guess.
- One light leads. Fill about 3 stops below it (1/8), background about 4 (1/16).
- Pale metal needs something dark to reflect, otherwise it turns into grey plastic.
- Hard shadow only when the sun is the character, and then show the window that cuts it.
- Coloured shadow? The fill has the wrong colour. Warm sun wants a warm fill.

## Camera
- `k.frame([objects], fill=.6, pitch=10)` finds the distance and keeps verticals vertical. Then move `at` to
  open room for text: `at=(.5, .36)` leaves the top free.
- House style: `pitch` 60 to 68 for flat things, 24 to 38 for standing ones, `at=(.45, .40)`, so the upper third stays free.
- 85 mm for a whole object, 50 for a place, 100 and more for a detail. Never wide: it deforms the product.
- Eye height decides the mood: 0 to 10 degrees is monumental, 15 to 30 is a table seen by someone sitting, 90
  is a flat lay.
- A whole object out of focus at both ends looks like a miniature. Leave `f_stop` at `null` unless blur is the
  idea; if you frame only a part and the check still says too little is in focus, pass `f=` to `k.frame`.
- Test the crop at the real size and place of use, with the real text over it.

## Exact colours, screens and labels
**A brand colour on an object** changes with the light on it, as in real life. Judge it where the light is even: `r3d look`
gives the hex. More than a step away from theirs? Correct the material, not the photo: multiply each channel by what they
asked for divided by what came out (in linear values, `lin()` in the kit, not in hex), and render again. Warm sun pulls blue towards violet, so give it less red. Very dark
colours lose their weakest channel (`#0b2a30` comes out near `#062b30`): lift that channel, or light the background a
little more. Do this **before** asking for approval, for every colour the user gave as a hex.

**A flat colour that must be identical**, as in an interface, a label or a logo: use `k.screen`, or `k.device` for a whole phone: it is composited at the end with the file's own values, and
the reflections of the scene go on top. Use the user's real screen, exported large. Never redraw their interface,
never invent a feature, no real customer data. Text stays out of motion blur and above the size people can read.

## Icons and cut-outs
`"background": "transparent"`: the floor disappears and only its shadow stays. One object, one idea, readable at 48 px:
render the clay, look at `_small.png`, then go smaller. Fewer and thicker shapes than you think.

## 3D over a real photo
Same lens and same camera height as the photo; light turned until the shadows fall the same way; the darkest black
equal to the photo's. Render with a transparent background and the shadow, and place it on top.

## When it is still wrong
| It looks | Change first |
|---|---|
| like a toy | real scale, thinner chamfers, smaller texture, `f_stop` higher |
| flat | less fill, key more to the side, darker background behind the lit side |
| cheap | fewer objects, fewer materials, more empty space |
| like a render | roughness variation, softer shadow, one imperfection, `tone: filmic` |
| dull, though it is glossy | it has nothing crisp to reflect: `k.reflection([objects], ...)`, a window only they see |
| black hole in a mirror or a flat metal face | `k.mirror_window(object, up=...)`, after the camera |
| dead | a second, smaller object that explains the first |
| confusing | back to grey |
