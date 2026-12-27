"""Find and download materials, light and models from sources with a clear licence, and keep the catalogue.

Poly Haven (API) and ambientCG (API v3) publish everything as CC0 1.0. Both were checked on their licence pages:
https://polyhaven.com/license and https://docs.ambientcg.com/license/
"""
import hashlib, io, json, os, re, shutil, ssl, subprocess, tempfile, time, urllib.error, urllib.parse, urllib.request, zipfile

AGENT = "awesome-3d-plugin/1.0"  # Poly Haven's API terms ask for a unique name; it says nothing about the user
PH, ACG = "https://api.polyhaven.com", "https://ambientcg.com/api/v3/assets"
CC0 = "CC0 1.0"
MAX_BYTES = 600 * 2 ** 20
IMG = (".jpg", ".jpeg", ".png", ".exr", ".tif", ".tiff", ".webp")

# Which map a file or an API key is. Order matters: "nor_dx" must never be taken for the normal map we use.
KINDS = [("normal", r"nor(mal)?[_-]?gl"), (None, r"nor(mal)?[_-]?dx|^arm$|_arm[_.]|preview|thumb"), ("normal", r"normal"),
         ("roughness", r"rough"), ("height", r"disp|height|bump"), ("metalness", r"metal(ness|lic)?([_.\-]|$)"),
         ("ao", r"ambient|(^|_)ao([_.]|$)"), ("opacity", r"opacity|alpha|mask"), ("emission", r"emissi"),
         ("color", r"diff|albedo|base_?col|colou?r|(^|_)col(_\d+)?([_.]|$)")]


class SourceError(Exception):
    pass


# ---------------------------------------------------------------- network
def fetch(url, limit=MAX_BYTES):
    if not url.startswith("https://"):
        raise SourceError(f"refusing an address that is not https: {url}")
    host = urllib.parse.urlsplit(url).hostname
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read(limit + 1)
    except urllib.error.HTTPError as e:
        raise SourceError(f"{host} answered {e.code}" + (" (not found)" if e.code == 404 else ""))
    except (urllib.error.URLError, OSError) as e:
        why = getattr(e, "reason", e)
        if isinstance(why, ssl.SSLError) and shutil.which("curl"):  # Python on macOS often has no certificates; curl does
            r = subprocess.run(["curl", "-fsSL", "--proto", "=https", "--max-time", "600", "-A", AGENT, url], capture_output=True)
            if r.returncode:
                raise SourceError(f"{host} could not be reached ({r.stderr.decode(errors='replace').strip()[:160]})")
            data = r.stdout
        else:
            raise SourceError(f"{host} could not be reached ({why})")
    if len(data) > limit:
        raise SourceError(f"the file at {host} is larger than {limit // 2 ** 20} MB")
    return data


def fetch_json(url):
    try:
        return json.loads(fetch(url))
    except ValueError:
        raise SourceError(f"{urllib.parse.urlsplit(url).hostname} did not answer with JSON; its API may have changed")


def reachable():
    for name, url in (("Poly Haven", PH + "/types"), ("ambientCG", ACG + "?limit=1")):
        try:
            fetch(url)
            yield name, True, ""
        except SourceError as e:
            yield name, False, str(e)


# ---------------------------------------------------------------- catalogue
def _cat(root):
    return os.path.join(root, "library", "catalog.json")


def catalog(root):
    if not os.path.exists(_cat(root)):
        return {}
    with open(_cat(root), encoding="utf-8") as f:
        return json.load(f)


