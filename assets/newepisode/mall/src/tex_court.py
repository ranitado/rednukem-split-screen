# Food court and arcade dressing (tiles 22400-22408): the food court's Memphis wallpaper, two more counters on its
# south wall (WOK THIS WAY; CAPTAIN CROOK fish and chips, after the pirate-hat fish bar of Fast Times at Ridgemont
# High's mall), and the GAME OVER arcade's blacklight look (ceiling, neon-striped walls, a SPACE PARANOIDS poster
# after Tron, a ZOLTAR fortune-teller machine after Big).  Original art for this project.
#   python make_textures.py 22400 22401 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts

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


def _wok_pan(c, x, y, s=1.0):
    """A wok over flames, tossing noodles: centre x, rim y."""
    for k in range(5):
        fx = x - 6 * s + k * 3 * s
        poly(c, (250, 120, 20), [(fx - 1.6 * s, y + 6 * s), (fx, y + (1.5 + (k % 2) * 1.5) * s), (fx + 1.6 * s, y + 6 * s)])
        poly(c, (255, 220, 60), [(fx - 0.7 * s, y + 6 * s), (fx, y + (3.5 + (k % 2)) * s), (fx + 0.7 * s, y + 6 * s)])
    ell(c, (30, 30, 34), x - 8 * s, y - 2.5 * s, x + 8 * s, y + 4 * s)
    rect(c, (30, 30, 34), x - 8.5 * s, y - 1 * s, x + 8.5 * s, y + 0.2 * s)
    rect(c, (60, 40, 30), x + 8 * s, y - 1.2 * s, x + 13 * s, y + 0.2 * s)
    for k in range(4):         # noodles in the air
        line(c, (250, 220, 130), [(x - 4 * s + k * 2.4 * s, y - 1 * s), (x - 3 * s + k * 2 * s, y - 5 * s - k % 2 * s),
                                  (x - 2 * s + k * 1.8 * s, y - 2 * s)], 0.7 * s)


@tex(22401, 'sign_wok', kind='sign')
def sign_wok():
    """WOK THIS WAY: gold letters on lacquer red, a wok tossing noodles over flames, a gold key border."""
    w, h = 128, 32
    rng = R(401)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (200, 24, 20)), (1, (130, 10, 12))]))
    for x in range(0, w, 6):   # key pattern along the top and bottom
        for y0 in (1, 28):
            rect(c, (240, 190, 60), x, y0, x + 4, y0 + 1)
            rect(c, (240, 190, 60), x + 3, y0, x + 4, y0 + 3)
    _wok_pan(c, 15, 16, 1.0)
    draw_text(c, 'WOK THIS WAY', 74, 8, 1.3, 2.3, (255, 220, 80), width=1.25, align='center', outline=(90, 10, 10),
              ow=0.9, shadow=(40, 0, 0), sd=(1, 1), grad=((255, 244, 160), (240, 160, 30)))
    _frame(c, w, h, (60, 10, 10), 1)
    _dirt(c, rng, 0.6, 0.88, 0.3)
    return c.result()


