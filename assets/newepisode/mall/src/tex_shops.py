# Shop interiors of the STARLIGHT MALL (tiles 22280-22359): SUGAR RUSH candy shop, BYTE SHACK, the
# food court, the STARLIGHT 6 cinema, the GAME OVER arcade, PET PANIC, IRON PUMP GYM and a few movie
# easter eggs.  Everything is drawn procedurally for this project (parody names, original art).
#   python make_textures.py 22280 22281 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, yy_xx, NCOL, _panel_bg, _frame, _dirt
from texlib import *  # noqa: F401,F403
import pixfont


# =====================================================================================
# helpers
# =====================================================================================

def rect(c, colour, x0, y0, x1, y1, a=1.0):
    m = c.mask().rect(x0, y0, x1, y1).arr()
    c.over(colour, m * a)
    return m


def ell(c, colour, x0, y0, x1, y1, a=1.0):
    m = c.mask().ellipse(x0, y0, x1, y1).arr()
    c.over(colour, m * a)
    return m


def circ(c, colour, x, y, r, a=1.0):
    m = c.mask().circle(x, y, r).arr()
    c.over(colour, m * a)
    return m


def poly(c, colour, pts, a=1.0):
    m = c.mask().poly(pts).arr()
    c.over(colour, m * a)
    return m


def line(c, colour, pts, wd, a=1.0):
    m = c.mask().line(pts, wd).arr()
    c.over(colour, m * a)
    return m


def rr_mask(c, x0, y0, x1, y1, r):
    md = c.mask()
    s = c.ss
    md.d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], radius=max(1, int(r * s)), fill=255)
    return md.arr()


def rrect(c, colour, x0, y0, x1, y1, r, a=1.0):
    m = rr_mask(c, x0, y0, x1, y1, r)
    c.over(colour, m * a)
    return m


def vgrad(w, h, stops, y0=0, y1=None):
    """(h, w, 3) colour ramp running down from row y0 to row y1."""
    y1 = h if y1 is None else y1
    t = (np.arange(h)[:, None] - y0) / max(1e-6, y1 - y0) * np.ones((1, w))
    return ramp(t, stops)


def sub(c, rgb, x0, y0, m=None):
    """Paste an (h, w, 3) array with its top-left at the final pixel (x0, y0), optionally through mask m."""
    hh, ww = rgb.shape[:2]
    full = np.zeros((c.h, c.w, 3))
    full[y0:y0 + hh, x0:x0 + ww] = rgb[:max(0, c.h - y0), :max(0, c.w - x0)]
    mm = c.mask().rect(x0, y0, x0 + ww, y0 + hh).arr()
    c.over(full, mm if m is None else mm * m)


