# Outdoor tiles of the mall level (22200-22299): parking lot, plaza, facade signs, street props,
# cars, the garage's B1 level, the security office and the roof. Drawn procedurally, no ROM pixels.
# Registered into make_textures with its @tex decorator (make_textures imports this module).
import math

import numpy as np

from make_textures import tex, R, yy_xx, NCOL, _panel_bg, _frame, _dirt, _garage_floor
from texlib import *  # noqa: F401,F403
import pixfont


# =====================================================================================
# helpers
# =====================================================================================

def _wrapm(c, draw):
    """Coverage mask from draw(md, ox, oy) repeated at the 9 wrap offsets: shapes that cross an
    edge come back on the other side, so wall tiles stay seamless."""
    md = c.mask()
    for oy in (-c.h, 0, c.h):
        for ox in (-c.w, 0, c.w):
            draw(md, ox, oy)
    return md.arr()


def _crack(rgb, rng, x, y, steps, ang, k=0.5, branch=0.0):
    """Random-walk crack that darkens pixels (wraps around the tile)."""
    h, w = rgb.shape[:2]
    a = ang
    for i in range(steps):
        a = ang + np.clip(a - ang + rng.normal(0, 0.45), -0.9, 0.9)
        x += math.cos(a)
        y += math.sin(a)
        xi, yi = int(x) % w, int(y) % h
        rgb[yi, xi] *= k
        rgb[(yi + 1) % h, xi] *= 1.06
        if branch and rng.random() < branch:
            _crack(rgb, rng, x, y, max(3, steps // 4), a + rng.choice([-1.0, 1.0]), k, 0.0)


def _star(cx, cy, r, ri=None, rot=0.0):
    ri = r * 0.42 if ri is None else ri
    return [(cx + (r if i % 2 == 0 else ri) * math.cos(-math.pi / 2 + rot + i * math.pi / 5),
             cy + (r if i % 2 == 0 else ri) * math.sin(-math.pi / 2 + rot + i * math.pi / 5)) for i in range(10)]


def _rrect(x0, y0, x1, y1, r, n=4):
    """Rounded rectangle polygon."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _outline(img, k=0.45, add=6):
    """Darken the outermost opaque pixels of a sprite (DN-style silhouette edge); hard alpha."""
    img = img.copy()
    a = img[..., 3] >= 128
    ap = np.pad(a, 1)
    inner = ap[:-2, 1:-1] & ap[2:, 1:-1] & ap[1:-1, :-2] & ap[1:-1, 2:]
    edge = a & ~inner
    img[edge, :3] = np.clip(img[edge, :3].astype(float) * k + add, 0, 255).astype(np.uint8)
    img[..., 3] = np.where(a, 255, 0)
    return img


# a small 3x5 font for plates, labels and fine print (drawn for this project)
_MICRO = {
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'],
    'C': ['.##', '#..', '#..', '#..', '.##'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'F': ['###', '#..', '##.', '#..', '#..'],
    'G': ['.##', '#..', '#.#', '#.#', '.##'], 'H': ['#.#', '#.#', '###', '#.#', '#.#'],
    'I': ['###', '.#.', '.#.', '.#.', '###'], 'J': ['..#', '..#', '..#', '#.#', '.#.'],
    'K': ['#.#', '#.#', '##.', '#.#', '#.#'], 'L': ['#..', '#..', '#..', '#..', '###'],
    'M': ['#...#', '##.##', '#.#.#', '#...#', '#...#'], 'N': ['#..#', '##.#', '#.##', '#..#', '#..#'],
    'O': ['.#.', '#.#', '#.#', '#.#', '.#.'], 'P': ['##.', '#.#', '##.', '#..', '#..'],
    'Q': ['.#.', '#.#', '#.#', '##.', '.##'], 'R': ['##.', '#.#', '##.', '#.#', '#.#'],
    'S': ['.##', '#..', '.#.', '..#', '##.'], 'T': ['###', '.#.', '.#.', '.#.', '.#.'],
    'U': ['#.#', '#.#', '#.#', '#.#', '###'], 'V': ['#.#', '#.#', '#.#', '#.#', '.#.'],
    'W': ['#...#', '#...#', '#.#.#', '##.##', '#...#'], 'X': ['#.#', '#.#', '.#.', '#.#', '#.#'],
    'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'], 'Z': ['###', '..#', '.#.', '#..', '###'],
    '0': ['###', '#.#', '#.#', '#.#', '###'], '1': ['.#.', '##.', '.#.', '.#.', '###'],
    '2': ['##.', '..#', '.#.', '#..', '###'], '3': ['##.', '..#', '.#.', '..#', '##.'],
    '4': ['#.#', '#.#', '###', '..#', '..#'], '5': ['###', '#..', '##.', '..#', '##.'],
    '6': ['.##', '#..', '###', '#.#', '###'], '7': ['###', '..#', '.#.', '.#.', '.#.'],
    '8': ['###', '#.#', '###', '#.#', '###'], '9': ['###', '#.#', '###', '..#', '##.'],
    ' ': ['...', '...', '...', '...', '...'], '-': ['...', '...', '###', '...', '...'],
    '.': ['...', '...', '...', '...', '.#.'], '!': ['.#.', '.#.', '.#.', '...', '.#.'],
    ':': ['...', '.#.', '...', '.#.', '...'], "'": ['.#.', '.#.', '...', '...', '...'],
    '/': ['..#', '..#', '.#.', '#..', '#..'], '>': ['#..', '.#.', '..#', '.#.', '#..'],
    '<': ['..#', '.#.', '#..', '.#.', '..#'], '*': ['#.#', '.#.', '###', '.#.', '#.#'],
}


def _bits(text, micro=True):
    if not micro:
        return pixfont.text_mask(text, 1)
    parts = []
    for i, ch in enumerate(text.upper()):
        if i:
            parts.append(np.zeros((5, 1), bool))
        parts.append(np.array([[q == '#' for q in r] for r in _MICRO.get(ch, _MICRO[' '])]))
    return np.concatenate(parts, axis=1)


def _bw(text, micro=True):
    return _bits(text, micro).shape[1]


def _btext(c, text, x, y, colour, micro=True, sx=1, sy=1, align='left', alpha=1.0, shadow=None, clip=None, flip=False):
    """Crisp bitmap text (one font cell = sx x sy pixels) at integer positions.  flip: mirrored (for a
    picture the map shows flipped)."""
    m = _bits(text, micro)
    if flip:
        m = m[:, ::-1]
    rows, cols = m.shape
    if align == 'center':
        x = int(math.floor(x - cols * sx / 2 + 0.5))
    md = c.mask()
    for r in range(rows):
        for q in range(cols):
            if m[r, q]:
                md.rect(x + q * sx, y + r * sy, x + (q + 1) * sx, y + (r + 1) * sy)
    a = md.arr()
    if clip is not None:
        a = a * clip
    if shadow is not None:
        c.over(shadow, shift_mask(a, c.ss, c.ss) * alpha)
    c.over(colour, a * alpha)
    return a


def _neon(c, text, x, y, cw, chh, colour, core, width=1.2, dead=False, halo=0.3):
    """Neon tube lettering: soft halo, coloured tube, pale hot core. dead: an unlit grey tube."""
    if dead:
        m = stroke_text(c, text, x, y, cw, chh, width)
        c.over((22, 20, 22), shift_mask(m, c.ss, c.ss))
        c.over(tuple(int(v * 0.3) + 24 for v in colour), m)
        return
    c.over(colour, stroke_text(c, text, x, y, cw, chh, width * 2.9) * halo)
    c.over(colour, stroke_text(c, text, x, y, cw, chh, width * 1.8) * halo)
    c.over(colour, stroke_text(c, text, x, y, cw, chh, width))
    c.over(core, stroke_text(c, text, x, y, cw, chh, width * 0.38))


def _char_x(text, i, cw):
    """Left edge of character i of text (pixfont spacing and kerning), in pixels."""
    return (pixfont.text_width(text[:i + 1]) - 5) * cw


# =====================================================================================
# Priority A: exterior and parking 22200-22227
# =====================================================================================

def _asphalt(rng, tone=1.0):
    """Dark asphalt: aggregate grain, sealed cracks (glossy black squiggles), oil blotches."""
    w = h = 64
    n = fbm(w, h, 4, 4, rng)
    rgb = ramp(n, [(0, (50, 50, 52)), (1, (76, 75, 74))]) * tone
    rgb = shade(rgb, 0.86 + 0.24 * rng.random((h, w)))
    peb = speckle(w, h, 0.06, rng)
    rgb[peb] = rgb[peb] * 1.32 + 8
    dk = speckle(w, h, 0.05, rng)
    rgb[dk] *= 0.7
    oil = stretch(fbm(w, h, 3, 3, rng), 0.64, 0.82)
    rgb = mix(rgb, col((24, 24, 28)), oil * 0.75)
    for sx, sy, a in ((6, 40, -0.4), (44, 10, 1.9)):
        _crack(rgb, rng, sx, sy, 22, a, 0.66, 0.1)
    # crack sealant: a tar squiggle
    sx, sy = 20.0, 6.0
    for i in range(40):
        sy += 0.85
        sx += math.sin(i * 0.23) * 0.7 + rng.normal(0, 0.35)
        xi, yi = int(sx) % w, int(sy) % h
        rgb[yi, xi] = col((32, 32, 34))
        rgb[yi, (xi + 1) % w] = mix(rgb[yi, (xi + 1) % w], col((36, 36, 40)), 0.5)
    return rgb


def _oil_spot(rgb, rng, cx, cy, rx, ry):
    h, w = rgb.shape[:2]
    y, x = yy_xx(w, h)
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + (fbm(w, h, 8, 2, rng) - 0.5) * 1.2
    rgb[d < 1] = mix(rgb[d < 1], col((28, 28, 30)), 0.5)
    rgb[d < 0.35] = mix(rgb[d < 0.35], col((44, 46, 50)), 0.35)
    ring = (d >= 1) & (d < 1.6)
    rgb[ring] *= 0.88


@tex(22200, 'asphalt')
def asphalt():
    return to_u8(_asphalt(R(2200)))


@tex(22201, 'asphalt_line')
def asphalt_line():
    """The asphalt (same edges, so the two mix) with a worn 3 px white bay stripe at the left."""
    rng = R(2200)
    rgb = _asphalt(rng)
    r2 = R(2201)
    _oil_spot(rgb, r2, 34, 30, 5, 8)
    y, x = yy_xx(64, 64)
    worn = fbm(64, 64, 2, 3, r2, cy=16) * 0.85 + r2.random((64, 64)) * 0.15
    paint = (x < 3) & (worn > 0.34)
    rgb[paint] = mix(rgb[paint], col((206, 204, 192)), 0.88)
    rgb[paint & (worn < 0.44)] *= 0.84
    rgb[(x == 3) & (worn > 0.62)] *= 1.12
    return to_u8(rgb)


@tex(22202, 'paving')
def paving():
    """Plaza slabs, 32x16 in running bond: mostly sandy beige, some terracotta, sand joints, grime."""
    w = h = 64
    rng = R(2202)
    y, x = yy_xx(w, h)
    row = y // 16
    px = (x + (row % 2) * 16) % 64
    cell = (px // 32) + row * 2
    tones = np.array([(182, 162, 130), (170, 150, 118), (162, 112, 86), (176, 130, 100), (192, 174, 142)], float)
    pick = np.array([0, 2, 4, 1, 3, 0, 1, 4])
    jit = rng.uniform(0.94, 1.04, size=8)
    rgb = tones[pick[cell]] * jit[cell][..., None]
    rgb = shade(rgb, 0.9 + 0.16 * fbm(w, h, 8, 3, rng))
    rgb = shade(rgb, 0.93 + 0.12 * rng.random((h, w)))
    sp = speckle(w, h, 0.05, rng)
    rgb[sp] *= 0.82
    lx, ly = px % 32, y % 16
    joint = (lx == 0) | (ly == 0)
    rgb[(lx == 1) | (ly == 1)] *= 1.08
    rgb[(lx == 31) | (ly == 15)] *= 0.84
    rgb[joint] = col((126, 114, 96))
    chip = (lx < 3) & (ly < 3) & (lx + ly < 3) & (cell % 3 == 1)
    rgb[chip & ~joint] *= 0.8
    grime = stretch(fbm(w, h, 3, 4, rng), 0.5, 0.8)
    rgb = mix(rgb, rgb * col((0.66, 0.62, 0.56)), grime * 0.7)
    weeds = joint & (fbm(w, h, 6, 2, rng) > 0.7)
    rgb[weeds] = col((76, 92, 42))
    return to_u8(rgb)


@tex(22203, 'curb')
def curb():
    """Concrete curb face: rounded lit top edge, face, splash grime, dark gutter at the bottom."""
    w, h = 64, 32
    rng = R(2203)
    y, x = yy_xx(w, h)
    n = fbm(w, h, 4, 4, rng, cy=2)
    rgb = ramp(n, [(0, (140, 138, 132)), (1, (172, 170, 162))])
    rgb[speckle(w, h, 0.08, rng)] *= 0.84
    rgb[y < 2] = rgb[y < 2] * 1.14
    rgb[(y >= 2) & (y < 6)] *= 1.06
    rgb[y == 6] *= 0.88
    splash = np.clip((y - 12) / 14.0, 0, 1) * (0.6 + 0.4 * fbm(w, h, 8, 2, rng))
    rgb = mix(rgb, rgb * col((0.6, 0.56, 0.5)), splash)
    rgb[(y >= 24) & (y < 26)] *= 0.62
    g = ramp(fbm(w, h, 8, 2, rng), [(0, (38, 36, 34)), (1, (62, 58, 54))])
    rgb[y >= 26] = g[y >= 26]
    rgb[(y >= 26) & speckle(w, h, 0.1, rng)] = col((96, 80, 52))
    rgb[(x == 0) & (y < 24)] *= 0.55
    rgb[(x == 1) & (y < 24)] *= 1.1
    chip = (y < 3) & (np.abs(x - 41) < 3)
    rgb[chip] *= 0.72
    return to_u8(rgb)


@tex(22204, 'grass')
def grass():
    """Dry LA lawn: tired green with straw patches, blade speckle and a bald spot."""
    w = h = 64
    rng = R(2204)
    green = ramp(fbm(w, h, 4, 3, rng), [(0, (48, 74, 30)), (1, (86, 110, 44))])
    straw = ramp(fbm(w, h, 8, 2, rng), [(0, (128, 118, 62)), (1, (168, 152, 88))])
    dry = stretch(fbm(w, h, 3, 4, rng), 0.45, 0.72)
    rgb = mix(green, straw, dry)
    r = rng.random((h, w))
    lite = r < 0.13
    rgb[lite] *= 1.28
    rgb[np.roll(lite, 1, axis=0)] *= 1.1
    rgb[r > 0.84] *= 0.7
    bald = stretch(fbm(w, h, 4, 3, rng), 0.7, 0.8)
    dirt = ramp(rng.random((h, w)), [(0, (100, 82, 56)), (1, (128, 106, 74))])
    rgb = mix(rgb, dirt, bald * 0.9)
    return to_u8(rgb)


@tex(22205, 'mall_exterior')
def mall_exterior():
    """Peach stucco of the mall's outside walls with a teal accent band, sun-faded, drip stains."""
    w = h = 64
    rng = R(2205)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 4, rng), [(0, (186, 158, 134)), (1, (212, 186, 160))])
    rgb = shade(rgb, 0.9 + 0.16 * rng.random((h, w)))
    band = (y >= 13) & (y < 20)
    tb = ramp(fbm(w, h, 8, 2, rng), [(0, (60, 118, 116)), (1, (86, 142, 136))])
    fade = stretch(fbm(w, h, 2, 3, rng), 0.3, 0.9)
    tb = mix(tb, col((112, 154, 146)), fade * 0.35)
    rgb[band] = tb[band]
    rgb[y == 12] = col((150, 124, 104))
    rgb[y == 13] *= 1.12
    rgb[y == 20] = col((140, 116, 98))
    rgb[y == 21] *= 0.9
    rgb[(y == 46)] *= 0.86            # stucco reveal line
    rgb[(y == 47)] *= 1.06
    rgb[(x == 0) & (y > 21)] *= 0.88  # control joint
    drip = stretch(fbm(w, h, 8, 3, rng, cy=1), 0.66, 0.9)
    under = np.clip(1.0 - (y - 21) / 40.0, 0, 1) * (y > 20)
    rgb = mix(rgb, rgb * col((0.74, 0.7, 0.64)), drip * under * 0.7)
    grime = stretch(fbm(w, h, 4, 3, rng), 0.55, 0.85)   # tileable all round, so storeys can stack
    rgb = mix(rgb, rgb * 0.78, grime * 0.6)
    return to_u8(rgb)


