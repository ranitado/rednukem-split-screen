# SPIN CITY (the record store) and AMMO DEPOT (the gun shop), tiles 22410-22418: LP shelving walls, crate bins of
# records, a guitar wall with the NO STAIRWAY - DENIED! card (Wayne's World), the DAMN THE MAN! SAVE THE EMPIRE!
# bedsheet (Empire Records); a gun-rack wall, a glass display case, the shop's 40-watt notice (The Terminator).
# Original art for this project.
#   python make_textures.py 22410 22411 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, ptw, px_outline, hard_alpha, vgrad, star_pts

WOOD, WOOD_D, WOOD_L = (120, 74, 40), (70, 42, 24), (168, 112, 64)
SLEEVES = [(220, 40, 40), (240, 200, 40), (40, 120, 200), (30, 30, 34), (240, 236, 220), (60, 170, 90),
           (200, 80, 180), (250, 130, 40), (110, 70, 150), (150, 150, 156), (20, 160, 170), (180, 30, 60)]


def _cover(c, x, y, s, kind):
    """A face-out LP sleeve, s pixels square."""
    bgs = ((250, 210, 50), (24, 22, 26), (250, 120, 180), (190, 30, 30))
    rect(c, (20, 18, 20), x - 0.5, y - 0.5, x + s + 0.5, y + s + 0.5)
    rect(c, bgs[kind], x, y, x + s, y + s)
    m = x + s / 2
    if kind == 0:     # a face in sunglasses
        circ(c, (220, 160, 120), m, y + s * 0.5, s * 0.3)
        rect(c, (20, 20, 20), m - s * 0.3, y + s * 0.42, m + s * 0.3, y + s * 0.52)
        rect(c, (60, 30, 20), m - s * 0.3, y + s * 0.18, m + s * 0.3, y + s * 0.3)
    elif kind == 1:   # metal: a lightning bolt
        poly(c, (240, 240, 250), [(m + 1, y + 1), (m - 3, y + s * 0.55), (m, y + s * 0.55), (m - 1.5, y + s - 1),
                                  (m + 3, y + s * 0.42), (m, y + s * 0.42)])
    elif kind == 2:   # synth-pop: shapes
        circ(c, (30, 200, 210), x + s * 0.35, y + s * 0.4, s * 0.22)
        poly(c, (40, 30, 60), [(x + s * 0.5, y + s * 0.9), (x + s * 0.9, y + s * 0.9), (x + s * 0.7, y + s * 0.45)])
    else:             # punk: a skull
        circ(c, (240, 236, 220), m, y + s * 0.42, s * 0.28)
        rect(c, (240, 236, 220), m - s * 0.15, y + s * 0.6, m + s * 0.15, y + s * 0.78)
        circ(c, (20, 20, 20), m - s * 0.11, y + s * 0.42, s * 0.08)
        circ(c, (20, 20, 20), m + s * 0.11, y + s * 0.42, s * 0.08)


