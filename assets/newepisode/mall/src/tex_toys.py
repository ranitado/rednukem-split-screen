# TOY BUNKER, BRANDT'S and KICKZ, tiles 22420-22427: a toy shelving wall, a life-size GOOD GUYS doll box (Child's
# Play), the TURBO MAN SOLD OUT card (Jingle All the Way); a clothing wall and round clothes racks; a lit sneaker
# wall, shoe-box stacks and the POWER LACES pedestal (Back to the Future Part II).  Original art for this project.
#   python make_textures.py 22420 22421 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts

WOOD, WOOD_D, WOOD_L = (120, 74, 40), (70, 42, 24), (168, 112, 64)
BRIGHT = [(220, 40, 40), (250, 200, 40), (40, 120, 220), (60, 180, 80), (240, 120, 30), (180, 60, 200),
          (30, 190, 200), (240, 240, 236)]


def _shelf(c, y, w, top=(200, 200, 206), edge=(120, 120, 128)):
    rect(c, top, 0, y, w, y + 1.2)
    rect(c, edge, 0, y + 1.2, w, y + 2.2)


# ------------------------------------------------------------------------------------------------ TOY BUNKER
def _toy_box(c, x, y, wd, ht, colr, kind):
    """A toy box standing on a shelf, its bottom at y: 0 window box with a robot, 1 blister card with a figure,
    2 a plush bear, 3 a board game lying flat, 4 a rocket."""
    if kind == 0:
        rect(c, colr, x, y - ht, x + wd, y)
        rect(c, (30, 30, 40), x + 1, y - ht + 3, x + wd - 1, y - 2)
        rect(c, (170, 180, 190), x + wd / 2 - 1.6, y - ht + 4, x + wd / 2 + 1.6, y - ht + 6.5)
        rect(c, (150, 160, 170), x + wd / 2 - 2, y - ht + 6.5, x + wd / 2 + 2, y - 4)
        rect(c, (240, 60, 40), x + wd / 2 - 1, y - ht + 4.8, x + wd / 2 + 1, y - ht + 5.4)
        rect(c, (255, 255, 255), x, y - ht, x + wd, y - ht + 2.2, 0.85)
    elif kind == 1:
        rect(c, colr, x, y - ht, x + wd, y)
        rrect(c, (220, 230, 240), x + 1, y - ht + 3, x + wd - 1, y - 1, 1.5, 0.7)
        circ(c, (230, 180, 140), x + wd / 2, y - ht + 5, 1.4)
        rect(c, (40, 80, 50), x + wd / 2 - 1.4, y - ht + 6.4, x + wd / 2 + 1.4, y - 3)
        rect(c, (255, 255, 255), x + 1, y - ht + 0.8, x + wd - 1, y - ht + 2.2)
    elif kind == 2:
        circ(c, colr, x + wd / 2, y - ht * 0.38, wd * 0.42)
        circ(c, colr, x + wd / 2, y - ht * 0.78, wd * 0.32)
        for ex in (-1, 1):
            circ(c, colr, x + wd / 2 + ex * wd * 0.28, y - ht * 0.98, wd * 0.12)
        circ(c, (30, 20, 20), x + wd / 2 - 0.9, y - ht * 0.8, 0.4)
        circ(c, (30, 20, 20), x + wd / 2 + 0.9, y - ht * 0.8, 0.4)
        rect(c, (200, 30, 30), x + wd / 2 - 1.6, y - ht * 0.62, x + wd / 2 + 1.6, y - ht * 0.56)
    elif kind == 3:
        rect(c, colr, x, y - ht, x + wd, y)
        rect(c, (255, 255, 255), x + 1, y - ht + 0.8, x + wd - 1, y - ht + 1.6)
        for k in range(3):
            rect(c, BRIGHT[(k * 3) % len(BRIGHT)], x + 2 + k * 3, y - ht + 2.4, x + 3.6 + k * 3, y - 0.8)
    else:
        poly(c, (230, 230, 236), [(x + wd / 2, y - ht), (x + wd - 1, y - ht * 0.6), (x + wd - 1, y - 2),
                                   (x + 1, y - 2), (x + 1, y - ht * 0.6)])
        poly(c, colr, [(x, y), (x + 2, y - 4), (x + wd - 2, y - 4), (x + wd, y)])
        circ(c, (60, 140, 220), x + wd / 2, y - ht * 0.55, 1.2)


