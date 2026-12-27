"""Fast tests without network and without Blender: python3 -m unittest discover plugins/awesome-3d/tests"""
import hashlib, io, json, os, sys, tempfile, unittest, zipfile

sys.dont_write_bytecode = True
SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
sys.path.insert(0, SCRIPTS)
import direction, sources  # noqa: E402


def zipped(**files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n.replace("__", "."), d)
    return b.getvalue()


def slurp(p, mode="r"):
    with open(p, mode) as f:
        return f.read()


class Web:
    """Answers with the shapes the two services use (read from their live APIs in December 2026)."""

    def __init__(self):
        f = lambda n: {"url": f"https://dl.polyhaven.org/{n}", "size": 3, "md5": hashlib.md5(n.encode()).hexdigest()}
        tex = lambda k: {"1k": {"jpg": f(f"{k}_1k.jpg"), "png": f(f"{k}_1k.png")}, "2k": {"jpg": f(f"{k}_2k.jpg"), "png": f(f"{k}_2k.png")}}
        self.files = {"Diffuse": tex("diff"), "nor_gl": tex("nor_gl"), "nor_dx": tex("nor_dx"), "arm": tex("arm"), "AO": tex("ao"),
                      "Displacement": tex("disp"), "Rough": tex("rough"), "blend": {"1k": {"blend": f("x.blend")}}}
        self.calls = []

    def __call__(self, url, limit=0):
        self.calls.append(url)
        if url.endswith("/info/oak"):
            return json.dumps({"type": 1, "name": "Oak", "authors": {"Ann": "All"}, "dimensions": [1830.00004, 1830]}).encode()
        if url.endswith("/files/oak"):
            return json.dumps(self.files).encode()
        if url.endswith("/info/room"):
            return json.dumps({"type": 0, "authors": {"Bo": "All"}}).encode()
        if url.endswith("/files/room"):
            return json.dumps({"hdri": {"1k": {"hdr": self.files["Diffuse"]["1k"]["jpg"], "exr": {}}}}).encode()
        if "/assets?type=textures" in url:
            return json.dumps({"rough_linen": {"name": "Rough Linen", "authors": {"C": ""}, "tags": ["cloth"], "dimensions": [300, 300], "download_count": 5},
                               "brick": {"name": "Brick", "authors": {}, "tags": ["linen"], "dimensions": [2000, 2000], "download_count": 99}}).encode()
        if "ambientcg.com/api" in url:
            return json.dumps({"assets": [{"id": "Wood051", "dimensions": {"width": 80, "height": 80, "depth": 0}, "downloads": [
                {"attributes": "1K-JPG", "extension": "zip", "url": "https://ambientcg.com/get?file=Wood051_1K-JPG.zip"},
                {"attributes": "2K-JPG", "extension": "zip", "url": "https://ambientcg.com/get?file=Wood051_2K-JPG.zip"}]}]}).encode()
        if "Wood051" in url:
            return zipped(**{"Wood051_2K-JPG_Color__jpg": "c", "Wood051_2K-JPG_NormalGL__jpg": "gl", "Wood051_2K-JPG_NormalDX__jpg": "dx",
                             "Wood051_2K-JPG_Roughness__jpg": "r", "Wood051_2K-JPG_Displacement__jpg": "h", "Wood051__usdc": "u", "../../evil_Color__jpg": "bad"})
        return url.replace("https://dl.polyhaven.org/", "").encode()


