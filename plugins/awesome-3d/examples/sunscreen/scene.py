"""A sunscreen whose shadow is the shade of a palm: the shade you carry. Metres; the camera looks along +Y."""
import math
import bpy
import numpy as np
from mathutils import Vector

MOVES = []
CORAL = "#e2562b"
R, TALL = .0262, .118
SUN = Vector((-.80, .06, .58))


def frond(k, length, leaflets, seed=4):
    """A palm leaf cut flat, its stem along +X from the origin."""
    rng = np.random.default_rng(seed)
    v, f = [], []
    bend = lambda t: (length * t, .10 * length * math.sin(t * 2.2))
    n = 60
    for i in range(n + 1):
        t = i / n
        x, y = bend(t)
        w = .0042 * (1 - t) + .0007
        v += [(x, y - w, 0), (x, y + w, 0)]
        if i:
            q = 2 * i
            f.append((q - 2, q, q + 1, q - 1))
    for i in range(leaflets):
        t = .10 + .90 * i / (leaflets - 1)
        for side in (-1, 1):
            x, y = bend(t + rng.normal(0, .004))
            size = length * (.15 + .33 * math.sin(math.pi * min(1, .16 + .80 * t)) ** .9) * rng.uniform(.90, 1.06) * (1 if t < .96 else .7)
            a = side * math.radians(66 - 46 * t + rng.normal(0, 2.4)) + .22 * math.cos(t * 2.2)
            wide, q = size * .060, len(v)
            m = 12
            for j in range(m + 1):
                s = j / m
                droop = side * -.10 * size * s * s
                cx, cy = x + math.cos(a) * size * s - math.sin(a) * droop, y + math.sin(a) * size * s + math.cos(a) * droop
                h = wide * math.sin(math.pi * min(1, .07 + .93 * s)) ** .75
                v += [(cx + math.sin(a) * h, cy - math.cos(a) * h, 0), (cx - math.sin(a) * h, cy + math.cos(a) * h, 0)]
                if j:
                    p = q + 2 * j
                    f.append((p - 2, p, p + 1, p - 1))
    return k.mesh("palm", v, f, k.paint("#101010"), False, subject=False)


def wrap(o, r, z):
    """Lay flat letters around the bottle, facing the camera."""
    for p in o.data.vertices:
        a, d = p.co.x / r, r + p.co.z
        p.co = (d * math.sin(a), -d * math.cos(a), z + p.co.y)
    o.location = (0, 0, 0)
    o.data.update()
    return o


def build(k):
    white, coral = k.plastic("#f1ece2", .34, .25), k.plastic(CORAL, .40)
    body = k.lathe([(0, 0), (R - .0015, 0), (R, .0015), (R, TALL - .010), (R - .0012, TALL - .0048), (R - .006, TALL), (.0125, TALL + .0012), (.0125, TALL + .004), (0, TALL + .004)],
                   white, round=.0022, seg=220, name="bottle")
    cap = k.lathe([(0, TALL + .0020), (.0150, TALL + .0020), (.0150, TALL + .0225), (.0138, TALL + .0240), (0, TALL + .0240)], coral, round=.0013, seg=220, name="cap")
    slot = k.slab(.012, .05, .0016, coral, .0004, .0003, "slot")
    k.place(slot, 0, -.0205, TALL + .0128)
    k.cut(cap, slot)
    ink = k.plastic("#26221e", .5)
    num = wrap(k.text("50", .030, ink, depth=.0003, edge=.00005, font="InstrumentSerif-Regular.ttf", name="number"), R, .066)
    line = wrap(k.text("spf", .0048, ink, depth=.0003, edge=.00004, font="InstrumentSerif-Regular.ttf", name="small"), R, .040)
    whole = k.group(body, cap, num, line, name="sunscreen")
    k.place(whole, turn=9)

    k.surface("linen", flat=(.30, .22))
    # the light: full sun, nothing in front of it except one palm leaf, and that one falls exactly where the bottle's shadow would
    d = SUN.normalized()
    leaf = frond(k, .158, 15)
    up = .22
    foot = Vector((.004, -.004, 0))
    leaf.location = foot + d * (up / d.z)
    leaf.rotation_euler[2] = math.atan2(-d.y, -d.x)
    leaf.visible_camera = leaf.visible_glossy = False
    k.hidden.add(leaf.name)
    parts = [body, cap, num, line]
    ground = [o for o in bpy.data.objects if o.type == "MESH" and o not in parts and o != leaf]
    k._only(k.sun(SUN, 5.6, (1, .87, .70), .7), parts, parts)      # the bottle gets clean sun
    k._only(k.sun(SUN, 5.6, (1, .87, .70), .7), ground, [leaf])    # and the linen gets the palm instead of the bottle
    k.area((-.42, .33, .42), (0, 0, .07), (.32, .38), .6, (1, .95, .87))
    k.area((.30, -.42, .40), (0, 0, .07), (.45, .45), .22, (1, .96, .90))
    k.reflection([body, cap], (-.40, -.16, .22), (0, 0, .07), (.10, .42), .9, (1, .97, .92))
    k.world((1, 1, 1), .22, hdri="interior", turn=130, sat=.75)
    k.frame([whole], fill=.52, pitch=36, yaw=0, at=(.27, .40))
