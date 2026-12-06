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


def _box(c, x0, y0, x1, y1, face, side=None):
    rect(c, (20, 20, 24), x0 - 0.5, y0 - 0.5, x1 + 0.5, y1)
    c.over(face if isinstance(face, np.ndarray) else face, c.mask().rect(x0, y0, x1, y1).arr())
    rect(c, (0, 0, 0), x1 - 1, y0, x1, y1, 0.35)
    rect(c, (255, 255, 255), x0, y0, x1, y0 + 1, 0.25)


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


@tex(22297, 'crt_dead', kind='sign')
def crt_dead():
    """A switched-off arcade monitor seen on the cabinet's sloped screen: a dark tube in its black bezel, only a
    faint smudge of burn-in (an unreadable bar where the score sat, the ghost of maze walls) from years of
    attract mode, a dull reflection of the room and the dust on it."""
    w = h = 64
    rng = R(297)
    y, x = yy_xx(w, h)
    c = Canvas(w, h, bg=_panel_bg(w, h, (22, 21, 24), (13, 12, 14), rng, 0.2))
    scr = rr_mask(c, 5, 4, 59, 58, 7)
    r = np.hypot((x - 31.5) / 30.0, (y - 30.5) / 30.0)
    glass = ramp(np.clip(r, 0, 1), [(0, (31, 37, 35)), (0.7, (22, 26, 25)), (1, (10, 12, 12))])
    glass = shade(glass, 0.92 + 0.16 * fbm(w, h, 3, 3, rng))
    c.over(glass, scr)
    ghost = (44, 56, 50)                                     # burn-in: a blurred bar for the score, the maze walls
    c.over(ghost, blur(c.mask().rect(10, 8.5, 42, 12.5).arr(), 5) * 0.4)
    for (x0, y0, x1, y1) in ((10, 18, 54, 19), (10, 18, 11, 50), (53, 18, 54, 50), (10, 49, 54, 50),
                             (18, 26, 30, 27), (34, 26, 46, 27), (18, 34, 24, 35), (40, 34, 46, 35),
                             (26, 34, 38, 42), (18, 42, 30, 43), (34, 42, 46, 43)):
        rect(c, ghost, x0, y0, x1, y1, 0.16)
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    c.mul(np.where((Y.astype(int) % 2) == 1, 0.86, 1.0), scr)
    poly(c, (200, 210, 205), [(9, 6), (30, 6), (8, 30)], 0.11)        # the room's light on the glass
    poly(c, (200, 210, 205), [(40, 56), (56, 40), (57, 46), (46, 57)], 0.05)
    for _ in range(5):                                           # scratches and finger smears
        x0, y0 = rng.integers(8, 56, 2)
        line(c, (120, 128, 124), [(x0, y0), (x0 + rng.integers(-9, 10), y0 + rng.integers(-4, 5))], 0.6, 0.18)
    _dirt(c, rng, 0.55, 0.9, 0.3, 5)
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