@tex(22410, 'lp_wall')
def lp_wall():
    """SPIN CITY's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: a purple band,
    two ledges of face-out sleeves, three shelves of LP spines, a wooden cabinet below."""
    w, h = 64, 128
    rng = R(410)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (54, 46, 60)), (1, (74, 64, 80))]))
    rect(c, (24, 20, 28), 0, 0, w, 5)
    rect(c, (110, 40, 150), 0, 5, w, 9)
    rect(c, (200, 120, 240), 0, 5, w, 5.8)
    kinds = (0, 1, 2, 3, 2, 0, 3, 1)
    for row, y in enumerate((12, 30)):
        for k in range(4):
            _cover(c, 2.5 + k * 16, y, 13, kinds[row * 4 + k])
        rect(c, WOOD_L, 0, y + 13, w, y + 14.2)
        rect(c, WOOD_D, 0, y + 14.2, w, y + 15.5)
    # shelves of spines
    for y0 in (50, 70, 90):
        rect(c, (20, 16, 20), 0, y0, w, y0 + 18)
        x = 0.0
        while x < w:
            wd = rng.choice([0.8, 1.0, 1.2])
            colr = SLEEVES[int(rng.integers(0, len(SLEEVES)))]
            hgt = rng.uniform(15.0, 17.2)
            rect(c, colr, x, y0 + 18 - hgt, min(w, x + wd), y0 + 18)
            x += wd + 0.15
        for dx in (14, 41):          # divider cards
            rect(c, (240, 240, 232), dx, y0 - 1.5, dx + 1.4, y0 + 18)
        rect(c, WOOD_L, 0, y0 + 18, w, y0 + 19)
        rect(c, WOOD_D, 0, y0 + 19, w, y0 + 20)
    # the cabinet
    rect(c, WOOD, 0, 110, w, 126)
    for x in (0, 32):
        rect(c, WOOD_D, x, 110, x + 0.8, 126)
        rect(c, (200, 180, 120), x + 14, 117, x + 18, 118)
    rect(c, WOOD_D, 0, 110, w, 111)
    rect(c, (20, 16, 18), 0, 126, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.18, 4)
    return c.result()


@tex(22411, 'bin_front')
def bin_front():
    """A record crate bin's side, 64x32 (512 x 288 units, the bin's height): a light rim, dark planks, label cards
    ROCK and METAL in brass holders, a kick strip."""
    w, h = 64, 32
    rng = R(411)
    planks = ramp(fbm(w, h, 2, 3, rng, cy=1), [(0, (84, 50, 28)), (1, (122, 76, 42))])
    c = Canvas(w, h, bg=planks)
    for x in (0, 16, 32, 48):
        rect(c, (50, 30, 18), x, 3, x + 0.7, 29)
    rect(c, WOOD_L, 0, 0, w, 3)
    rect(c, (210, 160, 100), 0, 0, w, 0.8)
    for cx, label in ((16, 'ROCK'), (48, 'METAL')):
        rect(c, (180, 140, 60), cx - 12, 8, cx + 12, 16)
        rect(c, (244, 240, 226), cx - 11, 9, cx + 11, 15)
        ptext(c, label, cx, 9.5, (30, 24, 24), align='center')
    rect(c, (30, 22, 18), 0, 29, w, 32)
    _dirt(c, rng, 0.6, 0.88, 0.25, 4)
    return c.result()


@tex(22412, 'bin_top')
def bin_top():
    """Records standing in a bin, seen from above (64x64 floor): sleeve tops in rows, white divider cards."""
    w, h = 64, 64
    rng = R(412)
    c = Canvas(w, h, bg=(16, 12, 14))
    y = 0.0
    k = 0
    while y < h:
        if k % 9 == 4:                  # a divider card sticking up
            rect(c, (244, 242, 236), 0, y, w, y + 1.4)
            y += 1.8
        else:
            colr = SLEEVES[int(rng.integers(0, len(SLEEVES)))]
            rect(c, colr, 0, y, w, y + 1.1)
            rect(c, tuple(min(255, v + 40) for v in colr), 0, y, w, y + 0.35)
            y += 1.5
        k += 1
    shade_n = stretch(fbm(c.W, c.H, 4, 2, rng), 0.4, 0.9)
    c.mul(1 - 0.25 * shade_n)
    return c.result()


