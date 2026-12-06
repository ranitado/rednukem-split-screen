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
    """A snapped parking barrier arm, 128x16: red and white stripes, a jagged broken end on the right.  Round 4
    (EXT-154, aged like the RETURN CARTS sign): no outline; the red sun-faded to a chalky brick, unevenly, the white
    gone a dirty cream-grey; scuffed and scratched through to the grey aluminium, chipped along the edges, grime
    gathered along its underside and rain runs; the snapped end shows the bare metal of the tube, torn."""
    from tex_remake import YX, nz, wash, desat, edge_of, streaks
    w, h = 128, 16
    rng = R(386)
    c = Canvas(w, h)
    Y, X = YX(c)
    arm = c.mask().poly([(0, 5), (112, 5), (116, 3), (119, 7), (124, 4), (121, 9), (126, 11), (110, 11), (0, 11)]).arr()
    stripes = (((X + Y) // 12) % 2 == 0).astype(float)
    white = ramp(nz(c, 30, 2, rng, cy=4), [(0, (166, 162, 150)), (1, (186, 182, 168))])
    red = ramp(nz(c, 30, 2, rng, cy=4), [(0, (134, 62, 54)), (1, (156, 78, 66))])
    c.over(white, arm)
    c.over(red, arm * stripes)
    sun = stretch(nz(c, 6, 3, rng, cy=1), 0.25, 0.85)                           # the sun-fade, uneven along the arm
    wash(c, (0.12 + 0.3 * sun) * arm * stripes, (170, 140, 128))
    wash(c, 0.12 * sun * arm * (1 - stripes), (150, 146, 136))
    # the tube: lit along its top, its underside in shade with the grime gathered there
    c.mul(1 + 0.16 * np.exp(-((Y - 5.8) / 0.8) ** 2), arm)
    c.mul(1 - 0.38 * np.clip((Y - 8.2) / 2.8, 0, 1), arm)
    c.over((84, 76, 66), arm * np.clip((Y - 8.6) / 2.4, 0, 1) * stretch(nz(c, 24, 2, rng, cy=3), 0.3, 0.8) * 0.5)
    # chips along the edges and scuffs through to the aluminium
    edge = edge_of(arm, c, 0.8)
    chips = edge * (nz(c, 50, 2, rng, cy=6) > 0.6)
    sc = c.mask()
    for _ in range(22):
        sx, sy = rng.uniform(1, 110), rng.uniform(5.6, 10.4)
        L, a = rng.uniform(1.5, 6.5), rng.uniform(-0.25, 0.25)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], rng.uniform(0.3, 0.6))
    scuff = np.clip(sc.arr() + chips, 0, 1) * arm
    c.over((140, 140, 136), scuff * 0.8)
    c.over((112, 76, 52), scuff * (nz(c, 40, 2, rng) > 0.62) * 0.6)
    # the snapped end: the tube's bare, torn metal
    end = arm * np.clip((X - 109) / 3, 0, 1)
    c.over(ramp(nz(c, 20, 2, rng), [(0, (110, 108, 104)), (1, (150, 148, 142))]), end * 0.85)
    c.mul(0.7, end * (nz(c, 30, 2, rng) > 0.6))
    streaks(c, rng, 0.3, 60, colour=(0.74, 0.7, 0.64))
    desat(c, 0.1)
    c.a = c.a * arm
    return hard_alpha(c.result())