@tex(22302, 'sign_taco', kind='sign')
def sign_taco():
    """TACO TERROR: dead neon (cold, dusty glass tubes, amber TACO and red TERROR gone grey, the last R's tube
    broken off), on a scorched dark fascia with faded painted flames along the bottom; lettering only."""
    w, h = 128, 32
    rng = R(302)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (44, 30, 26), (32, 20, 18), 0.5))
    _cap_strip(c, rng, 0, 1.5, (90, 82, 76))
    _painted_flames(c, rng, 0, 128, 32, 10, 0.55)
    _neon_text(c, 'TACO', 34, 4.5, 1.55, 2.0, (250, 176, 70), rng, width=0.66, core=0.24, dead=(0, 1, 2, 3), lit=0.0)
    _neon_text(c, 'TERRO', 79.3, 4.5, 1.45, 2.0, (240, 76, 56), rng, width=0.66, core=0.24, dead=(0, 1, 2, 3, 4),
               lit=0.0)
    for x in (20, 50, 62, 70, 104, 116):                    # tube clips; the R's are left without their tube
        rect(c, (84, 80, 76), x, 20, x + 1, 21.5)
    c.mul(1 + 0.13 * rng.standard_normal((h, w)))         # the fascia's rough, scorched paint
    _dirt(c, rng, 0.6, 0.88, 0.3)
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
    """Neon OPEN sign, long switched off: grey glass tubes (a faint pink and blue tint left in the glass), no
    glow, dust along the tops of the tubes; OPEN still readable."""
    w, h = 64, 32
    rng = R(308)
    c = Canvas(w, h, bg=(22, 20, 24))
    rrect(c, (34, 32, 36), 1, 1, 63, 31, 3)
    border = np.clip(rr_mask(c, 4, 4, 60, 28, 4) - rr_mask(c, 5, 5, 59, 27, 3.5), 0, 1)
    c.over((70, 72, 84), border)
    x0 = 32 - text_size('OPEN', 2.3, 2.4)[0] / 2
    for i, ch in enumerate('OPEN'):
        m = stroke_text(c, ch, x0 + i * 6 * 2.3, 8, 2.3, 2.4, width=0.42)
        c.over((96, 82, 86), m)
        c.over((146, 132, 134), stroke_text(c, ch, x0 + i * 6 * 2.3 - 0.3, 8 - 0.3, 2.3, 2.4, width=0.14))
    c.over((84, 80, 74), stretch(fbm(c.W, c.H, 24, 3, rng), 0.5, 0.8) * c.mask().rect(2, 2, 62, 30).arr() * 0.35)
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
    """Red cinema popcorn cart, long abandoned, 32x64 sprite, drawn as a straight front view (it stands flat
    against a back wall): the red dulled to a dusty brick, the brass gone brown, the POPCORN header faded; behind
    the greasy, dusty glass (the right pane cracked from its corner) the steel kettle hangs empty and grey with
    dust, a few old kernels on the cabinet floor; the plain lower cabinet scuffed, the spoked wheels grey.
    Round 3: no contour line round the silhouette, no popcorn.  Round 4 (FIX-141: too dark to read against the
    concession's back wall): the whole machine a good deal lighter in value (the red a faded brick-salmon, the
    glass a pale dusty grey with the kettle a light dull steel behind it, the lettering pale), still empty, dusty
    and switched off."""
    from tex_remake import YX, nz, wash, edge_of
    from tex_round3 import _crack_paths, _crack_mask
    w, h = 32, 64
    rng = R(319)
    c = Canvas(w, h)
    Y, X = YX(c)
    red, dark, brass = (156, 88, 78), (120, 70, 62), (160, 142, 104)
    for wx in (7, 25):                                                    # the wheels, grey with dust
        circ(c, (84, 82, 80), wx, 57.5, 5)
        circ(c, (128, 126, 124), wx, 57.5, 3.8)
        circ(c, (96, 94, 92), wx, 57.5, 3.0)
        for a in range(6):
            line(c, (138, 136, 132), [(wx, 57.5), (wx + 3.2 * math.cos(a + 0.3), 57.5 + 3.2 * math.sin(a + 0.3))], 0.6)
        circ(c, (156, 150, 140), wx, 57.5, 1.1)
        c.mul(1.15, c.mask().ellipse(wx - 5, 52.5, wx + 5, 57).arr() * np.clip((Y - 52.5) / 2, 0, 1) * (Y < 54.5))
    rect(c, red, 3, 34, 29, 55)                                           # the lower cabinet
    c.mul(0.88, c.mask().rect(27.5, 34, 29, 55).arr())                    # its right edge turning away
    rect(c, brass, 3, 34, 29, 36)
    rect(c, brass, 3, 53, 29, 55)
    rect(c, (136, 122, 94), 7, 39, 25, 50)
    rect(c, dark, 8, 40, 24, 49)
    rect(c, (138, 80, 70), 9, 41, 23, 48)
    rect(c, (94, 82, 76), 3, 13, 29, 34)                                  # the glass box
    inside = c.mask().rect(4.5, 14.5, 27.5, 34).arr()
    c.over(ramp(np.clip((Y - 14.5) / 19.5, 0, 1), [(0, (96, 88, 80)), (1, (112, 102, 92))]), inside)
    c.over((134, 126, 112), c.mask().rect(4.5, 31.6, 27.5, 34).arr())     # the cabinet floor, dusty
    kern = c.mask()
    for _ in range(6):                                                    # a few old kernels
        kx = rng.uniform(6, 26)
        ky = 31.6 + rng.uniform(0, 1.6)
        kern.ellipse(kx - 0.5, ky, kx + 0.5, ky + 0.8)
    c.over((180, 158, 110), kern.arr() * 0.8)
    # the kettle: a steel pot hung from the roof on its rod, empty, grey under dust, its lid shut
    rect(c, (126, 126, 126), 15.4, 13, 16.6, 16.2)
    pot = c.mask().poly([(10.0, 17.0), (22.0, 17.0), (21.4, 21.5), (19.5, 23.2), (12.5, 23.2), (10.6, 21.5)]).arr()
    c.over(ramp(np.clip((X - 10) / 12, 0, 1), [(0, (120, 120, 120)), (0.35, (166, 164, 160)), (1, (110, 110, 110))]), pot)
    lid = c.mask().ellipse(10.0, 15.6, 22.0, 18.0).arr()
    c.over((152, 150, 146), lid)
    c.mul(1.1, c.mask().ellipse(10.5, 15.6, 21.5, 16.8).arr() * lid)
    rect(c, (100, 100, 100), 10, 19.2, 22, 19.8, 0.8)                     # the pot's rim band
    wash(c, 0.3 * (0.6 + 0.6 * nz(c, 10, 2, rng)) * np.maximum(pot, lid), (170, 164, 150))
    c.over((184, 178, 162), np.clip(lid - shift_mask(lid, 0, c.ss), 0, 1) * 0.6)  # dust lying on the lid
    # the glass: grease and dust, thickest low; a crack from the right pane's corner
    film = 0.3 + 0.25 * np.clip((Y - 14) / 20, 0, 1) * (0.6 + 0.6 * nz(c, 6, 2, rng))
    wash(c, film * inside, (158, 150, 136))
    poly(c, (196, 194, 186), [(6, 15), (8.5, 15), (5, 26), (5, 20)], 0.14)
    pane_r = c.mask().rect(16.6, 14.5, 27.5, 34).arr()
    paths = _crack_paths(rng, 27.3, 15.0, 2.25, 14, step=(1.2, 2.2), wander=0.35, fork=0.3)
    paths += _crack_paths(rng, 27.3, 15.0, 1.75, 8, step=(1.2, 2.0), wander=0.35, fork=0.2, depth=1)
    c.over((206, 204, 196), _crack_mask(c, paths) * pane_r * 0.75)
    rect(c, brass, 3, 13, 4.5, 34)                                        # the posts and the centre bar
    rect(c, brass, 27.5, 13, 29, 34)
    rect(c, (138, 122, 92), 15.6, 14.5, 16.6, 34)
    # the roof and the header
    poly(c, (140, 82, 72), [(3.5, 6.6), (28.5, 6.6), (25.5, 4.2), (6.5, 4.2)])   # the cap over the header
    c.mul(1.15, c.mask().rect(6.5, 4.2, 25.5, 5.0).arr())
    rect(c, red, 1, 6.5, 31, 13)
    rect(c, brass, 1, 12, 31, 13.5)
    ptext(c, 'POPCORN', 16, 7, (220, 204, 160), align='center')
    rect(c, brass, 15.4, 2, 16.6, 6)
    circ(c, brass, 16, 2.6, 1.6)
    # years of it: the red dull and chalky, scuffs on the cabinet, verdigris and grime on the brass, dust on top
    reds = (c.mask().rect(1, 6.5, 31, 12).rect(3.5, 34.5, 28.5, 53).arr())
    wash(c, 0.2 * (0.6 + 0.7 * nz(c, 4, 2, rng)) * reds, (168, 148, 136))
    sc = c.mask()
    for _ in range(12):
        sx, sy = rng.uniform(4, 28), rng.uniform(35, 53)
        a, L = rng.uniform(-0.5, 0.5), rng.uniform(1.2, 4)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.35)
    c.over((186, 160, 146), sc.arr() * reds * 0.45)
    c.over((124, 130, 108), (nz(c, 28, 2, rng) > 0.66) * c.mask().rect(3, 34, 29, 36).rect(3, 53, 29, 55).rect(1, 12, 31, 13.5).arr() * 0.45)
    top = np.clip(c.a - shift_mask(c.a, 0, c.ss), 0, 1)
    c.over((184, 178, 162), blur(top, 2) * 1.5 * c.a * 0.5)
    c.mul(1 - 0.2 * np.clip((Y - 44) / 11, 0, 1) * stretch(nz(c, 8, 2, rng), 0.3, 0.8) * (Y < 55))
    _dirt(c, rng, 0.6, 0.9, 0.22, 4)
    return hard_alpha(c.result())


