# Overhaul round 3 remakes (brief 1.3, "no illustrations"): the arcade, pet shop, BYTE SHACK, SPIN CITY, SUGAR RUSH,
# IRON PUMP and atrium textures a review found reading as clip-art, redrawn as weathered real objects (lettering,
# materials, no mascots, faces or icons), plus the new tiles that go with them.  Original art for this project.
#   python make_textures.py 22330 22340 ...      (build only these tiles)
import math

import numpy as np

import pixfont
from make_textures import tex, R, NCOL
from texlib import *  # noqa: F401,F403
from tex_shops import (rect, circ, ell, poly, line, rrect, rr_mask, vgrad, blur, glow, relief, ptext, ptw, hand_text,
                       text_px, _ink, _fascia, _cap_strip, _soft, _box_letters, hard_alpha)


# =====================================================================================
# helpers: grids, materials and wear
# =====================================================================================

def YX(c):
    """Row and column of every canvas pixel, in final pixels."""
    return np.mgrid[0:c.H, 0:c.W] / c.ss


def up(a, c):
    """A final-resolution (h, w) array at canvas resolution."""
    return np.repeat(np.repeat(a, c.ss, 0), c.ss, 1)


def nz(c, cells, octaves, rng, cy=None, pers=0.5):
    return fbm(c.W, c.H, cells, octaves, rng, pers=pers, cy=cy)


def tint(c, t, colour, m=None):
    """Multiply the canvas toward the factor colour (0..1 per channel) by amount t (canvas array)."""
    t = np.clip(t if m is None else t * m, 0, 1)[..., None]
    c.rgb = c.rgb * ((1 - t) + t * col(colour)[None, None, :])


def wash(c, t, colour, m=None):
    """Mix the canvas toward a flat colour by amount t (sun fade, dust, paint film)."""
    t = np.clip(t if m is None else t * m, 0, 1)[..., None]
    c.rgb = c.rgb * (1 - t) + col(colour)[None, None, :] * t


def desat(c, k, m=None):
    Yv = (0.299 * c.rgb[..., 0] + 0.587 * c.rgb[..., 1] + 0.114 * c.rgb[..., 2])[..., None]
    t = np.clip(k if m is None else k * m, 0, 1)
    t = t[..., None] if np.ndim(t) == 2 else t
    c.rgb = c.rgb * (1 - t) + Yv * t


def streaks(c, rng, k=0.3, cells=40, lo=0.45, hi=0.9, colour=(0.6, 0.57, 0.52), top=None, m=None):
    """Rain-run streaks: long vertical blotches; top (final px) makes them start strong there and thin out down."""
    run = stretch(nz(c, cells, 3, rng, cy=2), lo, hi)
    if top is not None:
        Y, _ = YX(c)
        run = run * np.clip(1.2 - (Y - top) / max(1, c.h - top), 0.2, 1)
    tint(c, run * k, colour, m)


def stains(c, rng, k=0.35, cells=3, bloom=(176, 150, 116), tide=(118, 92, 66), lo=0.55, m=None):
    """Water stains: a pale bloom with darker tide lines at its edges."""
    st = nz(c, cells, 4, rng)
    b = stretch(st, lo, lo + 0.15)
    t = np.clip(1 - np.abs(st - lo - 0.01) * 40, 0, 1) + 0.6 * np.clip(1 - np.abs(st - lo - 0.09) * 50, 0, 1)
    mm = 1 if m is None else m
    c.over(bloom, b * k * mm)
    c.over(tide, np.clip(t, 0, 1) * k * 1.1 * mm)


def rust_runs(c, rng, pts, length=10, k=0.55, width=0.9, colour=(126, 72, 40), m=None):
    """Rust bleeding down from points (bolt holes, studs)."""
    Y, X = YX(c)
    r = np.zeros((c.H, c.W))
    for (sx, sy) in pts:
        L = length * rng.uniform(0.6, 1.25)
        drift = rng.uniform(-0.6, 0.6)
        t = np.clip((Y - sy) / L, 0, 1)
        r += np.exp(-((X - sx - drift * t * L * 0.15) / (width * (1 + 0.6 * t))) ** 2) * (1 - t) * (Y > sy - 0.6)
        r += 0.8 * np.exp(-(((X - sx) ** 2 + (Y - sy) ** 2) / (width * 2.2) ** 2))
    r = np.clip(r, 0, 1) * (0.55 + 0.45 * nz(c, 10, 2, rng, cy=30))
    c.over(colour, r * k * (1 if m is None else m))


def ragged(c, m, rng, r=3, amp=0.7, cells=None):
    """The mask m with a torn, irregular edge."""
    cells = cells or max(8, c.w // 2)
    n = nz(c, cells, 3, rng) - 0.5
    return np.clip((blur(m, r) - 0.5 + n * amp) * 8 + 0.5, 0, 1)


def edge_of(m, c, r=1.0):
    """A band r final pixels wide just inside the mask's edge."""
    k = max(1, int(round(r * c.ss)))
    inner = 1 - dilate(1 - (m > 0.5).astype(float), k)
    return np.clip(m - inner, 0, 1)


def rot_mask(c, m, px, py, deg):
    """Mask m turned deg degrees (clockwise on screen) about the final-pixel point (px, py)."""
    from scipy import ndimage
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    M = np.array([[ca, -sa], [sa, ca]])
    p = np.array([py * c.ss, px * c.ss])
    return ndimage.affine_transform(m, M, offset=p - M @ p, order=1, mode='constant')


def letter_boxes(text, x, y, cw, chh, spacing=1, align='center', italic=0.0):
    """Left edge, top, width, height (final px) of every character of a stroke_text line."""
    if align == 'center':
        x -= text_size(text, cw, chh, spacing, italic)[0] / 2
    return [(x + p * cw, y, 5 * cw, 7 * chh) for p in pixfont._positions(text, spacing)]


def letters(c, text, x, y, cw, chh, width, spacing=1, align='center', italic=0.0, jitter=0.0, seed=0):
    """One stroke mask per character (None for spaces) and its box."""
    out = []
    for i, (ch, b) in enumerate(zip(text, letter_boxes(text, x, y, cw, chh, spacing, align, italic))):
        out.append((None if ch == ' ' else stroke_text(c, ch, b[0], y, cw, chh, width, italic, 1, jitter, seed + i), b))
    return out


def dust_top(c, m, k=0.5, colour=(150, 144, 132), r=1.0):
    """Dust settled on the upper edges of a shape."""
    s = int(max(1, r * c.ss))
    c.over(colour, np.clip(m - shift_mask(m, 0, s), 0, 1) * k)


def soft_shadow(c, m, dx=1.5, dy=2.0, r=4, k=0.45, colour=(0, 0, 0)):
    c.over(colour, blur(shift_mask(m, int(dx * c.ss), int(dy * c.ss)), r) * k * (1 - m))


def screws(c, pts, colour=(96, 92, 86), r=0.9):
    for (sx, sy) in pts:
        circ(c, tuple(v * 0.6 for v in colour), sx + 0.25, sy + 0.25, r)
        circ(c, colour, sx, sy, r * 0.8)


def bevel(c, x0, y0, x1, y1, k=0.25):
    """A low-contrast 1 px bevel on a panel's edge (lit top/left, shaded bottom/right), never a black line."""
    c.mul(1 + k, c.mask().rect(x0, y0, x1, y0 + 1).rect(x0, y0, x0 + 1, y1).arr())
    c.mul(1 - k, c.mask().rect(x0, y1 - 1, x1, y1).rect(x1 - 1, y0, x1, y1).arr())


def noise_rgb(c, rng, stops, cells, octaves=3, cy=None):
    return ramp(nz(c, cells, octaves, rng, cy=cy), stops)


# =====================================================================================
# a small original stroke font (capitals, digits, a few signs): smooth letters for neon tubes, painted and cut
# metal lettering at any size.  Glyphs live in a box 4 wide (M and W wider, I narrow) and 6 high, y down; each
# is a list of strokes, each stroke a list of points (arcs expanded by _arc).
# =====================================================================================

def _arc(cx, cy, rx, ry, a0, a1, n=None):
    n = n or max(4, int(abs(a1 - a0) / 12))
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n + 1)]


def _glyphs():
    g = {}
    g['A'] = [[(0, 6), (2, 0), (4, 6)], [(0.75, 3.9), (3.25, 3.9)]]
    g['B'] = [[(0, 6), (0, 0), (2.4, 0)] + _arc(2.4, 1.45, 1.45, 1.45, -90, 90) + [(0, 2.9)],
              [(0, 2.9), (2.5, 2.9)] + _arc(2.5, 4.45, 1.5, 1.55, -90, 90) + [(0, 6)]]
    g['C'] = [_arc(2.1, 3, 2.1, 3, -42, -318)]
    g['D'] = [[(0, 0), (0, 6), (1.4, 6)] + _arc(1.4, 3, 2.6, 3, 90, -90) + [(0, 0)]]
    g['E'] = [[(3.8, 0), (0, 0), (0, 6), (3.8, 6)], [(0, 2.9), (3, 2.9)]]
    g['F'] = [[(3.8, 0), (0, 0), (0, 6)], [(0, 2.9), (3, 2.9)]]
    g['G'] = [_arc(2.1, 3, 2.1, 3, -42, -360) + [(2.3, 3)]]
    g['H'] = [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 2.9), (4, 2.9)]]
    g['I'] = [[(0, 0), (0, 6)]]
    g['J'] = [[(3.2, 0), (3.2, 4.4)] + _arc(1.6, 4.4, 1.6, 1.6, 0, 180)]
    g['K'] = [[(0, 0), (0, 6)], [(3.8, 0), (0, 3.7)], [(1.3, 2.6), (4, 6)]]
    g['L'] = [[(0, 0), (0, 6), (3.6, 6)]]
    g['M'] = [[(0, 6), (0, 0), (2.4, 4.6), (4.8, 0), (4.8, 6)]]
    g['N'] = [[(0, 6), (0, 0), (4, 6), (4, 0)]]
    g['O'] = [_arc(2.1, 3, 2.1, 3, 0, 360, 36)]
    g['P'] = [[(0, 6), (0, 0), (2.3, 0)] + _arc(2.3, 1.6, 1.7, 1.6, -90, 90) + [(0, 3.2)]]
    g['Q'] = g['O'] + [[(2.5, 4.3), (4.4, 6.4)]]
    g['R'] = [[(0, 6), (0, 0), (2.3, 0)] + _arc(2.3, 1.55, 1.7, 1.55, -90, 90) + [(0, 3.1)], [(1.9, 3.1), (4, 6)]]
    g['S'] = [_arc(2, 1.5, 1.9, 1.5, -25, -270) + _arc(2, 4.5, 2, 1.5, -90, 155)]
    g['T'] = [[(0, 0), (4, 0)], [(2, 0), (2, 6)]]
    g['U'] = [[(0, 0), (0, 4)] + _arc(2, 4, 2, 2, 180, 0) + [(4, 0)]]
    g['V'] = [[(0, 0), (2, 6), (4, 0)]]
    g['W'] = [[(0, 0), (1.2, 6), (2.5, 1.6), (3.8, 6), (5, 0)]]
    g['X'] = [[(0, 0), (4, 6)], [(4, 0), (0, 6)]]
    g['Y'] = [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]]
    g['Z'] = [[(0.2, 0), (4, 0), (0, 6), (4, 6)]]
    g['0'] = [_arc(2, 3, 2, 3, 0, 360, 36)]
    g['1'] = [[(0.8, 1.2), (2, 0), (2, 6)], [(0.8, 6), (3.2, 6)]]
    g['2'] = [_arc(2, 1.8, 1.9, 1.8, -165, 20) + [(0, 6), (4, 6)]]
    g['3'] = [_arc(1.9, 1.5, 1.9, 1.5, -160, 90), _arc(1.9, 4.5, 2.1, 1.5, -90, 160)]
    g['4'] = [[(3, 6), (3, 0), (0, 4.2), (4, 4.2)]]
    g['5'] = [[(3.8, 0), (0.5, 0), (0.2, 2.7)] + _arc(2, 4.1, 2, 1.9, -125, 150)]
    g['6'] = [_arc(2, 1.6, 1.8, 1.6, -30, -180) + [(0, 4)] + _arc(2, 4.2, 2, 1.8, 180, -180)]
    g['7'] = [[(0, 0), (4, 0), (1.4, 6)]]
    g['8'] = [_arc(2, 1.5, 1.7, 1.5, 0, 360, 30), _arc(2, 4.5, 2, 1.5, 0, 360, 30)]
    g['9'] = [_arc(2, 1.8, 2, 1.8, 0, 360, 30), [(4, 1.8), (4, 3.6)] + _arc(2, 3.8, 2, 2.2, 0, 140)]
    g['!'] = [[(0, 0), (0, 4.2)], [(0, 5.7), (0, 6)]]
    g['.'] = [[(0, 5.7), (0, 6)]]
    g[','] = [[(0.3, 5.6), (0.3, 6), (-0.2, 6.9)]]
    g["'"] = [[(0, 0), (0, 1.6)]]
    g['-'] = [[(0, 3.2), (2.4, 3.2)]]
    g[':'] = [[(0, 1.8), (0, 2.1)], [(0, 5.7), (0, 6)]]
    g['/'] = [[(3, 0), (0, 6)]]
    g['%'] = [_arc(0.9, 1.2, 0.9, 1.2, 0, 360, 16), [(4, 0), (0, 6)], _arc(3.1, 4.8, 0.9, 1.2, 0, 360, 16)]
    g['$'] = [_arc(2, 1.8, 1.8, 1.3, -30, -270) + _arc(2, 4.3, 1.9, 1.2, -90, 150), [(2, -0.4), (2, 6.4)]]
    g['&'] = [[(4, 6), (0.8, 2.2)] + _arc(1.8, 1.2, 1.1, 1.2, 140, -60) + [(0.3, 4.2)] + _arc(1.8, 4.6, 1.6, 1.4, 180, 40)
              + [(3.8, 3.4)]]
    g['*'] = [[(1.5, 0.4), (1.5, 2.8)], [(0.3, 1), (2.7, 2.2)], [(0.3, 2.2), (2.7, 1)]]
    g['#'] = [[(1.2, 0.5), (0.8, 5.5)], [(3.2, 0.5), (2.8, 5.5)], [(0, 2), (4, 2)], [(0, 4), (4, 4)]]
    g['?'] = [_arc(2, 1.6, 1.8, 1.6, -160, 70) + [(2, 4.2)], [(2, 5.7), (2, 6)]]
    g[' '] = []
    return g


VGLYPH = _glyphs()
VWIDTH = {ch: (max([p[0] for s in st for p in s]) if st else 2.2) for ch, st in VGLYPH.items()}
VWIDTH.update({'1': 3.2, '!': 0.0, '.': 0.0, ',': 0.3, "'": 0.0, ':': 0.0, '*': 2.7})


def vlayout(text, x, y, sw, sh, spacing=1.3, align='center', italic=0.0):
    """Per character: (left x, unit-width) of a stroke-font line; units are sw x sh final px."""
    adv = [VWIDTH.get(ch.upper(), 4) for ch in text]
    total = sum(adv) + spacing * (len(text) - 1)
    if align == 'center':
        x -= total * sw / 2
    elif align == 'right':
        x -= total * sw
    out, cx = [], x
    for a in adv:
        out.append((cx, a))
        cx += (a + spacing) * sw
    return out, total * sw


def vletters(c, text, x, y, sw, sh, width, spacing=1.3, align='center', italic=0.0, jitter=0.0, seed=0,
             weight_jitter=0.0):
    """One mask per character (None for spaces) and its box (x, y, w, h) in final px: the stroke font drawn with
    round strokes `width` final px thick.  jitter: hand-drawn wobble of the points (units); italic: shear."""
    rng = np.random.default_rng(seed)
    lay, _ = vlayout(text, x, y, sw, sh, spacing, align, italic)
    out = []
    for ch, (lx, a) in zip(text, lay):
        st = VGLYPH.get(ch.upper(), [])
        if not st:
            out.append((None, (lx, y, a * sw, 6 * sh)))
            continue
        md = c.mask()
        wd = width * (1 + rng.uniform(-weight_jitter, weight_jitter))
        for s in st:
            pts = []
            for (px, py) in s:
                jx, jy = (rng.normal(0, jitter, 2) if jitter else (0, 0))
                pts.append((lx + (px + jx + italic * (6 - py)) * sw, y + (py + jy) * sh))
            if len(pts) == 1 or (len(pts) == 2 and abs(pts[0][0] - pts[1][0]) + abs(pts[0][1] - pts[1][1]) < 0.4):
                md.circle(pts[0][0], pts[0][1], wd * 0.62)
                continue
            md.line(pts, wd)
            for p in pts:
                md.circle(p[0], p[1], wd / 2)
        out.append((md.arr(), (lx, y, max(a, 0.4) * sw, 6 * sh)))
    return out


def vtext(c, text, x, y, sw, sh, width, **kw):
    """The whole line as one mask."""
    m = blank_mask(c)
    for lm, _ in vletters(c, text, x, y, sw, sh, width, **kw):
        if lm is not None:
            m = np.maximum(m, lm)
    return m


# =====================================================================================
# neon
# =====================================================================================

