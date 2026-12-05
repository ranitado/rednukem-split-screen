# Food court and arcade dressing (tiles 22400-22408): the food court's Memphis wallpaper, two more counters on its
# south wall (WOK THIS WAY; CAPTAIN CROOK fish and chips, after the pirate-hat fish bar of Fast Times at Ridgemont
# High's mall), and the GAME OVER arcade's blacklight look (ceiling, neon-striped walls, a SPACE PARANOIDS poster
# after Tron, a ZOLTAR fortune-teller machine after Big).  Original art for this project.
#   python make_textures.py 22400 22401 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts, sub, \
    blur, _fascia, _cap_strip, _box_letters, _lightbox, _soft, _blobs, _photo, _menu_light, _taped_note

TEAL, PINK, YELLOW, PEACH = (20, 170, 170), (240, 80, 150), (250, 210, 60), (250, 214, 196)


# ------------------------------------------------------------------------------------------------ food court
@tex(22400, 'fc_wall')
def fc_wall():
    """Food court wall, 64x128, one picture from the ceiling to the floor (22528 high: 704 x 1408 units, square
    pixels), seamless across: a teal cove band, peach plaster with Memphis confetti, a pink stripe, a chrome rail
    and a teal and white tile wainscot over a dark skirting."""
    w, h = 64, 128
    rng = R(400)
    base = ramp(fbm(w, h, 4, 3, rng), [(0, (236, 198, 180)), (1, (252, 220, 204))])
    c = Canvas(w, h, bg=base)
    # Memphis confetti, wrapped across the seam
    shapes = []
    for gy in range(4):
        for gx in range(2):
            shapes.append((gx * 32 + rng.uniform(4, 28), 18 + gy * 19 + rng.uniform(0, 12), (gx + gy) % 4,
                           rng.uniform(0, 6.3)))
    for (x, y, kind, a) in shapes:
        for dx in (-64, 0, 64):
            px = x + dx
            if kind == 0:      # teal squiggle
                line(c, TEAL, [(px - 6 + k * 2, y + 1.6 * math.sin(k * 1.4 + a)) for k in range(7)], 1.0)
            elif kind == 1:    # yellow triangle with a dark edge
                pts = [(px + 4.2 * math.cos(a + k * 2.094), y + 4.2 * math.sin(a + k * 2.094)) for k in range(3)]
                poly(c, (60, 40, 50), [(p[0] + 0.6, p[1] + 0.6) for p in pts])
                poly(c, YELLOW, pts)
            elif kind == 2:    # pink dot ring
                circ(c, PINK, px, y, 2.6)
                circ(c, PEACH, px, y, 1.2)
            else:              # black zigzag
                line(c, (40, 30, 40), [(px - 5 + k * 2.5, y + (1.5 if k % 2 else -1.5)) for k in range(5)], 0.8)
    for k in range(10):        # sprinkles
        x, y = rng.uniform(0, 64), rng.uniform(14, 94)
        colr = (TEAL, PINK, (120, 90, 200))[k % 3]
        for dx in (-64, 0, 64):
            rect(c, colr, x + dx, y, x + dx + 1.2, y + 1.2)
    # the top: a dark cove, the teal band, a white line
    rect(c, (40, 70, 76), 0, 0, w, 6)
    rect(c, TEAL, 0, 6, w, 10.5)
    rect(c, (250, 250, 240), 0, 10.5, w, 12)
    # the pink stripe and the chrome rail
    rect(c, PINK, 0, 95, w, 98.5)
    rect(c, (255, 150, 200), 0, 95, w, 95.8)
    rect(c, (190, 194, 200), 0, 98.5, w, 101)
    rect(c, (240, 242, 246), 0, 98.8, w, 99.5)
    rect(c, (110, 114, 120), 0, 100.4, w, 101)
    # the wainscot: 4-pixel tiles, teal and white in a check
    for ty in range(5):
        for tx in range(16):
            colr = (40, 170, 170) if (tx + ty) % 2 == 0 else (236, 240, 236)
            rect(c, colr, tx * 4, 101 + ty * 4.6, tx * 4 + 3.6, 101 + ty * 4.6 + 4.2)
    rect(c, (150, 150, 146), 0, 101, w, 124, 0.0)
    rect(c, (30, 30, 36), 0, 124, w, 128)
    rect(c, (70, 70, 80), 0, 124, w, 124.8)
    _dirt(c, rng, 0.6, 0.88, 0.16, 4)
    return c.result()


# The two counters on the south wall share the food court's worn look (the helpers live in tex_shops.py): dark
# fascias with dusty backlit letters, backlit menu boards with faded food photos, a dead lamp and a taped note.

# ------------------------------------------------------------------------------------------------ GAME OVER
NEON = [(255, 50, 190), (40, 230, 255), (255, 230, 40), (120, 255, 90), (150, 90, 255)]


@tex(22405, 'arcade_ceil')
def arcade_ceil():
    """The arcade's black-painted ceiling, seamless: dark tiles with purple seams and blacklight stars."""
    w = h = 64
    rng = R(405)
    base = ramp(fbm(w, h, 6, 3, rng), [(0, (10, 8, 18)), (1, (24, 20, 36))])
    c = Canvas(w, h, bg=base)
    for k in (0, 32):
        rect(c, (50, 30, 80), k, 0, k + 1, h)
        rect(c, (50, 30, 80), 0, k, w, k + 1)
    for i in range(10):
        x, y = rng.uniform(0, 64), rng.uniform(0, 64)
        colr = NEON[i % len(NEON)]
        r = rng.uniform(0.9, 1.3)
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                if i % 3 == 0:
                    poly(c, colr, star_pts(x + dx, y + dy, r * 1.6, r * 0.7))
                    circ(c, (255, 255, 255), x + dx, y + dy, 0.4)
                else:
                    circ(c, colr, x + dx, y + dy, r * 0.55)
    return c.result()


for _t in range(22400, 22409):
    NCOL[_t] = 32