def star_pts(cx, cy, r1, r2, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def blur(m, r, wrap=False):
    """Box blur (two passes per axis) of a canvas mask, radius r canvas pixels."""
    if r <= 0:
        return m
    k = 2 * r + 1
    for ax in (0, 1):
        n = m.shape[ax]
        for _ in range(2):
            pad = [(0, 0), (0, 0)]
            pad[ax] = (r + 1, r)
            cs = np.cumsum(np.pad(m, pad, mode='wrap' if wrap else 'constant'), axis=ax)
            m = (cs[k:k + n] - cs[:n]) / k if ax == 0 else (cs[:, k:k + n] - cs[:, :n]) / k
    return m


def glow(c, m, colour, r=8, k=0.8, wrap=False):
    c.over(colour, np.clip(blur(m, r, wrap) * k, 0, 1))


def px_outline(img, colour=(18, 14, 14), diag=False):
    """1-pixel outline around the opaque part of a finished (h, w, 4) image."""
    a = img[..., 3] >= 128
    H, W = a.shape
    p = np.pad(a, 1)
    n = a.copy()
    sh = [(0, 1), (0, -1), (1, 0), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
    for dy, dx in sh:
        n |= p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
    e = n & ~a
    out = img.copy()
    out[e, :3] = colour
    out[e, 3] = 255
    return out


def hard_alpha(img):
    out = img.copy()
    out[..., 3] = np.where(out[..., 3] >= 128, 255, 0)
    return out


def puff(c, m_in, fill, shade, ol, d=2.0):
    """A puffy part: dark outline 1 px out, fill, and a shaded crescent on its lower right."""
    c.over(ol, dilate(m_in, c.ss))
    c.over(fill, m_in)
    k = int(d * c.ss)
    c.over(shade, np.clip(m_in - shift_mask(m_in, -k, -k), 0, 1))


def relief(m, r, k=2):
    """Lighting of a mask seen as a soft bump (light from the top left): about -1 (shadow) .. +1 (lit)."""
    hgt = blur(m, r)
    d = shift_mask(hgt, -k, -k) - shift_mask(hgt, k, k)
    return np.clip(d * 4.0, -1, 1)


# ---------------------------------------------------------------- crisp pixel text
# The 5x7 font of pixfont ('big') and a small original 3x5 font ('tiny', M/N/W wider) for labels,
# drawn as whole pixels so they stay sharp at game resolution.

_TINY = {
    'A': '.#.|#.#|###|#.#|#.#', 'B': '##.|#.#|##.|#.#|##.', 'C': '.##|#..|#..|#..|.##',
    'D': '##.|#.#|#.#|#.#|##.', 'E': '###|#..|##.|#..|###', 'F': '###|#..|##.|#..|#..',
    'G': '.##|#..|#.#|#.#|.##', 'H': '#.#|#.#|###|#.#|#.#', 'I': '###|.#.|.#.|.#.|###',
    'J': '..#|..#|..#|#.#|.#.', 'K': '#.#|#.#|##.|#.#|#.#', 'L': '#..|#..|#..|#..|###',
    'M': '#...#|##.##|#.#.#|#...#|#...#', 'N': '#..#|##.#|#.##|#..#|#..#',
    'O': '.#.|#.#|#.#|#.#|.#.', 'P': '##.|#.#|##.|#..|#..', 'Q': '.#.|#.#|#.#|##.|.##',
    'R': '##.|#.#|##.|#.#|#.#', 'S': '.##|#..|.#.|..#|##.', 'T': '###|.#.|.#.|.#.|.#.',
    'U': '#.#|#.#|#.#|#.#|###', 'V': '#.#|#.#|#.#|#.#|.#.', 'W': '#...#|#...#|#.#.#|##.##|#...#',
    'X': '#.#|#.#|.#.|#.#|#.#', 'Y': '#.#|#.#|.#.|.#.|.#.', 'Z': '###|..#|.#.|#..|###',
    '0': '###|#.#|#.#|#.#|###', '1': '.#.|##.|.#.|.#.|###', '2': '##.|..#|.#.|#..|###',
    '3': '##.|..#|.#.|..#|##.', '4': '#.#|#.#|###|..#|..#', '5': '###|#..|##.|..#|##.',
    '6': '.##|#..|###|#.#|###', '7': '###|..#|.#.|.#.|.#.', '8': '###|#.#|###|#.#|###',
    '9': '###|#.#|###|..#|##.', ' ': '..|..|..|..|..', '.': '.|.|.|.|#', ',': '..|..|..|.#|#.',
    '!': '#|#|#|.|#', '?': '##.|..#|.#.|...|.#.', "'": '#|#|.|.|.', '-': '...|...|###|...|...',
    ':': '.|#|.|#|.', '/': '..#|..#|.#.|#..|#..', '+': '...|.#.|###|.#.|...', '$': '.##|##.|.#.|.##|##.',
    '=': '...|###|...|###|...', '*': '#.#|.#.|#.#|...|...', '"': '#.#|#.#|...|...|...',
    '\\': '#..|#..|.#.|..#|..#', '>': '#..|.#.|..#|.#.|#..', '<': '..#|.#.|#..|.#.|..#',
    '#': '#.#|###|#.#|###|#.#', '%': '#.#|..#|.#.|#..|#.#', '(': '.#|#.|#.|#.|.#', ')': '#.|.#|.#|.#|#.',
    '&': '.#.|#.#|.#.|#.#|.##', '_': '...|...|...|...|###',
}


def _tglyph(ch):
    rows = _TINY.get(ch.upper(), _TINY[' ']).split('|')
    return np.array([[k == '#' for k in r] for r in rows], dtype=bool)


def tiny_mask(text, spacing=1):
    gl = [_tglyph(ch) for ch in text] or [np.zeros((5, 1), bool)]
    w = sum(g.shape[1] for g in gl) + spacing * (len(gl) - 1)
    out = np.zeros((5, max(1, w)), dtype=bool)
    x = 0
    for g in gl:
        out[:, x:x + g.shape[1]] |= g
        x += g.shape[1] + spacing
    return out


def text_px(text, font='tiny', spacing=1):
    return tiny_mask(text, spacing) if font == 'tiny' else pixfont.text_mask(text, spacing)


def ptw(text, font='tiny', s=1, spacing=1):
    return text_px(text, font, spacing).shape[1] * s


def _ink(c, m, x, y, s, sy):
    md = c.mask()
    for r, q in zip(*np.nonzero(m)):
        md.rect(x + q * s, y + r * sy, x + (q + 1) * s, y + (r + 1) * sy)
    return md.arr()


def ptext(c, text, x, y, colour, s=1, sy=None, font='tiny', align='left', spacing=1,
          shadow=None, sd=(1, 1), outline=None, a=1.0, bold=False):
    """Crisp pixel text: each font cell is s x sy final pixels. x is the left edge (or centre/right).
    bold: every column doubled (one pixel wider per stroke)."""
    sy = s if sy is None else sy
    m = text_px(text, font, spacing)
    if bold:
        m = np.pad(m, ((0, 0), (0, 1))) | np.pad(m, ((0, 0), (1, 0)))
    tw = m.shape[1] * s
    if align == 'center':
        x = int(math.floor(x - tw / 2 + 0.5))
    elif align == 'right':
        x = int(x - tw)
    base = _ink(c, m, x, y, s, sy)
    k = c.ss
    if outline is not None:
        o = base.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o = np.maximum(o, shift_mask(base, dx * k, dy * k))
        c.over(outline, o * a)
    if shadow is not None:
        c.over(shadow, shift_mask(base, int(sd[0] * k), int(sd[1] * k)) * a)
    c.over(colour, base * a)
    return base


def hand_text(c, text, x, y, colour, rng, s=1, font='tiny', align='left'):
    """Pixel text with each letter bobbing up or down a pixel: hand lettering."""
    if align == 'center':
        x = int(math.floor(x - ptw(text, font, s) / 2 + 0.5))
    md = c.mask()
    cx = x
    for ch in text:
        g = text_px(ch, font)
        dy = int(rng.integers(0, 2))
        for r, q in zip(*np.nonzero(g)):
            md.rect(cx + q * s, y + (r + dy) * s, cx + (q + 1) * s, y + (r + 1 + dy) * s)
        cx += (g.shape[1] + 1) * s
    m = md.arr()
    c.over(colour, m)
    return m


def grad_text(c, text, x, y, cw, chh, stops, width=1.0, italic=0.0, align='left', outline=None, ow=1.0,
              shadow=None, sd=(1.5, 1.5), spacing=1):
    """Smooth stroke text filled with a multi-stop vertical ramp (chrome, sunsets)."""
    tw, th = text_size(text, cw, chh, spacing, italic)
    if align == 'center':
        x = x - tw / 2
    m = stroke_text(c, text, x, y, cw, chh, width, italic, spacing)
    mo = stroke_text(c, text, x, y, cw, chh, width + 2 * ow / min(cw, chh), italic, spacing) if outline or shadow else m
    s = c.ss
    if shadow is not None:
        c.over(shadow, shift_mask(mo, int(sd[0] * s), int(sd[1] * s)))
    if outline is not None:
        c.over(outline, mo)
    t = np.clip((np.arange(c.H) / s - y) / th, 0, 1)[:, None] * np.ones((1, c.W))
    c.over(ramp(t, stops), m)
    return m


def bitmap(c, rows, x, y, colours, s=1):
    """Tiny pixel-art bitmap: rows of characters, colours maps a character to a colour."""
    for ch, colr in colours.items():
        m = np.array([[k == ch for k in r] for r in rows], dtype=bool)
        if m.any():
            c.over(colr, _ink(c, m, x, y, s, s))


def wall_seam(rgb):
    """Blend the left and right two columns so a wall wraps cleanly (for array-drawn walls)."""
    out = rgb.copy()
    out[:, 0] = (rgb[:, 0] * 2 + rgb[:, -1]) / 3
    out[:, -1] = (rgb[:, -1] * 2 + rgb[:, 0]) / 3
    return out


CANDY = [(232, 40, 52), (252, 204, 40), (56, 120, 232), (64, 190, 76), (250, 132, 30), (244, 240, 236), (196, 70, 200)]


# =====================================================================================
# SUGAR RUSH candy shop 22280-22289
# =====================================================================================

@tex(22280, 'sign_sugar_rush', kind='sign')
def sign_sugar_rush():
    """SUGAR RUSH, sun-faded: rounded raspberry letters (bleached to a dusty pink, the paint flaking) and CANDY *
    SWEETS * TREATS in faded mint on a weathered dusty-rose panel, a small faded swirl lollipop; the paint chipped
    to the grey primer, rust run from the screws, grime along the bottom."""
    w, h = 256, 64
    rng = R(280)
    c = Canvas(w, h)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    bleach = np.clip(0.35 + 0.4 * fbm(c.W, c.H, 5, 3, rng) + 0.25 * np.clip(1 - Y / 40, 0, 1), 0, 1)
    paint = mix(np.ones((c.H, c.W, 3)) * col((178, 124, 138)), np.ones((c.H, c.W, 3)) * col((214, 190, 184)), bleach)
    c.put_rgb(shade(paint, (0.9 + 0.14 * fbm(c.W, c.H, 40, 3, rng, cy=8))[..., None]))
    # a faded painted keyline inset from the edge, in a lighter pastel
    key = np.clip(c.mask().rect(4, 4, w - 4, h - 4).arr() - c.mask().rect(5.2, 5.2, w - 5.2, h - 5.2).arr(), 0, 1)
    c.over((226, 214, 200), key * 0.7)
    # the small lollipop, printed and faded: a soft shaded disc, a pale swirl, the stick
    cx, cy, rr = 28, 27, 13
    _soft(c, c.mask().rect(cx - 1.4, cy + 8, cx + 1.4, 56).arr(), (222, 214, 200), rng, r=4, light=0.4, tex=0.1)
    disc = c.mask().circle(cx, cy, rr).arr()
    _soft(c, disc, (200, 110, 140), rng, r=24, k=6, light=0.5, tex=0.12, hi=(226, 168, 180))
    sw = c.mask()
    for arm in (0, math.pi):
        sw.line([(cx + rr * t * math.cos(arm + t * 3 * math.pi), cy + rr * t * math.sin(arm + t * 3 * math.pi))
                 for t in np.linspace(0, 1, 90)], 2.6)
    c.over((232, 214, 206), blur(sw.arr(), 2) * disc * 0.75)
    c.over((250, 244, 236), blur(c.mask().ellipse(cx - 9, cy - 10, cx - 3, cy - 6).arr(), 4) * 0.45)
    # the name: rounded letters, a soft faded shadow, a lighter gloss band, the paint flaking
    tx = 150 - text_size('SUGAR RUSH', 3.0, 5.0)[0] / 2
    m = stroke_text(c, 'SUGAR RUSH', tx, 6, 3.0, 5.0, 1.55)
    flake = 1 - 0.8 * (fbm(c.W, c.H, 90, 2, rng) > 0.64) * (fbm(c.W, c.H, 10, 2, rng) > 0.42)
    c.over((150, 108, 116), blur(shift_mask(m, 2 * c.ss, 2 * c.ss), 4) * 0.5)
    t = np.clip((Y - 6) / 35, 0, 1)
    c.over(ramp(t, [(0, (214, 132, 156)), (0.5, (190, 98, 126)), (1, (170, 82, 110))]), m * flake)
    c.over((236, 196, 206), m * flake * blur(c.mask().rect(0, 10, w, 15).arr(), 6) * 0.5)
    ptext(c, 'CANDY * SWEETS * TREATS', 150, 48, (108, 156, 146), font='big', align='center', a=0.85)
    # chipped paint down to the grey primer, rust from the screws, water streaks, grime at the foot
    chips = (fbm(c.W, c.H, 26, 3, rng) > 0.68).astype(float) * stretch(fbm(c.W, c.H, 6, 2, rng), 0.45, 0.7)
    c.over((150, 148, 140), blur(chips, 1))
    c.over((236, 228, 216), np.clip(dilate(chips > 0.5, 2).astype(float) - (chips > 0.5), 0, 1) * 0.4)
    rust = np.zeros((c.H, c.W))
    for (sx, sy) in ((8, 8), (248, 8), (8, 56), (248, 56), (128, 8)):
        circ(c, (110, 100, 92), sx, sy, 1.1)
        rust += np.exp(-((X - sx) / 1.1) ** 2) * np.clip(1 - (Y - sy) / 22, 0, 1) * (Y > sy)
    c.over((140, 84, 56), np.clip(rust, 0, 1) * (0.5 + 0.5 * fbm(c.W, c.H, 8, 2, rng, cy=20)) * 0.55)
    c.mul(1 - 0.18 * stretch(fbm(c.W, c.H, 30, 3, rng, cy=2), 0.5, 0.9))
    c.mul(1 - 0.3 * np.clip((Y - 48) / 16, 0, 1) * stretch(fbm(c.W, c.H, 12, 3, rng), 0.3, 0.8))
    _frame(c, w, h, (112, 104, 100), 2)
    _dirt(c, rng, 0.6, 0.88, 0.22)
    return c.result()


def _jar(c, rng, x0, x1, ytop, ybot, kind, lid=(200, 40, 40)):
    """A glass candy jar standing on a shelf at ybot (final pixels)."""
    body = rr_mask(c, x0, ytop + 5, x1, ybot, 2)
    c.over((64, 70, 84), dilate(body, c.ss) if kind != 'pops' else body)
    c.over((150, 168, 180), body)
    inner = rr_mask(c, x0 + 1, ytop + 7, x1 - 1, ybot - 1, 1.5)
    if kind in ('balls', 'beans'):
        groups = {i: c.mask() for i in range(len(CANDY))}
        yy = ybot - 2.2
        row = 0
        while yy > ytop + 6:
            xx = x0 + 1.5 + (row % 2) * 1.3
            while xx < x1 - 1:
                g = groups[int(rng.integers(0, len(CANDY)))]
                if kind == 'balls':
                    g.circle(xx, yy, 1.35)
                else:
                    g.ellipse(xx - 1.3, yy - 0.8, xx + 1.3, yy + 0.8)
                xx += 2.6
            yy -= 2.3 if kind == 'balls' else 1.7
            row += 1
        c.over((90, 60, 70), inner)
        for i, g in groups.items():
            c.over(CANDY[i], g.arr() * inner)
    elif kind == 'sticks':
        c.over((236, 228, 220), inner)
        Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
        stripe = (((X + Y * 0.7) // 1.5) % 2 == 0)
        c.over((220, 40, 60), stripe * inner)
    if kind == 'pops':
        c.over((120, 90, 100), inner * 0.5)
        for i, px in enumerate(np.linspace(x0 + 2.5, x1 - 2.5, 3)):
            top = ytop + (1 if i == 1 else 3)
            rect(c, (236, 230, 220), px - 0.5, top + 2, px + 0.5, ybot - 2)
            circ(c, (60, 20, 40), px, top + 0.5, 3.0)
            circ(c, CANDY[[0, 2, 4][i]], px, top + 0.5, 2.5)
            line(c, (250, 250, 250), [(px - 1.5, top - 0.5), (px + 1.5, top + 1.5)], 0.8)
    else:
        rect(c, (64, 70, 84), x0 + 1.5, ytop - 0.5, x1 - 1.5, ytop + 5)
        rect(c, lid, x0 + 2, ytop, x1 - 2, ytop + 3)
        rect(c, tuple(min(255, v + 60) for v in lid), x0 + 2, ytop, x1 - 2, ytop + 1)
        rect(c, (150, 168, 180), x0 + 3, ytop + 3, x1 - 3, ytop + 5)
    c.over((255, 255, 255), c.mask().rect(x0 + 1, ytop + 7, x0 + 2, ybot - 2).arr() * 0.75)
    c.over((210, 236, 246), body * 0.12)


def _bin(c, rng, x0, x1, ytop, ybot, colours, label, wrapped=False):
    """Open candy bin with a sloped acrylic front and a label card."""
    rect(c, (60, 24, 44), x0, ytop, x1, ybot)
    heap = c.mask().ellipse(x0 + 1, ytop + 1, x1 - 1, ytop + 9).rect(x0 + 1, ytop + 5, x1 - 1, ybot).arr()
    groups = [c.mask() for _ in colours]
    for i in range(130 if not wrapped else 50):
        px, py = rng.uniform(x0 + 1, x1 - 1), rng.uniform(ytop + 1, ybot)
        g = groups[int(rng.integers(0, len(colours)))]
        if wrapped:
            g.ellipse(px - 1.4, py - 1, px + 1.4, py + 1).poly([(px - 1.2, py), (px - 2.6, py - 1.2), (px - 2.6, py + 1.2)])
            g.poly([(px + 1.2, py), (px + 2.6, py - 1.2), (px + 2.6, py + 1.2)])
        else:
            g.circle(px, py, 1.0)
    c.over((40, 14, 30), heap)
    for colr, g in zip(colours, groups):
        c.over(colr, g.arr() * heap)
    front = c.mask().poly([(x0, ytop + 7), (x1, ytop + 7), (x1, ybot), (x0, ybot)]).arr()
    c.over((200, 230, 240), front * 0.18)
    rect(c, (230, 240, 246), x0, ytop + 7, x1, ytop + 8, 0.7)
    lw = ptw(label) + 4
    lx = int((x0 + x1) / 2 - lw / 2)
    rect(c, (40, 20, 30), lx - 0.5, ybot - 9.5, lx + lw + 0.5, ybot - 1.5)
    rect(c, (250, 246, 236), lx, ybot - 9, lx + lw, ybot - 2)
    ptext(c, label, lx + 2, ybot - 8, (200, 30, 60))
    rect(c, (90, 40, 60), x0, ytop, x0 + 1, ybot)
    rect(c, (90, 40, 60), x1 - 1, ytop, x1, ybot)


def _shelf_plank(c, y, w, top=(240, 222, 230), edge=(200, 150, 176)):
    rect(c, (40, 14, 30), 0, y + 3, w, y + 4, 0.6)
    rect(c, edge, 0, y, w, y + 3)
    rect(c, top, 0, y, w, y + 1)


@tex(22281, 'candy_wall')
def candy_wall():
    """SUGAR RUSH upper wall, seamless: faded wallpaper in dusty-rose and cream vertical stripes with a thin pinstripe,
    tide-marked water stains, and a corner of the paper peeled back to the plaster."""
    w = h = 64
    rng = R(281)
    c = Canvas(w, h)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    ph = (X % 16) / 16
    rose, cream = col((170, 128, 128)), col((204, 188, 166))
    t = np.clip(np.abs(ph - 0.5) * 8 - 1.2, 0, 1)
    paper = mix(np.ones((c.H, c.W, 3)) * rose, np.ones((c.H, c.W, 3)) * cream, t)
    paper = shade(paper, (0.92 + 0.12 * fbm(c.W, c.H, 16, 3, rng))[..., None])
    c.put_rgb(paper)
    pin = np.clip(1 - np.abs(((X + 8) % 16) - 8) * 2.5, 0, 1)
    c.over((214, 190, 160), np.clip(1 - np.abs(((X + 4) % 8) - 4) * 3, 0, 1) * 0.35)
    c.over((150, 100, 104), pin * 0.25)
    # sun fade and grime, tileable
    c.mul(1 + 0.08 * (fbm(c.W, c.H, 4, 3, rng) - 0.5))
    # water stains: pale blooms with darker tide lines at their edges
    st = fbm(c.W, c.H, 3, 4, rng)
    bloom = stretch(st, 0.55, 0.7)
    c.over((176, 150, 116), bloom * 0.35)
    tide = np.clip(1 - np.abs(st - 0.56) * 40, 0, 1) + 0.7 * np.clip(1 - np.abs(st - 0.64) * 50, 0, 1)
    c.over((128, 100, 76), np.clip(tide, 0, 1) * 0.4)
    # the strip's edge at the seam peeling back near the top: plaster showing, the pale curl, a soft shadow (wrapped)
    for dx in (0, 64):
        hole = c.mask().poly([(dx - 0.2, 6), (dx + 4.5, 7), (dx + 6, 14), (dx + 3, 21), (dx - 0.2, 22)]).arr()
        c.over(ramp(fbm(c.W, c.H, 20, 3, rng), [(0, (160, 154, 140)), (1, (196, 190, 176))]), hole)
        flap = c.mask().poly([(dx + 3, 21), (dx + 6, 14), (dx + 9, 18), (dx + 6.5, 24)]).arr()
        c.over((60, 50, 44), blur(shift_mask(flap, 4, 4), 4) * 0.35)
        c.over((222, 214, 196), flap)
        c.over((190, 180, 160), flap * c.mask().poly([(dx + 6.5, 24), (dx + 9, 18), (dx + 8, 17), (dx + 5.5, 22)]).arr() * 0.7)
    # the strip seam at the tile edge, very slightly lifted
    c.over((214, 200, 180), c.mask().rect(0, 0, 0.6, h).arr() * 0.5)
    c.over((110, 90, 80), c.mask().rect(0.6, 0, 1.2, h).arr() * 0.2)
    _dirt(c, rng, 0.6, 0.88, 0.18, 4)
    return c.result()


def _gumball(full):
    w, h = 32, 64
    rng = R(282)
    c = Canvas(w, h)
    red, dark, hi = (206, 30, 38), (118, 12, 22), (250, 112, 100)
    ell(c, dark, 6, 57, 26, 63)
    ell(c, red, 7, 56, 25, 61)
    ell(c, hi, 10, 56.5, 17, 58.5, 0.6)
    rect(c, dark, 14, 44, 18, 58)
    rect(c, hi, 14.8, 44, 15.8, 57, 0.8)
    poly(c, red, [(9, 30), (23, 30), (25.5, 46), (6.5, 46)])
    poly(c, dark, [(20.5, 30), (23, 30), (25.5, 46), (22.5, 46)], 0.7)
    poly(c, hi, [(9, 30), (10.5, 30), (8.5, 46), (6.5, 46)], 0.7)
    rect(c, (110, 110, 118), 10.5, 32.5, 21.5, 42.5)
    rect(c, (196, 196, 204), 11, 33, 21, 42)
    circ(c, (120, 120, 128), 16, 37, 3.2)
    circ(c, (232, 232, 238), 16, 37, 2.6)
    rect(c, (90, 90, 98), 15.2, 34.4, 16.8, 39.6)
    rect(c, (40, 20, 22), 12.5, 42.5, 19.5, 45.5)
    rect(c, (200, 200, 206), 12.5, 42.5, 19.5, 43.5)
    rect(c, dark, 9, 27.5, 23, 31)
    rect(c, hi, 9, 27.5, 23, 28.3, 0.6)
    gx, gy, gr = 16, 16.5, 12
    gm = c.mask().circle(gx, gy, gr).arr()
    if full:
        c.over((60, 40, 50), gm)
        cols = [(232, 40, 52), (252, 210, 40), (56, 120, 232), (64, 190, 76), (250, 250, 246)]
        groups = [c.mask() for _ in cols]
        hl = c.mask()
        for row in range(8):
            for q in range(-1, 8):
                bx, by = 3 + q * 4 + (row % 2) * 2, 25 - row * 3
                if (bx + 2 - gx) ** 2 + (by + 1.5 - gy) ** 2 < (gr - 1.0) ** 2:
                    groups[(q * 3 + row * 2 + int(rng.integers(0, 2))) % len(cols)].rect(bx, by + 1, bx + 4, by + 3).rect(bx + 1, by, bx + 3, by + 4)
                    hl.rect(bx + 1, by + 1, bx + 2, by + 2)
        for colr, g in zip(cols, groups):
            c.over(colr, g.arr() * gm)
        c.over((255, 255, 255), hl.arr() * gm * 0.6)
    else:
        t = c.mask().circle(gx + 3, gy + 3, gr).arr()
        c.over((150, 172, 182), gm)
        c.over((118, 138, 150), gm * (1 - t))
        c.over((120, 90, 90), c.mask().ellipse(gx - 7, gy + 8, gx + 7, gy + 12).arr() * gm * 0.5)
    c.over((70, 76, 90), np.clip(c.mask().circle(gx, gy, gr + 1).arr() - gm, 0, 1))
    arc = np.clip(c.mask().circle(gx, gy, gr - 1.5).arr() - c.mask().circle(gx + 1.3, gy + 1.3, gr - 1.5).arr(), 0, 1)
    c.over((255, 255, 255), arc * c.mask().rect(0, 0, 32, gy).arr() * 0.85)
    ell(c, (255, 255, 255), gx - 7, gy - 7, gx - 3.5, gy - 4, 0.9)
    ell(c, dark, 9.5, 3.5, 22.5, 9.5)
    ell(c, red, 10, 3.5, 22, 8.5)
    rect(c, dark, 9.5, 6.5, 22.5, 9.5)
    rect(c, red, 10, 6.5, 22, 8.6)
    ell(c, hi, 12, 4.2, 16, 6, 0.8)
    circ(c, dark, 16, 2.6, 1.3)
    if not full:
        note = c.mask().poly([(1.5, 16.5), (30.5, 15.5), (30.5, 31), (2, 31.5)]).arr()
        c.over(ramp(fbm(32, 64, 4, 3, rng), [(0, (214, 210, 176)), (1, (246, 242, 214))]), note)
        hand_text(c, 'ALL OUT', 16, 17, (26, 36, 120), R(5), align='center')
        hand_text(c, 'OF GUM!', 16, 24, (26, 36, 120), R(7), align='center')
        rect(c, (232, 226, 160), 1, 14.5, 6, 17.5, 0.85)
        rect(c, (232, 226, 160), 26, 13.5, 31, 16.5, 0.85)
    img = c.result()
    return px_outline(hard_alpha(img), (44, 8, 14))


NCOL[22282] = 24


@tex(22282, 'gumball_machine', kind='sprite')
def gumball_machine():
    """Red gumball machine on its stand, the globe full of gumballs."""
    return _gumball(True)


@tex(22283, 'gumball_empty', kind='sprite')
def gumball_empty():
    """The same machine, empty, with a note taped on: ALL OUT OF GUM! (Duke's line)."""
    return _gumball(False)


@tex(22284, 'candy_floor')
def candy_floor():
    """Pink and white checker vinyl (8 px = 128 units tiles), scuffed and sticky."""
    w = h = 64
    rng = R(284)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 3, rng) * 0.7 + fbm(w, h, 16, 2, rng) * 0.3
    pink = ramp(n, [(0, (196, 104, 146)), (1, (230, 140, 178))])
    white = ramp(n, [(0, (204, 196, 188)), (1, (238, 232, 224))])
    rgb = np.where((((x // 8) + (y // 8)) % 2 == 0)[..., None], pink, white)
    tone = rng.uniform(0.94, 1.04, (8, 8))
    rgb *= tone[y // 8, x // 8][..., None]
    rgb[(x % 8 == 0) | (y % 8 == 0)] *= 0.8
    grime = stretch(fbm(w, h, 3, 4, rng), 0.5, 0.8)
    rgb = mix(rgb, rgb * col((0.66, 0.58, 0.5)), grime * 0.75)
    stain = stretch(fbm(w, h, 2, 3, rng), 0.66, 0.78)
    rgb = mix(rgb, col((130, 60, 50)), stain * 0.5)
    for i in range(7):
        sx, sy = rng.integers(0, 64, 2)
        ang = rng.uniform(0, math.pi)
        for k in range(int(rng.integers(3, 7))):
            rgb[int(sy + k * math.sin(ang)) % 64, int(sx + k * math.cos(ang)) % 64] *= 0.55
    sp = speckle(w, h, 0.015, rng)
    rgb[sp] *= 0.7
    return to_u8(rgb)


@tex(22285, 'stay_puffy', kind='sprite')
def stay_puffy():
    """Cardboard store standee: a chubby marshmallow mascot in a sailor cap, STAY PUFFY MARSHMALLOWS."""
    w, h = 64, 128
    rng = R(285)
    c = Canvas(w, h)
    wh, sh, ol = (248, 246, 238), (196, 200, 216), (70, 70, 90)
    # base panel with the brand
    rect(c, (200, 40, 40), 1, 97, 63, 127)
    rect(c, (40, 84, 196), 1, 100, 63, 127)
    rect(c, (252, 208, 60), 1, 116, 63, 117)
    ptext(c, 'STAY PUFFY', 32, 101, (255, 255, 255), s=1, sy=2, font='big', align='center', shadow=(16, 30, 90))
    ptext(c, 'MARSHMALLOWS', 32, 119, (252, 214, 70), align='center')
    m = c.mask()
    E = lambda x0, y0, x1, y1: c.mask().ellipse(x0, y0, x1, y1).arr()
    C = lambda x, y, r: c.mask().circle(x, y, r).arr()
    # waving arm (behind), legs, belly, other arm, head
    for p in (C(58, 23, 4.5), C(57, 30, 5), C(55, 38, 5.5), C(50, 46, 6)):
        puff(c, p, wh, sh, ol)
    for p in (E(17, 80, 31, 98), E(33, 80, 47, 98)):
        puff(c, p, wh, sh, ol)
    puff(c, E(12, 38, 52, 86), wh, sh, ol, 3)
    for p in (C(14, 48, 6), C(10, 56, 5.5), C(9, 64, 5), C(9, 71, 4.2)):
        puff(c, p, wh, sh, ol)
    puff(c, E(18, 13, 46, 41), wh, sh, ol, 2.5)
    # face
    for ex in (26.5, 37.5):
        ell(c, (24, 24, 30), ex - 2, 22, ex + 2, 28)
        rect(c, (255, 255, 255), ex - 1, 23, ex, 24.5)
    line(c, (60, 30, 40), [(26.5, 32), (29.5, 34.2), (32, 34.8), (34.5, 34.2), (37.5, 32)], 1.0)
    ell(c, (250, 150, 160), 20.5, 28.5, 25, 31.5, 0.7)
    ell(c, (250, 150, 160), 39, 28.5, 43.5, 31.5, 0.7)
    # sailor collar and red neckerchief
    poly(c, (40, 76, 180), [(19, 38.5), (45, 38.5), (42, 46), (32, 44), (22, 46)])
    poly(c, (210, 36, 40), [(28.5, 40), (35.5, 40), (32, 50)])
    poly(c, (150, 20, 30), [(31, 43), (33, 43), (32, 50)])
    # sailor cap
    puff(c, E(22, 4, 42, 16), wh, sh, ol, 1.5)
    rect(c, ol, 19.5, 12.5, 44.5, 17.5)
    rect(c, wh, 20, 13, 44, 17)
    rect(c, (40, 76, 180), 20.5, 13.5, 43.5, 15.5)
    # cardboard edge, crease and grime
    img = c.result()
    img = px_outline(hard_alpha(img), (236, 232, 220))
    c2 = Canvas(w, h)
    c2.rgb = np.repeat(np.repeat(img[..., :3].astype(float), 4, 0), 4, 1)
    c2.a = np.repeat(np.repeat(img[..., 3] / 255.0, 4, 0), 4, 1)
    c2.over((255, 255, 255), c2.mask().line([(0, 70), (64, 62)], 0.7).arr() * (c2.a > 0.5) * 0.35)
    _dirt(c2, rng, 0.56, 0.86, 0.35, 4)
    return px_outline(hard_alpha(c2.result()), (64, 46, 30))


@tex(22286, 'candy_counter')
def candy_counter():
    """Candy counter front: pink top, glass case of sweets, pink/white striped front, kick plate."""
    w = h = 64
    rng = R(286)
    c = Canvas(w, h, bg=(70, 26, 54))
    # glass case interior: two shelves of sweets per 32 px bay
    rect(c, (96, 40, 74), 0, 4, 64, 30)
    for bx in (0, 32):
        rect(c, (220, 210, 214), bx, 16, bx + 32, 17)
        for k in range(5):
            px = bx + 4 + k * 6
            colr = CANDY[int(rng.integers(0, len(CANDY)))]
            poly(c, colr, [(px - 1, 13), (px - 3, 11), (px - 3, 15)])
            poly(c, colr, [(px + 1, 13), (px + 3, 11), (px + 3, 15)])
            ell(c, colr, px - 1.8, 11.5, px + 1.8, 14.8)
            rect(c, (255, 255, 255), px - 1, 12, px, 13, 0.7)
        for k in range(3):
            px = bx + 3 + k * 9
            rect(c, (100, 56, 30), px, 22, px + 7, 29)
            rect(c, CANDY[[0, 2, 3, 4][(k + bx // 32) % 4]], px, 24, px + 7, 27)
            rect(c, (250, 246, 236), px + 2, 25, px + 5, 26)
        for k, px in enumerate((bx + 8, bx + 24)):
            rect(c, (236, 230, 220), px - 0.4, 19, px + 0.6, 22)
            circ(c, CANDY[(k * 3 + bx // 16) % len(CANDY)], px, 19, 2.2)
            line(c, (255, 255, 255), [(px - 1.2, 18.2), (px + 1.2, 19.8)], 0.6)
        rect(c, (200, 236, 250), bx, 4, bx + 32, 30, 0.08)
        poly(c, (230, 244, 250), [(bx + 6, 4), (bx + 10, 4), (bx + 2, 30), (bx - 2, 30)], 0.22)
        poly(c, (230, 244, 250), [(bx + 14, 4), (bx + 16, 4), (bx + 8, 30), (bx + 6, 30)], 0.16)
        rect(c, (200, 200, 208), bx, 4, bx + 1, 30)
        rect(c, (130, 130, 140), bx + 31, 4, bx + 32, 30)
    # countertop, trim, stripes, kick plate
    rect(c, (236, 120, 170), 0, 0, 64, 4)
    rect(c, (255, 190, 220), 0, 0, 64, 1)
    rect(c, (150, 50, 100), 0, 3, 64, 4)
    rect(c, (176, 176, 184), 0, 30, 64, 34)
    rect(c, (230, 230, 236), 0, 30, 64, 31)
    rect(c, (110, 110, 118), 0, 33, 64, 34)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    st = np.where(((X // 4) % 2 == 0)[..., None], col((236, 96, 156)), col((246, 236, 238)))
    st = st * (0.92 + 0.12 * np.sin((X % 4) / 4 * math.pi))[..., None]
    c.over(st, c.mask().rect(0, 34, 64, 59).arr())
    rect(c, (60, 20, 40), 0, 59, 64, 64)
    rect(c, (110, 40, 76), 0, 59, 64, 60)
    _dirt(c, rng, 0.56, 0.86, 0.4, 4)
    return c.result()


# =====================================================================================
# BYTE SHACK 90s tech shop 22290-22299
# =====================================================================================

CHROME = [(0, (255, 255, 255)), (0.38, (140, 226, 255)), (0.5, (24, 40, 110)), (0.56, (130, 40, 150)),
          (0.8, (255, 120, 230)), (1, (255, 226, 250))]


@tex(22290, 'sign_byte_shack', kind='sign')
def sign_byte_shack():
    """BYTE SHACK: chrome italic letters over a magenta perspective grid, with a floppy disk."""
    w, h = 256, 64
    rng = R(290)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (8, 6, 34)), (0.6, (40, 10, 70)), (1, (20, 4, 40))]))
    c.over((255, 60, 200), np.exp(-((np.arange(c.H)[:, None] / c.ss - 40) ** 2) / 10.0) * np.ones((1, c.W)) * 0.6)
    md = c.mask()
    for k in range(1, 8):
        yy = 40 + (k ** 1.65) * 0.9
        if yy < 64:
            md.line([(0, yy), (256, yy)], 0.7)
    for i in range(-14, 15):
        md.line([(128 + i * 9, 40), (128 + i * 46, 64)], 0.7)
    md.line([(0, 40), (256, 40)], 1.0)
    gm = md.arr() * c.mask().rect(0, 40, 256, 64).arr()
    glow(c, gm, (255, 40, 200), 6, 0.6)
    c.over((255, 90, 220), gm)
    for i in range(30):
        circ(c, (220, 230, 255), rng.uniform(4, 252), rng.uniform(4, 34), 0.5, rng.uniform(0.4, 1))
    # floppy disk
    fx, fy = 14, 10
    rect(c, (10, 8, 20), fx + 1.5, fy + 1.5, fx + 33.5, fy + 33.5)
    rect(c, (40, 60, 150), fx, fy, fx + 32, fy + 32)
    rect(c, (70, 100, 200), fx, fy, fx + 32, fy + 1.5)
    rect(c, (200, 204, 212), fx + 9, fy, fx + 25, fy + 11)
    rect(c, (110, 114, 124), fx + 18, fy + 2, fx + 22, fy + 9)
    rect(c, (246, 244, 236), fx + 5, fy + 15, fx + 27, fy + 32)
    for k in range(3):
        rect(c, (150, 150, 170), fx + 7, fy + 19 + k * 4, fx + 25, fy + 20 + k * 4)
    ptext(c, 'DUKE', fx + 16, fy + 25, (230, 40, 130), align='center')
    rect(c, (20, 20, 40), fx + 2, fy + 28, fx + 4, fy + 30)
    grad_text(c, 'BYTE SHACK', 150, 6, 2.95, 4.5, CHROME, width=1.3, italic=0.16, align='center',
              outline=(10, 6, 30), ow=1.6, shadow=(0, 200, 230), sd=(2.2, 2.2))
    ptext(c, 'COMPUTERS - VIDEO - GAMES', 150, 50, (90, 240, 255), font='big', align='center', shadow=(10, 4, 30))
    _frame(c, w, h, (60, 60, 80), 3)
    c.over((0, 230, 255), c.mask().rect(3, 3, 253, 4).arr() * 0.8)
    _dirt(c, rng, 0.6, 0.88, 0.35)
    return c.result()


def _screen(kind, w, h, rng):
    y, x = yy_xx(w, h)
    if kind == 'bars':
        cols = np.array([(200, 200, 200), (206, 206, 30), (30, 206, 206), (30, 200, 30), (200, 30, 200),
                         (206, 30, 30), (30, 30, 210)], float)
        rgb = cols[np.clip(x * 7 // w, 0, 6)]
        low = y >= int(h * 0.72)
        rgb[low] = np.array([(30, 30, 210), (16, 16, 16), (200, 30, 200), (16, 16, 16), (30, 206, 206),
                             (16, 16, 16), (200, 200, 200)], float)[np.clip(x * 7 // w, 0, 6)][low]
    elif kind == 'static':
        v = rng.integers(20, 236, (h, w)).astype(float)
        rgb = np.repeat(v[..., None], 3, 2)
        tear = rng.integers(0, h, 2)
        rgb[tear] *= 1.3
    elif kind == 'blue':
        rgb = np.ones((h, w, 3)) * col((24, 44, 200))
    elif kind == 'duke':
        rgb = ramp(y / max(1, h - 1), [(0, (40, 8, 10)), (1, (8, 4, 16))])
    elif kind == 'desk':
        rgb = np.ones((h, w, 3)) * col((0, 130, 132))
        rgb[-2:] = col((190, 190, 190))
    else:  # off / dos
        rgb = ramp(y / max(1, h - 1) * 0.6 + x / max(1, w - 1) * 0.4, [(0, (54, 64, 60)), (1, (20, 26, 26))])
    rgb[y % 2 == 1] *= 0.8
    edge = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    rgb *= np.where(edge == 0, 0.75, 1.0)[..., None]
    return rgb


TV_CASES = {'wood': ((124, 78, 40), (70, 42, 22)), 'black': ((48, 46, 50), (20, 18, 22)),
            'silver': ((166, 168, 176), (96, 98, 106)), 'beige': ((198, 186, 156), (130, 120, 98))}


def _tv(c, rng, x0, y0, x1, y1, screen, case):
    body, dark = TV_CASES[case]
    rrect(c, dark, x0, y0, x1, y1, 2.5)
    rrect(c, body, x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 1, 2)
    rect(c, tuple(min(255, v + 40) for v in body), x0 + 2, y0 + 0.5, x1 - 2, y0 + 1.3, 0.7)
    if x1 - x0 >= 28:
        sx0, sy0, sx1, sy1 = x0 + 2, y0 + 2, x1 - 8, y1 - 3
        for k, ky in enumerate((sy0 + 2.5, sy0 + 7.5)):
            circ(c, dark, x1 - 4.5, ky, 2.0)
            circ(c, (200, 196, 186), x1 - 4.5, ky, 1.2)
        for gy in range(int(sy0 + 11), int(sy1), 2):
            rect(c, dark, x1 - 7, gy, x1 - 2, gy + 1)
    else:
        sx0, sy0, sx1, sy1 = x0 + 2, y0 + 2, x1 - 2, y1 - 5
        circ(c, (200, 196, 186), x1 - 4, y1 - 3, 1.2)
        circ(c, (200, 196, 186), x1 - 7.5, y1 - 3, 1.2)
        for gx in range(int(x0 + 3), int(x0 + (x1 - x0) * 0.45), 2):
            rect(c, dark, gx, y1 - 4, gx + 1, y1 - 2)
    sx0, sy0, sx1, sy1 = int(sx0), int(sy0), int(sx1), int(sy1)
    rrect(c, (14, 14, 16), sx0 - 1, sy0 - 1, sx1 + 1, sy1 + 1, 2)
    sw, shh = sx1 - sx0, sy1 - sy0
    sub(c, _screen(screen, sw, shh, rng), sx0, sy0, rr_mask(c, sx0, sy0, sx1, sy1, 2))
    if screen == 'duke':
        ty = sy0 + (shh - 17) // 2
        ptext(c, 'DUKE', sx0 + sw / 2, ty, (255, 220, 40), font='big', align='center', shadow=(200, 30, 20))
        bx = int(sx0 + sw / 2 - 7.5)
        rect(c, (220, 30, 30), bx, ty + 9, bx + 15, ty + 17)
        ptext(c, 'TV', sx0 + sw / 2, ty + 10, (255, 255, 255), align='center', s=1, sy=1)
        ptext(c, 'TV', sx0 + sw / 2 + 0.0, ty + 10, (255, 255, 255), align='center')
    elif screen == 'blue':
        ptext(c, 'CH 3', sx0 + 2, sy0 + 2, (240, 240, 255))
    elif screen == 'desk':
        rect(c, (190, 190, 190), sx0 + 2, sy0 + 2, sx0 + 10, sy0 + 8)
        rect(c, (10, 20, 140), sx0 + 2, sy0 + 2, sx0 + 10, sy0 + 3)
        rect(c, (190, 190, 190), sx0 + 6, sy0 + 5, sx0 + 14, sy0 + 10)
        rect(c, (10, 20, 140), sx0 + 6, sy0 + 5, sx0 + 14, sy0 + 6)
    elif screen == 'dos':
        ptext(c, 'C:\\>', sx0 + 1, sy0 + 1, (190, 190, 190))
        rect(c, (190, 190, 190), sx0 + 1, sy0 + 7, sx0 + 4, sy0 + 8)
    if screen in ('bars', 'static', 'blue', 'duke', 'desk'):
        glow(c, rr_mask(c, sx0, sy0, sx1, sy1, 2), (200, 220, 255), 6, 0.25)
    poly(c, (255, 255, 255), [(sx0 + 1, sy0 + 1), (sx0 + 5, sy0 + 1), (sx0 + 1, sy0 + 5)], 0.3)


@tex(22291, 'tv_wall', kind='wall')
def tv_wall():
    """Two shelves of CRT TVs: colour bars, static, blue screen, a dead set and the DUKE TV logo."""
    w, h = 128, 64
    rng = R(291)
    back = ramp(fbm(w, h, 8, 3, rng), [(0, (38, 38, 44)), (1, (58, 58, 64))])
    y, x = yy_xx(w, h)
    back[(x % 4 == 2) & (y % 4 == 2)] *= 0.55
    c = Canvas(w, h, bg=back)
    for (x0, y0, x1, y1, scr, case) in ((2, 4, 40, 28, 'duke', 'black'), (42, 12, 64, 28, 'static', 'silver'),
                                        (66, 6, 96, 28, 'bars', 'wood'), (98, 10, 126, 28, 'blue', 'beige'),
                                        (2, 44, 24, 60, 'off', 'wood'), (26, 37, 62, 60, 'bars', 'black'),
                                        (64, 46, 86, 60, 'static', 'black'), (88, 36, 126, 60, 'duke', 'silver')):
        _tv(c, rng, x0, y0, x1, y1, scr, case)
    for sy in (28, 60):
        rect(c, (20, 20, 22), 0, sy + 3, w, sy + 4, 0.6)
        rect(c, (110, 112, 118), 0, sy, w, sy + 3)
        rect(c, (170, 172, 178), 0, sy, w, sy + 1)
        for k in range(0, w, 32):
            rect(c, (240, 230, 120), k + 12, sy + 1, k + 20, sy + 3)
    # crack across the dead set
    line(c, (200, 210, 210), [(10, 47), (13, 51), (12, 54), (16, 56)], 0.5, 0.7)
    _dirt(c, rng, 0.6, 0.88, 0.35, 4)
    return c.result()


def _box(c, x0, y0, x1, y1, face, side=None):
    rect(c, (20, 20, 24), x0 - 0.5, y0 - 0.5, x1 + 0.5, y1)
    c.over(face if isinstance(face, np.ndarray) else face, c.mask().rect(x0, y0, x1, y1).arr())
    rect(c, (0, 0, 0), x1 - 1, y0, x1, y1, 0.35)
    rect(c, (255, 255, 255), x0, y0, x1, y0 + 1, 0.25)


@tex(22292, 'pc_shelf', kind='wall')
def pc_shelf():
    """Beige 90s PCs and monitors over boxed software: DOORS 95, DUKE 3D, SIM MALL."""
    w = h = 64
    rng = R(292)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (150, 150, 146)), (1, (176, 174, 168))]))
    beige, bd = (204, 194, 164), (140, 130, 106)
    # desktop case with monitor
    rect(c, bd, 1.5, 20.5, 30.5, 28)
    rect(c, beige, 2, 21, 30, 28)
    rect(c, (60, 56, 50), 18, 23, 27, 24)
    rect(c, (60, 56, 50), 18, 25.5, 27, 26.5)
    rect(c, (60, 220, 80), 4, 24, 5, 25)
    rect(c, bd, 11, 19.5, 21, 21)
    rrect(c, bd, 4.5, 3.5, 27.5, 20, 2)
    rrect(c, beige, 5, 4, 27, 19.5, 2)
    rect(c, (14, 14, 16), 7, 6, 25, 17)
    sub(c, _screen('desk', 16, 9, rng), 8, 7)
    rect(c, (190, 190, 190), 9, 8, 15, 12)
    rect(c, (20, 30, 150), 9, 8, 15, 9)
    rect(c, (200, 200, 200), 18, 10, 23, 14)
    rect(c, (20, 30, 150), 18, 10, 23, 11)
    rect(c, (60, 220, 80), 24, 18, 25, 19)
    # tower
    rect(c, bd, 32.5, 6.5, 43.5, 28)
    rect(c, beige, 33, 7, 43, 28)
    for yy in (9, 12.5):
        rect(c, (110, 104, 88), 34.5, yy, 41.5, yy + 2.5)
        rect(c, (170, 162, 136), 34.5, yy, 41.5, yy + 0.8)
    rect(c, (50, 46, 40), 35, 17, 41, 18)
    rect(c, (240, 60, 40), 35, 20, 36, 21)
    rect(c, (60, 220, 80), 37, 20, 38, 21)
    for yy in range(23, 27, 2):
        rect(c, (150, 140, 116), 35, yy, 41, yy + 1)
    # small monitor with a DOS prompt on a pile of manuals
    for k, colr in enumerate(((60, 90, 160), (170, 50, 40), (230, 220, 200))):
        rect(c, colr, 46 + k, 24.5 + k * 1.2, 62 - k, 25.7 + k * 1.2)
    rect(c, bd, 51, 22, 57, 24.5)
    rrect(c, bd, 45.5, 8.5, 62.5, 23, 2)
    rrect(c, beige, 46, 9, 62, 22.5, 2)
    rect(c, (12, 12, 12), 48, 11, 60, 20)
    ptext(c, 'C:\\>', 48.5, 12, (200, 200, 200))
    rect(c, (200, 200, 200), 49, 18, 51, 19)
    # software boxes
    sky = vgrad(64, 64, [(0, (70, 140, 230)), (1, (170, 210, 250))], 36, 60)
    _box(c, 1, 36, 21, 60, sky)
    for (cx, cy, r) in ((13, 46, 2.2), (16, 45, 2.8), (19, 46.5, 2)):
        circ(c, (250, 250, 255), cx, cy, r)
    rect(c, (30, 50, 150), 1, 36, 21, 43)
    ptext(c, 'DOORS', 11, 37, (255, 255, 255), align='center')
    rect(c, (70, 40, 20), 3, 45, 11, 58)
    rect(c, (160, 96, 44), 4, 46, 10, 58)
    rect(c, (130, 74, 34), 5, 47, 9, 51)
    rect(c, (130, 74, 34), 5, 52, 9, 57)
    circ(c, (250, 220, 80), 8.8, 52, 0.7)
    ptext(c, '95', 12, 49, (200, 30, 30), s=1, sy=2)
    duke = vgrad(64, 64, [(0, (220, 60, 20)), (1, (110, 16, 10))], 36, 60)
    _box(c, 22, 36, 42, 60, duke)
    ptext(c, 'DUKE', 32, 38, (255, 220, 40), align='center', shadow=(60, 0, 0))
    circ(c, (255, 220, 40), 32, 48.5, 5)
    for a in range(3):
        aa = -math.pi / 2 + a * 2 * math.pi / 3
        poly(c, (30, 10, 10), [(32, 48.5)] + [(32 + 4.4 * math.cos(aa + d), 48.5 + 4.4 * math.sin(aa + d)) for d in (-0.5, 0, 0.5)])
    circ(c, (255, 220, 40), 32, 48.5, 1.4)
    circ(c, (30, 10, 10), 32, 48.5, 0.8)
    ptext(c, '3D', 32, 55, (255, 255, 255), align='center')
    grass = vgrad(64, 64, [(0, (50, 150, 60)), (1, (20, 80, 40))], 36, 60)
    _box(c, 43, 36, 63, 60, grass)
    ptext(c, 'SIM', 53, 38, (255, 255, 255), align='center')
    rect(c, (210, 200, 180), 46, 47, 60, 53)
    rect(c, (200, 40, 40), 46, 45, 60, 47)
    rect(c, (60, 120, 200), 48, 49, 51, 53)
    rect(c, (60, 120, 200), 55, 49, 58, 53)
    ptext(c, 'MALL', 53, 54, (255, 240, 120), align='center')
    for sy in (28, 60):
        rect(c, (60, 58, 54), 0, sy + 3, w, sy + 4, 0.6)
        rect(c, (110, 108, 104), 0, sy, w, sy + 3)
        rect(c, (200, 198, 192), 0, sy, w, sy + 1)
    _dirt(c, rng, 0.6, 0.88, 0.35, 4)
    return c.result()


FIG_WAG = ["......#..",
           "..###.#..",
           ".#####.#.",
           ".#.#.#.##",
           ".#####.##",
           "..###..#.",
           "...#..#..",
           ".######..",
           "#.####...",
           "#.####...",
           "#.####...",
           "..####...",
           "..#..#...",
           "..#..#...",
           "..#..#...",
           ".##..##.."]


@tex(22293, 'crt_magic_word', kind='sign')
def crt_magic_word():
    """Beige CRT monitor: ACCESS DENIED ...AND YOU DIDN'T SAY THE MAGIC WORD! with a finger-wagging man."""
    w = h = 64
    rng = R(293)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (196, 188, 164)), (1, (150, 142, 118))]))
    rrect(c, (90, 86, 74), 3, 3, 61, 55, 5)
    rrect(c, (40, 40, 36), 4, 4, 60, 54, 4)
    scr = rr_mask(c, 6, 6, 58, 52, 4)
    c.over(ramp(np.clip(fbm(w, h, 2, 2, rng), 0, 1), [(0, (4, 18, 10)), (1, (10, 30, 16))]), scr)
    g, gd = (110, 255, 130), (60, 170, 80)
    tm = ptext(c, 'ACCESS', 8, 8, g, font='big')
    tm = np.maximum(tm, ptext(c, 'DENIED', 8, 16, g, font='big'))
    bitmap(c, FIG_WAG, 46, 8, {'#': g})
    rect(c, gd, 8, 25, 56, 26)
    for i, t in enumerate(('...AND YOU', "DIDN'T SAY", 'THE MAGIC', 'WORD!')):
        tm = np.maximum(tm, ptext(c, t, 8, 28 + i * 6, g))
    rect(c, g, 30, 46, 33, 51)
    glow(c, tm, (60, 255, 100), 6, 0.35)
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    c.mul(np.where((Y.astype(int) % 2) == 1, 0.78, 1.0), scr)
    poly(c, (255, 255, 255), [(8, 7), (22, 7), (7, 18)], 0.12)
    ptext(c, 'DUKETEK', 7, 57, (110, 104, 88))
    rect(c, (60, 220, 80), 54, 58, 57, 60)
    rect(c, (120, 114, 96), 46, 58, 51, 60)
    _dirt(c, rng, 0.6, 0.88, 0.35, 4)
    return c.result()


@tex(22297, 'crt_dead', kind='sign')
def crt_dead():
    """A switched-off arcade monitor seen on the cabinet's sloped screen: a dark tube in its black bezel, a faint
    burned-in score and maze from years of attract mode, a dull reflection of the room and the dust on it."""
    w = h = 64
    rng = R(297)
    y, x = yy_xx(w, h)
    c = Canvas(w, h, bg=_panel_bg(w, h, (22, 21, 24), (13, 12, 14), rng, 0.2))
    scr = rr_mask(c, 5, 4, 59, 58, 7)
    r = np.hypot((x - 31.5) / 30.0, (y - 30.5) / 30.0)
    glass = ramp(np.clip(r, 0, 1), [(0, (40, 48, 45)), (0.7, (27, 32, 31)), (1, (12, 14, 14))])
    glass = shade(glass, 0.92 + 0.16 * fbm(w, h, 3, 3, rng))
    c.over(glass, scr)
    ghost = (52, 70, 58)                                     # burn-in: the score line and the maze walls
    tm = ptext(c, 'HI 98450', 10, 8, ghost)
    for (x0, y0, x1, y1) in ((10, 18, 54, 19), (10, 18, 11, 50), (53, 18, 54, 50), (10, 49, 54, 50),
                             (18, 26, 30, 27), (34, 26, 46, 27), (18, 34, 24, 35), (40, 34, 46, 35),
                             (26, 34, 38, 42), (18, 42, 30, 43), (34, 42, 46, 43)):
        rect(c, ghost, x0, y0, x1, y1, 0.35)
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    c.mul(np.where((Y.astype(int) % 2) == 1, 0.86, 1.0), scr)
    poly(c, (200, 210, 205), [(9, 6), (30, 6), (8, 30)], 0.16)        # the room's light on the glass
    poly(c, (200, 210, 205), [(40, 56), (56, 40), (57, 46), (46, 57)], 0.05)
    for _ in range(5):                                           # scratches and finger smears
        x0, y0 = rng.integers(8, 56, 2)
        line(c, (120, 128, 124), [(x0, y0), (x0 + rng.integers(-9, 10), y0 + rng.integers(-4, 5))], 0.6, 0.18)
    _dirt(c, rng, 0.55, 0.9, 0.3, 5)
    return c.result()


@tex(22294, 'games_shelf', kind='wall')
def games_shelf():
    """Video game shelf: NINTENDUKE 64 boxes and carts, PLAYSTAYSHUN and a SEGUE console box."""
    w = h = 64
    rng = R(294)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (40, 40, 52)), (1, (60, 60, 74))]))
    # top row: console box and cartridges
    _box(c, 2, 5, 25, 26, (240, 238, 232))
    rect(c, (30, 30, 34), 2, 5, 25, 9)
    ptext(c, '64', 9, 10, (220, 30, 30), s=1, sy=1, font='big')
    ptext(c, '6', 9, 10, (40, 80, 220), font='big')
    rect(c, (90, 90, 96), 4, 19, 23, 24)
    rect(c, (60, 60, 66), 10, 19, 17, 20)
    rect(c, (140, 140, 146), 4, 19, 23, 19.6)
    circ(c, (230, 40, 40), 20, 21.5, 0.9)
    for k in range(4):
        x0 = 28 + k * 9
        rect(c, (60, 60, 66), x0 - 0.5, 13.5, x0 + 7.5, 26)
        rect(c, (128, 128, 136), x0, 14, x0 + 7, 26)
        rect(c, (150, 150, 158), x0 + 1, 14, x0 + 6, 15)
        rect(c, CANDY[[0, 2, 3, 1][k]], x0 + 1, 16, x0 + 6, 23)
        rect(c, (255, 255, 255), x0 + 2, 18, x0 + 5, 19, 0.8)
        rect(c, (40, 40, 44), x0 + 2, 20, x0 + 5, 21.5)
    rect(c, (200, 30, 30), 0, 26, 64, 32)
    rect(c, (250, 90, 80), 0, 26, 64, 27)
    ptext(c, 'NINTENDUKE 64', 32, 27, (255, 255, 255), align='center')
    # bottom row: PLAYSTAYSHUN console box, CD cases, SEGUE box
    _box(c, 2, 37, 23, 58, (36, 36, 40))
    rect(c, (190, 190, 196), 4, 45, 21, 53)
    circ(c, (150, 150, 158), 9, 49, 3)
    rect(c, (120, 120, 128), 15, 47, 20, 48)
    rect(c, (60, 220, 80), 16, 50, 17, 51)
    ptext(c, '32BIT', 12.5, 39, (230, 230, 236), align='center')
    for k, colr in enumerate(((220, 120, 30), (30, 160, 200), (180, 40, 160))):
        x0 = 25 + k * 5.5
        rect(c, (20, 20, 22), x0, 45 - k, x0 + 5, 58)
        rect(c, colr, x0 + 0.8, 46 - k, x0 + 4.2, 57)
        rect(c, (255, 255, 255), x0 + 1.5, 48 - k, x0 + 3.5, 49 - k, 0.7)
    _box(c, 42, 36, 62, 58, (24, 24, 28))
    rect(c, (30, 70, 200), 42, 37, 62, 44)
    ptext(c, 'SEGUE', 52, 38, (255, 255, 255), align='center')
    rect(c, (14, 14, 16), 45, 47, 59, 53)
    rect(c, (200, 30, 30), 45, 50, 59, 51)
    ptext(c, '16BIT', 52, 53, (230, 60, 50), align='center')
    rect(c, (30, 40, 110), 0, 58, 64, 64)
    rect(c, (80, 100, 200), 0, 58, 64, 59)
    ptext(c, 'PLAYSTAYSHUN', 32, 59, (255, 255, 255), align='center')
    _dirt(c, rng, 0.6, 0.88, 0.3, 4)
    return c.result()


@tex(22295, 'boombox', kind='sprite')
def boombox():
    """Big silver 80s boombox: two speakers, a tape deck and a chrome handle."""
    w, h = 64, 32
    rng = R(295)
    c = Canvas(w, h)
    line(c, (60, 60, 66), [(13, 8.5), (15, 2.5), (49, 2.5), (51, 8.5)], 2.4)
    line(c, (210, 212, 220), [(13, 8.5), (15, 2.5), (49, 2.5), (51, 8.5)], 1.2)
    silver = vgrad(w, h, [(0, (226, 228, 234)), (0.5, (176, 178, 186)), (1, (120, 122, 130))], 7, 30)
    rrect(c, silver, 2, 7, 62, 30, 3)
    rect(c, (90, 92, 100), 2, 28.5, 62, 30)
    for k in range(6):
        rect(c, [(60, 60, 66), (200, 40, 40)][k == 2], 24 + k * 2.7, 6.5, 26 + k * 2.7, 8.5)
    for sx in (14, 50):
        circ(c, (90, 92, 100), sx, 19, 9.3)
        circ(c, (220, 222, 228), sx, 19, 8.8)
        circ(c, (30, 30, 34), sx, 19, 7.4)
        Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
        grille = ((X.astype(int) + Y.astype(int)) % 2 == 0)
        c.over((54, 54, 60), grille * c.mask().circle(sx, 19, 7.4).arr())
        circ(c, (70, 70, 76), sx, 19, 4.3)
        circ(c, (24, 24, 28), sx, 19, 3.4)
        circ(c, (150, 150, 158), sx, 19, 1.4)
        ell(c, (255, 255, 255), sx - 6, 12.5, sx - 2, 14.5, 0.4)
    rect(c, (40, 40, 46), 25, 9.5, 39, 13)
    line(c, (250, 140, 40), [(26, 11.2), (38, 11.2)], 0.6)
    rect(c, (255, 60, 40), 30, 10, 30.8, 12.5)
    rect(c, (60, 60, 66), 25.5, 14, 38.5, 27)
    rect(c, (30, 30, 34), 26, 14.5, 38, 26.5)
    rect(c, (140, 130, 120), 28, 17, 36, 22)
    circ(c, (60, 40, 30), 30, 19.5, 1.6)
    circ(c, (60, 40, 30), 34, 19.5, 1.6)
    ptext(c, 'DUKE', 32, 23, (200, 200, 206), align='center')
    for k, colr in enumerate(((60, 220, 80), (60, 220, 80), (250, 200, 40), (240, 50, 40))):
        rect(c, colr, 4 + k * 1.6, 9, 5 + k * 1.6, 10.2)
        rect(c, colr, 54 + k * 1.6, 9, 55 + k * 1.6, 10.2)
    _dirt(c, rng, 0.6, 0.88, 0.3, 4)
    return px_outline(hard_alpha(c.result()), (24, 24, 28))


@tex(22296, 'poster_mobile', kind='sign')
def poster_mobile():
    """90s ad: THE FUTURE IS MOBILE, a slick salesman holding a giant brick phone. $3995!"""
    w, h = 64, 96
    rng = R(296)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (40, 186, 196)), (0.55, (110, 70, 190)), (1, (60, 20, 110))]))
    for i in range(6):
        cx, cy = rng.uniform(4, 60), rng.uniform(30, 84)
        poly(c, (250, 220, 40), [(cx, cy - 3), (cx + 3, cy + 2), (cx - 3, cy + 2)], 0.9)
    md = c.mask()
    for i in range(3):
        y0 = 34 + i * 18
        md.line([(2 + k * 2.5, y0 + 2 * math.sin(k * 1.4)) for k in range(6)], 0.9)
        md.line([(48 + k * 2.5, y0 + 9 + 2 * math.sin(k * 1.4)) for k in range(6)], 0.9)
    c.over((255, 80, 180), md.arr())
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    dots = ((X % 4 < 1) & (Y % 4 < 1)) * c.mask().rect(40, 28, 62, 44).arr()
    c.over((20, 20, 40), dots * 0.7)
    ptext(c, 'THE FUTURE', 32, 3, (255, 255, 255), font='big', align='center', shadow=(20, 20, 50))
    draw_text(c, 'IS MOBILE', 32, 12, 1.1, 1.75, (255, 226, 40), width=1.25, align='center',
              outline=(20, 10, 40), ow=0.9, shadow=(20, 10, 40), sd=(1, 1))
    skin, skd = (232, 180, 140), (180, 124, 90)
    suit, sud = (60, 66, 90), (36, 40, 58)
    poly(c, suit, [(8, 84), (12, 64), (22, 58), (42, 58), (52, 64), (56, 84)])
    poly(c, (240, 240, 244), [(26, 58), (38, 58), (32, 72)])
    poly(c, (200, 30, 40), [(30.5, 60), (33.5, 60), (34, 71), (32, 74), (30, 71)])
    poly(c, sud, [(22, 58), (27, 58), (31, 70), (24, 66)])
    poly(c, sud, [(42, 58), (37, 58), (33, 70), (40, 66)])
    rect(c, skd, 28, 52, 36, 59)
    ell(c, skin, 23, 33, 41, 55)
    poly(c, (40, 26, 20), [(22, 42), (23, 34), (28, 31), (37, 31), (41, 35), (41, 40), (38, 36), (30, 35), (25, 38)])
    rect(c, (30, 20, 20), 27, 42, 30, 43.5)
    rect(c, (30, 20, 20), 34, 42, 37, 43.5)
    line(c, (130, 50, 50), [(28, 49), (32, 51), (36, 49)], 0.9)
    rect(c, (255, 255, 255), 29.5, 49.4, 34.5, 50.4)
    # raised arm with the brick phone
    poly(c, suit, [(44, 60), (52, 62), (52, 50), (46, 46)])
    poly(c, sud, [(48, 61), (52, 62), (52, 50), (50, 49)])
    line(c, (30, 30, 34), [(46, 30), (46, 14)], 1.2)
    circ(c, (30, 30, 34), 46, 14, 1.3)
    rrect(c, (30, 30, 34), 40.5, 28.5, 51.5, 57, 1.5)
    rrect(c, (70, 72, 80), 41, 29, 51, 56.5, 1.2)
    rect(c, (140, 210, 120), 42.5, 31, 49.5, 35)
    for r in range(4):
        for q in range(3):
            rect(c, (200, 200, 206), 42.7 + q * 2.4, 37 + r * 2.6, 44.3 + q * 2.4, 38.4 + r * 2.6)
    for k in range(4):
        rrect(c, skd, 38.5, 43.5 + k * 2.6, 44.5, 46.3 + k * 2.6, 1)
        rrect(c, skin, 39, 43.8 + k * 2.6, 44.5, 45.8 + k * 2.6, 1)
    rrect(c, skin, 49, 44, 53, 54, 1.5)
    ptext(c, 'BRICK-TEL', 32, 76, (255, 255, 255), align='center', shadow=(20, 10, 40))
    rect(c, (10, 8, 20), 0, 84, 64, 96)
    ptext(c, 'ONLY', 5, 87, (255, 255, 255))
    ptext(c, '$3995', 25, 86, (255, 226, 40), font='big')
    _frame(c, w, h, (230, 230, 236), 1)
    _dirt(c, rng, 0.58, 0.86, 0.4, 4)
    poly(c, (54, 52, 56), [(0, 0), (7, 0), (0, 6)])
    poly(c, (222, 214, 198), [(7, 0), (0, 6), (5, 5)])
    line(c, (150, 140, 130), [(7, 0), (0, 6)], 0.6)
    return c.result()


# =====================================================================================
# Food court 22300-22309
# =====================================================================================

def _brick_bg(w, h, rng, base=((40, 30, 30), (62, 46, 42))):
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 8, 3, rng), [(0, base[0]), (1, base[1])])
    row = y // 6
    mortar = (y % 6 == 0) | (((x + (row % 2) * 8) % 16) == 0)
    rgb[mortar] *= 0.55
    return rgb