class Sources(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.old, sources.fetch = sources.fetch, Web()

    def tearDown(self):
        sources.fetch = self.old
        self.tmp.cleanup()

    def read(self, *p):
        return slurp(os.path.join(self.root, "library", *p), "rb")

    def test_poly_haven_material(self):
        sources.get(self.root, "polyhaven:oak", "oak")
        m = sources.catalog(self.root)["oak"]
        self.assertEqual((m["width_m"], m["license"], m["author"]), (1.83, "CC0 1.0", "Ann"))
        self.assertEqual(self.read("oak", m["maps"]["normal"]), b"nor_gl_2k.jpg")  # never the DirectX one
        self.assertEqual(self.read("oak", m["maps"]["height"]), b"disp_2k.png")
        self.assertEqual(set(m["maps"]), {"color", "normal", "ao", "height", "roughness"})

    def test_size_that_does_not_exist_falls_back(self):
        sources.get(self.root, "polyhaven:oak", "oak", "4k")
        self.assertEqual(self.read("oak", "color.jpg"), b"diff_2k.jpg")

    def test_damaged_download_is_refused(self):
        sources.fetch.files["Rough"]["2k"]["jpg"]["md5"] = "0" * 32
        with self.assertRaises(sources.SourceError):
            sources.get(self.root, "polyhaven:oak")
        self.assertEqual(sources.catalog(self.root), {})

    def test_light(self):
        sources.get(self.root, "polyhaven:room")
        self.assertEqual(sources.catalog(self.root)["room"]["type"], "hdri")

    def test_ambientcg(self):
        sources.get(self.root, "ambientcg:Wood051", "walnut")
        m = sources.catalog(self.root)["walnut"]
        self.assertEqual(m["width_m"], .8)
        self.assertEqual(self.read("walnut", m["maps"]["normal"]), b"gl")
        self.assertFalse(os.path.exists(os.path.join(self.root, "..", "evil_Color.jpg")))

    def test_search_prefers_the_name(self):
        self.assertEqual([r["ref"] for r in sources._ph_search("linen", "material", 5)], ["polyhaven:rough_linen", "polyhaven:brick"])

    def test_licences(self):
        a = type("A", (), dict(name="x", folder=self.root, author="B", url="https://example.com/x", width=None, type="material"))
        for bad in ("CC BY-NC 4.0", "unknown", "CC BY-ND 4.0", "Editorial use only"):
            a.license = bad
            with self.assertRaises(sources.SourceError):
                sources.cmd_add(self.root, a)

    def test_starter_references_are_well_formed(self):
        packs = json.loads(slurp(os.path.join(SCRIPTS, "starter.json")))
        names = [n for g in packs.values() for n in g]
        self.assertEqual(len(names), len(set(names)))
        for g in packs.values():
            for r in g.values():
                self.assertRegex(r, r"^(polyhaven|ambientcg):\w+$")


class Approval(unittest.TestCase):
    def test_a_yes_covers_every_file_of_the_piece_but_not_the_renders(self):
        import r3d
        with tempfile.TemporaryDirectory() as t:
            d = direction.new(t, "piece", SCRIPTS)
            sha = r3d._sha(d)
            for harmless in ("state.json", os.path.join("renders", "a.png")):
                with open(os.path.join(d, harmless), "w") as f:
                    f.write("x")
            self.assertEqual(r3d._sha(d), sha)
            with open(os.path.join(d, "label.png"), "w") as f:
                f.write("x")
            self.assertNotEqual(r3d._sha(d), sha)


class Direction(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = direction.new(self.tmp.name, "piece", SCRIPTS, blank=True)
        self.f = os.path.join(self.d, "ART-DIRECTION.md")

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, a, b):
        t = slurp(self.f)
        self.assertIn(a, t)
        with open(self.f, "w") as f:
            f.write(t.replace(a, b))

    def test_unanswered_blocks(self):
        self.assertEqual(len(direction.problems(self.d)), 10)

    def test_every_answer_needs_an_owner(self):
        self.edit("TODO", "Answer.")
        self.assertTrue(all("who decided" in p for p in direction.problems(self.d)))
        self.edit("Answer.", "Answer (user).")
        self.assertEqual(direction.problems(self.d), [])

    def test_house_style_comes_decided(self):
        d = direction.new(self.tmp.name, "house", SCRIPTS)
        asked = [p.split(".")[0] for p in direction.problems(d)]
        self.assertEqual(asked, ["1", "2", "4", "5", "6", "7"])  # the business, never light, lens or mood
        s = direction.settings(d)
        self.assertEqual((s["look"], s["surface"], s["tone"]), ("desk", "oak", "filmic"))

    def test_examples_are_ready(self):
        root = os.path.join(SCRIPTS, "..", "examples")
        for n in ("bakery", "board-game", "dentist", "sunscreen"):
            self.assertEqual(direction.problems(os.path.join(root, n)), [], n)

    def test_bad_settings(self):
        self.edit("TODO", "(user)")
        self.edit('"studio-light"', '"disco"')
        self.edit('"#e9e7e2"', '"red"')
        self.edit('"still"', '"animation"')
        self.assertEqual(len(direction.problems(self.d)), 3)



class Plugin(unittest.TestCase):
    def test_every_skill_reaches_the_script_without_the_variable(self):
        root = os.path.join(SCRIPTS, "..", "skills")   # Codex does not fill ${CLAUDE_PLUGIN_ROOT}
        for n in sorted(os.listdir(root)):
            self.assertIn("`../../scripts/r3d.py`", slurp(os.path.join(root, n, "SKILL.md")), n)
            self.assertTrue(os.path.isfile(os.path.join(root, n, "../../scripts/r3d.py")), n)


if __name__ == "__main__":
    unittest.main()
