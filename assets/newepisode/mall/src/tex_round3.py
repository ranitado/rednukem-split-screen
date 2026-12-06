"""STARLIGHT MALL overhaul, round 3: the car wheel, the parking structure's facade, weathered lettering signs
for the street outside and a vacant lot's dirt.  Original and procedural (no ROM pixels), lettering only, aged;
through the overhaul grade.  The car liveries themselves are repainted in tex_vehicles.py."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import blur, relief, rr_mask, circ, _fascia, _cap_strip  # noqa: F401
from tex_remake import (YX, up, nz, wash, tint, desat, streaks, stains, rust_runs, ragged, edge_of, screws, bevel,
                        noise_rgb, vtext, vletters, fit_sw, _dirt_soft, _lightbox, _vinyl, _print_text, _ghost,
                        dust_top, soft_shadow, channel_letters, hard_alpha)


# =====================================================================================
# 22604 the car wheel (replaces ROM 3952): tyre, dull steel rim and hub, nothing else
# =====================================================================================

@tex(22604, 'car_wheel', kind='sprite')
def car_wheel():
    """A car wheel seen side-on, 56x49 (drawn at the old wheel's repeats, 22 x 26, it is round again: 308 x 318
    units, radius 159), years on a dead car: the tyre's tread blocks worn but still notching its edge, the
    shoulder dark, the sidewall weathered grey-brown with a moulded ring, fine cracking and a scuffed curb-rub
    low down, mud thrown up on it; a pressed-steel rim gone dull grey, rust blooming at its lip and round the vent
    slots, brake dust caked brown, heaviest low and round the hub; the hub's five lug nuts uneven (one rusted, one
    missing, a bare stud); flattened a touch where it meets the ground.  Transparent around it; no fender, no
    arch."""
    w, h = 56, 49
    rng = R(604)
    c = Canvas(w, h)
    Y, X = YX(c)
    CX, CY, RX, RY = 28.0, 24.4, 27.6, 24.2
    u = (X - CX) / RX
    v = (Y - CY) / RY
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)
    lit = np.clip(-(u * 0.6 + v * 0.8), -1, 1)                             # light from the top left
    # the tread: blocks round the edge, the grooves between them cut a little into the outline
    blocks = 46
    ph = (ang * blocks / (2 * math.pi) + 0.15 * np.sin(ang * 7)) % 1.0
    groove = (ph < 0.3).astype(float)
    edge_r = 1.0 - 0.022 * groove
    tyre = np.clip((edge_r - r) * 60, 0, 1) * np.clip((48.6 - Y) * 2, 0, 1)
    side_t = np.clip((r - 0.6) / 0.4, 0, 1)
    rubber = ramp(side_t, [(0, (40, 39, 40)), (0.3, (52, 50, 50)), (0.62, (56, 54, 52)), (0.8, (44, 43, 43)),
                           (0.86, (36, 36, 37)), (1, (60, 58, 56))])
    c.over(rubber, tyre)
    c.mul(1 + 0.2 * lit * (r > 0.62), tyre)
    tread = np.clip((r - 0.9) * 40, 0, 1) * tyre
    c.over((64, 62, 60), tread * (1 - groove) * 0.8)                       # the worn block faces
    c.over((34, 33, 34), tread * groove * 0.85)                             # the grooves
    c.mul(1.15, tread * (1 - groove) * (lit > 0.2))
    c.over((84, 80, 76), np.clip(1 - np.abs(r - 0.775) * 70, 0, 1) * tyre * 0.45)   # the moulded ring
    cracks = c.mask()                                                       # weather checking on the sidewall
    for _ in range(26):
        a0 = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.66, 0.86)
        da = rng.uniform(0.04, 0.12)
        cracks.line([(CX + rr * RX * math.cos(a0), CY + rr * RY * math.sin(a0)),
                     (CX + (rr + rng.uniform(-0.02, 0.02)) * RX * math.cos(a0 + da), CY + (rr + rng.uniform(-0.02, 0.02)) * RY * math.sin(a0 + da))], 0.35)
    c.mul(0.72, cracks.arr() * tyre)
    bloom = stretch(nz(c, 6, 3, rng), 0.35, 0.85) * (r > 0.6) * tyre         # rubber gone brown-grey with age
    c.over((92, 84, 74), bloom * 0.35)
    curb = np.exp(-((ang - 1.15) / 0.45) ** 2) * np.clip(1 - np.abs(r - 0.8) * 9, 0, 1) * tyre   # a curb-rub, low
    c.over((112, 108, 102), curb * stretch(nz(c, 30, 2, rng), 0.3, 0.8) * 0.7)
    c.over((104, 96, 82), tyre * np.clip((v - 0.3) / 0.6, 0, 1) * stretch(nz(c, 12, 2, rng), 0.35, 0.8) * 0.5)  # mud low
    c.over((118, 116, 110), tyre * stretch(nz(c, 10, 2, rng), 0.55, 0.9) * 0.18)                            # dust
    # the rim: pressed steel, dull grey; its lip; the vent slots
    rim = np.clip((0.6 - r) * 60, 0, 1)
    dish = ramp(np.clip(r / 0.6, 0, 1), [(0, (100, 100, 100)), (0.45, (86, 86, 88)), (0.78, (110, 110, 110)),
                                        (0.9, (92, 92, 94)), (1, (70, 70, 72))])
    c.over(dish, rim)
    c.mul(1 + 0.22 * lit, rim)
    c.mul(0.68, np.clip(1 - np.abs(r - 0.57) * 40, 0, 1) * rim)                   # the rim's lip
    slots = c.mask()
    for k in range(6):                                                           # pressed vent slots
        a = k * math.pi / 3 + 0.3
        sx, sy = CX + 0.4 * RX * math.cos(a), CY + 0.4 * RY * math.sin(a)
        slots.ellipse(sx - 2.2, sy - 1.6, sx + 2.2, sy + 1.6)
    sm = slots.arr()
    c.over((36, 34, 34), sm * 0.85)
    # rust: blooming at the lip and round the slots, bleeding a little down
    lip = np.clip(1 - np.abs(r - 0.56) * 12, 0, 1) * rim
    near_slots = np.clip(blur(sm, 6) * 3 - sm, 0, 1) * rim
    rust = np.clip(lip * 0.9 + near_slots, 0, 1) * stretch(nz(c, 18, 3, rng), 0.45, 0.75)
    c.over((112, 66, 40), rust * 0.85)
    c.over((86, 50, 32), rust * (nz(c, 40, 2, rng) > 0.6) * 0.6)
    c.over((104, 70, 48), blur(shift_mask(rust, 0, c.ss), 2) * (1 - rust) * rim * 0.3)
    # brake dust: caked brown-grey, heaviest low and round the hub
    hubzone = np.clip(1 - r / 0.38, 0, 1)
    dust = stretch(nz(c, 8, 2, rng), 0.35, 0.85) * np.clip(0.3 + v + hubzone, 0, 1) * rim
    c.over((84, 74, 62), dust * 0.6)
    # the hub, five lug nuts, uneven
    hub = np.clip((0.22 - r) * 60, 0, 1)
    c.over((104, 102, 100), hub)
    c.mul(1 + 0.25 * lit, hub)
    c.over((80, 70, 58), hub * stretch(nz(c, 16, 2, rng), 0.3, 0.8) * 0.5)
    for k in range(5):
        a = k * 2 * math.pi / 5 - math.pi / 2 + rng.uniform(-0.08, 0.08)
        lx, ly = CX + 0.15 * RX * math.cos(a), CY + 0.15 * RY * math.sin(a)
        if k == 3:                                                           # missing: a bare stud
            circ(c, (52, 48, 46), lx, ly, 0.5)
            continue
        tone = ((132, 130, 126), (96, 94, 92), (118, 116, 112), None, (106, 72, 48))[k]
        circ(c, tuple(v_ * 0.7 for v_ in tone), lx + 0.25, ly + 0.25, 0.95)
        circ(c, tone, lx, ly, 0.8 + rng.uniform(-0.1, 0.12))
    circ(c, (58, 56, 54), CX, CY, 1.4)
    c.over((72, 64, 56), c.mask().circle(CX, CY, 1.4).arr() * 0.5)
    c.a = c.a * tyre
    return hard_alpha(c.result())


# =====================================================================================
# 22630 / 22631 the parking structure: one bay of the open deck, two decks per tile
# =====================================================================================

def _deck(c, rng, y0, band=20, col_x=6, car=None):
    """One deck, 64 rows from y0: a grey stained precast spandrel band, then the dark open deck behind it with a
    round column at col_x; the far side of the deck lets in a little dusk, so a car left parked there (car: (x0,
    x1)) is only a darker, soft-edged mass against it, its roof catching a faint glint in one place; no outline,
    no wheels (the parapet in front hides them)."""
    Y, X = YX(c)
    w = c.w
    dark = c.mask().rect(0, y0 + band, w, y0 + 64).arr()
    depth = np.clip((Y - (y0 + band)) / (64 - band), 0, 1)
    c.over(ramp(depth, [(0, (46, 46, 48)), (0.25, (31, 31, 33)), (1, (25, 25, 26))]), dark)
    far = np.exp(-((Y - (y0 + band + 26)) / 9.0) ** 2) * (0.6 + 0.5 * nz(c, 6, 2, rng))   # dusk through the far side
    c.over((54, 54, 60), far * dark * 0.75)
    c.over((54, 54, 56), c.mask().rect(0, y0 + band, w, y0 + band + 3).arr() * 0.8)      # the slab's underside
    for lx in (34.0, 98.0):                                                 # dead tube fittings on the soffit
        c.over((70, 70, 70), c.mask().rect(lx - 7, y0 + band + 3, lx + 7, y0 + band + 4.4).arr() * 0.7)
    if car:
        x0, x1 = car
        L = x1 - x0
        pts = [(x0 - 1, y0 + 66)]                                           # a low, irregular hump: body, then cabin
        for t in np.linspace(0, 1, 16):
            hump = 0.55 * math.exp(-((t - 0.5) / 0.22) ** 4) + 0.35 * math.exp(-((t - 0.5) / 0.42) ** 2)
            pts.append((x0 + L * t, y0 + 58 - 12 * hump + rng.uniform(-0.7, 0.7)))
        pts.append((x1 + 1, y0 + 66))
        body = blur(c.mask().poly(pts).arr(), 3)
        c.over((20, 20, 22), body * 0.85)
        roof = np.clip(body - shift_mask(body, 0, c.ss), 0, 1) * np.exp(-((X - (x0 + L * 0.42)) / (L * 0.12)) ** 2)
        c.over((80, 80, 86), roof * 0.8)                                    # one faint glint along the roof
        c.over((74, 74, 80), c.mask().ellipse(x0 + L * 0.62, y0 + 49.2, x0 + L * 0.62 + 1.6, y0 + 50.2).arr() * 0.7)
    for dx in (0, -w, w):                                                   # the round column (wraps)
        cm = c.mask().rect(col_x + dx, y0 + band, col_x + dx + 8, y0 + 64).arr()
        t = np.clip((X - (col_x + dx)) / 8, 0, 1)
        c.over(ramp(t, [(0, (66, 66, 66)), (0.3, (120, 118, 112)), (0.7, (84, 82, 80)), (1, (46, 46, 48))]), cm)
        c.mul(0.8, cm * np.clip(1 - (Y - (y0 + band)) / 6, 0, 1))                       # the slab's shade at its head
        c.over((76, 66, 58), cm * stretch(nz(c, 30, 2, rng, cy=2), 0.55, 0.85) * np.clip(1 - (Y - (y0 + band)) / 20, 0, 1) * 0.5)
    sp = c.mask().rect(0, y0, w, y0 + band).arr()
    c.over(noise_rgb(c, rng, [(0, (112, 110, 104)), (1, (138, 136, 128))], 12, 3), sp)
    c.mul(1.15, c.mask().rect(0, y0, w, y0 + 1.5).arr())                         # the cap
    c.mul(0.75, c.mask().rect(0, y0 + band - 1.2, w, y0 + band).arr())           # the drip edge
    for jx in (0, 64):
        c.mul(0.8, c.mask().rect(jx, y0, jx + 0.6, y0 + band).arr())             # precast joints
    streaks(c, rng, 0.6, 40, colour=(0.6, 0.6, 0.6), top=y0, m=sp)
    foot = stretch(nz(c, 56, 2, rng, cy=3), 0.55, 0.8) * np.clip((Y - (y0 + band * 0.35)) / (band * 0.65), 0, 1)
    c.mul(1 - 0.45 * foot * sp)                                                 # dark water streaks down to the drip edge
    runs = stretch(nz(c, 48, 2, rng, cy=2), 0.6, 0.85) * np.clip(1 - (Y - (y0 + band)) / 14, 0, 1) * dark
    c.over((70, 66, 60), runs * 0.4)                                            # rain runs off its foot
    c.over((150, 146, 136), sp * stretch(nz(c, 40, 2, rng), 0.7, 0.85) * 0.4)  # efflorescence
    return sp


def _park_bay(seed, p_panel):
    w, h = 128, 128
    rng = R(seed)
    c = Canvas(w, h)
    _deck(c, rng, 0, col_x=4, car=(40, 100) if not p_panel else None)
    _deck(c, rng, 64, col_x=4, car=None if not p_panel else (30, 92))
    if p_panel:                                                             # a big square panel bolted to the spandrel
        x0, y0, x1, y1 = 45, 3, 83, 41
        c.over((60, 60, 62), c.mask().rect(x0 - 0.8, y0 - 0.8, x1 + 0.8, y1 + 0.8).arr())
        pm = c.mask().rect(x0, y0, x1, y1).arr()
        c.over((58, 76, 104), pm)
        c.mul(0.84 + 0.26 * nz(c, 4, 2, rng), pm)
        c.over((196, 196, 190), vtext(c, 'P', 64.6, 7.5, 5.0, 4.0, 4.6) * pm)
        wash(c, 0.42 * pm * (0.6 + 0.6 * nz(c, 3, 2, rng)), (150, 152, 150))  # sun-faded, chalky
        streaks(c, rng, 0.35, 24, colour=(0.7, 0.68, 0.64), top=y0, m=pm)
        c.mul(0.82, c.mask().rect(x0, y1 - 1.2, x1, y1).arr())
        screws(c, [(x0 + 1.6, y0 + 1.6), (x1 - 1.6, y0 + 1.6), (x0 + 1.6, y1 - 1.8), (x1 - 1.6, y1 - 1.8)], (84, 78, 70), 0.6)
        rust_runs(c, rng, [(x0 + 1.6, y1 - 1.8), (x1 - 1.6, y1 - 1.8), (x0 + 1.6, y0 + 1.6)], length=9, k=0.4, width=0.6)
    _dirt_soft(c, rng, 0.15, 4)
    return c.result()


@tex(22630, 'park_deck_bay', kind='wall')
def park_deck_bay():
    """The parking structure's facade, 128x128, one bay seamless across: two decks, each a grey stained
    precast spandrel band (rain runs, efflorescence, a dark drip edge) over the dark open deck behind it with a
    round column at the left and, on the upper deck, a car's faint shape in the dark."""
    return _park_bay(630, False)


