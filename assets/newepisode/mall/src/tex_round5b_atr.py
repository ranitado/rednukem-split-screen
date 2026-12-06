"""STARLIGHT MALL overhaul, round 5b: the atrium and the exterior (skylight glass, hanging shards, the floor checker, vines, the palm).
Original and procedural (no ROM pixels), through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from make_textures import _checker_floor
from tex_shops import hard_alpha
from tex_remake import YX, nz, noise_rgb

# The redrawn tiles of this round live where they were first drawn: 22100 / 22101 skylight glass, 22675 the
# hanging shards, 22668 the ghost sign and 22669 the dock bumper in tex_round5.py; 22000 / 22001 the floor checker
# in make_textures.py (_checker_floor); 22222 the tyre tracks in tex_outdoor.py.  New tiles below.


# =====================================================================================
# 22692 the atrium floor under the broken skylight (ATR-216 / INT-74)
# =====================================================================================

@tex(22692, 'floor_checker_stained')
def floor_checker_stained():
    """The 4 x 4 atrium checker (22000) where the rain comes in, 64x64, seamless: tide marks of standing water (a pale
    mineral bloom inside darker rings), the damp darkening, two tiles gone to the grey screed (the trowel's ridges
    of old adhesive on it, a broken piece of tile still stuck in one), cracks running across tiles."""
    return _checker_floor(R(3), 'stained')


# =====================================================================================
# 22697 a curtain of ivy over the gallery edge and down the columns (ATR-209)
# =====================================================================================

IVY_DARK = [(50, 60, 32), (60, 70, 36), (70, 80, 42)]
IVY_LIGHT = [(92, 102, 54), (110, 118, 64), (128, 134, 76)]
IVY_DEAD = [(98, 80, 52), (86, 70, 46), (116, 98, 66)]


def _leaf_pts(x, y, ang, L, W, half=False):
    """An ivy leaf from its stalk at (x, y), pointing along ang (radians, 0 = straight down): broad near the
    stalk, a pointed tip; half: only its left half (the lit side of the midrib)."""
    dx, dy = math.sin(ang), math.cos(ang)
    nx, ny = dy, -dx
    left, right = [], []
    for t in np.linspace(0, 1, 7):
        wv = W * (math.sin(math.pi * min(1.0, t * 1.05)) ** 0.6) * (1.15 - 0.5 * t)
        px, py = x + dx * L * t, y + dy * L * t
        left.append((px + nx * wv, py + ny * wv))
        right.append((px - nx * wv, py - ny * wv))
    if half:
        return left + [(x + dx * L * t, y + dy * L * t) for t in np.linspace(1, 0, 4)]
    return left + right[::-1]


def _wrap_poly(c, pts):
    """A polygon drawn three times, a tile's width apart, so it wraps across the left and right edges."""
    md = c.mask()
    for ox in (-c.w, 0, c.w):
        md.poly([(px + ox, py) for px, py in pts])
    return md.arr()


def _wrap_lines(c, pts, width):
    md = c.mask()
    for ox in (-c.w, 0, c.w):
        md.line([(px + ox, py) for px, py in pts], width)
    return md.arr()


def _ivy(c, rng, x, y, ang, L, W, dead=False, light=1.0):
    """One ivy leaf, dark olive (or dead brown), lit on one side of its midrib; returns its mask."""
    k = int(rng.integers(0, 3))
    if dead:
        base, lit = col(IVY_DEAD[k]) * 0.85, col(IVY_DEAD[k])
    else:
        base, lit = col(IVY_DARK[k]), col(IVY_LIGHT[k])
    f = light * rng.uniform(0.9, 1.08)
    m = _wrap_poly(c, _leaf_pts(x, y, ang, L, W))
    c.over(tuple(base * f), m)
    c.over(tuple(lit * f), _wrap_poly(c, _leaf_pts(x, y, ang, L, W, half=True)) * m * 0.9)
    return m


