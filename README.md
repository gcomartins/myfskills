# myfskills · Claude Code skills marketplace

A small, opinionated marketplace of **craft** skills for [Claude Code](https://code.claude.com).
Two plugins: **awesome-frontend** (a design-direction method, reference-backed
style lenses and React animation best practices) and **awesome-3d** (3D images
and films that look photographed, with the art direction included).

## Install

```bash
# in Claude Code
/plugin marketplace add gcomartins/myfskills
/plugin install awesome-frontend@myfskills
/plugin install awesome-3d@myfskills
```

Then update any time with `/plugin marketplace update` and `/plugin update`.

The same marketplace works in [Codex](https://developers.openai.com/codex), from the terminal:

```bash
codex plugin marketplace add gcomartins/myfskills
codex plugin add awesome-3d@myfskills        # or awesome-frontend@myfskills
```

Update with `codex plugin marketplace upgrade`.

## What's inside — `awesome-frontend`

A **core + lenses** design system plus animation. The lenses apply *on top of*
the core method; the core hands motion off to the animation skill.

| Skill | What it does |
|---|---|
| **awesome-frontend-design** | The style-agnostic **method**: concept → type → color → composition → motion direction. Triggers on "make it look designed / premium / not generic". Includes a lens index. |
| **editorial-web-design** | Loud magazine/lookbook lens — type in tension, numbered indices, masthead credits, vast negative space, organic choreographed motion. Teardown: heyhoncho.com. |
| **swiss-minimal-design** | International Typographic Style — strict grid, one neutral grotesque, primary accents, zero ornament. Teardown: swissted.com. |
| **brutalist-web-design** | Neo-brutalism — thick black borders, flat offset shadows, loud flat color, "press" interactions. Teardown: gumroad.com. |
| **luxury-web-design** | Quiet luxury — warm restrained palette, refined type set small, vast calm space, slow soft motion. Teardown: aesop.com. |
| **awesome-react-animations** | 60fps React animation best practices — keep React off the per-frame path, animate on the compositor (framer-motion / `m`, LazyMotion, View Transitions, scroll reveals). |

Each style lens is anchored in a real site teardown (measured design tokens +
bundled reference screenshots), so the guidance is grounded, not generic.

## How they compose

- No style named ("just make it look good") → **awesome-frontend-design** (method).
- A named aesthetic ("editorial", "swiss", "brutalist", "luxury/premium") → the
  matching **lens**, which pulls the core method in with it.
- Any motion to implement → **awesome-react-animations** for smooth 60fps output.

## What's inside — `awesome-3d`

Makes 3D assets for any business, **with the art direction already done**: daylight,
real matter, one idea per picture, no toy look. You bring what to show, for whom, the
format, your colour and your logo. It fetches real CC0 materials, builds the scene at
real scale in Blender Cycles, stops at a still for your approval, and only then renders
the final.

| Skill | What it does |
|---|---|
| **awesome-3d-assets** | Entry point: the whole path from request to final file. |
| **awesome-3d-art-direction** | The house style, complete and with its list of refusals; an interview if you want another. |
| **awesome-3d-materials** | Real PBR materials, light and models, with scale, licence and credits. |
| **awesome-3d-scene** | Shape, light, lens, exact colours, device screens, icons. |
| **awesome-3d-motion** | Animation, previews, and a gate that stops frozen renders. |

Details and examples: [`plugins/awesome-3d`](plugins/awesome-3d).

## Related (not bundled)

For React code-health scanning, install [React Doctor](https://www.react.doctor)
directly: `npx react-doctor install`.

## License

MIT © Guilherme Carneiro
