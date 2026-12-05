# The food court's kitchens and the cinema lobby, tiles 22430-22437: an art-deco cinema wall; a brick pizza oven, a
# taco line, a burger grill with its fryer, a countertop soda fountain, a cash register, a stack of LITTLE NEROS
# pizza boxes (Home Alone) and a BIG KAHUNA BURGER bag (Pulp Fiction).  Original art for this project.
#   python make_textures.py 22430 22431 ...      (build only these tiles)
import numpy as np

from make_textures import tex, R, NCOL, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts

STEEL, STEEL_D, STEEL_L = (150, 156, 164), (90, 96, 104), (206, 212, 220)
GOLD, GOLD_D, GOLD_L = (200, 160, 60), (130, 96, 30), (250, 220, 120)


# ------------------------------------------------------------------------------------------------ cinema lobby
@tex(22430, 'cinema_wall')
def cinema_wall():
    """STARLIGHT 6's lobby wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: a gold
    crown band with starbursts, a burgundy fabric panel between fluted gold pilasters with a sconce, a gold dado
    rail, dark wood wainscot below."""
    w, h = 64, 128
    rng = R(430)
    fab = ramp(fbm(w, h, 6, 3, rng), [(0, (96, 18, 34)), (1, (130, 30, 48))])
    c = Canvas(w, h, bg=fab)
    for x in range(0, w, 4):                                  # the fabric's soft vertical pleats
        rect(c, (70, 10, 24), x, 14, x + 0.8, 92, 0.5)
    # crown band
    rect(c, (40, 20, 16), 0, 0, w, 2)
    rect(c, GOLD_D, 0, 2, w, 13)
    rect(c, GOLD, 0, 3, w, 12)
    for x in (16, 48):
        cx, cy = x, 7.5
        for k in range(8):
            a = k * np.pi / 4
            line(c, GOLD_L, [(cx, cy), (cx + 5 * np.cos(a), cy + 4 * np.sin(a))], 0.8)
        circ(c, (255, 240, 180), cx, cy, 1.4)
    for x in range(0, w, 8):
        rect(c, GOLD_D, x + 2, 11, x + 6, 12.4)
    rect(c, (40, 20, 16), 0, 13, w, 14)
    # fluted pilasters at the repeat's edges (half each side) and in the middle
    for x0 in (-5, 27, 59):
        rect(c, GOLD_D, x0, 14, x0 + 10, 92)
        rect(c, GOLD, x0 + 1, 14, x0 + 9, 92)
        for f in range(3):
            rect(c, GOLD_D, x0 + 2.2 + f * 2.4, 18, x0 + 3.2 + f * 2.4, 88)
        rect(c, GOLD_L, x0, 14, x0 + 10, 16)
        rect(c, GOLD_L, x0, 88, x0 + 10, 92)
    # a fan sconce on each panel, glowing up the fabric
    for cx in (16, 48):
        m = c.mask().ellipse(cx - 7, 26, cx + 7, 46).arr()
        glow(c, m, (255, 200, 120), 6, 0.5)
        poly(c, GOLD, [(cx - 5, 36), (cx + 5, 36), (cx + 2, 44), (cx - 2, 44)])
        for k in range(5):
            line(c, GOLD_L, [(cx, 44), (cx - 5 + k * 2.5, 36)], 0.5)
        rect(c, (255, 236, 190), cx - 4, 35, cx + 4, 36.4)
    # dado rail and wainscot
    rect(c, GOLD_D, 0, 92, w, 96)
    rect(c, GOLD_L, 0, 92.6, w, 93.6)
    wood = ramp(fbm(w, h, 8, 3, R(431)), [(0, (44, 24, 16)), (1, (74, 42, 26))])
    c.over(wood, c.mask().rect(0, 96, w, 126).arr())
    for x in (0, 32):
        rect(c, (30, 16, 10), x + 3, 100, x + 29, 101)
        rect(c, (30, 16, 10), x + 3, 120, x + 29, 121)
        rect(c, (30, 16, 10), x + 3, 100, x + 4, 121)
        rect(c, (96, 58, 36), x + 28, 100, x + 29, 121)
    rect(c, (20, 12, 8), 0, 126, w, 128)
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return c.result()


