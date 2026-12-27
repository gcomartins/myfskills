---
name: awesome-3d-materials
description: >
  Find, download and use real 3D materials (PBR textures), studio light (HDRI) and
  models from Poly Haven and ambientCG, with author, licence and real-world size kept
  in a catalogue, for Blender Cycles and three.js. Use when texturing any 3D object or
  scene; when the user asks for "wood / marble / linen / brass / leather" or "a texture
  like this photo"; when 3D looks like plastic or like a toy; when a texture repeats or
  has the wrong scale; and to check or list the licences and credits of a piece.
---

# Materials

Use matter that was scanned from the real world, at the size it has in the real world. That alone moves a
render from toy to object.

`r3d` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py"`, run from the user's project folder. If that path was not filled in (Codex), it is
`../../scripts/r3d.py`, resolved from the folder of this SKILL.md.

## Find
```bash
r3d library                      # what is already here: look first
r3d starter                      # 45 good starting points by family; `r3d starter oak linen` fetches them
r3d search "linen" --thumbs      # Poly Haven and ambientCG together, with thumbnails to open
r3d search "studio" --type hdri  # light; --type model for objects
r3d get polyhaven:rough_linen --as linen --res 2k
r3d balls linen oak              # the materials on a test object, under the same light
```

- Start from the art direction's words, then the plain English noun: `oak`, not "warm natural wood".
- **Choose with your eyes.** Open the thumbnails, then the `balls` sheet. Names lie: "light oak" can be orange.
- From a photo the user sent: name what you see in it (family, colour, finish, size of the grain or thread),
  search for that, and show two candidates next to the photo.
- `2k` is right for almost everything. `4k` only when the material fills the frame in a large final. `1k` for the
  web and tests.
- Show the user the `balls` sheet when the material is the point of the piece, with one recommendation.

## The three roles
One **hero**, one **neutral** that carries it, one **detail** that catches the eye, small. More than that and
nothing leads. Metal and glass are defined by what they reflect; plan their surroundings, not their colour.

## Real size, the mistake that gives 3D away
The catalogue keeps how wide the picture is in reality, and every shape made with the kit has its texture
coordinates in metres, so the scale comes out right by itself:

```python
table = k.table(k.material("oak", turn=90))          # grain along the long side
cup = k.lathe(profile, k.material("porcelain", width=.3))   # the source gave no size: say it
```

When the source did not measure it, the tool refuses until you pass `width`. Judge it against something known:
a linen thread is about 0.6 mm, a leather pore 1 mm, an oak grain line 2 to 5 mm apart, a brick 21 cm. Look at
the result beside the object: threads as thick as a finger mean the width is wrong.

Other handles: `tint` changes the colour and keeps the drawing, `rough` adds or removes shine, `normal=.6`
softens relief, `height=.002` moves the mesh for real (it needs a dense mesh). Grain, brushing and weave follow
the long side of the part. Models from outside need `k.uv_metres(object)` before they get a library material.

## When there is no download
A site can be blocked or down. Don't look for a mirror. `kit.py` has procedural materials at real scale that
hold up at normal distance: `metal`, `wood`, `stone`, `cloth`, `paper`, `glaze`, `clay`, `plastic`, `paint`, `rubber`,
`glass`, `resin`. They are also the better choice for clean metal, glass and flat paint. For wood, leather,
stone and fabric up close, a scan wins; tell the user which one you used.

## Licences
- Poly Haven and ambientCG are CC0: any use, no credit required. The catalogue stores author and page anyway.
- Anything else enters only through `r3d add NAME FOLDER --license ... --author ... --url ...`, after you
  opened the page and read the licence there. Unknown, non-commercial and no-derivatives are refused.
- `CC BY` is fine and **needs the credit where the piece is published**. `r3d credits` writes it down; repeat it
  to the user at delivery.
- Never take textures from search images or from another brand's photos.
- Textures don't go to git. `catalog.json` does, and rebuilds the library.

More about maps, colour spaces and problems: `references/maps-and-problems.md`. In a web page, use
`scripts/threejs/materials.js`, which reads the same catalogue and sizes.
