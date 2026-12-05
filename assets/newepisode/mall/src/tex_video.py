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

# 22361-22364 (the VHS walls and the rack) are drawn in tex_remake_b.

for _t in (22361, 22362, 22363, 22364):
    NCOL[_t] = 24


# =====================================================================================
# signs, floor
# =====================================================================================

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