# ------------------------------------------------------------------------------------------------ kitchens
@tex(22431, 'pizza_oven', kind='sprite')
def pizza_oven():
    """A domed brick pizza oven on a steel stand, its arched mouth full of fire, a peel leaning on it; 64x48."""
    w, h = 64, 48
    rng = R(432)
    c = Canvas(w, h)
    rect(c, STEEL_D, 6, 34, 8, 48)
    rect(c, STEEL_D, 56, 34, 58, 48)
    rect(c, STEEL, 2, 32, 62, 35)
    rect(c, STEEL_L, 2, 32, 62, 33)
    dome = c.mask().ellipse(4, 4, 60, 60).arr() * c.mask().rect(0, 0, w, 32).arr()
    c.over((150, 70, 46), dome)
    mort, hi = c.mask(), c.mask()
    for r, y in enumerate(np.arange(4, 32, 3.0)):
        mort.rect(0, y, w, y + 0.6)
        off = 0 if r % 2 == 0 else 3
        for x in np.arange(off, w, 6.0):
            mort.rect(x, y, x + 0.6, y + 3)
            hi.rect(x + 1, y + 1, x + 3, y + 1.6)
    c.over((96, 50, 36), mort.arr() * dome)
    c.over((176, 90, 60), hi.arr() * dome * 0.5)
    rect(c, (40, 40, 44), 28, 0, 36, 6)                       # the flue
    rect(c, (70, 70, 76), 27, 0, 37, 1.4)
    # the mouth
    ell(c, (40, 18, 10), 18, 14, 46, 42)
    rect(c, (40, 18, 10), 18, 28, 46, 32)
    m = c.mask().ellipse(20, 17, 44, 40).arr() * c.mask().rect(0, 0, w, 31).arr()
    glow(c, m, (255, 160, 40), 4, 0.9)
    ell(c, (250, 120, 30), 21, 19, 43, 40)
    rect(c, (40, 18, 10), 18, 31, 46, 32)
    for (fx, fh) in ((24, 7), (28, 10), (32, 12), (36, 9), (40, 6)):
        poly(c, (255, 220, 80), [(fx - 2, 31), (fx, 31 - fh), (fx + 2, 31)])
    ell(c, (250, 220, 150), 26, 27.5, 38, 30.5)                # a pizza going in
    for (px, py) in ((29, 29), (32, 28.6), (35, 29.2)):
        circ(c, (200, 40, 30), px, py, 0.8)
    rect(c, (210, 200, 180), 16, 31, 48, 32.4)                 # the hearth lip
    # the peel leaning on the right
    line(c, (150, 110, 60), [(54, 30), (62, 6)], 1.0)
    poly(c, (180, 186, 194), [(50, 31), (58, 31), (57, 36), (51, 36)])
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (30, 14, 10))