def _guitar(c, x, y, kind, body, guard=(240, 236, 226)):
    """A guitar hanging by its headstock at (x, y), 0 strat, 1 v, 2 single-cut, 3 bass."""
    neck_len = 26 if kind != 3 else 30
    by = y + neck_len
    rect(c, (40, 40, 44), x - 0.6, y - 2, x + 0.6, y)                      # the hanger
    rect(c, (30, 26, 24), x - 2, y, x + 2, y + 4)                           # headstock
    for k in range(3):
        circ(c, (200, 200, 206), x - 2.4, y + 1 + k * 1.2, 0.5)
    rect(c, (150, 100, 50), x - 1, y + 4, x + 1, by)                        # neck
    for k in range(6):
        rect(c, (220, 220, 210), x - 1, y + 6 + k * 3, x + 1, y + 6.4 + k * 3)
    if kind == 0:
        ell(c, body, x - 7, by - 2, x + 7, by + 14)
        ell(c, body, x - 6, by - 6, x - 1, by + 2)
        ell(c, body, x + 1, by - 5, x + 6, by + 3)
        poly(c, guard, [(x - 3, by), (x + 4, by + 1), (x + 3, by + 10), (x - 4, by + 9)])
    elif kind == 1:
        poly(c, body, [(x - 2, by - 2), (x + 2, by - 2), (x + 9, by + 16), (x + 5, by + 16), (x, by + 6),
                       (x - 5, by + 16), (x - 9, by + 16)])
        poly(c, guard, [(x - 2, by), (x + 2, by), (x + 4, by + 6), (x - 4, by + 6)])
    elif kind == 2:
        ell(c, body, x - 7, by - 1, x + 7, by + 14)
        ell(c, body, x - 6, by - 4, x + 2, by + 4)
        ell(c, (250, 220, 120), x - 5, by + 1, x + 5, by + 12, 0.35)
        rect(c, guard, x - 3, by + 3, x + 3, by + 6)
    else:
        ell(c, body, x - 6, by - 1, x + 6, by + 15)
        ell(c, body, x - 6, by - 6, x - 1, by + 3)
        ell(c, body, x + 2, by - 4, x + 6, by + 3)
        poly(c, guard, [(x - 3, by + 1), (x + 3, by + 2), (x + 2, by + 9), (x - 3, by + 8)])
    for k in range(2):                                                      # pickups, bridge
        rect(c, (30, 30, 34), x - 2.5, by + 3 + k * 3, x + 2.5, by + 4.2 + k * 3)
    rect(c, (190, 190, 196), x - 2, by + 10, x + 2, by + 11)
    for k in range(3):
        circ(c, (230, 220, 190), x + 4 - k * 1.2, by + 9 + k * 1.4, 0.6)


@tex(22413, 'guitar_wall', kind='sign')
def guitar_wall():
    """Five guitars hanging on a dark slatwall panel."""
    w, h = 128, 64
    rng = R(413)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 3, 2, rng), [(0, (36, 30, 34)), (1, (52, 44, 48))]))
    for y in range(4, h, 5):
        rect(c, (18, 14, 16), 0, y, w, y + 0.8)
    for i, (kind, body) in enumerate(((0, (200, 30, 30)), (1, (240, 240, 236)), (2, (230, 160, 40)),
                                      (3, (30, 30, 34)), (0, (40, 110, 200)))):
        x = 14 + i * 25
        _guitar(c, x, 6, kind, body, guard=(240, 236, 226) if body != (240, 240, 236) else (30, 30, 34))
    _frame(c, w, h, (24, 20, 22), 1)
    _dirt(c, rng, 0.62, 0.9, 0.2)
    return c.result()


@tex(22414, 'sign_no_stairway', kind='sign')
def sign_no_stairway():
    """The guitar shop's card: NO STAIRWAY TO HEAVEN in marker, a red DENIED! stamp, a crossed-out guitar."""
    w, h = 64, 32
    rng = R(414)
    c = Canvas(w, h, bg=_card_bg(w, h, rng))
    rect(c, (200, 30, 30), 1, 1, 63, 2)
    rect(c, (200, 30, 30), 1, 30, 63, 31)
    hand_text(c, 'NO', 9, 6, (20, 20, 24), rng, font='big', align='center')
    hand_text(c, 'STAIRWAY', 19, 5, (20, 20, 24), rng, align='left')
    hand_text(c, 'TO HEAVEN', 19, 11, (20, 20, 24), rng, align='left')
    # the stamp, tilted
    sm = c.mask()
    sm.poly([(8, 25), (56, 19), (57, 27), (9, 33)], 255)
    sm.poly([(9.5, 25.6), (54.6, 20), (55.5, 26.2), (10.4, 31.8)], 0)
    c.over((210, 30, 30), sm.arr() * 0.9)
    draw_text(c, 'DENIED!', 32, 20.6, 0.95, 0.95, (210, 30, 30), width=1.2, align='center', italic=0.0)
    _dirt(c, rng, 0.62, 0.9, 0.18)
    return c.result()