@tex(22631, 'park_deck_bay_p', kind='wall')
def park_deck_bay_p():
    """The same bay with a big faded blue P panel bolted on the upper spandrel, rust running from its bolts."""
    return _park_bay(631, True)


# =====================================================================================
# broken glass and acrylic: an irregular crack that wanders from an edge and forks (no star, no round hole)
# =====================================================================================

def _crack_paths(rng, x, y, a, length, step=(1.6, 3.2), wander=0.32, fork=0.22, depth=2, out=None):
    """Polylines of a crack that starts at (x, y) heading a (radians) and runs about `length` final px, turning
    a little at every step and now and then forking off a thinner, shorter branch.  Returns [(points, width)]."""
    out = [] if out is None else out
    pts = [(x, y)]
    run, k = 0.0, 0
    width = 0.42 if depth >= 2 else (0.34 if depth == 1 else 0.28)
    while run < length:
        s = rng.uniform(*step)
        a += rng.normal(0, wander)
        x, y = x + s * math.cos(a), y + s * math.sin(a)
        pts.append((x, y))
        run += s
        k += 1
        if depth > 0 and k > 1 and rng.random() < fork:
            side = rng.choice((-1, 1))
            _crack_paths(rng, x, y, a + side * rng.uniform(0.45, 1.1), (length - run) * rng.uniform(0.3, 0.7),
                         step, wander * 1.1, fork * 0.7, depth - 1, out)
    out.append((pts, width))
    return out


def _crack_mask(c, paths):
    md = c.mask()
    for pts, wd in paths:
        md.line(pts, wd)
    return md.arr()


# =====================================================================================
# 22632-22636 street signs, weathered, lettering only
# =====================================================================================

@tex(22632, 'sign_coin_laundry', kind='sign')
def sign_coin_laundry():
    """COIN LAUNDRY, 128x32: a dead lightbox band, the blue acrylic bleached to chalky slate, cream letters, the
    second N's vinyl gone (a ghost left), grime along the frame, rain runs."""
    w, h = 128, 32
    rng = R(632)
    c = Canvas(w, h, bg=(40, 40, 42))
    face = _lightbox(c, rng, 0, 0, w, h, (48, 70, 108), (108, 108, 106), 2.0, 0.35)
    _vinyl(c, rng, 'COIN LAUNDRY', 64, 7, 2.15, 2.9, 2.0, (216, 210, 186), spacing=1.25, missing=(8,), m=face,
           ghost=(56, 78, 118), ghost_k=0.6)
    streaks(c, rng, 0.35, 30, colour=(0.66, 0.63, 0.58), top=2)
    screws(c, [(3, 16), (125, 16)], (86, 84, 80), 0.6)
    rust_runs(c, rng, [(3, 16), (125, 16)], length=8, k=0.4, width=0.6)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22633, 'sign_liquor', kind='sign')
def sign_liquor():
    """LIQUOR, 64x32: a dead red lightbox, the acrylic sun-faded to a chalky brick pink (palest at the top),
    white vinyl letters, flaking; the I's vinyl gone, leaving its outline in deeper, less faded red; the face
    broken at the lower left (a shard missing, the dark inside and a dead tube showing) with a crack wandering
    off from it across the face and forking; grime along the frame, rain runs, dead bugs in the bottom."""
    w, h = 64, 32
    rng = R(633)
    c = Canvas(w, h, bg=(40, 40, 42))
    Y, X = YX(c)
    face = _lightbox(c, rng, 0, 0, w, h, (136, 48, 42), (70, 70, 72), 2.0, 0.42)
    wash(c, (0.16 + 0.2 * np.clip(1 - Y / h, 0, 1)) * stretch(nz(c, 5, 3, rng), 0.2, 0.8) * face, (190, 160, 150))
    _vinyl(c, rng, 'LIQUOR', 32, 8, 1.95, 2.6, 1.9, (214, 208, 194), spacing=1.25, missing=(1,), m=face,
           ghost=(108, 30, 28), ghost_k=0.95)
    # the break: a shard gone at the lower left, the lightbox's dark inside and its dead tube behind it
    hole = c.mask().poly([(2, 30), (2, 22.5), (4.6, 20.8), (6.2, 23.4), (9.4, 24.6), (8.6, 27.4), (11.5, 30)]).arr() * face
    c.over((22, 20, 22), hole)
    c.over((92, 92, 88), c.mask().rect(0, 25.4, 14, 27.0).arr() * hole)                  # the tube, grey with dust
    c.over((52, 50, 50), c.mask().rect(0, 27.0, 14, 27.6).arr() * hole)
    c.over((196, 168, 160), np.clip(dilate(hole, c.ss // 2) - hole, 0, 1) * face * 0.7)   # the broken edge
    paths = _crack_paths(rng, 9.4, 24.6, -0.12, 44, wander=0.22, fork=0.22)
    paths += _crack_paths(rng, 4.6, 20.8, -1.35, 13, fork=0.3, depth=1)
    paths += _crack_paths(rng, 8.6, 27.4, 0.1, 16, fork=0.2, depth=1)
    for i, (pts, wd) in enumerate(paths):
        paths[i] = (pts, wd + 0.3)
    cm = _crack_mask(c, paths) * face * (1 - hole)
    c.over((226, 204, 196), cm * 0.85)
    c.mul(0.82, shift_mask(cm, c.ss // 2, c.ss // 2) * (1 - cm) * face)                    # the step across the crack
    streaks(c, rng, 0.42, 20, colour=(0.62, 0.58, 0.52), top=2)
    c.mul(1 - 0.3 * np.clip((Y - 20) / 10, 0, 1) * stretch(nz(c, 10, 3, rng), 0.3, 0.8))   # grime low
    _dirt_soft(c, rng, 0.32, 4)
    return c.result()


@tex(22634, 'sign_pawn', kind='sign')
def sign_pawn():
    """PAWN, 64x32: a painted steel sign, gold letters on dark green enamel, the enamel chalky and chipped to
    rust round the edges and the bolt holes, the W half flaked away, rust running down."""
    w, h = 64, 32
    rng = R(634)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (34, 56, 44)), (1, (46, 70, 54))], 20, 3))
    _vinyl(c, rng, 'PAWN', 32, 6, 2.7, 3.2, 2.5, (186, 156, 92), spacing=1.3, peel=(3,), ghost=(40, 64, 50), ghost_k=0.6)
    chip = (nz(c, 30, 3, rng) > 0.6).astype(float)
    edge = np.clip(1 - c.mask().rect(2.5, 2.5, w - 2.5, h - 2.5).arr(), 0, 1)
    rim = chip * edge
    for (sx, sy) in ((4, 4), (60, 4), (4, 28), (60, 28)):
        rim = np.maximum(rim, c.mask().circle(sx, sy, 2.2).arr() * chip)
    c.over(noise_rgb(c, rng, [(0, (90, 60, 40)), (1, (122, 88, 60))], 40, 2), rim)
    screws(c, [(4, 4), (60, 4), (4, 28), (60, 28)], (70, 66, 60), 0.6)
    rust_runs(c, rng, [(4, 5), (60, 5)], length=10, k=0.45, width=0.7)
    wash(c, 0.25 * (0.7 + 0.5 * nz(c, 3, 2, rng)), (170, 170, 160))
    streaks(c, rng, 0.3, 20, colour=(0.7, 0.66, 0.6), top=0)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22635, 'sign_for_lease', kind='sign')
def sign_for_lease():
    """FOR LEASE, 64x32: an agent's board that has hung in the sun for years: the white card yellowed to an old
    cream, the red lettering and bands bleached to a pale salmon (patchy, palest at the top), CALL and the blank
    line where the phone number was meant to go nearly gone; water stains blooming up from the bottom with brown
    tide lines, rain runs, grime, tape residue, and the lower right corner torn away to the brown corrugated
    board underneath, the paper fibre white along the tear."""
    w, h = 64, 32
    rng = R(635)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (186, 174, 140)), (1, (204, 192, 158))], 16, 3))
    red = (168, 92, 80)
    c.over(red, c.mask().rect(0, 0, w, 2.5).arr())
    c.over(red, c.mask().rect(0, h - 2.5, w, h).arr())
    _print_text(c, rng, 'FOR LEASE', 5, (164, 78, 66), width_px=56, sh=1.9, width=1.5, x=32)
    _print_text(c, rng, 'CALL', 20.5, (96, 92, 92), sw=0.8, sh=0.85, width=0.7, x=12, k=0.8)
    c.over((96, 92, 92), c.mask().rect(22, 25.4, 58, 26).arr() * 0.6)          # the blank line
    # the sun: the red bleached toward a pale salmon in blotches, most at the top; the card yellowed
    wash(c, (0.25 + 0.25 * np.clip(1 - Y / h, 0, 1)) * stretch(nz(c, 4, 3, rng), 0.15, 0.85), (204, 172, 150))
    tint(c, 0.25 * nz(c, 3, 2, rng), (1.0, 0.94, 0.8))
    for (tx, ty) in ((2, 3), (62, 3)):
        c.over((168, 150, 104), c.mask().rect(tx - 2, ty - 1.5, tx + 2, ty + 1.5).arr() * 0.5)
    stains(c, rng, 0.45, 3, bloom=(176, 156, 112), tide=(116, 92, 60), lo=0.5, m=np.clip((Y - 12) / 16, 0, 1))
    stains(c, rng, 0.3, 2, bloom=(170, 150, 106), tide=(120, 96, 62), lo=0.6)
    streaks(c, rng, 0.38, 20, colour=(0.68, 0.62, 0.52), top=0)
    # the torn corner: the card gone, the corrugated board under it; white fibre along the tear
    tear = ragged(c, c.mask().poly([(45, 32), (64, 32), (64, 16.5), (61.5, 19.5), (60.5, 18.5), (57, 22.5), (55.5, 22),
                                    (53, 26.5), (50.5, 26), (48.5, 29.5)]).arr(), rng, 1, 0.9, 50)
    flutes = 0.84 + 0.16 * np.sin(X * 2 * math.pi / 1.8)
    c.over(noise_rgb(c, rng, [(0, (104, 86, 62)), (1, (128, 108, 80))], 8, 2) * flutes[..., None], tear)
    c.over((214, 206, 184), np.clip(dilate(tear, c.ss // 2 + 1) - tear, 0, 1) * 0.85)
    c.mul(1 - 0.3 * np.clip((Y - 18) / 14, 0, 1) * stretch(nz(c, 10, 3, rng), 0.3, 0.8))   # grime low
    _dirt_soft(c, rng, 0.32, 4)
    return c.result()


@tex(22636, 'road_closed_board', kind='sign')
def road_closed_board():
    """ROAD CLOSED, 128x32: a barricade board: white with orange reflective diagonal stripes at both ends, black
    letters in the middle; the white gone grey, the sheeting scuffed and peeled at the edges, mud splashed low.
    Round 3: the orange chevrons sun-faded and patchy, more grime."""
    w, h = 128, 32
    rng = R(636)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (186, 184, 176)), (1, (204, 202, 194))], 16, 3))
    for (x0, x1, sgn) in ((0, 15, 1), (113, 128, -1)):
        zone = c.mask().rect(x0, 0, x1, h).arr()
        stripe = (np.floor(((X if sgn > 0 else -X) + Y) / 7) % 2 == 0).astype(float)
        c.over((186, 110, 60), zone * stripe)
        c.mul(0.92 + 0.12 * nz(c, 20, 2, rng), zone * stripe)
        wash(c, 0.3 * stretch(nz(c, 6, 3, rng), 0.2, 0.9) * zone * stripe, (184, 164, 140))   # sun-faded sheeting
    sw = fit_sw('ROAD CLOSED', 94, 1.15)                           # bold condensed: strokes wide enough to stay solid
    c.over((40, 40, 42), vtext(c, 'ROAD CLOSED', 64, 7, sw, 3.0, 2.5, spacing=1.15))
    scuff = (nz(c, 40, 3, rng) > 0.66).astype(float) * np.clip(1 - c.mask().rect(3, 3, w - 3, h - 3).arr() + (nz(c, 6, 2, rng) > 0.75), 0, 1)
    c.over((150, 148, 140), scuff * 0.7)
    sc = c.mask()
    for _ in range(16):
        sx, sy = rng.uniform(0, w), rng.uniform(2, h - 2)
        sc.line([(sx, sy), (sx + rng.uniform(-8, 8), sy + rng.uniform(-1.5, 1.5))], 0.35)
    c.over((120, 118, 112), sc.arr() * 0.5)
    c.over((110, 96, 76), stretch(nz(c, 12, 3, rng), 0.45, 0.85) * np.clip((Y - 20) / 12, 0, 1) * 0.55)
    streaks(c, rng, 0.3, 40, colour=(0.7, 0.66, 0.6), top=0)
    desat(c, 0.2)
    _dirt_soft(c, rng, 0.28, 4)
    return c.result()