def neon(c, rng, text, x, y, sw, sh, colour, width=1.5, core=0.6, state=None, halo=9, halo_k=0.85,
         spacing=1.3, align='center', supports=True, crossover=True, wash_k=0.45):
    """Neon tubes bent into `text` (stroke font, units sw x sh, tube `width` final px) on a dark backboard.
    state: per character 'lit', 'dim', 'dead' (cold dusty glass), 'gone' (only the glass supports left) or 'cut'
    (lit, a piece of tube broken out).  Painted-out crossover tubes run between the letters along the baseline;
    the light pools softly on the board."""
    state = state or {}
    L = vletters(c, text, x, y, sw, sh, width, spacing, align)
    K = vletters(c, text, x, y, sw, sh, core, spacing, align)
    f = col(colour)
    lit, dim, dead, lc, dc = (blank_mask(c) for _ in range(5))
    Y, X = YX(c)
    boxes = []
    for i, ((m, b), (k, _)) in enumerate(zip(L, K)):
        if m is None:
            continue
        st = state.get(i, 'lit')
        boxes.append((i, b, st))
        if st == 'gone':
            continue
        if st == 'cut':
            gap = ((Y > b[1] + b[3] * 0.3) & (Y < b[1] + b[3] * 0.62) & (X > b[0] + b[2] * 0.45)).astype(float)
            m, k = m * (1 - gap), k * (1 - gap)
        if st == 'dead':
            dead = np.maximum(dead, m)
        elif st == 'dim':
            dim, dc = np.maximum(dim, m), np.maximum(dc, k)
        else:
            lit, lc = np.maximum(lit, m), np.maximum(lc, k)
    if crossover:
        cm = c.mask()
        prev = None
        yb = y + 6 * sh + width * 0.6
        for i, b, st in boxes:
            if prev is not None and b[0] - (prev[0] + prev[2]) < sw * 4:
                cm.line([(prev[0] + prev[2] * 0.8, yb), (b[0] + b[2] * 0.2, yb)], max(0.6, width * 0.8))
            prev = b
        cross = cm.arr() * (1 - lit) * (1 - dead) * (1 - dim)
        c.over((20, 18, 20), cross * 0.9)
        c.over((64, 60, 62), np.clip(cross - shift_mask(cross, 0, c.ss // 2), 0, 1) * 0.5)
    if supports:
        for i, b, st in boxes:
            for (u, v) in ((0.1, 0.25), (0.9, 0.7), (0.5, 0.95)):
                sx, sy = b[0] + b[2] * u, b[1] + b[3] * v + 1.2
                circ(c, (54, 52, 54), sx + 0.3, sy + 0.4, 0.7, 0.8)
                circ(c, (110, 106, 104), sx, sy, 0.42, 0.6)
    # the light on the board: a wide soft wash and a tighter halo
    src = lit + 0.3 * dim
    glow(c, src, tuple(f * 0.45), int(halo * 2.5 * c.ss), wash_k * halo_k * 4)
    glow(c, src, tuple(f * 0.75), int(halo * c.ss), halo_k * 3)
    glow(c, src, tuple(f * 0.9), int(1.2 * c.ss), halo_k * 1.2)
    dust = (0.8 + 0.28 * nz(c, 30, 3, rng))[..., None]
    c.over(f[None, None, :] * dust, lit)
    c.over(f[None, None, :] * dust * 0.32 + 6, dim)
    hot = np.minimum(f * 0.35 + 170, 255)
    c.over(tuple(hot), lc * 0.9)
    c.over(tuple(hot * 0.45), dc * 0.5)
    # dead glass: dusty grey, a dull highlight on its upper side
    c.over((58, 54, 58), dead)
    c.over((100, 94, 94), np.clip(dead - shift_mask(dead, 0, c.ss // 2 + 1), 0, 1) * 0.6)
    return lit, dim, dead, boxes


# =====================================================================================
# 22330 GAME OVER: a real neon sign
# =====================================================================================

def _backboard(c, rng, base=(22, 21, 25), hi=(38, 36, 40)):
    """A dark painted sheet-metal backboard: mottled paint, rain runs, scratches, rust at the fixings."""
    c.put_rgb(noise_rgb(c, rng, [(0, base), (1, hi)], max(4, c.w // 24), 4))
    c.mul(0.88 + 0.24 * nz(c, max(8, c.w // 6), 2, rng))
    streaks(c, rng, 0.35, max(16, c.w // 5), colour=(0.72, 0.7, 0.68))
    sc = c.mask()
    for _ in range(c.w // 10):
        sx, sy = rng.uniform(2, c.w - 2), rng.uniform(2, c.h - 2)
        a, L = rng.uniform(-0.6, 0.6), rng.uniform(1.5, 5)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.3)
    c.over((80, 76, 74), sc.arr() * 0.3)


def _dirt_soft(c, rng, k=0.25, cells=6):
    d = stretch(nz(c, cells, 4, rng), 0.55, 0.85)
    c.mul(1 - k * d)


NCOL[22330] = 32                      # the neon's halo needs the extra shades


@tex(22330, 'sign_game_over', kind='sign')
def sign_game_over():
    """GAME OVER as a real neon sign, 256x64 (1280 units wide): thin red-pink tubes on a dark grimy painted
    backboard, a soft halo pooling on the board, painted-out crossovers along the baseline, glass supports; the E
    of OVER dead (GAME OV R), the A flickering, a piece of the R broken out; INSERT COIN below in cold dead tubes
    with its N gone.  Rust runs from the fixings, dust and dead bugs along the bottom rail."""
    w, h = 256, 64
    rng = R(330)
    c = Canvas(w, h)
    _backboard(c, rng)
    Y, X = YX(c)
    rw = c.mask().rect(12, 5, 244, 44).arr()          # a slightly lighter raceway box behind the letters
    c.mul(1.15, rw)
    bevel(c, 12, 5, 244, 44, 0.16)
    neon(c, rng, 'GAME OVER', 128, 8, 4.7, 5.2, (255, 58, 92), width=1.5, core=0.55,
         state={1: 'dim', 7: 'dead', 8: 'cut'}, halo=4, halo_k=0.8)
    neon(c, rng, 'INSERT COIN', 128, 48.5, 2.0, 1.55, (255, 196, 70), width=0.9, core=0.3,
         state={i: 'dead' for i in range(11)} | {9: 'gone'}, halo=3, halo_k=0.0, supports=False)
    rect(c, (34, 34, 36), 226, 49, 242, 59)            # the transformer box and its conduit
    c.mul(1.25, c.mask().rect(226, 49, 242, 50).arr())
    line(c, (30, 30, 32), [(234, 59), (234, 64)], 1.6)
    pts = [(6, 3.5), (250, 3.5), (6, 60), (250, 60), (128, 3.5)]
    rust_runs(c, rng, pts + [(64, 45), (192, 45)], length=12, k=0.45)
    screws(c, pts, (74, 70, 66))
    c.mul(1 - 0.35 * np.clip((Y - 54) / 10, 0, 1) * stretch(nz(c, 30, 3, rng), 0.3, 0.8))
    bugs = speckle(c.W, c.H, 0.012, rng) & (Y > 42) & (Y < 44) & (X > 12) & (X < 244)
    c.over((56, 46, 40), blur(bugs.astype(float), 2) * 0.8)
    bevel(c, 0, 0, w, h, 0.2)
    _dirt_soft(c, rng, 0.2)
    return c.result()


# =====================================================================================
# 22340 PET PANIC: a sun-faded backlit plastic sign, switched off
# =====================================================================================

def _ghost(c, m, k=0.35, colour=(232, 226, 210), holes=None):
    """Where a vinyl or plastic letter came off: the shape stays as a cleaner, less faded patch with adhesive
    residue at its edge; holes: the fixing holes left behind."""
    c.over(colour, m * k)
    c.over((150, 140, 116), edge_of(m, c, 0.6) * k * 0.9)
    for (hx, hy) in holes or ():
        circ(c, (40, 36, 34), hx, hy, 0.6)


@tex(22340, 'sign_pet_panic', kind='sign')
def sign_pet_panic():
    """PET PANIC, 256x64: the plastic face of a backlit cabinet sign, long switched off: sun-yellowed cream
    plastic gone grey with dirt, the vinyl lettering faded from bottle green to a chalky sage (the N peeled off,
    its ghost left), the red strapline bleached to salmon with two letters missing; dead bugs in the bottom of
    the face, rain runs, a cracked corner with the dark inside showing, a dull aluminium frame."""
    w, h = 256, 64
    rng = R(340)
    c = Canvas(w, h)
    Y, X = YX(c)
    yell = np.clip(0.55 - Y / 90 + 0.35 * nz(c, 5, 3, rng), 0, 1)
    face = mix(np.ones((c.H, c.W, 3)) * col((148, 142, 126)), np.ones((c.H, c.W, 3)) * col((152, 134, 96)), yell)
    c.put_rgb(shade(face, (0.92 + 0.12 * nz(c, 40, 3, rng, cy=10))[..., None]))
    for ty in (16, 40):                                # the dead tubes' faint shadows behind the plastic
        c.mul(1 - 0.07 * np.exp(-((Y - ty) / 3.0) ** 2))
    fade = 0.75 + 0.5 * nz(c, 12, 3, rng)
    green = col((70, 104, 80))
    for i, (m, b) in enumerate(vletters(c, 'PET PANIC', 130, 8, 4.6, 5.0, 4.4, spacing=1.6)):
        if m is None:
            continue
        if i == 6:                                     # the N, peeled off
            _ghost(c, m, 0.28, (170, 164, 146))
            continue
        flake = 1 - 0.9 * (nz(c, 80, 2, rng) > 0.68) * (nz(c, 12, 2, rng) > 0.5)
        mm = m * flake
        c.over(np.clip(green[None, None, :] * fade[..., None] + 26 * (1 - fade[..., None]), 0, 255), mm)
        c.over((150, 160, 144), np.clip(mm - shift_mask(mm, -c.ss // 2, -c.ss // 2), 0, 1) * 0.3)
    for i, (m, b) in enumerate(vletters(c, 'TROPICAL FISH - PETS - SUPPLIES', 130, 46, 1.25, 1.35, 1.0,
                                        spacing=1.5)):
        if m is None:
            continue
        if i in (3, 22):
            _ghost(c, m, 0.22, (166, 158, 140))
            continue
        c.over((150, 92, 76), m * (0.7 + 0.3 * fade))
    streaks(c, rng, 0.45, 48, colour=(0.6, 0.56, 0.48), top=3)
    stains(c, rng, 0.2, 4, bloom=(150, 134, 100), tide=(104, 86, 60))
    c.mul(1 - 0.3 * np.clip((Y - 48) / 14, 0, 1))
    bugs = speckle(c.W, c.H, 0.035, rng) & (Y > 58) & (Y < 61)
    c.over((46, 38, 32), blur(bugs.astype(float), 2))
    hole = ragged(c, c.mask().poly([(241, 3), (253, 3), (253, 12), (248, 10)]).arr(), rng, 2, 0.5)
    c.over((24, 22, 22), hole)
    c.over((70, 68, 64), c.mask().rect(243, 5.5, 253, 7).arr() * hole)
    cr = c.mask().line([(248, 10), (236, 15), (229, 22)], 0.3).line([(241, 4), (229, 7)], 0.3).arr()
    c.over((196, 190, 170), cr * 0.55)
    fr = np.clip(1 - c.mask().rect(3, 3, w - 3, h - 3).arr(), 0, 1)
    c.over(col((112, 108, 102))[None, None, :] * (0.8 + 0.35 * nz(c, 60, 2, rng, cy=4))[..., None], fr)
    bevel(c, 0, 0, w, h, 0.22)
    bevel(c, 3, 3, w - 3, h - 3, -0.2)
    rust_runs(c, rng, [(1.5, 32), (254.5, 32)], length=14, k=0.35)
    _dirt_soft(c, rng, 0.18)
    return c.result()


# =====================================================================================
# channel letters (plastic or metal), some missing or hanging
# =====================================================================================

def channel_letters(c, rng, text, x, y, sw, sh, width, face, ret=None, depth=(1.4, 1.6), spacing=1.4,
                    italic=0.0, missing=(), hang=None, shadow_k=0.45, metal=False, ghost=(0, 0, 0),
                    ghost_k=0.18, face_tex=0.25, align='center'):
    """Letters standing off a fascia: a soft shadow on the fascia, the return (the letter's side) on the lower
    right, the face; metal: horizontal brushing and a lit top edge.  missing: indices of letters that fell off
    (a cleaner ghost of the letter on the faded fascia and its stud holes); hang: {index: degrees} letters
    hanging from one stud at their top-left corner.  Returns the union of the letter masks as drawn."""
    hang = hang or {}
    f = col(face)
    rc = col(ret) if ret is not None else f * 0.45
    L = vletters(c, text, x, y, sw, sh, width, spacing, align, italic)
    allm = blank_mask(c)
    Y, X = YX(c)
    for i, (m, b) in enumerate(L):
        if m is None:
            continue
        holes = [(b[0] + b[2] * 0.2 + italic * sh * 4, b[1] + b[3] * 0.18),
                 (b[0] + b[2] * 0.7 + italic * sh, b[1] + b[3] * 0.8)]
        if i in missing:
            c.over(ghost, m * ghost_k)
            c.over(ghost, edge_of(m, c, 0.5) * ghost_k * 0.6)
            for (hx, hy) in holes:
                circ(c, (30, 26, 24), hx, hy, 0.55)
            rust_runs(c, rng, holes, length=8, k=0.4, width=0.6)
            continue
        if i in hang:
            px, py = holes[0]
            c.over(ghost, m * ghost_k * 0.8)
            circ(c, (30, 26, 24), holes[1][0], holes[1][1], 0.55)
            m = rot_mask(c, m, px, py, hang[i])
        soft_shadow(c, m, depth[0] + 1.0, depth[1] + 1.5, 5, shadow_k)
        dx, dy = int(depth[0] * c.ss), int(depth[1] * c.ss)
        side = blank_mask(c)
        for k in range(1, 4):
            side = np.maximum(side, np.clip(shift_mask(m, dx * k // 3, dy * k // 3) - m, 0, 1))
        c.over(rc, side)
        if metal:
            brush = 0.78 + 0.3 * nz(c, 6, 3, rng, cy=48) + 0.12 * nz(c, 2, 2, rng)
            t = np.clip((Y - b[1]) / max(1, b[3]), 0, 1)
            tone = brush * (1.08 - 0.25 * t)
        else:
            tone = 0.88 + face_tex * (nz(c, 24, 3, rng) - 0.5) * 2
        c.over(f[None, None, :] * tone[..., None], m)
        dust_top(c, m, 0.45, tuple(f * 0.6 + 60), 0.8)
        allm = np.maximum(allm, m)
    return allm


# =====================================================================================
# 22290 BYTE SHACK
# =====================================================================================

@tex(22290, 'sign_byte_shack', kind='sign')
def sign_byte_shack():
    """BYTE SHACK, 256x64: a 90s mall sign switched off for years: dusty italic plastic channel letters, their
    turquoise faces sun-faded to a chalky teal, on a charcoal fascia; the Y fallen off (its ghost and stud holes
    left), the K hanging from one stud; three slanted faded stripes at the left; COMPUTERS - VIDEO - GAMES in
    bleached magenta paint on a lower band, letters flaking; rain runs and grime."""
    w, h = 256, 64
    rng = R(290)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (52, 50, 56), (36, 34, 40), 0.5))
    Y, X = YX(c)
    _cap_strip(c, rng, 0, 2.5, (96, 94, 92))
    band = c.mask().rect(0, 47, w, 60).arr()
    c.over(col((70, 64, 72))[None, None, :] * (0.85 + 0.3 * nz(c, 40, 3, rng, cy=4))[..., None], band)
    bevel(c, 0, 47, w, 60, 0.18)
    for k, colr in enumerate(((132, 100, 120), (108, 132, 136), (150, 136, 104))):      # the 90s stripes
        x0 = 10 + k * 7
        poly(c, colr, [(x0 + 6, 8), (x0 + 10, 8), (x0 + 4, 44), (x0, 44)], 0.75)
    chip = (nz(c, 50, 3, rng) > 0.62).astype(float) * c.mask().rect(8, 6, 40, 46).arr()
    c.over((60, 58, 62), chip * 0.8)
    channel_letters(c, rng, 'BYTE SHACK', 146, 9, 4.1, 5.4, 3.6, (118, 160, 156), ret=(50, 62, 64),
                    italic=0.16, missing=(1,), hang={9: 24}, ghost=(78, 76, 84), ghost_k=0.5)
    for i, (m, b) in enumerate(vletters(c, 'COMPUTERS - VIDEO - GAMES', 146, 50, 1.45, 1.25, 1.1, spacing=1.6)):
        if m is None:
            continue
        flake = 1 - 0.85 * (nz(c, 70, 2, rng) > 0.64)
        c.over((170, 112, 140), m * flake * (0.75 if i not in (13, 14) else 0.25))
    streaks(c, rng, 0.4, 44, colour=(0.6, 0.58, 0.55), top=3)
    c.mul(1 - 0.3 * np.clip((Y - 54) / 10, 0, 1) * stretch(nz(c, 20, 3, rng), 0.3, 0.8))
    rust_runs(c, rng, [(4, 30), (252, 30)], length=16, k=0.4)
    screws(c, [(4, 30), (252, 30)], (90, 88, 84))
    bevel(c, 0, 0, w, h, 0.2)
    _dirt_soft(c, rng, 0.22)
    return c.result()


# =====================================================================================
# 22356 IRON PUMP and its membership flyer
# =====================================================================================

@tex(22356, 'sign_iron_pump', kind='sign')
def sign_iron_pump():
    """IRON PUMP, 256x64: brushed steel channel letters on a steel panel painted oxide red, faded and chalky; the R
    gone (a less faded ghost and two stud holes), the last P hanging from one stud; GYM in smaller painted steel
    letters at the right; rust bleeding from every stud and the panel's bolts, rain runs, a grime band."""
    w, h = 256, 64
    rng = R(356)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (78, 44, 38)), (0.6, (104, 62, 52)), (1, (128, 86, 72))], 6, 4))
    wash(c, 0.35 * np.clip(0.8 - Y / 64 + 0.4 * nz(c, 4, 3, rng), 0, 1), (150, 120, 108))      # chalky sun fade
    for xs in (64, 128, 192):                                                                  # panel seams
        c.mul(0.82, c.mask().rect(xs - 0.5, 0, xs + 0.5, h).arr())
        c.mul(1.1, c.mask().rect(xs + 0.5, 0, xs + 1.2, h).arr())
    channel_letters(c, rng, 'IRON PUMP', 104, 7, 4.0, 5.6, 4.0, (150, 150, 146), ret=(62, 60, 58),
                    spacing=1.5, missing=(1,), hang={8: 18}, metal=True, ghost=(98, 50, 42), ghost_k=0.6)
    channel_letters(c, rng, 'GYM', 226, 12, 2.6, 3.6, 2.8, (172, 156, 132), ret=(70, 60, 50), spacing=1.4,
                    ghost=(98, 50, 42))
    for i, (m, b) in enumerate(vletters(c, 'HEALTH & FITNESS CENTER', 104, 50, 1.2, 1.3, 1.0, spacing=1.6)):
        if m is not None:
            c.over((180, 168, 154), m * 0.65 * (1 - 0.8 * (nz(c, 60, 2, rng) > 0.62)))
    bolts = [(3, 3), (253, 3), (3, 61), (253, 61), (64, 3), (128, 3), (192, 3), (64, 61), (128, 61), (192, 61)]
    rust_runs(c, rng, bolts, length=14, k=0.5)
    screws(c, bolts, (96, 88, 80))
    streaks(c, rng, 0.45, 40, colour=(0.62, 0.56, 0.5), top=2)
    stains(c, rng, 0.18, 3, bloom=(140, 106, 90), tide=(84, 52, 42))
    c.mul(1 - 0.35 * np.clip((Y - 50) / 14, 0, 1) * stretch(nz(c, 16, 3, rng), 0.3, 0.8))
    bevel(c, 0, 0, w, h, 0.22)
    _dirt_soft(c, rng, 0.2)
    return c.result()


def _paper(c, rng, pts, base=(214, 206, 184), yellow=(200, 180, 130), k_yellow=0.5, crease=True):
    """A sheet of paper (polygon pts): off-white, yellowed unevenly, soft folds; returns its mask."""
    m = c.mask().poly(pts).arr()
    Y, X = YX(c)
    t = np.clip(k_yellow * (0.4 + 0.8 * nz(c, 4, 3, rng)), 0, 1)
    rgb = mix(np.ones((c.H, c.W, 3)) * col(base), np.ones((c.H, c.W, 3)) * col(yellow), t)
    rgb = shade(rgb, (0.94 + 0.1 * nz(c, 30, 2, rng))[..., None])
    c.over(rgb, m)
    if crease:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        mx, my = (min(xs) + max(xs)) / 2 + rng.uniform(-2, 2), (min(ys) + max(ys)) / 2 + rng.uniform(-2, 2)
        c.mul(1 - 0.12 * np.exp(-((Y - my) / 0.8) ** 2) * m)
        c.mul(1 + 0.07 * np.exp(-((Y - my - 1.2) / 0.8) ** 2) * m)
        c.mul(1 - 0.08 * np.exp(-((X - mx) / 0.7) ** 2) * m)
    return m


def _tape(c, x, y, ang, L=6.0, W=2.4, k=0.55, colour=(222, 208, 150)):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(x + dx * ca - dy * sa, y + dx * sa + dy * ca) for dx, dy in ((-L / 2, -W / 2), (L / 2, -W / 2),
                                                                       (L / 2, W / 2), (-L / 2, W / 2))]
    m = c.mask().poly(pts).arr()
    c.over(colour, m * k)
    c.over((250, 244, 220), np.clip(m - shift_mask(m, 0, c.ss), 0, 1) * 0.25)
    return m


@tex(22459, 'flyer_gym', kind='sprite')
def flyer_gym():
    """A torn, sun-faded IRON PUMP membership flyer, 48x64 (lettering only), for the gym's window: yellowed paper,
    the print faded to grey and salmon, JOIN NOW / NO SIGN-UP FEE / $19 A MONTH; tear-off tabs along the bottom,
    most of them torn off; a torn top corner, tape, a water stain; transparent round its torn edge."""
    w, h = 48, 64
    rng = R(459)
    c = Canvas(w, h)
    pts = [(2, 3), (46, 2.5), (46.5, 52), (1.5, 52.5)]
    m = _paper(c, rng, pts, base=(178, 172, 156), yellow=(170, 150, 108), k_yellow=0.6)
    c.over((92, 88, 84), vtext(c, 'IRON PUMP', 24, 6, 0.85, 0.9, 1.0, spacing=1.4))
    c.over((90, 86, 82), c.mask().rect(6, 13, 42, 13.6).arr())
    c.over((178, 92, 80), vtext(c, 'JOIN', 24, 16, 1.65, 1.6, 1.7, spacing=1.3))
    c.over((178, 92, 80), vtext(c, 'NOW!', 24, 27, 1.65, 1.6, 1.7, spacing=1.3))
    for k, ln in enumerate(('NO SIGN-UP FEE', '$19 A MONTH', 'OPEN 6AM - 11PM')):
        c.over((96, 92, 88), vtext(c, ln, 24, 38.5 + k * 4.2, 0.5, 0.52, 0.55, spacing=1.6))
    tabs = c.mask()                    # tear-off tabs: vertical strips with the phone number, most torn away
    for k in range(8):
        tx = 3 + k * 5.4
        if k in (1, 2, 4, 5, 6):
            continue
        tabs.rect(tx, 52, tx + 4.6, 62 - rng.uniform(0, 1.5))
    tm = tabs.arr()
    c.over((172, 166, 146), tm)
    for k in (0, 3, 7):
        tx = 3 + k * 5.4
        c.over((110, 104, 100), c.mask().rect(tx + 1.8, 53.5, tx + 2.6, 60).arr() * 0.8)
    c.over((150, 140, 120), c.mask().rect(2, 51.8, 46, 52.3).arr() * (np.floor(YX(c)[1] * 1.5) % 2) * 0.6)
    allm = np.clip(m + tm, 0, 1)
    torn = ragged(c, c.mask().poly([(30, 0), (48, 0), (48, 16), (40, 11)]).arr(), rng, 2, 0.6)
    allm = ragged(c, allm * (1 - torn), rng, 1, 0.25, 40)
    stains(c, rng, 0.3, 3, bloom=(176, 152, 104), tide=(136, 110, 70), m=allm)
    _tape(c, 5, 4, -0.5)
    _tape(c, 30, 12, 0.6, k=0.4)
    c.a = c.a * allm
    _dirt_soft(c, rng, 0.2)
    return hard_alpha(c.result())


# =====================================================================================
# 22045 OUT OF BUSINESS, 22447 CLOSED: hand-painted and hand-written paper signs
# =====================================================================================

def _brush_text(c, rng, text, x, y, sw, sh, width, colour, seed, tilt=0.0, drips=0.3, spacing=1.2):
    """Bold hand-painted letters: wobbly strokes, each letter turned a little, the paint thinner along its strokes
    and a few drips below; returns the mask."""
    L = vletters(c, text, x, y, sw, sh, width, spacing=spacing, jitter=0.07, seed=seed, weight_jitter=0.12)
    lr = np.random.default_rng(seed)
    allm = blank_mask(c)
    xs = []
    for m, b in L:
        if m is None:
            continue
        cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
        xs.append(cx)
        m = rot_mask(c, m, cx, cy, tilt + lr.uniform(-4, 4))
        m = np.roll(m, int(lr.uniform(-0.6, 0.6) * c.ss), axis=0)
        allm = np.maximum(allm, m)
    drip = c.mask()
    for _ in range(max(1, int(len(text) * drips))):
        dx = xs[int(lr.integers(0, len(xs)))] + lr.uniform(-sw, sw)
        drip.line([(dx, y + 6 * sh - 0.5), (dx, y + 6 * sh + lr.uniform(1, 4))], width * 0.35)
    allm = np.maximum(allm, drip.arr())
    thin = 0.78 + 0.22 * nz(c, 20, 3, rng, cy=60)
    c.over(colour, allm * thin)
    return allm


@tex(22045, 'sign_out_of_business', kind='sprite')
def sign_out_of_business():
    """OUT OF BUSINESS, 64x64: bold red hand-painted letters on off-white paper taped to the grille: the paper
    yellowed and creased, water-marked from the bottom, one corner torn off, tape at the other three."""
    w = h = 64
    rng = R(45)
    c = Canvas(w, h)
    pts = [(5, 6), (59, 4.5), (60, 59), (4, 60)]
    m = _paper(c, rng, pts, base=(214, 208, 190), yellow=(204, 184, 136), k_yellow=0.45)
    red = (150, 34, 28)
    _brush_text(c, rng, 'OUT', 32, 9, 3.2, 2.4, 3.0, red, 1, tilt=-2)
    _brush_text(c, rng, 'OF', 31, 26, 3.2, 2.4, 3.0, red, 2, tilt=1)
    _brush_text(c, rng, 'BUSINESS', 32, 44, 1.22, 1.6, 1.5, red, 3, tilt=-1, spacing=1.32)
    Y, X = YX(c)
    stains(c, rng, 0.35, 3, bloom=(184, 162, 112), tide=(128, 100, 64), m=m * np.clip((Y - 30) / 30, 0, 1))
    torn = ragged(c, c.mask().poly([(48, 0), (64, 0), (64, 18), (56, 14)]).arr(), rng, 2, 0.6)
    allm = ragged(c, m, rng, 1, 0.2, 40) * (1 - torn)
    for (tx, ty, a) in ((7, 7, -0.6), (6, 58, 0.6), (58, 57, -0.6)):
        allm = np.maximum(allm, _tape(c, tx, ty, a, 8, 3, 0.6))
    c.a = c.a * allm
    _dirt_soft(c, R(4501), 0.2, 6)
    return hard_alpha(c.result())


@tex(22447, 'sign_closed_note', kind='sprite')
def sign_closed_note():
    """A hand-written CLOSED note, 64x48, for SUGAR RUSH's door or counter: black marker on a sheet of ruled
    paper, SORRY over CLOSED, underlined twice; taped at the top, the paper curling, sun-faded and stained."""
    w, h = 64, 48
    rng = R(447)
    c = Canvas(w, h)
    pts = [(4, 4), (61, 3), (60.5, 45), (3.5, 46)]
    m = _paper(c, rng, pts, base=(184, 182, 172), yellow=(178, 166, 130), k_yellow=0.4, crease=False)
    for ry in range(10, 45, 5):                                            # faint blue rules
        c.over((150, 164, 186), c.mask().line([(4, ry), (61, ry - 0.8)], 0.35).arr() * m * 0.45)
    c.over((190, 140, 140), c.mask().line([(10, 3.5), (10, 45.5)], 0.35).arr() * m * 0.4)
    ink = (36, 34, 40)
    t1 = vtext(c, 'SORRY', 30, 8, 0.95, 0.95, 1.0, spacing=1.3, jitter=0.12, seed=4)
    t2 = vtext(c, 'CLOSED', 32, 17, 1.75, 2.1, 1.7, spacing=1.2, jitter=0.1, seed=5)
    ul = c.mask().line([(9, 32.5), (30, 31.8), (56, 32.6)], 0.9).line([(12, 35), (52, 34.4)], 0.8).arr()
    mk = np.maximum(np.maximum(rot_mask(c, t1, 30, 10, -3), rot_mask(c, t2, 32, 24, -2.5)), ul)
    c.over(ink, mk * (0.82 + 0.18 * nz(c, 30, 2, rng)))
    stains(c, rng, 0.25, 3, bloom=(190, 176, 140), tide=(140, 120, 84), m=m)
    curl = c.mask().poly([(49, 46), (60.5, 45), (60, 36)]).arr()           # the bottom corner curling up
    c.over((0, 0, 0), blur(shift_mask(curl, -c.ss, -c.ss), 3) * 0.3 * m)
    c.over((176, 170, 156), curl)
    allm = ragged(c, m, rng, 1, 0.2, 40)
    allm = np.clip(allm - c.mask().poly([(52, 47.5), (62, 47.5), (61, 44)]).arr(), 0, 1)
    for (tx, ty, a) in ((8, 4, -0.3), (56, 3.5, 0.25)):
        allm = np.maximum(allm, _tape(c, tx, ty, a, 9, 3, 0.55))
    c.a = c.a * allm
    _dirt_soft(c, rng, 0.15, 4)
    return hard_alpha(c.result())


# =====================================================================================
# 22384 RETURN CARTS HERE
# =====================================================================================

@tex(22384, 'sign_return_carts', kind='sign')
def sign_return_carts():
    """RETURN CARTS HERE, 128x64: a sheet-metal lot sign, years in the sun: the white border yellowed and grimy,
    lettering only; rust bleeding from the four bolt holes, the lower left corner dented and creased (paint cracked
    off to bare metal), scratches.  Round 3: the sticker by the arrow's tip is gone (it read as a cart icon).
    Round 4 (EXT-154): the royal blue desaturated by about a third and sun-faded unevenly (palest high up and in
    blotches and vertical bands); the letters chipped to the blue and to bare galvanised metal in places; the arrow
    no longer a flat mustard shape but painted in the letters' off-white, faded and badly chipped, rust running down
    from its chips; long rust streaks running down from the bolts over the blue."""
    w, h = 128, 64
    rng = R(384)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (190, 186, 170)), (1, (214, 208, 190))], 16, 3))
    panel = c.mask().rect(3, 3, w - 3, h - 3).arr()
    blue = noise_rgb(c, rng, [(0, (52, 68, 104)), (1, (64, 82, 118))], 10, 3)       # the blue, a third greyer
    c.over(blue, panel)
    # the sun: blotchy, palest high up, and in soft vertical bands where it fell longest
    blot = stretch(nz(c, 5, 4, rng), 0.3, 0.8)
    bands = stretch(nz(c, 7, 2, rng, cy=1), 0.35, 0.8)
    wash(c, (0.32 * blot + 0.2 * bands) * np.clip(1.15 - Y / 64, 0.35, 1), (128, 134, 142), panel)
    desat(c, 0.12 * panel)
    white = (204, 202, 190)
    cm = blank_mask(c)
    for k, word in enumerate(('RETURN', 'CARTS', 'HERE')):
        wm = vtext(c, word, 52, 7 + k * 15.5, 2.55, 1.9, 2.2, spacing=1.4)
        cm = np.maximum(cm, wm)
    arrow = c.mask().poly([(100, 22), (112, 22), (112, 38), (118, 38), (106, 52), (94, 38), (100, 38)]).arr()
    paint = np.maximum(cm, arrow)
    # chips: the paint flaked off in irregular flakes, some to the blue under it, some through to bare metal;
    # the arrow worst (it took the sun on the right of the sign), its lower half most
    f1 = nz(c, 16, 3, rng)
    fl2 = (nz(c, 36, 2, rng) > 0.62).astype(float)
    worse = arrow * (0.1 + 0.22 * np.clip((Y - 26) / 20, 0, 1))
    chip_a = np.clip((f1 + worse > 0.6).astype(float) + fl2 * 0.6 * cm, 0, 1) * paint
    chip_a = (blur(chip_a, 1) > 0.5).astype(float) * paint
    thin = 0.95 - 0.35 * arrow * stretch(nz(c, 6, 2, rng), 0.2, 0.9)                # the arrow's paint worn thin
    c.over(white, paint * (1 - chip_a) * thin)
    wash(c, 0.22 * (0.6 + 0.6 * nz(c, 4, 2, rng)) * paint, (170, 168, 156))       # the white chalky, sun-dulled
    bare = chip_a * (nz(c, 16, 2, rng) > 0.5)                                       # through to the metal
    c.over((136, 136, 132), bare * 0.9)
    c.over((176, 174, 166), np.clip(edge_of(chip_a, c, 0.4) - bare, 0, 1) * paint * 0.5)   # the flake edges
    rspots = bare * (nz(c, 30, 2, rng) > 0.6)
    c.over((112, 66, 42), rspots * 0.8)
    # rust running down from the arrow's worst chips
    ys, xs = np.nonzero(rspots[::c.ss, ::c.ss] * arrow[::c.ss, ::c.ss])
    pts = []
    for i in rng.permutation(len(xs))[:7]:
        pts.append((xs[i] + 0.5, ys[i] + 0.5))
    if pts:
        rust_runs(c, rng, pts, length=14, k=0.5, width=0.5)
    # the dented corner: a crease, light and shadow either side, paint cracked off to grey metal and rust
    d = (X + (h - Y)) - 18
    crease = np.exp(-(d / 1.2) ** 2) * (X < 20) * (Y > 44)
    c.mul(1 - 0.35 * crease)
    c.mul(1 + 0.25 * np.exp(-((d - 2.5) / 1.6) ** 2) * (X < 20) * (Y > 44))
    c.mul(1 - 0.2 * np.clip(-d / 10, 0, 1) * (d < 0))
    bare2 = (nz(c, 40, 3, rng) > 0.55) * np.exp(-(d / 3) ** 2) * (X < 22) * (Y > 42)
    c.over((128, 124, 118), bare2 * 0.9)
    c.over((120, 70, 40), blur(bare2.astype(float), 3) * 0.4)
    # the bolts: long rust streaks down from each over the blue and the border, a second fainter run beside them
    bolts = [(6, 6), (122, 6), (6, 58), (122, 58)]
    rust_runs(c, rng, bolts[:2], length=40, k=0.62, width=1.0)
    rust_runs(c, rng, [(bx + rng.uniform(-1.6, 1.6), by + 1.5) for (bx, by) in bolts[:2]], length=24, k=0.4, width=0.6)
    rust_runs(c, rng, bolts[2:], length=10, k=0.6, width=1.0)
    for (bx, by) in bolts:
        c.over((112, 66, 40), blur(c.mask().circle(bx, by, 2.6).arr(), 2) * 0.5)
        circ(c, (70, 60, 50), bx, by, 1.6)
        circ(c, (118, 112, 104), bx - 0.3, by - 0.3, 1.0)
    sc = c.mask()
    for _ in range(16):
        sx, sy = rng.uniform(4, 124), rng.uniform(4, 60)
        a, L = rng.uniform(-0.4, 0.4), rng.uniform(2, 7)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.35)
    c.over((150, 154, 160), sc.arr() * 0.5)
    streaks(c, rng, 0.4, 30, colour=(0.66, 0.62, 0.56), top=3)
    c.mul(1 - 0.25 * np.clip((Y - 48) / 16, 0, 1) * stretch(nz(c, 12, 3, rng), 0.3, 0.8))
    bevel(c, 0, 0, w, h, 0.2)
    _dirt_soft(c, rng, 0.22, 4)
    return c.result()


# =====================================================================================
# 22120 the A-frame board's face (laid at an angle as a sloped sprite by the map)
# =====================================================================================

@tex(22120, 'aframe_sign', kind='sprite')
def aframe_sign():
    """The face of a toppled sandwich board, drawn flat, 64x64 (the board 46 x 62 in the middle, transparent at
    the sides): a weathered grey timber frame round a printed CLOSING SALE / 70% OFF / EVERYTHING MUST GO! card,
    the red bleached to salmon, water-stained up from the bottom, its top corner torn away to the plywood."""
    w = h = 64
    rng = R(120)
    c = Canvas(w, h)
    Y, X = YX(c)
    board = c.mask().rect(9, 1, 55, 63).arr()
    wood = noise_rgb(c, rng, [(0, (70, 62, 52)), (1, (104, 94, 80))], 3, 3, cy=24)
    c.over(wood, board)
    c.mul(0.85 + 0.25 * nz(c, 2, 2, rng, cy=40), board)
    ply = c.mask().rect(12, 4, 52, 60).arr()
    c.over(noise_rgb(c, rng, [(0, (96, 84, 66)), (1, (124, 110, 88))], 20, 2, cy=4), ply)
    card = c.mask().rect(13, 5, 51, 59).arr()
    torn = ragged(c, c.mask().poly([(41, 60), (52, 60), (52, 48), (47, 53)]).arr(), rng, 2, 0.7)
    cm = card * (1 - torn)
    paper = noise_rgb(c, rng, [(0, (184, 176, 156)), (1, (206, 198, 178))], 6, 3)
    c.over(paper, cm)
    c.over((222, 216, 200), edge_of(cm, c, 0.4) * torn.max() * blur(torn, 3) * 3)
    red = (172, 84, 70)
    c.over(red, vtext(c, 'CLOSING', 32, 8, 1.12, 1.25, 1.35, spacing=1.3) * cm)
    c.over(red, vtext(c, 'SALE', 32, 17, 1.9, 2.1, 2.3, spacing=1.2) * cm)
    c.over((176, 88, 74), c.mask().rect(14, 32, 50, 40.5).arr() * cm * 0.9)
    c.over((204, 196, 178), vtext(c, '70% OFF', 32, 33.3, 1.0, 1.05, 1.25, spacing=1.3) * cm)
    ink = (66, 62, 60)
    c.over(ink, vtext(c, 'EVERYTHING', 32, 43, 0.66, 0.9, 0.85, spacing=1.1) * cm)
    c.over(ink, vtext(c, 'MUST GO!', 31, 50.5, 0.95, 1.0, 1.0, spacing=1.2) * cm)
    stains(c, rng, 0.4, 3, bloom=(170, 150, 110), tide=(118, 94, 64), m=cm * np.clip((Y - 26) / 30, 0, 1))
    wash(c, 0.25 * nz(c, 4, 3, rng), (214, 206, 186), cm)
    _tape(c, 14, 6, -0.7, 6, 2.4, 0.5)
    _tape(c, 50, 6, 0.7, 6, 2.4, 0.45)
    c.mul(1 - 0.3 * np.clip((Y - 50) / 13, 0, 1) * stretch(nz(c, 12, 3, rng), 0.25, 0.8), board)
    for (bx, by) in ((10.5, 3), (53.5, 3), (10.5, 61), (53.5, 61)):
        circ(c, (60, 54, 48), bx, by, 0.7)
    c.a = c.a * board
    _dirt_soft(c, rng, 0.2, 4)
    return hard_alpha(c.result())


# =====================================================================================
# 22285 STAY PUFFY: what is left of a cardboard standee, lying on the floor
# =====================================================================================

@tex(22285, 'stay_puffy', kind='sprite')
def stay_puffy():
    """A torn, sun-faded cardboard standee lying face up on the floor (a floor sprite), 64x128: the printed figure
    torn away leaving a ragged stump of bare corrugated board (the flutes showing where the liner peeled) with
    the pale print still on its lower part, above the base panel with faded STAY PUFFY / MARSHMALLOWS lettering on
    sun-bleached blue; footprint scuffs, a water stain, a fold across the middle."""
    w, h = 64, 128
    rng = R(285)
    c = Canvas(w, h)
    Y, X = YX(c)
    base = c.mask().poly([(5, 90), (59, 89), (60, 125), (4, 126)]).arr()
    tear = [(9, 50)]
    tx = 9.0
    while tx < 54:
        tx += rng.uniform(2, 5)
        tear.append((min(tx, 55), 50 - (min(tx, 55) - 9) * 0.3 + rng.uniform(-5, 5)))
    outline = [(7, 91), (5.5, 76), (6, 62), (8, 54)] + tear + [(56, 40), (58, 56), (58.5, 74), (57, 91)]
    stump = c.mask().poly(outline).arr()
    stump = ragged(c, stump, rng, 1, 0.5, 40)
    stump = np.clip(stump - (Y > 91) * 1.0, 0, 1)
    whole = np.clip(base + stump, 0, 1)
    flutes = 0.86 + 0.14 * np.sin(X * 2 * math.pi / 1.7)
    board = noise_rgb(c, rng, [(0, (116, 98, 72)), (1, (142, 120, 90))], 8, 3) * flutes[..., None]
    c.over(board, stump)
    # the printed liner still covers the lower stump; it peeled off in a ragged band along the tear
    tl = c.mask().poly([(5, 92), (5, 70)] + [(px, py + rng.uniform(8, 20)) for px, py in tear] + [(59, 60), (59, 92)]).arr()
    tl = ragged(c, tl, rng, 2, 0.8, 20) * stump
    c.over(noise_rgb(c, rng, [(0, (176, 172, 160)), (1, (200, 196, 184))], 10, 2), tl)
    c.mul(0.9 + 0.12 * relief(c.mask().ellipse(4, 60, 60, 120).arr(), 30, 8), tl)
    c.over((214, 208, 194), edge_of(tl, c, 0.5) * 0.8)
    c.over((198, 188, 168), edge_of(stump, c, 0.5) * 0.6)
    # (round 3: the loose scrap of board that lay above the stump is gone, it read as a floating chunk; the two
    # noise draws it made are kept so the rest of the drawing stays as it was)
    ragged(c, blank_mask(c), rng, 1, 0.6, 30), nz(c, 8, 2, rng)
    # the base panel: bleached blue print with the lettering
    c.over(noise_rgb(c, rng, [(0, (92, 108, 136)), (1, (120, 134, 156))], 8, 3), base)
    wash(c, 0.35 * nz(c, 4, 3, rng), (176, 180, 182), base)
    c.over((214, 206, 186), vtext(c, 'STAY', 32, 94, 2.0, 1.9, 2.2, spacing=1.3) * base)
    c.over((214, 206, 186), vtext(c, 'PUFFY', 32, 107, 1.75, 1.65, 2.0, spacing=1.2) * base)
    c.over((176, 150, 110), vtext(c, 'MARSHMALLOWS', 32, 119.5, 0.62, 0.6, 0.7, spacing=1.3) * base)
    c.over((172, 168, 160), edge_of(base, c, 0.5) * 0.6)
    # the fold across the base, scuffs, water and grime
    c.mul(1 - 0.25 * np.exp(-((Y - 101 - (X - 32) * 0.05) / 0.7) ** 2) * base)
    for _ in range(6):
        sx, sy = rng.uniform(12, 52), rng.uniform(56, 122)
        c.mul(1 - 0.3 * c.mask().ellipse(sx - 3, sy - 6, sx + 3, sy + 6).arr() * nz(c, 30, 2, rng) * whole)
    stains(c, rng, 0.35, 3, bloom=(150, 128, 96), tide=(96, 76, 52), m=whole)
    c.a = c.a * whole
    _dirt_soft(c, rng, 0.25, 4)
    return hard_alpha(c.result())


# =====================================================================================
# PET PANIC: 22341 the tank wall, 22348 the shark pool's front, 22342 the fin, 22346 the kennels
# =====================================================================================

def _tank_glass(c, rng, x0, y0, x1, y1, state, level=0.3, crack=False):
    """One tank behind its glass, at its final-pixel box: 'murky' (green-brown water down from `level`, old
    waterline crusts above it), 'dry' (crust rings, a gravel bed, dead plastic weed), 'dark' (black-green water).
    Algae film, a dull reflection, crack lines if crack."""
    Y, X = YX(c)
    box = c.mask().rect(x0, y0, x1, y1).arr()
    hh = y1 - y0
    back = noise_rgb(c, rng, [(0, (40, 42, 38)), (1, (58, 58, 52))], 16, 3)
    c.over(back, box)
    gravel = box * (Y > y1 - 3.5)
    c.over(noise_rgb(c, rng, [(0, (70, 64, 54)), (1, (104, 96, 80))], 60, 2), gravel)
    if state == 'dry':
        for k in range(rng.integers(2, 4)):
            ly = y0 + hh * (0.15 + 0.22 * k + rng.uniform(-0.04, 0.04))
            c.over((126, 124, 108), box * np.exp(-((Y - ly) / 0.5) ** 2) * (0.4 + 0.4 * nz(c, 40, 2, rng)))
        weed = c.mask()
        for k in range(3):
            bx = rng.uniform(x0 + 3, x1 - 3)
            weed.line([(bx, y1 - 3), (bx + rng.uniform(-3, 3), y1 - 3 - rng.uniform(5, 10))], 0.8)
        c.over((84, 90, 74), weed.arr() * box)
        c.over((150, 150, 140), box * 0.18)                                   # dusty cloudy glass
    else:
        wl = y0 + hh * (level if state == 'murky' else 0.06)
        water = box * (Y >= wl)
        if state == 'murky':
            wc = noise_rgb(c, rng, [(0, (40, 50, 30)), (0.6, (66, 72, 40)), (1, (84, 86, 52))], 10, 3)
        else:
            wc = noise_rgb(c, rng, [(0, (20, 26, 20)), (1, (34, 40, 30))], 10, 3)
        c.over(wc, water * 0.92)
        c.over((44, 50, 32), water * np.clip((Y - wl) / max(1, y1 - wl), 0, 1) * 0.4)
        for k in range(2):                                                    # crust lines of older levels
            ly = wl - 1 - k * rng.uniform(2, 5)
            if ly > y0 + 1:
                c.over((140, 138, 116), box * np.exp(-((Y - ly) / 0.45) ** 2) * 0.7)
        c.over((110, 116, 82), box * np.exp(-((Y - wl) / 0.5) ** 2) * 0.6)
    algae = stretch(nz(c, 8, 3, rng), 0.45, 0.8) * box * np.clip((Y - y0) / hh + 0.2, 0, 1)
    c.over((70, 84, 46), algae * 0.5)
    refl = box * np.exp(-(((X - x0) - (Y - y0) * 0.6 - (x1 - x0) * 0.25) / 2.0) ** 2)
    c.over((150, 156, 150), refl * 0.18)
    if crack:
        px, py = rng.uniform(x0 + 6, x1 - 6), rng.uniform(y0 + 5, y1 - 6)
        cm = c.mask()
        for k in range(6):
            a = k * math.pi / 3 + rng.uniform(-0.3, 0.3)
            L = rng.uniform(5, 12)
            mx, my = px + L * 0.5 * math.cos(a + 0.2), py + L * 0.5 * math.sin(a + 0.2)
            cm.line([(px, py), (mx, my), (px + L * math.cos(a), py + L * math.sin(a))], 0.35)
        cm.circle(px, py, 0.9)
        c.over((190, 196, 186), cm.arr() * box * 0.7)


def _tank_frame(c, rng, x0, y0, x1, y1):
    fr = c.mask().rect(x0, y0, x1, y1).arr() - c.mask().rect(x0 + 2, y0 + 3, x1 - 2, y1 - 2).arr()
    c.over(noise_rgb(c, rng, [(0, (50, 50, 50)), (1, (70, 70, 68))], 30, 2), np.clip(fr, 0, 1))
    c.mul(1.25, c.mask().rect(x0, y0, x1, y0 + 0.6).arr())
    c.mul(0.8, c.mask().rect(x0 + 2, y1 - 2, x1 - 2, y1 - 1.4).arr())


@tex(22341, 'aquarium_wall', kind='wall')
def aquarium_wall():
    """PET PANIC's tank wall, 128x64, seamless: two rows of four tanks in a dark aluminium rack, abandoned for
    years: some murky green-brown with algae and a low waterline under crusted older ones, some dried out with
    mineral rings, gravel and dead plastic weed, one dead dark; two with cracked glass; faded price cards."""
    w, h = 128, 64
    rng = R(341)
    c = Canvas(w, h, bg=(50, 50, 50))
    plan = [('murky', 0.35, False), ('dry', 0, False), ('murky', 0.55, True), ('dark', 0, False),
            ('dry', 0, True), ('murky', 0.25, False), ('dark', 0, False), ('murky', 0.6, False)]
    for i, (st, lv, cr) in enumerate(plan):
        col_, row = i % 4, i // 4
        x0, y0 = col_ * 32, row * 32
        _tank_glass(c, rng, x0 + 2, y0 + 3, x0 + 30, y0 + 30, st, lv, cr)
        _tank_frame(c, rng, x0, y0, x0 + 32, y0 + 32)
        if i not in (3, 4):
            lx = x0 + 4 + rng.uniform(0, 14)
            rect(c, (150, 144, 124), lx, y0 + 30.4, lx + 7, y0 + 31.8)
    Y, X = YX(c)
    streaks(c, rng, 0.25, 32, colour=(0.75, 0.72, 0.66))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22348, 'shark_pool_front', kind='wall')
def shark_pool_front():
    """The front of PET PANIC's raised shark pool, 256x32, seamless (meant to fill the rim's height: units
    (2048, 192), bottom-aligned, 8 x 6 units a texel): two scratched acrylic viewing windows onto murky green
    water a hand below the top, between tiled piers carrying sun-faded printed placards, SHARK and DO NOT TAP
    THE GLASS (that one hanging askew, its corner torn); a dark tiled kick strip, algae, grime."""
    w, h = 256, 32
    rng = R(348)
    c = Canvas(w, h)
    Y, X = YX(c)
    tile_rgb = noise_rgb(c, rng, [(0, (86, 94, 90)), (1, (108, 116, 108))], 64, 2)
    c.put_rgb(tile_rgb)
    for ty in range(0, 33, 4):
        c.mul(0.9, c.mask().rect(0, ty - 0.3, w, ty + 0.3).arr())
    for tx in range(0, 257, 4):
        c.mul(0.92, c.mask().rect(tx - 0.3, 0, tx + 0.3, h).arr())
    c.over((60, 64, 60), c.mask().rect(0, 27, w, h).arr())
    c.over((118, 120, 112), c.mask().rect(0, 0, w, 2.5).arr())
    for (x0, x1) in ((2, 86), (130, 214)):
        _tank_glass(c, rng, x0 + 1, 4, x1 - 1, 26, 'murky', 0.18, crack=(x0 == 130))
        fr = c.mask().rect(x0, 3, x1, 27).arr() - c.mask().rect(x0 + 1, 4, x1 - 1, 26).arr()
        c.over((80, 84, 80), np.clip(fr, 0, 1))
        sc = c.mask()
        for _ in range(14):
            sx, sy = rng.uniform(x0 + 2, x1 - 2), rng.uniform(5, 25)
            sc.line([(sx, sy), (sx + rng.uniform(-6, 6), sy + rng.uniform(-1, 1))], 0.3)
        c.over((150, 156, 146), sc.arr() * 0.35)
    for (px, lines, tilt) in ((92, ('SHARK',), 0.0), (220, ('DO NOT TAP', 'THE GLASS'), 6.0)):
        def T(m):
            return rot_mask(c, m, px + 2, 6.5, tilt) if tilt else m
        pm = T(c.mask().rect(px, 5, px + 32, 23).arr())
        soft_shadow(c, pm, 0.8, 1.0, 3, 0.45)
        c.over(noise_rgb(c, rng, [(0, (150, 142, 122)), (1, (172, 164, 142))], 30, 2), pm)
        c.over((150, 92, 80), T(c.mask().rect(px, 5, px + 32, 7.5).arr()) * pm)
        if len(lines) == 1:
            tm = vtext(c, lines[0], px + 16, 10.5, 1.15, 1.45, 1.4, spacing=1.2)
        else:
            tm = np.maximum(vtext(c, lines[0], px + 16, 9.5, 0.62, 0.95, 0.85, spacing=1.2),
                            vtext(c, lines[1], px + 16, 16, 0.62, 0.95, 0.85, spacing=1.2))
        c.over((130, 60, 52), T(tm) * 0.85)
        wash(c, 0.3 * nz(c, 10, 2, rng), (176, 168, 150), pm)
        tear = ragged(c, T(c.mask().poly([(px + 24, 23), (px + 32, 23), (px + 32, 15)]).arr()), rng, 1, 0.5)
        if tilt:
            c.over(tile_rgb, tear * pm)
        for (sx, sy) in ((px + 2, 6.5), (px + 30, 6.5), (px + 2, 21.5), (px + 30, 21.5)):
            if tilt and (sx, sy) != (px + 2, 6.5):
                continue
            c.over((70, 64, 58), T(c.mask().circle(sx, sy, 0.55).arr()))
    streaks(c, rng, 0.3, 64, colour=(0.7, 0.72, 0.6), top=0)
    c.over((70, 84, 50), stretch(nz(c, 32, 3, rng), 0.55, 0.85) * np.clip((Y - 20) / 10, 0, 1) * 0.4)
    _dirt_soft(c, rng, 0.2, 8)
    return c.result()


@tex(22342, 'shark_fin', kind='sprite')
def shark_fin():
    """The prop fin in the shark pool, 32x32: a dark, scuffed rubber fin sitting low in the murky water (only its
    top third out), the waterline across its base, no ripple ring."""
    w = h = 32
    rng = R(342)
    c = Canvas(w, h)
    Y, X = YX(c)
    pts = [(9, 31), (13, 26), (17, 21.5), (21, 18.5), (23.5, 17.5)] + [(22.8, 20), (22.6, 23), (23.4, 27), (25, 31)]
    m = c.mask().poly(pts).arr()
    lit = relief(m, 10, 3)
    rubber = noise_rgb(c, rng, [(0, (52, 54, 56)), (1, (72, 74, 76))], 12, 3)
    c.over(rubber * (0.85 + 0.3 * lit)[..., None], m)
    c.over((96, 98, 96), np.clip(m - shift_mask(m, c.ss, c.ss), 0, 1) * 0.35)   # the lit leading edge
    sc = c.mask()
    for _ in range(5):
        sx, sy = rng.uniform(13, 23), rng.uniform(21, 29)
        sc.line([(sx, sy), (sx + rng.uniform(-2, 2), sy + rng.uniform(-1, 1))], 0.3)
    c.over((110, 110, 106), sc.arr() * m * 0.6)
    wet = m * np.clip((Y - 27.5) / 2.0, 0, 1)
    c.over((30, 36, 28), wet * 0.7)
    film = c.mask().rect(6, 30.4, 28, 32).arr()
    c.over((44, 52, 34), film * (0.5 + 0.3 * nz(c, 20, 2, rng)))
    c.a = c.a * np.clip(m + film * 0.0, 0, 1)
    return hard_alpha(c.result())


def _kennel(c, rng, x0, y0, state, label):
    """One kennel 32x32 at (x0, y0): a powder-coated steel frame, a barred door ('shut', 'open' swung out on its
    right hinges, 'hanging' from its top hinge only, 'gone'), a card holder (label: text, '' empty holder, None
    no holder), rust from the hinges and the latch, stains on the floor."""
    Y, X = YX(c)
    fx0, fy0, fx1, fy1 = x0 + 2, y0 + 6, x0 + 30, y0 + 30
    frame = c.mask().rect(x0, y0, x0 + 32, y0 + 32).arr()
    c.over(noise_rgb(c, rng, [(0, (112, 108, 96)), (1, (134, 130, 116))], 30, 2), frame)
    inside = c.mask().rect(fx0, fy0, fx1, fy1).arr()
    c.over(noise_rgb(c, rng, [(0, (52, 50, 46)), (1, (66, 62, 56))], 20, 2), inside)
    c.mul(0.82, c.mask().rect(fx0, fy0, fx1, fy0 + 3).arr())                   # the shadowed top inside
    floor = inside * (Y > fy1 - 4)
    c.over(noise_rgb(c, rng, [(0, (80, 74, 62)), (1, (104, 96, 80))], 40, 2), floor)
    if state != 'shut':
        paper = (nz(c, 50, 2, rng) > 0.6) * floor
        c.over((150, 146, 128), paper * 0.8)
        if state == 'open':
            ell(c, (110, 112, 112), fx0 + 6, fy1 - 4.5, fx0 + 13, fy1 - 2)
            ell(c, (70, 72, 72), fx0 + 7, fy1 - 4.2, fx0 + 12, fy1 - 2.8)
    bevel(c, fx0, fy0, fx1, fy1, -0.2)

    def bars(x_a, x_b, ya, yb, n=7, skew=0.0, k=1.0):
        bm = c.mask()
        for j in range(n):
            t = (j + 0.5) / n
            xa = x_a + (x_b - x_a) * t
            bm.line([(xa, ya + skew * t), (xa, yb - skew * t)], 0.75)
        bm.line([(x_a, ya + 0.6), (x_b, ya + 0.6 + skew)], 1.0).line([(x_a, yb - 0.6), (x_b, yb - 0.6 - skew)], 1.0)
        bm.line([(x_a, (ya + yb) / 2), (x_b, (ya + yb) / 2)], 0.8)
        m = bm.arr()
        c.over((0, 0, 0), blur(shift_mask(m, c.ss, c.ss), 2) * 0.3)
        c.over(noise_rgb(c, rng, [(0, (124, 124, 120)), (1, (150, 150, 144))], 30, 2) * k, m)
        return m
    if state == 'shut':
        bars(fx0 + 0.5, fx1 - 0.5, fy0 + 0.5, fy1 - 0.5)
    elif state == 'open':
        dm = c.mask().poly([(fx1 + 0.3, fy0), (fx1 + 9, fy0 - 2.2), (fx1 + 9, fy1 + 2.2), (fx1 + 0.3, fy1)]).arr()
        c.over((0, 0, 0), blur(shift_mask(dm, 2 * c.ss, c.ss), 4) * 0.35)
        c.over((44, 42, 40), dm * 0.55)
        bars(fx1 + 0.3, fx1 + 9, fy0, fy1, n=4, skew=-2.2, k=0.85)
        c.over((150, 148, 140), c.mask().line([(fx1 + 9, fy0 - 2.2), (fx1 + 9, fy1 + 2.2)], 1.1).arr())
    elif state == 'hanging':
        m = bars(fx0 + 0.5, fx1 - 0.5, fy0 + 0.5, fy1 - 0.5)
        c.over(noise_rgb(c, rng, [(0, (52, 50, 46)), (1, (66, 62, 56))], 20, 2), m)
        bm = rot_mask(c, m, fx1 - 1, fy0 + 1, 9)
        c.over((0, 0, 0), blur(shift_mask(bm, c.ss, c.ss), 2) * 0.3)
        c.over(noise_rgb(c, rng, [(0, (118, 116, 110)), (1, (146, 144, 138))], 30, 2), bm)
    hinges = [(fx1 + 0.4, fy0 + 3), (fx1 + 0.4, fy1 - 3)]
    rust_runs(c, rng, hinges + [(fx0 - 0.4, (fy0 + fy1) / 2)], length=8, k=0.55, width=0.7)
    c.over((128, 104, 60), inside * stretch(nz(c, 10, 3, rng), 0.6, 0.85) * (Y > fy1 - 6) * 0.35)
    if label is not None:
        hm = c.mask().rect(x0 + 8, y0 + 0.2, x0 + 24, y0 + 5.2).arr()
        c.over((84, 82, 76), hm)
        c.mul(1.2, c.mask().rect(x0 + 8, y0 + 0.2, x0 + 24, y0 + 0.8).arr())
        if label:
            cm = c.mask().rect(x0 + 8.8, y0 + 1, x0 + 23.2, y0 + 4.6).arr()
            c.over((168, 160, 138), cm)
            c.over((110, 72, 62), vtext(c, label, x0 + 16, y0 + 1.6, 0.55, 0.42, 0.55, spacing=1.2) * 0.85)


@tex(22346, 'kennel_wall')
def kennel_wall():
    """PET PANIC's kennel block face, 64x64 (512 x 512 units): four kennels, varied and neglected: one shut, one
    door swung open (an empty bowl and shredded paper inside), one hanging from its top hinge, one with no door at
    all; card holders empty, one card left (SOLD), one holder gone; rust from the hinges, stained floors."""
    w = h = 64
    rng = R(346)
    c = Canvas(w, h)
    for (x0, y0, st, lab) in ((32, 0, 'gone', 'SOLD'), (0, 32, 'hanging', None), (32, 32, 'shut', ''),
                              (0, 0, 'open', '')):
        _kennel(c, rng, x0, y0, st, lab)
    Y, X = YX(c)
    streaks(c, rng, 0.3, 24, colour=(0.72, 0.68, 0.62))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


# =====================================================================================
# BYTE SHACK: 22291 the TV shelves, 22295 the boombox's front
# =====================================================================================

def _crt(c, rng, x0, y0, x1, y1, case, screen='dead', crack=False):
    """A CRT set standing on a shelf at y1: a dusty cabinet (wood, black, silver or beige plastic), no outline:
    its edges come from tone; the screen dead dark glass with a faint convex reflection, cracked, or dim static."""
    Y, X = YX(c)
    body = {'wood': ((92, 66, 44), (112, 84, 58)), 'black': ((40, 40, 42), (54, 54, 56)),
            'silver': ((104, 106, 110), (126, 128, 132)), 'beige': ((118, 112, 96), (140, 134, 116))}[case]
    m = rr_mask(c, x0, y0, x1, y1, 1.5)
    c.over((0, 0, 0), blur(shift_mask(m, c.ss, 0), 3) * 0.4)
    c.over(noise_rgb(c, rng, [(0, body[0]), (1, body[1])], 40, 2, cy=8 if case == 'wood' else None), m)
    lit = relief(m, 6, 2)
    c.mul(1 + 0.18 * lit, m)
    c.over((150, 146, 136), np.clip(m - shift_mask(m, 0, c.ss), 0, 1) * 0.45)         # dust on the top
    side = x1 - x0 >= 26
    sx0, sy0 = x0 + 2, y0 + 2
    sx1, sy1 = (x1 - 7, y1 - 2.5) if side else (x1 - 2, y1 - 5)
    bez = rr_mask(c, sx0 - 0.8, sy0 - 0.8, sx1 + 0.8, sy1 + 0.8, 2)
    c.mul(0.72, bez)
    scr = rr_mask(c, sx0, sy0, sx1, sy1, 2.2)
    if screen == 'static':
        v = np.repeat(np.repeat(rng.integers(40, 120, (c.h, c.w)), c.ss, 0), c.ss, 1).astype(float)
        st = np.stack([v, v, v * 1.02], -1) * (0.85 + 0.15 * (np.floor(Y * 2) % 2))[..., None]
        c.over(st, scr)
    else:
        glass = noise_rgb(c, rng, [(0, (24, 28, 28)), (1, (36, 40, 40))], 20, 2)
        c.over(glass, scr)
        cx, cy = sx0 + (sx1 - sx0) * 0.3, sy0 + (sy1 - sy0) * 0.3
        d = np.sqrt(((X - cx) / (sx1 - sx0)) ** 2 + ((Y - cy) / (sy1 - sy0)) ** 2)
        c.over((86, 92, 92), scr * np.exp(-(d / 0.28) ** 2) * 0.35)
        c.over((110, 116, 114), scr * np.exp(-(((X - sx0) - (Y - sy0) * 0.8 - (sx1 - sx0) * 0.55) / 0.8) ** 2) * 0.2)
        c.over((120, 116, 108), scr * stretch(nz(c, 30, 2, rng), 0.5, 0.9) * 0.25)               # dust film
    if crack:
        px, py = rng.uniform(sx0 + 3, sx1 - 3), rng.uniform(sy0 + 2, sy1 - 3)
        cm = c.mask()
        for k in range(7):
            a = k * 2 * math.pi / 7 + rng.uniform(-0.3, 0.3)
            L = rng.uniform(3, 9)
            cm.line([(px, py), (px + L * 0.5 * math.cos(a + 0.25), py + L * 0.5 * math.sin(a + 0.25)),
                     (px + L * math.cos(a), py + L * math.sin(a))], 0.3)
        cm.circle(px, py, 0.8)
        c.over((150, 154, 150), cm.arr() * scr * 0.7)
    if side:
        for k in range(2):
            circ(c, tuple(v * 0.7 for v in body[0]), x1 - 3.5, sy0 + 2 + k * 4, 1.3)
            circ(c, (150, 146, 138), x1 - 3.8, sy0 + 1.7 + k * 4, 0.6, 0.7)
        for gy in np.arange(sy0 + 10, sy1 - 1, 1.5):
            c.mul(0.82, c.mask().rect(x1 - 6, gy, x1 - 1.5, gy + 0.6).arr())
    else:
        for k in range(2):
            circ(c, (140, 136, 128), x1 - 3 - k * 3.5, y1 - 2.5, 0.7, 0.7)
        for gx in np.arange(x0 + 3, x0 + (x1 - x0) * 0.45, 1.5):
            c.mul(0.82, c.mask().rect(gx, y1 - 4, gx + 0.6, y1 - 1.5).arr())


@tex(22291, 'tv_wall', kind='wall')
def tv_wall():
    """BYTE SHACK's TV shelves, 128x64, seamless (the goods face of a shelf notch): two dusty particle-board
    shelves of CRT sets in wood, black, silver and beige cabinets, long dead: dark glass with a faint reflection,
    three screens cracked, none lit; a small faded DUKE TV poster curling off the lower shelf's lip."""
    w, h = 128, 64
    rng = R(291)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (34, 30, 28)), (1, (46, 42, 38))], 16, 3))
    rows = ((2, 28, [(1, 30, 'wood', 'dead', False), (33, 55, 'silver', 'dead', True), (58, 93, 'black', 'dead', False),
                     (96, 126, 'beige', 'dead', False)]),
            (34, 60, [(2, 26, 'black', 'dead', True), (29, 63, 'wood', 'dead', False), (66, 92, 'silver', 'dead', False),
                      (95, 127, 'black', 'dead', True)]))
    for (ytop, ybot, sets) in rows:
        for (x0, x1, case, scr, cr) in sets:
            top = ybot - (x1 - x0) * 0.72 - rng.uniform(0, 2)
            _crt(c, rng, x0, max(ytop, top), x1, ybot, case, scr, cr)
        plank = c.mask().rect(0, ybot, w, ybot + 3.5).arr()
        c.over(noise_rgb(c, rng, [(0, (96, 86, 70)), (1, (120, 110, 90))], 50, 2, cy=4), plank)
        c.mul(1.2, c.mask().rect(0, ybot, w, ybot + 0.7).arr())
        c.mul(0.7, c.mask().rect(0, ybot + 3, w, ybot + 3.5).arr())
    pm = c.mask().poly([(70, 63.5), (82, 63), (82.5, 60.5), (71, 60.8)]).arr()
    pm = rot_mask(c, c.mask().rect(70, 56, 81, 63.5).arr(), 70, 56, -6)
    c.over((150, 140, 116), pm)
    c.over((140, 70, 60), vtext(c, 'DUKE', 75.5, 57, 0.42, 0.42, 0.55, spacing=1.2) * pm * 0.8)
    c.over((90, 80, 70), vtext(c, 'TV', 75.5, 60.2, 0.42, 0.38, 0.5, spacing=1.2) * pm * 0.8)
    curl = rot_mask(c, c.mask().poly([(77, 63.5), (81, 63.5), (81, 59.5)]).arr(), 70, 56, -6)
    c.over((176, 168, 146), curl)
    c.over((210, 196, 140), rot_mask(c, c.mask().rect(73, 55.4, 78, 56.8).arr(), 70, 56, -6) * 0.5)
    streaks(c, rng, 0.25, 32, colour=(0.75, 0.72, 0.68))
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


@tex(22295, 'boombox', kind='sprite')
def boombox():
    """A big 80s boombox's front face, 64x32, opaque (for a small sector block): dusty silver-grey plastic gone
    beige, two perforated speaker grilles (the left one dented in, the cone torn behind), the cassette door in
    smoked plastic, a dead level meter, the row of piano keys along the top, scratches; no outlines."""
    w, h = 64, 32
    rng = R(295)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (106, 104, 98)), (1, (128, 124, 116))], 24, 3))
    c.mul(1.0 + 0.12 * np.clip(1 - Y / 16, 0, 1) - 0.18 * np.clip((Y - 24) / 8, 0, 1))
    keys = c.mask()
    for k in range(7):
        keys.rect(20 + k * 3.5, 0.6, 22.8 + k * 3.5, 3.6)
    km = keys.arr()
    c.over((70, 68, 66), km)
    c.mul(1.25, km * (Y < 1.4))
    c.mul(0.82, c.mask().rect(0, 4, w, 4.6).arr())
    for (sx, dented) in ((13.5, True), (50.5, False)):
        rim = c.mask().circle(sx, 18, 11.4).arr()
        c.mul(1 + 0.25 * relief(rim, 6, 2), rim)
        g = c.mask().circle(sx, 18, 10.2).arr()
        r = np.sqrt((X - sx) ** 2 + (Y - 18) ** 2)
        grille = noise_rgb(c, rng, [(0, (62, 62, 60)), (1, (78, 76, 72))], 30, 2)
        grille *= (0.8 + 0.2 * np.clip(r / 10, 0, 1) + 0.08 * np.cos(r * 1.3))[..., None]
        holes = ((np.floor(X / 1.0) % 2 == 0) & (np.floor(Y / 1.0) % 2 == 0))
        c.over(grille * np.where(holes, 0.88, 1.0)[..., None], g)
        c.mul(0.8, c.mask().circle(sx, 18, 3.2).arr())
        c.mul(1.15, c.mask().circle(sx - 0.6, 17.4, 1.6).arr())
        if dented:
            dm = c.mask().ellipse(sx - 6, 12.5, sx + 1.5, 21).arr() * g
            c.mul(1 - 0.25 * blur(dm, 6) * (1 + 0.6 * relief(dm, 8, -3)))
            tear = ragged(c, c.mask().poly([(sx - 4.5, 15.5), (sx - 1, 15), (sx - 1.5, 18.5), (sx - 4, 19)]).arr(), rng, 1, 0.5)
            c.over((40, 38, 36), tear * g * 0.85)
            c.over((120, 118, 112), edge_of(tear, c, 0.4) * g * 0.8)
    door = c.mask().rect(26.5, 9, 37.5, 25).arr()
    c.over(noise_rgb(c, rng, [(0, (48, 46, 44)), (1, (62, 60, 56))], 20, 2), door)
    c.over((92, 88, 80), c.mask().rect(28, 12, 36, 15.5).arr() * 0.8)            # the cassette's label
    c.over((34, 32, 30), c.mask().rect(29, 16.5, 35, 18.5).arr() * 0.8)          # its tape window
    c.over((120, 124, 122), door * np.exp(-(((X - 26.5) - (Y - 9) * 0.5 - 2) / 0.9) ** 2) * 0.35)
    c.over((54, 52, 50), c.mask().rect(26.5, 5.8, 37.5, 8).arr())             # dead level meter
    for k in range(5):
        c.over((80, 76, 70), c.mask().rect(27.5 + k * 2, 6.4, 28.6 + k * 2, 7.4).arr() * 0.8)
    c.over((150, 146, 136), vtext(c, 'STEREO', 32, 26.6, 0.34, 0.4, 0.45, spacing=1.4) * 0.6)
    sc = c.mask()
    for _ in range(12):
        sx, sy = rng.uniform(1, 63), rng.uniform(5, 31)
        a, L = rng.uniform(-0.6, 0.6), rng.uniform(1.5, 4)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.3)
    c.over((150, 146, 138), sc.arr() * 0.35)
    wash(c, 0.22 * stretch(nz(c, 6, 3, rng), 0.3, 0.8), (140, 132, 116))       # dust
    c.mul(1.15, c.mask().rect(0, 0, w, 0.7).arr())
    c.mul(0.75, c.mask().rect(0, h - 0.8, w, h).arr())
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