@tex(22432, 'taco_line', kind='sprite')
def taco_line():
    """TACO TERROR's line, 128x40: a shelf of hot sauces with skull labels over a steel steam table of pans (red
    salsa, green salsa, cheese, lettuce, beef, beans) and a tortilla warmer."""
    w, h = 128, 40
    rng = R(433)
    c = Canvas(w, h)
    # shelf and sauces
    rect(c, STEEL, 4, 10, 124, 12)
    rect(c, STEEL_D, 6, 12, 8, 16)
    rect(c, STEEL_D, 120, 12, 122, 16)
    sauces = [(200, 30, 20), (230, 120, 20), (60, 140, 40), (150, 20, 20), (240, 200, 40), (120, 30, 120)]
    for k in range(16):
        x = 6 + k * 7.3
        colr = sauces[k % len(sauces)]
        rect(c, colr, x, 2.5, x + 4, 10)
        rect(c, (240, 240, 236), x + 1.4, 0.5, x + 2.6, 2.6)
        rect(c, (250, 240, 220), x + 0.4, 5, x + 3.6, 8)
        if k % 2 == 0:                                         # a skull label
            circ(c, (30, 30, 30), x + 2, 6.2, 1.0)
            rect(c, (30, 30, 30), x + 1.4, 6.8, x + 2.6, 7.6)
        else:                                                  # a chilli
            poly(c, (200, 20, 20), [(x + 0.8, 5.6), (x + 3.2, 6.2), (x + 1.4, 7.6)])
    # steam table
    rect(c, STEEL_D, 0, 24, w, 40)
    rect(c, STEEL, 0, 22, w, 26)
    rect(c, STEEL_L, 0, 22, w, 23)
    for x in (6, 40, 74, 108):
        rect(c, (60, 64, 70), x, 30, x + 14, 37)
        rect(c, STEEL_L, x + 5, 32, x + 9, 33)
    fills = [(200, 40, 30), (80, 150, 50), (250, 200, 60), (120, 200, 90), (120, 70, 40), (110, 60, 40)]
    for k, colr in enumerate(fills):
        x = 4 + k * 20
        rect(c, (180, 186, 194), x, 19, x + 18, 23)
        ell(c, colr, x + 1, 18, x + 17, 22)
        for d in range(3):
            circ(c, tuple(min(255, int(v * 1.2)) for v in colr), x + 4 + d * 5, 19.6, 0.8)
    for k in range(3):                                         # steam
        x = 14 + k * 40
        line(c, (240, 240, 240), [(x, 17), (x + 2, 14), (x, 11.5)], 0.6, 0.35)
    # tortilla warmer on the end
    rrect(c, (200, 60, 40), 108, 14, 124, 22, 2)
    ptext(c, 'HOT', 116, 16, (250, 230, 200), align='center')
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (24, 22, 26))


@tex(22433, 'burger_grill', kind='sprite')
def burger_grill():
    """DUKE BURGER's kitchen, 128x40: a heat lamp over a pass with wrapped burgers, a flat-top grill with patties and
    flames licking up the back, a fryer with two baskets of fries."""
    w, h = 128, 40
    rng = R(434)
    c = Canvas(w, h)
    # the pass under its heat lamp (left)
    rect(c, (60, 60, 64), 4, 2, 36, 5)
    m = c.mask().rect(6, 5, 34, 18).arr()
    glow(c, m, (255, 120, 40), 3, 0.55)
    rect(c, (255, 200, 120), 6, 5, 34, 6)
    rect(c, STEEL, 2, 18, 38, 21)
    for k in range(5):
        x = 5 + k * 6.3
        rrect(c, (240, 220, 160) if k % 2 else (230, 230, 226), x, 13, x + 5, 18, 1.4)
        rect(c, (200, 40, 30), x + 1, 15, x + 4, 15.8)
    # the grill (middle)
    rect(c, STEEL_D, 40, 22, 92, 40)
    for x in (44, 60, 76):
        circ(c, (30, 30, 34), x + 4, 31, 1.6)
    rect(c, (40, 40, 44), 40, 6, 92, 8)                        # the hood edge
    m = c.mask().rect(42, 10, 90, 20).arr()
    glow(c, m, (255, 110, 20), 3, 0.6)
    for k in range(9):
        fx = 44 + k * 5.5
        poly(c, (255, 150, 30), [(fx - 2, 20), (fx, 12 + (k % 3) * 2), (fx + 2, 20)])
        poly(c, (255, 230, 90), [(fx - 1, 20), (fx, 16 + (k % 3)), (fx + 1, 20)])
    rect(c, (30, 30, 34), 40, 19, 92, 23)
    for k in range(6):
        ell(c, (110, 60, 34), 43 + k * 8, 17, 50 + k * 8, 21)
        line(c, (60, 30, 16), [(44.5 + k * 8, 19), (48.5 + k * 8, 19)], 0.5)
    rect(c, STEEL_L, 40, 22, 92, 23.2)
    # the fryer (right)
    rect(c, STEEL_D, 96, 20, 126, 40)
    rect(c, STEEL, 96, 18, 126, 22)
    rect(c, (200, 160, 50), 98, 16, 124, 19)                   # the oil
    for x in (100, 112):
        rect(c, (60, 60, 64), x, 8, x + 10, 17)
        for gx in range(5):
            rect(c, (40, 40, 44), x + gx * 2, 8, x + gx * 2 + 0.5, 17)
        for k in range(6):
            rect(c, (250, 210, 70), x + 1 + k * 1.5, 5 + (k % 2), x + 1.8 + k * 1.5, 10)
        line(c, (40, 40, 44), [(x + 5, 8), (x + 5, 3)], 0.8)
    for x in (100, 112):
        rect(c, (30, 30, 34), x + 3, 27, x + 7, 29)
    _dirt(c, rng, 0.66, 0.92, 0.14, 4)
    return px_outline(hard_alpha(c.result()), (24, 22, 26))