# =====================================================================================
# 22637 a vacant lot: dirt, gravel and dry weeds
# =====================================================================================

@tex(22637, 'dirt_lot')
def dirt_lot():
    """A vacant lot's ground, 64x64, seamless both ways: packed grey-brown dirt, scattered gravel and a few
    bigger stones with their shadows, a faint tyre rut, dry weed tufts and dead grass, low saturation."""
    w = h = 64
    rng = R(637)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(ramp(stretch(0.6 * nz(c, 4, 3, rng) + 0.4 * nz(c, 16, 2, rng), 0.25, 0.8),
                   [(0, (84, 76, 64)), (0.5, (100, 92, 78)), (1, (116, 108, 94))]))
    rut = np.exp(-((((X + 0.25 * Y) % 64) - 40) / 3.5) ** 2)
    c.mul(1 - 0.12 * rut)
    g = c.mask()
    for _ in range(170):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.45, 0.95)
        for dx in (-w, 0, w):
            for dy in (-h, 0, h):
                if -2 < x + dx < w + 2 and -2 < y + dy < h + 2:
                    g.circle(x + dx, y + dy, r)
    gm = g.arr()
    c.over((140, 134, 120), gm * 0.8)
    c.over((50, 46, 40), np.clip(shift_mask(gm, c.ss // 2, c.ss // 2) - gm, 0, 1) * 0.6)
    for _ in range(14):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        rx, ry = rng.uniform(1.2, 2.4), rng.uniform(0.9, 1.8)
        tone = rng.uniform(130, 160)
        for dx in (-w, 0, w):
            for dy in (-h, 0, h):
                if -3 < x + dx < w + 3 and -3 < y + dy < h + 3:
                    sm = c.mask().ellipse(x + dx - rx, y + dy - ry, x + dx + rx, y + dy + ry).arr()
                    c.over((0, 0, 0), np.clip(shift_mask(sm, c.ss, c.ss) - sm, 0, 1) * 0.35)
                    c.over((tone, tone * 0.96, tone * 0.9), sm)
                    c.mul(1.15, np.clip(sm - shift_mask(sm, c.ss // 2, c.ss // 2), 0, 1))
    wm = c.mask()
    tufts = c.mask()
    for _ in range(11):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        for dx in (-w, 0, w):
            for dy in (-h, 0, h):
                tufts.ellipse(x + dx - 1.6, y + dy - 0.9, x + dx + 1.6, y + dy + 1.1)
        for k in range(int(rng.integers(8, 14))):
            a = rng.uniform(-2.7, -0.45)
            L = rng.uniform(2.0, 5.0)
            for dx in (-w, 0, w):
                for dy in (-h, 0, h):
                    if -4 < x + dx < w + 4 and -4 < y + dy < h + 4:
                        wm.line([(x + dx, y + dy), (x + dx + L * math.cos(a), y + dy + L * math.sin(a))], 0.45)
    wk = np.maximum(wm.arr(), tufts.arr() * 0.8)
    c.over((0, 0, 0), np.clip(shift_mask(wk, c.ss // 2, c.ss // 2) - wk, 0, 1) * 0.25)
    c.over(ramp(nz(c, 8, 2, rng), [(0, (62, 70, 42)), (1, (104, 98, 60))]), wk)
    damp = stretch(nz(c, 3, 3, rng), 0.6, 0.8)
    c.mul(1 - 0.18 * damp)
    c.over((150, 140, 116), stretch(nz(c, 6, 3, rng), 0.6, 0.85) * 0.2)
    return c.result()


# =====================================================================================
# 22638-22639 a shop window at dusk (EXT-16): the glass picks up the sky and the street, not a black hole
# =====================================================================================

def _shop_glass(seed, cracked):
    """A shop's plate glass in a dark bronze aluminium frame, 64x128 (drawn 448 x 896): the dusk sky reflected
    as a plain soft gradient, two soft diagonal reflection bands, the empty shop only just showing through low
    down (shelf lines, a counter); a film of dust thickest at the bottom, rain runs, a transom bar and a kick
    plate.  cracked: the pane broken at its lower left corner (a shard gone, the dark shop showing through), the
    cracks running out from the impact there in long and short radial lines of uneven brightness.  No lettering,
    no light inside.  Round 4 (TEX-159): the stepped roofline reflected in every transom read as a painted city
    and is gone: only the sky's gradient, and it differs between the two panes (the whole one a grey-violet
    warming toward a dusty rose low in the transom, the cracked one a cooler slate going to a pale grey-blue)."""
    w, h = 64, 128
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    t = Y / h
    if not cracked:
        stops = [(0, (114, 112, 136)), (0.17, (124, 114, 126)), (0.36, (90, 88, 104)), (0.62, (62, 63, 76)),
                 (1, (48, 49, 56))]
    else:
        stops = [(0, (100, 108, 126)), (0.2, (118, 124, 134)), (0.4, (84, 88, 102)), (0.64, (60, 63, 74)),
                 (1, (47, 49, 55))]
    c.put_rgb(ramp(np.clip(t + 0.04 * (nz(c, 3, 2, rng) - 0.5) + 0.012 * (X - w / 2) / w, 0, 1), stops))
    # the inside, barely: two shelf lines and a counter, darker than the glass round them
    for yy in (66, 86):
        c.over((36, 37, 42), c.mask().rect(5, yy, 59, yy + 2.5).arr() * 0.45)
    c.over((38, 39, 44), c.mask().rect(8, 98, 44, 120).arr() * 0.4)
    # reflections: two soft diagonal bands, strongest high up
    d = X * 0.6 + Y
    band = 0.32 * np.exp(-((d - 50) / 7.0) ** 2) + 0.22 * np.exp(-((d - 68) / 2.6) ** 2)
    c.over((158, 156, 172), np.clip(band * np.clip(1.25 - t * 1.4, 0, 1), 0, 1))
    hole = None
    if cracked:
        glass = c.mask().rect(3, 32.5, w - 3, h - 10).arr()
        hole = c.mask().poly([(2, 119), (2, 104.5), (5.2, 102.8), (7.0, 106.4), (10.6, 107.6), (9.4, 112.2),
                              (13.8, 115.0), (15.2, 119)]).arr() * glass
        c.over((26, 26, 30), hole)                                          # the dark shop through the gap
        c.over((40, 40, 46), c.mask().rect(0, 112, 20, 113.2).arr() * hole * 0.8)   # a shelf edge inside
        # radial cracks from the impact at the gap's edge: long and short lines fanning up and right (and two short
        # ones back to the frame), each nearly straight, its brightness uneven along it and from line to line
        ix, iy = 9.0, 107.0
        ck = blank_mask(c)
        for k, a in enumerate(np.linspace(-1.72, 0.18, 10) + rng.uniform(-0.09, 0.09, 10)):
            L = rng.uniform(16, 74) if k % 3 else rng.uniform(46, 90)
            md = c.mask()
            x, y, aa, run = ix, iy, a, 0.0
            pts = [(x, y)]
            while run < L:
                s = rng.uniform(2.0, 4.0)
                aa += rng.normal(0, 0.07)
                x, y = x + s * math.cos(aa), y + s * math.sin(aa)
                pts.append((x, y))
                run += s
            md.line(pts, rng.uniform(0.4, 0.6))
            if rng.random() < 0.5:                                          # a short fork off it
                j = int(rng.integers(1, max(2, len(pts) - 1)))
                fa = aa + rng.choice((-1, 1)) * rng.uniform(0.4, 0.8)
                fx, fy = pts[j]
                md.line([(fx, fy), (fx + 9 * math.cos(fa), fy + 9 * math.sin(fa))], 0.35)
            dist = np.sqrt((X - ix) ** 2 + (Y - iy) ** 2)
            along = np.clip(1.15 - dist / L, 0.2, 1) * (0.7 + 0.3 * nz(c, 12, 2, rng))
            ck = np.maximum(ck, md.arr() * rng.uniform(0.45, 1.0) * along)
        for a in (2.3, 2.75):
            ck = np.maximum(ck, c.mask().line([(ix, iy), (ix + 9 * math.cos(a), iy + 9 * math.sin(a))], 0.45).arr() * 0.6)
        ck = ck * glass * (1 - hole)
        c.over((190, 190, 200), ck * 0.85)
        c.mul(0.86, shift_mask((ck > 0.25).astype(float), c.ss // 2, c.ss // 2) * (ck < 0.25) * glass)
        c.over((196, 196, 204), np.clip(dilate(hole, c.ss // 2) - hole, 0, 1) * glass * 0.8)   # the broken edge
    # dust film (thickest low), rain runs, smears
    wash(c, 0.28 * np.clip(t * 1.3 - 0.15, 0, 1) * (0.6 + 0.6 * nz(c, 6, 3, rng)), (120, 116, 106))
    streaks(c, rng, 0.25, 24, colour=(0.85, 0.83, 0.8), top=34)
    _dirt_soft(c, rng, 0.18, 5)
    if hole is not None:                                                    # the gap carries no film
        c.over((20, 20, 24), hole * 0.9)
        c.over((40, 40, 46), c.mask().rect(0, 112, 20, 113.2).arr() * hole * 0.8)
        c.over((180, 180, 190), np.clip(dilate(hole, c.ss // 2) - hole, 0, 1) * c.mask().rect(3, 32.5, w - 3, h - 10).arr() * 0.7)
    # the frame: dark bronze aluminium, a transom bar, a kick plate; dulled and scratched
    fr = c.mask()
    fr.rect(0, 0, w, 3).rect(0, h - 10, w, h).rect(0, 0, 3, h).rect(w - 3, 0, w, h).rect(0, 30, w, 32.5)
    fm = fr.arr()
    c.over(ramp(nz(c, 10, 2, rng), [(0, (46, 40, 34)), (1, (66, 58, 48))]), fm)
    c.mul(1.25, c.mask().rect(0, h - 10, w, h - 9).rect(0, 30, w, 30.8).arr())       # the lit top edges
    c.mul(0.7, c.mask().rect(3, 3, w - 3, 4).rect(3, 32.5, w - 3, 33.5).arr())       # the shadows under them
    c.over((92, 86, 76), fm * stretch(nz(c, 16, 2, rng), 0.7, 0.95) * 0.5)              # scuffs
    return c.result()


@tex(22638, 'glass_dusk')
def glass_dusk():
    return _shop_glass(638, False)


@tex(22639, 'glass_dusk_cracked')
def glass_dusk_cracked():
    return _shop_glass(639, True)


# =====================================================================================
# 22640 an empty SUGAR RUSH bin (the same use and size as 22288)
# =====================================================================================

@tex(22640, 'candy_bin_empty')
def candy_bin_empty():
    """An emptied candy bin's tray seen from above, 64x64 floor, seamless both ways (the sloped bin tops, 8-16
    units a texel): dark brown-grey moulded plastic, scuffed; pale sugar bloom and darker sticky rings where sweets
    sat and melted; a scatter of crumbs and sugar grains, one leftover sweet, two stray twist wrappers (one
    crumpled, one flattened), all under a patchy grey film of dust."""
    from tex_remake import _stamp, _candy_polys, _bar_poly, _ell_pts, _faded, CANDY_MUTED
    w, h = 64, 64
    rng = R(640)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (40, 37, 35)), (1, (54, 50, 46))], 6, 3))
    c.mul(0.94 + 0.08 * nz(c, 32, 2, rng))                                   # the moulding's fine pebble
    for _ in range(26):                                                     # scuffs and scratches
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(0, math.pi), rng.uniform(1.5, 5)
        _stamp(c, x, y, [_bar_poly(-L / 2 * math.cos(a), -L / 2 * math.sin(a), L / 2 * math.cos(a), L / 2 * math.sin(a), 0.35)],
               (92, 86, 80), R=4, lit=False, alpha=rng.uniform(0.25, 0.5))
    for _ in range(7):                                                      # sticky rings and sugar bloom
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        rx, ry = rng.uniform(1.6, 3.2), rng.uniform(1.2, 2.6)
        pts = [(rx * rng.uniform(0.8, 1.15) * math.cos(t), ry * rng.uniform(0.8, 1.15) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
        if rng.random() < 0.55:
            _stamp(c, x, y, [pts], (30, 24, 22), R=5, lit=False, alpha=0.35)
        else:
            _stamp(c, x, y, [pts], (104, 98, 88), R=5, lit=False, alpha=0.25)
    pal = [_faded(p, 0.2) for p in CANDY_MUTED]
    # two stray wrappers: a crumpled twist (crinkled facets) and a flattened one, each with a soft shadow
    for (x, y, sz, crumple, colr) in ((18.5, 40.0, 1.0, True, pal[2]), (47.0, 14.0, 1.15, False, pal[0])):
        a = rng.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        nx, ny = -sa, ca
        body = [((2.0 * math.cos(t) * ca - 1.5 * math.sin(t) * sa) * sz * rng.uniform(0.75, 1.15),
                 (2.0 * math.cos(t) * sa + 1.5 * math.sin(t) * ca) * sz * rng.uniform(0.75, 1.15))
                for t in np.linspace(0, 2 * math.pi, 11, endpoint=False)]
        polys = [body]
        for sg in (-1, 1):
            bx, by = sg * 1.6 * sz * ca, sg * 1.6 * sz * sa
            ex, ey = sg * 4.2 * sz * ca, sg * 4.2 * sz * sa
            fan = [(bx + 0.4 * sz * nx, by + 0.4 * sz * ny)]
            for k, t in enumerate(np.linspace(1, -1, 5)):
                back = 0.0 if k % 2 == 0 else 0.6 * sz
                wd = 1.6 * sz if k % 2 == 0 else 1.1 * sz
                fan.append((ex + t * wd * nx - sg * back * ca, ey + t * wd * ny - sg * back * sa))
            fan.append((bx - 0.4 * sz * nx, by - 0.4 * sz * ny))
            polys.append(fan)
        _stamp(c, x, y, polys, colr, R=7, ao=0.55, hi=0.0, edge=0.7)
        for _ in range(9 if crumple else 4):                                 # crinkles catching the light
            fx, fy = rng.uniform(-3.5, 3.5), rng.uniform(-1.2, 1.2)
            px, py = x + fx * ca - fy * sa, y + fx * sa + fy * ca
            _stamp(c, px, py, [_ell_pts(0, 0, rng.uniform(0.4, 0.8), rng.uniform(0.25, 0.45), rng.uniform(0, 3), 6)],
                   tuple(np.minimum(col(colr) * 1.2 + 34, 255)), R=3, lit=False, alpha=0.6)
            px, py = x + (fx + 0.6) * ca - (fy + 0.5) * sa, y + (fx + 0.6) * sa + (fy + 0.5) * ca
            _stamp(c, px, py, [_ell_pts(0, 0, rng.uniform(0.3, 0.6), 0.25, rng.uniform(0, 3), 6)],
                   tuple(col(colr) * 0.6), R=3, lit=False, alpha=0.5)
    _stamp(c, 39.0, 47.5, _candy_polys('drop', rng, 1.2), pal[6], ao=0.5, hi=0.6)   # one sweet left behind
    for _ in range(70):                                                     # crumbs: broken candy and sugar
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        r = rng.uniform(0.35, 0.8)
        colr = pal[int(rng.integers(len(pal)))] if rng.random() < 0.55 else (150, 142, 126)
        pts = [(r * rng.uniform(0.6, 1.2) * math.cos(t), r * rng.uniform(0.6, 1.2) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 5, endpoint=False)]
        _stamp(c, x, y, [pts], colr, R=2, lit=r > 0.6, ao=0.3 if r > 0.6 else 0.0, hi=0.3, alpha=0.9)
    # dust: a patchy grey film, thicker in drifts toward the low edge of the tray
    drift = stretch(nz(c, 4, 3, rng), 0.25, 0.85)
    wash(c, 0.1 + 0.28 * drift, (120, 114, 104))
    c.over((150, 144, 132), up((rng.random((h, w)) < 0.012).astype(float), c) * 0.15)
    _dirt_soft(c, rng, 0.12, 4)
    return c.result()


# =====================================================================================
# 22641 a dead indoor palm's crown, seen from the side (two crossed wall sprites on the trunk)
# =====================================================================================

NCOL[22641] = 16


@tex(22641, 'palm_crown_dead', kind='sprite')
def palm_crown_dead():
    """The crown of a dead food-court palm seen from the side, 64x48 sprite (transparent round it; two crossed
    two-sided wall sprites sit on a trunk): dry fronds leaving one point near the top and drooping, the ones
    toward or away from the eye foreshortened and hanging nearly straight, none longer than the crown is tall;
    their leaflets hang in brown and dry olive, many broken off; two fronds snapped part-way and hanging down from
    the break, one a bare stub.  A fibrous knot of frond bases at the centre (about 9 rows down; the frond tips
    reach the bottom row).  Colours from 22467 / 22468."""
    w, h = 64, 48
    rng = R(641)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, cy = 32.0, 10.0
    leaf_dead = [(92, 80, 64), (118, 104, 84), (76, 66, 54), (84, 72, 58), (104, 92, 74)]
    leaf_olive = [(92, 90, 60), (110, 104, 70), (80, 78, 54)]
    rib_c = (120, 106, 84)
    allm = blank_mask(c)
    # fronds back to front: (start angle from the horizontal, - up; side; foreshortening; length; how far it bends
    # down; snapped at t).  Dead fronds leave the crown low and hang: a mop, not an umbrella of arcs.
    fronds = [(-22, -1, 0.85, 42, 1.0, None), (-18, 1, 0.9, 43, 1.0, None), (-45, -1, 0.5, 36, 1.0, None),
              (-42, 1, 0.55, 37, 1.0, None), (-80, -1, 0.35, 13, 0.6, None), (-78, 1, 0.3, 12, 0.6, None),
              (-8, -1, 0.85, 40, 1.0, 0.5), (-4, 1, 0.95, 41, 1.0, None), (-60, 1, 0.3, 34, 1.0, None),
              (-58, -1, 0.3, 35, 1.0, None), (6, -1, 0.9, 34, 0.95, None), (10, 1, 0.75, 36, 0.95, 0.55),
              (24, -1, 0.5, 30, 0.9, None), (30, 1, 0.55, 31, 0.9, None), (-25, 1, 0.8, 9, 0.2, 'stub'),
              (-10, -1, 0.3, 36, 1.0, None)]
    n = len(fronds)
    for i, (ang, side, fs, L, bend, snap) in enumerate(fronds):
        depth = i / (n - 1)                                                 # 0 at the back .. 1 at the front
        ang += rng.uniform(-6, 6)
        L *= rng.uniform(1.0, 1.14)
        pts = [[cx + side * rng.uniform(0, 2), cy + rng.uniform(-1, 1)]]
        ds = L / 17.0
        for k in range(1, 18):                                              # the rib leaves the crown, then hangs
            u = k / 17.0
            a = math.radians(ang + (90 - ang) * bend * u ** 0.9 + rng.uniform(-4, 4))
            pts.append([pts[-1][0] + side * fs * math.cos(a) * ds, pts[-1][1] + math.sin(a) * ds])
        if isinstance(snap, float):                                         # snapped: the rest hangs from the break
            kb = int(len(pts) * snap)
            bx, by = pts[kb]
            rest = L * (1 - snap) * 0.85
            for j, t in enumerate(np.linspace(0, 1, len(pts) - kb)):
                pts[kb + j] = [bx + side * 1.2 * t, by + rest * t]
        elif snap == 'stub':
            pts = pts[:8]
        shade_k = 0.8 + 0.28 * depth
        rib = c.mask().line([tuple(p) for p in pts], 0.8 if snap != 'stub' else 1.4).arr()
        c.over(tuple(col(rib_c) * shade_k * 0.92), rib)
        # leaflets: off both sides of the rib at 35-70 degrees to it, pulled down by their own weight, shorter
        # toward the tip, many broken off; drawn over the rib so it shows only in places
        lm_all = blank_mask(c)
        for j in range(1, len(pts) - 1):
            px, py = pts[j]
            t = j / (len(pts) - 1)
            tx, ty = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
            tl = max(1e-6, math.hypot(tx, ty))
            tx, ty = tx / tl, ty / tl
            for sg in (-1, 1):
                if rng.random() < 0.1 + 0.22 * t or snap == 'stub':
                    continue
                ll = (8.5 - 4.0 * t) * rng.uniform(0.6, 1.1)
                if rng.random() < 0.18:
                    ll *= 0.4                                                # snapped short
                th = math.radians(sg * rng.uniform(35, 70))
                dx, dy = tx * math.cos(th) - ty * math.sin(th), tx * math.sin(th) + ty * math.cos(th)
                dx, dy = dx * 0.55, dy * 0.55 + 0.45                         # their weight pulls them down
                dl = max(1e-6, math.hypot(dx, dy))
                dx, dy = dx / dl, dy / dl
                ex, ey = px + ll * dx, py + ll * dy
                mid = (px + 0.5 * ll * dx, py + 0.5 * ll * dy + rng.uniform(0.2, 1.2))
                dead = rng.random() < 0.72
                colr = col((leaf_dead if dead else leaf_olive)[int(rng.integers(0, 3))]) * rng.uniform(0.85, 1.1) * shade_k
                lm = c.mask().line([(px, py), mid, (ex, ey + rng.uniform(0, 1.0))], rng.uniform(0.9, 1.3)).arr()
                c.over(tuple(colr * 0.86), lm)
                c.over(tuple(colr), lm * shift_mask(lm, -c.ss // 2, 0))
                lm_all = np.maximum(lm_all, lm)
        if snap == 'stub':                                                   # the torn end, pale fibre
            ex, ey = pts[-1]
            c.over((150, 136, 108), c.mask().circle(ex, ey, 0.9).arr() * 0.8)
        allm = np.maximum(allm, np.maximum(rib, lm_all))
    # the knot of frond bases at the centre: fibrous, dark brown, a few pale fibre strands
    knot = c.mask().ellipse(cx - 5.0, cy - 3.4, cx + 5.0, cy + 4.0).arr()
    c.over((66, 56, 44), knot)
    c.over((92, 80, 62), knot * (nz(c, 24, 2, rng) > 0.55) * 0.7)
    fib = c.mask()
    for _ in range(7):
        fx = cx + rng.uniform(-4, 4)
        fib.line([(fx, cy + 1), (fx + rng.uniform(-1.5, 1.5), cy + rng.uniform(4, 7.5))], 0.45)
    fm = fib.arr()
    c.over((112, 98, 76), fm * 0.8)
    allm = np.maximum(allm, np.maximum(knot, fm))
    c.mul(1 - 0.15 * np.clip((Y - 24) / 24, 0, 1))                          # lower ends in the crown's shade
    c.mul(0.9 + 0.2 * nz(c, 6, 3, rng))
    c.over((140, 134, 120), allm * stretch(nz(c, 10, 2, rng), 0.55, 0.9) * 0.2)   # dust
    c.a = c.a * allm
    return hard_alpha(c.result())


# =====================================================================================
# 22642 arcade cabinet laminate: edge strips and control-panel tops
# =====================================================================================

@tex(22642, 'cab_laminate')
def cab_laminate():
    """Near-black arcade cabinet laminate, 64x64, seamless both ways (cabinet edge strips, control-panel tops):
    very dark warm grey with a faint matte mottle (no gloss, no highlights), faint scuffs and rubbed patches, a few
    chips through to the lighter particle board, a film of dust."""
    from tex_remake import _stamp, _bar_poly
    w = h = 64
    rng = R(642)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (28, 26, 25)), (1, (38, 35, 33))], 6, 3))
    c.mul(0.95 + 0.08 * nz(c, 32, 2, rng))
    rub = stretch(nz(c, 5, 3, rng), 0.55, 0.85)                              # rubbed dull where hands went
    wash(c, 0.12 * rub, (60, 56, 52))
    for _ in range(34):                                                     # faint scuffs, some curved
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(0, math.pi), rng.uniform(1.5, 7)
        bend = rng.uniform(-0.6, 0.6)
        p0 = (-L / 2 * math.cos(a), -L / 2 * math.sin(a))
        p1 = (L / 2 * math.cos(a + bend), L / 2 * math.sin(a + bend))
        _stamp(c, x, y, [_bar_poly(p0[0], p0[1], 0, 0, 0.35), _bar_poly(0, 0, p1[0], p1[1], 0.35)],
               (70, 66, 62), R=5, lit=False, alpha=rng.uniform(0.35, 0.7))
    for (x, y, r) in ((11, 52, 1.7), (40, 9, 1.2), (55, 37, 2.0), (24, 23, 1.0)):   # chips through to the board
        a = rng.uniform(0, math.pi)
        pts = []
        for t in np.linspace(0, 2 * math.pi, 9, endpoint=False):           # an irregular flake, longer than wide
            rr = r * rng.uniform(0.45, 1.25)
            u, v = rr * math.cos(t) * 1.4, rr * math.sin(t) * 0.6
            pts.append((u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)))
        _stamp(c, x, y, [pts], (88, 78, 62), R=5, lit=False)
        for _ in range(3):                                                  # the board's flecks
            _stamp(c, x + rng.uniform(-r * 0.5, r * 0.5), y + rng.uniform(-r * 0.5, r * 0.5),
                   [[(-0.25, -0.2), (0.3, -0.15), (0.2, 0.25), (-0.3, 0.2)]], (118, 104, 80), R=2, lit=False, alpha=0.8)
    drift = stretch(nz(c, 4, 3, rng), 0.3, 0.9)
    wash(c, 0.05 + 0.12 * drift, (84, 80, 74))                               # dust
    c.over((96, 92, 86), up((rng.random((h, w)) < 0.02).astype(float), c) * 0.3)
    return c.result()


# =====================================================================================
# 22643-22649 (SHP-104): the shops looted, not shut for the night.  AMMO DEPOT's gun wall, VIDEO VAULT's action
# wall and SPIN CITY's LP wall stripped (same sizes and layouts as 22416 / 22363 / 22410), and what was dropped
# on the floors: LP sleeves, loose tapes, a heap of clothes, odd sneakers and a shoebox.  Lettering only.
# =====================================================================================

from tex_remake import wear_sprite  # noqa: E402


def _rot_layer(sc, px, py, deg):
    """A scratch canvas's drawing turned deg degrees (clockwise on screen) about (px, py): (rgb, coverage)."""
    from tex_remake import rot_mask
    a = np.clip(rot_mask(sc, sc.a, px, py, deg), 0, 1)
    rgb = np.stack([rot_mask(sc, sc.rgb[..., i] * sc.a, px, py, deg) for i in range(3)], -1)
    return rgb / np.maximum(a[..., None], 1e-3), a


def _drop(c, layer, k=0.35):
    """Lay a (rgb, coverage) layer on the canvas; its soft shadow falls only on what is already drawn."""
    rgb, a = layer
    c.over((0, 0, 0), blur(shift_mask(a, int(0.7 * c.ss), int(0.9 * c.ss)), 3) * (1 - a) * c.a * k)
    c.over(rgb, a)


def _peg_hook(c, x, y0, y1):
    """An empty pegboard hook, dull steel, its shadow down-right on the board."""
    c.over((0, 0, 0), c.mask().rect(x + 0.6, y0 + 0.8, x + 1.7, y1 + 0.8).arr() * 0.25)
    c.over((146, 144, 140), c.mask().rect(x, y0, x + 1, y1).arr())
    c.mul(1.2, c.mask().rect(x, y0, x + 1, y0 + 0.6).arr())
    c.mul(0.8, c.mask().rect(x + 0.6, y0, x + 1, y1).arr())


def _ammo_box(c, x0, y0, x1, y1, colr, rng, lying=False):
    """A carton of cartridges, sun-faded, its pale label band (vertical when it lies on its side), dust on top."""
    m = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.9 for v in colr)), (1, colr)], 10, 2), m)
    if lying:
        c.over((182, 176, 160), c.mask().rect(x0 + 2.0, y0 + 0.8, x0 + 4.0, y1 - 0.6).arr())
        c.over(tuple(v * 0.5 for v in colr), c.mask().rect(x0 + 2.6, y0 + 1.4, x0 + 3.1, y1 - 1.4).arr() * 0.7)
    else:
        c.over((182, 176, 160), c.mask().rect(x0 + 1, y0 + 2, x1 - 1, y0 + 4).arr())
        c.over(tuple(v * 0.5 for v in colr), c.mask().rect(x0 + 1.6, y0 + 2.7, x1 - 1.8, y0 + 3.2).arr() * 0.7)
    c.mul(1.15, c.mask().rect(x0, y0, x1, y0 + 0.5).arr())
    c.mul(0.78, c.mask().rect(x1 - 0.6, y0, x1, y1).arr())
    c.over((150, 144, 132), c.mask().rect(x0, y0, x1, y0 + 0.8).arr() * 0.45)


NCOL[22643] = 32


@tex(22643, 'gun_wall_looted')
def gun_wall_looted():
    """AMMO DEPOT's gun wall after the looting, 64x128 like 22416 (the same bands, rows, shelf and cabinet),
    seamless across: the red band sun-faded plain, the pegboard grimed; the long guns and pistols gone, their hooks
    left empty and paler dust-free shapes on the board where they hung; one lever-action rifle left, hanging askew
    from one hook; two price tags left, one hanging by a corner; the ammo shelf nearly bare (three cartons, one
    lying on its side, paler patches where the rest stood, a few loose rounds); the steel cabinet dented and
    rusting at the foot, its right door ajar."""
    from tex_records import _rifle, _pistol
    from tex_shops import rect
    w, h = 64, 128
    rng = R(643)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (150, 118, 80)), (1, (172, 138, 96))], 4, 3))
    rows = ((22, 0, 54), (36, 1, 58), (50, 2, 54))
    boxes = [(1.0, 6, 8), (8.2, 8, 6), (17.4, 5, 9), (23.6, 7, 7), (31.8, 6, 8), (39.0, 8, 6), (48.2, 5, 9),
             (54.4, 7, 7)]
    # where the guns hung and the cartons stood the board kept clean: their shapes, paler than the rest
    sil = blank_mask(c)
    for (y, kind, x) in rows:
        sc = Canvas(w, h)
        _rifle(sc, x, y, kind)
        sil = np.maximum(sil, sc.a * (1 - sc.mask().rect(x - 6.5, y + 5.2, x - 0.5, y + 8.5).arr()))
    for k in range(4):
        sc = Canvas(w, h)
        _pistol(sc, 4 + k * 16, 66)
        sil = np.maximum(sil, sc.a)
    for (bx, bw, bh) in boxes:
        sil = np.maximum(sil, c.mask().rect(bx, 96 - bh, bx + bw, 96).arr())
    sil = blur(sil, 2)
    gr = stretch(nz(c, 6, 3, rng), 0.2, 0.9)
    c.mul(1 - (0.2 + 0.12 * gr) * (1 - sil))                                # years of grime and sun round them
    wash(c, (0.12 + 0.1 * gr) * (1 - sil), (118, 110, 98))
    holes = c.mask()
    for y in range(12, 96, 3):                                              # pegboard holes
        for x in range(1, 64, 3):
            holes.rect(x, y, x + 1, y + 1)
    c.over((72, 52, 36), holes.arr() * 0.85)
    # the bands: dark at the ceiling, the red one faded plain, a pale rule under it
    c.over((30, 26, 26), c.mask().rect(0, 0, w, 4).arr())
    band = c.mask().rect(0, 4, w, 10).arr()
    c.over(noise_rgb(c, rng, [(0, (116, 52, 46)), (1, (136, 64, 54))], 8, 2), band)
    wash(c, 0.28 * (0.5 + 0.6 * nz(c, 5, 2, rng)), (164, 150, 138), band)
    c.over((176, 168, 150), c.mask().rect(0, 10, w, 11).arr())
    c.mul(0.8, c.mask().rect(0, 11, w, 11.8).arr())
    # the empty hooks
    for (y, kind, x) in rows:
        for hx in (x - 40, x - 12):
            _peg_hook(c, hx, y - 2, y + 1)
    for k in range(4):
        _peg_hook(c, 4 + k * 16 + 5, 67.6, 69.8)
    # what is left: one lever-action rifle hanging askew from its left hook, its tag faded
    sc = Canvas(w, h)
    y, kind, x = rows[1]
    _rifle(sc, x, y, kind, wood=(112, 74, 46))
    rect(sc, (170, 156, 100), x - 6, y + 5.5, x - 1, y + 8)
    rgb, a = _rot_layer(sc, x - 40 + 0.5, y + 0.6, 7)
    c.over((0, 0, 0), blur(shift_mask(a, int(0.8 * c.ss), int(1.0 * c.ss)), 3) * (1 - a) * 0.35)
    c.over(rgb, a)
    dust_top(c, a, 0.4)
    # price tags: one left on a pistol peg, one hanging by a corner; tape marks where the others were
    def tag(px, py, deg, colr=(168, 154, 98)):
        pts = [(px, py), (px + 5 * math.cos(math.radians(deg)), py + 5 * math.sin(math.radians(deg)))]
        pts += [(pts[1][0] - 2.5 * math.sin(math.radians(deg)), pts[1][1] + 2.5 * math.cos(math.radians(deg))),
                (px - 2.5 * math.sin(math.radians(deg)), py + 2.5 * math.cos(math.radians(deg)))]
        tm = c.mask().poly(pts).arr()
        c.over((0, 0, 0), blur(shift_mask(tm, int(0.6 * c.ss), int(0.8 * c.ss)), 2) * (1 - tm) * 0.3)
        c.over(colr, tm)
        c.over((150, 144, 132), tm * 0.25)
    tag(22, 75, 0)
    tag(54, 75, 58)
    tag(48, 27.5, 32)
    for (px, py) in ((6, 75), (38, 75), (48, 55.5)):
        c.over((176, 164, 120), c.mask().rect(px + 1.2, py, px + 3.6, py + 0.8).arr() * 0.45)
    # the ammo shelf: three cartons left, one on its side, a few loose rounds
    c.over((72, 70, 72), c.mask().rect(0, 96, w, 98).arr())
    c.mul(1.25, c.mask().rect(0, 96, w, 96.5).arr())
    _ammo_box(c, 1.0, 88, 7.0, 96, (144, 72, 60), rng)
    _ammo_box(c, 25.4, 89, 32.4, 96, (82, 96, 124), rng)
    _ammo_box(c, 41.0, 91, 50.0, 96, (86, 112, 82), rng, lying=True)
    for bx in (12.5, 15.0, 36.2, 57.0):
        c.over((156, 132, 76), c.mask().rect(bx, 95.1, bx + 1.4, 95.9).arr() * 0.9)
    # the steel cabinet: two doors, the right one ajar; dents, rust at the foot, dust
    cab = c.mask().rect(0, 98, w, 126).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 94, 98)), (1, (106, 108, 112))], 6, 3, cy=12), cab)
    for x in (0, 32):
        c.mul(0.68, c.mask().rect(x, 98, x + 0.8, 126).arr())
        c.over((132, 130, 128), c.mask().rect(x + 26, 108, x + 28, 116).arr())
        c.mul(1.2, c.mask().rect(x + 26, 108, x + 26.6, 116).arr())
        c.over((112, 76, 52), c.mask().rect(x + 26.4, 116, x + 27.4, 119.5).arr() * 0.3)
    c.mul(0.88, c.mask().rect(32.8, 98, 62.6, 126).arr())
    c.over((40, 36, 36), c.mask().rect(62.6, 98.6, 64, 125.6).arr() * 0.9)
    for (dx, dy, rx, ry) in ((12, 104, 3.0, 1.6), (44, 121, 2.4, 1.4)):
        dm = blur(c.mask().ellipse(dx - rx, dy - ry, dx + rx, dy + ry).arr(), 4)
        c.mul(1 - 0.16 * dm * (Y > dy))
        c.mul(1 + 0.1 * dm * (Y <= dy))
    f = fbm(c.W, c.H, 30, 3, rng, cy=8) + 0.36 * np.clip((Y - 119) / 7, 0, 1) - 0.3 * (Y < 118)
    rp = stretch(f, 0.8, 0.86) * cab
    c.over((112, 72, 46), rp * 0.85)
    c.over((80, 50, 32), rp * (nz(c, 50, 2, rng) > 0.55) * 0.6)
    c.over((24, 22, 22), c.mask().rect(0, 126, w, h).arr())
    wash(c, 0.1 * (0.6 + 0.6 * nz(c, 5, 2, rng)), (150, 144, 132))
    streaks(c, rng, 0.2, 16, colour=(0.78, 0.75, 0.7))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