# =====================================================================================
# SPIN CITY: 22410 / 22458 the LP walls, 22412 the bin tops
# =====================================================================================

SLEEVE_BG = [(150, 52, 44), (196, 160, 70), (60, 86, 120), (36, 34, 36), (214, 206, 186), (70, 110, 86),
             (126, 80, 120), (190, 110, 60), (88, 72, 112), (130, 130, 128), (64, 120, 124), (160, 70, 82)]
WORDS = ['VEX', 'ORB', 'DUSK', 'KRAK', 'MOLE', 'NOVA', 'RIOT', 'ZED', 'HALO', 'MUD', 'LUX', 'FUZZ', 'ECHO', 'JADE',
         'KILN', 'OPAL', 'SOMA', 'TIDE', 'VOID', 'WREN', 'YAWN', 'AXIS', 'BLOC', 'COIL']


def _sleeve(c, rng, x, y, s, style, bg, word):
    """One face-out record sleeve, s pixels square at (x, y) (final px), in one of several 80s/90s styles:
    'type' (plain colour and a band name), 'photo' (an out-of-focus colour photo with a title strip), 'geo'
    (overlapping flat shapes, Swiss style), 'inner' (a paper inner sleeve, the label showing through its hole),
    'split' (two-tone with a rule and the title).  Sun-faded and dusty afterwards by the caller."""
    m = c.mask().rect(x, y, x + s, y + s).arr()
    c.over(bg, m)
    hs = s / 2
    if style == 'photo':
        pc = Canvas(int(s), int(s))
        Yp, Xp = np.mgrid[0:pc.H, 0:pc.W] / pc.ss
        base = ramp(Yp / s, [(0, SLEEVE_BG[int(rng.integers(0, 12))]), (1, SLEEVE_BG[int(rng.integers(0, 12))])])
        pc.put_rgb(base)
        for _ in range(4):
            bx, by, br = rng.uniform(0, s), rng.uniform(0, s), rng.uniform(1.5, 4)
            pc.over(SLEEVE_BG[int(rng.integers(0, 12))], blur(pc.mask().circle(bx, by, br).arr(), 6) * 0.8)
        img = pc.result()[..., :3].astype(float)
        full = np.zeros((c.h, c.w, 3))
        ix, iy = int(round(x)), int(round(y))
        hh, ww = img.shape[:2]
        full[iy:iy + hh, ix:ix + ww] = img[:max(0, c.h - iy), :max(0, c.w - ix)]
        c.over(up_rgb(full, c), m)
        c.over((200, 196, 184), c.mask().rect(x, y, x + s, y + 3).arr())
        ptext(c, word, x + hs, y + 0.2, (60, 56, 54), align='center', a=0.7) if s >= 12 else None
    elif style == 'type':
        ink = (226, 220, 204) if sum(bg) < 360 else (40, 38, 40)
        ptext(c, word, x + hs, y + s * 0.3, ink, align='center')
        c.over(ink, c.mask().rect(x + 2, y + s * 0.3 + 6.5, x + s - 2, y + s * 0.3 + 7).arr() * 0.6)
    elif style == 'geo':
        for _ in range(3):
            colr = SLEEVE_BG[int(rng.integers(0, 12))]
            k = rng.integers(0, 3)
            if k == 0:
                c.over(colr, c.mask().circle(x + rng.uniform(2, s - 2), y + rng.uniform(2, s - 2), rng.uniform(2, 4.5)).arr() * m)
            elif k == 1:
                x0, y0 = x + rng.uniform(0, s - 4), y + rng.uniform(0, s - 4)
                c.over(colr, c.mask().rect(x0, y0, x0 + rng.uniform(3, 8), y0 + rng.uniform(2, 6)).arr() * m)
            else:
                o = rng.uniform(-s / 2, s / 2)
                c.over(colr, c.mask().poly([(x + o, y + s), (x + o + 3, y + s), (x + o + 3 + s, y), (x + o + s, y)]).arr() * m)
    elif style == 'inner':
        c.over((196, 190, 174), m)
        circ(c, SLEEVE_BG[int(rng.integers(0, 12))], x + hs, y + hs, s * 0.22)
        circ(c, (30, 28, 28), x + hs, y + hs, 0.6)
    elif style == 'split':
        c.over(SLEEVE_BG[int(rng.integers(0, 12))], c.mask().rect(x, y + s * 0.62, x + s, y + s).arr())
        c.over((210, 204, 190), c.mask().rect(x, y + s * 0.6, x + s, y + s * 0.62 + 0.5).arr())
        ptext(c, word[:3], x + 1.5, y + 1.5, (210, 204, 190) if sum(bg) < 360 else (40, 38, 40), a=0.85)
    c.mul(0.82, edge_of(m, c, 0.4))
    return m


def _lp_gaps(c, spans, y0, cols, seed):
    """Round 3: where records were taken from a spine shelf: the bin's back in shade, dust on its floor, and in
    each gap a record left leaning across it or, where the gap is long enough, lying flat."""
    r = R(seed)
    for (a, b) in spans:
        g = c.mask().rect(a, y0, b, y0 + 18).arr()
        c.over((34, 31, 32), g * c.mask().rect(a, y0 + 6, b, y0 + 18).arr())
        c.over((86, 80, 74), c.mask().rect(a, y0 + 17.2, b, y0 + 18).arr() * 0.5)
        colr = tuple(col(cols[int(r.integers(0, len(cols)))]) * r.uniform(0.85, 1.05))
        if b - a >= 16.5 and r.random() < 0.6:
            x = a + r.uniform(0.3, b - a - 16.2)
            c.over(colr, c.mask().rect(x, y0 + 16.5, x + 16, y0 + 18).arr())
            c.mul(1.15, c.mask().rect(x, y0 + 16.6, x + 16, y0 + 17).arr())
            if b - x - 16 > 2.5:                                             # and one leaning on the side
                d = min(b - x - 16 - 1, 5.0)
                c.over(tuple(col(cols[int(r.integers(0, len(cols)))])),
                       c.mask().poly([(b, y0 + 18), (b - 1.0, y0 + 18), (b - 1.0 - d, y0 + 3.4), (b - d, y0 + 3.0)]).arr())
        else:
            d = min(b - a - 1.5, 9.0)
            c.over(colr, c.mask().poly([(b, y0 + 18), (b - 1.1, y0 + 18), (b - 1.1 - d, y0 + 3.2 + d * 0.15),
                                        (b - d, y0 + 2.8 + d * 0.15)]).arr())
            c.mul(0.8, c.mask().poly([(b - 1.1, y0 + 18), (b - 0.5, y0 + 18), (b - 0.5 - d, y0 + 3 + d * 0.15),
                                      (b - 1.1 - d, y0 + 3.2 + d * 0.15)]).arr())


def up_rgb(a, c):
    return np.repeat(np.repeat(a, c.ss, 0), c.ss, 1)


def _lp_wall(seed, plan, gone=(), gaps=None):
    """SPIN CITY's LP shelving, 64x128 (512 x 1024 units, ceiling to floor), seamless across: a dark band, two
    ledges of face-out sleeves (plan: per slot a style, 'empty' or 'tilt:<style>'), three shelves of spines with
    gaps and leaning records, a cabinet below; everything sun-faded, dusty and muted.  Round 3, for the looted
    wall: gone, slots whose sleeve has been taken (still drawn off-canvas, so the rest match the stocked wall);
    gaps, per spine shelf a list of (x0, x1) where the records have been taken (see _lp_gaps)."""
    w, h = 64, 128
    rng = R(seed)
    c = Canvas(w, h)
    gone_at = []
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (50, 46, 50)), (1, (64, 58, 62))], 4, 3))
    c.over((30, 28, 30), c.mask().rect(0, 0, w, 5).arr())
    c.over((86, 64, 92), c.mask().rect(0, 5, w, 9).arr())
    c.mul(1.25, c.mask().rect(0, 5, w, 5.8).arr())
    wood_l, wood_d = (118, 92, 68), (70, 52, 38)
    k = 0
    for row, y in enumerate((12, 30)):
        for slot in range(4):
            style = plan[k]
            k += 1
            x0 = 2.5 + slot * 16
            if style == 'empty':
                c.mul(0.85, c.mask().rect(x0 - 0.5, y, x0 + 13.5, y + 13).arr())
                continue
            tilt = style.startswith('tilt:')
            style = style.split(':')[-1]
            bg = SLEEVE_BG[int(rng.integers(0, 12))]
            word = WORDS[int(rng.integers(0, len(WORDS)))]
            sc = Canvas(w, h)
            sm = _sleeve(sc, rng, x0, y, 13, style, bg, word)
            if tilt:
                sm = rot_mask(sc, sm, x0 + 13, y + 13, -14)
                sc.rgb = np.stack([rot_mask(sc, sc.rgb[..., i], x0 + 13, y + 13, -14) for i in range(3)], -1)
                sc.rgb = sc.rgb / np.maximum(sm[..., None], 1e-3)
            if k - 1 in gone:
                gone_at.append((x0, y))
                continue
            soft_shadow(c, sm, 0.8, 0.8, 3, 0.4)
            c.over(sc.rgb, sm)
        c.over(wood_l, c.mask().rect(0, y + 13, w, y + 14.2).arr())
        c.over(wood_d, c.mask().rect(0, y + 14.2, w, y + 15.5).arr())
    # sun fade and dust over the sleeves: reds and yellows go first
    sl = c.mask().rect(0, 10, w, 45).arr()
    desat(c, 0.35, sl)
    wash(c, 0.22 * (0.5 + 0.8 * nz(c, 4, 3, rng)), (176, 180, 186), sl)
    tint(c, sl * 0.3, (0.9, 0.95, 1.06))
    for (x0, y) in gone_at:                       # a sleeve taken: the backing it kept from the sun and dust
        gm = c.mask().rect(x0, y, x0 + 13, y + 13).arr()
        c.mul(0.8, blur(gm, 2))
        tint(c, gm * 0.5, (1.06, 0.98, 1.04))
        c.mul(0.82, c.mask().rect(x0, y + 13, x0 + 13, y + 13.6).arr())
        c.over((150, 146, 138), c.mask().rect(x0 + 9.5, y + 0.6, x0 + 12.4, y + 2.0).arr() * 0.55)   # its price tag, left
    spine_cols = [(36, 34, 36), (60, 56, 54), (150, 144, 132), (110, 64, 56), (70, 84, 104), (120, 110, 80),
                  (84, 70, 90), (52, 70, 62), (180, 172, 156), (96, 90, 86)]
    for si, y0 in enumerate((50, 70, 90)):
        c.over((22, 20, 22), c.mask().rect(0, y0, w, y0 + 18).arr())
        x = 0.0
        gap_at = rng.uniform(4, 54)
        while x < w:
            if gap_at <= x < gap_at + rng.uniform(5, 9):
                lean = c.mask().poly([(x, y0 + 18), (x + 1.1, y0 + 18), (x + 6.5, y0 + 3.5), (x + 5.4, y0 + 3)]).arr()
                c.over(spine_cols[int(rng.integers(0, 10))], lean)
                x += 7.5
                continue
            wd = rng.choice([0.7, 0.9, 1.1])
            colr = col(spine_cols[int(rng.integers(0, 10))]) * rng.uniform(0.85, 1.1)
            hgt = rng.uniform(15.2, 17.3)
            taken = gaps is not None and any(a <= x < b for a, b in gaps[si])
            if w - x > 0.5 and not taken:
                c.over(tuple(colr), c.mask().rect(x, y0 + 18 - hgt, min(w, x + wd), y0 + 18).arr())
            x += wd + 0.12
        if gaps is not None:
            _lp_gaps(c, gaps[si], y0, spine_cols, seed * 10 + si)
        for dx in rng.uniform(4, 60, 2):
            c.over((150, 146, 138), c.mask().rect(dx, y0 - 1, dx + 1.2, y0 + 18).arr())
        c.over(wood_l, c.mask().rect(0, y0 + 18, w, y0 + 19).arr())
        c.over(wood_d, c.mask().rect(0, y0 + 19, w, y0 + 20).arr())
        c.mul(0.8, c.mask().rect(0, y0, w, y0 + 2.5).arr())
    cab = c.mask().rect(0, 110, w, 126).arr()
    c.over(noise_rgb(c, rng, [(0, (78, 58, 42)), (1, (100, 76, 56))], 6, 3, cy=24), cab)
    for xx in (0, 32):
        c.mul(0.7, c.mask().rect(xx, 110, xx + 0.8, 126).arr())
        c.over((130, 120, 96), c.mask().rect(xx + 14, 117, xx + 18, 118).arr())
    c.mul(0.75, c.mask().rect(0, 110, w, 111).arr())
    c.over((22, 20, 20), c.mask().rect(0, 126, w, 128).arr())
    streaks(c, rng, 0.25, 16, colour=(0.75, 0.72, 0.68))
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


@tex(22410, 'lp_wall')
def lp_wall():
    """SPIN CITY's LP wall, face A (see _lp_wall): sleeves in mixed styles, one slot empty, one sleeve slumped."""
    return _lp_wall(410, ['type', 'photo', 'empty', 'geo', 'inner', 'tilt:split', 'photo', 'type'])


@tex(22458, 'lp_wall_b', kind='wall')
def lp_wall_b():
    """SPIN CITY's LP wall, face B, to alternate with 22410 between bays: other sleeves, two slots empty."""
    return _lp_wall(458, ['geo', 'empty', 'split', 'photo', 'type', 'inner', 'empty', 'tilt:photo'])


REC_TONES = [(150, 70, 60), (70, 92, 130), (176, 150, 90), (84, 118, 88), (150, 140, 128), (124, 84, 112),
             (66, 66, 72), (180, 128, 80), (196, 188, 170), (40, 40, 44), (120, 46, 50), (96, 136, 150),
             (160, 160, 120), (110, 96, 84), (190, 160, 150), (60, 84, 70), (140, 110, 60), (88, 72, 100),
             (170, 90, 100), (210, 200, 180), (100, 110, 120), (130, 60, 40)]
REC_TITLES = ['GREATEST HITS', 'LIVE', 'VOL 2', 'NIGHT SHIFT', 'STEREO', 'BEST OF', 'GOLD', 'SIDE A', 'REMIX',
              'TOUR 85', 'DANCE MIX', 'METAL', 'RADIO', 'LOVE SONGS', 'POWER', 'HITS 84', 'COUNTRY', 'JAZZ',
              'SOUL', '12 INCH', 'DOUBLE LP', 'ORIGINAL', 'SOUNDTRACK', 'NEW WAVE', 'THE SINGLES', 'ENCORE']


@tex(22412, 'bin_top')
def bin_top():
    """Records standing in a crate bin seen from above, 64x64 floor: the sleeves' top edges run down the picture
    (across the bin's short side as the map lays the floor), each sleeve its own faded colour and layout (plain,
    split, a band, a white border), most showing only an edge, some leaning forward to show a strip of cover with
    what is left of a title, a few flopped right over (more cover, a title line); gaps, a lettered divider card,
    ring wear and dust.  Lettering only, no pictures."""
    w, h = 64, 64
    rng = R(412)
    c = Canvas(w, h, bg=(26, 24, 24))
    Y, X = YX(c)
    used = []
    y = 0.0
    k = 0
    while y < h - 0.3:
        left = h - y
        r = rng.random()
        if k % 17 == 9 and left > 5:                                        # a divider card, lettered
            e = 3.6
            m = c.mask().rect(0, y, w, y + e).arr()
            c.over((168, 162, 146), m)
            c.mul(1.15, c.mask().rect(0, y, w, y + 0.4).arr())
            letter = 'ABCDEFGHJKLMNPRSTW'[int(rng.integers(0, 18))]
            lx = rng.uniform(14, 50)
            c.over((70, 64, 58), vtext(c, letter, lx, y + 0.5, 0.62, 0.45, 0.55) * 0.8)
            c.mul(0.7, c.mask().rect(0, y + e - 0.4, w, y + e).arr())
            y += e
        elif r < 0.07 or left < 0.75:                                       # a gap: the crate's floor
            y += min(left, rng.uniform(0.8, 2.2))
        else:
            if r < 0.5:
                e = rng.uniform(0.7, 1.4)                                   # just the sleeve's edge
            elif r < 0.88:
                e = rng.uniform(1.6, 3.4)                                   # leaning: a strip of cover
            else:
                e = rng.uniform(4.6, 7.0)                                   # flopped over: more of the cover
            if left - e < 0.7:
                e = left
            ci = int(rng.integers(0, len(REC_TONES)))
            while ci in used[-3:]:
                ci = int(rng.integers(0, len(REC_TONES)))
            used.append(ci)
            base = col(REC_TONES[ci]) * rng.uniform(0.85, 1.08)
            m = c.mask().rect(0, y, w, y + e).arr()
            c.over(tuple(base), m)
            lay = rng.integers(0, 5)
            if e > 1.5:
                if lay == 1:                                                # split cover
                    sx = rng.uniform(10, 54)
                    c2 = col(REC_TONES[int(rng.integers(0, len(REC_TONES)))])
                    c.over(tuple(c2), c.mask().rect(sx, y, w if rng.random() < 0.5 else sx + rng.uniform(6, 14), y + e).arr())
                elif lay == 2:                                              # a band near the top
                    c.over(tuple(np.minimum(base * 0.6 + 70, 255)), c.mask().rect(0, y + 0.6, w, y + 1.4).arr())
                elif lay == 3:                                              # white border
                    c.over((200, 194, 180), c.mask().rect(0, y, w, y + 0.55).arr())
                if e > 2.6 and rng.random() < 0.85:                         # what is left of a title
                    title = REC_TITLES[int(rng.integers(0, len(REC_TITLES)))]
                    shh = min(0.5, (e - 1.2) / 6.0) if e < 4.5 else rng.uniform(0.55, 0.75)
                    sww = shh * rng.uniform(0.85, 1.1)
                    tw = (len(title) * 4 + (len(title) - 1) * 1.3) * sww
                    tx = rng.uniform(4 + tw / 2, max(5 + tw / 2, w - 4 - tw / 2))
                    lum = base.mean()
                    ink = (36, 34, 32) if lum > 120 else (206, 198, 180)
                    tm = vtext(c, title, tx, y + (e - 6 * shh) * 0.5 + 0.2, sww, shh, max(0.35, shh * 0.8), spacing=1.3)
                    gone = (nz(c, 24, 2, rng) > 0.68).astype(float)
                    c.over(ink, tm * m * (1 - gone) * 0.8)
                if rng.random() < 0.3:                                      # price sticker
                    px = rng.uniform(4, 60)
                    c.over((200, 196, 176), c.mask().rect(px, y + 0.3, px + 2.2, y + min(e, 1.8)).arr() * 0.9)
            c.mul(1.22, c.mask().rect(0, y, w, y + 0.35).arr())             # the lit top edge
            c.mul(0.68, c.mask().rect(0, y + e - max(0.25, min(0.5, e * 0.35)), w, y + e).arr())   # the next one's shade
            y += e
        k += 1
    c.mul(0.86 + 0.24 * nz(c, 4, 3, rng, cy=1))
    ring = (nz(c, 40, 2, rng) > 0.68) * 1.0                                 # ring wear and scuffs
    c.over((176, 170, 156), ring * 0.22)
    stick = speckle(c.W, c.H, 0.0006, rng)
    c.over((176, 170, 150), blur(stick.astype(float), 3) * 3)
    desat(c, 0.35)
    wash(c, 0.14 * stretch(nz(c, 6, 2, rng), 0.3, 0.8), (150, 146, 138))   # dust
    _dirt_soft(c, rng, 0.15, 4)
    return np.ascontiguousarray(c.result().transpose(1, 0, 2))


# =====================================================================================
# SUGAR RUSH: 22287 jar shelf face, 22288 loose candy in bins, 22446 spilled candy, 22465 a smashed jar
# =====================================================================================

SWEETS = [(196, 60, 64), (214, 184, 70), (70, 112, 176), (84, 158, 92), (214, 124, 58), (222, 216, 204),
          (160, 82, 168), (226, 150, 170), (110, 60, 44), (40, 34, 36)]


def _faded(colr, k=0.25, to=(150, 146, 140)):
    return tuple(col(colr) * (1 - k) + col(to) * k)


def _pieces(c, rng, region, n, kinds, rmin=0.7, rmax=1.2, shade_k=0.35, palette=None):
    """n small sweets (balls, beans, sticks, wrapped) scattered in a region mask (canvas res), each with a lit top
    left and a shaded lower right; returns their union mask."""
    pal = palette or SWEETS
    ys, xs = np.nonzero(region > 0.5)
    allm = blank_mask(c)
    if len(xs) == 0:
        return allm
    for _ in range(n):
        j = int(rng.integers(0, len(xs)))
        px, py = xs[j] / c.ss, ys[j] / c.ss
        colr = col(pal[int(rng.integers(0, len(pal)))])
        k = kinds[int(rng.integers(0, len(kinds)))]
        r = rng.uniform(rmin, rmax)
        md = c.mask()
        if k == 'ball':
            md.circle(px, py, r)
        elif k == 'bean':
            a = rng.uniform(0, math.pi)
            md.line([(px - r * math.cos(a), py - r * math.sin(a)), (px + r * math.cos(a), py + r * math.sin(a))], r * 1.2)
        elif k == 'stick':
            a = rng.uniform(0, math.pi)
            md.line([(px - 2 * r * math.cos(a), py - 2 * r * math.sin(a)), (px + 2 * r * math.cos(a), py + 2 * r * math.sin(a))], r * 0.9)
        else:  # wrapped: a body and two twisted ends
            a = rng.uniform(0, math.pi)
            ca, sa = math.cos(a), math.sin(a)
            md.circle(px, py, r * 0.9)
            for sgn in (-1, 1):
                ex, ey = px + sgn * 1.9 * r * ca, py + sgn * 1.9 * r * sa
                md.poly([(px + sgn * 0.8 * r * ca, py + sgn * 0.8 * r * sa), (ex - 0.7 * r * sa, ey + 0.7 * r * ca),
                         (ex + 0.7 * r * sa, ey - 0.7 * r * ca)])
        m = md.arr()
        k = max(1, int(0.45 * c.ss))
        c.over(tuple(colr * 0.55), m)
        c.over(tuple(colr), shift_mask(m, -k, -k) * m)
        c.over(tuple(np.minimum(colr * 1.2 + 45, 255)), shift_mask(m, -2 * k, -2 * k) * shift_mask(m, k, k) * m * 0.5)
        allm = np.maximum(allm, m)
    return allm


def _glass_jar(c, rng, x0, x1, ybot, hgt, fill, kinds, lid, broken=False):
    """A dusty glass candy jar standing on a shelf at ybot (final px), x0..x1 wide, hgt tall with its lid: candy up
    to `fill` (0..1) of the body; broken: its top gone in a jagged edge, no lid."""
    Y, X = YX(c)
    ytop = ybot - hgt
    body = rr_mask(c, x0, ytop + 3, x1, ybot, 1.8)
    if broken:
        jag = [(x0 - 1, ytop + 3)] + [(x0 + (x1 - x0) * t, ytop + 3 + hgt * rng.uniform(0.25, 0.6))
                                       for t in np.linspace(0, 1, 6)] + [(x1 + 1, ytop + 3)]
        body = body * (1 - c.mask().poly(jag).arr())
    c.over((62, 64, 62), body)                                         # the shelf back seen through the glass
    inner = rr_mask(c, x0 + 0.8, ytop + 4, x1 - 0.8, ybot - 1.2, 1.2) * body
    level = ybot - 1.2 - (hgt - 5.2) * fill
    cm = inner * (Y > level)
    c.over((60, 40, 40), cm)
    _pieces(c, rng, cm, int((x1 - x0) * (ybot - level) * 1.1), kinds, 0.8, 1.15,
            palette=[_faded(p, 0.1, (190, 186, 178)) for p in SWEETS])
    c.over((150, 164, 160), body * 0.14)                               # the glass
    c.over((206, 214, 210), body * np.exp(-((X - x0 - 1.4) / 0.55) ** 2) * 0.8)
    c.over((180, 188, 186), body * np.exp(-((X - x1 + 1.0) / 0.5) ** 2) * 0.5)
    c.over((176, 184, 182), edge_of(body, c, 0.5) * 0.35)
    c.over((176, 182, 178), np.clip(body - shift_mask(body, 0, -c.ss), 0, 1) * 0.5)           # the thick base
    c.over((140, 136, 126), body * (Y < level) * stretch(nz(c, 30, 2, rng), 0.4, 0.8) * 0.3)   # dust film
    if not broken:
        neck = c.mask().rect(x0 + 1.5, ytop + 1.6, x1 - 1.5, ytop + 3.4).arr()
        c.over((150, 160, 156), neck * 0.5)
        lm = rr_mask(c, x0 + 1, ytop, x1 - 1, ytop + 2.2, 0.8)
        c.over(lid, lm)
        c.mul(1.25, c.mask().rect(x0 + 1, ytop, x1 - 1, ytop + 0.6).arr())
        c.over((150, 146, 134), np.clip(lm - shift_mask(lm, 0, c.ss // 2), 0, 1) * 0.5)
    lab = c.mask().rect(x0 + 1.6, ybot - hgt * 0.45, x1 - 1.6, ybot - hgt * 0.45 + 3).arr() * body
    c.over((170, 162, 140), lab * 0.85)
    c.over((110, 96, 90), c.mask().rect(x0 + 2.4, ybot - hgt * 0.45 + 1.2, x1 - 3, ybot - hgt * 0.45 + 1.8).arr() * lab * 0.7)
    return body


def _bulk_bin(c, rng, x0, x1, ytop, ybot, kinds, fill=0.8, pal=None):
    """A gravity/scoop bin seen from the front: a clear acrylic box with a hinged lid, candy heaped inside,
    a price card on the front."""
    Y, X = YX(c)
    box = c.mask().rect(x0, ytop, x1, ybot).arr()
    c.over((48, 46, 46), box)
    level = ybot - (ybot - ytop - 3) * fill
    heap = box * (Y > level + 1.2 * np.sin((X - x0) / (x1 - x0) * math.pi) * -1)
    c.over((60, 42, 40), heap)
    _pieces(c, rng, heap, int((x1 - x0) * (ybot - level) * 1.1), kinds, 0.8, 1.2, palette=pal)
    c.over((176, 186, 186), box * 0.12)
    c.over((200, 208, 206), c.mask().rect(x0, ytop, x1, ytop + 0.8).arr() * 0.7)
    c.over((200, 208, 206), box * np.exp(-((X - x0 - 0.7) / 0.5) ** 2) * 0.7)
    c.over((200, 208, 206), box * np.exp(-((X - x1 + 0.6) / 0.5) ** 2) * 0.5)
    lid = c.mask().poly([(x0, ytop), (x1, ytop), (x1 - 1, ytop - 2.2), (x0 + 1, ytop - 2.2)]).arr()
    c.over((150, 158, 156), lid * 0.45)
    cx = (x0 + x1) / 2
    card = c.mask().rect(cx - 4, ybot - 4.5, cx + 4, ybot - 1).arr()
    c.over((178, 170, 148), card)
    c.over((150, 70, 64), c.mask().rect(cx - 3, ybot - 3.6, cx + 1.5, ybot - 3).arr() * card)
    c.over((96, 90, 86), c.mask().rect(cx - 3, ybot - 2.2, cx + 3, ybot - 1.7).arr() * card)


@tex(22287, 'candy_jar_shelf')
def candy_jar_shelf():
    """SUGAR RUSH's shelving goods face, 64x64, seamless across (512 x 512 units, 8 a texel; the faces of the shelf
    steps): an upper shelf of dusty glass jars with faded lids, candy at uneven levels (one jar nearly empty, one
    smashed, its sweets spilled along the shelf) and a lower shelf of acrylic scoop bins of mixed sweets with price
    cards; dusty particle-board shelf lips; colourful but faded candy against the dark back."""
    w, h = 64, 64
    rng = R(287)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (28, 25, 24)), (1, (40, 36, 33))], 8, 3))
    c.mul(0.8 + 0.2 * np.clip((Y % 32) / 10, 0, 1))
    jars = [(1, 12, 21, 0.85, ['ball'], (150, 60, 52)), (13.5, 23.5, 18, 0.15, ['bean'], (160, 150, 120)),
            (25, 36, 22, 0.6, ['wrapped', 'ball'], (120, 116, 110)), (37.5, 47.5, 19, 0.5, ['bean', 'ball'], (60, 90, 120)),
            (49, 61, 22, 0.75, ['stick', 'ball'], (150, 60, 52))]
    for i, (x0, x1, hg, fl, kinds, lid) in enumerate(jars):
        _glass_jar(c, rng, x0, x1, 28, hg, fl, kinds, lid, broken=(i == 3))
    spill = c.mask().ellipse(36, 25.5, 54, 29).arr() * (Y < 28)
    _pieces(c, rng, spill, 14, ['bean', 'ball'], 0.7, 1.0, palette=[_faded(p, 0.25) for p in SWEETS])
    for yb in (28, 60):
        lip = c.mask().rect(0, yb, w, yb + 3.5).arr()
        c.over(noise_rgb(c, rng, [(0, (104, 94, 78)), (1, (128, 118, 98))], 40, 2, cy=4), lip)
        c.mul(1.2, c.mask().rect(0, yb, w, yb + 0.7).arr())
        c.mul(0.7, c.mask().rect(0, yb + 3, w, yb + 3.5).arr())
        for px in (14, 46):
            c.over((176, 168, 146), c.mask().rect(px, yb + 0.8, px + 6, yb + 2.8).arr())
            c.over((140, 64, 60), c.mask().rect(px + 0.8, yb + 1.4, px + 3.5, yb + 2).arr())
    _bulk_bin(c, rng, 1.5, 20.5, 39, 60, ['ball'], 0.85, pal=[_faded(p, 0.1) for p in SWEETS[:7]])
    _bulk_bin(c, rng, 22.5, 41.5, 39, 60, ['bean', 'stick'], 0.4, pal=[_faded(p, 0.12) for p in (SWEETS[0], SWEETS[7], SWEETS[8])])
    _bulk_bin(c, rng, 43.5, 62.5, 39, 60, ['wrapped'], 0.7, pal=[_faded(p, 0.12) for p in (SWEETS[1], SWEETS[5], SWEETS[4], SWEETS[7])])
    streaks(c, rng, 0.2, 16, colour=(0.8, 0.78, 0.74))
    _dirt_soft(c, rng, 0.15, 4)
    return c.result()


