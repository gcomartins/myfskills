"""kit: scene building blocks for Blender Cycles (4.2 or newer), used by scene.py as `k`.

Units are metres and real sizes: a cup is .09 tall, a phone .15. The camera looks along +Y, +Z is up, the floor is z=0.
Every mesh made here has its texture coordinates in metres too, so a material whose real width is known lands at the
right scale by itself. All colours are sRGB hex or linear (r, g, b) tuples.
"""
import json, math, os, random
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise as nz

Socket = bpy.types.NodeSocket


def lin(x):
    x = np.asarray(x, float)
    return np.where(x <= .04045, x / 12.92, ((np.maximum(x, 0) + .055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def colour(c):
    """'#rrggbb' or a linear (r, g, b) tuple -> linear tuple."""
    if isinstance(c, str):
        h = c.lstrip("#")
        return tuple(float(v) for v in lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))
    return tuple(float(v) for v in c[:3])


def shade(c, f):
    return tuple(min(1, v * f) for v in colour(c))


# ---------------------------------------------------------------- materials, node by node
class Mat:
    """Small wrapper for node materials. `vary` is on purpose the easiest path: a uniform roughness reads as plastic."""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED")
        s.o = next(n for n in s.t.nodes if n.type == "OUTPUT_MATERIAL")

    def node(s, kind, **k):
        x = s.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items():
            if hasattr(x, a):
                setattr(x, a, v)
            else:
                x.inputs[a.replace("_", " ")].default_value = v
        return x

    def link(s, a, b):
        s.t.links.new(a, b)

    def put(s, sock, v):
        v = colour(v) if isinstance(v, str) and v.startswith("#") else v
        if isinstance(v, Socket):
            s.link(v, sock)
        else:
            sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and len(sock.default_value) == 4 else v

    def set(s, **k):
        for a, v in k.items():
            s.put(s.b.inputs[a.replace("_", " ")], v)
        return s

    def math(s, op, a, b=0., c=None):
        x = s.node("Math", operation=op)
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            s.put(x.inputs[i], v)
        return x.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        x = s.node("Mix", data_type="RGBA", blend_type=mode)
        s.put(x.inputs[0], f), s.put(x.inputs[6], a), s.put(x.inputs[7], b)
        return x.outputs[2]

    def ramp(s, f, *stops):
        x = s.node("ValToRGB")
        e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for i, (p, c) in enumerate(stops):
            e[i].position, e[i].color = p, (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        s.link(f, x.inputs[0])
        return x.outputs[0]

    def at(s, scale=1., rot=(0, 0, 0), space="Object"):
        """Position on the object in metres, scaled: at(100) repeats every centimetre."""
        c, m = s.node("TexCoord"), s.node("Mapping")
        m.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        m.inputs["Rotation"].default_value = rot
        s.link(c.outputs[space], m.inputs[0])
        return m.outputs[0]

    def noise(s, where, scale=1., detail=4, rough=.5, warp=0.):
        x = s.node("TexNoise")
        for a, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", warp)):
            x.inputs[a].default_value = v
        s.link(where, x.inputs["Vector"])
        return x.outputs[0]

    def vary(s, base, amount=.08, scale=60., detail=5):
        """A roughness that is never flat: base plus or minus amount, in patches of about 1/scale metres."""
        n = s.noise(s.at(scale), 1, detail, .6)
        return s.math("ADD", base - amount, s.math("MULTIPLY", n, amount * 2))

    def painted(s, name):
        """Colour or value painted per vertex with k.paint_vertices, for shapes where matter follows form."""
        x = s.node("VertexColor")
        x.layer_name = name
        return x.outputs[0]

    def bump(s, height, strength=.3, depth=.0005, normal=None):
        x = s.node("Bump")
        x.inputs["Strength"].default_value, x.inputs["Distance"].default_value = strength, depth
        s.link(height, x.inputs["Height"])
        if normal:
            s.link(normal, x.inputs["Normal"])
        s.link(x.outputs[0], s.b.inputs["Normal"])
        return s


class Kit:
    def __init__(self, settings, piece, library, quality="draft", variant=None, clay=False):
        self.grey = clay  # True while rendering the grey model: skip haze, glow and other things that are only light
        self.s, self.piece, self.library, self.quality, self.variant = settings, piece, library, quality, variant
        self.catalog = json.load(open(os.path.join(library, "catalog.json"))) if os.path.exists(os.path.join(library, "catalog.json")) else {}
        self.scene = bpy.context.scene
        self.rng = random.Random(7)
        self.subject, self.notes, self.hidden, self.allowed, self.lights = [], [], set(), set(), []
        self._lit, self._floor = None, 0.

    # ------------------------------------------------------------ materials
    def material(self, name, width=None, turn=0, tint=None, rough=0., normal=1., height=0., coat=0.):
        """A library material at its real size.

        width   real width of the picture in metres; only needed when the source did not measure it
        turn    degrees; line the grain up with the long side of the part
        tint    colour that replaces the hue and keeps the drawing
        rough   added to the roughness map; height: metres of real relief (the mesh must be dense)
        """
        if name not in self.catalog:
            raise SystemExit(f"r3d: {name!r} is not in the library. Get it with `search` and `get`, or use a procedural one: "
                             "metal, wood, stone, cloth, paper, glaze, plastic, rubber, glass, resin.")
        e = self.catalog[name]
        w = width or e.get("width_m")
        if not w:
            raise SystemExit(f"r3d: the source of {name!r} gives no real width. Judge it against something known (a pore, a thread, "
                             "a grain line) and pass width= in metres.")
        m = Mat(name)
        uv, mp = m.node("UVMap"), m.node("Mapping")
        mp.inputs["Scale"].default_value = (1 / w, 1 / w, 1)
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
        m.link(uv.outputs[0], mp.inputs[0])

        def img(kind):
            x = m.node("TexImage", interpolation="Cubic")
            x.image = bpy.data.images.load(os.path.abspath(os.path.join(self.library, name, e["maps"][kind])), check_existing=True)
            x.image.colorspace_settings.name = "sRGB" if kind in ("color", "emission") else "Non-Color"
            m.link(mp.outputs[0], x.inputs[0])
            return x.outputs[0]

        maps = e["maps"]
        col = img("color")
        if tint:
            bw = m.node("RGBToBW")
            m.link(col, bw.inputs[0])
            col = m.mix(1., colour(tint), m.ramp(bw.outputs[0], (0., .25), (.6, 1.)), "MULTIPLY")
        m.set(Base_Color=col)
        r = img("roughness") if "roughness" in maps else m.vary(.5)
        m.set(Roughness=m.math("MINIMUM", 1., m.math("MAXIMUM", .02, m.math("ADD", r, rough))), Coat_Weight=coat)
        if "metalness" in maps:
            m.set(Metallic=img("metalness"))
        if "opacity" in maps:
            m.set(Alpha=img("opacity"))
        if "normal" in maps:
            n = m.node("NormalMap")
            n.inputs["Strength"].default_value = normal
            m.link(img("normal"), n.inputs["Color"])
            m.link(n.outputs[0], m.b.inputs["Normal"])
        if height and "height" in maps:
            d = m.node("Displacement")
            d.inputs["Scale"].default_value, d.inputs["Midlevel"].default_value = height, .5
            m.link(img("height"), d.inputs["Height"])
            m.link(d.outputs[0], m.o.inputs["Displacement"])
            m.m.displacement_method = "BOTH"
        return m.m

    def metal(self, c=(.83, .83, .82), rough=.28, brushed=None, vary=.05, worn=0.):
        """brushed: 'x', 'y' or 'z', the direction of the brush lines. worn 0..1: dark where hands don't reach, clean on the edges."""
        m = Mat("metal").set(Base_Color=colour(c), Metallic=1.)
        if worn:
            ao = m.node("AmbientOcclusion", samples=6, Distance=.012)
            hollow = m.ramp(ao.outputs["AO"], (.45, 1.), (.97, 0.))
            cloud = m.ramp(m.noise(m.at(38), 1, 8, .65, .5), (.44, 0.), (.66, 1.))
            spots = m.ramp(m.noise(m.at(420), 1, 4, .6), (.60, 0.), (.68, 1.))
            age = m.math("ADD", m.math("MULTIPLY", hollow, .85), m.math("ADD", m.math("MULTIPLY", cloud, .65), m.math("MULTIPLY", spots, .4)))
            age = m.math("MULTIPLY", m.math("MINIMUM", 1., age), worn)
            m.set(Base_Color=m.mix(age, colour(c), shade(c, .10)), Roughness=m.math("ADD", m.vary(rough, vary, 70), m.math("MULTIPLY", age, .3)))
            if brushed:
                m.bump(m.noise(m.at(tuple(8. if a == brushed else 900. for a in "xyz")), 1, 3), .08, .0001)
        elif brushed:
            fine = tuple(8. if a == brushed else 900. for a in "xyz")
            m.set(Roughness=m.math("ADD", rough - vary, m.math("MULTIPLY", m.noise(m.at(fine), 1, 5, .6), vary * 2)), Anisotropic=.6)
            m.bump(m.noise(m.at(fine), 1, 3), .06, .0001)
        else:
            m.set(Roughness=m.vary(rough, vary, 45))
        return m.m

    def wood(self, dark=(.20, .10, .045), light=(.50, .31, .17), along="y", rough=.45, gloss=0.):
        m = Mat("wood")
        i = "xyz".index(along)
        def at(a, l): return m.at(tuple(l if j == i else a for j in range(3)))
        f = m.math("ADD", m.math("MULTIPLY", m.noise(at(24, 2.4), 1, 8, .62, .6), .65), m.math("MULTIPLY", m.noise(at(260, 11), 1, 6, .7), .35))
        mid = tuple((a + b) / 2 for a, b in zip(colour(dark), colour(light)))
        pores = m.ramp(m.noise(at(1500, 45), 1, 3, .6), (.34, 0.), (.43, 1.))
        c = m.mix(m.math("MULTIPLY", m.math("SUBTRACT", 1, pores), .5), m.ramp(f, (.3, colour(dark)), (.5, mid), (.7, colour(light))), shade(dark, .7))
        m.set(Base_Color=c, Roughness=m.math("ADD", rough - .08, m.math("MULTIPLY", f, .16)), Coat_Weight=gloss, Coat_Roughness=.12)
        return m.bump(pores, .25, .0002).m

    def stone(self, base=(.76, .75, .73), vein=(.34, .34, .35), rough=.18, scale=1., veins=.7):
        m = Mat("stone")
        def lines(freq, detail, warp, w, off):
            n = m.noise(m.at(freq * scale), 1, detail, .6, warp)
            return m.ramp(m.math("ABSOLUTE", m.math("SUBTRACT", n, off)), (0, 1.), (w * .25, .35), (w, 0.))
        c = m.mix(m.ramp(m.noise(m.at(4 * scale), 1, 8, .6), (.35, 0.), (.7, 1.)), colour(base), shade(base, .86))
        c = m.mix(m.math("MULTIPLY", lines(3.4, 9, 1.6, .08, .5), veins), c, colour(vein))
        c = m.mix(m.math("MULTIPLY", lines(12, 8, 1.2, .03, .52), veins * .6), c, colour(vein))
        return m.set(Base_Color=c, Roughness=m.vary(rough, .06, 30)).m

    def cloth(self, c=(.80, .765, .70), thread=.0006, rough=.92, stripes=None, relief=.25, folded=False):
        """Plain weave. thread is the width of one thread in metres: linen .0006, canvas .0010.

        stripes: (colour, width, distance from one stripe to the next, where the first one is) in metres, running along Y. More relief than .3
        gives a moire pattern under low sun. folded: the weave follows the texture coordinates of the mesh (metres along the fabric)
        and not its position, for blankets, bags and clothes, so that threads don't stretch in the folds.
        """
        m = Mat("cloth")
        at = lambda q: m.at(q, space="UV" if folded else "Object")
        waves = []
        for ax in "XY":
            w = m.node("TexWave", bands_direction=ax)
            w.inputs["Scale"].default_value = .314 / thread / 2
            w.inputs["Distortion"].default_value, w.inputs["Detail Scale"].default_value = 1.2, 3.
            m.link(at(1.), w.inputs["Vector"])
            waves.append(w.outputs[1])
        h = m.math("MAXIMUM", *waves)
        t = m.math("ADD", m.math("MULTIPLY", m.noise(at((60, 1400, 60)), 1, 3), .5), m.math("MULTIPLY", m.noise(at((1400, 60, 60)), 1, 3), .5))
        col = m.mix(m.ramp(t, (.35, 0.), (.65, 1.)), shade(c, .80), colour(c))
        col = m.mix(m.math("MULTIPLY", m.math("SUBTRACT", 1, h), .4), col, shade(c, .5))
        if stripes:
            x = m.node("SeparateXYZ")
            m.link(at(1.), x.inputs[0])
            d = m.math("ABSOLUTE", m.math("SUBTRACT", m.math("PINGPONG", m.math("SUBTRACT", x.outputs[0], stripes[3] if len(stripes) > 3 else 0.), stripes[2] / 2), 0.))
            edge = m.math("ADD", stripes[1] / 2, m.math("MULTIPLY", m.math("SUBTRACT", t, .5), thread * 3))
            col = m.mix(m.math("LESS_THAN", d, edge), col, m.mix(1., colour(stripes[0]), m.mix(.5, (1., 1., 1.), m.ramp(h, (0., .55), (1., 1.))), "MULTIPLY"))
        return m.set(Base_Color=col, Roughness=m.vary(rough, .04), Sheen_Weight=.25).bump(h, relief, thread * .5).m

    def paper(self, c=(.86, .84, .79), rough=.86, image=None):
        """image: a picture to print on it; it fills the 0..1 texture space of a `sheet`."""
        m = Mat("paper")
        col = colour(c)
        if image:
            x = m.node("TexImage", interpolation="Cubic", extension="EXTEND")
            x.image = bpy.data.images.load(os.path.abspath(os.path.join(self.piece, image)), check_existing=True)
            u = m.node("UVMap")
            u.uv_map = "PRINT"
            m.link(u.outputs[0], x.inputs[0])
            col = m.mix(1., x.outputs[0], col, "MULTIPLY")
        return m.set(Base_Color=col, Roughness=m.vary(rough, .05)).bump(m.noise(m.at((900, 2600, 900)), 1, 5, .7), .12, .0002).m

    def glaze(self, c=(.75, .73, .69), rough=.14, pooled=.12):
        """Glazed ceramic: a hard clear coat over a body whose tone is slightly uneven."""
        m = Mat("glaze")
        n = m.noise(m.at(26), 1, 4, .55, .5)
        m.set(Base_Color=m.mix(n, shade(c, 1 - pooled), shade(c, 1 + pooled * .4)), Roughness=m.vary(.42, .08), Coat_Weight=1., Coat_Roughness=m.vary(rough, .06, 90),
              Subsurface_Weight=.08, Subsurface_Scale=.002)
        return m.bump(m.noise(m.at(70), 1, 2), .08, .0004).m

    def clay(self, c=(.55, .28, .17), rough=.88):
        m = Mat("clay")
        n = m.noise(m.at(380), 1, 6, .7)
        return m.set(Base_Color=m.mix(n, shade(c, .8), colour(c)), Roughness=m.vary(rough, .06)).bump(n, .35, .0003).m

    def plastic(self, c, rough=.38, coat=0.):
        return self._plain("plastic", c, rough, .06, coat)

    def paint(self, c, rough=.3):
        return self._plain("paint", c, rough, .05, .6)

    def rubber(self, c=(.02, .02, .021), rough=.72):
        return self._plain("rubber", c, rough, .06, 0.)

    def _plain(self, name, c, rough, vary, coat):
        m = Mat(name).set(Base_Color=colour(c), Roughness=0., Coat_Weight=coat, Coat_Roughness=.08)
        m.set(Roughness=m.vary(rough, vary, 55))
        return m.bump(m.noise(m.at(2600), 1, 2), .05, .0001).m

    def glass(self, c=(.98, .99, .985), rough=.02, ior=1.48):
        """Only on closed shapes with real thickness, and with something behind to bend."""
        m = Mat("glass").set(Base_Color=colour(c), IOR=ior, Transmission_Weight=1.)
        m.set(Roughness=m.vary(rough + .015, .015, 25))
        return self._lets_light_through(m, c).m

    @staticmethod
    def _lets_light_through(m, c):
        """Shadows of see-through things must be light. Without this Cycles draws them black, and so is the floor seen through them."""
        lp, tr, mx = m.node("LightPath"), m.node("BsdfTransparent"), m.node("MixShader")
        tr.inputs[0].default_value = (*shade(c, .92), 1)
        m.link(m.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), mx.inputs[0])
        m.link(m.b.outputs[0], mx.inputs[1]), m.link(tr.outputs[0], mx.inputs[2]), m.link(mx.outputs[0], m.o.inputs["Surface"])
        return m

    def resin(self, c, depth=.02, rough=.05, cloud=.0, ior=1.5):
        """Tinted see-through solid or liquid. depth: metres of it that light must cross to become colour c; smaller is darker.

        cloud 0..1 adds swirls of pigment.
        """
        m = Mat("resin").set(Base_Color=(1., 1., 1.), IOR=ior, Transmission_Weight=1.)
        m.set(Roughness=m.vary(rough, min(.03, rough * .6), 40))
        need = [-math.log(max(v, .003)) / depth for v in colour(c)]  # how much each colour is absorbed, per metre
        top = max(need)
        if cloud:
            n = m.ramp(m.noise(m.at(95), 1, 6, .62, 2.2), (.42, 0.), (.72, 1.))
            sc = m.node("VolumeScatter")
            sc.inputs["Color"].default_value = (*colour(c), 1)
            m.link(m.math("MULTIPLY", n, cloud * 9 / depth), sc.inputs["Density"])
        ab = m.node("VolumeAbsorption")
        ab.inputs["Color"].default_value = (*(1 - v / top for v in need), 1)
        ab.inputs["Density"].default_value = top
        out = ab.outputs[0]
        if cloud:
            add = m.node("AddShader")
            m.link(ab.outputs[0], add.inputs[0]), m.link(sc.outputs[0], add.inputs[1])
            out = add.outputs[0]
        m.link(out, m.o.inputs["Volume"])
        return self._lets_light_through(m, (.98, .98, .98)).m  # the volume already tints it

    def glow(self, c, power=3.):
        m = Mat("glow").set(Base_Color=(0., 0., 0.), Emission_Color=colour(c), Emission_Strength=power, Roughness=.5)
        return m.m

    def custom(self, name="custom"):
        """A Mat to build a material by hand; use its .m on the object."""
        return Mat(name)

    # ------------------------------------------------------------ shapes
    def mesh(self, name, verts, faces, mat=None, smooth=True, uv=None, subject=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        if mat:
            me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = smooth
        if uv is None:
            self.uv_metres(ob)
        else:
            l = me.uv_layers.new(name="METRES")
            for p in me.polygons:
                for li, vi in zip(p.loop_indices, p.vertices):
                    l.data[li].uv = uv[vi]
        if subject:
            self.subject.append(ob)
        return ob

    def paint_vertices(self, ob, name, values):
        """Store one value or (r, g, b) per vertex; read it in a material with m.painted(name)."""
        v = np.asarray(values, np.float32)
        v = np.repeat(v[:, None], 3, 1) if v.ndim == 1 else v
        a = ob.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.hstack([v, np.ones((len(v), 1), np.float32)]).ravel())
        return ob

    def uv_metres(self, ob):
        """Box projection where one unit is one metre. Use it on imported models before giving them library materials."""
        me = ob.data
        l = me.uv_layers.get("METRES") or me.uv_layers.new(name="METRES")
        l.active = l.active_render = True
        sx, sy, sz = ob.matrix_world.to_scale()
        for p in me.polygons:
            n = p.normal
            a = max(range(3), key=lambda i: abs(n[i]))
            for li, vi in zip(p.loop_indices, p.vertices):
                x, y, z = me.vertices[vi].co
                x, y, z = x * sx, y * sy, z * sz
                l.data[li].uv = ((y, z), (x, z), (x, y))[a]
        return ob

    @staticmethod
    def outline(w, h, r, n=14, soft=2.5):
        """Rounded rectangle with a continuous curve (soft 2 is a plain arc; 2.5 is what industrial products use)."""
        r = min(r, w / 2, h / 2)
        out = []
        for qx, qy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(n + 1):
                a = math.radians(90 * i / n)
                c, s = max(0, math.cos(a)) ** (2 / soft), max(0, math.sin(a)) ** (2 / soft)
                if a0 in (90, 270):
                    c, s = s, c
                out.append((qx * (w / 2 - r + r * c), qy * (h / 2 - r + r * s)))
        return out

    def loft(self, name, rings, mat, caps=(True, True), subject=True):
        """Skin over rings of points with the same count, from bottom to top."""
        v, f, n = [p for r in rings for p in r], [], len(rings[0])
        for i in range(len(rings) - 1):
            for j in range(n):
                q = (j + 1) % n
                f.append((i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j))
        if caps[0]:
            f.append(tuple(range(n))[::-1])
        if caps[1]:
            f.append(tuple((len(rings) - 1) * n + j for j in range(n)))
        return self.mesh(name, v, f, mat, subject=subject)

    def slab(self, w, d, h, mat, corner=.004, edge=.0008, name="slab", subject=True, steps=6):
        """Plate, box, tile, phone body: w by d seen from above, h tall, bottom on z=0. edge is the chamfer that catches light."""
        edge = min(edge, h / 2 - 1e-6, w / 2 - 1e-6, d / 2 - 1e-6)
        corner = max(corner, edge * 1.02)
        ring = lambda inset, z: [(x, y, z) for x, y in self.outline(w - 2 * inset, d - 2 * inset, corner - inset)]
        arc = [(edge * (1 - math.sin(a)), edge * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, steps + 1)]
        o = self.loft(name, [ring(i, z) for i, z in arc] + [ring(i, h - z) for i, z in arc[::-1]], mat, subject=subject)
        o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = False
        return o

    @staticmethod
    def rounded(profile, r, n=5):
        """Round the corners of an open profile [(radius, z), ...] by r metres."""
        P = [Vector(p) for p in profile]
        out = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            u, v = a - b, c - b
            if u.length < 1e-9 or v.length < 1e-9 or u.angle(v) > math.radians(168):
                out.append(b)
                continue
            q = min(r, u.length * .45, v.length * .45)
            s, e = b + u.normalized() * q, b + v.normalized() * q
            out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n + 1)]
        return [tuple(p) for p in out + [P[-1]]]

    def lathe(self, profile, mat, round=.001, seg=160, name="lathe", wobble=0., subject=True, steps=6):
        """Turn a profile [(radius, z), ...] around Z: cups, bottles, knobs. Go up the outside, then down the inside.

        wobble: metres of handmade unevenness. steps: how finely corners are rounded; 9 for very sharp ones, such as prisms.
        """
        pr = self.rounded(profile, round, steps) if round else profile
        R = max(p[0] for p in pr)
        v, uv, arc = [], [], 0.
        for i, (r, z) in enumerate(pr):
            arc += math.dist(pr[i - 1], (r, z)) if i else 0
            for j in range(seg + 1):
                a = 2 * math.pi * j / seg
                q = r + (wobble * nz.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, z * 22))) if wobble and r > .1 * R else 0)
                v.append((q * math.cos(a), q * math.sin(a), z))
                uv.append((a * R, arc))
        n = seg + 1
        f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(pr) - 1) for j in range(seg)]
        o = self.mesh(name, v, f, mat, uv=uv, subject=subject)
        w = o.modifiers.new("w", "WELD")
        w.merge_threshold = 1e-7
        o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = False  # flat faces stay flat, which glass needs to bend light properly
        return o

    def solid(self, verts, faces, mat, edge=.0006, seg=4, name="solid", subject=True):
        """Any flat-sided solid, with its edges rounded by `edge`."""
        o = self.mesh(name, verts, faces, mat, smooth=False, subject=subject)
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method, b.harden_normals = edge, seg, "ANGLE", False
        for p in o.data.polygons:
            p.use_smooth = True
        o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = False
        return o

    def tube(self, points, radius, mat, name="tube", closed=False, subject=True):
        """Round bar or cable along points; radius can be a number or one per point."""
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u, c.use_fill_caps = "3D", 1., 8, 16, True
        sp = c.splines.new("BEZIER")
        sp.bezier_points.add(len(points) - 1)
        rs = radius if isinstance(radius, (list, tuple)) else [radius] * len(points)
        for b, p, r in zip(sp.bezier_points, points, rs):
            b.co, b.radius = p, r
            b.handle_left_type = b.handle_right_type = "AUTO"
        sp.use_cyclic_u = closed
        return self._as_mesh(name, c, mat, subject)

    def text(self, words, size, mat, depth=.002, edge=.0003, font=None, name="text", subject=True):
        """Solid letters lying on the floor, facing up. size is the height of a capital letter in metres."""
        c = bpy.data.curves.new(name, "FONT")
        c.body, c.align_x, c.align_y, c.size = words, "CENTER", "CENTER", size / .7
        c.extrude, c.bevel_depth, c.bevel_resolution, c.resolution_u = max(0, depth / 2 - edge), edge, 3, 10
        c.offset = -edge
        if font:
            c.font = bpy.data.fonts.load(os.path.abspath(os.path.join(self.piece, font)))
        o = self._as_mesh(name, c, mat, subject)
        o.location.z = depth / 2
        return o

    def _as_mesh(self, name, curve, mat, subject):
        tmp = bpy.data.objects.new(name, curve)
        bpy.context.collection.objects.link(tmp)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        me.materials.clear()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = True
        o.modifiers.new("n", "WEIGHTED_NORMAL").keep_sharp = False
        self.uv_metres(o)
        if subject:
            self.subject.append(o)
        return o

    def lump(self, size, mat, rough=.09, fine=.02, seed=1, flat=.45, detail=7, crack=0., name="lump", subject=True):
        """Organic body (bread, stone, soap, fruit) from a sphere: size is (x, y, z) in metres; flat 0..1 is how much base it has."""
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail if self.quality != "preview" else min(detail, 6), radius=1)
        o = bpy.context.object
        o.name, me = name, o.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        g = np.empty(len(co))
        for i, c in enumerate(co):
            p = Vector(c) + Vector((seed * 7.3, seed * 3.1, seed))
            g[i] = 1 + rough * nz.noise(p * 1.3) + fine * nz.fractal(p * 4.5, 1., 2., 5) - crack * max(0, .09 - abs(nz.noise(p * 3.1))) / .09 * (c[2] > -.2)
        co = co * g[:, None]
        lo = -1 + flat
        co[:, 2] = np.where(co[:, 2] < lo, lo + (co[:, 2] - lo) * .12, co[:, 2])
        co = co / (co.max(0) - co.min(0)) * np.array(size, np.float32)
        co[:, 2] -= co[:, 2].min()
        me.vertices.foreach_set("co", co.ravel().astype(np.float32))
        me.update()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        self.uv_metres(o)
        if subject:
            self.subject.append(o)
        return o

    def sheet(self, w, d, mat, wave=.0015, curl=1.2, thick=.0002, folds=(), seed=1, name="sheet", subject=True, n=90):
        """Paper, card or label lying down. folds: [('u' or 'v', position 0..1, height in metres)]."""
        ny = max(2, int(n * d / w))
        v, uv, pr = [], [], []
        for j in range(ny + 1):
            for i in range(n + 1):
                a, b = i / n, j / ny
                z = wave * (1 + nz.noise(Vector((a * 2.2 + seed, b * 2.2, seed))))
                for ax, pos, hgt in folds:
                    z += hgt * max(0, 1 - abs((a if ax == "u" else b) - pos) * 5)
                e = min(a, 1 - a, b, 1 - b)
                z += wave * curl * max(0, .12 - e) / .12 * (.5 + .5 * nz.noise(Vector((a * 3, b * 3, seed + 5))))
                v.append(((a - .5) * w, (b - .5) * d, z + thick)), uv.append((a * w, b * d)), pr.append((a, b))
        f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(ny) for i in range(n)]
        o = self.mesh(name, v, f, mat, uv=uv, subject=subject)
        l = o.data.uv_layers.new(name="PRINT")
        for p in o.data.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                l.data[li].uv = pr[vi]
        o.data.uv_layers["METRES"].active_render = True
        s = o.modifiers.new("t", "SOLIDIFY")
        s.thickness, s.offset = thick, 0
        return self.soft(o)

    def drape(self, w, d, mat, relief=.012, flat=None, seed=3, name="cloth", n=None, floor=0.):
        """Tablecloth or backdrop fabric with soft folds. flat=(w, d) keeps the middle flat, where the object stands."""
        n = n or (200 if self.quality == "preview" else 420)
        v = []
        for j in range(n + 1):
            for i in range(n + 1):
                x, y = (i / n - .5) * w, (j / n - .5) * d
                p = Vector((x * 4.2 + seed, y * 3.1 + x * 1.5, seed))
                a = nz.noise(p + Vector((nz.noise(p * 1.4), nz.noise(p * 1.4 + Vector((5, 2, 1))), 0)) * .9)
                z = max(0, 1 - abs(a) * 2.2) ** 3 * relief * 1.6 + relief * (.5 + .5 * nz.noise(p * .6)) + relief * .12 * nz.noise(p * 4)
                if flat:
                    t = max(0, min(1, max(abs(x) - flat[0] / 2, abs(y) - flat[1] / 2) / .06))
                    z *= t * t * (3 - 2 * t)
                v.append((x, y, floor + z))
        f = [(q, q + 1, q + n + 2, q + n + 1) for j in range(n) for i in range(n) for q in [j * (n + 1) + i]]
        self._floor = -.003  # the studio floor goes just below the cloth: two surfaces at the same height turn black
        return self.soft(self.mesh(name, v, f, mat, uv=[(p[0], p[1]) for p in v], subject=False))

    def model(self, name_or_path, height=None, mat=None, name=None):
        """A model from the library or a .glb/.gltf file, standing on the floor, scaled so that it is `height` metres tall."""
        e = self.catalog.get(name_or_path)
        path = os.path.join(self.library, name_or_path, e["maps"]["model"]) if e else os.path.join(self.piece, name_or_path)
        old = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
        new = [o for o in bpy.data.objects if o not in old]
        root = bpy.data.objects.new(name or name_or_path, None)
        bpy.context.collection.objects.link(root)
        bpy.context.view_layer.update()
        for o in new:
            if o.parent is None:
                o.parent = root
        lo, hi = self.box(new)
        f = height / (hi.z - lo.z) if height else 1
        root.scale = (f, f, f)
        root.location = (-(lo.x + hi.x) / 2 * f, -(lo.y + hi.y) / 2 * f, -lo.z * f)
        bpy.context.view_layer.update()
        for o in new:
            if o.type == "MESH":
                self.subject.append(o)
                if mat:
                    o.data.materials.clear(), o.data.materials.append(mat), self.uv_metres(o)
        return root

    def cut(self, ob, tool, keep_material=None):
        """Carve tool out of ob (engraving, slots, holes) and remove the tool. keep_material paints the inside of the cut."""
        if keep_material:
            ob.data.materials.append(keep_material)
            tool.data.materials.clear(), tool.data.materials.append(keep_material)
        b = ob.modifiers.new("cut", "BOOLEAN")
        b.operation, b.object, b.solver = "DIFFERENCE", tool, "EXACT"
        if hasattr(b, "material_mode"):
            b.material_mode = "TRANSFER" if keep_material else "INDEX"
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        ob.modifiers.clear()
        ob.data = me
        if tool in self.subject:
            self.subject.remove(tool)
        bpy.data.objects.remove(tool)
        me.set_sharp_from_angle(angle=math.radians(35))  # otherwise the light smears across the cut
        self.uv_metres(ob)
        return self.soft(ob)

    def group(self, *obs, name="group"):
        e = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(e)
        for o in obs:
            o.parent = e
        return e

    def place(self, ob, x=0., y=0., z=None, turn=None, tilt=None):
        """Move an object; angles in degrees. Without z it keeps its height."""
        ob.location = (x, y, ob.location.z if z is None else z)
        if turn is not None or tilt is not None:
            tx, ty = tilt or (0, 0)
            ob.rotation_euler = (math.radians(tx), math.radians(ty), math.radians(turn or 0))
        return ob

    def rest(self, ob, on=0.):
        """Lower or raise the object until its lowest point touches height `on`. Call it after any tilt."""
        bpy.context.view_layer.update()
        ob.location.z += on - self.box([ob])[0].z
        bpy.context.view_layer.update()
        return ob

    def soft(self, ob):
        """This object may have thin or sharp borders on purpose (paper, cloth, a cut); the check will not complain."""
        self.allowed.add(ob.name)
        return ob

    def box(self, obs=None):
        """Lowest and highest corner of the given objects, children and modifiers included."""
        dg, pts, todo = bpy.context.evaluated_depsgraph_get(), [], list(obs or self.subject)
        while todo:
            o = todo.pop()
            todo += list(o.children)
            if o.type == "MESH":
                e = o.evaluated_get(dg)
                co = np.empty(len(e.data.vertices) * 3, np.float32)
                e.data.vertices.foreach_get("co", co)
                m = np.array(e.matrix_world)
                pts.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        if not pts:
            raise SystemExit("r3d: there is no object to measure; build the subject before the light and the camera.")
        P = np.concatenate(pts)
        return Vector(P.min(0).tolist()), Vector(P.max(0).tolist())

    # ------------------------------------------------------------ light
    def area(self, at, to, size, watts, c=(1, 1, 1), spread=None, seen=False):
        d = bpy.data.lights.new("area", "AREA")
        d.shape, d.size, d.size_y, d.energy, d.color = "RECTANGLE", size[0], size[1], watts, colour(c)
        if spread:
            d.spread = math.radians(spread)
        o = bpy.data.objects.new("area", d)
        o.location = at
        o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = seen
        bpy.context.collection.objects.link(o)
        self.lights.append(o)
        return o

    def reflection(self, objects, at, to, size, watts, c=(1, 1, 1)):
        """A window or a light strip that only these objects see, and only as a reflection. Glossy things look dull without one."""
        o = self.area(at, to, size, watts, c)
        o.visible_diffuse = False
        self._only(o, objects)
        self.lights.remove(o)
        return o

    def mirror_window(self, ob, up=(0, 0, 1), distance=.6, size=(.25, .35), watts=.55, c=(1, .98, .95), slide=(.3, .2)):
        """What a flat shiny face shows. Call it after the camera: it hangs a soft window exactly where the camera sees it in that face.

        up: the way the face looks, in world axes. slide: how far off centre the window sits, so that only part of it enters. A small
        window with a cross, centred, looks like a famous logo.
        """
        bpy.context.view_layer.update()
        lo, hi = self.box([ob])
        at, n = (lo + hi) / 2, Vector(up).normalized()
        see = (at - self.scene.camera.location).normalized()
        r = (see - 2 * see.dot(n) * n).normalized()
        side = r.cross(Vector((0, 0, 1)) if abs(r.z) < .95 else Vector((0, 1, 0))).normalized()
        return self.reflection([ob], at + r * distance + side * size[0] * slide[0] + side.cross(r) * size[1] * slide[1], at, size, watts, c)

    @staticmethod
    def _only(light, receivers=None, blockers=None):
        for obs, attr in ((receivers, "receiver_collection"), (blockers, "blocker_collection")):
            if obs is not None:
                c = bpy.data.collections.new(attr)
                for x in obs:
                    c.objects.link(x)
                setattr(light.light_linking, attr, c)

    def lamp(self, at, watts, c="#ffd9a8", size=.008, only=None, blocked_by=None):
        """A bulb, invisible itself; put a `glow` shape there to see it. only: objects it lights; blocked_by: objects that cast its shadow."""
        d = bpy.data.lights.new("lamp", "POINT")
        d.energy, d.color, d.shadow_soft_size = watts, colour(c), size
        o = bpy.data.objects.new("lamp", d)
        o.location = at
        o.visible_camera = o.visible_transmission = False
        bpy.context.collection.objects.link(o)
        self._only(o, only, blocked_by)
        return o

    def haze(self, at, radius, c, power=.3):
        """Light in the air: a soft round glow behind or around a lamp. Facing the camera, no shadow. A little is a lot."""
        if self.grey:
            return None
        m = Mat("haze")
        e, t, a, d = m.node("Emission"), m.node("BsdfTransparent"), m.node("AddShader"), m.node("VectorMath", operation="LENGTH")
        m.link(m.at(1.), d.inputs[0])
        fall = m.math("SUBTRACT", m.math("EXPONENT", m.math("MULTIPLY", d.outputs["Value"], -4 / radius)), math.exp(-4))
        e.inputs[0].default_value = (*colour(c), 1)
        m.link(m.math("MULTIPLY", m.math("MAXIMUM", 0., fall), power), e.inputs[1])
        m.link(e.outputs[0], a.inputs[0]), m.link(t.outputs[0], a.inputs[1]), m.link(a.outputs[0], m.o.inputs["Surface"])
        r = radius
        o = self.mesh("haze", [(-r, 0, -r), (r, 0, -r), (r, 0, r), (-r, 0, r)], [(0, 1, 2, 3)], m.m, False, subject=False)
        o.location = at
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        self.hidden.add(o.name)
        return o

    def sun(self, towards, power, c=(1, .86, .68), soft=1.6):
        """towards: direction the light comes FROM, as a vector. soft: angle in degrees; the real sun is 0.5, window light 1.5 to 2."""
        d = bpy.data.lights.new("sun", "SUN")
        d.energy, d.color, d.angle = power, colour(c), math.radians(soft)
        o = bpy.data.objects.new("sun", d)
        o.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
        bpy.context.collection.objects.link(o)
        self.lights.append(o)
        return o

    def world(self, c=(.5, .5, .5), power=1., bands=0., hdri=None, turn=0., sat=1.):
        """Light from all around. bands: strength of black and white strips that ONLY reflections see (metal needs them).

        hdri: library name, or one of Blender's own: studio, city, courtyard, forest, interior, night, sunrise, sunset.
        """
        w = bpy.data.worlds.new("world")
        self.scene.world = w
        w.use_nodes = True
        t = w.node_tree
        t.nodes.clear()
        new = lambda k: t.nodes.new("ShaderNode" + k)
        out, bg = new("OutputWorld"), new("Background")
        bg.inputs[0].default_value, bg.inputs[1].default_value = (*colour(c), 1), power
        last = bg.outputs[0]
        if hdri:
            if hdri in self.catalog:
                path = os.path.join(self.library, hdri, self.catalog[hdri]["maps"]["hdri"])
            else:
                path = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", hdri + ".exr")
            if not os.path.exists(path):
                raise SystemExit(f"r3d: no light called {hdri!r} in the library.")
            e, co, mp, hs = new("TexEnvironment"), new("TexCoord"), new("Mapping"), new("HueSaturation")
            e.image = bpy.data.images.load(os.path.abspath(path))
            mp.inputs["Rotation"].default_value[2] = math.radians(turn)
            hs.inputs["Saturation"].default_value = sat
            t.links.new(co.outputs["Generated"], mp.inputs[0]), t.links.new(mp.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], hs.inputs["Color"]), t.links.new(hs.outputs[0], bg.inputs[0])
        if bands:
            co, sp, at, wv, lp, b2, mx = (new(k) for k in ("TexCoord", "SeparateXYZ", "Math", "ValToRGB", "LightPath", "Background", "MixShader"))
            at.operation = "ARCTAN2"
            t.links.new(co.outputs["Generated"], sp.inputs[0])
            t.links.new(sp.outputs[0], at.inputs[0]), t.links.new(sp.outputs[1], at.inputs[1])
            r = new("MapRange")
            r.inputs[1].default_value, r.inputs[2].default_value = -math.pi, math.pi
            t.links.new(at.outputs[0], r.inputs[0]), t.links.new(r.outputs[0], wv.inputs[0])
            el = wv.color_ramp.elements
            stops = ((0, .9), (.07, .9), (.10, .015), (.20, .015), (.24, 1.), (.33, .8), (.37, .02), (.47, .03), (.52, .5), (.60, .5), (.64, .015), (.76, .02), (.80, 1.), (.90, .9), (.93, .1), (1, .9))
            while len(el) < len(stops):
                el.new(.5)
            for i, (p, g) in enumerate(stops):
                el[i].position, el[i].color = p, (g, g, g, 1)
            t.links.new(wv.outputs[0], b2.inputs[0])
            b2.inputs[1].default_value = bands
            t.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[0]), t.links.new(last, mx.inputs[1]), t.links.new(b2.outputs[0], mx.inputs[2])
            last = mx.outputs[0]
        t.links.new(last, out.inputs[0])

    def backdrop(self, c, size=.2, wall=True, rough=.75, reflect=False, mat=None):
        """Studio sweep: floor and wall in one curve, no line on the horizon. size is the size of the subject."""
        s = max(size, .02)
        r, back, up, near, half = 4.5 * s, 4.0 * s, 11 * s, 9 * s, 14 * s
        pr = [(-near, 0.)] + [(back + r * math.sin(a), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 48)] + [(back + r, up)] if wall else [(-near, 0.), (30 * s, 0.)]
        v = [(x, y, z) for y, z in pr for x in (-half, half)]
        f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)]
        arc = [0.]
        for a, b in zip(pr, pr[1:]):
            arc.append(arc[-1] + math.dist(a, b))
        o = self.mesh("backdrop", v, f, mat or self._plain("backdrop", c, rough, .04, 0.), uv=[(x, arc[i // 2]) for i, (x, _, _) in enumerate(v)], subject=False)
        o.visible_glossy = reflect  # otherwise light metal reflects a pale floor and turns into grey plastic
        self.hidden.add(o.name)
        return o

    def table(self, mat, w=1.6, d=1.2, thick=.03, turn=0, edge=.003):
        o = self.slab(w, d, thick, mat, corner=edge * 2, edge=edge, name="table", subject=False)
        o.location.z, o.rotation_euler[2] = -thick, math.radians(turn)
        self.hidden.add(o.name)
        return o

    def surface(self, name=None, size=7., turn=None, flat=None):
        """Where the house style puts things: "oak", "linen", "marble", "plaster", or any library material. Light, and matter you know by touch."""
        name = self._on = name or self.s.get("surface") or "oak"
        if name == "linen":
            size = min(size, 2.2)
            return self.drape(size, size, self.cloth((.79, .745, .665), .0008, relief=.18), relief=.007, flat=flat or (.26, .26), seed=6)
        m = {"oak": lambda: self.wood((.215, .115, .052), (.55, .37, .215), rough=.50),
             "marble": lambda: self.stone((.78, .765, .74), (.42, .415, .41), rough=.22, scale=.9, veins=.55),
             "plaster": lambda: self._plain("plaster", "#ece8e0", .8, .05, 0.)}.get(name, lambda: self.material(name))()
        return self.table(m, size, size, turn={"oak": 72, "marble": 50}.get(name, 0) if turn is None else turn)

    def glass_of(self, drink="coffee", x=0., y=.2, level=.72):
        """The everyday thing out of focus behind the hero: a small fluted glass with coffee, milk or water, 9 cm tall."""
        R, r, h, n = .0345, .0255, .092, 240
        rim = lambda t: r + (R - r) * t
        out = [(0, 0), (r * .9, 0), (r, .002)] + [(rim(t), .002 + (h - .002) * t) for t in np.linspace(.03, .985, 26)] + [(R - .0009, h), (R - .0017, h - .0004)]
        inn = [(rim(t) - .0022, .002 + (h - .002) * t) for t in np.linspace(.97, .09, 24)] + [(r * .6, .0085), (0, .0083)]
        g = self.lathe(out + inn, self.glass(), round=0, seg=n, name="glass-of", subject=False)
        co = np.empty(len(g.data.vertices) * 3, np.float32)
        g.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        rad, a = np.hypot(co[:, 0], co[:, 1]), np.arctan2(co[:, 1], co[:, 0])
        wall = np.clip(np.minimum((co[:, 2] - .004) / .004, (.066 - co[:, 2]) / .004), 0, 1) * (rad > np.array([rim(z / h) for z in co[:, 2]]) - .0009)
        co[:, :2] *= (1 - .075 * wall * (1 - np.abs(np.cos(6 * a)) ** .8))[:, None]  # the flutes pressed into the glass
        g.data.vertices.foreach_set("co", co.ravel()), g.data.update()
        z = .0088 + level * (h - .016)
        top = rim(z / h) - .0024
        m = {"coffee": lambda: self._plain("coffee", (.028, .011, .005), .12, .03, 0.), "milk": lambda: self._plain("milk", (.55, .36, .2), .2, .04, 0.),
             "water": lambda: self.glass(ior=1.33)}[drink]()
        d = self.lathe([(0, .0088), (rim(.09) - .0025, .0095), (top, z - .0004), (top - .0006, z), (0, z)], m, round=0, name="drink", subject=False)
        e = self.group(g, d, name="glass-of")
        self.hidden.update((g.name, d.name))
        e.location = (x, y, 0)
        return e

    def wall(self, c, y, mat=None):
        """Plain wall behind a table, y metres away from the origin."""
        o = self.mesh("wall", [(-9, y, -3), (9, y, -3), (9, y, 9), (-9, y, 9)], [(0, 1, 2, 3)], mat or self._plain("wall", c, .85, .04, 0.), subject=False)
        self.hidden.add(o.name)
        return o

    def window(self, from_=(-.7, -.35, .62), power=3.6, c=(1, .86, .68), bars=((0., .03),), leaves=0, spot=(.05, .04), spread=.08, soft=1.4, reach=1.25, seed=3, scale=1.):
        """Sun through a window. bars: [(offset, width)] of frame shadows in metres; leaves: how many, scattered around spot."""
        d = Vector(from_).normalized()
        self.sun(from_, power, c, soft)
        q, centre, black = d.to_track_quat("Z", "Y"), d * reach, self._plain("gobo", (.02, .02, .02), .9, .02, 0.)
        def hang(o, x, y, z=0., r=None):
            o.rotation_mode, o.rotation_quaternion = "QUATERNION", q @ (r or Quaternion())
            o.location = centre + q @ Vector((x, y, z))
            o.visible_camera = o.visible_glossy = False
            self.hidden.add(o.name)
        for off, wd in bars:
            hang(self.slab(wd * scale, 1.6 * scale, .004, black, .001, .0005, "bar", False), off * scale, 0)
        R, self.leaves = random.Random(seed), []
        for _ in range(leaves):
            l = .055 * scale * R.uniform(.7, 1.3)
            wd = l * .2
            pts = [(l * (t - .5), wd * math.sin(math.pi * t) ** .8 * s, 0) for s in (1, -1) for t in (np.linspace(0, 1, 9) if s == 1 else np.linspace(1, 0, 9)[1:-1])]
            o = self.mesh("leaf", pts, [tuple(range(len(pts)))], black, False, subject=False)
            hang(o, scale * R.gauss(spot[0], spread), scale * R.gauss(spot[1], spread * .8), R.uniform(-.1, .1), Quaternion((0, 0, 1), R.gauss(.7, .7)) @ Quaternion((1, 0, 0), R.uniform(-.7, .7)))
            self.leaves.append((o, o.location.copy(), q))

    def breeze(self, t):
        """Slow movement of the window's leaves, for animation."""
        for i, (o, home, q) in enumerate(getattr(self, "leaves", [])):
            o.location = home + q @ Vector((math.sin(t * 1.7 + i * .31) * .0045 + math.sin(t * .9 + .5) * .006, math.sin(t * 1.3 + i * .17 + 1) * .003, 0))

    def light(self, size=None, power=1., key_from="left", backdrop=True, colours=None, leaves=34):
        """The look chosen in the art direction. Runs again after the objects exist, so it fits their size."""
        self._lit = dict(size=size, power=power, key_from=key_from, backdrop=backdrop, colours=colours, leaves=leaves)

    def _light(self):
        L = self._lit
        if not L or self.s["look"] == "custom":
            return
        lo, hi = self.box()
        c, s = (lo + hi) / 2, L["size"] or max(hi - lo)
        side, P = (-1 if L["key_from"] == "left" else 1), L["power"] * s * s
        at = lambda x, y, z: (c.x + x * s, c.y + y * s, c.z + z * s)
        bgc = self.s["background"]
        clear = bgc == "transparent"
        bg = "#808080" if clear else bgc
        look = self.s["look"]
        if look == "desk" and not any(o.name.startswith(("table", "cloth")) for o in bpy.data.objects):
            self.surface(flat=((hi.x - lo.x) * 1.3, (hi.y - lo.y) * 1.3))
        if L["backdrop"] and look != "desk":
            if any(o.name.startswith("table") for o in bpy.data.objects):
                self.wall(bg, hi.y + 4 * s)
            else:
                o = self.backdrop(bg, s)
                o.location.z = self._floor
                o.is_shadow_catcher = clear
        if look == "desk":
            # the house light: low sun through a window and its leaves, one soft key, a real room in the reflections
            g = max(1., s / .20)
            pale = 1.4 if getattr(self, "_on", "") in ("linen", "marble", "plaster") else 1.
            self.window((side * .62, .50, .62), 3.7 * pale * L["power"], leaves=L["leaves"] + 16, bars=((-.13, .02),), spot=(.13, .05), spread=.085, soft=1.1, reach=1.25 * g, scale=g)
            self.area(at(side * 2.8, 2.2, 2.4), c, (2.2 * s, 2.6 * s), 60 * P, (1, .95, .87))
            self.area(at(-side * 2.0, -2.6, 2.6), c, (3 * s, 3 * s), 7 * P, (1, .96, .90))
            self.world((1, 1, 1), .32, hdri="interior", turn=130, sat=.75)
        elif look == "studio-light":
            # big key high on one side, weak fill in front, strips only in reflections
            self.area(at(side * 2.6, -1.2, 2.9), c, (2.6 * s, 2.0 * s), 165 * P, (1, .985, .96))
            self.area(at(-side * 3.0, -2.0, 1.2), c, (3 * s, 3 * s), 9 * P, (.95, .975, 1))
            self.area(at(0, 2.2, 5.6), at(0, 7.4, 2.0), (8 * s, 2 * s), 260 * P)
            self.world((1, 1, 1), .24, bands=.9)
        elif look == "studio-dark":
            self.area(at(side * 2.0, 1.7, 2.0), c, (.5 * s, 3.2 * s), 95 * P, (1, .97, .92))
            self.area(at(-side * 2.3, 1.3, 1.0), c, (.35 * s, 3.0 * s), 60 * P, (.86, .93, 1))
            self.area(at(side * 1.2, -2.6, 2.8), c, (1.6 * s, 1.6 * s), 24 * P)
            self.area(at(0, 1.8, 5.0), at(0, 7.6, 1.6), (3 * s, 2 * s), 150 * P, spread=110)
            self.world((1, 1, 1), .02, bands=.22)
        elif look == "window":
            self.window((side * .72, -.30, .62), 3.8 * L["power"], leaves=L["leaves"], bars=((-.09, .02), (.11, .02)))
            self.area(at(-side * 2.4, -2.2, 2.2), c, (3 * s, 3 * s), 12 * P, (1, .94, .86))
            self.world((1, .95, .88), .22, hdri="interior", sat=.6)
        elif look == "overcast":
            self.area(at(0, -.4, 4.2), c, (5 * s, 5 * s), 210 * P, (.96, .98, 1))
            self.world((.93, .96, 1), .55, bands=.6)
        elif look == "gels":
            a, b = L["colours"] or (self.s.get("accent") or "#ff5a36", "#3557ff")
            self.area(at(side * 2.3, .9, 1.5), c, (.9 * s, 3 * s), 130 * P, a)
            self.area(at(-side * 2.3, .7, 1.2), c, (.9 * s, 3 * s), 130 * P, b)
            self.area(at(side * .5, -2.8, 3.2), c, (1.8 * s, 1.8 * s), 30 * P)
            self.world((1, 1, 1), .03, bands=.25)

    # ------------------------------------------------------------ camera
    def camera(self, to, distance, pitch=10, yaw=0, lens=None, f=None, focus=None, roll=0, shift=(0, 0)):
        """pitch: degrees above the horizon; yaw: degrees around the subject. Defaults come from the art direction."""
        o = self.scene.camera
        if not o:
            o = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
            bpy.context.collection.objects.link(o)
            self.scene.camera = o
        c, to = o.data, Vector(to)
        p, y = math.radians(pitch), math.radians(yaw)
        o.location = to + distance * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        q = (to - o.location).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")
        o.rotation_euler = q.to_euler("XYZ", o.rotation_euler) if o.animation_data else q.to_euler()
        c.sensor_width, c.lens, c.clip_start, c.clip_end = 36, lens or self.s["lens_mm"], .001, 1000
        c.shift_x, c.shift_y = shift
        c.dof.use_dof, c.dof.aperture_fstop, c.dof.aperture_blades = True, f or self.s["f_stop"] or 11, 9
        c.dof.focus_distance = max(.01, (Vector(focus or to) - o.location).dot(q @ Vector((0, 0, -1))))
        self._cam = dict(to=tuple(to), distance=distance, pitch=pitch, yaw=yaw, lens=c.lens, f=c.dof.aperture_fstop, focus=tuple(focus) if focus else None, roll=roll, shift=tuple(shift))
        return o

    def frame(self, obs=None, fill=.6, pitch=10, yaw=0, at=(.5, .5), **more):
        """Step back until the objects fill `fill` of the picture, then slide the lens so they sit at `at` (0,0 is bottom left).

        Verticals stay vertical. Leave room for text by moving `at`, for example at=(.5, .36) for a title on top.
        """
        from bpy_extras.object_utils import world_to_camera_view as view
        lo, hi = self.box(obs)
        mid = (lo + hi) / 2
        pts = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        W, H = self.s["size"]
        near, far = (hi - lo).length * .55, (hi - lo).length * 400

        def spanned(d):
            o = self.camera(mid, d, pitch, yaw, **{**more, "shift": (0, 0)})
            bpy.context.view_layer.update()
            v = [view(self.scene, o, p) for p in pts]
            x, y = [p.x for p in v], [p.y for p in v]
            return max(max(x) - min(x), max(y) - min(y)), (max(x) + min(x)) / 2, (max(y) + min(y)) / 2
        for _ in range(40):
            d = math.sqrt(near * far)
            near, far = (d, far) if spanned(d)[0] > fill else (near, d)
        _, cx, cy = spanned(far)
        more["shift"] = ((cx - at[0]) * W / max(W, H), (cy - at[1]) * H / max(W, H))
        if not more.get("focus"):  # a third of the way into the subject, as a photographer would
            v = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
            more["focus"] = tuple(mid + v * abs(v.dot(hi - lo)) * .2)
        if not more.get("f") and not self.s["f_stop"]:  # close the lens until most of the subject is sharp
            f = (more.get("lens") or self.s["lens_mm"]) / 1000
            more["f"] = min(64, max(5.6, .55 * (hi.y - lo.y) * f * f / (2 * .00003 * far * far)))
        return self.camera(mid, far, pitch, yaw, **more)

    # ------------------------------------------------------------ true colours: screens, labels, flat artwork
    def screen(self, w, h, image, corner=.0, z=0., name="screen"):
        """A lit screen whose colours come out exactly as in the picture file, with reflections on top.

        It must lie on dark glass. For a moving screen, call k.show(screen, "file.png") inside frame().
        """
        pts = self.outline(w, h, corner or 1e-5)
        m = Mat("screen")
        x, u = m.node("TexImage", interpolation="Cubic", extension="EXTEND"), m.node("UVMap")
        u.uv_map = "PRINT"
        m.link(u.outputs[0], x.inputs[0])
        e = m.node("Emission")
        m.link(x.outputs[0], e.inputs[0]), m.link(e.outputs[0], m.o.inputs[0])
        o = self.mesh(name, [(a, b, z) for a, b in pts], [tuple(range(len(pts)))], m.m, False, subject=False)
        l = o.data.uv_layers.new(name="PRINT")
        for p in o.data.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                l.data[li].uv = (pts[vi][0] / w + .5, pts[vi][1] / h + .5)
        o["true"], o.hide_render = 1, True
        self.soft(o), self.hidden.add(o.name)
        return self.show(o, image)

    def show(self, screen, image):
        """Change the picture on a screen. A new image per state, never the pixels of the old one: Blender may keep those."""
        x = next(n for n in screen.active_material.node_tree.nodes if n.type == "TEX_IMAGE")
        x.image = bpy.data.images.load(os.path.abspath(os.path.join(self.piece, image)), check_existing=True)
        x.image.colorspace_settings.name = "sRGB"
        return screen

    def device(self, image, w=.072, h=.150, thick=.0082, corner=.012, body=(.55, .55, .56), name="device"):
        """A plain phone or tablet, no brand, lying face up. Tilt the returned group."""
        a = self.slab(w, h, thick, self.metal(body, .27), corner, .0016, name + "-body")
        g = self.slab(w - .0024, h - .0024, .0008, self._plain("black-glass", (.004, .004, .0045), .05, .02, 0.), corner - .0012, .0003, name + "-glass")
        g.location.z = thick - .00072
        s = self.screen(w - .006, h - .006, image, corner - .003, thick + .0001, name + "-screen")
        return self.group(a, g, s, name=name)

    # ------------------------------------------------------------ time
    @staticmethod
    def ease(x, kind="out"):
        """x from 0 to 1. out: arrives and settles; in: leaves; both: camera and large moves. None of them bounces."""
        x = min(1., max(0., x))
        return {"out": 1 - (1 - x) ** 4, "in": x ** 3, "both": x * x * x * (x * (6 * x - 15) + 10)}[kind]

    def between(self, t, t0, t1, a, b, kind="both"):
        q = self.ease((t - t0) / (t1 - t0), kind)
        return tuple(u + (v - u) * q for u, v in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * q

    @staticmethod
    def path(t, *keys):
        """Smooth curve through keys (time, value or tuple), never beyond them and never stopping at each one. For cameras."""
        T = np.array([x[0] for x in keys], float)
        V = np.array([np.atleast_1d(x[1]) for x in keys], float)
        t = min(max(t, T[0]), T[-1])
        if len(T) == 1:
            r = V[0]
        else:
            h, n = np.diff(T), len(T)
            d = np.diff(V, axis=0) / h[:, None]
            m = np.zeros_like(V)
            if n == 2:
                m[:] = d[0]
            else:
                for i in range(1, n - 1):
                    w1, w2, a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1], d[i - 1], d[i]
                    ok = a * b > 0
                    m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
                for i, h0, h1, d0, d1 in ((0, h[0], h[1], d[0], d[1]), (n - 1, h[-1], h[-2], d[-1], d[-2])):
                    e = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
                    e = np.where(np.sign(e) != np.sign(d0), 0, e)
                    m[i] = np.where((np.sign(d0) != np.sign(d1)) & (abs(e) > 3 * abs(d0)), 3 * d0, e)
            i = int(min(max(np.searchsorted(T, t, "right") - 1, 0), n - 2))
            s = (t - T[i]) / h[i]
            r = (1 + 2 * s) * (1 - s) ** 2 * V[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * V[i + 1] + s * s * (s - 1) * h[i] * m[i + 1]
        return tuple(map(float, r)) if len(r) > 1 else float(r[0])

    # ------------------------------------------------------------ what a machine can check before a person looks
    def audit(self):
        """List of (level, message). It finds toy-looking mistakes; it does not replace looking at the picture."""
        out, dg = [], bpy.context.evaluated_depsgraph_get()
        solid = [o for o in self.subject if o.name in bpy.data.objects and not o.hide_render]
        lo, hi = self.box()
        s = max(hi - lo)
        if not .01 <= s <= 5:
            out.append(("FIX", f"the subject is {s * 100:.3g} cm across. Use the real size: wrong scale ruins shadow and focus."))
        for o in solid:
            me = o.evaluated_get(dg).data
            if o.name not in self.allowed and len(me.polygons) < 400000:
                import bmesh
                bm = bmesh.new()
                bm.from_mesh(me)
                n = sum(1 for e in bm.edges if len(e.link_faces) == 2 and e.calc_length() > s * .004 and e.calc_face_angle(0) > math.radians(50))
                bm.free()
                if n:
                    out.append(("FIX", f"{o.name}: {n} edges have no chamfer. Real edges catch light; use edge=, round= or a bevel."))
        bpy.context.view_layer.update()
        tops = {}
        for o in solid:
            r = o
            while r.parent:
                r = r.parent
            tops.setdefault(r.name, []).append(o)
        for name, parts in tops.items():
            a, b = self.box(parts)
            P = np.concatenate([self._points(o, dg) for o in parts])
            low = Vector(P[P[:, 2].argmin()].tolist())
            mine, gap, inside = {o.name for o in parts}, None, False
            for o in bpy.data.objects:  # the nearest surface under the lowest point, whatever it belongs to
                if o.type != "MESH" or o.name in mine or o.hide_render or not o.visible_camera:
                    continue
                e = o.evaluated_get(dg)
                inv = e.matrix_world.inverted()
                hit, q, normal, _ = e.ray_cast(inv @ (low + Vector((0, 0, 4e-4))), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
                if hit and (e.matrix_world.to_3x3() @ normal).z < -.2:  # the first thing met is an underside: the point is already inside
                    inside = True
                elif hit:
                    g = low.z - (e.matrix_world @ q).z
                    gap = g if gap is None else min(gap, g)
            if inside:
                out.append(("LOOK", f"{name} goes into what is under it ({-low.z * 1000:.1f} mm below the floor). On purpose? Otherwise use k.rest()."))
            elif gap is not None and gap > max(.001, s * .006):
                out.append(("FIX", f"{name} floats {gap * 1000:.1f} mm above what is under it. Use k.rest(); if it is part of a larger object, put all the parts in one k.group()."))
            if gap is None and not inside and a.z < -.0015 and any(o.name.startswith(("backdrop", "table", "cloth")) for o in bpy.data.objects):
                out.append(("LOOK", f"{name} goes {-a.z * 1000:.1f} mm below the floor."))
        mats = {m.name.split(".")[0]: m for o in solid for m in o.data.materials if m}
        for n, m in mats.items():
            b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
            if b and not b.inputs["Roughness"].is_linked and n != "glow":
                out.append(("FIX", f"material {n}: the roughness is the same everywhere, which reads as plastic. Use vary()."))
        if len(mats) > 4:
            out.append(("LOOK", f"{len(mats)} materials on the subject. One hero, one neutral and one detail usually read better."))
        reach = max(.02, hi.z - lo.z)
        blur = [2 * math.tan(l.data.angle / 2) * reach if l.data.type == "SUN" else min(l.data.size, l.data.size_y) * reach / max(1e-6, (l.location - (lo + hi) / 2).length) for l in self.lights if l.data.type in ("SUN", "AREA")]
        if blur and max(blur) < reach * .02:
            out.append(("LOOK", "every light is small, so all shadows are hard. Fine for sun through a window, wrong for a studio."))
        if self.scene.camera and self.scene.camera.data.dof.use_dof:
            c = self.scene.camera.data
            f, d = c.lens / 1000, c.dof.focus_distance
            deep = 2 * c.dof.aperture_fstop * .00003 * d * d / (f * f) if d > f else 0
            if deep < (hi.y - lo.y) * .35:
                out.append(("LOOK", f"only {deep * 1000:.0f} mm are in focus on a subject {(hi.y - lo.y) * 1000:.0f} mm deep; it may look like a miniature. Raise f_stop."))
        return out + [("LOOK", n) for n in self.notes]

    @staticmethod
    def _points(o, dg):
        e = o.evaluated_get(dg)
        co = np.empty(len(e.data.vertices) * 3, np.float32)
        e.data.vertices.foreach_get("co", co)
        m = np.array(e.matrix_world)
        return co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
