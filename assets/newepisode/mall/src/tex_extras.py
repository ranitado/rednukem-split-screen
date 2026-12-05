# Round 14's extras, tiles 22488-22490: the FALLOUT SHELTER sign of the old shelter behind garage B1's cracked wall;
# the scar of a phone booth torn out of the entrance hall's wall (Commando); the card in BRANDT'S window display
# (Mannequin).  Original art for this project.
#   python make_textures.py 22488 22489 22490      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, circ, poly, line, ptext, hard_alpha

YELLOW, BLACK = (232, 190, 40), (24, 22, 20)
GOLD, GOLD_D = (214, 176, 84), (130, 98, 40)


@tex(22488, 'sign_fallout_shelter', kind='sign')
def sign_fallout_shelter():
    """A 1950s civil-defence sign, 64x64: three yellow triangles in a black disc on yellow, FALLOUT over SHELTER in
    black bands; old, rust-streaked."""
    w, h = 64, 64
    rng = R(488)
    c = Canvas(w, h, bg=YELLOW)
    rect(c, BLACK, 0, 0, w, 2)
    rect(c, BLACK, 0, h - 2, w, h)
    circ(c, BLACK, 32, 22, 18)
    for k in range(3):                                   # the trefoil: three triangles pointing at the middle
        a0 = math.radians(-90 + 120 * k)
        pts = [(32 + 2.5 * math.cos(a0), 22 + 2.5 * math.sin(a0))]
        for da in (-30, 30):
            a = a0 + math.radians(da)
            pts.append((32 + 16 * math.cos(a), 22 + 16 * math.sin(a)))
        poly(c, YELLOW, pts)
    rect(c, BLACK, 2, 42, 62, 51)
    ptext(c, 'FALLOUT', 32, 43, YELLOW, font='big', align='center')
    ptext(c, 'SHELTER', 32, 53, BLACK, font='big', align='center')
    # rust: streaks running down from the four screw holes, and a bloom of age
    for (x, y) in ((4, 4), (59, 4), (4, 59), (59, 59)):
        circ(c, (60, 40, 24), x, y, 1.2)
        line(c, (120, 64, 30), [(x, y + 1), (x + rng.uniform(-1, 1), y + 6 + rng.uniform(0, 6))], 1.0, a=0.45)
    _dirt(c, rng, 0.6, 0.9, 0.3)
    return c.result()


@tex(22489, 'phone_booth_scar', kind='sprite')
def phone_booth_scar():
    """Where a phone booth was torn off the wall, 64x128 (a wall decal): the clean, paler rectangle the booth
    covered, its four ripped-out bolt holes, the cut cables hanging from the conduit box, cracks running off the
    corners (Commando)."""
    w, h = 64, 128
    rng = R(489)
    c = Canvas(w, h)
    m = rect(c, (226, 220, 206), 6, 10, 58, 126)        # the paler paint the booth covered
    c.over((200, 192, 176), m * np.clip(fbm(c.W, c.H, 5, 3, rng), 0, 1) * 0.5)
    for (x0, y0, x1, y1) in ((6, 10, 58, 11.5), (6, 10, 7.5, 126), (56.5, 10, 58, 126)):
        rect(c, (150, 142, 128), x0, y0, x1, y1)        # its grimy outline
    for (x, y) in ((11, 16), (53, 16), (11, 120), (53, 120)):
        circ(c, (40, 34, 30), x, y, 2.6)                 # bolt holes, torn out
        circ(c, (90, 80, 70), x - 0.6, y - 0.6, 1.2)
    rect(c, (110, 112, 116), 26, 30, 38, 40)            # the conduit box
    rect(c, (60, 62, 66), 28, 32, 36, 38)
    for (dx, col, sag) in ((-3, (180, 40, 30), 22), (0, (40, 40, 44), 30), (3, (220, 200, 60), 18), (5, (40, 90, 170), 26)):
        x = 32 + dx
        pts = [(x, 38)] + [(x + 2.5 * math.sin(t * 2.1 + dx), 38 + sag * t) for t in np.linspace(0.1, 1.0, 8)]
        line(c, col, pts, 1.8)
        circ(c, (220, 140, 70), pts[-1][0], pts[-1][1], 1.3)   # bare copper at the cut
    for (x, y, dx, dy) in ((6, 10, -6, -9), (58, 10, 5, -10), (58, 126, 5, 2), (6, 72, -6, 5)):
        pts = [(x, y)]
        for k in range(4):
            x, y = x + dx / 4 + rng.uniform(-1.5, 1.5), y + dy / 4 + rng.uniform(-1.5, 1.5)
            pts.append((x, y))
        line(c, (70, 64, 58), pts, 1.3)
    out = c.result()
    return hard_alpha(out)


@tex(22490, 'window_card_switcher', kind='sign')
def window_card_switcher():
    """The card in BRANDT'S window display, 64x32: black lacquer in a gold frame, WINDOW BY over J. SWITCHER in gold,
    PRINCE & CO. under them (Mannequin, 1987)."""
    w, h = 64, 32
    rng = R(490)
    c = Canvas(w, h, bg=(16, 14, 18))
    for (x0, y0, x1, y1) in ((0, 0, w, 1.5), (0, h - 1.5, w, h), (0, 0, 1.5, h), (w - 1.5, 0, w, h)):
        rect(c, GOLD, x0, y0, x1, y1)
    for (x0, y0, x1, y1) in ((2.5, 2.5, w - 2.5, 3), (2.5, h - 3, w - 2.5, h - 2.5)):
        rect(c, GOLD_D, x0, y0, x1, y1)
    ptext(c, 'WINDOW BY', 32, 5, GOLD_D, align='center')
    ptext(c, 'J.SWITCHER', 32, 13, GOLD, font='big', align='center', spacing=0)
    ptext(c, 'PRINCE & CO.', 32, 23, (180, 170, 150), align='center')
    _dirt(c, rng, 0.7, 0.95, 0.08)
    return c.result()