@tex(22300, 'sign_food_court', kind='sign')
def sign_food_court():
    """FOOD COURT in warm orange neon tubes on a dark brick wall, with a pink fork and knife."""
    w, h = 256, 64
    rng = R(300)
    c = Canvas(w, h, bg=_brick_bg(w, h, rng))
    rrect(c, (16, 14, 18), 6, 6, 250, 58, 6)
    rrect(c, (30, 26, 34), 7, 7, 249, 57, 5)
    # fork and knife neon
    md = c.mask()
    md.line([(26, 52), (26, 30)], 1.0).line([(20, 14), (20, 26), (32, 26), (32, 14)], 1.0)
    md.line([(24, 14), (24, 25)], 1.0).line([(28, 14), (28, 25)], 1.0).line([(20, 26), (26, 31), (32, 26)], 1.0)
    md.line([(230, 52), (230, 36)], 1.6).line([(227, 36), (227, 11), (230, 13), (233, 19), (233, 36), (227, 36)], 1.0)
    fk = md.arr()
    glow(c, fk, (255, 60, 140), 10, 1.4)
    c.over((255, 90, 170), fk)
    c.over((255, 220, 236), c.mask().line([(26, 50), (26, 31)], 0.4).arr())
    # letters
    m = stroke_text(c, 'FOOD COURT', 128 - text_size('FOOD COURT', 3.0, 5.2)[0] / 2, 10, 3.0, 5.2, width=0.42)
    core = stroke_text(c, 'FOOD COURT', 128 - text_size('FOOD COURT', 3.0, 5.2)[0] / 2, 10, 3.0, 5.2, width=0.16)
    glow(c, m, (255, 130, 20), 12, 1.5)
    c.over((255, 150, 40), m)
    c.over((255, 236, 180), core)
    # mounting standoffs
    for x in (12, 244):
        for y in (12, 52):
            circ(c, (120, 120, 126), x, y, 1.4)
    _dirt(c, rng, 0.62, 0.9, 0.3)
    return c.result()


# ---------------------------------------------------------------- the counters' worn look
# Shared by the four food-court counters (PIZZA PALACE and TACO TERROR here, WOK THIS WAY and CAPTAIN CROOK in
# tex_court.py): dark fascias carrying dusty backlit plastic letters or dimmed neon, and backlit menu boards whose
# food "photos" are soft shaded shapes (lit from the top left, mottled, out of focus), faded and yellowed, with
# grime, a dead lamp and a taped note.  No ink outlines, no flat clip-art.

def _fascia(w, h, rng, top, bottom, grime=0.45):
    """Dark painted sign fascia (h, w, 3): a top-to-bottom ramp, blotches, rain-run streaks."""
    rgb = vgrad(w, h, [(0, top), (1, bottom)])
    rgb = shade(rgb, 0.8 + 0.35 * fbm(w, h, 8, 4, rng))
    run = stretch(fbm(w, h, 32, 3, rng, cy=2), 0.45, 0.9)
    rgb = mix(rgb, rgb * col((0.62, 0.6, 0.58)), run * grime)
    return rgb + rng.normal(0, 2.5, (h, w, 1))


def _cap_strip(c, rng, y0, y1, colour=(104, 100, 94)):
    """A dull aluminium cap strip along the fascia (top or bottom), dented and dirty."""
    m = c.mask().rect(0, y0, c.w, y1).arr()
    n = fbm(c.W, c.H, 40, 3, rng, cy=2)
    c.over(col(colour)[None, None, :] * (0.78 + 0.4 * n)[..., None], m)
    c.over((170, 166, 156), c.mask().rect(0, y0, c.w, y0 + 0.5).arr() * 0.5)


def _letter_masks(c, text, x, y, cw, chh, width, spacing=1, align='center'):
    """One stroke mask per character of `text` (None for spaces), laid out like stroke_text."""
    if align == 'center':
        x -= text_size(text, cw, chh, spacing)[0] / 2
    return [None if ch == ' ' else stroke_text(c, ch, x + px * cw, y, cw, chh, width)
            for px, ch in zip(pixfont._positions(text, spacing), text)]


def _box_letters(c, text, x, y, cw, chh, face, rng, width=1.3, dead=(), dim=(), lit=1.0, spill=0.5, spill_r=10,
                 ret=(2, 3), spacing=1, align='center', hot=0.55):
    """Dusty backlit plastic channel letters: a soft spill of light on the fascia, the letter's unlit return on
    its lower right (depth, not an ink line), the face lit from inside (a hot streak down the middle of each
    stroke, brighter across the tubes), grime blotches, dust on the top edges, dead bugs collected along the
    bottom.  `dead` letters (indices) are unlit grey plastic, `dim` ones on a dying tube."""
    ms = _letter_masks(c, text, x, y, cw, chh, width, spacing, align)
    cs = _letter_masks(c, text, x, y, cw, chh, width * 0.4, spacing, align)
    lm, dm, wm, lc = (blank_mask(c) for _ in range(4))
    for i, (m, k) in enumerate(zip(ms, cs)):
        if m is None:
            continue
        if i in dead:
            dm = np.maximum(dm, m)
        elif i in dim:
            wm = np.maximum(wm, m)
            lc = np.maximum(lc, k * 0.4)
        else:
            lm = np.maximum(lm, m)
            lc = np.maximum(lc, k)
    am = np.maximum(np.maximum(lm, dm), wm)
    f = col(face)
    if spill:
        glow(c, lm + 0.4 * wm, tuple(f * 0.75 * lit), spill_r, spill * lit)
    c.over(tuple(f * 0.3 + 20), np.clip(shift_mask(am, ret[0], ret[1]) - am, 0, 1))
    s = c.ss
    t = np.clip((np.arange(c.H)[:, None] / s - y) / (7 * chh), 0, 1)
    inner = 0.84 + 0.22 * np.exp(-((t - 0.45) / 0.3) ** 2)
    n = fbm(c.W, c.H, 48, 3, rng)
    tone = (inner * (0.84 + 0.26 * n) * lit)[..., None]
    c.over(f[None, None, :] * tone, lm)
    c.over(f[None, None, :] * tone * 0.5 + 12, wm)
    c.over(np.minimum(f * 1.08 + col((34, 56, 36)), 255)[None, None, :] * tone, blur(lc, 3) * hot * (lm + wm))
    c.over((f * 0.22 + 30)[None, None, :] * (0.9 + 0.2 * n)[..., None], dm)
    c.mul(1 - 0.25 * stretch(fbm(c.W, c.H, 20, 3, rng), 0.55, 0.85), am)
    c.over((128, 120, 104), np.clip(am - shift_mask(am, 0, s), 0, 1) * 0.45)
    bot = np.clip(am - shift_mask(am, 0, -2 * s), 0, 1) * speckle(c.W, c.H, 0.08, rng)
    c.over((60, 40, 30), blur(bot, 1) * 0.8)
    return am


def _neon_text(c, text, x, y, cw, chh, colour, rng, width=0.42, core=0.16, dead=(), dim=(), lit=1.0, halo=10,
               halo_k=0.9, spacing=1, align='center'):
    """Neon tubes in the shape of `text`: a halo on the fascia, the coloured glass and its hot core; dusty glass
    in places.  `dead` letters are cold grey glass, `dim` ones flicker at half light."""
    ms = _letter_masks(c, text, x, y, cw, chh, width, spacing, align)
    cs = _letter_masks(c, text, x, y, cw, chh, core, spacing, align)
    lm, dm, wm, lc, wc = (blank_mask(c) for _ in range(5))
    for i, (m, k) in enumerate(zip(ms, cs)):
        if m is None:
            continue
        if i in dead:
            dm = np.maximum(dm, m)
        elif i in dim:
            wm, wc = np.maximum(wm, m), np.maximum(wc, k)
        else:
            lm, lc = np.maximum(lm, m), np.maximum(lc, k)
    f = col(colour)
    glow(c, lm + 0.45 * wm, tuple(f * 0.8 * lit), halo, halo_k * lit)
    dust = (0.9 + 0.16 * fbm(c.W, c.H, 30, 3, rng))[..., None]
    c.over(f[None, None, :] * dust * lit, lm)
    c.over(f[None, None, :] * dust * lit * 0.55 + 10, wm)
    c.over(tuple(f * 0.25 + 44), dm)
    hot = f * 0.45 + 140
    c.over(tuple(np.minimum(hot * lit, 255)), lc * 0.9)
    c.over(tuple(np.minimum(hot * lit * 0.6, 255)), wc * 0.7)
    return np.maximum(np.maximum(lm, dm), wm)


def _lightbox(c, rng, cx, cy, r, draw, plastic=(222, 206, 170), lit=0.9, ring=(96, 92, 86)):
    """A round backlit logo can on the fascia: a dull metal ring, a dusty plastic face lit brighter in the
    middle, the logo printed on it by draw(c, face mask) (soft and faded), dust settled in the lower half."""
    rm = c.mask().circle(cx, cy, r + 1.2).arr()
    c.over(col(ring)[None, None, :] * (0.75 + 0.45 * fbm(c.W, c.H, 30, 2, rng))[..., None], rm)
    fm = c.mask().circle(cx, cy, r).arr()
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    d = np.sqrt((X - cx + r * 0.2) ** 2 + (Y - cy + r * 0.25) ** 2) / r
    tone = (0.62 + 0.42 * np.clip(1 - d * d, 0, 1)) * (0.88 + 0.2 * fbm(c.W, c.H, 24, 3, rng))
    c.over(col(plastic)[None, None, :] * (tone * lit)[..., None], fm)
    draw(c, fm)
    c.mul(1 - 0.3 * np.clip((Y - cy) / r, 0, 1) * stretch(fbm(c.W, c.H, 16, 3, rng), 0.4, 0.8), fm)
    c.over(tuple(col(plastic) * 0.6 * lit), np.clip(blur(fm, 8) * 0.5 * lit, 0, 1) * (1 - fm))
    return fm


def _soft(c, m, base, rng, r=8, k=2, light=0.4, tex=0.18, cells=None, hi=None, spec=0.0, edge=2, a=1.0):
    """A shaded, slightly out-of-focus shape for the food photos: lit from the top left (relief of its mask),
    a mottled surface, the lit side drifting to `hi`, an optional greasy glint, a soft edge (no outline)."""
    lit = relief(m, r, k)
    n = fbm(c.W, c.H, cells or max(6, c.w // 2), 3, rng) - 0.5
    tone = (0.8 + light * lit + tex * 2 * n)[..., None]
    rgb = col(base)[None, None, :] * tone
    if hi is not None:
        rgb = mix(rgb, col(hi)[None, None, :] * tone, np.clip(lit, 0, 1) * 0.8)
    c.over(rgb, blur(m, edge) * a)
    if spec:
        g = np.clip((lit - 0.35) * 2.5, 0, 1) * np.clip(n * 3 + 0.4, 0, 1) * m
        c.over((255, 248, 228), blur(g, 2) * spec * a)
    return lit


def _blobs(c, rng, cx, cy, rx, ry, n, rmin, rmax, squash=1.0):
    """Mask of n small round lumps scattered inside the ellipse (cx, cy, rx, ry), squashed for the 3/4 view."""
    md = c.mask()
    for _ in range(n):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.random())
        x, y, r = cx + d * rx * math.cos(a), cy + d * ry * math.sin(a), rng.uniform(rmin, rmax)
        md.ellipse(x - r, y - r * squash, x + r, y + r * squash)
    return md.arr()


def _photo(pw, ph, rng, bg, draw, fade=0.2, sigma=0.5, cast=(1.0, 0.95, 0.8)):
    """A faded menu photo (ph, pw, 3): draw(canvas) paints the food over the backdrop bg (two colours, top and
    bottom, out of focus); then the print goes soft, fades toward its paper, yellows, and gets film grain."""
    from scipy import ndimage
    back = shade(vgrad(pw, ph, [(0, bg[0]), (1, bg[1])]), 0.84 + 0.3 * fbm(pw, ph, 3, 3, rng))
    pc = Canvas(pw, ph, bg=back)
    draw(pc)
    rgb = pc.result()[..., :3].astype(float)
    rgb = np.stack([ndimage.gaussian_filter(rgb[..., k], sigma) for k in range(3)], -1)
    rgb = rgb * (1 - fade) + col((232, 220, 188)) * fade
    rgb = rgb * col(cast) + rng.normal(0, 4, (ph, pw, 1)) + rng.normal(0, 2, (ph, pw, 3))
    return np.clip(rgb, 0, 255)


def _menu_light(c, panels, rng, dead=(), dim=()):
    """Backlight of a menu board: each panel (x0, y0, x1, y1) brightest across its middle where the tubes are,
    falling off to the edges, a dust shadow and dead bugs at its bottom; `dead` panels unlit (room light only,
    colder), `dim` ones on a dying tube (dark at one end)."""
    f = np.ones((c.h, c.w))
    Y, X = np.mgrid[0:c.h, 0:c.w].astype(float)
    tint = np.zeros((c.h, c.w))
    for i, (x0, y0, x1, y1) in enumerate(panels):
        m = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
        u = (X - (x0 + x1) / 2) / max(1, (x1 - x0) / 2)
        v = (Y - (y0 + y1) / 2) / max(1, (y1 - y0) / 2)
        g = (0.8 + 0.3 * np.exp(-(v / 0.6) ** 2)) * (1 - 0.2 * u ** 4)
        g -= 0.12 * np.clip((Y - y1 + 4) / 4, 0, 1)
        if i in dead:
            g = g * 0.45
            tint[m] = 1
        elif i in dim:
            g = g * (0.5 + 0.45 * np.clip((u + 1) / 2, 0, 1) ** 0.7)
        f[m] = g[m]
    c.mul(f)
    c.mul(col((0.86, 0.92, 1.05)), np.repeat(np.repeat(tint, c.ss, 0), c.ss, 1))
    for (x0, y0, x1, y1) in panels:
        sp = speckle(c.w, c.h, 0.05, rng) & (Y >= y1 - 3) & (Y < y1) & (X >= x0) & (X < x1)
        c.over((50, 40, 32), np.repeat(np.repeat(sp.astype(float), c.ss, 0), c.ss, 1) * 0.6)


def _taped_note(c, rng, x, y, w, h, lines, ink=(70, 64, 96), paper=(222, 214, 182), tilt=0.04):
    """A curled paper note taped on: a soft shadow, the slightly tilted sheet with hand lettering, its lower right
    corner lifting and folding back, two strips of yellowed tape."""
    cx, cy = x + w / 2, y + h / 2
    ca, sa = math.cos(tilt), math.sin(tilt)

    def P(px, py):
        return (cx + (px - cx) * ca - (py - cy) * sa, cy + (px - cx) * sa + (py - cy) * ca)
    k = min(w, h) * 0.26
    sheet = [P(x, y), P(x + w, y), P(x + w, y + h - k), P(x + w - k, y + h), P(x, y + h)]
    sm = c.mask().poly([(px + 0.8, py + 1.2) for px, py in sheet]).arr()
    c.over((0, 0, 0), blur(sm, 3) * 0.4)
    m = c.mask().poly(sheet).arr()
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    t = np.clip(((X - x) / w + (Y - y) / h) / 2, 0, 1)
    c.over(col(paper)[None, None, :] * (1.04 - 0.16 * t)[..., None] * (0.94 + 0.1 * fbm(c.W, c.H, 30, 2, rng))[..., None], m)
    for i, ln in enumerate(lines):
        hand_text(c, ln, int(round(cx)), int(round(y + 2 + i * 6)), ink, rng, align='center')
    flap = c.mask().poly([P(x + w, y + h - k), P(x + w - k, y + h), P(x + w - k * 1.1, y + h - k * 1.1)]).arr()
    c.over((0, 0, 0), blur(shift_mask(flap, -2, -2), 2) * 0.25 * m)
    c.over(tuple(col(paper) * 0.8), flap)
    c.over(tuple(col(paper) * 1.05), c.mask().line([P(x + w, y + h - k), P(x + w - k, y + h)], 0.5).arr() * 0.6)
    for (tx, sgn) in ((x + 1, 1), (x + w - 1, -1)):
        a = 0.7 * sgn
        pts = [(tx + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))
               for dx, dy in ((-3, -1.2), (3, -1.2), (3, 1.2), (-3, 1.2))]
        c.over((236, 226, 176), c.mask().poly(pts).arr() * 0.55)


