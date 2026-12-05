"""STARLIGHT MALL overhaul, round 2b: the "should fix" group (shop bays, signs, posters, props) remade to the
abandoned-mall brief.  Shares its helpers with tex_remake.py.  Loaded after tex_remake, so a tile defined here
replaces an older definition of the same tile in the modules before it."""
import math
import numpy as np
import pixfont  # noqa: F401
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import (rect, circ, ell, poly, line, rrect, rr_mask, vgrad, blur, glow, relief, ptext, ptw,  # noqa: F401
                       hand_text, text_px, _ink, _fascia, _cap_strip, _soft, _box_letters, hard_alpha)
from tex_remake import *  # noqa: F401,F403
from tex_remake import (_paper, _tape, _brush_text, _dirt_soft, _ghost, _backboard, _crt, _faded,  # noqa: F401
                        _pieces, _pane_glass, _crack_star)


# =====================================================================================
# 22150-22165: the two-storey shop bays round the atrium (128x256 = 1280 x 2560 units, bottom aligned).
# Every front dead: dark half-emptied shops behind filthy glass (only GAME OVER keeps a little light), papered
# windows, rusted shutters; the fascia signs unlit and sun-faded, a letter fallen or hanging; the soffit
# tubes dead.
# =====================================================================================

BAY_STOCK = [(132, 76, 60), (80, 94, 112), (150, 136, 96), (90, 106, 82), (140, 132, 120), (112, 74, 98),
             (66, 66, 70), (156, 120, 84)]


def _bay_plaster(c, rng, y0, y1):
    Y, X = YX(c)
    m = c.mask().rect(0, y0, c.w, y1).arr()
    c.over(noise_rgb(c, rng, [(0, (112, 106, 96)), (1, (136, 128, 116))], 6, 4), m)


def _bay_pillar(c, rng, x0, x1, y0, y1):
    """A clad column: stone-look panels with joints, chipped at an edge, grimy."""
    Y, X = YX(c)
    m = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(noise_rgb(c, rng, [(0, (100, 96, 92)), (1, (132, 128, 120))], 3, 4, cy=12), m)
    c.mul(0.58, c.mask().rect(x0, y0, x0 + 0.8, y1).arr())
    c.mul(1.12, c.mask().rect(x0 + 0.8, y0, x0 + 1.6, y1).arr())
    c.mul(0.75, c.mask().rect(x1 - 1.6, y0, x1, y1).arr())
    for jy in range(int(y0) + 31, int(y1), 32):
        c.mul(0.7, c.mask().rect(x0, jy, x1, jy + 0.6).arr())
    for _ in range(3):
        cy = rng.uniform(y0 + 4, y1 - 4)
        cx = x0 + 1 if rng.random() < 0.5 else x1 - 2.5
        chip = c.mask().poly([(cx, cy), (cx + 1.6, cy + 0.6), (cx + 1.0, cy + 2.2), (cx - 0.2, cy + 1.6)]).arr()
        c.over((78, 74, 68), chip * 0.8)


def _bay_sign(c, rng, y0, sign, colr, lit, seed):
    """The sign band (16 rows from y0): a dark trimmed band and, if sign, a dead box sign: the dusty plastic
    letters faded far from their colour, one fallen off (its ghost and stud holes), sometimes one hanging."""
    lr = np.random.default_rng(seed)
    c.over((46, 43, 41), c.mask().rect(0, y0, c.w, y0 + 16).arr())
    c.over((78, 74, 68), c.mask().rect(0, y0, c.w, y0 + 1).rect(0, y0 + 15, c.w, y0 + 16).arr())
    if not sign:
        if lr.random() < 0.5:                      # a sign taken down long ago: its cleaner patch and holes
            gm = c.mask().rect(30, y0 + 3, 98, y0 + 13).arr()
            c.over((60, 57, 54), gm * 0.6)
            for hx in (32, 64, 96):
                circ(c, (24, 22, 22), hx, y0 + 4, 0.5)
                circ(c, (24, 22, 22), hx, y0 + 12, 0.5)
        return
    box = c.mask().rect(22, y0 + 2, 106, y0 + 14).arr()
    c.over(noise_rgb(c, rng, [(0, (28, 27, 29)), (1, (40, 38, 40))], 8, 3), box)
    c.over((64, 60, 56), edge_of(box, c, 0.6) * 0.6)
    face = _faded(colr, 0.5 if lit else 0.64, (128, 124, 118))
    face = tuple(v * 0.76 for v in face)
    idx = [i for i, ch in enumerate(sign) if ch not in " '"]
    miss = (idx[int(lr.integers(0, len(idx)))],)
    rest = [i for i in idx if i not in miss]
    hang = {rest[int(lr.integers(0, len(rest)))]: float(lr.choice([-16, 14, 20]))} if lr.random() < 0.45 else None
    channel_letters(c, rng, sign, 64, y0 + 4.2, 1.0, 1.25, 1.1, face, depth=(0.5, 0.6), spacing=1.4,
                    missing=miss, hang=hang, shadow_k=0.35, ghost=(66, 62, 60), ghost_k=0.45, face_tex=0.3)
    streaks(c, rng, 0.3, 30, colour=(0.8, 0.78, 0.74), m=box)


def _bay_shutter(c, rng, x0, y0, x1, y1, seed):
    """A rolled-down security shutter, years shut: slats gone dull and rust-streaked, dented, a padlock on
    the bottom rail, dust along the foot."""
    Y, X = YX(c)
    lr = np.random.default_rng(seed)
    m = c.mask().rect(x0, y0, x1, y1).arr()
    ly = ((Y - y0) % 6) / 6.0
    prof = np.interp(ly, [0, 0.15, 0.5, 0.85, 1.0], [1.18, 1.08, 0.98, 0.84, 0.6])
    base = noise_rgb(c, rng, [(0, (100, 100, 98)), (1, (128, 126, 122))], 4, 3) * prof[..., None]
    c.over(base, m)
    rust_runs(c, rng, [(lr.uniform(x0 + 4, x1 - 4), y0 + lr.uniform(0, 8)) for _ in range(6)], length=40, k=0.3,
              width=1.0, colour=(96, 64, 44), m=m)
    c.over((92, 66, 48), stretch(nz(c, 5, 4, rng), 0.62, 0.85) * m * 0.5)
    for _ in range(2):                                                     # dents
        dx, dy = lr.uniform(x0 + 10, x1 - 10), lr.uniform(y0 + 10, y1 - 12)
        d = np.exp(-(((X - dx) / 4.0) ** 2 + ((Y - dy) / 2.6) ** 2))
        c.mul(1 - 0.25 * d * (X > dx) + 0.12 * d * (X <= dx), m)
    c.over((40, 40, 40), c.mask().rect(x0, y1 - 3, x1, y1).arr())
    c.over((78, 76, 72), c.mask().rect(x0, y1 - 3, x1, y1 - 2.4).arr() * 0.7)
    px = (x0 + x1) / 2 + lr.uniform(-10, 10)
    c.over((74, 66, 50), c.mask().rect(px - 1.4, y1 - 3.2, px + 1.4, y1 - 0.6).arr())
    c.over((50, 48, 46), c.mask().line([(px - 0.8, y1 - 3.2), (px - 0.8, y1 - 4.4), (px + 0.8, y1 - 4.4), (px + 0.8, y1 - 3.2)], 0.4).arr())
    c.over((118, 110, 98), stretch(nz(c, 16, 2, rng), 0.4, 0.8) * np.clip((Y - (y1 - 10)) / 8, 0, 1) * m * 0.4)


def _bay_window(c, rng, x0, y0, x1, y1, state, seed, mullions=(38, 90), door=(52, 76)):
    """A shop front behind glass.  state 'lit': dusk light falling unevenly into the shop through the dirty
    glass, the shelves half emptied (gaps, tipped boxes, a sagging shelf), litter and a box on the floor, the
    ceiling tubes dead.  'dead': the same half-emptied shop with no light in it at all, only the grey daylight
    of the atrium on the dusty shelves (no glow).  'dark': no light inside, bare shelves, most panes papered
    over with brown paper, faded, torn and peeling."""
    Y, X = YX(c)
    lr = np.random.default_rng(seed)
    w, h = x1 - x0, y1 - y0
    m = c.mask().rect(x0, y0, x1, y1).arr()
    lit = state in ('lit', 'dead')                  # shelves still half stocked, the panes not papered
    glow = state == 'lit'                           # light still falling in (only the arcade keeps it)
    # --- the inside, drawn unlit, then lit by the pool of dusk light
    t = np.clip((Y - y0) / h + 0.18 * (nz(c, 4, 2, rng) - 0.5), 0, 1)
    if glow:
        c.over(ramp(t, [(0, (118, 100, 76)), (0.55, (88, 74, 58)), (1, (48, 42, 38))]), m)
    else:
        c.over(ramp(t, [(0, (72, 70, 66)), (0.55, (58, 56, 52)), (1, (38, 36, 35))]), m)
    c.over((30, 28, 28), c.mask().rect(x0, y0, x1, y0 + 5).arr())          # the shop's ceiling
    for fx in (x0 + 8, x0 + w * 0.55):
        if lr.random() < 0.7:
            c.over((112, 112, 108), c.mask().rect(fx, y0 + 2.4, fx + 14, y0 + 3.6).arr())
        else:                                                                # a fitting hanging by one end
            c.over((112, 112, 108), c.mask().line([(fx, y0 + 3), (fx + 12, y0 + 9)], 1.1).arr())
    occ = 0.42 if lit else 0.12
    sy = y0 + 15
    sag = int(lr.integers(0, 4))
    row = 0
    while sy < y1 - 9:
        if row == sag and lit:                                               # a shelf come down at one end
            sx0 = x0 + w * lr.uniform(0.55, 0.7)
            c.over((44, 36, 30), c.mask().line([(sx0, sy), (x1 - 3, sy + 5)], 1.5).arr())
            sx1 = sx0
        else:
            sx1 = x1 - 2
        c.over((44, 36, 30), c.mask().rect(x0 + 2, sy, sx1, sy + 1.6).arr())
        c.over((104, 90, 74), c.mask().rect(x0 + 2, sy, sx1, sy + 0.5).arr() * 0.6)
        xx = x0 + 3 + lr.uniform(0, 3)
        while xx < sx1 - 4:
            if lr.random() < occ:
                for _ in range(int(lr.integers(1, 4))):
                    bw, bh = lr.uniform(2.5, 5.5), lr.uniform(3.5, 8.5)
                    colr = _faded(BAY_STOCK[int(lr.integers(0, len(BAY_STOCK)))], 0.35)
                    if lr.random() < 0.2:                                    # tipped over
                        bw, bh = bh, min(bw, 3.5)
                    if xx + bw > sx1 - 2:
                        break
                    im = c.mask().rect(xx, sy - bh, xx + bw, sy).arr()
                    c.over(colr, im)
                    c.over(tuple(v * 1.2 for v in colr), c.mask().rect(xx, sy - bh, xx + bw, sy - bh + 0.6).arr() * 0.7)
                    c.mul(0.75, c.mask().rect(xx + bw - 0.7, sy - bh, xx + bw, sy).arr())
                    xx += bw + lr.uniform(0, 1.2)
            else:
                xx += lr.uniform(4, 11)
        sy += 14
        row += 1
    c.over((52, 48, 44), c.mask().rect(x0, y1 - 8, x1, y1).arr())             # the shop floor, littered
    lit_m = c.mask()
    for _ in range(14 if lit else 6):
        lx, ly = lr.uniform(x0 + 2, x1 - 4), lr.uniform(y1 - 7, y1 - 2)
        lit_m.rect(lx, ly, lx + lr.uniform(1, 3), ly + lr.uniform(0.6, 1.4))
    c.over((150, 144, 128), lit_m.arr() * 0.6)
    if lit and lr.random() < 0.8:
        bx = x0 + w * lr.uniform(0.05, 0.3) if lr.random() < 0.5 else x0 + w * lr.uniform(0.65, 0.85)
        c.over((112, 90, 64), c.mask().rect(bx, y1 - 9, bx + 9, y1 - 3).arr())
        c.over((86, 68, 48), c.mask().poly([(bx, y1 - 9), (bx + 9, y1 - 9), (bx + 11, y1 - 11), (bx + 2, y1 - 11)]).arr())
    lx = x0 + w * lr.uniform(0.2, 0.8)
    blob = np.exp(-((X - lx) / (w * 0.3)) ** 2 - ((Y - y0 - h * 0.25) / (h * 0.55)) ** 2)
    shaft = np.exp(-(((X - lx) + (Y - y0) * 0.45) / 6.0) ** 2) * np.clip(1 - (Y - y0) / h, 0, 1)
    if glow:
        pool = 0.4 + 0.75 * blob + 0.3 * shaft
    elif lit:                                       # dead: dim, flat, grey; no pool of light
        pool = 0.5 + 0.18 * blob
    else:
        pool = 0.2 + 0.25 * blob
    pool = pool * (0.85 + 0.3 * nz(c, 6, 2, rng))
    c.mul(np.clip(pool, 0, 1.2), m)
    if glow:
        tint(c, np.clip(pool - 0.4, 0, 1) * m * 0.6, (1.04, 0.96, 0.86))
    # --- the door: a glass door with a push bar, a notice taped inside
    if door is not None:
        dx0, dx1 = door
        dm = c.mask().rect(dx0, y0, dx1, y1).arr()
        c.mul(0.82, dm)
        c.over((64, 60, 56), c.mask().rect(dx0, y0, dx0 + 1.2, y1).rect(dx1 - 1.2, y0, dx1, y1).arr())
        by = y0 + h * 0.55
        c.over((96, 92, 86), c.mask().rect(dx0 + 2, by, dx1 - 2, by + 1.2).arr())
        if lr.random() < 0.7:
            nx = lr.uniform(dx0 + 4, dx1 - 12)
            nm = c.mask().poly([(nx, by - 14), (nx + 8, by - 14.5), (nx + 8.2, by - 4), (nx + 0.3, by - 3.6)]).arr()
            c.over((124, 118, 102), nm)
            for k in range(3):
                c.over((70, 66, 70), c.mask().line([(nx + 1.5, by - 12 + k * 2.4), (nx + 6.5 - k, by - 12.2 + k * 2.4)], 0.4).arr() * 0.6)
    # --- papered panes ('dark')
    edges = [x0] + list(mullions) + [x1]
    if not lit:
        k = 0
        for a, b in zip(edges[:-1], edges[1:]):
            if door is not None and a >= door[0] - 1 and b <= door[1] + 1:
                k += 1
                continue
            if k % 3 != 1 or lr.random() < 0.5:
                top = y0 + 2 + h * lr.uniform(0.0, 0.35)
                pts = [(a + 1.5, top), (b - 1.5, top - lr.uniform(0, 2)), (b - 1.5, y1 - 2), (a + 1.5, y1 - 2)]
                pm = ragged(c, c.mask().poly(pts).arr(), rng, 1, 0.5, 30)
                if lr.random() < 0.6:                                        # torn away at a corner
                    cx, cy = (b - 1.5, top) if lr.random() < 0.5 else (a + 1.5, y1 - 2)
                    tear = c.mask().poly([(cx, cy), (cx + (a - b) * 0.45, cy), (cx, cy + (12 if cy == top else -12))]).arr()
                    pm = pm * (1 - ragged(c, tear, rng, 1, 0.6, 30))
                c.over(noise_rgb(c, rng, [(0, (88, 76, 60)), (1, (110, 96, 74))], 6, 3), pm)
                stains(c, rng, 0.35, 4, bloom=(132, 116, 88), tide=(96, 78, 56), m=pm)
                c.mul(1 - 0.18 * np.clip((Y - top) / h, 0, 1), pm)
                for (tx, ty) in ((a + 3, top + 1), (b - 3, top + 1)):
                    _tape(c, tx, ty, 0.3, 4, 1.6, 0.4)
            k += 1
    # --- the glass: a film of dirt, dust heavier low down, rain runs, one faint reflection
    c.over((106, 100, 92), (0.08 + 0.14 * nz(c, 5, 3, rng) + 0.22 * np.clip((Y - y0) / h, 0, 1) ** 2) * m)
    streaks(c, rng, 0.25, 24, colour=(0.86, 0.84, 0.8), m=m)
    refl = np.exp(-(((X - x0) + (Y - y0) * 0.8 - w * lr.uniform(0.2, 0.7)) / 5.0) ** 2)
    c.over((176, 180, 184), refl * m * 0.12)
    if lr.random() < 0.35:
        a, b = edges[int(lr.integers(0, len(edges) - 1))], None
        j = edges.index(a)
        b = edges[j + 1]
        _crack_star(c, rng, (a + b) / 2 + lr.uniform(-4, 4), y0 + h * lr.uniform(0.3, 0.6), min(10, (b - a) / 2), 0.55)
    # --- frame and mullions: dull, oxidised aluminium
    fr = c.mask().rect(x0, y0, x1, y0 + 2).rect(x0, y1 - 2, x1, y1)
    for mx in mullions:
        fr.rect(mx - 1, y0, mx + 2, y1)
    fm = fr.arr()
    c.over(noise_rgb(c, rng, [(0, (62, 60, 56)), (1, (80, 76, 70))], 16, 2), fm)
    hl = c.mask()
    for mx in mullions:
        hl.rect(mx - 1, y0, mx - 0.4, y1)
    c.over((112, 108, 100), hl.arr() * 0.5)