@tex(22402, 'menu_wok', kind='sign')
def menu_wok():
    """WOK THIS WAY menu board: egg roll, kung pao and lo mein with prices, a free fortune cookie."""
    w, h = 128, 64
    rng = R(402)
    c = Canvas(w, h, bg=(26, 18, 18))
    rect(c, (190, 24, 20), 2, 2, 126, 11)
    ptext(c, 'WOK THIS WAY', 64, 3, (255, 220, 90), font='big', align='center', shadow=(80, 10, 10))

    def egg_roll(x, y):
        for k in range(2):
            rrect(c, (200, 130, 50), x + 2 + k * 3, y + 5 - k * 3, x + 18 + k * 3, y + 11 - k * 3, 3)
            rrect(c, (236, 176, 80), x + 3 + k * 3, y + 5.6 - k * 3, x + 17 + k * 3, y + 8 - k * 3, 2)
        ell(c, (200, 40, 30), x + 22, y + 9, x + 30, y + 13)

    def bowl(x, y, food):
        ell(c, food, x + 3, y + 2, x + 27, y + 10)
        if food == (220, 120, 50):          # kung pao: chicken, peppers, peanuts
            for k in range(7):
                circ(c, ((240, 170, 90), (200, 30, 20), (120, 70, 30))[k % 3], x + 7 + k * 2.6, y + 5 + (k % 2) * 1.5, 1.4)
        else:                               # lo mein: noodles and greens
            for k in range(5):
                line(c, (250, 230, 150), [(x + 6 + k * 3, y + 4), (x + 9 + k * 3, y + 7), (x + 7 + k * 3, y + 9)], 0.8)
            for k in range(3):
                circ(c, (60, 170, 60), x + 10 + k * 5, y + 5, 1.2)
        poly(c, (240, 240, 236), [(x + 2, y + 6), (x + 28, y + 6), (x + 24, y + 15), (x + 6, y + 15)])
        for k in range(4):
            rect(c, (30, 90, 170), x + 6 + k * 5.5, y + 9, x + 8 + k * 5.5, y + 11)
        line(c, (150, 100, 50), [(x + 18, y - 3), (x + 30, y + 6)], 0.7)
        line(c, (150, 100, 50), [(x + 21, y - 4), (x + 31, y + 5)], 0.7)

    items = (('EGG ROLL', '$0.99', egg_roll), ('KUNG PAO', '$2.99', lambda x, y: bowl(x, y, (220, 120, 50))),
             ('LO MEIN', '$2.49', lambda x, y: bowl(x, y, (240, 220, 140))))
    for i, (name, price, pic) in enumerate(items):
        x0 = 3 + i * 41
        rect(c, (250, 244, 228), x0, 13, x0 + 40, 52)
        rect(c, (170, 30, 26), x0 + 2, 15, x0 + 38, 35)
        pic(x0 + 5, 18)
        ptext(c, name, x0 + 20, 38, (40, 24, 20), align='center')
        ptext(c, price, x0 + 20, 44, (190, 24, 20), font='big', align='center')
    rect(c, (250, 200, 50), 2, 54, 126, 62)
    ell(c, (200, 140, 50), 6, 55, 16, 61)
    ell(c, (236, 180, 90), 7, 55.6, 15, 59.6)
    ptext(c, 'FREE FORTUNE COOKIE', 68, 56, (120, 20, 20), align='center')
    _frame(c, w, h, (80, 70, 60), 2)
    _dirt(c, rng, 0.6, 0.88, 0.32)
    return c.result()


def _pirate_hat(c, x, y, s=1.0):
    """A black tricorn with a skull: centre x, brim y."""
    poly(c, (20, 18, 22), [(x - 10 * s, y), (x - 6 * s, y - 6 * s), (x, y - 8 * s), (x + 6 * s, y - 6 * s), (x + 10 * s, y),
                           (x, y - 2 * s)])
    line(c, (230, 190, 60), [(x - 10 * s, y), (x, y - 2 * s), (x + 10 * s, y)], 0.7 * s)
    circ(c, (240, 236, 220), x, y - 5 * s, 1.8 * s)
    rect(c, (240, 236, 220), x - 1 * s, y - 4 * s, x + 1 * s, y - 2.8 * s)
    circ(c, (20, 18, 22), x - 0.7 * s, y - 5.2 * s, 0.5 * s)
    circ(c, (20, 18, 22), x + 0.7 * s, y - 5.2 * s, 0.5 * s)


@tex(22403, 'sign_crook', kind='sign')
def sign_crook():
    """CAPTAIN CROOK / FISH & CHIPS: a pirate's tricorn over a grinning fish, rope letters on a navy sign
    with waves along the bottom."""
    w, h = 128, 32
    rng = R(403)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (20, 40, 90)), (1, (10, 20, 50))]))
    for k in range(0, w + 8, 8):         # waves
        ell(c, (30, 110, 170), k - 5, 25, k + 5, 34)
        ell(c, (230, 240, 250), k - 3, 25.5, k + 3, 27, 0.8)
    # the fish in the hat
    ell(c, (250, 160, 40), 4, 14, 24, 24)
    poly(c, (250, 160, 40), [(22, 19), (29, 13), (29, 25)])
    circ(c, (255, 255, 255), 9, 17.5, 2.0)
    circ(c, (20, 20, 20), 9.5, 17.5, 1.0)
    line(c, (120, 50, 10), [(5, 21), (8, 22.5), (11, 21.5)], 0.6)
    _pirate_hat(c, 13, 15, 1.0)
    draw_text(c, 'CAPTAIN CROOK', 78, 3, 1.05, 1.7, (255, 230, 150), width=1.2, align='center', outline=(60, 30, 10),
              ow=0.8, shadow=(0, 0, 0), sd=(1, 1))
    ptext(c, 'FISH & CHIPS', 78, 17, (250, 200, 60), font='big', align='center', shadow=(10, 10, 30))
    _frame(c, w, h, (120, 90, 50), 1)
    _dirt(c, rng, 0.6, 0.88, 0.3)
    return c.result()