def _save(root, name, entry, files):
    """files: {map name: (extension, bytes)}. Written to a side folder first, so a failure leaves nothing half done."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        raise SourceError("name materials with lowercase letters, digits, hyphens and underscores.")
    lib = os.path.join(root, "library")
    os.makedirs(lib, exist_ok=True)
    cat = catalog(root)
    if name in cat and cat[name]["url"] != entry["url"]:
        raise SourceError(f"{name!r} is already in the library, from {cat[name]['url']}. Use another name.")
    tmp = tempfile.mkdtemp(dir=lib)
    entry["maps"] = {}
    for kind, (ext, data) in files.items():
        entry["maps"][kind] = kind + ext
        with open(os.path.join(tmp, kind + ext), "wb") as f:
            f.write(data)
    dst = os.path.join(lib, name)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.replace(tmp, dst)
    os.chmod(dst, 0o755)
    cat[name] = entry
    with open(_cat(root), "w", encoding="utf-8") as f:
        json.dump(dict(sorted(cat.items())), f, indent=2, ensure_ascii=False)
    w = entry.get("width_m")
    size = "" if entry["type"] != "material" else f", {w * 100:g} cm wide in reality" if w else ", REAL WIDTH UNKNOWN: pass width= in the scene"
    print(f"{name}: {', '.join(entry['maps'])} ({entry['source']}, {entry['author']}, {entry['license']}{size})")


def _entry(kind, source, ref, url, author, licence, width=None, **more):
    return {"type": kind, "source": source, "id": ref, "url": url, "author": author, "license": licence, "width_m": width,
            "added": time.strftime("%Y-%m-%d"), **more}


def kind_of(name):
    n = name.lower()
    for kind, rx in KINDS:
        if re.search(rx, n):
            return kind
    return None


# ---------------------------------------------------------------- search
def _ph_search(q, kind, limit):
    t = {"material": "textures", "hdri": "hdris", "model": "models"}[kind]
    words, hits = [w for w in re.split(r"\W+", q.lower()) if w], []
    for slug, a in fetch_json(f"{PH}/assets?type={t}").items():
        strong = f"{slug} {a.get('name', '')}".lower()
        weak = " ".join([*a.get("categories", []), *a.get("tags", []), str(a.get("category") or "")]).lower()
        score = sum(3 if w in strong else 1 if w in weak else -4 for w in words)
        if score > 0:
            hits.append((score, a.get("download_count", 0), slug, a))
    hits.sort(key=lambda h: h[:2], reverse=True)
    for _, _, slug, a in hits[:limit]:
        dim = a.get("dimensions") or []
        yield {"ref": f"polyhaven:{slug}", "name": a.get("name", slug), "width_m": round(dim[0] / 1000, 3) if kind == "material" and dim else None,
               "author": ", ".join(a.get("authors", {})), "page": f"https://polyhaven.com/a/{slug}", "thumb": a.get("thumbnail_url")}


def _acg_search(q, kind, limit):
    t = {"material": "material", "hdri": "hdri", "model": "3d-model"}[kind]
    url = f"{ACG}?{urllib.parse.urlencode({'type': t, 'q': q, 'sort': 'popular', 'limit': limit, 'include': 'dimensions,thumbnails'})}"
    for a in fetch_json(url).get("assets", []):
        th = a.get("thumbnails") or {}
        yield {"ref": f"ambientcg:{a['id']}", "name": a["id"], "width_m": _acg_width(a), "author": "ambientCG",
               "page": f"https://ambientcg.com/a/{a['id']}", "thumb": th.get("256-JPG-FFFFFF") or th.get("256-PNG")}


def _acg_width(a):
    w = (a.get("dimensions") or {}).get("width") or 0  # centimetres; 0 means they did not measure it
    return round(w / 100, 3) or None


def cmd_search(root, a):
    rows, errors = [], []
    for fn in (_ph_search, _acg_search):
        try:
            rows += list(fn(a.query, a.type, a.limit))
        except SourceError as e:
            errors.append(str(e))
    for e in errors:
        print("note:", e)
    if not rows:
        raise SourceError("nothing found." + (" No source answered: it is the connection, not your words. Go on with the procedural "
                          "materials in kit.py, or with files the user gives you." if len(errors) == 2 else " Try one plain word, such as `linen` or `brass`."))
    for r in rows:
        w = f"{r['width_m'] * 100:g} cm" if r["width_m"] else "size ?" if a.type == "material" else ""
        print(f"{r['ref']:<44} {w:<9} {r['name']}  ({r['author']})  {r['page']}")
    if a.thumbs:
        d = os.path.join(root, "library", "thumbs")
        os.makedirs(d, exist_ok=True)
        for r in rows:
            if r["thumb"]:
                f = os.path.join(d, r["ref"].replace(":", "_") + (".webp" if "webp" in r["thumb"] else os.path.splitext(urllib.parse.urlsplit(r["thumb"]).path)[1] or ".png"))
                try:
                    open(f, "wb").write(fetch(r["thumb"], 5 * 2 ** 20))
                except SourceError as e:
                    print("note:", e)
        print("thumbnails:", os.path.relpath(d), "(open them; never choose a material by its name)")


# ---------------------------------------------------------------- download
def _ph_get(root, slug, name, res):
    info = fetch_json(f"{PH}/info/{slug}")
    tree = fetch_json(f"{PH}/files/{slug}")
    kind = {0: "hdri", 1: "material", 2: "model"}.get(info.get("type"))
    who = ", ".join(info.get("authors", {})) or "Poly Haven"
    e = _entry(kind, "Poly Haven", slug, f"https://polyhaven.com/a/{slug}", who, CC0)

    def grab(f):
        data = fetch(f["url"])
        if f.get("md5") and hashlib.md5(data).hexdigest() != f["md5"]:
            raise SourceError(f"{slug}: the download arrived damaged, try again")
        return os.path.splitext(urllib.parse.urlsplit(f["url"]).path)[1], data

    def level(node):  # the size asked for, else the nearest below, else the smallest there is
        have = sorted(node, key=lambda r: int(re.sub(r"\D", "", r) or 0))
        return node[res] if res in node else node[([r for r in have if int(re.sub(r"\D", "", r) or 0) <= int(res[0])] or have[:1])[-1]]

    if kind == "hdri":
        n = level(tree["hdri"])
        return _save(root, name, e, {"hdri": grab(n.get("hdr") or n["exr"])})
    if kind == "model":
        g = level(tree["gltf"])["gltf"]
        d = os.path.join(root, "library", name)
        _save(root, name, e, {"model": grab(g)})
        for rel, f in (g.get("include") or {}).items():
            p = os.path.normpath(os.path.join(d, rel))
            if not p.startswith(os.path.abspath(d) + os.sep) and not p.startswith(os.path.normpath(d) + os.sep):
                raise SourceError(f"{slug}: unsafe path in the model")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(grab(f)[1])
        return None
    e["width_m"] = round(info["dimensions"][0] / 1000, 3) if info.get("dimensions") else None
    files = {}
    for key, node in tree.items():
        k = kind_of(key)
        if k and k not in files and isinstance(node, dict):
            n = level(node)
            f = n.get("png") if k == "height" and n.get("png") else n.get("jpg") or n.get("png")  # 8-bit height shows steps
            if f:
                files[k] = grab(f)
    return _save(root, name, e, files)


def _acg_get(root, ref, name, res):
    url = f"{ACG}?{urllib.parse.urlencode({'id': ref, 'include': 'downloads,dimensions'})}"
    a = next((x for x in fetch_json(url).get("assets", []) if x["id"].lower() == ref.lower()), None)
    if not a:
        raise SourceError(f"ambientCG has no asset called {ref}")
    opts = {d["attributes"].upper(): d for d in a.get("downloads", []) if d.get("extension") == "zip"}
    pick = opts.get(f"{res.upper()}-JPG") or opts.get(f"{res.upper()}-PNG") or opts.get("1K-JPG") or next(iter(opts.values()), None)
    if not pick:
        raise SourceError(f"{ref} has no download this tool understands; open https://ambientcg.com/a/{a['id']}")
    files, hdr = {}, None
    with zipfile.ZipFile(io.BytesIO(fetch(pick["url"]))) as z:
        if sum(i.file_size for i in z.infolist()) > 4 * MAX_BYTES:
            raise SourceError(f"{ref}: the archive is too large")
        for i in z.infolist():
            base = os.path.basename(i.filename)
            ext = os.path.splitext(base)[1].lower()
            k = kind_of(os.path.splitext(base)[0].split(a["id"])[-1])  # "Wood051_2K-JPG_Color" -> "_2K-JPG_Color"
            if ext in (".hdr", ".exr") and re.search("hdri", a["id"], re.I):
                hdr = hdr or (ext, z.read(i))
            elif k and k not in files and ext in IMG:
                files[k] = (ext, z.read(i))
    if hdr:
        return _save(root, name, _entry("hdri", "ambientCG", a["id"], f"https://ambientcg.com/a/{a['id']}", "ambientCG", CC0), {"hdri": hdr})
    if "color" not in files:
        raise SourceError(f"{ref} is not a tiling material; open https://ambientcg.com/a/{a['id']} and use `add`")
    return _save(root, name, _entry("material", "ambientCG", a["id"], f"https://ambientcg.com/a/{a['id']}", "ambientCG", CC0, _acg_width(a)), files)


def get(root, ref, name=None, res="2k"):
    src, _, ident = ref.partition(":")
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", ident or ""):
        raise SourceError("write the reference as source:id, for example polyhaven:oak_veneer_01 or ambientcg:Marble012")
    fn = {"polyhaven": _ph_get, "ambientcg": _acg_get}.get(src.lower())
    if not fn:
        raise SourceError(f"unknown source {src!r}; for any other site download the files, read the licence, and use `add`")
    return fn(root, ident, name or ident.lower(), res)


def cmd_get(root, a):
    get(root, a.ref, a.name, a.res)


def cmd_starter(root, a):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "starter.json"), encoding="utf-8") as f:
        packs = json.load(f)
    flat = {n: r for g in packs.values() for n, r in g.items()}
    if not a.names:
        for g, items in packs.items():
            print(f"{g}: " + ", ".join(items))
        print("fetch with: starter NAME ...")
        return
    bad = [n for n in a.names if n not in flat]
    if bad:
        raise SourceError("not a starter material: " + ", ".join(bad))
    failed = []
    for n in a.names:
        try:
            get(root, flat[n], n, a.res)
        except SourceError as e:
            failed.append(f"{n}: {e}")
    if failed:
        raise SourceError("\n".join(failed))


# ---------------------------------------------------------------- anything from elsewhere
def cmd_add(root, a):
    lic = a.license.strip()
    if not lic or re.search(r"\b(unknown|none|\?)\b", lic, re.I):
        raise SourceError("without a known licence it does not enter the library.")
    if re.search(r"\bN[CD]\b|non.?commercial|no.?deriv|editorial", lic, re.I):
        raise SourceError(f"{lic} does not allow commercial or changed use. Find another one, or ask the owner.")
    if not a.url.startswith("https://"):
        raise SourceError("--url must be the https page where the licence can be read.")
    src = os.path.abspath(a.folder)
    if a.type != "material":
        if not os.path.isfile(src):
            raise SourceError("give the file itself for an hdri or a model (.glb is best: one file with its textures).")
        files = {a.type: (os.path.splitext(src)[1].lower(), open(src, "rb").read())}
    else:
        files = {}
        for f in sorted(os.listdir(src)):
            k = kind_of(os.path.splitext(f)[0])
            if k and k not in files and f.lower().endswith(IMG):
                files[k] = (os.path.splitext(f)[1].lower(), open(os.path.join(src, f), "rb").read())
        if "color" not in files:
            raise SourceError("no colour map found; name the files color, normal_gl, roughness, height, metalness.")
    _save(root, a.name, _entry(a.type, urllib.parse.urlsplit(a.url).hostname, a.name, a.url, a.author, lic, a.width), files)


def cmd_library(root, a):
    c = catalog(root)
    for n, m in c.items():
        w = f"{m['width_m'] * 100:g} cm" if m.get("width_m") else ""
        print(f"{n:<26} {m['type']:<9} {w:<8} {m['license']:<10} {m['author']}  {m['url']}")
    if not c:
        print("the library is empty")


def cmd_credits(root, a):
    c = catalog(root)
    free = lambda m: re.match(r"(CC0|public domain)", m["license"], re.I)
    row = lambda n, m: f"- {n}: {m['author']}, {m['license']}, {m['url']}"
    must, rest = [row(n, m) for n, m in c.items() if not free(m)], [row(n, m) for n, m in c.items() if free(m)]
    body = "# Credits\n\n## Must be credited wherever the piece is published\n" + ("\n".join(must) or "None.") + \
           "\n\n## Free of obligation, credited out of courtesy\n" + ("\n".join(rest) or ("None." if c else "None: the library is empty, every material was made in the scene.")) + "\n"
    with open(os.path.join(root, "CREDITS.md"), "w", encoding="utf-8") as f:
        f.write(body)
    print(body)