def _bay_storey(c, rng, top, front, sign, colr, lit_sign, seed, ground):
    """One storey of a bay from row top: ground (128 rows: soffit, sign band, front 40-120, plinth) or upper
    (104 rows: plaster, sign band, front 30-96, plinth)."""
    Y, X = YX(c)
    lr = np.random.default_rng(seed)
    if ground:
        sm = c.mask().rect(0, top, c.w, top + 22).arr()
        t = np.clip((Y - top) / 22.0, 0, 1)
        c.over(ramp(t, [(0, (32, 30, 30)), (1, (62, 58, 54))]) * (0.9 + 0.2 * nz(c, 8, 2, rng))[..., None], sm)
        tube = c.mask().rect(34, top + 9, 94, top + 12).arr()
        if lr.random() < 0.3:                                              # the diffuser gone, tubes bare
            c.over((50, 48, 46), tube)
            c.over((104, 104, 100), c.mask().rect(36, top + 9.6, 92, top + 10.4).rect(36, top + 11, 70, top + 11.8).arr())
        else:
            c.over((96, 96, 92), tube)
            c.over((70, 70, 68), c.mask().rect(34, top + 11, 94, top + 12).arr())
            c.over((52, 50, 46), stretch(nz(c, 30, 2, rng), 0.5, 0.8) * tube * 0.6)   # dead bugs in it
        c.over((22, 20, 20), c.mask().rect(0, top, c.w, top + 2).arr())
        sy, fy0, fy1, ph = top + 22, top + 40, top + 120, top + 120
    else:
        _bay_plaster(c, rng, top, top + 12)
        c.over((86, 80, 72), c.mask().rect(0, top + 10, c.w, top + 12).arr())
        sy, fy0, fy1, ph = top + 12, top + 30, top + 96, top + 96
    _bay_sign(c, rng, sy, sign, colr, lit_sign, seed + 11)
    fx0, fx1 = 12, 116
    c.over((58, 54, 50), c.mask().rect(fx0 - 2, fy0 - 2, fx1 + 2, fy1).arr())
    if front == 'shutter':
        _bay_shutter(c, rng, fx0, fy0, fx1, fy1, seed + 3)
    else:
        _bay_window(c, rng, fx0, fy0, fx1, fy1, front, seed + 5)
    c.over((68, 64, 60), c.mask().rect(0, ph, c.w, ph + 8).arr())
    c.over((92, 88, 82), c.mask().rect(0, ph, c.w, ph + 1).arr())
    c.over((40, 38, 36), stretch(nz(c, 12, 2, rng), 0.5, 0.85) * c.mask().rect(0, ph + 1, c.w, ph + 8).arr() * 0.4)


def _bay_two(seed, ground, upper):
    """One bay of an arcade back wall, 128x256 (1280 x 2560 units): the upper shop (rows 0-104), the slab edge
    behind the gallery deck (104-128), the ground shop under the gallery (128-256)."""
    w, h = 128, 256
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    _bay_storey(c, rng, 0, upper[0], upper[1], upper[2], upper[3], seed + 1, False)
    slab = c.mask().rect(0, 104, w, 128).arr()
    c.over(noise_rgb(c, rng, [(0, (90, 86, 80)), (1, (118, 112, 104))], 8, 3), slab)
    c.over((48, 44, 42), c.mask().rect(0, 104, w, 106).arr())
    c.over((66, 62, 58), c.mask().rect(0, 124, w, 128).arr())
    rust_runs(c, rng, [(rng.uniform(4, 124), 106) for _ in range(3)], length=14, k=0.35, width=0.9, m=slab)
    _bay_storey(c, rng, 128, ground[0], ground[1], ground[2], ground[3], seed + 2, True)
    for (y0, y1) in ((0, 104), (130, 256)):
        _bay_pillar(c, rng, 0, 10, y0, y1)
        _bay_pillar(c, rng, 118, 128, y0, y1)
    streaks(c, rng, 0.3, 20, colour=(0.8, 0.76, 0.7), top=0)
    streaks(c, rng, 0.3, 20, colour=(0.8, 0.76, 0.7), top=104)
    _dirt_soft(c, rng, 0.25, 6)
    return c.result()


BAYS = [  # tile, name, ground (front, sign, colour, lit sign), upper (...) -- as make_textures' TWO_STOREY
    (22150, 'bays_pharmacy', ('shutter', 'PHARMACY', (80, 200, 110), False), ('shutter', None, None, True)),
    (22151, 'bays_optics_upper_lit', ('dark', 'OPTICS', (107, 138, 180), False), ('dead', None, None, True)),
    (22152, 'bays_spincity', ('dead', 'SPIN CITY', (184, 94, 86), True), ('shutter', None, None, True)),
    (22153, 'bays_zapzone', ('shutter', None, None, True), ('dark', 'ZAP ZONE', (200, 90, 230), True)),
    (22154, 'bays_brandts', ('dark', None, None, True), ('dead', "BRANDT'S", (187, 180, 163), True)),
    (22155, 'bays_ammodepot', ('dead', 'AMMO DEPOT', (190, 155, 86), True), ('shutter', None, None, True)),
    (22156, 'bays_foodcourt', ('shutter', 'FOOD COURT', (190, 160, 92), True), ('dead', None, None, True)),
    (22157, 'bays_lit_dark', ('dead', None, None, True), ('dark', None, None, True)),
    (22158, 'bays_candy', ('dead', 'SUGAR RUSH', (192, 122, 158), True), ('shutter', None, None, True)),
    (22159, 'bays_foodcourt_up', ('shutter', None, None, True), ('dead', 'FOOD COURT', (190, 160, 92), True)),
    (22160, 'bays_tech', ('dead', 'BYTE SHACK', (107, 177, 182), True), ('dark', None, None, True)),
    (22161, 'bays_petshop', ('shutter', None, None, True), ('dead', 'PET PANIC', (129, 180, 105), True)),
    (22162, 'bays_arcade', ('lit', 'GAME OVER', (250, 220, 70), True), ('dark', None, None, True)),
    (22163, 'bays_cinema_up', ('shutter', None, None, True), ('dead', 'STARLIGHT 6', (195, 105, 97), True)),
    (22164, 'bays_video_up', ('shutter', None, None, True), ('dead', 'VIDEO VAULT', (107, 133, 191), True)),
    (22165, 'bays_lit_lit', ('dead', None, None, True), ('dead', None, None, True)),
]


def _make_bay(seed, ground, upper):
    return lambda: _bay_two(seed, ground, upper)


for _i, (_tile, _name, _g, _u) in enumerate(BAYS):
    tex(_tile, _name)(_make_bay(150 + 7 * _i, _g, _u))
    NCOL[_tile] = 24


# =====================================================================================
# Signs: lettering only (the icons dropped), unlit, sun-faded, a letter fallen, grime
# =====================================================================================

from tex_shops import _brick_bg  # noqa: E402


def _paint_text(c, rng, text, x, y, sw, sh, width, colour, spacing=1.3, align='center', flake=0.7, k=0.92,
                italic=0.0, cells=28):
    """Painted (or vinyl) letters, flaking: the stroke font, spots of paint gone; returns the full mask."""
    m = vtext(c, text, x, y, sw, sh, width, spacing=spacing, align=align, italic=italic)
    fl = (nz(c, cells, 3, rng) > flake).astype(float)
    c.over(colour, m * (1 - fl) * k)
    c.over(colour, m * fl * k * 0.25)
    return m


def _sign_wear(c, rng, sun=0.3, sun_col=(150, 146, 140), streak=0.35, dirt=0.25, stain=0.0):
    """Years of it: sun-fade (washed toward a pale grey), rain runs from the top, water stains, dirt."""
    wash(c, sun * (0.6 + 0.6 * nz(c, 4, 3, rng)), sun_col)
    streaks(c, rng, streak, max(16, c.w // 6), colour=(0.74, 0.7, 0.64), top=0)
    if stain:
        stains(c, rng, stain, 3, bloom=(150, 136, 110), tide=(104, 88, 64))
    _dirt_soft(c, rng, dirt, max(4, c.w // 32))


def _frame_worn(c, rng, colour, t=1.0, k=1.0):
    """A thin frame round the sign, chipped and dirty."""
    w, h = c.w, c.h
    fm = np.clip(c.mask().rect(0, 0, w, h).arr() - c.mask().rect(t, t, w - t, h - t).arr(), 0, 1)
    c.over(col(colour)[None, None, :] * (0.8 + 0.3 * nz(c, 24, 2, rng))[..., None], fm * k)
    return fm


@tex(22310, 'sign_starlight6', kind='sign')
def sign_starlight6():
    """STARLIGHT 6, the cinema's marquee, 256x64, long dark: the red enamel face sun-faded to a dusty rose, the
    gold border gone to tarnished brass; raised ochre letters (the H fallen off, its ghost and stud holes left,
    the 6 hanging from one stud); the ring of bulbs mostly empty sockets, a few dead grey bulbs and broken
    stubs.  Rain runs, rust at the fixings."""
    w, h = 256, 64
    rng = R(310)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (118, 54, 52), (88, 40, 40), 0.5))
    band = c.mask().rect(0, 0, w, 8).rect(0, h - 8, w, h).rect(0, 0, 8, h).rect(w - 8, 0, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 76, 48)), (1, (124, 102, 62))], 16, 3), band)
    c.over((150, 128, 84), c.mask().rect(0, 0, w, 0.6).rect(8, h - 8, w - 8, h - 7.4).arr() * 0.5)
    c.over((54, 34, 26), c.mask().rect(8, 8, w - 8, 9).rect(8, 8, 9, h - 8).arr())
    c.over((128, 104, 64), c.mask().rect(14, 11, w - 14, 11.6).rect(14, h - 11.6, w - 14, h - 11).arr() * 0.6)
    face = _faded((200, 156, 70), 0.38)
    channel_letters(c, rng, 'STARLIGHT 6', 128, 15.5, 3.15, 5.4, 2.6, face, ret=(92, 66, 34), depth=(1.2, 1.4),
                    spacing=1.35, missing=(7,), hang={10: 13}, shadow_k=0.4, ghost=(140, 74, 68), ghost_k=0.4)
    pts = [(x, 4) for x in range(6, 252, 8)] + [(x, 60) for x in range(6, 252, 8)]
    pts += [(4, y) for y in range(14, 56, 8)] + [(252, y) for y in range(14, 56, 8)]
    lr = np.random.default_rng(310)
    for (bx, by) in pts:
        circ(c, (30, 24, 20), bx, by, 1.7)
        c.over((120, 104, 72), edge_of(c.mask().circle(bx, by, 1.7).arr(), c, 0.4) * 0.5)
        r = lr.random()
        if r < 0.22:                                                         # a dead bulb, dusty grey glass
            circ(c, (104, 100, 92), bx, by, 1.45)
            circ(c, (150, 146, 136), bx - 0.5, by - 0.5, 0.45)
        elif r < 0.32:                                                       # a broken stub
            c.over((126, 122, 112), c.mask().poly([(bx - 1.2, by + 0.6), (bx - 0.4, by - 1.2), (bx + 0.2, by - 0.2),
                                                    (bx + 0.9, by - 1.0), (bx + 1.2, by + 0.6)]).arr() * 0.8)
    rust_runs(c, rng, [(bx, by + 1.5) for (bx, by) in pts[::5]], length=7, k=0.35, width=0.6)
    _sign_wear(c, rng, 0.22, (150, 132, 124), 0.35, 0.25)
    return c.result()


@tex(22300, 'sign_food_court', kind='sign')
def sign_food_court():
    """FOOD COURT, 256x64: the neon tubes long dead on their backboard against the brick: cold dusty glass with
    a faint orange coating, the second O gone (only its glass supports left) and the R broken; where the fork and
    knife were only their clips and a dangling wire remain.  Grime, rain runs, rust at the standoffs."""
    w, h = 256, 64
    rng = R(300)
    c = Canvas(w, h, bg=_brick_bg(w, h, rng))
    rrect(c, (26, 24, 26), 6, 6, 250, 58, 6)
    rrect(c, (42, 38, 42), 7, 7, 249, 57, 5)
    _, _, dead, _ = neon(c, rng, 'FOOD COURT', 128, 11, 3.75, 6.6, (220, 130, 50), width=1.6, core=0.5,
                         state={i: 'dead' for i in range(10)} | {2: 'gone', 8: 'gone'}, halo=4, halo_k=0.0, spacing=1.3)
    c.over((0, 0, 0), blur(shift_mask(dead, c.ss, 2 * c.ss), 3) * 0.45 * (1 - dead))
    c.over(col((112, 86, 66))[None, None, :] * (0.8 + 0.35 * nz(c, 30, 3, rng))[..., None], dead)
    c.over((164, 152, 138), np.clip(dead - shift_mask(dead, 0, c.ss // 2 + 1), 0, 1) * 0.6)
    for (cx, cy) in ((26, 16), (26, 40), (230, 16), (230, 44)):                # the icons' clips, nothing in them
        c.over((96, 94, 90), c.mask().rect(cx - 1.5, cy - 0.6, cx + 1.5, cy + 0.6).arr())
        c.over((70, 68, 64), c.mask().rect(cx - 0.4, cy - 2, cx + 0.4, cy).arr())
    c.over((30, 28, 28), c.mask().line([(230, 46), (232, 50), (229, 55), (231, 60)], 0.6).arr())
    c.over((140, 136, 128), c.mask().line([(26, 26), (27, 30.5)], 0.9).arr() * 0.6)   # a stub of tube
    for x in (12, 244):
        for y in (12, 52):
            circ(c, (100, 98, 96), x, y, 1.4)
    rust_runs(c, rng, [(12, 13.5), (244, 13.5), (12, 53.5), (244, 53.5)], length=8, k=0.45, width=0.6)
    _sign_wear(c, rng, 0.15, (120, 112, 108), 0.35, 0.25)
    return c.result()


@tex(22041, 'sign_kickz', kind='sign')
def sign_kickz():
    """KICKZ, 256x64: big italic raised letters, their orange faces sun-faded to a chalky ochre, on a dark
    fascia, the second K fallen off (ghost and stud holes), the stripe that ran under them peeled away (a paler
    ghost of it), SHOES & SPORT in flaking grey paint; rain runs and grime."""
    w, h = 256, 64
    rng = R(41)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (52, 50, 54), (36, 34, 38), 0.5))
    Y, X = YX(c)
    stripe = c.mask().poly([(0, 46), (210, 34), (214, 38), (0, 50)]).arr()
    c.over((70, 68, 66), stripe * 0.5)
    c.over((92, 88, 82), edge_of(stripe, c, 0.4) * 0.35)
    face = _faded((214, 112, 46), 0.45)
    channel_letters(c, rng, 'KICKZ', 102, 6, 6.4, 6.0, 4.2, face, ret=(74, 44, 26), depth=(1.6, 1.8),
                    spacing=1.25, italic=0.22, missing=(3,), shadow_k=0.45, ghost=(78, 74, 72), ghost_k=0.5)
    _paint_text(c, rng, 'SHOES & SPORT', 246, 50, 1.25, 1.35, 1.0, (152, 148, 140), spacing=1.5, align='right',
                flake=0.66)
    _sign_wear(c, rng, 0.18, (120, 116, 110), 0.4, 0.25)
    return c.result()


@tex(22042, 'sign_toybunker', kind='sign')
def sign_toybunker():
    """TOY BUNKER, 256x64: a board painted army camouflage, sun-bleached to dusty greens and khaki, its ochre
    stencil letters and edge stripes flaking to the primer; no stars; rain runs, a water stain, grime."""
    w, h = 256, 64
    rng = R(42)
    c = Canvas(w, h)
    camo = nz(c, 5, 3, rng)
    camo2 = nz(c, 7, 3, rng)
    rgb = ramp(camo, [(0, (78, 82, 60)), (0.45, (92, 94, 70)), (0.55, (110, 104, 80)), (1, (114, 108, 84))])
    rgb = mix(rgb, np.ones_like(rgb) * col((60, 62, 50)), (camo2 > 0.6).astype(float)[..., None] * 0.7)
    c.put_rgb(rgb)
    for (y0, y1) in ((3, 8), (h - 8, h - 3)):
        sm = c.mask().rect(0, y0, w, y1).arr()
        fl = (nz(c, 24, 3, rng) > 0.66).astype(float)
        c.over((150, 132, 78), sm * (1 - fl))
        c.over((120, 116, 104), sm * fl * 0.7)
    _paint_text(c, rng, 'TOY BUNKER', 128, 14.5, 4.0, 5.8, 3.6, (186, 162, 92), spacing=1.3, flake=0.66)
    c.over((0, 0, 0), c.mask().rect(0, 0, w, 1).rect(0, h - 1, w, h).arr() * 0.5)
    _sign_wear(c, rng, 0.25, (140, 138, 124), 0.4, 0.25, stain=0.25)
    return c.result()


@tex(22360, 'sign_video_vault', kind='sign')
def sign_video_vault():
    """VIDEO VAULT, 256x64: upright raised letters, their blue faces faded to a chalky slate, on a navy
    fascia gone grey with dirt (the second V fallen off, the T hanging), RENT 2 GET 1 FREE in flaking paint on
    a dull strip below; rain runs, grime.  No vault, no stars."""
    w, h = 256, 64
    rng = R(360)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (40, 46, 62), (28, 32, 46), 0.5))
    face = _faded((100, 140, 230), 0.5)
    channel_letters(c, rng, 'VIDEO VAULT', 128, 6, 3.6, 5.0, 3.0, face, ret=(40, 50, 70), depth=(1.2, 1.4),
                    spacing=1.35, missing=(6,), hang={10: -14}, shadow_k=0.45, ghost=(66, 70, 82), ghost_k=0.5)
    sm = c.mask().rect(28, 44, 228, 56).arr()
    c.over(noise_rgb(c, rng, [(0, (52, 54, 60)), (1, (66, 66, 70))], 16, 2), sm)
    _paint_text(c, rng, 'RENT 2 GET 1 FREE', 128, 46.5, 1.4, 1.2, 1.1, (168, 140, 82), spacing=1.5, flake=0.64)
    _sign_wear(c, rng, 0.2, (120, 120, 126), 0.4, 0.25)
    return c.result()