@tex(22320, 'concession_counter')
def concession_counter():
    """Cinema concession counter: glass case of candy boxes over a padded red front with gold trim.  (Round 5,
    FIX-168: the vinyl a faded, lighter red and the grime lighter, so the front reads at about L 25 in game.)"""
    w = h = 64
    rng = R(320)
    c = Canvas(w, h, bg=(62, 26, 30))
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
    c.over(ramp(np.clip(tuft - 0.7, 0, 1) * 2.4, [(0, (150, 60, 60)), (1, (206, 96, 88))]), c.mask().rect(0, 33, 64, 60).arr())
    for yy in (39, 53):
        rect(c, (230, 180, 60), 0, yy, 64, yy + 1.5)
    for bx in (16, 48):
        poly(c, (230, 180, 60), star_pts(bx, 46, 4, 1.7))
    rect(c, (20, 14, 14), 0, 60, 64, 64)
    rect(c, (70, 60, 56), 0, 60, 64, 61)
    _dirt(c, rng, 0.72, 0.94, 0.4, 4)
    return c.result()


@tex(22321, 'box_office', kind='sign')
def box_office():
    """Ticket booth window, closed for years: TICKETS header sun-faded, blind half down and yellowed, round
    speaking grille, tarnished brass money tray; the glass cracked and filmed, the paint chipped, grime."""
    from tex_remake import wash, streaks, rust_runs, nz, _crack_star, _dirt_soft
    w = h = 64
    rng = R(321)
    c = Canvas(w, h, bg=_panel_bg(w, h, (104, 40, 44), (72, 28, 32), rng, 0.3))
    rect(c, (100, 74, 40), 5, 2, 59, 59)
    rect(c, (172, 144, 88), 6, 3, 58, 58)
    rect(c, (124, 44, 42), 8, 4, 56, 13)
    ptext(c, 'TICKETS', 32, 5, (204, 182, 116), font='big', align='center', shadow=(60, 20, 20))
    rect(c, (130, 90, 30), 8, 15, 56, 52)
    glass = c.mask().rect(9, 16, 55, 51).arr()
    c.over(vgrad(w, h, [(0, (50, 56, 66)), (1, (16, 18, 24))], 16, 51), glass)
    for yy in range(16, 33, 2):
        rect(c, (180, 166, 128), 9, yy, 55, yy + 1.4)
        rect(c, (130, 116, 88), 9, yy + 1.4, 55, yy + 2)
    rect(c, (110, 96, 70), 9, 32.5, 55, 34)
    line(c, (230, 220, 190), [(50, 34), (50, 40)], 0.5)
    circ(c, (230, 220, 190), 50, 40.5, 0.8)
    rect(c, (90, 80, 60), 10, 36, 32, 50)
    rect(c, (200, 190, 156), 11, 37, 31, 49)
    ptext(c, 'ADULT', 21, 38, (70, 60, 56), align='center')
    ptext(c, '4.50', 21, 44, (140, 60, 54), align='center')
    circ(c, (120, 110, 90), 43.5, 42.5, 5.6)
    circ(c, (200, 196, 186), 43.5, 42.5, 5)
    md = c.mask()
    for gy in range(-3, 4, 2):
        for gx in range(-3, 4, 2):
            if gx * gx + gy * gy < 14:
                md.rect(43 + gx, 42 + gy, 44 + gx, 43 + gy)
    c.over((40, 36, 30), md.arr())
    rect(c, (90, 60, 20), 20, 50, 44, 55)
    rect(c, (170, 146, 90), 20.5, 50.5, 43.5, 52)
    rect(c, (30, 20, 10), 23, 52.5, 41, 54)
    rect(c, (180, 156, 100), 5, 55, 59, 58)
    rect(c, (110, 84, 44), 5, 58, 59, 59)
    _crack_star(c, rng, 18, 26, 9, 0.6)                        # a stone through the glass, long ago
    c.over((120, 114, 100), glass * (0.12 + 0.2 * nz(c, 5, 3, rng)))   # the glass filmed with dust
    chip = (nz(c, 26, 3, rng) > 0.68).astype(float) * (1 - glass)
    c.over((92, 84, 76), chip * 0.8)                           # paint chipped to the primer
    wash(c, 0.25 * (0.6 + 0.6 * nz(c, 3, 2, rng)), (150, 140, 126))
    streaks(c, rng, 0.35, 20, colour=(0.72, 0.68, 0.62), top=2)
    rust_runs(c, rng, [(6, 58), (58, 58), (20, 54), (44, 54)], length=6, k=0.4, width=0.7)
    _dirt_soft(c, rng, 0.3, 5)
    _dirt(c, rng, 0.62, 0.9, 0.25, 6)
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
    """Old film projector, side view: two reels, lamp house with a chimney, lens to the right, pedestal; worn down:
    no outline, dull paint, flat highlights, dust and scuffs."""
    w = h = 64
    rng = R(326)
    c = Canvas(w, h)
    dk, body, hi = (40, 44, 42), (70, 78, 74), (98, 108, 104)
    poly(c, dk, [(16, 63), (48, 63), (44, 59), (20, 59)])
    rect(c, dk, 28, 44, 36, 60)
    rect(c, body, 29, 44, 32, 60)
    for (cx, cy, r) in ((18, 14, 11.5), (44, 15, 10.5)):
        line(c, dk, [(cx, cy), (cx + (31 - cx) * 0.6, 30)], 2.4)
        circ(c, dk, cx, cy, r + 0.8)
        circ(c, (92, 96, 96), cx, cy, r)
        circ(c, (78, 62, 46), cx, cy, r * 0.72)
        circ(c, (92, 74, 56), cx, cy, r * 0.62, 0.6)
        for a in range(3):
            aa = a * 2 * math.pi / 3 + 0.4
            circ(c, (56, 58, 58), cx + r * 0.42 * math.cos(aa), cy + r * 0.42 * math.sin(aa), r * 0.2)
        circ(c, (150, 150, 146), cx, cy, 1.4)
    line(c, (60, 40, 24), [(18, 25.5), (24, 30)], 0.8)
    line(c, (60, 40, 24), [(44, 25.5), (39, 30)], 0.8)
    rrect(c, dk, 13, 28, 49, 46, 3)
    rrect(c, body, 14, 29, 48, 45, 2.5)
    rect(c, hi, 15, 29.5, 47, 31)
    rect(c, dk, 10, 30, 20, 44)
    rect(c, (90, 98, 96), 11, 31, 19, 43)
    for yy in range(33, 42, 2):
        rect(c, (58, 60, 58), 12, yy, 18, yy + 1)
    rect(c, dk, 12.5, 22, 17.5, 30)
    rect(c, (90, 98, 96), 13.2, 22, 16.8, 30)
    rect(c, dk, 11.5, 21, 18.5, 23)
    rect(c, dk, 47, 33, 58, 41)
    rect(c, (118, 120, 118), 48, 34, 57, 40)
    rect(c, (160, 162, 158), 48, 34.5, 57, 35.5)
    rect(c, dk, 57, 32, 61, 42)
    rect(c, (92, 104, 108), 58, 33, 60.5, 41)
    rect(c, (130, 138, 140), 58.5, 34, 59.5, 36)
    circ(c, (112, 64, 54), 22, 40, 1.2)
    circ(c, (126, 126, 124), 40, 41, 1.6)
    from tex_remake import wear_sprite
    wear_sprite(c, rng, dust=0.16, scuffs=10, soften=0.15, cap=180, top_dust=0.35)
    return hard_alpha(c.result())


