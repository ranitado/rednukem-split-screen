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


@tex(22420, 'toy_wall')
def toy_wall():
    """TOY BUNKER's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: an army-green
    band with stars, four shelves of toys (robots, figures on blister cards, plush bears, board games, rockets),
    a toy-chest cabinet below."""
    w, h = 64, 128
    rng = R(420)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (200, 196, 184)), (1, (226, 222, 210))]))
    rect(c, (40, 50, 30), 0, 0, w, 4)
    rect(c, (90, 110, 50), 0, 4, w, 11)
    for x in range(4, 64, 10):
        poly(c, (250, 220, 60), star_pts(x, 7.5, 2.4, 1.0))
    rect(c, (40, 50, 30), 0, 11, w, 12)
    rows = ((32, (0, 1, 0, 1)), (54, (2, 3, 2, 4)), (76, (1, 0, 4, 1)), (98, (3, 2, 1, 2)))
    for r, (y, kinds) in enumerate(rows):
        x = 1.0
        for k, kind in enumerate(kinds * 2):
            wd = (9, 6, 11, 7)[k % 4] if kind != 3 else 12
            ht = {0: 16, 1: 13, 2: 12, 3: 5, 4: 15}[kind]
            if x + wd > w - 1:
                break
            _toy_box(c, x, y, wd, ht, BRIGHT[(r * 3 + k) % len(BRIGHT)], kind)
            if kind == 3:                       # a stack of board games
                _toy_box(c, x + 0.5, y - 5.2, wd - 1, 4.6, BRIGHT[(r * 3 + k + 2) % len(BRIGHT)], 3)
            x += wd + 1.4
        _shelf(c, y, w, (250, 230, 60), (190, 150, 30))
    # the toy-chest cabinet
    rect(c, (180, 40, 40), 0, 104, w, 126)
    for x in (0, 32):
        rect(c, (120, 20, 20), x, 104, x + 0.8, 126)
        rect(c, (250, 220, 60), x + 12, 112, x + 20, 115)
    rect(c, (250, 220, 60), 0, 104, w, 105)
    rect(c, (30, 20, 20), 0, 126, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.16, 4)
    return c.result()


@tex(22421, 'good_guys_box', kind='sprite')
def good_guys_box():
    """A life-size GOOD GUYS doll in its display box: red hair, freckles, a striped sweater and dungarees, a
    rainbow logo and FRIENDS TO THE END! on the box.  The doll's eyes follow you; the box is torn at one corner."""
    w, h = 64, 128
    rng = R(421)
    c = Canvas(w, h)
    # the box
    rect(c, (30, 60, 140), 2, 4, 62, 126)
    rect(c, (50, 90, 180), 4, 6, 60, 124)
    # rainbow logo
    for k, colr in enumerate(((220, 40, 40), (250, 150, 30), (250, 220, 40), (60, 170, 70), (40, 120, 220))):
        ell(c, colr, 8 + k * 1.2, 7 + k * 1.2, 56 - k * 1.2, 30 - k * 0.2)
    ell(c, (50, 90, 180), 14, 13, 50, 32)
    draw_text(c, 'GOOD GUYS', 32, 13, 0.95, 1.1, (255, 255, 255), width=1.3, align='center', outline=(20, 30, 80),
              ow=0.6)
    # the window and the doll
    rect(c, (20, 30, 60), 9, 26, 55, 112)
    rect(c, (40, 60, 110), 10, 27, 54, 111)
    hair = (220, 80, 30)
    ell(c, hair, 20, 30, 44, 50)
    for k in range(7):
        poly(c, hair, [(19 + k * 4, 36), (21 + k * 4, 28 + (k % 2) * 2), (23 + k * 4, 36)])
    ell(c, (240, 200, 170), 23, 35, 41, 53)
    for (fx, fy) in ((27, 46), (29, 47.5), (35, 47.5), (37, 46), (32, 48)):
        circ(c, (200, 110, 70), fx, fy, 0.5)
    for ex in (28.5, 35.5):
        circ(c, (255, 255, 255), ex, 42, 1.8)
        circ(c, (40, 100, 200), ex + 0.4, 42.2, 1.0)
        circ(c, (10, 10, 10), ex + 0.5, 42.2, 0.45)
        line(c, (120, 40, 30), [(ex - 2, 39.4), (ex + 2, 40.2 if ex < 32 else 38.6)], 0.5)
    line(c, (150, 40, 40), [(29, 50), (32, 50.8), (35, 50)], 0.6)
    # striped sweater, dungarees, sneakers
    poly(c, (230, 230, 236), [(20, 54), (44, 54), (47, 76), (17, 76)])
    for k in range(6):
        colr = ((220, 40, 40), (250, 200, 40), (60, 170, 70), (40, 120, 220), (220, 40, 40), (180, 60, 200))[k]
        rect(c, colr, 18.5, 56 + k * 3.4, 45.5, 57.6 + k * 3.4)
    rect(c, (60, 90, 160), 22, 62, 42, 96)
    rect(c, (60, 90, 160), 22, 96, 31, 104)
    rect(c, (60, 90, 160), 33, 96, 42, 104)
    for bx in (25, 39):
        rect(c, (60, 90, 160), bx - 2, 54, bx + 1, 64)
        circ(c, (240, 220, 120), bx - 0.5, 63, 0.9)
    rect(c, (230, 230, 236), 21, 104, 31, 108)
    rect(c, (230, 230, 236), 33, 104, 43, 108)
    for hx in (15, 49):
        ell(c, (240, 200, 170), hx - 2.5, 72, hx + 2.5, 78)
    rect(c, (255, 255, 255), 10, 27, 14, 111, 0.18)
    # the slogan and the torn corner
    rect(c, (250, 220, 40), 6, 112, 58, 124.5)
    ptext(c, 'FRIENDS TO', 32, 112.6, (180, 30, 30), align='center')
    ptext(c, 'THE END!', 32, 118.6, (180, 30, 30), align='center')
    poly(c, (180, 150, 110), [(48, 4), (62, 4), (62, 18)])
    poly(c, (120, 96, 70), [(48, 4), (62, 18), (56, 12)])
    _dirt(c, rng, 0.62, 0.9, 0.2, 4)
    return px_outline(hard_alpha(c.result()), (14, 18, 40))


