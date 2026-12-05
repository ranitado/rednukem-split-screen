# VIDEO VAULT, the mall's video rental store (tiles 22360-22370): walls of VHS boxes by category, island
# racks, the store sign, BE KIND REWIND, a 90s carpet and a few movie easter eggs (a mall-zombie standee,
# the "we're open" bedsheet, the cursed tape on a TV, the back room's curtain).  Everything is drawn
# procedurally for this project (parody names, original art).
#   python make_textures.py 22360 22361 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, yy_xx, NCOL, _panel_bg, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, ptw, hand_text, grad_text, glow, px_outline, \
    hard_alpha, vgrad, star_pts, blur


# =====================================================================================
# VHS boxes
# =====================================================================================

# cover palettes per category: (cover colours, title band colours, motif colours)
_PAL = {
    'new': ([(220, 40, 40), (40, 90, 210), (250, 200, 40), (30, 30, 36), (236, 236, 230), (60, 170, 80)],
            [(255, 255, 255), (250, 210, 40), (20, 20, 24)], [(250, 140, 30), (20, 20, 24), (255, 255, 255)]),
    'horror': ([(18, 18, 22), (30, 26, 30), (70, 14, 16), (24, 40, 26), (36, 36, 44)],
               [(220, 30, 30), (120, 220, 80), (236, 236, 230)], [(220, 30, 30), (236, 236, 230), (120, 220, 80)]),
    'action': ([(240, 130, 30), (30, 30, 36), (200, 40, 30), (60, 70, 80), (250, 200, 40)],
               [(255, 255, 255), (250, 210, 40), (220, 30, 30)], [(250, 210, 40), (20, 20, 24), (230, 60, 30)]),
}


def _cover(c, x0, y0, w, h, rng, cat):
    """One VHS box face-out: cover, title band, a motif, the sleeve's sheen."""
    covers, bands, motifs = _PAL[cat]
    base = covers[int(rng.integers(len(covers)))]
    band = bands[int(rng.integers(len(bands)))]
    if band == base:
        band = bands[(bands.index(band) + 1) % len(bands)]
    mot = motifs[int(rng.integers(len(motifs)))]
    if mot == base:
        mot = motifs[(motifs.index(mot) + 1) % len(motifs)]
    rect(c, (10, 10, 12), x0 - 0.5, y0 - 0.5, x0 + w + 0.5, y0 + h)
    rect(c, base, x0, y0, x0 + w, y0 + h)
    top = bool(rng.integers(2))
    by = y0 + 1 if top else y0 + h - 3
    rect(c, band, x0 + 1, by, x0 + w - 1, by + 1.4)
    my0, my1 = (y0 + 3, y0 + h - 1) if top else (y0 + 1, y0 + h - 4)
    cx, cy = x0 + w / 2, (my0 + my1) / 2
    kind = int(rng.integers(4))
    if cat == 'horror':
        if kind == 0:                          # skull
            circ(c, (230, 226, 210), cx, cy - 0.5, 2.1)
            rect(c, (230, 226, 210), cx - 1.2, cy + 1, cx + 1.2, cy + 2.6)
            circ(c, (10, 10, 10), cx - 0.8, cy - 0.6, 0.6)
            circ(c, (10, 10, 10), cx + 0.8, cy - 0.6, 0.6)
        elif kind == 1:                        # glowing eyes
            circ(c, mot, cx - 1.2, cy, 0.7)
            circ(c, mot, cx + 1.2, cy, 0.7)
        elif kind == 2:                        # blood drip
            rect(c, (200, 20, 24), x0, my0, x0 + w, my0 + 1)
            for k in range(3):
                dx = x0 + 1 + k * (w - 2) / 2.5
                rect(c, (200, 20, 24), dx, my0, dx + 0.8, my0 + 1.5 + rng.uniform(1, 4))
        else:                                  # a shape in a doorway
            rect(c, mot, cx - 1.5, my0 + 1, cx + 1.5, my1)
            ell(c, (10, 10, 10), cx - 0.8, my0 + 2, cx + 0.8, my0 + 3.6)
            rect(c, (10, 10, 10), cx - 0.9, my0 + 3.4, cx + 0.9, my1)
    elif cat == 'action':
        if kind == 0:                          # explosion
            poly(c, (250, 200, 40), star_pts(cx, cy, 3.0, 1.4, 6))
            circ(c, (255, 250, 220), cx, cy, 0.8)
        elif kind == 1:                        # hero silhouette with a big gun
            circ(c, (20, 20, 24), cx, my0 + 1.2, 1.0)
            rect(c, (20, 20, 24), cx - 1.3, my0 + 2, cx + 1.3, my1)
            rect(c, (20, 20, 24), cx, my0 + 3, x0 + w, my0 + 3.8)
        elif kind == 2:                        # sunglasses
            rect(c, (14, 14, 16), cx - 2.4, cy - 0.6, cx - 0.3, cy + 0.8)
            rect(c, (14, 14, 16), cx + 0.3, cy - 0.6, cx + 2.4, cy + 0.8)
            rect(c, (14, 14, 16), cx - 0.4, cy - 0.5, cx + 0.4, cy - 0.1)
        else:                                  # helicopter / jet streak
            line(c, mot, [(x0 + 0.5, my1 - 0.5), (x0 + w - 0.5, my0 + 0.5)], 0.9)
            circ(c, mot, x0 + w - 1.2, my0 + 1.2, 0.9)
    else:
        if kind == 0:                          # a face
            circ(c, (236, 190, 150), cx, cy, 1.9)
            rect(c, (20, 20, 24), cx - 1.2, cy - 0.6, cx - 0.4, cy - 0.1)
            rect(c, (20, 20, 24), cx + 0.4, cy - 0.6, cx + 1.2, cy - 0.1)
        elif kind == 1:                        # two figures back to back
            for dx in (-1.3, 1.3):
                circ(c, mot, cx + dx, my0 + 1.3, 0.9)
                rect(c, mot, cx + dx - 0.8, my0 + 2.2, cx + dx + 0.8, my1)
        elif kind == 2:                        # big number (a sequel)
            ptext(c, str(int(rng.integers(2, 5))), cx, my0, mot, align='center')
        else:                                  # stripes
            for k in range(3):
                rect(c, mot, x0, my0 + k * 2.2, x0 + w, my0 + k * 2.2 + 0.9)
    rect(c, (255, 255, 255), x0, y0, x0 + 0.7, y0 + h, 0.18)


