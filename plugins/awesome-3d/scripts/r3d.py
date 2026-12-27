#!/usr/bin/env python3
"""r3d: one command for the whole 3D asset workflow. Standard library only; it finds Blender by itself.

Run it from the user's project folder. Everything it writes goes to ./3d/
  doctor                          what this computer has, and what is missing
  setup --yes                     install Blender as a Python module in a private folder (about 400 MB)
  new PIECE [--blank]             create 3d/PIECE in the house style; --blank for another style, decided question by question
  check PIECE                     are all art direction answers in, and are the settings valid?
  search "oak wood" [--type material|hdri|model] [--thumbs]    look in Poly Haven and ambientCG
  get SOURCE:ID [--as NAME] [--res 1k|2k|4k]                   download into 3d/library
  starter [NAME ...]              list, or fetch, good starting materials
  add NAME FOLDER --license L --author A --url U [--width M]   register files from somewhere else
  library | credits               what is in the library; write 3d/CREDITS.md
  balls [NAME ...]                contact sheet of library materials on a test object
  still PIECE [--clay] [--quality preview|draft|final] [--time S] [--variant V]
  approve PIECE FILE --words "what the user said"              unlocks the final of what they saw
  motion PIECE                    low quality movie of the whole animation
  gate PIECE                      proves that nothing freezes between frames, before a long render
  frames PIECE                    final frames; safe to stop and run again
  movie PIECE                     join the final frames
  sheet OUT.png IMAGE ...         contact sheet
  look IMAGE X0 Y0 X1 Y1          enlarge a part and say its average colour: pixels from the top left, or fractions 0..1
  log PIECE --theme T --note N    write the piece, or a lesson, to 3d/HISTORY.md
"""
import argparse, glob, hashlib, json, os, platform, re, shutil, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import direction, sources  # noqa: E402

ROOT = os.path.join(os.getcwd(), "3d")
VENV = os.path.join(os.path.expanduser("~"), ".cache", "awesome-3d", "venv")