@tex(22434, 'soda_fountain', kind='sprite')
def soda_fountain():
    """A countertop soda fountain, 64x48: a lit header, four taps over a drip tray, a stack of cups beside it."""
    w, h = 64, 48
    rng = R(435)
    c = Canvas(w, h)
    rect(c, STEEL_D, 4, 6, 50, 48)
    rect(c, STEEL, 5, 7, 49, 47)
    m = c.mask().rect(5, 7, 49, 18).arr()
    glow(c, m, (120, 200, 255), 2, 0.5)
    labels = [((200, 30, 30), 'COLA'), ((240, 140, 20), 'ORNG'), ((60, 170, 60), 'LIME'), ((110, 60, 30), 'ROOT')]
    for k, (colr, txt) in enumerate(labels):
        x = 6 + k * 11
        rect(c, colr, x, 8, x + 10, 17)
        circ(c, (255, 255, 255), x + 5, 12.5, 3.0)                # a plain round logo, a swoosh across it
        circ(c, colr, x + 5, 12.5, 2.0)
        line(c, (255, 255, 255), [(x + 1, 14.5), (x + 5, 11.5), (x + 9, 10.5)], 0.8)
        rect(c, (40, 40, 44), x + 3.5, 19, x + 6.5, 25)
        rect(c, (30, 30, 34), x + 4.4, 25, x + 5.6, 27)
    rect(c, (40, 40, 44), 6, 38, 48, 42)
    for x in range(7, 48, 3):
        rect(c, (90, 96, 104), x, 38.6, x + 1.4, 41.4)
    rect(c, STEEL_L, 5, 7, 49, 8)
    for k in range(5):                                         # cups
        y = 22 + k * 4.6
        poly(c, (240, 240, 236), [(52, y), (62, y), (61, y + 4.6), (53, y + 4.6)])
        rect(c, (200, 30, 30), 53, y + 1.4, 61, y + 2.6)
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (24, 22, 26))


@tex(22435, 'cash_register', kind='sprite')
def cash_register():
    """An old cash register, 32x32: the price window on top, a bank of keys, the drawer below."""
    w, h = 32, 32
    rng = R(436)
    c = Canvas(w, h)
    rect(c, (40, 40, 44), 10, 2, 22, 9)
    rect(c, (30, 60, 30), 11, 3, 21, 7)
    ptext(c, '4.99', 16, 3.4, (120, 255, 120), align='center')
    poly(c, (180, 160, 120), [(4, 12), (28, 12), (30, 24), (2, 24)])
    rect(c, (150, 130, 96), 2, 24, 30, 32)
    rect(c, (110, 96, 70), 4, 26, 28, 30)
    rect(c, (210, 190, 150), 13, 27.4, 19, 28.6)
    for r in range(3):
        for k in range(6):
            x = 6 + k * 3.6 + r * 0.6
            y = 13.6 + r * 3.2
            rect(c, (240, 236, 226) if (r + k) % 4 else (200, 40, 30), x, y, x + 2.4, y + 2.2)
    rect(c, (90, 80, 60), 10, 9, 22, 12)
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (24, 20, 16))


