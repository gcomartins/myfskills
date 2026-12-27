"""A round loaf seen from the table: flour marks twelve hours, the baker's two cuts are the hands. Seven o'clock."""
import math
import bpy
import numpy as np

MOVES = []
EXPOSURE = -.1
BLUE = "#24479c"
R, TALL = .122, .088
HANDS = [(0., .080, .0135), (210., .057, .0155)]        # degrees clockwise from twelve, length, half width of the opened cut

_rng = np.random.default_rng(11)
_P = np.concatenate([_rng.permutation(256)] * 3)
_G = _rng.normal(size=(256, 3))
_G /= np.linalg.norm(_G, axis=1)[:, None]


def perlin(p):
    i = np.floor(p).astype(int)
    f = p - i
    i &= 255
    u = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                g = _G[_P[_P[_P[i[:, 0] + a] + i[:, 1] + b] + i[:, 2] + c]]
                w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                out = out + w * (g * (f - (a, b, c))).sum(1)
    return out * 1.6


def fbm(p, octaves=4, gain=.5):
    return sum(gain ** o * perlin(p * 2 ** o + o * 17.3) for o in range(octaves))


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mixc(a, b, t):
    return a * (1 - t[:, None]) + np.asarray(b) * t[:, None]


def loaf(k):
    """Rings from the middle outwards, so that the side of the bread gets as many points as the top."""
    fine = 1 if k.quality == "preview" else 2
    nr, na = 430 * fine, 1100 * fine
    t = np.linspace(1e-5, 1, nr)
    s, A = np.meshgrid(t, np.linspace(0, 2 * math.pi, na, endpoint=False), indexing="ij")
    s, A = s.ravel(), A.ravel()
    turn = s * 1.95                                        # the section goes a little under itself, as bread does
    rr, z = R * np.sin(np.minimum(turn, 1.95)) ** .86, TALL * (.40 + .60 * np.cos(turn))
    z = np.where(turn > math.pi / 2, TALL * (.40 - .46 * np.sin(np.clip((turn - math.pi / 2) / .38, 0, 1) * math.pi / 2)), z)
    x, y = rr * np.sin(A), rr * np.cos(A)
    N = np.stack([np.sin(turn) * np.sin(A), np.sin(turn) * np.cos(A), np.cos(turn)], 1)
    P = np.stack([x, y, np.maximum(z, 0)], 1)
    plan = 1 + .035 * perlin(P * 8 + 3)
    P[:, :2] *= plan[:, None]
    rho, n = np.hypot(x, y) / R, len(x)
    top = step(1.75, 1.0, turn)

    # the two cuts: distance to each line, how open it is there, and which side has the raised lip
    opened, lip, deep, ridge_u, along = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for deg, length, half in HANDS:
        a = math.radians(deg)
        ux, uy = math.sin(a), math.cos(a)
        u, v = x * ux + y * uy, x * uy - y * ux
        v = v + .0022 * perlin(np.stack([u * 34, u * 0 + deg, u * 0], 1)) + .0007 * perlin(np.stack([u * 190, u * 0 + deg, u * 0], 1))
        q = (u + .010) / (length + .010)
        w = half * np.clip(np.sin(np.clip(q, 0, 1) ** .72 * math.pi), 0, 1) ** .62 * (1 + .16 * perlin(np.stack([u * 60, np.sign(v), u * 0 + deg], 1))) + 1e-6
        o = step(1.0, .90, np.abs(v) / w) * (q > 0) * (q < 1)
        side = np.exp(-np.clip(np.abs(v) - w, 0, 1) / .0085) * (np.abs(v) > w * .90) * step(-.02, .12, q) * step(1.05, .85, q)
        opened = np.maximum(opened, o)
        lip = np.maximum(lip, side * np.where(v < 0, 1., .35) * w / half)
        deep = np.maximum(deep, o * (1 - (v / w) ** 2) * w / half)
        ridge_u = np.where(o > 0, v / w, ridge_u)
        along = np.where(o > 0, u, along)
    crust = 1 - opened

    # matter: slow bumps, wrinkles, blisters where the oven was strongest
    relief = .0030 * fbm(P * 15, 3) + .0010 * fbm(P * 60 + 5, 3, .5) + .00030 * fbm(P * 330 + 8, 3)
    tear = fbm(np.stack([along * 45, ridge_u * 3.4, along * 9], 1) + .35 * perlin(P * 90)[:, None], 4, .6)
    pores = fbm(P * 260, 3, .6)
    cells, tone = np.zeros(n), np.zeros(n)
    rng = np.random.default_rng(5)
    order = np.argsort(P[:, 0])
    PX = P[order, 0]
    pick = rng.choice(np.flatnonzero((top > .3) & (opened < .05)), 26000)
    crowd = perlin(P[pick] * 20 + 31)
    for i, c in zip(pick, crowd):
        if c < rng.uniform(-.25, .8):
            continue
        r = .0005 + .0021 * rng.random() ** 5
        near = order[np.searchsorted(PX, P[i, 0] - 1.3 * r):np.searchsorted(PX, P[i, 0] + 1.3 * r)]
        near = near[np.abs(P[near, 1] - P[i, 1]) < 1.3 * r]
        if len(near):
            q2 = ((P[near] - P[i]) ** 2).sum(1) / r ** 2 * (1 + .9 * perlin(P[near] * 380))
            up = np.sqrt(np.clip(1 - q2, 0, 1)) * r * .40
            m = up > cells[near]
            cells[near[m]], tone[near[m]] = up[m], np.clip(1.2 - q2[m], 0, 1) * rng.uniform(0, .8)
    h = relief * step(1.95, 1.5, turn) + cells * crust + .0062 * lip + opened * (.0022 * tear + .0007 * pores - .0050) + .0060 * deep
    P = P + N * h[:, None]
    P[:, 2] = np.maximum(P[:, 2], 0)

    # colour follows heat: darker on the shoulders and on the lips, pale where it opened late
    heat = fbm(P * 11 + 40, 4, .55) + .12
    c = np.tile(np.array([.250, .108, .038]), (n, 1))
    c = mixc(c, (.470, .240, .090), step(.12, -.45, heat))
    c = mixc(c, (.070, .027, .013), step(.02, .55, heat) * .62)
    c = mixc(c, (.38, .195, .085), step(.05, .7, fbm(P * 95 + 20, 4, .6)) * .35)
    c = mixc(c, (.075, .030, .014), step(.08, .7, fbm(P * 60 + 70, 4, .62)) * .30)
    c = mixc(c, (.46, .25, .115), tone * .40)
    c = mixc(c, (.52, .30, .13), step(1.45, 1.85, turn) * .75)
    c = mixc(c, (.050, .020, .009), np.clip(lip * 1.35 - .22, 0, 1) * .85)
    c = c ** 1.17
    dough = mixc(np.tile(np.array([.56, .315, .130]), (n, 1)), (.84, .66, .42), step(-.25, .40, tear))
    dough = mixc(dough, (.42, .19, .062), step(.55, .98, np.abs(ridge_u)) * .75)
    dough = mixc(dough, (.88, .73, .51), step(.30, .60, pores) * .35)
    c = mixc(c, dough, opened)

    # flour: a breath of it everywhere, and the stencil the baker laid on the loaf: twelve marks
    ang = np.degrees(np.arctan2(x, y)) % 360
    near_hour = np.abs((ang + 15) % 30 - 15) * math.pi / 180 * rr
    long = (np.abs((ang + 45) % 90 - 45) < 8)
    edge = .0009 * perlin(P * 260) + .0006 * perlin(P * 700)
    mark = step(.0009, -.0004, near_hour - np.where(long, .0036, .0024) + edge) * step(.0010, -.0004, np.abs(rr - .0925) - np.where(long, .0125, .0085) + edge)
    grains = step(-.30, .30, fbm(P * 1700 + 9, 2, .8))
    dust = np.clip(mark * (.55 + .45 * grains) * step(-.75, -.25, fbm(P * 60 + 12, 3)), 0, 1)
    veil = .30 * grains * step(-.25, .75, fbm(P * 13 + 80, 4, .6)) * step(.1, .6, rho)
    dust = np.clip(np.maximum(dust, veil) * crust * (1 - .5 * np.clip(cells / .0006, 0, 1)), 0, .93) * step(1.9, 1.5, turn)
    c = mixc(c, (.80, .755, .67), dust)
    shine = np.clip(.45 - .08 * step(.1, .6, heat) - .08 * tone + .46 * dust + .34 * opened, .28, .95)

    g = np.arange(nr * na).reshape(nr, na)
    quads = np.stack([g[:-1], g[1:], np.roll(g, -1, 1)[1:], np.roll(g, -1, 1)[:-1]], 2).reshape(-1, 4)
    me = bpy.data.meshes.new("loaf")
    me.vertices.add(n), me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(quads.size), me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(len(quads)), me.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    o = bpy.data.objects.new("loaf", me)
    bpy.context.collection.objects.link(o)
    k.paint_vertices(o, "crust", c), k.paint_vertices(o, "shine", np.column_stack([shine, dust, opened]))
    m = k.custom("crust")
    sep = m.node("SeparateColor")
    m.link(m.painted("shine"), sep.inputs[0])
    speck = m.noise(m.at(1300), 1, 4, .65)
    col = m.mix(m.math("MULTIPLY", m.ramp(speck, (.36, 1.), (.60, 0.)), m.math("MULTIPLY", .30, m.math("SUBTRACT", 1., sep.outputs[1]))), m.painted("crust"), (.055, .020, .009))
    # hair cracks: the crust cools faster than the crumb
    net, warp, wn = m.node("TexVoronoi", feature="DISTANCE_TO_EDGE", Scale=1.), m.node("VectorMath", operation="ADD"), m.node("TexNoise", Scale=1.2)
    m.link(m.at(150), wn.inputs["Vector"]), m.link(m.at(150), warp.inputs[0]), m.link(wn.outputs["Color"], warp.inputs[1]), m.link(warp.outputs[0], net.inputs["Vector"])
    lines = m.math("MULTIPLY", m.ramp(net.outputs["Distance"], (.0, 1.), (.045, 0.)), m.ramp(m.noise(m.at(38), 1, 3), (.46, 0.), (.62, 1.)))
    lines = m.math("MULTIPLY", lines, m.math("SUBTRACT", 1., m.math("MAXIMUM", sep.outputs[1], sep.outputs[2])))
    col = m.mix(m.math("MULTIPLY", lines, .45), col, (.030, .012, .007))
    m.set(Base_Color=col, Roughness=m.math("ADD", sep.outputs[0], m.math("MULTIPLY", m.math("SUBTRACT", speck, .5), .25)),
          Subsurface_Weight=m.math("MULTIPLY", sep.outputs[2], .35), Subsurface_Scale=.004)
    m.b.inputs["Subsurface Radius"].default_value = (1, .45, .2)
    m.bump(m.math("SUBTRACT", m.noise(m.at(1000), 1, 5, .68), m.math("MULTIPLY", lines, .6)), .6, .0007)
    me.materials.append(m.m)
    k.subject.append(o)
    return k.soft(o)


def build(k):
    bread = loaf(k)
    k.place(bread, 0, 0, .0012, turn=6)
    k.surface("oak", turn=64)
    towel = k.drape(.40, .62, k.cloth("#efe9dc", .0009, stripes=(BLUE, .018, .40, .155), relief=.14), relief=.0035, flat=(.20, .20), seed=2, n=520)
    k.place(towel, .01, -.02, .0006, turn=-14)
    towel.modifiers.new("t", "SOLIDIFY").thickness = .0011
    k.light(key_from="left")
    k.frame([bread], fill=.70, pitch=66, yaw=0, at=(.52, .40))
