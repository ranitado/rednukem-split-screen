# Generates the original textures of the new episode's mall level (tiles 22000-22999).
# Everything here is drawn procedurally for this project: no ROM pixels.
#   python make_textures.py            -> ../textures/<tile>_<name>.png + ../contact_sheet.png
# The output is deterministic (fixed seeds), so the PNGs can be regenerated at will.
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texlib import *  # noqa: E402,F401,F403
import texlib as T  # noqa: E402

# extra texture modules (tex_*.py next to this file) do `from make_textures import tex, ...`: make that
# name the module being run, so they register into the same TEXTURES list
sys.modules.setdefault('make_textures', sys.modules[__name__])

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'textures'))

TEXTURES = []  # (tile, name, kind, func)  kind: 'wall' repeats, 'sign' one-off, 'sprite' alpha one-off


def tex(tile, name, kind='wall'):
    def deco(f):
        TEXTURES.append((tile, name, kind, f))
        return f
    return deco


def R(seed):
    return np.random.default_rng(seed)


def yy_xx(w, h):
    return np.mgrid[0:h, 0:w]


# =====================================================================================
# Floors 22000-22009
# =====================================================================================

def _checker_floor(rng, dirty):
    w = h = 64
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    fine = fbm(w, h, 16, 2, rng)
    veins = np.abs(np.sin((x * 0.11 + y * 0.07) * 2 * math.pi / 3 + n * 9))
    light = ramp(n * 0.8 + fine * 0.4 - 0.2, [(0, (118, 112, 104)), (0.5, (146, 140, 130)), (1, (166, 160, 148))])
    dark = ramp(n * 0.8 + fine * 0.4 - 0.2, [(0, (66, 60, 58)), (0.5, (84, 78, 74)), (1, (100, 94, 88))])
    chk = (((x // 32) + (y // 32)) % 2 == 0)
    rgb = np.where(chk[..., None], light, dark)
    rgb = shade(rgb, np.where(veins < 0.08, 0.86, 1.0))
    # per-tile tone
    for ty in range(2):
        for tx in range(2):
            rgb[ty * 32:(ty + 1) * 32, tx * 32:(tx + 1) * 32] *= rng.uniform(0.94, 1.05)
    lx, ly = x % 32, y % 32
    grout = (lx == 0) | (ly == 0)
    rgb[grout] = col((52, 48, 46))
    rgb[((lx == 1) | (ly == 1)) & ~grout] *= 1.10
    rgb[((lx == 31) | (ly == 31)) & ~grout] *= 0.88
    if dirty:
        g = fbm(w, h, 3, 3, rng)
        grime = stretch(g, 0.52, 0.75)
        rgb = mix(rgb, rgb * col((0.62, 0.56, 0.48)), grime * 0.8)
        # scuffs and specks
        sp = speckle(w, h, 0.03, rng)
        rgb[sp] *= 0.75
        # a crack across one tile
        cx, cy = 36.0, 6.0
        for i in range(34):
            cx += rng.uniform(-1.2, 1.2)
            cy += 0.9
            xi, yi = int(cx) % w, int(cy) % h
            rgb[yi, xi] *= 0.55
            if rng.random() < 0.4:
                rgb[yi, (xi + 1) % w] *= 0.8
    else:
        sp = speckle(w, h, 0.012, rng)
        rgb[sp] *= 0.82
    return to_u8(rgb)


@tex(22000, 'floor_checker')
def floor_checker():
    return _checker_floor(R(1), False)


@tex(22001, 'floor_checker_dirty')
def floor_checker_dirty():
    return _checker_floor(R(1), True)


@tex(22002, 'floor_border')
def floor_border():
    """Dark polished stone strip for the edges of the atrium floor and the shop thresholds."""
    w = h = 64
    rng = R(3)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    rgb = ramp(n, [(0, (46, 42, 44)), (0.5, (62, 56, 58)), (1, (80, 74, 74))])
    veins = np.abs(np.sin((x * 0.05 - y * 0.13) * 2 * math.pi / 2 + n * 11))
    rgb[veins < 0.06] = col((96, 90, 88))
    rgb[(y % 32 == 0)] = col((34, 32, 32))
    rgb[(y % 32 == 1)] *= 1.15
    return to_u8(rgb)


# =====================================================================================
# Ceilings 22010-22019
# =====================================================================================

def _ceiling(rng, missing=False, stained=False):
    w = h = 64
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 3, rng)
    rgb = ramp(n, [(0, (122, 118, 110)), (1, (150, 146, 136))])
    # fissured mineral fibre: dark pits
    pits = speckle(w, h, 0.16, rng)
    rgb[pits] *= 0.84
    for ty in range(2):
        for tx in range(2):
            rgb[ty * 32:(ty + 1) * 32, tx * 32:(tx + 1) * 32] *= rng.uniform(0.92, 1.04)
    if stained:
        s = fbm(w, h, 2, 4, rng)
        ring = np.abs(s - 0.55)
        rgb = mix(rgb, rgb * col((0.78, 0.66, 0.48)), stretch(0.55 - np.abs(s - 0.62) * 6, 0, 0.5) * 0.9)
        rgb[(ring < 0.012)] *= 0.7
    if missing:
        hole = (x >= 1) & (x < 32) & (y >= 1) & (y < 32)
        void = ramp(stretch(fbm(w, h, 4, 2, rng)), [(0, (10, 10, 12)), (1, (30, 28, 30))])
        rgb[hole] = void[hole]
        # a duct and a dangling cable seen through the hole
        duct = hole & (y >= 9) & (y < 17)
        rgb[duct] = ramp((y[duct] - 9) / 8.0, [(0, (70, 70, 72)), (0.3, (96, 96, 98)), (1, (38, 38, 40))])
        rgb[duct & (x % 10 == 0)] *= 0.7
        cable = hole & (np.abs(x - (20 + (y - 17) * 0.35)) < 0.8) & (y > 17)
        rgb[cable] = col((24, 20, 18))
        # broken corner of the neighbouring tile
        rgb[(x >= 32) & (x < 38) & (y >= 26) & (y < 32) & ((x - 32) + (31 - y) < 6)] = col((14, 14, 16))
    grid = (x % 32 == 0) | (y % 32 == 0)
    rgb[grid] = col((78, 74, 70))
    rgb[((x % 32 == 1) | (y % 32 == 1)) & ~grid] *= 0.85
    rgb[((x % 32 == 31) | (y % 32 == 31)) & ~grid] *= 1.06
    return to_u8(rgb)


@tex(22010, 'ceil_tile')
def ceil_tile():
    return _ceiling(R(10))


@tex(22011, 'ceil_tile_missing')
def ceil_tile_missing():
    return _ceiling(R(10), missing=True, stained=True)


@tex(22012, 'ceil_tile_stained')
def ceil_tile_stained():
    return _ceiling(R(12), stained=True)


def _troffer(rng, broken):
    w = h = 64
    c = Canvas(w, h, bg=(80, 76, 72))
    y, x = yy_xx(w, h)
    # housing
    housing = np.where((x < 3) | (x > 60) | (y < 3) | (y > 60), 0.8, 1.0)
    base = ramp(fbm(w, h, 4, 2, rng), [(0, (150, 148, 140)), (1, (170, 168, 160))]) * housing[..., None]
    c.put_rgb(base)
    md = c.mask().rect(5, 5, 59, 59)
    lens = md.arr()
    t = np.abs((np.arange(w) - 31.5) / 27.0)
    glow = np.ones((h, w))
    for cxp in (21, 43):
        glow = np.maximum(glow, 1.0 + 0.9 * np.exp(-((np.arange(w)[None, :] - cxp) ** 2) / 30.0))
    if broken:
        glow = np.ones((h, w)) * 0.55
    lens_rgb = col((206, 206, 186))[None, None] * (glow[..., None] / 1.9) + 40
    if broken:
        lens_rgb = ramp(fbm(w, h, 4, 3, rng), [(0, (70, 70, 66)), (1, (110, 108, 100))])
    # prismatic diffuser grid
    lens_rgb = lens_rgb * np.where(((x % 4 == 0) | (y % 4 == 0)), 0.92, 1.0)[..., None]
    c.over(lens_rgb, lens)
    if broken:
        # a corner of the diffuser has fallen out: the dead tube and the dark housing show
        hole = c.mask().poly([(36, 5), (59, 5), (59, 34), (52, 30), (47, 22), (41, 16)]).arr()
        c.over((26, 24, 24), hole)
        c.over((84, 84, 80), c.mask().rect(41, 5, 46, 30).arr() * hole)
        c.over((120, 120, 114), c.mask().rect(42, 5, 43, 30).arr() * hole)
        edge = np.clip(dilate(hole, 2) - hole, 0, 1) * lens
        c.over((150, 150, 142), edge)
        cr = c.mask().line([(10, 52), (22, 42), (30, 38), (41, 16)], 0.5).line([(22, 42), (18, 30)], 0.5).arr()
        c.over((44, 44, 42), cr * 0.8)
    else:
        # the two tubes, brightest
        for cxp in (21, 43):
            c.over((255, 252, 226), c.mask().rect(cxp - 2, 6, cxp + 2, 58).arr() * 0.75)
        c.over((90, 70, 40), c.mask().rect(5, 48, 59, 59).arr() * stretch(fbm(w * 4, h * 4, 4, 2, rng), 0.5, 0.9) * 0.4)
    edge = c.mask().rect(0, 0, 64, 1).rect(0, 63, 64, 64).rect(0, 0, 1, 64).rect(63, 0, 64, 64).arr()
    c.over((70, 66, 62), edge)
    return c.result()


@tex(22013, 'ceil_light')
def ceil_light():
    return _troffer(R(13), False)


@tex(22014, 'ceil_light_broken')
def ceil_light_broken():
    return _troffer(R(14), True)


@tex(22015, 'ceil_concrete')
def ceil_concrete():
    """Bare concrete slab with form-board marks: under the gallery and in service areas."""
    w = h = 64
    rng = R(15)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    rgb = ramp(n, [(0, (84, 82, 78)), (1, (118, 114, 108))])
    rgb[(y % 16 == 0)] *= 0.84
    rgb[(y % 16 == 1)] *= 1.06
    pores = speckle(w, h, 0.05, rng)
    rgb[pores] *= 0.72
    stain = stretch(fbm(w, h, 2, 3, rng), 0.55, 0.8)
    rgb = mix(rgb, rgb * col((0.7, 0.64, 0.55)), stain)
    return to_u8(rgb)


# =====================================================================================
# Walls 22020-22039
# =====================================================================================

@tex(22020, 'wall_plaster')
def wall_plaster():
    """Warm grey stucco of the mall walls, with drip stains from the top."""
    w = h = 64
    rng = R(20)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    fine = rng.random((h, w))
    rgb = ramp(n, [(0, (104, 96, 88)), (1, (134, 126, 116))])
    rgb = shade(rgb, 0.92 + 0.12 * fine)
    drip = fbm(w, h, 8, 2, rng, cy=1)
    streak = stretch(drip, 0.55, 0.85)
    rgb = mix(rgb, rgb * col((0.72, 0.68, 0.62)), streak * 0.7)
    return to_u8(rgb)


@tex(22021, 'wall_stone_panel')
def wall_stone_panel():
    """Large grey-brown stone cladding with joints (atrium walls, stairs)."""
    w = h = 64
    rng = R(21)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    rgb = ramp(n, [(0, (96, 88, 80)), (0.5, (118, 108, 98)), (1, (138, 128, 116))])
    for ty in range(2):
        for tx in range(2):
            rgb[ty * 32:(ty + 1) * 32, tx * 32:(tx + 1) * 32] *= rng.uniform(0.9, 1.08)
    veins = np.abs(np.sin((x * 0.09 + y * 0.03) * 2 * math.pi / 2 + n * 8))
    rgb[veins < 0.05] *= 0.88
    lx, ly = x % 32, y % 32
    j = (lx == 0) | (ly == 0)
    rgb[j] = col((58, 54, 50))
    rgb[((lx == 1) | (ly == 1)) & ~j] *= 1.12
    rgb[((lx == 31) | (ly == 31)) & ~j] *= 0.86
    drip = stretch(fbm(w, h, 8, 2, rng, cy=1), 0.6, 0.9)
    rgb = mix(rgb, rgb * 0.75, drip * 0.6)
    return to_u8(rgb)


@tex(22022, 'wall_pillar')
def wall_pillar():
    """Column cladding: two vertical bevelled panels per 64 pixels."""
    w = h = 64
    rng = R(22)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 2, 4, rng, cy=4)
    rgb = ramp(n, [(0, (100, 96, 92)), (1, (138, 134, 128))])
    lx = x % 32
    rgb[lx == 0] = col((50, 48, 46))
    rgb[(lx >= 1) & (lx <= 2)] *= 1.18
    rgb[(lx >= 29) & (lx <= 31)] *= 0.78
    rgb[y == 0] = col((60, 58, 56))
    rgb[y == 1] *= 1.12
    drip = stretch(fbm(w, h, 8, 2, rng, cy=1), 0.6, 0.9)
    rgb = mix(rgb, rgb * 0.78, drip * 0.5)
    sp = speckle(w, h, 0.04, rng)
    rgb[sp] *= 0.85
    return to_u8(rgb)


@tex(22023, 'gallery_fascia')
def gallery_fascia():
    """Face of the upper floor slab seen from the atrium: beige band, dark groove, red pin line."""
    w = h = 64
    rng = R(23)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 3, rng)
    rgb = ramp(n, [(0, (138, 126, 108)), (1, (164, 152, 132))])
    rgb[(y < 6)] = (rgb[(y < 6)] * 0.7)
    rgb[(y == 6)] = col((178, 168, 150))
    rgb[(y >= 36) & (y < 42)] = col((52, 48, 46))
    rgb[(y == 42)] = col((150, 54, 44))
    rgb[(y == 43)] = col((120, 44, 38))
    rgb[(y >= 60)] *= 0.78
    drip = stretch(fbm(w, h, 8, 2, rng, cy=1), 0.55, 0.9) * (y / 64.0)
    rgb = mix(rgb, rgb * col((0.7, 0.64, 0.56)), drip * 0.8)
    return to_u8(rgb)