def _shelf_row(c, y0, rng, cat, x_from=0, x_to=64, rented=0.12):
    """One shelf row 16 px high starting at y0: boxes 12 px high, then the shelf lip with price tags."""
    x = x_from + 1
    while x + 6 <= x_to - 0.5:
        if rng.random() < rented:            # rented out: an empty slot with the hold card
            rect(c, (8, 8, 10), x - 0.5, y0 + 1, x + 6.5, y0 + 13)
            rect(c, (236, 232, 220), x + 1.5, y0 + 6, x + 4.5, y0 + 12)
            rect(c, (200, 30, 30), x + 1.5, y0 + 7, x + 4.5, y0 + 7.8)
        else:
            _cover(c, x, y0 + 1, 6, 12, rng, cat)
        x += 8
    rect(c, (40, 40, 46), 0, y0 + 13, 64, y0 + 16)
    rect(c, (150, 150, 160), 0, y0 + 13, 64, y0 + 14)
    for tx in range(x_from + 3, x_to - 2, 16):
        rect(c, (250, 230, 70), tx, y0 + 14.2, tx + 3, y0 + 15.6)


def _vhs_wall(seed, cat, label, label_bg, label_fg, big):
    """Store wall, 64x128 = 512 x 16384 units, floor to ceiling: a category board, six shelves of tapes."""
    w, h = 64, 128
    rng = R(seed)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (24, 26, 54)), (1, (36, 40, 76))]))
    rect(c, (12, 12, 16), 0, 6, 64, 22)
    rect(c, label_bg, 0, 7, 64, 21)
    rect(c, tuple(min(255, v + 60) for v in label_bg), 0, 7, 64, 8)
    rect(c, tuple(v // 2 for v in label_bg), 0, 20, 64, 21)
    if big:
        ptext(c, label, 32, 10, label_fg, font='big', align='center', shadow=(0, 0, 0))
    else:
        ptext(c, label, 32, 9, label_fg, sy=2, align='center', shadow=(0, 0, 0))
    rect(c, (14, 14, 18), 0, 22, 64, 120)
    for r in range(6):
        _shelf_row(c, 23 + r * 16, rng, cat)
    rect(c, (30, 30, 36), 0, 119, 64, 128)
    rect(c, (70, 70, 80), 0, 119, 64, 120)
    rect(c, (60, 60, 70), 0, 22, 1, 120)        # upright between shelf bays
    rect(c, (110, 110, 122), 0, 22, 0.6, 120)
    _dirt(c, rng, 0.6, 0.9, 0.25, 4)
    return c.result()


@tex(22361, 'vhs_wall_new')
def vhs_wall_new():
    """VIDEO VAULT wall: NEW RELEASES board over six shelves of bright tapes, a few rented out."""
    return _vhs_wall(361, 'new', 'NEW RELEASES', (200, 30, 36), (255, 230, 60), False)


@tex(22362, 'vhs_wall_horror')
def vhs_wall_horror():
    """VIDEO VAULT wall: HORROR board (dripping) over six shelves of black, blood and slime tapes."""
    return _vhs_wall(362, 'horror', 'HORROR', (26, 26, 30), (230, 30, 30), True)


@tex(22363, 'vhs_wall_action')
def vhs_wall_action():
    """VIDEO VAULT wall: ACTION board over six shelves of explosions and sunglasses."""
    return _vhs_wall(363, 'action', 'ACTION', (230, 120, 20), (20, 20, 24), True)


@tex(22364, 'vhs_rack')
def vhs_rack():
    """Island rack, 64x64 = 512 x 8192 units: four shelves of mixed tapes on a dark steel frame."""
    w = h = 64
    rng = R(364)
    c = Canvas(w, h, bg=(14, 14, 18))
    cats = ['new', 'action', 'horror', 'new']
    for r in range(4):
        _shelf_row(c, r * 16, rng, cats[r], rented=0.1)
    rect(c, (60, 60, 70), 0, 0, 1, 64)
    rect(c, (110, 110, 122), 0, 0, 0.6, 64)
    _dirt(c, rng, 0.6, 0.9, 0.2, 4)
    return c.result()


for _t in (22361, 22362, 22363, 22364):
    NCOL[_t] = 24


# =====================================================================================
# signs, floor
# =====================================================================================

@tex(22360, 'sign_video_vault', kind='sign')
def sign_video_vault():
    """VIDEO VAULT: a round bank-vault door with a tape in its hub, chrome-blue letters, RENT 2 GET 1 FREE."""
    w, h = 256, 64
    rng = R(360)
    c = Canvas(w, h, bg=_panel_bg(w, h, (26, 30, 60), (12, 14, 30), rng, 0.25))
    # the vault door
    cx, cy = 34, 32
    circ(c, (20, 20, 26), cx, cy, 27)
    circ(c, (120, 126, 140), cx, cy, 26)
    circ(c, (70, 74, 86), cx, cy, 22)
    circ(c, (170, 176, 190), cx, cy, 20.5)
    for k in range(10):
        a = k * math.pi / 5
        circ(c, (60, 62, 72), cx + 23.8 * math.cos(a), cy + 23.8 * math.sin(a), 1.6)
        circ(c, (220, 224, 232), cx + 23.4 * math.cos(a) - 0.4, cy + 23.4 * math.sin(a) - 0.4, 0.6)
    for k in range(3):                        # the hand wheel
        a = k * math.pi / 3 + 0.3
        line(c, (40, 40, 48), [(cx - 17 * math.cos(a), cy - 17 * math.sin(a)),
                               (cx + 17 * math.cos(a), cy + 17 * math.sin(a))], 3.2)
        line(c, (200, 204, 214), [(cx - 17 * math.cos(a), cy - 17 * math.sin(a) - 0.8),
                                  (cx + 17 * math.cos(a), cy + 17 * math.sin(a) - 0.8)], 1.2)
        for s_ in (-1, 1):
            circ(c, (220, 30, 30), cx + s_ * 17 * math.cos(a), cy + s_ * 17 * math.sin(a), 2.2)
    # a VHS tape in the hub
    rrect(c, (16, 16, 18), cx - 11, cy - 7, cx + 11, cy + 7, 1.5)
    rect(c, (236, 232, 220), cx - 8, cy - 5, cx + 8, cy - 1)
    rect(c, (200, 30, 30), cx - 8, cy - 4, cx + 8, cy - 3)
    for dx in (-5, 5):
        circ(c, (90, 90, 96), cx + dx, cy + 2.5, 2.6)
        circ(c, (16, 16, 18), cx + dx, cy + 2.5, 1.1)
    grad_text(c, 'VIDEO VAULT', 158, 6, 2.15, 4.2, [(0, (230, 245, 255)), (0.45, (110, 170, 255)), (0.55, (40, 80, 200)),
                                                   (1, (170, 220, 255))],
              width=1.45, italic=0.16, align='center', outline=(8, 10, 30), ow=1.6, shadow=(0, 0, 0), sd=(2.5, 2.5))
    rect(c, (250, 200, 40), 74, 42, 246, 43)
    ptext(c, 'RENT 2 GET 1 FREE', 160, 46, (250, 220, 60), font='big', align='center', shadow=(0, 0, 0))
    for x in (78, 242):
        poly(c, (250, 200, 40), star_pts(x, 49.5, 3.4, 1.4))
    _frame(c, w, h, (60, 64, 80), 3)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


@tex(22365, 'sign_be_kind', kind='sign')
def sign_be_kind():
    """Counter card: a tape with rewind arrows, BE KIND REWIND, late fees."""
    w, h = 128, 32
    rng = R(365)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 80, 200), (24, 50, 150), rng, 0.2))
    rrect(c, (16, 16, 18), 5, 7, 35, 25, 1.5)
    rect(c, (236, 232, 220), 8, 9, 32, 14)
    rect(c, (40, 80, 200), 8, 11, 32, 12)
    for dx in (13, 27):
        circ(c, (90, 90, 96), dx, 19, 3.2)
        circ(c, (16, 16, 18), dx, 19, 1.3)
    rect(c, (40, 40, 46), 17, 16, 23, 22)
    for k in range(2):                        # rewind arrows
        x0 = 40 + k * 5
        poly(c, (255, 230, 60), [(x0 + 5, 11), (x0 + 5, 21), (x0, 16)])
    ptext(c, 'BE KIND', 88, 2, (255, 255, 255), font='big', align='center', shadow=(10, 20, 60))
    ptext(c, 'REWIND!', 88, 12, (255, 255, 255), font='big', align='center', shadow=(10, 20, 60))
    ptext(c, 'LATE FEES $1 A DAY', 88, 23, (255, 230, 60), align='center')
    _frame(c, w, h, (230, 230, 236), 2)
    _dirt(c, rng, 0.62, 0.9, 0.2)
    return c.result()