@tex(22697, 'vine_curtain', kind='sprite')
def vine_curtain():
    """A curtain of ivy and creeper hanging over the gallery edge, 64x128 alpha (a few wide wall sprites, 768-1024 x
    1536-2048 units, over the gallery edge and down the columns; it wraps left to right, so sprites can stand side by
    side): a dense mat of leaves along the top where it spills over (dark in its depth, leaves over it back to front,
    its lower edge uneven), 22 strands of mixed length hanging from it, leafy near the top and thinning out, a few
    dead and brown, a small cluster at each tip, the bottom edge ragged; gaps between the strands to see through.
    Dark olive leaves, each lit on one side of its midrib, dead brown ones and a few lighter ones among them."""
    w, h = 64, 128
    rng = R(697)
    c = Canvas(w, h)
    allm = blank_mask(c)
    # the strands first (behind the mat): stems with leaves alternating down them
    xs = np.sort(rng.uniform(0, w, 22))
    for x0 in xs:
        x0 += rng.uniform(-1.5, 1.5)
        y0 = rng.uniform(8, 18)
        L = rng.choice([rng.uniform(20, 46), rng.uniform(46, 80), rng.uniform(80, 108)], p=[0.35, 0.4, 0.25])
        dead = rng.random() < 0.2
        ph, amp = rng.uniform(0, 2 * math.pi), rng.uniform(0.6, 2.2)
        pts = [(x0 + amp * math.sin((y0 + s) / rng.uniform(11, 16) + ph), y0 + s) for s in np.arange(0, L + 0.1, 1.5)]
        stem = _wrap_lines(c, pts, 0.8)
        c.over((60, 54, 36) if not dead else (78, 64, 44), stem)
        allm = np.maximum(allm, stem)
        j = int(rng.integers(0, 2))
        step = rng.uniform(2.0, 3.0)
        s = 0.0
        while s < L:
            px, py = pts[min(len(pts) - 1, int(s / 1.5))]
            t = s / max(L, 1)
            if rng.random() < (1.0 - 0.5 * t) * (0.6 if dead else 1.0):
                side = 1 if j % 2 == 0 else -1
                ang = side * rng.uniform(0.5, 1.1)
                Ll = rng.uniform(3.8, 5.6) * (1 - 0.25 * t)
                lm = _ivy(c, rng, px, py, ang, Ll, Ll * 0.48, dead or rng.random() < 0.1, 0.9 + 0.15 * (1 - t))
                allm = np.maximum(allm, lm)
            j += 1
            s += step * rng.uniform(0.8, 1.2)
        tx, ty = pts[-1]                                                      # a small cluster at the tip
        for _ in range(int(rng.integers(1, 4))):
            lm = _ivy(c, rng, tx + rng.uniform(-1, 1), ty - rng.uniform(0, 2), rng.uniform(-0.6, 0.6),
                      rng.uniform(2.6, 3.6), 1.4, dead, 0.95)
            allm = np.maximum(allm, lm)
    # the mat along the top: its shadowed depth, then leaves over it back to front, the lower edge uneven
    edge = 14 + 9 * nz(c, 6, 2, rng)[0, ::c.ss]
    Y, X = YX(c)
    ex = np.interp(X[0], np.arange(w + 1), np.append(edge, edge[0]))
    mat = (Y < ex[None, :] - 2).astype(float)
    c.over(noise_rgb(c, rng, [(0, (36, 44, 26)), (1, (50, 58, 34))], 12, 2), mat)
    allm = np.maximum(allm, mat)
    for n in range(300):
        x = rng.uniform(0, w)
        e = edge[int(x) % w]
        y = rng.uniform(-1, e) if rng.random() < 0.85 else rng.uniform(e, e + 6)
        ang = rng.normal(0, 0.7)
        Ll = rng.uniform(4.4, 6.6)
        light = 0.78 + 0.42 * n / 300.0 - 0.15 * (y / 24.0)
        lm = _ivy(c, rng, x, y, ang, Ll, Ll * 0.5, rng.random() < 0.12, light)
        allm = np.maximum(allm, lm)
    c.a = np.where(allm > 0.5, 1.0, 0.0)
    c.mul(0.94 + 0.12 * nz(c, 10, 2, rng))
    return hard_alpha(c.result())