def _ell_pts(cx, cy, rx, ry, a, n=16):
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa, cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
            for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def _sweet(c, rng, kind, px, py, s, colr, a=None, shadow=0.45, edge=0.62):
    """One sweet big enough to read at a glance (s ~ 1: a twist wrap is ~7 px end to end), lit from the top left,
    a soft shadow on what is under it; returns its mask.  twist: a twist-wrapped candy, the two crimped ends
    fanned out; round: a hard candy disc with a pale swirl stripe; gum: a gumball; bean: a jelly bean; bar: a
    chocolate bar's wrapper, crimped ends, a pale band where its name was printed."""
    a = rng.uniform(0, math.pi) if a is None else a
    ca, sa = math.cos(a), math.sin(a)
    nx, ny = -sa, ca
    colr = col(colr)
    if kind == 'twist':
        body = c.mask().poly(_ell_pts(px, py, 1.8 * s, 1.3 * s, a)).arr()
        ends = c.mask()
        for sg in (-1, 1):
            bx, by = px + sg * 1.55 * s * ca, py + sg * 1.55 * s * sa
            fx, fy = px + sg * 3.5 * s * ca, py + sg * 3.5 * s * sa
            pts = [(bx + 0.3 * s * nx, by + 0.3 * s * ny)]
            for k, t in enumerate(np.linspace(1, -1, 5)):
                back = 0.0 if k % 2 == 0 else 0.45 * s
                wd = 1.5 * s if k % 2 == 0 else 1.1 * s
                pts.append((fx + t * wd * nx - sg * back * ca, fy + t * wd * ny - sg * back * sa))
            pts.append((bx - 0.3 * s * nx, by - 0.3 * s * ny))
            ends.poly(pts)
        em = ends.arr()
        m = np.maximum(body, em)
    elif kind == 'bar':
        L, Wd = 3.3 * s, 1.25 * s
        m = c.mask().poly([(px - L * ca - Wd * nx, py - L * sa - Wd * ny), (px + L * ca - Wd * nx, py + L * sa - Wd * ny),
                           (px + L * ca + Wd * nx, py + L * sa + Wd * ny), (px - L * ca + Wd * nx, py - L * sa + Wd * ny)]).arr()
    elif kind == 'bean':
        m = c.mask().poly(_ell_pts(px, py, 1.55 * s, 0.95 * s, a)).arr()
    else:                                                                  # round / gum
        m = c.mask().circle(px, py, (1.7 if kind == 'round' else 1.5) * s).arr()
    k = max(1, int(0.45 * c.ss))
    if shadow:
        sh = blur(shift_mask(m, 2 * k, 2 * k), 2)
        c.mul(1 - shadow * sh * (1 - m))
    c.over(tuple(colr * edge), m)
    c.over(tuple(colr), shift_mask(m, -k, -k) * m)
    if kind == 'twist':
        c.over(tuple(np.minimum(colr * 1.1 + 30, 255)), em * (nz(c, 30, 2, rng) > 0.55) * 0.6)  # crinkled cellophane
        for sg in (-1, 1):
            bx, by = px + sg * 1.55 * s * ca, py + sg * 1.55 * s * sa
            c.over(tuple(colr * 0.5), c.mask().line([(bx + 0.5 * s * nx, by + 0.5 * s * ny), (bx - 0.5 * s * nx, by - 0.5 * s * ny)], 0.3).arr() * 0.8)
    elif kind == 'bar':
        L = 3.3 * s
        band = c.mask().poly([(px - 1.2 * s * ca - 1.3 * s * nx, py - 1.2 * s * sa - 1.3 * s * ny), (px + 1.2 * s * ca - 1.3 * s * nx, py + 1.2 * s * sa - 1.3 * s * ny),
                              (px + 1.2 * s * ca + 1.3 * s * nx, py + 1.2 * s * sa + 1.3 * s * ny), (px - 1.2 * s * ca + 1.3 * s * nx, py - 1.2 * s * sa + 1.3 * s * ny)]).arr() * m
        c.over((196, 188, 168), band * 0.75)
        for t in (-0.6, 0.0, 0.6):                                         # what is left of its name
            c.over(tuple(colr * 0.6), c.mask().line([(px + t * s * ca - 0.6 * s * nx, py + t * s * sa - 0.6 * s * ny),
                                                     (px + t * s * ca + 0.5 * s * nx, py + t * s * sa + 0.5 * s * ny)], 0.25).arr() * band * 0.8)
        for sg in (-1, 1):                                                 # crimped ends
            ex, ey = px + sg * (L - 0.5 * s) * ca, py + sg * (L - 0.5 * s) * sa
            c.over(tuple(np.minimum(colr * 1.2 + 40, 255)), c.mask().line([(ex - 1.2 * s * nx, ey - 1.2 * s * ny), (ex + 1.2 * s * nx, ey + 1.2 * s * ny)], 0.35 * s).arr() * m * 0.6)
    elif kind == 'round':
        st = c.mask().line([(px - 1.7 * s * ca, py - 1.7 * s * sa), (px + 1.7 * s * ca, py + 1.7 * s * sa)], 0.55 * s).arr()
        c.over((214, 208, 196), st * m * 0.6)
    c.over(tuple(np.minimum(colr * 1.2 + 55, 255)), shift_mask(m, -2 * k, -2 * k) * shift_mask(m, k, k) * m * 0.55)
    return m


SWEET_PAL = [(186, 70, 70), (204, 176, 82), (82, 116, 170), (96, 150, 96), (204, 126, 66), (214, 208, 196),
             (150, 92, 156), (214, 150, 166), (120, 74, 56), (96, 170, 160), (190, 190, 120)]


SWEET_STEP = {'twist': (7.6, 3.5), 'bar': (7.4, 3.3), 'round': (3.9, 3.9), 'gum': (3.5, 3.5), 'bean': (3.7, 2.6)}


def _sweets_in(c, rng, region, kind, pal, s, dens, fade=0.3, a0=None):
    """One layer of one kind of sweet in a region mask (canvas res), laid on a loose grid at the kind's own
    spacing and a shared rough direction (they were poured in), so each piece stays separate and readable:
    dens 1 = all slots full, lower: the bin's floor showing between them."""
    ys, xs = np.nonzero(region > 0.5)
    if len(xs) == 0 or dens <= 0:
        return
    x0, x1, y0, y1 = xs.min() / c.ss, xs.max() / c.ss, ys.min() / c.ss, ys.max() / c.ss
    sx, sy = SWEET_STEP[kind]
    sx, sy = sx * s, sy * s
    a0 = rng.uniform(0, math.pi) if a0 is None else a0
    ca, sa = abs(math.cos(a0)), abs(math.sin(a0))
    gx, gy = sx * ca + sy * sa, sx * sa + sy * ca                          # the slot box, turned with the pieces
    if kind in ('round', 'gum'):
        gx, gy = sx, sy
    pts = []
    for r, y in enumerate(np.arange(y0 + gy / 2, y1 - gy * 0.2, gy)):
        for x in np.arange(x0 + gx / 2 + (gx / 2 if r % 2 and kind in ('round', 'gum') else 0), x1 - gx * 0.2, gx):
            pts.append((x, y))
    rng.shuffle(pts)
    for (x, y) in pts[:max(1, int(round(len(pts) * dens)))]:
        colr = _faded(pal[int(rng.integers(0, len(pal)))], fade + rng.uniform(0, 0.15))
        _sweet(c, rng, kind, x + rng.uniform(-0.12, 0.12) * gx, y + rng.uniform(-0.12, 0.12) * gy,
               s * rng.uniform(0.94, 1.04), colr, a=a0 + rng.uniform(-0.35, 0.35))


def _stamp(c, cx, cy, polys, colr, R=4, lit=True, ao=0.0, hi=0.5, edge=0.62, alpha=1.0):
    """Draw one small piece fast and seamlessly: polys (polygons in final px relative to the piece's centre) are
    filled in a local window 2R final px across, which is composited into the canvas at (cx, cy) with wrapped
    indices (the tile repeats).  lit: the piece's lower right in shade and a small highlight up-left (light from
    the top left); ao: a soft contact shadow down-right on what lies under it.  Returns the local mask and the
    index grid it was composited at."""
    from PIL import Image as _Im, ImageDraw as _Dr
    s = c.ss
    n = int(2 * R * s)
    img = _Im.new('L', (n, n), 0)
    d = _Dr.Draw(img)
    fx, fy = cx - math.floor(cx * s) / s, cy - math.floor(cy * s) / s        # sub-texel part of the position
    for pts in polys:
        d.polygon([((R + fx + x) * s, (R + fy + y) * s) for x, y in pts], fill=255)
    m = np.asarray(img, dtype=float) / 255.0
    oy, ox = int(math.floor(cy * s)) - int(R * s), int(math.floor(cx * s)) - int(R * s)
    ix = np.ix_((np.arange(n) + oy) % c.H, (np.arange(n) + ox) % c.W)
    rgb = c.rgb[ix]
    colr = col(colr)
    if ao:
        k = max(1, int(0.6 * s))
        sh = blur(np.roll(np.roll(m, k, 0), k, 1), max(1, int(0.7 * s)))
        rgb = rgb * (1 - ao * sh * (1 - m))[..., None]
    mm = m[..., None] * alpha
    if lit:
        k = max(1, int(0.45 * s))
        rgb = rgb * (1 - mm) + colr * edge * mm
        body = (np.roll(np.roll(m, -k, 0), -k, 1) * m)[..., None] * alpha
        rgb = rgb * (1 - body) + colr * body
        hl = (np.roll(np.roll(m, -2 * k, 0), -2 * k, 1) * np.roll(np.roll(m, k, 0), k, 1) * m)[..., None] * hi * alpha
        rgb = rgb * (1 - hl) + np.minimum(colr * 1.15 + 40, 255) * hl
    else:
        rgb = rgb * (1 - mm) + colr * mm
    c.rgb[ix] = rgb
    return m, ix


