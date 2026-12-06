"""STARLIGHT MALL overhaul, round 4: a second looted gun wall, a looted VHS island rack, the sneaker shop's rubber
floor, a torn shop carpet, a street lamp's lit lens, the dark above a missing ceiling tile, a burned-out city bus,
a car lying on its roof, a laundromat (dead washers, its floor) and a red aviation light.  Original and procedural
(no ROM pixels), lettering only, aged; through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import blur, rr_mask, circ  # noqa: F401
from tex_remake import (YX, up, nz, wash, tint, desat, streaks, stains, rust_runs, ragged, edge_of, screws, bevel,
                        noise_rgb, vtext, fit_sw, _dirt_soft, dust_top, soft_shadow, hard_alpha, _stamp, _ell_pts,
                        _bar_poly)
from tex_round3 import _crack_paths, _crack_mask, _peg_hook, _ammo_box, _rot_layer, _drop


def wrapx(c, f):
    """A mask drawn three times, at x, x - w and x + w, so a shape crossing the tile's side wraps."""
    return np.maximum(np.maximum(f(0), f(-c.w)), f(c.w))


def wrapxy(c, f):
    """As wrapx, both ways."""
    m = None
    for dy in (0, -c.h, c.h):
        for dx in (0, -c.w, c.w):
            v = f(dx, dy)
            m = v if m is None else np.maximum(m, v)
    return m


def roll_layer(layer, c, dx, dy=0):
    """Move a (rgb, coverage) layer dx, dy final pixels (wrapping)."""
    rgb, a = layer
    sx, sy = int(round(dx * c.ss)), int(round(dy * c.ss))
    return np.roll(np.roll(rgb, sx, 1), sy, 0), np.roll(np.roll(a, sx, 1), sy, 0)


# =====================================================================================
# 22650 AMMO DEPOT's north wall, looted (a second wall, not 22643 again)
# =====================================================================================

NCOL[22650] = 32


def _upright_gun(c, rng, x, ybot, lean=0.0, wood=(108, 72, 46)):
    """A pump shotgun standing on its butt at (x, ybot), muzzle up, leaning `lean` degrees to the right: drawn level
    on a scratch canvas and turned.  Returns its (rgb, coverage) layer."""
    from tex_records import _rifle
    sc = Canvas(c.w, c.h)
    bx, by = 50.0, ybot - 2.6
    _rifle(sc, bx, by, 0, wood=wood)
    sc.a = sc.a * (1 - sc.mask().rect(bx - 6.5, by + 5.2, bx - 0.5, by + 8.5).arr())   # no price tag
    rgb, a = _rot_layer(sc, bx, by + 2.4, 90 + lean)
    return roll_layer((rgb, a), c, x - bx, 0)


@tex(22650, 'gun_wall_looted_b')
def gun_wall_looted_b():
    """AMMO DEPOT's north wall after the looting, 64x128 like 22416 (512 x 1024 units, the shelf at the same row),
    seamless across, and laid out unlike 22643: a plain band of sun-faded green paint where 22416 has its frieze
    (a cleaner patch and four screw holes where a sign came down); an upright long-gun rack on the pegboard, its
    eight notched slots empty but for one pump gun leaning in its slot and a sling left hanging, paler narrow shapes
    on the board where the guns stood; below it two staggered rows of pistol pegs, empty, paler outlines round them,
    one pistol left hanging crooked; a water stain run down from the ceiling; the ammo shelf with big gaps, a carton
    on its side, one tipped against its neighbour, one knocked over half off the edge with loose rounds spilled; a
    bank of steel drawers under it, one drawer gone (its runners in the dark slot), one pulled out, rust at the
    foot."""
    from tex_records import _pistol
    from tex_shops import rect
    w, h = 64, 128
    rng = R(650)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (148, 116, 80)), (1, (170, 136, 96))], 4, 3))
    slots = [4.0 + 8 * k for k in range(8)]
    pegs = [(3.0 + 12.8 * k, 62.0) for k in range(5)] + [(9.4 + 12.8 * k, 75.0) for k in range(5)]
    # what kept the board clean: the guns that stood in the rack, the pistols that hung on the pegs
    sil = blank_mask(c)
    for k, sx in enumerate(slots):
        lay = _upright_gun(c, rng, sx, 51.0, lean=rng.uniform(-2, 2))
        sil = np.maximum(sil, lay[1])
    for (px, py) in pegs:
        sil = np.maximum(sil, wrapx(c, lambda dx: _pistol_mask(c, px - 4.5 + dx, py + 1.2)))
    sil = blur(sil, 2, wrap=True)
    gr = stretch(nz(c, 6, 3, rng), 0.2, 0.9)
    c.mul(1 - (0.2 + 0.12 * gr) * (1 - sil))
    wash(c, (0.12 + 0.1 * gr) * (1 - sil), (118, 110, 98))
    holes = c.mask()
    for y in range(12, 96, 3):                                              # pegboard holes
        for x in range(1, 64, 3):
            holes.rect(x, y, x + 1, y + 1)
    c.over((72, 52, 36), holes.arr() * 0.85)
    # a water stain run down from the ceiling, its tide lines brown
    run = np.exp(-((X - 40 - 3 * np.sin(Y / 9.0)) / 7.0) ** 2) * np.clip(1 - (Y - 11) / 70, 0, 1)
    stains(c, rng, 0.5, 4, bloom=(142, 116, 80), tide=(104, 78, 50), lo=0.5, m=np.clip(run * 1.6, 0, 1))
    # the band: dark at the ceiling, then plain green paint gone chalky in the sun; where a sign hung, cleaner
    c.over((30, 26, 26), c.mask().rect(0, 0, w, 4).arr())
    band = c.mask().rect(0, 4, w, 10).arr()
    c.over(noise_rgb(c, rng, [(0, (70, 84, 64)), (1, (84, 98, 74))], 8, 2), band)
    wash(c, 0.4 * (0.45 + 0.6 * nz(c, 5, 2, rng)) * band, (150, 152, 136))
    patch = c.mask().rect(14, 4.6, 50, 9.4).arr()
    c.over((78, 94, 70), patch * 0.7)
    for (sx, sy) in ((15.4, 5.6), (48.6, 5.6), (15.4, 8.4), (48.6, 8.4)):
        circ(c, (52, 46, 40), sx, sy, 0.5)
    c.over((176, 168, 150), c.mask().rect(0, 10, w, 11).arr())
    c.mul(0.8, c.mask().rect(0, 11, w, 11.8).arr())
    # the rack: a top rail with notches, a base block with cups, eight slots
    rail = c.mask().rect(0, 15, w, 19).arr()
    c.over(noise_rgb(c, rng, [(0, (100, 68, 44)), (1, (118, 82, 52))], 12, 2, cy=2), rail)
    c.mul(1.2, c.mask().rect(0, 15, w, 15.6).arr())
    c.over((0, 0, 0), c.mask().rect(0, 19, w, 20).arr() * 0.3)
    for sx in slots:
        c.over((46, 34, 26), c.mask().ellipse(sx - 1.6, 13.8, sx + 1.6, 17.6).arr() * rail)
    base = c.mask().rect(0, 50, w, 55).arr()
    c.over(noise_rgb(c, rng, [(0, (96, 66, 42)), (1, (114, 80, 50))], 12, 2, cy=2), base)
    c.mul(1.18, c.mask().rect(0, 50, w, 50.8).arr())
    c.mul(0.72, c.mask().rect(0, 54, w, 55).arr())
    c.over((0, 0, 0), c.mask().rect(0, 55, w, 56.2).arr() * 0.3)
    for sx in slots:
        c.over((50, 36, 26), rr_mask(c, sx - 2.0, 50.4, sx + 2.0, 52.4, 0.6) * 0.9)
    dust_top(c, base, 0.45)
    dust_top(c, rail, 0.35)
    # one pump gun left, leaning in slot 5; a sling hanging from slot 2's notch
    lay = _upright_gun(c, rng, slots[5], 51.2, lean=5.5, wood=(104, 70, 46))
    _drop(c, lay, 0.4)
    dust_top(c, lay[1], 0.3)
    sling = c.mask().line([(slots[2] - 0.8, 17.5), (slots[2] - 1.6, 30), (slots[2] - 0.6, 38.5), (slots[2] + 0.8, 39),
                           (slots[2] + 1.4, 30), (slots[2] + 0.9, 17.5)], 0.7).arr()
    c.over((0, 0, 0), blur(shift_mask(sling, int(0.6 * c.ss), int(0.8 * c.ss)), 2) * (1 - sling) * 0.3)
    c.over((84, 82, 60), sling)
    c.over((150, 146, 136), c.mask().rect(slots[2] - 1.0, 38.2, slots[2] + 1.0, 39.6).arr() * 0.8)   # its buckle
    # the pistol pegs, empty, and one pistol hanging crooked
    for (px, py) in pegs:
        _peg_hook(c, px, py - 1.2, py + 1.0)
    sc = Canvas(w, h)
    px, py = pegs[7]
    _pistol(sc, px - 4.5, py + 1.2, (52, 54, 58), grip=(84, 60, 42))
    _drop(c, _rot_layer(sc, px + 0.5, py + 1.6, -14), 0.35)
    # tags: one left on the rail, a strip of tape where another was
    tg = c.mask().poly([(29.5, 19.6), (34.0, 20.4), (33.4, 23.2), (28.9, 22.4)]).arr()
    c.over((0, 0, 0), blur(shift_mask(tg, int(0.6 * c.ss), int(0.8 * c.ss)), 2) * (1 - tg) * 0.3)
    c.over((166, 152, 100), tg)
    c.over((176, 164, 120), c.mask().rect(52.4, 19.4, 55.0, 20.2).arr() * 0.45)
    # the ammo shelf: big gaps; a carton on its side, one tipped against its neighbour, one knocked over half off
    c.over((72, 70, 72), c.mask().rect(0, 96, w, 98).arr())
    c.mul(1.25, c.mask().rect(0, 96, w, 96.5).arr())
    for (bx0, bx1) in ((9, 21), (41, 52)):                                  # where cartons stood, less dusty
        c.over((150, 140, 118), c.mask().rect(bx0, 95.4, bx1, 96).arr() * 0.25)
    _ammo_box(c, 2.0, 88.0, 8.0, 96.0, (138, 74, 62), rng)
    _ammo_box(c, 21.5, 91.5, 30.5, 96.0, (84, 98, 124), rng, lying=True)
    _ammo_box(c, 35.0, 89.0, 41.0, 96.0, (90, 112, 84), rng)
    sc = Canvas(w, h)
    _ammo_box(sc, 28.0, 89.0, 34.0, 96.0, (150, 126, 70), rng)
    _drop(c, _rot_layer(sc, 34.0, 96.0, 24), 0.4)                           # tipped against the green one
    sc = Canvas(w, h)
    _ammo_box(sc, 54.0, 88.5, 61.0, 96.0, (132, 70, 60), rng)
    _drop(c, _rot_layer(sc, 61.0, 96.0, 68), 0.45)                          # knocked over, hanging off the edge
    for (rx, ry) in ((12.2, 95.2), (14.0, 95.3), (46.6, 95.2), (48.2, 95.1), (50.4, 95.3), (44.0, 97.0)):
        c.over((160, 134, 78), c.mask().rect(rx, ry, rx + 1.3, ry + 0.75).arr() * 0.9)
        c.mul(1.2, c.mask().rect(rx, ry, rx + 0.5, ry + 0.75).arr())
    # the drawers: two banks of three, steel; one gone, one pulled out
    cab = c.mask().rect(0, 98, w, 126).arr()
    c.over(noise_rgb(c, rng, [(0, (90, 92, 96)), (1, (104, 106, 110))], 6, 3, cy=12), cab)
    for col_x in (0, 32):
        c.mul(0.66, c.mask().rect(col_x, 98, col_x + 0.8, 126).arr())
        for r, (y0, y1) in enumerate(((99, 107.6), (108.4, 117), (117.8, 125.6))):
            x0, x1 = col_x + 1.6, col_x + 30.4
            if (col_x, r) == (32, 1):                                       # gone: the dark slot, its runners
                slot = c.mask().rect(x0, y0, x1, y1).arr()
                c.over(ramp(np.clip((Y - y0) / (y1 - y0), 0, 1), [(0, (34, 32, 32)), (1, (56, 54, 54))]), slot)
                c.over((86, 86, 88), c.mask().rect(x0, y1 - 1.6, x0 + 1.4, y1 - 0.6).rect(x1 - 1.4, y1 - 1.6, x1, y1 - 0.6).arr())
                c.over((40, 38, 38), c.mask().rect(x0 + 1.4, y1 - 1.6, x1 - 1.4, y1 - 0.6).arr() * 0.6)   # the runners
                c.over((124, 104, 70), c.mask().rect(x0 + 18, y1 - 4.6, x0 + 23, y1 - 1.6).arr() * 0.7)  # a box left
                continue
            if (col_x, r) == (0, 2):                                        # pulled out: its sides and shadow
                c.over((0, 0, 0), c.mask().rect(x0, y1, x1 + 1.2, y1 + 0.8).arr() * 0.4)
                c.over((78, 80, 84), c.mask().rect(x1, y0 + 0.6, x1 + 1.2, y1).arr())
                x0, x1, y0, y1 = x0 - 0.6, x1 + 0.6, y0 - 0.4, y1 + 0.2
            bevel(c, x0, y0, x1, y1, 0.16)
            hx = (x0 + x1) / 2
            c.over((132, 130, 126), c.mask().rect(hx - 4, y0 + 2.4, hx + 4, y0 + 3.4).arr())
            c.mul(1.2, c.mask().rect(hx - 4, y0 + 2.4, hx + 4, y0 + 2.8).arr())
            c.over((150, 144, 128), c.mask().rect(hx - 2, y0 + 4.6, hx + 2, y0 + 6.2).arr() * 0.5)   # label holder
    for (dx, dy, rx, ry) in ((10, 103, 2.6, 1.4), (50, 121, 2.2, 1.3)):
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