def _vhs_tipped(c, x, sy, colr, black):
    """A tape fallen over flat on the shelf, x its left end."""
    body = (48, 46, 50) if black else tuple(colr)
    c.over(body, c.mask().rect(x, sy - 2.0, x + 10.2, sy).arr())
    c.over(tuple(np.minimum(colr * 0.6 + 80, 255)), c.mask().rect(x + 2, sy - 1.4, x + 7, sy - 0.7).arr() * 0.8)
    c.mul(1.15, c.mask().rect(x, sy - 2.0, x + 10.2, sy - 1.6).arr())
    c.mul(0.75, c.mask().rect(x + 9.8, sy - 2.0, x + 10.2, sy).arr())


def _vhs_shelf_looted(c, lr, sy, cat, fill, board=(150, 142, 128), fade=0.26):
    """One shelf of tapes picked over (cf. _vhs_shelf): long gaps, tapes leaning hard into them or fallen flat,
    lettering only; the board's dust lying where the tapes stood."""
    from tex_remake_b import VHS_PAL
    from tex_remake import _faded
    pal = VHS_PAL[cat]
    w = c.w
    c.mul(0.78, c.mask().rect(0, sy - 11.5, w, sy).arr())
    xx = lr.uniform(0, 1.5)
    lean_next = False
    gaps = []
    while xx < w - 2.2:
        colr = np.array(_faded(pal[int(lr.integers(0, len(pal)))], fade + lr.uniform(0, 0.2)), float)
        black = lr.random() > 0.5
        if lr.random() > fill:                                              # taken
            gw = lr.uniform(3.0, 12.5)
            gaps.append((xx, min(xx + gw, w)))
            if gw > 11 and xx + gw < w:
                _vhs_tipped(c, xx + lr.uniform(0.3, gw - 10.6), sy, colr, black)
                lean_next = False
            else:
                lean_next = lr.random() < 0.6
            xx += gw
            continue
        sw = lr.uniform(1.8, 2.3)
        ch = lr.uniform(9.2, 10.4)
        body = (48, 46, 50) if black else tuple(colr)
        pale = tuple(np.minimum(colr * 0.55 + 100, 255))
        if lean_next:                                                       # leaning into the gap before it
            d = lr.uniform(2.5, 5.0)
            top = sy - math.sqrt(ch * ch - d * d)
            m = c.mask().poly([(xx, sy), (xx + sw, sy), (xx + sw - d, top), (xx - d, top)]).arr()
            c.over(body, m)
            c.over(pale, m * c.mask().rect(xx - d - 1, top + 0.8, xx + sw + 1, top + 2.0).arr() * 0.8)
            c.mul(0.75, m * c.mask().rect(xx - d - 1, sy - 3, xx + sw + 1, sy).arr())
            xx += sw + 0.15
            lean_next = False
            continue
        m = c.mask().rect(xx, sy - ch, xx + sw, sy).arr()
        c.over(body, m)
        if black:
            c.over(tuple(colr), c.mask().rect(xx + 0.3, sy - ch + 1.4, xx + sw - 0.3, sy - 2.2).arr() * 0.9)
        c.over(pale, c.mask().rect(xx + 0.25, sy - ch + 0.6, xx + sw - 0.25, sy - ch + 1.6).arr() * 0.85)
        c.over(tuple(colr * 0.55 if not black else colr * 0.7),
               c.mask().rect(xx + sw * 0.4, sy - ch + 2.2, xx + sw * 0.6, sy - 3).arr() * 0.7)
        if lr.random() < 0.3:
            c.over((196, 190, 174), c.mask().rect(xx + 0.3, sy - 2.2, xx + sw - 0.3, sy - 1.2).arr() * 0.8)
        c.mul(1.18, c.mask().rect(xx, sy - ch, xx + 0.45, sy).arr())
        c.mul(0.7, c.mask().rect(xx + sw - 0.4, sy - ch, xx + sw, sy).arr())
        xx += sw + lr.uniform(0.0, 0.25)
    t = 1.8
    c.over(board, c.mask().rect(0, sy, w, sy + t).arr())
    c.over(tuple(min(255, v * 1.18) for v in board), c.mask().rect(0, sy, w, sy + 0.5).arr() * 0.8)
    for (g0, g1) in gaps:
        c.over((176, 170, 156), c.mask().rect(g0, sy, g1, sy + 0.5).arr() * 0.35)
    c.over((0, 0, 0), c.mask().rect(0, sy + t, w, sy + t + 1.4).arr() * 0.3)
    for px in range(5, w - 3, 16):
        c.over((180, 172, 140), c.mask().rect(px, sy + 0.7, px + 3, sy + 1.6).arr() * 0.6)