@tex(22301, 'sign_pizza', kind='sign')
def sign_pizza():
    """PIZZA PALACE: dusty red backlit plastic letters (the last A on a dying tube) and PALACE in cream ones (the A
    dead) on a dark oxblood fascia, a round logo can with a faded slice, a chipped tricolour pinstripe."""
    w, h = 128, 32
    rng = R(301)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (56, 38, 32), (38, 26, 22)))
    _cap_strip(c, rng, 0, 2)
    _cap_strip(c, rng, 30, 32, (84, 80, 74))
    chip = stretch(fbm(c.W, c.H, 30, 3, rng), 0.3, 0.6)
    for y0, colr in ((26.5, (70, 120, 70)), (27.5, (200, 190, 164)), (28.5, (160, 52, 42))):
        c.over(colr, c.mask().rect(30, y0, 126, y0 + 1).arr() * chip * 0.8)

    def slice_logo(cc, fm):
        tri = cc.mask().poly([(8, 9), (22, 9), (15, 24)]).arr() * fm
        _soft(cc, tri, (236, 196, 120), rng, r=10, k=3, light=0.35, tex=0.2)
        _soft(cc, cc.mask().poly([(7, 7.5), (23, 7.5), (22.6, 10.5), (7.4, 10.5)]).arr() * fm, (200, 140, 80), rng,
              r=4, light=0.45, hi=(236, 190, 130))
        pep = cc.mask().ellipse(11, 12, 14.4, 15).ellipse(16, 12.5, 19.2, 15.5).ellipse(13.6, 17.5, 16.6, 20.3).arr()
        _soft(cc, pep * fm, (150, 40, 30), rng, r=3, light=0.5, spec=0.3)
    _lightbox(c, rng, 15, 15.5, 11, slice_logo, plastic=(200, 76, 52), lit=0.95)
    _box_letters(c, 'PIZZA', 78, 2.5, 2.25, 2.05, (226, 78, 50), rng, width=1.35, dim=(4,), spill=0.6)
    _box_letters(c, 'PALACE', 78, 18.5, 1.45, 0.98, (226, 214, 180), rng, width=1.3, spacing=2, dead=(3,),
                 spill=0.35, spill_r=6, ret=(1, 2), hot=0.3)
    for x in (30, 126):
        circ(c, (92, 88, 82), x - 1.5, 15, 0.8)
    _dirt(c, rng, 0.6, 0.9, 0.25)
    return c.result()


@tex(22302, 'sign_taco', kind='sign')
def sign_taco():
    """TACO TERROR: dimmed neon, TACO in amber and TERROR in red (the last R flickering, the O before it cold), on
    a scorched dark fascia with faded painted flames along the bottom and a logo can with a faded sombrero skull."""
    w, h = 128, 32
    rng = R(302)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (44, 30, 26), (32, 20, 18), 0.5))
    _cap_strip(c, rng, 0, 1.5, (90, 82, 76))
    _painted_flames(c, rng, 0, 128, 32, 10, 0.7)

    def skull_logo(cc, fm):
        # a two-tone print, faded: the sombrero skull in brown ink on the amber plastic, the sockets left clear
        ink = np.clip(cc.mask().ellipse(9, 11, 21, 22).rect(11.2, 19, 18.8, 25).ellipse(3, 8.5, 27, 13)
                      .ellipse(10, 3, 20, 11).arr(), 0, 1)
        holes = cc.mask().ellipse(10.4, 14, 14.4, 18.4).ellipse(15.6, 14, 19.6, 18.4).poly([(15, 18.8), (13.8, 21.2), (16.2, 21.2)])
        holes = holes.rect(12.8, 22, 13.6, 25).rect(14.6, 22, 15.4, 25).rect(16.4, 22, 17.2, 25).arr()
        band = cc.mask().rect(10.4, 9.4, 19.6, 10.8).arr()
        m = blur(np.clip(ink - holes - band * 0.6, 0, 1), 2) * fm
        cc.over((96, 46, 28), m * (0.78 + 0.18 * fbm(cc.W, cc.H, 30, 2, rng)))
    _lightbox(c, rng, 15, 15, 11.5, skull_logo, plastic=(236, 164, 70), lit=0.95)
    _neon_text(c, 'TACO', 50, 4.5, 1.55, 2.0, (250, 176, 70), rng, width=0.66, core=0.24, halo=12, halo_k=1.3)
    _neon_text(c, 'TERROR', 98, 4.5, 1.45, 2.0, (240, 76, 56), rng, width=0.66, core=0.24, halo=12, halo_k=1.3,
               dead=(4,), dim=(5,))
    for x in (34, 66, 76, 120):
        rect(c, (84, 80, 76), x, 20, x + 1, 21.5)
    c.mul(1 + 0.13 * rng.standard_normal((h, w)))         # the fascia's rough, scorched paint
    _dirt(c, rng, 0.6, 0.88, 0.25)
    return c.result()


def _painted_flames(c, rng, x0, x1, ybase, hmax, a=0.7):
    """Flames painted along the foot of a sign or board, sun-faded and chipped: a soft ramp from dull red at the
    foot to ochre tips, no outline."""
    xs = np.arange(c.W) / c.ss
    n = fbm(c.W, 1, 12, 3, rng)[0]
    ht = hmax * (0.35 + 0.65 * n) * (0.55 + 0.45 * np.abs(np.sin(xs * 0.6))) ** 1.5
    Y = np.arange(c.H)[:, None] / c.ss
    inside = ((xs >= x0) & (xs < x1))[None, :] * (Y < ybase)
    fl = blur(np.clip((Y - (ybase - ht[None, :])) * 1.2, 0, 1) * inside, 3)
    tt = np.clip((ybase - Y) / np.maximum(ht[None, :], 1), 0, 1)
    c.over(ramp(tt, [(0, (160, 50, 30)), (0.6, (196, 110, 46)), (1, (210, 170, 86))]),
           fl * a * (1 - 0.5 * stretch(fbm(c.W, c.H, 26, 3, rng), 0.5, 0.75)))


def _gingham(pw, ph, a=(196, 70, 60), b=(226, 214, 196), p=4.0):
    """Red and white check tablecloth (ph, pw, 3), the rows foreshortened."""
    Y, X = np.mgrid[0:ph, 0:pw].astype(float)
    t = ((np.floor(X / p) % 2) + (np.floor(Y * 1.6 / p) % 2)) / 2
    return ramp(t, [(0, b), (0.5, tuple(mix(col(a), col(b), 0.45))), (1, a)])


@tex(22303, 'menu_pizza', kind='sign')
def menu_pizza():
    """Backlit PIZZA PALACE menu board: three faded pizza photos with names and prices (the SUPREME panel's lamp
    is dead), SLICE + SODA along the bottom, a CASH ONLY note taped to the corner."""
    w, h = 128, 64
    rng = R(303)
    c = Canvas(w, h, bg=(40, 36, 34))
    rect(c, (160, 50, 40), 2, 2, 126, 11)
    ptext(c, 'PIZZA PALACE', 64, 3, (240, 226, 196), font='big', align='center')

    def pie(top):
        def draw(pc):
            from scipy import ndimage
            cl = _gingham(36, 21)
            cl = np.stack([ndimage.gaussian_filter(cl[..., k], 0.7) for k in range(3)], -1)
            pc.over(cl, pc.mask().rect(0, 8, 36, 21).arr())
            cx, cy, rx, ry = 18, 11.5, 13, 7.2
            pc.over((40, 20, 14), blur(pc.mask().ellipse(cx - rx + 1, cy - ry + 3, cx + rx + 1, cy + ry + 3).arr(), 6) * 0.6)
            _soft(pc, pc.mask().ellipse(cx - rx, cy - ry + 1.6, cx + rx, cy + ry + 1.6).arr(), (130, 76, 36), rng, r=4)
            _soft(pc, pc.mask().ellipse(cx - rx, cy - ry, cx + rx, cy + ry).arr(), (200, 136, 66), rng, r=12, k=3,
                  light=0.6, hi=(240, 196, 124))
            inner = pc.mask().ellipse(cx - rx + 2.2, cy - ry + 1.4, cx + rx - 2.2, cy + ry - 1.2).arr()
            _soft(pc, inner, (196, 84, 40), rng, r=4, light=0.2, tex=0.3)
            _soft(pc, _blobs(pc, rng, cx, cy, rx - 3.5, ry - 2.2, 18, 1.4, 2.4, 0.6) * inner, (244, 206, 120), rng,
                  r=4, light=0.5, spec=0.4)
            for colr, num, rad, sp in top:
                _soft(pc, _blobs(pc, rng, cx, cy, rx - 4.2, ry - 2.6, num, rad * 0.85, rad, 0.6) * inner, colr, rng,
                      r=3, light=0.6, spec=sp, tex=0.1)
            for a in (0.4, 1.45, 2.5):
                pc.over((110, 50, 24), pc.mask().line([(cx - rx * math.cos(a), cy - ry * math.sin(a)),
                                                       (cx + rx * math.cos(a), cy + ry * math.sin(a))], 0.5).arr() * inner * 0.35)
        return draw
    items = (('CHEESE', '$1.99', []),
             ('PEPPERONI', '$2.49', [((140, 30, 24), 8, 2.1, 0.45)]),
             ('SUPREME', '$2.99', [((140, 30, 24), 5, 1.9, 0.35), ((60, 120, 44), 6, 1.2, 0.1), ((36, 30, 30), 6, 1.0, 0.25)]))
    panels = []
    for i, (name, price, top) in enumerate(items):
        x0 = 3 + i * 41
        rect(c, (236, 228, 204), x0, 13, x0 + 40, 52)
        sub(c, _photo(36, 21, rng, ((92, 64, 46), (60, 40, 30)), pie(top), fade=0.12), x0 + 2, 15)
        ptext(c, name, x0 + 20, 38, (124, 96, 80), align='center')
        ptext(c, price, x0 + 20, 44, (206, 52, 36), font='big', align='center')
        panels.append((x0, 13, x0 + 40, 52))
    rect(c, (206, 172, 80), 2, 54, 126, 62)
    ptext(c, 'SLICE + SODA  $2.99', 64, 56, (150, 56, 36), align='center')
    panels += [(2, 2, 126, 11), (2, 54, 126, 62)]
    c.mul(col((1.0, 0.96, 0.84)))
    _menu_light(c, panels, rng, dead=(2,))
    _frame(c, w, h, (92, 88, 82), 2)
    _taped_note(c, rng, 104, 4, 20, 13, ['CASH', 'ONLY'], tilt=0.06)
    c.mul(1 - 0.2 * stretch(fbm(c.W, c.H, 6, 4, rng), 0.55, 0.9))
    _dirt(c, rng, 0.62, 0.9, 0.18)
    return c.result()


@tex(22304, 'menu_taco', kind='sign')
def menu_taco():
    """TACO TERROR menu: faded photos of a taco, a burrito, nachos and chili with prices, painted flames along the
    bottom; the chili panel's lamp is dying and an OUT OF CHEESE note is taped by the nachos."""
    w, h = 128, 64
    rng = R(304)
    c = Canvas(w, h, bg=(36, 24, 22))
    rect(c, (120, 36, 26), 2, 2, 126, 11)
    ptext(c, 'MENU', 64, 3, (240, 206, 120), font='big', align='center', spacing=2)
    for x in (30, 82):
        rect(c, (200, 130, 64), x, 6, x + 16, 7, 0.6)

    def taco(pc):
        pc.over((30, 14, 10), blur(pc.mask().ellipse(2, 13, 19, 17).arr(), 5) * 0.6)
        _soft(pc, _blobs(pc, rng, 10.5, 6.5, 6.5, 2.5, 8, 1.4, 2.2), (120, 70, 40), rng, r=4, light=0.4, tex=0.3)
        _soft(pc, _blobs(pc, rng, 10.5, 5.5, 7.5, 2.5, 12, 1.5, 2.4), (150, 186, 70), rng, r=4, light=0.6, tex=0.25)
        _soft(pc, _blobs(pc, rng, 10.5, 6.5, 6, 2, 5, 1.0, 1.4), (200, 54, 36), rng, r=3, light=0.6, spec=0.3)
        _soft(pc, _blobs(pc, rng, 10.5, 7.5, 6.5, 1.5, 6, 0.6, 1.0), (246, 196, 70), rng, r=3, light=0.4)
        shell = pc.mask().ellipse(2, -0.5, 19, 16.5).arr() * pc.mask().rect(0, 8, 21, 17).arr()
        _soft(pc, shell, (226, 170, 72), rng, r=10, k=3, light=0.6, tex=0.3, hi=(246, 214, 134), cells=14)
        pc.over((150, 100, 40), blur(pc.mask().line([(3.5, 8.6), (17.5, 8.6)], 0.6).arr(), 2) * 0.5)

    def burrito(pc):
        pc.over((30, 14, 10), blur(pc.mask().ellipse(1, 11, 20, 16).arr(), 5) * 0.6)
        b = np.clip(pc.mask().poly([(2, 7), (15, 4), (18, 10), (5, 14)]).ellipse(1, 6.5, 6.5, 14.5).arr(), 0, 1)
        _soft(pc, b, (220, 190, 142), rng, r=12, k=3, light=0.6, tex=0.25, hi=(244, 228, 194))
        pc.over((150, 100, 56), np.clip(blur(speckle(pc.W, pc.H, 0.004, rng).astype(float), 3) * 3, 0, 1) * b)
        end = pc.mask().ellipse(13.5, 3.5, 19, 10.5).arr()
        _soft(pc, end, (130, 64, 36), rng, r=4, light=0.3, tex=0.35)
        _soft(pc, _blobs(pc, rng, 16.2, 7, 1.8, 2.2, 5, 0.6, 1.0) * end, (206, 70, 40), rng, r=2, light=0.3)

    def nachos(pc):
        pc.over((30, 14, 10), blur(pc.mask().ellipse(1, 11, 20, 17).arr(), 5) * 0.6)
        for k in range(9):
            x, y = 3 + (k * 7.3) % 15, 5 + (k % 3) * 2.6
            a = rng.uniform(0, 2 * math.pi)
            tri = pc.mask().poly([(x + 4 * math.cos(a + j * 2.09), y + 3 * math.sin(a + j * 2.09)) for j in range(3)]).arr()
            _soft(pc, tri, (226, 176, 74), rng, r=3, light=0.6, tex=0.2)
        _soft(pc, _blobs(pc, rng, 10, 8, 6, 2.5, 7, 1.0, 1.8), (236, 170, 40), rng, r=4, light=0.5, spec=0.5)

    def chili(pc):
        pc.over((30, 14, 10), blur(pc.mask().ellipse(1, 12, 20, 17).arr(), 5) * 0.6)
        bowl = np.clip(pc.mask().ellipse(1.5, 4, 19.5, 11).poly([(1.5, 7.5), (19.5, 7.5), (16, 15.5), (5, 15.5)]).arr(), 0, 1)
        _soft(pc, bowl, (220, 214, 200), rng, r=10, k=3, light=0.5, spec=0.3)
        top = pc.mask().ellipse(3, 4.8, 18, 9.8).arr()
        _soft(pc, top, (136, 46, 28), rng, r=4, light=-0.3, tex=0.35, spec=0.3)
        _soft(pc, _blobs(pc, rng, 10.5, 7.3, 5, 1.6, 6, 0.5, 0.9) * top, (236, 190, 80), rng, r=2, light=0.3)
        for k in range(2):
            pc.over((230, 226, 220), blur(pc.mask().line([(8 + k * 5, 4), (9 + k * 5, 1.5), (8 + k * 5, -1)], 0.8).arr(), 4) * 0.35)

    items = ((taco, 'TACO', '$.99'), (burrito, 'BURRITO', '$2.49'), (nachos, 'NACHOS', '$1.99'), (chili, 'CHILI', '$1.49'))
    panels = []
    for i, (fn, name, price) in enumerate(items):
        x0, y0 = 4 + (i % 2) * 62, 13 + (i // 2) * 21
        rect(c, (228, 212, 176), x0, y0, x0 + 58, y0 + 19)
        sub(c, _photo(21, 17, rng, ((66, 38, 28), (34, 20, 16)), fn, fade=0.06), x0 + 1, y0 + 1)
        ptext(c, name, x0 + 25, y0 + 3, (128, 84, 66))
        ptext(c, price, x0 + 25, y0 + 10, (204, 60, 34), font='big')
        panels.append((x0, y0, x0 + 58, y0 + 19))
    _painted_flames(c, rng, 2, 126, 62, 8, 0.8)
    panels += [(2, 2, 126, 11)]
    c.mul(col((1.0, 0.96, 0.85)))
    _menu_light(c, panels, rng, dim=(3,))
    _frame(c, w, h, (84, 62, 50), 2)
    _taped_note(c, rng, 2, 37, 26, 13, ['OUT OF', 'CHEESE'], tilt=-0.05)
    c.mul(1 - 0.2 * stretch(fbm(c.W, c.H, 6, 4, rng), 0.55, 0.9))
    _dirt(c, rng, 0.62, 0.9, 0.18)
    return c.result()


@tex(22305, 'food_tray', kind='sprite')
def food_tray():
    """Food court tray seen slightly from above: half-eaten burger, fries and a soda with a straw."""
    w = h = 32
    c = Canvas(w, h)
    poly(c, (120, 50, 20), [(3, 9), (29, 9), (31.5, 29), (0.5, 29)])
    poly(c, (210, 110, 40), [(4, 10), (28, 10), (30, 27.5), (2, 27.5)])
    poly(c, (180, 90, 30), [(5.5, 11.5), (26.5, 11.5), (28, 26), (4, 26)])
    poly(c, (240, 236, 226), [(12, 15), (27, 14), (28, 25), (13, 26)])
    for k in range(3):
        line(c, (200, 50, 40), [(13 + k * 5, 15), (14 + k * 5, 25)], 0.5, 0.7)
    # burger with a bite out of it
    bite = c.mask().circle(26.5, 15.5, 4).arr()
    bm = c.mask().ellipse(14, 15, 27, 24).arr() * (1 - bite)
    c.over((140, 70, 30), dilate(bm, 4) * (1 - bite))
    c.over((70, 120, 30), c.mask().ellipse(14, 18.5, 27, 23).arr() * (1 - bite))
    c.over((110, 60, 30), c.mask().ellipse(14.5, 19.5, 26.5, 23.5).arr() * (1 - bite))
    c.over((214, 150, 70), c.mask().ellipse(14.5, 15, 26.5, 21).arr() * (1 - bite))
    c.over((240, 200, 120), c.mask().ellipse(16.5, 16, 21, 18).arr() * (1 - bite))
    c.over((250, 210, 60), np.clip(dilate(bite, 3) - bite, 0, 1) * c.mask().ellipse(14, 15, 27, 24).arr() * 0.8)
    # fries
    poly(c, (120, 10, 10), [(5, 17), (12, 17), (11, 26), (6, 26)])
    for k in range(6):
        fx = 5.5 + k * 1.1
        rect(c, (250, 210, 60), fx, 12 + (k % 3), fx + 0.9, 19)
    poly(c, (210, 30, 30), [(5, 18), (12, 18), (11, 26), (6, 26)])
    rect(c, (250, 220, 70), 7.5, 20.5, 9.5, 22.5)
    # soda cup
    rect(c, (190, 30, 30), 18, 4, 26, 13)
    ell(c, (190, 30, 30), 18, 11, 26, 14)
    rect(c, (250, 250, 246), 19, 7, 25, 9)
    ell(c, (236, 232, 222), 17.5, 2, 26.5, 6)
    line(c, (250, 250, 250), [(23, 4), (24.5, 0.8)], 1.1)
    line(c, (220, 40, 40), [(23.4, 3.2), (24, 1.8)], 0.7)
    rect(c, (250, 210, 60), 22, 27, 23, 28.5)
    return px_outline(hard_alpha(c.result()), (40, 20, 10))


@tex(22306, 'foodcourt_floor')
def foodcourt_floor():
    """Cream terrazzo with 90s confetti flecks (teal, magenta, yellow, purple) and brass strips."""
    w = h = 64
    rng = R(306)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 3, rng), [(0, (180, 172, 158)), (1, (212, 204, 190))])
    agg = speckle(w, h, 0.25, rng)
    rgb[agg] *= rng.uniform(0.82, 1.1, agg.sum())[:, None]
    conf = [(30, 170, 170), (220, 50, 150), (240, 200, 40), (120, 70, 190), (40, 40, 44)]
    for i in range(120):
        cx, cy = rng.integers(0, 64, 2)
        colr = col(conf[int(rng.integers(0, len(conf)))])
        shape = int(rng.integers(0, 3))
        pts = [(0, 0)] + ([(0, 1)] if shape == 0 else [(1, 0)] if shape == 1 else [(1, 0), (0, 1), (1, 1)])
        for dx, dy in pts:
            rgb[(cy + dy) % 64, (cx + dx) % 64] = colr * rng.uniform(0.85, 1.05)
    brass = (x % 32 == 0) | (y % 32 == 0)
    rgb[brass] = col((170, 140, 70))
    grime = stretch(fbm(w, h, 3, 4, rng), 0.52, 0.82)
    rgb = mix(rgb, rgb * col((0.66, 0.6, 0.52)), grime * 0.7)
    return to_u8(rgb)


@tex(22307, 'counter_front')
def counter_front():
    """Fast-food counter front: red top band with a yellow pin line, brushed steel panels, kick plate."""
    w = h = 64
    rng = R(307)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 32, 2, rng, cy=1) * 0.6 + fbm(w, h, 2, 2, rng) * 0.4, [(0, (128, 130, 134)), (1, (172, 174, 178))])
    rgb[(x % 32 == 0)] *= 0.6
    rgb[(x % 32 == 1)] *= 1.2
    riv = ((x % 32 == 4) | (x % 32 == 28)) & ((y == 18) | (y == 52))
    rgb[riv] = col((210, 212, 216))
    rgb[np.roll(riv, 1, 0)] = col((70, 70, 74))
    rgb[:14] = ramp(fbm(w, h, 4, 2, rng), [(0, (176, 26, 30)), (1, (206, 40, 40))])[:14]
    rgb[0] = col((240, 120, 110))
    rgb[10:12] = col((250, 200, 40))
    rgb[13] = col((100, 14, 18))
    rgb[14] = col((60, 60, 64))
    rgb[56:] = col((48, 46, 46))
    rgb[56] = col((100, 100, 104))
    dent = stretch(fbm(w, h, 8, 2, rng), 0.7, 0.8)
    rgb[15:56] = mix(rgb[15:56], rgb[15:56] * 0.75, dent[15:56])
    grime = stretch(fbm(w, h, 3, 3, rng), 0.5, 0.85) * (y / 64.0)
    rgb = mix(rgb, rgb * col((0.6, 0.56, 0.5)), grime)
    return to_u8(rgb)


@tex(22308, 'neon_open', kind='sign')
def neon_open():
    """Neon OPEN sign: O and P still glow red, E and N are dead grey glass; the blue border flickers out."""
    w, h = 64, 32
    rng = R(308)
    c = Canvas(w, h, bg=(14, 12, 16))
    rrect(c, (26, 24, 30), 1, 1, 63, 31, 3)
    border = np.clip(rr_mask(c, 4, 4, 60, 28, 4) - rr_mask(c, 5, 5, 59, 27, 3.5), 0, 1)
    lit_b = border * c.mask().rect(0, 0, 40, 32).arr()
    c.over((60, 60, 80), border)
    glow(c, lit_b, (40, 90, 255), 8, 0.8)
    c.over((120, 170, 255), lit_b)
    x0 = 32 - text_size('OPEN', 2.3, 2.4)[0] / 2
    for i, ch in enumerate('OPEN'):
        m = stroke_text(c, ch, x0 + i * 6 * 2.3, 8, 2.3, 2.4, width=0.42)
        if i < 2:
            glow(c, m, (255, 30, 40), 8, 1.0)
            c.over((255, 60, 60), m)
            c.over((255, 210, 200), stroke_text(c, ch, x0 + i * 6 * 2.3, 8, 2.3, 2.4, width=0.16))
        else:
            c.over((90, 76, 80), m)
            c.over((140, 120, 124), stroke_text(c, ch, x0 + i * 6 * 2.3 - 0.3, 8 - 0.3, 2.3, 2.4, width=0.14))
    for x in (8, 56):
        line(c, (100, 100, 110), [(x, 0), (x, 4)], 0.6)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


# =====================================================================================
# STARLIGHT 6 cinema 22310-22329
# =====================================================================================

GOLD = [(0, (255, 250, 200)), (0.45, (250, 206, 70)), (1, (170, 100, 20))]


def _bulbs(c, pts, rng, dead=0.1, r=1.6):
    lit, off = c.mask(), c.mask()
    for (x, y) in pts:
        (off if rng.random() < dead else lit).circle(x, y, r)
    lm = lit.arr()
    glow(c, lm, (255, 220, 120), 6, 0.7)
    c.over((90, 70, 50), off.arr())
    c.over((255, 246, 200), lm)


def deco_star(c, cx, cy, r, rays=16, colr=(250, 206, 70)):
    md = c.mask()
    for i in range(rays):
        a = i * 2 * math.pi / rays
        md.line([(cx + r * 0.5 * math.cos(a), cy + r * 0.5 * math.sin(a)),
                 (cx + r * 1.25 * math.cos(a), cy + r * 1.25 * math.sin(a))], 0.8)
    c.over(colr, md.arr())
    poly(c, (60, 20, 10), star_pts(cx + 1, cy + 1, r, r * 0.42))
    poly(c, colr, star_pts(cx, cy, r, r * 0.42))
    poly(c, (255, 250, 210), star_pts(cx, cy, r * 0.55, r * 0.22))


@tex(22310, 'sign_starlight6', kind='sign')
def sign_starlight6():
    """Cinema marquee STARLIGHT 6: gold letters on red, art-deco sunburst star, a ring of bulbs (a few dead)."""
    w, h = 256, 64
    rng = R(310)
    c = Canvas(w, h, bg=_panel_bg(w, h, (160, 24, 34), (90, 10, 22), rng, 0.3))
    band = c.mask().rect(0, 0, w, 8).rect(0, h - 8, w, h).rect(0, 0, 8, h).rect(w - 8, 0, w, h).arr()
    c.over(vgrad(w, h, [(0, (120, 80, 20)), (0.5, (200, 150, 50)), (1, (110, 70, 20))]), band)
    c.over((60, 30, 10), c.mask().rect(8, 8, w - 8, 9).rect(8, 8, 9, h - 8).arr())
    pts = [(x, 4) for x in range(6, 252, 8)] + [(x, 60) for x in range(6, 252, 8)]
    pts += [(4, y) for y in range(14, 56, 8)] + [(252, y) for y in range(14, 56, 8)]
    _bulbs(c, pts, rng, 0.09)
    deco_star(c, 34, 32, 15)
    grad_text(c, 'STARLIGHT 6', 144, 12, 2.6, 4.4, GOLD, width=1.3, align='center', outline=(50, 10, 10), ow=1.4,
              shadow=(30, 4, 8), sd=(2, 2))
    _dirt(c, rng, 0.62, 0.9, 0.3)
    return c.result()