@tex(22225, 'sign_lone_pine', kind='sign')
def sign_lone_pine():
    """LONE PINE MALL, 128x64: the old painted entrance sign, lettering only: a cream board in a green border,
    LONE PINE in green, MALL in red, EST. 1955; sun-bleached to grey-sage and salmon, the paint flaking to the
    grey primer, rust weeping from the bolts, grime."""
    w, h = 128, 64
    rng = R(225)
    c = Canvas(w, h, bg=noise_rgb(Canvas(w, h), rng, [(0, (186, 180, 160)), (1, (204, 198, 178))], 6, 3))
    fm = _frame_worn(c, rng, (74, 92, 76), 2.5)
    c.over((150, 128, 110), c.mask().rect(5, 5, w - 5, 5.6).rect(5, h - 5.6, w - 5, h - 5).arr() * 0.5)
    _paint_text(c, rng, 'LONE PINE', 64, 9, 2.25, 2.9, 2.0, (70, 96, 74), spacing=1.3, flake=0.68)
    _paint_text(c, rng, 'MALL', 64, 29, 3.3, 3.2, 2.6, (150, 60, 48), spacing=1.3, flake=0.66)
    _paint_text(c, rng, 'EST. 1955', 64, 52, 0.9, 0.85, 0.8, (86, 82, 74), spacing=1.5, flake=0.7)
    fl = (nz(c, 16, 3, rng) > 0.77).astype(float) * (1 - fm)
    c.over(noise_rgb(c, rng, [(0, (132, 128, 120)), (1, (148, 144, 136))], 20, 2), fl)
    c.over((90, 86, 78), np.clip(dilate(fl, 1) - fl, 0, 1) * 0.5)
    for (bx, by) in ((8, 8), (120, 8), (8, 56), (120, 56)):
        circ(c, (70, 64, 56), bx, by, 1.0)
    rust_runs(c, rng, [(8, 9), (120, 9), (8, 57), (120, 57)], length=10, k=0.5, width=0.8)
    _sign_wear(c, rng, 0.22, (156, 152, 144), 0.4, 0.22, stain=0.3)
    return c.result()


@tex(22262, 'sign_security', kind='sign')
def sign_security():
    """MALL SECURITY, 128x32: a navy enamel plate, faded, its cream letters chalky, AUTHORIZED STAFF ONLY in
    dull ochre below, a tarnished brass edge; no badge.  Rain runs, chips, grime."""
    w, h = 128, 32
    rng = R(262)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (40, 48, 74), (30, 36, 58), 0.4))
    _frame_worn(c, rng, (110, 96, 64), 1.5)
    _paint_text(c, rng, 'MALL SECURITY', 64, 5, 1.95, 2.25, 1.6, (186, 182, 168), spacing=1.35, flake=0.7)
    _paint_text(c, rng, 'AUTHORIZED STAFF ONLY', 64, 22, 0.98, 0.85, 0.85, (166, 138, 80), spacing=1.45, flake=0.68)
    chips = (nz(c, 30, 2, rng) > 0.76).astype(float)
    c.over((150, 146, 136), chips * 0.6)
    _sign_wear(c, rng, 0.22, (128, 130, 140), 0.35, 0.22)
    return c.result()


@tex(22301, 'sign_pizza', kind='sign')
def sign_pizza():
    """PIZZA PALACE, 128x32: lettering only on the dark red counter fascia: raised PIZZA letters faded from red to
    a dull brick, PALACE in chalky cream vinyl with the A peeled off (its ghost left); grime, rain runs."""
    w, h = 128, 32
    rng = R(301)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (64, 30, 26), (44, 22, 20), 0.5))
    channel_letters(c, rng, 'PIZZA', 64, 2.5, 3.0, 2.55, 2.1, _faded((196, 64, 44), 0.42), ret=(70, 30, 24),
                    depth=(0.8, 0.9), spacing=1.3, shadow_k=0.4)
    L = vletters(c, 'PALACE', 64, 21.5, 1.85, 1.15, 1.2, 1.5)
    fl = (nz(c, 24, 3, rng) > 0.7).astype(float)
    for i, (m, b) in enumerate(L):
        if m is None:
            continue
        if i == 3:
            _ghost(c, m, 0.22, (110, 76, 66))
            continue
        c.over((176, 166, 140), m * (1 - fl) * 0.9)
    _cap_strip(c, rng, 30.5, 32, (90, 84, 76))
    _sign_wear(c, rng, 0.15, (120, 108, 100), 0.4, 0.25)
    return c.result()


@tex(22343, 'sign_bigger_tank', kind='sign')
def sign_bigger_tank():
    """YOU'RE GONNA NEED A BIGGER TANK, 128x32: the pet shop's pale blue plastic sign, lettering only (no fins),
    yellowed, the red lettering faded to a dusty rose, grimy, a crack at one corner."""
    w, h = 128, 32
    rng = R(343)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (156, 168, 172), (140, 150, 154), 0.35))
    _frame_worn(c, rng, (82, 96, 110), 1.5)
    _paint_text(c, rng, "YOU'RE GONNA NEED", 64, 4, 1.25, 1.2, 1.0, (90, 96, 100), spacing=1.45, flake=0.72)
    _paint_text(c, rng, 'A BIGGER TANK', 64, 14, 1.9, 2.2, 1.7, (150, 64, 60), spacing=1.3, flake=0.7)
    c.over((176, 168, 130), 0.35 * (0.6 + 0.6 * nz(c, 3, 3, rng)) * np.ones((c.H, c.W)))
    cm = c.mask().line([(118, 0), (115, 5), (117, 9), (113, 14)], 0.4).line([(115, 5), (122, 8)], 0.35).arr()
    c.over((60, 62, 62), cm * 0.8)
    _sign_wear(c, rng, 0.1, (150, 150, 140), 0.4, 0.25)
    return c.result()


@tex(22401, 'sign_wok', kind='sign')
def sign_wok():
    """WOK THIS WAY, 128x32: raised letters on the red-lacquer counter fascia, lettering only (no takeout box):
    the gold faces gone to a dull mustard, the H fallen (ghost, stud holes); the lacquer faded and grimy."""
    w, h = 128, 32
    rng = R(401)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (78, 30, 26), (54, 22, 20), 0.5))
    channel_letters(c, rng, 'WOK THIS WAY', 64, 7.5, 1.8, 2.75, 1.7, _faded((214, 170, 74), 0.42), ret=(84, 60, 30),
                    depth=(0.7, 0.8), spacing=1.3, missing=(5,), shadow_k=0.4, ghost=(104, 56, 48), ghost_k=0.5)
    _cap_strip(c, rng, 0, 1.5, (96, 84, 64))
    _cap_strip(c, rng, 30.5, 32, (96, 84, 64))
    _sign_wear(c, rng, 0.15, (120, 104, 96), 0.4, 0.25)
    return c.result()


@tex(22403, 'sign_crook', kind='sign')
def sign_crook():
    """CAPTAIN CROOK - FISH & CHIPS, 128x32: lettering only (no fish) on a navy fascia: cream raised letters
    faded and dusty, the second O long gone (ghost, stud holes), FISH & CHIPS in flaking ochre paint."""
    w, h = 128, 32
    rng = R(403)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (40, 50, 72), (28, 34, 52), 0.5))
    channel_letters(c, rng, 'CAPTAIN CROOK', 64, 2.5, 1.62, 2.05, 1.4, _faded((214, 206, 180), 0.35),
                    ret=(70, 70, 70), depth=(0.6, 0.7), spacing=1.3, missing=(10,), shadow_k=0.4,
                    ghost=(70, 76, 92), ghost_k=0.5)
    _paint_text(c, rng, 'FISH & CHIPS', 64, 19.5, 1.65, 1.4, 1.3, (176, 146, 76), spacing=1.4, flake=0.66)
    _cap_strip(c, rng, 30.5, 32, (90, 88, 84))
    _sign_wear(c, rng, 0.15, (116, 118, 124), 0.4, 0.25)
    return c.result()


@tex(22352, 'sign_shop_smart', kind='sign')
def sign_shop_smart():
    """SHOP SMART - HOUSEWARES, 128x32: the department sign, plain store type (no stars): its white plastic face
    yellowed and grey with dirt, the red bands and letters faded to a dusty brick, HOUSEWARES in faded navy;
    rain runs, fly specks, a crack."""
    w, h = 128, 32
    rng = R(352)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (196, 190, 172), (178, 172, 154), 0.4))
    red = _faded((176, 34, 38), 0.35)
    c.over(red, c.mask().rect(0, 0, w, 3).rect(0, 29, w, 32).arr())
    _paint_text(c, rng, 'SHOP SMART', 64, 5, 2.2, 2.25, 1.9, red, spacing=1.3, flake=0.74)
    _paint_text(c, rng, '- HOUSEWARES -', 64, 21, 1.3, 0.95, 0.95, _faded((40, 56, 110), 0.35), spacing=1.45, flake=0.72)
    c.over((60, 56, 48), (speckle(c.W, c.H, 0.004, rng)).astype(float) * 0.7)
    c.over((80, 76, 70), c.mask().line([(30, 32), (33, 26), (31, 22)], 0.35).arr() * 0.8)
    _sign_wear(c, rng, 0.08, (150, 144, 130), 0.45, 0.28, stain=0.25)
    return c.result()


@tex(22048, 'sign_parking', kind='sign')
def sign_parking():
    """PARKING, 64x64: a blue enamel sign, the blue faded to a dusty slate, the white P, PARKING and down arrow
    gone chalky; the enamel chipped to rusty steel at the edges and the bolt holes, rain runs, grime."""
    w = h = 64
    rng = R(48)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (56, 78, 118), (46, 64, 98), 0.4))
    _frame_worn(c, rng, (178, 178, 172), 2.0)
    c.over((52, 72, 108), c.mask().rect(2, 2, w - 2, 3).arr() * 0.5)
    _paint_text(c, rng, 'P', 32, 6, 6.4, 5.0, 5.0, (196, 196, 190), flake=0.74)
    _paint_text(c, rng, 'PARKING', 32, 42, 1.65, 1.35, 1.2, (196, 196, 190), spacing=1.4, flake=0.72)
    c.over((196, 196, 190), c.mask().poly([(27, 55), (37, 55), (32, 61)]).rect(30.5, 51.5, 33.5, 55.2).arr() * 0.9)
    Y, X = YX(c)
    edge = np.clip(1 - np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) / 3.0, 0, 1)
    chip = ((nz(c, 20, 3, rng) * (0.7 + 0.6 * edge)) > 0.72).astype(float)
    c.over((98, 70, 50), chip)
    c.over((40, 30, 24), np.clip(dilate(chip, 1) - chip, 0, 1) * 0.5)
    for (bx, by) in ((32, 3.5), (32, 60.5)):
        circ(c, (60, 50, 40), bx, by, 1.0)
    rust_runs(c, rng, [(32, 4.5), (6, 4), (58, 4)], length=16, k=0.45, width=0.8)
    _sign_wear(c, rng, 0.22, (140, 144, 150), 0.4, 0.25)
    return c.result()


@tex(22267, 'sign_no_loitering', kind='sign')
def sign_no_loitering():
    """NO LOITERING - VIOLATORS WILL BE EATEN!, 64x32: a white plastic sign with a red band, yellowed and
    grimy, the red faded, rain runs, rust weeping from its two screws, a corner cracked off."""
    w, h = 64, 32
    rng = R(2267)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (196, 190, 172), (180, 174, 156), 0.4))
    red = _faded((176, 36, 32), 0.32)
    c.over(red, c.mask().rect(1, 1, 63, 11.5).arr())
    _paint_text(c, rng, 'NO LOITERING', 32, 3.2, 0.98, 0.98, 1.0, (200, 194, 180), spacing=1.25, flake=0.75)
    _paint_text(c, rng, 'VIOLATORS WILL', 32, 14, 0.82, 0.7, 0.7, (52, 50, 48), spacing=1.3, flake=0.74)
    _paint_text(c, rng, 'BE EATEN!', 32, 21.5, 1.2, 0.85, 0.95, red, spacing=1.3, flake=0.74)
    for bx, by in ((3.5, 28.5), (60.5, 28.5)):
        circ(c, (80, 72, 62), bx, by, 0.7)
    rust_runs(c, rng, [(3.5, 29), (60.5, 29)], length=4, k=0.5, width=0.5)
    _frame_worn(c, rng, (90, 86, 80), 1.0, 0.8)
    _sign_wear(c, rng, 0.08, (150, 144, 130), 0.45, 0.28, stain=0.25)
    out = c.result()
    Yf, Xf = np.mgrid[0:h, 0:w]
    out[..., 3] = np.where(Xf - Yf > 58, 0, out[..., 3])   # the corner gone
    return out


@tex(22414, 'sign_no_stairway', kind='sign')
def sign_no_stairway():
    """The guitar shop's card, 64x32: NO STAIRWAY TO HEAVEN in black marker, a red DENIED! stamp; the card gone
    yellow and brittle, the marker faded to grey, the stamp to pink, a water stain, a dog-ear, grime."""
    w, h = 64, 32
    rng = R(414)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (196, 188, 160), (184, 174, 144), 0.4))
    red = _faded((190, 40, 40), 0.42)
    c.over(red, c.mask().rect(1, 1, 63, 2).rect(1, 30, 63, 31).arr() * 0.8)
    ink = (66, 64, 66)
    t1 = vtext(c, 'NO', 10, 6, 1.4, 1.6, 1.1, jitter=0.12, seed=1)
    t2 = vtext(c, 'STAIRWAY', 19, 5, 0.85, 0.75, 0.6, align='left', jitter=0.12, seed=2)
    t3 = vtext(c, 'TO HEAVEN', 19, 11, 0.78, 0.75, 0.6, align='left', jitter=0.12, seed=3)
    c.over(ink, np.maximum(np.maximum(t1, t2), t3) * 0.85)
    sm = np.clip(c.mask().poly([(8, 25), (56, 19), (57, 27), (9, 33)]).arr()
                 - c.mask().poly([(9.5, 25.6), (54.6, 20), (55.5, 26.2), (10.4, 31.8)]).arr(), 0, 1)
    st = vtext(c, 'DENIED!', 32, 21.6, 1.15, 0.85, 0.9, spacing=1.3)
    st = rot_mask(c, st, 32, 24, -7)
    fl = (nz(c, 30, 3, rng) > 0.72).astype(float)
    c.over(red, np.maximum(sm, st) * (1 - fl) * 0.85)
    stains(c, rng, 0.35, 3, bloom=(176, 160, 120), tide=(130, 110, 74))
    dog = c.mask().poly([(56, 32), (64, 32), (64, 24)]).arr()
    c.over((0, 0, 0), blur(shift_mask(dog, -c.ss, -c.ss), 2) * 0.3)
    c.over((170, 160, 130), dog)
    _sign_wear(c, rng, 0.1, (170, 160, 136), 0.3, 0.22)
    return c.result()