# =====================================================================================
# 22696 the food court's dead palm: one wide crown seen from the side (ATR-213)
# =====================================================================================

PALM_DEAD = [(94, 86, 72), (74, 66, 54), (108, 98, 82), (86, 80, 70), (62, 56, 46)]
PALM_STRAW = [(166, 150, 110), (146, 132, 96), (182, 166, 124), (128, 116, 88)]


def _frond_path(ax, ay, side, a0, L, droop, snap=None, n=26):
    """The rib of a frond leaving the apex (ax, ay) at a0 degrees above the horizontal toward side (-1 left, 1 right),
    bent down by its weight (droop: how many degrees it turns down over its length); snap: the fraction where it
    broke, the rest hanging straight down from the break."""
    pts = [(ax, ay)]
    ds = L / n
    for k in range(1, n + 1):
        a = math.radians(a0 - droop * (k / n) ** 1.4)
        x, y = pts[-1]
        pts.append((x + side * math.cos(a) * ds, y - math.sin(a) * ds))
    if snap is not None:
        kb = int(n * snap)
        bx, by = pts[kb]
        rest = L * (1 - snap) * 0.8
        for j in range(kb + 1, n + 1):
            t = (j - kb) / (n - kb)
            pts[j] = (bx + side * 1.5 * t, by + rest * t)
    return pts


def _frond(c, rng, pts, shade, blade, straw=False, snapped_at=None):
    """A dead frond as a blade: dense leaflets (two per rib step) off both sides of the rib, splayed out and pulled
    down by their weight, longest mid-frond, some torn short, each a strip of its own tint, so the blade reads as
    leaflets side by side, not a fishbone; the rib straw-pale along it.  Returns its mask."""
    allm = blank_mask(c)
    n = len(pts)
    pal = PALM_STRAW if straw else PALM_DEAD
    for j in range(1, n - 1):
        t = j / (n - 1)
        if snapped_at is not None and abs(t - snapped_at) < 0.04:
            continue
        px, py = pts[j]
        tx, ty = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
        tl = max(1e-6, math.hypot(tx, ty))
        tx, ty = tx / tl, ty / tl
        prof = math.sin(math.pi * min(1.0, 0.12 + t * 0.95)) ** 0.7
        for sub in (0.0, 0.5):
            if j + sub >= n - 1:
                continue
            qx, qy = px + tx * sub * tl / 2, py + ty * sub * tl / 2
            for sg in (1, -1):
                dx, dy = -ty * sg * 0.85 + tx * 0.3, tx * sg * 0.85 + ty * 0.3 + 0.75
                dl = max(1e-6, math.hypot(dx, dy))
                dx, dy = dx / dl, dy / dl
                low = dy > 0.35
                if not low and rng.random() < 0.5:
                    continue
                ll = blade * prof * rng.uniform(0.55, 1.1) * (1.0 if low else 0.5)
                if rng.random() < 0.12:
                    ll *= 0.35                                                    # torn short
                ex, ey = qx + dx * ll, qy + dy * ll
                colr = col(pal[int(rng.integers(0, len(pal)))]) * shade * rng.uniform(0.86, 1.1)
                lm = c.mask().line([(qx, qy), ((qx + ex) / 2 + dx * 0.3, (qy + ey) / 2), (ex, ey)],
                                   rng.uniform(1.0, 1.5)).arr()
                c.over(tuple(colr), lm)
                allm = np.maximum(allm, lm)
    rib = c.mask().line(pts, 1.0).arr()
    c.over(tuple(col((150, 136, 104)) * shade), rib)
    return np.maximum(allm, rib)