# =====================================================================================
# GAME OVER arcade 22330-22339
# =====================================================================================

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


@tex(22338, 'air_hockey', kind='sprite')
def air_hockey():
    """Air hockey table seen from above (floor sprite): rails, air holes, centre line and circle, mallets, puck; years
    dead: the playfield yellowed and scratched under a dusty film, the markings faded, the mallets dull."""
    w, h = 64, 128
    rng = R(338)
    c = Canvas(w, h)
    rrect(c, (44, 44, 46), 1, 1, 63, 127, 7)
    rrect(c, (62, 62, 64), 2, 2, 62, 126, 6)
    rrect(c, (138, 136, 128), 5, 5, 59, 123, 4)
    surf = rr_mask(c, 6, 6, 58, 122, 3.5)
    c.over((178, 172, 148), surf)
    md = c.mask()
    for yy in range(9, 121, 4):
        for xx in range(9, 57, 4):
            md.rect(xx, yy, xx + 1, yy + 1)
    c.over((140, 134, 112), md.arr() * surf * 0.6)
    rect(c, (150, 104, 90), 6, 63, 58, 65)
    ring = np.clip(c.mask().circle(32, 64, 10).arr() - c.mask().circle(32, 64, 8.6).arr(), 0, 1)
    c.over((150, 104, 90), ring)
    for gy, sgn in ((6, 1), (122, -1)):
        cr = np.clip(c.mask().circle(32, gy, 13).arr() - c.mask().circle(32, gy, 11.6).arr(), 0, 1) * surf
        c.over((112, 120, 132), cr)
        rect(c, (40, 40, 42), 21, gy - 4 if sgn > 0 else gy + 1, 43, gy - 1 if sgn > 0 else gy + 4)
    rect(c, (112, 120, 132), 6, 30, 58, 31)
    rect(c, (112, 120, 132), 6, 97, 58, 98)
    for (mx, my) in ((26, 22), (36, 104)):
        circ(c, (78, 48, 44), mx + 0.6, my + 0.6, 5.2)
        circ(c, (128, 72, 64), mx, my, 5)
        circ(c, (104, 60, 54), mx, my, 2.6)
        circ(c, (140, 104, 96), mx - 0.8, my - 0.8, 1.2)
    circ(c, (48, 48, 50), 38, 72, 2.8)
    circ(c, (74, 74, 76), 37.4, 71.4, 0.9)
    from tex_remake import wear_sprite, nz, wash, stains
    sc = c.mask()
    for _ in range(40):                                                     # scratches across the playfield
        sx, sy = rng.uniform(8, 56), rng.uniform(8, 120)
        a, L = rng.uniform(0, math.pi), rng.uniform(2, 9)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.3)
    c.over((200, 194, 172), sc.arr() * surf * 0.5)
    stains(c, rng, 0.18, 3, bloom=(166, 150, 110), tide=(122, 100, 70), m=surf)
    wash(c, 0.3 * (0.5 + 0.7 * nz(c, 4, 3, rng)) * surf, (150, 144, 128))    # the dusty film
    wear_sprite(c, rng, dust=0.2, scuffs=10, soften=0.15, top_dust=0.0)
    return hard_alpha(c.result())


