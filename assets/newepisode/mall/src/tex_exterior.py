# More of the STARLIGHT MALL's outside (tiles 22380-22389): a blimp over the mall, a TV-show billboard
# across the street, flower beds and shrubs, the cart corral's sign, the parking attendant's booth and its
# barrier, and a glowing briefcase in the security office.  Everything is drawn procedurally for this
# project (parody names, original art).
#   python make_textures.py 22380 22381 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, yy_xx, NCOL, _panel_bg, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, ptw, glow, px_outline, hard_alpha, vgrad, star_pts, \
    blur, tiny_mask, relief


NCOL[22380] = 24
NCOL[22381] = 24


NCOL[22382] = 16


@tex(22383, 'shrub', kind='sprite')
def shrub():
    """A trimmed round shrub with lit clumps and a few red berries; sits on the ground."""
    w, h = 64, 32
    rng = R(383)
    c = Canvas(w, h)
    body = c.mask().ellipse(2, 4, 62, 34).arr()
    c.over((24, 44, 22), body)
    for i in range(40):
        a = rng.uniform(math.pi, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x, y = 32 + math.cos(a) * rr * 26, 22 + math.sin(a) * rr * 15
        r = rng.uniform(3, 5.5)
        c.over((44, 80, 36), c.mask().circle(x, y, r).arr() * body)
        if y < 20:
            c.over((80, 124, 52), c.mask().circle(x - r * 0.3, y - r * 0.35, r * 0.5).arr() * body)
    for i in range(7):
        circ(c, (200, 30, 30), rng.uniform(10, 54), rng.uniform(10, 26), 0.9)
    out = c.result()
    out[30:, :, 3] = np.where(out[30:, :, 3] > 0, 255, 0)
    return px_outline(hard_alpha(out), (14, 24, 12))


@tex(22385, 'booth_wall')
def booth_wall():
    """Parking attendant's booth panel, 64x64 = 512 x 12288 units: a red roof band, a dark window with a
    reflection and a PAY HERE sticker, a beige steel panel below with a vent."""
    w = h = 64
    rng = R(385)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (196, 186, 160)), (1, (220, 212, 188))]))
    rect(c, (180, 30, 34), 0, 0, 64, 8)
    rect(c, (230, 70, 70), 0, 0, 64, 1.5)
    rect(c, (110, 20, 24), 0, 7, 64, 8)
    rect(c, (60, 60, 66), 3, 11, 61, 37)
    glass = vgrad(w, h, [(0, (40, 60, 80)), (1, (14, 20, 30))], 12, 36)
    c.over(glass, c.mask().rect(4, 12, 60, 36).arr())
    c.over((200, 220, 240), c.mask().poly([(10, 12), (18, 12), (8, 36), (0, 36)]).poly([(22, 12), (25, 12), (15, 36), (12, 36)]).arr() * c.mask().rect(4, 12, 60, 36).arr() * 0.25)
    rect(c, (250, 240, 120), 40, 26, 58, 34)
    ptext(c, 'PAY', 49, 27, (180, 30, 34), align='center')
    rect(c, (150, 140, 120), 0, 38, 64, 40)
    for k in range(4):
        rect(c, (120, 112, 96), 20, 46 + k * 3, 44, 47 + k * 3)
    rect(c, (90, 86, 76), 0, 61, 64, 64)
    rect(c, (130, 124, 108), 0, 0, 1, 64)
    _dirt(c, rng, 0.6, 0.9, 0.3, 4)
    return c.result()


@tex(22386, 'barrier_arm', kind='sprite')
def barrier_arm():
    """A snapped parking barrier arm: red and white stripes, a jagged broken end on the right."""
    w, h = 128, 16
    c = Canvas(w, h)
    arm = c.mask().poly([(0, 5), (112, 5), (116, 3), (119, 7), (124, 4), (121, 9), (126, 11), (110, 11), (0, 11)]).arr()
    c.over((20, 20, 22), dilate(arm, 2))
    stripes = np.zeros((c.H, c.W))
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    stripes = (((X + Y) // 12) % 2 == 0).astype(float)
    c.over((240, 240, 236), arm)
    c.over((210, 30, 30), arm * stripes)
    c.over((0, 0, 0), arm * c.mask().rect(0, 9.5, 128, 11).arr() * 0.35)
    c.over((255, 255, 255), arm * c.mask().rect(0, 5, 128, 6).arr() * 0.3)
    return px_outline(hard_alpha(c.result()), (18, 18, 20))


@tex(22387, 'briefcase_glow', kind='sprite')
def briefcase_glow():
    """An open black briefcase, lid up, a golden glow pouring out of it (what's in it? nobody knows)."""
    w, h = 64, 32
    c = Canvas(w, h)
    poly(c, (14, 14, 16), [(12, 2), (52, 2), (50, 18), (14, 18)])      # the lid, its inside lit gold
    c.over(vgrad(w, h, [(0, (120, 90, 30)), (1, (230, 180, 70))], 4, 18), c.mask().poly([(15, 4), (49, 4), (47.5, 17), (16.5, 17)]).arr())
    for (a, b, colr) in (((22, 18), (8, 0), (255, 200, 70)), ((32, 18), (32, 0), (255, 220, 110)), ((42, 18), (56, 0), (255, 200, 70))):
        poly(c, colr, [(a[0] - 3, a[1]), (a[0] + 3, a[1]), (b[0] + 4, b[1]), (b[0] - 4, b[1])])
    poly(c, (255, 246, 200), [(26, 18), (38, 18), (40, 8), (24, 8)])
    rect(c, (255, 240, 170), 15, 15.5, 49, 19)                        # the glowing contents
    rrect(c, (12, 12, 14), 10, 18, 54, 30, 2)                          # the case
    rect(c, (40, 40, 46), 11, 18.5, 53, 20)
    for lx in (18, 45):
        rect(c, (200, 180, 100), lx - 2, 19, lx + 2, 22)
    line(c, (30, 30, 34), [(26, 30), (26, 31.5), (38, 31.5), (38, 30)], 1.2)
    return px_outline(hard_alpha(c.result()), (8, 8, 10))


NCOL[22387] = 16
