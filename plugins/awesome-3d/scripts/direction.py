"""ART-DIRECTION.md: create it, read its settings, and say what is still missing."""
import json, os, re, shutil, time


class DirectionError(Exception):
    pass


LOOKS = ("desk", "studio-light", "studio-dark", "window", "overcast", "gels", "custom")
DEFAULTS = {"deliverable": "still", "size": [1080, 1350], "seconds": 0, "fps": 30, "look": "desk", "surface": "oak", "background": "#f3f1ec",
            "accent": None, "lens_mm": 85, "f_stop": None, "tone": "filmic", "grain": 0.011, "bloom": 0.025}


def pieces(root):
    return sorted(n for n in (os.listdir(root) if os.path.isdir(root) else []) if os.path.exists(os.path.join(root, n, "ART-DIRECTION.md")))


def new(root, piece, here, blank=False):
    """blank: every decision comes from the user. Otherwise the house style is already written in."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", piece) or piece == "library":
        raise DirectionError("name the piece with lowercase letters, digits and hyphens, for example `spring-menu`.")
    d = os.path.join(root, piece)
    if os.path.exists(d):
        raise DirectionError(f"{d} already exists.")
    os.makedirs(os.path.join(d, "renders"))
    os.makedirs(os.path.join(root, "library"), exist_ok=True)
    for src, dst, name in (("ART-DIRECTION-blank.md" if blank else "ART-DIRECTION.md", d, "ART-DIRECTION.md"), ("scene.py", d, "scene.py"),
                           ("TASTE.md", root, "TASTE.md"), ("HISTORY.md", root, "HISTORY.md")):
        target = os.path.join(dst, name)
        if not os.path.exists(target):
            shutil.copy(os.path.join(here, "templates", src), target)
    ig = os.path.join(root, ".gitignore")
    if not os.path.exists(ig):
        with open(ig, "w") as f:  # textures and renders never go to git; the catalogue with the licences does
            f.write("renders/\nlibrary/*\n!library/catalog.json\n.venv/\n__pycache__/\n")
    return d


def _text(d):
    with open(os.path.join(d, "ART-DIRECTION.md"), encoding="utf-8") as f:
        return f.read()


def settings(d):
    m = re.search(r"```json settings\n(.*?)```", _text(d), re.S)
    if not m:
        raise DirectionError("ART-DIRECTION.md lost its ```json settings block.")
    try:
        s = json.loads(m.group(1))
    except ValueError as e:
        raise DirectionError(f"the settings block in ART-DIRECTION.md is not valid JSON: {e}")
    return {**DEFAULTS, **s}


def problems(d):
    out = []
    for title, body in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", _text(d), re.S | re.M):
        if "TODO" in body:
            out.append(f"{title.strip()}: not answered yet")
        elif "```json settings" not in body and "optional" not in title.lower() and not re.search(r"\((user|proposed|house)\b", body):
            out.append(f"{title.strip()}: say who decided it, (user), (proposed) or (house)")
    s = settings(d)
    hexa = lambda v: isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)
    if s["look"] not in LOOKS:
        out.append(f"settings.look must be one of {', '.join(LOOKS)}")
    if s["deliverable"] not in ("still", "animation"):
        out.append("settings.deliverable must be still or animation")
    if not (hexa(s["background"]) or s["background"] == "transparent"):
        out.append('settings.background must be a colour such as "#e9e7e2", or "transparent"')
    if s["accent"] is not None and not hexa(s["accent"]):
        out.append("settings.accent must be a colour or null")
    if not (isinstance(s["size"], list) and len(s["size"]) == 2 and all(isinstance(x, int) and 64 <= x <= 8192 for x in s["size"])):
        out.append("settings.size must be [width, height] in pixels")
    if s["tone"] not in ("neutral", "filmic"):
        out.append("settings.tone must be neutral (faithful colours) or filmic (softer highlights)")
    if s["deliverable"] == "animation" and not (s["seconds"] > 0 and isinstance(s["fps"], int) and s["fps"] > 0):
        out.append("an animation needs settings.seconds and a whole number in settings.fps")
    return out


def log(root, piece, theme, note):
    with open(os.path.join(root, "HISTORY.md"), "a", encoding="utf-8") as f:
        f.write(f"| {time.strftime('%Y-%m-%d')} | {piece} | {theme.replace('|', '/')} | {note.replace('|', '/')} |\n")
    print("written to 3d/HISTORY.md")