def _card_bg(w, h, rng):
    return ramp(fbm(w, h, 3, 2, rng), [(0, (226, 220, 200)), (1, (246, 242, 228))])


def hand_text(c, text, x, y, colour, rng, font='tiny', align='left'):
    """Marker lettering: the pixel font with each glyph nudged a little."""
    from tex_shops import hand_text as _ht
    return _ht(c, text, x, y, colour, rng, font=font, align=align)


@tex(22415, 'banner_empire', kind='sprite')
def banner_empire():
    """A bedsheet banner hand-painted DAMN THE MAN! / SAVE THE EMPIRE!, tied up by its corners, sagging."""
    w, h = 128, 32
    rng = R(415)
    c = Canvas(w, h)
    top = [(2 + k * 4, 3 + 1.6 * math.sin(k * math.pi / 31)) for k in range(32)] + [(126, 3)]
    bottom = [(126 - k * 4, 29 + 1.2 * math.sin(k * 0.9) + 1.0 * math.sin(k * math.pi / 31)) for k in range(32)] + [(2, 29)]
    poly(c, (238, 234, 220), top + bottom)
    folds = stretch(fbm(c.W, c.H, 6, 2, rng, cy=2), 0.3, 0.9)
    c.mul(1 - 0.18 * folds)
    for k in range(5):
        x = 14 + k * 25
        line(c, (200, 196, 182), [(x, 4), (x + 3, 16), (x + 1, 28)], 0.5)
    for x in (2, 126):
        circ(c, (60, 50, 40), x, 3, 1.4)
        line(c, (80, 70, 60), [(x, 3), (x + (4 if x < 64 else -4), 0)], 0.6)
    hand_text(c, 'DAMN THE MAN!', 64, 6, (20, 20, 24), rng, font='big', align='center')
    hand_text(c, 'SAVE THE EMPIRE!', 64, 17, (200, 30, 30), rng, font='big', align='center')
    for (x, y) in ((10, 22), (117, 9)):
        poly(c, (200, 30, 30), star_pts(x, y, 3.0, 1.2))
    _dirt(c, rng, 0.62, 0.9, 0.2)
    return px_outline(hard_alpha(c.result()), (60, 54, 44))


# ------------------------------------------------------------------------------------------------ AMMO DEPOT
def _rifle(c, x, y, kind, wood=(130, 76, 38)):
    """A long gun lying level, its muzzle to the left, x the stock's butt."""
    metal = (50, 52, 58)
    if kind == 0:     # pump shotgun
        rect(c, metal, x - 44, y, x - 12, y + 1.4)
        rect(c, metal, x - 44, y + 1.6, x - 22, y + 2.6)
        rect(c, wood, x - 34, y + 1.4, x - 26, y + 3.2)
        rect(c, metal, x - 16, y - 0.4, x - 8, y + 2.6)
        poly(c, wood, [(x - 9, y), (x, y + 1), (x, y + 5), (x - 4, y + 4.6), (x - 9, y + 2.4)])
    elif kind == 1:   # lever-action
        rect(c, metal, x - 46, y + 0.4, x - 14, y + 1.6)
        rect(c, wood, x - 34, y + 1.6, x - 20, y + 2.8)
        rect(c, metal, x - 16, y, x - 9, y + 2.8)
        line(c, metal, [(x - 14, y + 2.8), (x - 13, y + 5), (x - 9, y + 5), (x - 9, y + 2.8)], 0.6)
        poly(c, wood, [(x - 9, y + 0.4), (x, y + 1.6), (x, y + 5.4), (x - 4, y + 4.6), (x - 9, y + 2.6)])
    else:             # assault rifle, black
        rect(c, metal, x - 46, y + 0.6, x - 34, y + 1.4)
        rect(c, (30, 30, 34), x - 34, y, x - 10, y + 3)
        rect(c, (30, 30, 34), x - 26, y - 2, x - 16, y)
        rect(c, (30, 30, 34), x - 24, y + 3, x - 21, y + 7)
        rect(c, (30, 30, 34), x - 16, y + 3, x - 14, y + 5.6)
        poly(c, (30, 30, 34), [(x - 10, y), (x, y + 0.6), (x, y + 4.4), (x - 10, y + 3)])
    rect(c, (240, 220, 80), x - 6, y + 5.5, x - 1, y + 8)          # price tag


