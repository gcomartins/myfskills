# Edit, sound and delivery

Taste is in the art direction (`house-style.md`, or what the user defined). This is only what holds for any style.

## Order
Sound that leads (music or voice) comes before the animation, because it sets the times. Pick a tempo that falls on whole
frames: at 30 fps, 75, 90, 100 or 120 beats per minute. New information enters on a beat. Leave one breath without music.

## Text over 3D
- Add titles after the render, as a layer: sharp, exact colour, easy to correct.
- The previous line leaves before the next one enters. Nothing passes over anything else.
- Keep text inside the safe area of the format, and check it on a phone. In vertical video, the bottom third and the right
  edge are covered by buttons.
- The first second already moves. No logo opening.

## Vertical, square and wide
Recompose for each one (`size` and `at` in the scene). Don't crop the wide version.

## Sound
- An effect confirms that something touched, closed or arrived. One per action, well below the music. If people notice the
  effect, it is loud.
- Licence for every track and sample, written next to the file.
- Loudness of the final file: about -14 LUFS, true peak up to -1.5 dBTP, 48 kHz.
- Listen on a phone speaker, on headphones, and muted.

```bash
# add a finished track without rendering again
ffmpeg -i piece.mp4 -i track.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out.mp4
# measure, then apply loudness with the numbers of the first pass
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
ffmpeg -i mix.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=A:measured_TP=B:measured_LRA=C:measured_thresh=D:offset=E:linear=true" -ar 48000 master.wav
# light copy
ffmpeg -i piece.mp4 -vf scale=720:-2 -c:v libx264 -crf 25 -maxrate 4M -bufsize 8M -pix_fmt yuv420p -c:a aac -movflags +faststart light.mp4
# flashing that can harm people: look at the stretch if any value passes 3
ffmpeg -i piece.mp4 -vf "photosensitivity=bypass=1,metadata=print:file=-" -f null -
```

## A still that moves a little, cheaply
When hours of render don't fit: keep the camera fixed, render the background once, and animate only a layer (light, screen,
text) over it. Or move slowly over a still rendered 20% larger than the frame.

## Clips and voices made by AI
Show the price and wait for a yes before generating. Label realistic AI video or voice where the platform asks for it. Never
for a real person's face or voice, and never for the user's own interface, text or logo.
