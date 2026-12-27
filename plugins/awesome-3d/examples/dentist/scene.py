"""The dentist's little mirror, asleep. Metres. The cloth is simulated once and kept in cloth.npz; delete that file to simulate again."""
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector

MOVES = []
CM = .01
UP = 20.                       # the fabric is simulated 20 times larger: at centimetre size it does not fall properly
PRESS = 1.45
TILT = 24                      # how far the mirror's head leans
BLUE = (.078, .192, .372)      # corrected for this light, so that the picture shows #6f8fa8


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the cloth simulation, kept in cloth.npz
def _obj(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f])
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def _collide(o, thick=.012, friction=25):
    o.modifiers.new("c", "COLLISION")
    o.collision.thickness_outer, o.collision.thickness_inner, o.collision.cloth_friction = thick, .05, friction


def _run(o, frames, **st):
    m = o.modifiers.new("cloth", "CLOTH")
    s, c = m.settings, m.collision_settings
    for a, b in st.items():
        setattr(c if hasattr(c, a) else s, a, b)
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for i in range(1, frames + 1):
        bpy.context.scene.frame_set(i)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.empty(len(e.data.vertices) * 3, np.float32)
    e.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).copy()


def simulate(path):
    sc = bpy.context.scene
    floor = _obj("sim-floor", [(-6, -6, 0), (6, -6, 0), (6, 6, 0), (-6, 6, 0)], [(0, 1, 2, 3)])
    _collide(floor)
    rng = np.random.default_rng(4)
    # pillow: two faces sewn along the border, with pressure inside
    nx, ny, W, D = 64, 44, 9.4 * CM * UP, 6.6 * CM * UP
    idx, v = {}, []
    for side in (1, -1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                rim = i in (0, nx) or j in (0, ny)
                if rim and side == -1:
                    idx[side, i, j] = idx[1, i, j]
                    continue
                a, b = i / nx * 2 - 1, j / ny * 2 - 1
                z = .05 * (1 - a ** 4) * (1 - b ** 4) + (0 if rim else .004 * rng.normal())
                idx[side, i, j] = len(v)
                v.append((a * W / 2 * (1 - .035 * b * b), b * D / 2 * (1 - .05 * a * a), .10 + side * z))
    f = []
    for side in (1, -1):
        for j in range(ny):
            for i in range(nx):
                q = [idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]
                f.append(q if side == 1 else q[::-1])
    p = _obj("sim-pillow", v, f)
    pv = _run(p, 70, quality=8, mass=.03, tension_stiffness=22, compression_stiffness=22, shear_stiffness=6, bending_stiffness=.25, air_damping=3.,
              use_pressure=True, uniform_pressure_force=PRESS, distance_min=.012)
    bpy.data.objects.remove(p)
    pv[:, 1] += 4.6 * CM * UP
    np.savez(path, pillow=pv / UP, pillow_f=np.array(f))
    # the head of the mirror sinks into the pillow
    C = head(pv / UP)
    pv = dent(pv / UP, C) * UP
    pc = _obj("sim-pillow2", pv, f)
    _collide(pc)
    stick = handle_path(C)
    vv, ff = [], []
    for a, r in stick:
        for t in range(16):
            vv.append((a[0] * UP + math.cos(t * math.pi / 8) * r * UP, a[1] * UP, a[2] * UP + math.sin(t * math.pi / 8) * r * UP))
    for i in range(len(stick) - 1):
        for t in range(16):
            ff.append((i * 16 + t, i * 16 + (t + 1) % 16, (i + 1) * 16 + (t + 1) % 16, (i + 1) * 16 + t))
    st = _obj("sim-stick", vv, ff)
    _collide(st)
    # blanket: its upper edge starts already folded back
    nx, ny = 92, 150
    W, L, TOP, FOLD = 10.6 * CM * UP, 17.5 * CM * UP, 1.65 * CM * UP, 2.9 * CM * UP
    gap = .045
    v = []
    for j in range(ny + 1):
        s = j / ny * L                                     # length along the fabric, from the folded end
        for i in range(nx + 1):
            x = (i / nx - .5) * W
            if s < FOLD:
                y, z = TOP - (FOLD - s), gap * 2
            elif s < FOLD + math.pi * gap:
                a = (s - FOLD) / gap
                y, z = TOP + gap * math.sin(a), gap + gap * math.cos(a)
            else:
                y, z = TOP - (s - FOLD - math.pi * gap), 0.
            lift = .55 + .012 * math.sin(x * 3.1 + y * 1.7) + .008 * math.sin(x * 7.3 - y * 4.1)
            c, k = math.cos(math.radians(3)), math.sin(math.radians(3))
            v.append((x * c - y * k + .03, x * k + y * c, z + lift))
    f = [(q, q + 1, q + nx + 2, q + nx + 1) for j in range(ny) for i in range(nx) for q in [j * (nx + 1) + i]]
    b = _obj("sim-blanket", v, f)
    bv = _run(b, 60, quality=6, mass=.12, tension_stiffness=25, compression_stiffness=25, shear_stiffness=8, bending_stiffness=6., air_damping=2.,
              use_self_collision=True, self_distance_min=.009, distance_min=.010, collision_quality=2, self_friction=8)
    uv = np.array([((i / nx - .5) * W, j / ny * L) for j in range(ny + 1) for i in range(nx + 1)])
    np.savez(path, pillow=pv / UP, pillow_f=np.array(idxf(64, 44, idx)), blanket=bv / UP, blanket_f=np.array(f), blanket_uv=uv / UP, C=np.array(C))
    for o in (floor, pc, st, b):
        bpy.data.objects.remove(o)
    sc.frame_set(1)


def idxf(nx, ny, idx):
    f = []
    for side in (1, -1):
        for j in range(ny):
            for i in range(nx):
                q = [idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]
                f.append(q if side == 1 else q[::-1])
    return f


# ------------------------------------------------------------------ where the mirror lies
def head(pv):
    """Centre of the head: a little in front of the middle of the pillow, 2 mm deep."""
    near = np.hypot(pv[:, 0] - .001, pv[:, 1] - .043) < .010
    return (.001, .043, float(pv[near][:, 2].max()) + .0002)


def dent(pv, C):
    """Push the pillow below the back of the head, with a soft border."""
    t = math.radians(TILT)
    dx, dy = pv[:, 0] - C[0], pv[:, 1] - C[1]
    plane = C[2] + dy * math.tan(t) - .0021
    r = np.hypot(dx, dy / math.cos(t))
    near = 1 - smooth((r - .0125) / .012)
    top = pv[:, 2] > .006
    out = pv.copy()
    out[:, 2] = np.where(top, pv[:, 2] - np.maximum(0, pv[:, 2] - plane) * near, pv[:, 2])
    return out


def handle_path(C):
    """[(point, radius)] from the neck to the end of the handle, which touches the table."""
    t = math.radians(TILT)
    a = Vector(C) + Vector((0, -.0118 * math.cos(t), -.0118 * math.sin(t) - .0012))
    end = Vector((-.004, a.y - .150, .0033))
    d = end - a
    rs = [(0, .0008), (.04, .0009), (.075, .00105), (.095, .0019), (.105, .0021), (.125, .0021), (.135, .0027), (.16, .0029), (.5, .0029), (.8, .0029), (.985, .0029), (1., .0022)]
    return [((a + d * u + Vector((0, 0, .0012 * math.sin(min(1, u / .2) * math.pi)))), r) for u, r in rs]


# ------------------------------------------------------------------ materials
def linen(k, c, thread=.0005, stripe=None):
    """k.cloth(folded=True) with two extras: a stripe across the fabric at a chosen place, and a sewn hem."""
    m = k.custom("linen")
    if k.grey:
        return m.set(Roughness=m.vary(.8)).m
    w = []
    for ax in "XY":
        x = m.node("TexWave", bands_direction=ax)
        x.inputs["Scale"].default_value = .314 / thread / 2
        x.inputs["Distortion"].default_value, x.inputs["Detail Scale"].default_value = 1.3, 3.
        m.link(m.at(1., space="UV"), x.inputs["Vector"])
        w.append(x.outputs[1])
    h = m.math("MAXIMUM", *w)
    slub = m.math("ADD", m.math("MULTIPLY", m.noise(m.at((70, 1500, 1), space="UV"), 1, 3), .5), m.math("MULTIPLY", m.noise(m.at((1500, 70, 1), space="UV"), 1, 3), .5))
    dk = tuple(v * .80 for v in c)
    base = m.mix(m.ramp(slub, (.35, 0.), (.65, 1.)), dk, c)
    if stripe:
        s = m.node("SeparateXYZ")
        m.link(m.at(1., space="UV"), s.inputs[0])
        jit = m.math("MULTIPLY", m.math("SUBTRACT", slub, .5), thread * .9)
        for pos, width in stripe:
            off = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("ADD", s.outputs[1], jit), pos))
            on = m.ramp(m.math("DIVIDE", off, width), (.47, 1.), (.53, 0.))      # a soft edge, half a thread
            base = m.mix(on, base, m.mix(m.ramp(slub, (.35, 0.), (.65, 1.)), tuple(v * .88 for v in BLUE), BLUE))
    base = m.mix(m.math("MULTIPLY", m.math("SUBTRACT", 1, h), .30), base, m.mix(1., base, (.5, .5, .5), "MULTIPLY"))
    if stripe:                                            # the hem, 4 mm from the border
        seam = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("ABSOLUTE", s.outputs[0]), .0490))
        seam2 = m.math("ABSOLUTE", m.math("SUBTRACT", s.outputs[1], .0035))
        line = m.ramp(m.math("MULTIPLY", m.math("MINIMUM", seam, seam2), 1000), (.25, 1.), (.75, 0.))
        base = m.mix(m.math("MULTIPLY", line, .28), base, m.mix(1., base, (.45, .43, .40), "MULTIPLY"))
        h = m.math("SUBTRACT", h, m.math("MULTIPLY", line, 1.5))
    m.set(Base_Color=base, Roughness=m.vary(.9, .05), Sheen_Weight=.2)
    return m.bump(h, .22, thread * .5).m