@tex(22206, 'exterior_glass')
def exterior_glass():
    """Curtain wall: dark blue-teal reflective panes (32x32) in grey mullions, sky reflections."""
    w = h = 64
    rng = R(2206)
    y, x = yy_xx(w, h)
    lx, ly = x % 32, y % 32
    t = ly / 31.0
    rgb = ramp(t * 0.8 + fbm(w, h, 2, 2, rng) * 0.3, [(0, (82, 124, 138)), (0.45, (44, 78, 94)), (1, (22, 42, 54))])
    clouds = stretch(fbm(w, h, 4, 4, rng), 0.55, 0.85) * (1 - t)
    rgb = mix(rgb, col((150, 176, 186)), clouds * 0.45)
    streak = ((x + y * 0.5) % 32 < 3) | (np.abs((x + y * 0.5) % 32 - 7) < 0.6)
    rgb[streak] = rgb[streak] * 1.22 + 6
    for p in range(4):
        px0, py0 = (p % 2) * 32, (p // 2) * 32
        rgb[py0:py0 + 32, px0:px0 + 32] *= rng.uniform(0.9, 1.08)
    grime = (ly > 26) * fbm(w, h, 8, 2, rng)
    rgb = mix(rgb, col((70, 70, 60)), grime * 0.5)
    mul = (lx <= 1) | (ly <= 2)
    rgb[mul] = col((118, 122, 126))
    rgb[(lx == 0) | (ly == 0)] = col((150, 154, 158))
    rgb[(lx == 2) & (ly > 2)] *= 0.7
    rgb[(ly == 3) & (lx > 1)] *= 0.72
    return to_u8(rgb)


@tex(22207, 'sign_starlight_big', kind='sign')
def sign_starlight_big():
    """Facade sign: STARLIGHT MALL in red and white neon with the star, on a dark raceway.
    The G is dead."""
    w, h = 256, 64
    rng = R(2207)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 36, 42), (22, 20, 26), rng, 0.5))
    y, x = yy_xx(w, h)
    for ry in (20, 44):
        c.over((52, 50, 54), c.mask().rect(56, ry, 252, ry + 4).arr())
        c.over((78, 76, 80), c.mask().rect(56, ry, 252, ry + 1).arr())
    # star: halo, lit face, bright centre
    st = c.mask().poly(_star(30, 33, 24, 10)).arr()
    c.over((240, 200, 90), dilate(st, 6) * 0.25)
    c.over((246, 214, 96), st)
    c.over((255, 246, 200), c.mask().poly(_star(30, 33, 15, 6)).arr())
    c.over((190, 120, 40), c.mask().line(_star(30, 33, 24, 10) + [_star(30, 33, 24, 10)[0]], 1.0).arr())
    text = 'STARLIGHT MALL'
    cw, chh, x0, y0 = 2.33, 6.1, 60, 10
    for i, ch in enumerate(text):
        if ch == ' ':
            continue
        lx = x0 + _char_x(text, i, cw)
        if i < 9:
            _neon(c, ch, lx, y0, cw, chh, (236, 40, 36), (255, 196, 180), 1.25, dead=(ch == 'G'))
        else:
            _neon(c, ch, lx, y0, cw, chh, (226, 226, 236), (255, 255, 255), 1.25, halo=0.22)
    rust = stretch(fbm(w * 4, h * 4, 16, 3, rng, cy=2), 0.62, 0.9) * c.mask().rect(0, 52, 256, 64).arr()
    c.over((96, 58, 36), rust * 0.6)
    _frame(c, w, h, (64, 62, 66), 3)
    _dirt(c, rng, 0.6, 0.9, 0.35)
    return c.result()


@tex(22208, 'pylon_sign', kind='sign')
def pylon_sign():
    """Freestanding pylon: STARLIGHT MALL cabinet at the top, then seven tenant panels (SPIN CITY's
    face is smashed), stucco sides with teal bands, a plinth."""
    w, h = 64, 256
    rng = R(2208)
    stucco = ramp(fbm(w, h, 4, 6, rng), [(0, (178, 150, 126)), (1, (204, 178, 152))])
    c = Canvas(w, h, bg=stucco)
    teal = (62, 124, 120)
    c.over(teal, c.mask().rect(0, 0, 64, 6).rect(0, 74, 64, 79).arr())
    c.over((116, 170, 160), c.mask().rect(0, 0, 64, 1).rect(0, 74, 64, 75).arr())
    # top cabinet
    c.over((40, 20, 20), c.mask().rect(3, 7, 61, 73).arr())
    c.over(_panel_bg(w, h, (166, 38, 34), (122, 26, 26), rng, 0.3), c.mask().rect(4, 8, 60, 72).arr())
    cream = (240, 224, 192)
    c.over(cream, c.mask().poly(_star(32, 21, 11, 4.6)).arr())
    arc = np.clip(c.mask().ellipse(12, 22, 52, 48).arr() - c.mask().ellipse(15, 25, 49, 48).arr(), 0, 1)
    c.over(cream, arc * c.mask().rect(0, 0, 64, 33).arr())
    draw_text(c, 'STARLIGHT', 6, 35, 1.0, 1.35, cream, width=1.0, shadow=(70, 12, 12), sd=(0.5, 0.5))
    draw_text(c, 'MALL', 32, 48, 2.15, 2.9, cream, width=1.1, align='center', shadow=(70, 12, 12), sd=(1, 1))
    # tenant panels
    panels = [('MEGAVOLT', (40, 64, 132), (244, 244, 240)), ('KICKZ', (46, 44, 46), (246, 140, 40)),
              ('TOY BUNKER', (110, 112, 60), (246, 222, 100)), ("BRANDT'S", (226, 214, 186), (130, 30, 40)),
              ('SPIN CITY', (24, 22, 26), (236, 56, 50)), ('GAME OVER', (74, 34, 112), (250, 220, 70)),
              ('STARLIGHT 6', (150, 32, 30), (244, 230, 196))]
    for i, (name, bg, fg) in enumerate(panels):
        py = 81 + i * 23
        c.over((44, 42, 42), c.mask().rect(3, py, 61, py + 21).arr())
        face = _panel_bg(w, h, tuple(min(255, v + 18) for v in bg), bg, R(2280 + i), 0.3)
        c.over(face, c.mask().rect(4, py + 1, 60, py + 20).arr())
        if name == 'TOY BUNKER':
            _btext(c, 'TOY', 32, py + 3, fg, False, align='center', shadow=(40, 40, 20))
            _btext(c, 'BUNKER', 32, py + 11, fg, False, align='center', shadow=(40, 40, 20))
        elif name == 'STARLIGHT 6':
            _btext(c, 'STARLIGHT', 32, py + 3, fg, False, align='center')
            _btext(c, '6', 32, py + 11, (250, 210, 90), False, align='center')
            for fx in (14, 42):
                c.over((30, 26, 24), c.mask().rect(fx, py + 12, fx + 8, py + 17).arr())
                for k in range(3):
                    c.over((200, 190, 160), c.mask().rect(fx + 1 + k * 2.6, py + 13, fx + 2.6 + k * 2.6, py + 14).arr())
        elif name == 'KICKZ':
            c.over((220, 220, 210), c.mask().poly([(4, py + 17), (60, py + 12), (60, py + 14), (4, py + 19)]).arr() * 0.8)
            draw_text(c, 'KICKZ', 32, py + 3, 1.5, 1.85, fg, width=1.1, align='center', italic=0.1, shadow=(10, 10, 10))
        else:
            _btext(c, name, 32, py + 7, fg, False, align='center',
                   shadow=(20, 20, 30) if name != "BRANDT'S" else None)
            if name == 'MEGAVOLT':
                c.over((190, 44, 38), c.mask().rect(8, py + 16, 56, py + 18).arr())
        if name == 'SPIN CITY':
            hole = c.mask().poly([(31, py + 1), (60, py + 1), (60, py + 20), (44, py + 20), (40, py + 14),
                                  (35, py + 16), (37, py + 9), (33, py + 6)]).arr()
            c.over((16, 14, 16), hole)
            c.over((150, 150, 140), c.mask().rect(34, py + 5, 60, py + 7).arr() * hole)
            c.over((120, 120, 112), c.mask().rect(46, py + 13, 60, py + 15).arr() * hole)
            c.over((200, 200, 196), np.clip(dilate(hole, 3) - hole, 0, 1) * c.mask().rect(4, py + 1, 60, py + 20).arr())
            cr = c.mask().line([(33, py + 6), (24, py + 3)], 0.5).line([(35, py + 16), (26, py + 19)], 0.5).arr()
            c.over((210, 210, 206), cr)
    # plinth
    c.over((96, 90, 84), c.mask().rect(0, 243, 64, 256).arr())
    c.over((130, 124, 116), c.mask().rect(0, 243, 64, 245).arr())
    c.over(teal, c.mask().rect(0, 247, 64, 250).arr())
    _dirt(c, rng, 0.58, 0.88, 0.4, 4)
    return c.result()


NCOL[22208] = 24


@tex(22209, 'lamp_post', kind='sprite')
def lamp_post():
    """Parking-lot light: shoebox head on a 3-4 px bronze pole, concrete footing."""
    w, h = 32, 256
    rng = R(2209)
    c = Canvas(w, h)
    pole = ramp(fbm(w, h, 2, 3, rng, cy=8), [(0, (52, 50, 48)), (1, (74, 70, 66))])
    c.over(pole, c.mask().poly([(14.5, 16), (17.5, 16), (18, 236), (14, 236)]).arr())
    c.over((120, 114, 106), c.mask().poly([(14.5, 16), (15.4, 16), (15.1, 236), (14, 236)]).arr() * 0.8)
    c.over((30, 28, 28), c.mask().poly([(17.2, 16), (17.5, 16), (18, 236), (17.4, 236)]).arr())
    c.over((40, 38, 36), c.mask().rect(15, 196, 17, 202).arr())        # hand hole
    c.over((60, 56, 52), c.mask().poly([(13, 230), (19, 230), (21, 238), (11, 238)]).arr())  # shroud
    conc = ramp(fbm(w, h, 4, 8, rng), [(0, (112, 108, 100)), (1, (146, 140, 130))])
    c.over(conc, c.mask().rect(9, 238, 23, 256).arr())
    c.over((170, 166, 156), c.mask().rect(9, 238, 23, 239).arr())
    c.over((86, 82, 76), c.mask().rect(21, 239, 23, 256).arr())
    # head
    c.over((44, 42, 40), c.mask().rect(14.5, 12, 17.5, 18).arr())
    c.over((58, 54, 50), c.mask().poly([(2, 7), (30, 7), (30, 14), (2, 14)]).arr())
    c.over((96, 90, 84), c.mask().rect(2, 6, 30, 8).arr())
    c.over((36, 34, 32), c.mask().rect(2, 13, 30, 14).arr())
    c.over((236, 230, 196), c.mask().rect(4, 14, 28, 16).arr())
    c.over((255, 252, 230), c.mask().rect(8, 14, 24, 15).arr())
    c.mul(1 - 0.35 * stretch(fbm(c.W, c.H, 4, 3, rng, cy=16), 0.6, 0.9))
    return _outline(c.result(), 0.55)