# =====================================================================================
# PET PANIC pet shop 22340-22349
# =====================================================================================

@tex(22344, 'alien_egg_cage', kind='sprite')
def alien_egg_cage():
    """PET PANIC's exotic-pet carrier, left empty, 64x64 sprite (transparent round it and between the wires):
    a galvanised wire cage gone dull and rust-spotted on a scuffed mid-grey plastic base, its front door forced
    and bent open on its hinge, old straw on the floor poking out through the door and the bars and spilled on the
    base's lip; a yellowed card slotted in the base's front reading EXOTIC PET / DO NOT FEED in lettering big
    enough that the X stays an X.  Nothing in it.  (Round 3: replaces the egg; the tile keeps its name.)"""
    from tex_remake import YX, nz, wash, vtext, noise_rgb
    w = h = 64
    rng = R(344)
    c = Canvas(w, h)
    Y, X = YX(c)
    wire, wire_d = (128, 130, 132), (76, 78, 80)
    x0, x1, ytop, yfl = 5.0, 59.0, 9.0, 44.0                                # the front panel and the floor line
    # the back panel, seen through the front: the same wires, up and to the right, darker
    back = c.mask()
    for x in range(int(x0) + 3, int(x1) + 2, 4):
        back.rect(x, ytop - 2, x + 1, yfl - 2)
    back.rect(x0 + 2, ytop - 2, x1 + 2, ytop - 1).rect(x0 + 2, 26, x1 + 2, 27).rect(x0 + 2, yfl - 3, x1 + 2, yfl - 2)
    c.over(wire_d, back.arr())
    # the floor inside: the base's tray, then the straw
    c.over((70, 68, 66), c.mask().poly([(x0, yfl), (x1, yfl), (x1 + 2, yfl - 2.5), (x0 + 2, yfl - 2.5)]).arr())
    straw = c.mask()
    straw_cols = [(176, 160, 112), (156, 140, 96), (134, 120, 84), (190, 176, 128)]
    smasks = [c.mask() for _ in straw_cols]
    for _ in range(150):
        sx = rng.uniform(x0 + 1, x1 + 1)
        heap = 1.5 + 3.5 * math.exp(-((sx - 30) / 14) ** 2)
        sy = yfl - rng.uniform(0, heap)
        a, L = rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.5 else 0), rng.uniform(2, 5)
        k = int(rng.integers(len(straw_cols)))
        smasks[k].line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a) * 0.5 - rng.uniform(0, 1.2))], rng.uniform(0.6, 0.8))
    for _ in range(14):                                                      # strands out on the base's lip
        sx = rng.uniform(12, 50)
        a, L = rng.uniform(-0.4, 0.4) + (math.pi if rng.random() < 0.5 else 0), rng.uniform(2, 4.5)
        smasks[int(rng.integers(len(straw_cols)))].line([(sx, yfl + 0.8), (sx + L * math.cos(a), yfl + 0.8 + rng.uniform(-0.4, 1.6))], 0.7)
    for colr, sm in zip(straw_cols, smasks):
        c.over(colr, sm.arr())
    del straw
    # the front panel: bars, frame wires, the door opening (bars cut away) and the carry handle
    dx0, dx1, dy0, dy1 = 21.0, 41.0, 15.0, 42.0
    front = c.mask()
    for x in range(int(x0), int(x1) + 1, 4):
        if dx0 < x < dx1 - 0.5:
            front.rect(x, ytop, x + 1, dy0).rect(x, dy1, x + 1, yfl)
        else:
            front.rect(x, ytop, x + 1, yfl)
    front.rect(x0, ytop, x1 + 1, ytop + 1).rect(x0, 27, dx0, 28).rect(dx1, 27, x1 + 1, 28).rect(x0, yfl - 1, x1 + 1, yfl)
    front.rect(dx0 - 0.2, dy0 - 1, dx1, dy0).rect(dx0 - 0.2, dy1, dx1, dy1 + 1)              # the opening's frame
    front.line([(25, ytop), (27, 3.2), (37, 3.2), (39, ytop)], 1.2)                        # the carry handle
    fm = front.arr()
    c.over(ramp(np.clip((Y - 3) / 44, 0, 1), [(0, (140, 142, 144)), (1, wire)]), fm)
    # the door: hinged on the opening's left edge, swung out toward the eye (foreshortened), its free corner bent
    hinge_x = dx0
    top_free, bot_free = (hinge_x - 9.0, dy0 - 3.5), (hinge_x - 11.5, dy1 + 2.5)
    door = c.mask()
    door.line([(hinge_x, dy0), top_free, (top_free[0] - 0.6, (top_free[1] + bot_free[1]) / 2), bot_free, (hinge_x, dy1)], 1.3)
    for k in range(1, 3):                                                     # its bars, the lower ends kinked
        t = k / 3.0
        xt = hinge_x + (top_free[0] - hinge_x) * t
        yt = dy0 + (top_free[1] - dy0) * t
        xb = hinge_x + (bot_free[0] - hinge_x) * t
        yb = dy1 + (bot_free[1] - dy1) * t
        door.line([(xt, yt), (xt + (xb - xt) * 0.7, yt + (yb - yt) * 0.7), (xb + 1.2 * t, yb - 0.5)], 0.9)
    door.line([((hinge_x + top_free[0]) / 2, (dy0 + top_free[1]) / 2 + 13), ((hinge_x + bot_free[0]) / 2 + 0.6, (dy1 + bot_free[1]) / 2 - 3)], 0.8)
    dm = door.arr()
    c.over((162, 164, 164), dm)
    c.over((130, 132, 134), dm * np.clip((Y - 30) / 14, 0, 1))
    wires = np.maximum(np.maximum(fm, dm), back.arr())
    c.over((112, 74, 50), wires * (nz(c, 30, 2, rng) > 0.73) * 0.6)        # rust spots
    c.over((150, 144, 132), np.clip(wires - shift_mask(wires, 0, c.ss), 0, 1) * 0.4)   # dust on the wires' tops
    # the base: mid-grey plastic, scuffed and dusty, the card slotted in its front
    base = rr_mask(c, 2, yfl, 62, 63, 1.5)
    c.over(ramp(np.clip((Y - yfl) / 17, 0, 1), [(0, (92, 92, 94)), (1, (72, 72, 74))]), base)
    c.mul(1.18, c.mask().rect(2.5, yfl, 61.5, yfl + 0.8).arr())
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(3, 61), rng.uniform(yfl + 1, 62.5)
        a, L = rng.uniform(-0.5, 0.5), rng.uniform(1, 4)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.35)
    c.over((128, 126, 122), sc.arr() * base * 0.6)
    card = c.mask().rect(5, yfl + 1.8, 59, 61.8).arr()
    c.over((84, 82, 80), c.mask().rect(4.4, yfl + 1.4, 59.6, 62.1).arr())  # the slot
    c.over(noise_rgb(c, rng, [(0, (186, 176, 140)), (1, (204, 194, 160))], 8, 2), card)
    ink, red = (52, 48, 46), (150, 54, 46)
    c.over(ink, vtext(c, 'EXOTIC PET', 32, yfl + 3.2, 1.05, 1.08, 0.95, spacing=1.25) * card)
    c.over(red, vtext(c, 'DO NOT FEED', 32, yfl + 11.6, 0.9, 0.75, 0.85, spacing=1.15) * card * 0.92)
    stains = stretch(nz(c, 4, 3, rng), 0.55, 0.75) * card
    c.over((168, 150, 106), stains * 0.35)
    wash(c, 0.15 * (0.6 + 0.6 * nz(c, 5, 2, rng)) * card, (170, 164, 150))
    wash(c, 0.18 * (0.6 + 0.6 * nz(c, 5, 2, rng)) * base * (1 - card), (140, 136, 128))
    c.mul(0.85, c.mask().rect(2, 62, 62, 63).arr())
    return hard_alpha(c.result())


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
    """Restroom mirror with REDRUM scrawled across it in old lipstick gone a dull brick red; a cracked corner,
    smudges, the silvering spotted and grey."""
    w = h = 64
    rng = R(350)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (146, 152, 156)), (0.55, (100, 106, 110)), (1, (64, 68, 72))]))
    rect(c, (76, 80, 82), 38, 12, 56, 58, 0.7)
    rect(c, (112, 116, 118), 39, 13, 55, 58, 0.7)
    rect(c, (64, 68, 70), 52, 32, 53, 36, 0.8)
    rect(c, (210, 212, 206), 10, 4, 30, 7, 0.6)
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
    m = draw_text(c, 'REDRUM', 32, 18, 1.42, 2.8, (148, 50, 56), width=1.05, italic=0.1, align='center',
                  jitter=0.08, seed=7, outline=(96, 40, 44), ow=0.5)
    c.over((176, 116, 118), stroke_text(c, 'REDRUM', x0 - 0.3, 17.6, 1.42, 2.8, 0.3, 0.1, 1, 0.08, 7) * 0.6)
    line(c, (148, 50, 56), [(7, 43), (20, 45), (40, 44), (57, 46)], 1.2)
    for (dx, dy) in ((14, 38), (37, 39), (50, 38)):
        line(c, (128, 46, 52), [(dx, dy), (dx + 0.3, dy + 5)], 0.8)
    _frame(c, w, h, (150, 150, 152), 3)
    _dirt(c, rng, 0.6, 0.9, 0.2, 5)
    return c.result()