@tex(22436, 'pizza_boxes', kind='sprite')
def pizza_boxes():
    """A stack of white pizza boxes stamped LITTLE NEROS (Home Alone), 64x32, the top one open on a pizza."""
    w, h = 64, 32
    rng = R(437)
    c = Canvas(w, h)
    for k in range(4):                                         # the closed boxes, slightly askew
        y = 30 - k * 5
        dx = (0, 1.5, -1, 0.5)[k]
        rect(c, (232, 226, 210), 4 + dx, y - 5, 60 + dx, y)
        rect(c, (190, 180, 160), 4 + dx, y - 1, 60 + dx, y)
        rect(c, (200, 40, 30), 6 + dx, y - 4, 10 + dx, y - 2)
    # the open box on top: its lid up behind, a pizza in it
    rect(c, (210, 202, 186), 6, 1, 58, 9)
    rect(c, (232, 226, 210), 7, 2, 57, 8)
    ptext(c, 'LITTLE NEROS', 32, 3, (200, 40, 30), align='center')
    poly(c, (232, 226, 210), [(4, 15), (60, 15), (58, 9), (6, 9)])
    ell(c, (220, 160, 70), 10, 9.4, 54, 14.6)
    ell(c, (240, 200, 90), 12, 10, 52, 14)
    for (px, py) in ((18, 12), (25, 11), (32, 12.6), (39, 11.2), (46, 12.2), (29, 13.4), (41, 13.4)):
        ell(c, (190, 40, 30), px - 1.4, py - 0.8, px + 1.4, py + 0.8)
    _dirt(c, rng, 0.66, 0.92, 0.14, 4)
    return px_outline(hard_alpha(c.result()), (40, 30, 24))


@tex(22437, 'big_kahuna_bag', kind='sprite')
def big_kahuna_bag():
    """A BIG KAHUNA BURGER takeout bag (Pulp Fiction), 48x32: a brown paper bag with a palm and the name, a soda cup
    beside it."""
    w, h = 48, 32
    rng = R(438)
    c = Canvas(w, h)
    poly(c, (176, 132, 84), [(2, 6), (31, 6), (32, 32), (1, 32)])
    for x in (5, 10, 15, 20, 25, 29):                          # the folded top
        poly(c, (150, 110, 66), [(x - 2.5, 6), (x, 3), (x + 2.5, 6)])
    rect(c, (150, 110, 66), 1, 30, 32, 32)
    line(c, (90, 60, 30), [(16, 24), (17, 15)], 0.8)          # a palm
    for a in (-1, 1):
        poly(c, (40, 120, 50), [(17, 15), (17 + a * 7, 13), (17 + a * 2, 16)])
        poly(c, (40, 120, 50), [(17, 15), (17 + a * 6, 18.5), (17 + a * 1.5, 16)])
    ptext(c, 'BIG', 16.5, 8, (180, 30, 20), align='center')
    ptext(c, 'KAHUNA', 16.5, 25.4, (180, 30, 20), align='center')
    poly(c, (240, 240, 236), [(35, 14), (46, 14), (45, 32), (36, 32)])  # a cup with a straw
    rect(c, (230, 140, 30), 35.6, 20, 45.4, 23.4)
    line(c, (200, 30, 30), [(41, 14), (43, 6)], 0.8)
    rect(c, (210, 210, 206), 34.6, 13, 46.4, 14.6)
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (40, 26, 14))


for _t in range(22430, 22438):
    NCOL[_t] = 32