# =====================================================================================
# Props and stock: the security desk, the garage pillars, the planters, the half-emptied shop walls
# =====================================================================================

@tex(22265, 'security_desk')
def security_desk():
    """Front of the security counter, 64x64 (drawn 1024 x 192: a long low face), no emblem: a chipped grey
    laminate lip, dark wood-grain laminate gone dull and scuffed, a strip of edging peeling, a black kick plate
    scuffed grey by shoes, dust low down."""
    w = h = 64
    rng = R(2265)
    c = Canvas(w, h)
    Y, X = YX(c)
    g = 0.6 * nz(c, 2, 4, rng, cy=10) + 0.4 * nz(c, 24, 1, rng, cy=2)
    c.put_rgb(ramp(stretch(g, 0.3, 0.75), [(0, (44, 38, 34)), (1, (66, 56, 48))]))
    c.over((120, 118, 112), c.mask().rect(0, 0, w, 6).arr())
    c.over((146, 142, 134), c.mask().rect(0, 0, w, 1.2).arr())
    c.over((60, 58, 56), c.mask().rect(0, 5, w, 6).arr())
    chips = c.mask()
    for cx in (9, 30, 51):
        chips.poly([(cx, 0), (cx + 2.5, 0), (cx + 1.6, 1.6), (cx + 0.4, 1.2)])
    c.over((70, 64, 56), chips.arr())
    c.over((22, 18, 16), c.mask().rect(0, 6, w, 7.2).arr())
    c.over((86, 74, 60), c.mask().poly([(38, 6), (54, 6), (52, 9.5), (40, 7.6)]).arr() * 0.8)   # peeling edging
    for k in range(5):
        y = 14 + k * 8
        c.mul(0.85, c.mask().rect(0, y, w, y + 0.5).arr())
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(0, w), rng.uniform(30, 55)
        sc.line([(sx, sy), (sx + rng.uniform(2, 7), sy + rng.uniform(-0.5, 0.5))], 0.4)
    c.over((104, 96, 86), sc.arr() * 0.45)
    c.over((22, 22, 24), c.mask().rect(0, 56, w, h).arr())
    c.over((52, 52, 54), c.mask().rect(0, 56, w, 56.8).arr())
    c.over((84, 82, 80), stretch(nz(c, 16, 2, rng), 0.5, 0.85) * c.mask().rect(0, 57, w, h).arr() * 0.5)
    c.over((110, 104, 94), stretch(nz(c, 12, 2, rng), 0.4, 0.8) * np.clip((Y - 40) / 16, 0, 1) * 0.3)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


HAZ_DULL = ((150, 132, 60), (34, 32, 30))


def _pillar_worn(letter, colr, seed):
    """A garage section pillar, 32x128 (256 x 1024 units, bottom-aligned): stained concrete, the section band's
    paint faded and chipped to the concrete, the letter disc grimy and chipped, B1 flaking, the hazard band at
    the foot worn through where bumpers and boots hit it."""
    w, h = 32, 128
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (94, 92, 88)), (1, (124, 120, 114))], 4, 4))
    c.over((70, 66, 60), stretch(nz(c, 2, 4, rng), 0.5, 0.7) * 0.35 * np.ones((c.H, c.W)))
    for jy in (16, 84):
        c.mul(0.8, c.mask().rect(0, jy, w, jy + 0.5).arr())
    fc = _faded(colr, 0.6, (120, 116, 110))                               # about 40 % less saturation than before
    band = c.mask().rect(0, 40, w, 74).arr()
    chip = (nz(c, 16, 3, rng) > 0.64).astype(float)
    edge = np.clip(1 - np.minimum(X, w - X) / 6.0, 0, 1)
    chip = np.maximum(chip, (nz(c, 24, 2, rng) * (0.55 + 0.8 * edge) > 0.62).astype(float))
    c.over(fc, band * (1 - chip))
    c.mul(0.82, c.mask().rect(0, 40, w, 41).rect(0, 73, w, 74).arr())
    disc = c.mask().circle(16, 54, 9.5).arr()
    rim = np.clip(disc - c.mask().circle(16, 54, 8.0).arr(), 0, 1) * (nz(c, 30, 2, rng) > 0.58)
    c.over((168, 164, 154), disc * (1 - chip * 0.8) * (1 - rim))                 # the disc, flaking at its edge
    lm = vtext(c, letter, 16, 48.5, 1.75, 1.75, 2.2)
    c.over(fc, lm * (1 - chip * 0.6))
    desat(c, 0.25, np.maximum(band, disc))
    _paint_text(c, rng, 'B1', 16, 66.2, 0.9, 0.85, 0.75, (176, 172, 162), flake=0.66)
    foot = c.mask().rect(0, 104, w, h).arr()
    yel = c.mask()
    for k in range(-4, 8):
        x0 = k * 8
        yel.poly([(x0, 128), (x0 + 4, 128), (x0 + 28, 104), (x0 + 24, 104)])
    ym = yel.arr()
    wear = (blur((nz(c, 10, 3, rng) + 0.5 * np.clip((Y - 116) / 12, 0, 1)) > 0.74, 2) > 0.5).astype(float)
    c.over(HAZ_DULL[0], ym * foot * (1 - wear))
    c.over(HAZ_DULL[1], (1 - ym) * foot * (1 - wear) * 0.9)
    c.over((60, 56, 50), c.mask().rect(0, 103, w, 104).arr())
    streaks(c, rng, 0.4, 8, colour=(0.76, 0.72, 0.66), top=0)
    rust_runs(c, rng, [(rng.uniform(4, 28), 40), (rng.uniform(4, 28), 74)], length=18, k=0.3, width=0.8)
    c.over((112, 106, 96), stretch(nz(c, 8, 2, rng), 0.4, 0.8) * np.clip((Y - 116) / 12, 0, 1) * 0.4)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22441, 'pillar_a')
def pillar_a():
    """Section A pillar (red, faded and chipped)."""
    return _pillar_worn('A', (190, 40, 36), 441)


@tex(22442, 'pillar_b')
def pillar_b():
    """Section B pillar (blue, faded and chipped)."""
    return _pillar_worn('B', (40, 90, 180), 442)


@tex(22443, 'pillar_c')
def pillar_c():
    """Section C pillar (green, faded and chipped)."""
    return _pillar_worn('C', (40, 150, 60), 443)


@tex(22382, 'flower_bed')
def flower_bed():
    """The planters' soil, 64x64, tiles both ways: dry cracked dirt and old bark mulch, the flowers long dead
    (brown-grey stalks and shrivelled heads lying over), clumps of tough grey-green weeds, a crushed cup, a
    cigarette end, a drift of dead leaves."""
    w = h = 64
    rng = R(382)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (54, 44, 34)), (1, (76, 64, 48))], 8, 4))
    cr = np.abs(nz(c, 6, 3, rng) - 0.5) < 0.012
    c.over((40, 32, 26), cr.astype(float) * 0.8)
    mul = speckle(w, h, 0.18, rng).astype(float)
    c.over((104, 86, 64), up(mul, c) * 0.5)
    lr = np.random.default_rng(382)
    def wrap(fn):
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                fn(dx, dy)
    for _ in range(14):                                                      # dead flowers, fallen over
        bx, by = lr.uniform(0, 64), lr.uniform(0, 64)
        a = lr.uniform(0, 2 * math.pi)
        L = lr.uniform(6, 11)
        def draw(dx, dy, bx=bx, by=by, a=a, L=L):
            ex, ey = bx + dx + L * math.cos(a), by + dy + L * math.sin(a)
            c.over((128, 112, 86), c.mask().line([(bx + dx, by + dy), (ex, ey)], 0.7).arr())
            c.over((96, 72, 56), c.mask().circle(ex, ey, 1.7).arr())
            c.over((132, 108, 84), c.mask().circle(ex - 0.4, ey - 0.4, 0.7).arr() * 0.8)
        wrap(draw)
    for _ in range(7):                                                       # weeds
        bx, by = lr.uniform(0, 64), lr.uniform(0, 64)
        n = int(lr.integers(5, 9))
        angs = lr.uniform(0, 2 * math.pi, n)
        lens = lr.uniform(2.5, 5.5, n)
        def draw(dx, dy, bx=bx, by=by, angs=angs, lens=lens):
            m = c.mask()
            for a, L in zip(angs, lens):
                m.line([(bx + dx, by + dy), (bx + dx + L * math.cos(a), by + dy + L * math.sin(a))], 1.2)
            mm = m.arr()
            c.over((0, 0, 0), blur(shift_mask(mm, c.ss // 2, c.ss // 2), 2) * 0.3)
            c.over((96, 112, 76), mm)
            c.over((126, 136, 100), mm * 0.4)
        wrap(draw)
    leaves = c.mask()
    for _ in range(26):
        lx, ly = lr.uniform(0, 64), lr.uniform(0, 64)
        a = lr.uniform(0, math.pi)
        leaves.ellipse(lx - 1.4, ly - 0.7, lx + 1.4, ly + 0.7)
    c.over((110, 90, 62), leaves.arr() * 0.8)
    c.over((150, 146, 134), c.mask().ellipse(40, 18, 46, 21).arr())            # a crushed paper cup
    c.over((120, 60, 50), c.mask().rect(41, 18.6, 45, 19.4).arr() * 0.7)
    c.over((176, 168, 150), c.mask().line([(18, 46), (20.5, 45.2)], 0.5).arr())  # a cigarette end
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


def _guitar_body(c, rng, x, y, colour, kind):
    """A hanging guitar seen from the front, shaded (no outline): neck up to the hook at (x, y)."""
    neck = c.mask().rect(x - 0.9, y + 2, x + 0.9, y + 26).arr()
    c.over((70, 54, 40), neck)
    c.over((40, 34, 30), c.mask().rect(x - 1.4, y, x + 1.4, y + 3).arr())
    if kind == 0:
        bm = c.mask().ellipse(x - 6, y + 25, x + 6, y + 37).ellipse(x - 7.2, y + 32, x + 7.2, y + 47).arr()
    else:
        bm = c.mask().poly([(x - 2, y + 25), (x + 5, y + 27), (x + 7.5, y + 38), (x + 5, y + 47), (x - 6, y + 46),
                            (x - 7, y + 37), (x - 4, y + 32)]).arr()
    lit = relief(bm, 10, 3)
    c.over(col(colour)[None, None, :] * (0.78 + 0.3 * lit)[..., None], bm)
    c.over((0, 0, 0), np.clip(shift_mask(bm, c.ss, c.ss) - bm, 0, 1) * 0.4)
    c.over((44, 40, 38), c.mask().rect(x - 4, y + 38, x + 4, y + 39.4).arr() * bm)
    c.over((150, 146, 138), c.mask().rect(x - 2.4, y + 33, x + 2.4, y + 34).arr() * bm * 0.6)
    c.over((128, 122, 112), stretch(nz(c, 20, 2, rng), 0.5, 0.85) * bm * 0.3)


@tex(22413, 'guitar_wall', kind='sign')
def guitar_wall():
    """The guitar shop's wall, 128x64: a dark slatwall gone dusty, most of the hooks empty now (a hook bent, a
    price tag still on one), two guitars left: a faded sunburst and a dull cream, shaded, dusty; pale patches
    where the others hung."""
    w, h = 128, 64
    rng = R(413)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (34, 30, 32)), (1, (48, 42, 44))], 4, 3))
    for y in range(4, h, 5):
        c.over((18, 14, 16), c.mask().rect(0, y, w, y + 0.8).arr())
        c.over((70, 64, 62), c.mask().rect(0, y + 0.8, w, y + 1.2).arr() * 0.4)
    for i in range(5):
        x = 14 + i * 25
        if i in (1, 3):
            _guitar_body(c, rng, x, 6, (150, 96, 54) if i == 1 else (170, 160, 136), 0 if i == 1 else 1)
            continue
        c.over((52, 48, 48), c.mask().rect(x - 7, 30, x + 7, 54).arr() * 0.35)    # where one hung
        c.over((96, 92, 88), c.mask().line([(x, 5), (x, 9)], 0.7).arr())
        c.over((96, 92, 88), c.mask().line([(x, 9), (x + (2 if i != 4 else 3.5), 10 if i != 4 else 12)], 0.6).arr())
        if i == 2:
            tag = c.mask().poly([(x + 2, 11), (x + 6, 12), (x + 5.4, 15), (x + 1.6, 14)]).arr()
            c.over((150, 142, 120), tag)
            c.over((80, 76, 70), c.mask().line([(x + 2, 11), (x + 1.8, 10)], 0.3).arr())
    _frame_worn(c, rng, (26, 22, 24), 1.0)
    c.over((120, 114, 104), stretch(nz(c, 6, 3, rng), 0.5, 0.85) * 0.25 * np.ones((c.H, c.W)))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


SPARSE_PAL = [(150, 84, 66), (86, 104, 130), (160, 146, 100), (96, 120, 92), (150, 140, 128), (124, 84, 112),
              (80, 80, 86), (170, 130, 90)]


def _boxes_row(c, rng, lr, x0, x1, base_y, occ, hmin, hmax, wmin, wmax, pal, window=False, fade=0.4, tip=0.15):
    """Goods along a shelf from x0 to x1 standing on base_y: faded boxes in runs with gaps, some tipped over or
    fallen flat; window: toy boxes with a dark plastic window."""
    xx = x0 + lr.uniform(0, 3)
    while xx < x1 - 2:
        if lr.random() < occ:
            for _ in range(int(lr.integers(1, 3))):
                bw, bh = lr.uniform(wmin, wmax), lr.uniform(hmin, hmax)
                if xx + bw > x1 - 1:
                    break
                colr = _faded(pal[int(lr.integers(0, len(pal)))], fade + lr.uniform(0, 0.2))
                if lr.random() < tip:                                        # fallen flat
                    bw, bh = min(bh * 1.2, x1 - 1 - xx), min(bw, 3.0)
                    if bw < 2:
                        break
                bm = c.mask().rect(xx, base_y - bh, xx + bw, base_y).arr()
                c.over(colr, bm)
                if window and bh > 5:
                    c.over((40, 40, 44), c.mask().rect(xx + 1, base_y - bh + 2, xx + bw - 1, base_y - bh * 0.35).arr() * 0.8)
                    c.over((130, 134, 138), c.mask().line([(xx + 1.2, base_y - bh + 2.5), (xx + 2.4, base_y - bh + 4)], 0.35).arr() * 0.5)
                else:
                    c.over(tuple(v * 0.72 for v in colr), c.mask().rect(xx, base_y - bh * 0.62, xx + bw, base_y - bh * 0.5).arr())
                c.over(tuple(min(255, v * 1.18) for v in colr), c.mask().rect(xx, base_y - bh, xx + bw, base_y - bh + 0.5).arr() * 0.7)
                c.mul(0.7, c.mask().rect(xx + bw - 0.6, base_y - bh, xx + bw, base_y).arr())
                xx += bw + lr.uniform(0.2, 1.2)
        else:
            xx += lr.uniform(4, 12)


def _shelf_board(c, x0, x1, y, colour=(70, 62, 54), t=1.6):
    c.over(colour, c.mask().rect(x0, y, x1, y + t).arr())
    c.over(tuple(min(255, v * 1.35) for v in colour), c.mask().rect(x0, y, x1, y + 0.5).arr() * 0.7)
    c.over((0, 0, 0), c.mask().rect(x0, y + t, x1, y + t + 1.0).arr() * 0.35)


@tex(22420, 'toy_wall')
def toy_wall():
    """TOY BUNKER's shelving, 64x128 (512 x 1024 units on the shelf faces), seamless across: four shelves of
    window-box toys picked over to a few faded boxes with long gaps, some fallen flat, price strips on the shelf
    edges, dust; the red base cabinet faded and scuffed."""
    w, h = 64, 128
    rng = R(420)
    lr = np.random.default_rng(420)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (84, 80, 74)), (1, (100, 96, 90))], 4, 3))
    for y in range(3, 100, 4):                                               # pegboard holes
        for x in range(2, 64, 4):
            circ(c, (70, 66, 62), x, y, 0.4)
    c.over((54, 50, 46), c.mask().rect(0, 0, w, 6).arr())
    for k, sy in enumerate((28, 50, 72, 94)):
        _boxes_row(c, rng, lr, 1, 63, sy, 0.5, 7, 13, 5, 9, SPARSE_PAL, window=True, fade=0.12)
        _shelf_board(c, 0, w, sy, (150, 132, 70))
        c.over((176, 168, 150), c.mask().rect(6 + 20 * (k % 2), sy + 0.4, 12 + 20 * (k % 2), sy + 1.4).arr() * 0.7)
    cab = c.mask().rect(0, 100, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (124, 58, 50)), (1, (144, 72, 62))], 8, 2), cab)
    wash(c, 0.25 * cab, (140, 130, 124))
    c.mul(0.7, c.mask().rect(31.6, 100, 32.4, h).rect(0, 100, w, 101).arr())
    for hx in (14, 46):
        c.over((120, 114, 100), c.mask().rect(hx - 4, 108, hx + 4, 109.6).arr())
    sc = c.mask()
    for _ in range(10):
        sx, sy = rng.uniform(0, w), rng.uniform(112, 127)
        sc.line([(sx, sy), (sx + rng.uniform(2, 6), sy + rng.uniform(-0.6, 0.6))], 0.4)
    c.over((170, 150, 136), sc.arr() * 0.4)
    c.over((128, 122, 110), stretch(nz(c, 8, 2, rng), 0.5, 0.85) * 0.25 * np.ones((c.H, c.W)))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


