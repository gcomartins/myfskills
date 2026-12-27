"""The keeper's instrument, by day, left on the table while someone fetches oil. Metres; the camera looks along +Y.

Every glass ring has the section of a real lighthouse lens."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector

MOVES = []
EXPOSURE = 0.
ZF, N, R0 = .172, 1.5, .060            # height of the lamp, index of the glass, inner radius of the lens
CAM_Z, CAM_D = .245, 1.07              # where the camera stands: the prisms point there
CLEAR, PATINA, RIB = [], [], []


# ------------------------------------------------------------------ materials
def brass(k, rough=.15, turned=True):
    """Used brass: dark where hands don't reach, polished on the edges, fine lathe lines."""
    m = k.custom("brass")
    ao = m.node("AmbientOcclusion", samples=6, Distance=.012)
    hollow = m.ramp(ao.outputs["AO"], (.45, 1.), (.97, 0.))
    cloud = m.ramp(m.noise(m.at(38), 1, 8, .65, .5), (.44, 0.), (.66, 1.))
    spots = m.ramp(m.noise(m.at(420), 1, 4, .6), (.60, 0.), (.68, 1.))
    hair = m.math("MULTIPLY", m.ramp(m.noise(m.at((40, 40, 2600), rot=(.5, .2, 0)), 1, 3, .6), (.66, 0.), (.70, 1.)), m.ramp(m.noise(m.at(55), 1, 3), (.5, 0.), (.62, 1.)))
    age = m.math("MINIMUM", 1., m.math("ADD", m.math("MULTIPLY", hollow, .85), m.math("ADD", m.math("MULTIPLY", cloud, .65), m.math("ADD", m.math("MULTIPLY", hair, .5), m.math("MULTIPLY", spots, .40)))))
    m.set(Base_Color=m.mix(age, (.86, .62, .29), (.12, .075, .032)), Metallic=1.)
    m.set(Roughness=m.math("ADD", m.vary(rough, .06, 70), m.math("MULTIPLY", age, .30)))
    lines = m.noise(m.at((25, 25, 1500) if turned else (900, 900, 25)), 1, 3)
    return m.bump(lines, .10, .00012).m


def lens_glass(k):
    return k.resin("#cfe8de", depth=.09, rough=.006, ior=N)


# ------------------------------------------------------------------ optics
def to_cam(z):
    return math.atan2(CAM_Z - z, CAM_D)


def refract_slope(th, e):
    """Slope of the outer normal that makes a ray of elevation th leave with elevation e."""
    t1 = math.asin(math.sin(th) / N)
    lo, hi = -1.2, 1.2
    f = lambda a: N * math.sin(a - t1) - math.sin(a - e)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(mid) > 0 else (mid, hi)
    return lo


def ring(k, pts, mat, name, edge=.00035):
    """Closed ring from its section (r, z), going up the outside; faces stay flat and only the corner is round."""
    s = [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2]
    o = k.lathe(k.rounded([tuple(s)] + pts[1:] + [pts[0], tuple(s)], edge, 9), mat, round=0, seg=220, name=name)
    o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = False
    return o


def lens(k, glass):
    out, step = [], .0004
    # central belt: one full, curved lens
    H = .0135
    zs = np.linspace(-H, H, 27)
    sl = [math.tan(refract_slope(math.atan2(z, R0), to_cam(ZF + z))) for z in zs]
    r = np.concatenate([[0], np.cumsum([-(a + b) / 2 * (zs[1] - zs[0]) for a, b in zip(sl, sl[1:])])])
    r = R0 + .0042 + r - min(r[0], r[-1])
    out.append(ring(k, [(R0, ZF - H)] + [(a, ZF + z) for a, z in zip(r, zs)] + [(R0, ZF + H)], glass, "belt"))
    # rings that only refract
    for s in (1, -1):
        z = H + step
        for i, h in enumerate((.0066, .0060, .0055)):
            zm = z + h / 2
            a = refract_slope(math.atan2(s * zm, R0), to_cam(ZF + s * zm)) * s
            grow = h * math.tan(max(.12, a))
            p = [(R0, ZF + s * z), (R0 + .0036 + grow, ZF + s * z), (R0 + .0036, ZF + s * (z + h)), (R0, ZF + s * (z + h))]
            out.append(ring(k, p if s > 0 else p[::-1], glass, "ring"))
            RIB.append((R0 + .0036 + grow, ZF + s * z))
            z += h + step
        # prisms that reflect inside
        th, end, L = math.atan2(z + .0012, R0), math.radians(66 if s > 0 else 49), .0084
        while th < end:
            u = max(0, (math.degrees(th) - 38) / 28)
            ra = R0 + .0030 - (.0265 * u ** 1.25 if s > 0 else .006 * u)
            A = Vector((ra, ra * math.tan(th)))
            t = th
            for _ in range(5):
                B = A + L * Vector((-math.sin(t), math.cos(t)))
                m = (A + B) / 2
                t = math.atan2(m.y, m.x)
            phi = math.asin(math.sin(s * to_cam(ZF + s * m.y)) / N)
            q = (t + phi) / 2
            C = Vector((A.x, A.y + L * math.cos(t) + L * math.sin(t) * math.tan(q)))
            p = [(v.x, ZF + s * v.y) for v in (A, C, B)]
            out.append(ring(k, p if s > 0 else p[::-1], glass, "prism"))
            RIB.append((C.x, ZF + s * C.y))
            th = math.atan2(B.y, B.x) + math.radians(.7)
    return out