@tex(22366, 'video_carpet')
def video_carpet():
    """90s store carpet: deep purple pile with teal squiggles, magenta triangles and yellow dots."""
    w = h = 64
    rng = R(366)
    base = ramp(fbm(w, h, 8, 3, rng), [(0, (34, 20, 54)), (1, (52, 32, 78))])
    c = Canvas(w, h, bg=base)
    for (x, y) in ((6, 8), (38, 4), (22, 30), (52, 26), (10, 48), (40, 46), (56, 56)):
        pts = [(x + k * 1.6, y + 2.2 * math.sin(k * 1.4)) for k in range(6)]
        line(c, (40, 200, 200), pts, 1.4)
    for (x, y, r) in ((28, 12, 0.0), (8, 28, 1.2), (48, 10, 2.2), (30, 52, 0.6), (56, 38, 1.8), (18, 58, 2.8)):
        p = [(x + 3.2 * math.cos(r + k * 2.094), y + 3.2 * math.sin(r + k * 2.094)) for k in range(3)]
        poly(c, (220, 50, 170), p)
    for (x, y) in ((16, 18), (46, 32), (4, 38), (34, 38), (60, 18), (24, 44), (50, 50), (14, 4), (44, 60)):
        circ(c, (250, 210, 50), x, y, 1.2)
    _dirt(c, rng, 0.6, 0.9, 0.35, 4)
    return c.result()