# ------------------------------------------------------------------------------------------------ BRANDT'S
def _shirt(c, x, y, colr, wd=7.0, ln=13.0, coat=False):
    """A shirt or jacket on a hanger hanging from a rail at y."""
    line(c, (190, 190, 196), [(x - 2, y + 2.4), (x, y), (x + 2, y + 2.4)], 0.5)
    dark = tuple(int(v * 0.72) for v in colr)
    poly(c, colr, [(x - wd / 2, y + 2.4), (x + wd / 2, y + 2.4), (x + wd / 2 + 1, y + 6), (x + wd / 2, y + ln),
                   (x - wd / 2, y + ln), (x - wd / 2 - 1, y + 6)])
    rect(c, dark, x - 0.4, y + 2.6, x + 0.4, y + ln)
    if coat:
        poly(c, dark, [(x - 1.6, y + 2.4), (x, y + 6), (x + 1.6, y + 2.4)])
    rect(c, dark, x - wd / 2, y + ln - 1, x + wd / 2, y + ln)


@tex(22423, 'clothes_wall')
def clothes_wall():
    """BRANDT'S wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: a cream band with a
    gold line, two rails of shirts and jackets on hangers, a shelf of folded sweaters, a pale wood cabinet."""
    w, h = 64, 128
    rng = R(423)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (206, 196, 186)), (1, (228, 220, 210))]))
    for y in range(14, 104, 4):                 # slatwall grooves
        rect(c, (176, 166, 156), 0, y, w, y + 0.6)
    rect(c, (60, 50, 50), 0, 0, w, 4)
    rect(c, (240, 232, 214), 0, 4, w, 11)
    rect(c, (200, 160, 60), 0, 9, w, 10)
    palette = [(30, 50, 110), (180, 30, 40), (240, 240, 236), (60, 120, 70), (40, 40, 44), (210, 170, 110),
               (120, 160, 210), (150, 60, 120)]
    for r, y in enumerate((18, 46)):
        rect(c, (200, 204, 212), 0, y - 0.6, w, y + 0.6)
        for k in range(8):
            _shirt(c, 4 + k * 8, y, palette[(k + r * 3) % len(palette)], coat=(r == 1 and k % 2 == 0),
                   ln=13 if r == 0 else 17)
    # folded sweaters
    _shelf(c, 96, w, (220, 200, 160), (160, 130, 90))
    for k in range(5):
        x = 2 + k * 12.6
        for j in range(3):
            colr = palette[(k * 2 + j) % len(palette)]
            rrect(c, colr, x, 94 - (j + 1) * 3.6, x + 10, 94 - j * 3.6 + 0.2, 1.0)
            rect(c, tuple(int(v * 0.75) for v in colr), x, 94 - j * 3.6 - 0.8, x + 10, 94 - j * 3.6 + 0.2)
    rect(c, (200, 176, 140), 0, 100, w, 126)
    for x in (0, 32):
        rect(c, (150, 126, 96), x, 100, x + 0.8, 126)
        rect(c, (200, 160, 60), x + 14, 110, x + 18, 111)
    rect(c, (50, 40, 36), 0, 126, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.14, 4)
    return c.result()


@tex(22424, 'clothes_rack', kind='sprite')
def clothes_rack():
    """A round chrome clothes rack full of shirts and jackets, seen from the side, 64x64 (its base included)."""
    w, h = 64, 64
    rng = R(424)
    c = Canvas(w, h)
    palette = [(30, 50, 110), (180, 30, 40), (240, 240, 236), (60, 120, 70), (40, 40, 44), (210, 170, 110),
               (120, 160, 210), (150, 60, 120), (250, 200, 60)]
    rect(c, (180, 184, 192), 31, 6, 33, 60)
    ell(c, (150, 154, 162), 22, 58, 42, 63)
    # the back half of the ring, then the front half, darker behind
    for half, (dim, y0) in enumerate(((0.62, 16), (1.0, 18))):
        for k in range(10):
            x = 6 + k * 5.6 + (2.8 if half == 0 else 0)
            colr = palette[(k * 2 + half * 5) % len(palette)]
            _shirt(c, x, y0, tuple(int(v * dim) for v in colr), wd=6.2, ln=26 + (k % 3) * 2, coat=(k % 3 == 0))
    ell(c, (220, 224, 232), 3, 15, 61, 21, 0.0)
    line(c, (210, 214, 222), [(3, 18), (61, 18)], 0.9)
    rect(c, (240, 220, 80), 30, 8, 34, 12)
    ptext(c, '%', 32, 7.6, (200, 30, 30), align='center')
    _dirt(c, rng, 0.62, 0.9, 0.15, 4)
    return px_outline(hard_alpha(c.result()), (24, 22, 26))