NCOL[22351] = 24


@tex(22354, 'fedora_glasses', kind='sprite')
def fedora_glasses():
    """A black fedora and black sunglasses lying on the floor, seen slightly from above; worn down: no outline,
    the felt gone dusty grey, flat highlights, scuffs."""
    w, h = 64, 32
    rng = R(354)
    c = Canvas(w, h)
    ell(c, (24, 24, 28), 2, 14, 42, 30)
    ell(c, (56, 56, 62), 3, 14.5, 41, 28.5)
    ell(c, (30, 30, 34), 4, 15.5, 40, 29)
    crown = np.clip(c.mask().ellipse(13, 3, 31, 11).poly([(13, 7), (31, 7), (34, 21), (10, 21)]).ellipse(10, 17, 34, 25).arr(), 0, 1)
    c.over((24, 24, 28), dilate(crown, 3))
    c.over((38, 38, 42), crown)
    c.over((58, 58, 64), crown * c.mask().poly([(13, 3), (17, 3), (15, 26), (10, 26)]).arr() * 0.7)
    band = crown * c.mask().rect(9, 16, 35, 20).arr()
    c.over((22, 22, 24), band)
    c.over((70, 70, 72), crown * c.mask().rect(9, 16, 35, 16.8).arr())
    line(c, (40, 40, 44), [(22, 4), (21.5, 9), (22, 14)], 1.0)
    line(c, (66, 66, 70), [(23, 5), (22.8, 9), (23.2, 13)], 0.6)
    for x0 in (42, 53):
        poly(c, (22, 22, 26), [(x0, 17), (x0 + 9, 17), (x0 + 8.5, 23), (x0 + 1, 24)])
        poly(c, (66, 68, 72), [(x0 + 1.5, 18), (x0 + 4, 18), (x0 + 2, 21)])
    line(c, (26, 26, 30), [(50.5, 18), (53.5, 18)], 1.0)
    line(c, (52, 52, 56), [(42, 17.5), (45, 12.5), (55, 12.5)], 0.8)
    line(c, (52, 52, 56), [(62, 17.5), (60, 13.5), (52, 13.5)], 0.8)
    from tex_remake import wear_sprite
    wear_sprite(c, rng, dust=0.12, scuffs=6, soften=0.15, top_dust=0.2)
    return hard_alpha(c.result())