TOY_BOX_PAL = [(176, 70, 56), (70, 104, 150), (196, 170, 80), (90, 132, 88), (188, 120, 64), (140, 92, 140),
               (200, 192, 172), (86, 86, 96), (60, 120, 130), (170, 150, 120), (150, 60, 80), (110, 130, 70)]
TOY_BOX_WORDS = ['TURBO', 'MEGA RACER', 'ROBO KIT', 'BLASTER', 'SPEED TRACK', 'ROCKET', 'POWER PACK', 'DELUXE',
                 'SUPER SET', 'ZAP', 'GIANT', 'BUILD IT', 'STUNT', 'COMMAND', 'SPACE', 'DINO', 'RADIO CTRL',
                 'NEW', 'PRO', 'ACTION', 'MONSTER', 'JET', 'FORT', 'DRAGSTER']


def _toy_box(c, rng, x, ybot, bw, bh, colr, word, style, lay, fade):
    """One faded toy box standing on a shelf (x, ybot = its bottom left, final px): packaging with lettering only
    -- the colour field, a contrasting band with the name, AGES and a corner flash as text, maybe a cellophane
    window on an empty moulded tray; sun-bleached toward its top, dust on its lid, scuffs."""
    Y, X = YX(c)
    y0 = ybot - bh
    m = c.mask().rect(x, y0, x + bw, ybot).arr()
    base = col(_faded(colr, fade))
    c.over(tuple(base), m)
    c2 = col(_faded(TOY_BOX_PAL[(TOY_BOX_PAL.index(colr) + 5) % len(TOY_BOX_PAL)], fade + 0.1))
    light = base.mean() > 125
    ink = (74, 64, 58) if light else (214, 206, 186)
    if style == 'window' and bw > 9 and bh > 12:                          # a window on an empty tray
        wx0, wy0, wx1, wy1 = x + 2, y0 + bh * 0.3, x + bw - 2, ybot - 3
        wm = c.mask().rect(wx0, wy0, wx1, wy1).arr()
        c.over((60, 62, 66), wm)
        tray = c.mask().rect(wx0 + 1.2, wy0 + 1.2, wx1 - 1.2, wy1 - 1.2).arr() - c.mask().rect(wx0 + 2.2, wy0 + 2.2, wx1 - 2.2, wy1 - 2.2).arr()
        c.over((96, 98, 100), np.clip(tray, 0, 1) * 0.6)
        c.over((150, 154, 158), c.mask().line([(wx0 + 1, wy1 - 1), (wx0 + (wx1 - wx0) * 0.6, wy0 + 1)], 0.5).arr() * wm * 0.35)
        band = (y0 + 1, y0 + bh * 0.3 - 0.8)
    elif lay == 1:                                                          # a band across the middle
        band = (y0 + bh * 0.36, y0 + bh * 0.36 + max(5.0, bh * 0.32))
        c.over(tuple(c2), c.mask().rect(x, band[0] - 0.6, x + bw, band[1] + 0.6).arr())
    elif lay == 2:                                                          # two-tone, split low
        c.over(tuple(c2), c.mask().rect(x, y0 + bh * 0.62, x + bw, ybot).arr())
        band = (y0 + bh * 0.12, y0 + bh * 0.12 + max(5.0, bh * 0.34))
    else:
        band = (y0 + bh * 0.18, y0 + bh * 0.18 + max(5.0, bh * 0.36))
    bh_px = band[1] - band[0]
    if bh_px >= 3.5 and bw > 7:                                             # the name
        sw = min(fit_sw(word, bw - 3, 1.2), bh_px / 6.0 * 0.9)
        sh = min(bh_px / 6.0, sw * 1.6)
        tm = vtext(c, word, x + bw / 2, band[0] + (bh_px - 6 * sh) / 2, sw, sh, max(0.55, sw * 0.75), spacing=1.2)
        gone = (nz(c, 30, 2, rng) > 0.8).astype(float)
        c.over(ink if lay != 1 else ((74, 64, 58) if c2.mean() > 125 else (214, 206, 186)), tm * m * (1 - gone) * 0.85)
    if bh > 14 and bw > 12:                                                 # small print: AGES / the corner flash
        c.over(ink, c.mask().rect(x + 1.5, ybot - 2.6, x + 1.5 + min(6, bw * 0.3), ybot - 1.9).arr() * 0.6)
        if rng.random() < 0.5:
            fx, fy = x + bw - 3.2, y0 + 3.2
            c.over((206, 190, 96), c.mask().circle(fx, fy, 2.2).arr() * m * 0.7)
            c.over((120, 80, 56), c.mask().rect(fx - 1.4, fy - 0.3, fx + 1.4, fy + 0.3).arr() * m * 0.7)
    if rng.random() < 0.35:                                                 # price sticker
        sx = x + rng.uniform(1, max(1.5, bw - 4))
        c.over((214, 208, 190), c.mask().rect(sx, ybot - 6, sx + 3, ybot - 4.4).arr() * 0.9)
    sun = np.clip((ybot - Y) / max(1.0, bh), 0, 1) * m                      # bleached toward the top
    wash(c, 0.22 * sun, (176, 172, 162))
    c.mul(1.16, c.mask().rect(x, y0, x + bw, y0 + 0.6).arr())                # the lid's edge catching light
    c.over((150, 146, 136), c.mask().rect(x, y0, x + bw, y0 + 1.0).arr() * 0.35)    # dust on it
    c.mul(1.1, c.mask().rect(x, y0, x + 0.5, ybot).arr())
    c.mul(0.74, c.mask().rect(x + bw - 0.6, y0, x + bw, ybot).arr())
    sc = (nz(c, 36, 2, rng) > 0.74) * m
    c.over((186, 180, 166), sc * 0.3)                                       # scuffed corners and edges


@tex(22429, 'toy_box_gondola')
def toy_box_gondola():
    """TOY BUNKER's gondola faces, 128x128 (512 x 512 units, 4 a texel), seamless both ways: four shelves of
    boxed toys picked over by years of looters -- box sizes all different, packaging with lettering only (names
    on bands, AGES, corner flashes as text, cellophane windows over empty trays), faded and bleached toward
    their tops, some lying flat, one leaning, one crushed, a stack of two small ones, long gaps, price strips on
    the shelf lips, dust everywhere."""
    w, h = 128, 128
    rng = R(429)
    lr = np.random.default_rng(429)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (100, 96, 90)), (1, (116, 112, 104))], 6, 3))
    for y in range(4, 128, 8):                                              # the gondola's slotted back panel
        for x in range(3, 128, 8):
            c.over((84, 80, 76), c.mask().rect(x, y, x + 0.8, y + 2.2).arr())
    for sy in (30, 62, 94, 126):
        c.mul(0.8, c.mask().rect(0, sy - 27, w, sy).arr())                  # the shelf's back, in its own shade
        boxes = []
        xx = lr.uniform(0, 6)
        start = xx
        while True:
            r = lr.random()
            if r < 0.09:                                                    # a gap
                xx += lr.uniform(5, 14)
                continue
            if r < 0.18:                                                    # lying flat
                bw, bh = lr.uniform(18, 30), lr.uniform(5, 8)
            else:
                bw, bh = lr.uniform(10, 26), lr.uniform(15, 27)
            room = start + w - 1.0 - xx
            if bw > room:
                if room < 8:
                    break
                bw = room
            boxes.append((xx, bw, bh, int(lr.integers(0, len(TOY_BOX_PAL))), int(lr.integers(0, len(TOY_BOX_WORDS))),
                          'window' if lr.random() < 0.35 else 'plain', int(lr.integers(0, 3)), lr.uniform(0.15, 0.35),
                          int(lr.integers(0, 1 << 30)), lr.random()))
            xx += bw + lr.uniform(0.3, 1.4)
        for (bx, bw, bh, ci, wi, style, lay, fade, seed, extra) in boxes:
            for dx in (0, -w):
                if bx + dx > w or bx + bw + dx < 0:
                    continue
                brng = np.random.default_rng(seed)
                _toy_box(c, brng, bx + dx, sy, bw, bh, TOY_BOX_PAL[ci], TOY_BOX_WORDS[wi], style, lay, fade)
                if extra < 0.12 and bh > 12 and bw < 20:                    # a small box stacked on it
                    _toy_box(c, np.random.default_rng(seed + 1), bx + dx + 1.5, sy - bh, bw - 3, min(9, 26.5 - bh),
                             TOY_BOX_PAL[(ci + 3) % len(TOY_BOX_PAL)], TOY_BOX_WORDS[(wi + 7) % len(TOY_BOX_WORDS)],
                             'plain', 0, fade + 0.05)
                elif 0.12 <= extra < 0.2 and bh > 12:                       # crushed: its top corner caved in
                    dent = c.mask().poly([(bx + dx + bw - 6, sy - bh), (bx + dx + bw, sy - bh), (bx + dx + bw, sy - bh + 6)]).arr()
                    c.over((104, 100, 94), dent)
                    c.mul(0.7, c.mask().line([(bx + dx + bw - 6, sy - bh), (bx + dx + bw, sy - bh + 6)], 0.35).arr())
        t = 2.0                                                             # the shelf board and its price strip
        c.over((150, 146, 138), c.mask().rect(0, sy, w, sy + t).arr())
        c.mul(1.2, c.mask().rect(0, sy, w, sy + 0.5).arr())
        c.over((190, 182, 150), c.mask().rect(0, sy + 0.7, w, sy + 1.6).arr() * 0.45)
        for px in range(6, 128, 22):
            c.over((206, 200, 180), c.mask().rect(px, sy + 0.6, px + 4, sy + 1.7).arr() * 0.8)
        c.mul(0.7, c.mask().rect(0, (sy + t) % h, w, (sy + t) % h + 1.6).arr())   # the shadow under it (wraps)
    c.over((150, 144, 132), stretch(nz(c, 8, 2, rng), 0.5, 0.85) * 0.22 * np.ones((c.H, c.W)))   # dust
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


@tex(22294, 'games_shelf', kind='wall')
def games_shelf():
    """BYTE SHACK's games rack, 64x64 (512 x 384 units), seamless across: two shelves under faded console header
    strips (NINTENDUKE 64, PLAYSTAYSHUN), a few sun-faded game boxes left with long gaps, one console box
    with its colours bleached; dust and dirt."""
    w = h = 64
    rng = R(294)
    lr = np.random.default_rng(294)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (40, 40, 44)), (1, (54, 54, 58))], 4, 3))
    for (y0, text, colr) in ((2, 'NINTENDUKE 64', (170, 70, 60)), (34, 'PLAYSTAYSHUN', (70, 90, 150))):
        sm = c.mask().rect(0, y0, w, y0 + 7).arr()
        c.over(_faded(colr, 0.45), sm)
        _paint_text(c, rng, text, 32, y0 + 1.6, 0.86, 0.68, 0.7, (186, 180, 168), spacing=1.25, flake=0.7)
    _boxes_row(c, rng, lr, 1, 63, 30, 0.45, 9, 12, 6, 7.5, SPARSE_PAL, fade=0.2)
    _shelf_board(c, 0, w, 30, (66, 64, 66))
    _boxes_row(c, rng, lr, 1, 63, 62, 0.38, 9, 12, 6, 7.5, SPARSE_PAL, fade=0.2)
    _shelf_board(c, 0, w, 62, (66, 64, 66), 2.0)
    c.over((120, 116, 108), stretch(nz(c, 6, 2, rng), 0.5, 0.85) * 0.25 * np.ones((c.H, c.W)))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


VHS_PAL = {
    'new': [(150, 84, 66), (86, 104, 130), (170, 150, 100), (96, 124, 92), (156, 146, 132), (128, 88, 116),
            (180, 132, 90), (120, 140, 150), (176, 170, 150), (150, 70, 70), (110, 120, 76), (188, 176, 120)],
    'horror': [(130, 40, 40), (150, 146, 136), (90, 110, 70), (104, 76, 110), (160, 60, 50), (120, 116, 108),
               (176, 168, 140), (70, 90, 96)],
    'action': [(190, 120, 50), (196, 166, 70), (150, 60, 44), (90, 110, 136), (150, 140, 100), (120, 100, 70),
               (170, 150, 120), (80, 96, 80)],
}


def _vhs_shelf(c, rng, lr, sy, x0, x1, cat, fill=0.82, coloured=0.5, board=(156, 148, 132), fade=0.18):
    """One shelf of tapes standing on a board whose top is at sy (final px): mostly spine-out cases (about half
    with coloured spines, the rest black cases with a coloured label), now and then a face-out case or two lying
    flat, a few gaps with a tape leaning into them; lettering only (pale label bands, a title stripe), no
    pictures.  Then the board: a light laminate with a lit front edge and the shadow under it."""
    pal = VHS_PAL[cat]
    c.mul(0.78, c.mask().rect(x0, sy - 11.5, x1, sy).arr())                # the shelf's back, in shade
    xx = x0 + lr.uniform(0, 1.5)
    lean_next = False
    while xx < x1 - 2.2:
        r = lr.random()
        if r > fill:                                                        # a gap where tapes were rented out
            xx += lr.uniform(2.5, 7)
            lean_next = lr.random() < 0.45
            continue
        colr = np.array(_faded(pal[int(lr.integers(0, len(pal)))], fade + lr.uniform(0, 0.2)), float)
        black = lr.random() > coloured
        r2 = lr.random()
        if r2 < 0.08 and xx < x1 - 7:                                       # face-out case
            ch = lr.uniform(9.5, 10.5)
            m = c.mask().rect(xx, sy - ch, xx + 6, sy).arr()
            c.over(tuple(colr), m)
            c.over(tuple(np.minimum(colr * 0.55 + 90, 255)), c.mask().rect(xx + 0.6, sy - ch + 1.2, xx + 5.4, sy - ch + 3).arr())
            for k in range(3):                                              # what is left of the title
                c.over(tuple(colr * 0.5), c.mask().rect(xx + 1.1 + k * 1.4, sy - ch + 1.7, xx + 1.9 + k * 1.4, sy - ch + 2.5).arr() * 0.8)
            c.over((190, 184, 168), c.mask().rect(xx + 0.6, sy - 2.2, xx + 5.4, sy - 1.4).arr() * 0.6)
            c.mul(1.15, c.mask().rect(xx, sy - ch, xx + 0.5, sy).arr())
            c.mul(0.72, c.mask().rect(xx + 5.5, sy - ch, xx + 6, sy).arr())
            xx += 6.4
            lean_next = False
            continue
        if r2 < 0.13 and xx < x1 - 11:                                      # lying flat, one or two
            for k in range(int(lr.integers(1, 3))):
                yb = sy - k * 2.1
                c.over(tuple(colr if not black else (40, 40, 44)), c.mask().rect(xx, yb - 2.0, xx + 10, yb).arr())
                c.over(tuple(np.minimum(colr * 0.6 + 80, 255)), c.mask().rect(xx + 2, yb - 1.4, xx + 7, yb - 0.7).arr() * 0.8)
                c.mul(1.15, c.mask().rect(xx, yb - 2.0, xx + 10, yb - 1.6).arr())
            xx += 10.5
            lean_next = False
            continue
        sw = lr.uniform(1.8, 2.3)
        ch = lr.uniform(9.2, 10.4)
        body = (44, 42, 46) if black else tuple(colr)
        if lean_next:                                                       # leaning into the gap before it
            d = lr.uniform(2.0, 3.2)
            m = c.mask().poly([(xx, sy), (xx + sw, sy), (xx + sw - d, sy - ch), (xx - d, sy - ch)]).arr()
            c.over(body, m)
            c.over(tuple(np.minimum(colr * 0.6 + 80, 255)), m * c.mask().rect(xx - d - 1, sy - ch + 1, xx + sw + 1, sy - ch + 2.4).arr() * 0.8)
            c.mul(0.75, m * c.mask().rect(xx - d - 1, sy - 3, xx + sw + 1, sy).arr())
            xx += sw + 0.15
            lean_next = False
            continue
        m = c.mask().rect(xx, sy - ch, xx + sw, sy).arr()
        c.over(body, m)
        if black:                                                           # black case: a coloured label
            c.over(tuple(colr), c.mask().rect(xx + 0.3, sy - ch + 1.4, xx + sw - 0.3, sy - 2.2).arr() * 0.9)
        c.over(tuple(np.minimum(colr * 0.55 + 100, 255)), c.mask().rect(xx + 0.25, sy - ch + 0.6, xx + sw - 0.25, sy - ch + 1.6).arr() * 0.85)
        c.over(tuple(colr * 0.55 if not black else colr * 0.7), c.mask().rect(xx + sw * 0.4, sy - ch + 2.2, xx + sw * 0.6, sy - 3).arr() * 0.7)
        if lr.random() < 0.3:                                               # the store's rental sticker
            c.over((206, 200, 184), c.mask().rect(xx + 0.3, sy - 2.2, xx + sw - 0.3, sy - 1.2).arr() * 0.8)
        c.mul(1.18, c.mask().rect(xx, sy - ch, xx + 0.45, sy).arr())
        c.mul(0.7, c.mask().rect(xx + sw - 0.4, sy - ch, xx + sw, sy).arr())
        xx += sw + lr.uniform(0.0, 0.25)
    t = 1.8
    c.over(board, c.mask().rect(x0, sy, x1, sy + t).arr())
    c.over(tuple(min(255, v * 1.18) for v in board), c.mask().rect(x0, sy, x1, sy + 0.5).arr() * 0.8)
    c.over((0, 0, 0), c.mask().rect(x0, sy + t, x1, sy + t + 1.4).arr() * 0.3)
    for px in range(int(x0) + 5, int(x1) - 3, 16):                         # price strip tabs on the lip
        c.over((196, 186, 150), c.mask().rect(px, sy + 0.7, px + 3, sy + 1.6).arr() * 0.7)