@tex(22644, 'vhs_wall_looted')
def vhs_wall_looted():
    """VIDEO VAULT's category wall picked over, 64x128 like 22363 (the board 6-22, six shelves, the plinth),
    seamless across: the header board's letters prised off (glue pads and screw holes left, nothing to read), its
    faded orange flaking to primer; between a third and a half of the tapes gone, the rest leaning into the gaps
    or fallen flat; dust."""
    from tex_remake_b import _vhs_back, _vhs_finish
    w, h = 64, 128
    rng = R(644)
    lr = np.random.default_rng(644)
    c = Canvas(w, h)
    _vhs_back(c, rng)
    c.over((50, 48, 46), c.mask().rect(0, 5, w, 23).arr())
    y0, y1 = 6.5, 21.5
    hm = c.mask().rect(0, y0, w, y1).arr()
    board = (170, 116, 66)
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.88 for v in board)), (1, board)], 8, 2), hm)
    wash(c, 0.34 * hm, (140, 132, 124))
    c.over((128, 122, 112), stretch(nz(c, 22, 3, rng), 0.62, 0.72) * hm * 0.8)   # flaked to the primer
    for i in range(6):                                                      # where the letters were
        lx = 6.5 + i * 10.2 + rng.uniform(-0.8, 0.8)
        for dy in (9.6, 17.2):
            gx, gy = lx + rng.uniform(-1, 1), dy + rng.uniform(-0.6, 0.6)
            c.over((188, 172, 130), c.mask().ellipse(gx - 1.1, gy - 0.6, gx + 1.1, gy + 0.6).arr() * 0.55)
        c.over((84, 68, 52), c.mask().circle(lx + rng.uniform(-0.5, 0.5), 13.4, 0.45).arr() * 0.8)
    c.mul(0.7, c.mask().rect(0, y1 - 0.6, w, y1).arr())
    for r in range(6):
        _vhs_shelf_looted(c, lr, 36 + r * 16, 'action', fill=(0.7, 0.62, 0.74, 0.66, 0.72, 0.6)[r])
    pl = c.mask().rect(0, 119, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 88, 82)), (1, (108, 104, 98))], 8, 2), pl)
    c.mul(1.2, c.mask().rect(0, 119, w, 119.6).arr())
    c.over((96, 94, 92), c.mask().rect(0, 22, 0.8, 119).arr())
    _vhs_finish(c, rng)
    wash(c, 0.08 * (0.5 + 0.8 * nz(c, 5, 2, rng)), (140, 136, 128))
    return c.result()


