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
    blur, tiny_mask


@tex(22380, 'billboard_world', kind='sign')
def billboard_world():
    """A sun-faded billboard, THE WORLD IS YOURS over a globe in a sunset (a Scarface nod; it was a blimp, paper
    thin from the side): the colours bleached, paper strips peeled off down to the grey backing.  Steel frame and a
    catwalk along the bottom like the other boards."""
    w, h = 256, 128
    rng = R(380)
    c = Canvas(w, h, bg=(40, 42, 40))
    face = c.mask().rect(5, 5, 251, 101).arr()
    c.over(vgrad(w, h, [(0, (176, 150, 150)), (0.45, (206, 160, 128)), (0.8, (214, 186, 140)), (1, (196, 182, 150))],
                 5, 101), face)
    # the globe low on the left, bleached blue with ochre land
    g = c.mask().ellipse(18, 34, 84, 100).arr() * face
    c.over((60, 64, 70), np.clip(dilate(g, 2), 0, 1) * face)
    c.over(vgrad(w, h, [(0, (150, 172, 186)), (1, (104, 128, 146))], 34, 100), g)
    land = stretch(fbm(c.W, c.H, 14, 3, rng), 0.55, 0.62) * g
    c.over((170, 156, 110), land)
    for k in range(1, 4):                                    # meridians
        line(c, (124, 142, 156), [(51 + (k - 2) * 14, 35), (51 + (k - 2) * 18, 67), (51 + (k - 2) * 14, 99)], 0.7)
    line(c, (124, 142, 156), [(19, 67), (83, 67)], 0.7)
    c.over((230, 226, 210), c.mask().ellipse(30, 42, 52, 58).arr() * g * 0.35)
    # the line, faded red over the sky
    draw_text(c, 'THE WORLD', 166, 14, 2.0, 3.0, (176, 70, 60), width=1.3, align='center', outline=(222, 206, 186),
              ow=1.0, shadow=(110, 80, 70), sd=(1, 2))
    draw_text(c, 'IS YOURS', 166, 46, 2.0, 3.0, (176, 70, 60), width=1.3, align='center', outline=(222, 206, 186),
              ow=1.0, shadow=(110, 80, 70), sd=(1, 2))
    rect(c, (150, 132, 116), 112, 82, 226, 92)
    ptext(c, 'PAN-GLOBE AIR', 169, 84, (226, 214, 196), align='center')
    # sun bleach, water streaks and peeled strips down to the grey backing (torn edges, a curl of paper)
    c.mul(1.0 + 0.10 * stretch(fbm(c.W, c.H, 40, 3, rng, cy=2), 0.3, 0.8) * face)
    streak = stretch(fbm(c.W, c.H, 20, 3, rng, cy=3), 0.6, 0.85) * face
    c.over((120, 104, 92), streak * 0.30)
    for (x0, y0, x1, y1) in ((8, 5, 26, 28), (204, 76, 224, 101), (236, 5, 251, 40), (72, 82, 90, 101)):
        torn = c.mask().poly([(x0, y0), (x1, y0), (x1 - 2, (y0 + y1) / 2), (x1 + 1, y1), (x0 + 3, y1),
                              (x0 - 1, (y0 + y1) * 0.55)]).arr() * face
        c.over((112, 112, 106), torn)
        c.over((90, 90, 86), torn * stretch(fbm(c.W, c.H, 6, 2, rng), 0.5, 0.8))
        line(c, (220, 210, 190), [(x1 - 2, (y0 + y1) / 2), (x1 + 4, (y0 + y1) / 2 + 6)], 1.2)
    _frame(c, w, 106, (66, 70, 66), 5)
    c.over((30, 32, 30), c.mask().rect(0, 106, 256, 128).arr())
    c.over((86, 88, 84), c.mask().rect(0, 106, 256, 112).arr())
    slots = c.mask()
    for sx in range(1, 256, 3):
        slots.rect(sx, 107, sx + 1.5, 111)
    c.over((40, 42, 40), slots.arr())
    posts = c.mask()
    for sx in range(8, 256, 30):
        posts.rect(sx, 112, sx + 1.5, 128)
    c.over((80, 82, 78), posts.arr())
    _dirt(c, rng, 0.6, 0.88, 0.3)
    return c.result()