# ------------------------------------------------------------------------------------------------ KICKZ
def _sneaker(c, x, y, body, accent, sole=(240, 240, 236), high=False):
    """A sneaker in profile, toe to the left, sole at y."""
    top = y - (7 if high else 5)
    poly(c, body, [(x, y - 1.6), (x + 2, y - 3.2), (x + 6, y - 3.6), (x + 8, top), (x + 12, top), (x + 12.6, y - 1),
                   (x, y - 1)])
    poly(c, accent, [(x + 4, y - 2.2), (x + 9, top + 2), (x + 11, top + 2.4), (x + 7, y - 1.6)])
    rect(c, sole, x - 0.4, y - 1.2, x + 12.8, y)
    rect(c, (40, 40, 44), x + 8, top, x + 12, top + 0.8)


@tex(22425, 'shoe_wall')
def shoe_wall():
    """KICKZ's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: a black band with a
    red and white stripe, five lit acrylic ledges each with sneakers, a wall of orange shoe boxes below."""
    w, h = 64, 128
    rng = R(425)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (34, 34, 40)), (1, (52, 52, 60))]))
    rect(c, (14, 14, 18), 0, 0, w, 4)
    rect(c, (210, 30, 30), 0, 4, w, 8)
    rect(c, (240, 240, 240), 0, 8, w, 9.6)
    shoes = [((240, 240, 236), (210, 30, 30)), ((30, 30, 34), (250, 200, 40)), ((40, 110, 210), (240, 240, 236)),
             ((240, 240, 236), (30, 30, 34)), ((210, 30, 30), (30, 30, 34)), ((60, 170, 80), (240, 240, 236))]
    for r, y in enumerate((24, 40, 56, 72, 88)):
        m = c.mask().rect(0, y, w, y + 1.4).arr()
        glow(c, m, (180, 220, 255), 3, 0.8, wrap=True)
        rect(c, (230, 244, 255), 0, y, w, y + 1.4)
        for k in range(2):
            body, accent = shoes[(r * 2 + k) % len(shoes)]
            _sneaker(c, 5 + k * 32, y, body, accent, high=(r + k) % 2 == 0)
            _sneaker(c, 18 + k * 32, y, body, accent, high=(r + k) % 2 == 0)
    for row in range(4):                        # shoe boxes
        y = 94 + row * 8
        off = 0 if row % 2 == 0 else 8
        for k in range(-1, 5):
            x = off + k * 16
            rect(c, (230, 110, 30), x + 0.4, y, x + 15.6, y + 7.4)
            rect(c, (250, 150, 60), x + 0.4, y, x + 15.6, y + 1.4)
            rect(c, (240, 240, 236), x + 5, y + 3, x + 11, y + 5)
    rect(c, (14, 14, 18), 0, 126, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.14, 4)
    return c.result()


@tex(22427, 'shoe_boxes', kind='sprite')
def shoe_boxes():
    """A tumbled stack of orange shoe boxes, one open with tissue paper and a sneaker, 64x64."""
    w, h = 64, 64
    rng = R(427)
    c = Canvas(w, h)
    boxes = ((6, 50, 30, 12), (34, 50, 26, 12), (10, 38, 28, 12), (36, 39, 22, 11), (18, 27, 26, 11))
    for (x, y, bw, bh) in boxes:
        rect(c, (40, 20, 10), x - 0.6, y - 0.6, x + bw + 0.6, y + bh + 0.6)
        rect(c, (230, 110, 30), x, y, x + bw, y + bh)
        rect(c, (250, 150, 60), x, y, x + bw, y + 2.4)
        rect(c, (240, 240, 236), x + bw / 2 - 3, y + 5, x + bw / 2 + 3, y + 7.4)
    # the open box on top: its lid propped, tissue, a sneaker
    poly(c, (250, 150, 60), [(18, 27), (44, 27), (48, 18), (22, 18)])
    rect(c, (40, 20, 10), 18, 26.6, 44, 27.2)
    ell(c, (240, 236, 244), 20, 22, 42, 30)
    _sneaker(c, 24, 28, (240, 240, 236), (210, 30, 30))
    rect(c, (200, 200, 206), 52, 58, 62, 62)
    _dirt(c, rng, 0.62, 0.9, 0.18, 4)
    return px_outline(hard_alpha(c.result()), (30, 16, 8))


for _t in range(22420, 22428):
    NCOL[_t] = 32