@tex(22024, 'metal_trim')
def metal_trim():
    """Dark bronze anodised metal for store front frames, door jambs and counters."""
    w = h = 64
    rng = R(24)
    y, x = yy_xx(w, h)
    brushed = fbm(w, h, 32, 2, rng, cy=1)
    rgb = ramp(brushed * 0.6 + fbm(w, h, 2, 2, rng) * 0.4,
               [(0, (52, 46, 40)), (1, (86, 78, 68))])
    rgb[(x % 32 == 0)] *= 0.6
    rgb[(x % 32 == 1)] *= 1.3
    for sx in (8, 24, 40, 56):
        for sy in (8, 40):
            rgb[sy - 1:sy + 1, sx - 1:sx + 1] = col((120, 112, 100))
            rgb[sy + 1, sx - 1:sx + 1] = col((30, 28, 26))
    return to_u8(rgb)


def _shop_window(rng, lit):
    """Store front glass: a dim shop behind it (warm and stocked, or dark with papered glass)."""
    w = h = 64
    y, x = yy_xx(w, h)
    stops = [(0, (176, 132, 70)), (0.45, (128, 86, 44)), (1, (60, 40, 26))] if lit else         [(0, (54, 58, 62)), (1, (24, 26, 30))]
    inside = ramp(np.clip(y / 64.0 + fbm(w, h, 4, 2, rng) * 0.3, 0, 1), stops)
    c = Canvas(w, h, bg=inside)
    for sy in (18, 34, 50):
        c.over((44, 30, 22) if lit else (16, 16, 18), c.mask().rect(3, sy, 61, sy + 2).arr())
        xx = 4
        while xx < 60:
            bw = int(rng.integers(3, 7))
            bh = int(rng.integers(4, 10))
            if rng.random() < (0.8 if lit else 0.25):
                tint = [(150, 70, 50), (70, 90, 120), (170, 150, 90), (90, 110, 80), (150, 140, 128)][rng.integers(0, 5)]
                k = 0.9 if lit else 0.35
                c.over(tuple(int(v * k) for v in tint), c.mask().rect(xx, sy - bh, min(60, xx + bw), sy).arr())
            xx += bw + int(rng.integers(0, 3))
    if lit:
        g = np.exp(-((x - 32) ** 2) / 400.0 - (y ** 2) / 60.0)
        c.mul(1 + 0.6 * g)
    else:
        paper = ramp(fbm(w, h, 6, 3, rng), [(0, (118, 92, 60)), (1, (150, 120, 82))])
        pm = c.mask().poly([(3, 30), (30, 28), (31, 61), (3, 61)]).poly([(33, 36), (61, 34), (61, 61), (33, 61)]).arr()
        c.over(paper, pm)
        c.over((190, 180, 150), c.mask().rect(12, 27, 20, 31).rect(44, 33, 52, 37).arr() * 0.8)
    refl = c.mask().poly([(8, 3), (16, 3), (2, 30), (2, 20)]).poly([(40, 3), (44, 3), (30, 30), (28, 26)]).arr()
    c.over((200, 210, 220), refl * (0.16 if lit else 0.22))
    fr = c.mask().rect(0, 0, 64, 3).rect(0, 61, 64, 64).rect(0, 0, 3, 64).rect(61, 0, 64, 64).rect(30, 0, 34, 64).arr()
    c.over((58, 52, 46), fr)
    c.over((96, 88, 78), c.mask().rect(0, 3, 64, 4).rect(3, 0, 4, 64).rect(34, 0, 35, 64).arr() * 0.8)
    return c.result()


@tex(22025, 'shop_window_lit')
def shop_window_lit():
    return _shop_window(R(25), True)


@tex(22026, 'shop_window_dark')
def shop_window_dark():
    return _shop_window(R(26), False)


@tex(22027, 'shutter')
def shutter():
    """Roll-down shutter of galvanised slats."""
    w = h = 64
    rng = R(27)
    y, x = yy_xx(w, h)
    ly = y % 8
    prof = np.array([1.22, 1.12, 1.04, 1.0, 0.96, 0.9, 0.8, 0.55])[ly]
    n = fbm(w, h, 4, 3, rng)
    rgb = ramp(n, [(0, (118, 118, 116)), (1, (148, 148, 144))]) * prof[..., None]
    rust = stretch(fbm(w, h, 4, 4, rng), 0.62, 0.85)
    rgb = mix(rgb, col((112, 74, 48)) * prof[..., None], rust * 0.7)
    scratch = speckle(w, h, 0.02, rng)
    rgb[scratch] *= 1.2
    drip = stretch(fbm(w, h, 8, 2, rng, cy=1), 0.6, 0.9)
    rgb = mix(rgb, rgb * 0.7, drip * 0.5)
    return to_u8(rgb)


@tex(22028, 'shutter_grille', kind='mask')
def shutter_grille():
    """See-through security grille (masked wall): a square grid of round vertical bars and flat
    horizontal rods, with a knuckle where they cross."""
    w = h = 64
    rng = R(28)
    c = Canvas(w, h)
    metal = ramp(fbm(w, h, 4, 2, rng), [(0, (120, 120, 122)), (1, (176, 176, 172))])
    vm = c.mask()
    for bx in range(0, 64, 16):
        vm.rect(bx + 7, 0, bx + 9.5, 64)
    vbar = vm.arr()
    hm = c.mask()
    for ry in range(0, 64, 16):
        hm.rect(0, ry + 6, 64, ry + 8.5)
    hrod = hm.arr()
    c.over(metal * 0.8, hrod)
    c.over(metal, vbar)
    hl = c.mask()
    for bx in range(0, 64, 16):
        hl.rect(bx + 7, 0, bx + 7.75, 64)
    c.over((220, 220, 214), hl.arr() * vbar * 0.8)
    kn = c.mask()
    for bx in range(0, 64, 16):
        for ry in range(0, 64, 16):
            kn.rect(bx + 6, ry + 5.5, bx + 10.5, ry + 9)
    c.over(metal * 0.65, kn.arr())
    return c.result()


@tex(22029, 'service_door')
def service_door():
    """Plain painted steel service door with a push bar; 64x128."""
    w, h = 64, 128
    rng = R(29)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    paint = ramp(fbm(w, h, 2, 4, rng), [(0, (88, 96, 104)), (1, (112, 120, 126))])
    c.put_rgb(paint)
    c.over((60, 64, 68), c.mask().rect(0, 0, 64, 3).rect(0, 0, 3, 128).rect(61, 0, 64, 128).arr())
    c.over((70, 74, 78), c.mask().rect(8, 10, 56, 56).arr() * 0.0)
    # kick plate and push bar
    c.over((120, 120, 116), c.mask().rect(4, 112, 60, 126).arr())
    c.over((40, 40, 42), c.mask().rect(6, 62, 58, 68).arr())
    c.over((150, 150, 146), c.mask().rect(6, 62, 58, 64).arr())
    # small sign
    c.over((190, 186, 170), c.mask().rect(18, 24, 46, 36).arr())
    draw_text(c, 'STAFF', 32, 27, 0.9, 0.85, (50, 50, 50), width=1.1, align='center')
    wear = stretch(fbm(w, h, 4, 3, rng), 0.6, 0.85)
    c.mul(1 - 0.35 * wear)
    return c.result()


# =====================================================================================
# Signs 22040-22059
# =====================================================================================

def _panel_bg(w, h, top, bottom, rng, grime=0.35):
    t = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    rgb = mix(np.ones((h, w, 3)) * col(top), np.ones((h, w, 3)) * col(bottom), t)
    n = fbm(w, h, 4, 3, rng)
    rgb = shade(rgb, 0.9 + 0.2 * n)
    g = stretch(fbm(w, h, 3, 3, rng), 0.5, 0.85)
    rgb = mix(rgb, rgb * col((0.6, 0.55, 0.5)), g * grime)
    return rgb


def _frame(c, w, h, colour=(70, 68, 66), t=3):
    fr = c.mask().rect(0, 0, w, t).rect(0, h - t, w, h).rect(0, 0, t, h).rect(w - t, 0, w, h).arr()
    c.over(colour, fr)
    hl = c.mask().rect(0, 0, w, 1).rect(0, 0, 1, h).arr()
    c.over(tuple(min(255, v + 50) for v in colour), hl)
    sh = c.mask().rect(t, t, w - t, t + 1).rect(t, t, t + 1, h - t).arr()
    c.over((0, 0, 0), sh * 0.5)


def _dirt(c, rng, lo=0.58, hi=0.85, amount=0.42, cells=6):
    d = stretch(fbm(c.W, c.H, cells, 4, rng), lo, hi)
    c.mul(1 - amount * d)


@tex(22040, 'sign_megavolt', kind='sign')
def sign_megavolt():
    """Electronics store: MEGAVOLT, white italic on blue with a red swoosh and a bolt."""
    w, h = 256, 64
    rng = R(40)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 62, 128), (22, 34, 82), rng, 0.45))
    # red swoosh under the name
    pts_top = [(26 + i * 2.2, 47 - 34 * math.sin(i / 100 * math.pi)) for i in range(101)]
    pts_bot = [(26 + i * 2.2, 52 - 31 * math.sin(i / 100 * math.pi)) for i in range(100, -1, -1)]
    c.over((176, 40, 34), c.mask().poly(pts_top + pts_bot).arr())
    bolt = c.mask().poly([(22, 7), (35, 7), (28, 26), (37, 26), (15, 58), (21, 33), (12, 33)]).arr()
    c.over((16, 16, 26), shift_mask(bolt, 6, 6) * 0.8)
    c.over((232, 196, 60), bolt)
    c.over((255, 240, 160), c.mask().poly([(23, 8), (34, 8), (33, 10), (24, 10)]).arr() * 0.8)
    draw_text(c, 'MEGAVOLT', 146, 8, 4.3, 5.4, width=1.15, italic=0.2, align='center',
              shadow=(10, 12, 30), sd=(2, 2), grad=((250, 250, 246), (172, 178, 196)))
    draw_text(c, 'ELECTRONICS', 248 - text_size('ELECTRONICS', 1.55, 1.2)[0], 51, 1.55, 1.2, (236, 232, 220),
              shadow=(10, 12, 30), sd=(0.6, 0.6))
    _frame(c, w, h, (74, 74, 78), 3)
    _dirt(c, rng)
    return c.result()