def _pistol_mask(c, x, y, s=1.0):
    """A pistol's silhouette (as tex_records._pistol draws it), muzzle left, top-left at (x, y)."""
    md = c.mask()
    md.rect(x, y, x + 9 * s, y + 2.4 * s)
    md.poly([(x + 6 * s, y + 2.4 * s), (x + 9 * s, y + 2.4 * s), (x + 10 * s, y + 7 * s), (x + 7 * s, y + 7 * s)])
    return md.arr()


# =====================================================================================
# 22651 VIDEO VAULT's island rack, looted (the same size and shelves as 22364)
# =====================================================================================

@tex(22651, 'vhs_rack_looted')
def vhs_rack_looted():
    """The free-standing VHS rack's face picked over, 64x64 like 22364 (512 x 512 units, bottom-aligned), seamless
    across: its four light shelves with more than half the slots empty, the tapes left leaning into the gaps, a few
    fallen flat, the shelf dust lying where the tapes stood; lettering only (label bands), dust."""
    from tex_remake_b import _vhs_back, _vhs_finish
    from tex_round3 import _vhs_shelf_looted
    w = h = 64
    rng = R(651)
    lr = np.random.default_rng(651)
    c = Canvas(w, h)
    _vhs_back(c, rng)
    for r, sy in enumerate((14, 30, 46, 62)):
        _vhs_shelf_looted(c, lr, sy, 'new', fill=(0.58, 0.5, 0.62, 0.46)[r])
    _vhs_finish(c, rng)
    wash(c, 0.08 * (0.5 + 0.8 * nz(c, 5, 2, rng)), (140, 136, 128))
    return c.result()


# =====================================================================================
# 22652 KICKZ: studded rubber floor tile, worn
# =====================================================================================

@tex(22652, 'floor_rubber_tile')
def floor_rubber_tile():
    """KICKZ's floor, 64x64, seamless both ways: four 32-texel tiles of grey commercial raised-disc rubber (not the
    gym's speckled mat, 22359): low round studs on an 8-texel grid, each lit up-left and shaded down-right; the
    tiles' tones a little different, their butt joints dark with dirt; worn smooth and paler along a diagonal
    traffic lane, dirt packed round the studs' feet, black heel scuffs gone grey, a tile corner lifted, grit."""
    w = h = 64
    rng = R(652)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (96, 96, 94)), (1, (112, 112, 108))], 8, 3))
    c.mul(0.95 + 0.07 * nz(c, 40, 2, rng))                                  # the rubber's fine grain
    for ty in range(2):
        for tx in range(2):
            c.mul(rng.uniform(0.94, 1.05), c.mask().rect(tx * 32, ty * 32, tx * 32 + 32, ty * 32 + 32).arr())
    lane = np.exp(-((((X - Y) % 64) - 30) / 11.0) ** 2)                     # a diagonal traffic lane
    lane = np.maximum(lane, np.exp(-((((X - Y) % 64) - 94) / 11.0) ** 2))
    # the studs: raised discs, lit from the top left
    st = c.mask()
    for gy in range(8):
        for gx in range(8):
            st.circle(gx * 8 + 4, gy * 8 + 4, 1.9)
    sm = st.arr()
    k = c.ss // 2
    c.over((0, 0, 0), blur(np.roll(np.roll(sm, k + 1, 0), k + 1, 1), 2, wrap=True) * (1 - sm) * 0.45)   # shadow
    c.over((70, 64, 56), np.clip(blur(sm, 3, wrap=True) * 2.2 - sm * 2.5, 0, 1) * (0.4 + 0.5 * (1 - lane)) * 0.55)  # dirt round them
    c.mul(1.08, sm)
    c.mul(1.26, sm * np.clip(np.roll(np.roll(1 - sm, k, 0), k, 1), 0, 1))  # lit up-left rims
    c.mul(0.72, sm * np.clip(np.roll(np.roll(1 - sm, -k, 0), -k, 1), 0, 1))
    c.mul(1 + 0.12 * lane * sm)                                             # worn smooth, paler, in the lane
    wash(c, 0.12 * lane, (128, 126, 120))
    # the joints, dirt in them
    jm = c.mask().rect(0, 0, w, 0.7).rect(0, 32, w, 32.7).rect(0, 0, 0.7, h).rect(32, 0, 32.7, h).arr()
    c.over((54, 50, 46), jm * 0.85)
    c.mul(1.1, c.mask().rect(0, 0.7, w, 1.3).rect(0, 32.7, w, 33.3).rect(0.7, 0, 1.3, h).rect(32.7, 0, 33.3, h).arr())
    # a corner lifted: a little lighter on its raised edge, a dark gap under it
    lift = c.mask().poly([(32.7, 32.7), (40, 32.7), (32.7, 40)]).arr()
    c.mul(1 + 0.14 * lift)
    c.over((40, 38, 36), c.mask().poly([(32.7, 32.7), (40.6, 32.7), (40, 33.6), (33.6, 40), (32.7, 40.6)]).arr() * (1 - lift) * 0.7)
    # heel scuffs: short dark curved marks, grey with age
    sc = c.mask()
    for _ in range(26):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a, L, bend = rng.uniform(0, math.pi), rng.uniform(2.5, 7), rng.uniform(-0.4, 0.4)
        pts = [(x0 + t * L * math.cos(a + bend * t), y0 + t * L * math.sin(a + bend * t)) for t in np.linspace(0, 1, 5)]
        for dx in (0, -w, w):
            for dy in (0, -h, h):
                sc.line([(px + dx, py + dy) for px, py in pts], rng.uniform(0.4, 0.8))
    c.over((58, 56, 56), sc.arr() * 0.45)
    # grit and dust, a darker film of traffic grime, more at the lane's edges
    g = up((rng.random((h, w)) < 0.04).astype(float), c)
    c.over((150, 144, 132), g * 0.3)
    c.over((44, 40, 36), up((rng.random((h, w)) < 0.025).astype(float), c) * 0.4)
    edge = np.clip(np.exp(-((((X - Y) % 64) - 30) / 18.0) ** 2) - lane, 0, 1)
    c.mul(1 - 0.12 * edge * stretch(nz(c, 6, 3, rng), 0.3, 0.8))
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


# =====================================================================================
# 22653 the toy shop's carpet, torn up in patches
# =====================================================================================