@tex(22355, 'rose_box', kind='sprite')
def rose_box():
    """A long florist's box spilling dead roses - and a shotgun barrel peeking out the other end: the roses dried to
    a dark brown-maroon, heads drooping, petals fallen on the box, the stems and leaves dry; the box grimy."""
    w, h = 64, 32
    rng = R(355)
    c = Canvas(w, h)
    poly(c, (150, 142, 136), [(10, 8), (60, 4), (62, 9), (12, 14)])
    poly(c, (190, 180, 168), [(6, 14), (56, 9), (60, 22), (10, 28)])
    poly(c, (162, 152, 142), [(56, 9), (60, 22), (60, 23), (56, 11)])
    poly(c, (146, 156, 134), [(9, 13), (55, 8.5), (55.5, 10.5), (10, 15)])
    line(c, (140, 76, 70), [(30, 11.5), (34, 25.5)], 1.6)
    line(c, (140, 76, 70), [(8, 21), (58, 15.5)], 1.6)
    # shotgun barrels out of the far end
    line(c, (46, 46, 50), [(46, 12), (63, 9.5)], 3.4)
    line(c, (82, 84, 86), [(46, 11.2), (63, 8.7)], 0.7)
    circ(c, (36, 36, 38), 62.4, 9.7, 1.2)
    # roses and stems spilling out
    for (sx, sy, ex, ey) in ((14, 16, 2, 10), (16, 18, 3, 22), (18, 15, 9, 6), (15, 20, 6, 27)):
        line(c, (92, 86, 54), [(sx, sy), (ex, ey)], 0.9)
    for (lx, ly) in ((8, 12), (6, 22), (12, 8)):
        ell(c, (104, 94, 58), lx - 2, ly - 1.4, lx + 1.6, ly + 0.8)
    for (rx, ry, r) in ((3, 11.5, 2.4), (4, 23.5, 2.6), (9.5, 7.5, 2.2), (7, 28.5, 2.1)):     # dry heads, drooping
        ell(c, (64, 30, 28), rx - r, ry - r * 0.8, rx + r * 0.9, ry + r)
        ell(c, (86, 42, 36), rx - r * 0.7, ry - r * 0.6, rx + r * 0.5, ry + r * 0.5)
        line(c, (52, 26, 24), [(rx - r * 0.5, ry), (rx, ry - r * 0.4), (rx + r * 0.3, ry + 0.4)], 0.5)
    for _ in range(14):                                                     # fallen petals on the box
        px_, py_ = rng.uniform(8, 54), rng.uniform(10, 25)
        ell(c, (78, 38, 34), px_ - 0.9, py_ - 0.5, px_ + 0.9, py_ + 0.5)
    from tex_remake import wear_sprite
    wear_sprite(c, rng, dust=0.18, scuffs=4, soften=0.15, top_dust=0.35)
    return hard_alpha(c.result())


