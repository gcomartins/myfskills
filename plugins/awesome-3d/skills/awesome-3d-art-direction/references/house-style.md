# The house style

This is the direction the plugin works in unless the user asks for another. It was built piece by piece, by approving and refusing real
work. Follow it whole: it is a system, and half of it is only beige.

**In one line:** a real thing, at rest, in the light of a good day, photographed by someone who took their time.

**The feeling is relief.** The thing did its job and the person went on with their life. So: nobody in the picture, no hurry, no alarm, no
prize, no crowd of objects asking for attention. Someone was here a minute ago.

## What the user's brand brings, and what the style brings
| Theirs, always | Ours, by default |
|---|---|
| the product, the message, the name, the logo | the idea, the light, the shadow, the lens |
| one accent colour | everything that is not the accent: warm whites, wood, linen, stone |
| their typeface, if they have one | how much text, how big, where |

A house style must not turn into a house *brand*. If two clients could mistake one piece for the other's, the idea is too weak.

## The idea
- **One idea per picture, and the object carries it.** Not a product next to a symbol: the product, or a real thing, doing something that
  says it. The cuts of the bread are the hands of a clock. The shadow of the sunscreen is a palm.
- It must survive being photographed. If it needs glow, floating or an arrow to be understood, find another.
- One hero. At most one small second thing, which tells what happens next (one unlit match).
- Subtract until it breaks, then give the last thing back.

## The two sets
**1. The table (`"look": "desk"`), the first choice.** The thing on a surface you know by touch, low sun crossing it.

| `surface` | Matter | Take it when |
|---|---|---|
| `oak` | warm, matt oak, visible pores | the hero is white, metal, glass, bread, a screen |
| `linen` | undyed linen, one or two long folds | skin, home, health, anything soft or pale |
| `marble` | honed off-white stone, quiet veins | brass, glass, food, precise things |
| `plaster` | off-white plaster | the shadow is the message |

**2. The clear studio (`"look": "studio-light"`, background `#f3f1ec`).** The thing alone in an almost white space that still has volume. For
catalogue, for machines, for when the table would lie. Pale metal needs black strips in its reflections: the look has them.

Never pure flat white, never one flat colour from edge to edge, **never a dark background**, not even graphite, not even "for contrast".

## Light
- One low window sun, from the back and one side: about 38 degrees high, warm (`(1, .86, .68)`), 1.1 degrees wide.
- One soft key on the same side, weak. A real room in the reflections. The front almost gets nothing: that is what gives weight.
- The sun arrives through something: a window bar, leaves. Their shadows are wide and out of focus, and cross the surface *beside* the
  hero, never as a pattern on top of it.
- **Every shadow is dark where it touches and opens as it goes away.** Look at the contact at 100%. An even, hard border is refused.
- No light with a colour that a window would not have.

## Lens and camera
- 85 mm. `pitch` 60 to 68 for flat or round things seen from the table; 24 to 38 for things that stand; 6 to 12 only in the studio.
- The hero turned 6 to 20 degrees, never square to the frame.
- **Close** is the other half of the style: 5 to 20 cm from the thing, 80 to 90 mm, f/11 to f/18, one thin plane in focus on the detail that
  matters, the rest melting. Then the everyday thing behind, out of focus (`k.glass_of("coffee", .06, .2)`).
- Two crops only: the whole hero, or very close. One that leaves by the bottom edge is fine when what leaves is only its neutral (a cloth, a
  cable).
- A whole object is sharp from end to end. Shallow focus on a whole object makes a miniature.
- Portrait first (4:5, 9:16). **The upper third is empty**, for a title now or later. The hero sits a little low and off the centre.

## Matter
- Real weight: walls with thickness, a chamfer on every edge, a base that presses on the cloth.
- One hero material, one neutral, one detail. Metals satin (roughness .24 to .36), never mirror; plastics satin; glass thick.
- Nothing even: roughness always varies, the stone has a vein, the bread has a side that baked more.
- Used, never dirty. A chip, a fold, a flour mark. No crumbs, stains or leftovers.
- **If it looks like a toy, it is refused**, however nice the idea.