def ribs(k, mat, n=6, turn=0.):
    """Brass ribs that hold the lens, from the dial to the cap."""
    pts = sorted([(r + .0012, z) for r, z in RIB] + [(R0 + .0100, ZF)], key=lambda p: p[1])
    lo, hi = min(p[1] for p in pts), max(p[1] for p in pts)
    zs = np.linspace(lo - .008, hi + .004, 40)
    pr, pz = np.array(pts).T                          # one clean curve that passes outside all the glass
    fit = np.polyfit(pz - ZF, pr, 4)
    rs = np.polyval(fit, zs - ZF) + (pr - np.polyval(fit, pz - ZF)).max() + .0004
    dr = np.gradient(rs, zs)
    out = []
    for i in range(n):
        a = math.radians(-90 + 30 + turn + 60 * i)
        er, et = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        rings = []
        for r, z, d in zip(rs, zs, dr):
            nrm = (er - Vector((0, 0, d))).normalized()
            rings.append([tuple(er * r + Vector((0, 0, z)) + et * x + nrm * y) for x, y in k.outline(.0036, .0042, .0009, 4)])
        out.append(k.loft("rib", rings, mat))
        k.soft(out[-1])
    return out


# ------------------------------------------------------------------ scene
def build(k):
    metal, glass = brass(k), lens_glass(k)

    base = k.lathe([(0, 0), (.0785, 0), (.080, .0012), (.080, .0052), (.0752, .0105), (.0715, .0118), (.069, .0135), (.060, .0195), (.0475, .0235),
                    (.0465, .0245), (.0465, .0290), (0, .0290)], metal, round=.0011, name="base")
    # tank: glass with a real wall, a quarter of oil and the tube that goes up to the lamp
    tank = k.lathe([(0, .0292), (.0365, .0292), (.0365, .0790), (.0325, .0790), (.0325, .0330), (0, .0330)], k.resin("#cfeadf", depth=.05, rough=.008, ior=N), round=.0009, seg=200, name="tank")
    oil = k.lathe([(0, .0332), (.0322, .0332), (.0322, .0450), (0, .0450)], k.resin("#f7ad3c", depth=.080, rough=.01, ior=1.46), round=.0004, name="oil")
    wick = k.lathe([(0, .036), (.0042, .036), (.0042, .082), (0, .082)], metal, round=.0006, name="wick")
    posts = [k.lathe([(0, .0285), (.0030, .0285), (.0030, .034), (.0019, .036), (.0019, .073), (.0030, .075), (.0030, .0805), (0, .0805)], metal, round=.0006, seg=48, name="post") for _ in range(4)]
    for i, p in enumerate(posts):
        a = math.radians(45 + 90 * i + 9)
        k.place(p, .0425 * math.cos(a), .0425 * math.sin(a), 0)
    # dial of time: its sloped face looks at the viewer
    dial = k.lathe([(0, .0792), (.0500, .0792), (.0530, .0812), (.0800, .0830), (.0828, .0845), (.0828, .0872), (.0680, .1020), (.0668, .1026), (.0668, .1052), (0, .1052)],
                   metal, round=.0009, seg=240, name="dial")
    v, f = [], []
    down = Vector((.0828 - .0680, 0, .0872 - .1020)).normalized()
    nrm = Vector((-down.z, 0, down.x))
    for i in range(60):
        a, long = math.radians(6 * i + 3), i % 5 == 0
        rot = lambda p: (p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a), p.z)
        l0, l1, w = (.0025, .0150, .00065) if long else (.0025, .0082, .00038)
        q = len(v)
        for d, s in ((l0, -1), (l0, 1), (l1, 1), (l1, -1)):
            v.append(rot(Vector((.0680, 0, .1020)) + down * d + Vector((0, s * w, 0)) + nrm * .00012))
        f.append((q, q + 1, q + 2, q + 3))
    k.mesh("ticks", v, f, k.paint((.012, .010, .008), .6), smooth=False, subject=False)

    # pointer of time, stopped near the end
    a = math.radians(-116)
    hand = k.slab(.0046, .0185, .0024, brass(k, .12), .0016, .0005, "hand")
    out_ = Vector((math.cos(a), math.sin(a), 0))
    yy = (out_ * down.x + Vector((0, 0, down.z))).normalized()
    zz = (out_ * nrm.x + Vector((0, 0, nrm.z))).normalized()
    hand.matrix_world = Matrix.Translation(out_ * .0752 + Vector((0, 0, .0948)) + zz * .0002) @ Matrix((yy.cross(zz), yy, zz)).transposed().to_4x4()
    burner = k.lathe([(0, .1050), (.0300, .1050), (.0300, .1075), (.0150, .1110), (.0090, .1150), (.0090, .1400), (.0135, .1440), (.0135, .1490), (.0100, .1520), (0, .1520)], metal, round=.0008, name="burner")
    k.lathe([(0, ZF - .021), (.0095, ZF - .021), (.0125, ZF - .010), (.0125, ZF + .008), (.0085, ZF + .019), (0, ZF + .023)], k.clay((.80, .77, .70)), round=.004, name="mantle", subject=False)

    rings = lens(k, glass)
    top = max(z for _, z in RIB)
    rib = ribs(k, metal, turn=7)
    c = top + .0015
    cap = k.lathe([(0, c), (.0330, c), (.0420, c + .0004), (.0438, c + .002), (.0438, c + .0065), (.0400, c + .0085), (.0370, c + .0095), (.0300, c + .0190), (.0190, c + .0265), (.0125, c + .0290),
                   (.0118, c + .0370), (.0165, c + .0385), (.0165, c + .0415), (.0100, c + .0440), (.0062, c + .0470), (.0070, c + .0510), (.0048, c + .0548), (0, c + .0560)], metal, round=.0010, name="cap")
    # chip in an upper prism, on the right
    chip = [o for o in rings if o.name.startswith("prism")][3]
    lo, hi = k.box([chip])
    az = math.radians(-73)
    bite = k.lump((.013, .009, .011), glass, rough=.35, fine=.10, seed=4, flat=0., detail=5, name="bite")
    bite.location = (hi.x * .985 * math.cos(az), hi.x * .985 * math.sin(az), hi.z - .0085)
    k.cut(chip, bite)

    k.group(*k.subject, name="instrument")          # assembled: the check treats it as one object

    # one match, not lit yet: the next move is the player's
    stick = k.slab(.0028, .098, .0028, k.wood((.52, .36, .20), (.74, .56, .35), along="y", rough=.7), .0004, .0003, "match")
    head = k.lathe([(0, 0), (.0014, .0002), (.0021, .0022), (.0023, .0050), (.0019, .0080), (.0008, .0098), (0, .0100)], k.clay("#c8551f", .75), round=.0006, seg=48, name="match-head")
    k.place(head, 0, .0415, .0016, tilt=(-90, 0))
    match = k.group(stick, head, name="match")
    k.place(match, .100, -.095, 0, turn=57)
    k.rest(match)
    k.surface("marble", turn=24)
    k.light(key_from="left")
    body = [o for o in bpy.data.objects if o.parent and o.parent.name == "instrument"]
    k.reflection(body, (-.62, .30, .30), (0, 0, .17), (.10, .80), 5.0, (1, .97, .92))
    c = k.scene.cycles
    c.max_bounces = c.transmission_bounces = 22
    c.transparent_max_bounces = 40
    k.frame([base, dial, cap], fill=.68, pitch=24, yaw=0, at=(.44, .42))
