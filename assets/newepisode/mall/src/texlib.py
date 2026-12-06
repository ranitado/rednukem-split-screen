# Helpers for the mall texture generator: tileable noise, supersampled drawing, text, and the
# N64-style finish (16 colours per tile in RGBA5551, 1-bit alpha), like DN64's 4-bit tiles.
import math
import numpy as np
from PIL import Image, ImageDraw

import pixfont

SS = 4  # supersampling for shapes and text


# ---------------------------------------------------------------- noise

def vnoise(w, h, cx, cy, rng):
    """Tileable smooth value noise in [0,1]; cx, cy lattice cells across the image."""
    g = rng.random((cy, cx))
    xs = np.arange(w) * cx / w
    ys = np.arange(h) * cy / h
    x0 = np.floor(xs).astype(int)
    y0 = np.floor(ys).astype(int)
    fx = xs - x0
    fy = ys - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % cx
    y1 = (y0 + 1) % cy
    x0 %= cx
    y0 %= cy
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]
    d = g[np.ix_(y1, x1)]
    fx = fx[None, :]
    fy = fy[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(w, h, cells, octaves, rng, pers=0.5, cy=None):
    cy = cells if cy is None else cy
    total = np.zeros((h, w))
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        total += amp * vnoise(w, h, cells << o, cy << o, rng)
        norm += amp
        amp *= pers
    return total / norm


def stretch(n, lo=None, hi=None):
    lo = n.min() if lo is None else lo
    hi = n.max() if hi is None else hi
    return np.clip((n - lo) / max(1e-9, hi - lo), 0, 1)


def speckle(w, h, density, rng):
    return rng.random((h, w)) < density


# ---------------------------------------------------------------- colour

def col(c):
    return np.array(c, dtype=float)


def ramp(t, stops):
    """Map t in [0,1] (array) through colour stops [(pos, (r,g,b)), ...]."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,))
    pos = [p for p, _ in stops]
    cols = [col(c) for _, c in stops]
    for i in range(len(stops) - 1):
        p0, p1 = pos[i], pos[i + 1]
        m = (t >= p0) & (t <= p1)
        f = ((t - p0) / max(1e-9, p1 - p0))[..., None]
        out[m] = (cols[i] * (1 - f) + cols[i + 1] * f)[m]
    out[t < pos[0]] = cols[0]
    out[t > pos[-1]] = cols[-1]
    return out


def solid(w, h, c):
    return np.ones((h, w, 3)) * col(c)


def mix(a, b, t):
    t = np.asarray(t, dtype=float)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


def shade(rgb, f):
    f = np.asarray(f, dtype=float)
    if f.ndim == 2:
        f = f[..., None]
    return rgb * f


# ---------------------------------------------------------------- supersampled canvas

class Canvas:
    """RGBA float canvas drawn at SS x the final resolution, straight alpha."""

    def __init__(self, w, h, bg=None, ss=SS):
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = w * ss, h * ss
        self.rgb = np.zeros((self.H, self.W, 3))
        self.a = np.zeros((self.H, self.W))
        if bg is not None:
            self.put_rgb(bg)

    def put_rgb(self, rgb, alpha=1.0):
        """rgb: (h,w,3) at final res or (H,W,3) at canvas res, or a colour."""
        if not isinstance(rgb, np.ndarray) or rgb.ndim == 1:
            rgb = np.ones((self.H, self.W, 3)) * col(rgb)
        elif rgb.shape[0] != self.H:
            rgb = np.repeat(np.repeat(rgb, self.ss, 0), self.ss, 1)
        self.over(rgb, np.ones((self.H, self.W)) * alpha)

    def over(self, rgb, m):
        """Composite colour/array rgb over the canvas with coverage mask m (H,W)."""
        if not isinstance(rgb, np.ndarray) or rgb.ndim == 1:
            rgb = col(rgb)[None, None, :]
        elif rgb.shape[0] != self.H:
            rgb = np.repeat(np.repeat(rgb, self.ss, 0), self.ss, 1)
        m = np.clip(m, 0, 1)
        na = m + self.a * (1 - m)
        safe = np.where(na > 0, na, 1)[..., None]
        self.rgb = (rgb * m[..., None] + self.rgb * (self.a * (1 - m))[..., None]) / safe
        self.a = na

    def mul(self, f, m=None):
        """Multiply colour by f (scalar, colour or (H,W)/(h,w) array) where mask m."""
        f = np.asarray(f, dtype=float)
        if f.ndim == 2 and f.shape[0] != self.H:
            f = np.repeat(np.repeat(f, self.ss, 0), self.ss, 1)
        if f.ndim == 2:
            f = f[..., None]
        new = self.rgb * f
        if m is None:
            self.rgb = new
        else:
            self.rgb = mix(self.rgb, new, np.clip(m, 0, 1))

    def mask(self):
        return MaskDraw(self.W, self.H, self.ss)

    def result(self):
        """Downsample to (h,w,4) uint8 using premultiplied box filter."""
        s = self.ss
        pm = self.rgb * self.a[..., None]
        pm = pm.reshape(self.h, s, self.w, s, 3).mean(axis=(1, 3))
        a = self.a.reshape(self.h, s, self.w, s).mean(axis=(1, 3))
        rgb = pm / np.where(a > 0, a, 1)[..., None]
        out = np.zeros((self.h, self.w, 4))
        out[..., :3] = rgb
        out[..., 3] = a * 255
        return np.clip(out, 0, 255).astype(np.uint8)


class MaskDraw:
    """PIL drawing in canvas coordinates given in FINAL pixels (floats ok)."""

    def __init__(self, W, H, ss):
        self.ss = ss
        self.img = Image.new('L', (W, H), 0)
        self.d = ImageDraw.Draw(self.img)

    def _p(self, pts):
        return [(x * self.ss, y * self.ss) for x, y in pts]

    def poly(self, pts, v=255):
        self.d.polygon(self._p(pts), fill=v)
        return self

    def rect(self, x0, y0, x1, y1, v=255):
        s = self.ss
        self.d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=v)
        return self

    def ellipse(self, x0, y0, x1, y1, v=255):
        s = self.ss
        self.d.ellipse([x0 * s, y0 * s, x1 * s, y1 * s], fill=v)
        return self

    def line(self, pts, width, v=255):
        self.d.line(self._p(pts), fill=v, width=max(1, int(round(width * self.ss))), joint='curve')
        return self

    def circle(self, x, y, r, v=255):
        return self.ellipse(x - r, y - r, x + r, y + r, v)

    def arr(self):
        return np.asarray(self.img, dtype=float) / 255.0


def blank_mask(c):
    return np.zeros((c.H, c.W))


# ---------------------------------------------------------------- text

def text_mask(c, text, x, y, cw, chh, spacing=1, italic=0.0, rotate_jitter=None, rng=None, round_ink=False):
    """Coverage mask on canvas c for `text` with its top-left at (x,y) in final pixels.
    cw, chh: size of one font cell in final pixels. italic: shear (x shift per unit height)."""
    m = pixfont.text_mask(text, spacing)
    rows, cols = m.shape
    md = c.mask()
    for r in range(rows):
        for q in range(cols):
            if not m[r, q]:
                continue
            jx = jy = 0.0
            if rotate_jitter and rng is not None:
                jx, jy = rng.normal(0, rotate_jitter, 2)
            sx = italic * (rows - r - 0.5) * chh
            x0 = x + q * cw + sx + jx
            y0 = y + r * chh + jy
            if round_ink:
                rr = max(cw, chh) * 0.62
                md.circle(x0 + cw / 2, y0 + chh / 2, rr)
            elif italic:
                d = italic * chh
                md.poly([(x0 + d, y0), (x0 + cw + d, y0), (x0 + cw, y0 + chh), (x0, y0 + chh)])
            else:
                md.rect(x0, y0, x0 + cw, y0 + chh)
    return md.arr()


def text_size(text, cw, chh, spacing=1, italic=0.0):
    return pixfont.text_width(text, spacing) * cw + italic * 6 * chh, 7 * chh


def stroke_text(c, text, x, y, cw, chh, width=1.0, italic=0.0, spacing=1, jitter=0.0, seed=0):
    """Coverage mask: the 5x7 font drawn as round strokes joining neighbouring ink cells, so
    letters come out smooth at any size. width: stroke thickness as a fraction of the cell."""
    m = pixfont.text_mask(text, spacing)
    rows, cols = m.shape
    jr = np.random.default_rng(seed)
    jit = jr.normal(0, jitter, (rows, cols, 2)) if jitter else np.zeros((rows, cols, 2))
    md = c.mask()
    W = width * min(cw, chh)

    def P(r, q):
        return (x + (q + 0.5) * cw + italic * (rows - 1 - r) * chh + jit[r, q, 0] * cw,
                y + (r + 0.5) * chh + jit[r, q, 1] * chh)

    for r in range(rows):
        for q in range(cols):
            if not m[r, q]:
                continue
            p = P(r, q)
            md.circle(p[0], p[1], W / 2)
            if q + 1 < cols and m[r, q + 1]:
                md.line([p, P(r, q + 1)], W)
            if r + 1 < rows and m[r + 1, q]:
                md.line([p, P(r + 1, q)], W)
            if r + 1 < rows and q + 1 < cols and m[r + 1, q + 1] and not m[r, q + 1] and not m[r + 1, q]:
                md.line([p, P(r + 1, q + 1)], W)
            if r + 1 < rows and q >= 1 and m[r + 1, q - 1] and not m[r, q - 1] and not m[r + 1, q]:
                md.line([p, P(r + 1, q - 1)], W)
    return md.arr()


def draw_text(c, text, x, y, cw, chh, fill=(255, 255, 255), width=1.0, italic=0.0, spacing=1,
              outline=None, ow=1.0, shadow=None, sd=(1.0, 1.0), grad=None, align='left',
              jitter=0.0, seed=0, alpha=1.0, clip=None):
    """Draw text on canvas c. x is the left edge, or the centre when align='center'.
    outline: colour of an outline ow final pixels thick. shadow: drop shadow offset sd.
    grad: (top colour, bottom colour) instead of fill. clip: mask limiting the ink."""
    tw, th = text_size(text, cw, chh, spacing, italic)
    if align == 'center':
        x = x - tw / 2
    m = stroke_text(c, text, x, y, cw, chh, width, italic, spacing, jitter, seed)
    mo = None
    if outline is not None or shadow is not None:
        mo = stroke_text(c, text, x, y, cw, chh, width + 2 * ow / min(cw, chh), italic, spacing, jitter, seed) \
            if outline is not None else m
    if clip is not None:
        m = m * clip
        if mo is not None:
            mo = mo * clip
    s = c.ss
    if shadow is not None:
        c.over(shadow, shift_mask(mo, int(round(sd[0] * s)), int(round(sd[1] * s))) * 0.85 * alpha)
    if outline is not None:
        c.over(outline, mo * alpha)
    if grad is not None:
        t = np.clip((np.arange(c.H) / s - y) / max(1e-6, th), 0, 1)[:, None, None]
        fillarr = col(grad[0])[None, None, :] * (1 - t) + col(grad[1])[None, None, :] * t
        fillarr = np.broadcast_to(fillarr, (c.H, c.W, 3))
        c.over(fillarr, m * alpha)
    else:
        c.over(fill, m * alpha)
    return m


def shift_mask(m, dx, dy):
    """Shift a canvas mask by dx, dy canvas pixels (no wrap)."""
    out = np.zeros_like(m)
    H, W = m.shape
    xs0, xs1 = max(0, -dx), min(W, W - dx)
    ys0, ys1 = max(0, -dy), min(H, H - dy)
    out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = m[ys0:ys1, xs0:xs1]
    return out


def dilate(m, r):
    """Max filter of radius r canvas pixels (square)."""
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out = np.maximum(out, shift_mask(m, dx, dy))
    return out


# ---------------------------------------------------------------- finish

def snap5(a):
    a = a.astype(np.int32) & 0xF8
    return (a | (a >> 5)).astype(np.uint8)


def finish(rgba, ncol=16, dither=False):
    """Quantise like a DN64 4-bit tile: <= ncol colours (one of them transparency when the
    texture has alpha), RGBA5551, 1-bit alpha."""
    rgba = np.array(rgba)
    if rgba.shape[2] == 3:
        rgba = np.concatenate([rgba, np.full(rgba.shape[:2] + (1,), 255, np.uint8)], axis=2)
    alpha = rgba[..., 3] >= 128
    rgb = rgba[..., :3].copy()
    has_t = not alpha.all()
    if has_t:
        if alpha.any():
            rgb[~alpha] = rgb[alpha].mean(axis=0).astype(np.uint8)
    n = ncol - (1 if has_t else 0)
    im = Image.fromarray(rgb, 'RGB')
    if has_t and alpha.any():
        # Build the palette from opaque pixels only.
        opaque = rgb[alpha].reshape(-1, 1, 3)
        pal_img = Image.fromarray(opaque, 'RGB').quantize(colors=n, method=Image.Quantize.MEDIANCUT, kmeans=3)
        q = im.quantize(palette=pal_img, dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    else:
        q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT, kmeans=3,
                        dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    out_rgb = snap5(np.asarray(q.convert('RGB')))
    out = np.zeros(rgba.shape, np.uint8)
    out[..., :3] = out_rgb
    out[..., 3] = np.where(alpha, 255, 0)
    out[~alpha, :3] = 0
    return out


# ---------------------------------------------------------------- grade (overhaul brief 1.3)
# Every texture goes through grade() before finish(): it turns the drawn, cartoon look into a worn material
# look, by group (textures.json "grp"):
#   1. ink lines -> soft grooves: a dark pixel well below its 5x5 neighbourhood takes 70 % of the local colour
#      (a panel seam stays readable as a shadow, not a black contour);
#   2. a light blur mix (soften), so painted edges are not razor sharp;
#   3. contrast compressed toward a low pivot (the 20th percentile): highlights come down, shadows stay dark;
#   4. mean luma into the group's range (sprites darker, as the ROM's), saturation down to the group's target;
#   5. stains (low-frequency, multiplicative) and two octaves of grain plus fine noise, periodic for repeating
#      walls so the tile still wraps.  finish() then dithers.
# Signs keep their colour (lit signs, posters); only their contrast and ink are toned down.
GRADE = dict(
    surf=dict(lstd=24, sat=0.24, luma=(48, 140), grain=6.0, fine=3.5, stain=0.10, soften=0.35),
    sign=dict(lstd=52, sat=None, luma=(0, 255), grain=3.5, fine=2.0, stain=0.06, soften=0.0),
    sprite=dict(lstd=40, sat=0.34, luma=(0, 72), grain=2.2, fine=1.0, stain=0.0, soften=0.2, grain_ref=30),
)


def _luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def _pnoise(shape, sigma, rng, wrap):
    """Smooth noise, zero mean and unit deviation; periodic (wrap) for tiles that repeat."""
    from scipy import ndimage
    n = rng.standard_normal(shape)
    if sigma > 0:
        n = ndimage.gaussian_filter(n, sigma, mode='wrap' if wrap else 'reflect')
    n -= n.mean()
    s = n.std()
    return n / s if s > 1e-9 else n


def grade(rgba, grp='surf', kind='wall', seed=0, **over):
    """The overhaul's material grade (see above).  over: per-texture overrides of GRADE[grp]."""
    from scipy import ndimage
    p = dict(GRADE[grp], **over)
    rng = np.random.default_rng(seed)
    out = np.array(rgba, np.float64)
    if out.shape[2] == 3:
        out = np.concatenate([out, np.full(out.shape[:2] + (1,), 255.0)], axis=2)
    a = out[..., 3] >= 128
    if a.sum() < 16:
        return out.astype(np.uint8)
    rgb = out[..., :3]
    H, W = a.shape
    wrap = kind == 'wall'
    mode = 'wrap' if wrap else 'nearest'
    Y = _luma(rgb)
    med = ndimage.median_filter(np.where(a, Y, Y[a].mean()), size=5, mode=mode)
    ink = a & (Y < 72) & (med - Y > 46)
    if ink.any():
        w = (a & ~ink).astype(np.float64)
        num = np.stack([ndimage.uniform_filter(rgb[..., c] * w, 5, mode=mode) for c in range(3)], -1)
        den = ndimage.uniform_filter(w, 5, mode=mode)[..., None]
        local = np.where(den > 1e-6, num / np.maximum(den, 1e-6), rgb)
        rgb[ink] = local[ink] * 0.70
    if p.get('soften'):
        bl = np.stack([ndimage.gaussian_filter(rgb[..., c], p.get('sigma', 0.8), mode=mode) for c in range(3)], -1)
        rgb = rgb * (1 - p['soften']) + bl * p['soften']
    Y = _luma(rgb)
    s = Y[a].std()
    if s > p['lstd']:
        piv = np.percentile(Y[a], p.get('pivot', 20))
        rgb = piv + (rgb - piv) * (p['lstd'] / s)
    m = _luma(rgb)[a].mean()
    lo, hi = p['luma']
    if m > hi:
        rgb *= hi / m
    elif m < lo:
        rgb += lo - m
    if p['sat'] is not None:
        mx, mn = rgb.max(-1), rgb.min(-1)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)[a].mean()
        if sat > p['sat']:
            Yc = _luma(rgb)[..., None]
            rgb = Yc + (rgb - Yc) * (p['sat'] / sat)
    if p['stain']:
        rgb *= (1.0 - p['stain'] * np.clip(_pnoise((H, W), max(H, W) / 6.0, rng, wrap), 0, None))[..., None]
    amp = min(1.0, _luma(rgb)[a].std() / p['grain_ref']) if p.get('grain_ref') else 1.0
    g = amp * p['grain'] * (0.6 * _pnoise((H, W), 1.2, rng, wrap) + 0.4 * _pnoise((H, W), 3.0, rng, wrap))
    g += amp * p['fine'] * rng.standard_normal((H, W))
    rgb += g[..., None]
    out[..., :3] = np.clip(rgb, 0, 255)
    return out.astype(np.uint8)


def to_u8(rgb):
    return np.clip(rgb, 0, 255).astype(np.uint8)