def _candy_polys(kind, rng, sz=1.0):
    """One sweet as polygons about its centre, 2-4 texels across: drop (a round hard candy), bean, lozenge (a
    square caramel), twist (a little wrapped sweet with its two crimped ends), disc (a flat round mint)."""
    a = rng.uniform(0, math.pi)
    ca, sa = math.cos(a), math.sin(a)
    if kind == 'drop':
        r = rng.uniform(1.0, 1.45) * sz
        return [_ell_pts(0, 0, r, r * rng.uniform(0.85, 1.0), a, 12)]
    if kind == 'disc':
        r = rng.uniform(1.4, 1.75) * sz
        return [_ell_pts(0, 0, r, r * 0.92, a, 14)]
    if kind == 'bean':
        return [_ell_pts(0, 0, rng.uniform(1.4, 1.8) * sz, rng.uniform(0.8, 1.0) * sz, a, 12)]
    if kind == 'lozenge':
        hs = rng.uniform(1.0, 1.3) * sz
        return [[(hs * (ca * u - sa * v), hs * (sa * u + ca * v)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]
    nx, ny = -sa, ca                                                        # twist
    out = [_ell_pts(0, 0, 1.15 * sz, 0.9 * sz, a, 12)]
    for sg in (-1, 1):
        bx, by = sg * 0.9 * sz * ca, sg * 0.9 * sz * sa
        ex, ey = sg * 2.25 * sz * ca, sg * 2.25 * sz * sa
        out.append([(bx + 0.25 * sz * nx, by + 0.25 * sz * ny), (ex + 0.85 * sz * nx, ey + 0.85 * sz * ny),
                    (ex - 0.85 * sz * nx, ey - 0.85 * sz * ny), (bx - 0.25 * sz * nx, by - 0.25 * sz * ny)])
    return out


def _bar_poly(x0, y0, x1, y1, wd):
    """A thin quadrilateral from (x0, y0) to (x1, y1), wd final px wide."""
    L = max(1e-6, math.hypot(x1 - x0, y1 - y0))
    nx, ny = -(y1 - y0) / L * wd / 2, (x1 - x0) / L * wd / 2
    return [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]


def _spaced_points(rng, w, h, dmin, tries=9000):
    """Random points at least dmin apart, measured round the wrap (the tile repeats)."""
    pts = []
    for _ in range(tries):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        ok = True
        for (px, py) in pts:
            dx, dy = abs(x - px), abs(y - py)
            dx, dy = min(dx, w - dx), min(dy, h - dy)
            if dx * dx + dy * dy < dmin * dmin:
                ok = False
                break
        if ok:
            pts.append((x, y))
    return pts


# the bins' candy, faded and gone dusty: muted pink, rose, amber, honey, caramel brown, chocolate, pale green, mint,
# cream and a dull red (no blues: under the dust they read as ice)
CANDY_MUTED = [(184, 128, 132), (160, 98, 100), (190, 142, 70), (174, 130, 78), (124, 84, 56), (96, 66, 50),
               (148, 168, 122), (166, 182, 148), (198, 188, 160), (156, 80, 70)]


NCOL[22288] = 24                      # the sweets' mixed colours need the extra shades


@tex(22288, 'candy_bin_top')
def candy_bin_top():
    """Loose sweets heaped in SUGAR RUSH's bins seen from above, 64x64 floor, seamless both ways (the sloped bin
    tops at 8 units a texel).  Round 4 (FIX-137: the round 3 jumble still read as terrazzo): drawn texel by texel
    so every sweet is a separate little lump: 3-4 texel drops, square caramels and beans, each with a one-texel
    highlight up-left, a darker lower edge and a contact shadow on what lies under it, packed so they overlap and
    only dark gaps show between them; a few 2x4 twist-wrapped sweets with paler crimped ends; muted pink, rose,
    amber, honey, caramel and chocolate (no grey-greens); a soft mound shade, the heap darkest at the bin's edges;
    a thin warm film of dust."""
    w = h = 64
    rng = R(288)
    pal = [(190, 124, 128), (168, 98, 102), (200, 142, 74), (182, 130, 78), (138, 90, 58), (108, 70, 52),
           (204, 184, 150), (166, 84, 72), (196, 112, 118), (152, 104, 70)]
    pw = np.array([3, 2, 3, 2, 2, 1.5, 0.8, 1.2, 1.5, 1.5])
    pw = pw / pw.sum()
    # each shape: coverage per texel (1 solid, < 1 a rounded corner blended into what is under it)
    def rounded(sw, sh, k):
        a = np.ones((sh, sw))
        for (yy, xx) in ((0, 0), (0, sw - 1), (sh - 1, 0), (sh - 1, sw - 1)):
            a[yy, xx] = k
        return a
    shapes = {'drop3': rounded(3, 3, 0.45), 'drop4': rounded(4, 4, 0.3), 'cube3': rounded(3, 3, 0.85),
              'bean_h': rounded(4, 3, 0.4), 'bean_v': rounded(3, 4, 0.4), 'cube4': rounded(4, 3, 0.8)}
    kinds = ['drop3', 'drop3', 'drop4', 'drop4', 'cube3', 'bean_h', 'bean_v', 'cube4', 'drop3', 'drop4']
    g = fbm(w, h, 8, 2, rng)
    rgb = np.stack([56 + 10 * g, 42 + 7 * g, 38 + 6 * g], -1)              # the dark between the sweets

    def put(x0, y0, cov, colr, hi=0.55, shadow=0.5, ends=None):
        sh, sw = cov.shape
        ys = (np.arange(sh) + y0) % h
        xs = (np.arange(sw) + x0) % w
        solid = cov >= 0.99
        # the contact shadow, one texel down-right, on whatever lies under the piece
        sm = np.zeros((sh + 1, sw + 1))
        sm[1:, 1:] = (cov > 0.5)
        sm[:sh, :sw] *= (cov < 0.5)
        sy_ = (np.arange(sh + 1) + y0) % h
        sx_ = (np.arange(sw + 1) + x0) % w
        rgb[np.ix_(sy_, sx_)] *= (1 - shadow * sm)[..., None]
        c0 = col(colr)
        tile = np.ones((sh, sw, 3)) * c0
        # the lower edge (and less, the right edge) turned away from the light
        for yy in range(sh):
            for xx in range(sw):
                below = yy + 1 >= sh or cov[yy + 1, xx] < 0.99
                right = xx + 1 >= sw or cov[yy, xx + 1] < 0.99
                top = yy == 0 or cov[yy - 1, xx] < 0.99
                left = xx == 0 or cov[yy, xx - 1] < 0.99
                f = 1.0
                if below:
                    f *= 0.58
                elif right:
                    f *= 0.76
                if (top or left) and not below and not right:
                    f *= 1.07
                tile[yy, xx] *= f
        if ends is not None:                                              # a twist's crimped cellophane ends
            for (yy, xx) in ends:
                tile[yy, xx] = np.minimum(c0 * 0.55 + 92, 255) * (0.85 if (yy == sh - 1 or xx == sw - 1) else 1.0)
        # the highlight: one texel, up and left of the middle
        hy, hx = (1, 1) if (sh >= 3 and sw >= 3) else (0, 1 if sw > sh else 0)
        if ends is None:
            tile[hy, hx] = tile[hy, hx] * (1 - hi) + np.minimum(c0 * 1.18 + 44, 250) * hi
        sub = rgb[np.ix_(ys, xs)]
        rgb[np.ix_(ys, xs)] = sub * (1 - cov[..., None]) + tile * cov[..., None]

    def piece(x, y, under=False):
        colr = col(pal[int(rng.choice(len(pal), p=pw))]) * rng.uniform(0.9, 1.08)
        if under:
            colr = colr * 0.72
        if rng.random() < 0.07 and not under:                              # a twist-wrapped sweet, 2x4
            horiz = rng.random() < 0.5
            cov = np.ones((2, 4)) if horiz else np.ones((4, 2))
            ends = [(0, 0), (1, 0), (0, 3), (1, 3)] if horiz else [(0, 0), (0, 1), (3, 0), (3, 1)]
            put(x, y, cov, colr, ends=ends)
            sh, sw = cov.shape
            hy, hx = (0, 1) if horiz else (1, 0)                           # its body's highlight
            rgb[(y + hy) % h, (x + hx) % w] = np.minimum(colr * 1.15 + 40, 250)
            return
        kd = kinds[int(rng.integers(len(kinds)))]
        put(x, y, shapes[kd], colr, hi=0.0 if under else rng.uniform(0.6, 0.85), shadow=0.3 if under else 0.5)

    # the lower layer: sweets deeper in the heap, in shade, so a gap shows more sweets in the dark, not the bin
    for _ in range(300):
        piece(int(rng.integers(w)), int(rng.integers(h)), under=True)
    rgb *= 0.66
    # the top layer: sweets about 3.5 texels apart (random, not a lattice), so most lie whole, touching or just
    # overlapping their neighbours; drawn from the top of the tile down, each overlapping the one above it
    pts = sorted((y, x) for (x, y) in _spaced_points(rng, w, h, 3.4, tries=14000))
    for (y, x) in pts:
        piece(int(round(x)) % w, int(round(y)) % h)
    # the mound: lit in the middle of the bin, the sweets darkening toward its edges (periodic, so it still wraps)
    yy, xx = np.mgrid[0:h, 0:w]
    mound = (np.sin(math.pi * (xx + 0.5) / w) ** 2 * np.sin(math.pi * (yy + 0.5) / h) ** 2) ** 0.45
    rgb *= (0.7 + 0.3 * mound)[..., None]
    # a thin warm film of dust, a little thicker in drifts and in the gaps
    drift = stretch(fbm(w, h, 4, 3, rng), 0.3, 0.85)
    dark = np.clip((90 - (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])) / 40, 0, 1)
    t = (0.05 + 0.08 * drift + 0.08 * dark * drift)[..., None]
    rgb = rgb * (1 - t) + col((150, 128, 108)) * t
    # the shadows lifted a little: the gaps read dark brown, not black ink, next to the highlights
    rgb = 34 + rgb * 0.8 * col((1.0, 0.95, 0.92))
    return to_u8(rgb)


@tex(22446, 'candy_spill', kind='sprite')
def candy_spill():
    """Spilled sweets on the floor, 64x64 floor sprite: a heap where a bin went over thinning out into scattered
    pieces, drawn big enough to read (twist wraps, striped hard candies, gumballs, beans, two bars), a few
    flattened empty wrappers; dusty, faded."""
    w, h = 64, 64
    rng = R(446)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(np.full((c.H, c.W, 3), 70.0))
    allm = blank_mask(c)
    for _ in range(6):                                                      # flattened empty wrappers first
        cx, cy, r = rng.uniform(8, 56), rng.uniform(10, 54), rng.uniform(2.2, 3.4)
        pts = [(cx + r * rng.uniform(0.55, 1.2) * math.cos(t), cy + 0.7 * r * rng.uniform(0.55, 1.2) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
        wm = c.mask().poly(pts).arr()
        colr = col(_faded(SWEET_PAL[int(rng.integers(0, len(SWEET_PAL)))], 0.35))
        c.over(tuple(colr * 0.8), wm)
        c.over(tuple(np.minimum(colr * 1.15 + 40, 255)), wm * (nz(c, 40, 2, rng) > 0.55) * 0.8)
        allm = np.maximum(allm, wm)
    heap = np.exp(-(((X - 25) / 13) ** 2 + ((Y - 35) / 9.5) ** 2)) + 0.6 * np.exp(-(((X - 44) / 8) ** 2 + ((Y - 22) / 5.5) ** 2))
    pts = []
    for _ in range(900):
        x, y = rng.uniform(4, 60), rng.uniform(5, 59)
        hv = heap[int(y * c.ss), int(x * c.ss)]
        if rng.random() < 0.08 + 0.92 * min(1.0, hv * 1.3):
            pts.append((x, y, hv))
    core = c.mask().poly(_ell_pts(25, 35, 9.5, 6.0, 0.15)).arr()           # the heap's body, in shade under the crown
    for kd in ('twist', 'round', 'bean'):
        ys, xs = np.nonzero(core > 0.5)
        for _ in range(9):
            j = int(rng.integers(0, len(xs)))
            colr = _faded(SWEET_PAL[int(rng.integers(0, len(SWEET_PAL)))], 0.3)
            allm = np.maximum(allm, _sweet(c, rng, kd, xs[j] / c.ss, ys[j] / c.ss, 1.1, colr, shadow=0.0, edge=0.78))
    c.mul(0.72, allm)
    pts.sort(key=lambda p: p[2])                                            # the heap's crown drawn last, on top
    placed = []
    kinds = ['twist', 'twist', 'round', 'gum', 'bean', 'bean', 'twist', 'round']
    for (x, y, hv) in pts:
        if any((x - px) ** 2 + (y - py) ** 2 < (22.0 if hv > 0.4 else 60.0) for (px, py) in placed):
            continue
        placed.append((x, y))
        kd = 'bar' if (len(placed) in (14, 40)) else kinds[int(rng.integers(0, len(kinds)))]
        colr = _faded(SWEET_PAL[int(rng.integers(0, len(SWEET_PAL)))], 0.25 + rng.uniform(0, 0.15))
        m = _sweet(c, rng, kd, x, y, rng.uniform(1.1, 1.3), colr, shadow=0.35 if hv > 0.3 else 0.0, edge=0.78)
        allm = np.maximum(allm, m)
    c.mul(0.8 + 0.35 * nz(c, 3, 2, rng))                                   # light and shade across the heap
    wash(c, 0.18 * stretch(nz(c, 10, 2, rng), 0.4, 0.8), (150, 144, 132))  # dust
    c.a = c.a * np.clip(allm, 0, 1)
    return hard_alpha(c.result())


@tex(22465, 'candy_jar_broken', kind='sprite')
def candy_jar_broken():
    """A smashed candy jar on the floor, 64x32 floor sprite: curved shards of thick glass with pale edge highlights,
    the jar's heavy base ring, its dented lid on its side, the sweets that were in it spread out."""
    w, h = 64, 32
    rng = R(465)
    c = Canvas(w, h)
    Y, X = YX(c)
    allm = blank_mask(c)
    pal = [_faded(p, 0.25) for p in SWEETS]
    reg = (rng.random((c.H, c.W)) < 0.6 * np.exp(-(((X - 34) / 18) ** 2 + ((Y - 17) / 8) ** 2))) * 1.0
    allm = np.maximum(allm, _pieces(c, rng, reg, 90, ['ball', 'bean', 'wrapped'], 0.8, 1.1, palette=pal))
    base = c.mask().ellipse(22, 10, 38, 22).arr() - c.mask().ellipse(24.5, 12, 35.5, 20).arr()
    base = np.clip(base, 0, 1)
    c.over((120, 132, 128), base)
    c.over((196, 206, 200), np.clip(base - shift_mask(base, c.ss, c.ss), 0, 1) * 0.7)
    allm = np.maximum(allm, base)
    for _ in range(9):
        cx, cy = rng.uniform(6, 58), rng.uniform(4, 28)
        a0, L, t = rng.uniform(0, 2 * math.pi), rng.uniform(4, 8), rng.uniform(1.4, 2.2)
        arc = [(cx + L * math.cos(a0 + u), cy + L * 0.6 * math.sin(a0 + u)) for u in np.linspace(0, 1.1, 6)]
        inner = [(cx + (L - t) * math.cos(a0 + u), cy + (L - t) * 0.6 * math.sin(a0 + u)) for u in np.linspace(1.1, 0, 6)]
        sm = c.mask().poly(arc + inner).arr()
        c.over((126, 140, 136), sm)
        c.over((214, 222, 218), np.clip(sm - shift_mask(sm, c.ss // 2, c.ss // 2), 0, 1) * 0.9)
        allm = np.maximum(allm, sm)
    lid = c.mask().ellipse(44, 6, 52, 18).arr()
    c.over((112, 100, 84), lid)
    c.over((150, 140, 116), lid * (X < 47))
    allm = np.maximum(allm, lid)
    c.a = c.a * np.clip(allm, 0, 1)
    return hard_alpha(c.result())


# =====================================================================================
# trees: 22466 bark, 22467 / 22468 dead palm fronds, 22469 the palm's skirt of dead fronds
# =====================================================================================

@tex(22466, 'bark')
def bark():
    """Tree bark, 32x64, seamless both ways (for 8-sided trunk columns about 100 units across, ~4 units a texel):
    grey-brown ridges split by deep vertical fissures that wander and fork, lichen-grey on the ridges, no lines."""
    w, h = 32, 64
    rng = R(466)
    c = Canvas(w, h)
    Y, X = YX(c)
    warp = (nz(c, 2, 3, rng, cy=4) - 0.5) * 6
    ridge = 0.5 + 0.5 * np.sin((X + warp) * 2 * math.pi / 8 + 2.5 * (nz(c, 4, 3, rng, cy=2) - 0.5))
    ridge = ridge * 0.7 + 0.3 * nz(c, 8, 3, rng, cy=4)
    fiss = np.clip((0.32 - ridge) / 0.32, 0, 1)
    rgb = ramp(ridge, [(0, (40, 34, 30)), (0.35, (70, 62, 54)), (0.7, (98, 90, 80)), (1, (120, 114, 104))])
    c.put_rgb(rgb)
    c.mul(0.9 + 0.2 * nz(c, 16, 2, rng, cy=8))
    breaks = stretch(nz(c, 4, 2, rng, cy=10), 0.6, 0.8) * (ridge > 0.5)
    c.mul(1 - 0.25 * breaks)
    cross = np.clip(1 - np.abs(((Y + 3 * nz(c, 8, 2, rng)) % 9) - 4.5) * 1.6, 0, 1) * (nz(c, 6, 2, rng, cy=4) > 0.55)
    c.mul(1 - 0.35 * cross * (ridge > 0.45))
    c.mul(1 + 0.12 * np.clip(1 - np.abs(((Y + 3 * nz(c, 8, 2, rng)) % 9) - 3.3) * 1.6, 0, 1) * (ridge > 0.45))
    lichen = stretch(nz(c, 8, 3, rng), 0.62, 0.85) * (ridge > 0.55)
    c.over((128, 132, 120), lichen * 0.4)
    c.mul(1 - 0.25 * fiss)
    return c.result()


def _frond(seed, olive=False):
    w, h = 32, 128
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    base_c = [(84, 72, 58), (104, 92, 74), (70, 62, 52)] if not olive else [(92, 90, 60), (110, 104, 70), (80, 78, 54)]
    dead = [(92, 80, 64), (118, 104, 84), (76, 66, 54)]
    allm = blank_mask(c)
    rib = [(16 + 1.2 * math.sin(t * 2.2), 1 + t * 122) for t in np.linspace(0, 1, 44)]
    for i, (rx, ry) in enumerate(rib[2:-1]):
        t = ry / 124
        for sgn in (-1, 1):
            if rng.random() < 0.12 + 0.25 * t:             # broken off
                continue
            L = (15 - 6 * t) * rng.uniform(0.7, 1.0)
            if rng.random() < 0.18:
                L *= 0.35
            a = math.radians(rng.uniform(50, 72))
            ex, ey = rx + sgn * L * math.sin(a), ry + L * math.cos(a)
            mid = (rx + sgn * L * 0.55 * math.sin(a), ry + L * 0.45 * math.cos(a) + rng.uniform(0.5, 2))
            m = c.mask().line([(rx, ry), mid, (ex, ey + rng.uniform(0, 3))], rng.uniform(1.5, 2.3)).arr()
            dd = rng.random() < (0.75 if not olive else 0.45)
            colr = col(dead[int(rng.integers(0, 3))] if dd else base_c[int(rng.integers(0, 3))]) * rng.uniform(0.85, 1.12)
            c.over(tuple(colr * 0.75), m)
            c.over(tuple(colr), m * shift_mask(m, 0, -c.ss // 2))
            c.over(tuple(colr * 1.2), np.clip(m - shift_mask(m, 0, c.ss // 2), 0, 1) * 0.5)
            allm = np.maximum(allm, m)
    rm = c.mask().line(rib, 2.2).line(rib[:8], 3.4).arr()
    c.over((120, 106, 84), rm)
    c.over((150, 136, 110), np.clip(rm - shift_mask(rm, c.ss // 2, 0), 0, 1) * 0.6)
    allm = np.maximum(allm, rm)
    c.mul(0.9 + 0.2 * nz(c, 6, 3, rng, cy=24))
    c.mul(1 - 0.3 * np.clip((Y - 90) / 38, 0, 1))
    c.a = c.a * allm
    return hard_alpha(c.result())


@tex(22467, 'palm_frond_dead', kind='sprite')
def palm_frond_dead():
    """One drooping dead palm frond seen from above, 32x128 (base at the top row, the rib down the long axis):
    grey-brown leaflets, many broken off or snapped short, the rib pale; alpha cutout, for sloped sprites radiating
    from a trunk top."""
    return _frond(467)


@tex(22468, 'palm_frond_dry', kind='sprite')
def palm_frond_dry():
    """The same frond, a little less dead: dry olive leaflets among the brown (variant of 22467)."""
    return _frond(468, olive=True)


@tex(22469, 'palm_skirt', kind='sprite')
def palm_skirt():
    """The skirt of dead fronds hanging down a palm trunk under its crown, 64x64 (a ring of wall sprites round the
    trunk): folded brown-grey fronds and their leaflets hanging in overlapping strands, dense at the top, a ragged
    open fringe at the bottom (alpha); seamless across."""
    w, h = 64, 64
    rng = R(469)
    c = Canvas(w, h)
    Y, X = YX(c)
    allm = c.mask().rect(0, 0, w, 6).arr()
    c.over((60, 52, 44), allm)
    for i in range(70):
        x0 = rng.uniform(-4, 68)
        L = rng.uniform(26, 62)
        sway = rng.uniform(-4, 4)
        pts = [(x0 + sway * (t ** 2), t * L) for t in np.linspace(0, 1, 8)]
        md = c.mask().line(pts, rng.uniform(1.2, 2.8))
        m = md.arr()
        m = np.maximum(m, np.roll(m, c.W, axis=1)) if x0 < 0 else m
        tone = col([(72, 62, 50), (94, 82, 66), (110, 98, 80), (60, 54, 46), (124, 112, 92)][int(rng.integers(0, 5))])
        tone = tone * rng.uniform(0.8, 1.1)
        c.over(tuple(tone * 0.7), blur(shift_mask(m, c.ss, 0), 1) * 0.5)
        c.over(tuple(tone), m)
        c.over(tuple(tone * 1.2), np.clip(m - shift_mask(m, c.ss // 2, 0), 0, 1) * 0.4)
        allm = np.maximum(allm, m)
    c.mul(1 - 0.35 * np.clip(Y / 64, 0, 1) * nz(c, 8, 2, rng))
    c.mul(0.75 + 0.3 * np.clip(Y / 20, 0, 1))
    c.a = c.a * np.clip(allm, 0, 1)
    return hard_alpha(c.result())


# =====================================================================================
# GAME OVER arcade: 22406 / 22371 walls, 22448 cabinet backs, 22449 tokens and tickets, 22407 the poster,
# 22372 / 22373 the claw machine's glass
# =====================================================================================

def _wainscot(c, rng, y0=88):
    """The lower 30 % of a 64x128 arcade wall: dark walnut-look laminate panels with a fine vertical grain, a
    chair rail, a scuffed black baseboard; seamless across."""
    Y, X = YX(c)
    w, h = c.w, c.h
    pm = c.mask().rect(0, y0, w, h).arr()
    g = 0.6 * nz(c, 40, 2, rng, cy=1) + 0.3 * nz(c, 10, 2, rng, cy=1) + 0.1 * nz(c, 8, 2, rng)
    grain = ramp(stretch(g, 0.35, 0.7), [(0, (36, 28, 22)), (0.5, (50, 38, 30)), (1, (62, 48, 36))])
    c.over(grain, pm)
    for sx in (0, 32):                                                       # panel joints
        c.mul(0.62, c.mask().rect(sx, y0, sx + 0.5, h).arr())
        c.mul(1.12, c.mask().rect(sx + 0.5, y0, sx + 1.0, h).arr())
    c.over((70, 56, 44), c.mask().rect(0, y0 - 3, w, y0).arr())               # chair rail
    c.mul(1.25, c.mask().rect(0, y0 - 3, w, y0 - 2.3).arr())
    c.mul(0.7, c.mask().rect(0, y0 - 0.8, w, y0).arr())
    c.mul(0.6, c.mask().rect(0, y0, w, y0 + 1.0).arr())                       # its shadow on the panels
    nick = c.mask()
    for _ in range(5):
        nx = rng.uniform(0, w - 2)
        nick.rect(nx, y0 - 3, nx + rng.uniform(0.6, 1.6), y0 - 2.2)
    c.over((96, 82, 64), nick.arr() * 0.6)
    bb = c.mask().rect(0, h - 6, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (28, 28, 28)), (1, (36, 36, 36))], 16, 2), bb)
    c.mul(1.3, c.mask().rect(0, h - 6, w, h - 5.4).arr())
    sc = c.mask()
    for _ in range(12):
        sx, sy = rng.uniform(0, w), rng.uniform(h - 11, h - 1)
        sc.line([(sx, sy), (sx + rng.uniform(1.5, 5), sy + rng.uniform(-0.6, 0.6))], 0.45)
    c.over((86, 84, 80), sc.arr() * 0.45)
    c.over((92, 88, 80), stretch(nz(c, 16, 2, rng), 0.45, 0.85) * np.clip((Y - (h - 16)) / 10, 0, 1) * (Y < h - 6) * 0.3)


def _drywall(c, rng):
    """Dark-painted drywall above the wainscot: flat charcoal blue-grey with a fine roller stipple, water runs
    from the ceiling with a tide line, and the paint peeling back from the ceiling edge to pale primer;
    seamless across."""
    Y, X = YX(c)
    w = c.w
    base = 0.6 + 0.25 * nz(c, 4, 2, rng) + 0.15 * nz(c, 32, 2, rng)
    c.put_rgb(ramp(stretch(base, 0.55, 0.9), [(0, (36, 38, 44)), (1, (46, 48, 54))]))
    c.over((70, 72, 76), speckle(c.W, c.H, 0.05, rng).astype(float) * 0.25)
    streaks(c, rng, 0.5, 12, colour=(0.74, 0.7, 0.62), top=0)
    st = nz(c, 3, 4, rng)
    near_top = np.clip(1.15 - Y / 44, 0, 1)
    c.over((66, 62, 54), stretch(st, 0.5, 0.62) * near_top * 0.5)
    c.over((90, 80, 62), np.clip(1 - np.abs(st - 0.62) * 45, 0, 1) * near_top * 0.6)   # tide line
    # the peel: a ragged band hanging off the ceiling edge, a few curling flakes below it
    edge = 2.5 + 4.5 * stretch(nz(c, 6, 3, rng, cy=1), 0.3, 0.8)
    peel = (Y < edge).astype(float)
    for (fx, fy, fw, fh) in ((12, 9, 3, 2.2), (41, 11, 2.2, 1.6), (54, 8, 3.5, 2.5)):
        peel = np.maximum(peel, c.mask().poly([(fx, fy), (fx + fw, fy + 0.4), (fx + fw * 0.8, fy + fh), (fx + 0.3, fy + fh * 0.8)]).arr())
    c.over(noise_rgb(c, rng, [(0, (84, 84, 82)), (1, (98, 96, 92))], 24, 2), peel)
    c.over((0, 0, 0), np.clip(shift_mask(peel, 0, c.ss) - peel, 0, 1) * 0.45)     # the lifted edge's shadow
    c.over((70, 72, 78), np.clip(dilate(peel, 1) - peel, 0, 1) * 0.35)


@tex(22406, 'arcade_wall')
def arcade_wall():
    """GAME OVER's wall, 64x128 (512 x 1024 units, bottom-aligned), seamless across: dark charcoal blue-grey
    drywall, water-stained from the ceiling and peeling back from it, over a dark wood-grain laminate wainscot
    (the lower 30 %) with a chair rail and a scuffed black baseboard."""
    w, h = 64, 128
    rng = R(406)
    c = Canvas(w, h)
    _drywall(c, rng)
    _wainscot(c, rng)
    _dirt_soft(c, rng, 0.12, 4)
    return c.result()


@tex(22448, 'cab_back', kind='wall')
def cab_back():
    """The back of an arcade cabinet, 32x64 (a face 352 wide x 704 high: 11 units a texel): black speckled
    texture paint, a vent grille near the top, a service hatch with a cam lock and four screws, a riveted serial
    plate, the power cord's grommet at the foot; scuffs, dust gathering low."""
    w, h = 32, 64
    rng = R(448)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (32, 31, 30)), (1, (42, 41, 40))], 8, 3))
    sp = speckle(c.W, c.H, 0.06, rng)
    c.over((72, 70, 66), sp.astype(float) * 0.55)
    for k in range(6):
        y = 5 + k * 1.6
        c.over((16, 16, 18), c.mask().rect(6, y, 26, y + 0.8).arr())
        c.over((70, 70, 72), c.mask().rect(6, y + 0.8, 26, y + 1.2).arr() * 0.7)
    hatch = c.mask().rect(5, 18, 27, 46).arr()
    c.mul(1.12, hatch)
    bevel(c, 5, 18, 27, 46, 0.3)
    c.mul(0.65, c.mask().rect(5, 46, 27, 46.6).arr())
    circ(c, (96, 94, 90), 22, 32, 1.6)
    circ(c, (54, 52, 50), 22, 32, 0.6)
    screws(c, [(7, 20), (25, 20), (7, 44), (25, 44)], (90, 88, 84), 0.6)
    plate = c.mask().rect(8, 50, 24, 56).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 90, 84)), (1, (110, 108, 100))], 6, 2, cy=24), plate)
    for k in range(3):
        c.over((56, 54, 50), c.mask().rect(10, 51.3 + k * 1.4, 22 - k * 3, 51.8 + k * 1.4).arr() * 0.8)
    c.over((150, 140, 120), stretch(nz(c, 8, 2, rng), 0.5, 0.9) * plate * 0.3)
    for (rx, ry) in ((8.8, 53), (23.2, 53)):
        circ(c, (90, 88, 84), rx, ry, 0.4)
    circ(c, (20, 20, 20), 16, 60.5, 1.6)
    c.over((44, 44, 46), c.mask().line([(16, 60.5), (14.5, 64)], 1.2).arr())
    c.over((110, 104, 92), c.mask().rect(6, 26, 13, 29).arr() * 0.25)            # a sticker's ghost
    sc = c.mask()
    for _ in range(8):
        sx, sy = rng.uniform(1, 31), rng.uniform(2, 62)
        sc.line([(sx, sy), (sx + rng.uniform(-3, 3), sy + rng.uniform(-0.8, 0.8))], 0.3)
    c.over((90, 88, 86), sc.arr() * 0.5)
    c.over((110, 104, 96), stretch(nz(c, 8, 3, rng), 0.4, 0.8) * np.clip((Y - 50) / 14, 0, 1) * 0.35)
    _dirt_soft(c, rng, 0.15, 4)
    return c.result()


@tex(22449, 'tokens_tickets', kind='sprite')
def tokens_tickets():
    """Spilled arcade tokens and prize tickets on the carpet, 64x64 floor sprite: tarnished brass tokens, a few
    stacked, a long folded strip of faded orange tickets and some loose ones."""
    w, h = 64, 64
    rng = R(449)
    c = Canvas(w, h)
    Y, X = YX(c)
    allm = blank_mask(c)
    strip = [(8, 46), (16, 40), (22, 44), (30, 37), (36, 41), (44, 33), (50, 36)]
    for i in range(len(strip) - 1):
        (x0, y0), (x1, y1) = strip[i], strip[i + 1]
        tm = c.mask().line([(x0, y0), (x1, y1)], 3.4).arr()
        colr = (204, 140, 96) if i % 2 == 0 else (184, 124, 84)
        c.over(colr, tm)
        for t in np.linspace(0, 1, 3)[1:]:
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            nx, ny = -(y1 - y0), (x1 - x0)
            L = math.hypot(nx, ny)
            c.over((120, 80, 56), c.mask().line([(px - nx / L * 1.6, py - ny / L * 1.6), (px + nx / L * 1.6, py + ny / L * 1.6)], 0.3).arr() * tm * 0.6)
        allm = np.maximum(allm, tm)
    for _ in range(6):
        cx, cy, a = rng.uniform(6, 58), rng.uniform(6, 58), rng.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in ((-2.5, -1.6), (2.5, -1.6), (2.5, 1.6), (-2.5, 1.6))]
        tm = c.mask().poly(pts).arr()
        c.over((200, 150, 110) if rng.random() < 0.6 else (190, 160, 166), tm)
        allm = np.maximum(allm, tm)
    pile = [(30, 22), (32, 23.5), (31, 21), (20, 26), (40, 50), (48, 18), (12, 30), (26, 54), (52, 52), (34, 28)]
    for (tx, ty) in pile:
        tx, ty = tx + rng.uniform(-1, 1), ty + rng.uniform(-1, 1)
        rr = rng.uniform(2.2, 2.6)
        tm = c.mask().circle(tx, ty, rr).arr()
        c.over((0, 0, 0), blur(shift_mask(tm, c.ss // 2, c.ss // 2), 2) * 0.35)
        c.over((84, 68, 40), tm)
        c.over((168, 146, 92), np.clip(tm - c.mask().circle(tx + 0.25, ty + 0.25, rr - 0.6).arr(), 0, 1) * 0.9)
        c.over((66, 54, 34), c.mask().circle(tx, ty, rr * 0.45).arr() * 0.8)
        c.over((84, 96, 70), stretch(nz(c, 24, 1, rng), 0.55, 0.9) * tm * 0.5)
        allm = np.maximum(allm, tm)
    wash(c, 0.2 * nz(c, 8, 2, rng), (120, 114, 104), allm)
    c.mul(0.75 + 0.5 * nz(c, 3, 2, rng))
    c.a = c.a * allm
    return hard_alpha(c.result())


def _pane_glass(c, rng, m, tint=(112, 120, 122), streak_k=0.35):
    """Near-clear desaturated glass inside mask m: a faint tint, a dirt film, one soft diagonal reflection."""
    Y, X = YX(c)
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.95 for v in tint)), (1, tint)], 6, 2), m)
    refl = np.exp(-(((X - Y * 0.7) - c.w * 0.22) / (c.w * 0.10)) ** 2) + 0.4 * np.exp(-(((X - Y * 0.7) - c.w * 0.42) / (c.w * 0.03)) ** 2)
    c.over((138, 154, 150), refl * m * streak_k)
    c.over(tuple(v * 0.9 for v in tint), stretch(nz(c, 4, 2, rng), 0.5, 0.9) * m * 0.3)


def _crack_star(c, rng, px, py, r, k=0.75):
    cm = c.mask()
    for j in range(9):
        a = j * 2 * math.pi / 9 + rng.uniform(-0.25, 0.25)
        L = r * rng.uniform(0.5, 1.0)
        mx, my = px + L * 0.5 * math.cos(a + 0.15), py + L * 0.5 * math.sin(a + 0.15)
        cm.line([(px, py), (mx, my), (px + L * math.cos(a), py + L * math.sin(a))], 0.35)
    for rr in (r * 0.25, r * 0.5):
        pts = [(px + rr * rng.uniform(0.8, 1.1) * math.cos(a), py + rr * rng.uniform(0.8, 1.1) * math.sin(a))
               for a in np.linspace(0, 2 * math.pi, 10)]
        cm.line(pts, 0.3)
    cm.circle(px, py, 1.0)
    m = cm.arr()
    c.over((70, 76, 76), shift_mask(m, c.ss // 2, c.ss // 2) * (1 - m) * 0.4 * k)
    c.over((186, 198, 198), m * k)
    return m


def _claw_glass(seed, crack):
    w = h = 64
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    m = c.mask().rect(0, 0, w, h).arr()
    _pane_glass(c, rng, m, (108, 114, 116), 0.25)
    c.over((124, 118, 106), (0.5 + 0.5 * stretch(nz(c, 16, 2, rng), 0.3, 0.8)) * np.clip((Y - 54) / 9, 0, 1) ** 1.5 * 0.65)
    fr = np.clip(m - c.mask().rect(1, 1, w - 1, h - 1).arr(), 0, 1)
    c.over((56, 58, 58), fr)
    if crack:
        _crack_star(c, rng, 40, 26, 22)
    return c.result()


@tex(22372, 'claw_glass', kind='sprite')
def claw_glass():
    """A pane of the claw machine, 64x64, drawn translucent: near-clear grey glass, one faint diagonal reflection,
    a thin dark frame line round the edge, dust settled along the bottom."""
    return _claw_glass(372, False)


@tex(22373, 'claw_glass_cracked', kind='sprite')
def claw_glass_cracked():
    """The same pane with a crack star (something hit it)."""
    return _claw_glass(373, True)


# =====================================================================================
# the atrium: 22456 a fallen skylight pane, 22457 a cluster of shards (both drawn translucent)
# =====================================================================================

@tex(22456, 'skylight_pane_fallen', kind='sprite')
def skylight_pane_fallen():
    """A fallen skylight pane, 64x64, to be drawn translucent: near-clear, desaturated glass with years of roof
    grime in streaks, broken to a jagged outline (alpha), white highlights along its broken edges, crack lines
    running in from them."""
    w = h = 64
    rng = R(456)
    c = Canvas(w, h)
    Y, X = YX(c)
    pts = [(3, 4), (40, 2), (47, 9), (61, 6), (60, 30), (54, 36), (62, 48), (58, 61), (33, 57), (24, 62), (14, 52),
           (4, 58), (8, 38), (2, 26)]
    m = c.mask().poly(pts).arr()
    m = ragged(c, m, rng, 1, 0.4, 40)
    _pane_glass(c, rng, m, (126, 134, 134), 0.3)
    streaks(c, rng, 0.35, 16, colour=(0.82, 0.8, 0.74), m=m)
    cm = c.mask()
    for (a, b) in (((47, 9), (34, 30)), ((34, 30), (14, 52)), ((54, 36), (36, 40)), ((34, 30), (36, 40)),
                   ((2, 26), (20, 28)), ((20, 28), (34, 30)), ((33, 57), (36, 40))):
        mid = ((a[0] + b[0]) / 2 + rng.uniform(-2, 2), (a[1] + b[1]) / 2 + rng.uniform(-2, 2))
        cm.line([a, mid, b], 0.35)
    crack = cm.arr() * m
    c.over((70, 76, 76), shift_mask(crack, c.ss // 2, c.ss // 2) * 0.4)
    c.over((210, 216, 214), crack * 0.8)
    c.over((222, 228, 226), edge_of(m, c, 0.8) * 0.75)
    c.a = c.a * m
    return hard_alpha(c.result())


@tex(22457, 'skylight_shards', kind='sprite')
def skylight_shards():
    """A cluster of smaller skylight shards, 32x32, to be drawn translucent: jagged pieces of the same grimy
    glass, each with a white broken edge."""
    w = h = 32
    rng = R(457)
    c = Canvas(w, h)
    allm = blank_mask(c)
    for (cx, cy, r) in ((10, 11, 6.5), (22, 8, 4.0), (23, 21, 6.0), (8, 24, 3.6), (15, 18, 2.4), (27, 13, 2.2),
                        (5, 15, 1.8), (16, 28, 2.4)):
        cx, cy = cx + rng.uniform(-0.6, 0.6), cy + rng.uniform(-0.6, 0.6)
        n = int(rng.integers(3, 5))
        a0 = rng.uniform(0, 2 * math.pi)
        pts = [(cx + r * rng.uniform(0.5, 1.1) * math.cos(a0 + k * 2 * math.pi / n),
                cy + r * rng.uniform(0.5, 1.1) * math.sin(a0 + k * 2 * math.pi / n)) for k in range(n)]
        sm = c.mask().poly(pts).arr()
        _pane_glass(c, rng, sm, (126, 134, 134), 0.3)
        c.over((222, 228, 226), edge_of(sm, c, 0.6) * 0.75)
        allm = np.maximum(allm, sm)
    c.a = c.a * allm
    return hard_alpha(c.result())


# =====================================================================================
# GAME OVER's pinball table: 22374 its side, 22375 its front (the cabinet as a box on chrome legs)
# =====================================================================================

def _chrome_leg(c, rng, x0, x1, y0, y1):
    """A dull chrome leg (round tube, lit from the left) from y0 down to a leveler foot at y1."""
    Y, X = YX(c)
    lm = c.mask().rect(x0, y0, x1, y1 - 1.6).arr()
    t = np.clip((X - x0) / max(0.5, x1 - x0), 0, 1)
    tube = ramp(t, [(0, (70, 72, 74)), (0.3, (150, 152, 150)), (0.55, (96, 98, 98)), (1, (40, 42, 44))])
    c.over(tube, lm)
    c.mul(0.8 + 0.3 * nz(c, 4, 2, rng, cy=12), lm)                           # pitting, grime
    c.over((120, 122, 120), c.mask().rect(x0 - 0.5, y0, x1 + 0.5, y0 + 1.2).arr())   # the bolt plate
    c.over((52, 52, 52), c.mask().rect(x0 + 0.6, y1 - 1.6, x1 - 0.6, y1 - 0.9).arr())  # leveler thread
    c.over((84, 84, 82), c.mask().rect(x0 - 0.6, y1 - 0.9, x1 + 0.6, y1).arr())        # the foot


def _pinball_box(c, rng, y_split, x_legs):
    """Shared: a black-laminate panel above y_split with a dull chrome rail along its top, scuffed; below it the
    near-black shadow under the cabinet and the chrome legs at x_legs [(x0, x1), ...]."""
    Y, X = YX(c)
    w, h = c.w, c.h
    c.put_rgb(ramp(stretch(0.7 * nz(c, 3, 2, rng) + 0.3 * nz(c, 24, 2, rng, cy=2), 0.3, 0.8),
                   [(0, (18, 18, 18)), (1, (25, 25, 25))]))
    panel = c.mask().rect(0, 0, w, y_split).arr()
    lam = ramp(stretch(0.6 * nz(c, 4, 3, rng) + 0.4 * nz(c, 32, 2, rng, cy=4), 0.3, 0.8),
               [(0, (29, 29, 29)), (0.6, (35, 35, 35)), (1, (41, 41, 41))])
    c.over(lam, panel)
    c.over((104, 106, 106), c.mask().rect(0, 0, w, 1.2).arr())               # the rail
    c.over((146, 148, 146), c.mask().rect(0, 0, w, 0.5).arr() * 0.7)
    c.over((14, 14, 14), c.mask().rect(0, 1.2, w, 1.8).arr() * 0.8)
    sc = c.mask()
    for _ in range(int(w / 4)):
        sx, sy = rng.uniform(0, w), rng.uniform(3, y_split - 1.5)
        L = rng.uniform(1.5, 6)
        sc.line([(sx, sy), (sx + L, sy + rng.uniform(-0.8, 0.8))], 0.3)
    c.over((82, 82, 82), sc.arr() * panel * 0.5)
    c.over((88, 88, 88), stretch(nz(c, 8, 2, rng), 0.5, 0.85) * panel * 0.15)       # dust film
    c.mul(1.2, c.mask().rect(0, y_split - 1.2, w, y_split - 0.6).arr())          # the bottom edge catching light
    c.mul(0.45, c.mask().rect(0, y_split, w, y_split + 1.5).arr())               # dark right under it
    for (x0, x1) in x_legs:
        _chrome_leg(c, rng, x0, x1, y_split, h)
    c.over((40, 40, 40), stretch(nz(c, 12, 2, rng), 0.5, 0.9) * (Y > h - 2) * 0.5)   # floor dust at the very bottom
    return panel


@tex(22374, 'pinball_side', kind='wall')
def pinball_side():
    """A pinball cabinet's side, 64x32: top 60 % black-laminate panel with a thin dull chrome rail along its top
    edge, scuffs and dust, no art; bottom 40 % the near-black shadow under the cabinet with a dull chrome leg
    (4 px, leveler foot) at the far left and the far right."""
    c = Canvas(64, 32)
    rng = R(374)
    _pinball_box(c, rng, 19, [(0.5, 4.5), (59.5, 63.5)])
    return c.result()


@tex(22375, 'pinball_front', kind='wall')
def pinball_front():
    """The same table's front, 32x32: a dark panel with a scratched, dull metal coin door (one bezel plate with
    two coin slots and square reject plates beside them, a blank faded price strip, the lock low at one side),
    the chrome rail along the top; the shadow below with the two legs at the edges."""
    c = Canvas(32, 32)
    rng = R(375)
    Y, X = YX(c)
    _pinball_box(c, rng, 19, [(0.5, 4.5), (27.5, 31.5)])
    door = c.mask().rect(8, 3.5, 24, 17).arr()
    c.over(ramp(stretch(nz(c, 6, 3, rng), 0.3, 0.8), [(0, (78, 80, 80)), (1, (100, 102, 100))]), door)
    bevel(c, 8, 3.5, 24, 17, 0.35)
    sc = c.mask()
    for _ in range(12):
        sx, sy = rng.uniform(8, 23), rng.uniform(4, 16)
        sc.line([(sx, sy), (sx + rng.uniform(-3, 3), sy + rng.uniform(-1, 1))], 0.25)
    c.over((140, 142, 140), sc.arr() * door * 0.5)
    c.over((60, 60, 60), c.mask().rect(9.6, 5.0, 22.4, 10.4).arr())                # one bezel plate for both slots
    c.over((84, 84, 82), c.mask().rect(9.6, 5.0, 22.4, 5.6).arr() * 0.6)
    for cx in (11.8, 17.6):
        c.over((12, 12, 12), c.mask().rect(cx - 0.35, 6.0, cx + 0.35, 9.4).arr())  # the slot
        c.over((70, 66, 62), c.mask().rect(cx + 1.2, 6.2, cx + 3.4, 9.2).arr())    # square reject plate
    c.over((112, 108, 96), c.mask().rect(10, 11.4, 22, 12.8).arr() * 0.55)         # blank price strip, faded
    c.over((120, 120, 116), c.mask().rect(20.2, 14.0, 22.0, 15.8).arr())           # the lock, low at one side
    c.over((30, 30, 30), c.mask().rect(21.0, 14.3, 21.3, 15.5).arr())
    c.over((104, 102, 98), stretch(nz(c, 8, 2, rng), 0.4, 0.8) * door * np.clip((Y - 12) / 5, 0, 1) * 0.35)
    return c.result()


# =====================================================================================
# Group A: the posters (STARLIGHT 6, BYTE SHACK, the bus shelter, the closing-down sale), years in the sun
# =====================================================================================

def fit_sw(text, width_px, spacing=1.3):
    """The stroke-font unit width that makes `text` span width_px."""
    units = sum(VWIDTH.get(ch.upper(), 4) for ch in text) + spacing * (len(text) - 1)
    return width_px / max(1e-6, units)


def _print_text(c, rng, text, y, colour, width_px=None, sw=None, sh=None, width=None, spacing=1.3, x=None,
                k=1.0, shadow=None, italic=0.0, m=None):
    """A printed line of the stroke font, centred at x (default the middle): sw from width_px when not given,
    sh ~ 1.25 sw, stroke ~ 0.7 sw; shadow: a colour for a 1 px drop shadow down-right.  Returns the mask."""
    x = c.w / 2 if x is None else x
    if sw is None:
        sw = fit_sw(text, width_px, spacing)
    sh = sw * 1.25 if sh is None else sh
    width = max(0.55, sw * 0.7) if width is None else width
    t = vtext(c, text, x, y, sw, sh, width, spacing=spacing, italic=italic)
    if m is not None:
        t = t * m
    if shadow is not None:
        c.over(shadow, np.clip(shift_mask(t, c.ss, c.ss) - t, 0, 1) * k * 0.8)
    c.over(colour, t * k)
    return t


def _poster_age(c, rng, m, fade=0.4, mono=0.6, border=2.0, tapes=(), tears=(), curl=None, stain_k=0.3,
                paper=(196, 188, 164), yellow=(196, 178, 132)):
    """Years on a sunny wall, applied to a printed poster inside mask m: bleached toward pale and nearly to
    monochrome, a yellowed paper border, water stains, rain runs and grime, torn-off pieces (tears: polygons cut
    out; the paper fibre left white along the tear), tape strips [(x, y, ang)], a corner curling away
    (curl: (corner, size) with corner one of 'br', 'bl', 'tr', 'tl').  Returns the alpha mask."""
    Y, X = YX(c)
    w, h = c.w, c.h
    desat(c, mono, m)
    wash(c, fade * (0.7 + 0.5 * nz(c, 3, 3, rng)) * m, (186, 180, 164))
    if border:
        inner = c.mask().rect(border, border, w - border, h - border).arr()
        c.over(noise_rgb(c, rng, [(0, yellow), (1, paper)], 10, 2), np.clip(m - inner, 0, 1))
        c.mul(0.9, np.clip(inner - c.mask().rect(border + 0.5, border + 0.5, w - border - 0.5, h - border - 0.5).arr(), 0, 1))
    stains(c, rng, stain_k, 3, bloom=(170, 154, 116), tide=(118, 98, 66), m=m)
    streaks(c, rng, 0.25, 20, colour=(0.78, 0.74, 0.66), top=0, m=m)
    alpha = m.copy()
    for pts in tears:
        cut = ragged(c, c.mask().poly(pts).arr(), rng, 1, 0.5, 30)
        alpha = alpha * (1 - cut)
        c.over((214, 208, 190), np.clip(dilate(cut, c.ss) - cut, 0, 1) * alpha * 0.85)
    if curl:
        corner, s = curl
        cx = w if 'r' in corner else 0
        cy = h if 'b' in corner else 0
        sx = -1 if 'r' in corner else 1
        sy = -1 if 'b' in corner else 1
        gone = c.mask().poly([(cx, cy), (cx + sx * s * 0.7, cy), (cx, cy + sy * s * 0.7)]).arr()
        flap = np.clip(c.mask().poly([(cx + sx * s, cy), (cx, cy + sy * s), (cx, cy + sy * s * 0.7),
                                      (cx + sx * s * 0.7, cy)]).arr(), 0, 1)
        c.over((0, 0, 0), blur(shift_mask(flap, int(sx * 2 * c.ss), int(sy * 2 * c.ss)), 3) * 0.4 * alpha * (1 - flap))
        c.over(noise_rgb(c, rng, [(0, (160, 152, 128)), (1, (184, 176, 152))], 10, 2), flap * alpha)
        alpha = alpha * (1 - gone)
    for (tx, ty, ang) in tapes:
        alpha = np.maximum(alpha, _tape(c, tx, ty, ang, 8, 3, 0.55))
    _dirt_soft(c, rng, 0.2, 4)
    return alpha


def _photo_grain(c, rng, m, lo=(20, 22, 26), hi=(70, 74, 78), k=1.0):
    """A dark, grainy half-tone photo area (film grain, no drawn shapes): returns nothing; fills m."""
    g = 0.75 * nz(c, 3, 3, rng) + 0.25 * up(rng.random((c.h, c.w)), c)
    c.over(ramp(stretch(g, 0.2, 0.9), [(0, lo), (1, hi)]), m * k)


@tex(22311, 'poster_dusk_undead', kind='sign')
def poster_dusk_undead():
    """DUSK OF THE UNDEAD, 64x96: lettering only on a bleached dusk-red field: the small tagline WHEN THERE'S NO
    MORE ROOM AT THE MALL over a big DUSK and OF THE UNDEAD, NOW SHOWING at the foot; sun-faded nearly to
    monochrome, a yellowed border, tape, a tear from the bottom edge, water stains."""
    w, h = 64, 96
    rng = R(311)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (70, 40, 44)), (0.55, (120, 62, 50)), (1, (40, 30, 34))]))
    m = c.mask().rect(0, 0, w, h).arr()
    _photo_grain(c, rng, c.mask().rect(2, 40, w - 2, 62).arr(), (28, 20, 22), (84, 54, 46), 0.85)
    for i, t in enumerate(('WHEN THERE\'S NO', 'MORE ROOM AT', 'THE MALL')):
        _print_text(c, rng, t, 6 + i * 4.6, (210, 200, 180), sw=0.62, sh=0.6, width=0.6)
    _print_text(c, rng, 'DUSK', 63, (190, 50, 40), width_px=54, sh=2.9, width=2.4, shadow=(20, 10, 10))
    _print_text(c, rng, 'OF THE UNDEAD', 82, (204, 194, 170), width_px=50, sh=0.95, width=0.85)
    _print_text(c, rng, 'NOW SHOWING', 89.5, (170, 150, 120), sw=0.5, sh=0.5, width=0.5)
    alpha = _poster_age(c, rng, m, fade=0.2, mono=0.4, tapes=((5, 3, -0.5), (59, 3, 0.5)),
                        tears=([(36, 96), (40, 86), (45, 89), (48, 96)],))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22312, 'poster_back_past', kind='sign')
def poster_back_past():
    """BACK TO THE PAST, 64x96: lettering only: BACK TO THE over a big PAST in faded chrome-orange, a pale
    horizon band, SALE ENDS YESTERDAY! at the foot; bleached blue-violet field, yellowed border, tape, the top
    right corner torn off, stains."""
    w, h = 64, 96
    rng = R(312)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (34, 32, 60)), (0.6, (70, 52, 84)), (0.62, (150, 110, 90)), (1, (40, 34, 50))]))
    m = c.mask().rect(0, 0, w, h).arr()
    _print_text(c, rng, 'BACK TO THE', 10, (200, 196, 200), width_px=46, sh=1.0, width=0.9)
    Y, X = YX(c)
    past = _print_text(c, rng, 'PAST', 22, (0, 0, 0), width_px=54, sh=3.3, width=2.6, italic=0.12, k=0.0)
    chrome = ramp(np.clip((Y - 22) / 20, 0, 1), [(0, (210, 170, 100)), (0.5, (230, 210, 170)), (0.52, (150, 90, 50)), (1, (200, 120, 60))])
    c.over((20, 14, 20), np.clip(shift_mask(past, c.ss, c.ss) - past, 0, 1) * 0.8)
    c.over(chrome, past)
    _photo_grain(c, rng, c.mask().rect(2, 60, w - 2, 76).arr(), (30, 26, 34), (90, 76, 80), 0.7)
    _print_text(c, rng, 'SALE ENDS', 79, (220, 200, 140), width_px=40, sh=0.95, width=0.8)
    _print_text(c, rng, 'YESTERDAY!', 85.5, (220, 200, 140), width_px=46, sh=0.95, width=0.8)
    alpha = _poster_age(c, rng, m, fade=0.22, mono=0.4, tapes=((5, 3, -0.5), (6, 93, 0.5), (58, 93, -0.5)),
                        tears=([(50, 0), (64, 0), (64, 14), (60, 10), (55, 6)],))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22351, 'poster_magic_eye', kind='sign')
def poster_magic_eye():
    """A 3-D stereogram poster, 64x96: a field of random coloured dots (no pictures, no repeats you could pick
    out), now bleached to a dusty pastel haze; IT'S A SAILBOAT! on a white band at the foot; yellowed border,
    tape, a long tear down from the top, stains."""
    w, h = 64, 96
    rng = R(351)
    c = Canvas(w, h)
    Y, X = YX(c)
    m = c.mask().rect(0, 0, w, h).arr()
    dots = rng.random((h, w))
    hue = nz(c, 3, 2, rng)
    base = ramp(hue, [(0, (90, 120, 150)), (0.35, (150, 100, 130)), (0.7, (110, 150, 100)), (1, (170, 150, 90))])
    v = up(np.where(dots > 0.5, 1.0, 0.4), c)
    c.put_rgb(base * v[..., None])
    band = c.mask().rect(2, 72, w - 2, h - 2).arr()
    c.over((214, 210, 200), band)
    _print_text(c, rng, 'IT\'S A', 75, (90, 90, 96), width_px=26, sh=1.1, width=0.9)
    _print_text(c, rng, 'SAILBOAT!', 83, (180, 50, 50), width_px=50, sh=1.4, width=1.2)
    alpha = _poster_age(c, rng, m, fade=0.2, mono=0.3, tapes=((5, 3, -0.5), (59, 3, 0.5)),
                        tears=([(30, 0), (36, 0), (34.5, 14), (33, 22), (31.5, 12)],))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22296, 'poster_mobile', kind='sign')
def poster_mobile():
    """BRICK-TEL ad, 64x96, lettering only: THE FUTURE / IS MOBILE over a plain faded field, the product name
    BRICK-TEL big in the middle, CALL ANYONE. ANYWHERE. and ONLY $3995 at the foot; sun-bleached to pale, a
    yellowed border, tape, a corner torn off, stains."""
    w, h = 64, 96
    rng = R(296)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (40, 50, 90)), (1, (70, 40, 90))]))
    m = c.mask().rect(0, 0, w, h).arr()
    _print_text(c, rng, 'THE FUTURE', 7, (226, 222, 210), width_px=50, sh=1.4, width=1.15)
    _print_text(c, rng, 'IS MOBILE', 18, (230, 200, 90), width_px=54, sh=2.0, width=1.7, shadow=(20, 20, 40))
    c.over((150, 150, 170), c.mask().rect(10, 38, 54, 38.8).arr() * 0.6)
    _print_text(c, rng, 'BRICK-TEL', 46, (224, 222, 220), width_px=52, sh=2.2, width=1.6)
    c.over((150, 150, 170), c.mask().rect(10, 63, 54, 63.8).arr() * 0.6)
    _print_text(c, rng, 'CALL ANYONE.', 68, (200, 200, 210), width_px=42, sh=0.85, width=0.7)
    _print_text(c, rng, 'ANYWHERE.', 73.5, (200, 200, 210), width_px=32, sh=0.85, width=0.7)
    c.over((24, 24, 30), c.mask().rect(2, 80, w - 2, 92).arr() * 0.7)
    _print_text(c, rng, 'ONLY $3995', 82, (230, 200, 90), width_px=48, sh=1.4, width=1.1)
    alpha = _poster_age(c, rng, m, fade=0.2, mono=0.35, tapes=((5, 3, -0.5), (59, 3, 0.5), (59, 93, -0.5)),
                        tears=([(0, 80), (8, 84), (12, 96), (0, 96)],))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22213, 'bus_ad', kind='sign')
def bus_ad():
    """The bus shelter's ad panel, 64x128: BACK TO THE PAST, COMING SOON, lettering only, behind scratched and
    grimy plexiglass in a dull aluminium frame; the poster sun-bleached nearly to monochrome, slipped down in its
    frame (a pale gap at the top), damp-stained at the bottom; the plexi cracked across a corner."""
    w, h = 64, 128
    rng = R(213)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (96, 98, 100)), (1, (124, 126, 126))], 40, 2, cy=4))
    bevel(c, 0, 0, w, h, 0.3)
    inner = c.mask().rect(4, 4, w - 4, h - 4).arr()
    c.over(vgrad(w, h, [(0, (30, 30, 56)), (0.65, (90, 60, 80)), (0.67, (170, 120, 90)), (1, (40, 34, 44))]), inner)
    gap = c.mask().rect(4, 4, w - 4, 9).arr()
    c.over((150, 146, 134), gap)
    _print_text(c, rng, 'BACK', 14, (220, 214, 210), width_px=46, sh=2.4, width=2.0)
    _print_text(c, rng, 'TO THE', 31, (220, 214, 210), width_px=34, sh=1.3, width=1.1)
    past = _print_text(c, rng, 'PAST', 41, (0, 0, 0), width_px=50, sh=3.0, width=2.4, italic=0.12, k=0.0)
    chrome = ramp(np.clip((Y - 41) / 18, 0, 1), [(0, (210, 170, 100)), (0.5, (230, 210, 170)), (0.52, (150, 90, 50)), (1, (200, 120, 60))])
    c.over((16, 12, 18), np.clip(shift_mask(past, c.ss, c.ss) - past, 0, 1) * 0.8)
    c.over(chrome, past)
    _photo_grain(c, rng, c.mask().rect(4, 64, w - 4, 104).arr(), (30, 26, 34), (96, 80, 84), 0.75)
    c.over((24, 22, 28), c.mask().rect(4, 106, w - 4, 124).arr() * 0.8)
    _print_text(c, rng, 'COMING', 108, (220, 200, 140), width_px=34, sh=1.1, width=0.95)
    _print_text(c, rng, 'SOON', 116, (220, 200, 140), width_px=24, sh=1.1, width=0.95)
    desat(c, 0.4, inner)
    wash(c, 0.2 * (0.7 + 0.5 * nz(c, 3, 3, rng)) * inner, (186, 180, 164))
    stains(c, rng, 0.35, 3, bloom=(160, 146, 110), tide=(110, 92, 62), m=inner * np.clip((Y - 80) / 40, 0, 1))
    # the plexiglass in front: haze, scratches, a crack across the bottom left corner
    c.over((150, 154, 156), inner * (0.12 + 0.1 * nz(c, 4, 2, rng)))
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(5, w - 5), rng.uniform(6, h - 6)
        a = rng.uniform(-0.5, 0.5) + (0 if rng.random() < 0.5 else math.pi / 2)
        L = rng.uniform(3, 12)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.3)
    c.over((190, 192, 190), sc.arr() * inner * 0.35)
    cm = c.mask().line([(4, 100), (12, 106), (16, 114), (22, 124)], 0.35).line([(12, 106), (4, 112)], 0.3).arr()
    c.over((200, 204, 202), cm * 0.6)
    c.mul(1 - 0.25 * stretch(nz(c, 6, 3, rng), 0.5, 0.85) * np.clip((Y - 96) / 30, 0, 1))
    screws(c, [(2, 2), (w - 2, 2), (2, h - 2), (w - 2, h - 2)], (80, 80, 78), 0.6)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22046, 'poster_closing_sale', kind='sign')
def poster_closing_sale():
    """CLOSING SALE, 64x64: a store's red-on-yellow sale poster, sun-faded to a pale cream with pinkish letters:
    CLOSING / SALE / 70% OFF / ALL MUST GO; water-stained from the bottom, a tear into the left edge, tape at the
    top, the bottom right corner curling off the wall."""
    w = h = 64
    rng = R(46)
    c = Canvas(w, h, bg=(214, 180, 70))
    m = c.mask().rect(0, 0, w, h).arr()
    Y, X = YX(c)
    c.over((170, 40, 34), c.mask().rect(0, 0, w, 15).arr())
    _print_text(c, rng, 'CLOSING', 3, (234, 226, 200), width_px=52, sh=1.6, width=1.6)
    _print_text(c, rng, 'SALE', 18, (170, 40, 34), width_px=50, sh=2.8, width=2.6, shadow=(110, 80, 30))
    _print_text(c, rng, '70% OFF', 39, (60, 50, 40), width_px=40, sh=1.3, width=1.2)
    _print_text(c, rng, 'ALL MUST GO', 51, (170, 40, 34), width_px=50, sh=1.2, width=1.1)
    alpha = _poster_age(c, rng, m, fade=0.32, mono=0.25, border=0, tapes=((6, 2, -0.4), (58, 2, 0.4)),
                        tears=([(0, 24), (9, 27), (6, 31), (0, 33)],), curl=('br', 16), stain_k=0.4)
    stains(c, rng, 0.35, 3, bloom=(190, 170, 120), tide=(130, 104, 66), m=alpha * np.clip((Y - 34) / 26, 0, 1))
    c.a = c.a * alpha
    return hard_alpha(c.result())


# =====================================================================================
# Group A: the painted and lightbox shop signs, the billboard, the video store's standee
# =====================================================================================

def _lightbox(c, rng, x0, y0, x1, y1, face, frame=(110, 110, 108), fw=2.0, fade=0.3):
    """An unlit lightbox sign: a dull aluminium frame (fw px) round a sun-faded acrylic face; dirt collects along
    the frame's inner edge and in a tide line at the bottom, dead bugs inside the bottom.  Returns the face
    mask."""
    Y, X = YX(c)
    fm = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.85 for v in frame)), (1, frame)], 60, 2, cy=4), fm)
    bevel(c, x0, y0, x1, y1, 0.3)
    face_m = c.mask().rect(x0 + fw, y0 + fw, x1 - fw, y1 - fw).arr()
    c.over(ramp(stretch(nz(c, 6, 3, rng), 0.25, 0.85), [(0, tuple(v * 0.88 for v in face)), (1, face)]), face_m)
    wash(c, fade * (0.7 + 0.5 * nz(c, 3, 2, rng)) * face_m, (180, 176, 166))
    inner_edge = np.clip(face_m - c.mask().rect(x0 + fw + 1.5, y0 + fw + 1.5, x1 - fw - 1.5, y1 - fw - 1.5).arr(), 0, 1)
    c.mul(0.82, inner_edge)
    bugs = speckle(c.w, c.h, 0.12, rng) & (np.arange(c.h)[:, None] > y1 - fw - 3) & (np.arange(c.h)[:, None] < y1 - fw)
    c.over((30, 26, 22), up(bugs.astype(float), c) * face_m * 0.7)
    return face_m


def _vinyl(c, rng, text, x, y, sw, sh, width, colour, spacing=1.3, italic=0.0, missing=(), peel=(), ghost_k=0.3,
           m=None, ghost=(196, 192, 182)):
    """Cut-vinyl or painted letters on a sign face: sun-faded, flaking a little; missing: indices of letters
    gone (a cleaner ghost of the letter and its adhesive edge), peel: indices half peeled (lower half gone)."""
    L = vletters(c, text, x, y, sw, sh, width, spacing=spacing, italic=italic)
    allm = blank_mask(c)
    Y, X = YX(c)
    for i, (lm, b) in enumerate(L):
        if lm is None:
            continue
        if m is not None:
            lm = lm * m
        if i in missing:
            _ghost(c, lm, ghost_k, ghost)
            continue
        if i in peel:
            cut = b[1] + b[3] * rng.uniform(0.45, 0.6)
            keep = (Y < cut + 0.6 * np.sin(X * 1.3)).astype(float)
            _ghost(c, lm * (1 - keep), ghost_k, ghost)
            lm = lm * keep
        flake = 1 - 0.8 * (nz(c, 60, 2, rng) > 0.68)
        c.over(colour, lm * flake)
        allm = np.maximum(allm, lm)
    return allm