@tex(22381, 'billboard_dollar', kind='sign')
def billboard_dollar():
    """TV billboard: I'D BUY THAT FOR A DOLLAR! with a grinning host in big glasses, 8 PM channel 6.
    Steel frame, catwalk with lamps along the bottom (like the OBEY board)."""
    w, h = 256, 128
    rng = R(381)
    c = Canvas(w, h, bg=(40, 42, 40))
    c.over(vgrad(w, h, [(0, (250, 220, 40)), (1, (250, 150, 30))], 5, 101), c.mask().rect(5, 5, 251, 101).arr())
    for k in range(9):                        # sunburst behind the host
        a0 = k * math.pi / 4.5 - math.pi / 2
        poly(c, (255, 240, 120), [(52, 56), (52 + 70 * math.cos(a0), 56 + 70 * math.sin(a0)),
                                  (52 + 70 * math.cos(a0 + 0.17), 56 + 70 * math.sin(a0 + 0.17))], 0.7)
    c.over((250, 220, 40), c.mask().rect(0, 0, 5, 128).rect(251, 0, 256, 128).arr())
    # the host: a big grinning head, slicked hair, huge glasses
    skin, sd, ol = (240, 186, 140), (196, 130, 90), (40, 20, 14)
    head = c.mask().ellipse(26, 20, 80, 84).arr()
    c.over(ol, dilate(head, 4))
    c.over(skin, head)
    c.over(sd, head * c.mask().ellipse(48, 22, 92, 90).arr() * 0.45)
    hair = c.mask().ellipse(24, 14, 82, 44).arr() * (1 - c.mask().ellipse(28, 30, 78, 70).arr())
    c.over((40, 26, 18), np.clip(hair, 0, 1))
    c.over((90, 60, 40), np.clip(hair, 0, 1) * c.mask().line([(34, 22), (60, 16), (76, 24)], 1.5).arr())
    for gx in (38, 56):
        rrect(c, (20, 20, 24), gx, 42, gx + 16, 54, 3)
        rrect(c, (170, 220, 250), gx + 1.5, 43.5, gx + 14.5, 52.5, 2)
        circ(c, (20, 20, 24), gx + 8, 48, 2)
    line(c, (20, 20, 24), [(54, 47), (56, 47)], 1.4)
    grin = c.mask().poly([(36, 62), (70, 62), (64, 76), (42, 76)]).arr()
    c.over((120, 20, 30), grin)
    c.over((250, 250, 244), grin * c.mask().rect(36, 62, 70, 67).arr())
    for tx in range(40, 68, 4):
        c.over((180, 170, 160), grin * c.mask().rect(tx, 62, tx + 0.6, 67).arr())
    rect(c, (200, 20, 30), 40, 84, 66, 101)          # bow tie and jacket
    poly(c, (230, 30, 40), [(44, 86), (53, 90), (44, 94)])
    poly(c, (230, 30, 40), [(62, 86), (53, 90), (62, 94)])
    # the line
    draw_text(c, "I'D BUY THAT", 168, 12, 2.25, 3.4, (200, 20, 30), width=1.4, align='center', outline=(255, 255, 255),
              ow=1.2, shadow=(90, 40, 0), sd=(2, 2))
    draw_text(c, 'FOR A DOLLAR!', 168, 42, 2.0, 3.4, (200, 20, 30), width=1.4, align='center', outline=(255, 255, 255),
              ow=1.2, shadow=(90, 40, 0), sd=(2, 2))
    rect(c, (30, 30, 36), 106, 78, 232, 96)
    ptext(c, 'WEEKNIGHTS 8 PM', 169, 80, (255, 255, 255), align='center')
    ptext(c, 'ONLY ON CH 6', 169, 88, (250, 220, 40), align='center')
    drip = stretch(fbm(c.W, c.H, 24, 3, rng, cy=2), 0.62, 0.9) * c.mask().rect(5, 5, 251, 101).arr()
    c.over((150, 100, 50), drip * 0.25)
    _frame(c, w, 106, (66, 70, 66), 5)
    c.over((30, 32, 30), c.mask().rect(0, 106, 256, 128).arr())
    c.over((86, 88, 84), c.mask().rect(0, 106, 256, 112).arr())
    slots = c.mask()
    for sx in range(1, 256, 3):
        slots.rect(sx, 107, sx + 1.5, 111)
    c.over((40, 42, 40), slots.arr())
    c.over((110, 112, 106), c.mask().rect(0, 117, 256, 118.5).arr())
    posts = c.mask()
    for sx in range(8, 256, 30):
        posts.rect(sx, 112, sx + 1.5, 128)
    c.over((80, 82, 78), posts.arr())
    for b in range(4):
        lx = 30 + b * 64
        line(c, (60, 62, 58), [(lx, 112), (lx + 6, 104)], 1.4)
        rect(c, (200, 200, 190), lx + 3, 102, lx + 11, 105)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