def _vhs_back(c, rng):
    c.put_rgb(noise_rgb(c, rng, [(0, (66, 64, 62)), (1, (82, 80, 76))], 4, 3))


def _vhs_finish(c, rng):
    c.over((128, 124, 116), stretch(nz(c, 6, 2, rng), 0.5, 0.85) * 0.2 * np.ones((c.H, c.W)))   # dust
    _dirt_soft(c, rng, 0.18, 4)


def _vhs_header(c, rng, text, y0, y1, board, ink, gone, ghost):
    hm = c.mask().rect(0, y0, c.w, y1).arr()
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.9 for v in board)), (1, board)], 8, 2), hm)
    wash(c, 0.28 * hm, (140, 132, 124))
    sh = (y1 - y0 - 4) / 6.0
    L = vletters(c, text, 32, y0 + 2, min(1.6, fit_sw(text, 56, 1.2)), sh, max(1.0, sh * 0.9), 1.2)
    fl = (nz(c, 28, 3, rng) > 0.7).astype(float)
    for i, (m, b) in enumerate(L):
        if m is None:
            continue
        if i in gone:
            _ghost(c, m, 0.2, ghost)
            continue
        c.over(ink, m * (1 - fl) * 0.9)
    c.mul(0.7, c.mask().rect(0, y1 - 0.6, c.w, y1).arr())


@tex(22361, 'vhs_wall_new')
def vhs_wall_new():
    """VIDEO VAULT's NEW RELEASES wall, 64x128, seamless across: the header board's paint faded and flaking (the
    second E gone), seven light laminate shelves still mostly stocked, spine-out tapes (about half with
    coloured spines, the rest black cases with coloured labels), a face-out case or two, a few lying flat, a
    few gaps; lettering only, dust."""
    w, h = 64, 128
    rng = R(361)
    lr = np.random.default_rng(361)
    c = Canvas(w, h)
    _vhs_back(c, rng)
    _vhs_header(c, rng, 'NEW RELEASES', 2, 15, (132, 66, 54), (184, 164, 106), (5,), (150, 80, 66))
    for sy in (30, 46, 62, 78, 94, 110, 126):
        _vhs_shelf(c, rng, lr, sy, 0, 64, 'new', fill=0.87)
    _vhs_finish(c, rng)
    return c.result()


def _vhs_cat_wall(seed, cat, label, board, ink, gone, ghost):
    """VIDEO VAULT's category walls, 64x128, seamless across: the board (6-22), six shelves, the plinth."""
    w, h = 64, 128
    rng = R(seed)
    lr = np.random.default_rng(seed)
    c = Canvas(w, h)
    _vhs_back(c, rng)
    c.over((50, 48, 46), c.mask().rect(0, 5, w, 23).arr())
    _vhs_header(c, rng, label, 6.5, 21.5, board, ink, gone, ghost)
    for r in range(6):
        _vhs_shelf(c, rng, lr, 36 + r * 16, 0, 64, cat, fill=0.86)
    pl = c.mask().rect(0, 119, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 88, 82)), (1, (108, 104, 98))], 8, 2), pl)
    c.mul(1.2, c.mask().rect(0, 119, w, 119.6).arr())
    c.over((96, 94, 92), c.mask().rect(0, 22, 0.8, 119).arr())             # the upright between bays
    _vhs_finish(c, rng)
    return c.result()


@tex(22362, 'vhs_wall_horror')
def vhs_wall_horror():
    """VIDEO VAULT wall: the HORROR board (faded red letters on black, the second R gone) over six shelves of
    tapes in black cases and faded reds, greys and bone; lettering only."""
    return _vhs_cat_wall(362, 'horror', 'HORROR', (40, 38, 40), (150, 52, 46), (4,), (70, 48, 46))


@tex(22363, 'vhs_wall_action')
def vhs_wall_action():
    """VIDEO VAULT wall: the ACTION board (dark letters on sun-faded orange, the T peeled) over six shelves of
    tapes in faded oranges, yellows, reds and steel; lettering only."""
    return _vhs_cat_wall(363, 'action', 'ACTION', (176, 116, 62), (46, 42, 40), (2,), (150, 104, 60))


@tex(22364, 'vhs_rack')
def vhs_rack():
    """A free-standing VHS rack's face, 64x64 (512 x 512 units, bottom-aligned), seamless across: four light
    shelves still mostly stocked with spine-out tapes (about half coloured spines), a face-out case, a few gaps;
    dust."""
    w = h = 64
    rng = R(364)
    lr = np.random.default_rng(364)
    c = Canvas(w, h)
    _vhs_back(c, rng)
    for sy in (14, 30, 46, 62):
        _vhs_shelf(c, rng, lr, sy, 0, 64, 'new', fill=0.84)
    _vhs_finish(c, rng)
    return c.result()


# =====================================================================================
# Posters 22314-22316, floor and wall marks 22118 / 22451 / 22463, dead displays 22353 / 22426 / 22450,
# the newspaper box 22227
# =====================================================================================

def _poster_age(c, rng, m=None, sun=0.3, border=True):
    """A poster's years on the wall: bleached, desaturated, the border yellowed, water stains, rain runs, tape."""
    w, h = c.w, c.h
    desat(c, 0.35)
    wash(c, sun * (0.6 + 0.6 * nz(c, 4, 3, rng)), (150, 148, 150))
    if border:
        bm = np.clip(1 - c.mask().rect(2, 2, w - 2, h - 2).arr(), 0, 1)
        c.over(noise_rgb(c, rng, [(0, (164, 154, 126)), (1, (184, 174, 146))], 10, 2), bm)
    stains(c, rng, 0.3, 3, bloom=(150, 136, 104), tide=(110, 92, 62))
    streaks(c, rng, 0.3, 20, colour=(0.72, 0.68, 0.6), top=0)


@tex(22314, 'poster_exterminator2', kind='sign')
def poster_exterminator2():
    """EXTERMINATOR 2 film poster, 64x96: WE'LL BE BACK... over a dark red field; the middle of the poster,
    where the picture was, torn away to the grey backing paper and glue marks with a water stain bleeding
    over it, only a few dull chrome scraps left at the tear; the title faded at the foot; tape, yellowed edge."""
    w, h = 64, 96
    rng = R(314)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (40, 18, 20)), (0.5, (70, 26, 26)), (1, (30, 14, 16))]))
    Y, X = YX(c)
    c.over((120, 120, 126), stretch(nz(c, 6, 3, rng), 0.45, 0.8) * c.mask().ellipse(12, 22, 52, 66).arr() * 0.5)
    _paint_text(c, rng, "WE'LL BE BACK...", 32, 5, 0.8, 0.85, 0.75, (176, 170, 160), spacing=1.3, flake=0.8)
    _paint_text(c, rng, 'EXTERMINATOR', 32, 72, 0.97, 1.3, 1.1, (168, 168, 172), spacing=1.15, flake=0.78)
    _paint_text(c, rng, '2', 32, 80, 2.2, 1.9, 2.2, (150, 46, 40), flake=0.8)
    tear = ragged(c, c.mask().poly([(12, 22), (30, 17), (52, 24), (54, 44), (46, 60), (24, 63), (10, 50)]).arr(), rng, 3, 0.7)
    c.over(noise_rgb(c, rng, [(0, (118, 114, 104)), (1, (140, 134, 122))], 10, 3), tear)
    glue = (nz(c, 12, 3, rng) > 0.62).astype(float) * tear
    c.over((96, 90, 78), glue * 0.6)
    c.over((176, 170, 156), edge_of(tear, c, 0.7) * 0.7)
    scraps = (nz(c, 20, 2, rng) > 0.7).astype(float) * np.clip(dilate(tear, 3) - tear, 0, 1)
    c.over((128, 128, 134), scraps * 0.5)
    stains(c, rng, 0.45, 3, bloom=(140, 124, 96), tide=(96, 76, 54), m=np.clip(dilate(tear, 10), 0, 1))
    _poster_age(c, rng)
    _tape(c, 5, 3, -0.5, 8, 3, 0.5)
    _tape(c, 59, 3, 0.5, 8, 3, 0.5)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22315, 'poster_alienz', kind='sign')
def poster_alienz():
    """ALIENZ film poster, 64x96: a dark leathery egg on black (no light rays), the title in thin cold letters,
    IN THE MALL NO ONE CAN HEAR YOU SHOP; faded to greys and a dull green, yellowed edge, a crease, tape."""
    w, h = 64, 96
    rng = R(315)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (20, 24, 22)), (1, (14, 16, 16))]))
    Y, X = YX(c)
    egg = c.mask().ellipse(20, 40, 44, 70).arr()
    lit = relief(egg, 14, 3)
    tex_ = 0.8 + 0.3 * nz(c, 18, 3, rng)
    c.over(col((84, 94, 70))[None, None, :] * ((0.6 + 0.35 * lit) * tex_)[..., None], egg)
    c.over((30, 30, 26), c.mask().line([(28, 41.5), (32, 44), (36, 41.5)], 0.6).arr() * egg)
    c.over((0, 0, 0), blur(c.mask().ellipse(18, 68, 46, 73).arr(), 3) * 0.5)
    _paint_text(c, rng, 'ALIENZ', 32, 8, 1.9, 2.0, 1.0, (170, 186, 172), spacing=1.4, flake=0.8)
    for (y, txt) in ((76, 'IN THE MALL'), (82.5, 'NO ONE CAN HEAR'), (89, 'YOU SHOP')):
        _paint_text(c, rng, txt, 32, y, 0.74, 0.78, 0.6, (160, 164, 156), spacing=1.3, flake=0.82)
    c.mul(1 - 0.12 * np.exp(-((X - 31) / 0.8) ** 2))
    c.mul(1 + 0.06 * np.exp(-((X - 32.4) / 0.8) ** 2))
    _poster_age(c, rng, sun=0.32)
    _tape(c, 5, 3, -0.5, 8, 3, 0.5)
    _tape(c, 59, 93, -0.5, 8, 3, 0.5)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22316, 'poster_they_live', kind='sign')
def poster_they_live():
    """THEY LIVE AGAIN film poster, 64x96: plain solid lettering on a plain sun-faded grey backdrop: THEY LIVE...
    in faded red, OBEY and BUY in heavy black block letters, AGAIN at the foot; yellowed, torn at a corner,
    tape, rain runs."""
    w, h = 64, 96
    rng = R(316)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (176, 176, 170)), (1, (160, 158, 150))]))
    red = (150, 44, 40)
    _paint_text(c, rng, 'THEY', 32, 5, 2.4, 2.4, 2.6, red, spacing=1.2, flake=0.8)
    _paint_text(c, rng, 'LIVE...', 32, 22, 1.2, 1.3, 1.3, (60, 58, 58), spacing=1.3, flake=0.8)
    _paint_text(c, rng, 'OBEY', 32, 36, 2.25, 2.6, 3.0, (34, 32, 32), spacing=1.15, flake=0.82)
    _paint_text(c, rng, 'BUY', 32, 55, 2.25, 2.0, 3.0, (34, 32, 32), spacing=1.2, flake=0.82)
    _paint_text(c, rng, 'AGAIN', 32, 78, 1.95, 2.1, 2.2, red, spacing=1.2, flake=0.8)
    _poster_age(c, rng, sun=0.25)
    _tape(c, 5, 3, -0.5, 8, 3, 0.5)
    _tape(c, 59, 3, 0.5, 8, 3, 0.5)
    _dirt_soft(c, rng, 0.2, 4)
    out = c.result()
    Yf, Xf = np.mgrid[0:h, 0:w]
    out[..., 3] = np.where((Xf + (95 - Yf)) < 9 + (Xf % 3), 0, out[..., 3])      # the bottom left corner torn off
    return out


@tex(22118, 'puddle', kind='sprite')
def puddle():
    """A puddle on the floor, 64x32 sprite: dark still water with soft irregular edges, a faint dull reflection of
    the light above (no shine streak), grit and a dead leaf in it, a damp darker rim."""
    w, h = 64, 32
    rng = R(118)
    c = Canvas(w, h)
    Y, X = YX(c)
    d = np.sqrt(((X - 32) / 28) ** 2 + ((Y - 16) / 12) ** 2) + 0.35 * (nz(c, 5, 3, rng) - 0.5)
    rim = (d < 1.0).astype(float)
    water = (d < 0.82).astype(float)
    c.over((36, 34, 32), rim * 0.8)
    c.over(noise_rgb(c, rng, [(0, (30, 34, 38)), (1, (44, 48, 52))], 6, 2), water)
    refl = np.exp(-(((X - 26) / 10) ** 2 + ((Y - 12) / 4) ** 2))
    c.over((84, 88, 92), refl * water * 0.45)
    c.over((80, 70, 54), c.mask().ellipse(40, 17, 44, 19).arr() * water * 0.8)
    c.over((70, 66, 60), speckle(c.W, c.H, 0.01, rng).astype(float) * water * 0.6)
    c.a = c.a * rim
    return hard_alpha(c.result())


@tex(22451, 'oil_stain', kind='sprite')
def oil_stain():
    """An old oil stain on the garage floor, 64x64 sprite: a dark blot soaked into the concrete, its edge soft
    and irregular, a lighter dried ring, drips and smaller spots around it."""
    w = h = 64
    rng = R(451)
    c = Canvas(w, h)
    Y, X = YX(c)
    d = np.sqrt(((X - 32) / 20) ** 2 + ((Y - 33) / 16) ** 2) + 0.5 * (nz(c, 4, 3, rng) - 0.5)
    for (sx, sy, r) in ((12, 14, 2.5), (52, 50, 2.0), (50, 16, 1.5), (16, 52, 1.8), (44, 8, 1.2)):
        d = np.minimum(d, np.sqrt((X - sx) ** 2 + (Y - sy) ** 2) / r + 0.3 * (nz(c, 16, 2, rng) - 0.5))
    k = np.clip((1.0 - d) / 0.45, 0, 1)
    dots = (speckle(c.W, c.H, 0.004, rng)).astype(float) * (d < 1.6)
    m = np.clip(k + blur(dots, 2) * 2, 0, 1)
    c.put_rgb(ramp(np.clip(d / 1.1, 0, 1), [(0, (28, 28, 30)), (0.45, (40, 39, 38)), (0.68, (58, 56, 52)), (1, (74, 72, 68))]))
    c.mul(0.84 + 0.32 * nz(c, 10, 2, rng))
    c.mul(0.94 + 0.12 * nz(c, 30, 2, rng))
    c.over((70, 66, 58), np.clip(1 - np.abs(d - 0.8) * 8, 0, 1) * 0.4)
    out = c.result()
    s = c.ss
    mf = m.reshape(h, s, w, s).mean((1, 3))
    lr = np.random.default_rng(451)
    out[..., 3] = np.where(mf > 0.35 + 0.3 * lr.random((h, w)), 255, 0)
    return out