def build(k):
    k.light(key_from="left")
    path = os.path.join(k.piece, "cloth.npz")
    if not os.path.exists(path):
        simulate(path)
    d = np.load(path)
    C = Vector(d["C"].tolist())

    # 1. the pillow: rest
    pv = d["pillow"]
    pillow = k.mesh("pillow", pv, [tuple(map(int, q)) for q in d["pillow_f"]], linen(k, (.80, .765, .70)), uv=[(p[0], p[1]) for p in pv.tolist()])
    pillow.modifiers.new("s", "SUBSURF").render_levels = 1

    # 2. the blanket: someone took care
    b = k.mesh("blanket", d["blanket"], [tuple(map(int, q)) for q in d["blanket_f"]],
               linen(k, (.70, .66, .59), .0007, stripe=[(.0085, .0065)]), uv=d["blanket_uv"].tolist())
    t = b.modifiers.new("t", "SOLIDIFY")
    t.thickness, t.offset = .0013, 0
    b.modifiers.new("s", "SUBSURF").render_levels = 1
    k.soft(b), k.soft(pillow)

    # 3. the mirror: the one who rests
    steel = k.metal((.80, .80, .79), .26)
    glass = k.metal((.93, .94, .94), .035, vary=.012)
    rim = k.lathe([(0, 0), (.0104, 0), (.0120, .0010), (.0120, .0024), (.0113, .0029), (.0109, .0025), (0, .0025)], steel, round=.0003, name="rim")
    face = k.lathe([(0, .0024), (.0108, .0024), (.0108, .0026), (0, .0026)], glass, round=0, name="face")
    k.soft(face)
    M = Matrix.Translation(C) @ Matrix.Rotation(math.radians(TILT), 4, "X") @ Matrix.Translation((0, 0, -.0014))
    for o in (rim, face):
        o.data.transform(M)
    hp = handle_path(C)
    neck = k.tube([tuple(p) for p, r in hp], [r for p, r in hp], steel, name="handle")
    k.group(pillow, b, rim, face, neck, name="bed")
    # a paler oak than the default, so that the dusty blue can breathe
    k.table(k.wood((.200, .125, .070), (.530, .410, .285), rough=.56), 3, 3, turn=64)
    k.frame([pillow, rim], fill=.66, pitch=60, yaw=-13, at=(.47, .44), f=32)

    # what the mirror sees: a bright window in panes. Without it, a dark room and a black hole
    bpy.context.view_layer.update()
    n = Vector((0, -math.sin(math.radians(TILT)), math.cos(math.radians(TILT))))
    see = (C - k.scene.camera.location).normalized()
    r = (see - 2 * see.dot(n) * n).normalized()
    far = C + r * .5
    side = r.cross(Vector((0, 1, 0))).normalized()
    up = side.cross(r).normalized()
    k.reflection([face, rim], C + r * 1.1, C, (1.6, 1.6), .55, (.93, .95, 1.))
    turn = Matrix((-side, up, r)).transposed().to_quaternion()   # an area light looks along -Z, back at the mirror
    # only a corner of the window enters; whole, small and centred it looked like a logo
    for a, b, w, h in ((-.034, .030, .052, .090), (.026, .030, .060, .090)):
        q = k.reflection([face, rim], far + side * a + up * b, C, (w, h), .0145, (1., .97, .92))
        q.rotation_mode, q.rotation_quaternion = "QUATERNION", turn
