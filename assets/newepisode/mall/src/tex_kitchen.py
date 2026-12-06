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
    """STARLIGHT 6's lobby wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across, long
    abandoned: a tarnished gold crown band (reeded, plain), a burgundy fabric panel faded and water-stained between
    fluted pilasters gone dull, a dead fan sconce on each panel (no light, dust on its rim), a gold dado rail, dark
    wood wainscot below, scuffed."""
    from tex_remake import streaks, stains
    w, h = 64, 128
    rng = R(430)
    gold, gold_d, gold_l = (146, 120, 70), (92, 74, 42), (170, 146, 98)      # the gilt dulled and tarnished
    fab = ramp(fbm(w, h, 6, 3, rng), [(0, (78, 26, 34)), (1, (102, 38, 48))])
    c = Canvas(w, h, bg=fab)
    for x in range(0, w, 4):                                  # the fabric's soft vertical pleats
        rect(c, (60, 18, 26), x, 14, x + 0.8, 92, 0.45)
    # crown band: plain reeds and dentils
    rect(c, (40, 24, 18), 0, 0, w, 2)
    rect(c, gold_d, 0, 2, w, 13)
    rect(c, gold, 0, 3, w, 12)
    for y in (4.6, 6.8, 9.0):
        rect(c, gold_d, 0, y, w, y + 0.7, 0.8)
        rect(c, gold_l, 0, y - 0.6, w, y, 0.5)
    for x in range(0, w, 8):
        rect(c, gold_d, x + 2, 10.6, x + 6, 12.2)
    rect(c, (40, 24, 18), 0, 13, w, 14)
    # fluted pilasters at the repeat's edges (half each side) and in the middle
    for x0 in (-5, 27, 59):
        rect(c, gold_d, x0, 14, x0 + 10, 92)
        rect(c, gold, x0 + 1, 14, x0 + 9, 92)
        for f in range(3):
            rect(c, gold_d, x0 + 2.2 + f * 2.4, 18, x0 + 3.2 + f * 2.4, 88)
        rect(c, gold_l, x0, 14, x0 + 10, 16)
        rect(c, gold_l, x0, 88, x0 + 10, 92)
    # a dead fan sconce on each panel: a fluted shell, its bulb long gone grey
    for cx in (16, 48):
        poly(c, gold_d, [(cx - 6.5, 37), (cx + 6.5, 37), (cx + 3, 45), (cx - 3, 45)])
        poly(c, gold, [(cx - 5.5, 37.6), (cx + 5.5, 37.6), (cx + 2.4, 44.2), (cx - 2.4, 44.2)])
        for k in range(5):
            line(c, gold_d, [(cx - 2 + k, 44), (cx - 5 + k * 2.5, 38)], 0.4)
        rect(c, (84, 80, 74), cx - 4, 36, cx + 4, 37.2)                    # the dead tube, dusty
        rect(c, (112, 106, 96), cx - 6.5, 36.6, cx + 6.5, 37.4, 0.6)       # dust along the rim
        rect(c, (60, 56, 50), cx - 1, 45, cx + 1, 47)                      # the wall plate
    # dado rail and wainscot
    rect(c, gold_d, 0, 92, w, 96)
    rect(c, gold_l, 0, 92.6, w, 93.6)
    wood = ramp(fbm(w, h, 8, 3, R(431)), [(0, (40, 24, 16)), (1, (66, 40, 26))])
    c.over(wood, c.mask().rect(0, 96, w, 126).arr())
    for x in (0, 32):
        rect(c, (28, 16, 10), x + 3, 100, x + 29, 101)
        rect(c, (28, 16, 10), x + 3, 120, x + 29, 121)
        rect(c, (28, 16, 10), x + 3, 100, x + 4, 121)
        rect(c, (84, 54, 34), x + 28, 100, x + 29, 121)
    rect(c, (20, 12, 8), 0, 126, w, 128)
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    stains(c, rng, 0.4, 3, bloom=(120, 84, 70), tide=(70, 40, 36), m=np.clip((Y - 14) / 30, 0, 1) * (Y < 92))
    streaks(c, rng, 0.3, 16, colour=(0.82, 0.78, 0.74), top=14)
    c.over((90, 84, 76), c.mask().rect(0, 112, w, 126).arr() * stretch(fbm(c.W, c.H, 10, 3, rng), 0.55, 0.85) * 0.5)  # scuffs low
    _dirt(c, rng, 0.6, 0.9, 0.25, 4)
    return c.result()


# ------------------------------------------------------------------------------------------------ kitchens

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
    """A BIG KAHUNA BURGER takeout bag (Pulp Fiction), 48x32: a brown paper bag, the name printed on it in faded red
    (lettering only), a grease stain, a soda cup beside it."""
    w, h = 48, 32
    rng = R(438)
    c = Canvas(w, h)
    poly(c, (176, 132, 84), [(2, 6), (31, 6), (32, 32), (1, 32)])
    for x in (5, 10, 15, 20, 25, 29):                          # the folded top
        poly(c, (150, 110, 66), [(x - 2.5, 6), (x, 3), (x + 2.5, 6)])
    rect(c, (150, 110, 66), 1, 30, 32, 32)
    ptext(c, 'BIG', 16.5, 11, (150, 54, 40), align='center')
    ptext(c, 'KAHUNA', 16.5, 19, (150, 54, 40), align='center')
    ell(c, (136, 96, 56), 18, 22, 29, 29, 0.5)                 # a grease stain soaked through
    poly(c, (240, 240, 236), [(35, 14), (46, 14), (45, 32), (36, 32)])  # a cup with a straw
    rect(c, (230, 140, 30), 35.6, 20, 45.4, 23.4)
    line(c, (200, 30, 30), [(41, 14), (43, 6)], 0.8)
    rect(c, (210, 210, 206), 34.6, 13, 46.4, 14.6)
    _dirt(c, rng, 0.66, 0.92, 0.12, 4)
    return px_outline(hard_alpha(c.result()), (40, 26, 14))


for _t in range(22430, 22438):
    NCOL[_t] = 32