@tex(22404, 'menu_crook', kind='sign')
def menu_crook():
    """CAPTAIN CROOK menu on a ship's plank board: fish and chips, a clam basket, a shrimp boat; crew wanted."""
    w, h = 128, 64
    rng = R(404)
    planks = ramp(fbm(w, h, 2, 3, rng, cy=8), [(0, (90, 56, 30)), (1, (140, 92, 52))])
    c = Canvas(w, h, bg=planks)
    for y in (12, 24, 36, 48):
        rect(c, (60, 36, 20), 0, y, w, y + 0.6)
    rect(c, (20, 40, 90), 2, 2, 126, 11)
    ptext(c, 'CAPTAIN CROOK', 64, 3, (255, 230, 150), font='big', align='center', shadow=(0, 0, 0))

    def chips(x, y):
        poly(c, (220, 40, 30), [(x + 2, y + 4), (x + 12, y + 4), (x + 11, y + 14), (x + 3, y + 14)])
        for k in range(5):
            rect(c, (250, 210, 90), x + 3 + k * 1.8, y + 1 - (k % 2), x + 4.2 + k * 1.8, y + 6)
        rrect(c, (210, 140, 50), x + 13, y + 6, x + 29, y + 13, 3)
        rrect(c, (240, 180, 80), x + 14, y + 6.6, x + 27, y + 9, 2)

    def clams(x, y):
        poly(c, (240, 240, 236), [(x + 1, y + 8), (x + 29, y + 8), (x + 25, y + 15), (x + 5, y + 15)])
        for k in range(7):
            circ(c, (220, 160, 70), x + 5 + k * 3.3, y + 6 + (k % 2), 2.2)
            circ(c, (250, 200, 110), x + 4.6 + k * 3.3, y + 5.4 + (k % 2), 0.9)

    def shrimp(x, y):
        poly(c, (200, 170, 120), [(x + 1, y + 8), (x + 29, y + 8), (x + 26, y + 14), (x + 4, y + 14)])
        rect(c, (240, 240, 240), x + 14, y - 2, x + 15, y + 8)
        poly(c, (240, 240, 240), [(x + 15, y - 2), (x + 22, y + 4), (x + 15, y + 5)])
        for k in range(3):
            ell(c, (250, 120, 70), x + 4 + k * 8, y + 3, x + 11 + k * 8, y + 9)
            ell(c, (255, 180, 140), x + 5 + k * 8, y + 4, x + 9 + k * 8, y + 6)

    items = (('FISH+CHIPS', '$2.99', chips), ('CLAMS', '$3.49', clams), ('SHRIMP', '$3.99', shrimp))
    for i, (name, price, pic) in enumerate(items):
        x0 = 3 + i * 41
        rect(c, (244, 236, 210), x0, 13, x0 + 40, 52)
        rect(c, (40, 110, 170), x0 + 2, 15, x0 + 38, 35)
        pic(x0 + 5, 18)
        ptext(c, name, x0 + 20, 38, (30, 30, 60), align='center')
        ptext(c, price, x0 + 20, 44, (190, 30, 20), font='big', align='center')
    rect(c, (250, 200, 50), 2, 54, 126, 62)
    _pirate_hat(c, 11, 61, 0.55)
    ptext(c, 'CREW WANTED - HAT PROVIDED', 68, 56, (30, 30, 60), align='center')
    _frame(c, w, h, (50, 30, 16), 2)
    _dirt(c, rng, 0.6, 0.88, 0.3)
    return c.result()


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