NCOL[22645] = 32


@tex(22645, 'lp_wall_looted')
def lp_wall_looted():
    """SPIN CITY's LP wall picked over, 64x128: 22410 with two more face-out sleeves taken (the backing they kept
    from the sun darker, a price tag left), and gaps in the spine bins below, a record leaning across or lying
    flat in each."""
    from tex_remake import _lp_wall
    return _lp_wall(410, ['type', 'photo', 'empty', 'geo', 'inner', 'tilt:split', 'photo', 'type'], gone=(0, 6),
                    gaps=[[(7.0, 19.5), (40.0, 47.0)], [(21.0, 38.5)], [(0.5, 9.0), (45.0, 61.5)]])


# ---- floor litter: the sprites are drawn axis-aligned on scratch canvases and turned into place

def _lp_sleeve(w, h, cx, cy, s, deg, bg, rng, word=None, style='plain', disc=False, ring=False):
    """An LP sleeve on the floor seen from above, s px square, sun-faded and scuffed: plain colour or a block of
    lettering; disc: the black record half out of its open (right) edge, dusty and scratched."""
    sc = Canvas(w, h)
    Y, X = YX(sc)
    x0, y0 = cx - s / 2, cy - s / 2
    sm = sc.mask().rect(x0, y0, x0 + s, y0 + s).arr()
    if disc:
        dr = s * 0.46
        dx = x0 + s - 0.4
        dm = sc.mask().circle(dx, cy, dr).arr()
        rr = np.sqrt((X - dx) ** 2 + (Y - cy) ** 2) / dr
        an = np.arctan2(Y - cy, X - dx)
        sc.over((60, 58, 62), dm)
        for r0, k in ((0.56, 0.45), (0.74, 0.35), (0.9, 0.3)):            # the gaps between tracks
            sc.over((88, 86, 90), np.clip(1 - np.abs(rr - r0) * 40, 0, 1) * dm * k)
        sheen = np.exp(-(np.sin(an - 0.7) / 0.3) ** 2) * (rr > 0.38)        # two opposite dull sheens
        sc.over((112, 110, 114), sheen * dm * 0.3)
        sc.over((146, 120, 88), sc.mask().circle(dx, cy, dr * 0.34).arr())
        sc.over((176, 160, 128), np.clip(1 - np.abs(rr - 0.2) * 24, 0, 1) * dm * 0.35)
        sc.over((58, 52, 48), sc.mask().circle(dx, cy, 0.5).arr())
        wash(sc, 0.3 * (0.4 + 0.8 * nz(sc, 6, 2, rng)) * dm, (126, 120, 112))
        scr = sc.mask()
        for _ in range(5):
            a0, r1 = rng.uniform(0, 2 * math.pi), rng.uniform(0.45, 0.95) * dr
            scr.line([(dx + r1 * math.cos(a0), cy + r1 * math.sin(a0)),
                      (dx + r1 * math.cos(a0 + 0.35), cy + r1 * math.sin(a0 + 0.35))], 0.35)
        sc.over((140, 136, 130), scr.arr() * dm * 0.5)
        sc.over((0, 0, 0), blur(shift_mask(sm, int(0.6 * sc.ss), int(0.6 * sc.ss)), 3) * dm * (1 - sm) * 0.35)
    sc.over(noise_rgb(sc, rng, [(0, tuple(v * 0.9 for v in bg)), (1, bg)], 6, 2), sm)
    if style == 'split':
        b2 = (88, 92, 104)
        sc.over(noise_rgb(sc, rng, [(0, tuple(v * 0.9 for v in b2)), (1, b2)], 6, 2),
                sc.mask().rect(x0, y0 + s * 0.62, x0 + s, y0 + s).arr())
        sc.over((196, 190, 174), sc.mask().rect(x0, y0 + s * 0.6, x0 + s, y0 + s * 0.62 + 0.4).arr())
    if word:
        ink = (206, 198, 180) if sum(bg) < 330 else (78, 70, 64)
        sw = min(0.8, fit_sw(word, s - 4.5, 1.2))
        t = vtext(sc, word, cx, y0 + s * 0.16, sw, 0.8, 0.75, spacing=1.2)
        sc.over(ink, t * sm * 0.85)
        for k, ln in enumerate((0.62, 0.42)):                               # small print under it
            ly = y0 + s * 0.16 + 6.0 + k * 1.5
            sc.over(ink, sc.mask().rect(x0 + 2.5, ly, x0 + 2.5 + (s - 5) * ln, ly + 0.55).arr() * 0.5)
    if ring:                                                                # ring wear from the record inside
        rs = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        sc.over((186, 180, 166), np.clip(1 - np.abs(rs - s * 0.42) * 2.2, 0, 1) * sm * 0.22)
    sc.over((184, 174, 150), edge_of(sm, sc, 0.5) * (0.25 + 0.45 * nz(sc, 20, 2, rng)))   # rubbed edges
    for qx in (x0, x0 + s):
        for qy in (y0, y0 + s):
            sc.over((190, 180, 156), sc.mask().circle(qx, qy, 1.3).arr() * sm * 0.5)
    sc.over((86, 78, 70), sc.mask().rect(x0 + 3, y0 + s - 0.9, x0 + s * 0.6, y0 + s - 0.3).arr() * 0.55)   # split seam
    sc.over((150, 130, 96), stretch(nz(sc, 4, 3, rng), 0.6, 0.75) * sm * 0.3)
    wash(sc, 0.22 * sm, (168, 162, 150))                                    # sun
    wash(sc, 0.2 * (0.4 + 0.8 * nz(sc, 5, 2, rng)) * sm, (140, 134, 124))   # dust
    if disc:
        sc.mul(0.8, sc.mask().rect(x0 + s - 0.6, y0 + 0.5, x0 + s, y0 + s - 0.5).arr())
    return _rot_layer(sc, cx, cy, deg)


@tex(22646, 'floor_lp_sleeves', kind='sprite')
def floor_lp_sleeves():
    """Floor litter for SPIN CITY, 64x48 floor sprite seen from above (transparent round it): three LP sleeves
    dropped in a loose scatter, sun-faded and scuffed (a cream one with a split band and a word, a teal one with a
    word and ring wear, a plain faded red one), a black record half out of the red one, dusty and scratched."""
    w, h = 64, 48
    rng = R(646)
    c = Canvas(w, h)
    _drop(c, _lp_sleeve(w, h, 13, 35, 17, 28, (192, 182, 158), rng, word='NOVA', style='split'))
    _drop(c, _lp_sleeve(w, h, 18, 14, 17, -14, (80, 106, 110), rng, word='TIDE', ring=True))
    _drop(c, _lp_sleeve(w, h, 37, 26, 17, 20, (140, 72, 62), rng, disc=True))
    wear_sprite(c, rng, dust=0.15, scuffs=3, soften=0.25, cap=168, desat_k=0.2, top_dust=0)
    return hard_alpha(c.result())


