"""STARLIGHT MALL overhaul, round 5b: the vehicles (the step van, the burned shell, the lot's flipped red car).
Original and procedural (no ROM pixels), through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import blur, rr_mask, circ  # noqa: F401
from tex_remake import YX, up, nz, wash, tint, rust_runs, edge_of, bevel, noise_rgb, hard_alpha, screws  # noqa: F401
from tex_vehicles import SW, SH, ARCH_X, ARCH_Y, ARCH_RX, ARCH_RY, _shadow_band


# =====================================================================================
# 22550-22556 the burned shell (VEH-220), 22694 its empty side windows, 22695 the engine bay under its sprung hood
# =====================================================================================
# Round 5b: no longer charred near-black all over: the paint burned off to bare steel gone ash grey and brown with
# rust through it (mean luma about 55), the soot black kept to where the fire was: the beltline under the window
# openings, the hood's line and the nose, round and above the wheel arches.  The ends: empty lamp sockets with
# rusty rims, a bent bumper sagging off one bracket, a bare plate bracket.  (Replaces round 2b's faces.)

ASH = (124, 120, 114)


def _F(c, cells, octaves, rng, pers=0.5):
    """Noise with square features on any canvas shape (tileable)."""
    return nz(c, cells, octaves, rng, cy=max(1, int(round(cells * c.h / c.w))), pers=pers)


def _shell(c, rng, rust_low=0.15):
    """The burned shell's metal: bare steel gone ash grey and brown, rust blooming through it with lighter rims,
    rust run down in streaks, pale ash in patches and flecks, a faint blue heat tint, pitting.  Only tileable noise,
    so the top can repeat."""
    Y, X = YX(c)
    yy = Y / c.h
    c.put_rgb(ramp(_F(c, 8, 4, rng), [(0, (66, 62, 58)), (0.5, (90, 85, 79)), (1, (114, 108, 100))]))
    wash(c, stretch(_F(c, 5, 4, rng), 0.45, 0.7) * 0.55, ASH)                     # ash, in broad patches
    wash(c, stretch(_F(c, 36, 2, rng), 0.62, 0.72) * 0.3, (152, 148, 140))       # and flecks
    rn = _F(c, 16, 4, rng) + rust_low * yy
    c.over(ramp(_F(c, 28, 2, rng), [(0, (76, 50, 36)), (0.5, (98, 64, 44)), (1, (118, 80, 54))]),
           stretch(rn, 0.6, 0.66) * 0.85)
    c.over((126, 88, 62), np.clip(1 - np.abs(rn - 0.6) * 45, 0, 1) * 0.25)        # the blooms' lighter rims
    runs = stretch(nz(c, max(12, c.w // 4), 3, rng, cy=max(1, c.h // 32)), 0.5, 0.8)
    runs = runs * (0.3 + 0.7 * stretch(_F(c, 4, 2, rng), 0.3, 0.7))
    c.over((96, 62, 42), runs * 0.5)                                              # rust run down in streaks
    tint(c, stretch(_F(c, 4, 3, rng), 0.62, 0.72) * 0.25, (0.86, 0.9, 1.06))     # heat tint
    c.mul(1 - 0.2 * up((rng.random((c.h, c.w)) < 0.025).astype(float), c))       # pitting


def _soot(c, amt, rng, k=0.92):
    """Soot where amt (canvas array, 0..1) is high: its edge broken up, darkest where it is thickest."""
    s = np.clip(amt * (0.5 + 0.9 * _F(c, 24, 3, rng)), 0, 1) ** 1.3
    c.over(ramp(_F(c, 10, 2, rng), [(0, (24, 22, 21)), (1, (42, 39, 36))]), s * k)


def _hole(c, rng, m, rim=1.2):
    """An opening burned out to the dark (a lamp socket, a handle's recess): the bare bowl in it darkest in the
    middle, rust in it, a rusty rim round it, lit along its lower lip."""
    Y, X = YX(c)
    ys, xs = np.nonzero(m > 0.5)
    cy, cx = ys.mean() / c.ss, xs.mean() / c.ss
    ry, rx = max(1.0, (ys.max() - ys.min()) / c.ss / 2), max(1.0, (xs.max() - xs.min()) / c.ss / 2)
    ring = np.clip(dilate(m, max(1, int(rim * c.ss))) - m, 0, 1)
    c.over(ramp(_F(c, 20, 2, rng), [(0, (86, 52, 34)), (1, (126, 78, 46))]), ring * 0.95)
    c.mul(1.2, ring * (Y > cy))
    c.mul(0.82, ring * (Y < cy))
    r = np.clip(np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2), 0, 1)
    c.over(ramp(r, [(0, (24, 22, 20)), (0.6, (32, 29, 26)), (1, (44, 40, 36))]), m)
    c.over((78, 50, 34), m * stretch(_F(c, 24, 2, rng), 0.55, 0.8) * 0.45)
    c.mul(1 - 0.3 * np.clip(blur(1 - m, c.ss) - (1 - m), 0, 1) * m * (Y < cy))     # the top edge's shade


def _burned_side(seed):
    """The right side, 256x64 (tail at the left, the nose at the right), the round 3 car's arches where the rims
    stand.  The left side is drawn the same from its own seed and mirrored (nothing on it reads)."""
    w, h = SW, SH
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    _shell(c, rng)
    # the last of the paint low on the doors, gone a dull grey-brown, blistered at its edge
    pn = _F(c, 7, 4, rng) + 0.6 * (Y / h - 0.55)
    keep = stretch(pn, 0.66, 0.68) * (Y > 26) * (Y < 54)
    c.over(ramp(_F(c, 20, 2, rng), [(0, (84, 76, 70)), (1, (104, 94, 86))]), keep * 0.9)
    edge = np.clip(1 - np.abs(pn - 0.66) * 30, 0, 1) * (Y > 26) * (Y < 54)
    blis = up((rng.random((h, w)) < 0.4).astype(float), c) * edge
    c.over((140, 132, 120), blis * 0.5)
    c.over((48, 42, 38), edge * (1 - blis) * 0.4)
    # the beltline's crease along the top
    c.mul(1.15, c.mask().rect(0, 1.0, w, 1.8).arr())
    c.mul(0.8, c.mask().rect(0, 1.8, w, 2.4).arr())
    # door gaps opened by the heat, the handles burned out of their recesses, the fuel door gone
    for x in (74, 122, 172):
        c.mul(0.5, c.mask().rect(x, 1, x + 1.0, 53).arr())
        c.mul(1.15, c.mask().rect(x + 1.0, 1, x + 1.8, 53).arr())
    for x in (82, 130):
        _hole(c, rng, c.mask().rect(x, 9.6, x + 7, 12.4).arr(), 0.8)
        rust_runs(c, rng, [(x + 1.5, 12.6), (x + 5.5, 12.6)], length=9, k=0.45, width=0.6)
    _hole(c, rng, c.mask().circle(28, 9, 2.4).arr(), 0.9)
    rust_runs(c, rng, [(28, 11.6)], length=12, k=0.4, width=0.7)
    # the strip along the body burned away: its clip holes, rust bled from them
    clips = [(4 + k * 7.5, 28.0) for k in range(34)]
    hm = blank_mask(c)
    for (x, y) in clips:
        hm = np.maximum(hm, c.mask().circle(x, y, 0.6).arr())
    rust_runs(c, rng, [(x, y + 0.6) for (x, y) in clips[::2]], length=7, k=0.35, width=0.5)
    c.over((30, 27, 25), hm * 0.9)
    # side markers burned out to their sockets, the bumpers' ends down to their rusty brackets
    _hole(c, rng, c.mask().rect(0.5, 4, 4, 12).arr(), 0.8)
    _hole(c, rng, c.mask().rect(252, 6, 255.5, 11).arr(), 0.8)
    for x0, x1 in ((0, 8), (248, 256)):
        bm = c.mask().rect(x0, 30, x1, 37).arr()
        c.over(ramp(_F(c, 30, 2, rng), [(0, (80, 56, 40)), (1, (112, 76, 50))]), bm)
        c.mul(1.2, c.mask().rect(x0, 30, x1, 30.8).arr())
        c.mul(0.75, c.mask().rect(x0, 36.2, x1, 37).arr())
    # the soot: up the beltline under the window openings, heaviest at the nose (the hood's line, where the fire
    # started), round and above the arches where the tyres burned
    xn = X / w
    win = np.clip((xn - 0.24) / 0.04, 0, 1) * np.clip((0.78 - xn) / 0.04, 0, 1)
    nose = np.clip((xn - 0.74) / 0.12, 0, 1)
    L = (6 + 12 * win + 20 * nose) * (0.55 + 0.9 * nz(c, 48, 2, rng, cy=1))
    amt = np.clip(1 - Y / np.maximum(L, 0.5), 0, 1) ** 0.5
    rx, ry = ARCH_RX + 1.5, ARCH_RY + 1.5
    holes = []
    for ax in ARCH_X:
        hole = np.maximum(c.mask().ellipse(ax - rx, ARCH_Y - ry, ax + rx, ARCH_Y + ry).arr(),
                          c.mask().rect(ax - rx, ARCH_Y, ax + rx, h + 1).arr())
        holes.append((ax, hole))
        halo = np.clip(blur(hole, 6 * c.ss) * 1.9, 0, 1)
        plume = blur(c.mask().ellipse(ax - rx - 2, ARCH_Y - ry - 14, ax + rx + 2, ARCH_Y).arr(), 6 * c.ss)
        amt = np.maximum(amt, np.maximum(halo, plume * 0.85) * (1 - hole))
    _soot(c, amt, rng)
    # the sills rusted through in places
    f = _F(c, 26, 3, rng) + 0.3 * np.clip((Y - 48) / 10, 0, 1)
    c.over((100, 64, 42), stretch(f, 0.78, 0.82) * (Y > 46) * 0.85)
    c.over((34, 28, 24), stretch(f, 0.93, 0.95) * (Y > 53) * 0.9)
    # the arches: the wheelhouses burned to rust in the dark, a rusty lip
    for ax, hole in holes:
        well = ramp(np.clip((Y - (ARCH_Y - ry)) / (h - (ARCH_Y - ry)), 0, 1),
                    [(0, (24, 22, 20)), (0.5, (30, 28, 25)), (1, (40, 37, 33))])
        c.over(well, blur(hole, 2))
        c.over((70, 46, 32), hole * stretch(_F(c, 30, 2, rng), 0.55, 0.8) * 0.35 * (Y < ARCH_Y))
        lip = np.clip(dilate(hole, c.ss) - hole, 0, 1) * (Y < h - 6)
        c.over(ramp(_F(c, 30, 2, rng), [(0, (78, 48, 32)), (1, (112, 70, 42))]), lip * 0.8)
    _shadow_band(c, w, h)
    return c.result()


def _sag(c, X, y_left, y_right, x_bend, thick, left_drops):
    """A bumper bent where one bracket gave way: level from the sound bracket to x_bend, then dropping to the far
    end.  Its coverage mask and its top edge (canvas arrays)."""
    if left_drops:
        t = np.clip((x_bend - X) / max(1.0, x_bend), 0, 1)
        top = y_right + (y_left - y_right) * t ** 1.4
    else:
        t = np.clip((X - x_bend) / max(1.0, c.w - x_bend), 0, 1)
        top = y_left + (y_right - y_left) * t ** 1.4
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    m = np.clip((Y - top) * c.ss, 0, 1) * np.clip((top + thick - Y) * c.ss, 0, 1)
    return m, top


def _bumper(c, rng, m, top, thick, seat):
    """The bumper burned down to its steel: dull, rusty, the rubber strip melted to black lumps along it, a lit
    top edge; the dark gap behind it where it dropped below its seat."""
    Y, X = YX(c)
    below = np.clip((Y - top - thick) * c.ss, 0, 1)
    c.mul(1 - 0.32 * below - 0.25 * below * np.exp(-(Y - top - thick) / 2.5))   # the valance under it in shade
    gap = np.clip((Y - seat) * c.ss, 0, 1) * np.clip((top - Y) * c.ss, 0, 1)
    c.over((34, 31, 28), gap)
    c.mul(0.85 + 0.3 * np.clip((Y - seat) / 4, 0, 1), gap)
    yr = (Y - top) / thick
    c.over(ramp(np.clip(yr, 0, 1) + 0.25 * (_F(c, 30, 2, rng) - 0.5),
                [(0, (128, 118, 104)), (0.2, (104, 96, 86)), (0.7, (86, 78, 70)), (1, (60, 54, 48))]), m)
    c.over(ramp(_F(c, 40, 2, rng), [(0, (86, 52, 34)), (1, (124, 78, 48))]),
           m * stretch(_F(c, 18, 3, rng), 0.5, 0.68) * 0.85)
    lump = m * (np.abs(yr - 0.52) < 0.16) * (0.4 + 0.6 * (_F(c, 40, 2, rng) > 0.45))
    c.over((32, 30, 28), lump * 0.9)                                             # the rubber strip, melted


def _bracket(c, rng, x0, y0, x1, y1, tilt=0.0):
    """A bare plate bracket, no plate: a thin rusty steel frame with its two bolt holes, the metal it covered a
    paler, cleaner patch."""
    pts = [(x0, y0), (x1, y0 + tilt), (x1, y1 + tilt), (x0, y1)]
    inner = [(x0 + 1.2, y0 + 1.2), (x1 - 1.2, y0 + 1.2 + tilt), (x1 - 1.2, y1 - 1.6 + tilt), (x0 + 1.2, y1 - 1.6)]
    out = c.mask().poly(pts).arr()
    inn = c.mask().poly(inner).arr()
    wash(c, out * 0.4, (128, 122, 112))
    fr = np.clip(out - inn, 0, 1)
    c.over(ramp(_F(c, 30, 2, rng), [(0, (84, 54, 36)), (1, (120, 78, 50))]), fr * 0.95)
    c.mul(1.2, fr * c.mask().rect(0, 0, c.w, (y0 + y1) / 2).arr())
    for bx in (x0 + 4, x1 - 4):
        by = y0 + 3 + tilt * (bx - x0) / (x1 - x0)
        circ(c, (110, 76, 50), bx, by, 1.1)
        circ(c, (32, 28, 26), bx, by, 0.6)
    rust_runs(c, rng, [(x0 + 4, y1), (x1 - 4, y1 + tilt)], length=6, k=0.4, width=0.6)


def _burned_end(front):
    """Front or tail, 128x64, split into its two halves by the caller.  Front: the hood's line along the top
    (the fire started under it), soot boiling up out of the grille's burned-out opening, the headlamps' and
    indicators' empty sockets, the bumper hanging off its right bracket, the plate bracket bare.  Tail: the boot
    lid's line, the tail lamps' sockets with the bulb holes in them, the lock's hole, the plate recess with its
    bare bracket, the bumper dropped at the left, a rusted exhaust."""
    w, h = 128, 64
    rng = R(22552 if front else 22554)
    c = Canvas(w, h)
    Y, X = YX(c)
    _shell(c, rng, 0.1)
    c.mul(1 - 0.4 * np.clip((Y - 50) / 14, 0, 1))                     # the valance into the shade under the car
    if front:
        c.mul(0.6, c.mask().rect(0, 4.4, w, 5.4).arr())                # the hood's line
        c.mul(1.15, c.mask().rect(0, 5.4, w, 6.2).arr())
        amt = np.clip(1 - Y / (8 + 6 * nz(c, 30, 2, rng, cy=1)), 0, 1) ** 0.5
        gm = rr_mask(c, 40, 11, 88, 28, 2.0)
        amt = np.maximum(amt, np.clip(blur(gm, 5 * c.ss) * 1.6, 0, 1) * (1 - gm))
        plume = blur(c.mask().poly([(42, 14), (86, 14), (96, 0), (32, 0)]).arr(), 4 * c.ss)
        amt = np.maximum(amt, plume * 0.9)
        for (x0, x1) in ((5, 33), (95, 123)):
            lm = rr_mask(c, x0, 11, x1, 23, 2.5)
            amt = np.maximum(amt, np.clip(blur(lm, 3 * c.ss) * 1.4, 0, 1) * (1 - lm) * 0.7)
        _soot(c, amt, rng)
        # the grille burned out: the radiator's core in the dark behind, two bars left, one bent down
        c.over((38, 34, 31), gm)
        fins = gm * (np.cos(X * 2 * math.pi / 1.5) > 0.2) * (Y > 14) * (Y < 27)
        c.over((60, 48, 40), fins * 0.6)
        c.over((84, 60, 42), gm * c.mask().rect(40, 13, 88, 14.4).arr() * 0.8)     # the radiator's top tank
        bars = c.mask().line([(40, 18), (64, 18.6), (88, 18)], 0.9).line([(40, 23.5), (58, 24), (70, 27.6)], 0.9).arr()
        c.over((92, 70, 52), bars * gm)
        c.mul(1.2, shift_mask(bars, 0, -c.ss // 2) * bars * gm)
        ring = np.clip(dilate(gm, c.ss) - gm, 0, 1)
        c.over((96, 62, 42), ring * 0.8)
        # the headlamps' and indicators' sockets, empty
        for (x0, x1) in ((5, 33), (95, 123)):
            _hole(c, rng, rr_mask(c, x0, 11, x1, 23, 2.5), 1.2)
        for (x0, x1) in ((8, 22), (106, 120)):
            _hole(c, rng, c.mask().rect(x0, 26, x1, 29.5).arr(), 0.8)
        _bracket(c, rng, 50, 29.5, 78, 37.5, 0.8)
        bm, top = _sag(c, X, 38.0, 45.5, 66, 7.0, False)
        _bumper(c, rng, bm, top, 7.0, 38.0)
    else:
        c.mul(0.6, c.mask().rect(4, 3.0, 124, 4.0).arr())              # the boot lid's line
        c.mul(1.15, c.mask().rect(4, 4.0, 124, 4.8).arr())
        amt = np.clip(1 - Y / (8 + 6 * nz(c, 30, 2, rng, cy=1)), 0, 1) ** 0.5
        for (x0, x1) in ((4, 34), (94, 124)):
            lm = rr_mask(c, x0, 8, x1, 22, 2.0)
            amt = np.maximum(amt, np.clip(blur(lm, 3 * c.ss) * 1.4, 0, 1) * (1 - lm) * 0.75)
            amt = np.maximum(amt, blur(c.mask().rect(x0 + 2, 0, x1 - 2, 9).arr(), 3 * c.ss) * 0.7)
        _soot(c, amt, rng)
        for (x0, x1) in ((4, 34), (94, 124)):
            lm = rr_mask(c, x0, 8, x1, 22, 2.0)
            _hole(c, rng, lm, 1.2)
            c.over((70, 58, 48), c.mask().rect((x0 + x1) / 2 - 0.6, 8, (x0 + x1) / 2 + 0.6, 22).arr() * lm * 0.8)
            for bx in (x0 + 7, x1 - 7):
                circ(c, (18, 17, 16), bx, 15, 1.4)
        _hole(c, rng, c.mask().circle(64, 13, 1.6).arr(), 0.7)        # the lock, gone
        pr = c.mask().rect(42, 20, 86, 32).arr()                       # the plate recess
        c.mul(1 - 0.3 * blur(pr, c.ss))
        c.mul(0.8, edge_of(pr, c, 0.8) * c.mask().rect(0, 0, w, 24).arr())
        _bracket(c, rng, 48, 21.5, 80, 30.5, -0.6)
        bm, top = _sag(c, X, 41.5, 34.0, 58, 7.5, True)
        _bumper(c, rng, bm, top, 7.5, 34.0)
        ex = c.mask().ellipse(98, 50, 108, 54.5).arr()                 # the exhaust, rusted
        c.over((96, 64, 44), ex)
        c.over((30, 27, 25), c.mask().ellipse(100, 51, 106, 53.5).arr())
    _shadow_band(c, w, h)
    return c.result()


def _burned_top():
    """The top (hood, boot lid and roof), 64x64, seamless both ways: the burned metal with soot in blotches and
    the ash lying thicker on it than on the sides."""
    rng = R(22556)
    c = Canvas(64, 64)
    _shell(c, rng, 0)
    c.mul(0.9)
    _soot(c, stretch(_F(c, 3, 4, rng), 0.4, 0.72), rng, 0.9)
    c.mul(1 - 0.16 * up((rng.random((64, 64)) < 0.1).astype(float), c))          # flaking, pitted
    return c.result()


_BURN = {}


def _burned_part(part):
    if part not in _BURN:
        if part == 'sideR':
            _BURN[part] = _burned_side(22550)
        elif part == 'sideL':
            _BURN[part] = _burned_side(22551)[:, ::-1].copy()
        elif part in ('front', 'tail'):
            img = _burned_end(part == 'front')
            _BURN[part] = (img[:, :64], img[:, 64:])
        else:
            _BURN[part] = _burned_top()
    return _BURN[part]


tex(22550, 'car_burned_side_r', kind='sign')(lambda: _burned_part('sideR'))
tex(22551, 'car_burned_side_l', kind='sign')(lambda: _burned_part('sideL'))
tex(22552, 'car_burned_front_a', kind='sign')(lambda: _burned_part('front')[0])
tex(22553, 'car_burned_front_b', kind='sign')(lambda: _burned_part('front')[1])
tex(22554, 'car_burned_tail_a', kind='sign')(lambda: _burned_part('tail')[0])
tex(22555, 'car_burned_tail_b', kind='sign')(lambda: _burned_part('tail')[1])
tex(22556, 'car_burned_top', kind='wall')(lambda: _burned_part('top'))



@tex(22694, 'burned_window_frame', kind='sign')
def burned_window_frame():
    """The burned shell's side window, 64x32, laid once along each piece of its cabin (beltline to roof, 340-570
    wide and 224 high): the glass gone, the frame round it the shell's ash grey and rusty steel (the pillars at the
    ends x 0-5 and 58-63, the roof rail rows 0-2, the sill under it), soot thickest over the opening where the
    flames came out; in the opening the burned-out cabin, dark but not black: a seat back burned to its frame and
    springs, the headrest's stub, ash; two teeth of glass left standing in the frame."""
    w, h = 64, 32
    rng = R(22694)
    c = Canvas(w, h)
    Y, X = YX(c)
    _shell(c, rng, 0)
    x0, y0, x1, y1 = 6, 3, 58, 26.5
    k = 1.8
    om = c.mask().poly([(x0 + k, y0), (x1 - k, y0), (x1, y0 + k), (x1, y1), (x0, y1), (x0, y0 + k)]).arr()
    halo = np.clip(blur(om, 4 * c.ss) * 1.7, 0, 1) * (1 - om)
    up_ = np.clip(1 - Y / 7.0, 0, 1) * (X > 2) * (X < 62)
    _soot(c, np.maximum(halo * 0.9, up_ * 0.8), rng)
    c.mul(0.8, c.mask().rect(0, 2.2, w, 2.8).arr() * (1 - om))                   # the drip rail
    c.over((96, 62, 42), c.mask().rect(0, 27, w, 28.6).arr() * 0.8)              # the sill strip, burned to its rusty base
    c.mul(1.2, c.mask().rect(0, 27, w, 27.6).arr())
    for xx in (0, 63):
        c.mul(0.85, c.mask().rect(xx, 0, xx + 1, h).arr())
    # the cabin behind the opening
    t = np.clip((Y - y0) / (y1 - y0), 0, 1)
    c.over(ramp(t + 0.3 * (_F(c, 10, 3, rng) - 0.5), [(0, (24, 22, 21)), (0.6, (32, 29, 27)), (1, (40, 36, 33))]), om)
    seat = c.mask().poly([(19, 27), (19.5, 14), (21.5, 11), (36.5, 11), (38.5, 14), (39, 27)]).arr() * om
    head = rr_mask(c, 24.5, 5.0, 33.5, 9.6, 1.8) * om
    c.over((0, 0, 0), blur(shift_mask(seat, 2 * c.ss, 0), c.ss) * (1 - seat) * om * 0.3)
    c.over((38, 34, 31), seat)                                                    # the seat back's burned board
    sp = c.mask()
    for yy in np.arange(14.5, 26, 2.8):
        sp.line([(21, yy), (37, yy + 0.4)], 0.55)
    for xx in np.arange(23, 36, 3.4):
        sp.line([(xx, 12.5), (xx + 0.4, 26.5)], 0.45)
    spm = sp.arr() * seat
    c.over((80, 62, 46), spm * 0.75)                                              # its springs, rusted
    fr = edge_of(seat, c, 1.0) * (Y < 26.5)
    c.over((86, 64, 46), fr * 0.85)                                               # and its frame
    c.over((40, 36, 33), head)
    c.over((92, 70, 50), edge_of(head, c, 0.8) * 0.85)
    c.over((80, 64, 50), c.mask().rect(26.6, 9.6, 27.6, 11.2).rect(30.4, 9.6, 31.4, 11.2).arr() * om)  # its posts
    c.over((86, 82, 76), om * stretch(_F(c, 30, 2, rng), 0.66, 0.76) * np.clip((t - 0.5) * 2, 0, 1) * 0.35)  # ash
    c.mul(1 - 0.35 * np.clip(blur(1 - om, c.ss) - (1 - om), 0, 1) * om)           # the opening's edge in shade
    # teeth of glass left in the frame: one up from the sill, one down from the top corner
    for pts in ([(44, 26.6), (45.2, 22.4), (46.3, 24.1), (47.2, 21.0), (48.6, 26.6)],
                [(x0 + 0.8, y0 + 1.6), (x0 + 5.5, y0 + 0.2), (x0 + 3.0, y0 + 3.6), (x0 + 1.4, y0 + 6.5)]):
        gm = c.mask().poly(pts).arr()
        c.over((92, 100, 98), gm * 0.85)
        c.over((150, 156, 150), edge_of(gm, c, 0.5) * 0.6)
    return c.result()