@tex(22040, 'sign_megavolt', kind='sign')
def sign_megavolt():
    """MEGAVOLT ELECTRONICS, 256x64: a dead lightbox in a dull aluminium frame: the navy acrylic face bleached
    to a chalky slate blue, italic cream letters, the V's vinyl peeled off (its ghost left), ELECTRONICS small
    under it; grime along the frame, rain runs from the top, rust at the fixings.  No bolt, no swoosh."""
    w, h = 256, 64
    rng = R(40)
    c = Canvas(w, h, bg=(40, 40, 42))
    Y, X = YX(c)
    face = _lightbox(c, rng, 0, 0, w, h, (44, 58, 96), (112, 112, 110), 3, 0.35)
    _vinyl(c, rng, 'MEGAVOLT', 128, 9, 5.0, 5.0, 3.6, (214, 204, 170), spacing=1.25, italic=0.18, missing=(4,), m=face,
           ghost=(52, 68, 112), ghost_k=0.6)
    c.over((150, 140, 110), c.mask().rect(60, 44, 196, 45).arr() * 0.5)
    _vinyl(c, rng, 'ELECTRONICS', 128, 47.5, 1.6, 1.25, 1.1, (196, 190, 170), spacing=1.9, peel=(6,), m=face,
           ghost=(52, 68, 112), ghost_k=0.6)
    streaks(c, rng, 0.35, 48, colour=(0.66, 0.63, 0.58), top=3)
    rust_runs(c, rng, [(6, 6), (250, 6), (6, 58), (250, 58)], length=10, k=0.45)
    screws(c, [(6, 6), (250, 6), (6, 58), (250, 58)], (90, 88, 84))
    _dirt_soft(c, rng, 0.25, 5)
    return c.result()


@tex(22043, 'sign_bigbite', kind='sign')
def sign_bigbite():
    """BIG BITE, 128x32: the hot dog stand's painted sign: chunky red letters on a cream panel with a red border,
    sun-faded to brick pink on yellowed cream, the second B flaked away to a ghost; grease and grime, the border
    chipped.  No hot dog."""
    w, h = 128, 32
    rng = R(43)
    c = Canvas(w, h, bg=(150, 40, 34))
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (130, 40, 34)), (1, (156, 50, 40))], 40, 2))
    panel = c.mask().rect(3, 3, w - 3, h - 3).arr()
    c.over(noise_rgb(c, rng, [(0, (196, 180, 140)), (1, (214, 202, 168))], 30, 3), panel)
    _vinyl(c, rng, 'BIG BITE', 64, 6, 3.0, 3.2, 3.1, (164, 44, 36), spacing=1.25, missing=(4,), m=panel,
           ghost=(226, 216, 186), ghost_k=0.6)
    chip = (nz(c, 40, 3, rng) > 0.66).astype(float) * np.clip(1 - panel, 0, 1)
    c.over((120, 112, 96), chip)
    wash(c, 0.3 * (0.7 + 0.5 * nz(c, 3, 2, rng)), (190, 182, 166))
    desat(c, 0.25)
    streaks(c, rng, 0.35, 30, colour=(0.66, 0.6, 0.5), top=2)
    c.mul(1 - 0.3 * stretch(nz(c, 10, 3, rng), 0.45, 0.85) * np.clip((Y - 18) / 14, 0, 1))
    screws(c, [(1.5, 16), (w - 1.5, 16)], (80, 78, 74), 0.6)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22365, 'sign_be_kind', kind='sign')
def sign_be_kind():
    """BE KIND, REWIND!, 128x32: VIDEO VAULT's painted metal plaque: cream letters on faded blue enamel, the
    second line LATE FEES $1 A DAY smaller in pale yellow; enamel chipped to rusty steel at the edges and round
    the screw holes, one letter (the W) flaked off, grime.  No cassette, no arrows."""
    w, h = 128, 32
    rng = R(365)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (40, 58, 92)), (1, (52, 70, 104))], 30, 3))
    _vinyl(c, rng, 'BE KIND, REWIND!', 64, 5, 1.78, 2.4, 1.75, (220, 212, 190), spacing=1.25, missing=(11,),
           ghost=(58, 80, 122), ghost_k=0.65)
    _vinyl(c, rng, 'LATE FEES $1 A DAY', 64, 22, 0.98, 0.95, 0.85, (214, 196, 120), spacing=1.5)
    chip = (nz(c, 30, 3, rng) > 0.6).astype(float)
    edge = np.clip(1 - c.mask().rect(2.5, 2.5, w - 2.5, h - 2.5).arr(), 0, 1)
    rim = chip * edge
    for (sx, sy) in ((4, 16), (w - 4, 16)):
        rim = np.maximum(rim, c.mask().circle(sx, sy, 2.2).arr() * chip)
    c.over(noise_rgb(c, rng, [(0, (90, 62, 44)), (1, (124, 92, 64))], 40, 2), rim)
    c.over((210, 206, 196), np.clip(dilate(rim, 1) - rim, 0, 1) * 0.35)
    screws(c, [(4, 16), (w - 4, 16)], (70, 68, 64), 0.7)
    rust_runs(c, rng, [(4, 17), (w - 4, 17)], length=8, k=0.45, width=0.7)
    wash(c, 0.25 * (0.7 + 0.5 * nz(c, 3, 2, rng)), (170, 170, 166))
    streaks(c, rng, 0.3, 30, colour=(0.7, 0.66, 0.6), top=0)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22280, 'sign_sugar_rush', kind='sign')
def sign_sugar_rush():
    """SUGAR RUSH, 256x64: the candy store's fascia sign, unlit: raised plastic letters, once hot pink, faded to
    a dusty rose on a sun-bleached mint fascia; the R of SUGAR gone (ghost and stud holes), the H hanging from one
    stud; CANDY - SWEETS - TREATS painted under it, flaking; grime, rain runs.  No lollipop."""
    w, h = 256, 64
    rng = R(280)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (150, 170, 158), (122, 140, 130), 0.5))
    Y, X = YX(c)
    _cap_strip(c, rng, 0, 2.5, (110, 108, 104))
    band = c.mask().rect(0, 49, w, 60).arr()
    c.over(col((174, 160, 150))[None, None, :] * (0.88 + 0.24 * nz(c, 40, 3, rng, cy=4))[..., None], band)
    bevel(c, 0, 49, w, 60, 0.18)
    channel_letters(c, rng, 'SUGAR RUSH', 128, 8, 4.2, 5.6, 3.6, (184, 112, 132), ret=(110, 66, 80),
                    spacing=1.35, missing=(4,), hang={9: 20}, ghost=(176, 190, 180), ghost_k=0.55)
    for i, (m, b) in enumerate(vletters(c, 'CANDY - SWEETS - TREATS', 128, 51.5, 1.5, 1.2, 1.05, spacing=1.6)):
        if m is None:
            continue
        flake = 1 - 0.85 * (nz(c, 70, 2, rng) > 0.64)
        c.over((150, 96, 112), m * flake * 0.85)
    desat(c, 0.2)
    streaks(c, rng, 0.4, 44, colour=(0.62, 0.6, 0.56), top=3)
    c.mul(1 - 0.3 * np.clip((Y - 54) / 10, 0, 1) * stretch(nz(c, 20, 3, rng), 0.3, 0.8))
    rust_runs(c, rng, [(4, 30), (252, 30)], length=16, k=0.4)
    screws(c, [(4, 30), (252, 30)], (90, 88, 84))
    bevel(c, 0, 0, w, h, 0.2)
    _dirt_soft(c, rng, 0.22)
    return c.result()


@tex(22381, 'billboard_dollar', kind='sign')
def billboard_dollar():
    """I'D BUY THAT FOR A DOLLAR!, 256x128: the roadside billboard, lettering only: big painted letters on a
    sun-bleached yellow ground and WEEKNIGHTS 8 PM - ONLY ON CH 6 in a dark band; the paper sheets lifting and
    peeling in vertical strips to the grey backing and an older blue ad below, rain-streaked; the steel frame,
    its catwalk and rail along the bottom."""
    w, h = 256, 128
    rng = R(381)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (58, 60, 62)), (1, (76, 78, 80))], 30, 2))                # the frame
    face = c.mask().rect(4, 4, w - 4, 108).arr()
    c.over(noise_rgb(c, rng, [(0, (196, 172, 96)), (1, (214, 194, 120))], 12, 3), face)
    for sx in range(4, w - 4, 31):                                                     # the paper sheet seams
        c.mul(0.9, c.mask().rect(sx, 4, sx + 0.6, 108).arr())
    c.mul(0.92, c.mask().rect(4, 56, w - 4, 56.6).arr())
    _print_text(c, rng, 'I\'D BUY THAT', 12, (150, 44, 34), width_px=200, sh=3.4, width=3.4, x=128, shadow=(100, 80, 40))
    _print_text(c, rng, 'FOR A DOLLAR!', 40, (150, 44, 34), width_px=220, sh=3.4, width=3.4, x=128, shadow=(100, 80, 40))
    c.over((40, 40, 50), c.mask().rect(4, 82, w - 4, 104).arr() * 0.85)
    _print_text(c, rng, 'WEEKNIGHTS 8 PM - ONLY ON CH 6', 88, (210, 200, 170), width_px=200, sh=1.6, width=1.4, x=128)
    # years outside: bleached, peeling strips, rain
    wash(c, 0.3 * (0.6 + 0.6 * nz(c, 4, 3, rng)) * face, (196, 190, 176))
    desat(c, 0.35, face)
    # whole paper sheets (31 px between seams) lifting off: the grey backing or an older blue ad under them
    for (sx, pts, older, flap) in ((35, [(4, 4), (35, 4), (35, 9), (26, 14), (16, 10), (8, 15), (4, 12)], False, True),
                                   (159, [(159, 70), (172, 62), (183, 66), (190, 60), (190, 108), (159, 108)], True, False),
                                   (221, [(229, 4), (252, 4), (252, 40), (244, 30), (236, 18)], False, True),
                                   (97, [(97, 92), (110, 86), (122, 90), (128, 84), (128, 108), (97, 108)], False, False)):
        strip = ragged(c, c.mask().poly(pts).arr(), rng, 1, 0.6, 40) * face
        under = noise_rgb(c, rng, [(0, (76, 96, 124)), (1, (100, 118, 142))], 20, 2) if older else             noise_rgb(c, rng, [(0, (118, 116, 110)), (1, (142, 140, 132))], 30, 2)
        c.over(under, strip)
        if older:                                                                    # a scrap of the old ad's lettering
            c.over((190, 186, 170), vtext(c, 'SAVE', 175, 80, 2.0, 2.4, 1.6) * strip * 0.6)
        c.over((220, 214, 196), np.clip(dilate(strip, c.ss) - strip, 0, 1) * face * 0.8)
        if flap:                                                                     # the torn piece hanging off
            ys = max(p[1] for p in pts)
            xs0, xs1 = min(p[0] for p in pts), max(p[0] for p in pts)
            hang = c.mask().poly([(xs0 + 4, ys - 6), (xs1 - 6, ys - 10), (xs1 - 9, ys + 8), (xs0 + 7, ys + 12)]).arr() * face
            c.over((0, 0, 0), blur(shift_mask(hang, 2 * c.ss, 2 * c.ss), 3) * 0.45)
            c.over(noise_rgb(c, rng, [(0, (170, 158, 124)), (1, (194, 182, 146))], 20, 2), hang)
            c.mul(0.85 + 0.25 * np.clip((Y - (ys - 10)) / 20, 0, 1), hang)
    streaks(c, rng, 0.45, 50, colour=(0.66, 0.62, 0.55), top=4, m=face)
    stains(c, rng, 0.25, 4, bloom=(170, 150, 100), tide=(120, 96, 60), m=face)
    # the catwalk: grating, rail, posts
    c.over((36, 36, 38), c.mask().rect(0, 108, w, 113).arr())
    for gx in range(0, w, 3):
        c.over((78, 76, 72), c.mask().rect(gx, 108.5, gx + 1, 112.5).arr() * 0.6)
    c.over((92, 90, 86), c.mask().rect(0, 113, w, 114.2).arr())
    c.over((24, 24, 26), c.mask().rect(0, 114.2, w, h).arr())
    for px in range(8, w, 40):
        c.over((84, 82, 78), c.mask().rect(px, 96, px + 1.2, 108).arr())
    c.over((90, 88, 84), c.mask().rect(0, 96, w, 97).arr())
    c.over((84, 82, 78), c.mask().rect(0, 102, w, 102.8).arr() * 0.8)
    for lx in (40, 120, 200):                                                       # the lamp arms, dead
        c.over((70, 70, 70), c.mask().line([(lx, 114), (lx, 120), (lx + 6, 124)], 1.0).arr())
        c.over((50, 50, 50), c.mask().rect(lx + 4, 122.5, lx + 10, 126).arr())
    rust_runs(c, rng, [(px, 108) for px in range(8, w, 40)], length=10, k=0.5)
    _dirt_soft(c, rng, 0.22, 5)
    return c.result()


@tex(22367, 'standee_dawn', kind='sprite')
def standee_dawn():
    """DAWN OF THE MALL standee, 64x128: a cardboard floor standee, lettering only: DAWN OF THE / MALL in faded
    blood red on a bleached grey-green field, NOW ON VIDEO in a band at the foot; sun-bleached on its window
    side, a corner torn away and the top edge bent over, scuffed, its cardboard easel foot showing at the
    bottom."""
    w, h = 64, 128
    rng = R(367)
    c = Canvas(w, h)
    Y, X = YX(c)
    shape = c.mask().poly([(6, 4), (58, 4), (58, 116), (6, 116)]).arr()
    c.over(vgrad(w, h, [(0, (60, 70, 66)), (0.5, (90, 96, 86)), (1, (50, 54, 52))]), shape)
    ph = c.mask().rect(6, 44, 58, 96).arr() * shape
    c.over(vgrad(w, h, [(0, (40, 36, 40)), (0.36, (60, 46, 50)), (0.52, (150, 84, 56)), (0.6, (60, 44, 44)), (1, (30, 30, 32))]), ph)
    _photo_grain(c, rng, ph * (Y > 62), (24, 24, 26), (70, 66, 62), 0.85)
    c.over((20, 20, 22), c.mask().poly([(6, 66), (14, 60), (18, 63), (26, 58), (34, 62), (44, 57), (50, 61), (58, 59), (58, 70), (6, 70)]).arr() * ph)
    _print_text(c, rng, 'DAWN OF THE', 8, (220, 214, 200), width_px=46, x=32, sh=1.3, width=1.05)
    _print_text(c, rng, 'MALL', 17, (160, 40, 34), width_px=48, x=32, sh=3.6, width=2.8, shadow=(30, 20, 20))
    _print_text(c, rng, 'SHOP TILL YOU DROP', 39, (200, 196, 186), width_px=46, x=32, sh=0.7, width=0.6)
    c.over((26, 26, 26), c.mask().rect(6, 98, 58, 112).arr() * shape)
    _print_text(c, rng, 'NOW ON VIDEO', 101.5, (214, 206, 180), width_px=46, x=32, sh=1.2, width=1.0)
    desat(c, 0.35, shape)
    side = np.clip((58 - X) / 52, 0, 1)                                              # the window side bleached
    wash(c, (0.15 + 0.35 * side) * (0.7 + 0.5 * nz(c, 3, 2, rng)) * shape, (196, 190, 176))
    torn = ragged(c, c.mask().poly([(42, 116), (58, 116), (58, 92), (52, 100), (48, 108)]).arr(), rng, 2, 0.6, 30)
    alpha = shape * (1 - torn)
    c.over((150, 132, 100), np.clip(dilate(torn, c.ss) - torn, 0, 1) * alpha)          # the corrugated edge
    flap = c.mask().poly([(6, 4), (24, 4), (20, 11), (6, 9)]).arr()                  # the corner bent over
    alpha = alpha * (1 - c.mask().poly([(6, 4), (24, 4), (6, 9)]).arr())
    back = c.mask().poly([(6, 9), (20, 11), (24, 4)]).arr()
    c.over((0, 0, 0), blur(shift_mask(back, c.ss, 2 * c.ss), 3) * alpha * 0.35)
    c.over(noise_rgb(c, rng, [(0, (136, 118, 88)), (1, (160, 142, 108))], 20, 2), back)
    alpha = np.maximum(alpha, back)
    sc = c.mask()
    for _ in range(10):
        sx, sy = rng.uniform(8, 56), rng.uniform(70, 114)
        sc.line([(sx, sy), (sx + rng.uniform(-4, 4), sy + rng.uniform(-1, 1))], 0.4)
    c.over((150, 132, 100), sc.arr() * alpha * 0.5)
    foot = c.mask().poly([(14, 116), (50, 116), (54, 127), (10, 127)]).arr()          # the easel foot
    c.over(noise_rgb(c, rng, [(0, (110, 94, 70)), (1, (132, 114, 86))], 30, 2, cy=4), foot)
    c.mul(0.7, c.mask().rect(10, 116, 54, 117.2).arr())
    alpha = np.maximum(alpha, foot)
    c.mul(1 - 0.25 * stretch(nz(c, 6, 3, rng), 0.5, 0.85) * np.clip((Y - 90) / 30, 0, 1))
    _dirt_soft(c, rng, 0.2, 4)
    c.a = c.a * alpha
    return hard_alpha(c.result())


# =====================================================================================
# Group A: the arcade's cabinets, ZOLTAR and the prize counter; the toy box, the TVs, CRTs and the register
# =====================================================================================

def _cab2(seed, body, art, mq_bg, lines, ink, crack=False, gone_button=1):
    """An arcade cabinet, front view, 64x128 sprite, long switched off: the marquee's plastic sun-faded, its
    title only (lines: [(text, y, width_px, sh)]); the tube dead dark glass with a faint reflection (cracked);
    the control panel faded, a button gone; the coin door's lights dead; dust and scuffs, no outlines."""
    w, h = 64, 128
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    bc = _faded(body, 0.35)
    dark = tuple(v * 0.6 for v in bc)
    cab = c.mask().rect(8, 2, 56, 126).arr()
    c.over((0, 0, 0), blur(shift_mask(cab, c.ss, 0), 3) * 0.35)
    c.over(noise_rgb(c, rng, [(0, dark), (1, bc)], 30, 3), cab)
    for x0 in (8, 54):                                                    # the side panels' edges
        c.over(_faded(art, 0.45), c.mask().rect(x0, 30, x0 + 2, 110).arr() * 0.8)
        c.mul(0.75, c.mask().rect(x0, 2, x0 + 2, 126).arr())
    mq = c.mask().rect(10, 6, 54, 24).arr()
    c.over(noise_rgb(c, rng, [(0, _faded(mq_bg, 0.3)), (1, _faded(mq_bg, 0.15))], 12, 2), mq)
    for (text, y, wpx, sh) in lines:
        _print_text(c, rng, text, y, _faded(ink, 0.35), width_px=wpx, sh=sh, width=max(0.9, sh * 0.6), x=32, m=mq)
    wash(c, 0.25 * mq * (0.7 + 0.5 * nz(c, 4, 2, rng)), (170, 166, 156))
    c.over((150, 146, 136), mq * stretch(nz(c, 20, 2, rng), 0.5, 0.9) * 0.25)              # dust film
    c.over((30, 30, 32), c.mask().rect(10, 5, 54, 6).arr())
    c.over((30, 30, 32), c.mask().rect(10, 24, 54, 25).arr())
    c.over((24, 24, 26), c.mask().rect(10, 25, 54, 66).arr())                              # the bezel
    c.over((40, 40, 44), rr_mask(c, 12, 27, 52, 64, 3) - rr_mask(c, 14, 29, 50, 62, 3) * 1.0)
    scr = rr_mask(c, 14, 29, 50, 62, 3)
    c.over(noise_rgb(c, rng, [(0, (20, 24, 24)), (1, (30, 34, 34))], 20, 2), scr)
    cx, cy = 22, 36
    d = np.sqrt(((X - cx) / 36) ** 2 + ((Y - cy) / 33) ** 2)
    c.over((80, 86, 86), scr * np.exp(-(d / 0.3) ** 2) * 0.3)
    c.over((104, 110, 108), scr * np.exp(-(((X - 14) - (Y - 29) * 0.8 - 20) / 0.8) ** 2) * 0.18)
    c.over((120, 116, 108), scr * stretch(nz(c, 30, 2, rng), 0.5, 0.9) * 0.2)
    if crack:
        cm = _crack_star(c, rng, 38, 40, 9, 0.0)
        c.over((150, 154, 150), cm * scr * 0.6)
    cp = c.mask().poly([(8, 67), (56, 67), (60, 80), (4, 80)]).arr()
    c.over(noise_rgb(c, rng, [(0, dark), (1, bc)], 20, 2), cp)
    c.mul(1.15, c.mask().poly([(8, 67), (56, 67), (56.5, 68.5), (7.5, 68.5)]).arr())
    c.over(_faded(art, 0.4), c.mask().poly([(10, 69), (54, 69), (57, 78), (7, 78)]).arr() * 0.5)
    c.over((30, 30, 34), c.mask().line([(18, 77), (19, 71)], 1.4).arr())
    circ(c, (120, 56, 52), 19, 70.5, 2.2)
    circ(c, (156, 110, 104), 18.4, 69.8, 0.6, 0.6)
    for k, colr in enumerate(((150, 70, 64), (160, 146, 90), (80, 110, 140))):
        circ(c, (20, 20, 22), 33 + k * 7, 75, 2.1)
        if k != gone_button:
            circ(c, _faded(colr, 0.2), 33 + k * 7, 74.6, 1.7)
    c.over(tuple(v * 0.5 for v in dark), c.mask().rect(4, 79, 60, 83).arr())
    door = c.mask().rect(22, 90, 42, 112).arr()
    c.over(noise_rgb(c, rng, [(0, (80, 80, 82)), (1, (102, 102, 104))], 12, 2), door)
    bevel(c, 22, 90, 42, 112, 0.3)
    for cxx in (28, 36):
        c.over((70, 44, 30), c.mask().rect(cxx - 2.5, 94, cxx + 2.5, 103).arr())
        c.over((110, 70, 44), c.mask().rect(cxx - 2, 94.5, cxx + 2, 102.5).arr() * 0.8)
        c.over((16, 16, 16), c.mask().rect(cxx - 0.5, 96, cxx + 0.5, 101).arr())
    _print_text(c, rng, '25C', 105, (54, 54, 56), sw=0.9, sh=0.9, width=0.7, x=32)
    c.over((18, 18, 20), c.mask().rect(8, 118, 56, 126).arr())
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(9, 55), rng.uniform(84, 125)
        sc.line([(sx, sy), (sx + rng.uniform(-4, 4), sy + rng.uniform(-0.8, 0.8))], 0.35)
    c.over((130, 126, 118), sc.arr() * cab * 0.4)
    c.over((120, 114, 104), stretch(nz(c, 10, 2, rng), 0.45, 0.85) * np.clip((Y - 100) / 26, 0, 1) * cab * 0.3)
    _dirt_soft(c, rng, 0.2, 5)
    return hard_alpha(c.result())


@tex(22331, 'arcade_duke_kong', kind='sprite')
def arcade_duke_kong():
    """DUKE KONG cabinet, 64x128, dead: faded red body, the marquee's title only (DUKE KONG, sun-faded orange on
    bleached navy), a dark dead tube, a button gone, coin lights dead, dust."""
    return _cab2(331, (150, 40, 36), (200, 160, 60), (30, 36, 90), [('DUKE', 7.5, 30, 1.25), ('KONG', 16, 30, 1.25)],
                 (220, 120, 70))


@tex(22332, 'arcade_pac_pig', kind='sprite')
def arcade_pac_pig():
    """PAC-PIG cabinet, 64x128, dead: faded yellow body, PAC-PIG on the marquee only, a dark cracked tube."""
    return _cab2(332, (190, 160, 50), (60, 80, 170), (24, 22, 36), [('PAC-PIG', 11, 40, 1.4)], (230, 200, 90),
                 crack=True, gone_button=2)


@tex(22333, 'arcade_space_invadukes', kind='sprite')
def arcade_space_invadukes():
    """SPACE INVADUKES cabinet, 64x128, dead: charcoal body, SPACE over INVADUKES on the marquee only."""
    return _cab2(333, (50, 48, 56), (130, 80, 170), (40, 24, 60), [('SPACE', 7.5, 28, 1.3), ('INVADUKES', 17, 40, 0.85)],
                 (200, 200, 210), gone_button=0)


@tex(22334, 'arcade_street_brawler', kind='sprite')
def arcade_street_brawler():
    """STREET BRAWLER cabinet, 64x128, dead: faded blue body, STREET over BRAWLER on the marquee only."""
    return _cab2(334, (50, 76, 150), (190, 60, 50), (90, 26, 30), [('STREET', 7.5, 36, 1.25), ('BRAWLER', 16, 40, 1.25)],
                 (230, 200, 90))


@tex(22408, 'zoltar')
def zoltar():
    """ZOLTAR SPEAKS, 64x128 (a wall face, 448 x 896 units): the fortune teller's booth, dead: a dark carved
    wood cabinet with an arched crown, ZOLTAR in faded gold on its marquee, the ring of bulbs all dead or gone;
    the window's glass dark and cracked, the fortune teller gone from it (his bare stand left, his dusty sheet
    in a heap on the table, round 5); the ZOLTAR SPEAKS
    plate and the coin plate tarnished, the card slot empty."""
    w, h = 64, 128
    rng = R(408)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (30, 30, 34)), (1, (40, 40, 44))], 8, 3))              # the wall behind
    crown = c.mask().poly([(4, 22), (4, 11), (14, 4), (50, 4), (60, 11), (60, 22)]).arr()
    cab = np.maximum(c.mask().rect(4, 20, 60, 122).arr(), crown)
    c.over((0, 0, 0), blur(shift_mask(cab, c.ss, 0), 3) * 0.4)
    c.over(noise_rgb(c, rng, [(0, (62, 32, 26)), (1, (84, 46, 34))], 40, 3, cy=6), cab)
    c.mul(1 + 0.15 * relief(cab, 8, 2), cab)
    mq = c.mask().poly([(10, 19), (10, 13), (17, 9), (47, 9), (54, 13), (54, 19)]).arr()
    c.over(noise_rgb(c, rng, [(0, (66, 30, 34)), (1, (84, 40, 42))], 20, 2), mq)
    _vinyl(c, rng, 'ZOLTAR', 32, 11.2, 1.45, 1.15, 1.1, (186, 154, 92), spacing=1.4, m=mq)
    bulbs = [(6.5, 13), (9, 9.5), (13, 6.8), (19, 6.2), (25, 6.2), (31, 6.2), (37, 6.2), (43, 6.2), (49, 6.6),
             (54, 8.8), (57.5, 12)]
    for i, (bx, by) in enumerate(bulbs):
        circ(c, (24, 20, 18), bx, by, 1.0)
        if i in (2, 6, 9):
            continue                                                                  # gone, the socket left
        circ(c, (128, 122, 108), bx, by, 0.9)
        circ(c, (70, 64, 56), bx + 0.2, by + 0.2, 0.35, 0.8)                         # the dead filament
        circ(c, (170, 164, 150), bx - 0.3, by - 0.4, 0.3, 0.6)
    for (y0, y1) in ((20, 21.2), (73, 74.2), (110, 111.2)):                           # the tarnished brass trim
        c.over((112, 92, 58), c.mask().rect(4, y0, 60, y1).arr() * 0.8)
    win = c.mask().rect(9, 24, 55, 71).arr()
    c.over((12, 12, 14), win)
    c.over((20, 18, 18), c.mask().rect(9, 64, 55, 71).arr())                          # his table top
    # (round 5: the shrouded figure read as a hooded ghost; now the figure is gone, the bare stand he was bolted
    # to left in the window, his sheet slid off into a heap on the table)
    post = c.mask().rect(31, 34, 33, 62).arr() * win
    c.over((70, 66, 60), post)
    c.over((96, 92, 84), c.mask().rect(31, 34, 31.6, 62).arr() * win * 0.7)
    c.over((64, 60, 54), c.mask().rect(27, 33, 37, 35).arr() * win)                   # the bracket at its top
    c.over((58, 54, 50), c.mask().rect(28, 61, 36, 64).arr() * win)                   # its foot
    heap = c.mask().poly([(12, 71), (13, 66), (18, 62), (24, 63), (29, 60), (35, 62), (40, 59), (46, 62),
                          (51, 66), (52, 71)]).arr() * win
    folds = 0.65 + 0.35 * (0.5 + 0.5 * np.sin((X - 32) * 1.7 + (Y - 60) * 0.9 + 3 * nz(c, 6, 2, rng)))
    c.over(col((112, 108, 98))[None, None, :] * folds[..., None], heap)
    c.over((150, 144, 128), heap * np.clip(1 - (Y - 59) / 4, 0, 1) * 0.4)             # dust on its top
    Yi = (Y - 24) / 47
    refl = np.exp(-(((X - 9) - (Y - 24) * 0.6 - 18) / 3.0) ** 2)
    c.over((110, 116, 116), refl * win * 0.18)
    c.over((120, 114, 100), win * stretch(nz(c, 10, 3, rng), 0.45, 0.9) * (0.15 + 0.2 * Yi))
    cm = _crack_star(c, rng, 44, 34, 11, 0.0)
    c.over((176, 180, 176), cm * win * 0.6)
    c.over((104, 86, 54), np.clip(c.mask().rect(8, 23, 56, 72).arr() - win, 0, 1))
    plate = c.mask().rect(12, 77, 52, 88).arr()
    c.over((30, 24, 22), plate)
    _vinyl(c, rng, 'ZOLTAR', 32, 78.2, 0.9, 0.6, 0.6, (170, 140, 86), spacing=1.4, m=plate)
    _vinyl(c, rng, 'SPEAKS', 32, 83, 0.9, 0.6, 0.6, (170, 140, 86), spacing=1.4, m=plate)
    cp = c.mask().rect(22, 91, 42, 106).arr()
    c.over(noise_rgb(c, rng, [(0, (90, 80, 60)), (1, (112, 100, 74))], 10, 2), cp)
    bevel(c, 22, 91, 42, 106, 0.3)
    c.over((20, 18, 16), c.mask().rect(31.4, 93, 32.6, 99).arr())                      # coin slot
    c.over((20, 18, 16), c.mask().rect(26, 102, 38, 103.4).arr())                      # card slot
    screws(c, [(24, 93), (40, 93), (24, 104), (40, 104)], (130, 116, 84), 0.5)
    c.over((20, 16, 14), c.mask().rect(4, 114, 60, 122).arr() * 0.6)
    c.over((22, 22, 24), c.mask().rect(0, 122, w, h).arr())
    c.over((110, 104, 92), stretch(nz(c, 10, 2, rng), 0.45, 0.85) * cab * np.clip((Y - 90) / 30, 0, 1) * 0.25)
    streaks(c, rng, 0.2, 24, colour=(0.8, 0.76, 0.7), top=4, m=cab)
    _dirt_soft(c, rng, 0.2, 5)
    return c.result()


@tex(22421, 'good_guys_box', kind='wall')
def good_guys_box():
    """A GOOD GUYS doll box, 64x128 (a box face, 448 x 896 units), opaque: faded red and blue printed card,
    GOOD GUYS lettering at the top and FRIENDS TO THE END at the foot, sun-bleached and scuffed through to brown
    cardboard at the edges; the window empty: its plastic torn open, the tray inside bare with the twist-tie holes
    where the doll was."""
    w, h = 64, 128
    rng = R(421)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (50, 70, 118)), (1, (62, 84, 132))], 20, 3))
    c.over(noise_rgb(c, rng, [(0, (140, 40, 38)), (1, (160, 50, 44))], 20, 2), c.mask().rect(0, 0, w, 25).arr())
    c.over(noise_rgb(c, rng, [(0, (140, 40, 38)), (1, (160, 50, 44))], 20, 2), c.mask().rect(0, 106, w, h).arr())
    _print_text(c, rng, 'GOOD GUYS', 6, (236, 226, 200), width_px=54, sh=1.9, width=1.5, x=32, shadow=(60, 20, 20))
    for i, t in enumerate(('FRIENDS TO', 'THE END')):
        _print_text(c, rng, t, 110 + i * 7, (230, 210, 120), width_px=40 - i * 8, sh=1.0, width=0.9, x=32)
    win = rr_mask(c, 7, 28, 57, 103, 3)
    c.over((24, 26, 34), win)
    tray = rr_mask(c, 12, 33, 52, 99, 4)
    c.over(noise_rgb(c, rng, [(0, (70, 82, 108)), (1, (84, 96, 122))], 12, 2), tray)
    c.mul(1.25, np.clip(tray - shift_mask(tray, c.ss, c.ss), 0, 1))
    c.mul(0.6, np.clip(tray - shift_mask(tray, -c.ss, -c.ss), 0, 1))
    for (hx, hy) in ((24, 46), (40, 46), (26, 70), (38, 70), (28, 92), (36, 92)):
        circ(c, (20, 20, 26), hx, hy, 0.6)
        circ(c, (20, 20, 26), hx + 1.6, hy, 0.6)
    c.over((150, 150, 160), win * np.exp(-(((X - 7) - (Y - 28) * 0.5 - 6) / 2.5) ** 2) * 0.25)   # the plastic's sheen
    hole = ragged(c, c.mask().poly([(30, 30), (54, 30), (54, 62), (44, 56), (36, 48)]).arr(), rng, 1, 0.6, 30) * win
    c.over((24, 26, 34), hole * 0.3)
    c.over((190, 196, 200), np.clip(dilate(hole, c.ss) - hole, 0, 1) * win * 0.6)
    flap = c.mask().poly([(36, 48), (44, 56), (40, 72), (32, 64)]).arr()
    c.over((150, 156, 164), flap * 0.35)
    c.over((200, 204, 208), edge_of(flap, c, 0.5) * 0.5)
    c.over((150, 140, 120), np.clip(c.mask().rect(6, 27, 58, 104).arr() - win, 0, 1) * 0.6)    # the window's card edge
    desat(c, 0.3)
    wash(c, 0.28 * (0.6 + 0.6 * nz(c, 3, 3, rng)), (180, 176, 164))
    edge = np.clip(1 - c.mask().rect(3, 3, w - 3, h - 3).arr(), 0, 1)
    scuff = np.clip(edge * (nz(c, 20, 3, rng) > 0.45) + (nz(c, 30, 3, rng) > 0.78) * 0.7, 0, 1)
    c.over(noise_rgb(c, rng, [(0, (120, 96, 66)), (1, (140, 114, 80))], 30, 2), scuff * (1 - win))
    c.mul(0.75, c.mask().rect(0, 0, 1.5, h).arr())
    c.mul(0.75, c.mask().rect(w - 1.5, 0, w, h).arr())
    crush = c.mask().poly([(0, 0), (10, 0), (0, 12)]).arr()
    c.mul(0.8, crush)
    c.over((126, 102, 70), crush * 0.6)
    streaks(c, rng, 0.25, 24, colour=(0.78, 0.74, 0.66), top=0)
    _dirt_soft(c, rng, 0.2, 5)
    return c.result()


@tex(22337, 'prize_counter')
def prize_counter():
    """The arcade's prize counter, 64x64 (on a counter 288 high: drawn tall to read right squashed): a glass case
    along the top, its two glass shelves nearly empty: a few faded boxes, a lone ball, a coil toy, blank price
    tags; PRIZES in faded letters on the header strip; below it a plain worn laminate front, chipped along the
    edges, kicked and scuffed."""
    w, h = 64, 64
    rng = R(337)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (30, 30, 34)), (1, (40, 40, 44))], 16, 2))
    c.over((26, 24, 30), c.mask().rect(0, 0, w, 9).arr())
    _vinyl(c, rng, 'PRIZES', 32, 0.6, 1.5, 1.35, 1.2, (170, 150, 100), spacing=1.5, missing=(3,), ghost=(40, 38, 44),
           ghost_k=0.6)
    case = c.mask().rect(0, 9, w, 35).arr()
    c.over(noise_rgb(c, rng, [(0, (40, 38, 42)), (1, (52, 50, 54))], 16, 2), case)
    for sy in (21, 33.5):
        c.over((110, 120, 118), c.mask().rect(0, sy, w, sy + 0.8).arr() * 0.7)
        c.over((0, 0, 0), c.mask().rect(0, sy + 0.8, w, sy + 1.6).arr() * 0.3)
    items = [((4, 13, 11, 21), (110, 60, 60)), ((40, 15, 45, 21), (70, 90, 120)), ((52, 25, 62, 33.5), (120, 110, 60))]
    for (x0, y0, x1, y1), colr in items:
        bm = c.mask().rect(x0, y0, x1, y1).arr()
        c.over(_faded(colr, 0.4), bm)
        bevel(c, x0, y0, x1, y1, 0.25)
        dust_top(c, bm, 0.6, (150, 144, 132), 0.8)
    ball = c.mask().ellipse(22, 14, 27, 21).arr()
    c.over((130, 90, 90), ball)
    c.mul(1 + 0.25 * relief(ball, 4, 2), ball)
    for k in range(5):
        c.over((140, 140, 146), c.mask().ellipse(12 + k * 1.3, 27, 15 + k * 1.3, 33.5).arr()
               - c.mask().ellipse(12.6 + k * 1.3, 27.8, 14.4 + k * 1.3, 32.8).arr() * 1.0)
    for (tx, ty) in ((5, 21.6), (15, 34.1), (34, 21.6), (46, 34.1), (56, 21.6)):
        c.over((180, 174, 156), c.mask().rect(tx, ty, tx + 4, ty + 1.2).arr() * 0.8)
    Yc = np.clip((Y - 9) / 26, 0, 1)
    c.over((130, 136, 136), case * np.exp(-(((X - Y * 1.6) - 10) / 3) ** 2) * 0.2)          # the front glass
    c.over((130, 124, 112), case * stretch(nz(c, 10, 3, rng), 0.45, 0.9) * 0.3)
    c.over((150, 150, 146), c.mask().rect(0, 35, w, 37).arr())                              # the counter's edge
    c.mul(0.7, c.mask().rect(0, 36.4, w, 37).arr())
    lam = c.mask().rect(0, 37, w, 60).arr()
    c.over(noise_rgb(c, rng, [(0, (86, 100, 100)), (1, (100, 114, 112))], 10, 3), lam)
    c.mul(0.7, c.mask().rect(31.7, 37, 32.3, 60).arr())
    chip = (nz(c, 40, 3, rng) > 0.62).astype(float) * (np.clip(1 - np.abs(Y - 37.6) / 1.2, 0, 1) + (X < 1.5) + (X > 62.5))
    c.over((150, 140, 116), np.clip(chip, 0, 1) * lam)
    sc = c.mask()
    for _ in range(16):
        sx, sy = rng.uniform(0, w), rng.uniform(44, 59)
        sc.line([(sx, sy), (sx + rng.uniform(-4, 4), sy + rng.uniform(-1, 1))], 0.4)
    c.over((50, 50, 52), sc.arr() * lam * 0.5)
    c.over((22, 22, 24), c.mask().rect(0, 60, w, h).arr())
    c.over((70, 70, 70), c.mask().rect(0, 60, w, 60.6).arr() * 0.6)
    c.mul(1 - 0.3 * stretch(nz(c, 8, 2, rng), 0.45, 0.85) * np.clip((Y - 48) / 12, 0, 1))
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