def _pistol(c, x, y, colr=(46, 48, 54), grip=(90, 54, 30), s=1.0, edge=None):
    def P(px, py):
        return (x + px * s, y + py * s)
    if edge is not None:                 # a pale rim so a dark gun reads on a dark ground
        for dx, dy in ((-0.7, 0), (0.7, 0), (0, -0.7), (0, 0.7)):
            rect(c, edge, x + dx, y + dy, x + 9 * s + dx, y + 2.4 * s + dy)
            poly(c, edge, [(p[0] + dx, p[1] + dy) for p in (P(6, 2.4), P(9, 2.4), P(10, 7), P(7, 7))])
    rect(c, colr, x, y, x + 9 * s, y + 2.4 * s)
    rect(c, (20, 20, 22), x, y + 0.6 * s, x + 0.8 * s, y + 1.4 * s)
    poly(c, grip, [P(6, 2.4), P(9, 2.4), P(10, 7), P(7, 7)])
    line(c, colr, [P(5, 2.4), P(5, 4), P(7, 4)], 0.5 * s)


@tex(22416, 'gun_wall')
def gun_wall():
    """AMMO DEPOT's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: a red band,
    pegboard with long guns on hooks and a row of pistols, a shelf of ammo boxes, a steel cabinet."""
    w, h = 64, 128
    rng = R(416)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (150, 116, 76)), (1, (178, 142, 96))]))
    for y in range(12, 96, 3):                     # pegboard holes
        for x in range(1, 64, 3):
            rect(c, (90, 66, 40), x, y, x + 0.8, y + 0.8)
    rect(c, (24, 20, 20), 0, 0, w, 4)
    rect(c, (170, 24, 24), 0, 4, w, 10)
    for x in range(4, 64, 8):
        poly(c, (240, 236, 220), star_pts(x, 7, 2.0, 0.8))
    rect(c, (240, 236, 220), 0, 10, w, 11)
    for k, (y, kind) in enumerate(((22, 0), (36, 1), (50, 2))):
        x = 54 if k % 2 == 0 else 58
        for hx in (x - 40, x - 12):                 # hooks
            rect(c, (200, 200, 206), hx, y - 2, hx + 1, y + 1)
        _rifle(c, x, y, kind)
        _rifle(c, x + 64, y, kind)
    for k in range(4):
        _pistol(c, 4 + k * 16, 66, ((46, 48, 54), (170, 170, 178), (46, 48, 54), (30, 30, 34))[k])
        rect(c, (240, 220, 80), 6 + k * 16, 75, 11 + k * 16, 77)
    # the shelf of ammo boxes
    rect(c, (60, 60, 66), 0, 96, w, 98)
    x = 1.0
    i = 0
    while x < w - 2:
        bw = (6, 8, 5, 7)[i % 4]
        colr = ((200, 40, 30), (40, 140, 60), (230, 190, 40), (40, 80, 170))[i % 4]
        bh = (8, 6, 9, 7)[i % 4]
        rect(c, colr, x, 96 - bh, x + bw, 96)
        rect(c, (240, 236, 220), x + 1, 96 - bh + 2, x + bw - 1, 96 - bh + 4)
        x += bw + 1.2
        i += 1
    rect(c, (110, 112, 118), 0, 98, w, 126)
    for x in (0, 32):
        rect(c, (70, 72, 78), x, 98, x + 0.8, 126)
        rect(c, (200, 200, 206), x + 26, 108, x + 28, 116)
    rect(c, (24, 24, 28), 0, 126, w, 128)
    _dirt(c, rng, 0.6, 0.88, 0.25, 4)
    return c.result()


