# The kit, by example

`scene.py` has `build(k)`, called once, and for animation `frame(k, t)`. Units are metres; +Z is up; the floor is z = 0; the
camera looks along +Y, so smaller y is closer. Colours are `"#rrggbb"` or linear `(r, g, b)`. `k.s` holds the settings,
`k.variant` what `--variant` said, `k.grey` is true in the grey render, `k.rng` a fixed random generator. Everything in Blender (`import bpy`) is available
too. Extra module-level names: `MOVES` (animation) and `EXPOSURE` (stops, for example `.3`).

```python
def build(k):
    k.light()                                     # the look from the settings, sized to the subject when all is built
    body = k.slab(.12, .08, .035, k.paint("#d9452b"), corner=.012, edge=.002)
    lid = k.slab(.121, .081, .010, k.metal(brushed="x"), corner=.012, edge=.0015)
    k.place(lid, y=.03, tilt=(38, 0)); k.rest(lid, on=.035)
    k.frame([body, lid], fill=.62, pitch=14, yaw=-18, at=(.5, .42))
```

## Shapes. Each returns a Blender object standing on the floor
| Call | For |
|---|---|
| `slab(w, d, h, mat, corner, edge)` | boxes, tiles, books, phones; `corner` seen from above, `edge` is the chamfer |
| `lathe(profile, mat, round, wobble)` | cups, bottles, knobs, plates: `[(radius, z), ...]` up the outside, then down the inside |
| `solid(verts, faces, mat, edge)` | any flat-sided form: gems, dice, wedges |
| `lump((x, y, z), mat, rough, fine, seed, flat, crack)` | stones, soap, crumbs, distant fruit; not for an organic hero |
| `sheet(w, d, mat, wave, folds)` | paper, card, label lying down |
| `drape(w, d, mat, relief, flat=(w, d))` | cloth with soft folds; `flat` keeps the middle flat |
| `tube(points, radius, mat, closed)` | cables, handles, rings, wire |
| `text("Hi", size, mat, depth, edge, font)` | solid letters, facing up; `font` is a file in the piece folder |
| `loft(name, rings, mat)`, `mesh(name, verts, faces, mat)` | everything else |
| `model("library-name" or "file.glb", height=.3)` | an imported model, scaled to its real height |
| `cut(object, tool, keep_material=mat)` | engraving, slots, holes; the tool disappears |
| `surface("oak")` | the house surfaces: oak, linen, marble, plaster, or a library material; `look: desk` makes it by itself |
| `glass_of("coffee", x, y)` | a small fluted glass with coffee, milk or water, to stand out of focus behind the hero |
| `table(mat, w, d)`, `backdrop(colour, size)`, `wall(colour, y)` | where things stand |

`place(o, x, y, z, turn, tilt=(x, y))` moves and turns in degrees. `rest(o, on=height)` lowers it until it touches: always
after a tilt. `group(a, b)` moves things together, and tells the check that they are one object: without it, every part that
hangs on another is reported as floating. `soft(o)` tells the check that a sharp or thin border is on purpose.
Low and high corners of anything: `k.box([o])`.

## Materials
`material("library-name", width, turn, tint, rough, normal, height, coat)` for scans. Procedural, all at real scale:

`metal(colour, rough, brushed="x"|"y"|"z", worn=0..1)` · `wood(dark, light, along="y", rough, gloss)` · `stone(base, vein, rough, veins)` ·
`cloth(colour, thread=.0006, stripes=(colour, width, step, first), folded=True)` · `paper(colour, image="print.png")` on a `sheet` · `glaze(colour, rough)` · `clay(colour)` ·
`plastic(colour, rough)` · `paint(colour, rough)` · `rubber(colour)` · `glass(colour, rough)` ·
`resin(colour, depth, cloud)`, where `depth` is how many metres of it give that colour · `glow(colour, power)`

Metal colours to start from (linear): steel `(.83, .83, .82)`, gold `(1, .70, .29)`, brass `(.89, .66, .33)`, copper
`(.95, .54, .39)`, bronze `(.61, .42, .24)`, titanium `(.62, .585, .54)`.

By hand: `m = k.custom("skin")`, then `m.set(Base_Color=..., Roughness=m.vary(.5))`, `m.noise(m.at(scale))`, `m.ramp(...)`,
`m.mix(factor, a, b)`, `m.math("ADD", a, b)`, `m.bump(height, strength, depth)`, and `m.m` on the object. `m.at(100)` is the
position on the object, repeating every centimetre.

## Light and camera
`light(size, power, key_from="left", backdrop=True, colours=("#a", "#b"))` for the look in the settings, or place each one:

`area(at, to, (w, h), watts, colour, spread)` · `sun(towards, power, colour, soft)` · `window(from_, power, bars, leaves)` ·
`world(colour, power, bands, hdri, turn)`, where `hdri` is a library name or one of Blender's own: studio, city, courtyard,
forest, interior, night, sunrise, sunset.