NCOL[22360] = 24
NCOL[22366] = 16


# =====================================================================================
# movie easter eggs
# =====================================================================================

@tex(22367, 'standee_dawn', kind='sprite')
def standee_dawn():
    """Cardboard standee: DAWN OF THE MALL - a zombie shambling out of a sunset mall, NOW ON VIDEO."""
    w, h = 64, 128
    rng = R(367)
    c = Canvas(w, h)
    panel = c.mask().rect(4, 4, 60, 108).arr()
    c.over(vgrad(w, h, [(0, (40, 20, 70)), (0.45, (210, 70, 50)), (0.62, (250, 170, 60)), (0.85, (60, 30, 40))],
                 4, 108), panel)
    # the mall on the horizon
    for (x0, x1, y0) in ((4, 22, 66), (22, 44, 60), (44, 60, 68)):
        rect(c, (30, 16, 30), x0, y0, x1, 108)
    rect(c, (250, 230, 120), 26, 63, 40, 65)
    for x in range(8, 58, 6):
        rect(c, (250, 220, 120), x, 74, x + 2, 76, 0.8)
    # the title
    ptext(c, 'DAWN OF THE', 32, 8, (250, 250, 240), align='center', shadow=(0, 0, 0))
    draw_text(c, 'MALL', 32, 15, 2.4, 3.2, fill=(230, 20, 20), width=1.4, align='center', outline=(20, 0, 0), ow=1.2)
    for x in (13, 21, 30, 37, 44, 50):        # drips off the title
        rect(c, (200, 16, 16), x, 36, x + 1.2, 36 + rng.uniform(2, 6))
    # the zombie, arms out, in a torn mall-staff shirt
    skin, sk_d, ol = (130, 170, 110), (80, 116, 70), (20, 24, 16)
    body = c.mask()
    body.circle(30, 54, 6.5)
    body.poly([(22, 61), (39, 61), (41, 96), (21, 96)])
    body.line([(24, 64), (44, 64), (56, 62)], 4.2).line([(37, 70), (52, 70), (58, 69)], 4.2)
    body.line([(25, 95), (22, 122)], 5.5).line([(37, 95), (41, 122)], 5.5)
    m = body.arr()
    c.over(ol, dilate(m, 4))
    c.over(skin, m)
    shirt = m * c.mask().poly([(21, 61), (40, 61), (42, 92), (20, 92)]).arr()
    c.over((60, 90, 170), shirt)
    c.over((200, 40, 30), shirt * c.mask().rect(28, 61, 33, 74).arr())  # name tag / tie
    c.over(skin, shirt * c.mask().poly([(23, 82), (30, 86), (25, 92), (21, 90)]).arr())  # torn
    c.over((50, 46, 60), m * c.mask().rect(18, 92, 46, 128).arr())       # trousers
    circ(c, (10, 10, 10), 28, 53, 1.3)
    circ(c, (10, 10, 10), 33, 53, 1.3)
    circ(c, (250, 240, 120), 28, 53, 0.5)
    circ(c, (250, 240, 120), 33, 53, 0.5)
    line(c, (60, 10, 10), [(27, 58), (30, 59), (34, 58)], 1.0)
    c.over(sk_d, m * c.mask().rect(40, 61, 64, 73).arr() * 0.35)
    rect(c, (20, 20, 24), 6, 100, 58, 108)
    ptext(c, 'NOW ON VIDEO', 32, 101.5, (250, 220, 60), align='center')
    # cardboard foot
    rect(c, (150, 120, 80), 14, 122, 50, 127)
    out = px_outline(hard_alpha(c.result()), (236, 230, 214))
    return out