@tex(22041, 'sign_kickz', kind='sign')
def sign_kickz():
    """Shoe store: KICKZ, orange block letters on charcoal with a running stripe."""
    w, h = 256, 64
    rng = R(41)
    c = Canvas(w, h, bg=_panel_bg(w, h, (52, 50, 50), (30, 28, 30), rng, 0.4))
    c.over((210, 210, 200), c.mask().poly([(0, 42), (256, 26), (256, 32), (0, 48)]).arr() * 0.8)
    c.over((200, 96, 30), c.mask().poly([(0, 50), (256, 34), (256, 37), (0, 53)]).arr())
    draw_text(c, 'KICKZ', 112, 7, 6.2, 5.2, width=1.2, italic=0.12, align='center', outline=(240, 236, 226),
              ow=1.6, shadow=(8, 8, 8), sd=(2.5, 2.5), grad=((252, 160, 56), (204, 80, 22)))
    draw_text(c, 'SHOES & SPORT', 248 - text_size('SHOES & SPORT', 1.3, 1.1)[0], 52, 1.3, 1.1, (224, 220, 210))
    _frame(c, w, h, (60, 58, 58), 3)
    _dirt(c, rng, 0.6)
    return c.result()


@tex(22042, 'sign_toybunker', kind='sign')
def sign_toybunker():
    """Toy store: TOY BUNKER, army-stencil yellow on a camouflage band."""
    w, h = 256, 64
    rng = R(42)
    c = Canvas(w, h, bg=_panel_bg(w, h, (214, 180, 60), (180, 140, 40), rng, 0.5))
    cam = stretch(fbm(w, h, 6, 3, rng))
    camrgb = ramp(np.round(cam * 3) / 3, [(0, (60, 72, 40)), (0.34, (92, 104, 56)), (0.67, (124, 116, 76)), (1, (54, 50, 36))])
    c.over(np.repeat(np.repeat(camrgb, 4, 0), 4, 1), c.mask().rect(0, 12, 256, 52).arr())
    c.over((40, 40, 24), c.mask().rect(0, 12, 256, 13).rect(0, 51, 256, 52).arr())
    for sx in (15, 241):
        pts = []
        for i in range(10):
            r = 10 if i % 2 == 0 else 4
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((sx + r * math.cos(a), 32 + r * math.sin(a)))
        c.over((236, 228, 200), c.mask().poly(pts).arr())
    draw_text(c, 'TOY BUNKER', 128, 14, 3.4, 5.0, (246, 226, 110), width=1.25, align='center',
              outline=(34, 38, 22), ow=1.3, shadow=(20, 20, 12), sd=(1.5, 1.5))
    _frame(c, w, h, (80, 74, 50), 3)
    _dirt(c, rng, 0.56, amount=0.45)
    return c.result()


@tex(22043, 'sign_bigbite', kind='sign')
def sign_bigbite():
    """Food kiosk: BIG BITE with a hot dog, red on cream."""
    w, h = 128, 32
    rng = R(43)
    c = Canvas(w, h, bg=_panel_bg(w, h, (226, 214, 186), (196, 182, 150), rng, 0.4))
    c.over((210, 160, 90), c.mask().ellipse(5, 9, 29, 23).arr())
    c.over((150, 60, 40), c.mask().ellipse(4, 13, 30, 19).arr())
    c.over((230, 200, 60), c.mask().line([(8, 15), (12, 17), (16, 15), (20, 17), (24, 15), (27, 17)], 1.0).arr())
    draw_text(c, 'BIG BITE', 78, 6, 1.95, 2.8, (190, 36, 30), width=1.2, align='center',
              outline=(250, 240, 220), ow=0.8, shadow=(90, 60, 40), sd=(1, 1))
    _frame(c, w, h, (150, 34, 30), 2)
    _dirt(c, rng, 0.6, 0.88, 0.4)
    return c.result()


@tex(22044, 'banner_starlight', kind='sprite')
def banner_starlight():
    """Red hanging banner: STARLIGHT MALL with the star logo; swallowtail bottom."""
    w, h = 64, 128
    rng = R(44)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    folds = 0.86 + 0.14 * np.sin(x / 64.0 * 2 * math.pi * 2.5 + 0.6) + 0.05 * fbm(w, h, 4, 2, rng)
    cloth = ramp(fbm(w, h, 4, 3, rng), [(0, (128, 26, 28)), (1, (160, 36, 34))]) * folds[..., None]
    body = c.mask().poly([(4, 4), (60, 4), (60, 124), (32, 108), (4, 124)]).arr()
    c.over(cloth, body)
    c.over((200, 170, 120), c.mask().rect(7, 8, 57, 9).rect(7, 98, 57, 99).arr() * body * 0.7)
    cream = (236, 220, 190)
    pts = []
    for i in range(10):
        r = 9 if i % 2 == 0 else 3.8
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((32 + r * math.cos(a), 26 + r * math.sin(a)))
    arc = c.mask().ellipse(12, 28, 52, 60).arr() - c.mask().ellipse(15, 31, 49, 60).arr()
    arc *= c.mask().rect(0, 0, 64, 41).arr()
    c.over(cream, np.clip(arc, 0, 1))
    c.over(cream, c.mask().poly(pts).arr())
    draw_text(c, 'STARLIGHT', 32, 48, 0.94, 1.6, cream, width=1.1, align='center', shadow=(70, 10, 12), sd=(0.5, 0.5))
    draw_text(c, 'MALL', 32, 64, 2.1, 3.3, cream, width=1.15, align='center', shadow=(70, 10, 12), sd=(0.75, 0.75))
    c.mul(np.clip(folds, 0.8, 1.1))
    c.over((60, 58, 56), c.mask().rect(1, 1, 63, 5).arr())
    c.over((130, 126, 120), c.mask().rect(1, 1, 63, 2).arr())
    _dirt(c, rng, 0.6, 0.85, 0.35, 4)
    return c.result()


@tex(22045, 'sign_out_of_business', kind='sprite')
def sign_out_of_business():
    """Hand-lettered paper sign taped to the shutter."""
    w = h = 64
    rng = R(45)
    c = Canvas(w, h)
    paper = ramp(fbm(w, h, 4, 3, rng), [(0, (196, 190, 172)), (1, (232, 228, 214))])
    paper = shade(paper, 0.9 + 0.15 * fbm(w, h, 6, 2, rng))
    pm = c.mask().poly([(7, 5), (57, 3), (59, 60), (6, 61)]).arr()
    c.over(paper, pm)
    red = (176, 30, 28)
    draw_text(c, 'OUT', 32, 8, 3.1, 2.4, red, width=0.75, align='center', jitter=0.07, seed=1, clip=pm)
    draw_text(c, 'OF', 31, 26, 3.1, 2.4, red, width=0.75, align='center', jitter=0.07, seed=2, clip=pm)
    draw_text(c, 'BUSINESS', 32.5, 45, 1.08, 1.55, red, width=0.95, align='center', jitter=0.08, seed=3, clip=pm)
    c.over((210, 200, 150), c.mask().poly([(3, 3), (14, 1), (15, 6), (4, 8)]).poly([(51, 1), (62, 3), (61, 8), (50, 6)]).arr() * 0.8)
    _dirt(c, rng, 0.6, 0.85, 0.3, 4)
    return c.result()


@tex(22046, 'poster_closing_sale', kind='sign')
def poster_closing_sale():
    w = h = 64
    rng = R(46)
    c = Canvas(w, h, bg=_panel_bg(w, h, (236, 204, 70), (214, 170, 50), rng, 0.4))
    c.over((180, 34, 30), c.mask().rect(0, 0, 64, 18).arr())
    draw_text(c, 'CLOSING', 32, 4, 1.4, 1.5, (250, 240, 200), width=1.1, align='center')
    draw_text(c, 'SALE', 32, 21, 2.6, 2.5, (176, 30, 28), width=1.15, align='center', shadow=(120, 84, 20), sd=(0.8, 0.8))
    draw_text(c, '70% OFF', 32, 41, 1.3, 1.3, (30, 30, 30), width=1.1, align='center')
    draw_text(c, 'ALL MUST GO', 30, 53, 0.82, 0.9, (176, 30, 28), width=1.2, align='center')
    tear = c.mask().poly([(52, 64), (64, 50), (64, 64)]).arr()
    c.a *= 1 - tear
    _dirt(c, rng, 0.56, 0.85, 0.4, 4)
    return c.result()


@tex(22047, 'mall_directory', kind='sign')
def mall_directory():
    """Mall directory board with the floor map and YOU ARE HERE."""
    w, h = 64, 128
    rng = R(47)
    c = Canvas(w, h, bg=(40, 36, 34))
    c.over((130, 30, 30), c.mask().rect(4, 4, 60, 18).arr())
    draw_text(c, 'DIRECTORY', 32, 7.5, 1.0, 1.0, (240, 230, 210), width=1.1, align='center')
    c.over((200, 196, 184), c.mask().rect(6, 22, 58, 74).arr())
    blocks = [((8, 24, 22, 38), (120, 150, 190)), ((24, 24, 40, 34), (200, 150, 90)),
              ((42, 24, 56, 40), (150, 180, 120)), ((8, 56, 20, 72), (190, 130, 130)),
              ((40, 52, 56, 72), (170, 150, 200)), ((22, 60, 38, 72), (200, 190, 120))]
    for (x0, y0, x1, y1), cc in blocks:
        c.over(cc, c.mask().rect(x0, y0, x1, y1).arr())
    c.over((150, 146, 136), c.mask().rect(20, 38, 42, 54).arr())
    c.over((210, 30, 30), c.mask().circle(31, 46, 2.2).arr())
    for i in range(9):
        yy = 80 + i * 4.6
        c.over((190, 186, 172), c.mask().rect(8, yy, 8 + rng.integers(18, 30), yy + 1.6).arr())
        c.over((190, 186, 172), c.mask().rect(44, yy, 56, yy + 1.6).arr())
    cr = c.mask().line([(10, 20), (26, 50), (24, 78), (40, 110)], 0.5).line([(26, 50), (52, 60)], 0.5).arr()
    c.over((230, 230, 230), cr * 0.7)
    _frame(c, w, h, (60, 50, 42), 3)
    _dirt(c, rng, 0.58, 0.85, 0.4, 4)
    return c.result()


@tex(22048, 'sign_parking', kind='sign')
def sign_parking():
    w = h = 64
    rng = R(48)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 80, 150), (30, 62, 120), rng, 0.4))
    _frame(c, w, h, (210, 210, 206), 2)
    draw_text(c, 'P', 32, 5, 5.0, 4.6, (240, 240, 236), width=1.1, align='center')
    draw_text(c, 'PARKING', 32, 41, 1.1, 1.1, (240, 240, 236), width=1.1, align='center')
    c.over((240, 240, 236), c.mask().poly([(26, 54), (38, 54), (32, 61)]).rect(30, 51, 34, 55).arr())
    _dirt(c, rng, 0.58, 0.85, 0.4, 4)
    return c.result()