NCOL[22380] = 24
NCOL[22381] = 24


@tex(22382, 'flower_bed')
def flower_bed():
    """Dark mulch with clumps of leaves and flowers: red, yellow, violet and white (tiles both ways)."""
    w = h = 64
    rng = R(382)
    base = ramp(fbm(w, h, 8, 3, rng), [(0, (48, 32, 22)), (1, (78, 54, 36))])
    c = Canvas(w, h, bg=base)
    cols = [(220, 40, 50), (250, 210, 50), (150, 80, 200), (240, 240, 230)]
    pts = []
    for gy in range(4):
        for gx in range(4):
            pts.append((gx * 16 + 8 + rng.uniform(-3, 3), gy * 16 + 8 + rng.uniform(-3, 3), cols[(gx + gy * 2) % 4]))
    for (x, y, colr) in pts:
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                if -10 < x + dx < 74 and -10 < y + dy < 74:
                    ell(c, (34, 76, 30), x + dx - 7, y + dy - 5, x + dx + 7, y + dy + 6)
                    ell(c, (60, 120, 46), x + dx - 5, y + dy - 5, x + dx + 3, y + dy + 2)
    for (x, y, colr) in pts:
        for k in range(5):
            fx, fy = x + rng.uniform(-5, 5), y + rng.uniform(-4, 4)
            for dx in (-64, 0, 64):
                for dy in (-64, 0, 64):
                    if -3 < fx + dx < 67 and -3 < fy + dy < 67:
                        circ(c, colr, fx + dx, fy + dy, 1.3)
                        circ(c, (255, 240, 140), fx + dx, fy + dy, 0.4)
    return c.result()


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


@tex(22384, 'sign_return_carts', kind='sign')
def sign_return_carts():
    """Blue lot sign: a white shopping cart, RETURN CARTS HERE, an arrow down."""
    w, h = 128, 64
    rng = R(384)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 90, 200), (26, 60, 150), rng, 0.2))
    wh = (250, 250, 246)
    line(c, wh, [(8, 14), (14, 14), (22, 38), (46, 38)], 2.2)
    poly(c, wh, [(16, 18), (52, 18), (47, 33), (21, 33)])
    grid = c.mask()
    for gx in range(22, 50, 5):
        grid.rect(gx, 19.5, gx + 1, 32)
    grid.rect(18, 25, 50, 26)
    c.over((40, 90, 200), grid.arr())
    circ(c, wh, 25, 45, 3.2)
    circ(c, wh, 43, 45, 3.2)
    circ(c, (40, 90, 200), 25, 45, 1.2)
    circ(c, (40, 90, 200), 43, 45, 1.2)
    ptext(c, 'RETURN', 90, 8, wh, font='big', align='center')
    ptext(c, 'CARTS', 90, 20, wh, font='big', align='center')
    ptext(c, 'HERE', 90, 32, wh, font='big', align='center')
    poly(c, (250, 210, 40), [(82, 44), (98, 44), (98, 50), (104, 50), (90, 60), (76, 50), (82, 50)])
    _frame(c, w, h, (230, 230, 236), 2)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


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