@tex(22369, 'tv_cursed', kind='sprite')
def tv_cursed():
    """THE RING's TV, 64x64: an old wood-cabinet set on splayed legs, rabbit ears on top, long dead: dull dusty
    wood, a dark grey screen with a faint convex reflection, nothing on it."""
    w = h = 64
    rng = R(369)
    c = Canvas(w, h)
    for (x0, x1) in ((12, 14.5), (49.5, 52)):
        c.over((58, 42, 30), c.mask().poly([(x0, 50), (x1, 50), (x1 + (1.5 if x0 > 30 else -1.5), 63),
                                            (x0 + (1.5 if x0 > 30 else -1.5), 63)]).arr())
    c.over((90, 90, 88), c.mask().line([(30, 13), (17, 1)], 0.7).arr())
    c.over((90, 90, 88), c.mask().line([(34, 13), (49, 2.5)], 0.7).arr())
    c.over((40, 38, 36), c.mask().ellipse(27, 10.5, 37, 15).arr())
    _crt(c, rng, 6, 14, 58, 52, 'wood', 'dead')
    scr = rr_mask(c, 8, 16, 51, 49.5, 2.2)
    c.over((70, 74, 72), scr * 0.25)
    desat(c, 0.3)
    _dirt_soft(c, rng, 0.2, 4)
    return hard_alpha(c.result())


@tex(22293, 'crt_magic_word', kind='sign')
def crt_magic_word():
    """A dead terminal seen face-on, 64x64: dark grey-green glass with a faint reflection; the old ACCESS DENIED
    ... MAGIC WORD screen only as a very faint burned-in ghost, partly gone; a beige plastic bezel gone dusty and
    yellow, a dead power lamp, a yellowed sticker on the bezel."""
    w = h = 64
    rng = R(293)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (120, 114, 96)), (1, (140, 134, 114))], 30, 3))
    rec = rr_mask(c, 4, 3, 60, 50, 5)
    c.mul(0.68, rec)
    c.mul(1.2, np.clip(shift_mask(rec, 0, c.ss) - rec, 0, 1))
    scr = rr_mask(c, 6.5, 5.5, 57.5, 47.5, 6)
    c.over(noise_rgb(c, rng, [(0, (28, 34, 30)), (1, (40, 46, 42))], 20, 2), scr)
    ghost = blank_mask(c)
    for (t, y, sw, sh) in (('ACCESS', 9, 1.25, 1.2), ('DENIED', 17, 1.25, 1.2), ('...AND YOU', 27, 0.7, 0.8),
                           ('DIDN\'T SAY', 32.5, 0.7, 0.8), ('THE MAGIC', 38, 0.7, 0.8), ('WORD!', 43, 0.7, 0.75)):
        ghost = np.maximum(ghost, vtext(c, t, 11, y, sw, sh, max(0.7, sw * 0.8), spacing=1.4, align='left'))
    burn = ghost * stretch(nz(c, 6, 3, rng), 0.25, 0.75) * scr
    c.over((78, 100, 82), blur(burn, 2) * 0.9)
    d = np.sqrt(((X - 20) / 51) ** 2 + ((Y - 15) / 42) ** 2)
    c.over((90, 100, 96), scr * np.exp(-(d / 0.3) ** 2) * 0.3)
    c.over((110, 118, 114), scr * np.exp(-(((X - 6) - (Y - 5) * 0.9 - 38) / 1.0) ** 2) * 0.2)
    c.over((130, 124, 110), scr * stretch(nz(c, 24, 2, rng), 0.5, 0.9) * 0.25)
    c.over((90, 86, 72), c.mask().rect(10, 53, 54, 55).arr() * 0.7)
    for gx in np.arange(38, 54, 2):
        c.over((70, 66, 56), c.mask().rect(gx, 57, gx + 0.8, 61).arr())
    circ(c, (100, 96, 82), 32, 58.5, 1.8)
    circ(c, (40, 52, 42), 27, 58.5, 0.7)                                       # the dead power lamp
    st = c.mask().poly([(6.5, 51.5), (21, 51), (21.5, 61), (7, 61.5)]).arr()
    c.over((186, 172, 124), st)
    for k in range(3):
        c.over((130, 116, 84), c.mask().rect(8.5, 53.3 + k * 2.4, 19 - k * 2.5, 54 + k * 2.4).arr() * st * 0.7)
    stains(c, rng, 0.2, 3, bloom=(170, 150, 100), tide=(130, 110, 70), m=st)
    c.over((150, 146, 132), np.clip(1 - rec, 0, 1) * stretch(nz(c, 16, 2, rng), 0.5, 0.9) * 0.35)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22263, 'cctv_monitors', kind='sign')
def cctv_monitors():
    """The security office's CCTV bank, 128x64: eight monitors in a black rack, all dead (dark glass, the CAM
    labels burned faintly in), two of them cracked (round 5: the two left on are off; the office has no power);
    dust."""
    w, h = 128, 64
    rng = R(263)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (28, 28, 30)), (1, (38, 38, 40))], 30, 2))
    for r in range(2):
        for q in range(4):
            i = r * 4 + q
            x0, y0 = 2 + q * 31.25, 2 + r * 31
            x1, y1 = x0 + 29, y0 + 29
            case = rr_mask(c, x0, y0, x1, y1, 1.5)
            c.over(noise_rgb(c, rng, [(0, (48, 48, 50)), (1, (60, 60, 62))], 20, 2), case)
            bevel(c, x0, y0, x1, y1, 0.25)
            s = rr_mask(c, x0 + 2, y0 + 2, x1 - 2, y1 - 5, 2.5)
            if i in ():                     # (round 5: none still on; the office has no power)
                g = rng.random((h, w))
                base = 70 + 30 * nz(c, 4, 2, rng)
                Ys = (Y - (y0 + 2)) / (y1 - y0 - 7)
                Xs = (X - (x0 + 2)) / (x1 - x0 - 4)
                floor = (Ys > 0.55 + 0.25 * np.abs(Xs - 0.5)) * 1.0
                ceil = (Ys < 0.2 - 0.25 * np.abs(Xs - 0.5)) * 1.0
                base = 64 + 14 * nz(c, 4, 2, rng)
                img = base + 44 * floor - 34 * ceil
                img += 30 * np.exp(-((Ys - 0.55 - 0.25 * np.abs(Xs - 0.5)) / 0.03) ** 2)        # the floor's far edge
                if i == 5:
                    img -= 34 * ((np.floor(Xs * 4) % 2 == 1) & (Ys > 0.12) & (Ys < 0.7))   # deck pillars
                else:
                    img += 40 * np.exp(-((Xs - 0.5) / 0.08) ** 2) * (Ys < 0.12)            # a ceiling light
                img = img * (0.88 + 0.12 * (np.floor(Y * 1) % 2)) + 12 * (up(g, c) - 0.5)
                c.over(np.stack([img, img, img * 1.02], -1), s)
                c.over((200, 200, 200), vtext(c, 'CAM%d' % (i + 1), x0 + 4, y0 + 3, 0.45, 0.45, 0.45, align='left') * s * 0.6)
            else:
                c.over(noise_rgb(c, rng, [(0, (20, 24, 24)), (1, (30, 34, 34))], 20, 2), s)
                burn = vtext(c, 'CAM%d' % (i + 1), x0 + 4, y0 + 3, 0.45, 0.45, 0.45, align='left')
                burn = np.maximum(burn, np.clip(rr_mask(c, x0 + 3, y0 + 3, x1 - 3, y1 - 6, 2)
                                                - rr_mask(c, x0 + 3.5, y0 + 3.5, x1 - 3.5, y1 - 6.5, 2), 0, 1))
                c.over((58, 68, 66), burn * s * 0.85)
                d = np.sqrt(((X - (x0 + 9)) / 25) ** 2 + ((Y - (y0 + 8)) / 22) ** 2)
                c.over((80, 86, 86), s * np.exp(-(d / 0.3) ** 2) * 0.3)
                if i in (3, 7):
                    cm = _crack_star(c, rng, x0 + 17, y0 + 11, 9, 0.0)
                    c.over((150, 154, 150), cm * s * 0.6)
            c.over((120, 114, 104), s * stretch(nz(c, 30, 2, rng), 0.5, 0.9) * 0.2)
            circ(c, (30, 34, 30), x1 - 4, y1 - 2.5, 0.6)
            circ(c, (80, 80, 80), x1 - 8, y1 - 2.5, 0.8)
    c.over((150, 146, 136), stretch(nz(c, 20, 2, rng), 0.5, 0.9) * 0.15)
    _dirt_soft(c, rng, 0.18, 5)
    return c.result()


def _soft_box(c, rng, x0, y0, x1, y1, colr, title, tsw=0.55):
    """A software box standing on a shelf, sun-faded, its title in small print near the top."""
    bm = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(noise_rgb(c, rng, [(0, tuple(v * 0.85 for v in colr)), (1, colr)], 20, 2), bm)
    bevel(c, x0, y0, x1, y1, 0.3)
    for i, t in enumerate(title):
        _print_text(c, rng, t, y0 + 2 + i * (tsw * 7.5 + 0.6), (220, 214, 200), sw=tsw, sh=tsw * 1.2, width=0.6,
                    x=(x0 + x1) / 2, m=bm)
    c.over((200, 196, 186), c.mask().rect(x0 + 1.5, y1 - 7, x1 - 1.5, y1 - 2.5).arr() * 0.3)      # a sticker
    dust_top(c, bm, 0.6, (150, 144, 132), 0.8)
    return bm


@tex(22292, 'pc_shelf')
def pc_shelf():
    """BYTE SHACK's computer shelf, 64x64: up top a beige tower and two monitors, all dead (dark glass, one
    cracked); below, a thinned row of software boxes, sun-faded to pastel, lettering only (DOORS 95, DUKE 3D,
    SIM MALL), one fallen over, a gap; dusty particle-board shelves."""
    w = h = 64
    rng = R(292)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (34, 30, 28)), (1, (46, 42, 38))], 16, 3))
    tower = c.mask().rect(2, 9, 13, 30).arr()
    c.over(noise_rgb(c, rng, [(0, (118, 112, 96)), (1, (138, 132, 114))], 20, 2), tower)
    bevel(c, 2, 9, 13, 30, 0.3)
    for k in range(2):
        c.over((80, 76, 64), c.mask().rect(3.5, 12 + k * 3, 11.5, 13.5 + k * 3).arr())
    circ(c, (40, 50, 40), 10, 26, 0.6)
    dust_top(c, tower, 0.6, (150, 144, 132), 0.8)
    _crt(c, rng, 15, 10, 39, 30, 'beige', 'dead')
    _crt(c, rng, 42, 15, 62, 30, 'black', 'dead', crack=True)
    for (yb,) in ((30,), (61,)):
        plank = c.mask().rect(0, yb, w, yb + 3).arr()
        c.over(noise_rgb(c, rng, [(0, (96, 86, 70)), (1, (120, 110, 90))], 50, 2, cy=4), plank)
        c.mul(1.2, c.mask().rect(0, yb, w, yb + 0.7).arr())
    _soft_box(c, rng, 2, 37, 15, 61, (90, 110, 150), ('DOORS', '95'))
    _soft_box(c, rng, 16, 39, 28, 61, (150, 70, 56), ('DUKE', '3D'))
    c2 = Canvas(w, h)
    bm = _soft_box(c2, rng, 44, 37, 57, 61, (90, 140, 96), ('SIM', 'MALL'))
    tipped = rot_mask(c, bm, 57, 61, 14)
    rgb = np.stack([rot_mask(c, c2.rgb[..., k], 57, 61, 14) for k in range(3)], -1)
    c.over((0, 0, 0), blur(shift_mask(tipped, -c.ss, 0), 2) * 0.35)
    c.over(rgb, tipped)
    flat = c.mask().rect(30, 57, 43, 61).arr()
    c.over(noise_rgb(c, rng, [(0, (130, 110, 70)), (1, (150, 130, 86))], 10, 2), flat)
    bevel(c, 30, 57, 43, 61, 0.3)
    desat(c, 0.25)
    wash(c, 0.2 * (0.6 + 0.6 * nz(c, 3, 2, rng)), (170, 166, 156))
    streaks(c, rng, 0.2, 32, colour=(0.75, 0.72, 0.68))
    _dirt_soft(c, rng, 0.18, 4)
    return c.result()


@tex(22435, 'cash_register', kind='sprite')
def cash_register():
    """A food-court cash register, 32x32: grey-beige plastic gone dusty, the customer display on its post dead
    (dark glass, nothing on it), the keys faded and a few missing, the cash drawer pulled open and empty."""
    w = h = 32
    rng = R(435)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.over((44, 44, 46), c.mask().rect(11, 2, 21, 8).arr())
    c.over((26, 34, 30), c.mask().rect(12.5, 3.3, 19.5, 6.7).arr())
    c.over((70, 80, 76), c.mask().rect(13, 3.6, 15, 4.2).arr() * 0.4)
    c.over((54, 54, 56), c.mask().rect(14.5, 8, 17.5, 11.5).arr())
    body = c.mask().poly([(3, 11), (29, 11), (30, 24), (2, 24)]).arr()
    c.over(noise_rgb(c, rng, [(0, (104, 100, 90)), (1, (122, 118, 106))], 20, 2), body)
    c.mul(1.15, c.mask().poly([(3, 11), (29, 11), (29.2, 12), (2.8, 12)]).arr())
    for r in range(3):
        for q in range(7):
            if (r, q) in ((0, 5), (2, 1)):
                c.over((30, 28, 26), c.mask().rect(5 + q * 3.2, 13 + r * 2.6, 6.8 + q * 3.2, 14.4 + r * 2.6).arr())
                continue
            colr = (120, 70, 60) if (r, q) == (2, 6) else (150, 146, 134)
            c.over(colr, c.mask().rect(5 + q * 3.2, 13 + r * 2.6, 6.8 + q * 3.2, 14.4 + r * 2.6).arr() * 0.85)
    c.over((60, 58, 54), c.mask().rect(2, 23, 30, 24.5).arr())
    tray = c.mask().rect(1.5, 24.5, 30.5, 28).arr()
    c.over((40, 38, 36), tray)
    for k in range(5):
        c.over((80, 78, 72), c.mask().rect(1.5 + k * 7.25, 24.5, 2.3 + k * 7.25, 28).arr())
    c.over((92, 90, 82), c.mask().rect(1.5, 24.5, 30.5, 25.1).arr())
    front = c.mask().rect(1, 28, 31, 31.5).arr()
    c.over(noise_rgb(c, rng, [(0, (92, 88, 80)), (1, (108, 104, 94))], 10, 2), front)
    c.over((60, 58, 54), c.mask().rect(13, 29.2, 19, 30.2).arr())
    c.over((150, 144, 130), stretch(nz(c, 10, 2, rng), 0.5, 0.9) * 0.25 * (c.a > 0))
    _dirt_soft(c, rng, 0.18, 3)
    return hard_alpha(c.result())


@tex(22122, 'mannequin', kind='sprite')
def mannequin():
    """A shop mannequin, 32x128, front view: plain grey-white fibreglass, no face, faint seam lines at the neck,
    shoulders, waist, wrists and hips, dusty on every upward surface, a chip off the left shoulder; on a short
    chrome pole into a small round base.  Transparent round it."""
    w, h = 32, 128
    rng = R(122)
    c = Canvas(w, h)
    Y, X = YX(c)
    base = c.mask().ellipse(8, 121, 24, 126.5).arr()
    c.over((70, 72, 74), base)
    c.over((130, 132, 132), c.mask().ellipse(9, 121, 23, 123.4).arr() * 0.7)
    pole = c.mask().rect(15.3, 106, 16.7, 123).arr()
    c.over(ramp(np.clip((X - 15.3) / 1.4, 0, 1), [(0, (90, 92, 92)), (0.35, (170, 172, 170)), (1, (60, 62, 62))]), pole)
    parts = []
    parts.append(c.mask().ellipse(12.3, 2, 19.7, 13.5).arr())                                       # head
    parts.append(c.mask().rect(14.4, 12.5, 17.6, 18.5).arr())                                      # neck
    parts.append(c.mask().poly([(9, 19), (23, 19), (24.2, 22), (22, 34), (20.6, 46), (21.6, 52), (10.4, 52),
                                (11.4, 46), (10, 34), (7.8, 22)]).arr())                           # torso
    parts.append(c.mask().poly([(10.4, 50), (21.6, 50), (22.2, 58), (9.8, 58)]).arr())             # hips
    for s in (1, -1):
        def mx(x):
            return x if s == 1 else 32 - x
        parts.append(c.mask().poly([(mx(10), 57), (mx(15.6), 57), (mx(15.1), 84), (mx(14.7), 104), (mx(12.5), 104),
                                    (mx(11.4), 84)]).arr())                                        # leg
        parts.append(c.mask().ellipse(min(mx(11.2), mx(15.4)), 102.5, max(mx(11.2), mx(15.4)), 107).arr())   # foot
        parts.append(c.mask().poly([(mx(8.2), 20.5), (mx(10.6), 22), (mx(9.6), 40), (mx(8.6), 57), (mx(6.6), 57),
                                    (mx(6.5), 40)]).arr())                                         # arm
        parts.append(c.mask().ellipse(min(mx(6.1), mx(9.1)), 56.5, max(mx(6.1), mx(9.1)), 63).arr())   # hand
    fig = blank_mask(c)
    for p in parts:
        fig = np.maximum(fig, p)
    c.over(noise_rgb(c, rng, [(0, (164, 160, 152)), (1, (182, 178, 170))], 16, 2), fig)
    for p in parts:                                                                   # each part rounded, lit left
        lit = relief(p, 5, 2)
        c.mul(1 + 0.22 * lit, p)
    sm = c.mask()
    sm.line([(14.4, 18.2), (17.6, 18.2)], 0.3)                                                    # neck
    sm.line([(11.2, 46.6), (20.8, 46.6)], 0.3)                                                    # waist
    sm.line([(10, 57.6), (22, 57.6)], 0.3)                                                        # hips
    for s in (1, -1):
        def mx(x):
            return x if s == 1 else 32 - x
        sm.line([(mx(7.8), 23.5), (mx(9.4), 20.6), (mx(10.6), 23.5)], 0.3)                         # shoulder joint
        sm.line([(mx(6.6), 56.6), (mx(8.6), 56.6)], 0.3)                                           # wrist
    c.over((110, 108, 102), sm.arr() * fig * 0.6)
    chip = ragged(c, c.mask().poly([(7.8, 21.5), (9.6, 20.2), (11, 21.4), (9.6, 23.4)]).arr(), rng, 1, 0.5, 30) * fig
    c.over((112, 104, 90), chip)
    c.over((200, 196, 186), np.clip(dilate(chip, 1) - chip, 0, 1) * fig * 0.5)
    up_face = np.clip(fig - shift_mask(fig, 0, c.ss), 0, 1)
    c.over((150, 140, 120), up_face * 0.5)                                                       # dust on top
    c.over((140, 132, 116), fig * stretch(nz(c, 6, 3, rng), 0.5, 0.9) * 0.3)
    c.mul(1 - 0.15 * np.clip((Y - 60) / 50, 0, 1), fig)
    return hard_alpha(c.result())


# =====================================================================================
# 2b review fixes: lettering only (no pictograms, logos, icons or pictures), abandoned and unlit
# =====================================================================================

def _units(text, spacing=1.3):
    return sum(VWIDTH.get(ch.upper(), 4) for ch in text) + spacing * (len(text) - 1)


@tex(22422, 'sign_turbo_sold_out', kind='sign')
def sign_turbo_sold_out():
    """A shelf card, 64x32, lettering only: TURBO-MAN in faded blue print on a yellow card gone cream, SOLD OUT
    stamped across it in a red that has run pink, fine print at the foot; tape, shelf grime, dust."""
    w, h = 64, 32
    rng = R(422)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (206, 184, 104)), (1, (224, 202, 124))], 12, 3))
    m = c.mask().rect(0, 0, w, h).arr()
    c.over((70, 84, 128), c.mask().rect(0, 0, w, 2.5).arr())
    _print_text(c, rng, 'TURBO-MAN', 5, (56, 72, 136), width_px=56, sh=1.45, width=1.5)
    stamp = vtext(c, 'SOLD OUT', 33, 16.5, fit_sw('SOLD OUT', 46, 1.3), 1.25, 1.6, spacing=1.3, italic=0.14)
    c.over((172, 54, 46), stamp * (0.55 + 0.45 * (nz(c, 40, 2, rng) > 0.35)))
    _print_text(c, rng, 'LIMIT 1 PER FAMILY', 26.5, (90, 84, 70), width_px=40, sh=0.5, width=0.45)
    alpha = _poster_age(c, rng, m, fade=0.22, mono=0.25, border=0, tapes=((4, 1.5, -0.4), (60, 1.5, 0.4)),
                        stain_k=0.2)
    c.mul(1 - 0.22 * np.clip((Y - 22) / 10, 0, 1) * stretch(nz(c, 10, 3, rng), 0.3, 0.8))   # shelf grime low
    c.a = np.maximum(c.a, m)
    return c.result()


@tex(22214, 'bus_stop_sign', kind='sprite')
def bus_stop_sign():
    """A bus stop pole, 32x128, lettering only: a sheet-metal plate (BUS in a faded blue band, STOP below, the
    route numbers 12 and 40 on a strip), a faded timetable holder of fine print strapped to the galvanised pole;
    rust from the rivets, the paint chalky, the pole rusting at its foot."""
    w, h = 32, 128
    rng = R(2214)
    c = Canvas(w, h)
    Y, X = YX(c)
    pole = c.mask().rect(14, 30, 18, 128).arr()
    c.over(ramp(np.clip((X - 14) / 4, 0, 1), [(0, (104, 106, 108)), (0.35, (150, 152, 152)), (1, (84, 86, 88))]), pole)
    c.over((112, 74, 48), pole * stretch(nz(c, 10, 2, rng, cy=2), 0.45, 0.8) * np.clip((Y - 104) / 20, 0, 1))
    tt = c.mask().rect(11, 46, 21, 66).arr()                                     # the timetable holder
    c.over((92, 94, 96), tt)
    tp = c.mask().rect(12, 47.5, 20, 64.5).arr()
    c.over((178, 172, 150), tp)
    for k in range(9):
        y0 = 49 + k * 1.7
        c.over((96, 92, 86), c.mask().rect(12.8, y0, 12.8 + rng.uniform(4, 6.4), y0 + 0.5).arr() * 0.8)
    c.over((150, 60, 50), c.mask().rect(12, 47.5, 20, 48.6).arr() * 0.6)
    for sy in (45.5, 66.5):
        c.over((70, 72, 74), c.mask().rect(10.5, sy - 0.6, 21.5, sy + 0.6).arr())
    c.over((96, 98, 100), c.mask().rect(3, 1, 29, 37).arr())                       # the plate's rim
    face = c.mask().rect(4, 2, 28, 36).arr()
    c.over(noise_rgb(c, rng, [(0, (196, 194, 184)), (1, (214, 212, 202))], 8, 2), face)
    band = c.mask().rect(4, 2, 28, 14).arr()
    c.over((48, 72, 118), band)
    _print_text(c, rng, 'BUS', 4.6, (222, 222, 214), width_px=17, sh=1.15, width=1.6, x=16)
    _print_text(c, rng, 'STOP', 16.5, (46, 62, 100), width_px=20, sh=1.0, width=1.3, x=16)
    c.over((54, 56, 60), c.mask().rect(5, 25.5, 27, 34.5).arr() * 0.9)
    _print_text(c, rng, '12  40', 27, (214, 200, 120), width_px=18, sh=0.95, width=1.1, x=16)
    wash(c, 0.3 * (0.6 + 0.6 * nz(c, 3, 2, rng)) * face, (176, 176, 170))
    flake = (nz(c, 30, 3, rng) > 0.7).astype(float) * face
    c.over((128, 128, 124), flake * 0.7)
    rivets = [(5.5, 3.5), (26.5, 3.5), (5.5, 34.5), (26.5, 34.5)]
    rust_runs(c, rng, rivets, length=9, k=0.5, width=0.7)
    for (rx, ry) in rivets:
        circ(c, (86, 80, 74), rx, ry, 0.7)
    streaks(c, rng, 0.3, 16, colour=(0.72, 0.68, 0.62), top=2, m=face)
    c.over((86, 88, 90), c.mask().rect(13, 37, 19, 39).arr())                      # the clamp
    _dirt_soft(c, rng, 0.2, 4)
    return hard_alpha(c.result())


@tex(22207, 'sign_starlight_big', kind='sign')
def sign_starlight_big():
    """STARLIGHT MALL, 256x64: the facade's channel letters, dead for years: dull red acrylic faces gone chalky
    pink on STARLIGHT, yellowed white on MALL, grey returns, on a dark raceway with two rails; the G has fallen
    off (its ghost and the stud holes left) and the last L hangs from one stud.  No star, no neon, no glow: bird
    dirt, rain runs and rust."""
    w, h = 256, 64
    rng = R(2207)
    c = Canvas(w, h)
    Y, X = YX(c)
    _backboard(c, rng, (34, 33, 36), (50, 48, 52))
    for ry in (22, 46):
        c.over((66, 64, 66), c.mask().rect(3, ry, 253, ry + 4).arr())
        c.mul(1.25, c.mask().rect(3, ry, 253, ry + 0.8).arr())
        c.mul(0.7, c.mask().rect(3, ry + 3.2, 253, ry + 4).arr())
    sp = 1.45
    sw = 236 / _units('STARLIGHT MALL', sp)
    x0 = 128 - 118
    xm = x0 + (_units('STARLIGHT ', sp) + sp * 0) * sw
    m1 = channel_letters(c, rng, 'STARLIGHT', x0, 9, sw, 7.4, sw * 0.95, (132, 64, 58), ret=(66, 58, 56),
                         spacing=sp, missing=(6,), ghost=(58, 56, 58), ghost_k=0.7, align='left', face_tex=0.3)
    m2 = channel_letters(c, rng, 'MALL', xm, 9, sw, 7.4, sw * 0.95, (176, 170, 150), ret=(84, 80, 74),
                         spacing=sp, hang={3: 7}, ghost=(58, 56, 58), ghost_k=0.6, align='left', face_tex=0.3)
    faces = np.maximum(m1, m2)
    wash(c, 0.3 * (0.5 + 0.7 * nz(c, 3, 2, rng)) * faces, (164, 156, 150))       # chalky, sun-killed acrylic
    c.mul(1 - 0.3 * stretch(nz(c, 30, 2, rng), 0.5, 0.85) * faces)
    crack = c.mask().line([(40, 12), (44, 22), (42, 31)], 0.35).line([(150, 40), (156, 46)], 0.35).arr()
    c.over((90, 82, 80), crack * faces * 0.8)
    drop = c.mask()
    for _ in range(26):                                                          # bird dirt along the letter tops
        dx, dy = rng.uniform(6, 250), rng.uniform(8, 12)
        drop.ellipse(dx - 0.6, dy, dx + 0.6, dy + rng.uniform(1.5, 4.0))
    c.over((176, 172, 160), drop.arr() * 0.55)
    rust_runs(c, rng, [(x, 26) for x in range(20, 250, 37)] + [(x, 50) for x in range(8, 250, 41)], length=10,
              k=0.45, width=0.8)
    streaks(c, rng, 0.35, 60, colour=(0.7, 0.68, 0.64), top=0)
    c.over((92, 58, 38), stretch(nz(c, 30, 3, rng, cy=2), 0.62, 0.9) * c.mask().rect(0, 54, w, h).arr() * 0.55)
    bevel(c, 0, 0, w, h, 0.25)
    _dirt_soft(c, rng, 0.2, 6)
    return c.result()


@tex(22208, 'pylon_sign', kind='sign')
def pylon_sign():
    """The freestanding pylon, 64x256, lettering only: the STARLIGHT MALL cabinet at the top (faded red, cream
    letters, no logo), then seven tenant panels, unlit for years: faces sun-faded and dirty, KICKZ blank with only
    the ghost of its letters, BRANDT'S face gone (the dead tubes inside), SPIN CITY smashed; stucco sides with
    teal bands, water-stained, a plinth."""
    w, h = 64, 256
    rng = R(2208)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (170, 146, 124)), (1, (196, 172, 148))], 10, 4))
    teal = (70, 116, 112)
    c.over(teal, c.mask().rect(0, 0, 64, 6).rect(0, 74, 64, 79).rect(0, 247, 64, 250).arr())
    c.mul(1.2, c.mask().rect(0, 0, 64, 1).rect(0, 74, 64, 75).arr())
    # the top cabinet
    face = _lightbox(c, rng, 3, 7, 61, 73, (150, 48, 42), (82, 80, 78), 1.4, 0.3)
    _vinyl(c, rng, 'STARLIGHT', 32, 16, fit_sw('STARLIGHT', 48, 1.25), 1.55, 1.3, (222, 206, 176), spacing=1.25,
           m=face, ghost=(160, 70, 60), ghost_k=0.5)
    _vinyl(c, rng, 'MALL', 32, 33, fit_sw('MALL', 46, 1.3), 4.4, 3.4, (222, 206, 176), spacing=1.3, m=face,
           missing=(3,), ghost=(168, 80, 70), ghost_k=0.55)
    c.over((176, 160, 140), c.mask().line([(50, 9), (46, 20), (52, 30)], 0.35).arr() * face * 0.7)
    # the tenant panels
    panels = [('MEGAVOLT', (60, 76, 120), (214, 214, 206), 'ok'), ('KICKZ', (186, 182, 170), (60, 58, 56), 'blank'),
              ('TOY BUNKER', (104, 106, 66), (214, 196, 110), 'ok'), ("BRANDT'S", (200, 190, 166), (110, 40, 44), 'gone'),
              ('SPIN CITY', (40, 38, 42), (190, 70, 62), 'smashed'), ('GAME OVER', (80, 54, 104), (210, 190, 90), 'ok'),
              ('STARLIGHT 6', (140, 50, 44), (214, 200, 172), 'ok')]
    for i, (name, bg, fg, state) in enumerate(panels):
        py = 81 + i * 23
        prng = R(2280 + i)
        if state == 'gone':                                                      # face out: the dead tubes inside
            c.over((70, 68, 66), c.mask().rect(3, py, 61, py + 21).arr())
            c.over((30, 28, 28), c.mask().rect(4.5, py + 1.5, 59.5, py + 19.5).arr())
            for ty in (py + 6, py + 14):
                c.over((120, 120, 114), c.mask().rect(7, ty, 57, ty + 1.6).arr())
                c.mul(1.2, c.mask().rect(7, ty, 57, ty + 0.5).arr())
                for ex in (6, 57):
                    c.over((70, 66, 60), c.mask().rect(ex, ty - 0.8, ex + 1.4, ty + 2.4).arr())
            c.over((40, 36, 34), c.mask().line([(30, py + 14.8), (36, py + 17)], 0.6).arr())   # a broken tube end
            c.over((220, 214, 196), c.mask().poly([(4.5, py + 15), (11, py + 19.5), (4.5, py + 19.5)]).arr() * 0.8)
            continue
        pf = _lightbox(c, prng, 3, py, 61, py + 21, bg, (78, 76, 74), 1.2, 0.35)
        lines = [('TOY', 3.5), ('BUNKER', 11.5)] if name == 'TOY BUNKER' else \
                [('STARLIGHT', 3.5), ('6', 11.5)] if name == 'STARLIGHT 6' else [(name, 7)]
        for (txt, dy) in lines:
            sw = min(1.15, fit_sw(txt, 50, 1.25))
            if state == 'blank':
                _ghost(c, vtext(c, txt, 32, py + dy, sw, 1.05, 1.1, spacing=1.25) * pf, 0.35, (204, 200, 190))
            else:
                _vinyl(c, prng, txt, 32, py + dy, sw, 1.05, 1.1, fg, spacing=1.25, m=pf,
                       missing=(2,) if name == 'MEGAVOLT' else (), ghost=tuple(min(255, v + 16) for v in bg), ghost_k=0.4)
        if state == 'smashed':
            hole = c.mask().poly([(31, py + 1.2), (59.8, py + 1.2), (59.8, py + 19.8), (44, py + 19.8), (40, py + 14),
                                  (35, py + 16), (37, py + 9), (33, py + 6)]).arr()
            c.over((18, 16, 18), hole)
            c.over((110, 110, 104), c.mask().rect(34, py + 6, 59.8, py + 7.4).arr() * hole)
            c.over((96, 96, 90), c.mask().rect(46, py + 13, 59.8, py + 14.4).arr() * hole)
            c.over((150, 146, 136), np.clip(dilate(hole, 3) - hole, 0, 1) * pf)
            c.over((160, 156, 146), c.mask().line([(33, py + 6), (24, py + 3)], 0.4).line([(35, py + 16), (26, py + 19)], 0.4).arr() * pf)
        else:
            crk = c.mask().line([(prng.uniform(8, 56), py + 1.5), (prng.uniform(8, 56), py + 19.5)], 0.3).arr()
            c.over((tuple(min(255, v + 40) for v in bg)), crk * pf * 0.5)
    # the plinth
    c.over((96, 90, 84), c.mask().rect(0, 243, 64, 256).arr())
    c.mul(1.3, c.mask().rect(0, 243, 64, 245).arr())
    c.over(teal, c.mask().rect(0, 247, 64, 250).arr())
    stuc = np.clip(1 - c.mask().rect(3, 7, 61, 73).arr() - c.mask().rect(3, 81, 61, 241).arr(), 0, 1)
    stains(c, rng, 0.35, 3, m=stuc)
    streaks(c, rng, 0.4, 20, colour=(0.68, 0.64, 0.58), top=0)
    rust_runs(c, rng, [(4, 73), (60, 73)] + [(4, 81 + i * 23 + 21) for i in range(7)], length=6, k=0.4, width=0.6)
    _dirt_soft(c, rng, 0.25, 5)
    return c.result()


@tex(22044, 'banner_starlight', kind='sprite')
def banner_starlight():
    """The hanging banner, 64x128, lettering only: STARLIGHT over a big MALL in cream on red cloth, years under
    the skylights: the red faded to a dusty brick pink in the folds' highlights, the letters cracked and flaking,
    two holes torn through, the swallowtail frayed and one tail ripped short, mildew low; the rod at the top."""
    w, h = 64, 128
    rng = R(44)
    c = Canvas(w, h)
    Y, X = YX(c)
    folds = 0.86 + 0.14 * np.sin(X / 64.0 * 2 * math.pi * 2.5 + 0.6) + 0.04 * (nz(c, 4, 2, rng) - 0.5)
    body = c.mask().poly([(4, 4), (60, 4), (60, 118), (54, 112), (50, 116), (32, 104), (14, 121), (8, 118), (4, 124)]).arr()
    body = ragged(c, body, rng, 1, 0.7, 50)
    cloth = noise_rgb(c, rng, [(0, (120, 40, 38)), (1, (142, 52, 46))], 6, 3)
    c.over(cloth, body)
    c.over((176, 150, 116), c.mask().rect(7, 8, 57, 9).rect(7, 94, 57, 95).arr() * body * 0.6)
    _vinyl(c, rng, 'STARLIGHT', 32, 30, fit_sw('STARLIGHT', 48, 1.25), 1.7, 1.4, (214, 198, 170), spacing=1.25,
           m=body, ghost=(150, 64, 58), ghost_k=0.4)
    _vinyl(c, rng, 'MALL', 32, 46, fit_sw('MALL', 46, 1.3), 4.6, 3.5, (214, 198, 170), spacing=1.3, m=body,
           ghost=(150, 64, 58), ghost_k=0.4)
    c.mul(np.clip(folds, 0.78, 1.1))
    wash(c, 0.3 * np.clip(folds - 0.9, 0, 1) * 5 * (0.6 + 0.6 * nz(c, 3, 2, rng)) * body, (176, 140, 132))  # sun on the folds
    c.over((70, 76, 60), stretch(nz(c, 10, 3, rng), 0.5, 0.85) * np.clip((Y - 84) / 30, 0, 1) * body * 0.45)  # mildew
    streaks(c, rng, 0.35, 16, colour=(0.74, 0.7, 0.66), top=4, m=body)
    holes = ragged(c, c.mask().poly([(44, 62), (49, 60), (51, 66), (46, 70), (43, 67)]).arr()
                   + c.mask().poly([(14, 84), (19, 83), (18, 90), (13, 89)]).arr(), rng, 1, 0.6, 40)
    c.over((200, 176, 150), np.clip(dilate(holes, 2) - holes, 0, 1) * body * 0.6)  # frayed edges round the holes
    rod = c.mask().rect(1, 1, 63, 5).arr()
    c.over((70, 66, 62), rod)
    c.mul(1.5, c.mask().rect(1, 1, 63, 2).arr())
    c.over((110, 70, 44), rod * stretch(nz(c, 20, 2, rng), 0.5, 0.85))
    _dirt_soft(c, rng, 0.2, 4)
    c.a = c.a * (1 - holes) * np.maximum(body, rod)
    return hard_alpha(c.result())


def _credits(c, rng, x0, x1, y0, rows, colour, k=0.8, gap=1.5):
    """A billing block: rows of condensed fine print, too small to read (word-length strokes)."""
    m = c.mask()
    for r in range(rows):
        y = y0 + r * gap
        x = x0 + rng.uniform(0, 3) if r == rows - 1 else x0
        end = x1 - (rng.uniform(4, 10) if r == rows - 1 else 0)
        while x < end:
            L = rng.uniform(1.5, 5.5)
            if min(end, x + L) - x > 0.6:
                m.rect(x, y, min(end, x + L), y + 0.7)
            x += L + rng.uniform(0.8, 1.4)
    c.over(colour, m.arr() * k)


@tex(22313, 'poster_jawz4', kind='sign')
def poster_jawz4():
    """JAWZ 4: THE MALL, 64x96, lettering only: a big red JAWZ 4 and THE MALL over a deep sea-blue ground with
    film grain, the tagline THIS TIME IT'S RETAIL, SUMMER, the billing block; years on the wall: bleached toward
    pale blue-grey, the border yellowed, tape, a torn-off piece, the bottom left corner curling, stains."""
    w, h = 64, 96
    rng = R(313)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (34, 50, 70)), (0.55, (24, 38, 56)), (1, (14, 22, 32))]))
    m = c.mask().rect(0, 0, w, h).arr()
    _photo_grain(c, rng, m, (18, 30, 44), (46, 62, 80), 0.45)
    _print_text(c, rng, 'JAWZ 4', 9, (184, 48, 40), width_px=54, sh=3.0, width=2.6, shadow=(8, 10, 14))
    _print_text(c, rng, 'THE MALL', 30, (214, 214, 208), width_px=42, sh=1.3, width=1.1)
    _print_text(c, rng, 'THIS TIME', 50, (180, 190, 196), width_px=36, sh=1.0, width=0.8)
    _print_text(c, rng, 'IT\'S RETAIL.', 57.5, (180, 190, 196), width_px=44, sh=1.0, width=0.8)
    _print_text(c, rng, 'SUMMER', 70, (196, 160, 90), width_px=26, sh=1.0, width=0.9)
    _credits(c, rng, 8, 56, 80, 5, (150, 160, 166))
    alpha = _poster_age(c, rng, m, fade=0.2, mono=0.35, tapes=((5, 3, -0.5), (59, 3, 0.5), (59, 93, -0.5)),
                        tears=([(40, 0), (54, 0), (52, 5), (47, 8), (43, 4)],), curl=('bl', 16))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22407, 'poster_paranoids', kind='sign')