@tex(22406, 'arcade_wall')
def arcade_wall():
    """The arcade's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: black paint
    with a cyan neon tube at the top, a pink one over the cabinets, blacklight squiggles, a purple skirting."""
    w, h = 64, 128
    rng = R(406)
    base = ramp(fbm(w, h, 4, 3, rng), [(0, (12, 8, 20)), (1, (30, 22, 44))])
    c = Canvas(w, h, bg=base)
    # blacklight paint: squiggles, triangles, rings, zigzags
    for i in range(10):
        x, y = (i % 2) * 32 + rng.uniform(6, 26), 44 + (i // 2) * 14 + rng.uniform(0, 6)
        colr = NEON[i % len(NEON)]
        a = rng.uniform(0, 6.3)
        kind = i % 4
        for dx in (-64, 0, 64):
            px = x + dx
            if kind == 0:
                line(c, colr, [(px - 6 + k * 2, y + 1.8 * math.sin(k * 1.3 + a)) for k in range(7)], 1.5)
            elif kind == 1:
                poly(c, colr, [(px + 4 * math.cos(a + k * 2.094), y + 4 * math.sin(a + k * 2.094)) for k in range(3)])
            elif kind == 2:
                circ(c, colr, px, y, 3.0)
                circ(c, (20, 14, 30), px, y, 1.5)
            else:
                line(c, colr, [(px - 5 + k * 2.5, y + (1.8 if k % 2 else -1.8)) for k in range(5)], 1.4)
    # neon tubes: a tight glow on the black paint, the tube, a white-hot core
    for (y, colr, core) in ((7, (40, 230, 255), (230, 255, 255)), (33, (255, 50, 190), (255, 225, 245))):
        m = c.mask().rect(0, y - 1.5, w, y + 1.5).arr()
        glow(c, m, colr, 3, 0.9, wrap=True)
        c.over(colr, m)
        c.over(core, c.mask().rect(0, y - 0.6, w, y + 0.6).arr())
        for bx in (8, 40):         # tube clips
            rect(c, (110, 110, 120), bx, y - 2, bx + 2, y + 2)
    rect(c, (60, 30, 110), 0, 116, w, 119)
    rect(c, (150, 90, 255), 0, 116, w, 116.8)
    rect(c, (10, 8, 14), 0, 119, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.18, 4)
    return c.result()


@tex(22407, 'poster_paranoids', kind='sign')
def poster_paranoids():
    """SPACE PARANOIDS arcade poster: a wireframe tank on a glowing grid under a dark sky, HIGH SCORE FLYNN."""
    w, h = 64, 96
    rng = R(407)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (6, 4, 20)), (0.6, (20, 10, 50)), (1, (4, 4, 12))]))
    for i in range(18):
        circ(c, (200, 220, 255), rng.uniform(2, 62), rng.uniform(16, 50), rng.uniform(0.3, 0.6))
    # the grid: lines to the vanishing point and receding cross lines
    hz, vx = 56, 32
    gm = c.mask()
    for k in range(-8, 9):
        gm.line([(vx, hz), (vx + k * 9, 96)], 0.6)
    yv = hz
    for k in range(9):
        yv += 1.2 + k * 1.1
        gm.line([(0, yv), (64, yv)], 0.6)
    g = gm.arr()
    glow(c, g, (20, 160, 255), 4, 1.0)
    c.over((80, 200, 255), g)
    rect(c, (255, 120, 30), 0, hz - 0.5, w, hz + 0.5)
    # the tank: an angular wireframe, glowing orange
    tm = c.mask()
    body = [(14, 70), (50, 70), (54, 64), (46, 58), (18, 58), (10, 64), (14, 70)]
    tm.line(body, 0.9)
    tm.line([(22, 58), (26, 51), (40, 51), (43, 58)], 0.9)
    tm.line([(33, 54), (58, 49)], 1.0)
    for k in range(4):
        tm.line([(16 + k * 10, 70), (18 + k * 10, 64)], 0.6)
    t = tm.arr()
    glow(c, t, (255, 100, 20), 5, 1.2)
    c.over((255, 160, 60), t)
    draw_text(c, 'SPACE', 32, 4, 1.4, 1.5, (255, 170, 50), width=1.2, align='center', outline=(80, 20, 0), ow=0.7,
              grad=((255, 230, 120), (255, 110, 20)))
    draw_text(c, 'PARANOIDS', 32, 16, 0.98, 1.3, (80, 210, 255), width=1.2, align='center', outline=(0, 30, 80),
              ow=0.7)
    rect(c, (0, 0, 0), 4, 80, 60, 92, 0.6)
    ptext(c, 'HIGH SCORE', 32, 81, (255, 255, 255), align='center')
    ptext(c, 'FLYNN', 32, 87, (255, 220, 60), align='center')
    _frame(c, w, h, (200, 200, 210), 1)
    _dirt(c, rng, 0.6, 0.88, 0.25)
    return c.result()