@tex(22653, 'carpet_torn')
def carpet_torn():
    """A dark shop carpet torn up in patches, 64x64 floor, seamless both ways: charcoal blue-grey loop pile with
    lighter and darker flecks, ripped away in ragged patches (about a third of the floor) to the pale vinyl tile
    under it, the tile's joints showing, combed ridges of old yellow-brown adhesive on it with tufts of fibre stuck
    in them; the carpet's cut edges showing its pale jute backing and frayed fibres, a soft shadow on the tile at
    its edge; dust and grit.  (It lies under the one working light, so it is clearly lighter on average than the
    shop's dark carpet: mean luma about 70.)"""
    w = h = 64
    rng = R(653)
    c = Canvas(w, h)
    Y, X = YX(c)
    # the carpet: loop pile in tufted rows, flecked
    pile = noise_rgb(c, rng, [(0, (44, 46, 56)), (1, (60, 62, 72))], 8, 3)
    c.put_rgb(pile)
    c.mul(0.9 + 0.2 * nz(c, 48, 2, rng))
    c.mul(1 - 0.08 * (np.floor(Y * 2) % 2))                                  # the tufting rows
    fl = up((rng.random((h, w)) < 0.07).astype(float), c)
    c.over((88, 88, 98), fl * 0.5)
    c.over((30, 30, 36), up((rng.random((h, w)) < 0.06).astype(float), c) * 0.6)
    # the torn patches: a few irregular pieces pulled up, one a long strip, their edges ragged (wrapped)
    patches = [(15.0, 17.0, 13.0, 0.8, 0.4), (46.0, 43.0, 13.5, 0.9, -0.3), (52.0, 9.0, 7.0, 1.0, 0.0),
               (14.0, 50.0, 17.0, 0.34, 0.45)]
    hole = blank_mask(c)
    for (px, py, rad, asp, rot) in patches:
        n = 14
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
            rr = rad * (rng.uniform(0.75, 1.15) if rng.random() > 0.25 else rng.uniform(0.35, 0.55))   # notches
            u, v = rr * math.cos(a), rr * asp * math.sin(a)
            pts.append((u * math.cos(rot) - v * math.sin(rot), u * math.sin(rot) + v * math.cos(rot)))
        hole = np.maximum(hole, wrapxy(c, lambda dx, dy: c.mask().poly([(px + x + dx, py + y + dy) for x, y in pts]).arr()))
    hole = ragged(c, hole, rng, 1, 1.0, 64)
    hole = (hole > 0.5).astype(float)
    # the tile under it: pale vinyl, 32-texel tiles, glue in combed ridges, fibre stuck in it
    tile = noise_rgb(c, rng, [(0, (160, 154, 138)), (1, (180, 174, 158))], 6, 3)
    for ty in range(2):
        for tx in range(2):
            tile = tile * np.where(c.mask().rect(tx * 32, ty * 32, tx * 32 + 32, ty * 32 + 32).arr()[..., None] > 0.5,
                                   rng.uniform(0.95, 1.04), 1.0)
    c.over(tile, hole)
    jm = c.mask().rect(0, 16, w, 16.6).rect(0, 48, w, 48.6).rect(16, 0, 16.6, h).rect(48, 0, 48.6, h).arr()
    c.over((112, 106, 94), jm * hole * 0.7)
    # the old adhesive, combed in arcs by the layer's trowel, yellow-brown; grey felt of the backing torn off in it
    d = np.sqrt((X % 16 - 8) ** 2 + (Y % 16 + 6) ** 2)
    comb = 0.5 + 0.5 * np.sin(d * 2 * math.pi / 2.2)
    glue = stretch(nz(c, 5, 3, rng), 0.25, 0.6) * hole
    c.over((132, 108, 68), glue * (0.3 + 0.5 * (comb > 0.5)))
    c.mul(1 - 0.14 * glue * (comb < 0.35))
    felt = stretch(nz(c, 12, 3, rng), 0.6, 0.75) * hole
    c.over((96, 92, 86), felt * 0.7)
    tufts = up((rng.random((h, w)) < 0.06).astype(float), c) * glue
    c.over((52, 54, 64), blur(tufts, 1) * 0.8)
    # the edge: a soft shadow on the tile, the jute backing and frayed fibres along the cut
    rim = edge_of(1 - hole, c, 0.7)
    c.over((0, 0, 0), blur(np.roll(np.roll(1 - hole, c.ss // 2, 0), c.ss // 2, 1), 3, wrap=True) * hole * 0.3)
    c.over((150, 132, 98), rim * (0.6 + 0.4 * (nz(c, 40, 2, rng) > 0.45)) * 0.9)
    fr = dilate(rim * (nz(c, 60, 2, rng) > 0.62), c.ss // 2)
    c.over((76, 76, 86), np.roll(np.roll(fr, c.ss // 2, 0), -c.ss // 2, 1) * hole * 0.8)   # frayed fibres
    # a flap of carpet torn back and lying folded over, its pale backing up, a shadow under its edge
    flap = c.mask().poly([(30.5, 40.0), (37.0, 33.5), (39.5, 41.5), (35.0, 46.0)]).arr()
    c.over((0, 0, 0), blur(np.roll(np.roll(flap, c.ss, 0), c.ss, 1), 3, wrap=True) * (1 - flap) * 0.4)
    c.over(noise_rgb(c, rng, [(0, (124, 110, 82)), (1, (150, 134, 102))], 30, 2), flap)
    c.mul(1 - 0.08 * (np.floor((X + Y) * 1.4) % 2), flap)                  # its woven backing
    c.over((60, 62, 72), edge_of(flap, c, 0.5) * 0.7)
    # dust and grit over all of it
    wash(c, 0.08 + 0.1 * stretch(nz(c, 4, 3, rng), 0.3, 0.85), (130, 124, 112))
    c.over((170, 162, 146), up((rng.random((h, w)) < 0.02).astype(float), c) * 0.35)
    _dirt_soft(c, rng, 0.15, 4)
    return c.result()


# =====================================================================================
# 22654 a working street lamp's lens, lit (drawn unshaded by the map)
# =====================================================================================

NCOL[22654] = 16


@tex(22654, 'lamp_lens', kind='sprite')
def lamp_lens():
    """The glowing lens of a working sodium street lamp seen from below and the side, 32x16: a shallow dished
    refractor, warm white-orange at its hottest just below the middle, falling off softly through amber to a dull
    orange at the rim; faint prism ribs across it.  No outline, no housing; the peak stays below pure white (the
    sprite is drawn unshaded).  Transparent round it."""
    w, h = 32, 16
    rng = R(654)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, cy, rx, ry = 16.0, 7.6, 15.2, 6.6
    u = (X - cx) / rx
    v = (Y - cy) / ry
    r = np.sqrt(u * u + v * v)
    lens = np.clip((1.0 - r) * 30, 0, 1)
    hot = np.sqrt(((X - 16.0) / 9.0) ** 2 + ((Y - 9.0) / 3.6) ** 2)          # the hot spot, a little low (the dish)
    t = np.clip(1 - hot / 1.9, 0, 1) ** 1.6
    rgb = ramp(t, [(0, (132, 66, 30)), (0.25, (176, 96, 42)), (0.5, (214, 138, 66)), (0.75, (236, 184, 112)),
                   (1, (244, 222, 172))])
    ribs = 1 - 0.05 * (0.5 + 0.5 * np.cos(Y * 2 * math.pi / 1.6)) * np.clip(1 - t * 1.4, 0, 1)
    rgb = rgb * ribs[..., None]
    rgb = rgb * (0.97 + 0.06 * nz(c, 10, 2, rng))[..., None]
    c.over(np.clip(rgb, 0, 244), lens)
    return hard_alpha(c.result())


# =====================================================================================
# 22655 the dark above a missing drop-ceiling tile
# =====================================================================================

@tex(22655, 'ceiling_plenum')
def ceiling_plenum():
    """The space above a missing drop-ceiling tile, 64x64, seamless both ways, near black (mean luma about 16): a
    dull galvanised duct running across, its joints and a faint edge of light along its lower lip, a steel joist
    strip crossing above it, dust lying grey on their upper edges, a sagging cable or two, wisps of old insulation,
    dust motes."""
    w = h = 64
    rng = R(655)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (9, 9, 9)), (1, (17, 16, 15))], 5, 3))
    # the joist strip, behind: a dark steel web with a flange each side, running down the tile
    jx = 44.0
    jw = c.mask().rect(jx, 0, jx + 6, h).arr()
    c.over((22, 21, 20), jw)
    c.over((38, 35, 31), c.mask().rect(jx, 0, jx + 1.2, h).arr())
    c.over((14, 13, 12), c.mask().rect(jx + 4.8, 0, jx + 6, h).arr())
    for y in range(4, 64, 16):                                              # its bolt holes
        circ(c, (8, 8, 8), jx + 3, y, 0.6)
    c.over((40, 38, 34), c.mask().rect(jx, 0, jx + 1.2, h).arr() * (nz(c, 30, 2, rng, cy=30) > 0.5) * 0.6)
    # the duct, in front, across the tile
    y0, y1 = 18.0, 36.0
    dm = c.mask().rect(0, y0, w, y1).arr()
    c.over(ramp(np.clip((Y - y0) / (y1 - y0), 0, 1), [(0, (40, 40, 41)), (0.2, (31, 31, 32)), (0.8, (21, 21, 22)),
                                                      (1, (15, 15, 16))]), dm)
    c.mul(0.9 + 0.2 * nz(c, 20, 2, rng, cy=4), dm)
    for x in (6.0, 38.0):                                                   # its joints (drive cleats)
        c.over((40, 40, 41), c.mask().rect(x, y0, x + 1.4, y1).arr())
        c.over((12, 12, 12), c.mask().rect(x + 1.4, y0, x + 1.9, y1).arr())
    c.over((58, 58, 57), c.mask().rect(0, y0, w, y0 + 0.7).arr())           # its top edge
    c.over((26, 25, 24), c.mask().rect(0, y1 - 0.6, w, y1).arr())
    c.over((6, 6, 6), c.mask().rect(0, y1, w, y1 + 1.6).arr() * 0.6)        # its shadow on what is behind
    c.over((54, 50, 44), c.mask().rect(0, y0 - 0.9, w, y0).arr() * stretch(nz(c, 30, 2, rng, cy=2), 0.3, 0.8))  # dust on it
    c.over((50, 48, 44), dm * stretch(nz(c, 8, 3, rng), 0.55, 0.85) * 0.25)
    # a hanger strap, a sagging cable
    c.over((30, 30, 30), c.mask().rect(24, 0, 25, y0).arr())
    cab = c.mask()
    pts = [(x, 44 + 7 * math.sin(math.pi * x / 64.0)) for x in np.linspace(-1, 65, 20)]
    cab.line(pts, 0.8)
    cm = cab.arr()
    c.over((24, 22, 21), cm)
    c.over((44, 42, 40), cm * np.clip(1 - np.abs(np.roll(cm, c.ss // 3, 0) - cm), 0, 1) * 0.4)
    # old insulation wisps, dust motes
    ins = stretch(nz(c, 7, 4, rng), 0.66, 0.8) * (1 - dm) * (Y > 40)
    c.over((44, 38, 26), ins * 0.6)
    c.over((58, 54, 48), up((rng.random((h, w)) < 0.05).astype(float), c) * 0.45)
    c.over((4, 4, 4), up((rng.random((h, w)) < 0.05).astype(float), c) * 0.5)
    return c.result()


# =====================================================================================
# 22656-22658 a burned-out city bus
# =====================================================================================

def _char(c, rng, k_rust=1.0):
    """Charred metal: black-brown soot, grey ash, rust blooms with crisp rims, a blue-straw heat tint, pitting."""
    base = noise_rgb(c, rng, [(0, (22, 20, 20)), (0.55, (40, 37, 35)), (1, (62, 57, 52))], 14, 4)
    rn = nz(c, 18, 4, rng)
    rust = stretch(rn, 0.57, 0.61) * k_rust
    base = mix(base, noise_rgb(c, rng, [(0, (78, 50, 36)), (1, (116, 74, 48))], 40, 2), rust * 0.85)
    rim = np.clip(1 - np.abs(rn - 0.59) * 40, 0, 1) * k_rust
    base = mix(base, col((132, 94, 66)), rim * 0.25)
    fine = stretch(nz(c, 60, 2, rng), 0.62, 0.7) * k_rust                   # fine rust freckling
    base = mix(base, col((92, 58, 40)), fine * 0.5)
    base = mix(base, col((70, 74, 92)), stretch(nz(c, 8, 3, rng), 0.64, 0.72) * 0.25)
    base = mix(base, col((118, 114, 108)), stretch(nz(c, 26, 3, rng), 0.68, 0.74) * 0.5)    # ash
    pits = up((rng.random((c.h, c.w)) > 0.92).astype(float), c)
    return base * (1 - 0.3 * pits)[..., None]


def _burn_edge(c, rng, burnt, paint):
    """Lay surviving paint where burnt < 0.5 and blister the boundary: scorched brown, bubbled flakes."""
    keep = np.clip((0.5 - burnt) * 10, 0, 1)
    c.over(paint, keep)
    scorch = np.clip(1 - np.abs(burnt - 0.5) * 7, 0, 1)
    c.over((104, 76, 46), scorch * 0.7)
    c.over((48, 36, 26), np.clip(1 - np.abs(burnt - 0.6) * 12, 0, 1) * 0.7)
    bub = scorch * (nz(c, 70, 2, rng) > 0.6)
    c.over((176, 160, 128), bub * 0.6)
    c.over((40, 30, 24), np.roll(bub, c.ss // 2, 0) * (1 - bub) * scorch * 0.5)
    return keep


NCOL[22656] = 32


@tex(22656, 'bus_burned_side', kind='sign')
def bus_burned_side():
    """A burned-out city bus seen from the side, 256x64 (about 12 m long, the front at the right): a rear-engined
    single-decker, its window band blown out to dark openings (the far side's windows a dim grey through them,
    the seat frames a charred line, a few glass shards left in the frames), the doors gone (a stanchion in the rear
    doorway, a door leaf hanging in the front one); the paint burned off most of it to sooty black and rust, soot
    plumes run up from every window to the roof; low at the back the cream and teal livery survives, scorched
    brown and blistered at its edge, with a half-burned CITY TRANSIT on it; the engine louvres; two wheel arches,
    the tyres burned away to the bare rusted rims and their bead wire; dirt."""
    w, h = 256, 64
    rng = R(656)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(_char(c, rng))
    # the livery where it survived: low and toward the back, where the fire was coolest
    burnt = 0.32 + 0.6 * np.clip((X - 34) / 110, 0, 1) + 0.5 * np.clip((40 - Y) / 14, 0, 1) \
        + 0.35 * (nz(c, 6, 3, rng) - 0.5) + 0.15 * (nz(c, 24, 2, rng) - 0.5)
    paint = noise_rgb(c, rng, [(0, (166, 158, 138)), (1, (186, 178, 156))], 20, 3)
    teal = c.mask().rect(0, 44, w, 50).arr()
    paint = mix(paint, noise_rgb(c, rng, [(0, (66, 96, 94)), (1, (80, 110, 106))], 20, 2), teal)
    keep = _burn_edge(c, rng, burnt, paint)
    wash(c, keep * (0.18 + 0.2 * stretch(nz(c, 10, 3, rng), 0.2, 0.9)), (92, 84, 74))   # soot filmed over it
    lt = vtext(c, 'CITY TRANSIT', 66, 34.5, 1.15, 1.1, 1.0, spacing=1.35)
    c.over((84, 100, 100), lt * keep * 0.45)
    c.over((86, 66, 44), lt * np.clip(1 - np.abs(burnt - 0.5) * 5, 0, 1) * 0.4)
    # the roof edge and its gutter, the belt rail under the windows, the skirt
    c.mul(0.78, c.mask().rect(0, 0, w, 2.2).arr())
    c.mul(1.2, c.mask().rect(0, 2.2, w, 3.0).arr())
    c.mul(1.2, c.mask().rect(0, 30.0, w, 30.8).arr())
    c.mul(0.7, c.mask().rect(0, 30.8, w, 31.6).arr())
    c.mul(0.72, c.mask().rect(0, 56.5, w, h).arr())
    # the window openings (passenger bays, the driver's window) and the doorways
    wins = [(10, 34), (37, 61), (64, 88), (114, 138), (141, 165), (168, 192), (198, 222)]
    doors = [(91, 111), (227, 248)]
    op = blank_mask(c)
    for (x0, x1) in wins:
        op = np.maximum(op, rr_mask(c, x0, 5.5, x1, 28.0, 1.2))
    for (x0, x1) in doors:
        op = np.maximum(op, rr_mask(c, x0, 5.5, x1, 56.5, 1.0))
    # soot plumes up from the openings, before the openings themselves
    plume = blank_mask(c)
    for (x0, x1) in wins + doors:
        cxp = (x0 + x1) / 2
        plume = np.maximum(plume, np.exp(-((X - cxp) / ((x1 - x0) * 0.42)) ** 2) * np.clip((12 - Y) / 10, 0, 1))
    c.mul(1 - 0.55 * plume * (0.6 + 0.6 * nz(c, 20, 2, rng)))
    inside = ramp(np.clip((Y - 5) / 51, 0, 1), [(0, (24, 22, 22)), (0.4, (17, 16, 16)), (1, (12, 11, 11))])
    c.over(inside, op)
    farwin = c.mask()
    for (x0, x1) in wins:                                                   # the far side's windows, dim
        farwin.rect(x0 + 2.5, 8.0, x1 - 1.0, 17.5)
    fw = farwin.arr() * op
    c.over((52, 52, 56), fw * (0.7 + 0.3 * nz(c, 10, 2, rng)))
    for x in range(0, w, 27):                                               # far pillars across them
        c.over((18, 17, 17), c.mask().rect(x + 4, 7.5, x + 6.5, 18).arr() * fw)
    seats = c.mask()
    for x in range(12, 222, 9):                                             # charred seat frames
        seats.line([(x, 28), (x + 1.2, 19.5), (x + 6.2, 19.5)], 0.6)
    c.over((44, 36, 30), seats.arr() * op * 0.8)
    for (x0, x1) in doors:                                                  # steps, a stanchion
        c.over((40, 36, 32), c.mask().rect(x0 + 1, 48, x1 - 1, 49.2).rect(x0 + 1, 52.5, x1 - 1, 53.6).arr() * op)
    c.over((92, 58, 36), c.mask().rect(100.4, 6, 101.6, 56).arr() * 0.85)
    leaf = c.mask().poly([(244.0, 7), (247.5, 7), (247.0, 54), (241.5, 53.0)]).arr()
    c.over((46, 40, 36), leaf)
    c.over((22, 20, 20), c.mask().rect(242.5, 12, 245.5, 30).rect(242.0, 33, 245.0, 50).arr() * leaf * 0.85)
    # the frames: rusted rims round the openings, a few shards left in them
    fr = np.clip(dilate(op, c.ss) - op, 0, 1)
    c.over((96, 58, 36), fr * 0.7)
    c.mul(1.2, np.clip(np.roll(op, c.ss, 0) - op, 0, 1))                     # the lower lips catch the light
    sh = c.mask()
    for (x0, x1) in wins:
        for _ in range(int(rng.integers(0, 3))):
            side = rng.integers(4)
            if side == 0:
                sx, sy = rng.uniform(x0 + 2, x1 - 4), 5.6
                sh.poly([(sx, sy), (sx + rng.uniform(2, 4), sy), (sx + rng.uniform(0.5, 2), sy + rng.uniform(2, 5))])
            elif side == 1:
                sx, sy = rng.uniform(x0 + 2, x1 - 4), 28.0
                sh.poly([(sx, sy), (sx + rng.uniform(2, 4), sy), (sx + rng.uniform(0.5, 2), sy - rng.uniform(2, 4))])
            else:
                sx = x0 if side == 2 else x1
                sy = rng.uniform(8, 24)
                d = 1 if side == 2 else -1
                sh.poly([(sx, sy), (sx, sy + rng.uniform(2, 5)), (sx + d * rng.uniform(1.5, 4), sy + rng.uniform(0, 2))])
    c.over((112, 116, 116), sh.arr() * op * 0.7)
    # the engine louvres at the back, low
    for y in range(36, 52, 3):
        c.mul(0.6, c.mask().rect(3, y, 30, y + 1.0).arr())
        c.mul(1.25, c.mask().rect(3, y + 1.0, 30, y + 1.5).arr())
    # the wheel arches: dark recesses, the rims burned bare, bead wire, the hubs
    for ax in (72.0, 204.0):
        arch = np.maximum(c.mask().ellipse(ax - 14, 41, ax + 14, 69).arr(), c.mask().rect(ax - 14, 55, ax + 14, h + 1).arr())
        c.over((12, 11, 11), blur(arch, 2))
        c.over((96, 58, 36), np.clip(dilate(arch, c.ss) - arch, 0, 1) * (Y < 58) * 0.6)
        rim = c.mask().circle(ax, 54.5, 8.6).arr()
        c.over(noise_rgb(c, rng, [(0, (50, 40, 34)), (1, (84, 60, 44))], 30, 2), rim)
        c.mul(0.7, np.clip(rim - c.mask().circle(ax, 54.5, 7.6).arr(), 0, 1))
        c.mul(1.2, c.mask().circle(ax, 54.5, 5.2).arr() - c.mask().circle(ax, 54.5, 4.4).arr() * 1.0)
        for k in range(8):                                                  # the stud circle
            a = k * math.pi / 4
            circ(c, (40, 30, 26), ax + 3.0 * math.cos(a), 54.5 + 3.0 * math.sin(a), 0.5)
        circ(c, (70, 52, 40), ax, 54.5, 1.6)
        wire = c.mask()
        for k in range(3):
            rr = 9.6 + k * 0.9
            pts = [(ax + rr * math.cos(a), 54.5 + rr * math.sin(a) * 0.98) for a in np.linspace(math.pi * 1.05, math.pi * 1.95, 14)]
            wire.line(pts, 0.35)
        c.over((84, 62, 46), wire.arr() * 0.7)
        c.over((60, 56, 50), c.mask().ellipse(ax - 12, 62, ax + 12, 66).arr() * 0.8)    # ash under it
    # rust runs, ash streaks, dirt low
    streaks(c, rng, 0.35, 60, colour=(0.62, 0.56, 0.5), top=31)
    c.over((92, 82, 70), stretch(nz(c, 30, 3, rng, cy=4), 0.4, 0.85) * np.clip((Y - 48) / 10, 0, 1) * 0.45)
    _dirt_soft(c, rng, 0.2, 6)
    return c.result()


@tex(22657, 'bus_burned_end', kind='sign')
def bus_burned_end():
    """The burned bus's front, 64x64: the windscreen's two panes shattered and gone but for shards at the corners,
    the burned dashboard and a wheel rim seen through, a wiper arm left; the destination box above it melted dark;
    the front panel charred to soot and rust, a scrap of cream paint low at one corner scorched at its edge; the two
    headlamp sockets empty and rusted, the bumper's rubber burned away to its steel, dirt."""
    w, h = 64, 64
    rng = R(657)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(_char(c, rng))
    burnt = 0.55 + 0.6 * np.clip((54 - Y) / 18, 0, 1) + 0.6 * np.clip((X - 18) / 30, 0, 1) + 0.3 * (nz(c, 5, 3, rng) - 0.5)
    keep = _burn_edge(c, rng, burnt, noise_rgb(c, rng, [(0, (166, 158, 138)), (1, (184, 176, 154))], 12, 3))
    wash(c, keep * 0.25, (92, 84, 74))
    # the destination box
    db = c.mask().rect(6, 1.5, 58, 6.5).arr()
    c.over((20, 18, 18), db)
    c.over((44, 38, 32), db * stretch(nz(c, 20, 2, rng), 0.5, 0.8) * 0.6)
    c.over((96, 58, 36), np.clip(dilate(db, c.ss) - db, 0, 1) * 0.6)
    # the windscreen: two panes, gone; dashboard, a steering wheel, the dim far end of the bus through it
    ws = rr_mask(c, 3, 8.5, 61, 35.5, 1.2)
    c.over(ramp(np.clip((Y - 8) / 28, 0, 1), [(0, (30, 28, 28)), (1, (16, 15, 15))]), ws)
    c.over((44, 44, 48), c.mask().rect(14, 12, 50, 20).arr() * ws * 0.7)      # the rear window, far off, dim
    dash = c.mask().rect(3, 29, 61, 35.5).arr() * ws
    c.over((28, 24, 22), dash)
    c.over((54, 40, 30), c.mask().rect(3, 29, 61, 29.8).arr() * ws * 0.8)
    ring = np.clip(c.mask().ellipse(40, 23, 52, 29.5).arr() - c.mask().ellipse(41.2, 24.2, 50.8, 28.3).arr(), 0, 1)
    c.over((70, 48, 34), ring * ws * 0.8)
    fr = np.clip(dilate(ws, c.ss) - ws, 0, 1)
    c.over((92, 56, 36), fr * 0.7)
    sh = c.mask()
    sh.poly([(3, 8.5), (8.5, 8.5), (3.0, 15.5)]).poly([(61, 8.5), (56.4, 8.5), (61, 12.2)])
    sh.poly([(61, 35.5), (55.6, 35.5), (61, 30.6)]).poly([(3, 35.5), (6.4, 35.5), (3, 32.5)])
    sh.poly([(24.0, 8.5), (29.6, 8.5), (26.2, 11.4)])
    sm = sh.arr() * ws
    c.over((112, 116, 116), sm * 0.7)
    c.mul(0.8, sm * (nz(c, 30, 2, rng) > 0.5))
    c.over((66, 52, 42), c.mask().line([(20, 36.5), (12, 27), (10.6, 23)], 0.7).arr())   # a wiper arm, bent
    # headlamp sockets, the bumper's steel, the skirt
    for x0 in (4, 49):
        hm = c.mask().rect(x0, 42, x0 + 11, 48).arr()
        c.over((36, 30, 26), hm)
        c.over((84, 58, 40), np.clip(dilate(hm, c.ss) - hm, 0, 1) * 0.8)
        c.over((70, 64, 58), c.mask().rect(x0 + 1.5, 43.5, x0 + 9.5, 46.5).arr() * 0.45)   # the reflector, dull
    c.over(noise_rgb(c, rng, [(0, (52, 40, 32)), (1, (86, 58, 40))], 30, 2, cy=4), c.mask().rect(0, 53, w, 59).arr())
    c.mul(1.2, c.mask().rect(0, 53, w, 53.8).arr())
    c.mul(0.7, c.mask().rect(0, 58, w, 59).arr())
    c.mul(0.6, c.mask().rect(0, 59, w, h).arr())
    streaks(c, rng, 0.35, 20, colour=(0.62, 0.56, 0.5), top=36)
    c.over((92, 82, 70), stretch(nz(c, 12, 3, rng), 0.4, 0.85) * np.clip((Y - 50) / 10, 0, 1) * 0.4)
    _dirt_soft(c, rng, 0.2, 5)
    return c.result()


@tex(22658, 'bus_burned_roof')
def bus_burned_roof():
    """The burned bus's roof, 64x64, seamless both ways: panels joined by riveted seams across it, a raised rib
    along each side, an escape-hatch vent in each tile (its louvres warped, the plastic dome burned away to its
    mesh); soot, rust blooms with crisp rims, grey ash, a few flakes of the white roof paint left."""
    w, h = 64, 64
    rng = R(658)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(_char(c, rng, 0.85))
    left = stretch(nz(c, 12, 3, rng), 0.72, 0.78)
    c.over((150, 146, 134), left * 0.45)                                    # white roof paint, flakes of it
    for y in (0.0, 32.0):                                                   # the panel seams, riveted
        c.mul(0.7, c.mask().rect(0, y, w, y + 0.8).arr())
        c.mul(1.2, c.mask().rect(0, y + 0.8, w, y + 1.4).arr())
        for x in range(2, 64, 4):
            circ(c, (70, 56, 46), x, y + 2.3, 0.45)
    for x in (4.0, 58.0):                                                   # ribs along the roof
        c.mul(1.2, c.mask().rect(x, 0, x + 1.0, h).arr())
        c.mul(0.7, c.mask().rect(x + 1.0, 0, x + 2.0, h).arr())
    # the hatch: a frame, warped louvres, the dome gone to its mesh
    x0, y0, x1, y1 = 18.0, 40.0, 46.0, 60.0
    fm = c.mask().rect(x0, y0, x1, y1).arr()
    c.over((46, 40, 36), fm)
    bevel(c, x0, y0, x1, y1, 0.25)
    inner = c.mask().rect(x0 + 2, y0 + 2, x1 - 2, y1 - 2).arr()
    c.over((16, 15, 15), inner)
    mesh = ((np.floor(X * 1.25) + np.floor(Y * 1.25)) % 2 == 0).astype(float) * inner
    c.over((54, 46, 40), mesh * 0.5)
    for k, yy in enumerate(np.arange(y0 + 3, y1 - 2, 2.4)):
        wob = 0.5 * np.sin(X / 3.0 + k)
        lv = c.mask().rect(x0 + 2.5, yy, x1 - 2.5, yy + 1.0).arr()
        lv = np.roll(lv, int(k % 2), 0)
        c.over((84, 56, 38), lv * inner * (0.75 + 0.25 * wob))
    c.over((0, 0, 0), np.clip(dilate(fm, c.ss) - fm, 0, 1) * 0.3)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


# =====================================================================================
# 22659-22660 a car lying on its roof
# =====================================================================================

NCOL[22659] = 32
FLIP_PAINT = (88, 98, 110)            # a plain dull blue-grey


@tex(22659, 'car_flipped_side', kind='sign')
def car_flipped_side():
    """A sedan lying on its roof seen from the side, 256x64 (nose at the right): up top the tyres (their lower
    halves, the rest above the tile) in the upturned wheel arches, the exhaust and the underbody's rusted edge
    between them; the sills rusted through; the body upside down, a plain dull blue-grey gone chalky, the door
    seams and handles low, a long scrape; the cabin crushed flat under it, the pillars buckled and the windows
    squashed to dark slits with crumbs of glass; the roof flattened on the ground, dirt and glass round it."""
    from tex_vehicles import _paint, _dull
    w, h = 256, 64
    rng = R(659)
    c = Canvas(w, h)
    Y, X = YX(c)
    L = dict(paint=FLIP_PAINT)
    body = _paint(L, w, h, rng, dull=True)[::-1]                             # upside down: sills up, shoulder low
    c.put_rgb(body)
    wash(c, 0.1 * nz(c, 4, 2, rng), (150, 150, 146))
    # the underbody's edge above the sills: dark, rusted, mud; the exhaust pipe and a muffler
    ub = c.mask().rect(0, 0, w, 9).arr()
    c.over(noise_rgb(c, rng, [(0, (40, 34, 30)), (1, (70, 54, 40))], 40, 3, cy=2), ub)
    c.over((92, 78, 60), ub * stretch(nz(c, 30, 3, rng), 0.5, 0.8) * 0.5)
    ex = c.mask().rect(64, 3.6, 188, 5.4).arr()
    c.over((74, 52, 38), ex)
    c.mul(1.25, c.mask().rect(64, 3.6, 188, 4.1).arr())
    c.over((62, 46, 36), rr_mask(c, 110, 1.8, 140, 7.2, 1.4))
    c.mul(1.2, c.mask().rect(110, 1.8, 140, 2.4).arr())
    c.over((50, 40, 34), c.mask().rect(150, 0, 176, 3.2).arr())             # the fuel tank's edge
    # the sills, rusted through in places
    sill = c.mask().rect(0, 9, w, 13).arr()
    c.mul(0.82, sill)
    c.mul(1.18, c.mask().rect(0, 12.4, w, 13).arr())
    f = nz(c, 30, 3, rng, cy=3) + 0.3 * sill
    rp = stretch(f, 0.78, 0.84) * (Y < 16)
    c.over((122, 78, 44), rp * 0.9)
    c.over((24, 20, 18), stretch(f, 0.9, 0.93) * sill * 0.9)
    c.over((104, 66, 44), blur(np.roll(rp, 2 * c.ss, 0), 4) * (1 - rp) * (Y < 30) * 0.3)   # rust stains running down
    # door seams and handles (handles low now), the trim strip
    for x in (74, 122, 172):
        c.mul(0.72, c.mask().rect(x, 13, x + 0.7, 40).arr())
        c.mul(1.08, c.mask().rect(x + 0.7, 13, x + 1.4, 40).arr())
    for x in (82, 130):
        c.over((40, 40, 44), c.mask().rect(x, 33, x + 7, 35).arr())
        c.mul(1.2, c.mask().rect(x, 34.4, x + 7, 35).arr())
    c.over((36, 36, 40), c.mask().rect(0, 24, w, 26).arr())
    c.mul(1.15, c.mask().rect(0, 25.4, w, 26).arr())
    sc = c.mask()                                                           # a long scrape where it slid
    for k in range(7):
        y = 18 + k * 0.9 + rng.uniform(-0.3, 0.3)
        sc.line([(rng.uniform(96, 120), y), (rng.uniform(170, 200), y + rng.uniform(-1, 1))], rng.uniform(0.3, 0.6))
    c.over((150, 148, 140), sc.arr() * 0.5)
    c.over((112, 74, 48), sc.arr() * (nz(c, 50, 2, rng) > 0.6) * 0.5)
    # years on its roof: old dirt runs that now run up from the beltline, new rain runs down from the sills,
    # the paint chalky in blotches, rust bubbling through round the arches
    st = stretch(nz(c, 60, 2, rng, cy=1), 0.5, 0.85)
    c.mul(1 - 0.25 * st * np.clip((Y - 14) / 26, 0, 1) * (Y < 40))
    c.over((100, 92, 80), stretch(nz(c, 50, 2, rng, cy=1), 0.55, 0.85) * np.clip(1 - (Y - 13) / 16, 0, 1) * (Y > 13) * (Y < 40) * 0.3)
    wash(c, stretch(nz(c, 5, 3, rng), 0.5, 0.85) * 0.2 * (Y > 12) * (Y < 41), (150, 150, 146))
    for ax in (48.0, 204.0):
        band = np.clip(blur(c.mask().ellipse(ax - 21, -12, ax + 21, 26).arr(), 6) * 2 - 1, 0, 1) * (Y > 12) * (Y < 30)
        bp = stretch(nz(c, 40, 3, rng, cy=10) + 0.3 * band, 0.74, 0.8) * band
        c.over((120, 78, 46), bp * 0.9)
        c.over((72, 44, 30), bp * (nz(c, 60, 2, rng) > 0.55) * 0.6)
    # dents
    for (dx, dy, rx, ry) in ((150, 22, 9, 4), (40, 30, 6, 3), (216, 20, 7, 3.5)):
        dm = blur(c.mask().ellipse(dx - rx, dy - ry, dx + rx, dy + ry).arr(), 5)
        c.mul(1 - 0.18 * dm * (Y > dy))
        c.mul(1 + 0.12 * dm * (Y <= dy))
    # the beltline, then the crushed cabin: buckled pillars, slits of window, the flattened roof
    c.mul(0.7, c.mask().rect(0, 40, w, 41).arr())
    cabin = c.mask().poly([(20, 41), (236, 41), (232, 49), (226, 57), (30, 57), (24, 49)]).arr()
    c.over(noise_rgb(c, rng, [(0, (60, 66, 74)), (1, (80, 88, 98))], 30, 2, cy=4), cabin)
    slits = blank_mask(c)
    for (x0, x1, top, bot) in ((38, 72, 43.5, 47.0), (80, 120, 43.0, 46.0), (128, 168, 43.4, 46.4), (176, 214, 43.8, 47.4)):
        pts = [(x0, top + rng.uniform(-0.5, 0.5)), (x1, top + rng.uniform(-0.8, 0.8)),
               (x1 - 3, bot + rng.uniform(-0.6, 0.6)), (x0 + 3, bot + rng.uniform(-0.6, 0.6))]
        slits = np.maximum(slits, c.mask().poly(pts).arr())
    c.over((14, 14, 15), slits)
    crumbs = up((rng.random((h, w)) < 0.1).astype(float), c) * slits
    c.over((120, 126, 128), crumbs * 0.6)
    for (px, lean) in ((32, -6), (76, 4), (124, -3), (172, 5), (220, 7)):    # buckled pillars
        pm = c.mask().poly([(px, 41), (px + 3.5, 41), (px + 3.5 + lean * 0.5, 50), (px + 3 + lean, 57),
                            (px + lean, 57), (px + lean * 0.5, 50)]).arr()
        c.over(noise_rgb(c, rng, [(0, (70, 78, 88)), (1, (90, 98, 110))], 20, 2), pm)
        c.mul(1.15, pm * (X < px + 1.2 + lean * np.clip((Y - 41) / 16, 0, 1)))
    past = np.clip((Y - 40.6) * 4, 0, 1) * (1 - cabin)                      # under the hood and boot: shadow
    c.over(ramp(np.clip((Y - 41) / 19, 0, 1), [(0, (30, 28, 27)), (1, (40, 37, 34))]), past)
    c.over((0, 0, 0), c.mask().rect(0, 41, w, 42.2).arr() * past * 0.4)
    roof = c.mask().poly([(26, 55), (230, 55), (234, 60), (22, 60)]).arr()
    wav = 0.6 * np.sin(X / 7.0) + 0.4 * np.sin(X / 3.1)
    c.over(noise_rgb(c, rng, [(0, (70, 78, 88)), (1, (92, 100, 112))], 30, 2, cy=2), roof)
    c.mul(1 + 0.12 * wav * roof)
    c.mul(1.2, c.mask().rect(14, 55, 242, 55.8).arr())
    # the ground under it: shadow, dirt, glass
    gnd = np.clip((Y - 58) / 2, 0, 1) * (1 - roof * (Y < 60))
    c.over(noise_rgb(c, rng, [(0, (44, 40, 36)), (1, (70, 64, 56))], 30, 2, cy=2), np.maximum(gnd, c.mask().rect(0, 60, w, h).arr()))
    c.mul(1 - 0.5 * np.clip(1 - np.abs(Y - 60.5) / 2.5, 0, 1) * (X > 20) * (X < 236))
    c.over((130, 134, 132), up((rng.random((h, w)) < 0.06).astype(float), c) * (Y > 59) * 0.5)
    # the wheel arches (upturned) and the tyres' lower halves in them
    for ax in (48.0, 204.0):
        arch = np.maximum(c.mask().ellipse(ax - 15.5, -8, ax + 15.5, 21).arr(), c.mask().rect(ax - 15.5, -1, ax + 15.5, 6.5).arr())
        c.over((14, 13, 13), blur(arch, 2))
        lip = np.clip(dilate(arch, c.ss) - arch, 0, 1) * (Y > 6)
        c.over((118, 74, 44), lip * stretch(nz(c, 30, 2, rng), 0.3, 0.7) * 0.9)
        tyre = c.mask().circle(ax, 5.5, 12.5).arr()
        rr = np.sqrt((X - ax) ** 2 + (Y - 5.5) ** 2) / 12.5
        c.over(ramp(rr, [(0, (60, 60, 60)), (0.62, (78, 78, 76)), (0.66, (40, 39, 39)), (0.86, (50, 48, 47)), (1, (36, 35, 35))]), tyre)
        c.over((62, 58, 54), tyre * (rr > 0.66) * stretch(nz(c, 20, 2, rng), 0.4, 0.8) * 0.4)   # rubber gone grey
        tread = tyre * (rr > 0.9) * (np.sin(np.arctan2(Y - 5.5, X - ax) * 46) > 0.2)
        c.mul(0.75, tread)
        c.over((104, 68, 44), tyre * (rr < 0.62) * stretch(nz(c, 16, 2, rng), 0.4, 0.75) * 0.7)   # the rim rusting
        circ(c, (70, 64, 58), ax, 5.5, 2.2)
        c.over((92, 80, 64), tyre * np.clip((Y - 8) / 8, 0, 1) * stretch(nz(c, 14, 2, rng), 0.4, 0.85) * 0.4)  # mud
    _dirt_soft(c, rng, 0.2, 6)
    return c.result()


@tex(22660, 'car_underside')
def car_underside():
    """The underside of that flipped car seen from above (it is the top of the overturned body), 64x128, front at
    the top: the bumper beams, the radiator's crossmember, the oil sump and gearbox, the front subframe and its
    control arms out to the brake discs, the driveshaft down the middle, the exhaust down the right to a muffler and
    the tailpipe, the fuel tank on its straps, the rear axle and its differential; the floor pan's underseal, rust
    everywhere, mud caked round the wheels, road grime."""
    w, h = 64, 128
    rng = R(660)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (40, 36, 32)), (1, (56, 50, 44))], 6, 4, cy=12))
    c.mul(0.9 + 0.2 * nz(c, 40, 2, rng, cy=80))                             # underseal, bumpy
    for x in (20.0, 44.0):                                                  # pressed ribs in the floor pan
        c.mul(1.12, c.mask().rect(x, 44, x + 1.0, 112).arr())
        c.mul(0.82, c.mask().rect(x + 1.0, 44, x + 2.0, 112).arr())

    def part(m, stops, lit=0.2, shadow=0.45, cells=20):
        soft_shadow(c, m, 1.0, 1.4, 4, shadow)
        c.over(noise_rgb(c, rng, stops, cells, 2), m)
        c.mul(1 + lit, np.clip(m - np.roll(np.roll(m, c.ss // 2, 0), c.ss // 2, 1), 0, 1))
        c.mul(1 - lit, np.clip(m - np.roll(np.roll(m, -c.ss // 2, 0), -c.ss // 2, 1), 0, 1))
        return m

    steel = [(0, (80, 76, 70)), (1, (110, 104, 96))]
    rusty = [(0, (76, 48, 32)), (1, (116, 74, 46))]
    # sills / rails the length of it, the bumper beams at the ends
    part(c.mask().rect(3, 4, 8, 124).rect(56, 4, 61, 124).arr(), steel)
    part(c.mask().rect(2, 0.5, 62, 4.5).arr(), rusty)
    part(c.mask().rect(2, 123.5, 62, 127.5).arr(), rusty)
    # front: radiator crossmember, subframe rails, sump, gearbox
    part(c.mask().rect(8, 7, 56, 10.5).arr(), steel)
    part(c.mask().rect(14, 10, 18, 44).rect(46, 10, 50, 44).arr(), steel)
    part(rr_mask(c, 22, 13, 42, 31, 2.5), [(0, (40, 38, 36)), (1, (60, 56, 52))])
    circ(c, (90, 86, 80), 32, 27, 1.0)
    part(c.mask().poly([(24, 31), (40, 31), (37, 46), (27, 46)]).arr(), steel)
    # control arms out to the brake discs, tie rods
    for sgn in (-1, 1):
        x0 = 32 + sgn * 16
        part(c.mask().line([(x0, 22), (32 + sgn * 22, 26)], 2.0).line([(x0, 32), (32 + sgn * 22, 27)], 2.0).arr(), steel)
        part(c.mask().line([(32 + sgn * 8, 19), (32 + sgn * 21, 23)], 0.8).arr(), rusty, lit=0.1)
    for (hx, hy) in ((11, 26), (53, 26), (11, 104), (53, 104)):
        part(c.mask().circle(hx, hy, 5.2).arr(), rusty, cells=30)
        circ(c, (44, 40, 36), hx, hy, 2.0)
    # driveshaft, exhaust, catalytic converter, muffler, tailpipe
    part(c.mask().rect(30.8, 46, 33.2, 98).arr(), steel)
    for y in (47.0, 96.0):
        circ(c, (84, 80, 74), 32, y, 1.7)
    part(c.mask().line([(40, 18), (42, 30), (42, 46)], 1.6).arr(), rusty)
    part(rr_mask(c, 39.5, 46, 45.5, 58, 2.0), [(0, (86, 80, 72)), (1, (112, 106, 96))])
    part(c.mask().line([(42.5, 58), (43, 98)], 1.6).arr(), rusty)
    part(rr_mask(c, 38, 100, 54, 116, 3.0), rusty)
    part(c.mask().line([(50, 116), (51, 127)], 1.6).arr(), rusty)
    # the fuel tank on its straps
    tank = part(rr_mask(c, 9, 76, 29, 96, 3.0), [(0, (62, 58, 52)), (1, (84, 78, 70))])
    for y in (80.0, 91.0):
        part(c.mask().rect(8, y, 30, y + 1.4).arr(), rusty, lit=0.1, shadow=0.3)
    # the rear axle, its differential, springs
    part(c.mask().rect(8, 102.6, 56, 105.6).arr(), steel)
    part(c.mask().circle(32, 104, 5.4).arr(), [(0, (54, 50, 46)), (1, (78, 72, 66))])
    for sx in (16.0, 48.0):
        sp = c.mask()
        for k in range(5):
            sp.line([(sx - 2.4, 98 + k * 2.4), (sx + 2.4, 99.2 + k * 2.4)], 0.8)
        part(sp.arr(), rusty, lit=0.1, shadow=0.3)
    # rust blooms, mud caked round the wheels, road grime and dust
    rn = nz(c, 14, 4, rng, cy=28)
    rr_ = stretch(rn, 0.62, 0.67)
    c.over((108, 70, 44), rr_ * 0.6)
    c.over((140, 96, 62), np.clip(1 - np.abs(rn - 0.645) * 40, 0, 1) * 0.2)
    mud = blank_mask(c)
    for (hx, hy) in ((11, 26), (53, 26), (11, 104), (53, 104)):
        mud = np.maximum(mud, np.exp(-(((X - hx) / 9.0) ** 2 + ((Y - hy) / 14.0) ** 2)))
    c.over((96, 82, 62), mud * stretch(nz(c, 16, 3, rng, cy=32), 0.35, 0.8) * 0.85)
    wash(c, 0.05 + 0.08 * stretch(nz(c, 5, 3, rng, cy=10), 0.3, 0.8), (110, 100, 86))
    _dirt_soft(c, rng, 0.14, 4)
    return c.result()


# =====================================================================================
# 22661-22662 a laundromat
# =====================================================================================

NCOL[22661] = 24


@tex(22661, 'washer_row')
def washer_row():
    """A row of dead coin-op front-loading washers, 64x64, repeating across (two machines a tile, 256 units each):
    off-white enamel gone yellow and grimy, a dark seam between machines; along the top a control strip read as
    one band, not a face: a wide detergent drawer, a small dead display and the stainless coin slide with its
    slot, all in a row; under it the door's dark glass in a dull grey ring, the drum barely there behind it; the
    right machine's door hanging open off its hinge, the grey gasket mouldy, the drum's perforations dim; a service
    panel low down, detergent drips, scuffs, rust at the feet."""
    w, h = 64, 64
    rng = R(661)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (176, 168, 142)), (1, (192, 184, 158))], 6, 3))
    for x0 in (0.0, 32.0):
        cx, cy = x0 + 16.0, 34.0
        # the cabinet's edges: a dark seam on the right, lit on the left
        c.over((62, 58, 52), c.mask().rect(x0 + 31.2, 0, x0 + 32, h).arr())
        c.mul(1.08, c.mask().rect(x0, 0, x0 + 1.0, h).arr())
        c.mul(1.1, c.mask().rect(x0, 0, x0 + 31.2, 1.2).arr())               # the top's front edge
        # the control strip
        strip = c.mask().rect(x0 + 1.5, 3.0, x0 + 30.0, 11.5).arr()
        c.over(noise_rgb(c, rng, [(0, (118, 116, 106)), (1, (132, 130, 120))], 20, 2), strip)
        bevel(c, x0 + 1.5, 3.0, x0 + 30.0, 11.5, 0.2)
        c.over((0, 0, 0), c.mask().rect(x0 + 1.5, 11.5, x0 + 30.0, 12.4).arr() * 0.25)
        drawer = c.mask().rect(x0 + 3.0, 4.6, x0 + 14.5, 10.0).arr()
        c.over((176, 168, 144), drawer)
        bevel(c, x0 + 3.0, 4.6, x0 + 14.5, 10.0, 0.2)
        c.over((96, 90, 80), c.mask().rect(x0 + 7.0, 8.2, x0 + 10.5, 9.2).arr() * 0.9)    # its finger pull
        c.over((40, 46, 44), c.mask().rect(x0 + 16.0, 5.6, x0 + 20.0, 8.4).arr())         # the dead display
        c.over((70, 76, 74), c.mask().rect(x0 + 16.0, 5.6, x0 + 20.0, 6.2).arr() * 0.6)
        coin = c.mask().rect(x0 + 21.5, 4.2, x0 + 29.0, 10.6).arr()
        c.over(noise_rgb(c, rng, [(0, (100, 100, 98)), (1, (124, 124, 120))], 30, 2), coin)
        bevel(c, x0 + 21.5, 4.2, x0 + 29.0, 10.6, 0.24)
        c.over((34, 32, 30), c.mask().rect(x0 + 23.0, 6.0, x0 + 27.5, 7.0).arr())          # the coin slot
        c.over((52, 50, 48), c.mask().rect(x0 + 24.0, 8.4, x0 + 26.5, 9.6).arr())          # coin return
        c.over((104, 70, 46), coin * (nz(c, 40, 2, rng) > 0.66) * 0.5)
        if x0 == 0:
            c.over((112, 112, 106), c.mask().rect(x0 + 22.0, 5.4, x0 + 28.6, 7.6).arr() * 0.85)   # tape over its slot
        # the door, or the open drum
        ring = c.mask().circle(cx, cy, 11.0).arr()
        c.over((0, 0, 0), blur(np.roll(np.roll(ring, c.ss, 0), c.ss // 2, 1), 3) * (1 - ring) * 0.3)
        if x0 == 0:
            c.over(ramp(np.clip((Y - cy + 11) / 22, 0, 1), [(0, (150, 150, 148)), (1, (104, 104, 102))]), ring)
            glass = c.mask().circle(cx, cy, 8.0).arr()
            c.over((34, 36, 40), glass)
            c.over((44, 46, 50), glass * np.clip(1 - ((X - cx) ** 2 + (Y - cy - 1.5) ** 2) / 30.0, 0, 1) * 0.6)  # the drum
            arc = np.clip(1 - np.abs(np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) - 6.2) / 0.6, 0, 1) * (X < cx - 1) * (Y < cy - 1)
            c.over((96, 98, 100), arc * glass * 0.5)
            c.over((96, 90, 78), glass * np.clip((Y - cy) / 8, 0, 1) * stretch(nz(c, 10, 2, rng), 0.3, 0.8) * 0.45)
            c.over((84, 84, 82), c.mask().rect(cx + 9.6, cy - 3, cx + 11.2, cy + 3).arr())   # the latch
        else:
            c.over((92, 92, 88), ring)
            gasket = c.mask().circle(cx, cy, 9.4).arr()
            c.over((70, 70, 66), gasket)
            c.over((40, 42, 34), gasket * (nz(c, 30, 2, rng) > 0.58) * 0.7)  # mould in the gasket
            drum = c.mask().circle(cx, cy, 7.4).arr()
            c.over((26, 26, 28), drum)
            holes = ((np.round(X * 0.8) % 2 == 0) & (np.round(Y * 0.8) % 2 == 0)).astype(float)
            c.over((44, 44, 46), drum * holes * np.clip(1 - ((X - cx) ** 2 + (Y - cy) ** 2) / 60.0, 0, 1) * 0.8)
            # the door swung open and hanging off its broken upper hinge: seen at a steep angle, its inside face
            # (the glass bowl in its ring) toward us, sagging so its foot swings out to the left
            def door_pts(rx, ry, ex, ey, rot):
                ca, sa = math.cos(rot), math.sin(rot)
                return [(ex + rx * math.cos(t) * ca - ry * math.sin(t) * sa, ey + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                        for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
            ex, ey, rot = x0 + 5.0, 37.0, 0.2
            dm = c.mask().poly(door_pts(4.4, 11.0, ex, ey, rot)).arr()
            c.over((0, 0, 0), blur(np.roll(np.roll(dm, c.ss, 1), c.ss // 2, 0), 3) * (1 - dm) * 0.4)
            c.over(ramp(np.clip((X - ex + 4.4) / 8.8, 0, 1), [(0, (138, 138, 134)), (1, (92, 92, 90))]), dm)
            gl = c.mask().poly(door_pts(2.6, 8.4, ex + 0.5, ey, rot)).arr()
            c.over((50, 52, 56), gl)
            c.over((96, 98, 100), gl * np.clip(1 - np.abs(X - ex - 1.6) / 0.7, 0, 1) * 0.4)
            c.over((70, 70, 70), c.mask().rect(x0 + 5.6, 24.6, x0 + 7.4, 27.6).arr())     # the bent hinge
        # the service panel low down, its screws
        sp = c.mask().rect(x0 + 4.0, 50.0, x0 + 28.0, 58.5).arr()
        bevel(c, x0 + 4.0, 50.0, x0 + 28.0, 58.5, 0.12)
        screws(c, [(x0 + 5.6, 51.6), (x0 + 26.4, 51.6), (x0 + 5.6, 57.0), (x0 + 26.4, 57.0)], (128, 122, 108), 0.5)
        c.over((150, 140, 116), sp * 0.15)
        # the plinth, rust at the feet
        c.over((70, 66, 58), c.mask().rect(x0, 60.5, x0 + 31.2, h).arr())
        c.mul(1.2, c.mask().rect(x0, 60.5, x0 + 31.2, 61.1).arr())
    rp = stretch(fbm(c.W, c.H, 24, 3, rng, cy=24) + 0.35 * np.clip((Y - 54) / 7, 0, 1) - 0.3 * (Y < 52), 0.8, 0.86)
    c.over((114, 76, 50), rp * 0.6)
    c.over((104, 72, 50), blur(np.roll(rp, -c.ss, 0), 3) * (1 - rp) * 0.2)
    # detergent drips down from the drawers, grime and scuffs, the enamel yellowed further in blotches
    drips = blank_mask(c)
    for _ in range(9):
        dx = rng.uniform(3, 30) + 32 * int(rng.integers(2))
        drips = np.maximum(drips, np.exp(-((X - dx) / 0.55) ** 2) * (Y > 10) * (Y < 10 + rng.uniform(4, 20)))
    c.over((204, 200, 182), drips * 0.35)
    tint(c, 0.3 * stretch(nz(c, 4, 3, rng), 0.3, 0.9), (1.0, 0.95, 0.82))
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(0, w), rng.uniform(46, 60)
        a, L = rng.uniform(-0.5, 0.5), rng.uniform(1.5, 5)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.4)
    c.over((110, 104, 92), sc.arr() * 0.5)
    c.mul(1 - 0.16 * np.clip((Y - 44) / 18, 0, 1) * stretch(nz(c, 10, 3, rng), 0.3, 0.8))
    streaks(c, rng, 0.2, 24, colour=(0.8, 0.77, 0.7), top=0)
    _dirt_soft(c, rng, 0.14, 4)
    return c.result()


@tex(22662, 'laundromat_floor')
def laundromat_floor():
    """The laundromat's floor, 64x64, seamless both ways: a faded check of vinyl tiles, 16 texels each, charcoal
    and a yellowed cream, mottled; their joints dark with dirt and lint; traffic grime in a broad lane, dried
    detergent rings, scuffs, a cracked tile and a chipped corner to the black mastic, grit."""
    w, h = 64, 64
    rng = R(662)
    c = Canvas(w, h)
    Y, X = YX(c)
    chk = ((np.floor(X / 16) + np.floor(Y / 16)) % 2 == 0).astype(float)
    mott = nz(c, 24, 3, rng, cy=12)                                         # vinyl's directional mottle
    cream = ramp(mott, [(0, (160, 152, 128)), (1, (180, 172, 148))])
    dark = ramp(mott, [(0, (70, 68, 64)), (1, (88, 86, 80))])
    c.put_rgb(dark)
    c.over(cream, chk)
    for ty in range(4):
        for tx in range(4):
            c.mul(rng.uniform(0.94, 1.05), c.mask().rect(tx * 16, ty * 16, tx * 16 + 16, ty * 16 + 16).arr())
    chips = up((rng.random((h, w)) < 0.06).astype(float), c)
    c.over((118, 112, 98), chips * chk * 0.4)
    c.over((134, 130, 120), chips * (1 - chk) * 0.25)
    wash(c, 0.25 * chk, (150, 146, 136))                                    # the cream faded toward grey
    # joints
    jm = blank_mask(c)
    for k in range(4):
        jm = np.maximum(jm, c.mask().rect(0, k * 16, w, k * 16 + 0.6).rect(k * 16, 0, k * 16 + 0.6, h).arr())
    c.over((58, 54, 48), jm * 0.8)
    # a cracked tile, a chipped corner to the mastic
    paths = _crack_paths(rng, 37.0, 21.0, 0.9, 13, step=(1.4, 2.6), wander=0.35, fork=0.25, depth=1)
    ck = _crack_mask(c, paths) * c.mask().rect(32.6, 16.6, 48, 32).arr()
    c.over((70, 64, 54), ck * 0.8)
    chip = c.mask().poly([(48.6, 48.6), (52.5, 48.6), (51.4, 50.0), (49.8, 52.6), (48.6, 52.0)]).arr()
    c.over((34, 30, 26), chip * 0.9)
    c.over((150, 144, 128), np.clip(dilate(chip, c.ss // 2) - chip, 0, 1) * 0.5)
    # traffic grime in a lane, detergent rings, scuffs, grit and lint
    lane = np.exp(-((((Y + 0.3 * X) % 64) - 34) / 12.0) ** 2) + np.exp(-((((Y + 0.3 * X) % 64) - 98) / 12.0) ** 2)
    c.mul(1 - 0.16 * lane * stretch(nz(c, 6, 3, rng), 0.2, 0.8))
    rings = c.mask()
    for _ in range(4):
        rx, ry, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(2.5, 5)
        pts = [(rx + r * math.cos(t), ry + r * 0.9 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 24)]
        for dx in (0, -w, w):
            for dy in (0, -h, h):
                rings.line([(px + dx, py + dy) for px, py in pts], 0.5)
    c.over((196, 192, 176), rings.arr() * 0.3)
    sc = c.mask()
    for _ in range(18):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(0, math.pi), rng.uniform(2, 6)
        for dx in (0, -w, w):
            for dy in (0, -h, h):
                sc.line([(x0 + dx, y0 + dy), (x0 + dx + L * math.cos(a), y0 + dy + L * math.sin(a))], 0.5)
    c.over((60, 58, 56), sc.arr() * 0.35)
    c.over((150, 146, 140), blur(jm, 2, wrap=True) * stretch(nz(c, 20, 2, rng), 0.5, 0.8) * 0.4)   # lint in joints
    c.over((150, 144, 132), up((rng.random((h, w)) < 0.03).astype(float), c) * 0.3)
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


# =====================================================================================
# 22663 a red aviation obstruction light, far off (drawn unshaded)
# =====================================================================================

@tex(22663, 'beacon_red', kind='sprite')
def beacon_red():
    """A red aviation obstruction light seen from far off, 16x16: a small glowing dot, a warmer near-white-pink
    core (well below white) falling off softly through red to a dull dark red at its edge; no outline.
    Transparent round it."""
    w = h = 16
    rng = R(663)
    c = Canvas(w, h)
    Y, X = YX(c)
    r = np.sqrt((X - 8.0) ** 2 + (Y - 8.0) ** 2) / 5.6
    dot = np.clip((1.0 - r) * 20, 0, 1)
    t = np.clip(1 - r, 0, 1) ** 1.1
    rgb = ramp(t, [(0, (122, 60, 54)), (0.3, (166, 74, 64)), (0.6, (212, 108, 90)), (0.82, (240, 164, 146)),
                   (1, (248, 212, 200))])
    rgb = rgb * (0.97 + 0.06 * nz(c, 6, 2, rng))[..., None]
    c.over(rgb, dot)
    return hard_alpha(c.result())