@tex(22210, 'bench', kind='sprite')
def bench():
    """Park bench from the front: three back slats, seat, black cast-iron ends and middle leg."""
    w, h = 64, 32
    rng = R(2210)
    c = Canvas(w, h)
    wood = ramp(fbm(w, h, 2, 3, rng, cy=8) * 0.7 + fbm(w, h, 16, 1, rng, cy=1) * 0.3,
                [(0, (110, 72, 42)), (1, (158, 112, 66))])
    iron = (34, 34, 36)
    for sy in (2, 6.5, 11):
        c.over(wood, c.mask().rect(4, sy, 60, sy + 3.5).arr())
        c.over((76, 50, 30), c.mask().rect(4, sy + 2.8, 60, sy + 3.5).arr())
        c.over((190, 146, 96), c.mask().rect(4, sy, 60, sy + 0.8).arr() * 0.8)
    c.over(wood * 1.12, c.mask().rect(3, 17, 61, 21).arr())
    c.over(wood * 0.8, c.mask().rect(3, 21, 61, 23.5).arr())
    c.over((190, 146, 96), c.mask().rect(3, 17, 61, 18).arr() * 0.7)
    for ex in (2, 55):
        m = c.mask()
        m.rect(ex + 2, 1, ex + 5, 31)                                  # back post / leg
        m.poly([(ex, 14.5), (ex + 7, 14.5), (ex + 7, 16.5), (ex, 16.5)])  # arm rest
        m.ellipse(ex - 1, 13, ex + 2.5, 18)
        m.poly([(ex + 1, 31), (ex + 6, 31), (ex + 5, 28), (ex + 2, 28)])
        c.over(iron, m.arr())
        c.over((90, 90, 96), c.mask().rect(ex + 2, 1, ex + 3, 30).arr() * 0.7)
    c.over(iron, c.mask().rect(30, 23, 34, 31).rect(28, 30, 36, 31).arr())
    c.mul(1 - 0.3 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return _outline(c.result(), 0.6)


def _frond(c, base, ang, L, W, droop, dark, light, serr=True):
    """Palm frond: tapered feather polygon with serrated (leaflet) edges, lit upper half."""
    bx, by = base
    N = 26
    spine = []
    for i in range(N + 1):
        t = i / N
        spine.append((bx + math.cos(ang) * L * t, by - math.sin(ang) * L * t + droop * L * t * t))
    up, lo = [], []
    for i in range(N + 1):
        t = i / N
        px, py = spine[i]
        j = min(N, i + 1)
        k = max(0, i - 1)
        tx, ty = spine[j][0] - spine[k][0], spine[j][1] - spine[k][1]
        ll = math.hypot(tx, ty) or 1
        nx, ny = -ty / ll, tx / ll
        wv = W * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.6 if t < 0.97 else 0
        s = (1.0 if i % 2 == 0 else 0.45) if serr else 1.0
        sag = W * 0.5 * t
        up.append((px - nx * wv * s, py - ny * wv * s + sag * 0.3))
        lo.append((px + nx * wv * s, py + ny * wv * s + sag))
    c.over(dark, c.mask().poly(up + lo[::-1]).arr())
    c.over(light, c.mask().poly(up + spine[::-1]).arr())
    c.over(tuple(min(255, v + 40) for v in light), c.mask().line(spine[:int(N * 0.8)], 0.7).arr() * 0.8)


@tex(22211, 'palm_tree', kind='sprite')
def palm_tree():
    """Tall Californian palm: slim curved ringed trunk, dead skirt, crown of fronds."""
    w, h = 128, 256
    rng = R(2211)
    c = Canvas(w, h)
    cx, cy = 74, 60
    left, right = [], []
    for i in range(41):
        t = i / 40
        x = 60 + 14 * t + 5 * math.sin(t * math.pi)
        y = 255 - t * (255 - cy - 4)
        r = 4.6 - 1.9 * t + (1.6 if t < 0.03 else 0)
        left.append((x - r, y))
        right.append((x + r, y))
    tm = c.mask().poly(left + right[::-1]).arr()
    bark = ramp(fbm(w, h, 2, 3, rng, cy=16), [(0, (96, 84, 68)), (1, (132, 116, 92))])
    c.over(bark, tm)
    lm = c.mask().poly(left + [((l[0] * 0.6 + r_[0] * 0.4), l[1]) for l, r_ in zip(left, right)][::-1]).arr()
    c.over((160, 144, 116), lm * 0.55)
    rm = c.mask().poly([((l[0] * 0.3 + r_[0] * 0.7), l[1]) for l, r_ in zip(left, right)] + right[::-1]).arr()
    c.over((60, 52, 42), rm * 0.7)
    Y = np.arange(c.H)[:, None] / c.ss
    rings = ((Y % 3) < 1).astype(float) * np.ones((1, c.W))
    c.mul(0.72, tm * rings)
    # dead skirt under the crown
    for k in range(11):
        a = math.radians(-90 + (k - 5) * 9 + rng.uniform(-4, 4))
        _frond(c, (cx + (k - 5) * 0.8, cy + 3), a, rng.uniform(20, 30), 4.0, 0.04,
               [(100, 78, 48), (84, 64, 40)][k % 2], (130, 102, 62))
    fronds = []
    for k in range(22):
        a = math.radians(-30 + k * (240 / 21) + rng.uniform(-6, 6))
        fronds.append((rng.random(), a))
    fronds.sort(key=lambda f: f[0])
    dark = [(36, 58, 26), (46, 74, 30), (58, 88, 34)]
    light = [(74, 104, 40), (96, 126, 48), (122, 148, 58)]
    for i, (s, a) in enumerate(fronds):
        k = min(2, i * 3 // len(fronds))
        up = math.sin(a)
        L = rng.uniform(42, 54) * (0.75 + 0.25 * abs(math.cos(a)))
        droop = rng.uniform(0.5, 0.8) * (1.0 if up > 0 else 0.4)
        _frond(c, (cx, cy), a, L, rng.uniform(7.0, 9.0), droop, dark[k], light[k])
    c.over((90, 70, 40), c.mask().ellipse(cx - 5, cy - 3, cx + 5, cy + 6).arr())
    c.over((70, 96, 36), c.mask().ellipse(cx - 3, cy - 5, cx + 3, cy + 2).arr())
    return _outline(c.result(), 0.55)


@tex(22212, 'tree_round', kind='sprite')
def tree_round():
    """Leafy round deciduous tree: lumpy canopy of lit clumps, short forked trunk."""
    w, h = 128, 128
    rng = R(2212)
    c = Canvas(w, h)
    bark = ramp(fbm(w, h, 2, 3, rng, cy=8), [(0, (60, 46, 34)), (1, (98, 76, 56))])
    tr = c.mask().poly([(55, 128), (73, 128), (69, 112), (68, 84), (61, 84), (60, 112)])
    tr.line([(64, 92), (44, 64)], 4.0).line([(65, 90), (86, 60)], 4.0).line([(64, 88), (64, 50)], 3.5)
    c.over(bark, tr.arr())
    c.over((40, 30, 24), c.mask().poly([(66, 128), (73, 128), (69, 112), (68, 84), (65, 84)]).arr() * 0.6)
    clumps = []
    for i in range(46):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        clumps.append((64 + math.cos(a) * rr * 44, 50 + math.sin(a) * rr * 34, rng.uniform(9, 15)))
    clumps.sort(key=lambda q: q[1] + rng.uniform(-6, 6))
    D, M, L, HL = (34, 54, 26), (54, 82, 34), (82, 112, 44), (124, 150, 62)
    for x, y, r in clumps:
        edge = c.mask()
        for k in range(10):
            a = k * 2 * math.pi / 10 + rng.uniform(0, 0.5)
            edge.circle(x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85, r * 0.32)
        edge.circle(x, y, r * 0.86)
        c.over(D, edge.arr())
        c.over(M, c.mask().circle(x - r * 0.18, y - r * 0.22, r * 0.68).arr())
        lit = 1.0 - (y - 16) / 80.0
        if lit > 0.25:
            c.over(L, c.mask().circle(x - r * 0.32, y - r * 0.4, r * 0.42).arr())
        if lit > 0.55:
            c.over(HL, c.mask().circle(x - r * 0.4, y - r * 0.5, r * 0.18).arr())
    out = c.result()
    a = out[..., 3] >= 128
    r = rng.random((h, w))
    leafy = a & (out[..., 1] > 40)
    out[leafy & (r < 0.12), :3] = (out[leafy & (r < 0.12), :3] * 0.7).astype(np.uint8)
    out[leafy & (r > 0.93), :3] = np.clip(out[leafy & (r > 0.93), :3] * 1.25, 0, 255).astype(np.uint8)
    holes = a & (fbm(w, h, 8, 2, rng) > 0.7) & (r < 0.5)
    holes[90:] = False
    out[holes, 3] = 0
    return _outline(out, 0.55)


@tex(22213, 'bus_ad', kind='sign')
def bus_ad():
    """Backlit bus-shelter poster for a made-up film: BACK TO THE PAST. A silver sports car rushes
    out of a lightning night between two fire trails. COMING SOON."""
    w, h = 64, 128
    rng = R(2213)
    y, x = yy_xx(w, h)
    sky = ramp(np.clip(y / 80.0, 0, 1), [(0, (16, 14, 44)), (0.55, (70, 34, 92)), (0.85, (190, 90, 70)), (1, (236, 150, 80))])
    sky = mix(sky, col((120, 100, 160)), stretch(fbm(w, h, 4, 3, rng), 0.6, 0.85) * 0.5 * (y < 70))
    c = Canvas(w, h, bg=sky)
    # horizon: town silhouette with a clock tower
    sil = c.mask().rect(3, 74, 61, 81).rect(8, 70, 18, 81).rect(40, 71, 52, 81).rect(25, 60, 33, 81)
    sil.poly([(24, 60), (29, 53), (34, 60)])
    c.over((26, 18, 38), sil.arr())
    c.over((236, 220, 160), c.mask().circle(29, 64, 2.2).arr())
    # road with fire trails to the vanishing point
    road = ramp(np.clip((y - 80) / 40.0, 0, 1), [(0, (40, 30, 46)), (1, (24, 20, 26))])
    c.over(road, c.mask().rect(3, 80, 61, 118).arr())
    for sx in (-1, 1):
        pts = [(32 + sx * 2, 81), (32 + sx * 26, 118)]
        c.over((120, 30, 16), c.mask().line(pts, 3.5).arr())
        c.over((240, 120, 30), c.mask().line(pts, 2.0).arr())
        fl = c.mask()
        for k in range(9):
            t = (k + 0.5) / 9
            fx, fy = 32 + sx * (2 + 24 * t), 81 + 37 * t
            fh, fw = 2 + 9 * t, 0.8 + 1.8 * t
            fl.poly([(fx - fw, fy), (fx + sx * fw * 0.4, fy - fh), (fx + fw, fy)])
        c.over((250, 170, 50), fl.arr())
        c.over((255, 240, 160), c.mask().line([(32 + sx * 2.5, 82), (32 + sx * 24, 116)], 0.7).arr())
    # lightning
    bolt = [(50, 38), (44, 48), (48, 50), (38, 62), (42, 63), (33, 76)]
    c.over((150, 170, 255), c.mask().line(bolt, 3.0).arr() * 0.5)
    c.over((250, 250, 255), c.mask().line(bolt, 1.1).arr())
    # the car, front view
    c.over((18, 18, 22), c.mask().rect(17, 108, 23, 116).rect(41, 108, 47, 116).arr())
    c.over((150, 154, 160), c.mask().poly([(16, 102), (48, 102), (49, 111), (15, 111)]).arr())
    c.over((206, 210, 214), c.mask().poly([(19, 99), (45, 99), (48, 102), (16, 102)]).arr())
    c.over((40, 44, 56), c.mask().poly([(22, 94), (42, 94), (45, 99), (19, 99)]).arr())
    c.over((130, 134, 140), c.mask().rect(22, 93, 42, 94).arr())
    c.over((255, 250, 210), c.mask().rect(17, 104, 23, 106).rect(41, 104, 47, 106).arr())
    c.over((30, 30, 34), c.mask().rect(25, 104, 39, 108).arr())
    c.over((80, 80, 86), c.mask().rect(15, 110, 49, 112).arr())
    # title
    draw_text(c, 'BACK TO', 32, 6, 1.3, 1.75, width=1.25, italic=0.12, align='center', outline=(60, 10, 10), ow=0.9,
              grad=((255, 240, 150), (240, 90, 30)))
    draw_text(c, 'THE PAST', 32, 21, 1.2, 2.1, width=1.25, italic=0.12, align='center', outline=(60, 10, 10), ow=0.9,
              grad=((255, 240, 150), (240, 90, 30)))
    c.over((10, 8, 12), c.mask().rect(3, 117, 61, 125).arr())
    _btext(c, 'COMING SOON', 32, 119, (250, 220, 90), align='center')
    # backlight hot spot, frame
    g = np.exp(-((x - 32) ** 2) / 900.0 - ((y - 64) ** 2) / 3000.0)
    c.mul(0.9 + 0.25 * g)
    c.over((210, 220, 230), c.mask().poly([(6, 4), (14, 4), (4, 40), (4, 26)]).arr() * 0.12)
    _frame(c, w, h, (150, 152, 156), 3)
    _dirt(c, rng, 0.62, 0.9, 0.3, 4)
    return c.result()


NCOL[22213] = 24


@tex(22214, 'bus_stop_sign', kind='sprite')
def bus_stop_sign():
    """Bus stop pole with a BUS plate and a bus pictogram."""
    w, h = 32, 128
    rng = R(2214)
    c = Canvas(w, h)
    c.over((128, 132, 136), c.mask().rect(14, 30, 18, 128).arr())
    c.over((196, 200, 204), c.mask().rect(15, 30, 16, 128).arr())
    c.over((40, 40, 44), c.mask().rect(3, 1, 29, 37).arr())
    c.over((236, 234, 226), c.mask().rect(4, 2, 28, 36).arr())
    c.over((30, 66, 140), c.mask().rect(4, 2, 28, 15).arr())
    draw_text(c, 'BUS', 16, 4.5, 1.25, 1.2, (250, 250, 246), width=1.1, align='center')
    bus = c.mask().poly(_rrect(6.5, 18, 25.5, 30, 2))
    c.over((30, 66, 140), bus.arr())
    win = c.mask()
    for k in range(4):
        win.rect(8 + k * 4, 20, 11 + k * 4, 24)
    win.rect(23, 20, 25, 27)
    c.over((236, 234, 226), win.arr())
    c.over((236, 234, 226), c.mask().circle(10.5, 30, 2.2).circle(21.5, 30, 2.2).arr())
    c.over((30, 66, 140), c.mask().circle(10.5, 30, 1.6).circle(21.5, 30, 1.6).arr())
    c.over((90, 90, 96), c.mask().rect(13, 37, 19, 39).arr())
    _dirt(c, rng, 0.6, 0.9, 0.3, 4)
    return _outline(c.result(), 0.6)


@tex(22215, 'fountain_stone')
def fountain_stone():
    """Fountain basin rim: polished stone coping over a band of glazed Spanish tiles."""
    w, h = 64, 32
    rng = R(2215)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    stone = ramp(fbm(w, h, 4, 3, rng, cy=2), [(0, (176, 160, 134)), (1, (206, 192, 166))])
    veins = np.abs(np.sin((x * 0.15 + y * 0.4) + fbm(w, h, 4, 2, rng) * 8)) < 0.08
    stone[veins] *= 0.88
    c.put_rgb(stone)
    c.over((230, 220, 196), c.mask().rect(0, 0, 64, 1.5).arr())
    c.over((120, 106, 88), c.mask().rect(0, 7, 64, 8.5).arr())
    tiles = c.mask().rect(0, 9, 64, 25).arr()
    terr = ramp(fbm(w, h, 8, 2, rng), [(0, (150, 84, 54)), (1, (178, 106, 70))])
    c.over(terr, tiles)
    md = c.mask()
    for k in range(4):
        cx = 8 + k * 16
        md.poly([(cx, 10.5), (cx + 6.5, 17), (cx, 23.5), (cx - 6.5, 17)])
    c.over((40, 104, 120), md.arr())
    md = c.mask()
    for k in range(4):
        cx = 8 + k * 16
        md.poly([(cx, 13), (cx + 4, 17), (cx, 21), (cx - 4, 17)])
    c.over((226, 214, 170), md.arr())
    c.over((190, 60, 40), c.mask().circle(8, 17, 1.4).circle(24, 17, 1.4).circle(40, 17, 1.4).circle(56, 17, 1.4).arr())
    c.over((60, 120, 140), c.mask().circle(0, 17, 1.8).circle(16, 17, 1.8).circle(32, 17, 1.8).circle(48, 17, 1.8).circle(64, 17, 1.8).arr())
    grout = c.mask().rect(0, 9, 64, 9.6).rect(0, 24.4, 64, 25)
    for k in range(5):
        grout.rect(k * 16 - 0.3, 9, k * 16 + 0.3, 25)
    c.over((210, 200, 180), grout.arr())
    c.over(stone * 0.8, c.mask().rect(0, 25, 64, 32).arr())
    c.over((90, 80, 66), c.mask().rect(0, 25, 64, 26).arr())
    wet = stretch(fbm(c.W, c.H, 8, 3, rng), 0.45, 0.8) * np.clip((np.arange(c.H)[:, None] / c.ss - 20) / 12, 0, 1)
    c.over((70, 90, 70), wet * 0.6)
    c.mul(1 - 0.25 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return c.result()


@tex(22216, 'fountain_jet', kind='sprite')
def fountain_jet():
    """Water jet: a column rising from the pool, bursting at the top and falling back in arcs."""
    w, h = 32, 64
    rng = R(2216)
    c = Canvas(w, h)
    deep, mid, hi = (110, 150, 200), (170, 204, 234), (236, 246, 255)
    col_m = c.mask().poly([(13, 64), (19, 64), (17.2, 8), (14.8, 8)]).arr()
    falls = c.mask()
    drops = c.mask()
    for sx in (-1, 1):
        for k in range(3):
            pts = []
            for i in range(21):
                t = i / 20
                pts.append((16 + sx * (2 + (5 + k * 4) * t), 9 + 52 * t * t - 6 * math.sin(t * math.pi) * (1 - k * 0.2)))
            falls.line(pts, 2.1 - k * 0.3)
            for i in range(0, 21, 2):
                px, py = pts[i]
                drops.circle(px + rng.normal(0, 1.2), py + rng.normal(0, 1.5), rng.uniform(0.5, 0.9))
    c.over(mid, falls.arr())
    c.over(deep, drops.arr())
    c.over(mid, col_m)
    c.over(hi, c.mask().poly([(15, 64), (16.6, 64), (16.4, 9), (15.4, 9)]).arr())
    burst = c.mask()
    for k in range(14):
        burst.circle(16 + rng.normal(0, 3), 7 + rng.normal(0, 2.2), rng.uniform(0.6, 1.4))
    c.over(hi, burst.arr())
    c.over(hi, c.mask().ellipse(12, 4, 20, 10).arr())
    foam = c.mask()
    for k in range(18):
        foam.circle(16 + rng.normal(0, 6), 61 + rng.normal(0, 1.4), rng.uniform(0.8, 1.6))
    c.over(hi, foam.arr())
    return c.result()


@tex(22217, 'hedge')
def hedge():
    """Dense dark green hedge of small lit leaves (seamless)."""
    w = h = 64
    rng = R(2217)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (14, 24, 12)), (1, (26, 40, 20))]))
    clump = fbm(w, h, 4, 3, rng)
    layers = [(30, 50, 22), (42, 66, 28), (58, 86, 34), (82, 110, 44), (112, 136, 58)]
    leaves = [[] for _ in layers]
    for i in range(1700):
        lx, ly = rng.uniform(0, 64, 2)
        v = clump[int(ly), int(lx)] + rng.normal(0, 0.16) - (i < 500) * 0.25
        k = int(np.clip((v - 0.2) / 0.6 * len(layers), 0, len(layers) - 1))
        leaves[k].append((lx, ly, rng.uniform(0, math.pi)))
    for k, cc in enumerate(layers):
        def draw(md, ox, oy, L=leaves[k]):
            for lx, ly, a in L:
                ca, sa = math.cos(a) * 1.7, math.sin(a) * 1.7
                md.poly([(lx + ox + ca, ly + oy + sa), (lx + ox - sa * 0.55, ly + oy + ca * 0.55),
                         (lx + ox - ca, ly + oy - sa), (lx + ox + sa * 0.55, ly + oy - ca * 0.55)])
        c.over(cc, _wrapm(c, draw))
    return c.result()