@tex(22463, 'graffiti_they_live', kind='sprite')
def graffiti_they_live():
    """THEY LIVE / WE SLEEP sprayed on the wall, 64x64 sprite: black spray paint in two quick lines, the strokes
    soft-edged with overspray mist round them and drips running down; faded; no outline, no eye."""
    w = h = 64
    rng = R(463)
    c = Canvas(w, h)
    Y, X = YX(c)
    t1 = vletters(c, 'THEY LIVE', 32, 12, 1.42, 2.2, 1.9, 1.25, jitter=0.12, seed=3)
    t2 = vletters(c, 'WE SLEEP', 33, 34, 1.5, 2.3, 1.9, 1.25, jitter=0.12, seed=4)
    paint = blank_mask(c)
    lr = np.random.default_rng(463)
    for L, tilt in ((t1, -4), (t2, 3)):
        for m, b in L:
            if m is not None:
                paint = np.maximum(paint, m)
    paint = rot_mask(c, paint, 32, 30, -2)
    drips = c.mask()
    for _ in range(9):
        dx = lr.uniform(10, 54)
        dy = 24 if lr.random() < 0.5 else 47
        if paint[int(min(c.H - 1, (dy - 1) * c.ss)), int(dx * c.ss)] < 0.2:
            dy -= 2
        drips.line([(dx, dy), (dx + lr.uniform(-0.3, 0.3), dy + lr.uniform(3, 10))], 0.5)
    paint = np.maximum(paint, drips.arr())
    tone = col((60, 58, 62))                       # black spray paint, faded to a dark grey (luma > 48: no ink line)
    c.put_rgb(tone)
    c.mul(1.4 - 0.4 * blur(paint, 3))              # thinner and lighter toward the strokes' edges and the mist
    c.mul(0.82 + 0.36 * nz(c, 3, 2, rng))          # sun and rain faded it unevenly
    c.mul(0.94 + 0.12 * nz(c, 30, 2, rng))
    out = c.result()
    s = c.ss
    pf = paint.reshape(h, s, w, s).mean((1, 3))
    mf = blur(paint, 6).reshape(h, s, w, s).mean((1, 3))
    a = (pf > 0.4) | ((lr.random((h, w)) < np.clip(mf * 0.7, 0, 0.3)) & (pf <= 0.4))
    out[..., 3] = np.where(a, 255, 0)
    return out


# =====================================================================================
# Dead props: 22353 carbonite slab, 22426 POWER LACES case, 22450 pay station, 22227 newspaper box;
# the cold food-court kitchen 22431 / 22433 / 22432 / 22434
# =====================================================================================

def _steel(c, rng, m, lo=(70, 72, 74), hi=(98, 100, 102), brush=True):
    rgb = noise_rgb(c, rng, [(0, lo), (1, hi)], 6, 3, cy=40 if brush else None)
    c.over(rgb, m)


