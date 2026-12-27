# awesome-3d

3D images and short films that look photographed, for any business, from a plain request in Claude Code or Codex. **The art direction comes with it.**

| Bakery | Board game | Sunscreen | Dentist |
|---|---|---|---|
| ![A loaf that tells seven o'clock](examples/bakery/final.jpg) | ![A lighthouse keeper's lamp and one unlit match](examples/board-game/final.jpg) | ![A sunscreen whose shadow is a palm leaf](examples/sunscreen/final.jpg) | ![A dentist's mirror asleep on a pillow](examples/dentist/final.jpg) |

Four invented clients, one hand: low window sun, real matter, one idea, room for a title, the client's colour on one thing.

Install it from the terminal.

**Claude Code**
```bash
claude plugin marketplace add gcomartins/myfskills
claude plugin install awesome-3d@myfskills
```

**Codex**
```bash
codex plugin marketplace add gcomartins/myfskills
codex plugin add awesome-3d@myfskills
```

Open a new session after installing.

Then, in the folder of your project: *"make a 3D image of our new sourdough for the shop window"*.

## What happens
1. **It checks your computer.** You need [Blender](https://www.blender.org) 4.2 or newer; if you have Python 3.13, the plugin can
   install it as a Python module instead, after asking. ffmpeg is needed only for video.
2. **It asks only what is yours**, in one message: what to show, who will see it and where, the format, your colour, your logo or text. Then
   it proposes the idea. Light, lens, material and mood are already decided, in
   [the house style](skills/awesome-3d-art-direction/references/house-style.md).
3. **It fetches real materials** from Poly Haven and ambientCG (CC0) and keeps author, licence and real size in a catalogue.
4. **It builds the scene at real scale**: first in grey, then with light and material.
5. **It stops and shows you a still.** The final is locked until you say yes to that image.
6. **It renders the final.** For video, a motion preview and a test against frozen frames come before the long render.

## The skills
| Skill | What it does |
|---|---|
| **awesome-3d-assets** | The entry point: the whole path, the approval stop and the review. |
| **awesome-3d-art-direction** | The house style and its list of refusals, the way to a good idea, and an interview for whoever wants another style. |
| **awesome-3d-materials** | Search, download, real scale, licences and credits. |
| **awesome-3d-scene** | Shapes, light, lens, exact colours, screens on devices, icons. |
| **awesome-3d-motion** | Animation, previews, the gate before long renders, delivery. |

## Good to know
- Want another style? Say so, and it asks you the art direction question by question instead.
- The style never brings a brand: fonts, colour, name and logo are yours. See [`examples/`](examples) for the briefs and the scenes.
- It works without a graphics card, slowly: minutes per still, hours per film.
- Everything is written to `3d/` in your project. Renders and textures stay out of git.
- Without internet access to the two libraries, it uses procedural materials and says so.
- In Codex, let it use the network when it asks: it needs that to download the materials.
- Tests: `python3 -m unittest discover plugins/awesome-3d/tests`.