@tex(22696, 'palm_crown_wide', kind='sprite')
def palm_crown_wide():
    """The food court's dead palm, one wide crown seen from the side, 128x64 alpha: every frond leaves one apex at
    the middle, 26 rows down (about 60 % of the height up from the bottom: the trunk's top sits there), some
    standing up from it, most arching up and out and drooping past the apex on both sides, so the crown is far wider
    than the trunk (about 100 texels); the fronds dead, grey-brown and straw, drawn as blades of hanging leaflets,
    the back ones darker; two snapped part-way and hanging from the break; a fibrous knot of old frond bases at the
    apex."""
    w, h = 128, 64
    rng = R(696)
    c = Canvas(w, h)
    ax, ay = 64.0, 26.0
    allm = blank_mask(c)
    # (side, start angle, length, droop, snapped at, shade, blade width, straw): back fronds first, front ones last
    fronds = [(-1, 72, 44, 160, None, 0.68, 6.0, False), (1, 76, 42, 165, None, 0.7, 6.0, True),
              (-1, 50, 56, 130, None, 0.76, 7.5, True), (1, 54, 56, 135, None, 0.74, 7.5, False),
              (-1, 93, 34, 125, None, 0.74, 5.0, False), (1, 88, 36, 120, None, 0.8, 5.0, True),
              (-1, 26, 64, 110, None, 0.82, 8.5, False), (1, 22, 64, 105, None, 0.84, 8.5, True),
              (-1, 2, 52, 75, 0.55, 0.9, 7.0, True), (1, 4, 54, 78, None, 0.9, 7.0, False),
              (-1, -16, 40, 55, None, 0.84, 6.0, False), (1, -18, 38, 52, 0.5, 0.88, 6.0, True),
              (-1, 38, 50, 125, None, 1.0, 7.0, False), (1, 40, 52, 125, None, 1.0, 7.0, True),
              (1, 66, 40, 150, None, 1.04, 6.0, False), (-1, 62, 38, 150, None, 1.0, 6.0, True),
              (-1, 98, 30, 110, None, 1.06, 5.0, True), (1, 84, 28, 120, None, 1.02, 5.0, False),
              (1, 91, 24, 55, None, 0.92, 4.5, True), (-1, 89, 22, 60, None, 0.96, 4.5, False),
              (1, -55, 14, 20, None, 1.0, 5.0, False), (-1, -60, 13, 20, None, 0.96, 5.0, True)]
    for side, a0, L, dr, snap, shade, blade, straw in fronds:
        a0 += rng.uniform(-4, 4)
        L *= rng.uniform(0.95, 1.06)
        pts = _frond_path(ax + side * rng.uniform(0, 1.5), ay + rng.uniform(-1, 1), side, a0, L, dr, snap)
        allm = np.maximum(allm, _frond(c, rng, pts, shade, blade, straw, snap))
    # the knot of frond bases at the apex: fibrous, dark brown
    Y, X = YX(c)
    knot = c.mask().ellipse(ax - 5.5, ay - 4, ax + 5.5, ay + 7).arr()
    c.over(noise_rgb(c, rng, [(0, (70, 60, 46)), (1, (96, 84, 64))], 30, 2), knot)
    fib = (np.abs(np.sin((X - ax) * 2.6 + (Y - ay) * 0.9 + 3 * nz(c, 20, 2, rng))) > 0.85) * knot
    c.over((120, 106, 80), fib * 0.6)
    for side in (-1, 1):                                                      # old frond bases sticking out
        for a in (25, -10):
            bp = [(ax, ay + 1), (ax + side * 7 * math.cos(math.radians(a)), ay + 1 - 7 * math.sin(math.radians(a)))]
            bm = c.mask().line(bp, 2.2).arr()
            c.over((88, 76, 58), bm)
            allm = np.maximum(allm, bm)
    allm = np.maximum(allm, knot)
    c.a = np.where(allm > 0.5, 1.0, 0.0)
    c.mul(0.93 + 0.12 * nz(c, 8, 2, rng))
    return hard_alpha(c.result())
