"""One piece. Units are metres. The camera looks along +Y, +Z is up. Every helper is in kit.py."""

# For an animation: what must visibly change, and between which seconds. The gate checks each line.
MOVES = []


def build(k):
    """Create the objects, the light and the camera once."""
    k.light()  # the look and background chosen in ART-DIRECTION.md, scaled to the subject
    cup = k.lathe([(0, 0), (.030, 0), (.034, .004), (.040, .085), (.0385, .088), (.037, .085), (.031, .006), (0, .006)],
                  k.glaze((.72, .70, .66)), round=.0012)
    k.frame([cup], fill=.5, pitch=12)


# def frame(k, t):
#     """Animation only: put everything where it belongs at second t. Never rely on the previous frame."""