def poster_paranoids():
    """SPACE PARANOIDS (Tron), 64x96, lettering only: SPACE in a bleached orange and PARANOIDS in pale blue over a
    deep violet-to-black ground with film grain, ONE PLAYER - NO EXIT, HIGH SCORE FLYNN in a dark band, the
    billing block; sun-faded, the border yellowed, tape at the top corners, a water stain, the bottom right
    corner curling away (transparent behind it)."""
    w, h = 64, 96
    rng = R(407)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (30, 28, 48)), (0.6, (24, 22, 40)), (1, (14, 14, 22))]))
    m = c.mask().rect(0, 0, w, h).arr()
    _photo_grain(c, rng, m, (20, 18, 34), (48, 44, 70), 0.45)
    _print_text(c, rng, 'SPACE', 8, (200, 140, 76), width_px=48, sh=2.2, width=2.0, shadow=(10, 8, 14))
    _print_text(c, rng, 'PARANOIDS', 24, (120, 170, 196), width_px=56, sh=1.6, width=1.4)
    _print_text(c, rng, 'ONE PLAYER.', 44, (186, 184, 196), width_px=40, sh=0.95, width=0.8)
    _print_text(c, rng, 'NO EXIT.', 51, (186, 184, 196), width_px=30, sh=0.95, width=0.8)
    c.over((16, 16, 22), c.mask().rect(6, 62, 58, 75).arr() * 0.6)
    _print_text(c, rng, 'HIGH SCORE', 64, (200, 196, 186), width_px=34, sh=0.75, width=0.7)
    _print_text(c, rng, 'FLYNN', 69.5, (200, 166, 90), width_px=22, sh=0.75, width=0.8)
    _credits(c, rng, 8, 56, 80, 5, (150, 146, 170))
    alpha = _poster_age(c, rng, m, fade=0.2, mono=0.35, tapes=((5, 3, -0.5), (59, 3, 0.5)), curl=('br', 18))
    c.a = c.a * alpha
    return hard_alpha(c.result())


@tex(22380, 'billboard_world', kind='sign')
def billboard_world():
    """THE WORLD IS YOURS, 256x128 (a Scarface nod; it was a blimp, paper thin from the side), lettering only:
    big painted letters on a sun-bleached dusk-pink ground, PAN-GLOBE AIR on a band below; whole paper sheets
    lifting and peeling to the grey backing, rain-streaked and stained.  The steel frame and the catwalk along
    the bottom like the other boards."""
    w, h = 256, 128
    rng = R(380)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (56, 58, 58)), (1, (74, 76, 74))], 30, 2))
    face = c.mask().rect(5, 5, 251, 101).arr()
    c.over(vgrad(w, h, [(0, (178, 150, 150)), (0.5, (204, 164, 134)), (1, (208, 186, 146))], 5, 101), face)
    c.over((0, 0, 0), _photo_grain_mask(c, rng) * face * 0.06)
    for sx in range(5, 251, 31):
        c.mul(0.9, c.mask().rect(sx, 5, sx + 0.6, 101).arr())
    c.mul(0.92, c.mask().rect(5, 53, 251, 53.6).arr())
    _print_text(c, rng, 'THE WORLD', 12, (166, 62, 54), width_px=176, sh=3.6, width=3.6, x=128, shadow=(120, 90, 80))
    _print_text(c, rng, 'IS YOURS', 44, (166, 62, 54), width_px=160, sh=3.6, width=3.6, x=128, shadow=(120, 90, 80))
    c.over((130, 116, 104), c.mask().rect(70, 78, 186, 92).arr() * 0.85)
    _print_text(c, rng, 'PAN-GLOBE AIR', 81, (222, 212, 194), width_px=92, sh=1.35, width=1.2, x=128)
    wash(c, 0.3 * (0.6 + 0.6 * nz(c, 4, 3, rng)) * face, (200, 192, 180))
    desat(c, 0.3, face)
    for (pts, flap) in (([(5, 5), (36, 5), (36, 12), (27, 18), (16, 13), (8, 19), (5, 16)], True),
                        ([(205, 66), (217, 60), (229, 64), (236, 58), (236, 101), (205, 101)], False),
                        ([(229, 5), (251, 5), (251, 42), (243, 31), (235, 18)], True),
                        ([(67, 86), (80, 80), (92, 84), (98, 79), (98, 101), (67, 101)], False)):
        strip = ragged(c, c.mask().poly(pts).arr(), rng, 1, 0.6, 40) * face
        c.over(noise_rgb(c, rng, [(0, (116, 114, 108)), (1, (140, 138, 130))], 30, 2), strip)
        c.over((220, 214, 196), np.clip(dilate(strip, c.ss) - strip, 0, 1) * face * 0.8)
        if flap:
            ys = max(p[1] for p in pts)
            xs0, xs1 = min(p[0] for p in pts), max(p[0] for p in pts)
            hang = c.mask().poly([(xs0 + 4, ys - 6), (xs1 - 6, ys - 10), (xs1 - 9, ys + 8), (xs0 + 7, ys + 12)]).arr() * face
            c.over((0, 0, 0), blur(shift_mask(hang, 2 * c.ss, 2 * c.ss), 3) * 0.45)
            c.over(noise_rgb(c, rng, [(0, (172, 150, 136)), (1, (196, 174, 156))], 20, 2), hang)
            c.mul(0.85 + 0.25 * np.clip((Y - (ys - 10)) / 20, 0, 1), hang)
    streaks(c, rng, 0.45, 50, colour=(0.66, 0.62, 0.55), top=5, m=face)
    stains(c, rng, 0.25, 4, bloom=(170, 150, 110), tide=(120, 96, 66), m=face)
    rim = np.clip(c.mask().rect(0, 0, w, 106).arr() - face, 0, 1)                  # the frame
    c.over(noise_rgb(c, rng, [(0, (60, 64, 60)), (1, (78, 82, 78))], 40, 2), rim)
    bevel(c, 0, 0, w, 106, 0.3)
    c.over((30, 32, 30), c.mask().rect(0, 106, w, h).arr())                        # the catwalk
    c.over((86, 88, 84), c.mask().rect(0, 106, w, 112).arr())
    for gx in range(1, w, 3):
        c.over((40, 42, 40), c.mask().rect(gx, 107, gx + 1.5, 111).arr())
    for px in range(8, w, 30):
        c.over((80, 82, 78), c.mask().rect(px, 112, px + 1.5, h).arr())
    rust_runs(c, rng, [(px, 106) for px in range(8, w, 30)], length=10, k=0.5)
    _dirt_soft(c, rng, 0.22, 5)
    return c.result()


def _photo_grain_mask(c, rng):
    return stretch(0.6 * nz(c, 40, 2, rng) + 0.4 * up(rng.random((c.h, c.w)), c), 0.3, 0.9)


def _menu_board(seed, title, items, footer, board, head, ink, price, head_ink=(214, 204, 180), gone=(),
                note=None, plank=False):
    """A food-court price board, 128x64, lettering only: the name on a header band, two columns of three items
    with prices, a footer line; unlit for years: the acrylic dull and sun-faded, dirt in the frame, a few letters
    gone (gone: (line, letter) pairs, lines: 0 the title, 1-6 the items, 7 the footer), maybe a taped note
    (text, x, y, angle).  plank: painted wooden planks instead of an acrylic face."""
    w, h = 128, 64
    rng = R(seed)
    c = Canvas(w, h, bg=(40, 38, 36))
    Y, X = YX(c)
    face = _lightbox(c, rng, 0, 0, w, h, board, (96, 94, 90), 2.0, 0.22)
    if plank:
        for py in (2, 17, 32, 47):
            c.mul(0.9 + 0.2 * nz(c, 30, 2, rng, cy=2), c.mask().rect(2, py, w - 2, py + 15).arr())
            c.mul(0.65, c.mask().rect(2, py, w - 2, py + 0.7).arr())
    hb = c.mask().rect(2, 2, w - 2, 13).arr()
    c.over(head, hb)
    c.mul(0.8, c.mask().rect(2, 12.3, w - 2, 13).arr())

    def miss(line):
        return tuple(k for (ln, k) in gone if ln == line)
    sw = min(1.35, fit_sw(title, 96, 1.3))
    _vinyl(c, rng, title, 64, 3.6, sw, 1.2, 1.25, head_ink, spacing=1.3, missing=miss(0), m=face,
           ghost=tuple(min(255, v + 18) for v in head), ghost_k=0.5)
    for i, (name, cost) in enumerate(items):
        col_x = 4 if i < 3 else 67
        y = 17 + (i % 3) * 10
        _vinyl(c, rng, name, col_x + 1 + _units(name, 1.2) * 0.78 / 2, y, 0.78, 1.0, 0.8, ink, spacing=1.2,
               missing=miss(i + 1), m=face, ghost=tuple(min(255, v + 14) for v in board), ghost_k=0.45)
        _vinyl(c, rng, cost, col_x + 57.5 - _units(cost, 1.15) * 0.78 / 2, y, 0.78, 1.0, 0.85, price, spacing=1.15,
               m=face)
        c.mul(0.82, c.mask().rect(col_x + 1, y + 7.4, col_x + 58, y + 7.9).arr() * face)
    c.over(head, c.mask().rect(2, 50, w - 2, 62).arr() * 0.85)
    _vinyl(c, rng, footer, 64, 53, min(0.85, fit_sw(footer, 116, 1.25)), 0.95, 0.85, head_ink, spacing=1.25,
           missing=miss(7), m=face)
    wash(c, 0.25 * (0.6 + 0.6 * nz(c, 3, 2, rng)) * face, (150, 146, 138))
    desat(c, 0.3, face)
    if note:
        txt, nx, ny, ang = note
        nm = rot_mask(c, c.mask().rect(nx, ny, nx + 22, ny + 12).arr(), nx, ny, ang)
        c.over((0, 0, 0), blur(shift_mask(nm, c.ss, c.ss), 2) * 0.35)
        c.over(noise_rgb(c, rng, [(0, (184, 176, 150)), (1, (204, 196, 172))], 10, 2), nm)
        words = txt.split(' ', 1)
        for k, wd in enumerate(words):
            c.over((70, 64, 70), rot_mask(c, vtext(c, wd, nx + 11, ny + 2 + k * 4.6, min(0.6, fit_sw(wd, 19, 1.2)), 0.6, 0.6,
                                                    spacing=1.2), nx, ny, ang) * 0.85)
        _tape(c, nx + 11, ny, ang * math.pi / 180, 6, 2.4, 0.5)
    streaks(c, rng, 0.3, 30, colour=(0.74, 0.7, 0.64), top=2, m=face)
    c.mul(1 - 0.25 * np.clip((Y - 54) / 8, 0, 1) * stretch(nz(c, 16, 3, rng), 0.3, 0.8))
    _dirt_soft(c, rng, 0.22, 5)
    return c.result()


@tex(22303, 'menu_pizza', kind='sign')
def menu_pizza():
    """PIZZA PALACE price board, 128x64, lettering only (no food pictures): six items and prices on a dark board,
    SLICE + SODA 2.99 along the bottom, a CASH ONLY note taped on; unlit, faded, a few letters gone."""
    return _menu_board(303, 'PIZZA PALACE', [('CHEESE', '1.99'), ('PEPPERONI', '2.49'), ('SUPREME', '2.99'),
                                             ('VEGGIE', '2.49'), ('CALZONE', '3.49'), ('GARLIC KN', '.99')],
                       'SLICE + SODA  2.99', (40, 34, 32), (130, 46, 38), (204, 196, 170), (206, 170, 90),
                       gone=((0, 3), (2, 5), (5, 1)), note=('CASH ONLY', 102, 1, 8))


@tex(22304, 'menu_taco', kind='sign')
def menu_taco():
    """TACO TERROR price board, 128x64, lettering only: six items and prices on a dark red-brown board, HOT HOT
    HOT along the bottom, an OUT OF CHEESE note taped by the nachos; unlit, faded, letters gone."""
    return _menu_board(304, 'TACO TERROR', [('TACO', '.99'), ('BURRITO', '2.49'), ('NACHOS', '1.99'),
                                            ('CHILI', '1.49'), ('ENCHILADA', '2.99'), ('CHURRO', '.79')],
                       'HOT  HOT  HOT', (48, 30, 26), (150, 82, 38), (210, 196, 160), (214, 176, 80),
                       gone=((0, 8), (4, 2), (6, 4)), note=('OUT OF CHEESE', 34, 34, -6))


@tex(22402, 'menu_wok', kind='sign')
def menu_wok():
    """WOK THIS WAY price board, 128x64, lettering only: six items and prices, FREE FORTUNE COOKIE along the
    bottom, a NO MSG note taped on; unlit, faded, letters gone."""
    return _menu_board(402, 'WOK THIS WAY', [('EGG ROLL', '.99'), ('KUNG PAO', '2.99'), ('LO MEIN', '2.49'),
                                             ('FRIED RICE', '1.99'), ('WONTON', '1.49'), ('SWEET+SOUR', '2.79')],
                       'FREE FORTUNE COOKIE', (36, 30, 28), (140, 44, 34), (206, 196, 168), (200, 176, 96),
                       gone=((0, 1), (3, 4), (7, 6)), note=('NO MSG', 2, 1, -8))


@tex(22404, 'menu_crook', kind='sign')
def menu_crook():
    """CAPTAIN CROOK price board, 128x64, on painted ship's planks, lettering only: six items and prices, CREW
    WANTED - HAT PROVIDED along the bottom, a GONE FISHIN note taped on; unlit, faded, letters gone."""
    return _menu_board(404, 'CAPTAIN CROOK', [('FISH+CHIPS', '2.99'), ('CLAMS', '3.49'), ('SHRIMP', '3.99'),
                                              ('CHOWDER', '1.99'), ('HUSH PUPS', '1.29'), ('SLAW', '.79')],
                       'CREW WANTED - HAT PROVIDED', (70, 52, 38), (46, 64, 96), (214, 204, 176), (214, 186, 110),
                       gone=((0, 5), (2, 3), (5, 6)), note=('GONE FISHIN', 101, 32, 7), plank=True)


@tex(22488, 'sign_fallout_shelter', kind='sign')
def sign_fallout_shelter():
    """A 1950s civil-defence sign, 64x64, lettering only: FALLOUT and SHELTER in yellow on black bands, CAPACITY
    150 in black on the yellow between them; the enamel chalky and faded, chipped to rust at the rivets and the
    edges, rust running down."""
    w, h = 64, 64
    rng = R(488)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (194, 164, 54)), (1, (214, 184, 70))], 10, 3))
    for (y0, word) in ((6, 'FALLOUT'), (42, 'SHELTER')):
        c.over((34, 32, 30), c.mask().rect(3, y0, w - 3, y0 + 16).arr())
        _vinyl(c, rng, word, 32, y0 + 3.5, fit_sw(word, 52, 1.25), 1.5, 1.7, (206, 176, 64), spacing=1.25,
               ghost=(60, 56, 46), ghost_k=0.4, missing=(5,) if word == 'SHELTER' else ())
    _print_text(c, rng, 'CAPACITY', 25, (40, 36, 30), width_px=34, sh=0.85, width=0.9)
    _print_text(c, rng, '150', 31.5, (40, 36, 30), width_px=16, sh=1.2, width=1.2)
    wash(c, 0.28 * (0.6 + 0.6 * nz(c, 3, 2, rng)), (180, 172, 150))
    chip = (nz(c, 30, 3, rng) > 0.62).astype(float)
    edge = np.clip(1 - c.mask().rect(2.2, 2.2, w - 2.2, h - 2.2).arr(), 0, 1)
    rim = chip * edge
    rivets = [(4, 4), (60, 4), (4, 60), (60, 60)]
    for (sx, sy) in rivets:
        rim = np.maximum(rim, c.mask().circle(sx, sy, 2.4).arr() * chip)
    c.over(noise_rgb(c, rng, [(0, (96, 60, 38)), (1, (126, 84, 54))], 40, 2), rim)
    screws(c, rivets, (76, 70, 62), 0.7)
    rust_runs(c, rng, rivets[:2] + [(30, 22), (44, 58)], length=12, k=0.5, width=0.8)
    streaks(c, rng, 0.35, 20, colour=(0.7, 0.66, 0.6), top=0)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22418, 'sign_plasma', kind='sign')
def sign_plasma():
    """The gun shop's notice (The Terminator), 128x32, lettering only: ONLY WHAT YOU SEE, PAL / NO PHASED PLASMA
    RIFLES / IN THE 40-WATT RANGE in black on a yellow card gone pale, sun-faded unevenly, taped, flyspecked."""
    w, h = 128, 32
    rng = R(418)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (210, 184, 70)), (1, (228, 204, 96))], 12, 3))
    m = c.mask().rect(0, 0, w, h).arr()
    sw = fit_sw('NO PHASED PLASMA RIFLES', 118, 1.25)
    for k, line in enumerate(('ONLY WHAT YOU SEE, PAL', 'NO PHASED PLASMA RIFLES', 'IN THE 40-WATT RANGE')):
        _print_text(c, rng, line, 3 + k * 9.6, (44, 40, 34) if k != 1 else (120, 40, 32), sw=sw, sh=1.1,
                    width=1.0 if k != 1 else 1.15, spacing=1.25)
    alpha = _poster_age(c, rng, m, fade=0.28, mono=0.25, border=0, tapes=((4, 1.5, -0.4), (124, 1.5, 0.4)),
                        stain_k=0.25)
    c.over((40, 36, 30), up((rng.random((h, w)) > 0.985).astype(float), c) * 0.5)  # flyspecks
    c.a = np.maximum(c.a, m)
    return c.result()


@tex(22445, 'sign_reserved_frye', kind='sign')
def sign_reserved_frye():
    """A bay sign, 64x32, lettering only (Ferris Bueller's Day Off): RESERVED in red over MR. FRYE in dark blue
    on white enamel with a blue top band; chalky, chipped to rust at the bolt holes, rust running, grime low."""
    w, h = 64, 32
    rng = R(445)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (206, 204, 196)), (1, (222, 220, 212))], 10, 3))
    c.over((52, 66, 120), c.mask().rect(0, 0, w, 2.5).rect(0, h - 2, w, h).arr())
    _vinyl(c, rng, 'RESERVED', 32, 5.5, fit_sw('RESERVED', 54, 1.25), 1.6, 1.6, (164, 50, 44), spacing=1.25,
           ghost=(214, 210, 200), ghost_k=0.4)
    _vinyl(c, rng, 'MR. FRYE', 32, 19.5, fit_sw('MR. FRYE', 40, 1.25), 0.95, 1.0, (52, 62, 104), spacing=1.25,
           ghost=(214, 210, 200), ghost_k=0.4)
    wash(c, 0.25 * (0.6 + 0.6 * nz(c, 3, 2, rng)), (180, 178, 170))
    bolts = [(4, 16), (60, 16)]
    chip = (nz(c, 30, 3, rng) > 0.6).astype(float)
    rim = np.clip(1 - c.mask().rect(1.6, 1.6, w - 1.6, h - 1.6).arr(), 0, 1) * chip
    for (bx, by) in bolts:
        rim = np.maximum(rim, c.mask().circle(bx, by, 2.0).arr() * chip)
    c.over(noise_rgb(c, rng, [(0, (100, 66, 44)), (1, (130, 90, 60))], 40, 2), rim)
    screws(c, bolts, (80, 74, 66), 0.7)
    rust_runs(c, rng, bolts, length=10, k=0.5, width=0.7)
    streaks(c, rng, 0.3, 20, colour=(0.72, 0.68, 0.62), top=0)
    c.mul(1 - 0.25 * np.clip((Y - 22) / 10, 0, 1) * stretch(nz(c, 10, 3, rng), 0.3, 0.8))
    _dirt_soft(c, rng, 0.22, 4)
    return c.result()


@tex(22371, 'arcade_wall_mural', kind='wall')
def arcade_wall_mural():
    """The arcade wall, 64x128, with a faded painted lettering band (rows 16-82, edged with thin faded teal
    pinstripes): a dark plum paint field, TOKENS in big flaking yellow letters and HIGH SCORES in teal below,
    sun-faded and flaking off to the charcoal paint, water run through it; the same wainscot below.  No pictures;
    seamless across (the letters sit inside the tile)."""
    w, h = 64, 128
    rng = R(371)
    c = Canvas(w, h)
    _drywall(c, rng)
    Y, X = YX(c)
    b0, b1 = 16, 82
    band = c.mask().rect(0, b0, w, b1).arr()
    c.over(noise_rgb(c, rng, [(0, (40, 32, 50)), (1, (52, 42, 62))], 6, 3), band)
    c.mul(0.92 + 0.12 * nz(c, 40, 2, rng, cy=2), band)                         # roller marks
    _vinyl(c, rng, 'TOKENS', 32, 30, fit_sw('TOKENS', 54, 1.3), 2.6, 2.6, (196, 168, 80), spacing=1.3, m=band,
           missing=(), peel=(4,), ghost=(58, 50, 66), ghost_k=0.6)
    _vinyl(c, rng, 'HIGH SCORES', 32, 56, fit_sw('HIGH SCORES', 56, 1.25), 1.35, 1.2, (100, 146, 146),
           spacing=1.25, m=band, missing=(7,), ghost=(58, 50, 66), ghost_k=0.6)
    for yy in (b0, b1 - 1):
        c.over((84, 120, 124), c.mask().rect(0, yy, w, yy + 1).arr() * 0.7)
    for dx in (-64, 0, 64):                                                     # the dots between the repeats
        c.over((196, 168, 80), c.mask().circle(dx, 39, 1.3).arr() * band * 0.8)
    wash(c, 0.16 * (0.6 + 0.6 * nz(c, 4, 3, rng)) * band, (104, 104, 112))
    desat(c, 0.2, band)
    flake = (stretch(nz(c, 10, 3, rng), 0.0, 1.0) > 0.8).astype(float) * band
    flake = np.maximum(flake, (nz(c, 24, 2, rng) > 0.74).astype(float) * band * np.clip((Y - 62) / 20, 0, 1))
    c.over(ramp(stretch(nz(c, 4, 2, rng), 0.3, 0.8), [(0, (36, 38, 44)), (1, (46, 48, 54))]), flake)
    c.over((112, 108, 118), np.clip(dilate(flake, 1) - flake, 0, 1) * 0.4)
    streaks(c, rng, 0.22, 12, colour=(0.78, 0.75, 0.72), top=b0)
    _wainscot(c, rng)
    _dirt_soft(c, rng, 0.12, 4)
    return c.result()


# =====================================================================================
# 2b re-check: props worn down, nothing fresh
# =====================================================================================

def wear_sprite(c, rng, dust=0.3, scuffs=6, soften=0.3, cap=168, desat_k=0.2, top_dust=0.4):
    """Years of neglect on a drawn prop (call before hard_alpha): edges softened (alpha-weighted, no dark rim),
    highlights capped, a little desaturation, a dusty film thickest on the upward faces, a few scuffs."""
    a = c.a
    m = (a > 0.5).astype(float)
    if soften:
        ab = blur(a, 2)
        bl = np.stack([blur(c.rgb[..., k] * a, 2) for k in range(3)], -1)
        bl = np.where(ab[..., None] > 1e-3, bl / np.maximum(ab, 1e-3)[..., None], c.rgb)
        c.rgb = c.rgb * (1 - soften) + bl * soften
    Yl = 0.299 * c.rgb[..., 0] + 0.587 * c.rgb[..., 1] + 0.114 * c.rgb[..., 2]
    over = np.clip(Yl - cap, 0, None)
    c.rgb = c.rgb - (over * 0.65)[..., None]
    if desat_k:
        desat(c, desat_k, m)
    if dust:
        wash(c, dust * (0.5 + 0.7 * nz(c, 4, 3, rng)) * m, (150, 144, 132))
    if top_dust:
        top = m * (1 - shift_mask(m, 0, c.ss))
        c.over((160, 152, 138), np.clip(blur(top, 2) * 2, 0, 1) * m * top_dust)
    if scuffs:
        sc = c.mask()
        ys, xs = np.nonzero(m[::c.ss, ::c.ss])
        for _ in range(scuffs):
            if not len(xs):
                break
            i = rng.integers(len(xs))
            sx, sy = xs[i] + 0.5, ys[i] + 0.5
            a2, L = rng.uniform(-0.6, 0.6), rng.uniform(1.0, 3.5)
            sc.line([(sx, sy), (sx + L * math.cos(a2), sy + L * math.sin(a2))], 0.35)
        c.over((150, 146, 140), sc.arr() * m * 0.45)


@tex(22345, 'bird_cage', kind='sprite')
def bird_cage():
    """An empty birdcage, 32x64: the brass hanging ring and domed top, bars gone dull and spotted, a wooden perch
    across, the little swing hanging still, the tray at the foot with droppings, seed husks and a few loose grey
    and faded red feathers; dusty all over.  Transparent round it."""
    w, h = 32, 64
    rng = R(345)
    c = Canvas(w, h)
    Y, X = YX(c)
    brass, brass_d = (150, 130, 88), (124, 106, 72)
    ring = np.clip(c.mask().circle(16, 3.6, 2.9).arr() - c.mask().circle(16, 3.6, 1.8).arr(), 0, 1)
    c.over(brass, ring)
    c.over(brass_d, c.mask().rect(15.3, 6.2, 16.7, 11.5).arr())
    bars = c.mask()
    for bx in np.linspace(4.5, 27.5, 9):
        t = (bx - 16) / 11.5
        pts = [(16 + (bx - 16) * s, 21 - 9.5 * math.sqrt(max(0.0, 1 - (t * s) ** 2))) for s in np.linspace(0, 1, 10)]
        bars.line(pts + [(bx, 54)], 0.8)
    for yy in (21, 37):
        bars.line([(4.2, yy), (27.8, yy)], 1.0)
    bm = bars.arr()
    c.over(ramp(np.clip((X - 4) / 24, 0, 1), [(0, (110, 94, 62)), (0.35, (176, 156, 108)), (1, (96, 82, 56))]), bm)
    spot = (nz(c, 30, 2, rng) > 0.66).astype(float)
    c.over((104, 112, 90), spot * bm * 0.7)                                       # verdigris
    c.over((150, 132, 108), c.mask().circle(16, 11.5, 1.6).arr())                 # the finial
    c.over((126, 96, 64), c.mask().line([(5, 42), (27, 42)], 1.4).arr())          # the perch
    c.mul(1.15, c.mask().line([(5, 41.6), (27, 41.6)], 0.5).arr())
    sw_ = c.mask().line([(13, 12), (12.5, 29)], 0.6).line([(19, 12), (19.5, 29)], 0.6).line([(12, 29.5), (20, 29.5)], 1.0).arr()
    c.over((132, 116, 84), sw_)
    tray = c.mask().poly([(2, 54), (30, 54), (29, 62.5), (3, 62.5)]).arr()
    c.over(noise_rgb(c, rng, [(0, (86, 72, 50)), (1, (106, 90, 62))], 10, 2), tray)
    c.mul(1.2, c.mask().rect(2, 54, 30, 55).arr())
    c.mul(0.8, c.mask().rect(3, 61.5, 29, 62.5).arr())
    drop = c.mask()
    for _ in range(9):
        dx = rng.uniform(5, 27)
        drop.ellipse(dx - 0.7, 52.6, dx + 0.7, 54.2)
    for _ in range(3):
        dx = rng.uniform(8, 24)
        drop.ellipse(dx - 0.5, 42.6, dx + 0.5, 44)
    c.over((196, 192, 178), drop.arr() * 0.85)
    husk = c.mask()
    for _ in range(8):
        hx = rng.uniform(4, 28)
        husk.ellipse(hx - 0.5, 53.2, hx + 0.5, 54.2)
    c.over((150, 136, 104), husk.arr() * 0.8)
    for (fx, fy, ang, colr) in ((9, 53.2, -0.25, (146, 146, 140)), (21, 53.4, 0.2, (156, 96, 82)), (26, 58, -0.6, (140, 140, 134))):
        fm = c.mask().poly([(fx - 2.6 * math.cos(ang), fy - 2.6 * math.sin(ang)), (fx + 0.5, fy - 0.8),
                            (fx + 2.6 * math.cos(ang), fy + 2.6 * math.sin(ang)), (fx - 0.4, fy + 0.7)]).arr()
        c.over(colr, fm)
        c.over((100, 96, 90), c.mask().line([(fx - 2.4 * math.cos(ang), fy - 2.4 * math.sin(ang)),
                                             (fx + 2.4 * math.cos(ang), fy + 2.4 * math.sin(ang))], 0.3).arr() * fm * 0.7)
    wear_sprite(c, rng, dust=0.12, scuffs=0, soften=0.0, cap=190, top_dust=0.4)
    return hard_alpha(c.result())


@tex(22266, 'donut_box', kind='sprite')
def donut_box():
    """A donut box left on a counter for years, 32x32: the pink-white card gone grey-beige and grease-stained,
    the front corner crushed in, the lid ajar and creased back, inside one dried stale donut (dull brown, cracked)
    and half of another, dark crumbs, a faded DONUTS on the front; dusty."""
    w, h = 32, 32
    rng = R(266)
    c = Canvas(w, h)
    Y, X = YX(c)
    card = [(0, (170, 156, 146)), (1, (192, 178, 166))]
    lid = c.mask().poly([(4, 13), (28, 12), (26.5, 3.5), (15, 5.5), (5.5, 4.5)]).arr()
    c.over(noise_rgb(c, rng, card, 8, 2), lid)
    c.mul(0.82, lid)                                                              # its underside, in shade
    c.over((140, 128, 116), c.mask().line([(5, 8.5), (16, 9.6), (27, 7.5)], 0.45).arr() * lid)   # the crease
    inside = c.mask().poly([(4, 13), (28, 12), (29.5, 21), (2.5, 22)]).arr()
    c.over((132, 120, 106), inside)
    c.mul(0.7 + 0.3 * np.clip((Y - 13) / 9, 0, 1), inside)
    ring = np.clip(c.mask().ellipse(7, 14.2, 16.5, 20.2).arr() - c.mask().ellipse(10.6, 16.3, 12.9, 18.0).arr(), 0, 1)
    c.over((0, 0, 0), blur(shift_mask(ring, c.ss, c.ss), 2) * 0.3 * inside)
    c.over(noise_rgb(c, rng, [(0, (104, 76, 50)), (1, (126, 94, 62))], 20, 2), ring)
    c.mul(1.12, ring * np.clip((16.5 - Y) / 2.5, 0, 1))
    c.over((84, 62, 42), c.mask().line([(9, 16), (11, 18.5)], 0.35).line([(14.5, 15.5), (15.2, 18)], 0.35).arr() * ring)
    half = np.clip(c.mask().ellipse(17.5, 14.6, 26, 20.0).arr() - c.mask().ellipse(20.8, 16.5, 22.8, 18.2).arr(), 0, 1)
    half = half * (1 - c.mask().ellipse(22, 13, 29, 19).arr())                   # the bitten half
    c.over(noise_rgb(c, rng, [(0, (98, 72, 48)), (1, (118, 88, 58))], 20, 2), half)
    crumbs = c.mask()
    for _ in range(10):
        cx, cy = rng.uniform(5, 27), rng.uniform(14.5, 21)
        crumbs.circle(cx, cy, rng.uniform(0.3, 0.55))
    c.over((80, 60, 40), crumbs.arr() * inside * 0.9)
    front = c.mask().poly([(2.5, 22), (29.5, 21), (29.5, 23.5), (27, 28.5), (2.8, 29)]).arr()
    c.over(noise_rgb(c, rng, card, 8, 2), front)
    crush = c.mask().poly([(22, 21.2), (29.5, 21), (29.5, 23.5), (27, 28.5), (23.5, 28.6), (25.5, 25)]).arr()
    c.mul(0.84, crush)
    c.mul(1.1, c.mask().line([(22.5, 21.5), (25.5, 25), (23.5, 28.5)], 0.4).arr())
    c.over((150, 84, 80), vtext(c, 'DONUTS', 13, 23.6, 0.6, 0.6, 0.65, spacing=1.25) * front * 0.55)
    gm = stretch(nz(c, 5, 3, rng), 0.55, 0.75) * np.maximum(front, np.maximum(lid, inside))
    c.over((132, 106, 70), gm * 0.5)                                              # grease
    c.mul(0.75, c.mask().rect(2.5, 28.2, 28, 29).arr())
    wear_sprite(c, rng, dust=0.14, scuffs=3, soften=0.1, cap=190, top_dust=0.35)
    return hard_alpha(c.result())


@tex(22305, 'food_tray', kind='sprite')
def food_tray():
    """An old food-court tray, 32x32, seen from above: faded brown plastic, two crumpled burger wrappers, an empty
    cup tipped on its side (lid gone, the straw lying by it), dark crumbs, a dried grease stain; dusty, scuffed."""
    w, h = 32, 32
    rng = R(305)
    c = Canvas(w, h)
    Y, X = YX(c)
    tray = rr_mask(c, 2, 8, 30, 28, 2.5)
    c.over(noise_rgb(c, rng, [(0, (100, 74, 54)), (1, (118, 88, 64))], 10, 2), tray)
    inner = rr_mask(c, 3.5, 9.5, 28.5, 26.5, 2)
    c.mul(0.88, inner)
    c.mul(1.15, np.clip(tray - inner, 0, 1) * (Y < 18))
    c.over((84, 62, 40), stretch(nz(c, 4, 3, rng), 0.55, 0.75) * inner * 0.6)  # the grease stain
    for (cx, cy, r, base, print_) in ((10, 15, 4.2, (190, 180, 158), (170, 110, 70)), (20.5, 22.5, 3.2, (178, 174, 164), None)):
        pts = [(cx + r * (0.75 + 0.3 * rng.random()) * math.cos(a), cy + r * 0.8 * (0.75 + 0.3 * rng.random()) * math.sin(a))
               for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
        wm = c.mask().poly(pts).arr()
        c.over((0, 0, 0), blur(shift_mask(wm, c.ss, c.ss), 2) * 0.35 * inner)
        c.over(base, wm)
        c.mul(0.82 + 0.3 * nz(c, 14, 2, rng), wm)                                  # crumples
        cr = c.mask()
        for _ in range(4):
            a = rng.uniform(0, math.pi)
            cr.line([(cx - r * 0.7 * math.cos(a), cy - r * 0.5 * math.sin(a)), (cx + r * 0.7 * math.cos(a), cy + r * 0.5 * math.sin(a))], 0.3)
        c.over((130, 122, 106), cr.arr() * wm * 0.7)
        if print_:
            c.over(print_, wm * (np.abs(Y - cy + 1) < 0.9) * 0.5)
    cup = c.mask().poly([(15, 11.5), (27, 9.8), (27.8, 15.8), (15.6, 15.2)]).arr()  # tipped on its side, mouth right
    c.over((0, 0, 0), blur(shift_mask(cup, c.ss, c.ss), 2) * 0.35 * inner)
    c.over(ramp(np.clip((Y - 10) / 6, 0, 1), [(0, (196, 192, 182)), (0.4, (210, 206, 196)), (1, (150, 146, 138))]), cup)
    c.over((150, 70, 60), c.mask().poly([(19, 11), (22, 10.6), (22.4, 15.4), (19.3, 15.4)]).arr() * cup * 0.6)
    c.over((92, 84, 76), c.mask().ellipse(26.2, 9.9, 29.0, 15.9).arr())               # its open mouth
    c.over((60, 54, 48), c.mask().ellipse(26.8, 10.8, 28.5, 15.0).arr())
    c.over((170, 166, 156), c.mask().line([(6, 23), (14, 25.5)], 0.7).arr())          # the straw
    crumbs = c.mask()
    for _ in range(12):
        crumbs.circle(rng.uniform(5, 27), rng.uniform(11, 25), rng.uniform(0.3, 0.5))
    c.over((70, 52, 34), crumbs.arr() * inner)
    wear_sprite(c, rng, dust=0.14, scuffs=5, soften=0.1, cap=190, top_dust=0.3)
    return hard_alpha(c.result())


@tex(22324, 'movie_screen', kind='sign')
def movie_screen():
    """The cinema screen, 256x128, blank: off-white fabric gone yellow-grey, water stains run down from the top, a
    long vertical tear with the black void behind it showing, the top right corner come loose and sagging over
    the black, slack folds, dust.  No picture, no text."""
    w, h = 256, 128
    rng = R(324)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (186, 182, 170)), (1, (204, 200, 188))], 24, 3))
    c.mul(0.95 + 0.07 * np.sin(X * 0.21 + 3 * nz(c, 3, 2, rng)) * np.clip(1 - Y / 90, 0.3, 1))   # slack folds
    c.mul(1 - 0.18 * (np.clip((np.abs(X - 128) - 90) / 38, 0, 1) + np.clip((np.abs(Y - 64) - 40) / 24, 0, 1)))
    wash(c, 0.3 * stretch(nz(c, 3, 3, rng), 0.3, 0.8), (176, 160, 120))           # yellowed
    stains(c, rng, 0.32, 3, bloom=(170, 156, 120), tide=(126, 108, 78))
    streaks(c, rng, 0.45, 70, colour=(0.72, 0.68, 0.6), top=0)
    # the tear: a ragged slit, widest in the middle, the void behind it
    ys = np.linspace(10, 114, 40)
    xc = 166 + np.cumsum(rng.normal(0, 0.9, len(ys)))
    wid = 0.6 + 4.2 * np.sin(np.linspace(0, math.pi, len(ys))) ** 1.5
    left = [(x - wd * (0.4 + 0.3 * rng.random()), y) for x, y, wd in zip(xc, ys, wid)]
    right = [(x + wd * (0.4 + 0.3 * rng.random()), y) for x, y, wd in zip(xc, ys, wid)][::-1]
    tear = c.mask().poly(left + right).arr()
    c.over((0, 0, 0), np.clip(dilate(tear, 2 * c.ss) - tear, 0, 1) * 0.25)
    c.over((14, 14, 16), tear)
    c.over((214, 208, 194), np.clip(dilate(tear, c.ss) - tear, 0, 1) * 0.7)       # the frayed fabric edge
    # the loose corner: the black behind, the flap hanging down over it
    void = c.mask().poly([(214, 0), (256, 0), (256, 30)]).arr()
    c.over((14, 14, 16), void)
    flap = c.mask().poly([(214, 0), (256, 30), (252, 46), (238, 30), (222, 16)]).arr()
    c.over((0, 0, 0), blur(shift_mask(flap, -2 * c.ss, 3 * c.ss), 4) * 0.45 * (1 - flap))
    c.over(noise_rgb(c, rng, [(0, (150, 146, 134)), (1, (172, 168, 156))], 20, 2), flap)
    c.mul(0.8 + 0.3 * np.clip((X - 214) / 42, 0, 1), flap)
    c.mul(1.1, c.mask().line([(214, 0.5), (255.5, 30)], 0.8).arr())
    c.over((150, 144, 132), stretch(nz(c, 30, 2, rng), 0.5, 0.85) * np.clip(1 - Y / 14, 0, 1) * 0.5)  # dust on top
    _dirt_soft(c, rng, 0.22, 6)
    return c.result()
