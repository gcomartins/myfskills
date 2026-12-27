# Maps, and what to do when a material looks wrong

## Maps
| File | What it does | Colour space |
|---|---|---|
| color | the colour without light | sRGB |
| normal | fine relief; OpenGL (+Y). Never flip green | Non-Color |
| roughness | where it shines and where it doesn't; the most important one | Non-Color |
| height | real relief; needs a dense mesh | Non-Color |
| metalness | metal or not; almost always black or white | Non-Color |
| ao | dirt in the corners; for three.js, not needed in Cycles | Non-Color |
| opacity | holes, lace | Non-Color |

## Finishes that work as a start
- Product metal: roughness .24 to .36, always varied. Polished edge .10. Brushed: anisotropy .6, lines along the part.
- Screen or window glass: roughness .02 to .05. Something behind it to bend, and real thickness.
- Paper and cloth: roughness above .8, visible relief only from close.
- Glazed ceramic: rough body under a clear coat (`k.glaze` does it). A single shiny layer looks like plastic.
- Skin of food: subsurface, uneven colour, no perfect symmetry.

## Problems
| You see | Cause | Do |
|---|---|---|
| plastic | one roughness everywhere, no chamfer | `vary()`, `edge=` or `round=`, bigger lights |
| grey plastic instead of metal | it reflects a white room | dark strips around it: `k.world(bands=.9)`; hide the floor from reflections |
| black metal | nothing to reflect | an environment or a large light in the mirror direction |
| pattern repeating | the part is larger than the scan | turn it, use another scan, or cover the seam with an object |
| pattern too big | width wrong, or the model has no metres in its UV | `width=`, `k.uv_metres()` |
| texture swimming or boiling in a video | too few samples | more samples; look at 24 frames in a row at full size |
| white blown out | pale material under a studio light | lower the light, not the material |
| black glass, black shadow under glass | shadow rays blocked | use `k.glass` or `k.resin`, which let them through |
| cracks at a seam | height pushing the mesh apart | hide the seam, or use only the normal map |