def _vhs_tape(w, h, cx, cy, deg, rng, fill=0.5, label=True):
    """A loose VHS cassette seen from above, black plastic gone grey with dust: the window over the reels (one
    fuller than the other), the label strip, ribbed ends."""
    sc = Canvas(w, h)
    tw, th = 15.0, 8.4
    x0, y0 = cx - tw / 2, cy - th / 2
    body = rr_mask(sc, x0, y0, x0 + tw, y0 + th, 0.7)
    sc.over(noise_rgb(sc, rng, [(0, (56, 56, 60)), (1, (66, 66, 70))], 10, 2), body)
    wx0, wx1, wy0, wy1 = cx - 4.6, cx + 4.6, y0 + 1.5, y0 + 4.9
    win = sc.mask().rect(wx0, wy0, wx1, wy1).arr()
    sc.over((96, 94, 94), win)
    ry = (wy0 + wy1) / 2 + 0.2
    for rx, f in ((cx - 2.5, fill), (cx + 2.5, 1 - fill)):
        sc.over((58, 46, 38), sc.mask().circle(rx, ry, 0.9 + 1.4 * f).arr() * win)
        sc.over((128, 126, 128), sc.mask().circle(rx, ry, 0.65).arr() * win)
    sc.over((136, 136, 140), sc.mask().rect(wx0, wy0, wx1, wy0 + 0.4).arr() * 0.5)
    wash(sc, 0.18 * win, (130, 128, 124))
    if label:
        sc.over((156, 150, 136), sc.mask().rect(x0 + 1.6, y0 + 5.7, x0 + tw - 1.6, y0 + 7.6).arr())
        sc.over((96, 88, 80), sc.mask().rect(x0 + 2.6, y0 + 6.4, x0 + 2.6 + rng.uniform(4, 8), y0 + 6.9).arr() * 0.7)
    for k in range(3):
        for xr in (x0 + 0.9 + k * 0.7, x0 + tw - 1.3 - k * 0.7):
            sc.over((80, 80, 84), sc.mask().rect(xr, y0 + 1.6, xr + 0.3, y0 + th - 1.6).arr() * 0.6)
    upper_half = YX(sc)[0] < cy
    sc.mul(1.18, edge_of(body, sc, 0.4) * upper_half)
    sc.mul(0.82, edge_of(body, sc, 0.4) * (1 - upper_half))
    wash(sc, (0.18 + 0.25 * stretch(nz(sc, 5, 2, rng), 0.3, 0.9)) * body, (132, 126, 118))
    return _rot_layer(sc, cx, cy, deg)


def _vhs_case_open(w, h, cx, cy, deg, rng):
    """An empty rental case lying open, seen from above: two black halves either side of the spine, the hub
    spindles that held the tape in one, the moulded ridge in the other; scuffed, dust in the corners."""
    sc = Canvas(w, h)
    hw, hh, sp = 16.4, 9.4, 1.8
    for k, (ya, yb) in enumerate(((cy - sp / 2 - hh, cy - sp / 2), (cy + sp / 2, cy + sp / 2 + hh))):
        m = rr_mask(sc, cx - hw / 2, ya, cx + hw / 2, yb, 0.6)
        sc.over((92, 90, 94), m)
        inner = rr_mask(sc, cx - hw / 2 + 0.9, ya + 0.9, cx + hw / 2 - 0.9, yb - 0.9, 0.4)
        sc.over(noise_rgb(sc, rng, [(0, (50, 48, 52)), (1, (58, 56, 60))], 8, 2), inner)
        sc.mul(0.86, inner * (1 - shift_mask(inner, int(0.8 * sc.ss), int(0.8 * sc.ss))))
        sc.over((126, 120, 110), blur(m - inner, 4) * inner * 0.3)          # dust in the corners
        if k == 1:
            for dx in (-3.6, 3.6):
                sc.over((128, 126, 130), sc.mask().circle(cx + dx, (ya + yb) / 2, 1.1).arr())
                sc.over((84, 82, 86), sc.mask().circle(cx + dx, (ya + yb) / 2, 0.45).arr())
        else:
            ridge = np.clip(rr_mask(sc, cx - 6.4, ya + 2.0, cx + 6.4, yb - 2.0, 0.4) -
                            rr_mask(sc, cx - 5.8, ya + 2.6, cx + 5.8, yb - 2.6, 0.4), 0, 1)
            sc.over((96, 94, 98), ridge * 0.8)
    sc.over((64, 62, 66), sc.mask().rect(cx - hw / 2 + 0.3, cy - sp / 2, cx + hw / 2 - 0.3, cy + sp / 2).arr())
    sc.mul(0.84, sc.mask().rect(cx - hw / 2, cy - 0.25, cx + hw / 2, cy + 0.25).arr())
    wash(sc, (0.18 + 0.3 * stretch(nz(sc, 5, 2, rng), 0.3, 0.9)) * sc.a, (136, 130, 120))
    scf = sc.mask()
    for _ in range(5):
        x, y, a = rng.uniform(cx - 7, cx + 7), rng.uniform(cy - 9, cy + 9), rng.uniform(-0.5, 0.5)
        scf.line([(x, y), (x + 3 * math.cos(a), y + 3 * math.sin(a))], 0.35)
    sc.over((140, 136, 130), scf.arr() * sc.a * 0.4)
    return _rot_layer(sc, cx, cy, deg)


@tex(22647, 'floor_vhs', kind='sprite')
def floor_vhs():
    """Floor litter for VIDEO VAULT, 64x32 floor sprite seen from above (transparent round it): an empty rental
    case lying open and three loose black tapes, dusty, one without its label."""
    w, h = 64, 32
    rng = R(647)
    c = Canvas(w, h)
    _drop(c, _vhs_case_open(w, h, 13, 16, -6, rng))
    _drop(c, _vhs_tape(w, h, 35, 9, -9, rng, fill=0.25))
    _drop(c, _vhs_tape(w, h, 34, 23, 17, rng, fill=0.7, label=False))
    _drop(c, _vhs_tape(w, h, 54, 15, 72, rng, fill=0.5))
    wear_sprite(c, rng, dust=0.12, scuffs=3, soften=0.2, cap=168, desat_k=0.1, top_dust=0)
    return hard_alpha(c.result())


def _heap_blob(c, rng, xl, xr, top, bot, peak=0.5, amp=1.2):
    """A garment lying in a heap seen from the side: a mound from xl to xr, highest (top) at peak along it, its
    outline lumpy, flat along bot.  Returns the mask and the points of its upper outline."""
    ph, fr = rng.uniform(0, 6.28, 3), rng.uniform(1.5, 4.0, 3)
    pts = []
    for i in range(25):
        t = i / 24
        p = math.sin(t / peak * math.pi / 2) if t < peak else math.cos((t - peak) / (1 - peak) * math.pi / 2)
        p = max(0.0, p) ** 0.45
        y = bot - (bot - top) * p + amp * (sum(math.sin(fr[k] * t * 6.28 + ph[k]) for k in range(3)) / 3 +
                                           0.45 * math.sin(fr[0] * 3.1 * t * 6.28 + ph[1])) * p
        pts.append((xl + (xr - xl) * t, y))
    return c.mask().poly(pts + [(xr, bot), (xl, bot)]).arr(), pts


def _cloth(c, rng, m, pts, colr, folds=4):
    """Fill a garment: lit toward its top, a fine weave, soft folds (a shaded trough with a lit crest), dust."""
    Y, X = YX(c)
    top = min(p[1] for p in pts)
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.9 for v in colr)), (1, colr)], 24, 2), m)
    c.mul(1.12 - 0.3 * np.clip((Y - top) / 14.0, 0, 1), m)
    x_l, x_r = pts[0][0], pts[-1][0]
    for i in range(folds * 2):
        if i % 2 == 0:                                                      # a drape from the top edge down
            x, y = pts[int(rng.integers(3, len(pts) - 3))]
            dx, dl = rng.uniform(-4, 4), rng.uniform(3, 7)
            fp = [(x, y + 0.6), (x + dx * 0.5, y + dl * 0.5 + rng.uniform(-0.6, 0.6)), (x + dx, y + dl)]
        else:                                                               # a crease where the cloth lies folded
            x = rng.uniform(x_l + 3, x_r - 3)
            y = rng.uniform(top + 2.5, 30)
            a, ln = rng.uniform(-0.35, 0.35), rng.uniform(4, 10)
            fp = [(x - ln / 2 * math.cos(a), y - ln / 2 * math.sin(a)), (x, y + rng.uniform(-0.8, 0.8)),
                  (x + ln / 2 * math.cos(a), y + ln / 2 * math.sin(a))]
        fl = c.mask().line(fp, rng.uniform(0.7, 1.0)).arr()
        c.mul(1 - 0.34 * blur(fl, 3), m)
        c.mul(1 + 0.2 * blur(shift_mask(fl, 0, -c.ss), 3) * (1 - fl), m)
    c.over((150, 144, 132), m * np.clip(blur(m - shift_mask(m, 0, c.ss), 3) * 2.5, 0, 1) * 0.3)   # dust on the tops


@tex(22648, 'clothes_pile', kind='sprite')
def clothes_pile():
    """A low heap of clothes pulled off the racks and left, 64x32 face sprite seen from the side (transparent
    round it): a grey sweatshirt underneath, faded jeans with a leg hanging to the floor, a dull red shirt with a
    sleeve trailing, khaki and dusty black on the front; a plastic hanger sticking out of the top on its wire
    hook.  Folds, no outlines; dust on the upper surfaces."""
    w, h = 64, 32
    rng = R(648)
    c = Canvas(w, h)
    Y, X = YX(c)
    allm = blank_mask(c)

    def garment(xl, xr, top, peak, colr, bot=31.6, folds=4, amp=1.2):
        nonlocal allm
        m, pts = _heap_blob(c, rng, xl, xr, top, bot, peak, amp)
        c.over((0, 0, 0), blur(shift_mask(m, int(0.6 * c.ss), int(0.8 * c.ss)), 3) * (1 - m) * c.a * 0.35)
        _cloth(c, rng, m, pts, colr, folds)
        allm = np.maximum(allm, m)
        return m, pts

    garment(8, 56, 15.0, 0.45, (112, 110, 106), folds=5, amp=1.6)          # grey sweatshirt
    garment(2, 36, 19.0, 0.55, (86, 98, 118), folds=4, amp=1.4)             # faded jeans
    # a sweatshirt sleeve lying across the jeans, its ribbed cuff at the end
    slv = c.mask().line([(10.5, 23.0), (18.0, 20.6), (25.0, 19.4), (31.0, 20.2)], 3.2).arr()
    c.over((0, 0, 0), blur(shift_mask(slv, int(0.6 * c.ss), int(0.9 * c.ss)), 3) * (1 - slv) * c.a * 0.35)
    c.over(noise_rgb(c, rng, [(0, (100, 98, 94)), (1, (110, 108, 104))], 24, 2), slv)
    c.mul(1.12, slv * (1 - shift_mask(slv, 0, c.ss)))
    c.mul(0.82, slv * (1 - shift_mask(slv, 0, -c.ss)))
    for k in range(3):
        c.mul(0.84 if k % 2 == 0 else 1.1, c.mask().line([(10.6 + k * 0.7, 21.2), (11.4 + k * 0.7, 24.8)], 0.5).arr() * slv)
    c.mul(0.8, c.mask().line([(19.0, 19.6), (20.2, 22.0)], 0.6).arr() * slv)
    allm = np.maximum(allm, slv)
    # the hanger, half buried: wire hook, dull off-white plastic shoulders
    hk = c.mask()
    hk.line([(37.2, 13.0), (37.2, 9.0)] + [(38.8 + 1.6 * math.cos(math.radians(a)), 8.0 + 1.6 * math.sin(math.radians(a)))
                                          for a in range(180, 361, 30)] + [(40.4, 9.2)], 1.15)
    hm = hk.arr()
    c.over((128, 126, 122), hm)
    c.over((112, 74, 52), hm * (nz(c, 30, 2, rng) > 0.6) * 0.6)
    sh = c.mask().line([(27.5, 18.4), (37.2, 12.6), (48.0, 17.6)], 1.4).arr()
    c.over((0, 0, 0), blur(shift_mask(sh, int(0.6 * c.ss), int(0.8 * c.ss)), 3) * (1 - sh) * c.a * 0.3)
    c.over((150, 146, 136), sh)
    c.mul(1.15, sh * (1 - shift_mask(sh, 0, c.ss)))
    allm = np.maximum(allm, np.maximum(hm, sh))
    garment(30, 62, 18.0, 0.4, (124, 68, 60), folds=4, amp=1.4)             # dull red shirt
    garment(17, 45, 23.0, 0.55, (118, 110, 88), folds=3, amp=1.0)           # khaki
    garment(5, 25, 24.5, 0.5, (66, 64, 66), folds=3, amp=1.0)               # dusty black tee
    # the jeans leg hanging over the front to the floor: a side seam, a turned hem
    leg = c.mask().poly([(8.5, 24.0), (14.5, 23.6), (12.4, 31.6), (5.6, 31.6)]).arr()
    c.over((0, 0, 0), blur(shift_mask(leg, int(0.6 * c.ss), 0), 3) * (1 - leg) * c.a * 0.3)
    c.over(noise_rgb(c, rng, [(0, (78, 90, 110)), (1, (88, 100, 120))], 24, 2), leg)
    c.over((150, 136, 104), c.mask().line([(13.6, 23.9), (11.6, 31.4)], 0.4).arr() * leg * 0.5)
    c.mul(0.8, c.mask().rect(5, 29.8, 13, 30.4).arr() * leg)
    c.mul(1.12, c.mask().rect(5, 30.4, 13, 31.6).arr() * leg)
    # the red shirt's sleeve trailing off the right end, its cuff on the floor
    sl = c.mask().line([(54.0, 23.0), (57.6, 26.5), (59.4, 30.6)], 2.6).arr()
    c.over(noise_rgb(c, rng, [(0, (112, 62, 56)), (1, (124, 68, 60))], 24, 2), sl)
    c.mul(0.8, c.mask().rect(57, 29.2, 62, 29.8).arr() * sl)
    allm = np.maximum(allm, np.maximum(leg, sl))
    c.mul(1 - 0.18 * np.clip(Y - 30.0, 0, 1.6) / 1.6, allm)                 # where it meets the floor
    c.a = c.a * (allm > 0.02)
    wear_sprite(c, rng, dust=0.18, scuffs=0, soften=0.3, cap=160, desat_k=0.25, top_dust=0.3)
    return hard_alpha(c.result())