@tex(22368, 'banner_assure', kind='sign')
def banner_assure():
    """A bedsheet hand-painted in shoe polish: I ASSURE YOU WE'RE OPEN! (a Clerks nod)."""
    w, h = 128, 32
    rng = R(368)
    y, x = yy_xx(w, h)
    folds = 0.86 + 0.1 * np.sin(x * 0.31 + 0.8 * np.sin(y * 0.2)) + 0.05 * np.sin(x * 0.11)
    sheet = col((232, 228, 214))[None, None, :] * folds[..., None]
    sheet = mix(sheet, sheet * col((0.9, 0.86, 0.78)), stretch(fbm(w, h, 4, 3, rng), 0.5, 0.9) * 0.6)
    c = Canvas(w, h, bg=sheet)
    hand_text(c, 'I ASSURE YOU', 64, 3, (20, 18, 16), rng, s=2, align='center')
    hand_text(c, "WE'RE OPEN!", 64, 17, (20, 18, 16), rng, s=2, align='center')
    for (dx, dy) in ((14, 26), (104, 6), (90, 28)):
        circ(c, (20, 18, 16), dx, dy, 0.6, 0.8)
    for xx in (2, 125):                       # tape at the corners
        rect(c, (200, 190, 150), xx - 2, 0, xx + 3, 4, 0.85)
    return c.result()