@tex(22049, 'sign_upper_level', kind='sign')
def sign_upper_level():
    """Hanging wayfinding sign: UPPER LEVEL / CINEMA - FOOD COURT."""
    w, h = 128, 32
    rng = R(49)
    c = Canvas(w, h, bg=_panel_bg(w, h, (54, 52, 56), (36, 34, 38), rng, 0.3))
    draw_text(c, '^ UPPER LEVEL', 64, 4, 1.4, 1.45, (236, 226, 196), width=1.1, align='center')
    draw_text(c, 'CINEMA - FOOD COURT', 64, 19, 0.95, 1.0, (220, 170, 70), width=1.15, align='center')
    _frame(c, w, h, (90, 88, 86), 2)
    return c.result()


# =====================================================================================
# Kiosk 22060-22069
# =====================================================================================

@tex(22060, 'awning_band', kind='mask')
def awning_band():
    """Red/white checkered awning band with a scalloped valance (tiles horizontally)."""
    w, h = 64, 32
    rng = R(60)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    chk = ((x // 8) + (y // 8)) % 2 == 0
    red = col((166, 40, 36))
    white = col((214, 204, 186))
    cloth = np.where(chk[..., None], red, white)
    folds = 0.88 + 0.12 * np.sin(x / 16.0 * 2 * math.pi)
    cloth = shade(cloth, folds * (0.9 + 0.1 * fbm(w, h, 4, 2, rng)))
    c.over(cloth, c.mask().rect(0, 0, 64, 16).arr())
    for i in range(8):
        cc = red if i % 2 == 0 else white
        sc = c.mask().rect(i * 8, 15, i * 8 + 8, 18).ellipse(i * 8, 13, i * 8 + 8, 25).arr()
        c.over(tuple(cc * 0.92), sc)
    c.over((60, 20, 20), c.mask().rect(0, 15, 64, 16).arr() * 0.6)
    c.over((90, 86, 80), c.mask().rect(0, 0, 64, 2).arr())
    dirt = stretch(fbm(w * 4, h * 4, 4, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.4 * dirt)
    return c.result()


@tex(22061, 'awning_top')
def awning_top():
    """Top of the kiosk's checkered canopy, faded and littered with leaves."""
    w = h = 64
    rng = R(61)
    y, x = yy_xx(w, h)
    chk = ((x // 8) + (y // 8)) % 2 == 0
    rgb = np.where(chk[..., None], col((150, 44, 40)), col((196, 186, 168)))
    rgb = shade(rgb, 0.86 + 0.18 * fbm(w, h, 4, 3, rng))
    dirt = stretch(fbm(w, h, 3, 4, rng), 0.5, 0.8)
    rgb = mix(rgb, rgb * col((0.62, 0.58, 0.5)), dirt)
    lv = speckle(w, h, 0.02, rng)
    rgb[lv] = col((120, 96, 40))
    return to_u8(rgb)


@tex(22062, 'kiosk_wood')
def kiosk_wood():
    """Yellowish laminate planks of the kiosk counter, kick plate at the bottom."""
    w = h = 64
    rng = R(62)
    y, x = yy_xx(w, h)
    grain = fbm(w, h, 2, 4, rng, cy=8)
    rgb = ramp(grain * 0.7 + fbm(w, h, 32, 1, rng, cy=1) * 0.3,
               [(0, (138, 110, 62)), (0.5, (168, 140, 84)), (1, (190, 164, 104))])
    for p in range(4):
        rgb[:, p * 16:(p + 1) * 16] *= rng.uniform(0.92, 1.05)
    rgb[(x % 16 == 0)] *= 0.55
    rgb[(x % 16 == 1)] *= 1.12
    rgb[y < 3] = col((120, 116, 110))
    rgb[y == 3] = col((70, 66, 62))
    rgb[y >= 56] = col((54, 50, 46))
    rgb[y == 56] = col((90, 86, 80))
    dirt = stretch(fbm(w, h, 3, 3, rng), 0.55, 0.85) * (y / 64.0)
    rgb = mix(rgb, rgb * 0.65, dirt)
    return to_u8(rgb)


@tex(22063, 'kiosk_menu', kind='sign')
def kiosk_menu():
    """Backlit menu board; the bottom panel's lamp is dead."""
    w, h = 64, 32
    rng = R(63)
    c = Canvas(w, h, bg=(34, 30, 28))
    rows = (('DOGS 2.50', (240, 210, 90)), ('FRIES 1.50', (236, 232, 220)), ('SODA  .99', (220, 80, 60)))
    for i, (t, cc) in enumerate(rows):
        dim = 0.45 if i == 2 else 1.0
        c.over(tuple(v * dim * 0.35 for v in (200, 190, 160)), c.mask().rect(3, 2 + i * 10, 61, 11 + i * 10).arr())
        draw_text(c, t, 4, 3.5 + i * 10, 0.98, 0.95, tuple(v * dim for v in cc), width=1.1)
    c.over((80, 76, 70), c.mask().rect(0, 0, 64, 1).rect(0, 31, 64, 32).rect(0, 11, 64, 12).rect(0, 21, 64, 22).arr())
    return c.result()


# =====================================================================================
# Planter 22070-22079
# =====================================================================================

@tex(22070, 'planter_side')
def planter_side():
    """Precast concrete planter: aggregate, dark band, cap and a mossy wet base."""
    w = h = 64
    rng = R(70)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 3, rng)
    rgb = ramp(n, [(0, (118, 110, 100)), (1, (150, 142, 130))])
    agg = speckle(w, h, 0.18, rng)
    rgb[agg] *= rng.uniform(0.8, 1.15, size=agg.sum())[:, None]
    rgb[(y >= 34) & (y < 44)] *= 0.62
    rgb[y == 33] *= 0.8
    rgb[y == 44] *= 1.15
    rgb[y < 5] *= 1.12
    rgb[y == 5] *= 0.7
    moss = stretch(fbm(w, h, 8, 3, rng) + (y - 40) / 40.0, 0.55, 0.95)
    rgb = mix(rgb, col((70, 78, 40)), moss * 0.8)
    rgb[(x % 64 == 0)] *= 0.85
    return to_u8(rgb)


@tex(22071, 'planter_soil')
def planter_soil():
    """Dry soil with dead leaves and a few weeds (seen from above)."""
    w = h = 64
    rng = R(71)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 8, 3, rng), [(0, (40, 30, 22)), (1, (82, 64, 44))]))
    for i in range(36):
        cx, cy = rng.uniform(0, 64, 2)
        a = rng.uniform(0, math.pi)
        L = rng.uniform(2, 4.5)
        pts = [(cx + math.cos(a) * L, cy + math.sin(a) * L), (cx + math.cos(a + 1.6) * L * 0.45, cy + math.sin(a + 1.6) * L * 0.45),
               (cx - math.cos(a) * L, cy - math.sin(a) * L), (cx + math.cos(a - 1.6) * L * 0.45, cy + math.sin(a - 1.6) * L * 0.45)]
        cc = [(140, 100, 40), (110, 80, 36), (150, 124, 60), (90, 70, 40)][rng.integers(0, 4)]
        c.over(cc, c.mask().poly(pts).arr())
    for i in range(10):
        cx, cy = rng.uniform(4, 60, 2)
        for k in range(5):
            a = rng.uniform(0, 2 * math.pi)
            c.over((80, 110, 40), c.mask().line([(cx, cy), (cx + math.cos(a) * 3, cy + math.sin(a) * 3)], 0.8).arr())
    return c.result()


# =====================================================================================
# Railing 22080-22089
# =====================================================================================

@tex(22080, 'railing', kind='mask')
def railing():
    """Gallery railing (masked wall): round top rail, bottom rail, balusters every 8 px."""
    w = h = 64
    rng = R(80)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    metal = ramp(fbm(w, h, 4, 2, rng), [(0, (84, 78, 72)), (1, (120, 112, 102))])
    bm = c.mask()
    for bx in range(4, 64, 8):
        bm.rect(bx - 1, 6, bx + 1, 60)
    c.over(metal * 0.9, bm.arr())
    c.over((150, 144, 134), c.mask().rect(3, 6, 4, 60).rect(11, 6, 12, 60).rect(19, 6, 20, 60).rect(27, 6, 28, 60)
           .rect(35, 6, 36, 60).rect(43, 6, 44, 60).rect(51, 6, 52, 60).rect(59, 6, 60, 60).arr() * 0.6)
    top = c.mask().rect(0, 0, 64, 7).arr()
    prof = np.array([0.7, 1.0, 1.3, 1.2, 1.0, 0.8, 0.6])
    toprgb = np.ones((h, w, 3)) * col((124, 116, 104))
    toprgb[:7] *= prof[:, None, None]
    c.over(toprgb, top)
    bot = c.mask().rect(0, 56, 64, 60).arr()
    botrgb = np.ones((h, w, 3)) * col((100, 94, 86))
    botrgb[56] *= 1.25
    botrgb[59] *= 0.7
    c.over(botrgb, bot)
    rust = stretch(fbm(w * 4, h * 4, 6, 3, rng), 0.62, 0.85)
    c.rgb = mix(c.rgb, c.rgb * col((1.0, 0.75, 0.55)), rust * 0.6)
    return c.result()


# =====================================================================================
# Escalator 22090-22099
# =====================================================================================

@tex(22090, 'escalator_steps')
def escalator_steps():
    """Ribbed aluminium steps (4 per tile) with worn yellow edges, for the sloped floor."""
    w = h = 64
    rng = R(90)
    y, x = yy_xx(w, h)
    ly = y % 16
    rgb = np.ones((h, w, 3)) * col((132, 132, 128))
    rgb[(x % 3 == 0)] *= 0.62
    rgb[(x % 3 == 1)] *= 1.08
    rgb[ly >= 13] = col((46, 44, 42))
    rgb[ly == 12] = col((96, 94, 90))
    yel = ((ly < 3) | (x < 4) | (x >= 60)) & (ly < 12)
    rgb[yel] = mix(rgb[yel], col((200, 170, 50)), 0.85)
    grime = stretch(fbm(w, h, 4, 3, rng), 0.45, 0.8)
    rgb = mix(rgb, rgb * 0.62, grime)
    return to_u8(rgb)


@tex(22091, 'escalator_side')
def escalator_side():
    """Escalator balustrade: black handrail, smoked side panel, brushed steel skirt."""
    w = h = 64
    rng = R(91)
    y, x = yy_xx(w, h)
    rgb = np.zeros((h, w, 3))
    rail = np.array([0.6, 0.9, 1.1, 1.0, 0.8, 0.6, 0.45, 0.35])
    rgb[:8] = col((46, 44, 44)) * rail[:, None, None]
    rgb[8:10] = col((150, 148, 144))
    panel = ramp(fbm(w, h, 4, 3, rng), [(0, (54, 58, 62)), (1, (78, 82, 86))])
    rgb[10:38] = panel[10:38]
    refl = (np.abs((x - y * 0.9) % 32 - 6) < 2) & (y >= 10) & (y < 38)
    rgb[refl] *= 1.35
    rgb[38:40] = col((160, 158, 152))
    brushed = fbm(w, h, 32, 2, rng, cy=1)
    rgb[40:] = ramp(brushed, [(0, (108, 108, 104)), (1, (142, 142, 138))])[40:]
    rgb[52] *= 0.7
    rgb[63] *= 0.6
    grime = stretch(fbm(w, h, 3, 3, rng), 0.55, 0.85)
    rgb = mix(rgb, rgb * 0.7, grime)
    return to_u8(rgb)


@tex(22092, 'escalator_landing')
def escalator_landing():
    """Diamond-plate landing with the yellow comb teeth along the top edge."""
    w = h = 64
    rng = R(92)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 2, rng), [(0, (104, 104, 102)), (1, (138, 138, 134))])
    a = ((x + y) % 8 == 0) & (((x // 4) + (y // 4)) % 2 == 0)
    b = ((x - y) % 8 == 0) & (((x // 4) + (y // 4)) % 2 == 1)
    rgb[a | b] *= 1.3
    rgb[np.roll(a | b, 1, axis=0)] *= 0.75
    comb = (y < 6) & (x % 4 < 2)
    rgb[y < 6] = col((40, 38, 36))
    rgb[comb] = col((196, 166, 52))
    rgb[y == 6] = col((60, 58, 56))
    grime = stretch(fbm(w, h, 3, 3, rng), 0.5, 0.85)
    rgb = mix(rgb, rgb * 0.65, grime)
    return to_u8(rgb)


# =====================================================================================
# Skylight 22100-22109
# =====================================================================================

def _skylight(rng, broken):
    w = h = 64
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    sky = ramp(np.clip(y / 64.0 * 0.6 + fbm(w, h, 2, 3, rng) * 0.6 - 0.1, 0, 1),
               [(0, (128, 150, 186)), (0.5, (96, 118, 160)), (1, (74, 92, 136))])
    clouds = stretch(fbm(w, h, 4, 4, rng), 0.55, 0.85)
    sky = mix(sky, col((178, 186, 200)), clouds * 0.55)
    c.put_rgb(sky)
    # grime collected at the bottom of each pane
    g = np.clip((y % 64 - 44) / 18.0, 0, 1) * (0.6 + 0.4 * fbm(w, h, 8, 2, rng))
    c.mul(1 - 0.0 * g)
    c.over((96, 92, 70), (np.repeat(np.repeat(g, 4, 0), 4, 1)) * 0.55)
    refl = c.mask().poly([(6, 4), (12, 4), (4, 26), (3, 20)]).poly([(40, 4), (46, 4), (36, 22), (35, 16)]).arr()
    c.over((220, 228, 236), refl * 0.3)
    if broken:
        hole = c.mask().poly([(36, 6), (48, 4), (60, 10), (58, 26), (50, 34), (44, 30), (38, 22), (40, 14)]).arr()
        deep = ramp(np.clip(y / 64.0 + 0.2, 0, 1), [(0, (40, 56, 96)), (1, (24, 34, 66))])
        c.over(deep, hole)
        edge = np.clip(dilate(hole, 3) - hole, 0, 1)
        c.over((200, 214, 230), edge * 0.8)
        hole2 = c.mask().poly([(6, 38), (20, 36), (26, 46), (18, 58), (8, 60), (4, 50)]).arr()
        c.over(deep, hole2)
        c.over((200, 214, 230), np.clip(dilate(hole2, 3) - hole2, 0, 1) * 0.8)
        cr = c.mask().line([(26, 46), (29, 52), (30, 60)], 0.5).line([(38, 22), (30, 26), (29, 32)], 0.5).arr()
        c.over((230, 236, 240), cr * 0.8)
    fr = c.mask().rect(0, 0, 64, 3).rect(0, 61, 64, 64).rect(0, 0, 3, 64).rect(61, 0, 64, 64).rect(31, 0, 33, 64).arr()
    c.over((50, 52, 56), fr)
    c.over((96, 100, 106), c.mask().rect(0, 3, 64, 4).rect(3, 0, 4, 64).rect(33, 0, 34, 64).arr() * 0.8)
    return c.result()


@tex(22100, 'skylight_glass')
def skylight_glass():
    return _skylight(R(100), False)


@tex(22101, 'skylight_broken')
def skylight_broken():
    return _skylight(R(100), True)


@tex(22102, 'steel_beam')
def steel_beam():
    """Painted steel of the skylight frame and gable: plates, rivets, rust streaks."""
    w = h = 64
    rng = R(102)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 3, rng), [(0, (70, 74, 80)), (1, (98, 102, 108))])
    rgb[(y % 32 == 0)] *= 0.6
    rgb[(y % 32 == 1)] *= 1.2
    riv = ((x % 8 == 4) & ((y % 32 == 4) | (y % 32 == 28)))
    rgb[riv] = col((140, 144, 150))
    rgb[np.roll(riv, 1, axis=0)] = col((40, 42, 46))
    rust = stretch(fbm(w, h, 8, 2, rng, cy=1), 0.6, 0.9)
    rgb = mix(rgb, col((110, 70, 44)), rust * 0.6)
    return to_u8(rgb)


# =====================================================================================
# Sprites 22110-22129 (alpha)
# =====================================================================================

LEAF_DARK = [(46, 56, 22), (58, 70, 26), (70, 82, 30)]
LEAF_LIGHT = [(98, 112, 40), (124, 136, 50), (150, 156, 66)]
LEAF_DEAD = [(120, 96, 44), (100, 80, 40)]


def _leaf(c, base, ang, length, width, droop, colour, light=None):
    """A curved pointed leaf starting at base, angle from vertical (radians)."""
    bx, by = base
    dx, dy = math.sin(ang), -math.cos(ang)
    pts_l, pts_r, spine = [], [], []
    N = 14
    for i in range(N + 1):
        t = i / N
        px = bx + dx * length * t
        py = by + dy * length * t + droop * length * t * t
        spine.append((px, py))
    for i in range(N + 1):
        t = i / N
        px, py = spine[i]
        if i < N:
            nx, ny = spine[i + 1][0] - px, spine[i + 1][1] - py
        else:
            nx, ny = px - spine[i - 1][0], py - spine[i - 1][1]
        L = math.hypot(nx, ny) or 1
        nx, ny = -ny / L, nx / L
        wv = width * math.sin(math.pi * min(1, t * 1.15)) ** 0.7 if t < 0.98 else 0
        pts_l.append((px + nx * wv, py + ny * wv))
        pts_r.append((px - nx * wv, py - ny * wv))
    c.over(colour, c.mask().poly(pts_l + pts_r[::-1]).arr())
    if light is not None:
        c.over(light, c.mask().poly(pts_l + spine[::-1]).arr() * 0.7)


def _bush(seed, w, h, n, spread, lmin, lmax, wmin, wmax, droop, upright=False):
    rng = R(seed)
    c = Canvas(w, h)
    leaves = []
    for i in range(n):
        ang = rng.normal(0, spread)
        if upright:
            ang *= 0.7
        L = rng.uniform(lmin, lmax) * (1.0 - 0.35 * abs(ang) / 1.6)
        leaves.append((abs(ang) * -1 + rng.uniform(0, 0.4), ang, L))
    leaves.sort(key=lambda t: t[0])
    for depth, ang, L in leaves:
        bx = w / 2 + rng.normal(0, w * 0.08)
        by = h - 2 - rng.uniform(0, h * 0.06)
        front = (depth + 1.6) / 2.0
        if rng.random() < 0.08:
            cc = LEAF_DEAD[rng.integers(0, 2)]
            lc = None
        else:
            k = min(2, max(0, int(front * 3)))
            cc = LEAF_DARK[k]
            lc = LEAF_LIGHT[k]
        _leaf(c, (bx, by), ang, L, rng.uniform(wmin, wmax), droop * (0.6 + abs(ang)), cc, lc)
    return c.result()


@tex(22110, 'plant_bush', kind='sprite')
def plant_bush():
    """Overgrown leafy clump spilling over the planter."""
    return _bush(110, 64, 64, 90, 0.9, 34, 60, 2.8, 4.8, 0.32)


@tex(22111, 'plant_tall', kind='sprite')
def plant_tall():
    """Taller spiky plant (agave/dracaena-like), for the big planters."""
    return _bush(111, 64, 64, 48, 0.6, 34, 62, 1.8, 3.0, 0.3, upright=True)


def _vines(seed, w, h, strands):
    rng = R(seed)
    c = Canvas(w, h)
    for s in range(strands):
        x0 = rng.uniform(3, w - 3)
        L = rng.uniform(h * 0.45, h * 0.98)
        ph = rng.uniform(0, 2 * math.pi)
        amp = rng.uniform(1.0, 2.5)
        pts = []
        steps = int(L / 2)
        for i in range(steps + 1):
            yy = i * 2
            pts.append((x0 + amp * math.sin(yy / 14.0 + ph), yy))
        c.over((50, 54, 30), c.mask().line(pts, 0.9).arr())
        for i in range(2, len(pts), 2):
            px, py = pts[i]
            side = 1 if (i // 2) % 2 == 0 else -1
            a = side * rng.uniform(0.6, 1.4)
            Ll = rng.uniform(3.0, 6.0) * (1.0 - 0.4 * py / h)
            k = rng.integers(0, 3)
            if rng.random() < 0.08:
                cc, lc = LEAF_DEAD[0], None
            else:
                cc, lc = LEAF_DARK[k], LEAF_LIGHT[k]
            _leaf(c, (px, py), math.pi - a, Ll, Ll * 0.42, -0.1, cc, lc)
    return c.result()


@tex(22112, 'vines_long', kind='sprite')
def vines_long():
    return _vines(112, 32, 128, 6)


@tex(22113, 'vines_short', kind='sprite')
def vines_short():
    return _vines(113, 32, 64, 5)


def _scatter(seed, w, h, items):
    rng = R(seed)
    c = Canvas(w, h)
    for kind, count in items:
        for i in range(count):
            cx, cy = rng.uniform(5, w - 5), rng.uniform(5, h - 5)
            a = rng.uniform(0, 2 * math.pi)
            if kind == 'paper':
                r = rng.uniform(2.5, 4.5)
                pts = [(cx + r * rng.uniform(0.6, 1.1) * math.cos(a + k * 2 * math.pi / 7),
                        cy + r * rng.uniform(0.6, 1.1) * math.sin(a + k * 2 * math.pi / 7)) for k in range(7)]
                cc = [(210, 206, 196), (190, 186, 172), (226, 220, 200)][rng.integers(0, 3)]
                c.over((60, 56, 50), shift_mask(c.mask().poly(pts).arr(), 3, 3) * 0.6)
                c.over(cc, c.mask().poly(pts).arr())
                c.over((150, 146, 136), c.mask().line([pts[0], (cx, cy), pts[3]], 0.4).arr())
            elif kind == 'sheet':
                L, W = rng.uniform(4, 6), rng.uniform(3, 4)
                ca, sa = math.cos(a), math.sin(a)
                pts = [(cx + ca * L - sa * W, cy + sa * L + ca * W), (cx - ca * L - sa * W, cy - sa * L + ca * W),
                       (cx - ca * L + sa * W, cy - sa * L - ca * W), (cx + ca * L + sa * W, cy + sa * L - ca * W)]
                c.over((222, 218, 206), c.mask().poly(pts).arr())
                for k in range(3):
                    t = -0.5 + k * 0.4
                    p0 = (cx + ca * L * 0.7 - sa * W * t * 2, cy + sa * L * 0.7 + ca * W * t * 2)
                    p1 = (cx - ca * L * 0.7 - sa * W * t * 2, cy - sa * L * 0.7 + ca * W * t * 2)
                    c.over((120, 120, 130), c.mask().line([p0, p1], 0.35).arr())
            elif kind == 'cup':
                c.over((200, 40, 36), c.mask().ellipse(cx - 2.5, cy - 4, cx + 2.5, cy + 4).arr())
                c.over((236, 232, 224), c.mask().ellipse(cx - 2.5, cy - 4, cx + 2.5, cy - 1).arr())
            elif kind == 'can':
                cc = [(170, 40, 40), (150, 150, 156), (40, 90, 160)][rng.integers(0, 3)]
                ca, sa = math.cos(a), math.sin(a)
                c.over(cc, c.mask().line([(cx - ca * 3, cy - sa * 3), (cx + ca * 3, cy + sa * 3)], 3.2).arr())
                c.over((200, 200, 204), c.mask().circle(cx + ca * 3, cy + sa * 3, 1.4).arr())
            elif kind == 'bottle':
                ca, sa = math.cos(a), math.sin(a)
                c.over((50, 100, 50), c.mask().line([(cx - ca * 4, cy - sa * 4), (cx + ca * 2, cy + sa * 2)], 3.0).arr())
                c.over((50, 100, 50), c.mask().line([(cx + ca * 2, cy + sa * 2), (cx + ca * 5, cy + sa * 5)], 1.4).arr())
                c.over((140, 190, 140), c.mask().line([(cx - ca * 3, cy - sa * 3 - 0.8), (cx + ca * 1, cy + sa * 1 - 0.8)], 0.6).arr())
            elif kind == 'shard':
                r = rng.uniform(1.5, 3.5)
                pts = [(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r * 0.6 * math.cos(a + 2.2), cy + r * 0.6 * math.sin(a + 2.2)),
                       (cx + r * 0.8 * math.cos(a + 4.0), cy + r * 0.8 * math.sin(a + 4.0))]
                c.over((40, 50, 60), c.mask().poly(pts).arr())
                pts2 = [((px - cx) * 0.7 + cx, (py - cy) * 0.7 + cy) for px, py in pts]
                c.over((180, 200, 214), c.mask().poly(pts2).arr())
            elif kind == 'leaf':
                L = rng.uniform(2, 4)
                pts = [(cx + math.cos(a) * L, cy + math.sin(a) * L), (cx + math.cos(a + 1.6) * L * 0.5, cy + math.sin(a + 1.6) * L * 0.5),
                       (cx - math.cos(a) * L, cy - math.sin(a) * L), (cx + math.cos(a - 1.6) * L * 0.5, cy + math.sin(a - 1.6) * L * 0.5)]
                cc = [(150, 110, 44), (120, 86, 36), (164, 136, 64), (96, 74, 38)][rng.integers(0, 4)]
                c.over(cc, c.mask().poly(pts).arr())
    return c.result()


@tex(22114, 'litter_paper', kind='sprite')
def litter_paper():
    return _scatter(114, 32, 32, [('sheet', 2), ('paper', 3), ('cup', 1)])


@tex(22115, 'litter_cans', kind='sprite')
def litter_cans():
    return _scatter(115, 32, 32, [('can', 3), ('bottle', 1), ('paper', 2)])


@tex(22116, 'glass_shards', kind='sprite')
def glass_shards():
    return _scatter(116, 32, 32, [('shard', 16)])


@tex(22117, 'dead_leaves', kind='sprite')
def dead_leaves():
    return _scatter(117, 32, 32, [('leaf', 22)])


@tex(22118, 'puddle', kind='sprite')
def puddle():
    """Dark water puddle under the broken skylight (floor sprite, best translucent)."""
    w, h = 64, 32
    rng = R(118)
    c = Canvas(w, h)
    pts = []
    for k in range(18):
        a = k * 2 * math.pi / 18
        r = 1.0 + 0.25 * math.sin(a * 3 + 1) + rng.uniform(-0.08, 0.08)
        pts.append((32 + 28 * r * math.cos(a), 16 + 13 * r * math.sin(a)))
    m = c.mask().poly(pts).arr()
    y, x = yy_xx(w, h)
    water = ramp(fbm(w, h, 4, 2, rng), [(0, (38, 46, 56)), (1, (70, 82, 96))])
    c.over(water, m)
    rim = np.clip(m - shift_mask(m, 0, 6), 0, 1)
    c.over((120, 134, 150), rim * 0.6)
    c.over((170, 184, 200), c.mask().ellipse(18, 9, 34, 12).arr() * m * 0.5)
    return c.result()


@tex(22120, 'aframe_sign', kind='sprite')
def aframe_sign():
    """Toppled sandwich board with a cartoon mascot poster (BIG BITE's grinning hot dog)."""
    w = h = 64
    rng = R(120)
    c = Canvas(w, h)
    ang = math.radians(-24)
    cx, cy = 32, 36

    def rot(px, py):
        px, py = px - cx, py - cy
        return (cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang))

    leg = c.mask().line([rot(12, 54), rot(4, 62)], 2.0).line([rot(52, 54), rot(60, 62)], 2.0).arr()
    c.over((40, 34, 28), leg)
    board = c.mask().poly([rot(10, 10), rot(54, 10), rot(54, 58), rot(10, 58)]).arr()
    c.over((60, 48, 36), board)
    inner = c.mask().poly([rot(13, 13), rot(51, 13), rot(51, 55), rot(13, 55)]).arr()
    c.over((222, 196, 120), inner)
    # mascot: a round bun face with a sausage grin and a cap
    face = c.mask().ellipse(*rot(20, 20), *rot(20, 20)).arr()  # placeholder, replaced below
    fm = c.mask()
    pts = [rot(32 + 11 * math.cos(t * 2 * math.pi / 24), 33 + 10 * math.sin(t * 2 * math.pi / 24)) for t in range(24)]
    fm.poly(pts)
    c.over((214, 150, 80), fm.arr())
    cap = c.mask().poly([rot(21, 27), rot(43, 27), rot(40, 19), rot(24, 19)]).poly([rot(40, 26), rot(50, 27), rot(50, 29), rot(40, 29)]).arr()
    c.over((190, 40, 34), cap)
    for ex in (27, 37):
        c.over((250, 250, 246), c.mask().poly([rot(ex - 2.5, 30), rot(ex + 2.5, 30), rot(ex + 2.5, 35), rot(ex - 2.5, 35)]).arr())
        c.over((20, 20, 20), c.mask().poly([rot(ex - 1, 31.5), rot(ex + 1.2, 31.5), rot(ex + 1.2, 34.5), rot(ex - 1, 34.5)]).arr())
    grin = c.mask().poly([rot(25, 37), rot(39, 37), rot(36, 42), rot(28, 42)]).arr()
    c.over((150, 50, 40), grin)
    c.over((246, 240, 230), c.mask().poly([rot(26, 37), rot(38, 37), rot(37, 38.5), rot(27, 38.5)]).arr())
    _ = face
    # text strip
    c.over((176, 32, 28), c.mask().poly([rot(13, 46), rot(51, 46), rot(51, 54), rot(13, 54)]).arr())
    grime = stretch(fbm(w * 4, h * 4, 4, 3, rng), 0.55, 0.85)
    c.mul(1 - 0.35 * grime)
    return c.result()


@tex(22121, 'shopping_cart', kind='sprite')
def shopping_cart():
    """Abandoned shopping cart, side view."""
    w = h = 64
    c = Canvas(w, h)
    metal = (150, 152, 156)
    dark = (70, 72, 76)
    basket = [(8, 18), (54, 18), (48, 44), (14, 44)]
    m = c.mask()
    for i in range(1, 7):
        t = i / 7
        m.line([(8 + 46 * t, 18), (14 + 34 * t, 44)], 1.0)
    for j in range(1, 4):
        t = j / 4
        m.line([(8 + 6 * t, 18 + 26 * t), (54 - 6 * t, 18 + 26 * t)], 1.0)
    c.over(metal, m.arr())
    c.over(metal, c.mask().line(basket + [basket[0]], 1.4).arr())
    c.over(dark, c.mask().line([(14, 44), (12, 54), (50, 54), (48, 44)], 1.6).arr())
    c.over(dark, c.mask().line([(54, 18), (60, 12)], 1.6).arr())
    c.over((170, 40, 36), c.mask().line([(58, 13), (62, 9)], 2.2).arr())
    for wx in (15, 47):
        c.over((30, 30, 30), c.mask().circle(wx, 58, 3.5).arr())
        c.over((120, 120, 120), c.mask().circle(wx, 58, 1.2).arr())
    return c.result()


@tex(22122, 'mannequin', kind='sprite')
def mannequin():
    """Faceless shop mannequin in a faded top; one arm missing."""
    w, h = 32, 128
    c = Canvas(w, h)
    skin = (196, 178, 150)
    skin_d = (150, 132, 108)
    c.over(skin_d, c.mask().rect(15, 112, 17, 124).arr())
    c.over((70, 66, 60), c.mask().ellipse(8, 122, 24, 127).arr())
    # legs
    c.over(skin_d, c.mask().poly([(11, 68), (16, 68), (15.5, 114), (12.5, 114)]).arr())
    c.over(skin, c.mask().poly([(16, 68), (21, 68), (19.5, 114), (16.5, 114)]).arr())
    # skirt / shorts
    c.over((60, 70, 110), c.mask().poly([(10, 58), (22, 58), (23, 74), (9, 74)]).arr())
    # torso with a faded red top
    c.over((150, 60, 60), c.mask().poly([(9, 24), (23, 24), (21, 44), (22, 60), (10, 60), (11, 44)]).arr())
    c.over((120, 44, 46), c.mask().poly([(9, 24), (14, 24), (13, 60), (10, 60), (11, 44)]).arr() * 0.6)
    # right arm (left one missing: a stub)
    c.over(skin, c.mask().poly([(22, 25), (25, 27), (25, 56), (23, 58), (22, 40)]).arr())
    c.over(skin_d, c.mask().ellipse(6.5, 24, 10.5, 30).arr())
    # neck and head (faceless egg)
    c.over(skin, c.mask().rect(14, 16, 18, 25).arr())
    c.over(skin, c.mask().ellipse(10.5, 2, 21.5, 18).arr())
    c.over(skin_d, c.mask().ellipse(10.5, 8, 14, 18).arr() * 0.6)
    c.over((230, 216, 190), c.mask().ellipse(16, 4, 19.5, 9).arr() * 0.6)
    return c.result()


# =====================================================================================
# Garage 22130-22139
# =====================================================================================

def _garage_floor(rng, line):
    w = h = 64
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng)
    rgb = ramp(n, [(0, (82, 80, 76)), (1, (116, 112, 106))])
    pores = speckle(w, h, 0.08, rng)
    rgb[pores] *= 0.8
    oil = stretch(fbm(w, h, 3, 3, rng), 0.6, 0.78)
    rgb = mix(rgb, col((34, 32, 34)), oil * 0.75)
    tire = (np.abs(((x + 0.15 * y) % 32) - 10) < 2.5)
    rgb[tire] *= 0.9
    if line:
        band = (x >= 26) & (x < 34)
        worn = fbm(w, h, 8, 2, rng) > 0.38
        rgb[band & worn] = mix(rgb[band & worn], col((214, 190, 70)), 0.85)
    return to_u8(rgb)


@tex(22130, 'garage_floor')
def garage_floor():
    return _garage_floor(R(130), False)


@tex(22131, 'garage_floor_line')
def garage_floor_line():
    return _garage_floor(R(130), True)


@tex(22132, 'garage_wall_p1', kind='sign')
def garage_wall_p1():
    """Garage concrete wall with the level band: P1 and an arrow to the mall."""
    w, h = 128, 64
    rng = R(132)
    y, x = yy_xx(w, h)
    base = ramp(fbm(w, h, 8, 4, rng), [(0, (96, 94, 90)), (1, (128, 124, 118))])
    base[(y % 32 == 0)] *= 0.8
    c = Canvas(w, h, bg=base)
    c.over((40, 80, 150), c.mask().rect(0, 16, 128, 48).arr())
    draw_text(c, 'P1', 8, 19, 3.6, 3.7, (236, 236, 230), width=1.1)
    draw_text(c, 'MALL >', 54, 26, 1.75, 2.1, (236, 236, 230), width=1.1)
    c.over((214, 190, 70), c.mask().rect(0, 50, 128, 53).arr())
    stain = stretch(fbm(w * 4, h * 4, 6, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.45 * stain)
    return c.result()


@tex(22133, 'garage_pillar')
def garage_pillar():
    """Concrete with a yellow/black hazard band at the bottom (tiles horizontally)."""
    w = h = 64
    rng = R(133)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 4, rng), [(0, (98, 96, 92)), (1, (132, 128, 122))])
    band = y >= 44
    stripe = ((x + y) // 8) % 2 == 0
    rgb[band & stripe] = col((206, 176, 50))
    rgb[band & ~stripe] = col((34, 32, 30))
    rgb[y == 44] *= 0.6
    chip = stretch(fbm(w, h, 8, 3, rng), 0.6, 0.8)
    rgb = mix(rgb, col((110, 106, 100)), chip * band * 0.9)
    return to_u8(rgb)


# =====================================================================================
# Map pieces 22064, 22081, 22140-22149: bigger wall pictures for the map (phase 2)
# =====================================================================================

def _storefront(c, rng, x0, y0, x1, y1, lit, mullions=(), door=None):
    """Shop window of any size drawn on canvas c (final-pixel coordinates): a shop behind glass,
    shelves with goods (warm and stocked, or dark with papered glass), mullions at the given x."""
    w, h = x1 - x0, y1 - y0
    stops = [(0, (186, 140, 76)), (0.5, (134, 90, 46)), (1, (66, 44, 28))] if lit else \
        [(0, (56, 60, 64)), (1, (22, 24, 28))]
    t = np.clip(np.linspace(0, 1, h)[:, None] * np.ones((1, w)) + fbm(w, h, 4, 2, rng) * 0.25, 0, 1)
    inside = ramp(t, stops)
    full = np.zeros((c.h, c.w, 3))
    full[y0:y1, x0:x1] = inside
    m = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(full, m)
    sy = y0 + 12
    while sy < y1 - 4:
        c.over((44, 30, 22) if lit else (16, 16, 18), c.mask().rect(x0 + 2, sy, x1 - 2, sy + 2).arr())
        xx = x0 + 3
        while xx < x1 - 4:
            bw = int(rng.integers(3, 7))
            bh = int(rng.integers(4, 9))
            if rng.random() < (0.8 if lit else 0.2):
                tint = [(150, 70, 50), (70, 90, 120), (170, 150, 90), (90, 110, 80), (150, 140, 128),
                        (120, 60, 110)][rng.integers(0, 6)]
                k = 0.95 if lit else 0.35
                c.over(tuple(int(v * k) for v in tint), c.mask().rect(xx, sy - bh, min(x1 - 3, xx + bw), sy).arr())
            xx += bw + int(rng.integers(0, 3))
        sy += 14
    if door is not None:
        dx0, dx1 = door
        floor_t = np.clip((np.arange(c.h)[:, None] - (y1 - 18)) / 18.0, 0, 1) * np.ones((1, c.w))
        dm = c.mask().rect(dx0, y0, dx1, y1).arr()
        drgb = ramp(1 - floor_t, [(0, (90, 80, 70)), (1, (150, 116, 70) if lit else (34, 36, 40))])
        c.over(drgb, dm * 0.85)
        c.over((40, 36, 32), c.mask().rect(dx0 + 2, y0 + (y1 - y0) // 2, dx1 - 2, y0 + (y1 - y0) // 2 + 1).arr())
    if lit:
        yy, xx = yy_xx(c.w, c.h)
        g = np.exp(-((xx - (x0 + x1) / 2) ** 2) / (w * w * 0.12) - ((yy - y0) ** 2) / (h * h * 0.08))
        c.mul(1 + 0.5 * g, m)
    else:
        paper = ramp(fbm(c.w, c.h, 6, 3, rng), [(0, (118, 92, 60)), (1, (150, 120, 82))])
        pm = c.mask()
        k = 0
        edges = [x0] + list(mullions) + [x1]
        for a, b in zip(edges[:-1], edges[1:]):
            if k % 3 != 1:
                top = y0 + (y1 - y0) * (0.35 + 0.1 * rng.random())
                pm.poly([(a + 2, top), (b - 2, top - 2), (b - 2, y1 - 2), (a + 2, y1 - 2)])
            k += 1
        c.over(paper, pm.arr())
    refl = c.mask()
    for rx in range(x0 + 6, x1 - 10, 26):
        refl.poly([(rx, y0 + 2), (rx + 6, y0 + 2), (rx - 8, y0 + 26), (rx - 8, y0 + 18)])
    c.over((210, 216, 224), refl.arr() * m * (0.14 if lit else 0.2))
    fr = c.mask().rect(x0, y0, x1, y0 + 2).rect(x0, y1 - 2, x1, y1)
    for mx in mullions:
        fr.rect(mx - 1, y0, mx + 2, y1)
    c.over((58, 52, 46), fr.arr())


def _pillar_strip(c, rng, x0, x1, y0=0, y1=None):
    """Clad column from x0 to x1 (final pixels), full height."""
    y1 = c.h if y1 is None else y1
    w, h = x1 - x0, y1 - y0
    n = fbm(max(w, 4), h, 2, 4, rng, cy=4)[:, :w]
    rgb = ramp(n, [(0, (104, 100, 96)), (1, (142, 138, 132))])
    rgb[:, 0] *= 0.55
    rgb[:, 1] *= 1.15
    rgb[:, -2:] *= 0.75
    rgb[::32] *= 0.7
    full = np.zeros((c.h, c.w, 3))
    full[y0:y1, x0:x1] = rgb
    c.over(full, c.mask().rect(x0, y0, x1, y1).arr())


def _facade(seed, front, sign=None, sign_col=(220, 60, 50), soffit=True, lit_sign=True):
    """One shop bay, 128x128 (10 Build units per texel = 1280 x 1280: the ground floor below a
    gallery, or an upper-floor shop): columns at both edges, the slab's shadowed underside with a
    tube light (soffit=True) or plaster (upper floor), a sign band and the shop front:
    front = 'lit', 'dark' (papered glass) or 'shutter'."""
    w = h = 128
    rng = R(seed)
    y, x = yy_xx(w, h)
    c = Canvas(w, h)
    if soffit:
        t = np.clip(y / 22.0, 0, 1)
        top = ramp(t, [(0, (34, 32, 32)), (1, (66, 62, 58))]) * (0.9 + 0.2 * fbm(w, h, 8, 2, rng))[..., None]
        c.put_rgb(top)
        c.over((236, 236, 214), c.mask().rect(34, 9, 94, 12).arr())
        c.over((200, 200, 180), c.mask().rect(30, 7, 98, 14).arr() * 0.25)
        c.over((24, 22, 22), c.mask().rect(0, 0, 128, 2).arr())
    else:
        pl = ramp(fbm(w, h, 4, 4, rng), [(0, (126, 118, 106)), (1, (152, 144, 130))])
        c.put_rgb(pl)
        c.over((90, 84, 76), c.mask().rect(0, 20, 128, 22).arr())
    # sign band
    c.over((48, 44, 42), c.mask().rect(0, 22, 128, 38).arr())
    c.over((86, 80, 72), c.mask().rect(0, 22, 128, 23).rect(0, 37, 128, 38).arr())
    if sign:
        box = c.mask().rect(24, 24, 104, 36).arr()
        c.over((26, 24, 26), box)
        colr = sign_col if lit_sign else tuple(int(v * 0.45) for v in sign_col)
        draw_text(c, sign, 64, 26.5, 1.05, 1.0, colr, width=1.15, align='center',
                  shadow=(10, 8, 8) if lit_sign else None)
    # shop front
    fx0, fx1, fy0, fy1 = 12, 116, 40, 120
    c.over((60, 56, 52), c.mask().rect(fx0 - 2, fy0 - 2, fx1 + 2, fy1).arr())
    if front == 'shutter':
        ly = (y - fy0) % 6
        prof = np.array([1.2, 1.1, 1.02, 0.96, 0.88, 0.6])[np.clip(ly, 0, 5)]
        sh = ramp(fbm(w, h, 4, 3, rng), [(0, (112, 112, 110)), (1, (146, 146, 142))]) * prof[..., None]
        rust = stretch(fbm(w, h, 4, 4, rng), 0.6, 0.85)
        sh = mix(sh, col((112, 74, 48)) * prof[..., None], rust * 0.75)
        c.over(sh, c.mask().rect(fx0, fy0, fx1, fy1).arr())
        c.over((40, 40, 40), c.mask().rect(fx0, fy1 - 3, fx1, fy1).arr())
        c.over((70, 70, 72), c.mask().rect(58, fy1 - 6, 70, fy1 - 4).arr())
    else:
        _storefront(c, rng, fx0, fy0, fx1, fy1, front == 'lit', mullions=(38, 90), door=(52, 76))
    # plinth and columns
    c.over((70, 66, 62), c.mask().rect(0, 120, 128, 128).arr())
    c.over((96, 92, 86), c.mask().rect(0, 120, 128, 121).arr())
    _pillar_strip(c, rng, 0, 10, 2 if soffit else 0)
    _pillar_strip(c, rng, 118, 128, 2 if soffit else 0)
    grime = stretch(fbm(w * 4, h * 4, 6, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.3 * grime)
    return c.result()


@tex(22140, 'facade_spincity')
def facade_spincity():
    return _facade(140, 'lit', 'SPIN CITY', (230, 70, 60))


@tex(22141, 'facade_pharmacy')
def facade_pharmacy():
    return _facade(141, 'shutter', 'PHARMACY', (80, 200, 110), lit_sign=False)


@tex(22142, 'facade_dark')
def facade_dark():
    return _facade(142, 'dark', 'OPTICS', (90, 150, 230), lit_sign=False)


@tex(22143, 'facade_foodcourt')
def facade_foodcourt():
    return _facade(143, 'shutter', 'FOOD COURT', (240, 190, 70))


@tex(22144, 'facade_l2_brandts')
def facade_l2_brandts():
    return _facade(144, 'lit', "BRANDT'S", (236, 226, 200), soffit=False)


@tex(22145, 'facade_l2_shutter')
def facade_l2_shutter():
    return _facade(145, 'shutter', None, soffit=False)


@tex(22146, 'facade_l2_dark')
def facade_l2_dark():
    return _facade(146, 'dark', 'ZAP ZONE', (200, 90, 230), soffit=False, lit_sign=False)


@tex(22147, 'facade_lit_plain')
def facade_lit_plain():
    return _facade(147, 'lit', None)


@tex(22081, 'railing_tall', kind='mask')
def railing_tall():
    """The railing (22080) at the bottom of a 64x128 transparent tile: as a masked wall with one
    vertical repeat over the gallery's full opening, the rail stands on the gallery floor."""
    r = railing()
    out = np.zeros((128, 64, 4), np.uint8)
    small = np.asarray(Image.fromarray(r, 'RGBA').resize((64, 48), Image.NEAREST))
    out[128 - 48:, :] = small
    out[127, :, 3] = 0
    return out


@tex(22064, 'kiosk_front')
def kiosk_front():
    """Front of the BIG BITE kiosk, 128x128: metal top trim, the serving window with the menu
    board, the counter top and the laminate counter front."""
    w = h = 128
    rng = R(64)
    y, x = yy_xx(w, h)
    c = Canvas(w, h)
    wood = kiosk_wood()[..., :3].astype(float)
    planks = np.tile(wood[4:56], (2, 2, 1))[:52, :128]
    full = np.zeros((h, w, 3))
    full[76:128] = planks
    c.put_rgb((70, 64, 58))
    c.over(full, c.mask().rect(0, 76, 128, 128).arr())
    inside = ramp(np.clip((y - 12) / 60.0, 0, 1) + fbm(w, h, 4, 2, rng) * 0.2,
                  [(0, (92, 80, 64)), (1, (40, 34, 30))])
    c.over(inside, c.mask().rect(6, 12, 122, 70).arr())
    menu = kiosk_menu()
    mfull = np.zeros((h, w, 3))
    mfull[18:50, 32:96] = menu[..., :3]
    c.over(mfull, c.mask().rect(32, 18, 96, 50).arr())
    c.over((150, 146, 138), c.mask().rect(0, 68, 128, 74).arr())
    c.over((190, 186, 176), c.mask().rect(0, 68, 128, 69).arr())
    c.over((70, 66, 62), c.mask().rect(0, 74, 128, 76).arr())
    c.over((110, 104, 96), c.mask().rect(0, 0, 128, 12).arr())
    c.over((60, 56, 52), c.mask().rect(0, 11, 128, 12).arr())
    for px in (0, 122):
        c.over((96, 92, 88), c.mask().rect(px, 12, px + 6, 68).arr())
    c.over((200, 210, 220), c.mask().poly([(14, 14), (22, 14), (8, 40), (8, 30)]).arr() * 0.15)
    grime = stretch(fbm(w * 4, h * 4, 6, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.3 * grime)
    return c.result()


# =====================================================================================
# Stacked floors 22082, 22150-22159: the arcade under a gallery deck (phase 2, kit v3)
# =====================================================================================

def _facade_upper(seed, front, sign=None, sign_col=(220, 60, 50), lit_sign=True):
    """Upper-floor shop bay, 128 wide x 104 high (10 units per texel): from the gallery ceiling down to
    the deck.  Plaster, sign band, shop front from row 30 (deck - 11520) to row 96 (deck - 1024), plinth."""
    w, h = 128, 104
    rng = R(seed)
    c = Canvas(w, h)
    c.put_rgb(ramp(fbm(w, h, 4, 4, rng), [(0, (126, 118, 106)), (1, (152, 144, 130))]))
    c.over((90, 84, 76), c.mask().rect(0, 10, 128, 12).arr())
    c.over((48, 44, 42), c.mask().rect(0, 12, 128, 28).arr())
    c.over((86, 80, 72), c.mask().rect(0, 12, 128, 13).rect(0, 27, 128, 28).arr())
    if sign:
        c.over((26, 24, 26), c.mask().rect(24, 14, 104, 26).arr())
        colr = sign_col if lit_sign else tuple(int(v * 0.45) for v in sign_col)
        draw_text(c, sign, 64, 16.5, 1.05, 1.0, colr, width=1.15, align='center',
                  shadow=(10, 8, 8) if lit_sign else None)
    fx0, fx1, fy0, fy1 = 12, 116, 30, 96
    c.over((60, 56, 52), c.mask().rect(fx0 - 2, fy0 - 2, fx1 + 2, fy1).arr())
    if front == 'shutter':
        y, x = yy_xx(w, h)
        ly = (y - fy0) % 6
        prof = np.array([1.2, 1.1, 1.02, 0.96, 0.88, 0.6])[np.clip(ly, 0, 5)]
        sh = ramp(fbm(w, h, 4, 3, rng), [(0, (112, 112, 110)), (1, (146, 146, 142))]) * prof[..., None]
        rust = stretch(fbm(w, h, 4, 4, rng), 0.6, 0.85)
        sh = mix(sh, col((112, 74, 48)) * prof[..., None], rust * 0.75)
        c.over(sh, c.mask().rect(fx0, fy0, fx1, fy1).arr())
        c.over((40, 40, 40), c.mask().rect(fx0, fy1 - 3, fx1, fy1).arr())
    else:
        _storefront(c, rng, fx0, fy0, fx1, fy1, front == 'lit', mullions=(38, 90), door=(52, 76))
    c.over((70, 66, 62), c.mask().rect(0, 96, 128, 104).arr())
    c.over((96, 92, 86), c.mask().rect(0, 96, 128, 97).arr())
    _pillar_strip(c, rng, 0, 10)
    _pillar_strip(c, rng, 118, 128)
    grime = stretch(fbm(w * 4, h * 4, 6, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.3 * grime)
    return c.result()


def _two_storey(seed, ground, upper):
    """One bay of an arcade back wall, 128x256 = 1280 x 2560 units = floor 0 up to the gallery ceiling
    (-40960): the upper shop front (rows 0-104, down to the deck at -24576), the slab edge behind the
    deck (rows 104-128) and the ground-floor shop front under the gallery (rows 128-256).
    ground / upper: (front, sign, sign colour, lit sign)."""
    up = _facade_upper(seed + 1, upper[0], upper[1], upper[2], upper[3])
    gr = _facade(seed, ground[0], ground[1], ground[2], soffit=True, lit_sign=ground[3])
    rng = R(seed + 2)
    slab = Canvas(128, 24)
    slab.put_rgb(ramp(fbm(128, 24, 8, 3, rng), [(0, (96, 92, 86)), (1, (124, 118, 110))]))
    slab.over((52, 48, 46), slab.mask().rect(0, 0, 128, 2).arr())
    slab.over((70, 66, 62), slab.mask().rect(0, 20, 128, 24).arr())
    return np.concatenate([up, slab.result(), gr], axis=0)


TWO_STOREY = [  # tile, name, ground (front, sign, colour, lit), upper (front, sign, colour, lit)
    (22150, 'bays_pharmacy', ('shutter', 'PHARMACY', (80, 200, 110), False), ('shutter', None, None, True)),
    (22151, 'bays_optics_upper_lit', ('dark', 'OPTICS', (90, 150, 230), False), ('lit', None, None, True)),
    (22152, 'bays_spincity', ('lit', 'SPIN CITY', (230, 70, 60), True), ('shutter', None, None, True)),
    (22153, 'bays_zapzone', ('shutter', None, None, True), ('dark', 'ZAP ZONE', (200, 90, 230), True)),
    (22154, 'bays_brandts', ('dark', None, None, True), ('lit', "BRANDT'S", (236, 226, 200), True)),
    (22155, 'bays_ammodepot', ('lit', 'AMMO DEPOT', (240, 180, 60), True), ('shutter', None, None, True)),
    (22156, 'bays_foodcourt', ('shutter', 'FOOD COURT', (240, 190, 70), True), ('lit', None, None, True)),
    (22157, 'bays_lit_dark', ('lit', None, None, True), ('dark', None, None, True)),
    (22158, 'bays_candy', ('lit', 'SUGAR RUSH', (245, 120, 190), True), ('shutter', None, None, True)),
    (22159, 'bays_foodcourt_up', ('shutter', None, None, True), ('lit', 'FOOD COURT', (240, 190, 70), True)),
    (22160, 'bays_tech', ('lit', 'BYTE SHACK', (90, 220, 235), True), ('dark', None, None, True)),
    (22161, 'bays_petshop', ('shutter', None, None, True), ('lit', 'PET PANIC', (130, 225, 95), True)),
    (22162, 'bays_arcade', ('lit', 'GAME OVER', (250, 220, 70), True), ('dark', None, None, True)),
    (22163, 'bays_cinema_up', ('shutter', None, None, True), ('lit', 'STARLIGHT 6', (250, 90, 80), True)),
    (22164, 'bays_video_up', ('shutter', None, None, True), ('lit', 'VIDEO VAULT', (90, 140, 250), True)),
    (22165, 'bays_lit_lit', ('lit', None, None, True), ('lit', None, None, True)),
]


def _make_two_storey(seed, ground, upper):
    return lambda: _two_storey(seed, ground, upper)


for _i, (_tile, _name, _g, _u) in enumerate(TWO_STOREY):
    tex(_tile, _name)(_make_two_storey(150 + 7 * _i, _g, _u))


@tex(22082, 'gallery_edge', kind='mask')
def gallery_edge():
    """Edge of a gallery deck as one wall sprite, 64x128 (8 units per texel at xrepeat 32): the railing
    (rows 48-96, 6144 high) standing on the slab's fascia (rows 96-128, 4096 high), transparent above."""
    out = np.zeros((128, 64, 4), np.uint8)
    out[48:96] = np.asarray(Image.fromarray(railing(), 'RGBA').resize((64, 48), Image.NEAREST))
    fas = gallery_fascia()
    fas = np.concatenate([fas[..., :3], np.full((64, 64, 1), 255, np.uint8)], axis=2) if fas.shape[2] == 3 else fas
    out[96:128] = np.asarray(Image.fromarray(fas, 'RGBA').resize((64, 32), Image.BILINEAR))
    out[96:128, :, 3] = 255
    return out


NCOL = {t[0]: 24 for t in TWO_STOREY}

# more tiles, drawn in their own modules with the same @tex decorator (they may add to NCOL)
for _mod in ('tex_outdoor', 'tex_shops', 'tex_video', 'tex_exterior', 'tex_court', 'tex_records', 'tex_toys', 'tex_kitchen', 'tex_garage', 'tex_roof', 'tex_baynums', 'tex_extras', 'tex_vehicles'):
    if os.path.exists(os.path.join(HERE, _mod + '.py')):
        __import__(_mod)


# =====================================================================================

def tex_options():
    """textures.json: per tile its group ("grp": surf / sign / sprite, which picks the grade) and optional
    "grade": false (leave the drawing as it is) or a dict of overrides for texlib.grade() (lstd, sat, grain, fine,
    soften, sigma, ...), and "dither": false to quantise without dithering (low-contrast sprites, where the
    dither pattern would be most of the detail)."""
    import json
    p = os.path.normpath(os.path.join(HERE, '..', 'textures.json'))
    return {int(k): v for k, v in json.load(open(p)).items()} if os.path.exists(p) else {}


def build(only=None):
    os.makedirs(OUT, exist_ok=True)
    made = []
    opts = tex_options()
    for tile, name, kind, f in TEXTURES:
        if only and str(tile) not in only and name not in only:
            continue
        rgba = f()
        o = opts.get(tile, {})
        g = o.get('grade', True)
        if g is not False:
            rgba = T.grade(rgba, o.get('grp', 'surf'), kind, tile, **(g if isinstance(g, dict) else {}))
        q = finish(rgba, NCOL.get(tile, 16), dither=o.get('dither', True))
        fn = os.path.join(OUT, f'{tile}_{name}.png')
        Image.fromarray(q, 'RGBA').save(fn, optimize=True)
        made.append((tile, name, kind, fn))
    return made


def contact_sheet(made, path, zoom=2):
    from PIL import ImageDraw
    cell_w, cell_h = 288, 300
    cols = 6
    rows = (len(made) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cell_w, rows * cell_h), (28, 28, 30))
    d = ImageDraw.Draw(sheet)
    for i, (tile, name, kind, fn) in enumerate(made):
        im = Image.open(fn).convert('RGBA')
        w, h = im.size
        if kind == 'wall':
            big = Image.new('RGBA', (w * 2, h * 2))
            for yy in range(2):
                for xx in range(2):
                    big.paste(im, (xx * w, yy * h))
            im = big
        elif kind == 'mask':
            big = Image.new('RGBA', (w * 2, h))
            big.paste(im, (0, 0))
            big.paste(im, (w, 0))
            im = big
        w, h = im.size
        s = min(268 / w, 262 / h)
        s = max(1, int(s)) if s >= 1 else s
        im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.NEAREST)
        bg = Image.new('RGBA', im.size, (60, 64, 70, 255))
        chk = Image.new('RGBA', im.size, (90, 94, 100, 255))
        mask = Image.new('L', im.size, 0)
        md = ImageDraw.Draw(mask)
        for yy in range(0, im.size[1], 8):
            for xx in range(0, im.size[0], 8):
                if (xx // 8 + yy // 8) % 2:
                    md.rectangle([xx, yy, xx + 7, yy + 7], fill=255)
        bg.paste(chk, (0, 0), mask)
        bg.alpha_composite(im)
        x0 = (i % cols) * cell_w + (cell_w - im.size[0]) // 2
        y0 = (i // cols) * cell_h + 4
        sheet.paste(bg.convert('RGB'), (x0, y0))
        d.text(((i % cols) * cell_w + 6, (i // cols) * cell_h + cell_h - 24), f'{tile} {name}', fill=(240, 220, 120))
        d.text(((i % cols) * cell_w + 6, (i // cols) * cell_h + cell_h - 12),
               f'{Image.open(fn).size[0]}x{Image.open(fn).size[1]} {kind}', fill=(160, 160, 160))
    sheet.save(path)


if __name__ == '__main__':
    only = sys.argv[1:] or None
    made = build(only)
    if not only:
        contact_sheet(made, os.path.normpath(os.path.join(HERE, '..', 'contact_sheet.png')))
    print(f'{len(made)} textures -> {OUT}')