def _poster(seed, stops):
    return Canvas(64, 96, bg=vgrad(64, 96, stops)), R(seed)


def _poster_end(c, rng, frame=(70, 60, 40)):
    _frame(c, 64, 96, frame, 2)
    _dirt(c, rng, 0.62, 0.9, 0.3, 4)
    return c.result()


def _zombie(c, x, y, s, d, skin=(110, 140, 90)):
    md = c.mask()
    md.circle(x + d * 1.2 * s, y - 26 * s, 3.2 * s)
    md.poly([(x - 4 * s, y - 22 * s), (x + 4 * s, y - 22 * s), (x + 3 * s, y - 11 * s), (x - 3 * s, y - 11 * s)])
    md.line([(x - 2 * s, y - 11 * s), (x - 3 * s, y)], 2.6 * s).line([(x + 2 * s, y - 11 * s), (x + 3.5 * s, y - 1)], 2.6 * s)
    md.line([(x - 3 * s, y - 21 * s), (x + d * 10 * s, y - 19 * s)], 2.2 * s)
    md.line([(x + 3 * s, y - 21 * s), (x + d * 11 * s, y - 21 * s)], 2.2 * s)
    c.over((24, 12, 24), md.arr())
    circ(c, skin, x + d * 1.6 * s, y - 26.5 * s, 2.2 * s)
    circ(c, skin, x + d * 10.5 * s, y - 19 * s, 1.3 * s)
    circ(c, skin, x + d * 11.5 * s, y - 21 * s, 1.3 * s)
    circ(c, (255, 40, 30), x + d * 2.6 * s, y - 27 * s, 0.7 * s)


NCOL.update({t: 24 for t in range(22311, 22319)})


@tex(22311, 'poster_dusk_undead', kind='sign')
def poster_dusk_undead():
    """DUSK OF THE UNDEAD: zombies shambling out of a mall at sunset."""
    c, rng = _poster(311, [(0, (250, 160, 70)), (0.3, (220, 80, 80)), (0.55, (80, 30, 80)), (1, (16, 8, 20))])
    for i, t in enumerate(("WHEN THERE'S", 'NO MORE ROOM', 'AT THE MALL')):
        ptext(c, t, 32, 4 + i * 6, (255, 246, 220), align='center', shadow=(90, 20, 30))
    circ(c, (255, 220, 140), 47, 41, 11, 0.9)
    rect(c, (104, 50, 92), 2, 49, 62, 68)
    rect(c, (104, 50, 92), 22, 41, 42, 49)
    rect(c, (30, 10, 30), 24, 42, 40, 48)
    ptext(c, 'MALL', 32, 43, (255, 90, 170), align='center')
    rect(c, (70, 30, 64), 2, 49, 62, 50)
    for x in range(5, 60, 7):
        rect(c, (250, 210, 100), x, 54, x + 3, 58, 0.85)
    rect(c, (44, 16, 40), 0, 64, 64, 72)
    for (x, y, s, d) in ((9, 73, 1.1, 1), (24, 71, 0.95, -1), (37, 74, 1.2, 1), (51, 72, 1.0, -1), (60, 74, 1.1, -1)):
        _zombie(c, x, y, s, d)
    rect(c, (14, 6, 14), 0, 72, 64, 96)
    draw_text(c, 'DUSK', 32, 74, 2.3, 2.0, (220, 24, 24), width=1.25, align='center', outline=(255, 230, 200), ow=0.8,
              shadow=(0, 0, 0), sd=(1, 1))
    for x in (13, 24, 33, 47):
        rect(c, (200, 20, 20), x, 88, x + 1, 89 + (x % 3))
    ptext(c, 'OF THE UNDEAD', 32, 89, (255, 246, 220), align='center')
    return _poster_end(c, rng)


@tex(22312, 'poster_back_past', kind='sign')
def poster_back_past():
    """BACK TO THE PAST: a silver car leaves fire trails under a lightning bolt. SALE ENDS YESTERDAY!"""
    c, rng = _poster(312, [(0, (10, 10, 40)), (0.55, (50, 24, 80)), (0.75, (150, 60, 70)), (1, (30, 10, 30))])
    ptext(c, 'BACK TO THE', 32, 4, (255, 255, 255), align='center', shadow=(80, 0, 0))
    grad_text(c, 'PAST', 32, 10, 2.5, 2.3, [(0, (255, 250, 160)), (0.5, (255, 150, 30)), (1, (200, 30, 20))], width=1.3,
              italic=0.15, align='center', outline=(30, 10, 10), ow=0.9)
    bolt = c.mask().line([(46, 27), (40, 36), (45, 38), (36, 50), (41, 52), (30, 63)], 1.2).arr()
    glow(c, bolt, (120, 160, 255), 10, 1.0)
    c.over((230, 240, 255), bolt)
    md = c.mask()
    for k in range(-6, 7):
        md.line([(32 + k * 2, 58), (32 + k * 12, 96)], 0.5)
    c.over((200, 80, 140), md.arr() * c.mask().rect(0, 58, 64, 82).arr() * 0.5)
    for yy in (72.5, 75.5):
        pts = [(50, yy)] + [(50 + k * 1.5, yy - 1.4 - (k % 2) * 1.6 * (1 - k / 10)) for k in range(1, 10)] + [(64, yy)]
        poly(c, (250, 120, 20), pts + [(64, yy + 1.4), (50, yy + 1.2)])
        line(c, (255, 230, 100), [(50, yy + 0.2), (63, yy + 0.2)], 0.6)
    silver = vgrad(64, 96, [(0, (240, 242, 250)), (0.5, (160, 164, 176)), (1, (90, 92, 104))], 61, 74)
    poly(c, (30, 30, 40), [(6.5, 70.5), (13.5, 63.5), (30, 60.5), (44, 61.5), (52.5, 65.5), (52.5, 72.5), (6.5, 73.5)])
    poly(c, silver, [(7, 70), (14, 64), (30, 61), (44, 62), (52, 66), (52, 72), (7, 73)])
    poly(c, (40, 60, 110), [(17, 64), (29, 62), (38, 62.5), (36, 66), (16, 66)])
    line(c, (90, 92, 104), [(12, 68), (50, 68)], 0.5)
    for k in range(4):
        rect(c, (60, 60, 70), 41 + k * 2, 63.5, 42 + k * 2, 66)
    rect(c, (240, 40, 30), 50, 67, 52, 69)
    for wx in (16, 43):
        circ(c, (14, 14, 18), wx, 73, 3.6)
        circ(c, (190, 190, 200), wx, 73, 1.6)
    ptext(c, 'SALE ENDS', 32, 81, (255, 230, 120), align='center')
    ptext(c, 'YESTERDAY!', 32, 87, (255, 230, 120), align='center')
    return _poster_end(c, rng)


@tex(22313, 'poster_jawz4', kind='sign')
def poster_jawz4():
    """JAWZ 4: THE MALL - a huge shark fin circling the mall fountain. THIS TIME IT'S RETAIL."""
    c, rng = _poster(313, [(0, (120, 170, 190)), (0.6, (60, 100, 130)), (1, (20, 40, 60))])
    for x in (4, 22, 40, 58):
        rect(c, (150, 190, 205), x - 2, 26, x + 2, 66, 0.7)
    for x in (10, 28, 46):
        rect(c, (40, 70, 90), x, 36, x + 10, 54, 0.8)
        rect(c, (250, 220, 120), x + 1, 37, x + 9, 40, 0.6)
    ell(c, (120, 110, 96), 3, 57, 61, 79)
    ell(c, (190, 180, 160), 4, 56, 60, 77)
    water = ell(c, (40, 110, 190), 7, 58.5, 57, 75)
    c.over((150, 20, 30), c.mask().ellipse(22, 63, 46, 73).arr() * water * 0.45)
    rect(c, (150, 140, 120), 44, 46, 49, 64)
    rect(c, (190, 180, 160), 44, 46, 46, 64)
    ell(c, (190, 180, 160), 36, 43, 57, 49)
    for d in (-1, 1):
        line(c, (220, 240, 255), [(46.5, 42), (46.5 + d * 4, 36), (46.5 + d * 8, 42), (46.5 + d * 10, 52)], 0.7, 0.8)
    fin = [(11, 69), (13, 63), (16, 56), (20, 50), (25, 46), (31, 43.5), (29, 48), (28.5, 54), (30, 60), (33, 65), (37, 69)]
    m = c.mask().poly(fin).arr()
    c.over((16, 20, 26), dilate(m, 3))
    c.over((84, 94, 106), m)
    c.over((140, 152, 162), c.mask().line([(13, 66), (16, 58), (20, 52), (25, 47.5), (29, 45)], 1.2).arr() * m)
    ell(c, (230, 244, 255), 7, 67, 41, 72, 0.9)
    ell(c, (40, 110, 190), 11, 68, 37, 70.5)
    draw_text(c, 'JAWZ 4', 32, 3, 1.6, 2.7, (230, 30, 30), width=1.3, align='center', outline=(255, 255, 255), ow=0.8,
              shadow=(10, 20, 30), sd=(1, 1))
    ptext(c, 'THE MALL', 32, 24, (255, 255, 255), font='big', align='center', shadow=(10, 20, 30))
    ptext(c, 'THIS TIME', 32, 81, (255, 255, 255), align='center')
    ptext(c, "IT'S RETAIL", 32, 87, (255, 255, 255), align='center')
    return _poster_end(c, rng)


def _chrome_skull(c, cx, cy):
    chrome = vgrad(64, 96, [(0, (250, 252, 255)), (0.35, (150, 160, 180)), (0.5, (60, 64, 80)),
                            (0.6, (190, 196, 210)), (1, (70, 74, 90))], cy - 20, cy + 26)
    md = c.mask().ellipse(cx - 17, cy - 20, cx + 17, cy + 12).poly(
        [(cx - 14, cy + 4), (cx + 14, cy + 4), (cx + 10, cy + 18), (cx - 10, cy + 18)]).rect(cx - 9, cy + 16, cx + 9, cy + 26)
    m = md.arr()
    c.over((20, 20, 26), dilate(m, 4))
    c.over(chrome, m)
    poly(c, (20, 20, 26), [(cx, cy + 4), (cx - 3, cy + 10), (cx + 3, cy + 10)])
    for k in range(-3, 4):
        rect(c, (30, 30, 40), cx + k * 2.4 - 0.4, cy + 18, cx + k * 2.4 + 0.4, cy + 26)
    rect(c, (30, 30, 40), cx - 9, cy + 21.5, cx + 9, cy + 22.3)
    line(c, (255, 255, 255), [(cx - 11, cy - 14), (cx - 4, cy - 18)], 1.0, 0.8)


@tex(22314, 'poster_exterminator2', kind='sign')
def poster_exterminator2():
    """EXTERMINATOR 2: a chrome skull in black sunglasses. HE'LL BE BACK... AGAIN."""
    c, rng = _poster(314, [(0, (6, 6, 14)), (0.6, (40, 6, 12)), (1, (110, 16, 16))])
    glow(c, c.mask().circle(32, 42, 16).arr(), (255, 40, 30), 24, 0.6)
    ptext(c, "HE'LL BE BACK...", 32, 4, (230, 230, 240), align='center')
    ptext(c, 'AGAIN', 32, 10, (255, 60, 50), align='center')
    _chrome_skull(c, 32, 40)
    poly(c, (8, 8, 10), [(13, 31), (51, 31), (50, 38), (41, 40), (34, 35), (30, 35), (23, 40), (14, 38)])
    poly(c, (90, 90, 110), [(16, 32), (22, 32), (17, 36)], 0.8)
    poly(c, (90, 90, 110), [(37, 32), (43, 32), (38, 36)], 0.8)
    circ(c, (255, 40, 30), 46, 36.5, 1.0)
    glow(c, c.mask().circle(46, 36.5, 1.0).arr(), (255, 40, 30), 8, 1.0)
    ptext(c, 'EXTERMINATOR', 32, 70, (210, 220, 240), sy=2, align='center', shadow=(0, 0, 0))
    m = ptext(c, '2', 32, 81, (255, 60, 40), s=2, font='big', align='center')
    glow(c, m, (255, 40, 30), 8, 0.7)
    return _poster_end(c, rng, (50, 50, 56))


@tex(22315, 'poster_alienz', kind='sign')
def poster_alienz():
    """ALIENZ: a glowing egg cracking open in the dark. IN THE MALL NO ONE CAN HEAR YOU SHOP."""
    c, rng = _poster(315, [(0, (2, 4, 6)), (0.6, (6, 14, 14)), (1, (14, 30, 26))])
    ptext(c, 'ALIENZ', 32, 6, (220, 230, 220), sy=2, font='big', align='center', spacing=3)
    beams = c.mask()
    for k in range(-2, 3):
        beams.poly([(32 + k * 1.5, 46), (32 + k * 7 - 2, 18), (32 + k * 7 + 2, 18)])
    c.over((120, 255, 160), blur(beams.arr(), 4) * 0.35)
    ell(c, (20, 22, 14), 19.5, 41.5, 44.5, 71)
    c.over(vgrad(64, 96, [(0, (130, 140, 90)), (1, (50, 54, 34))], 42, 71), c.mask().ellipse(20, 42, 44, 70.5).arr())
    md = c.mask()
    for k in range(6):
        x0 = 23 + k * 3.5
        md.line([(x0, 50), (x0 + rng.uniform(-2, 2), 58), (x0 + rng.uniform(-2, 2), 68)], 0.5)
    c.over((40, 44, 26), md.arr())
    lips = c.mask().line([(26, 44), (32, 48), (38, 44)], 1.2).line([(32, 42), (32, 48)], 1.2).arr()
    glow(c, lips, (120, 255, 160), 8, 1.2)
    c.over((210, 255, 200), lips)
    ell(c, (20, 30, 22), 8, 68, 56, 76)
    c.over((120, 200, 160), blur(c.mask().rect(0, 66, 64, 76).arr(), 10) * 0.2)
    for i, t in enumerate(('IN THE MALL', 'NO ONE CAN HEAR', 'YOU SHOP')):
        ptext(c, t, 32, 77 + i * 6, (190, 210, 200), align='center')
    return _poster_end(c, rng, (40, 44, 44))


@tex(22316, 'poster_they_live', kind='sign')
def poster_they_live():
    """THEY LIVE... AGAIN: black and white city, sunglasses reflecting OBEY and BUY, red title."""
    c, rng = _poster(316, [(0, (200, 200, 200)), (0.6, (120, 120, 120)), (1, (40, 40, 40))])
    for i in range(9):
        x0 = i * 7 + int(rng.integers(0, 3))
        top = int(rng.integers(20, 40))
        rect(c, (60 + i % 3 * 20,) * 3, x0, top, x0 + 6, 76)
        for yy in range(top + 2, 74, 4):
            rect(c, (200, 200, 190), x0 + 1, yy, x0 + 2, yy + 1, 0.6)
            rect(c, (200, 200, 190), x0 + 4, yy, x0 + 5, yy + 1, 0.6)
    draw_text(c, 'THEY', 32, 3, 2.2, 2.3, (220, 20, 20), width=1.3, align='center', outline=(255, 255, 255), ow=0.7)
    ptext(c, 'LIVE...', 32, 21, (255, 255, 255), font='big', align='center', shadow=(0, 0, 0))
    for seg in ([(0, 44), (6, 44)], [(58, 44), (64, 44)], [(29, 44), (35, 44)]):
        line(c, (10, 10, 10), seg, 2.0)
    for x0 in (4, 34):
        rrect(c, (240, 240, 240), x0 - 1, 37, x0 + 27, 56, 4)
        rrect(c, (8, 8, 10), x0, 38, x0 + 26, 55, 3)
        poly(c, (60, 60, 66), [(x0 + 2, 39), (x0 + 8, 39), (x0 + 2, 46)], 0.8)
    ptext(c, 'OBEY', 17, 43, (255, 255, 255), font='big', align='center')
    ptext(c, 'BUY', 47, 43, (255, 255, 255), font='big', align='center')
    draw_text(c, 'AGAIN', 32, 75, 1.95, 2.2, (220, 20, 20), width=1.3, align='center', outline=(255, 255, 255), ow=0.7)
    return _poster_end(c, rng, (30, 30, 30))


def _skeleton(c, x, y, s, d, colr=(232, 222, 190)):
    md = c.mask()
    md.circle(x, y - 13 * s, 1.8 * s)
    md.line([(x, y - 11 * s), (x, y - 5 * s)], 0.8 * s)
    for k in range(3):
        md.line([(x - 2 * s, y - 10 * s + k * 1.6 * s), (x + 2 * s, y - 10 * s + k * 1.6 * s)], 0.5 * s)
    md.line([(x, y - 5 * s), (x - 2 * s, y)], 0.8 * s).line([(x, y - 5 * s), (x + 2 * s, y)], 0.8 * s)
    md.line([(x - 2 * s, y - 10 * s), (x + d * 3 * s, y - 13 * s), (x + d * 3.5 * s, y - 17 * s)], 0.7 * s)
    md.line([(x + d * 3.5 * s, y - 13 * s), (x + d * 3.5 * s, y - 21 * s)], 0.5 * s)
    c.over(colr, md.arr())
    rect(c, (20, 10, 10), x - 1 * s, y - 13.5 * s, x - 0.3 * s, y - 12.6 * s)
    rect(c, (20, 10, 10), x + 0.3 * s, y - 13.5 * s, x + 1 * s, y - 12.6 * s)


@tex(22317, 'poster_army_dukeness', kind='sign')
def poster_army_dukeness():
    """ARMY OF DUKENESS: a chainsaw-handed hero against a skeleton army. SHOP SMART."""
    c, rng = _poster(317, [(0, (255, 200, 80)), (0.35, (230, 90, 30)), (0.7, (110, 20, 20)), (1, (30, 6, 8))])
    ptext(c, 'SHOP SMART', 32, 4, (255, 255, 230), align='center', shadow=(110, 20, 10))
    circ(c, (255, 240, 200), 32, 28, 12, 0.9)
    for (x, y, s, d) in ((6, 72, 1.0, 1), (14, 68, 0.8, 1), (50, 68, 0.8, -1), (58, 72, 1.0, -1),
                         (22, 74, 1.1, 1), (43, 74, 1.1, -1)):
        _skeleton(c, x, y, s, d)
    poly(c, (40, 10, 10), [(0, 76), (16, 70), (32, 66), (48, 70), (64, 76), (64, 96), (0, 96)])
    md = c.mask()
    md.circle(32, 31, 3.6).poly([(27, 35), (37, 35), (36, 50), (28, 50)])
    md.line([(30, 50), (26, 66)], 3.4).line([(34, 50), (38, 66)], 3.4)
    md.line([(36, 36), (41, 30), (42, 25)], 2.6).rect(38.5, 19, 46, 27)
    md.poly([(40.5, 20), (45.5, 20), (46.5, 13), (45, 10.5), (43, 10.5), (41.5, 13)])
    md.line([(28, 37), (24, 44), (20, 50)], 2.6).line([(16, 46), (28, 56)], 1.6)
    md.poly([(28, 29), (32, 26.5), (36, 29), (35, 31), (29, 31)])
    c.over((10, 4, 6), md.arr())
    for k in range(4):
        circ(c, (255, 220, 160), 46.6 - k * 0.1, 12.5 + k * 2, 0.45, 0.9)
        circ(c, (255, 220, 160), 41.2 + k * 0.05, 13 + k * 2, 0.45, 0.6)
    ptext(c, 'ARMY OF', 32, 76, (255, 255, 230), align='center')
    draw_text(c, 'DUKENESS', 32, 82, 1.2, 1.6, (255, 220, 60), width=1.3, align='center', outline=(60, 10, 10), ow=0.7)
    return _poster_end(c, rng)


@tex(22318, 'poster_robopig', kind='sign')
def poster_robopig():
    """ROBOPIG: a cyborg pig police officer. PART PIG. PART MACHINE. ALL COP."""
    c, rng = _poster(318, [(0, (20, 30, 60)), (0.6, (40, 50, 80)), (1, (10, 12, 24))])
    glow(c, c.mask().circle(4, 26, 4).arr(), (255, 30, 30), 30, 0.8)
    glow(c, c.mask().circle(60, 26, 4).arr(), (40, 80, 255), 30, 0.8)
    grad_text(c, 'ROBOPIG', 32, 3, 1.35, 2.1, CHROME, width=1.3, align='center', outline=(10, 10, 30), ow=0.9)
    steel = vgrad(64, 96, [(0, (210, 220, 240)), (0.5, (110, 124, 150)), (1, (50, 58, 80))], 22, 74)
    pink, pinkd = (240, 150, 160), (190, 90, 110)
    poly(c, (14, 16, 26), [(5, 75), (9, 61), (23, 56), (41, 56), (55, 61), (59, 75)])
    poly(c, steel, [(6, 75), (10, 62), (23, 57), (41, 57), (54, 62), (58, 75)])
    poly(c, (250, 210, 60), star_pts(44, 66, 3.6, 1.5))
    poly(c, (14, 16, 26), [(15, 31), (7, 18), (21, 25)])
    poly(c, (14, 16, 26), [(49, 31), (57, 18), (43, 25)])
    poly(c, pinkd, [(16, 29), (9, 20), (20, 25)])
    poly(c, pinkd, [(48, 29), (55, 20), (44, 25)])
    ell(c, pink, 19, 28, 45, 59)
    hm = np.clip(rr_mask(c, 16, 17, 48, 38, 9) + c.mask().rect(16, 28, 22, 49).rect(42, 28, 48, 49).arr(), 0, 1)
    c.over((14, 16, 26), dilate(hm, 4))
    c.over(steel, hm)
    rect(c, (230, 236, 250), 31, 18, 33, 28, 0.8)
    rect(c, (60, 68, 90), 22, 38, 23, 49, 0.8)
    rect(c, (60, 68, 90), 41, 38, 42, 49, 0.8)
    for (x, y) in ((19, 44), (45, 44)):
        circ(c, (60, 68, 90), x, y, 1.0)
    rect(c, (10, 10, 14), 18, 29, 46, 35)
    rect(c, (255, 40, 30), 26, 31, 38, 32.2)
    glow(c, c.mask().rect(26, 31, 38, 32.2).arr(), (255, 40, 30), 6, 0.9)
    ell(c, pinkd, 24.5, 41.5, 39.5, 51.5)
    ell(c, (250, 180, 186), 25, 42, 39, 51)
    ell(c, (120, 50, 60), 27.5, 44.5, 30.5, 48.5)
    ell(c, (120, 50, 60), 33.5, 44.5, 36.5, 48.5)
    line(c, (120, 50, 60), [(25, 54), (32, 55.5), (39, 54)], 0.8)
    poly(c, (250, 250, 236), [(24, 53), (26, 53), (25, 49)])
    poly(c, (250, 250, 236), [(38, 53), (40, 53), (39, 49)])
    for i, t in enumerate(('PART PIG.', 'PART MACHINE.', 'ALL COP.')):
        ptext(c, t, 32, 77 + i * 6, (220, 230, 250), align='center')
    return _poster_end(c, rng, (50, 54, 66))


@tex(22319, 'popcorn_machine', kind='sprite')
def popcorn_machine():
    """Red cinema popcorn cart: glass box full of popcorn, kettle, POPCORN header, spoked wheels."""
    w, h = 32, 64
    rng = R(319)
    c = Canvas(w, h)
    red, dark, gold = (204, 30, 36), (110, 14, 20), (236, 186, 60)
    for wx in (7, 25):
        circ(c, (24, 24, 26), wx, 57.5, 5)
        circ(c, (110, 110, 118), wx, 57.5, 3.8)
        for a in range(6):
            line(c, (40, 40, 44), [(wx, 57.5), (wx + 3.8 * math.cos(a), 57.5 + 3.8 * math.sin(a))], 0.6)
        circ(c, (210, 210, 216), wx, 57.5, 1.1)
    rect(c, dark, 3, 34, 29, 55)
    rect(c, red, 3.5, 34.5, 28.5, 54.5)
    rect(c, gold, 3, 34, 29, 36)
    rect(c, gold, 3, 53, 29, 55)
    rect(c, gold, 7, 39, 25, 50)
    rect(c, dark, 8, 40, 24, 49)
    poly(c, gold, star_pts(16, 44.5, 4, 1.7))
    rect(c, (40, 30, 30), 3, 13, 29, 34)
    inside = c.mask().rect(4.5, 14.5, 27.5, 34).arr()
    c.over((70, 40, 30), inside)
    pops = [c.mask() for _ in range(3)]
    for i in range(200):
        px, py = rng.uniform(4, 28), rng.uniform(22, 34)
        if py > 24 + 3 * math.sin(px * 0.6):
            pops[int(rng.integers(0, 3))].circle(px, py, rng.uniform(0.8, 1.3))
    for colr, m in zip(((255, 250, 226), (250, 226, 140), (232, 190, 80)), pops):
        c.over(colr, m.arr() * inside)
    ell(c, (120, 120, 128), 10, 15.5, 22, 22)
    ell(c, (200, 200, 208), 10.5, 15.5, 21.5, 20.5)
    rect(c, (90, 90, 96), 15.5, 13, 16.5, 16)
    for k in range(5):
        circ(c, (255, 250, 226), 12 + k * 2, 16.5 + (k % 2), 1.0)
    poly(c, (255, 255, 255), [(6, 15), (9, 15), (5, 26), (5, 20)], 0.4)
    rect(c, gold, 3, 13, 4.5, 34)
    rect(c, gold, 27.5, 13, 29, 34)
    poly(c, dark, [(1.5, 13.5), (30.5, 13.5), (27.5, 5.5), (4.5, 5.5)])
    rect(c, red, 1, 6.5, 31, 13)
    rect(c, gold, 1, 12, 31, 13.5)
    ptext(c, 'POPCORN', 16, 7, (255, 230, 80), align='center')
    rect(c, gold, 15.4, 2, 16.6, 6)
    circ(c, gold, 16, 2.6, 1.6)
    return px_outline(hard_alpha(c.result()), (40, 8, 12))