@tex(22369, 'tv_cursed', kind='sprite')
def tv_cursed():
    """A wood-grain CRT on a cart, rabbit ears up, playing the cursed tape: static, a stone well, 7 DAYS."""
    w = h = 64
    rng = R(369)
    c = Canvas(w, h)
    for (a, b) in (((32, 14), (20, 1)), ((32, 14), (46, 2))):
        line(c, (150, 150, 160), [a, b], 0.8)
        circ(c, (190, 190, 200), b[0], b[1], 1.0)
    ell(c, (30, 30, 34), 27, 11, 37, 16)
    wood = ramp(fbm(w, h, 2, 3, rng, cy=12), [(0, (110, 62, 30)), (1, (150, 92, 44))])
    rrect(c, (40, 20, 10), 5, 14, 59, 52, 3)
    rrect(c, wood, 6, 15, 58, 51, 2.5)
    rrect(c, (30, 30, 34), 9, 18, 46, 48, 3)
    scr = c.mask()
    scr.d.rounded_rectangle([11 * c.ss, 20 * c.ss, 44 * c.ss - 1, 46 * c.ss - 1], radius=4 * c.ss, fill=255)
    sm = scr.arr()
    noise = rng.uniform(0.12, 0.5, (h, w))
    stat = np.repeat(np.repeat(noise, c.ss, 0), c.ss, 1)[..., None] * col((210, 214, 220))[None, None, :]
    c.over(stat, sm)
    c.over((20, 22, 24), c.mask().ellipse(8, 24, 48, 44).arr() * sm * 0.5)     # vignette round the well
    # the well, pale stone, seen from the front: an elliptic black mouth on a short brick drum
    rim = c.mask().ellipse(19, 26, 37, 31).arr() * sm
    drum = c.mask().rect(19, 28.5, 37, 37).ellipse(19, 34.5, 37, 39.5).arr() * sm
    c.over((176, 180, 178), drum)
    for yy in (31, 33.6, 36.2):
        c.over((90, 94, 92), c.mask().rect(19, yy, 37, yy + 0.6).arr() * drum)
    for k, yy in enumerate((28.5, 31.6, 34.2)):
        for xx in range(20 + (k % 2) * 2, 37, 4):
            c.over((90, 94, 92), c.mask().rect(xx, yy, xx + 0.6, yy + 2.6).arr() * drum)
    c.over((210, 214, 212), rim)
    c.over((6, 6, 8), c.mask().ellipse(21, 27, 35, 30).arr() * sm)
    c.over((235, 240, 250), np.clip(blur(drum + rim, 3 * c.ss) - drum - rim, 0, 1) * 0.5 * sm)
    c.over((0, 0, 0), c.mask().rect(11, 40.5, 44, 46).arr() * sm)
    ptext(c, '7 DAYS', 27.5, 41, (230, 30, 30), align='center')
    # controls
    for k in range(2):
        circ(c, (40, 40, 44), 52, 24 + k * 8, 2.6)
        circ(c, (170, 170, 176), 52, 24 + k * 8, 1.4)
    for k in range(4):
        rect(c, (40, 30, 20), 49, 39 + k * 2, 55, 39.8 + k * 2)
    # the cart
    rect(c, (40, 40, 46), 8, 52, 56, 55)
    rect(c, (90, 90, 100), 8, 52, 56, 53)
    for xx in (11, 51):
        rect(c, (40, 40, 46), xx, 55, xx + 2, 61)
        circ(c, (20, 20, 24), xx + 1, 62, 1.6)
    return px_outline(hard_alpha(c.result()), (12, 10, 10))


@tex(22370, 'velvet_curtain')
def velvet_curtain():
    """Deep red velvet curtain in heavy folds, a gold fringe at the hem (the back room)."""
    w = h = 64
    rng = R(370)
    y, x = yy_xx(w, h)
    t = x / 64.0 * 2 * math.pi * 4 + 0.3 * np.sin(y * 0.05)
    fold = 0.5 + 0.5 * np.sin(t)
    rgb = ramp(fold ** 0.8, [(0, (40, 4, 10)), (0.5, (130, 14, 26)), (0.85, (190, 30, 44)), (1, (220, 70, 80))])
    rgb *= (0.92 + 0.08 * fbm(w, h, 8, 2, rng))[..., None]
    c = Canvas(w, h, bg=rgb)
    rect(c, (120, 80, 20), 0, 56, 64, 58)
    for k in range(32):
        xx = k * 2
        rect(c, (230, 180, 60) if k % 2 == 0 else (190, 140, 40), xx, 58, xx + 1.2, 64)
    _dirt(c, rng, 0.6, 0.9, 0.2, 4)
    return c.result()


NCOL[22367] = 24
NCOL[22369] = 24
