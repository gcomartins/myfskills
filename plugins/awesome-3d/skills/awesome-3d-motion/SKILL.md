---
name: awesome-3d-motion
description: >
  Animate a 3D scene that already has an approved still, and render it without losing
  hours: what should move, curves and camera, motion preview for approval, a gate that
  proves nothing froze between frames, final frames that can stop and resume, and the
  delivery file. Use for a 3D video, reel, loop, turntable, product film or screen
  animation on a device; before ANY render longer than ten minutes; and when a video
  came out frozen, stuttering, boiling or with a screen stuck on its first state.
---

# Motion

`r3d` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/r3d.py"`, run from the user's project folder. If that path was not filled in (Codex), it is
`../../scripts/r3d.py`, resolved from the folder of this SKILL.md. Animate only what already
works as a still image. A weak frame in movement is a weak film.

## Decide what moves
- House style: read "Movement" and "Sound" in `awesome-3d-art-direction/references/house-style.md` first. In short: start glued to the
  thing, slide, show it whole at the end; the light and leaves move (`k.breeze(t)`), the hero rests.
- One subject per shot moves, for a reason you can say: it opens, it fits, it arrives, it fills. If you remove a
  movement and nobody misses it, it stays removed.
- **Light can move while the object rests.** A highlight running along an edge in 1.2 to 1.8 s is often enough. Don't
  spin an object just because it is 3D.
- Write the time table before the code: second, what changes, what the next shot inherits from it.
- What leaves one shot opens the next. A straight cut in the middle of an action also works. Dissolves hide problems.
- Reading time: three words per second plus one second, counted after the text has stopped.

## Write it
In `ART-DIRECTION.md`: `"deliverable": "animation"`, `seconds`, `fps` (30 is the safe one). In `scene.py`:

```python
MOVES = [("the lid opens", 0.4, 1.6), ("the screen shows the total", 2.0, 2.8)]   # what must visibly change, and when

def frame(k, t):                                    # t in seconds
    k.place(k.lid, z=k.between(t, .4, 1.6, .05, .09), tilt=(k.between(t, .4, 1.6, 0, -35), 0))
    k.show(k.screen_, "states/total.png" if t > 2.2 else "states/start.png")
    k.camera(k.path(t, (0, (0, 0, .04)), (4, (0, 0, .05))), k.path(t, (0, .52), (4, .46)), pitch=12)
```

- **Everything is a function of `t`.** Never add to the previous frame: the render jumps, stops and resumes.
- `k.between` moves and settles; `k.path` passes through many keys without stopping, for cameras. Neither bounces.
- Arrive slowing down, 0.3 to 0.9 s. Leave faster, 0.15 to 0.3 s. Big things move less and longer.
- The camera moves slowly and never stops dead, never a full orbit, never shake.
- Camera with `k.camera` and fixed numbers, not `k.frame`, which would refit at every frame.

## Render it, in this order
| Step | Command | Why |
|---|---|---|
| 1 | `r3d motion PIECE` | the whole film, small, half the frames, plus a contact sheet |
| 2 | look at the sheet and the movie; fix; repeat | jumps, overlaps, dead time |
| 3 | **show it to the user**, then `r3d approve PIECE renders/motion_*.mp4 --words "..."` | the last cheap moment to change |
| 4 | `r3d gate PIECE` | see below |
| 5 | `r3d frames PIECE --one-block` | two seconds of the real thing, and how many hours are left |
| 6 | tell the user the time; then `r3d frames PIECE` | runs in blocks; stop and resume whenever you want |
| 7 | after each block, compare its `look_*.png` with the approved movie at the same second | stop at the first difference |
| 8 | `r3d movie PIECE` | the final file and a sheet with four frames per second |
| 9 | watch the file, or go through every sheet, with `MOVES` in hand | each line must be seen happening |

The tool refuses step 6 without steps 3 and 4 for exactly this version of the scene, on this computer.

## The gate, and why it exists
A renderer can keep in memory the picture or the text of the first frame and repeat it for the whole shot. Loose
frames look perfect; hours later the film has a screen that never changes. So, before any render over ten minutes,
for each line of `MOVES`:

1. render an early and a late frame in the **same** process, small;
2. render the late one again **alone**, in a new process;
3. the two late ones must be the same (40 dB or more in their worst area): if not, something is stuck;
4. early and late must be different: if not, nothing moved.

Then look at each `_look.png`. The machine sees that something changed; only you see that it was the *right* thing and
not just the camera. Changed the scene, the computer or the graphics card? Run it again.

If it fails: give each state its own image file, use `k.show`, and never rewrite the pixels of a loaded image.

This applies to any other renderer too: same frame in sequence and alone, same result.

## Deliver
- One frame rate from start to end. H.264, yuv420p; `r3d movie` does this. A light copy for messaging apps is about
  4 Mbps.
- Watch once without sound: the story must still be clear.
- In your report, say what the gate, the blocks and the final look showed. If you skipped one, say the video was not
  checked.

Sound, titles, vertical formats and the ffmpeg lines: `references/edit-and-sound.md`.