@tex(22422, 'sign_turbo_sold_out', kind='sign')
def sign_turbo_sold_out():
    """A shelf card: TURBO MAN, the action figure every parent wants, with a red SOLD OUT! stamp across it."""
    w, h = 64, 32
    rng = R(422)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (250, 230, 120)), (1, (240, 200, 60))]))
    rect(c, (30, 30, 34), 0, 0, w, 1.5)
    rect(c, (30, 30, 34), 0, 30.5, w, 32)
    # the hero: helmet, cape, a fist up
    poly(c, (200, 30, 30), [(6, 12), (14, 10), (16, 28), (4, 28)])
    rect(c, (40, 90, 200), 8, 12, 13, 24)
    circ(c, (230, 230, 236), 10.5, 9, 3.0)
    rect(c, (40, 40, 50), 8.4, 8.4, 12.6, 9.6)
    poly(c, (250, 220, 40), [(9, 15), (12, 15), (10.5, 19)])
    rect(c, (40, 90, 200), 13, 6, 15, 13)
    rect(c, (40, 90, 200), 8, 24, 10, 29)
    rect(c, (40, 90, 200), 11, 24, 13, 29)
    draw_text(c, 'TURBO MAN', 40, 4, 0.75, 1.0, (40, 90, 200), width=1.3, align='center', outline=(255, 255, 255),
              ow=0.5)
    ptext(c, 'IS HERE!', 40, 13, (30, 30, 34), align='center')
    rect(c, (210, 20, 20), 19, 19.5, 62, 29.5)
    rect(c, (246, 216, 90), 20, 20.5, 61, 28.5)
    draw_text(c, 'SOLD OUT!', 40.5, 21.4, 0.62, 0.92, (210, 20, 20), width=1.3, align='center')
    _dirt(c, rng, 0.62, 0.9, 0.2)
    return c.result()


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


@tex(22426, 'power_laces', kind='sprite')
def power_laces():
    """A lit display pedestal with a pair of self-lacing high-tops from the future, their lights glowing, under an
    acrylic cover; a placard POWER LACES / 2015."""
    w, h = 64, 96
    rng = R(426)
    c = Canvas(w, h)
    # the plinth
    rect(c, (24, 24, 28), 10, 58, 54, 94)
    rect(c, (44, 44, 52), 12, 60, 52, 92)
    rect(c, (200, 200, 210), 10, 56, 54, 59)
    rect(c, (250, 250, 255), 10, 56, 54, 57)
    rect(c, (60, 60, 70), 16, 68, 48, 82)
    ptext(c, 'POWER', 32, 69, (120, 220, 255), align='center')
    ptext(c, 'LACES', 32, 75, (120, 220, 255), align='center')
    ptext(c, '2015', 32, 85, (200, 200, 210), align='center')
    # the acrylic cover
    rect(c, (200, 230, 255), 12, 18, 52, 56, 0.22)
    rect(c, (230, 244, 255), 12, 18, 52, 19.2, 0.8)
    rect(c, (230, 244, 255), 12, 18, 13.2, 56, 0.6)
    rect(c, (230, 244, 255), 50.8, 18, 52, 56, 0.6)
    # one high-top in profile, toe to the left: sole with lights, toe cap, a strap with its light, the collar
    grey, grey_d, light = (186, 190, 200), (120, 124, 136), (120, 220, 255)
    poly(c, grey, [(15, 52), (15, 47), (19, 44), (29, 42), (33, 27), (47, 25), (49, 52)])
    poly(c, grey_d, [(15, 47), (19, 44), (25, 43), (24, 50), (15, 50)])
    rect(c, (60, 64, 76), 32, 24, 48, 28)
    rect(c, (230, 230, 236), 31.4, 23, 48.6, 24.4)
    poly(c, (70, 74, 86), [(27, 45), (41, 31), (45, 33), (32, 47)])
    rect(c, (240, 240, 244), 14, 51, 50, 54)
    m = c.mask()
    m.rect(17, 52, 47, 53)
    m.ellipse(39.4, 34.4, 42.6, 37.6)
    m.rect(44, 29, 47, 31)
    la = m.arr()
    glow(c, la, light, 3, 1.0)
    c.over(light, la)
    for k in range(4):                       # the laces pulling tight
        line(c, (60, 64, 76), [(30 + k * 1.8, 40 - k * 3), (35 + k * 1.8, 41 - k * 3)], 0.6)
    for k in range(3):                       # reflections
        poly(c, (255, 255, 255), [(16 + k * 12, 20), (19 + k * 12, 20), (14 + k * 12, 55), (11 + k * 12, 55)], 0.14)
    _dirt(c, rng, 0.62, 0.9, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (16, 16, 20))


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