@tex(22357, 'weight_rack', kind='sprite')
def weight_rack():
    """Three-tier dumbbell rack: hex dumbbells point at the viewer, bigger on lower shelves; black steel frame; worn
    down: no outline, flat highlights, rust, dust and scuffs."""
    w = h = 64
    rng = R(357)
    c = Canvas(w, h)
    steel, sd = (60, 60, 64), (30, 30, 34)
    for x0 in (2, 58):
        rect(c, sd, x0, 4, x0 + 4, 62)
        rect(c, steel, x0 + 1, 4, x0 + 2, 62)
    rect(c, sd, 2, 4, 62, 7)
    rect(c, (116, 56, 48), 6, 5, 58, 6)
    rect(c, sd, 0, 61, 64, 64)
    for k, ty in enumerate((23, 41, 59)):
        r = 4.2 + k * 0.9
        for cx in (13.5, 25.5, 38.5, 50.5):
            cy = ty - r * 0.87
            hexp = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.arange(6) * math.pi / 3]
            poly(c, (24, 24, 26), [(cx + (x - cx) * 1.12, cy + (y - cy) * 1.12) for x, y in hexp])
            poly(c, (46, 46, 50), hexp)
            poly(c, (74, 74, 80), [hexp[3], hexp[4], hexp[5], (cx + r * 0.6, cy - r * 0.55), (cx - r * 0.6, cy - r * 0.55)])
            circ(c, (110, 110, 114), cx, cy, r * 0.38)
            circ(c, (160, 160, 162), cx - r * 0.1, cy - r * 0.1, r * 0.17)
        rect(c, sd, 3, ty, 61, ty + 3)
        rect(c, (88, 88, 90), 3, ty, 61, ty + 1)
    from tex_remake import wear_sprite, nz
    c.over((112, 70, 44), (nz(c, 24, 2, rng) > 0.7) * (c.a > 0.5) * 0.6)       # rust
    wear_sprite(c, rng, dust=0.16, scuffs=12, soften=0.15, cap=180, top_dust=0.5)
    return hard_alpha(c.result())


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