@tex(22417, 'gun_case')
def gun_case():
    """The counter's glass display case, 64x32 (512 x 384 units): a chrome rim, pistols on red velvet behind the
    glass with price tags, reflections, a wooden plinth."""
    w, h = 64, 32
    rng = R(417)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (190, 40, 50)), (1, (120, 20, 30))]))
    _pistol(c, 4, 5, (40, 42, 48), s=1.5, edge=(230, 200, 200))
    _pistol(c, 23, 9, (200, 200, 208), grip=(30, 30, 30), s=1.4, edge=(60, 10, 16))
    _pistol(c, 43, 4, (30, 30, 34), grip=(130, 76, 32), s=1.5, edge=(230, 200, 200))
    for (x, y) in ((8, 18), (26, 21), (46, 17)):
        rect(c, (240, 236, 220), x, y, x + 6, y + 2.6)
        rect(c, (200, 30, 30), x + 1, y + 1, x + 5, y + 1.6)
    for k in range(3):                       # reflections
        x = 6 + k * 22
        poly(c, (255, 255, 255), [(x, 2), (x + 4, 2), (x - 3, 22), (x - 7, 22)], 0.18)
    rect(c, (200, 204, 212), 0, 0, w, 2)
    rect(c, (250, 252, 255), 0, 0, w, 0.6)
    rect(c, (150, 154, 162), 0, 22, w, 23.4)
    rect(c, WOOD, 0, 23.4, w, 31)
    rect(c, WOOD_D, 0, 31, w, 32)
    for x in (0, 32):
        rect(c, (150, 154, 162), x, 0, x + 1, 23)
    _dirt(c, rng, 0.62, 0.9, 0.16, 4)
    return c.result()


@tex(22418, 'sign_plasma', kind='sign')
def sign_plasma():
    """The gun shop's notice, after The Terminator: ONLY WHAT YOU SEE, PAL / NO PHASED PLASMA RIFLES / IN THE
    40-WATT RANGE, on a yellow card with a crossed-out ray gun."""
    w, h = 128, 32
    rng = R(418)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 3, 2, rng), [(0, (226, 190, 40)), (1, (250, 214, 70))]))
    rect(c, (30, 26, 24), 0, 0, w, 2)
    rect(c, (30, 26, 24), 0, 30, w, 32)
    # a ray gun, crossed out
    poly(c, (60, 64, 72), [(6, 12), (20, 10), (22, 14), (14, 16), (12, 22), (8, 22), (9, 16), (6, 15)])
    for k in range(3):
        rect(c, (120, 200, 255), 20 + k * 2.4, 11, 21 + k * 2.4, 13)
    circ(c, (200, 30, 30), 14, 16, 9.5)
    circ(c, (238, 202, 56), 14, 16, 7.8)
    poly(c, (200, 30, 30), [(7, 10.5), (8.5, 9), (21, 21.5), (19.5, 23)])
    ptext(c, 'ONLY WHAT YOU SEE, PAL', 76, 4, (30, 26, 24), align='center')
    ptext(c, 'NO PHASED PLASMA RIFLES', 76, 12, (180, 20, 20), align='center')
    ptext(c, 'IN THE 40-WATT RANGE', 76, 20, (30, 26, 24), align='center')
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


for _t in range(22410, 22419):
    NCOL[_t] = 32