## Colour
- The world is warm white, wood, linen and stone. Black only as ink, near `#1c1a17`.
- **One accent, the user's**, on at most 5% of the picture, on one thing that means something: a stripe, a cap, the tip of a match. Never in
  the background or the light. No brand colour? Take the one the hero already has.
- `"tone": "filmic"` with grain `.011` and bloom `.025`: highlights roll off, colours calm down. When the accent must match a hex, measure it with
  `r3d look` and correct the material; on a screen or a label, `k.screen` keeps it exact.

## Text, when there is text
- Most pieces need none. If the picture needs the sentence to be understood, the picture is not ready.
- One sentence, up to about 32 characters, the way a person talks. No slogan, no exclamation, no three adjectives, no question that sells.
- In the empty upper third, left or centred, on one or two full lines, no lonely last word. 1080 px wide: 88 to 120 px. Anything under 36 px
  goes away.
- Ink colour straight on the scene: no box, no shadow, no outline, no gradient behind. If it can't be read, move the light, not the text.
- **Type is theirs.** If they have none, choose by what the hero is made of, and use one family: a soft-contrast serif for things made by
  hand (Instrument Serif, Newsreader, Gelasio), a plain grotesque for precise things (Instrument Sans, Hanken Grotesk, Schibsted
  Grotesk). All open licence. Refuse hairline serifs, geometric display faces and anything with an effect.
- Added after the render, as a layer.

## Movement
- **Start glued to the thing, show it whole only at the end.** The first frame already moves.
- The camera slides, a few centimetres, never stops dead and never orbits. The hero doesn't spin; the light and the leaves move.
- One continuous shot, or straight cuts in the middle of a movement, on the beat. What leaves opens what comes.
- Things arrive by resting: they slow down and stay (`k.between`), .5 to .9 s. They leave faster, .15 to .3 s.
- One effect in the whole film, once.
- Vary the length of the shots and leave one breath.

## Sound
- Music leads and is chosen before the animation. Real instruments, one of them in front, starting light; the full beat enters once, on a
  cut, at about 40% of the film; the last hit rings over the last picture. 75, 90, 100 or 120 bpm at 30 fps.
- With music like that, no effects, or one per scene. In a quiet piece, only small tactile sounds in the key of the music: a dull glass
  touch, a low pulse, cloth, the place itself.
- If someone notices the effect, it is too loud.

## Refused before. Don't offer them again
| Refused | Because |
|---|---|
| dark, graphite or black backgrounds | "premium" by habit, and heavy |
| hard, even shadows | nothing gives 3D away faster |
| toy look: fat shapes, saturated plastic, everything in focus from above | it takes the weight off the product |
| neon, glow, particles, confetti, sparkles, smoke | effect in the place of an idea |
| glass over glass, loose interface on flat white, flat saturated colour | software launch of any year |
| floating objects, spinning objects, everything orbiting a phone | it moves and says nothing |
| bounce, blur dissolves, whip pans, camera shake, impact zooms | rough |
| whooshes, pops, chimes, risers | generic |
| 3D fingers and hands, invented smiling people | false at first sight |
| the sector's symbol: coin, tooth, bulb, handshake, controller | everybody has it. The real tool of the trade, at rest or doing something nobody expects, is welcome |
| browser 3D passed off as film | flat light, no contact |

## Is it in the style? Seven looks at the picture
1. Would someone believe it is a photograph for two seconds?
2. Is there one idea, and can a stranger say it?
3. Is the contact shadow dark, and the far end of it soft?
4. Is the upper third free?
5. Is the accent on one thing, and is it theirs?
6. What can still be taken away?
7. Cover the logo: does it belong to this client, and not to the last one?