`reflection(objects, at, to, (w, h), watts)` is a window seen only by those objects, and only in their shine: for enamel, glaze,
varnish and glass in a scene lit by the sun.

`mirror_window(object, up=(0, 0, 1))`, after the camera, hangs a window where a flat shiny face will show it.

`lamp(at, watts, colour, size, only, blocked_by)` is a bulb inside the scene; add a `glow` shape for the filament or tube, and
`haze(at, radius, colour, power)` for the light in the air around it. Liquid lit from inside needs a faint `glow` disc under it.

Watts grow with the square of the size: a subject twice as large, with lights twice as far, needs four times the power.

`frame(objects, fill, pitch, yaw, at, lens, f, roll)` for stills. `camera(to, distance, pitch, yaw, lens, f, focus, roll, shift)`
for animation.

## Screens and exact colours
`device("states/a.png", w=.072, h=.150)` is a plain phone lying face up, as a group: tilt it, then `rest` it. The picture should have the
proportions of the screen, `(w - .006) x (h - .006)`, and at least twice the pixels it will occupy. `screen(w, h, "a.png",
corner, z)` alone goes on any dark glass. `show(screen, "states/b.png")` changes it.

## Settings beyond the template
`"bloom"` (.02) is the glow around bright spots and `"grain"` (.006) the film grain; 0 turns them off. Many layers of glass: raise
`k.scene.cycles.transmission_bounces` and `max_bounces` from 12 to about 22, or the middle goes black.

## Examples of parts
```python
# bottle with liquid: glass with thickness, the liquid a hair smaller than the inside
glass = k.lathe([(0,0),(.030,0),(.032,.004),(.032,.10),(.012,.125),(.012,.16),(.0095,.16),(.0095,.124),(.0295,.099),(.0295,.006),(0,.006)], k.glass(), round=.002)
drink = k.lathe([(0,.0063),(.0292,.0063),(.0292,.080),(0,.080)], k.resin("#b5541c", depth=.03), round=.001)

# engraving filled with gold
plate = k.slab(.10, .06, .008, k.stone(rough=.12), .004, .001)
word = k.text("N. 7", .02, k.metal((1, .70, .29), .2), depth=.002); word.location.z = .008
k.cut(plate, word, keep_material=k.metal((1, .70, .29), .2))

# printed label on a leaning card
card = k.sheet(.09, .14, k.paper(image="label.png"), wave=.0006); k.place(card, tilt=(72, 0)); k.rest(card)
```

## Soft things: pillows, blankets, bags, clothes
`drape` is only a tablecloth. For the rest run Blender's cloth simulation inside `build`, once, and keep the result in a file next to the scene;
`examples/dentist/scene.py` does it. What makes it work: simulate at about 20 times the size and scale back; `mass` is per vertex, so start near
.03 to .12; `self_distance_min` smaller than half a mesh cell; 60 to 70 frames; a stuffed thing is two sheets with one border and
`use_pressure`. Give the mesh texture coordinates in metres along the fabric and use `k.cloth(..., folded=True)`. A hard thing on a soft one
needs a dent, not `k.rest`.

## When the hero is organic
Helpers give you a potato. Build the mesh with numpy so that its rows follow what matters (the lip of a cut, a vein, a stem), and paint
colour, dust and wetness per vertex from the same numbers that made the form. Then matter follows form, which is what the eye checks.

```python
import numpy as np
R, A = 260, 900                                              # rows from the centre outwards, points around
r, a = np.meshgrid(np.linspace(0, 1, R), np.linspace(0, 2 * np.pi, A, endpoint=False), indexing="ij")
z = .06 * np.sqrt(np.maximum(0, 1 - r ** 2.6))               # the body
cut = np.exp(-((r - .62) / .035) ** 2) * (np.cos(a - 2.2) > .1)   # where it opened
z = z - .008 * cut + .006 * np.exp(-((r - .67) / .02) ** 2) * (np.cos(a - 2.2) > .1)   # the groove, and the lip beside it
v = np.stack([.12 * r * np.cos(a), .12 * r * np.sin(a), z], -1).reshape(-1, 3)
f = [(i * A + j, i * A + (j + 1) % A, (i + 1) * A + (j + 1) % A, (i + 1) * A + j) for i in range(R - 1) for j in range(A)]
m = k.custom("crust")
loaf = k.mesh("loaf", v, f, m.m)
k.paint_vertices(loaf, "cut", cut.ravel())                   # 1 where the pale inside shows
brown = m.ramp(m.noise(m.at(45), 1, 7, .6), (.3, (.30, .12, .03)), (.7, (.09, .03, .01)))
m.set(Base_Color=m.mix(m.painted("cut"), brown, (.72, .50, .26)), Roughness=m.vary(.6, .1))
m.bump(m.noise(m.at(260), 1, 5), .4, .0008)
```
Add small things (blisters, seeds, pores) in several sizes and crowded in places, never spread evenly.