def die(msg, code=1):
    print("STOP: " + msg, file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- finding Blender
def _has_bpy(py):
    try:
        r = subprocess.run([py, "-c", "import bpy;print('V',bpy.app.version_string)"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"^V (.+)$", r.stdout, re.M)
    return m.group(1) if r.returncode == 0 and m else None


def _venv_python(folder):
    return os.path.join(folder, "Scripts" if os.name == "nt" else "bin", "python" + (".exe" if os.name == "nt" else ""))


def find_runner():
    """(kind, path, version). kind is 'blender' (the app) or 'bpy' (Blender as a Python module)."""
    forced = os.environ.get("R3D_BLENDER")
    apps = [forced] if forced else []
    apps += [shutil.which("blender"), "/Applications/Blender.app/Contents/MacOS/Blender",
             os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    apps += sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), reverse=True)
    pys = [p for p in (_venv_python(VENV), _venv_python(os.path.join(ROOT, ".venv"))) if os.path.exists(p)] + [sys.executable]
    if forced and "python" in os.path.basename(forced).lower():
        pys, apps = [forced] + pys, apps[1:]
    for a in apps:
        if a and os.path.exists(a):
            try:
                out = subprocess.run([a, "--version"], capture_output=True, text=True, timeout=60).stdout
            except (OSError, subprocess.TimeoutExpired):
                continue
            m = re.search(r"Blender (\d+\.\d+\S*)", out)
            if m:
                return "blender", a, m.group(1)
    for p in pys:
        v = _has_bpy(p)
        if v:
            return "bpy", p, v
    return None, None, None


def stage(*args, quiet=False):
    """Run stage.py inside Blender and return its exit code."""
    kind, path, _ = find_runner()
    if not kind:
        die("Blender was not found. Run `doctor`, then either install Blender (blender.org) or run `setup --yes`.")
    args = [str(a) for a in args]
    script = os.path.join(HERE, "stage.py")
    if kind == "blender":
        cmd = [path, "-b", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", *args]
    else:
        cmd = [path, script, "--", *args]
    # Blender prints a line per sample; keep only what stage.py says, plus errors.
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    tail = []
    for line in p.stdout:
        tail = (tail + [line])[-60:]
        if line.startswith("r3d:") and not quiet:
            print(line[4:].strip(), flush=True)
    p.wait()
    if p.returncode:
        print("".join(tail), file=sys.stderr)
    return p.returncode


# ---------------------------------------------------------------- commands
def cmd_doctor(a):
    kind, path, ver = find_runner()
    ok = lambda c: "ok  " if c else "MISS"
    print(f"{ok(kind)} Blender: " + (f"{ver} ({'app' if kind == 'blender' else 'Python module'}) at {path}" if kind else "not found"))
    if kind and tuple(int(x) for x in re.findall(r"\d+", ver)[:2]) < (4, 2):
        print("WARN Blender is older than 4.2; the scripts are written for 4.2 or newer.")
    if not kind:
        py = shutil.which("python3.13") or (sys.executable if sys.version_info[:2] == (3, 13) else None)
        print("     Option 1: install the Blender app from blender.org (any system).")
        print("     Option 2: " + (f"`setup --yes` installs it as a Python module with {py} (about 400 MB)." if py
              else "the Python module needs Python 3.13, which this computer does not have."))
    ff = shutil.which("ffmpeg")
    print(f"{ok(ff)} ffmpeg: " + (ff or "not found; only needed to join frames into a video"))
    node = shutil.which("node")
    print(f"{ok(node)} Node: " + (node or "not found; only needed when the piece runs in a web page"))
    free = shutil.disk_usage(os.getcwd()).free / 1e9
    print(f"{ok(free > 5)} disk: {free:.0f} GB free here (a 4K material is 50 to 100 MB, 4K frames about 15 MB each)")
    print(f"ok   computer: {platform.system()} {platform.machine()}, {os.cpu_count()} CPU threads")
    if kind:
        stage("gpu")
    for name, good, why in sources.reachable():
        print(f"{ok(good)} {name}" + ("" if good else f": {why}. Materials from it cannot be downloaded here; "
              "use another source, files the user gives you, or the procedural materials in kit.py."))


def cmd_setup(a):
    if not a.yes:
        die(f"this downloads about 400 MB into {VENV}. Ask the user, then run `setup --yes`.")
    py = shutil.which("python3.13") or (sys.executable if sys.version_info[:2] == (3, 13) else None)
    if not py:
        die("Python 3.13 is needed for the Blender module. Install the Blender app from blender.org instead.")
    subprocess.check_call([py, "-m", "venv", VENV])
    subprocess.check_call([_venv_python(VENV), "-m", "pip", "install", "-q", "bpy"])
    print("Blender module:", _has_bpy(_venv_python(VENV)) or "installed, but it does not start; use the Blender app instead")


def piece_dir(name, must=True):
    d = os.path.join(ROOT, name)
    if must and not os.path.exists(os.path.join(d, "ART-DIRECTION.md")):
        die(f"no piece called {name!r}. Existing: {', '.join(direction.pieces(ROOT)) or 'none'}. Create it with `new {name}`.")
    return d


def cmd_new(a):
    d = direction.new(ROOT, a.piece, HERE, a.blank)
    print(f"created {os.path.relpath(d)}: fill in ART-DIRECTION.md with the user's answers before touching scene.py")


def cmd_check(a):
    d = piece_dir(a.piece)
    problems = direction.problems(d)
    for p in problems:
        print("- " + p)
    print("art direction is " + ("NOT ready" if problems else "ready"))
    sys.exit(1 if problems else 0)


def _sha(d):
    """Settings and every file the picture depends on: the scene, labels, screens, fonts, models. Words in ART-DIRECTION.md don't count."""
    h = hashlib.sha256(json.dumps(direction.settings(d), sort_keys=True).encode())
    for folder, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x not in ("renders", "__pycache__") and not x.startswith("."))
        for f in sorted(files):
            p = os.path.join(folder, f)
            if f in ("state.json", "ART-DIRECTION.md") or f.startswith("."):
                continue
            h.update(os.path.relpath(p, d).encode())
            with open(p, "rb") as x:
                h.update(x.read())
    return h.hexdigest()[:16]


def _state(d, **new):
    p = os.path.join(d, "state.json")
    s = json.load(open(p)) if os.path.exists(p) else {}
    if new:
        s.update(new)
        with open(p, "w") as f:
            json.dump(s, f, indent=2, ensure_ascii=False)
    return s


def cmd_still(a):
    d = piece_dir(a.piece)
    bad = direction.problems(d)
    if bad:
        die("the art direction is not finished:\n- " + "\n- ".join(bad))
    if a.quality == "final":
        ok = _state(d).get("approved_still")
        if not ok:
            die("no approved still yet. Render a draft, show it to the user, and run `approve` with their words.")
        if ok["sha"] != _sha(d):
            die("scene.py or the settings changed after the approval. Show the user a new draft first.")
    n = a.out or os.path.join(d, "renders", "_".join(x for x in (
        "clay" if a.clay else "", a.quality, a.variant or "", f"t{a.time:g}" if a.time else "", time.strftime("%H%M%S")) if x) + ".png")
    args = ["still", d, os.path.join(ROOT, "library"), n, "--quality", a.quality, "--time", a.time]
    args += ["--clay"] if a.clay else []
    args += ["--variant", a.variant] if a.variant else []
    sha = _sha(d)  # before rendering: the file may be edited while Blender works
    if stage(*args):
        die("the render failed; the end of Blender's log is above.")
    st = _state(d).get("renders", {})
    st[os.path.relpath(os.path.abspath(n), d)] = {"sha": sha, "quality": a.quality, "clay": a.clay, "variant": a.variant}
    _state(d, renders=st)
    print("image:", os.path.relpath(n))


def cmd_approve(a):
    d = piece_dir(a.piece)
    if len(a.words.strip()) < 2:
        die("--words must be what the user actually said about this image.")
    key = os.path.relpath(os.path.abspath(a.file), d)
    r = _state(d).get("renders", {}).get(key)
    if not r:
        die(f"{a.file} was not rendered by this tool for this piece.")
    if r.get("clay"):
        die("a grey model approves the shape only. Approve a draft with materials and light.")
    if r["quality"] == "preview":
        die("a preview is too small to say yes to. Render a draft and show that one.")
    if r["sha"] != _sha(d):
        die("the scene changed after this image was made. Render it again and show the new one.")
    if r.get("variant"):
        die("this is a variant. Make it the default in scene.py, render the draft again and approve that.")
    kind = "approved_motion" if a.file.endswith(".mp4") else "approved_still"
    _state(d, **{kind: {"file": key, "sha": r["sha"], "words": a.words, "when": time.strftime("%Y-%m-%d %H:%M")}})
    print(kind.replace("_", " "), "->", key)


def _count(d):
    s = direction.settings(d)
    return max(1, round(s["seconds"] * s["fps"])), s


def cmd_motion(a):
    d = piece_dir(a.piece)
    if direction.settings(d)["deliverable"] != "animation":
        die('settings say this piece is not an animation ("deliverable").')
    if not _state(d).get("approved_still"):
        die("approve a still before animating.")
    out, sha = os.path.join(d, "renders", "motion"), _sha(d)
    shutil.rmtree(out, ignore_errors=True)
    if stage("frames", d, os.path.join(ROOT, "library"), out, "--quality", "motion"):
        die("the render failed; the end of Blender's log is above.")
    mp4 = os.path.join(d, "renders", f"motion_{time.strftime('%H%M%S')}.mp4")
    _join(out, mp4, direction.settings(d)["fps"] // 2 or 1)
    st = _state(d).get("renders", {})
    st[os.path.relpath(mp4, d)] = {"sha": sha, "quality": "motion"}
    _state(d, renders=st)
    pick = sorted(glob.glob(os.path.join(out, "*.png")))
    step = max(1, len(pick) // 16)
    stage("sheet", mp4[:-4] + "_sheet.png", *pick[::step][:16])
    print("movie:", os.path.relpath(mp4), "\nsheet:", os.path.relpath(mp4[:-4] + "_sheet.png"))


def cmd_gate(a):
    d = piece_dir(a.piece)
    n, s = _count(d)
    sha = _sha(d)
    out = os.path.join(d, "renders", "gate")
    shutil.rmtree(out, ignore_errors=True)
    lib = os.path.join(ROOT, "library")
    moves = os.path.join(out, "moves.json")
    if stage("moves", d, lib, moves):
        die("could not read MOVES from scene.py.")
    moves = json.load(open(moves))
    if not moves:
        die('scene.py has no MOVES. List what must change on screen, for example MOVES = [("the lid opens", 0.0, 1.5)].')
    bad = 0
    for i, (what, t0, t1) in enumerate(moves):
        fa, fb = (min(n - 1, max(0, round(t * s["fps"]))) for t in (t0, t1))
        seq, alone = os.path.join(out, f"{i}_sequence"), os.path.join(out, f"{i}_alone")
        if stage("frames", d, lib, seq, "--quality", "gate", "--only", f"{fa},{fb}", quiet=True) or \
           stage("frames", d, lib, alone, "--quality", "gate", "--only", fb, quiet=True):
            die("the gate render failed; the end of Blender's log is above.")
        A, B, C = (os.path.join(p, f"{f:05d}.png") for p, f in ((seq, fa), (seq, fb), (alone, fb)))
        res = os.path.join(out, f"{i}.json")
        if stage("compare", res, A, B, C, os.path.join(out, f"{i}_look.png"), quiet=True):
            die("could not compare the gate frames.")
        r = json.load(open(res))
        same, moved = r["same_frame_db"] >= 40, r["change_db"] < 40
        bad += not (same and moved)
        print(f"{'pass' if same and moved else 'FAIL'}  {what}: "
              f"frame {fb} in sequence vs alone {r['same_frame_db']:.0f} dB (needs 40+)"
              f"{'' if same else ' -> something is stuck from an earlier frame'}; "
              f"frames {fa} and {fb} {'differ' if moved else 'ARE THE SAME, nothing moved'}"
              f"  [{os.path.relpath(os.path.join(out, f'{i}_look.png'))}]")
    _state(d, gate=None if bad else {"sha": sha, "when": time.strftime("%Y-%m-%d %H:%M"), "host": platform.node()})
    print("GATE " + ("FAILED: fix it before any long render" if bad else
          "passed. Now LOOK at each *_look.png: camera movement alone does not count as the thing moving."))
    sys.exit(1 if bad else 0)


def cmd_frames(a):
    d = piece_dir(a.piece)
    st, sha = _state(d), _sha(d)
    for key, how in (("approved_motion", "show the `motion` movie and run `approve`"), ("gate", "run `gate`")):
        if not st.get(key) or st[key]["sha"] != sha:
            die(f"{key.replace('_', ' ')} is missing or older than the scene: {how} first.")
    if st["gate"]["host"] != platform.node():
        die("the gate passed on another computer. Run it on the one that renders the final.")
    out = os.path.join(d, "renders", "final")
    mark = os.path.join(out, "scene.txt")
    if os.path.exists(mark) and open(mark).read() != sha:
        old = out + "_" + time.strftime("%Y%m%d_%H%M%S")
        os.rename(out, old)
        print("frames from an older scene moved to", os.path.relpath(old))
    os.makedirs(out, exist_ok=True)
    open(mark, "w").write(sha)
    n, s = _count(d)
    t0, made = time.time(), 0
    block = max(1, min(n, round(s["fps"] * 2)))  # stop and look every two seconds of film
    for i in range(0, n, block):
        want = list(range(i, min(n, i + block)))
        files = [os.path.join(out, f"{f:05d}.png") for f in want]
        if all(os.path.exists(f) for f in files):
            continue
        if stage("frames", d, os.path.join(ROOT, "library"), out, "--quality", "film", "--only", ",".join(map(str, want))):
            die("the render failed; run the same command to continue where it stopped.")
        look = os.path.join(out, f"look_{i:05d}.png")
        stage("sheet", look, *[files[round(j * (len(files) - 1) / 4)] for j in range(5)], quiet=True)
        print(f"frames {i} to {want[-1]} of {n - 1} done. Compare {os.path.relpath(look)} with the approved movie.", flush=True)
        made += len(want)
        left = sum(not os.path.exists(os.path.join(out, f"{f:05d}.png")) for f in range(n))
        if left:
            print(f"at this pace, {left} frames left take about {left * (time.time() - t0) / made / 3600:.1f} hours", flush=True)
        if a.one_block:
            print("stopped after one block, as asked. Run again to continue.")
            return
    print("all frames done. Run `movie`, then watch the file.")


def _join(folder, mp4, fps):
    if not shutil.which("ffmpeg"):
        die("ffmpeg is needed to make a video file. The frames are ready in " + os.path.relpath(folder))
    first = min(int(os.path.basename(f)[:5]) for f in glob.glob(os.path.join(folder, "[0-9]*.png")))
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", str(first),
                        "-i", os.path.join(folder, "%05d.png"), "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-crf", "16",
                        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-movflags", "+faststart", mp4], capture_output=True, text=True)
    if r.returncode:
        die("ffmpeg failed: " + r.stderr[-500:])


def cmd_movie(a):
    d = piece_dir(a.piece)
    n, s = _count(d)
    out = os.path.join(d, "renders", "final")
    miss = [i for i in range(n) if not os.path.exists(os.path.join(out, f"{i:05d}.png"))]
    if miss:
        die(f"{len(miss)} frames are missing (first: {miss[0]}). Run `frames`.")
    mp4 = os.path.join(d, "renders", f"{a.piece}.mp4")
    _join(out, mp4, s["fps"])
    pick = [os.path.join(out, f"{i:05d}.png") for i in range(0, n, max(1, s["fps"] // 4))]
    for j in range(0, len(pick), 24):
        stage("sheet", f"{mp4[:-4]}_sheet{j // 24 + 1}.png", *pick[j:j + 24], quiet=True)
    print("movie:", os.path.relpath(mp4), "\nLook at the sheets (4 frames per second) and tick off every item in MOVES before saying it is done.")


def cmd_balls(a):
    cat = sources.catalog(ROOT)
    names = a.names or [n for n, m in cat.items() if m["type"] == "material"]
    miss = [n for n in names if n not in cat]
    if miss or not names:
        die("not in the library: " + ", ".join(miss) if miss else "the library is empty; use `search` and `get`.")
    out = os.path.join(ROOT, "library", "balls")
    if stage("balls", os.path.join(ROOT, "library"), out, *names):
        die("the preview failed; the end of Blender's log is above.")
    print("sheet, left to right:", ", ".join(names), "\nimage:", os.path.relpath(os.path.join(out, "sheet.png")))


def main():
    p = argparse.ArgumentParser(prog="r3d", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def c(name, fn, *args):
        q = sub.add_parser(name)
        for flags, kw in args:
            q.add_argument(*flags, **kw)
        q.set_defaults(fn=fn)

    A = lambda *f, **k: (f, k)
    piece = A("piece")
    c("doctor", cmd_doctor)
    c("setup", cmd_setup, A("--yes", action="store_true"))
    c("new", cmd_new, piece, A("--blank", action="store_true"))
    c("check", cmd_check, piece)
    c("search", lambda a: sources.cmd_search(ROOT, a), A("query"), A("--type", default="material", choices=["material", "hdri", "model"]),
      A("--limit", type=int, default=12), A("--thumbs", action="store_true"))
    c("get", lambda a: sources.cmd_get(ROOT, a), A("ref"), A("--as", dest="name"), A("--res", default="2k", choices=["1k", "2k", "4k"]))
    c("starter", lambda a: sources.cmd_starter(ROOT, a), A("names", nargs="*"), A("--res", default="2k", choices=["1k", "2k", "4k"]))
    c("add", lambda a: sources.cmd_add(ROOT, a), A("name"), A("folder"), A("--license", required=True), A("--author", required=True),
      A("--url", required=True), A("--width", type=float), A("--type", default="material", choices=["material", "hdri", "model"]))
    c("library", lambda a: sources.cmd_library(ROOT, a))
    c("credits", lambda a: sources.cmd_credits(ROOT, a))
    c("balls", cmd_balls, A("names", nargs="*"))
    c("still", cmd_still, piece, A("--quality", default="draft", choices=["preview", "draft", "final"]), A("--clay", action="store_true"),
      A("--time", type=float, default=0.0), A("--variant"), A("--out"))
    c("approve", cmd_approve, piece, A("file"), A("--words", required=True))
    c("motion", cmd_motion, piece)
    c("gate", cmd_gate, piece)
    c("frames", cmd_frames, piece, A("--one-block", action="store_true"))
    c("movie", cmd_movie, piece)
    c("sheet", lambda a: sys.exit(stage("sheet", a.out, *a.images)), A("out"), A("images", nargs="+"))
    c("look", lambda a: sys.exit(stage("look", a.image, *a.box)), A("image"), A("box", nargs=4, type=float, metavar="PX"))
    c("log", lambda a: direction.log(ROOT, a.piece, a.theme, a.note), piece, A("--theme", required=True), A("--note", required=True))
    a = p.parse_args()
    try:
        a.fn(a)
    except (sources.SourceError, direction.DirectionError) as e:
        die(str(e))


if __name__ == "__main__":
    main()
