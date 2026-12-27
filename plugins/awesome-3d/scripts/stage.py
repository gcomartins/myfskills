"""Runs inside Blender. Called by r3d.py; prints lines that start with `r3d:` for the user."""
import argparse, importlib.util, json, math, os, sys, time

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import direction  # noqa: E402
from kit import Kit, lin, srgb  # noqa: E402

say = lambda *a: print("r3d:", *a, flush=True)
#            scale of the final size, samples, noise threshold, look like the final?
QUALITY = {"preview": (.45, 32, .06), "draft": (.75, 80, .03), "final": (1., 256, .01), "film": (1., 128, .02), "motion": (.4, 20, .08), "gate": (.3, 48, .03)}


def gpu():
    """Turn on a graphics card if Cycles can use one. Returns the device names."""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return []
    for t in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try:
            p.compute_device_type = t
        except TypeError:
            continue
        p.get_devices()
        on = [d for d in p.devices if d.type == t]
        if on:
            for d in p.devices:
                d.use = d.type == t
            return [d.name for d in on]
    try:
        p.compute_device_type = "NONE"
    except TypeError:
        pass
    return []


def reset(s, quality):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    c, r = sc.cycles, sc.render
    scale, samples, noise = QUALITY[quality]
    if quality == "gate":  # big enough for a changed word to be more than noise
        scale = min(1., max(scale, 480 / max(s["size"])))
    c.device = "GPU" if os.environ.get("R3D_CPU") != "1" and gpu() else "CPU"
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, noise
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces = 12, 12, 16, 2
    c.sample_clamp_indirect, c.caustics_reflective, c.seed, c.use_animated_seed = 6, False, 0, quality == "film"
    r.resolution_x, r.resolution_y = [max(16, round(v * scale / 2) * 2) for v in s["size"]]
    r.resolution_percentage = 100
    # Never True: with it on, a picture or a text that changes between frames stays frozen on the first one.
    r.use_persistent_data = False
    r.film_transparent = s["background"] == "transparent"
    return sc


def tone(sc, s, exposure=0.):
    v = sc.view_settings
    v.view_transform, v.look = ("AgX", "AgX - Medium High Contrast") if s["tone"] == "filmic" else ("Khronos PBR Neutral", "None")
    v.exposure = exposure


def load(piece, library, quality, variant=None, clay=False):
    s = direction.settings(piece)
    sc = reset(s, quality)
    spec = importlib.util.spec_from_file_location("scene", os.path.join(piece, "scene.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    k = Kit(s, piece, library, quality, variant, clay)
    mod.build(k)
    k._light()
    if not sc.camera:
        k.frame()
    if clay:
        m = k._plain("clay-check", (.42, .42, .42), .75, .02, 0.)
        for o in bpy.data.objects:
            if o.type == "MESH" and o.visible_camera and not o.get("true"):
                for i in range(max(1, len(o.data.materials))):
                    if len(o.data.materials):
                        o.data.materials[i] = m
                    else:
                        o.data.materials.append(m)
    tone(sc, s, getattr(mod, "EXPOSURE", 0.))
    return s, sc, k, mod


# ---------------------------------------------------------------- pictures as numbers
def read(path):
    i = bpy.data.images.load(path)
    i.colorspace_settings.name = "Non-Color"
    w, h = i.size
    a = np.empty(w * h * 4, np.float32)
    i.pixels.foreach_get(a)
    bpy.data.images.remove(i)
    return a.reshape(h, w, 4)


def write(path, a):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones((h, w), np.float32)])
    i = bpy.data.images.new("out", w, h, alpha=True, float_buffer=False)
    i.colorspace_settings.name = "Non-Color"
    i.alpha_mode = "STRAIGHT"
    i.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    i.filepath_raw, i.file_format = path + ".tmp.png", "PNG"
    i.save()
    bpy.data.images.remove(i)
    os.replace(path + ".tmp.png", path)