@tex(22218, 'city_skyline')
def city_skyline():
    """Distant downtown in smoggy dusk haze: three layers of towers with lit windows, a freeway
    and trees on the bottom rows. Repeats horizontally."""
    w = h = 128
    rng = R(2218)
    y, x = yy_xx(w, h)
    rgb = ramp(np.clip(y / 110.0, 0, 1), [(0, (92, 106, 132)), (0.6, (138, 140, 154)), (1, (184, 160, 144))])
    ground = 116
    for layer, (bc, n, hmin, hmax, wmin, wmax) in enumerate([((132, 140, 156), 14, 20, 64, 6, 14),
                                                            ((100, 108, 128), 12, 16, 84, 8, 18),
                                                            ((70, 76, 96), 10, 10, 46, 10, 22)]):
        for b in range(n):
            bx = int(rng.integers(0, 128))
            bw = int(rng.integers(wmin, wmax + 1))
            bh = int(rng.integers(hmin, hmax + 1))
            if layer == 1 and b == 0:
                bh, bw = 96, 14
            top = ground - bh
            cols = np.arange(bx, bx + bw) % 128
            shade_k = rng.uniform(0.9, 1.08)
            for j, cx in enumerate(cols):
                edge = 1.12 if j == 0 else (0.86 if j == bw - 1 else 1.0)
                rgb[top:ground, cx] = col(bc) * shade_k * edge
            if rng.random() < 0.4:              # stepped crown
                cols2 = cols[2:-2] if bw > 6 else cols
                rgb[top - 4:top, cols2] = col(bc) * shade_k
            if rng.random() < 0.35:             # antenna
                ax = cols[bw // 2]
                rgb[top - 10:top, ax] = col(bc) * 0.9
                rgb[top - 10, ax] = col((240, 80, 60))
            if layer >= 1:
                for wy in range(top + 2, ground - 2, 3):
                    for j in range(1, bw - 1, 2):
                        r_ = rng.random()
                        cx = cols[j]
                        if r_ < 0.16:
                            rgb[wy, cx] = col((236, 210, 130))
                        elif r_ < 0.45:
                            rgb[wy, cx] = col(bc) * 1.22
    haze = np.clip((y - 60) / 60.0, 0, 1)[..., None]
    rgb = mix(rgb, col((176, 160, 150)) * np.ones_like(rgb), haze[..., 0] * 0.3)
    g = ramp(fbm(w, h, 8, 2, rng), [(0, (34, 40, 40)), (1, (52, 58, 54))])
    rgb[y >= ground] = g[y >= ground]
    trees = (y >= ground - 3) & (y < ground + 2) & (fbm(w, h, 16, 2, rng, cy=8) > 0.5)
    rgb[trees] = col((40, 50, 44))
    rgb[(y == ground + 4)] = col((96, 96, 100))
    rgb[(y == ground + 5)] = col((60, 62, 64))
    lights = (y == ground + 3) & (rng.random((h, w)) < 0.12)
    rgb[lights] = col((240, 230, 200))
    lights = (y == ground + 3) & (rng.random((h, w)) < 0.08)
    rgb[lights] = col((220, 60, 50))
    return to_u8(rgb)


NCOL[22218] = 24


@tex(22219, 'fence_chainlink', kind='mask')
def fence_chainlink():
    """Galvanised chain-link mesh, 8 px diamonds, with see-through holes."""
    w = h = 64
    rng = R(2219)
    y, x = yy_xx(w, h)
    a = (x + y) % 8 == 0
    b = (x - y) % 8 == 0
    out = np.zeros((h, w, 4))
    base = ramp(fbm(w, h, 4, 2, rng), [(0, (118, 122, 124)), (1, (168, 172, 172))])
    over_a = (((x + y) // 8 + (x - y) // 8) % 2 == 0)
    ca = shade(base, np.where(over_a, 1.12, 0.84))
    cb = shade(base, np.where(over_a, 0.84, 1.12))
    out[..., :3] = np.where(a[..., None], ca, cb)
    knot = a & b
    out[knot, :3] = base[knot] * 1.25
    rust = stretch(fbm(w, h, 8, 3, rng), 0.62, 0.8)
    out[..., :3] = mix(out[..., :3], col((130, 84, 50)), rust * 0.8)
    out[..., 3] = np.where(a | b, 255, 0)
    return np.clip(out, 0, 255).astype(np.uint8)


@tex(22220, 'road')
def road():
    """Street asphalt with a dashed yellow centre line (4 px) running down the middle."""
    rng = R(2220)
    rgb = _asphalt(rng, 0.92)
    y, x = yy_xx(64, 64)
    worn = fbm(64, 64, 4, 3, rng) * 0.7 + rng.random((64, 64)) * 0.3
    dash = (x >= 30) & (x < 34) & (y >= 8) & (y < 40) & (worn > 0.3)
    rgb[dash] = mix(rgb[dash], col((214, 170, 46)), 0.88)
    rgb[dash & (worn < 0.4)] *= 0.85
    tyre = (np.abs(x - 12) < 5) | (np.abs(x - 52) < 5)
    rgb[tyre] *= 0.92
    return to_u8(rgb)


@tex(22221, 'sidewalk')
def sidewalk():
    """Grey sidewalk: 32x32 slabs with tooled joints, broom finish, gum spots and a crack."""
    w = h = 64
    rng = R(2221)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 4, rng), [(0, (128, 126, 120)), (1, (160, 158, 150))])
    rgb = shade(rgb, 0.95 + 0.08 * fbm(w, h, 2, 2, rng, cy=32))
    for p in range(4):
        rgb[(p // 2) * 32:(p // 2) * 32 + 32, (p % 2) * 32:(p % 2) * 32 + 32] *= rng.uniform(0.93, 1.05)
    rgb[speckle(w, h, 0.07, rng)] *= 0.86
    gum = speckle(w, h, 0.006, rng)
    rgb[gum] = col((70, 68, 66))
    stain = stretch(fbm(w, h, 3, 3, rng), 0.58, 0.82)
    rgb = mix(rgb, rgb * col((0.66, 0.62, 0.56)), stain)
    _crack(rgb, rng, 40, 36, 22, 0.9, 0.55, 0.15)
    lx, ly = x % 32, y % 32
    j = (lx == 0) | (ly == 0)
    rgb[(lx == 1) | (ly == 1)] *= 1.1
    rgb[(lx == 31) | (ly == 31)] *= 0.9
    rgb[j] = col((84, 82, 78))
    return to_u8(rgb)


@tex(22222, 'tire_tracks_fire', kind='sprite')
def tire_tracks_fire():
    """Two scorched tyre tracks from above, running vertically, with flames dancing along them."""
    w, h = 64, 128
    rng = R(2222)
    c = Canvas(w, h)
    y, x = yy_xx(w, h)
    wob = (fbm(w, h, 1, 3, rng, cy=8) - 0.5) * 3
    char = ramp(fbm(w, h, 4, 3, rng), [(0, (14, 12, 12)), (1, (40, 34, 30))])
    for tx in (17, 47):
        soot = (np.abs(x - tx - wob) < 6.5) & (rng.random((h, w)) < 0.45)
        tm = (np.abs(x - tx - wob) < 4.2 + rng.random((h, w)) * 0.8)
        m = np.zeros((h, w))
        m[soot] = 1
        c.over((44, 38, 34), np.repeat(np.repeat(m, 4, 0), 4, 1))
        m = tm.astype(float)
        tread = char * np.where((y % 3 == 0)[..., None], 1.5, 1.0)
        c.over(tread, np.repeat(np.repeat(m, 4, 0), 4, 1))
    # glowing embers in the char, then flame clusters (big at the top, dying out at the bottom)
    em = np.zeros((h, w))
    for tx in (17, 47):
        e = (np.abs(x - tx - wob) < 3.5) & (rng.random((h, w)) < 0.1 + 0.15 * (y < 80))
        em[e] = 1
    c.over((236, 96, 24), np.repeat(np.repeat(em, 4, 0), 4, 1))
    for tx in (17, 47):
        fy = rng.uniform(0, 6)
        while fy < 112:
            life = 1.0 - fy / 120.0
            size = life * rng.uniform(0.55, 1.1)
            n = 1 + int(rng.integers(0, 3))
            for f in range(n):
                fx = tx + wob[min(127, int(fy)), tx] + rng.uniform(-2.5, 2.5)
                fw, fh = 3.0 * size + 1.4, 13 * size + 3
                base_y = fy + fh + rng.uniform(-2, 2)
                lean = rng.uniform(-2.5, 2.5)
                for colr, k in (((190, 44, 14), 1.0), ((244, 124, 26), 0.74), ((255, 208, 74), 0.48), ((255, 248, 200), 0.22)):
                    pts = [(fx - fw * k, base_y), (fx - fw * k * 0.7 + lean * 0.3, base_y - fh * k * 0.5),
                           (fx + lean, base_y - fh * (0.35 + 0.65 * k)),
                           (fx + fw * k * 0.7 + lean * 0.3, base_y - fh * k * 0.5), (fx + fw * k, base_y)]
                    fm = c.mask().poly(pts).ellipse(fx - fw * k, base_y - fw * k, fx + fw * k, base_y + fw * k * 0.7).arr()
                    c.over(colr, fm)
            fy += 6 + 14 * rng.random() + 10 * (1 - life)
    return c.result()


@tex(22223, 'billboard_obey', kind='sign')
def billboard_obey():
    """Roadside billboard in plain black on white: OBEY / CONSUME / STAY ASLEEP. Steel frame,
    paper seams, a torn corner, catwalk with lamps along the bottom."""
    w, h = 256, 128
    rng = R(2223)
    y, x = yy_xx(w, h)
    paper = ramp(fbm(w, h, 4, 3, rng), [(0, (206, 202, 190)), (1, (232, 230, 220))])
    c = Canvas(w, h, bg=(40, 42, 40))
    c.over(paper, c.mask().rect(5, 5, 251, 101).arr())
    seams = c.mask()
    for sx in range(46, 251, 41):
        seams.rect(sx, 5, sx + 1, 101)
    c.over((170, 166, 156), seams.arr() * 0.8)
    ink = (14, 14, 16)
    draw_text(c, 'OBEY', 128, 9, 6.1, 6.6, ink, width=1.22, align='center')
    draw_text(c, 'CONSUME', 128, 61, 2.4, 2.45, ink, width=1.2, align='center')
    draw_text(c, 'STAY ASLEEP', 128, 84, 1.45, 1.45, ink, width=1.2, align='center')
    tear = c.mask().poly([(214, 5), (251, 5), (251, 42), (240, 30), (236, 34), (226, 18), (220, 20)]).arr()
    old = ramp(np.clip(y / 40.0, 0, 1), [(0, (60, 120, 180)), (1, (220, 180, 60))])
    c.over(old, tear)
    c.over((246, 240, 220), c.mask().poly([(220, 20), (226, 18), (236, 34), (240, 30), (232, 36), (224, 26)]).arr())
    drip = stretch(fbm(c.W, c.H, 24, 3, rng, cy=2), 0.6, 0.9) * c.mask().rect(5, 5, 251, 101).arr()
    c.over((120, 100, 70), drip * 0.3)
    _frame(c, w, 106, (66, 70, 66), 5)
    # catwalk, rail and lamps
    c.over((30, 32, 30), c.mask().rect(0, 106, 256, 128).arr())
    grate = c.mask().rect(0, 106, 256, 112)
    c.over((86, 88, 84), grate.arr())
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
        bx = 20 + b * 72
        tr = c.mask().line([(bx - 8, 128), (bx + 8, 112)], 1.5).line([(bx + 8, 128), (bx - 8, 112)], 1.5).arr()
        c.over((56, 58, 54), tr)
    for lx in range(30, 256, 50):
        c.over((50, 52, 50), c.mask().rect(lx + 2, 100, lx + 4, 107).arr())
        c.over((24, 24, 24), c.mask().poly([(lx - 4, 94), (lx + 10, 94), (lx + 8, 101), (lx - 2, 101)]).arr())
        c.over((240, 236, 200), c.mask().rect(lx - 3, 93, lx + 9, 95).arr())
    _dirt(c, rng, 0.66, 0.92, 0.3, 10)
    return c.result()


@tex(22224, 'entrance_door')
def entrance_door():
    """Automatic glass mall door, pair of leaves: aluminium frame, sensor header, dark glass with a
    reflection, push bars, ENTER decals, kick plates."""
    w, h = 64, 128
    rng = R(2224)
    y, x = yy_xx(w, h)
    alu = ramp(fbm(w, h, 2, 2, rng, cy=32) * 0.5 + fbm(w, h, 4, 2, rng) * 0.5, [(0, (132, 134, 136)), (1, (176, 178, 180))])
    c = Canvas(w, h, bg=alu)
    glass = ramp(np.clip(y / 128.0 + fbm(w, h, 4, 3, rng) * 0.3, 0, 1), [(0, (40, 54, 62)), (1, (14, 18, 22))])
    for gx0 in (7, 37):
        c.over(glass, c.mask().rect(gx0, 22, gx0 + 20, 106).arr())
    c.over((70, 74, 80), c.mask().rect(10, 34, 54, 46).arr() * 0.25 * c.mask().rect(7, 22, 57, 106).arr())
    refl = c.mask().poly([(9, 22), (17, 22), (7, 52), (7, 34)]).poly([(39, 22), (47, 22), (37, 52), (37, 34)])
    refl.poly([(20, 22), (23, 22), (11, 70), (9, 66)]).poly([(50, 22), (53, 22), (41, 70), (39, 66)])
    c.over((200, 214, 224), refl.arr() * 0.3)
    c.over((222, 226, 230), c.mask().rect(7, 54, 27, 56).rect(37, 54, 57, 56).arr() * 0.5)
    for gx0 in (7, 37):
        _btext(c, 'ENTER', gx0 + 10, 46, (236, 236, 230), align='center')
    for gx0 in (7, 37):
        c.over((50, 52, 54), c.mask().rect(gx0 + 1, 64, gx0 + 3, 69).rect(gx0 + 17, 64, gx0 + 19, 69).arr())
        c.over((200, 202, 204), c.mask().rect(gx0, 65, gx0 + 20, 68).arr())
        c.over((240, 242, 244), c.mask().rect(gx0, 65, gx0 + 20, 66).arr())
    edges = c.mask().rect(0, 0, 3, 128).rect(61, 0, 64, 128).rect(31, 18, 33, 128).rect(0, 18, 64, 19).arr()
    c.over((80, 82, 84), edges * 0.7)
    c.over((90, 92, 94), c.mask().rect(0, 2, 64, 17).arr() * 0.25)
    c.over((30, 30, 32), c.mask().rect(26, 7, 38, 13).arr())
    c.over((220, 40, 30), c.mask().rect(35, 9, 36.5, 10.5).arr())
    c.over((60, 62, 64), c.mask().rect(0, 108, 64, 109).arr())
    c.over((40, 40, 42), c.mask().rect(0, 124, 64, 128).arr())
    grime = stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85) * np.clip((np.arange(c.H)[:, None] / c.ss - 60) / 60, 0, 1)
    c.mul(1 - 0.4 * grime)
    return c.result()


@tex(22225, 'sign_lone_pine', kind='sign')
def sign_lone_pine():
    """Weathered roadside sign: LONE PINE MALL with a single pine, peeling paint, rust, holes."""
    w, h = 128, 64
    rng = R(2225)
    c = Canvas(w, h, bg=_panel_bg(w, h, (222, 212, 180), (200, 188, 156), rng, 0.4))
    green = (40, 84, 54)
    c.over(green, c.mask().rect(0, 0, 128, 5).rect(0, 59, 128, 64).rect(0, 0, 5, 64).rect(123, 0, 128, 64).arr())
    c.over((176, 60, 40), c.mask().rect(6, 6, 122, 7).rect(6, 57, 122, 58).arr())
    tree = c.mask()
    for k, (ty, tw) in enumerate(((14, 6), (21, 9), (28, 12), (35, 15))):
        tree.poly([(21, ty - 6), (21 + tw, ty + 6), (21 - tw, ty + 6)])
    c.over(green, tree.arr())
    c.over((70, 120, 76), c.mask().poly([(21, 8), (24, 13), (21, 13)]).poly([(21, 15), (26, 22), (21, 22)]).arr() * 0.8)
    c.over((96, 64, 40), c.mask().rect(19, 41, 23, 50).arr())
    c.over((120, 100, 70), c.mask().rect(10, 50, 33, 52).arr())
    peel = stretch(fbm(c.W, c.H, 12, 3, rng), 0.71, 0.73)
    primer = ramp(fbm(w, h, 16, 2, rng, cy=2), [(0, (176, 170, 150)), (1, (204, 196, 172))])
    c.over(primer, peel)
    c.over((90, 84, 72), np.clip(dilate(peel, 2) - peel, 0, 1) * 0.5)
    draw_text(c, 'LONE PINE', 39, 9, 1.55, 2.6, green, width=1.2, shadow=(150, 140, 110), sd=(0.8, 0.8))
    draw_text(c, 'MALL', 81, 31, 2.6, 2.4, (176, 60, 40), width=1.2, align='center', shadow=(150, 140, 110), sd=(0.8, 0.8))
    _btext(c, 'EST 1955', 81, 51, (90, 80, 60), align='center')
    c.over(primer, peel * (stretch(fbm(c.W, c.H, 24, 2, rng), 0.6, 0.62)))
    for bx, by in ((9, 9), (119, 9), (9, 55), (119, 55)):
        c.over((80, 76, 70), c.mask().circle(bx, by, 1.5).arr())
        c.over((120, 64, 32), c.mask().poly([(bx - 1, by + 1), (bx + 1, by + 1), (bx + 1.5, by + 14), (bx - 0.5, by + 10)]).arr() * 0.6)
    for hx, hy in ((60, 20), (98, 44), (105, 16)):
        c.over((170, 160, 140), c.mask().circle(hx, hy, 1.8).arr())
        c.over((16, 14, 12), c.mask().circle(hx, hy, 1.0).arr())
    _dirt(c, rng, 0.56, 0.86, 0.45, 4)
    return c.result()


@tex(22226, 'trash_can_ext', kind='sprite')
def trash_can_ext():
    """Outdoor trash can: domed lid with a mouth, green metal slats, steel bands."""
    w, h = 32, 64
    rng = R(2226)
    c = Canvas(w, h)
    xx = (np.arange(c.W) / c.ss - 16) / 12.0
    cyl = np.clip(1.15 - 0.55 * xx ** 2 - 0.15 * xx, 0.5, 1.2)[None, :] * np.ones((c.H, 1))
    body = c.mask().rect(4, 14, 28, 58).arr()
    c.over((20, 34, 24), body)
    sl = c.mask()
    for k in range(6):
        sl.rect(4.5 + k * 4, 15, 7.5 + k * 4, 57)
    slats = ramp(fbm(w, h, 2, 3, rng, cy=8), [(0, (44, 86, 54)), (1, (62, 110, 70))])
    c.over(slats, sl.arr())
    c.mul(cyl)
    for by in (16, 52):
        c.over((120, 124, 120), c.mask().rect(3.5, by, 28.5, by + 3).arr())
        c.over((170, 174, 170), c.mask().rect(3.5, by, 28.5, by + 1).arr())
    lid = c.mask().ellipse(3, 4, 29, 20).arr() * c.mask().rect(0, 0, 32, 16).arr()
    c.over((40, 70, 46), lid)
    c.over((70, 110, 76), c.mask().ellipse(7, 5, 18, 10).arr() * 0.8)
    c.over((12, 12, 12), c.mask().poly(_rrect(9, 10, 23, 15, 2)).arr())
    c.over((220, 216, 200), c.mask().poly([(13, 13), (18, 11), (19, 14)]).arr())
    c.over((50, 50, 52), c.mask().rect(5, 55, 9, 63).rect(23, 55, 27, 63).arr())
    c.mul(1 - 0.35 * stretch(fbm(c.W, c.H, 4, 3, rng), 0.55, 0.85))
    return _outline(c.result(), 0.55)


@tex(22227, 'newspaper_box', kind='sprite')
def newspaper_box():
    """Blue newspaper vending box: DAILY NUKE on the front, window with the paper, coin slot."""
    w, h = 32, 64
    rng = R(2227)
    c = Canvas(w, h)
    blue = _panel_bg(w, h, (52, 92, 170), (34, 64, 130), rng, 0.4)
    c.over(blue, c.mask().rect(1, 4, 31, 46).arr())
    c.over((80, 120, 196), c.mask().rect(1, 4, 31, 6).arr())
    c.over((24, 44, 96), c.mask().rect(1, 3, 31, 4).arr())
    _btext(c, 'DAILY', 2, 7, (250, 248, 236), False)
    _btext(c, 'NUKE', 16, 15, (250, 210, 60), False, align='center')
    c.over((30, 34, 40), c.mask().rect(3, 24, 24, 39).arr())
    c.over((214, 210, 196), c.mask().rect(5, 26, 22, 39).arr())
    _btext(c, 'UFO!', 14, 27, (20, 20, 20), align='center')
    c.over((110, 110, 110), c.mask().rect(6, 33, 21, 34).rect(6, 35, 18, 36).arr())
    c.over((160, 180, 200), c.mask().poly([(4, 25), (8, 25), (4, 32)]).arr() * 0.35)
    c.over((180, 184, 190), c.mask().rect(8, 40, 20, 42).arr())
    c.over((40, 40, 44), c.mask().rect(25, 25, 30, 33).arr())
    c.over((180, 180, 186), c.mask().rect(27, 26, 28, 29).arr())
    c.over((150, 150, 156), c.mask().rect(26, 30, 29, 32).arr())
    c.over((70, 72, 76), c.mask().rect(13, 46, 19, 60).arr())
    c.over((110, 112, 116), c.mask().rect(13, 46, 14, 60).arr())
    c.over((60, 62, 66), c.mask().rect(7, 60, 25, 64).arr())
    _dirt(c, rng, 0.6, 0.88, 0.35, 4)
    return _outline(c.result(), 0.55)


# =====================================================================================
# Priority B: cars 22240-22259, about 14 units per pixel.
#   side 128x40 (front at the right), front 64x40, rear 64x40, top 64x128 (front at the top).
# =====================================================================================

CAR_STYLES = {
    'red': dict(shape='sedan', paint=(156, 34, 30), trim='chrome', rim='chrome', seed=22240),
    'blue': dict(shape='hatch', paint=(48, 82, 150), trim='black', rim='cap', seed=22244),
    'police': dict(shape='sedan', paint=(30, 30, 34), paint2=(226, 226, 222), trim='black', rim='black', seed=22248),
    'wreck': dict(shape='sedan', paint=(36, 32, 30), trim='rust', rim='rust', wreck=True, seed=22252),
    'silver': dict(shape='wedge', paint=(170, 172, 176), trim='dark', rim='alloy', brushed=True, seed=22256),
}
_TRIM = {'chrome': ((164, 164, 170), (232, 232, 236)), 'black': ((34, 34, 38), (76, 76, 82)),
         'rust': ((92, 52, 30), (128, 76, 42)), 'dark': ((50, 52, 56), (92, 94, 100))}
_GLASS, _GLASS_HI = (24, 30, 42), (86, 104, 128)
_HEAD, _TAIL, _AMBER = (242, 238, 206), (200, 30, 26), (232, 148, 40)


def _poly(c, pts, colour, a=1.0, clip=None):
    m = c.mask().poly(pts).arr() * a
    if clip is not None:
        m = m * clip
    c.over(colour, m)
    return m


def _rect(c, x0, y0, x1, y1, colour, a=1.0, clip=None):
    m = c.mask().rect(x0, y0, x1, y1).arr() * a
    if clip is not None:
        m = m * clip
    c.over(colour, m)
    return m


def _mx(pts, W=64):
    """Mirror points left-right in a W-wide image."""
    return [(W - x, y) for x, y in pts]


def _paint(st, w, h, seed, which='paint'):
    rng = R(seed)
    rgb = col(st[which]) * (0.92 + 0.14 * fbm(w, h, 4, 3, rng))[..., None] * np.ones((h, w, 1))
    if st.get('brushed'):
        rgb = rgb * (0.9 + 0.16 * fbm(w, h, 1, 2, rng, cy=max(1, h // 2)))[..., None]
    if st.get('wreck'):
        rust = stretch(fbm(w, h, 6, 4, rng), 0.52, 0.74)
        rgb = mix(rgb, ramp(fbm(w, h, 12, 2, rng), [(0, (84, 42, 24)), (1, (132, 70, 36))]), rust * 0.8)
        ash = stretch(fbm(w, h, 8, 3, rng), 0.72, 0.8)
        rgb = mix(rgb, col((104, 100, 94)), ash * 0.7)
        rgb[speckle(w, h, 0.06, rng)] *= 0.6
    else:
        dirt = stretch(fbm(w, h, 6, 3, rng), 0.6, 0.9)
        rgb = mix(rgb, rgb * col((0.72, 0.68, 0.62)), dirt * 0.45)
    return rgb


def _glass(c, pts, st, rng):
    """Window: opaque dark glass with a sky gradient and a diagonal glint; on the wreck a burnt-out
    hole showing the charred interior (still opaque)."""
    m = c.mask().poly(pts).arr()
    Y = np.arange(c.H)[:, None] / c.ss
    X = np.arange(c.W)[None, :] / c.ss
    ys = [p[1] for p in pts]
    t = np.clip((Y - min(ys)) / max(1.0, max(ys) - min(ys)), 0, 1)
    if st.get('wreck'):
        c.over((20, 16, 14), m)
        springs = (((X % 3) < 0.7) | ((Y % 3) < 0.7)) * (t > 0.45)
        c.over((70, 50, 38), m * springs * 0.9)
        return m
    g = col(_GLASS_HI)[None, None] * (1 - t)[..., None] * 0.55 + col(_GLASS)[None, None] * (0.45 + 0.55 * t)[..., None]
    c.over(np.broadcast_to(g, (c.H, c.W, 3)), m)
    streak = (((X + Y * 0.9) % 23) < 2.6).astype(float)
    c.over(_GLASS_HI, m * streak * 0.7)
    return m


def _wheel(c, x, y, r, rim, flat=False):
    if flat:
        c.over((22, 22, 24), c.mask().ellipse(x - r * 1.16, y - r * 0.72, x + r * 1.16, y + r * 0.98).arr())
    else:
        c.over((22, 22, 24), c.mask().circle(x, y, r).arr())
        c.over((44, 44, 48), np.clip(c.mask().circle(x, y, r * 0.84).arr() - c.mask().circle(x, y, r * 0.66).arr(), 0, 1))
    rr = r * 0.6
    if rim == 'chrome':
        c.over((176, 176, 182), c.mask().circle(x, y, rr).arr())
        c.over((112, 112, 120), c.mask().circle(x + 0.3, y + 0.3, rr * 0.72).arr())
        c.over((230, 230, 236), c.mask().circle(x - 0.2, y - 0.2, rr * 0.3).arr())
    elif rim == 'cap':
        c.over((150, 152, 158), c.mask().circle(x, y, rr).arr())
        holes = c.mask()
        for k in range(6):
            a = k * math.pi / 3
            holes.circle(x + math.cos(a) * rr * 0.62, y + math.sin(a) * rr * 0.62, rr * 0.18)
        c.over((50, 50, 56), holes.arr())
        c.over((200, 202, 208), c.mask().circle(x, y, rr * 0.25).arr())
    elif rim == 'black':
        c.over((46, 46, 50), c.mask().circle(x, y, rr).arr())
        c.over((180, 180, 186), c.mask().circle(x, y, rr * 0.38).arr())
    elif rim == 'alloy':
        c.over((134, 136, 142), c.mask().circle(x, y, rr).arr())
        holes = c.mask()
        for k in range(5):
            a = k * 2 * math.pi / 5 - math.pi / 2
            holes.circle(x + math.cos(a) * rr * 0.58, y + math.sin(a) * rr * 0.58, rr * 0.24)
        c.over((40, 40, 44), holes.arr())
        c.over((190, 192, 198), c.mask().circle(x, y, rr * 0.22).arr())
    else:  # rust: bare burnt rim
        c.over((86, 52, 32), c.mask().circle(x, y, rr * 0.95).arr())
        c.over((44, 32, 26), c.mask().circle(x, y, rr * 0.66).arr())
        c.over((120, 78, 48), c.mask().circle(x - 0.4, y - 0.4, rr * 0.22).arr())


_SIDE = {
    'sedan': dict(body=[(5, 34), (3, 31), (2.5, 23), (4, 17.5), (31, 15.5), (45, 7), (75, 7), (90, 15.5), (119, 16.5),
                        (123.5, 18.5), (125.5, 23), (125.5, 31), (123, 34)],
                  house=[(31, 15.5), (45, 7), (75, 7), (90, 15.5)],
                  glass=[(35.5, 15), (46.5, 8.3), (73.6, 8.3), (87, 15)], bp=(59.5, 62),
                  wheels=(25, 101), wy=30.8, wr=8, belt=15.5, crease=22, rocker=31,
                  seams=(36.5, 61, 88.5), handles=(52, 80), mirror=86,
                  head=(122, 18.5, 125.5, 21.5), tail=(2.5, 17.5, 6, 22),
                  bump_r=(1.5, 23.5, 8, 28.5), bump_f=(120, 23.5, 126.5, 28.5)),
    'hatch': dict(body=[(14, 34), (12, 31), (11.5, 21), (13, 13), (18, 7), (64, 7), (80, 15.5), (110, 17), (114.5, 19),
                        (116.5, 23), (116.5, 31), (114, 34)],
                  house=[(13, 15.5), (13, 13), (18, 7), (64, 7), (80, 15.5)],
                  glass=[(16, 15), (19.5, 8.3), (63, 8.3), (77, 15)], bp=(26, 31),
                  wheels=(30, 96), wy=31.4, wr=7.5, belt=15.5, crease=22, rocker=31,
                  seams=(50.5, 79.5), handles=(54,), mirror=76.5,
                  head=(113, 18.5, 116.5, 21.5), tail=(11.5, 14, 14.5, 21),
                  bump_r=(10.5, 23, 16, 28.5), bump_f=(111, 23, 117.5, 28.5)),
    'wedge': dict(body=[(6, 34), (4, 31), (3.5, 18), (5, 15.5), (20, 14), (41, 8.5), (63, 8.5), (79, 14.5), (121, 21),
                        (124.5, 23), (124.5, 31), (122, 34)],
                  house=[(20, 14), (41, 8.5), (63, 8.5), (79, 14.5)],
                  glass=[(43, 14.3), (45.5, 9.6), (62, 9.6), (76, 14.3)], bp=None,
                  wheels=(26, 100), wy=31, wr=8, belt=14.5, crease=21, rocker=27,
                  seams=(41, 79), handles=(70,), mirror=75.5,
                  head=(119.5, 21, 124.5, 23.5), tail=(3.5, 18, 6.5, 23),
                  bump_r=(2.5, 24, 8, 30), bump_f=(119, 24, 125.5, 30)),
}


def _car_side(name, flip_text=False):
    st = CAR_STYLES[name]
    g = _SIDE[st['shape']]
    w, h = 128, 40
    rng = R(st['seed'])
    c = Canvas(w, h)
    sk = 2 if st.get('wreck') else 0

    def S(pts):
        return [(x, y + sk) for x, y in pts]

    trim, trim_hi = _TRIM[st['trim']]
    Y = np.arange(h)[:, None] * np.ones((1, w))
    vs = np.where(Y < g['crease'] + sk, 1.08, 0.94) * np.where(Y >= g['rocker'] + sk, 0.7, 1.0)
    vs = np.where(Y < g['belt'] + sk, 1.16, vs)
    bm = c.mask().poly(S(g['body'])).arr()
    c.over(_paint(st, w, h, st['seed']) * vs[..., None], bm)
    if name == 'police':
        wm = c.mask().poly(S(g['house'])).rect(g['seams'][0], g['belt'], g['seams'][2], 34).arr() * bm
        c.over(_paint(st, w, h, st['seed'] + 1, 'paint2') * vs[..., None], wm)
    _rect(c, 4, g['crease'] + sk, 124, g['crease'] + sk + 0.8, (255, 255, 255), 0.22, bm)
    _rect(c, 4, g['crease'] + sk + 0.8, 124, g['crease'] + sk + 1.6, (0, 0, 0), 0.25, bm)
    _glass(c, S(g['glass']), st, rng)
    if g['bp']:
        _rect(c, g['bp'][0], 6, g['bp'][1], g['belt'] + sk, (28, 28, 32) if st['shape'] == 'sedan' else st['paint'],
              clip=c.mask().poly(S(g['house'])).arr())
    if st['trim'] == 'chrome':
        _rect(c, g['glass'][0][0] - 1, g['belt'] - 0.6, g['glass'][3][0] + 1, g['belt'] + 0.4, trim_hi)
    for wx in g['wheels']:
        _poly(c, [(wx + (g['wr'] + 2.2) * math.cos(a / 12 * math.pi), g['wy'] + sk - (g['wr'] + 2.2) * math.sin(a / 12 * math.pi))
                  for a in range(13)], (14, 14, 16), clip=bm)
        _wheel(c, wx, g['wy'] + sk + (1.2 if sk else 0), g['wr'], st['rim'], flat=bool(sk))
    seam = c.mask()
    for sx in g['seams']:
        seam.rect(sx - 0.25, g['belt'] + sk, sx + 0.35, 31 + sk)
    c.over((10, 10, 12), seam.arr() * bm * 0.75)
    for hx in g['handles']:
        _rect(c, hx, 18.6 + sk, hx + 3, 19.6 + sk, trim_hi if st['trim'] == 'chrome' else (24, 24, 26))
    mx = g['mirror']
    _poly(c, S([(mx, 12.5), (mx + 3.5, 12.5), (mx + 3.5, 15.5), (mx + 1, 15.5)]), (30, 30, 34))
    hx0, hy0, hx1, hy1 = g['head']
    tx0, ty0, tx1, ty1 = g['tail']
    if st.get('wreck'):
        _rect(c, hx0, hy0 + sk, hx1, hy1 + sk, (20, 18, 16))
        _rect(c, tx0, ty0 + sk, tx1, ty1 + sk, (60, 24, 20))
    else:
        _rect(c, hx0, hy0, hx1, hy1, _HEAD)
        _rect(c, hx0 - 3.5, hy1 + 0.8, hx0 - 0.5, hy1 + 2.4, _AMBER)
        _rect(c, tx0, ty0, tx1, ty1, _TAIL)
        _rect(c, tx0, ty0, tx1, ty0 + 1, (255, 120, 100))
    for (x0, y0, x1, y1), keep in ((g['bump_r'], True), (g['bump_f'], not st.get('wreck'))):
        if keep:
            _rect(c, x0, y0 + sk, x1, y1 + sk, trim)
            _rect(c, x0, y0 + sk, x1, y0 + sk + 1, trim_hi)
    if st['shape'] == 'wedge':
        # louvred fastback, dark lower panels, side vent, gull-wing door seams, gadget box on the deck
        _poly(c, [(21, 13.6), (40.5, 8.9), (42, 10.5), (23, 15.2)], (26, 26, 30))
        sl = c.mask()
        for k in range(7):
            t = (k + 0.5) / 7
            px, py = 21 + 19.5 * t, 13.6 - 4.7 * t
            sl.line([(px, py), (px + 1.5, py + 1.6)], 0.6)
        c.over((110, 112, 118), sl.arr())
        c.over((40, 40, 44), c.mask().rect(5, 27, 123, 34).arr() * bm)
        for wx in g['wheels']:
            _poly(c, [(wx + 10.2 * math.cos(a / 12 * math.pi), 31 - 10.2 * math.sin(a / 12 * math.pi)) for a in range(13)],
                  (14, 14, 16), clip=bm)
            _wheel(c, wx, 31, 8, st['rim'])
        vent = c.mask()
        for k in range(4):
            vent.rect(33, 17.5 + k * 1.6, 38, 18.3 + k * 1.6)
        c.over((20, 20, 22), vent.arr())
        c.over((40, 42, 46), c.mask().line([(41, 9), (41, 27), (79, 27), (79, 14.5)], 0.5).arr() * 0.9)
        _rect(c, 7, 11, 17, 15.6, (78, 80, 86))
        _rect(c, 8, 12, 16, 13, (36, 36, 40))
        _rect(c, 9, 9.5, 11, 11, (120, 122, 128))
        c.over((180, 140, 60), c.mask().line([(17, 13), (21, 12), (23, 14.2)], 0.6).arr())
    if name == 'police':
        _rect(c, 56, 3.5, 64, 7, (44, 44, 48))
        _rect(c, 56.5, 3.8, 60, 6.6, (40, 90, 236))
        _rect(c, 60, 3.8, 63.5, 6.6, (230, 36, 30))
        _rect(c, 59.5, 3.5, 60.5, 7, (200, 200, 206))
        _rect(c, 87, 11.5, 89.5, 13.5, (190, 190, 196))
        _btext(c, 'MALL COPS', 62, 23, (20, 20, 24), align='center', flip=flip_text)
        c.over((220, 180, 60), c.mask().poly(_star(96, 22.5, 3.2, 1.4)).arr())
        _rect(c, 125, 21, 127.5, 31, (24, 24, 28))
        _rect(c, 123, 21, 127.5, 22.2, (24, 24, 28))
        _rect(c, 123, 29.5, 127.5, 30.7, (24, 24, 28))
    if st.get('wreck'):
        c.over((20, 18, 16), c.mask().ellipse(64, 23, 74, 29).ellipse(98, 17, 108, 21).arr() * bm * 0.5)
        c.over((24, 20, 18), c.mask().line([(92, 16.5 + sk), (118, 16.8 + sk)], 0.6).arr())
        _poly(c, [(119, 25 + sk), (126.5, 28 + sk), (125.5, 31 + sk), (118, 28 + sk)], (100, 58, 34))
        soot = stretch(fbm(c.W, c.H, 8, 3, rng), 0.5, 0.75) * np.clip(1.2 - np.arange(c.H)[:, None] / c.ss / 24, 0, 1)
        c.mul(1 - 0.5 * soot, bm)
    return _outline(c.result(), 0.5)


_FRONT = {
    'sedan': dict(x0=6, x1=58, roof=5, hood=15.5, belt=18, bump=(27.5, 31.5)),
    'hatch': dict(x0=8, x1=56, roof=4.5, hood=16, belt=18.5, bump=(27, 31.5)),
    'wedge': dict(x0=5, x1=59, roof=9, hood=18.5, belt=21, bump=(26.5, 31.5)),
}


def _car_end(name, rear):
    """Front (rear=False) or rear view, 64x40, body centred."""
    st = CAR_STYLES[name]
    g = _FRONT[st['shape']]
    w, h = 64, 40
    rng = R(st['seed'] + (2 if rear else 1))
    c = Canvas(w, h)
    x0, x1, roof, hood, belt = g['x0'], g['x1'], g['roof'], g['hood'], g['belt']
    sk = 2 if st.get('wreck') else 0
    trim, trim_hi = _TRIM[st['trim']]
    paint = _paint(st, w, h, st['seed'] + 7)
    top = _paint(st, w, h, st['seed'] + 8, 'paint2') if name == 'police' else paint
    for tx in (x0 + 1, x1 - 9):
        if sk:
            _poly(c, _rrect(tx - 1, 31, tx + 9, 39.5, 1.5), (24, 24, 26))
        else:
            _poly(c, _rrect(tx, 29.5, tx + 8, 39.5, 1.6), (24, 24, 26))
            _rect(c, tx + 1, 30.5, tx + 2, 38.5, (52, 52, 56))
    _rect(c, x0 + 8, 31 + sk, x1 - 8, 35.5 + sk, (20, 20, 22))
    body = [(x0, belt + sk), (x1, belt + sk), (x1 + 0.5, 31 + sk), (x1 - 1.5, 34 + sk), (x0 + 1.5, 34 + sk), (x0 - 0.5, 31 + sk)]
    bm = _poly(c, body, paint * 0.95)
    _poly(c, [(x0 + 2.5, hood + sk), (x1 - 2.5, hood + sk), (x1, belt + sk), (x0, belt + sk)], paint * 1.18)
    _poly(c, [(x0 + 5.5, hood + sk + 0.3), (x1 - 5.5, hood + sk + 0.3), (x1 - 11.5, roof + sk), (x0 + 11.5, roof + sk)], top * 1.1)
    _rect(c, x0 + 11.5, roof + sk, x1 - 11.5, roof + sk + 0.8, (255, 255, 255), 0.25)
    gl = [(x0 + 7.5, hood + sk), (x1 - 7.5, hood + sk), (x1 - 12.5, roof + 1.8 + sk), (x0 + 12.5, roof + 1.8 + sk)]
    _glass(c, gl, st, rng)
    if not rear:
        for mx in (x0 - 2.5, x1 - 1):
            _rect(c, mx, hood - 2.5 + sk, mx + 3.5, hood + 1 + sk, top if name == 'police' else paint)
            _rect(c, mx, hood + 0.4 + sk, mx + 3.5, hood + 1 + sk, (20, 20, 22))
    shape = st['shape']
    by0, by1 = g['bump']
    ly0 = belt + 2 + sk
    if not rear:
        if shape == 'wedge':
            _rect(c, x0 + 2, ly0, x1 - 2, ly0 + 4.5, (26, 26, 30))
            for lx in (x0 + 3, x1 - 15):
                _rect(c, lx, ly0 + 0.8, lx + 12, ly0 + 3.6, _HEAD)
            gr = c.mask()
            for k in range(3):
                gr.rect(x0 + 17, ly0 + 0.8 + k * 1.2, x1 - 17, ly0 + 1.4 + k * 1.2)
            c.over((90, 92, 98), gr.arr())
        else:
            gx0, gx1 = (21, 43) if shape == 'sedan' else (23, 41)
            gy1 = ly0 + (6 if shape == 'sedan' else 3)
            _rect(c, gx0, ly0, gx1, gy1, (24, 24, 28))
            bars = c.mask()
            for k in range(int((gy1 - ly0) // 1.5)):
                bars.rect(gx0 + 0.5, ly0 + 0.6 + k * 1.5, gx1 - 0.5, ly0 + 1.2 + k * 1.5)
            c.over(trim_hi if st['trim'] == 'chrome' else (70, 70, 76), bars.arr())
            if shape == 'sedan':
                lamp = [(x0 + 2, ly0, x0 + 7.2, ly0 + 5), (x0 + 7.8, ly0, x0 + 13, ly0 + 5)]
            else:
                lamp = [(x0 + 2, ly0, x0 + 11, ly0 + 4.5)]
            for lx0, lyy0, lx1, lyy1 in lamp:
                for a0, a1 in ((lx0, lx1), (w - lx1, w - lx0)):
                    _rect(c, a0, lyy0, a1, lyy1, (20, 18, 16) if sk else _HEAD)
                    if not sk:
                        _rect(c, a0, lyy0, a1, lyy0 + 1, (255, 255, 240))
            if not sk:
                for a0 in (x0 + 2, x1 - 8):
                    _rect(c, a0, ly0 + 5.6, a0 + 6, ly0 + 7, _AMBER)
        if not sk:
            _rect(c, x0 - 1, by0 + sk, x1 + 1, by1 + sk, trim)
            _rect(c, x0 - 1, by0 + sk, x1 + 1, by0 + sk + 1, trim_hi)
            if shape != 'wedge':
                _rect(c, 28.5, by0 + 0.5, 35.5, by1 - 0.5, (226, 224, 214))
        else:
            _poly(c, [(x0 - 1, by0 + 2), (24, by0 + 1), (24, by0 + 3), (x0, by0 + 5)], trim)
    else:
        if shape == 'wedge':
            # louvres over the rear glass, black lamp band, OUTATIME plate
            sl = c.mask()
            for k in range(5):
                sl.rect(x0 + 10, roof + 2.5 + k * 1.6, x1 - 10, roof + 3.3 + k * 1.6)
            c.over((16, 16, 18), sl.arr())
            _rect(c, x0 + 1, ly0 - 0.5, x1 - 1, ly0 + 4.5, (26, 26, 30))
            for lx in (x0 + 2, x1 - 16):
                _rect(c, lx, ly0, lx + 14, ly0 + 4, _TAIL)
                rib = c.mask()
                for k in range(1, 7):
                    rib.rect(lx + k * 2, ly0, lx + k * 2 + 0.5, ly0 + 4)
                c.over((90, 14, 12), rib.arr())
            _rect(c, x0 - 1, by0, x1 + 1, by1, trim)
            _rect(c, 13.5, 26.5, 50.5, 34, (30, 40, 90))
            _rect(c, 14.5, 27.5, 49.5, 33, (236, 234, 224))
            _btext(c, 'OUTATIME', 32, 28, (30, 46, 120), align='center')
            _rect(c, 18, 34, 21, 35.5, (60, 62, 66))
            _rect(c, 43, 34, 46, 35.5, (60, 62, 66))
        else:
            if shape == 'sedan':
                lamps = [(x0 + 0.5, ly0, x0 + 14, ly0 + 6)]
            else:
                lamps = [(x0 + 0.5, ly0 - 4, x0 + 5, ly0 + 6)]
            for lx0, lyy0, lx1, lyy1 in lamps:
                for a0, a1 in ((lx0, lx1), (w - lx1, w - lx0)):
                    _rect(c, a0, lyy0, a1, lyy1, (50, 20, 18) if sk else _TAIL)
                    if not sk:
                        _rect(c, a0, lyy1 - 2, a1, lyy1 - 0.8, (240, 236, 220) if shape == 'sedan' else _AMBER)
                        _rect(c, a0, lyy0, a1, lyy0 + 1, (255, 110, 90))
            _rect(c, 26, ly0 + 0.5, 38, ly0 + 5.5, (40, 40, 44))
            _rect(c, 26.5, ly0 + 1, 37.5, ly0 + 5, (120, 110, 96) if sk else (226, 224, 214))
            _rect(c, 28, ly0 + 2, 36, ly0 + 3.5, (40, 40, 50) if sk else (40, 60, 120))
            _rect(c, x0 - 1, by0 + sk, x1 + 1, by1 + sk, trim)
            _rect(c, x0 - 1, by0 + sk, x1 + 1, by0 + sk + 1, trim_hi)
            _rect(c, 45, by1 + sk, 48, by1 + sk + 2, (50, 50, 54))
    if name == 'police':
        _rect(c, 15, roof - 3, 49, roof + 0.5, (40, 40, 44))
        _rect(c, 15.5, roof - 2.6, 31, roof, (230, 36, 30) if not rear else (40, 90, 236))
        _rect(c, 33, roof - 2.6, 48.5, roof, (40, 90, 236) if not rear else (230, 36, 30))
        _rect(c, 31, roof - 2.6, 33, roof, (210, 210, 214))
        if not rear:
            pb = c.mask().rect(19, ly0 - 1, 21, by1 + 1).rect(43, ly0 - 1, 45, by1 + 1).rect(19, ly0 + 2, 45, ly0 + 3.5)
            c.over((20, 20, 24), pb.arr())
    if sk:
        soot = stretch(fbm(c.W, c.H, 8, 3, rng), 0.45, 0.75)
        c.mul(1 - 0.45 * soot, bm)
    return _outline(c.result(), 0.5)


_TOP = {
    'sedan': dict(x0=6, x1=58, y0=3, y1=125, r=6, ws=(40, 54), roof=(54, 82), rw=(82, 93), inset=7.5),
    'hatch': dict(x0=8, x1=56, y0=12, y1=116, r=6, ws=(40, 54), roof=(54, 94), rw=(94, 106), inset=7),
    'wedge': dict(x0=5, x1=59, y0=4, y1=124, r=7, ws=(56, 67), roof=(67, 83), rw=(83, 104), inset=8.5),
}


def _car_top(name):
    st = CAR_STYLES[name]
    g = _TOP[st['shape']]
    w, h = 64, 128
    rng = R(st['seed'] + 3)
    c = Canvas(w, h)
    x0, x1, y0, y1, ins = g['x0'], g['x1'], g['y0'], g['y1'], g['inset']
    trim, trim_hi = _TRIM[st['trim']]
    X = (np.arange(w)[None, :] - 32) / ((x1 - x0) / 2.0)
    lat = np.clip(1.1 - 0.4 * X ** 2 - 0.06 * X, 0.5, 1.2) * np.ones((h, 1))
    paint = _paint(st, w, h, st['seed'] + 9) * lat[..., None]
    for mx in (x0 - 3, x1 - 1):
        _rect(c, mx, g['ws'][0] + 3, mx + 4, g['ws'][0] + 7, (30, 30, 34))
    bm = _poly(c, _rrect(x0, y0, x1, y1, g['r']), paint)
    if st['shape'] == 'wedge':
        cut = [(x0 - 1, y0 - 1), (x0 + 3, y0 - 1), (x0 - 1, y0 + 14)]
        c.a *= 1 - c.mask().poly(cut).poly(_mx(cut)).arr()
    ws0, ws1 = g['ws']
    r0, r1 = g['roof']
    rw0, rw1 = g['rw']
    _rect(c, x0, ws0 - 0.6, x1, ws0, (0, 0, 0), 0.4, bm)
    _glass(c, [(x0 + 4, ws0), (x1 - 4, ws0), (x1 - ins, ws1), (x0 + ins, ws1)], st, rng)
    top = _paint(st, w, h, st['seed'] + 10, 'paint2') * lat[..., None] if name == 'police' else paint
    _rect(c, x0 + ins, r0, x1 - ins, r1, top * 1.12)
    for side in (False, True):
        pts = [(x0 + 2.5, ws1 - 4), (x0 + ins, ws1), (x0 + ins, r1), (x0 + 2.5, r1 + 4)]
        _glass(c, _mx(pts) if side else pts, st, rng)
    if st['shape'] == 'wedge':
        lv = [(x0 + ins, rw0), (x1 - ins, rw0), (x1 - 3.5, rw1), (x0 + 3.5, rw1)]
        _poly(c, lv, (22, 22, 26))
        sl = c.mask()
        for k in range(int((rw1 - rw0) // 2)):
            sl.rect(x0 + 3, rw0 + 1 + k * 2, x1 - 3, rw0 + 1.8 + k * 2)
        c.over(paint * 0.95, sl.arr() * c.mask().poly(lv).arr())
        c.over((60, 62, 68), c.mask().rect(31.6, r0, 32.4, r1).arr())
        _rect(c, x0 + 4, rw1 + 3, x1 - 4, rw1 + 4, (30, 30, 34), 0.8)
        vents = c.mask()
        for k in range(4):
            vents.rect(x0 + 6, rw1 + 6 + k * 2, x0 + 16, rw1 + 7 + k * 2).rect(x1 - 16, rw1 + 6 + k * 2, x1 - 6, rw1 + 7 + k * 2)
        c.over((24, 24, 28), vents.arr())
        _poly(c, [(32 + 5.5 * math.cos(a), 112 + 5.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)], (80, 82, 88))
        _poly(c, [(32 + 3.5 * math.cos(a), 112 + 3.5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)], (40, 40, 44))
        c.over((200, 160, 70), c.mask().line([(27, 112), (20, 116)], 0.7).line([(37, 112), (44, 116)], 0.7).arr())
    else:
        _glass(c, [(x0 + ins, rw0), (x1 - ins, rw0), (x1 - 3.5, rw1), (x0 + 3.5, rw1)], st, rng)
        _rect(c, x0 + 3, rw1 + 1.2, x1 - 3, rw1 + 1.8, (0, 0, 0), 0.35)
    for yy in (y0, y1 - 3):
        _rect(c, x0, yy, x1, yy + 3, trim, clip=bm)
        _rect(c, x0, yy, x1, yy + 0.8, trim_hi, clip=bm)
    if not st.get('wreck'):
        for a0 in (x0 + 3, x1 - 13):
            _rect(c, a0, y0 + 2.6, a0 + 10, y0 + 4.4, _HEAD)
            _rect(c, a0, y1 - 4.4, a0 + 10, y1 - 2.8, _TAIL)
    _rect(c, 31.6, y0 + 4, 32.4, ws0 - 2, (255, 255, 255), 0.18)
    if name == 'police':
        _rect(c, x0 + ins - 1, r0 + 7, x1 - ins + 1, r0 + 12, (40, 40, 44))
        _rect(c, x0 + ins - 0.5, r0 + 7.5, 31, r0 + 11.5, (230, 36, 30))
        _rect(c, 33, r0 + 7.5, x1 - ins + 0.5, r0 + 11.5, (40, 90, 236))
        _rect(c, 31, r0 + 7.5, 33, r0 + 11.5, (210, 210, 214))
        _btext(c, '07', 32, r0 + 16, (20, 20, 24), False, align='center')
    if st.get('wreck'):
        c.over((22, 20, 18), c.mask().circle(22, ws1 + 3, 3).arr())
        c.over((60, 40, 30), np.clip(c.mask().circle(22, ws1 + 3, 3).arr() - c.mask().circle(22, ws1 + 3, 2).arr(), 0, 1))
        c.over((24, 20, 18), c.mask().line([(x0 + 4, ws0 - 3), (x1 - 4, ws0 - 2)], 0.7).arr())
        soot = stretch(fbm(c.W, c.H, 8, 3, rng), 0.45, 0.75)
        c.mul(1 - 0.5 * soot, bm)
    return _outline(c.result(), 0.5)


def _car_views(name, base, label):
    tex(base, f'car_{label}_side', kind='sprite')(lambda: _car_side(name))
    tex(base + 1, f'car_{label}_front', kind='sprite')(lambda: _car_end(name, False))
    tex(base + 2, f'car_{label}_rear', kind='sprite')(lambda: _car_end(name, True))
    tex(base + 3, f'car_{label}_top', kind='sprite')(lambda: _car_top(name))


_car_views('red', 22240, 'sedan_red')
_car_views('blue', 22244, 'hatch_blue')
_car_views('police', 22248, 'police')
# the police car's left side: the map shows the side picture flipped there, so its lettering is drawn mirrored
tex(22228, 'car_police_side_l', kind='sprite')(lambda: _car_side('police', flip_text=True))
_car_views('wreck', 22252, 'wreck')
_car_views('silver', 22256, 'gullwing')


# =====================================================================================
# Priority C: garage B1 and the security office 22260-22267
# =====================================================================================

@tex(22260, 'garage_wall_b1', kind='sign')
def garage_wall_b1():
    """Lower garage wall, like garage_wall_p1: big B1 on a red band, ^ MALL, yellow stripe, damp."""
    w, h = 128, 64
    rng = R(2260)
    y, x = yy_xx(w, h)
    base = ramp(fbm(w, h, 8, 4, rng), [(0, (88, 88, 84)), (1, (120, 118, 112))])
    base[(y % 32 == 0)] *= 0.8
    c = Canvas(w, h, bg=base)
    c.over((150, 42, 36), c.mask().rect(0, 16, 128, 48).arr())
    draw_text(c, 'B1', 8, 19, 3.6, 3.7, (236, 236, 230), width=1.1)
    draw_text(c, '^ MALL', 54, 26, 1.75, 2.1, (236, 236, 230), width=1.1)
    c.over((214, 190, 70), c.mask().rect(0, 50, 128, 53).arr())
    efflo = stretch(fbm(c.W, c.H, 20, 3, rng, cy=2), 0.62, 0.88) * np.clip(1 - np.arange(c.H)[:, None] / c.ss / 40, 0, 1)
    c.over((200, 200, 190), efflo * 0.45)
    stain = stretch(fbm(w * 4, h * 4, 6, 4, rng), 0.55, 0.85)
    c.mul(1 - 0.45 * stain)
    wet = stretch(fbm(c.W, c.H, 6, 3, rng), 0.5, 0.8) * np.clip((np.arange(c.H)[:, None] / c.ss - 52) / 12, 0, 1)
    c.mul(1 - 0.4 * wet)
    return c.result()


@tex(22261, 'garage_arrow')
def garage_arrow():
    """Garage floor concrete (as 22130) with a worn white arrow pointing up (to the top of the tile)."""
    rng = R(2261)
    floor = _garage_floor(R(130), False).astype(float)
    c = Canvas(64, 64, bg=floor)
    arrow = c.mask().poly([(32, 7), (47, 26), (37, 26), (37, 57), (27, 57), (27, 26), (17, 26)]).arr()
    worn = stretch(fbm(c.W, c.H, 8, 3, rng), 0.3, 0.42) * (0.75 + 0.25 * (rng.random((c.H, c.W)) > 0.3))
    c.over((222, 222, 214), arrow * worn * 0.92)
    return c.result()


@tex(22262, 'sign_security', kind='sign')
def sign_security():
    """MALL SECURITY door plate: navy, gold rule, a gold badge with a star."""
    w, h = 128, 32
    rng = R(2262)
    c = Canvas(w, h, bg=_panel_bg(w, h, (34, 46, 92), (20, 28, 62), rng, 0.35))
    gold = (222, 180, 70)
    shield = [(8, 6), (16, 4), (24, 6), (24, 16), (16, 28), (8, 16)]
    c.over((90, 64, 20), c.mask().poly([(px + 1, py + 1) for px, py in shield]).arr())
    c.over(gold, c.mask().poly(shield).arr())
    c.over((250, 224, 130), c.mask().poly([(8, 6), (16, 4), (16, 28), (8, 16)]).arr() * 0.5)
    c.over((30, 40, 84), c.mask().poly(_star(16, 14, 6, 2.6)).arr())
    draw_text(c, 'MALL SECURITY', 31, 5, 1.2, 1.55, (240, 236, 224), width=1.1, shadow=(8, 10, 24), sd=(0.7, 0.7))
    c.over(gold, c.mask().rect(31, 18.5, 123, 19.5).arr())
    _btext(c, 'AUTHORIZED STAFF ONLY', 77, 22, gold, align='center')
    _frame(c, w, h, (150, 120, 50), 2)
    _dirt(c, rng, 0.6, 0.9, 0.3, 4)
    return c.result()


def _cctv_view(kind, rng):
    """One 24x20 CCTV picture as phosphor intensity in [0,1]."""
    w, h = 24, 20
    c = Canvas(w, h, bg=(0, 0, 0), ss=2)
    v = lambda k: (k * 255, 0, 0)
    if kind == 'static':
        out = rng.random((h, w))
        out[rng.integers(0, h)] = 1.0
        return out
    if kind in ('corridor', 'figure', 'dark'):
        c.over(v(0.18), c.mask().poly([(0, 0), (24, 0), (14, 7), (10, 7)]).arr())
        c.over(v(0.55), c.mask().poly([(0, 20), (24, 20), (14, 10), (10, 10)]).arr())
        c.over(v(0.35), c.mask().poly([(0, 0), (10, 7), (10, 10), (0, 20)]).poly([(24, 0), (14, 7), (14, 10), (24, 20)]).arr())
        c.over(v(0.85), c.mask().rect(10, 7, 14, 10).arr())
        for t in (0.2, 0.5, 0.8):
            c.over(v(0.12), c.mask().poly([(10 * t, 7 * t + 2), (10 * t + 2, 7 * t + 3), (10 * t + 2, 20 - 10 * t - 3), (10 * t, 20 - 10 * t - 2)]).arr())
            c.over(v(1.0), c.mask().circle(12, 7 * t, 0.7 * (1.2 - t)).arr())
        if kind == 'figure':
            c.over(v(0.05), c.mask().ellipse(13, 6, 17, 10).poly([(12, 10), (18, 10), (19, 18), (11, 18)]).arr())
    elif kind == 'escalator':
        c.over(v(0.3), c.mask().rect(0, 0, 24, 20).arr())
        steps = c.mask()
        for k in range(8):
            steps.poly([(2 + k * 2.4, 18 - k * 2), (8 + k * 2.4, 18 - k * 2), (8 + k * 2.4, 19 - k * 2), (2 + k * 2.4, 19 - k * 2)])
        c.over(v(0.75), steps.arr())
        c.over(v(0.1), c.mask().line([(1, 14), (19, 0)], 1.2).line([(8, 20), (24, 6)], 1.2).arr())
    elif kind == 'parking':
        c.over(v(0.5), c.mask().rect(0, 0, 24, 8).arr())
        c.over(v(0.25), c.mask().rect(0, 8, 24, 20).arr())
        cars = c.mask()
        for k in range(5):
            cars.rect(1 + k * 5, 10, 4 + k * 5, 12.5)
        for k in range(3):
            cars.rect(2 + k * 8, 15, 8 + k * 8, 19)
        c.over(v(0.7), cars.arr())
        c.over(v(0.9), c.mask().rect(11, 2, 12, 9).rect(9, 2, 14, 3).arr())
    elif kind == 'atrium':
        c.over(v(0.4), c.mask().rect(0, 0, 24, 20).arr())
        c.over(v(0.2), c.mask().rect(0, 0, 24, 6).arr())
        c.over(v(0.8), c.mask().ellipse(5, 9, 19, 16).arr())
        c.over(v(0.3), c.mask().ellipse(8, 10.5, 16, 14.5).arr())
        c.over(v(0.6), c.mask().circle(2, 12, 3).circle(22, 12, 3).arr())
    out = c.result()[..., 0].astype(float) / 255.0
    if kind == 'dark':
        out *= 0.25
    return np.clip(out + rng.normal(0, 0.06, out.shape), 0, 1)


@tex(22263, 'cctv_monitors', kind='sign')
def cctv_monitors():
    """Security office monitor wall: 4x2 beige CRTs with green CCTV views of the mall, camera
    labels, one screen full of static, one with a lurking figure."""
    w, h = 128, 64
    rng = R(2263)
    c = Canvas(w, h, bg=(34, 34, 36))
    views = ['corridor', 'escalator', 'static', 'parking', 'atrium', 'figure', 'corridor', 'dark']
    phos = [(0, (14, 26, 18)), (0.5, (70, 116, 82)), (1, (178, 226, 176))]
    for i, kind in enumerate(views):
        cx, cy = (i % 4) * 32, (i // 4) * 32
        c.over((24, 24, 26), c.mask().rect(cx, cy, cx + 32, cy + 32).arr())
        c.over(_panel_bg(w, h, (166, 160, 146), (130, 124, 112), R(2290 + i), 0.3), c.mask().rect(cx + 1, cy + 1, cx + 31, cy + 31).arr())
        c.over((190, 186, 172), c.mask().rect(cx + 1, cy + 1, cx + 31, cy + 2).arr())
        c.over((20, 22, 20), c.mask().poly(_rrect(cx + 3, cy + 3, cx + 29, cy + 25, 2.5)).arr())
        img = ramp(_cctv_view(kind, R(2270 + i)), phos)
        img[1::2] *= 0.72
        full = np.zeros((h, w, 3))
        full[cy + 4:cy + 24, cx + 4:cx + 28] = img
        scr = c.mask().poly(_rrect(cx + 4, cy + 4, cx + 28, cy + 24, 2)).arr()
        c.over(full, scr)
        if kind != 'static':
            _btext(c, f'CAM{i + 1}', cx + 5, cy + 5, (200, 240, 200), alpha=0.9)
        c.over((220, 240, 230), c.mask().poly([(cx + 6, cy + 5), (cx + 11, cy + 5), (cx + 5, cy + 13)]).arr() * scr * 0.18)
        c.over((60, 58, 54), c.mask().rect(cx + 5, cy + 26, cx + 20, cy + 29).arr())
        for b in range(3):
            c.over((40, 40, 40), c.mask().rect(cx + 6 + b * 4.5, cy + 27, cx + 8.5 + b * 4.5, cy + 28.5).arr())
        c.over((60, 230, 80) if kind != 'dark' else (60, 40, 30), c.mask().rect(cx + 25, cy + 27, cx + 27, cy + 28.5).arr())
    c.over((230, 40, 30), c.mask().circle(56, 39, 1.2).arr())   # REC dot on CAM6
    _dirt(c, rng, 0.6, 0.9, 0.3, 4)
    return c.result()


NCOL[22263] = 24


@tex(22264, 'locker')
def locker():
    """Row of four grey steel lockers (16 px doors): vents, latch, number tags; the third one
    hangs open on a dark inside with a shelf and a hook."""
    w, h = 64, 128
    rng = R(2264)
    y, x = yy_xx(w, h)
    paint = ramp(fbm(w, h, 2, 6, rng), [(0, (98, 106, 112)), (1, (126, 134, 140))])
    c = Canvas(w, h, bg=paint)
    for i in range(4):
        dx = i * 16
        if i == 2:
            c.over((16, 16, 18), c.mask().rect(dx + 1, 5, dx + 15, 117).arr())
            c.over((70, 74, 78), c.mask().rect(dx + 1, 30, dx + 15, 32).arr())
            c.over((110, 116, 120), c.mask().rect(dx + 1, 30, dx + 15, 30.7).arr())
            c.over((150, 150, 156), c.mask().rect(dx + 9, 36, dx + 10.5, 40).rect(dx + 9, 39, dx + 12, 40.5).arr())
            c.over((40, 40, 46), c.mask().poly([(dx + 9, 41), (dx + 14, 41), (dx + 14, 64), (dx + 8, 66)]).arr())
            inner = ramp(fbm(w, h, 2, 6, rng), [(0, (136, 142, 146)), (1, (160, 166, 170))])
            door = c.mask().poly([(dx + 1, 5), (dx + 7, 2), (dx + 7, 120), (dx + 1, 117)]).arr()
            c.over(inner, door)
            sl = c.mask()
            for k in range(5):
                sl.poly([(dx + 2.5, 12 + k * 3), (dx + 6, 10.5 + k * 3), (dx + 6, 11.3 + k * 3), (dx + 2.5, 12.8 + k * 3)])
                sl.poly([(dx + 2.5, 98 + k * 3), (dx + 6, 98.5 + k * 3), (dx + 6, 99.3 + k * 3), (dx + 2.5, 98.8 + k * 3)])
            c.over((40, 42, 46), sl.arr())
            c.over((70, 74, 78), c.mask().rect(dx + 6.5, 2, dx + 7, 120).arr())
            continue
        sl = c.mask()
        for k in range(5):
            sl.rect(dx + 4, 11 + k * 3, dx + 12, 12 + k * 3).rect(dx + 4, 98 + k * 3, dx + 12, 99 + k * 3)
        c.over((30, 32, 36), sl.arr())
        hl = c.mask()
        for k in range(5):
            hl.rect(dx + 4, 12 + k * 3, dx + 12, 12.6 + k * 3).rect(dx + 4, 99 + k * 3, dx + 12, 99.6 + k * 3)
        c.over((170, 176, 180), hl.arr() * 0.8)
        c.over((180, 180, 186), c.mask().rect(dx + 11, 56, dx + 13, 68).arr())
        c.over((60, 60, 64), c.mask().rect(dx + 11.5, 60, dx + 12.5, 62).arr())
        c.over((210, 206, 190), c.mask().rect(dx + 5, 32, dx + 11, 38).arr())
        _btext(c, str(21 + i), dx + 8, 33, (40, 40, 44), align='center')
        c.over((150, 158, 164), c.mask().rect(dx + 1, 5, dx + 2, 117).arr() * 0.6)
    frame = c.mask().rect(0, 0, 64, 5).rect(0, 117, 64, 128)
    for i in range(5):
        frame.rect(i * 16 - 1, 0, i * 16 + 1, 128)
    c.over((72, 78, 84), frame.arr())
    c.over((40, 42, 46), c.mask().rect(0, 120, 64, 128).arr())
    c.over((150, 156, 160), c.mask().rect(0, 0, 64, 1).arr())
    dent = c.mask().ellipse(50, 76, 58, 86).arr()
    c.over((60, 66, 70), dent * 0.22)
    rust = stretch(fbm(c.W, c.H, 8, 3, rng), 0.62, 0.85) * np.clip((np.arange(c.H)[:, None] / c.ss - 90) / 30, 0, 1)
    c.over((110, 70, 44), rust * 0.7)
    c.mul(1 - 0.3 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return c.result()


@tex(22265, 'security_desk')
def security_desk():
    """Front of the security counter: grey laminate top lip, dark wood-grain laminate, gold badge
    emblem, black kick plate."""
    w = h = 64
    rng = R(2265)
    y, x = yy_xx(w, h)
    grain = ramp(fbm(w, h, 2, 4, rng, cy=8) * 0.7 + fbm(w, h, 32, 1, rng, cy=2) * 0.3,
                 [(0, (48, 40, 36)), (1, (76, 64, 56))])
    c = Canvas(w, h, bg=grain)
    c.over((150, 148, 142), c.mask().rect(0, 0, 64, 6).arr())
    c.over((190, 188, 182), c.mask().rect(0, 0, 64, 1.5).arr())
    c.over((60, 58, 56), c.mask().rect(0, 5, 64, 6).arr())
    c.over((24, 20, 18), c.mask().rect(0, 6, 64, 7.5).arr())
    c.over((30, 24, 22), c.mask().rect(0, 0, 1, 56).arr() * 0.8)
    gold = (214, 172, 64)
    c.over((30, 26, 22), c.mask().circle(32.8, 31.8, 12).arr())
    c.over(gold, c.mask().circle(32, 31, 12).arr())
    c.over((52, 44, 38), c.mask().circle(32, 31, 9.8).arr())
    c.over(gold, c.mask().poly(_star(32, 31.5, 8.5, 3.6)).arr())
    c.over((250, 220, 130), c.mask().poly(_star(32, 31.5, 8.5, 3.6)).arr() * c.mask().rect(0, 0, 32, 64).arr() * 0.5)
    c.over((16, 16, 18), c.mask().rect(0, 56, 64, 64).arr())
    c.over((50, 50, 52), c.mask().rect(0, 56, 64, 57).arr())
    scuff = stretch(fbm(c.W, c.H, 12, 3, rng), 0.6, 0.8) * c.mask().rect(0, 44, 64, 56).arr()
    c.over((120, 110, 100), scuff * 0.35)
    c.mul(1 - 0.25 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return c.result()


@tex(22266, 'donut_box', kind='sprite')
def donut_box():
    """Open pink donut box seen from a little above: lid up, five donuts left, one half eaten."""
    w, h = 32, 32
    rng = R(2266)
    c = Canvas(w, h)
    pink, pink_d = (232, 140, 172), (180, 92, 124)
    c.over(pink, c.mask().poly([(2.5, 1.5), (29.5, 1.5), (29, 14), (3, 14)]).arr())
    c.over(pink_d, c.mask().rect(3, 12, 29, 14).arr())
    _btext(c, 'DONUTS', 16, 5, (250, 236, 240), align='center')
    c.over((244, 228, 220), c.mask().poly([(4, 14), (28, 14), (30.5, 27), (1.5, 27)]).arr())
    c.over((214, 196, 190), c.mask().poly([(4, 14), (28, 14), (28.5, 16), (3.6, 16)]).arr())
    icings = [(240, 116, 168), (104, 62, 40), (238, 228, 200), (240, 116, 168), (104, 62, 40), None]
    spots = [(9, 17.5, 3.4, 2.4), (16, 17.5, 3.4, 2.4), (23, 17.5, 3.4, 2.4), (8, 23, 4, 2.9), (16, 23, 4, 2.9), (24, 23, 4, 2.9)]
    for k, ((dx, dy, rx, ry), ice) in enumerate(zip(spots, icings)):
        if ice is None:
            c.over((226, 206, 196), c.mask().ellipse(dx - rx * 0.8, dy - ry * 0.6, dx + rx * 0.8, dy + ry * 0.6).arr() * 0.5)
            continue
        ring = c.mask().ellipse(dx - rx, dy - ry + 0.6, dx + rx, dy + ry + 0.6).arr()
        c.over((176, 116, 60), ring)
        c.over(ice, c.mask().ellipse(dx - rx * 0.92, dy - ry, dx + rx * 0.92, dy + ry * 0.8).arr())
        c.over((70, 44, 30), c.mask().ellipse(dx - rx * 0.3, dy - ry * 0.3, dx + rx * 0.3, dy + ry * 0.25).arr())
        if ice[0] == 240:
            sp = c.mask()
            for s in range(6):
                a = rng.uniform(0, 2 * math.pi)
                sp.rect(dx + math.cos(a) * rx * 0.62, dy + math.sin(a) * ry * 0.55, dx + math.cos(a) * rx * 0.62 + 0.8, dy + math.sin(a) * ry * 0.55 + 0.8)
            c.over([(250, 240, 90), (90, 200, 240), (250, 250, 250)][k % 3], sp.arr())
        if k == 4:
            bite = c.mask().circle(dx + rx * 0.9, dy - 0.5, 2.4).circle(dx + rx * 0.5, dy + ry * 0.9, 1.8).arr()
            c.over((244, 228, 220), bite * ring)
    c.over(pink, c.mask().poly([(1.5, 27), (30.5, 27), (30.5, 31), (1.5, 31)]).arr())
    c.over(pink_d, c.mask().rect(1.5, 30, 30.5, 31).arr())
    c.over((250, 190, 210), c.mask().rect(1.5, 27, 30.5, 27.8).arr())
    return _outline(c.result(), 0.6)


@tex(22267, 'sign_no_loitering', kind='sign')
def sign_no_loitering():
    """NO LOITERING - VIOLATORS WILL BE EATEN!"""
    w, h = 64, 32
    rng = R(2267)
    c = Canvas(w, h, bg=_panel_bg(w, h, (236, 232, 218), (214, 208, 192), rng, 0.4))
    red = (186, 30, 28)
    c.over(red, c.mask().rect(1, 1, 63, 12).arr())
    _btext(c, 'NO LOITERING', 32, 2, (250, 246, 236), sy=2, align='center')
    _btext(c, 'VIOLATORS WILL', 32, 14, (24, 22, 22), align='center')
    _btext(c, 'BE EATEN!', 32, 21, red, False, align='center')
    for bx, by in ((3, 29), (60, 29)):
        c.over((120, 116, 108), c.mask().rect(bx, by, bx + 1, by + 1).arr())
    _frame(c, w, h, (60, 58, 56), 1)
    _dirt(c, rng, 0.6, 0.88, 0.35, 4)
    return c.result()


# =====================================================================================
# Priority D: roof 22270-22279
# =====================================================================================

@tex(22270, 'roof_gravel')
def roof_gravel():
    """Tar-and-gravel roof: pebbles of mixed greys on black tar, bare glossy tar patches, stains."""
    w = h = 64
    rng = R(2270)
    y, x = yy_xx(w, h)
    rgb = ramp(fbm(w, h, 4, 3, rng), [(0, (52, 50, 48)), (1, (70, 68, 64))])
    bare = stretch(fbm(w, h, 3, 4, rng), 0.62, 0.72)
    tone = 0.88 + 0.22 * fbm(w, h, 4, 3, rng)
    pal = np.array([(104, 102, 96), (118, 114, 106), (130, 126, 116), (92, 90, 86), (124, 114, 96), (140, 136, 128)], float)
    for i in range(1300):
        px, py = int(rng.integers(0, 64)), int(rng.integers(0, 64))
        if rng.random() < bare[py, px]:
            continue
        cc = pal[rng.integers(0, len(pal))] * rng.uniform(0.9, 1.06) * tone[py, px]
        big = rng.random() < 0.45
        for ddx, ddy in ((0, 0), (1, 0), (0, 1), (1, 1)) if big else ((0, 0),):
            rgb[(py + ddy) % 64, (px + ddx) % 64] = cc
        rgb[(py - 1) % 64, px] = rgb[(py - 1) % 64, px] * 0.8 + cc * 0.2
        rgb[(py + (2 if big else 1)) % 64, px] *= 0.78
    tar = bare > 0.5
    rgb[tar] = mix(rgb[tar], col((34, 34, 36)), 0.6)
    gloss = tar & (rng.random((h, w)) < 0.06)
    rgb[gloss] = col((76, 78, 82))
    stain = stretch(fbm(w, h, 3, 3, rng), 0.55, 0.8)
    rgb = mix(rgb, rgb * col((0.7, 0.66, 0.6)), stain * 0.6)
    return to_u8(rgb)


@tex(22271, 'ac_unit')
def ac_unit():
    """Side of a rooftop air conditioner: grey sheet-metal panel, round fan grille, screws, louvres."""
    w = h = 64
    rng = R(2271)
    sheet = ramp(fbm(w, h, 4, 3, rng), [(0, (126, 130, 128)), (1, (158, 162, 158))])
    c = Canvas(w, h, bg=sheet)
    c.over((30, 32, 34), c.mask().circle(32, 29, 23).arr())
    c.over((86, 90, 92), np.clip(c.mask().circle(32, 29, 24.5).arr() - c.mask().circle(32, 29, 23).arr(), 0, 1))
    blades = c.mask()
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        pts = [(32, 29)]
        for t in np.linspace(-0.35, 0.35, 6):
            pts.append((32 + math.cos(a + t) * 20, 29 + math.sin(a + t) * 20))
        blades.poly(pts)
    c.over((70, 74, 78), blades.arr())
    rings = c.mask()
    for r in range(22, 3, -3):
        rings.ellipse(32 - r, 29 - r, 32 + r, 29 + r)
        rings.ellipse(32 - r + 0.7, 29 - r + 0.7, 32 + r - 0.7, 29 + r - 0.7, v=0)
    c.over((176, 180, 178), rings.arr())
    c.over((176, 180, 178), c.mask().rect(31.4, 6, 32.6, 52).rect(9, 28.4, 55, 29.6).arr())
    c.over((110, 112, 114), c.mask().circle(32, 29, 4).arr())
    c.over((200, 204, 200), c.mask().circle(31.3, 28.3, 1.5).arr())
    lv = c.mask()
    for k in range(3):
        lv.rect(8, 55 + k * 2.4, 56, 56.2 + k * 2.4)
    c.over((50, 52, 54), lv.arr())
    fr = c.mask().rect(0, 0, 64, 2).rect(0, 62, 64, 64).rect(0, 0, 2, 64).rect(62, 0, 64, 64).arr()
    c.over((96, 100, 100), fr)
    c.over((190, 194, 190), c.mask().rect(0, 0, 64, 0.8).rect(0, 0, 0.8, 64).arr())
    for sx, sy in ((5, 5), (59, 5), (5, 59), (59, 59)):
        c.over((70, 72, 72), c.mask().circle(sx, sy, 1.3).arr())
        c.over((120, 76, 46), c.mask().poly([(sx - 0.8, sy + 1), (sx + 0.8, sy + 1), (sx + 1, sy + 8), (sx - 0.4, sy + 6)]).arr() * 0.5)
    c.mul(1 - 0.35 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return c.result()


@tex(22272, 'roof_vent')
def roof_vent():
    """Top view of a square roof vent: galvanised frame, louvre slats over a dark duct, bolts,
    rust and a few stuck leaves."""
    w = h = 64
    rng = R(2272)
    metal = ramp(fbm(w, h, 4, 3, rng), [(0, (124, 128, 128)), (1, (166, 170, 168))])
    c = Canvas(w, h, bg=metal)
    c.over((200, 204, 200), c.mask().rect(0, 0, 64, 2).rect(0, 0, 2, 64).arr() * 0.7)
    c.over((70, 72, 72), c.mask().rect(0, 62, 64, 64).rect(62, 0, 64, 64).arr() * 0.8)
    c.over((90, 94, 94), c.mask().rect(7, 7, 57, 9).rect(7, 7, 9, 57).arr())
    c.over((190, 194, 190), c.mask().rect(7, 55, 57, 57).rect(55, 7, 57, 57).arr() * 0.8)
    c.over((14, 14, 16), c.mask().rect(9, 9, 55, 55).arr())
    for k in range(9):
        sy = 10 + k * 5
        c.over((150, 154, 152), c.mask().rect(9, sy, 55, sy + 3).arr())
        c.over((196, 200, 196), c.mask().rect(9, sy, 55, sy + 1).arr())
        c.over((80, 82, 84), c.mask().rect(9, sy + 2.4, 55, sy + 3).arr())
    for bx, by in ((3.5, 3.5), (60.5, 3.5), (3.5, 60.5), (60.5, 60.5)):
        c.over((80, 82, 82), c.mask().circle(bx, by, 1.6).arr())
        c.over((200, 204, 200), c.mask().circle(bx - 0.4, by - 0.4, 0.6).arr())
    rust = stretch(fbm(c.W, c.H, 8, 4, rng), 0.6, 0.82)
    c.over((122, 76, 44), rust * 0.65)
    for k in range(5):
        lx, ly = rng.uniform(10, 54, 2)
        a = rng.uniform(0, math.pi)
        pts = [(lx + math.cos(a) * 3, ly + math.sin(a) * 3), (lx - math.sin(a) * 1.3, ly + math.cos(a) * 1.3),
               (lx - math.cos(a) * 3, ly - math.sin(a) * 3), (lx + math.sin(a) * 1.3, ly - math.cos(a) * 1.3)]
        c.over([(140, 100, 44), (110, 80, 36), (96, 110, 50)][k % 3], c.mask().poly(pts).arr())
    c.mul(1 - 0.3 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))
    return c.result()