@tex(22695, 'engine_bay', kind='wall')
def engine_bay():
    """The engine bay seen under the burned shell's sprung hood, 128x16 (repeats every 512 units, 1024 z tall):
    everything sooty and rusted: the engine block with its ribbed valve cover, a heater hose burned through, its
    end hanging, the battery tray with the battery melted down in it and its two terminals, the radiator's top
    tank and the top of its core at the right; the bay's floor dark between them."""
    w, h = 128, 16
    rng = R(22695)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(ramp(_F(c, 16, 3, rng), [(0, (24, 22, 21)), (1, (36, 33, 30))]))   # the bay, deep in the dark
    c.mul(0.8 + 0.25 * np.clip(Y / h, 0, 1))

    def part(m, stops, cells=20):
        c.over((0, 0, 0), blur(shift_mask(m, int(1.0 * c.ss), int(1.0 * c.ss)), 2 * c.ss) * (1 - m) * 0.35)
        c.over(ramp(_F(c, cells, 2, rng), stops), m)
        c.mul(1.25, np.clip(m - shift_mask(m, 0, c.ss // 2 + 1), 0, 1))            # its lit top edge
        c.mul(0.75, np.clip(m - shift_mask(m, 0, -(c.ss // 2 + 1)), 0, 1))
    steel = [(0, (72, 68, 62)), (1, (100, 94, 86))]
    rusty = [(0, (80, 54, 38)), (1, (112, 76, 52))]
    # the engine block and its valve cover, ribbed
    block = c.mask().poly([(14, 16), (16, 7), (66, 7), (70, 16)]).arr()
    part(block, steel)
    vc = rr_mask(c, 18, 2.5, 64, 7.5, 1.5)
    part(vc, rusty)
    for x in np.arange(22, 62, 4.0):
        c.mul(0.72, c.mask().rect(x, 3.2, x + 1.0, 7.0).arr() * vc)
        c.mul(1.18, c.mask().rect(x + 1.0, 3.2, x + 1.6, 7.0).arr() * vc)
    for x in (26, 38, 50):                                                       # the plug leads' stubs
        c.over((30, 28, 26), c.mask().rect(x, 7, x + 1.2, 10).arr() * 0.9)
    c.mul(0.8, c.mask().rect(16, 11, 68, 11.8).arr() * block)                    # the head gasket's line
    # a heater hose, burned through, its end hanging
    hose = c.mask().line([(66, 10), (70, 6.2), (76, 5.4), (81, 8.0), (82.6, 12.6)], 2.4).arr()
    part(hose, [(0, (64, 60, 56)), (1, (84, 78, 72))])
    c.over((86, 64, 46), c.mask().circle(83, 14.6, 0.9).arr() * 0.8)
    # the battery tray, the battery melted down in it, its terminals
    tray = c.mask().rect(86, 9, 106, 16).arr()
    part(tray, rusty)
    bat = c.mask().poly([(87.5, 16), (87.5, 6.5), (92, 5.5), (97, 6.8), (101, 5.8), (104.5, 7.2), (104.5, 16)]).arr()
    part(bat, [(0, (60, 56, 52)), (1, (82, 76, 70))])
    for x in (90, 100.5):
        circ(c, (96, 88, 72), x, 5.6, 1.0)
        circ(c, (60, 54, 46), x, 6.0, 0.6)
    c.over((120, 116, 104), bat * stretch(_F(c, 30, 2, rng), 0.65, 0.8) * 0.4)   # acid salts gone white
    # the radiator's top tank and the top of its core
    tank = c.mask().rect(110, 3.5, 126, 7).arr()
    part(tank, steel)
    core = c.mask().rect(110.5, 7, 125.5, 16).arr()
    c.over(ramp(_F(c, 30, 2, rng), [(0, (52, 42, 36)), (1, (74, 58, 46))]), core)
    c.mul(0.8 + 0.25 * (np.cos(X * 2 * math.pi / 1.6) > 0), core)
    circ(c, (80, 76, 70), 118, 2.8, 1.4)                                          # its cap
    # soot and ash over all of it, rust run from the top edges
    _soot(c, stretch(_F(c, 8, 3, rng), 0.5, 0.85), rng, 0.45)
    c.over((112, 108, 100), stretch(_F(c, 40, 2, rng), 0.68, 0.78) * 0.35)
    return c.result()


# =====================================================================================
# 22673 the burned car's bare rims, 22674 the scorch on the asphalt along its sides (EXT-5, round 5b)
# =====================================================================================

@tex(22673, 'rim_burnt', kind='sprite')
def rim_burnt():
    """A steel wheel with its tyre burned away, 56x49 alpha on the car wheel's canvas (22604, the same size on the
    car), so the rim stands on the ground where the tyre did: about 196 across.  Round 5b: dull grey-brown rusted
    steel, not pale discs: the bead flange round it dark and scorched with nothing on it, the barrel inside it, the
    dished face with its ring of holes, the hub and its studs, the tyre's wire left in a few frayed loops."""
    w, h = 56, 49
    rng = R(673)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, cy, rx, ry = 28.0, 33.6, 17.8, 15.1
    d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
    rim = (d <= 1.0).astype(float)
    c.over(noise_rgb(c, rng, [(0, (64, 58, 52)), (0.5, (80, 72, 64)), (1, (94, 86, 76))], 10, 3), rim)
    lit = np.clip(-(Y - cy) / ry, -1, 1)                                          # the light from above
    c.mul(1 + 0.22 * lit, rim)
    c.over(noise_rgb(c, rng, [(0, (78, 56, 42)), (1, (100, 72, 52))], 20, 2),
           rim * stretch(nz(c, 9, 3, rng), 0.55, 0.7) * 0.8)                      # rust
    c.over((38, 34, 31), rim * (d > 0.88))                                        # the flange, scorched bare
    c.mul(1.3, rim * (d > 0.84) * (d <= 0.88) * (Y < cy))                         # the bead seat's lip
    c.mul(0.72, rim * (d > 0.78) * (d <= 0.84))                                   # the barrel in its shade
    c.mul(0.8, rim * (d > 0.55) * (d < 0.6))                                      # the dish's step
    c.mul(1.12, rim * (d >= 0.6) * (d < 0.64) * (Y < cy))
    for k in range(8):                                                            # the ring of holes
        a = 2 * math.pi * k / 8 + 0.2
        hx, hy = cx + 0.42 * rx * math.cos(a), cy + 0.42 * ry * math.sin(a)
        hm = c.mask().ellipse(hx - 2.0, hy - 1.7, hx + 2.0, hy + 1.7).arr()
        c.over((24, 22, 20), hm)
        c.mul(1.25, np.clip(shift_mask(hm, 0, c.ss) - hm, 0, 1))                  # lit lower lip
    hub = c.mask().ellipse(cx - 5.2, cy - 4.4, cx + 5.2, cy + 4.4).arr()
    c.over((70, 62, 54), hub)
    c.mul(1.15, hub * (Y < cy - 1))
    circ(c, (40, 36, 32), cx, cy, 1.6)
    for k in range(5):
        a = 2 * math.pi * k / 5 - math.pi / 2
        circ(c, (96, 88, 76), cx + 3.2 * math.cos(a), cy + 2.7 * math.sin(a), 0.65)
    c.over((40, 36, 33), rim * stretch(nz(c, 8, 3, rng), 0.55, 0.85) * 0.4)        # soot
    c.over((112, 108, 100), rim * stretch(nz(c, 30, 2, rng), 0.7, 0.8) * 0.3)      # ash
    wire = c.mask()
    for k in range(22):                                                           # the tyre's wire, frayed
        a = rng.uniform(math.pi * 0.9, math.pi * 2.1)
        r0 = rng.uniform(0.97, 1.02)
        r1 = r0 + rng.uniform(0.04, 0.12)
        b = a + rng.uniform(-0.2, 0.2)
        wire.line([(cx + r0 * rx * math.cos(a), cy + r0 * ry * math.sin(a)),
                   (cx + r1 * rx * math.cos(b), cy + r1 * ry * math.sin(b))], 0.4)
    c.over((92, 82, 70), wire.arr() * (Y < h - 0.5))
    return hard_alpha(c.result())


@tex(22674, 'scorch', kind='sprite')
def scorch():
    """The scorch on the asphalt along the burned car's sides, 128x128 alpha (floor sprites stretched by their
    repeats into long patches beside the car; the tile's bottom edge is the one against the car).  Round 5b, no
    rings: soot darkest along the bottom edge, reaching up from it in uneven streaks and tongues where the fire ran
    with the wind, blotches broken off ahead of it, a ragged, broken outline, the tar blistered, ash flecks."""
    w, h = 128, 128
    rng = R(674)
    c = Canvas(w, h)
    Y, X = YX(c)
    yb = (h - Y) / h                                                              # 0 at the car's edge, 1 away
    streak = nz(c, 9, 3, rng, cy=3)                                               # broad streaks up from the car
    blot = nz(c, 5, 4, rng)
    reach = 0.3 + 0.3 * stretch(streak, 0.3, 0.75) + 0.45 * stretch(blot, 0.3, 0.75)
    ends = np.clip(X / 26, 0, 1) * np.clip((w - X) / 26, 0, 1)                    # the patch's ends ragged too
    reach = reach * (0.3 + 0.7 * ends ** 0.7)
    f = yb / np.maximum(reach, 0.05) + 0.45 * (nz(c, 16, 4, rng) - 0.5) + 0.2 * (nz(c, 48, 2, rng) - 0.5)
    f = f + 1.4 * (1 - np.clip(ends * 1.6, 0, 1)) ** 2                            # off the tile's ends
    body = np.clip((1.0 - f) * 6, 0, 1)
    isl = stretch(nz(c, 10, 4, rng) + 0.2 * (1 - f), 0.7, 0.73) * (yb < 0.85) * np.clip(ends * 2, 0, 1)
    m = np.maximum(body, isl)                                                     # blotches broken off ahead of it
    holes = stretch(nz(c, 14, 3, rng), 0.73, 0.76) * (yb > 0.12)
    m = m * (1 - holes)
    t = np.clip(f + 0.25 * (1 - body) * isl, 0, 1)
    t = np.clip(t * 0.8 + 0.5 * (stretch(nz(c, 14, 3, rng, cy=2), 0.3, 0.8) - 0.5) * np.clip(yb * 4, 0, 1) + 0.1, 0, 1)
    c.over(ramp(t + 0.12 * (streak - 0.5), [(0, (22, 20, 19)), (0.35, (30, 28, 26)), (0.7, (50, 45, 40)),
                                            (1, (76, 67, 57))]), m)
    c.mul(1 - 0.12 * stretch(nz(c, 40, 2, rng), 0.5, 0.8) * m)                     # the tar blistered
    flecks = up((rng.random((h, w)) < 0.005).astype(float), c) * m
    c.over((128, 122, 112), flecks * 0.8)
    c.a = c.a * (m > 0.5)
    return hard_alpha(c.result())



# =====================================================================================
# 22672 the DUKE DOGS truck's back under the box: its tail lamps made to read (round 5b)
# =====================================================================================

NCOL[22672] = 24          # (16 colours merged the lenses into the sill's red)


@tex(22672, 'truck_rear_low')
def truck_rear_low():
    """Round 5's drawing (tex_round5.truck_rear_low) unchanged but for the two tail lamps on the box's sill, which
    were a darker red than the sill and could not be seen: now red lenses clearly lighter and redder than the
    sill's paint, a soft bevel (lit along the top, shaded low), a dark rubber rim round each, the grime film low."""
    import tex_round5 as R5
    base = R5.truck_rear_low()
    c = Canvas(128, 64, bg=base[..., :3].astype(float))
    Y, X = YX(c)
    for x0 in (6, 104):
        x1, y0, y1 = x0 + 18, 3, 9
        c.over((52, 22, 20), rr_mask(c, x0 - 0.8, y0 - 0.8, x1 + 0.8, y1 + 0.8, 1.2))
        lm = rr_mask(c, x0, y0, x1, y1, 0.8)
        t = np.clip((Y - y0) / (y1 - y0), 0, 1)
        c.over(ramp(t, [(0, (222, 98, 78)), (0.45, (198, 62, 48)), (1, (156, 40, 34))]), lm)
        c.mul(0.93 + 0.07 * np.cos((X - x0) * 2 * math.pi / 3.0), lm)             # its moulded ribs
        c.mul(1.18, edge_of(lm, c, 0.6) * (Y < y0 + 1.2))
        c.mul(0.8, edge_of(lm, c, 0.6) * (Y > y1 - 1.2))
        c.over((110, 90, 74), lm * np.clip((t - 0.55) / 0.45, 0, 1) * 0.25)       # grime, thickest low
    return c.result()


# =====================================================================================
# 22689-22693 and 22671 the step van (VEH-219): its low skirt, its low rear, its cab door, its upright front
# =====================================================================================
# The map rebuilds the van as a low body to a beltline 352 high the whole length (1984), a box on it flush with
# the sides and the tail to the roof (480 more), the roll-up door 22670 on its back, the front 512 of each box side
# its cab door, a short low hood in front of an upright cab face.  All in the white livery's paint (22520, 22526),
# its dirt and its rust; nothing on them reads, so they can be mirrored.

def _van_white(c, rng, k=1.0):
    """The van's white as the white car wears it after the grade: chalky, a little warm, faint large-scale
    unevenness, darker toward the bottom."""
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (146, 144, 134)), (1, (160, 158, 148))], 3, 3))
    c.mul(0.96 + 0.06 * nz(c, 2, 2, rng))
    c.mul(1.0 - 0.08 * k * np.clip(Y / c.h, 0, 1))
    c.mul(1 + 0.045 * up(np.clip(rng.standard_normal((c.h, c.w)), -2, 2), c))     # the paint's fine grain


def _van_grime(c, rng, top=0.0, low=0.5, k=1.0):
    """Rain runs from the top edge, road dirt thrown up from the bottom, a few rust spots low."""
    Y, X = YX(c)
    run = stretch(nz(c, max(16, c.w // 3), 3, rng, cy=1), 0.5, 0.85)
    ln = c.h * (0.3 + 0.6 * stretch(nz(c, 10, 2, rng, cy=1), 0.2, 0.9))
    c.mul(1 - 0.22 * k * run * np.clip(1 - (Y - top) / ln, 0, 1) * (Y > top))
    c.over((104, 96, 82), np.clip((Y / c.h - low) / (1 - low), 0, 1) * stretch(nz(c, 6, 3, rng), 0.3, 0.8) * 0.45 * k)


def _rust_dots(c, rng, region, n, rmin=0.5, rmax=1.3):
    from tex_vehicles import _rust_spots
    _rust_spots(c, rng, region, n, rmin, rmax)


@tex(22690, 'van_skirt', kind='sign')
def van_skirt():
    """The van's low side, 256x48, over the whole 1984 length and the 352 from the ground to the beltline (both
    sides, one mirrored: symmetric, nothing on it reads): plain white with the joint to the box along its top, the
    rocker sill low with rust in it, the ground's shadow along the bottom; the two wheel arches centred at x 50 and
    206, the openings rising to 88 % of the height (radius about 190), dark inside where the wheels stand, a rusty
    lip with rust bubbling round it, mud thrown up behind."""
    w, h = 256, 48
    rng = R(22690)
    c = Canvas(w, h)
    Y, X = YX(c)
    _van_white(c, rng)
    c.mul(0.8, c.mask().rect(0, 0.8, w, 1.5).arr())                               # the joint to the box
    c.mul(1.1, c.mask().rect(0, 1.5, w, 2.2).arr())
    # the rocker sill: a lit top edge, the panel turning under, rust in its seam
    c.mul(1.12, c.mask().rect(0, 35.0, w, 35.8).arr())
    c.mul(0.9, c.mask().rect(0, 35.8, w, 41).arr())
    c.mul(0.78, c.mask().rect(0, 40.2, w, 41).arr())
    _van_grime(c, rng, 2.0, 0.45)
    _rust_dots(c, rng, c.mask().rect(0, 36, w, 41).arr(), 16)
    sh = np.clip((Y - 41) / 6, 0, 1)                                              # the ground's shadow under the sill
    c.over(ramp(sh, [(0, (70, 68, 64)), (1, (40, 38, 36))]), np.clip((Y - 41) * c.ss, 0, 1))
    for ax in (50.0, 206.0):
        rx, cy, ry = 24.0, 28.0, 22.0
        hole = np.maximum(c.mask().ellipse(ax - rx, cy - ry, ax + rx, cy + ry).arr(),
                          c.mask().rect(ax - rx, cy, ax + rx, h + 1).arr())
        # rust bubbling through the paint round the lip
        band = np.clip(blur(hole, 12) * 2.2 - hole * 3, 0, 1)
        ar = R(int(ax) + 22690)
        f = fbm(c.W, c.H, 40, 3, ar, cy=8) + 0.25 * band
        patch = stretch(f, 0.74, 0.8) * band * (1 - hole)
        c.over((150, 140, 126), blur(np.clip(blur(patch, 5) - patch, 0, 1) * (ar.random((c.H, c.W)) < 0.35), 1) * 0.35)
        c.over((128, 84, 46), patch * 0.85)
        c.over((76, 46, 30), patch * (fbm(c.W, c.H, 60, 2, ar) > 0.55) * 0.7)
        c.over((104, 68, 46), blur(shift_mask(patch, 0, 2 * c.ss), 4) * (1 - patch) * (1 - hole) * 0.3)
        # mud thrown up behind and ahead of it
        mud = c.mask()
        for k in range(6):
            mx = ax + ar.choice((-1, 1)) * ar.uniform(rx + 1, rx + 16)
            my = ar.uniform(30, 41)
            mud.ellipse(mx - 2.5, my - 0.9, mx + 2.5, my + 1.2)
        c.over((96, 86, 70), blur(mud.arr(), 3) * 0.45)
        # the opening: the wheelhouse dark inside, lighter low where the ground's light gets in; the lip
        well = ramp(np.clip((Y - (cy - ry)) / (h - (cy - ry)), 0, 1), [(0, (30, 28, 26)), (0.6, (36, 34, 31)),
                                                                     (1, (46, 43, 40))])
        c.over(well, blur(hole, c.ss))
        c.over((66, 50, 40), hole * stretch(nz(c, 30, 2, rng), 0.55, 0.8) * 0.3 * (Y < cy))
        lip = np.clip(dilate(hole, int(1.4 * c.ss)) - hole, 0, 1) * (Y < h - 7)
        c.over(ramp(nz(c, 30, 2, rng), [(0, (92, 60, 40)), (1, (122, 80, 50))]), blur(lip, 2) * 0.85)
    return c.result()


@tex(22689, 'van_rear_low', kind='sign')
def van_rear_low():
    """The van's low rear face under the roll-up door, 128x56 (864 wide, 352 from the ground): the box's steel
    rear sill along the top, white panel, vertical lamp strips at both outer edges (red over amber over the clear
    reverse lamp, a red reflector under them), the plate centred over the bumper (its characters worn to blurred
    marks), the plate lamp's hood over it; a black rubber bumper across the lower third with a diamond-plate step
    in its middle; under it the dark underside, the backs of the rear tyres at the sides, the exhaust; road dirt."""
    w, h = 128, 56
    rng = R(22689)
    c = Canvas(w, h)
    Y, X = YX(c)
    _van_white(c, rng)
    # the rear sill (the box's floor edge under the roll-up door): ribbed steel
    sill = c.mask().rect(0, 0, w, 4).arr()
    c.over(noise_rgb(c, rng, [(0, (118, 118, 114)), (1, (138, 138, 132))], 20, 2), sill)
    c.mul(0.9 + 0.1 * (np.cos(X * 2 * math.pi / 2.0) > 0), sill)
    c.mul(1.15, c.mask().rect(0, 0, w, 0.8).arr())
    c.mul(0.72, c.mask().rect(0, 4, w, 5).arr())
    _van_grime(c, rng, 5.0, 0.5)
    # the lamp strips
    for x0 in (3.0, 118.0):
        x1 = x0 + 7
        c.over((48, 46, 44), rr_mask(c, x0 - 1, 7, x1 + 1, 36, 1.2))
        for (ya, yb, hi, lo) in ((8, 19, (176, 56, 46), (138, 36, 30)), (19.6, 25.5, (186, 128, 62), (156, 100, 46)),
                                 (26.1, 30.5, (176, 172, 160), (146, 142, 132)), (31.1, 35, (150, 40, 34), (120, 30, 26))):
            lm = c.mask().rect(x0, ya, x1, yb).arr()
            t = np.clip((Y - ya) / (yb - ya), 0, 1)
            c.over(ramp(t, [(0, hi), (1, lo)]), lm)
            c.mul(1.15, edge_of(lm, c, 0.5) * (Y < ya + 0.8))
            c.mul(0.84, edge_of(lm, c, 0.5) * (Y > yb - 0.8))
        c.over((112, 100, 84), rr_mask(c, x0, 8, x1, 35, 1) * (0.15 + 0.3 * stretch(nz(c, 10, 2, rng), 0.4, 0.8)))  # dust
    # the plate lamp's hood and the plate, its characters worn to marks
    c.over((60, 58, 56), rr_mask(c, 56, 24.4, 72, 26.2, 0.6))
    c.mul(1.2, c.mask().rect(56, 24.4, 72, 24.9).arr())
    c.over((40, 40, 42), c.mask().rect(53.4, 26.6, 74.6, 35.4).arr())
    pm = c.mask().rect(54, 27, 74, 35).arr()
    c.over((174, 166, 136), pm)
    c.mul(0.82 + 0.18 * nz(c, 6, 2, rng), pm)
    mk = c.mask()
    for k in range(6):
        mx = 56.6 + k * 2.9 + rng.uniform(-0.3, 0.3)
        mk.rect(mx, 28.8 + rng.uniform(-0.3, 0.3), mx + 1.8, 33.0 + rng.uniform(-0.3, 0.3))
    c.over((72, 76, 98), blur(mk.arr(), c.ss) * pm * 0.6)
    c.mul(0.85, c.mask().rect(54, 34, 74, 35).arr())
    # the bumper, black rubber, ribbed; the step plate in its middle
    bump = c.mask().rect(0, 37, w, 46).arr()
    c.over(noise_rgb(c, rng, [(0, (40, 40, 42)), (1, (54, 54, 56))], 30, 2), bump)
    c.mul(1.3, c.mask().rect(0, 37, w, 37.8).arr())
    for y in (40.0, 43.0):
        c.mul(0.8, c.mask().rect(0, y, w, y + 0.7).arr())
        c.mul(1.12, c.mask().rect(0, y + 0.7, w, y + 1.2).arr())
    c.over((92, 88, 80), bump * stretch(nz(c, 30, 2, rng), 0.55, 0.85) * 0.35)    # chalky, scuffed
    step = c.mask().rect(42, 35.4, 86, 39.6).arr()
    c.over(noise_rgb(c, rng, [(0, (112, 110, 104)), (1, (136, 134, 126))], 20, 2), step)
    dia = ((np.floor(X / 1.6) + np.floor(Y / 1.2)) % 2 == 0) * step
    c.mul(1.12, dia)
    c.mul(1.2, c.mask().rect(42, 35.4, 86, 36.1).arr())
    c.mul(0.7, c.mask().rect(42, 39.0, 86, 39.6).arr())
    c.over((112, 74, 46), step * stretch(nz(c, 24, 2, rng), 0.55, 0.8) * 0.6)
    c.over((0, 0, 0), blur(c.mask().rect(0, 46, w, 47.5).arr(), c.ss) * 0.35)
    # under it: the dark underside, the rear tyres' backs, the exhaust
    und = np.clip((Y - 46) * c.ss, 0, 1)
    c.over(ramp(np.clip((Y - 46) / 10, 0, 1), [(0, (34, 32, 30)), (1, (44, 41, 38))]), und)
    for x0 in (4.0, 106.0):
        tm = rr_mask(c, x0, 47, x0 + 18, 57, 2.0)
        c.over(noise_rgb(c, rng, [(0, (50, 50, 52)), (1, (64, 64, 66))], 20, 2), tm)
        for y in np.arange(48.5, 56, 2.2):
            c.mul(0.82, c.mask().rect(x0 + 1, y, x0 + 17, y + 0.8).arr() * tm)
        c.over((92, 82, 66), tm * np.clip((Y - 51) / 5, 0, 1) * 0.35)
    c.over((70, 62, 54), c.mask().ellipse(30, 49.5, 37, 52.5).arr())
    c.over((28, 26, 25), c.mask().ellipse(31.2, 50.2, 35.8, 51.8).arr())
    for ch in range(3):                                                           # moulded and pressed: no razor edges
        c.rgb[..., ch] = blur(c.rgb[..., ch], 2)
    c.mul(1 + 0.04 * up(np.clip(rng.standard_normal((h, w)), -2, 2), c))
    return c.result()


@tex(22693, 'van_cab_door', kind='sign')
def van_cab_door():
    """The cab door at the front of each box side, 64x64 (512 wide, 480 from the beltline to the roof; mirrored
    on the other side, nothing on it reads): white panel, the door's seams round it, its window in the upper part
    (dusty dark glass framed in the white, a grey seal, like the white car's windows), a flush pull handle, the step
    notch cut in its bottom with a ribbed tread, rust and road grime along the bottom, rain runs from the roof."""
    w, h = 64, 64
    rng = R(22693)
    c = Canvas(w, h)
    Y, X = YX(c)
    _van_white(c, rng, 0.6)
    c.mul(1.1, c.mask().rect(0, 0, w, 0.8).arr())                                 # the roof's edge
    c.mul(0.84, c.mask().rect(0, 0.8, w, 1.4).arr())
    # the door: seams round it, rounded at the top corners
    dm = rr_mask(c, 5, 3, 59, 62, 3)
    seam = np.clip(dilate(dm, int(0.7 * c.ss)) - dm, 0, 1)
    c.mul(0.6, seam)
    c.mul(1.12, np.clip(dilate(dm, int(1.4 * c.ss)) - dilate(dm, int(0.7 * c.ss)), 0, 1) * (Y > 4))
    c.mul(1.06, edge_of(dm, c, 0.7) * (Y < 30))
    # the window
    from tex_vehicles import _dusk_glass, _seal, _inset
    x0, y0, x1, y1 = 10, 7, 54, 30
    k = 2.6
    gm = c.mask().poly([(x0 + k, y0), (x1 - k, y0), (x1, y0 + k), (x1, y1), (x0, y1), (x0, y0 + k)]).arr()
    _inset(c, gm, 0.15)
    _dusk_glass(c, rng, gm, x0, y0, x1, y1, side=True)
    _seal(c, gm, 0.7)
    c.mul(0.86, c.mask().rect(x0 - 1, y1 + 1.2, x1 + 1, y1 + 1.9).arr())          # the window's sill seam
    # the pull handle, flush in a recess
    hm = rr_mask(c, 44, 36, 53, 39, 1.2)
    c.mul(0.7, hm)
    c.over((122, 122, 118), rr_mask(c, 45, 36.6, 52, 38.2, 0.8))
    c.mul(1.25, c.mask().rect(45, 36.6, 52, 37.1).arr())
    c.mul(0.8, c.mask().rect(43.6, 39, 53.4, 39.7).arr())
    # the step notch at the bottom: a dark recess, its ribbed tread
    nm = c.mask().rect(14, 55, 50, 64).arr()
    c.over(ramp(np.clip((Y - 55) / 9, 0, 1), [(0, (50, 48, 45)), (1, (68, 65, 60))]), nm)
    c.mul(1.25, c.mask().rect(13.2, 54.2, 50.8, 55).arr())
    tread = c.mask().rect(14, 61, 50, 64).arr()
    c.over(noise_rgb(c, rng, [(0, (100, 98, 92)), (1, (124, 122, 114))], 20, 2), tread)
    c.mul(0.8 + 0.25 * (np.cos(X * 2 * math.pi / 2.0) > 0), tread)
    c.mul(1.2, c.mask().rect(14, 61, 50, 61.6).arr())
    # grime: rain runs down from the roof and the window's corners, road dirt and rust along the bottom
    _van_grime(c, rng, 1.5, 0.6)
    c.mul(1 - 0.25 * stretch(nz(c, 30, 3, rng, cy=1), 0.55, 0.9) * np.clip(1 - (Y - 31) / 16, 0, 1) * (Y > 31)
          * ((np.abs(X - 12) < 4) | (np.abs(X - 52) < 4)))
    _rust_dots(c, rng, np.clip(c.mask().rect(2, 52, 62, 62).arr() - nm, 0, 1), 7)
    return c.result()


@tex(22671, 'van_windscreen')
def van_windscreen():
    """The step van's upright cab face over its short hood, 112x56 (drawn at 128x64; 848 wide, 480 high).  Round
    5b (VEH-219): the face is taller, so the two-pane windscreen (round 5's glass: set back under the roof's lip, a
    centre post, the dusk in it, dust thickest low, two wipers parked) takes the upper 55 %, and under it the cowl
    and a white panel with a seam across it, rust at its corners and grime run down from the wipers, so the hood
    in front reads short and low."""
    import tex_round5 as R5
    w, h = 128, 64
    rng = R(671)
    c = Canvas(w, h)
    Y, X = YX(c)
    R5._van_paint(c, rng)
    c.over((150, 146, 136), c.mask().rect(0, 0, w, 3).arr())                      # the roof's lip
    c.mul(0.8, c.mask().rect(0, 3, w, 4).arr())
    gy0, gy1 = 6.0, 33.0
    for (x0, x1) in ((9, 62), (66, 119)):
        k = 3.0
        gm = c.mask().poly([(x0 + k, gy0), (x1 - k, gy0), (x1, gy0 + k), (x1, gy1), (x0, gy1), (x0, gy0 + k)]).arr()
        t = np.clip((Y - gy0) / (gy1 - gy0), 0, 1)
        c.over(ramp(t, [(0, (54, 60, 74)), (0.6, (80, 80, 90)), (1, (104, 94, 88))]), gm)
        band = np.exp(-(((X - x0) - (Y - gy0) * 1.3 - 18) / 7.0) ** 2)
        c.over((150, 146, 150), blur(band * gm, 2 * c.ss) * 0.14)
        c.over((128, 120, 106), gm * stretch(nz(c, 8, 3, rng), 0.25, 0.85) * (0.3 + 0.7 * t) * 0.35)
        c.mul(1 - 0.35 * np.clip(1 - (Y - gy0) / 5, 0, 1), gm)                     # the lip's shadow: set back
        ring = np.clip(dilate(gm, 3) - gm, 0, 1)
        c.over((58, 58, 60), ring * 0.8)
    for (x0, x1) in ((14, 54), (72, 112)):                                        # wipers parked
        c.over((34, 34, 36), c.mask().line([(x0, gy1 - 1.2), (x1, gy1 - 2.4)], 0.9).arr())
    # the cowl under the glass, its vent slots, then the panel down to the hood with a seam across it
    c.over((150, 146, 136), c.mask().rect(0, 35, w, 38).arr())
    c.mul(1.1, c.mask().rect(0, 35, w, 35.7).arr())
    c.mul(0.8, c.mask().rect(0, 38, w, 39).arr())
    for x in np.arange(40, 88, 4.0):
        c.mul(0.7, rr_mask(c, x, 36, x + 2.6, 37.2, 0.5))
    c.mul(0.78, c.mask().rect(2, 50.5, w - 2, 51.2).arr())
    c.mul(1.1, c.mask().rect(2, 51.2, w - 2, 51.8).arr())
    for x in (2.0, w - 3.0):                                                      # the face's corners
        c.mul(0.84, c.mask().rect(x, 4, x + 1, h).arr())
    c.mul(1 - 0.25 * stretch(nz(c, 40, 3, rng, cy=2), 0.55, 0.9) * np.clip(1 - Y / 14, 0, 1))
    c.mul(1 - 0.3 * stretch(nz(c, 48, 3, rng, cy=1), 0.5, 0.88) * np.clip(1 - (Y - 39) / 18, 0, 1) * (Y > 39)
          * ((np.abs(X - 14) < 6) | (np.abs(X - 72) < 6) | (np.abs(X - 54) < 5) | (np.abs(X - 112) < 5)))
    c.over((104, 94, 80), np.clip((Y - 44) / 20, 0, 1) * stretch(nz(c, 6, 3, rng), 0.3, 0.8) * 0.45)
    _rust_dots(c, rng, c.mask().rect(0, 54, 14, 64).rect(114, 54, 128, 64).arr(), 10)
    return R5._shrink(c.result(), 112, 56)



# =====================================================================================
# 22691, 22698 cars lying on their roofs in the red and the cream liveries' paint (round 4's 22659 redrawn)
# =====================================================================================
# The layout of round 4's car_flipped_side (tex_round4.py, 22659): the underbody and the sills up top, the body
# upside down with its seams and handles low, the cabin crushed flat under it, the roof on the ground.  Round 5b:
# in a livery's paint, and the upturned wheel arches no longer a black half-oval hanging from the top edge: a
# rusty lip catching the light round a wheelhouse that is dark but not black, the tyre filling most of it (its
# tread's edge and grey sidewall, the rusted rim and hub inside), the gap round it in the tyre's shadow.

NCOL[22691] = NCOL[22698] = 32


def _flipped_side(paint, seed):
    from tex_vehicles import _paint
    from tex_remake import _dirt_soft
    w, h = 256, 64
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    body = _paint(dict(paint=paint), w, h, rng, dull=True)[::-1]                  # upside down: sills up, shoulder low
    ref = np.median(body.reshape(-1, 3), axis=0)                                  # the paint as it came out
    P = lambda k: tuple(np.clip(ref * k, 0, 255))                                 # noqa: E731
    c.put_rgb(body)
    wash(c, 0.1 * nz(c, 4, 2, rng), (150, 150, 146))
    # the underbody's edge above the sills: dark, rusted, mud; the exhaust pipe and a muffler
    ub = c.mask().rect(0, 0, w, 9).arr()
    c.over(noise_rgb(c, rng, [(0, (44, 38, 34)), (1, (74, 58, 44))], 40, 3, cy=2), ub)
    c.over((92, 78, 60), ub * stretch(nz(c, 30, 3, rng), 0.5, 0.8) * 0.5)
    c.over((76, 54, 40), c.mask().rect(64, 3.6, 188, 5.4).arr())
    c.mul(1.25, c.mask().rect(64, 3.6, 188, 4.1).arr())
    c.over((64, 48, 38), rr_mask(c, 110, 1.8, 140, 7.2, 1.4))
    c.mul(1.2, c.mask().rect(110, 1.8, 140, 2.4).arr())
    c.over((54, 44, 36), c.mask().rect(150, 0, 176, 3.2).arr())                   # the fuel tank's edge
    # the sills, rusted through in places
    sill = c.mask().rect(0, 9, w, 13).arr()
    c.mul(0.82, sill)
    c.mul(1.18, c.mask().rect(0, 12.4, w, 13).arr())
    f = nz(c, 30, 3, rng, cy=3) + 0.3 * sill
    rp = stretch(f, 0.78, 0.84) * (Y < 16) * np.clip((Y - 8) * c.ss, 0, 1)
    c.over((116, 74, 44), rp * 0.9)
    c.over((30, 24, 20), stretch(f, 0.9, 0.93) * sill * 0.9)
    c.over((104, 66, 44), blur(np.roll(rp, 2 * c.ss, 0), 4) * (1 - rp) * (Y < 30) * 0.3)
    # door seams and handles (handles low now), the trim strip
    for x in (74, 122, 172):
        c.mul(0.72, c.mask().rect(x, 13, x + 0.7, 40).arr())
        c.mul(1.08, c.mask().rect(x + 0.7, 13, x + 1.4, 40).arr())
    for x in (82, 130):
        c.over((112, 110, 106), c.mask().rect(x, 33, x + 7, 35).arr())
        c.mul(0.7, c.mask().rect(x, 33, x + 7, 33.6).arr())
    c.over((96, 94, 92), c.mask().rect(0, 24, w, 26).arr())
    c.mul(0.75, c.mask().rect(0, 24, w, 24.6).arr())
    c.mul(0.75 + 0.2 * nz(c, 40, 2, rng, cy=6), c.mask().rect(0, 24, w, 26).arr())   # chrome gone milky
    sc = c.mask()                                                                  # a long scrape where it slid
    for k in range(7):
        y = 18 + k * 0.9 + rng.uniform(-0.3, 0.3)
        sc.line([(rng.uniform(96, 120), y), (rng.uniform(170, 200), y + rng.uniform(-1, 1))], rng.uniform(0.3, 0.6))
    c.over((150, 148, 140), sc.arr() * 0.45)
    c.over((112, 74, 48), sc.arr() * (nz(c, 50, 2, rng) > 0.6) * 0.5)
    # years on its roof: old dirt runs up from the beltline, rain runs down from the sills, chalky blotches
    st = stretch(nz(c, 60, 2, rng, cy=1), 0.5, 0.85)
    c.mul(1 - 0.25 * st * np.clip((Y - 14) / 26, 0, 1) * (Y < 40))
    c.over((100, 92, 80), stretch(nz(c, 50, 2, rng, cy=1), 0.55, 0.85) * np.clip(1 - (Y - 13) / 16, 0, 1)
           * (Y > 13) * (Y < 40) * 0.3)
    wash(c, stretch(nz(c, 5, 3, rng), 0.5, 0.85) * 0.18 * (Y > 12) * (Y < 41), (150, 150, 146))
    for (dx, dy, rx, ry) in ((150, 22, 9, 4), (40, 30, 6, 3), (216, 20, 7, 3.5)):     # dents
        dm = blur(c.mask().ellipse(dx - rx, dy - ry, dx + rx, dy + ry).arr(), 5)
        c.mul(1 - 0.18 * dm * (Y > dy))
        c.mul(1 + 0.12 * dm * (Y <= dy))
    # the beltline, then the crushed cabin: buckled pillars, slits of window, the flattened roof
    c.mul(0.7, c.mask().rect(0, 40, w, 41).arr())
    cabin = c.mask().poly([(20, 41), (236, 41), (232, 49), (226, 57), (30, 57), (24, 49)]).arr()
    c.over(noise_rgb(c, rng, [(0, P(0.62)), (1, P(0.78))], 30, 2, cy=4), cabin)
    slits = blank_mask(c)
    for (x0, x1, top, bot) in ((38, 72, 43.5, 47.0), (80, 120, 43.0, 46.0), (128, 168, 43.4, 46.4),
                               (176, 214, 43.8, 47.4)):
        pts = [(x0, top + rng.uniform(-0.5, 0.5)), (x1, top + rng.uniform(-0.8, 0.8)),
               (x1 - 3, bot + rng.uniform(-0.6, 0.6)), (x0 + 3, bot + rng.uniform(-0.6, 0.6))]
        slits = np.maximum(slits, c.mask().poly(pts).arr())
    c.over((26, 26, 28), slits)
    c.over((120, 126, 128), up((rng.random((h, w)) < 0.1).astype(float), c) * slits * 0.6)
    for (px, lean) in ((32, -6), (76, 4), (124, -3), (172, 5), (220, 7)):        # buckled pillars
        pm = c.mask().poly([(px, 41), (px + 3.5, 41), (px + 3.5 + lean * 0.5, 50), (px + 3 + lean, 57),
                            (px + lean, 57), (px + lean * 0.5, 50)]).arr()
        c.over(noise_rgb(c, rng, [(0, P(0.72)), (1, P(0.9))], 20, 2), pm)
        c.mul(1.15, pm * (X < px + 1.2 + lean * np.clip((Y - 41) / 16, 0, 1)))
    past = np.clip((Y - 40.6) * 4, 0, 1) * (1 - cabin)                            # under the hood and boot: shadow
    c.over(ramp(np.clip((Y - 41) / 19, 0, 1), [(0, (34, 32, 30)), (1, (44, 41, 38))]), past)
    c.over((0, 0, 0), c.mask().rect(0, 41, w, 42.2).arr() * past * 0.35)
    roof = c.mask().poly([(26, 55), (230, 55), (234, 60), (22, 60)]).arr()
    wav = 0.6 * np.sin(X / 7.0) + 0.4 * np.sin(X / 3.1)
    c.over(noise_rgb(c, rng, [(0, P(0.72)), (1, P(0.92))], 30, 2, cy=2), roof)
    c.mul(1 + 0.12 * wav * roof)
    c.mul(1.2, c.mask().rect(14, 55, 242, 55.8).arr())
    # the ground under it: shadow, dirt, glass
    gnd = np.clip((Y - 58) / 2, 0, 1) * (1 - roof * (Y < 60))
    c.over(noise_rgb(c, rng, [(0, (46, 42, 38)), (1, (72, 66, 58))], 30, 2, cy=2),
           np.maximum(gnd, c.mask().rect(0, 60, w, h).arr()))
    c.mul(1 - 0.45 * np.clip(1 - np.abs(Y - 60.5) / 2.5, 0, 1) * (X > 20) * (X < 236))
    c.over((130, 134, 132), up((rng.random((h, w)) < 0.06).astype(float), c) * (Y > 59) * 0.5)
    # the upturned wheel arches and the wheels in them
    for ax in (48.0, 204.0):
        ar = R(seed + int(ax))
        cy, tr = 4.0, 13.0                                                         # the wheel's centre, tyre radius
        arch = np.maximum(c.mask().ellipse(ax - 16.5, cy - 13, ax + 16.5, cy + 16.5).arr(),
                          c.mask().rect(ax - 16.5, -1, ax + 16.5, cy).arr())
        # rust bubbling through the paint round the lip, a stain run from it (the car is upside down: down is
        # toward the cabin)
        band = np.clip(blur(arch, 14) * 2.2 - arch * 3, 0, 1) * (Y > 9)
        fb = fbm(c.W, c.H, 40, 3, ar, cy=10) + 0.25 * band
        patch = stretch(fb, 0.72, 0.78) * band * (1 - arch)
        c.over((124, 82, 46), patch * 0.85)
        c.over((74, 46, 30), patch * (fbm(c.W, c.H, 60, 2, ar) > 0.55) * 0.7)
        c.over((104, 68, 46), blur(shift_mask(patch, 0, 2 * c.ss), 4) * (1 - patch) * (1 - arch) * 0.3)
        # the wheelhouse: dark brown-grey, deepest right under the tyre (its shadow), mud on its liner
        r = np.sqrt((X - ax) ** 2 + (Y - cy) ** 2)
        well = ramp(np.clip((r - tr) / 3.5, 0, 1), [(0, (30, 28, 26)), (1, (52, 46, 40))])
        c.over(well, arch)
        c.over((84, 72, 56), arch * stretch(nz(c, 24, 2, rng), 0.55, 0.85) * 0.4 * (r > tr))
        # the lip: rusty, a lit bead on its outer edge where it turns out
        lip = np.clip(dilate(arch, int(1.6 * c.ss)) - arch, 0, 1) * (Y > 8)
        c.over(ramp(nz(c, 30, 2, rng), [(0, (98, 62, 40)), (1, (134, 88, 54))]), lip * 0.9)
        bead = np.clip(dilate(arch, int(2.2 * c.ss)) - dilate(arch, int(1.6 * c.ss)), 0, 1) * (Y > 8)
        c.mul(1.22, bead)
        # the tyre: the tread's edge round it, the grey sidewall, the rusted steel rim and its hub
        tm = c.mask().circle(ax, cy, tr).arr()
        rr = r / tr
        c.over(ramp(rr, [(0, (70, 68, 66)), (0.6, (76, 74, 72)), (0.64, (52, 50, 49)), (0.84, (66, 64, 62)),
                         (0.9, (54, 52, 51)), (1, (44, 42, 41))]), tm)
        c.over((86, 84, 80), tm * (rr > 0.66) * (rr < 0.88) * stretch(nz(c, 20, 2, rng), 0.4, 0.8) * 0.45)
        c.mul(0.78, tm * (rr > 0.9) * (np.sin(np.arctan2(Y - cy, X - ax) * 46) > 0.2))   # the tread blocks
        c.mul(1.15, tm * (rr > 0.9) * (rr < 0.95) * (Y > cy + 4))
        rim = tm * (rr < 0.62)
        c.over(noise_rgb(c, rng, [(0, (92, 76, 62)), (1, (118, 98, 80))], 16, 2), rim)
        c.over((110, 70, 44), rim * stretch(nz(c, 16, 2, rng), 0.45, 0.75) * 0.7)  # rusting
        c.mul(0.78, rim * (rr > 0.5))
        circ(c, (64, 58, 52), ax, cy, 2.4)
        for k in range(4):
            a = math.pi * (0.15 + 0.23 * k)
            circ(c, (44, 40, 36), ax + 5.0 * math.cos(a), cy + 5.0 * math.sin(a), 1.0)
        c.over((96, 84, 66), tm * np.clip((Y - cy - 5) / 7, 0, 1) * stretch(nz(c, 14, 2, rng), 0.4, 0.85) * 0.4)
    _dirt_soft(c, rng, 0.2, 6)
    c.mul(1 + 0.03 * up(np.clip(rng.standard_normal((h, w)), -2, 2), c))
    return c.result()


@tex(22691, 'car_flipped_side_red', kind='sign')
def car_flipped_side_red():
    """A car on its roof in the red livery's paint (22500), 256x64, nose at the right; see _flipped_side."""
    return _flipped_side((130, 58, 52), 22691)


@tex(22698, 'car_flipped_side_cream', kind='sign')
def car_flipped_side_cream():
    """A car on its roof in the cream livery's paint (22620), 256x64, nose at the right; see _flipped_side."""
    return _flipped_side((190, 176, 140), 22698)


# =====================================================================================
# keep last: a tile drawn here replaces every earlier registration of it, so each is built once
# =====================================================================================

def _drop_older():
    from make_textures import TEXTURES
    mine = {e[0] for e in TEXTURES if getattr(e[3], '__module__', '') == __name__}
    TEXTURES[:] = [e for e in TEXTURES if e[0] not in mine or getattr(e[3], '__module__', '') == __name__]


_drop_older()