@tex(22320, 'concession_counter')
def concession_counter():
    """Cinema concession counter: glass case of candy boxes over a padded red front with gold trim."""
    w = h = 64
    rng = R(320)
    c = Canvas(w, h, bg=(40, 10, 16))
    rect(c, (60, 16, 24), 0, 3, 64, 30)
    boxes = [(230, 200, 40), (40, 120, 200), (200, 40, 40), (250, 140, 30), (120, 60, 160), (60, 170, 80), (240, 240, 236)]
    for bx in (0, 32):
        rect(c, (200, 196, 190), bx, 17, bx + 32, 18)
        for row, (y0, y1) in enumerate(((7, 17), (20, 29))):
            for k in range(4):
                x0 = bx + 2 + k * 7.3
                colr = boxes[(k * 3 + row * 2 + bx // 32 * 5) % len(boxes)]
                rect(c, (20, 10, 10), x0 - 0.5, y0 - 0.5, x0 + 6.5, y1)
                rect(c, colr, x0, y0, x0 + 6, y1)
                rect(c, tuple(255 - v // 2 for v in colr), x0 + 1, y0 + 3, x0 + 5, y0 + 5)
                rect(c, (0, 0, 0), x0 + 5, y0, x0 + 6, y1, 0.3)
        rect(c, (200, 236, 250), bx, 3, bx + 32, 30, 0.07)
        poly(c, (230, 244, 250), [(bx + 5, 3), (bx + 9, 3), (bx + 1, 30), (bx - 3, 30)], 0.2)
        rect(c, (210, 210, 216), bx, 3, bx + 1, 30)
        rect(c, (120, 120, 128), bx + 31, 3, bx + 32, 30)
    rect(c, (30, 20, 20), 0, 0, 64, 3)
    rect(c, (90, 70, 60), 0, 0, 64, 1)
    rect(c, (190, 190, 198), 0, 30, 64, 33)
    rect(c, (240, 240, 246), 0, 30, 64, 31)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    tuft = 0.86 + 0.16 * np.cos((X % 16) / 16 * 2 * math.pi) * np.cos(((Y - 33) % 13) / 13 * 2 * math.pi)
    c.over(ramp(np.clip(tuft - 0.7, 0, 1) * 2.4, [(0, (110, 12, 20)), (1, (200, 34, 40))]), c.mask().rect(0, 33, 64, 60).arr())
    for yy in (39, 53):
        rect(c, (230, 180, 60), 0, yy, 64, yy + 1.5)
    for bx in (16, 48):
        poly(c, (230, 180, 60), star_pts(bx, 46, 4, 1.7))
    rect(c, (20, 14, 14), 0, 60, 64, 64)
    rect(c, (70, 60, 56), 0, 60, 64, 61)
    _dirt(c, rng, 0.56, 0.86, 0.4, 4)
    return c.result()


@tex(22321, 'box_office', kind='sign')
def box_office():
    """Ticket booth window: TICKETS header, blind half down, round speaking grille, brass money tray."""
    w = h = 64
    rng = R(321)
    c = Canvas(w, h, bg=_panel_bg(w, h, (120, 24, 34), (80, 14, 24), rng, 0.3))
    rect(c, (110, 70, 20), 5, 2, 59, 59)
    rect(c, (220, 176, 70), 6, 3, 58, 58)
    rect(c, (160, 20, 26), 8, 4, 56, 13)
    ptext(c, 'TICKETS', 32, 5, (255, 220, 90), font='big', align='center', shadow=(70, 6, 10))
    rect(c, (130, 90, 30), 8, 15, 56, 52)
    glass = c.mask().rect(9, 16, 55, 51).arr()
    c.over(vgrad(w, h, [(0, (50, 56, 66)), (1, (16, 18, 24))], 16, 51), glass)
    for yy in range(16, 33, 2):
        rect(c, (214, 200, 166), 9, yy, 55, yy + 1.4)
        rect(c, (150, 136, 104), 9, yy + 1.4, 55, yy + 2)
    rect(c, (110, 96, 70), 9, 32.5, 55, 34)
    line(c, (230, 220, 190), [(50, 34), (50, 40)], 0.5)
    circ(c, (230, 220, 190), 50, 40.5, 0.8)
    rect(c, (90, 80, 60), 10, 36, 32, 50)
    rect(c, (250, 246, 236), 11, 37, 31, 49)
    ptext(c, 'ADULT', 21, 38, (40, 30, 30), align='center')
    ptext(c, '4.50', 21, 44, (180, 20, 20), align='center')
    circ(c, (120, 110, 90), 43.5, 42.5, 5.6)
    circ(c, (200, 196, 186), 43.5, 42.5, 5)
    md = c.mask()
    for gy in range(-3, 4, 2):
        for gx in range(-3, 4, 2):
            if gx * gx + gy * gy < 14:
                md.rect(43 + gx, 42 + gy, 44 + gx, 43 + gy)
    c.over((40, 36, 30), md.arr())
    rect(c, (90, 60, 20), 20, 50, 44, 55)
    rect(c, (240, 200, 90), 20.5, 50.5, 43.5, 52)
    rect(c, (30, 20, 10), 23, 52.5, 41, 54)
    rect(c, (250, 220, 120), 5, 55, 59, 58)
    rect(c, (140, 100, 30), 5, 58, 59, 59)
    _dirt(c, rng, 0.66, 0.92, 0.15, 6)
    return c.result()


@tex(22322, 'cinema_carpet')
def cinema_carpet():
    """Red cinema carpet: gold diamond lattice with stars in the diamonds and dots at the crossings."""
    w = h = 64
    rng = R(322)
    base = ramp(fbm(w, h, 8, 3, rng) * 0.6 + rng.random((h, w)) * 0.4, [(0, (110, 14, 24)), (1, (150, 26, 36))])
    c = Canvas(w, h, bg=base)
    md = c.mask()
    for k in range(-4, 5):
        md.line([(k * 32 - 70, -70), (k * 32 + 70, 70)], 1.0).line([(k * 32 - 70, 70 + 64), (k * 32 + 70, -70 + 64)], 1.0)
    c.over((80, 8, 16), md.arr())
    stars, dots = c.mask(), c.mask()
    for dx in (-64, 0, 64):
        for dy in (-64, 0, 64):
            for (sx, sy) in ((16, 0), (48, 0), (0, 16), (32, 16), (16, 32), (48, 32), (0, 48), (32, 48)):
                stars.poly(star_pts(sx + dx, sy + dy, 5.5, 2.3))
            for (px, py) in ((0, 0), (32, 0), (16, 16), (48, 16), (0, 32), (32, 32), (16, 48), (48, 48)):
                dots.circle(px + dx, py + dy, 1.8)
    c.over((230, 180, 70), stars.arr())
    c.over((200, 150, 60), dots.arr())
    wear = stretch(fbm(c.W, c.H, 3, 3, rng), 0.5, 0.8)
    c.mul(1 - 0.35 * wear)
    return c.result()


@tex(22323, 'seat_backs')
def seat_backs():
    """A row of red velvet cinema seat backs seen from behind (16 px per seat), dark aisle below."""
    w, h = 64, 32
    rng = R(323)
    c = Canvas(w, h, bg=(16, 8, 10))
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    t = ((X % 16) - 2) / 12.0
    velvet = ramp(np.clip(0.25 + 0.75 * np.sin(np.clip(t, 0, 1) * math.pi), 0, 1), [(0, (70, 6, 14)), (1, (186, 28, 40))])
    velvet = velvet * (0.9 + 0.15 * np.repeat(np.repeat(fbm(w, h, 8, 2, rng), 4, 0), 4, 1))[..., None]
    for k in range(4):
        x0 = k * 16
        m = rr_mask(c, x0 + 2, 3, x0 + 14, 27, 4)
        c.over((40, 4, 10), dilate(m, 2))
        c.over(velvet, m)
        rect(c, (110, 12, 24), x0 + 3, 14, x0 + 13, 14.6)
        rect(c, (36, 34, 38), x0 + 3, 20, x0 + 13, 27)
        rect(c, (60, 58, 64), x0 + 3, 20, x0 + 13, 21)
        rect(c, (220, 180, 70), x0 + 6.5, 22.5, x0 + 9.5, 24)
    arms = c.mask()
    for k in range(5):
        arms.d.rounded_rectangle([(k * 16 - 2) * 4, 17 * 4, (k * 16 + 2) * 4 - 1, 28 * 4 - 1], radius=6, fill=255)
    c.over((30, 28, 30), arms.arr())
    c.over((70, 66, 70), arms.arr() * c.mask().rect(0, 17, 64, 18).arr())
    rect(c, (8, 4, 6), 0, 28, 64, 32)
    return c.result()


NCOL[22324] = 24


@tex(22324, 'movie_screen', kind='sign')
def movie_screen():
    """The screen: a black and white 1950s B-movie frame, a giant blob looming over a mall. THE BLOB ATE MY MALL!"""
    w, h = 256, 128
    rng = R(324)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (70, 70, 70)), (0.6, (150, 150, 150)), (1, (90, 90, 90))]))
    for k in (-1, 1):
        poly(c, (150, 150, 150), [(128 + k * 30, 100), (128 + k * 90, 0), (128 + k * 110, 0)], 0.25)
    rect(c, (20, 20, 20), 20, 70, 236, 101)
    rect(c, (140, 140, 140), 21, 71, 235, 100)
    rect(c, (100, 100, 100), 21, 71, 235, 76)
    for x in range(28, 230, 22):
        rect(c, (210, 210, 210), x, 82, x + 14, 98)
        rect(c, (60, 60, 60), x + 6, 82, x + 8, 98)
    rect(c, (30, 30, 30), 40, 57, 76, 71)
    rect(c, (210, 210, 210), 41, 58, 75, 70)
    rect(c, (30, 30, 30), 46, 70, 48, 72)
    rect(c, (30, 30, 30), 68, 70, 70, 72)
    ptext(c, 'MALL', 58, 60, (20, 20, 20), font='big', align='center')
    rect(c, (70, 70, 70), 0, 101, 256, 128)
    for x in range(0, 256, 20):
        line(c, (170, 170, 170), [(x, 106), (x - 6, 126)], 0.8)
    for cx in (40, 150, 200):
        poly(c, (30, 30, 30), [(cx - 13, 118), (cx - 12, 112), (cx - 6, 108), (cx + 6, 108), (cx + 11, 112), (cx + 14, 112), (cx + 14, 118)])
        rect(c, (180, 180, 180), cx - 5, 109, cx + 5, 112)
        for wx in (cx - 8, cx + 9):
            circ(c, (10, 10, 10), wx, 118, 2.6)
            circ(c, (200, 200, 200), wx, 118, 1.0)
    pts = []
    for i in range(48):
        a = i / 48 * 2 * math.pi
        r = 1 + 0.14 * math.sin(a * 3 + 1) + 0.08 * math.sin(a * 7)
        pts.append((190 + 70 * r * math.cos(a), 44 + 50 * r * math.sin(a)))
    blob = c.mask().poly(pts).line([(150, 70), (146, 82), (147, 92)], 6).line([(176, 78), (178, 92), (175, 100)], 7)
    blob = blob.line([(214, 82), (216, 99)], 8).arr()
    c.over((10, 10, 10), dilate(blob, 4))
    lit = 0.8 * relief(blob, 56, 14) + 0.4 * relief(blob, 10, 4)
    tone = np.clip(0.3 + 0.55 * lit + 0.15 * np.repeat(np.repeat(fbm(w, h, 8, 3, rng), 4, 0), 4, 1), 0, 1)
    c.over(ramp(tone, [(0, (14, 14, 14)), (0.5, (60, 60, 60)), (0.85, (130, 130, 130)), (1, (240, 240, 240))]), blob)
    for (px, s) in ((70, 1.0), (82, 0.9), (60, 0.8)):
        md = c.mask()
        md.circle(px, 112 - 9 * s, 1.6 * s).line([(px, 112 - 7 * s), (px - 1 * s, 112 - 3 * s)], 1.4 * s)
        md.line([(px - 1 * s, 112 - 3 * s), (px - 3 * s, 112)], 1.1 * s).line([(px - 1 * s, 112 - 3 * s), (px + 2 * s, 112)], 1.1 * s)
        md.line([(px, 112 - 7 * s), (px + 3 * s, 112 - 9 * s)], 1.0 * s).line([(px, 112 - 7 * s), (px - 3 * s, 112 - 5 * s)], 1.0 * s)
        c.over((10, 10, 10), md.arr())
    draw_text(c, 'THE BLOB', 70, 6, 2.4, 3.2, (250, 250, 250), width=1.35, italic=0.12, align='center', outline=(0, 0, 0),
              ow=1.4, shadow=(0, 0, 0), sd=(2.5, 2.5))
    draw_text(c, 'ATE MY MALL!', 70, 34, 1.55, 2.0, (230, 230, 230), width=1.3, italic=0.12, align='center',
              outline=(0, 0, 0), ow=1.2, shadow=(0, 0, 0), sd=(1.5, 1.5))
    grain = rng.normal(0, 1, (c.H // 4, c.W // 4))
    c.mul(1 + 0.08 * np.repeat(np.repeat(grain, 4, 0), 4, 1))
    for i in range(3):
        x = rng.uniform(0, 256)
        line(c, (220, 220, 220), [(x, 0), (x + rng.uniform(-3, 3), 128)], 0.4, 0.35)
    for i in range(20):
        circ(c, (230, 230, 230) if i % 2 else (10, 10, 10), rng.uniform(0, 256), rng.uniform(0, 128), rng.uniform(0.4, 1.0), 0.7)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    c.mul(1 - 0.55 * np.clip(((X - 128) / 150) ** 2 + ((Y - 64) / 90) ** 2, 0, 1))
    c.mul(col((1.04, 1.0, 0.92)))
    return c.result()


@tex(22325, 'stanchion', kind='sprite')
def stanchion():
    """Brass queue post with a ball top; a red velvet rope stub hangs from it ending in a brass snap."""
    w, h = 32, 64
    c = Canvas(w, h)
    X = np.arange(32)[None, :] * np.ones((64, 1))
    brass = ramp(np.clip(1 - np.abs(X - 14.6) / 3.0, 0, 1), [(0, (120, 80, 20)), (0.6, (220, 170, 60)), (1, (255, 240, 170))])
    ell(c, (100, 70, 20), 7, 57, 25, 63)
    ell(c, (220, 170, 60), 7.5, 57, 24.5, 61.5)
    ell(c, (255, 230, 150), 10, 57.5, 17, 59, 0.7)
    c.over(brass, c.mask().rect(14, 12, 18, 58).arr())
    rect(c, (230, 180, 70), 12.5, 11, 19.5, 13)
    circ(c, (150, 100, 30), 16, 8, 3.6)
    circ(c, (230, 180, 70), 16, 8, 3.0)
    circ(c, (255, 245, 200), 15, 7, 1.0)
    rope = [(18.5, 13)] + [(18.5 + 9 * t, 13 + 26 * t * t + 8 * t) for t in np.linspace(0.05, 1, 12)]
    line(c, (70, 6, 14), rope, 3.4)
    line(c, (180, 24, 36), rope, 2.4)
    line(c, (230, 80, 90), [(p[0] - 0.5, p[1]) for p in rope], 0.6, 0.8)
    rect(c, (200, 150, 50), 26, 46, 29, 50)
    line(c, (230, 180, 70), [(27.5, 50), (27.5, 54), (26, 55)], 1.0)
    circ(c, (200, 150, 50), 18.5, 13, 1.3)
    return px_outline(hard_alpha(c.result()), (40, 24, 10))


@tex(22326, 'projector', kind='sprite')
def projector():
    """Old film projector, side view: two reels, lamp house with a chimney, lens to the right, pedestal."""
    w = h = 64
    c = Canvas(w, h)
    dk, body, hi = (30, 34, 34), (66, 76, 72), (110, 124, 118)
    poly(c, dk, [(16, 63), (48, 63), (44, 59), (20, 59)])
    rect(c, dk, 28, 44, 36, 60)
    rect(c, body, 29, 44, 32, 60)
    for (cx, cy, r) in ((18, 14, 11.5), (44, 15, 10.5)):
        line(c, dk, [(cx, cy), (cx + (31 - cx) * 0.6, 30)], 2.4)
        circ(c, dk, cx, cy, r + 0.8)
        circ(c, (100, 108, 112), cx, cy, r)
        circ(c, (80, 54, 30), cx, cy, r * 0.72)
        circ(c, (110, 76, 44), cx, cy, r * 0.62, 0.6)
        for a in range(3):
            aa = a * 2 * math.pi / 3 + 0.4
            circ(c, (40, 44, 46), cx + r * 0.42 * math.cos(aa), cy + r * 0.42 * math.sin(aa), r * 0.2)
        circ(c, (200, 200, 206), cx, cy, 1.4)
    line(c, (60, 40, 24), [(18, 25.5), (24, 30)], 0.8)
    line(c, (60, 40, 24), [(44, 25.5), (39, 30)], 0.8)
    rrect(c, dk, 13, 28, 49, 46, 3)
    rrect(c, body, 14, 29, 48, 45, 2.5)
    rect(c, hi, 15, 29.5, 47, 31)
    rect(c, dk, 10, 30, 20, 44)
    rect(c, (90, 98, 96), 11, 31, 19, 43)
    for yy in range(33, 42, 2):
        rect(c, (30, 30, 30), 12, yy, 18, yy + 1)
    rect(c, dk, 12.5, 22, 17.5, 30)
    rect(c, (90, 98, 96), 13.2, 22, 16.8, 30)
    rect(c, dk, 11.5, 21, 18.5, 23)
    rect(c, dk, 47, 33, 58, 41)
    rect(c, (150, 156, 160), 48, 34, 57, 40)
    rect(c, (210, 214, 218), 48, 34.5, 57, 35.5)
    rect(c, dk, 57, 32, 61, 42)
    rect(c, (130, 180, 220), 58, 33, 60.5, 41)
    rect(c, (230, 240, 250), 58.5, 34, 59.5, 36)
    circ(c, (200, 40, 30), 22, 40, 1.2)
    circ(c, (190, 190, 196), 40, 41, 1.6)
    return px_outline(hard_alpha(c.result()), (14, 16, 16))


# =====================================================================================
# GAME OVER arcade 22330-22339
# =====================================================================================

def _block_text(c, text, x, y, cell, colours, gap=1):
    """The 5x7 font drawn as separate square blocks (an LED / pixel-font look); returns the mask."""
    m = pixfont.text_mask(text, 1)
    md = c.mask()
    for r, q in zip(*np.nonzero(m)):
        md.rect(x + q * cell, y + r * cell, x + (q + 1) * cell - gap, y + (r + 1) * cell - gap)
    bm = md.arr()
    t = np.clip((np.arange(c.H)[:, None] / c.ss - y) / (7 * cell), 0, 1) * np.ones((1, c.W))
    c.over(ramp(t, colours), bm)
    return bm


@tex(22330, 'sign_game_over', kind='sign')
def sign_game_over():
    """GAME OVER in glowing block-pixel neon, a joystick, INSERT COIN and a stack of quarters."""
    w, h = 256, 64
    rng = R(330)
    y, x = yy_xx(w, h)
    bg = np.ones((h, w, 3)) * col((14, 10, 24))
    bg[(x % 4 == 0) | (y % 4 == 0)] = col((24, 18, 40))
    c = Canvas(w, h, bg=bg)
    tw = pixfont.text_width('GAME OVER') * 4
    x0 = int(128 - tw / 2)
    m = pixfont.text_mask('GAME OVER', 1)
    sh = c.mask()
    for r, q in zip(*np.nonzero(m)):
        sh.rect(x0 + q * 4 + 2, 7 + r * 4 + 2, x0 + q * 4 + 5, 7 + r * 4 + 5)
    c.over((0, 140, 200), sh.arr() * 0.8)
    bm = _block_text(c, 'GAME OVER', x0, 7, 4, [(0, (255, 140, 230)), (0.5, (255, 50, 180)), (1, (150, 60, 255))])
    glow(c, bm, (255, 40, 180), 10, 0.7)
    # joystick
    ell(c, (20, 20, 24), 18, 50, 46, 58)
    ell(c, (60, 60, 70), 19, 49.5, 45, 56)
    line(c, (30, 30, 34), [(32, 52), (35, 41)], 2.6)
    circ(c, (110, 10, 60), 35.5, 40, 5)
    circ(c, (255, 40, 140), 35, 39.5, 4.3)
    circ(c, (255, 190, 230), 33.5, 38, 1.4)
    for bx, colr in ((50, (40, 200, 255)), (58, (255, 220, 40))):
        circ(c, (20, 20, 24), bx, 54, 3.2)
        circ(c, colr, bx, 53.4, 2.6)
    m2 = ptext(c, 'INSERT COIN', 128, 47, (255, 230, 60), font='big', align='center')
    glow(c, m2, (255, 200, 40), 6, 0.5)
    for k in range(4):
        ell(c, (120, 90, 20), 210, 54 - k * 3, 234, 59 - k * 3)
        ell(c, (240, 200, 70), 210, 53 - k * 3, 234, 58 - k * 3)
    circ(c, (120, 90, 20), 236, 47, 8.4)
    circ(c, (240, 200, 70), 236, 47, 7.6)
    circ(c, (200, 160, 40), 236, 47, 5.8)
    ptext(c, '25', 236, 45, (120, 80, 10), align='center')
    _frame(c, w, h, (60, 40, 90), 3)
    c.over((255, 60, 200), c.mask().rect(3, 3, 253, 4).rect(3, 60, 253, 61).arr() * 0.9)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


SPACE_ALIEN = ["..#.....#..", "...#...#...", "..#######..", ".##.###.##.", "###########", "#.#######.#", "#.#.....#.#", "...##.##..."]
SPACE_ALIEN2 = ["...##...", "..####..", ".######.", "##.##.##", "########", "..#..#..", ".#.##.#.", "#.#..#.#"]
GHOST = [".####.", "######", "#..#..", "######", "######", "#.##.#"]


def _scr_kong(c, x0, y0, w, h, rng):
    for k in range(4):
        yy = y0 + h - 4 - k * 8
        tilt = 1.5 if k % 2 else -1.5
        pts = [(x0 + 1, yy + tilt), (x0 + w - 1, yy - tilt)]
        line(c, (230, 40, 90), pts, 1.4)
        if k < 3:
            lx = x0 + (w - 8 if k % 2 == 0 else 6)
            for r in range(3):
                rect(c, (60, 200, 230), lx, yy - 7 + r * 2.5, lx + 4, yy - 6.4 + r * 2.5)
            rect(c, (60, 200, 230), lx, yy - 8, lx + 0.7, yy)
            rect(c, (60, 200, 230), lx + 3.3, yy - 8, lx + 4, yy)
    ell(c, (130, 70, 30), x0 + 2, y0 + 2, x0 + 10, y0 + 10)
    ell(c, (220, 170, 120), x0 + 4, y0 + 5, x0 + 8, y0 + 9)
    for k, bx in enumerate((x0 + 13, x0 + 22, x0 + 30)):
        circ(c, (200, 120, 40), bx, y0 + 9 + k * 8 + (k % 2) * 1, 1.6)
    bitmap(c, [".yy.", ".ss.", "rrrr", ".rr.", ".bb.", ".b.b"], x0 + 6, y0 + h - 10,
           {'y': (250, 220, 60), 's': (240, 190, 150), 'r': (230, 40, 30), 'b': (40, 80, 200)})
    ptext(c, '1UP', x0 + w - 13, y0 + 1, (255, 255, 255))


def _scr_pacpig(c, x0, y0, w, h, rng):
    md = c.mask()
    md.rect(x0 + 1, y0 + 1, x0 + w - 1, y0 + 2).rect(x0 + 1, y0 + h - 2, x0 + w - 1, y0 + h - 1)
    md.rect(x0 + 1, y0 + 1, x0 + 2, y0 + h - 1).rect(x0 + w - 2, y0 + 1, x0 + w - 1, y0 + h - 1)
    md.rect(x0 + 6, y0 + 7, x0 + 16, y0 + 9).rect(x0 + 22, y0 + 7, x0 + 32, y0 + 9).rect(x0 + 6, y0 + 22, x0 + 32, y0 + 24)
    c.over((40, 60, 255), md.arr())
    for yy in (y0 + 4, y0 + 15, y0 + 27):
        for xx in range(int(x0) + 5, int(x0 + w) - 4, 3):
            rect(c, (255, 220, 180), xx, yy, xx + 1, yy + 1)
    px, py = x0 + 12, y0 + 15.5
    circ(c, (255, 230, 40), px, py, 4.2)
    poly(c, (0, 0, 0), [(px, py), (px + 6, py - 3.5), (px + 6, py + 3.5)])
    poly(c, (255, 200, 40), [(px - 3.5, py - 2.5), (px - 2.5, py - 5.6), (px - 0.6, py - 3.6)])
    rect(c, (250, 150, 170), px - 2, py + 0.3, px + 0.5, py + 2)
    rect(c, (0, 0, 0), px - 1, py - 2.4, px, py - 1.4)
    for gx, colr in ((x0 + 24, (255, 40, 40)), (x0 + 30, (60, 240, 255))):
        bitmap(c, GHOST, gx - 3, int(py - 3), {'#': colr})
        rect(c, (255, 255, 255), gx - 2, py - 2, gx - 1, py - 1)
        rect(c, (255, 255, 255), gx + 1, py - 2, gx + 2, py - 1)


def _scr_invaders(c, x0, y0, w, h, rng):
    cols = [(240, 60, 240), (60, 240, 240), (80, 255, 80)]
    for r in range(3):
        for q in range(3):
            if r == 0:
                bitmap(c, SPACE_ALIEN2, x0 + 3 + q * 12, y0 + 2, {'#': cols[0]})
            else:
                bitmap(c, SPACE_ALIEN, x0 + 1 + q * 12, y0 + 2 + r * 8, {'#': cols[r]})
    for bx in (x0 + 5, x0 + 17, x0 + 29):
        rect(c, (80, 255, 80), bx, y0 + h - 9, bx + 6, y0 + h - 6)
        rect(c, (0, 0, 0), bx + 2, y0 + h - 7, bx + 4, y0 + h - 6)
    rect(c, (80, 255, 80), x0 + 16, y0 + h - 3, x0 + 23, y0 + h - 1)
    rect(c, (80, 255, 80), x0 + 19, y0 + h - 4, x0 + 20, y0 + h - 3)
    rect(c, (255, 255, 255), x0 + 19, y0 + h - 14, x0 + 20, y0 + h - 11)


def _scr_brawler(c, x0, y0, w, h, rng):
    sub(c, vgrad(int(w), int(h), [(0, (250, 120, 60)), (0.6, (120, 40, 90)), (1, (40, 20, 40))]), int(x0), int(y0))
    for k in range(5):
        rect(c, (30, 14, 34), x0 + k * 8, y0 + 12 + (k % 2) * 4, x0 + k * 8 + 6, y0 + h - 6)
    rect(c, (70, 50, 50), x0, y0 + h - 6, x0 + w, y0 + h)
    rect(c, (250, 220, 40), x0 + 2, y0 + 2, x0 + 16, y0 + 4)
    rect(c, (250, 220, 40), x0 + w - 13, y0 + 2, x0 + w - 2, y0 + 4)
    rect(c, (200, 30, 30), x0 + w - 16, y0 + 2, x0 + w - 13, y0 + 4)
    ptext(c, '99', x0 + w / 2, y0 + 1, (255, 255, 255), align='center')
    bitmap(c, ["..ss...", "..ss...", "wwwwww.", ".www.ss", ".www...", ".w.w...", "w...w..", "w...w.."],
           x0 + 7, y0 + h - 14, {'s': (240, 190, 150), 'w': (245, 245, 245)})
    rect(c, (230, 30, 30), x0 + 9, y0 + h - 14, x0 + 11, y0 + h - 13)
    bitmap(c, ["...gg..", "...ss..", "gggggg.", "ss.ggg.", "...ggg.", "...g.g.", "..g...g", "..g...g"],
           x0 + w - 15, y0 + h - 14, {'s': (200, 150, 110), 'g': (60, 160, 70)})


def _cabinet(seed, body, art, mq_bg, title, screen_fn):
    """Arcade cabinet, front view, 64x128 sprite: body x 8..56, marquee, glowing screen, control panel, coin door."""
    w, h = 64, 128
    rng = R(seed)
    c = Canvas(w, h)
    dark = tuple(int(v * 0.55) for v in body)
    rect(c, dark, 8, 2, 56, 126)
    rect(c, body, 10, 2, 54, 126)
    for x0 in (8, 54):
        rect(c, art, x0, 30, x0 + 2, 110)
        rect(c, tuple(min(255, v + 60) for v in art), x0, 40, x0 + 2, 46)
    mq = rect(c, mq_bg, 10, 6, 54, 24)
    title(c)
    glow(c, mq, (255, 255, 255), 4, 0.2)
    rect(c, (255, 255, 255), 10, 6, 54, 7, 0.4)
    rect(c, (14, 14, 16), 10, 24, 54, 66)
    rrect(c, (40, 40, 44), 12, 27, 52, 64, 3)
    scr = rr_mask(c, 14, 29, 50, 62, 3)
    c.over((4, 4, 8), scr)
    screen_fn(c, 14, 29, 36, 33, rng)
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    c.mul(np.where((Y.astype(int) % 2) == 1, 0.8, 1.0), scr)
    poly(c, (255, 255, 255), [(15, 30), (22, 30), (15, 37)], 0.18)
    glow(c, scr, (150, 200, 255), 6, 0.15)
    poly(c, dark, [(8, 67), (56, 67), (60, 80), (4, 80)])
    poly(c, body, [(9, 67.5), (55, 67.5), (58.5, 79), (5.5, 79)])
    rect(c, dark, 4, 79, 60, 83)
    line(c, (30, 30, 34), [(18, 77), (19, 71)], 1.6)
    circ(c, (200, 20, 30), 19, 70.5, 2.4)
    circ(c, (255, 140, 140), 18.4, 69.8, 0.7)
    for k, colr in enumerate(((240, 40, 40), (250, 220, 40), (40, 160, 250))):
        circ(c, (20, 20, 24), 33 + k * 7, 75, 2.2)
        circ(c, colr, 33 + k * 7, 74.5, 1.8)
    rect(c, (14, 14, 16), 10, 83, 54, 85, 0.5)
    rect(c, (60, 60, 66), 22, 90, 42, 112)
    rect(c, (130, 130, 138), 23, 91, 41, 111)
    for k, cx in enumerate((28, 36)):
        rect(c, (60, 20, 10), cx - 2.5, 94, cx + 2.5, 103)
        rect(c, (255, 150, 30), cx - 2, 94.5, cx + 2, 102.5)
        rect(c, (20, 20, 20), cx - 0.5, 96, cx + 0.5, 101)
        glow(c, c.mask().rect(cx - 2, 94.5, cx + 2, 102.5).arr(), (255, 140, 30), 4, 0.4)
    ptext(c, '25C', 32, 105, (40, 40, 44), align='center')
    rect(c, (14, 14, 16), 8, 118, 56, 126)
    rect(c, (40, 40, 44), 10, 118, 54, 119)
    _dirt(c, rng, 0.62, 0.9, 0.3, 4)
    return px_outline(hard_alpha(c.result()), (12, 10, 14))


for _t in (22331, 22332, 22333, 22334, 22335):
    NCOL[_t] = 24


@tex(22331, 'arcade_duke_kong', kind='sprite')
def arcade_duke_kong():
    """DUKE KONG cabinet: an ape on sloping girders throwing barrels at a tiny hero."""
    def title(c):
        ptext(c, 'DUKE', 32, 7, (255, 60, 40), font='big', align='center', outline=(255, 220, 60))
        ptext(c, 'KONG', 32, 16, (255, 60, 40), font='big', align='center', outline=(255, 220, 60))
    return _cabinet(331, (176, 30, 30), (250, 200, 40), (20, 30, 110), title, _scr_kong)


@tex(22332, 'arcade_pac_pig', kind='sprite')
def arcade_pac_pig():
    """PAC-PIG cabinet: a round yellow pig chomping dots, chased by ghosts."""
    def title(c):
        ptext(c, 'PAC-PIG', 32, 11, (255, 230, 40), font='big', align='center', shadow=(200, 60, 120))
    return _cabinet(332, (220, 180, 30), (40, 60, 220), (14, 14, 30), title, _scr_pacpig)


@tex(22333, 'arcade_space_invadukes', kind='sprite')
def arcade_space_invadukes():
    """SPACE INVADUKES cabinet: rows of pixel aliens over shields and a laser cannon."""
    def title(c):
        ptext(c, 'SPACE', 32, 8, (255, 255, 255), font='big', align='center', shadow=(120, 40, 200))
        ptext(c, 'INVADUKES', 32, 17, (80, 255, 80), align='center')
    return _cabinet(333, (40, 38, 46), (160, 60, 220), (30, 10, 50), title, _scr_invaders)


@tex(22334, 'arcade_street_brawler', kind='sprite')
def arcade_street_brawler():
    """STREET BRAWLER cabinet: two fighters squaring up at sunset, health bars and the round timer."""
    def title(c):
        ptext(c, 'STREET', 32, 7, (255, 220, 40), font='big', align='center', shadow=(200, 20, 20))
        ptext(c, 'BRAWLER', 32, 16, (255, 220, 40), font='big', align='center', shadow=(200, 20, 20))
    return _cabinet(334, (40, 70, 170), (230, 40, 40), (90, 10, 20), title, _scr_brawler)


def _plush(c, x, y, r, colr):
    dark = tuple(int(v * 0.6) for v in colr)
    circ(c, dark, x - r * 0.75, y - r * 0.75, r * 0.45)
    circ(c, dark, x + r * 0.75, y - r * 0.75, r * 0.45)
    circ(c, dark, x, y, r + 0.5)
    circ(c, colr, x, y, r)
    rect(c, (20, 20, 20), x - r * 0.45, y - r * 0.2, x - r * 0.45 + 0.8, y + r * 0.2 + 0.4)
    rect(c, (20, 20, 20), x + r * 0.45 - 0.8, y - r * 0.2, x + r * 0.45, y + r * 0.2 + 0.4)
    ell(c, (250, 230, 210), x - r * 0.35, y + r * 0.15, x + r * 0.35, y + r * 0.65)


DUKE_DOLL = ["...yyyy...",
             "..yyyyyy..",
             "..ssssss..",
             "..kkkkkk..",
             "..ssssss..",
             "...ssss...",
             ".ssrrrrss.",
             "sssrrrrsss",
             "ss.rrrr.ss",
             "ss.rrrr.ss",
             "s..rrrr..s",
             "...bbbb...",
             "...bb.bb..",
             "...bb.bb..",
             "..kkk.kkk."]


@tex(22335, 'claw_machine', kind='sprite')
def claw_machine():
    """THE CLAW crane machine full of plush toys - with a tiny blond muscle hero doll in a red tank top and shades."""
    w, h = 64, 128
    rng = R(335)
    c = Canvas(w, h)
    body, dark = (200, 50, 160), (110, 20, 90)
    rect(c, dark, 5, 2, 59, 126)
    rect(c, body, 7, 2, 57, 126)
    rect(c, (20, 10, 40), 8, 4, 56, 17)
    m = ptext(c, 'THE CLAW', 32, 7, (255, 240, 80), font='big', align='center')
    glow(c, m, (255, 200, 40), 6, 0.5)
    _bulbs(c, [(x, 4.5) for x in range(10, 56, 5)], R(1), 0.1, 0.9)
    rect(c, (190, 194, 204), 7, 18, 57, 78)
    inside = c.mask().rect(9, 20, 55, 76).arr()
    c.over(vgrad(w, h, [(0, (150, 110, 200)), (1, (60, 30, 90))], 20, 76), inside)
    rect(c, (90, 90, 100), 9, 21, 55, 23)
    rect(c, (140, 140, 150), 30, 21, 38, 25)
    line(c, (200, 200, 210), [(34, 25), (34, 37)], 0.6)
    rect(c, (170, 170, 180), 31, 36, 37, 40)
    for d in (-1, 0, 1):
        line(c, (200, 200, 210), [(34 + d * 1.5, 40), (34 + d * 4, 44), (34 + d * 3, 47)], 0.9)
    rect(c, (200, 220, 240), 10, 56, 20, 76, 0.35)
    rect(c, (230, 240, 250), 10, 56, 20, 57, 0.7)
    cols = [(250, 130, 170), (100, 170, 250), (250, 220, 70), (120, 220, 120), (190, 120, 230), (250, 160, 60), (230, 230, 230)]
    pos = [(26, 70, 4.2), (34, 72, 4.6), (44, 70, 4.4), (51, 72, 4.0), (24, 63, 3.8), (31, 64, 4.0), (48, 63, 4.0),
           (38, 62, 3.6), (53, 64, 3.4), (28, 74, 3.6), (46, 75, 3.8)]
    for i, (px, py, r) in enumerate(pos):
        _plush(c, px, py, r, cols[i % len(cols)])
    dm = _ink(c, np.array([[k != '.' for k in r] for r in DUKE_DOLL]), 33, 57, 1, 1)
    c.over((20, 10, 20), dilate(dm, 4))
    bitmap(c, DUKE_DOLL, 33, 57, {'y': (250, 220, 60), 's': (236, 176, 120), 'k': (14, 14, 18), 'r': (220, 30, 30), 'b': (50, 80, 170)})
    c.over((40, 20, 40), c.mask().rect(9, 76, 55, 77).arr())
    poly(c, (255, 255, 255), [(12, 22), (18, 22), (10, 40), (10, 32)], 0.25)
    poly(c, (255, 255, 255), [(46, 22), (49, 22), (40, 44), (39, 40)], 0.15)
    rect(c, dark, 5, 78, 59, 88)
    rect(c, (240, 210, 60), 7, 79, 57, 87)
    line(c, (30, 30, 34), [(20, 85), (21, 80)], 1.4)
    circ(c, (230, 30, 40), 21, 79.8, 2.0)
    circ(c, (20, 20, 24), 42, 84, 2.6)
    circ(c, (40, 200, 80), 42, 83.4, 2.1)
    rect(c, (20, 10, 20), 12, 96, 30, 112)
    rect(c, (90, 90, 100), 12, 96, 30, 98)
    ptext(c, 'PUSH', 21, 104, (200, 200, 210), align='center')
    rect(c, (60, 20, 10), 41, 96, 48, 106)
    rect(c, (255, 150, 30), 41.5, 96.5, 47.5, 105.5)
    rect(c, (20, 20, 20), 44, 98, 45, 104)
    for k in range(3):
        poly(c, (250, 220, 70), star_pts(14 + k * 18, 118, 2.6, 1.1))
    rect(c, (20, 10, 20), 5, 122, 59, 126)
    _dirt(c, rng, 0.62, 0.9, 0.3, 4)
    return px_outline(hard_alpha(c.result()), (24, 8, 22))


@tex(22336, 'arcade_carpet')
def arcade_carpet():
    """Black arcade carpet with neon pink, cyan and yellow squiggles, triangles, rings and stars (seamless)."""
    w = h = 64
    rng = R(336)
    base = ramp(rng.random((h, w)) * 0.5 + fbm(w, h, 8, 2, rng) * 0.5, [(0, (8, 6, 14)), (1, (26, 22, 36))])
    c = Canvas(w, h, bg=base)
    neon = [(255, 50, 190), (40, 230, 255), (255, 230, 40), (140, 80, 255)]
    groups = [c.mask() for _ in neon]
    items = []
    for gy in range(5):
        for gx in range(5):
            items.append(((gx + rng.uniform(0.1, 0.9)) * 12.8, (gy + rng.uniform(0.1, 0.9)) * 12.8, (gx + 2 * gy) % 4,
                          int(rng.integers(0, 4)), rng.uniform(0, 6.3)))
    for (x, y, kind, ci, a) in items:
        g = groups[ci]
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                px, py = x + dx, y + dy
                if kind == 0:
                    g.line([(px + k * 1.6 - 5, py + 2 * math.sin(k * 1.3 + a)) for k in range(7)], 1.1)
                elif kind == 1:
                    g.line([(px + 4 * math.cos(a + k * 2.094), py + 4 * math.sin(a + k * 2.094)) for k in range(4)], 1.1)
                elif kind == 2:
                    g.circle(px, py, 3.2)
                    g.ellipse(px - 1.8, py - 1.8, px + 1.8, py + 1.8, 0)
                else:
                    g.poly(star_pts(px, py, 3.2, 1.3, rot=a))
    for colr, g in zip(neon, groups):
        c.over(colr, g.arr())
    wear = stretch(fbm(c.W, c.H, 3, 3, rng), 0.5, 0.8)
    c.mul(1 - 0.35 * wear)
    return c.result()


@tex(22337, 'prize_counter')
def prize_counter():
    """Arcade prize counter: PRIZES header, glass case of cheap toys with ticket prices, neon-striped front."""
    w = h = 64
    rng = R(337)
    c = Canvas(w, h, bg=(20, 14, 30))
    rect(c, (90, 30, 150), 0, 0, 64, 10)
    rect(c, (160, 80, 230), 0, 0, 64, 1)
    m = ptext(c, 'PRIZES', 32, 2, (255, 230, 60), font='big', align='center')
    glow(c, m, (255, 200, 40), 4, 0.4)
    for x in (6, 58):
        poly(c, (255, 230, 60), star_pts(x, 5, 3, 1.2))
    rect(c, (40, 20, 60), 0, 10, 64, 38)
    for bx in (0, 32):
        rect(c, (190, 190, 200), bx, 24, bx + 32, 25)
        ell(c, (250, 210, 40), bx + 3, 18, bx + 10, 24)
        circ(c, (250, 210, 40), bx + 9, 16.5, 2.4)
        poly(c, (250, 130, 30), [(bx + 11, 16), (bx + 13.5, 17), (bx + 11, 18)])
        for k in range(5):
            ell(c, (200, 200, 210), bx + 14, 16 + k * 1.5, bx + 21, 18.5 + k * 1.5)
            ell(c, (120, 120, 130), bx + 15, 16.8 + k * 1.5, bx + 20, 17.8 + k * 1.5)
        circ(c, (220, 30, 40), bx + 26, 20, 3)
        rect(c, (250, 250, 250), bx + 25.5, 11, bx + 26.5, 17)
        _plush(c, bx + 7, 34, 3.4, [(160, 100, 60), (250, 130, 170)][bx // 32])
        rect(c, (14, 14, 18), bx + 13, 33, bx + 23, 35)
        circ(c, (14, 14, 18), bx + 14.5, 34, 2.2)
        circ(c, (14, 14, 18), bx + 21.5, 34, 2.2)
        for k, colr in enumerate(((60, 200, 255), (255, 60, 190), (120, 255, 80))):
            circ(c, colr, bx + 26 + (k % 2) * 3, 36 - k * 2.2, 1.3)
        for (tx, txt) in ((bx + 4, '500'), (bx + 18, '99')):
            rect(c, (250, 250, 240), tx, 25, tx + ptw(txt) + 2, 30)
            ptext(c, txt, tx + 1, 25, (200, 20, 40))
        rect(c, (200, 236, 250), bx, 10, bx + 32, 38, 0.06)
        poly(c, (230, 244, 250), [(bx + 5, 10), (bx + 9, 10), (bx + 1, 38), (bx - 3, 38)], 0.2)
        rect(c, (200, 200, 210), bx, 10, bx + 1, 38)
    rect(c, (190, 190, 198), 0, 38, 64, 41)
    rect(c, (240, 240, 246), 0, 38, 64, 39)
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    zz = np.abs(((X + 8) % 16) - 8) / 8.0 * 4
    for yy, colr in ((46, (255, 50, 190)), (52, (40, 230, 255))):
        band = (np.abs(Y - (yy + zz)) < 0.8) & (Y > 41) & (Y < 60)
        c.over(colr, band.astype(float))
    rect(c, (10, 8, 14), 0, 60, 64, 64)
    rect(c, (50, 40, 60), 0, 60, 64, 61)
    _dirt(c, rng, 0.58, 0.88, 0.35, 4)
    return c.result()


@tex(22338, 'air_hockey', kind='sprite')
def air_hockey():
    """Air hockey table seen from above (floor sprite): rails, air holes, red centre line and circle, mallets, puck."""
    w, h = 64, 128
    c = Canvas(w, h)
    rrect(c, (16, 16, 20), 1, 1, 63, 127, 7)
    rrect(c, (50, 50, 60), 2, 2, 62, 126, 6)
    rrect(c, (180, 184, 196), 5, 5, 59, 123, 4)
    surf = rr_mask(c, 6, 6, 58, 122, 3.5)
    c.over((206, 232, 250), surf)
    md = c.mask()
    for yy in range(9, 121, 4):
        for xx in range(9, 57, 4):
            md.rect(xx, yy, xx + 1, yy + 1)
    c.over((120, 150, 180), md.arr() * surf)
    rect(c, (220, 30, 40), 6, 63, 58, 65)
    ring = np.clip(c.mask().circle(32, 64, 10).arr() - c.mask().circle(32, 64, 8.6).arr(), 0, 1)
    c.over((220, 30, 40), ring)
    for gy, sgn in ((6, 1), (122, -1)):
        cr = np.clip(c.mask().circle(32, gy, 13).arr() - c.mask().circle(32, gy, 11.6).arr(), 0, 1) * surf
        c.over((40, 90, 220), cr)
        rect(c, (10, 10, 12), 21, gy - 4 if sgn > 0 else gy + 1, 43, gy - 1 if sgn > 0 else gy + 4)
    rect(c, (40, 90, 220), 6, 30, 58, 31)
    rect(c, (40, 90, 220), 6, 97, 58, 98)
    for (mx, my) in ((26, 22), (36, 104)):
        circ(c, (110, 10, 20), mx + 0.6, my + 0.6, 5.2)
        circ(c, (220, 30, 40), mx, my, 5)
        circ(c, (160, 16, 28), mx, my, 2.6)
        circ(c, (255, 140, 140), mx - 0.8, my - 0.8, 1.2)
    circ(c, (10, 10, 12), 38, 72, 2.8)
    circ(c, (70, 70, 76), 37.4, 71.4, 0.9)
    return hard_alpha(c.result())


# =====================================================================================
# PET PANIC pet shop 22340-22349
# =====================================================================================

def _paw(c, x, y, s, colr, a=1.0):
    md = c.mask()
    md.ellipse(x - 5 * s, y - 2 * s, x + 5 * s, y + 6 * s)
    for (dx, dy) in ((-6, -5), (-2.2, -8.5), (2.2, -8.5), (6, -5)):
        md.ellipse(x + dx * s - 2 * s, y + dy * s - 2.5 * s, x + dx * s + 2 * s, y + dy * s + 2.5 * s)
    m = md.arr()
    c.over(colr, m * a)
    return m


@tex(22340, 'sign_pet_panic', kind='sign')
def sign_pet_panic():
    """PET PANIC: shaky lime letters, a paw print and a terrified cat with its fur standing on end."""
    w, h = 256, 64
    rng = R(340)
    c = Canvas(w, h, bg=_panel_bg(w, h, (34, 110, 50), (20, 70, 34), rng, 0.3))
    for i in range(14):
        _paw(c, rng.uniform(10, 246), rng.uniform(8, 56), 0.5, (50, 140, 66), 0.8)
    _paw(c, 30, 36, 2.0, (14, 40, 20))
    _paw(c, 28, 34, 2.0, (250, 240, 200))
    x0 = 128 - text_size('PET PANIC', 2.5, 4.6)[0] / 2
    for i, ch in enumerate('PET PANIC'):
        if ch == ' ':
            continue
        dy, rot = rng.uniform(-3.5, 3.5), rng.uniform(-0.2, 0.2)
        draw_text(c, ch, x0 + i * 6 * 2.5, 10 + dy, 2.5, 4.6, (190, 255, 90), width=1.4, italic=rot, outline=(10, 40, 16),
                  ow=1.6, shadow=(6, 24, 10), sd=(2, 2))
    md = c.mask()
    for (x, y, a) in ((60, 14, 2.6), (60, 34, 3.6), (196, 14, 0.5), (58, 24, 3.14), (198, 30, -0.3)):
        md.line([(x, y), (x + 6 * math.cos(a), y + 6 * math.sin(a))], 1.0)
    c.over((250, 250, 220), md.arr())
    # the scared cat
    cat, ink = (250, 150, 50), (40, 20, 10)
    top = [(214 + 26 * t, 47 - 19 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 15)]
    spikes = []
    for i, (px, py) in enumerate(top):
        t = i / 14
        nx, ny = -math.cos(t * math.pi) * 0.6, -1.0
        r = 4.5 if i % 2 else 0
        spikes.append((px + nx * r, py + ny * r))
    belly = [(240 - 26 * t, 51 - 9 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 12)]
    md = c.mask().poly(spikes + belly)
    for lx in (215, 220, 233, 238):
        md.rect(lx, 47, lx + 2.4, 58.5)
    tail = [(240, 44), (243, 36), (244, 26), (245, 16), (246, 12), (247, 16), (248, 26), (247.5, 36), (244, 46)]
    md.poly(tail)
    for k in range(6):
        yy = 16 + k * 5
        md.poly([(244.5, yy), (240.5, yy + 1.5), (244.5, yy + 3)]).poly([(247.5, yy + 1), (251.5, yy + 2.5), (247.5, yy + 4)])
    md.circle(207, 37, 8).poly([(199.5, 34), (200, 23), (206, 30)]).poly([(214.5, 34), (214, 23), (208, 30)])
    m = md.arr()
    c.over(ink, dilate(m, 6))
    c.over(cat, m)
    for (x0_, y0_) in ((218, 38), (224, 34), (230, 34), (236, 38)):
        line(c, (200, 100, 30), [(x0_, y0_), (x0_ + 0.5, y0_ + 6)], 1.0)
    for ex in (203.5, 210.5):
        circ(c, ink, ex, 35, 3.2)
        circ(c, (255, 255, 255), ex, 35, 2.8)
        rect(c, ink, ex - 0.5, 34.5, ex + 0.5, 35.5)
    ell(c, ink, 203.5, 39.5, 210.5, 45)
    ell(c, (200, 70, 90), 204.8, 41.5, 209.2, 44.6)
    poly(c, (255, 255, 255), [(204.5, 40), (206, 40), (205.2, 42.4)])
    poly(c, (255, 255, 255), [(208, 40), (209.5, 40), (208.8, 42.4)])
    for k in (-1, 1):
        line(c, (255, 255, 255), [(207 + k * 4, 39), (207 + k * 11, 37.5)], 0.5)
        line(c, (255, 255, 255), [(207 + k * 4, 40.5), (207 + k * 11, 41)], 0.5)
    _frame(c, w, h, (14, 50, 20), 3)
    _dirt(c, rng, 0.62, 0.9, 0.3)
    return c.result()


def _fish(c, x, y, s, colr, d=1, stripe=None):
    ell(c, colr, x - 2.5 * s, y - 1.3 * s, x + 2.5 * s, y + 1.3 * s)
    poly(c, colr, [(x - d * 2 * s, y), (x - d * 4.2 * s, y - 1.6 * s), (x - d * 4.2 * s, y + 1.6 * s)])
    if stripe:
        rect(c, stripe, x - 0.4 * s, y - 1.2 * s, x + 0.4 * s, y + 1.2 * s)
    rect(c, (10, 10, 20), x + d * 1.4 * s - 0.4, y - 0.6, x + d * 1.4 * s + 0.4, y + 0.2)


def _tank(c, rng, x0, y0, x1, y1, broken=False):
    rect(c, (14, 14, 18), x0, y0, x1, y1)
    rect(c, (30, 30, 36), x0, y0, x1, y0 + 3)
    rect(c, (230, 240, 250) if not broken else (60, 60, 64), x0 + 2, y0 + 3, x1 - 2, y0 + 3.6)
    gx0, gy0, gx1, gy1 = x0 + 1.5, y0 + 3.5, x1 - 1.5, y1 - 1
    glass = c.mask().rect(gx0, gy0, gx1, gy1).arr()
    if broken:
        c.over(vgrad(c.w, c.h, [(0, (40, 44, 50)), (1, (24, 26, 30))], gy0, gy1), glass)
    else:
        c.over(vgrad(c.w, c.h, [(0, (120, 210, 240)), (1, (24, 80, 150))], gy0, gy1), glass)
    gm = c.mask()
    for i in range(40):
        gm.circle(rng.uniform(gx0, gx1), rng.uniform(gy1 - 3, gy1), 0.9)
    c.over((150, 130, 100) if broken else (210, 160, 90), gm.arr() * glass)
    rect(c, (90, 70, 50), gx0, gy1 - 1, gx1, gy1)
    for k in range(3):
        px = gx0 + 3 + k * (gx1 - gx0 - 6) / 2
        colr = (110, 80, 40) if broken else (60, 170, 70)
        pts = [(px + math.sin(t * 2 + k) * 1.2, gy1 - t * (gy1 - gy0) * (0.35 if broken else 0.7)) for t in np.linspace(0, 1, 8)]
        line(c, colr, pts, 1.1)
    if broken:
        cr = c.mask()
        cx, cy = x0 + (x1 - x0) * 0.6, y0 + (y1 - y0) * 0.45
        for a in np.linspace(0, 2 * math.pi, 7)[:-1]:
            cr.line([(cx, cy), (cx + 5 * math.cos(a + 0.3), cy + 5 * math.sin(a + 0.3)),
                     (cx + 10 * math.cos(a), cy + 10 * math.sin(a))], 0.45)
        cr.ellipse(cx - 3, cy - 2.5, cx + 3, cy + 2.5)
        cr.ellipse(cx - 2.4, cy - 1.9, cx + 2.4, cy + 1.9, 0)
        c.over((220, 230, 236), cr.arr() * glass)
        rect(c, (250, 246, 230), x0 + 3, y1 - 8, x0 + 3 + ptw('SHARK') + 2, y1 - 2)
        ptext(c, 'SHARK', x0 + 4, y1 - 7, (200, 20, 20))
    else:
        fc = [(250, 140, 30), (250, 220, 60), (230, 50, 50), (60, 200, 240), (250, 250, 250)]
        for i in range(4):
            fx, fy = rng.uniform(gx0 + 5, gx1 - 5), rng.uniform(gy0 + 3, gy1 - 6)
            _fish(c, fx, fy, rng.uniform(0.8, 1.2), fc[int(rng.integers(0, len(fc)))], 1 if rng.random() < 0.5 else -1,
                  (250, 250, 250) if rng.random() < 0.4 else None)
        for i in range(4):
            circ(c, (220, 240, 255), gx1 - 3, gy1 - 4 - i * 4, 0.6, 0.8)
    poly(c, (255, 255, 255), [(gx0 + 1, gy0), (gx0 + 4, gy0), (gx0 + 1, gy0 + 8)], 0.25)


@tex(22341, 'aquarium_wall', kind='wall')
def aquarium_wall():
    """A wall of lit fish tanks on black stands (4 per row, 2 rows); one tank is cracked, dry and empty: SHARK."""
    w, h = 128, 64
    rng = R(341)
    c = Canvas(w, h, bg=(20, 22, 26))
    for row, (y0, y1) in enumerate(((1, 28), (33, 60))):
        for k in range(4):
            _tank(c, rng, k * 32 + 1, y0, k * 32 + 31, y1, broken=(row == 1 and k == 2))
        sy = y1
        rect(c, (40, 40, 46), 0, sy, w, sy + 4)
        rect(c, (80, 80, 90), 0, sy, w, sy + 1)
    _dirt(c, rng, 0.62, 0.9, 0.3, 4)
    return c.result()


@tex(22342, 'shark_fin', kind='sprite')
def shark_fin():
    """Grey shark dorsal fin cutting through water, with a foam ring (for the fountain or a flooded floor)."""
    w = h = 32
    c = Canvas(w, h)
    ell(c, (30, 90, 160), 1, 20, 31, 30)
    ring = np.clip(c.mask().ellipse(1, 20, 31, 30).arr() - c.mask().ellipse(4, 22, 28, 28.5).arr(), 0, 1)
    c.over((150, 200, 230), ring)
    fin = [(7, 25), (9, 19), (12, 13), (16, 8), (21, 4.5), (25, 3.5), (22, 8), (20.5, 14), (21, 20), (23, 25)]
    m = c.mask().poly(fin).arr()
    c.over((20, 24, 30), dilate(m, 3))
    c.over((96, 106, 118), m)
    c.over((150, 160, 170), c.mask().line([(9, 23), (12, 15), (16, 10), (21, 6)], 1.0).arr() * m)
    c.over((60, 66, 76), c.mask().line([(21, 9), (20.5, 15), (21.5, 22)], 1.2).arr() * m)
    ell(c, (240, 248, 255), 4, 23.5, 26, 27.5)
    ell(c, (40, 110, 180), 8, 24.5, 22, 26.5)
    return px_outline(hard_alpha(c.result()), (14, 30, 50))


@tex(22343, 'sign_bigger_tank', kind='sign')
def sign_bigger_tank():
    """Pet shop sign: YOU'RE GONNA NEED A BIGGER TANK, with two little shark fins."""
    w, h = 128, 32
    rng = R(343)
    c = Canvas(w, h, bg=_panel_bg(w, h, (200, 230, 246), (160, 200, 226), rng, 0.3))
    Y, X = np.mgrid[0:c.H, 0:c.W] / c.ss
    c.over((120, 170, 210), ((np.sin(X / 3.0 + Y * 0.2) > 0.85) & (Y > 26)).astype(float) * 0.7)
    ptext(c, "YOU'RE GONNA NEED", 64, 4, (20, 40, 100), font='big', align='center')
    ptext(c, 'A BIGGER TANK', 64, 13, (200, 20, 30), font='big', sy=2, align='center', shadow=(110, 130, 160))
    for fx in (6, 110):
        poly(c, (60, 70, 84), [(fx, 27), (fx + 3, 21), (fx + 7, 16), (fx + 6, 21), (fx + 7, 27)])
        rect(c, (240, 250, 255), fx - 2, 26.5, fx + 10, 27.5)
    _frame(c, w, h, (30, 60, 110), 2)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


@tex(22344, 'alien_egg_cage', kind='sprite')
def alien_egg_cage():
    """Small pet cage holding a leathery alien egg, half open and glowing; tag: EXOTIC PET - DO NOT FEED."""
    w = h = 64
    rng = R(344)
    c = Canvas(w, h)
    egg = c.mask().ellipse(20, 22, 44, 54).arr()
    c.over((30, 30, 18), dilate(egg, 4))
    c.over(vgrad(w, h, [(0, (150, 150, 100)), (1, (70, 66, 40))], 22, 54), egg)
    md = c.mask()
    for k in range(6):
        x0 = 23 + k * 3.6
        md.line([(x0, 34), (x0 + rng.uniform(-2, 2), 42), (x0 + rng.uniform(-2, 2), 52)], 0.5)
    c.over((60, 58, 34), md.arr() * egg)
    mouth = c.mask().ellipse(26, 22, 38, 30).arr()
    glow(c, mouth, (120, 255, 140), 12, 1.0)
    c.over((30, 60, 30), mouth)
    c.over((200, 255, 190), c.mask().ellipse(29, 24, 35, 28).arr())
    for pts in ([(26, 26), (21, 18), (25, 17), (30, 23)], [(38, 26), (43, 18), (39, 17), (34, 23)],
                [(29, 23), (31, 15), (34, 15), (35, 23)]):
        m2 = c.mask().poly(pts).arr()
        c.over((30, 30, 18), dilate(m2, 3))
        c.over((140, 140, 94), m2)
    bars = c.mask()
    for x in range(6, 60, 4):
        bars.rect(x, 12, x + 1, 54)
    bars.rect(5, 11, 59, 13).rect(5, 32, 59, 33.4).rect(5, 53, 59, 55)
    c.over((160, 166, 176), bars.arr())
    line(c, (160, 166, 176), [(22, 11), (24, 4), (40, 4), (42, 11)], 1.4)
    rect(c, (40, 40, 46), 3, 54, 61, 62)
    rect(c, (70, 70, 80), 3, 54, 61, 56)
    line(c, (200, 190, 150), [(28, 33), (24, 42)], 0.5)
    rect(c, (90, 80, 50), 8.5, 41.5, 55.5, 54.5)
    rect(c, (250, 240, 200), 9, 42, 55, 54)
    ptext(c, 'EXOTIC PET', 32, 43, (40, 40, 40), align='center')
    ptext(c, 'DO NOT FEED', 32, 49, (200, 20, 20), align='center')
    return px_outline(hard_alpha(c.result()), (16, 16, 20))


@tex(22345, 'bird_cage', kind='sprite')
def bird_cage():
    """Hanging dome bird cage with a red macaw on its perch."""
    w, h = 32, 64
    c = Canvas(w, h)
    brass = (210, 170, 70)
    ring = np.clip(c.mask().circle(16, 3.5, 2.6).arr() - c.mask().circle(16, 3.5, 1.4).arr(), 0, 1)
    c.over(brass, ring)
    line(c, brass, [(16, 6), (16, 11)], 0.9)
    # parrot
    ell(c, (200, 30, 30), 12, 22, 21, 36)
    circ(c, (210, 36, 36), 17, 22, 4)
    poly(c, (240, 230, 220), [(20, 20), (23, 22), (20.5, 25)])
    poly(c, (30, 30, 30), [(21, 23), (23, 22.5), (21.5, 26)])
    circ(c, (255, 255, 255), 17.5, 21, 1.4)
    rect(c, (10, 10, 10), 17.6, 20.6, 18.4, 21.4)
    poly(c, (40, 90, 220), [(11, 26), (16, 25), (17, 34), (13, 38)])
    poly(c, (250, 210, 40), [(12, 26), (15, 25.5), (14, 29)])
    poly(c, (200, 30, 30), [(13, 35), (17, 35), (15, 48), (13.5, 48)])
    poly(c, (40, 90, 220), [(14, 38), (16, 38), (15, 48)])
    rect(c, (130, 90, 50), 6, 37, 26, 38.5)
    rect(c, (60, 50, 40), 15, 36, 18, 37.5)
    bars = c.mask()
    for k in range(9):
        x = 4 + k * 3
        top = 18 - 7 * math.sin(math.pi * (x - 4) / 24) if 4 < x < 28 else 18
        bars.line([(16, 11), (x, top), (x, 52)], 0.7) if k in (0, 4, 8) else bars.line([(x, top), (x, 52)], 0.7)
    dome = [(4 + 24 * t, 18 - 7.5 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 16)]
    bars.line(dome, 1.0).rect(3.5, 30, 28.5, 31)
    c.over(brass, bars.arr())
    rect(c, (150, 110, 40), 2, 51, 30, 57)
    rect(c, (240, 200, 100), 2, 51, 30, 52.5)
    rect(c, (120, 90, 30), 5, 57, 27, 59)
    return px_outline(hard_alpha(c.result()), (30, 20, 10))


@tex(22346, 'kennel_wall')
def kennel_wall():
    """Stacked pet kennels (2x2, 32 px each) with barred doors; a dog nose pokes out of one, eyes glint in another."""
    w = h = 64
    rng = R(346)
    c = Canvas(w, h, bg=(40, 38, 36))
    for ky in range(2):
        for kx in range(2):
            x0, y0 = kx * 32, ky * 32
            rect(c, (150, 146, 134), x0 + 1, y0 + 1, x0 + 31, y0 + 31)
            rect(c, (190, 186, 172), x0 + 1, y0 + 1, x0 + 31, y0 + 2)
            rect(c, (100, 96, 88), x0 + 1, y0 + 30, x0 + 31, y0 + 31)
            rect(c, (14, 12, 12), x0 + 5, y0 + 8, x0 + 27, y0 + 28)
            idx = ky * 2 + kx
            if idx == 1:
                for ex in (12, 19):
                    circ(c, (250, 220, 80), x0 + ex, y0 + 15, 1.0)
            if idx == 2:
                ell(c, (70, 44, 26), x0 + 8, y0 + 9, x0 + 24, y0 + 27)
                ell(c, (50, 30, 18), x0 + 6, y0 + 11, x0 + 11, y0 + 21)
                ell(c, (50, 30, 18), x0 + 21, y0 + 11, x0 + 26, y0 + 21)
                circ(c, (240, 240, 230), x0 + 12.5, y0 + 15, 1.0)
                circ(c, (240, 240, 230), x0 + 19.5, y0 + 15, 1.0)
            bars = c.mask()
            for bx in range(6, 27, 3):
                bars.rect(x0 + bx, y0 + 8, x0 + bx + 1, y0 + 28)
            bars.rect(x0 + 5, y0 + 8, x0 + 27, y0 + 9).rect(x0 + 5, y0 + 27, x0 + 27, y0 + 28)
            bars.rect(x0 + 5, y0 + 17, x0 + 27, y0 + 18)
            c.over((200, 200, 206), bars.arr())
            rect(c, (90, 90, 96), x0 + 27, y0 + 15, x0 + 29, y0 + 21)
            if idx == 2:
                ell(c, (40, 26, 16), x0 + 10.5, y0 + 17.5, x0 + 21.5, y0 + 28.5)
                ell(c, (210, 160, 110), x0 + 11, y0 + 18, x0 + 21, y0 + 28)
                ell(c, (16, 12, 12), x0 + 13, y0 + 18, x0 + 19, y0 + 21.6)
                rect(c, (130, 120, 120), x0 + 14, y0 + 18.6, x0 + 15, y0 + 19.4)
                line(c, (60, 36, 24), [(x0 + 16, y0 + 21.5), (x0 + 16, y0 + 23.5)], 0.6)
                line(c, (60, 36, 24), [(x0 + 13.5, y0 + 24), (x0 + 16, y0 + 23.5), (x0 + 18.5, y0 + 24)], 0.6)
                ell(c, (230, 90, 110), x0 + 14.6, y0 + 24, x0 + 17.4, y0 + 28)
            label = {0: ('BITES', (200, 20, 20)), 1: ('KITTY', (30, 30, 30)), 2: ('MAX', (30, 30, 30)), 3: ('REX', (30, 30, 30))}[idx]
            lw = ptw(label[0]) + 2
            rect(c, (250, 246, 230), x0 + 16 - lw / 2, y0 + 2, x0 + 16 + lw / 2, y0 + 7)
            ptext(c, label[0], x0 + 16, y0 + 2, label[1], align='center')
    _dirt(c, rng, 0.58, 0.88, 0.4, 4)
    return c.result()


@tex(22347, 'pet_floor')
def pet_floor():
    """Green and cream vinyl tile floor (8 px tiles), mottled VCT chips, scuffs."""
    w = h = 64
    rng = R(347)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 8, 3, rng)
    green = ramp(n, [(0, (70, 130, 84)), (1, (100, 160, 110))])
    cream = ramp(n, [(0, (200, 194, 160)), (1, (230, 224, 190))])
    rgb = np.where((((x // 8) + (y // 8)) % 2 == 0)[..., None], green, cream)
    chips = speckle(w, h, 0.18, rng)
    rgb[chips] *= rng.uniform(0.86, 1.08, chips.sum())[:, None]
    rgb *= rng.uniform(0.95, 1.04, (8, 8))[y // 8, x // 8][..., None]
    rgb[(x % 8 == 0) | (y % 8 == 0)] *= 0.82
    grime = stretch(fbm(w, h, 3, 4, rng), 0.5, 0.82)
    rgb = mix(rgb, rgb * col((0.66, 0.62, 0.54)), grime * 0.7)
    for i in range(6):
        sx, sy = rng.integers(0, 64, 2)
        for k in range(int(rng.integers(3, 6))):
            rgb[(sy + k // 2) % 64, (sx + k) % 64] *= 0.6
    return to_u8(rgb)


# =====================================================================================
# Easter eggs and IRON PUMP GYM 22350-22359
# =====================================================================================

@tex(22350, 'mirror_redrum', kind='sign')
def mirror_redrum():
    """Restroom mirror with REDRUM scrawled across it in red lipstick; a cracked corner, smudges."""
    w = h = 64
    rng = R(350)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (150, 166, 176)), (0.55, (96, 112, 124)), (1, (60, 70, 80))]))
    rect(c, (70, 80, 90), 38, 12, 56, 58, 0.7)
    rect(c, (110, 124, 134), 39, 13, 55, 58, 0.7)
    rect(c, (60, 70, 80), 52, 32, 53, 36, 0.8)
    rect(c, (230, 236, 230), 10, 4, 30, 7, 0.6)
    for (x0, x1, a) in ((6, 14, 0.35), (16, 19, 0.25), (34, 40, 0.2)):
        poly(c, (240, 246, 250), [(x0, 3), (x1, 3), (x1 - 14, 61), (x0 - 14, 61)], a)
    md = c.mask()
    for i in range(5):
        cx, cy = rng.uniform(8, 56), rng.uniform(8, 56)
        md.ellipse(cx - 3, cy - 2, cx + 3, cy + 2)
    c.over((180, 186, 180), md.arr() * 0.25)
    cr = c.mask().line([(61, 44), (54, 49), (50, 56), (46, 61)], 0.45).line([(54, 49), (56, 61)], 0.45).line([(54, 49), (61, 52)], 0.45)
    c.over((230, 240, 245), cr.arr() * 0.9)
    x0 = 32 - text_size('REDRUM', 1.42, 2.8, 1, 0.1)[0] / 2
    m = draw_text(c, 'REDRUM', 32, 18, 1.42, 2.8, (200, 14, 36), width=1.05, italic=0.1, align='center',
                  jitter=0.08, seed=7, outline=(110, 6, 20), ow=0.5)
    c.over((250, 90, 110), stroke_text(c, 'REDRUM', x0 - 0.3, 17.6, 1.42, 2.8, 0.3, 0.1, 1, 0.08, 7) * 0.8)
    line(c, (200, 14, 36), [(7, 43), (20, 45), (40, 44), (57, 46)], 1.2)
    for (dx, dy) in ((14, 38), (37, 39), (50, 38)):
        line(c, (170, 10, 30), [(dx, dy), (dx + 0.3, dy + 5)], 0.8)
    _frame(c, w, h, (170, 172, 178), 3)
    return c.result()


NCOL[22351] = 24


@tex(22351, 'poster_magic_eye', kind='sign')
def poster_magic_eye():
    """Framed 'magic eye' random-dot stereogram (it really hides a sailboat) captioned IT'S A SAILBOAT!"""
    w, h = 64, 96
    rng = R(351)
    c = Canvas(w, h, bg=(244, 240, 230))
    sw, sh, P = 52, 62, 12
    yy, xx = yy_xx(sw, sh)
    depth = np.zeros((sh, sw), int)
    hull = (yy >= 38) & (yy < 46) & (np.abs(xx - 28) < 18 - (yy - 38) * 0.9)
    sail = (yy >= 10) & (yy < 37) & (xx >= 28) & (xx < 28 + (yy - 10) * 0.55 + 1)
    jib = (yy >= 16) & (yy < 37) & (xx < 27) & (xx > 27 - (yy - 16) * 0.5)
    mast = (xx == 27) & (yy >= 8) & (yy < 40)
    depth[hull | sail | jib | mast] = 3
    field = fbm(64, 64, 8, 2, rng)[:sh, :P] * 0.7 + rng.random((sh, P)) * 0.3
    val = np.zeros((sh, sw))
    for y in range(sh):
        for x in range(sw):
            val[y, x] = field[y, x] if x < P else val[y, x - P + depth[y, x]]
    stops = [(0, (30, 50, 160)), (0.25, (40, 180, 210)), (0.45, (70, 200, 100)), (0.6, (250, 220, 60)),
             (0.78, (250, 120, 40)), (1, (220, 40, 140))]
    sub(c, ramp(stretch(val), stops), 6, 6)
    rect(c, (40, 40, 44), 5, 5, 59, 6)
    rect(c, (40, 40, 44), 5, 5, 6, 69)
    ptext(c, "IT'S A", 32, 73, (30, 30, 40), font='big', align='center')
    ptext(c, 'SAILBOAT!', 32, 83, (200, 30, 60), font='big', align='center')
    _frame(c, w, h, (24, 24, 28), 2)
    _dirt(c, rng, 0.64, 0.92, 0.2, 4)
    return c.result()


@tex(22352, 'sign_shop_smart', kind='sign')
def sign_shop_smart():
    """Department sign: SHOP SMART - HOUSEWARES (an Army of Darkness nod; plain store type, no logo)."""
    w, h = 128, 32
    rng = R(352)
    c = Canvas(w, h, bg=_panel_bg(w, h, (246, 244, 236), (220, 216, 204), rng, 0.3))
    rect(c, (180, 20, 30), 0, 0, w, 3)
    rect(c, (180, 20, 30), 0, 29, w, 32)
    draw_text(c, 'SHOP SMART', 64, 4, 1.6, 2.1, (190, 20, 30), width=1.3, align='center', shadow=(120, 110, 100), sd=(1, 1))
    ptext(c, '- HOUSEWARES -', 64, 21, (30, 50, 120), font='big', align='center')
    for x in (6, 122):
        poly(c, (30, 50, 120), star_pts(x, 12, 3.4, 1.4))
    _frame(c, w, h, (90, 20, 26), 1)
    _dirt(c, rng, 0.62, 0.9, 0.3)
    return c.result()


@tex(22353, 'carbonite_slab', kind='sprite')
def carbonite_slab():
    """A grey-blue metal slab with a hero frozen in relief, hands raised; control lights on the side frames."""
    w, h = 64, 128
    rng = R(353)
    c = Canvas(w, h)
    frame = (60, 66, 78)
    poly(c, frame, [(4, 6), (8, 2), (56, 2), (60, 6), (60, 122), (56, 126), (8, 126), (4, 122)])
    slab = c.mask().poly([(10, 8), (13, 5), (51, 5), (54, 8), (54, 120), (51, 123), (13, 123), (10, 120)]).arr()
    md = c.mask()
    md.circle(32, 32, 7).ellipse(25, 38, 39, 44)
    md.poly([(22, 42), (42, 42), (40, 80), (24, 80)])
    md.line([(24, 44), (17, 34), (19, 22)], 5.0).line([(40, 44), (47, 34), (45, 22)], 5.0)
    md.ellipse(15, 16, 23, 24).ellipse(41, 16, 49, 24)
    for k in range(4):
        md.line([(16 + k * 2, 18), (15 + k * 2.4, 11)], 1.6).line([(42 + k * 2, 18), (41 + k * 2.4, 11)], 1.6)
    md.line([(28, 80), (26, 118)], 6.0).line([(36, 80), (39, 118)], 6.0)
    fig = md.arr()
    lit = 0.9 * relief(fig, 10, 3) + 0.3 * relief(slab, 6, 3)
    face = c.mask().ellipse(29, 34, 35, 38).arr() * 0.6 + c.mask().circle(29, 30, 1.2).circle(35, 30, 1.2).arr() * 0.5
    lit = lit - face * 0.6
    base = np.repeat(np.repeat(fbm(w, h, 4, 3, rng), 4, 0), 4, 1)
    tone = np.clip(0.45 + 0.45 * lit + 0.1 * base + fig * 0.08, 0, 1)
    c.over(ramp(tone, [(0, (34, 40, 54)), (0.45, (96, 108, 128)), (0.75, (150, 162, 180)), (1, (226, 234, 246))]), slab)
    for y in (10, 116):
        rect(c, (40, 44, 54), 12, y, 52, y + 1)
    for side in (5, 55):
        for k in range(5):
            colr = [(255, 40, 30), (60, 230, 80), (255, 190, 40), (60, 230, 80), (255, 40, 30)][k]
            rect(c, (20, 22, 28), side - 0.5, 40 + k * 7 - 0.5, side + 4.5, 40 + k * 7 + 3.5)
            rect(c, colr, side, 40 + k * 7, side + 4, 40 + k * 7 + 3)
        rect(c, (110, 116, 130), side, 82, side + 4, 98)
        for k in range(4):
            rect(c, (40, 44, 54), side, 84 + k * 4, side + 4, 85 + k * 4)
    return px_outline(hard_alpha(c.result()), (16, 18, 24))


@tex(22354, 'fedora_glasses', kind='sprite')
def fedora_glasses():
    """A black fedora and black sunglasses lying on the floor, seen slightly from above."""
    w, h = 64, 32
    c = Canvas(w, h)
    ell(c, (14, 14, 16), 2, 14, 42, 30)
    ell(c, (58, 58, 66), 3, 14.5, 41, 28.5)
    ell(c, (30, 30, 34), 4, 15.5, 40, 29)
    crown = np.clip(c.mask().ellipse(13, 3, 31, 11).poly([(13, 7), (31, 7), (34, 21), (10, 21)]).ellipse(10, 17, 34, 25).arr(), 0, 1)
    c.over((14, 14, 16), dilate(crown, 3))
    c.over((40, 40, 46), crown)
    c.over((64, 64, 74), crown * c.mask().poly([(13, 3), (17, 3), (15, 26), (10, 26)]).arr() * 0.7)
    band = crown * c.mask().rect(9, 16, 35, 20).arr()
    c.over((12, 12, 14), band)
    c.over((90, 90, 104), crown * c.mask().rect(9, 16, 35, 16.8).arr())
    line(c, (14, 14, 16), [(22, 4), (21.5, 9), (22, 14)], 1.0)
    line(c, (80, 80, 92), [(23, 5), (22.8, 9), (23.2, 13)], 0.6)
    for x0 in (42, 53):
        poly(c, (6, 6, 8), [(x0, 17), (x0 + 9, 17), (x0 + 8.5, 23), (x0 + 1, 24)])
        poly(c, (80, 84, 100), [(x0 + 1.5, 18), (x0 + 4, 18), (x0 + 2, 21)])
    line(c, (6, 6, 8), [(50.5, 18), (53.5, 18)], 1.0)
    line(c, (30, 30, 34), [(42, 17.5), (45, 12.5), (55, 12.5)], 0.8)
    line(c, (30, 30, 34), [(62, 17.5), (60, 13.5), (52, 13.5)], 0.8)
    return px_outline(hard_alpha(c.result()), (100, 100, 110))


@tex(22355, 'rose_box', kind='sprite')
def rose_box():
    """A long florist's box spilling red roses - and a shotgun barrel peeking out the other end."""
    w, h = 64, 32
    rng = R(355)
    c = Canvas(w, h)
    poly(c, (180, 170, 170), [(10, 8), (60, 4), (62, 9), (12, 14)])
    poly(c, (236, 228, 226), [(6, 14), (56, 9), (60, 22), (10, 28)])
    poly(c, (200, 190, 188), [(56, 9), (60, 22), (60, 23), (56, 11)])
    poly(c, (150, 210, 160), [(9, 13), (55, 8.5), (55.5, 10.5), (10, 15)])
    line(c, (200, 20, 40), [(30, 11.5), (34, 25.5)], 1.6)
    line(c, (200, 20, 40), [(8, 21), (58, 15.5)], 1.6)
    # shotgun barrels out of the far end
    line(c, (20, 20, 24), [(46, 12), (63, 9.5)], 3.4)
    line(c, (90, 92, 100), [(46, 11.2), (63, 8.7)], 0.7)
    circ(c, (6, 6, 8), 62.4, 9.7, 1.2)
    # roses and stems spilling out
    for (sx, sy, ex, ey) in ((14, 16, 2, 10), (16, 18, 3, 22), (18, 15, 9, 6), (15, 20, 6, 27)):
        line(c, (40, 110, 40), [(sx, sy), (ex, ey)], 0.9)
    for (lx, ly) in ((8, 12), (6, 22), (12, 8)):
        ell(c, (50, 140, 50), lx - 2, ly - 1, lx + 2, ly + 1.2)
    for (rx, ry, r) in ((3, 10, 3.0), (4, 22, 3.2), (9, 5.5, 2.8), (7, 27, 2.6)):
        circ(c, (110, 10, 24), rx, ry, r + 0.5)
        circ(c, (210, 30, 50), rx, ry, r)
        line(c, (130, 10, 30), [(rx - r * 0.5, ry), (rx, ry - r * 0.4), (rx + r * 0.4, ry + 0.2), (rx, ry + r * 0.4)], 0.6)
    return px_outline(hard_alpha(c.result()), (40, 20, 20))


@tex(22356, 'sign_iron_pump', kind='sign')
def sign_iron_pump():
    """IRON PUMP GYM: hot italic letters on diamond plate, a flexing arm, NO PAIN NO GAIN."""
    w, h = 256, 64
    rng = R(356)
    y, x = yy_xx(w, h)
    plate = ramp(fbm(w, h, 8, 2, rng), [(0, (54, 56, 60)), (1, (80, 82, 88))])
    a = ((x + y) % 8 == 0) & (((x // 4) + (y // 4)) % 2 == 0)
    b = ((x - y) % 8 == 0) & (((x // 4) + (y // 4)) % 2 == 1)
    plate[a | b] *= 1.35
    c = Canvas(w, h, bg=plate)
    rect(c, (200, 20, 20), 0, 52, w, 56)
    rect(c, (250, 200, 30), 0, 56, w, 58)
    # flexing arm
    skin, sd, ol = (236, 170, 120), (180, 110, 70), (40, 20, 10)
    arm = c.mask()
    arm.line([(4, 43), (40, 42)], 12).circle(40, 41, 6)
    arm.ellipse(12, 21, 38, 42)
    arm.line([(40, 42), (43, 17)], 10)
    arm.ellipse(34, 4, 52, 21)
    m = arm.arr() * c.mask().rect(3, 0, 256, 51).arr()
    c.over(ol, dilate(m, 6))
    c.over(skin, m)
    c.over(sd, np.clip(m - shift_mask(m, -8, -8), 0, 1))
    c.over(sd, c.mask().line([(14, 40), (24, 42), (36, 39)], 1.2).arr() * m)
    ell(c, (255, 222, 186), 18, 25, 28, 31, 0.9)
    for yy in (9.5, 13, 16.5):
        line(c, sd, [(36, yy), (44, yy - 0.3)], 0.9)
    line(c, sd, [(44, 7), (47, 12), (45, 18)], 0.9)
    circ(c, (200, 230, 255), 34, 21, 1.2)
    grad_text(c, 'IRON PUMP', 126, 7, 2.3, 4.6, [(0, (255, 250, 160)), (0.5, (255, 150, 30)), (1, (210, 30, 20))],
              width=1.4, italic=0.18, align='center', outline=(20, 10, 10), ow=1.6, shadow=(0, 0, 0), sd=(2.5, 2.5))
    rect(c, (20, 10, 10), 205, 9, 249, 43)
    rect(c, (200, 20, 20), 206, 10, 248, 42)
    ptext(c, 'GYM', 227, 16, (255, 255, 255), s=2, font='big', align='center', shadow=(90, 0, 0))
    ptext(c, 'NO PAIN NO GAIN', 126, 44, (250, 220, 60), font='big', align='center', shadow=(0, 0, 0))
    _frame(c, w, h, (40, 40, 44), 3)
    _dirt(c, rng, 0.62, 0.9, 0.3)
    return c.result()


@tex(22357, 'weight_rack', kind='sprite')
def weight_rack():
    """Three-tier dumbbell rack: hex dumbbells point at the viewer, bigger on lower shelves; black steel frame."""
    w = h = 64
    c = Canvas(w, h)
    steel, sd = (56, 58, 64), (22, 22, 26)
    for x0 in (2, 58):
        rect(c, sd, x0, 4, x0 + 4, 62)
        rect(c, steel, x0 + 1, 4, x0 + 2, 62)
    rect(c, sd, 2, 4, 62, 7)
    rect(c, (200, 20, 20), 6, 5, 58, 6)
    rect(c, sd, 0, 61, 64, 64)
    for k, ty in enumerate((23, 41, 59)):
        r = 4.2 + k * 0.9
        for cx in (13.5, 25.5, 38.5, 50.5):
            cy = ty - r * 0.87
            hexp = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(6) * math.pi / 3]
            poly(c, (8, 8, 10), [(cx + (x - cx) * 1.12, cy + (y - cy) * 1.12) for x, y in hexp])
            poly(c, (44, 44, 50), hexp)
            poly(c, (78, 78, 88), [hexp[3], hexp[4], hexp[5], (cx + r * 0.6, cy - r * 0.55), (cx - r * 0.6, cy - r * 0.55)])
            circ(c, (120, 122, 132), cx, cy, r * 0.38)
            circ(c, (230, 232, 240), cx - r * 0.1, cy - r * 0.1, r * 0.17)
        rect(c, sd, 3, ty, 61, ty + 3)
        rect(c, (110, 112, 122), 3, ty, 61, ty + 1)
    return px_outline(hard_alpha(c.result()), (10, 10, 12))


@tex(22358, 'gym_mirror')
def gym_mirror():
    """Gym mirror panel in a chrome frame: a barbell on its rack reflected, smudges and streaks (tiles sideways)."""
    w = h = 64
    rng = R(358)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (150, 168, 180)), (0.6, (100, 116, 128)), (0.75, (50, 54, 60)), (1, (36, 38, 42))]))
    rect(c, (180, 200, 214), 8, 6, 28, 22, 0.35)
    rect(c, (60, 64, 72), 14, 30, 16, 50)
    rect(c, (60, 64, 72), 48, 30, 50, 50)
    rect(c, (40, 42, 48), 12, 48, 52, 50)
    rect(c, (190, 194, 204), 6, 33, 58, 34.6)
    for px in (9, 13, 51, 55):
        rect(c, (24, 24, 28), px - 1.5, 27, px + 1.5, 41)
        rect(c, (70, 70, 80), px - 1.5, 27, px - 0.5, 41)
    md = c.mask()
    for (x0, x1) in ((6, 10), (14, 16), (30, 36)):
        md.poly([(x0, 2), (x1, 2), (x1 - 18, 62), (x0 - 18, 62)])
        md.poly([(x0 + 64, 2), (x1 + 64, 2), (x1 + 46, 62), (x0 + 46, 62)])
    c.over((240, 246, 250), md.arr() * 0.22)
    sm = c.mask()
    for i in range(4):
        cx, cy = rng.uniform(10, 54), rng.uniform(44, 58)
        sm.ellipse(cx - 2.5, cy - 3.5, cx + 2.5, cy + 3.5)
    c.over((160, 170, 176), sm.arr() * 0.3)
    rect(c, (150, 154, 162), 0, 0, 2, 64)
    rect(c, (220, 224, 232), 0, 0, 1, 64)
    rect(c, (110, 114, 122), 62, 0, 64, 64)
    rect(c, (190, 194, 202), 0, 0, 64, 2)
    rect(c, (90, 94, 100), 0, 62, 64, 64)
    return c.result()


@tex(22359, 'rubber_floor')
def rubber_floor():
    """Black rubber gym tiles (32 px) with grey, blue and red flecks, chalk dust and scuffs."""
    w = h = 64
    rng = R(359)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 8, 3, rng), [(0, (26, 26, 28)), (1, (44, 44, 48))])
    for colr, d in (((86, 86, 92), 0.05), ((44, 64, 120), 0.014), ((120, 40, 40), 0.009)):
        sp = speckle(w, h, d, rng)
        rgb[sp] = col(colr) * rng.uniform(0.8, 1.1, (sp.sum(), 1))
    rgb *= rng.uniform(0.94, 1.06, (2, 2))[y // 32, x // 32][..., None]
    rgb[(x % 32 == 0) | (y % 32 == 0)] = col((14, 14, 16))
    chalk = stretch(fbm(w, h, 4, 3, rng), 0.66, 0.8)
    rgb = mix(rgb, col((150, 150, 150)), chalk * 0.4)
    scuff = stretch(fbm(w, h, 8, 2, rng), 0.7, 0.78)
    rgb = mix(rgb, rgb * 1.5, scuff * 0.5)
    return to_u8(rgb)