def _sneaker_top(w, h, cx, cy, deg, rng, upper, trim, sole):
    """A sneaker standing on its sole, seen from above, toe to the right: sole rim, toe cap, tongue and laces,
    the collar's padded opening, a heel tab; creased and scuffed, dust on it."""
    sc = Canvas(w, h)
    Y, X = YX(sc)
    prof = [(-9.5, 0.0), (-9.3, 1.6), (-8.4, 2.6), (-6.5, 2.9), (-3.0, 2.6), (0.0, 2.8), (3.5, 3.4), (6.0, 3.3),
            (8.0, 2.6), (9.2, 1.5), (9.6, 0.0)]
    outline = lambda pr: [(cx + u, cy - v) for u, v in pr] + [(cx + u, cy + v) for u, v in reversed(pr)]
    sm = sc.mask().poly(outline(prof)).arr()
    sc.over(sole, sm)
    um = sc.mask().poly(outline([(u * 0.93, max(0.0, v - 0.75)) for u, v in prof])).arr()
    sc.over(noise_rgb(sc, rng, [(0, tuple(v * 0.92 for v in upper)), (1, upper)], 16, 2), um)
    sc.over(trim, um * (X > cx + 5.8))                                       # toe cap
    sc.mul(0.85, sc.mask().line([(cx + 5.0, cy - 2.2), (cx + 5.4, cy), (cx + 5.0, cy + 2.2)], 0.6).arr() * um)
    tongue = sc.mask().rect(cx - 3.6, cy - 1.2, cx + 4.6, cy + 1.2).arr() * um
    sc.mul(0.84, tongue)
    lc = sc.mask()
    for k in range(5):
        u = cx - 2.9 + k * 1.6
        lc.line([(u - 0.5, cy - 1.4), (u + 0.5, cy + 1.4)], 0.45).line([(u + 0.5, cy - 1.4), (u - 0.5, cy + 1.4)], 0.45)
    sc.over((178, 172, 158), lc.arr() * 0.8)
    rim = sc.mask().ellipse(cx - 8.6, cy - 2.2, cx - 2.9, cy + 2.2).arr()
    sc.over(tuple(min(255, v * 1.08) for v in upper), rim)
    sc.over((62, 56, 52), sc.mask().ellipse(cx - 7.8, cy - 1.5, cx - 3.6, cy + 1.5).arr())
    sc.over((120, 108, 92), sc.mask().ellipse(cx - 7.6, cy - 1.1, cx - 5.6, cy + 1.1).arr() * 0.6)   # worn insole
    sc.over(trim, sc.mask().rect(cx - 9.4, cy - 0.9, cx - 8.4, cy + 0.9).arr())
    sc.over((112, 98, 80), sm * stretch(nz(sc, 6, 2, rng), 0.5, 0.85) * (X > cx + 4) * 0.4)   # dirt on the toe
    wash(sc, (0.15 + 0.2 * nz(sc, 5, 2, rng)) * sm, (140, 134, 124))
    return _rot_layer(sc, cx, cy, deg)


def _sneaker_side(w, h, cx, cy, deg, rng, upper, trim, sole):
    """A sneaker fallen on its side, seen from above (so its outer side shows), toe to the right: the sole and
    its tread edge, a plain suede overlay, the eyestay and eyelets, the heel counter, the collar's dark inside."""
    sc = Canvas(w, h)
    P = lambda pts: [(cx + u, cy + v) for u, v in pts]
    um = sc.mask().poly(P([(-9.6, 1.8), (-9.7, -1.6), (-9.0, -3.8), (-7.6, -4.2), (-5.2, -3.0), (-3.6, -3.7),
                           (0.0, -2.8), (4.0, -1.9), (6.8, -1.6), (8.6, -0.9), (9.5, 0.2), (9.6, 1.2)])).arr()
    sc.over(noise_rgb(sc, rng, [(0, tuple(v * 0.92 for v in upper)), (1, upper)], 16, 2), um)
    ov = sc.mask().poly(P([(-1.0, 1.8), (1.0, -2.6), (4.0, -1.9), (6.8, -1.6), (8.6, -0.9), (9.5, 0.2),
                           (9.6, 1.2)])).arr() * um
    sc.over(tuple(v * 0.86 for v in upper), ov)                             # the suede overlay at the toe
    sc.over(trim, sc.mask().poly(P([(-9.7, 1.8), (-9.7, -2.8), (-6.8, -1.8), (-6.2, 1.8)])).arr() * um)   # heel
    sc.over(tuple(v * 0.8 for v in upper), sc.mask().line(P([(-3.4, -3.1), (0.4, -2.2), (3.8, -1.4)]), 1.1).arr() * um)
    for k in range(5):
        ex, ey = -2.8 + k * 1.6, -3.0 + k * 0.38
        sc.over((96, 90, 84), sc.mask().circle(cx + ex, cy + ey, 0.35).arr())
        sc.over((176, 170, 156), sc.mask().rect(cx + ex - 0.2, cy + ey - 1.3, cx + ex + 0.3, cy + ey - 0.4).arr() * 0.7)
    sc.over((62, 56, 52), sc.mask().poly(P([(-7.8, -3.9), (-5.2, -2.7), (-3.8, -3.4), (-5.4, -3.3)])).arr())
    so = sc.mask().poly(P([(-9.5, 1.8), (8.8, 1.2), (9.7, 0.6), (9.8, 1.6), (8.9, 3.0), (7.0, 3.7), (-9.0, 3.7),
                           (-9.6, 3.0)])).arr()
    sc.over(noise_rgb(sc, rng, [(0, tuple(v * 0.94 for v in sole)), (1, sole)], 16, 2), so)
    sc.mul(0.86, sc.mask().rect(cx - 9.6, cy + 2.4, cx + 9.0, cy + 2.8).arr() * so)   # the midsole line
    for k in range(12):
        tx = cx - 8.6 + k * 1.5
        sc.mul(0.84, sc.mask().rect(tx, cy + 3.0, tx + 0.5, cy + 3.7).arr() * so)
    sc.over((150, 132, 96), so * 0.2)                                       # the sole gone yellow
    wash(sc, (0.15 + 0.2 * nz(sc, 5, 2, rng)) * sc.a, (140, 134, 124))
    return _rot_layer(sc, cx, cy, deg)


def _shoebox(w, h, cx, cy, deg, rng):
    """An open shoebox seen from above, its lid off: faded orange board, the walls' rims lit, the bottom in their
    shade, yellowed tissue paper crumpled in one end; a water stain, dust."""
    sc = Canvas(w, h)
    bw, bh = 22.0, 12.0
    x0, y0 = cx - bw / 2, cy - bh / 2
    om = sc.mask().rect(x0, y0, x0 + bw, y0 + bh).arr()
    sc.over(noise_rgb(sc, rng, [(0, (138, 106, 76)), (1, (152, 116, 82))], 8, 2), om)
    im = sc.mask().rect(x0 + 0.9, y0 + 0.9, x0 + bw - 0.9, y0 + bh - 0.9).arr()
    sc.over(noise_rgb(sc, rng, [(0, (104, 80, 58)), (1, (116, 88, 64))], 8, 2), im)
    sc.mul(0.8, im * (1 - shift_mask(im, int(1.2 * sc.ss), int(1.2 * sc.ss))))
    sc.mul(1.12, sc.mask().rect(x0, y0, x0 + bw, y0 + 0.5).arr())
    tis = blank_mask(sc)
    for _ in range(7):
        tx, ty = rng.uniform(x0 + 10, x0 + bw - 3), rng.uniform(y0 + 2.5, y0 + bh - 2.5)
        tis = np.maximum(tis, sc.mask().ellipse(tx - rng.uniform(2, 3.5), ty - rng.uniform(1.5, 2.5),
                                                tx + rng.uniform(2, 3.5), ty + rng.uniform(1.5, 2.5)).arr())
    tis = ragged(sc, tis, rng, 2, 0.5, 30) * im
    sc.over((176, 170, 154), tis)
    cr = sc.mask()
    for _ in range(9):
        tx, ty, a = rng.uniform(x0 + 10, x0 + bw - 2), rng.uniform(y0 + 2, y0 + bh - 2), rng.uniform(0, math.pi)
        cr.line([(tx, ty), (tx + 2.2 * math.cos(a), ty + 2.2 * math.sin(a))], 0.4)
    sc.mul(0.84, blur(cr.arr(), 2) * tis)
    stains(sc, rng, 0.3, 3, m=om)
    wash(sc, (0.15 + 0.2 * nz(sc, 5, 2, rng)) * om, (140, 134, 124))
    return _rot_layer(sc, cx, cy, deg)


def _shoebox_lid(w, h, cx, cy, deg, rng):
    """The shoebox's lid, right way up beside it: faded orange with a pale end panel, KICKZ and a line of small
    print, its side walls lit along the edge, one corner crushed; dust."""
    sc = Canvas(w, h)
    lw, lh = 23.4, 12.8
    x0, y0 = cx - lw / 2, cy - lh / 2
    m = sc.mask().rect(x0, y0, x0 + lw, y0 + lh).arr()
    sc.over(noise_rgb(sc, rng, [(0, (140, 108, 78)), (1, (154, 118, 84))], 8, 2), m)
    sc.over(noise_rgb(sc, rng, [(0, (168, 162, 146)), (1, (180, 174, 158))], 8, 2),
            sc.mask().rect(x0, y0, x0 + 5.0, y0 + lh).arr())
    t = vtext(sc, 'KICKZ', cx + 2.6, cy - 2.8, min(0.9, fit_sw('KICKZ', lw - 9, 1.2)), 0.9, 0.85, spacing=1.2)
    sc.over((196, 188, 166), t * 0.85)
    sc.over((196, 188, 166), sc.mask().rect(cx - 3.0, cy + 3.4, cx + 7.4, cy + 4.0).arr() * 0.5)
    sc.over((188, 160, 120), edge_of(m, sc, 0.8) * 0.4)
    cm = sc.mask().poly([(x0 + lw, y0 + lh - 4.2), (x0 + lw, y0 + lh), (x0 + lw - 4.6, y0 + lh)]).arr()
    sc.mul(0.86, cm)
    sc.over((170, 150, 120), sc.mask().line([(x0 + lw - 0.2, y0 + lh - 4.0), (x0 + lw - 4.4, y0 + lh - 0.2)], 0.4).arr() * 0.6)
    stains(sc, rng, 0.25, 3, m=m)
    wash(sc, (0.15 + 0.2 * nz(sc, 5, 2, rng)) * m, (140, 134, 124))
    return _rot_layer(sc, cx, cy, deg)


@tex(22649, 'floor_shoes', kind='sprite')
def floor_shoes():
    """Floor litter for KICKZ, 64x32 floor sprite seen from above (transparent round it): an opened shoebox
    with its lid beside it (KICKZ on the lid), two odd sneakers (a faded blue-grey suede one on its sole, a dull red
    canvas one fallen on its side); dusty."""
    w, h = 64, 32
    rng = R(649)
    c = Canvas(w, h)
    _drop(c, _shoebox_lid(w, h, 13, 10, -8, rng))
    _drop(c, _shoebox(w, h, 28, 23, 4, rng))
    _drop(c, _sneaker_top(w, h, 49, 9, -12, rng, (100, 108, 118), (172, 166, 152), (176, 170, 156)))
    _drop(c, _sneaker_side(w, h, 51, 24, 15, rng, (128, 70, 60), (160, 154, 142), (176, 170, 156)))
    wear_sprite(c, rng, dust=0.12, scuffs=4, soften=0.25, cap=168, desat_k=0.2, top_dust=0)
    return hard_alpha(c.result())