@tex(22408, 'zoltar', kind='sprite')
def zoltar():
    """ZOLTAR fortune-teller machine, 64x128: a gilded booth with a glass case, the turbaned seer with his crystal
    ball inside, bulbs round the crest, the ZOLTAR SPEAKS plaque, coin and card slots on the cabinet."""
    w, h = 64, 128
    rng = R(408)
    c = Canvas(w, h)
    WOOD, WOOD_D, GOLD, GOLD_D = (120, 30, 30), (70, 16, 18), (240, 190, 70), (160, 110, 30)
    # crest
    poly(c, GOLD_D, [(4, 22), (8, 10), (20, 4), (32, 2), (44, 4), (56, 10), (60, 22)])
    poly(c, WOOD, [(7, 22), (10, 12), (21, 7), (32, 5), (43, 7), (54, 12), (57, 22)])
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8)
        bx, by = 32 - 25 * math.cos(a), 22 - 17 * math.sin(a)
        circ(c, (255, 250, 200), bx, by, 1.3)
    draw_text(c, 'ZOLTAR', 32, 12, 0.92, 1.05, GOLD, width=1.3, align='center', outline=(60, 10, 10), ow=0.6)
    # the glass case
    rect(c, GOLD_D, 3, 22, 61, 72)
    rect(c, (30, 14, 40), 6, 25, 58, 69)
    glow_m = c.mask().ellipse(16, 30, 48, 66).arr()
    c.over((80, 40, 110), glow_m * 0.6)
    # the seer: turban, face, beard, robe, hands round the ball
    poly(c, (90, 20, 100), [(14, 69), (18, 52), (46, 52), (50, 69)])
    poly(c, (130, 40, 140), [(20, 69), (24, 54), (40, 54), (44, 69)])
    ell(c, (200, 150, 110), 24, 36, 40, 54)
    ell(c, (170, 30, 30), 21, 27, 43, 41)
    ell(c, (220, 60, 50), 23, 28, 41, 38)
    circ(c, (60, 220, 120), 32, 35, 1.6)
    rect(c, (240, 220, 120), 31.4, 30, 32.6, 34)
    for ex in (28.5, 35.5):
        rect(c, (20, 10, 10), ex - 2, 42, ex + 2, 42.8)
        circ(c, (255, 240, 120), ex, 44, 1.1)
        circ(c, (20, 10, 10), ex, 44, 0.5)
    poly(c, (20, 12, 12), [(25, 47), (32, 48), (39, 47), (37, 50), (32, 49.5), (27, 50)])
    poly(c, (20, 12, 12), [(29, 51), (35, 51), (32, 58)])
    circ(c, (80, 160, 255), 32, 62, 5.0)
    circ(c, (190, 230, 255), 30.5, 60.5, 1.6)
    rect(c, (60, 50, 60), 27, 66, 37, 68)
    for hx in (24, 40):
        ell(c, (200, 150, 110), hx - 3, 57, hx + 3, 63)
    rect(c, (255, 255, 255), 8, 26, 10, 66, 0.25)
    rect(c, GOLD, 3, 22, 61, 23.5)
    # the cabinet
    rect(c, WOOD_D, 4, 72, 60, 124)
    rect(c, WOOD, 6, 74, 58, 122)
    rrect(c, GOLD_D, 12, 76, 52, 92, 2)
    rrect(c, (40, 10, 14), 13, 77, 51, 91, 1.5)
    ptext(c, 'ZOLTAR', 32, 78, GOLD, align='center')
    ptext(c, 'SPEAKS', 32, 85, (255, 240, 200), align='center')
    rect(c, GOLD_D, 15, 94, 27, 104)
    rect(c, (30, 30, 34), 20, 96, 22, 102)
    ptext(c, '25C', 21, 105, GOLD, align='center')
    rect(c, GOLD_D, 36, 96, 50, 102)
    rect(c, (20, 20, 24), 38, 98, 48, 100)
    rect(c, (240, 230, 200), 41, 99, 45, 103)
    for k in range(3):
        rect(c, GOLD, 6, 108 + k * 4, 58, 108.6 + k * 4)
    rect(c, (20, 14, 14), 2, 122, 62, 127)
    rect(c, GOLD_D, 2, 122, 62, 123)
    _dirt(c, rng, 0.62, 0.9, 0.22, 4)
    return px_outline(hard_alpha(c.result()), (20, 12, 12))


for _t in range(22400, 22409):
    NCOL[_t] = 32