@tex(22387, 'briefcase_glow', kind='sprite')
def briefcase_glow():
    """The security office's attache case (the Pulp Fiction gag, now played straight), 64x32 sprite: a plain hard
    case, shut, seen from the front a little from above: the dusty top face with the handle, the front with the
    lid seam and its dull aluminium valance, two tarnished brass latches with keyholes, rounded corners worn
    through to a paler grey-brown, scuffs, dust thickest on top.  No glow, no rays, no label.  Transparent round
    it.  (Round 3: replaces the open, glowing case; the tile keeps its name.)"""
    from tex_remake import YX, nz, wash, edge_of
    from tex_shops import rr_mask
    w, h = 64, 32
    rng = R(387)
    c = Canvas(w, h)
    Y, X = YX(c)
    x0, x1 = 9.0, 55.0                                                   # the case
    yt, yf, yb = 10.0, 13.0, 30.5                                        # top face, front face, bottom
    # the handle: a moulded grip on two fittings, standing up off the top face
    hm = c.mask().line([(27.5, yt + 1.2), (28.5, 5.6), (35.5, 5.6), (36.5, yt + 1.2)], 2.0).arr()
    c.over(ramp(np.clip((Y - 4.5) / 6, 0, 1), [(0, (78, 74, 70)), (0.5, (58, 55, 53)), (1, (46, 44, 43))]), hm)
    c.mul(0.75, c.mask().rect(29.5, 6.6, 34.5, 8.4).arr() * hm)          # the grip's inner edge, in shade
    for fx in (27.0, 37.0):
        c.over((104, 96, 80), rr_mask(c, fx - 1.6, yt - 0.6, fx + 1.6, yt + 1.6, 0.6))
    top = rr_mask(c, x0 + 0.6, yt, x1 - 0.6, yf + 1.0, 1.2)                # the top face, foreshortened
    c.over((74, 70, 66), top)
    front = rr_mask(c, x0, yf, x1, yb, 2.2)
    c.over(ramp(np.clip((Y - yf) / (yb - yf), 0, 1), [(0, (64, 61, 59)), (0.5, (56, 54, 52)), (1, (50, 48, 47))]), front)
    c.mul(0.96 + 0.08 * nz(c, 12, 2, rng), np.maximum(top, front))      # the vinyl's grain, dull, not glossy
    c.mul(1.12, c.mask().rect(x0 + 1.5, yf, x1 - 1.5, yf + 0.7).arr())   # the front's top edge
    # the lid seam: a groove with the valance's dull strip under it
    c.mul(0.7, c.mask().rect(x0, 17.0, x1, 17.7).arr() * front)
    c.over((96, 94, 90), c.mask().rect(x0, 17.7, x1, 18.9).arr() * front * 0.85)
    c.mul(0.85, c.mask().rect(x0, 18.9, x1, 19.4).arr() * front)
    # the latches: tarnished brass plates over the seam, each with its keyhole
    for i, lx in enumerate((17.5, 46.5)):
        lm = rr_mask(c, lx - 2.6, 14.6, lx + 2.6, 21.0, 0.6)
        c.over((94, 86, 68) if i == 0 else (88, 82, 66), lm)
        c.mul(1.18, c.mask().rect(lx - 2.6, 14.6, lx + 2.6, 15.4).arr() * lm)
        c.mul(0.78, c.mask().rect(lx - 2.6, 20.2, lx + 2.6, 21.0).arr() * lm)
        c.over((84, 92, 76), lm * (nz(c, 30, 2, rng) > 0.6) * 0.5)        # verdigris in the brass
        c.over((40, 36, 32), c.mask().ellipse(lx - 0.5, 16.6, lx + 0.5, 17.6).arr())
        c.over((40, 36, 32), c.mask().rect(lx - 0.2, 17.4, lx + 0.2, 18.6).arr())
    case = np.maximum(top, front)
    # worn corners and edges: through to a paler grey-brown
    corner = np.zeros_like(case)
    for (cx_, cy_) in ((x0, yf), (x1, yf), (x0, yb), (x1, yb), (x0 + 0.6, yt), (x1 - 0.6, yt)):
        corner = np.maximum(corner, np.exp(-(((X - cx_) / 3.0) ** 2 + ((Y - cy_) / 2.6) ** 2)))
    edge = edge_of(case, c, 0.8)
    wear = np.clip(corner * 1.4 + edge * 0.35, 0, 1) * stretch(nz(c, 20, 2, rng), 0.3, 0.8) * case
    c.over((112, 102, 88), wear * 0.75)
    sc = c.mask()                                                        # scuffs across the front
    for _ in range(9):
        sx, sy = rng.uniform(x0 + 2, x1 - 2), rng.uniform(yf + 1, yb - 1)
        a, L = rng.uniform(-0.5, 0.5), rng.uniform(1.5, 5)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.35)
    c.over((104, 98, 90), sc.arr() * front * 0.45)
    # dust: thick on the top face and the handle, a film down the front
    wash(c, (0.25 + 0.2 * nz(c, 6, 2, rng)) * np.maximum(top, hm), (140, 134, 122))
    wash(c, 0.12 * (0.6 + 0.6 * nz(c, 5, 2, rng)) * front, (130, 124, 114))
    c.mul(1 - 0.2 * np.clip((Y - (yb - 3)) / 3, 0, 1) * front)            # the shade along its foot
    return hard_alpha(c.result())


NCOL[22387] = 16