def blur(a, sg):
    n = max(1, int(sg * 3))
    g = np.exp(-.5 * (np.arange(-n, n + 1) / sg) ** 2).astype(np.float32)
    g /= g.sum()
    for ax in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[ax] = (n, n)
        b, o = np.pad(a, pad, mode="edge"), np.zeros_like(a)
        for j, w in enumerate(g):
            ix = [slice(None)] * a.ndim
            ix[ax] = slice(j, j + a.shape[ax])
            o += w * b[tuple(ix)]
        a = o
    return a


def finish(base, true, out, s, seed):
    """Scene + exact-colour screens + a breath of lens glow + soft highlights + grain, in that order."""
    b = read(base)
    alpha, L = b[..., 3:].copy(), lin(b[..., :3]).astype(np.float32)
    if true is not None:
        L = L + true[..., :3]
    h, w = L.shape[:2]
    if s["background"] != "transparent":
        alpha[:] = 1
        if s["bloom"]:
            H, W = h // 4 * 4, w // 4 * 4
            q = blur(np.clip(L[:H, :W], 0, 1.2).reshape(H // 4, 4, W // 4, 4, 3).mean((1, 3)), max(1, h / 640))
            g = np.clip(L, 0, 1.2)
            g[:H, :W] = np.repeat(np.repeat(q, 4, 0), 4, 1)
            L = L * (1 - s["bloom"]) + blur(g, 2.) * s["bloom"]
    o = srgb(L)
    if true is not None:  # soften only what the screens pushed over the top
        o = np.where(o > .9, .9 + .1 * np.tanh((o - .9) / .1), o)
    if s["grain"]:
        sg = .7 * max(1, w / 1080)
        n = blur(np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32), sg)[..., None] * 2.28 * sg
        o = o + n * s["grain"] * (1 - .5 * o) * (alpha > 0)
    write(out, np.dstack([o, alpha]))


def shoot(sc, s, out, seed=3):
    r, c, tmp = sc.render, sc.cycles, out + ".part"
    screens = [o for o in bpy.data.objects if o.get("true")]
    keep = (sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, c.samples, r.film_transparent, sc.world)
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGBA", "16"
    r.filepath = tmp + ".png"
    bpy.ops.render.render(write_still=True)
    true = None
    if screens:
        others = [o for o in bpy.data.objects if o.type == "MESH" and not o.get("true")]
        gone = [o for o in others if not o.visible_camera]
        for o in screens:
            o.hide_render = False
        for o in others:
            o.is_holdout = True
        c.use_denoising, c.samples, r.film_transparent, sc.world = False, min(64, max(32, c.samples // 2)), True, None
        sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "Raw", "None", 0
        r.image_settings.file_format = "OPEN_EXR"
        r.filepath = tmp + ".exr"
        bpy.ops.render.render(write_still=True)
        true = read(tmp + ".exr")
        os.remove(tmp + ".exr")
        for o in screens:
            o.hide_render = True
        for o in others:
            o.is_holdout = False
        c.use_denoising = True
        sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure, c.samples, r.film_transparent, sc.world = keep
    finish(tmp + ".png", true, out, s, seed)
    os.remove(tmp + ".png")


# ---------------------------------------------------------------- commands
def still(a):
    t0 = time.time()
    s, sc, k, mod = load(a.piece, a.library, a.quality, a.variant, a.clay)
    if hasattr(mod, "frame"):
        mod.frame(k, a.time)
    bpy.context.view_layer.update()
    for level, msg in k.audit():
        if not (a.clay and "material" in msg):
            say(f"{level:<5}{msg}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    shoot(sc, s, os.path.abspath(a.out))
    if a.quality != "final":  # the size it has in a feed: if it does not read here, nothing will save it
        im = small(read(os.path.abspath(a.out)), 160)
        write(os.path.abspath(a.out)[:-4] + "_small.png", im)
    say(f"rendered in {time.time() - t0:.0f} s with {sc.cycles.device}, {sc.render.resolution_x}x{sc.render.resolution_y}, {sc.cycles.samples} samples")


def frames(a):
    s, sc, k, mod = load(a.piece, a.library, a.quality)
    if not hasattr(mod, "frame"):
        raise SystemExit("r3d: scene.py has no frame(k, t).")
    half = 2 if a.quality == "motion" else 1
    fps = s["fps"] / half
    n = max(1, round(s["seconds"] * fps))
    only = [int(x) for x in a.only.split(",")] if a.only else range(n)
    sc.render.fps = max(1, round(fps))
    # Bake positions first: motion blur needs to know where things were and will be.
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    move = [o for o in bpy.data.objects if o.type in ("MESH", "EMPTY", "LIGHT", "CAMERA")]
    span = range(min(only) - 1, max(only) + 2)
    was = {}
    for f in span:
        mod.frame(k, min(max(f, 0), n - 1) / fps)
        for o in move:
            rot = "rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler"
            for p in ("location", rot, "scale"):
                o.keyframe_insert(p, frame=f)
        cam = sc.camera.data
        for x, p in ((cam, "lens"), (cam, "shift_x"), (cam, "shift_y"), (cam.dof, "focus_distance"), (cam.dof, "aperture_fstop")):
            x.keyframe_insert(p, frame=f)
    sc.render.use_motion_blur, sc.render.motion_blur_shutter = True, .5
    os.makedirs(a.out, exist_ok=True)
    for f in only:
        p = os.path.join(os.path.abspath(a.out), f"{f:05d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 5000:
            continue
        t0 = time.time()
        sc.frame_set(f)
        mod.frame(k, f / fps)  # again, for what cannot be baked: pictures on screens, material values
        shoot(sc, s, p, seed=f + 11)
        say(f"frame {f} of {n - 1}, {time.time() - t0:.1f} s")


def moves(a):
    sc = {}
    spec = importlib.util.spec_from_file_location("scene", os.path.join(a.piece, "scene.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump([list(m) for m in getattr(mod, "MOVES", [])], open(a.out, "w"))


def psnr(a, b):
    """In decibels, for the WORST tile of a 12 by 12 grid: a small frozen text must not hide in a big still picture.

    A light blur first: single noisy pixels along edges are not a difference."""
    e = (blur(a[..., :3] - b[..., :3], 1.) ** 2).mean(2)
    h, w = (max(1, n // 12) for n in e.shape)
    e = float(e[:e.shape[0] // h * h, :e.shape[1] // w * w].reshape(e.shape[0] // h, h, -1, w).mean((1, 3)).max())
    return 99. if e < 1e-10 else 10 * math.log10(1 / e)


def compare(a):
    A, B, C = (read(os.path.abspath(p)) for p in a.images)
    json.dump({"same_frame_db": psnr(B, C), "change_db": psnr(A, B)}, open(a.out, "w"))
    write(os.path.abspath(a.look), np.concatenate([A, np.ones((A.shape[0], 12, 4), np.float32), B], 1))


def small(im, w):
    h0, w0 = im.shape[:2]
    if w0 <= w:
        return im
    h = max(1, round(h0 * w / w0))
    f = max(1, w0 // w)
    H, W = h0 // f * f, w0 // f * f
    im = im[:H, :W].reshape(H // f, f, W // f, f, 4).mean((1, 3))
    y, x = np.linspace(0, im.shape[0] - 1, h), np.linspace(0, im.shape[1] - 1, w)
    y0, x0 = np.minimum(y.astype(int), im.shape[0] - 2), np.minimum(x.astype(int), im.shape[1] - 2)
    fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    g = lambda i, j: im[y0 + i][:, x0 + j]
    return ((g(0, 0) * (1 - fx) + g(0, 1) * fx) * (1 - fy) + (g(1, 0) * (1 - fx) + g(1, 1) * fx) * fy).astype(np.float32)


def sheet(a, width=None):
    n = len(a.images)
    cols = min(n, 6 if n > 12 else 5 if n > 8 else 4)
    ims = [small(read(os.path.abspath(p)), width or (1900 // cols)) for p in a.images]
    w, h, g = max(i.shape[1] for i in ims), max(i.shape[0] for i in ims), 14
    rows = math.ceil(n / cols)
    S = np.ones((rows * (h + g) + g, cols * (w + g) + g, 4), np.float32)
    S[..., :3] = .93
    for i, im in enumerate(ims):
        y, x = S.shape[0] - (i // cols + 1) * (h + g), g + (i % cols) * (w + g)
        al = im[..., 3:]
        S[y + h - im.shape[0]:y + h, x:x + im.shape[1], :3] = im[..., :3] * al + .93 * (1 - al)
    write(os.path.abspath(a.out), S)
    say("sheet, left to right then down:", a.out)


def look(a):
    im = read(os.path.abspath(a.image))[::-1]
    H, W = im.shape[:2]
    b = [v * n for v, n in zip(a.box, (W, H, W, H))] if max(a.box) <= 1 else a.box  # fractions work at any render size
    x0, y0, x1, y1 = (round(v) for v in b)
    c = im[max(0, y0):y1, max(0, x0):x1]
    if not c.size:
        raise SystemExit(f"r3d: that box is outside the image, which is {im.shape[1]}x{im.shape[0]}.")
    rgb = np.round(c[..., :3].mean((0, 1)) * 255).astype(int)
    z = max(1, 900 // max(c.shape[:2]))
    out = f"{os.path.splitext(a.image)[0]}_look_{x0}_{y0}.png"
    write(os.path.abspath(out), np.repeat(np.repeat(c, z, 0), z, 1)[::-1])
    say(f"image {W}x{H}, box {x0} {y0} {x1} {y1}")
    say(f"average colour #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}; {z}x larger: {out}")


def balls(a):
    s = {**direction.DEFAULTS, "size": [480, 480], "look": "studio-light", "background": "#d9d7d2", "f_stop": 16, "tone": "neutral", "grain": .006}
    out = []
    for n in a.names:
        sc = reset(s, "draft")
        sc.render.resolution_x = sc.render.resolution_y = 420
        k = Kit(s, a.library, a.library)
        guess = None if k.catalog[n].get("width_m") else .25
        if guess:
            say(f"{n}: real width unknown, shown as if the picture were 25 cm wide")
        m = k.material(n, width=guess)
        k.lathe([(.0005, 0), (.02, .0006)] + [(.05 * math.sin(t), .05 - .05 * math.cos(t)) for t in np.linspace(.45, math.pi - .01, 40)], m, round=0)
        k.place(k.slab(.09, .09, .02, m, .006, .0015), .095, .01)
        k.light(), k._light()
        k.frame(fill=.86, pitch=20)
        tone(sc, s)
        p = os.path.join(a.out, n + ".png")
        os.makedirs(a.out, exist_ok=True)
        shoot(sc, s, os.path.abspath(p))
        out.append(p)
        say(n)
    sheet(argparse.Namespace(out=os.path.join(a.out, "sheet.png"), images=out))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("still")
    for x in ("piece", "library", "out"):
        q.add_argument(x)
    q.add_argument("--quality", default="draft"), q.add_argument("--clay", action="store_true")
    q.add_argument("--time", type=float, default=0.), q.add_argument("--variant")
    q = sub.add_parser("frames")
    for x in ("piece", "library", "out"):
        q.add_argument(x)
    q.add_argument("--quality", default="motion"), q.add_argument("--only")
    q = sub.add_parser("moves")
    for x in ("piece", "library", "out"):
        q.add_argument(x)
    q = sub.add_parser("compare")
    q.add_argument("out"), q.add_argument("images", nargs=3), q.add_argument("look")
    q = sub.add_parser("sheet")
    q.add_argument("out"), q.add_argument("images", nargs="+")
    q = sub.add_parser("balls")
    q.add_argument("library"), q.add_argument("out"), q.add_argument("names", nargs="+")
    q = sub.add_parser("look")
    q.add_argument("image"), q.add_argument("box", nargs=4, type=float)
    sub.add_parser("gpu")
    a = p.parse_args(ARGV)
    if a.cmd == "gpu":
        g = gpu()
        say("ok   graphics card for Cycles: " + ", ".join(g) if g else "WARN no graphics card for Cycles: it works, slowly. Stills are fine; keep animations short.")
    else:
        {"still": still, "frames": frames, "moves": moves, "compare": compare, "sheet": sheet, "balls": balls, "look": look}[a.cmd](a)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if isinstance(e.code, str):
            say(e.code.replace("r3d: ", ""))
            sys.exit(1)
        raise