def _grease(c, rng, m, k=0.4):
    """Old grease and grime: dark brown drips and smears."""
    Y, X = YX(c)
    c.over((44, 36, 28), stretch(nz(c, 16, 3, rng, cy=4), 0.5, 0.85) * m * k)
    rust_runs(c, rng, [(rng.uniform(4, c.w - 4), rng.uniform(0, c.h * 0.5)) for _ in range(max(3, c.w // 12))],
              length=c.h * 0.3, k=k * 0.8, width=0.6, colour=(52, 42, 30), m=m)


@tex(22353, 'carbonite_slab', kind='sprite')
def carbonite_slab():
    """The carbonite-slab replica in the collectibles shop, 64x128 sprite: its dark steel frame, the side panels'
    indicator lights long dead (dull dark lenses), a grey dust sheet thrown over the top two thirds and sagging
    off one corner, the rippled grey-blue slab showing below; dust, a crack in the resin."""
    w, h = 64, 128
    rng = R(353)
    c = Canvas(w, h)
    Y, X = YX(c)
    body = c.mask().rect(3, 1, 61, 127).arr()
    _steel(c, rng, body, (46, 48, 54), (66, 68, 74))
    slab = c.mask().rect(11, 9, 53, 119).arr()
    rip = 0.55 + 0.25 * nz(c, 6, 3, rng) + 0.2 * np.sin(Y * 0.9 + 3 * nz(c, 4, 2, rng))
    c.over(col((92, 100, 112))[None, None, :] * rip[..., None], slab)
    c.over((140, 146, 150), c.mask().line([(30, 104), (34, 110), (31, 116)], 0.35).arr() * slab * 0.6)
    for side in (5, 55):
        for k in range(5):
            c.over((20, 22, 26), c.mask().rect(side - 0.5, 40 + k * 7 - 0.5, side + 4.5, 40 + k * 7 + 3.5).arr())
            c.over((48, 36, 34) if k % 2 == 0 else (34, 44, 36), c.mask().rect(side, 40 + k * 7, side + 4, 40 + k * 7 + 3).arr())
            c.over((90, 88, 86), c.mask().rect(side + 0.4, 40 + k * 7 + 0.3, side + 1.4, 40 + k * 7 + 0.9).arr() * 0.5)
        c.over((84, 86, 92), c.mask().rect(side, 82, side + 4, 98).arr())
        for k in range(4):
            c.over((40, 44, 54), c.mask().rect(side, 84 + k * 4, side + 4, 85 + k * 4).arr())
    sheet = c.mask().poly([(2, 0), (62, 0), (62, 58), (56, 70), (44, 80), (30, 76), (16, 86), (8, 78), (2, 84)]).arr()
    sheet = ragged(c, sheet, rng, 1, 0.5, 30)
    folds = 0.75 + 0.3 * np.sin(X * 0.55 + 4 * nz(c, 3, 2, rng)) * np.clip(Y / 40, 0.2, 1) + 0.15 * nz(c, 10, 2, rng)
    c.over((0, 0, 0), blur(shift_mask(sheet, 0, 2 * c.ss), 3) * (1 - sheet) * 0.5)
    c.over(col((138, 134, 126))[None, None, :] * folds[..., None], sheet)
    c.over((112, 104, 90), stretch(nz(c, 6, 3, rng), 0.5, 0.85) * sheet * 0.35)
    c.over((120, 114, 104), stretch(nz(c, 10, 2, rng), 0.45, 0.85) * body * (1 - sheet) * 0.3)
    c.a = c.a * body
    return hard_alpha(c.result())


@tex(22426, 'power_laces', kind='sprite')
def power_laces():
    """POWER LACES 2015 in its display case, 64x96 sprite: a dusty glass box (one pane cracked) on a black plinth,
    the self-lacing high-top inside gone grey with dust, its lights dead; the plinth's lettering unlit, dull grey
    on black; dust thick on the top and the plinth."""
    w, h = 64, 96
    rng = R(426)
    c = Canvas(w, h)
    Y, X = YX(c)
    case = c.mask().rect(10, 18, 54, 58).arr()
    c.over((44, 46, 48), case)
    shoe = c.mask().poly([(18, 50), (19, 36), (24, 30), (34, 29), (36, 38), (46, 44), (47, 50)]).arr()
    lit = relief(shoe, 8, 3)
    c.over(col((120, 120, 118))[None, None, :] * (0.75 + 0.35 * lit)[..., None], shoe)
    c.over((86, 88, 92), c.mask().rect(18, 48, 47, 51).arr())
    c.over((70, 72, 74), c.mask().line([(26, 33), (35, 39)], 0.6).arr() * 0.7)
    c.over((60, 70, 76), c.mask().rect(20, 46, 44, 47).arr() * 0.8)                   # the dead light strip
    c.over((120, 122, 122), case * 0.18)
    c.over((170, 172, 172), np.exp(-(((X - 10) - (Y - 18) * 0.7 - 12) / 3.0) ** 2) * case * 0.25)
    c.over((150, 146, 136), stretch(nz(c, 8, 2, rng), 0.45, 0.85) * case * 0.3)
    _crack_star(c, rng, 46, 26, 9, 0.5)
    c.over((150, 150, 148), c.mask().rect(10, 18, 54, 19).rect(10, 18, 11, 58).rect(53, 18, 54, 58).arr() * 0.6)
    c.over((130, 124, 112), c.mask().rect(10, 17, 54, 18.5).arr())
    plinth = c.mask().rect(12, 58, 52, 95).arr()
    c.over(noise_rgb(c, rng, [(0, (26, 26, 28)), (1, (36, 36, 38))], 8, 2), plinth)
    c.over((60, 58, 56), c.mask().rect(12, 58, 52, 59).arr())
    _paint_text(c, rng, 'POWER', 32, 64, 0.95, 0.95, 0.8, (78, 84, 88), spacing=1.4, flake=0.85)
    _paint_text(c, rng, 'LACES', 32, 71, 0.95, 0.95, 0.8, (78, 84, 88), spacing=1.4, flake=0.85)
    _paint_text(c, rng, '2015', 32, 82, 0.95, 0.9, 0.8, (70, 72, 74), spacing=1.4, flake=0.85)
    c.over((110, 104, 94), stretch(nz(c, 10, 2, rng), 0.4, 0.85) * plinth * np.clip((Y - 80) / 14, 0, 1) * 0.4)
    m = np.maximum(c.mask().rect(10, 17, 54, 58).arr(), plinth)
    c.a = c.a * m
    return hard_alpha(c.result())


@tex(22450, 'pay_station', kind='sprite')
def pay_station():
    """The garage pay station, 32x64 sprite: a yellow kiosk faded to a dull ochre and chipped to grey primer and
    rust, PAY HERE flaking on its head, the display dead and dark, the keypad worn grey, rust at the foot."""
    w, h = 32, 64
    rng = R(450)
    c = Canvas(w, h)
    Y, X = YX(c)
    body = c.mask().rect(4, 3, 28, 58).arr()
    c.over(noise_rgb(c, rng, [(0, (130, 112, 56)), (1, (150, 130, 70))], 6, 3), body)
    c.mul(0.75, c.mask().rect(26.5, 3, 28, 58).arr())
    c.mul(1.12, c.mask().rect(4, 3, 5.2, 58).arr())
    head = c.mask().rect(5, 4, 27, 12).arr()
    c.over((40, 38, 36), head)
    _paint_text(c, rng, 'PAY', 16, 5, 0.85, 0.5, 0.6, (160, 150, 120), spacing=1.3, flake=0.75)
    _paint_text(c, rng, 'HERE', 16, 8.5, 0.85, 0.5, 0.6, (160, 150, 120), spacing=1.3, flake=0.75)
    disp = c.mask().rect(9, 15, 23, 20).arr()
    c.over((28, 32, 30), disp)
    c.over((70, 76, 74), c.mask().line([(10, 19.5), (14, 15.5)], 0.6).arr() * disp * 0.4)
    for r in range(4):
        for k in range(3):
            bx, by = 10 + k * 4.5, 24 + r * 4
            c.over((86, 84, 80), c.mask().rect(bx, by, bx + 3, by + 2.6).arr())
            c.over((120, 118, 112), c.mask().rect(bx, by, bx + 3, by + 0.6).arr() * 0.5)
    c.over((30, 28, 26), c.mask().rect(10, 42, 22, 43.5).arr())
    c.over((30, 28, 26), c.mask().rect(11, 47, 21, 50).arr())
    chip = (nz(c, 14, 3, rng) > 0.7).astype(float) * body * (1 - head)
    c.over((110, 104, 96), chip)
    c.over((92, 62, 42), np.clip(dilate(chip, 1) - chip, 0, 1) * body * 0.6)
    base = c.mask().rect(3, 57, 29, 64).arr()
    c.over((44, 42, 40), base)
    rust_runs(c, rng, [(8, 52), (22, 50), (14, 56)], length=8, k=0.5, width=0.7, m=np.maximum(body, base))
    _sign_wear(c, rng, 0.12, (140, 132, 110), 0.35, 0.2)
    c.a = c.a * np.maximum(body, base)
    return hard_alpha(c.result())


@tex(22227, 'newspaper_box', kind='sprite')
def newspaper_box():
    """A street newspaper box, 32x64 sprite: the blue paint sun-faded to a chalky grey-blue and rusting through
    at the edges and the coin mechanism, DAILY NUKE flaking off its head, the window clouded with dirt over a
    yellowed paper, rust streaks, a rusty post."""
    w, h = 32, 64
    rng = R(227)
    c = Canvas(w, h)
    Y, X = YX(c)
    body = c.mask().rect(2, 3, 30, 46).arr()
    c.over(noise_rgb(c, rng, [(0, (70, 84, 108)), (1, (86, 100, 122))], 6, 3), body)
    wash(c, 0.3 * body, (140, 144, 150))
    head = c.mask().rect(3, 4, 29, 14).arr()
    _paint_text(c, rng, 'DAILY', 16, 5, 1.05, 0.62, 0.85, (172, 150, 96), spacing=1.25, flake=0.68)
    _paint_text(c, rng, 'NUKE', 16, 9.5, 1.15, 0.62, 0.95, (172, 150, 96), spacing=1.25, flake=0.68)
    win = c.mask().rect(5, 17, 24, 33).arr()
    c.over((60, 62, 62), win)
    c.over((150, 140, 110), c.mask().rect(7, 19, 22, 31).arr() * 0.7)
    for k in range(4):
        c.over((90, 84, 72), c.mask().rect(8, 21 + k * 2.5, 20 - (k % 2) * 4, 21.6 + k * 2.5).arr() * 0.6)
    c.over((120, 118, 112), (0.2 + 0.25 * nz(c, 6, 2, rng)) * win)
    c.over((54, 56, 60), c.mask().rect(25, 18, 28, 26).arr())
    c.over((30, 30, 30), c.mask().rect(26, 19, 27, 23).arr())
    c.over((40, 44, 52), c.mask().rect(4, 36, 28, 37).arr())
    edge = np.clip(1 - np.minimum(np.minimum(X - 2, 30 - X), np.minimum(Y - 3, 46 - Y)) / 2.5, 0, 1)
    rust = ((nz(c, 16, 3, rng) * (0.65 + 0.6 * edge)) > 0.72).astype(float) * body
    c.over((106, 66, 42), rust)
    rust_runs(c, rng, [(26.5, 26), (8, 44), (20, 44), (4, 14)], length=10, k=0.45, width=0.7, m=body)
    post = c.mask().rect(13, 46, 19, 64).arr()
    c.over(noise_rgb(c, rng, [(0, (70, 54, 42)), (1, (94, 70, 50))], 6, 2), post)
    c.over((50, 48, 46), c.mask().rect(8, 61, 24, 64).arr())
    _sign_wear(c, rng, 0.08, (140, 140, 140), 0.35, 0.2)
    m = np.maximum(np.maximum(body, post), c.mask().rect(8, 61, 24, 64).arr())
    c.a = c.a * m
    return hard_alpha(c.result())


@tex(22431, 'pizza_oven', kind='sprite')
def pizza_oven():
    """PIZZA PALACE's brick oven, 64x48 sprite, cold for years: the dome's bricks dull and dusty, soot licking up
    from the black mouth, a heap of grey ash and a charred scrap inside, the steel stand rusted, the peel
    still leaning against it."""
    w, h = 64, 48
    rng = R(431)
    c = Canvas(w, h)
    Y, X = YX(c)
    dome = c.mask().ellipse(6, 2, 58, 58).arr() * (Y < 34)
    brick = noise_rgb(c, rng, [(0, (102, 64, 50)), (1, (126, 82, 64))], 10, 3)
    row = ((Y // 3) % 2)
    mortar = (np.abs(((Y % 3) - 0.2)) < 0.35) | (np.abs(((X + row * 3) % 6) - 0.2) < 0.35)
    brick = brick * np.where(mortar, 0.62, 1.0)[..., None]
    c.over(brick, dome)
    c.mul(0.7 + 0.35 * relief(dome, 20, 2), dome)
    mouth = c.mask().ellipse(20, 15, 44, 44).arr() * (Y < 32)
    c.over((0, 0, 0), blur(np.clip(dilate(mouth, 6) - mouth, 0, 1) * (Y < 28), 4) * dome * 0.6)
    c.over((22, 20, 20), mouth)
    c.over((104, 100, 96), c.mask().ellipse(23, 26, 41, 34).arr() * mouth)
    c.over((128, 124, 118), stretch(nz(c, 24, 2, rng), 0.5, 0.85) * c.mask().ellipse(23, 26, 41, 34).arr() * mouth * 0.6)
    c.over((40, 30, 24), c.mask().ellipse(30, 27, 35, 29).arr() * mouth)
    c.over((90, 86, 80), c.mask().rect(4, 32, 60, 35).arr())
    c.over((116, 112, 104), c.mask().rect(4, 32, 60, 32.6).arr() * 0.6)
    legs = c.mask().rect(7, 35, 9, 48).rect(55, 35, 57, 48).rect(7, 42, 57, 43.2).arr()
    c.over((78, 62, 50), legs)
    rust_runs(c, rng, [(8, 36), (56, 36)], length=10, k=0.5, width=0.7, m=legs)
    peel = c.mask().line([(52, 47), (61, 12)], 0.9).arr()
    c.over((96, 78, 56), peel)
    pb = c.mask().poly([(58, 46), (64, 46), (64, 38), (58, 38)]).arr()
    c.over((112, 112, 110), pb)
    c.over((120, 112, 100), stretch(nz(c, 8, 2, rng), 0.45, 0.85) * dome * np.clip(1 - Y / 20, 0, 1) * 0.4)
    m = np.maximum(np.maximum(np.maximum(dome, c.mask().rect(4, 32, 60, 35).arr()), legs), np.maximum(peel, pb))
    c.a = c.a * m
    return hard_alpha(c.result())


@tex(22433, 'burger_grill', kind='sprite')
def burger_grill():
    """The burger counter's line, 128x40 sprite, cold: the fryer's baskets hanging empty over black congealed
    oil, the flat-top grill dull grey-black and crusted with old grease, a forgotten spatula, the steel cabinets
    below streaked with grease drips and dust, their knobs gone grey."""
    w, h = 128, 40
    rng = R(433)
    c = Canvas(w, h)
    Y, X = YX(c)
    top = c.mask().rect(1, 14, 127, 22).arr()
    _steel(c, rng, top, (78, 80, 80), (100, 100, 100))
    grill = c.mask().rect(40, 15, 94, 20).arr()
    c.over(noise_rgb(c, rng, [(0, (30, 28, 26)), (1, (50, 46, 42))], 16, 2), grill)
    c.over((70, 60, 46), stretch(nz(c, 24, 2, rng), 0.55, 0.85) * grill * 0.6)
    c.over((120, 118, 114), c.mask().rect(60, 15.5, 72, 16.6).arr())
    c.over((50, 40, 30), c.mask().rect(71, 15.5, 76, 17).arr())
    fry = c.mask().rect(4, 15, 36, 20).arr()
    c.over((20, 18, 16), fry)
    for bx in (6, 20):
        bk = c.mask().rect(bx, 2, bx + 12, 10).arr()
        c.over((70, 70, 70), bk * 0.9)
        for k in range(4):
            c.over((40, 40, 40), c.mask().rect(bx + 1, 3 + k * 2, bx + 11, 3.6 + k * 2).arr())
        c.over((60, 58, 56), c.mask().line([(bx + 6, 10), (bx + 6, 15)], 0.6).arr())
    hood = c.mask().rect(98, 6, 126, 14).arr()
    _steel(c, rng, hood, (70, 72, 72), (92, 92, 92))
    cab = c.mask().rect(1, 22, 127, 39).arr()
    _steel(c, rng, cab, (70, 72, 74), (92, 94, 96))
    for dx in (32, 64, 96):
        c.mul(0.6, c.mask().rect(dx, 22, dx + 0.6, 39).arr())
    for kx in (10, 22, 46, 58, 82, 94, 110):
        circ(c, (60, 60, 60), kx, 26, 1.4)
    _grease(c, rng, np.maximum(top, cab), 0.45)
    c.over((120, 114, 104), stretch(nz(c, 10, 2, rng), 0.45, 0.85) * np.maximum(top, cab) * 0.25)
    c.over((24, 22, 22), c.mask().rect(1, 38, 127, 40).arr())
    m = np.maximum(np.maximum(top, cab), np.maximum(hood, c.mask().rect(6, 2, 32, 15).arr()))
    c.a = c.a * np.maximum(m, c.mask().rect(1, 38, 127, 40).arr())
    return hard_alpha(c.result())


@tex(22432, 'taco_line', kind='sprite')
def taco_line():
    """TACO TERROR's serving line, 128x40 sprite, years shut: the sneeze guard dusty, a few faded sauce bottles
    left on its shelf, the steam-table trays empty and stained or furred with grey-green mould, the HOT card
    faded, the steel front grimy and its drawer fronts dull."""
    w, h = 128, 40
    rng = R(432)
    lr = np.random.default_rng(432)
    c = Canvas(w, h)
    Y, X = YX(c)
    shelf = c.mask().rect(0, 9, 128, 11).arr()
    _steel(c, rng, shelf, (90, 92, 92), (112, 112, 112))
    for k in range(17):
        if lr.random() < 0.45:
            continue
        bx = 4 + k * 7.2
        colr = _faded([(150, 60, 44), (150, 120, 60), (90, 110, 70), (120, 70, 100)][k % 4], 0.45)
        if lr.random() < 0.2:
            c.over(colr, c.mask().rect(bx - 1, 7, bx + 5, 9).arr())
            continue
        c.over(colr, c.mask().rect(bx, 2, bx + 3.5, 9).arr())
        c.over(tuple(v * 0.7 for v in colr), c.mask().rect(bx + 1, 0.5, bx + 2.5, 2).arr())
    glass = c.mask().rect(0, 11, 128, 19).arr()
    c.over((96, 100, 100), glass * 0.25)
    counter = c.mask().rect(0, 19, 128, 24).arr()
    _steel(c, rng, counter, (88, 90, 90), (108, 108, 108))
    for k in range(6):
        tx = 4 + k * 20
        tm = c.mask().rect(tx, 19.5, tx + 17, 23).arr()
        c.over((44, 42, 40), tm)
        st = lr.random()
        if st < 0.35:
            c.over((96, 104, 84), stretch(nz(c, 30, 2, rng), 0.35, 0.8) * tm * 0.9)
            c.over((140, 144, 128), (nz(c, 40, 1, rng) > 0.7) * tm * 0.6)
        elif st < 0.6:
            c.over((70, 56, 42), stretch(nz(c, 20, 2, rng), 0.5, 0.8) * tm * 0.8)
    hot = c.mask().rect(108, 12, 124, 18).arr()
    c.over((130, 70, 60), hot)
    _paint_text(c, rng, 'HOT', 116, 13.2, 0.9, 0.62, 0.8, (176, 160, 140), spacing=1.3, flake=0.7)
    front = c.mask().rect(0, 24, 128, 40).arr()
    _steel(c, rng, front, (66, 68, 70), (86, 88, 90))
    for k in range(4):
        dx = 12 + k * 30
        c.over((40, 40, 42), c.mask().rect(dx, 29, dx + 12, 33).arr())
        c.over((84, 84, 84), c.mask().rect(dx + 3, 30.5, dx + 9, 31.5).arr())
    _grease(c, rng, front, 0.3)
    c.over((120, 114, 104), stretch(nz(c, 10, 2, rng), 0.45, 0.85) * 0.25 * np.ones((c.H, c.W)))
    return hard_alpha(c.result())


@tex(22434, 'soda_fountain', kind='sprite')
def soda_fountain():
    """The soda fountain, 64x48 sprite: four drink panels sun-faded to pale washed colours, their names flaked
    to ghosts, one label peeled off; the nozzles crusted, the drip tray grimy, a stack of yellowed cups."""
    w, h = 64, 48
    rng = R(434)
    c = Canvas(w, h)
    Y, X = YX(c)
    body = c.mask().rect(3, 5, 52, 47).arr()
    _steel(c, rng, body, (82, 84, 86), (104, 106, 108))
    for k, colr in enumerate(((160, 60, 50), (190, 120, 50), (70, 140, 70), (110, 90, 70))):
        px = 6 + k * 11.5
        pm = c.mask().rect(px, 8, px + 10, 17).arr()
        if k == 2:
            c.over((120, 120, 118), pm)
            c.over((150, 146, 136), c.mask().poly([(px, 8), (px + 4, 8), (px, 12)]).arr())
            continue
        c.over(_faded(colr, 0.5, (170, 166, 156)), pm)
        c.over((190, 186, 176), c.mask().rect(px + 1.5, 11.5, px + 8.5, 13).arr() * 0.45)
        c.over((60, 56, 50), stretch(nz(c, 10, 2, rng), 0.55, 0.85) * pm * 0.4)
    for k in range(4):
        nx = 11 + k * 11.5
        c.over((60, 60, 60), c.mask().rect(nx - 1.4, 19, nx + 1.4, 24).arr())
        c.over((120, 110, 90), c.mask().rect(nx - 0.6, 23, nx + 0.6, 25).arr() * 0.8)
    c.over((30, 30, 32), c.mask().rect(5, 34, 50, 38).arr())
    c.over((70, 60, 46), stretch(nz(c, 20, 2, rng), 0.5, 0.85) * c.mask().rect(5, 34, 50, 38).arr() * 0.7)
    for k in range(5):
        cy = 18 + k * 5.5
        c.over((168, 160, 136), c.mask().poly([(54, cy), (62, cy), (61, cy + 5), (55, cy + 5)]).arr())
        c.over((130, 70, 60), c.mask().rect(54.5, cy + 1.5, 61.5, cy + 2.2).arr() * 0.6)
    _grease(c, rng, body, 0.25)
    _sign_wear(c, rng, 0.08, (140, 140, 136), 0.3, 0.2)
    m = np.maximum(body, c.mask().rect(54, 18, 62, 46).arr())
    c.a = c.a * m
    return hard_alpha(c.result())


# =====================================================================================
# 22101 the broken skylight pane, 22473 the bay 04 floor number, 22550-22556 the burned-out car
# =====================================================================================

@tex(22101, 'skylight_broken')
def skylight_broken():
    """A broken skylight pane, 64x64 (the clean pane 22100 with holes): two holes with jagged edges, teeth of
    glass still standing in the frame round them, cracks running out from the breaks, the sky seen deeper and
    clearer through the holes."""
    import make_textures as M
    w = h = 64
    rng = R(101)
    base = M._skylight(R(100), False)
    c = Canvas(w, h, bg=base[..., :3].astype(float))
    Y, X = YX(c)
    deep = ramp(np.clip(Y / 64.0 + 0.1 * nz(c, 3, 2, rng), 0, 1), [(0, (62, 82, 120)), (1, (44, 60, 96))])
    lr = np.random.default_rng(101)
    for (cx, cy, r) in ((47, 18, 12), (16, 48, 10)):
        n = 15
        pts = []
        for k in range(n):
            a = k * 2 * math.pi / n
            rr = r * lr.uniform(0.55, 1.05)
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9))
        hole = c.mask().poly(pts).arr()
        c.over(deep, hole)
        teeth = c.mask()
        for k in range(0, n, 2):                                             # shards left standing in the hole
            (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % n]
            tx, ty = cx + (x0 + x1 - 2 * cx) * lr.uniform(0.2, 0.5), cy + (y0 + y1 - 2 * cy) * lr.uniform(0.2, 0.5)
            teeth.poly([(x0, y0), (x1, y1), (tx, ty)])
        tm = teeth.arr() * hole
        c.over((176, 186, 196), tm * 0.85)
        c.over((214, 222, 230), edge_of(tm, c, 0.5) * 0.7)
        c.over((214, 222, 230), edge_of(hole, c, 0.6) * (1 - tm) * 0.6)
        cr = c.mask()
        for k in range(1, n, 3):
            x0, y0 = pts[k]
            a = math.atan2(y0 - cy, x0 - cx) + lr.uniform(-0.3, 0.3)
            L = lr.uniform(6, 14)
            mx, my = x0 + L * 0.5 * math.cos(a + 0.2), y0 + L * 0.5 * math.sin(a + 0.2)
            cr.line([(x0, y0), (mx, my), (x0 + L * math.cos(a), y0 + L * math.sin(a))], 0.35)
        c.over((222, 228, 234), cr.arr() * (1 - hole) * 0.7)
    fr = c.mask().rect(0, 0, 64, 3).rect(0, 61, 64, 64).rect(0, 0, 3, 64).rect(61, 0, 64, 64).rect(31, 0, 33, 64).arr()
    c.over((50, 52, 56), fr)
    c.over((96, 100, 106), c.mask().rect(0, 3, 64, 4).rect(3, 0, 4, 64).rect(33, 0, 34, 64).arr() * 0.8)
    return c.result()


@tex(22473, 'bay_04', kind='sprite')
def bay_04():
    """Garage bay number 04, 64x32 floor sprite: stencil digits in worn yellow road paint with the bar under them,
    tyre wear taking patches off the 4 and the bar, the 0 kept whole enough to read as 0 (no mark inside it)."""
    w, h = 64, 32
    rng = R(474)
    c = Canvas(w, h)
    draw_text(c, '04', 32, 3, 2.4, 3.0, (222, 196, 72), width=2.0, spacing=3, align='center')
    c.over((222, 196, 72), c.mask().rect(14, 26, 50, 29).arr())
    out = c.result()
    Yf, Xf = np.mgrid[0:h, 0:w]
    wear = fbm(w, h, 6, 3, rng) > 0.25
    speck = rng.random((h, w)) > 0.04
    zero = (Xf < 31) & (Yf < 25)
    keep = np.where(zero, rng.random((h, w)) > 0.06, wear & speck)
    out[..., 3] = np.where((out[..., 3] >= 110) & keep, 255, 0)
    out[..., :3] = (out[..., :3] * (0.82 + 0.18 * rng.random((h, w, 1)))).astype(out.dtype)
    return out


def _burned2(w, h, rng):
    """A burned-out shell, round 2b: charred black metal, grey ash, rust running down in streaks (not blotches),
    the last of the paint low down gone a dull grey-brown with a blistered, bubbled edge, pitting."""
    def F(cells, octaves):
        return fbm(w, h, cells, octaves, rng, cy=max(1, int(round(cells * h / w))))
    yy = np.arange(h)[:, None] / max(1, h - 1) * np.ones((1, w))
    base = ramp(F(10, 4), [(0, (18, 17, 17)), (0.6, (32, 30, 29)), (1, (48, 45, 42))])
    ash = stretch(F(14, 3), 0.62, 0.74)
    base = mix(base, col((92, 88, 84)), ash * 0.45)
    runs = stretch(fbm(w, h, max(8, w // 6), 3, rng, cy=max(1, h // 32)), 0.55, 0.85)
    runs = runs * (0.4 + 0.6 * stretch(F(5, 2), 0.3, 0.7))
    base = mix(base, ramp(F(30, 2), [(0, (66, 40, 28)), (1, (100, 60, 36))]), runs * 0.75)
    pn = F(8, 4) + (yy - 0.5) * 0.5
    keep = (pn > 0.68).astype(float)
    edge = np.clip(1 - np.abs(pn - 0.68) * 28, 0, 1)
    base = mix(base, col((80, 66, 58)) * (0.9 + 0.2 * F(20, 2))[..., None], keep * 0.85)
    blis = ((rng.random((h, w)) > 0.55) & (edge > 0.35)).astype(float)
    base = mix(base, col((124, 108, 94)), blis * 0.55)
    base = mix(base, col((22, 20, 18)), edge * (1 - blis) * 0.45)
    pits = (rng.random((h, w)) > 0.94).astype(float)
    return base * (1 - 0.3 * pits)[..., None]


_BURN = {}


def _burned_part(part):
    """The burned livery's faces from tex_vehicles' car drawing, with its shell texture swapped for _burned2."""
    import tex_vehicles as V
    if part not in _BURN:
        old = V._burned
        V._burned = _burned2
        try:
            L = V.LIV['burned']
            if part in ('front', 'tail'):
                _BURN[part] = V._halves(V._end(L, part == 'front'))
            elif part == 'sideL':
                _BURN[part] = V.side(L, True)
            elif part == 'sideR':
                _BURN[part] = V.side(L, False)
            else:
                _BURN[part] = V.top(L)
        finally:
            V._burned = old
        _BURN[part] = _char(_BURN[part])
    return _BURN[part]


def _char(img):
    """Take the bright orange out of the rusted trim: darker, browner rust."""
    if isinstance(img, tuple):
        return tuple(_char(i) for i in img)
    out = img.astype(float)
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    orange = np.clip((r - g * 1.25) / 40.0, 0, 1)[..., None]
    Yl = (0.3 * r + 0.59 * g + 0.11 * b)[..., None]
    dull = (Yl + (out[..., :3] - Yl) * 0.55) * 0.72
    out[..., :3] = out[..., :3] * (1 - orange) + dull * orange
    return np.clip(out, 0, 255).astype(np.uint8)


tex(22550, 'car_burned_side_r', kind='sign')(lambda: _burned_part('sideR'))
tex(22551, 'car_burned_side_l', kind='sign')(lambda: _burned_part('sideL'))
tex(22552, 'car_burned_front_a', kind='sign')(lambda: _burned_part('front')[0])
tex(22553, 'car_burned_front_b', kind='sign')(lambda: _burned_part('front')[1])
tex(22554, 'car_burned_tail_a', kind='sign')(lambda: _burned_part('tail')[0])
tex(22555, 'car_burned_tail_b', kind='sign')(lambda: _burned_part('tail')[1])
tex(22556, 'car_burned_top', kind='wall')(lambda: _burned_part('top'))


# =====================================================================================
# keep last: a tile drawn here replaces every earlier registration of it, so each is built once
# =====================================================================================

def _drop_older():
    from make_textures import TEXTURES
    mine = {e[0] for e in TEXTURES if getattr(e[3], '__module__', '') == __name__}
    TEXTURES[:] = [e for e in TEXTURES if e[0] not in mine or getattr(e[3], '__module__', '') == __name__]


_drop_older()
