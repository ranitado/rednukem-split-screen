"""Generates the mall's 3D props: voxel models (Build KVX) and each one's tile picture (its front view).

    voxels/<tile>_<name>.kvx      the model (mapkit.kvx.Voxels: x = where the sprite faces, y = its right, z up)
    textures/<tile>_<name>.png    its front view, the tile's picture (the game takes the prop's size from it)

    22800 shopping_cart           abandoned wire cart: faded red grip, child seat folded down, a crumpled bag
    22801 food_court_chair        moulded plastic chair, faded teal, 4 thin steel legs
    22802 food_court_table        round laminate table on a steel pedestal and cross foot
    22803 cash_register           early-90s register, beige, dark key pad, tilted display, drawer a little open
    22804 gumball_machine         dusty glass globe a third full on a dull red cast-iron body, pole and base
    22805 candy_bin_column        three stacked bulk-candy gravity bins on a dark stand
    22806 litter_bin              bronze-brown painted drum, dome lid with a push flap
    22807 mall_bench              weathered wooden slats on dark cast ends, with a back
    22808 planter_agave           round concrete planter, a big agave (some dead leaves), dirt and cigarette butts
    22809 bar_stool               cracked dark red vinyl seat, chrome post, ring footrest, round base
    22810 food_court_chair_fallen 22801 lying on its back (tipped back onto the backrest)
    22811 shopping_cart_tipped    22800 lying on its left side (no bag)

Real-world size at the repeat given in PROPS (xrepeat = yrepeat = repeat, voxels.json scale 1): one voxel is
repeat/4 Build units, and 1 m is about 380 units, so repeat 40 = 38 voxels a metre, repeat 32 = 47.5.

Colours: value noise on every material, dust on the faces that look up, darker cavities, grime near the floor,
sun-faded plastic, rust on steel; at most 256 colours a model (6 bits a channel, as KVX stores them).
Everything is drawn procedurally for this project: no pixels or palettes from any game, ROM or photo.
Deterministic (fixed seeds): the same files every run.

Run from the worktree root:  python -P assets/newepisode/mall/src/make_voxels.py
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'dn64maps'))
from mapkit.kvx import Voxels  # noqa: E402

MALL = os.path.normpath(os.path.join(HERE, '..'))
VOX = os.path.join(MALL, 'voxels')
TEX = os.path.join(MALL, 'textures')


# ---------------------------------------------------------------- noise (hash based: same numbers everywhere)

_U = np.uint64
_MASK = (1 << 64) - 1


def _u64(a):
    return np.asarray(a, dtype=np.int64).astype(np.uint64)


def hash3(ix, iy, iz, seed):
    """[0, 1) per integer lattice point (arrays)."""
    h = _u64(ix) * _U(0x9E3779B185EBCA87)
    h ^= _u64(iy) * _U(0xC2B2AE3D27D4EB4F)
    h ^= _u64(iz) * _U(0x165667B19E3779F9)
    h ^= _U((seed * 0x27D4EB2F165667C5 + 0x94D049BB133111EB) & _MASK)
    h ^= h >> _U(31)
    h *= _U(0xBF58476D1CE4E5B9)
    h ^= h >> _U(29)
    h *= _U(0x94D049BB133111EB)
    h ^= h >> _U(32)
    return (h >> _U(11)).astype(np.float64) * (1.0 / (1 << 53))


def vnoise(P, scale, seed):
    """Smooth value noise in [0, 1] at points P (N, 3); scale = feature size in voxels (number or (sx, sy, sz))."""
    Q = P / np.asarray(scale, float)
    i0 = np.floor(Q).astype(np.int64)
    f = Q - i0
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(P))
    for dx in (0, 1):
        wx = f[:, 0] if dx else 1 - f[:, 0]
        for dy in (0, 1):
            wy = f[:, 1] if dy else 1 - f[:, 1]
            for dz in (0, 1):
                wz = f[:, 2] if dz else 1 - f[:, 2]
                out += wx * wy * wz * hash3(i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz, seed)
    return out


def fbm(P, scale, seed, octaves=3):
    sc = np.asarray(scale, float)
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        tot = tot + vnoise(P, sc / (2 ** o), seed + 101 * o) * amp
        norm += amp
        amp *= 0.5
    return tot / norm


def grain(P, seed):
    """White noise per voxel cell."""
    i = np.floor(P + 1e-6).astype(np.int64)
    return hash3(i[:, 0], i[:, 1], i[:, 2], seed)


def lerp(a, b, t):
    return a + (b - a) * t


def _prime_at_least(n):
    def prime(k):
        if k < 2:
            return False
        i = 2
        while i * i <= k:
            if k % i == 0:
                return False
            i += 1
        return True
    while not prime(n):
        n += 1
    return n


def seg_dist(P, a, b):
    """Distance from points P (N, 3) to the segment a-b."""
    a = np.asarray(a, float)
    ab = np.asarray(b, float) - a
    t = np.clip(((P - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def _stack(x, y, z):
    return np.stack([x, y, z], 1)


# ---------------------------------------------------------------- materials

class Mat(object):
    """A material: base colour with smooth value noise (var, scale), per-voxel grain and overlay layers
    (functions (P, colours) -> colours, P in model coordinates). fn replaces the base colour (P -> colours).
    dust: how much dust its top faces take; fade: how much the sun pales its top faces (plastics)."""

    def __init__(self, base, var=0.08, scale=4.0, grain=0.04, seed=0, dust=1.0, fade=0.0, layers=(), fn=None):
        self.base = np.array(base, float)
        self.var, self.scale, self.grain, self.seed = var, scale, grain, seed
        self.dust, self.fade, self.layers, self.fn = dust, fade, list(layers), fn

    def colour(self, P):
        if self.fn is not None:
            c = self.fn(P)
        else:
            n = fbm(P, self.scale, self.seed)
            c = self.base[None, :] * (1.0 + self.var * 2.5 * (n - 0.5))[:, None]
        if self.grain:
            c = c * (1.0 + self.grain * 2.0 * (grain(P, self.seed + 7) - 0.5))[:, None]
        for f in self.layers:
            c = f(P, c)
        return c


def spots(col, scale, thr, soft=0.06, seed=1, bias=None, octaves=3, var=0.1, amount=1.0):
    """Blotches of another colour where noise (+ bias(P)) passes thr: rust, stains, faded or worn patches."""
    col = np.array(col, float)

    def f(P, c):
        n = fbm(P, scale, seed, octaves)
        if bias is not None:
            n = n + bias(P)
        m = np.clip((n - thr) / soft, 0, 1) * amount
        cc = col[None, :] * (1 + var * 2 * (grain(P, seed + 3) - 0.5))[:, None]
        return c * (1 - m[:, None]) + cc * m[:, None]
    return f


def flecks(col, prob, seed=5, amount=1.0):
    """Single voxels of another colour (aggregate, pitting, pebbles)."""
    col = np.array(col, float)

    def f(P, c):
        m = (grain(P, seed) < prob) * amount
        return c * (1 - m[:, None]) + col[None, :] * m[:, None]
    return f


def rows(lo, hi, k):
    """Multiply the colour of voxels whose z is in [lo, hi) by k (seams, bands)."""
    def f(P, c):
        m = (P[:, 2] >= lo) & (P[:, 2] < hi)
        return c * np.where(m, k, 1.0)[:, None]
    return f


# ---------------------------------------------------------------- the model being drawn

def Ry(beta):
    """Tip backwards about y by beta: the front (+x) goes up, the back comes down."""
    c, s = math.cos(beta), math.sin(beta)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def Rx(beta):
    """Tip onto the left side about x by beta: the top goes to -y."""
    c, s = math.cos(beta), math.sin(beta)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class Model(object):
    """Voxels drawn from shapes given in model coordinates (voxel units; voxel (i, j, k) has its centre at
    (i+.5, j+.5, k+.5)); R turns the model (world = R . model), so one drawing makes the upright and the
    fallen prop. Later shapes overwrite earlier ones; mat None empties."""

    def __init__(self, R=None):
        self.vox = {}       # world voxel (i, j, k) -> (rgb float array, Mat)
        self.R = np.eye(3) if R is None else np.asarray(R, float)

    def to_world(self, P):
        return np.asarray(P, float) @ self.R.T

    def to_model(self, Q):
        return np.asarray(Q, float) @ self.R

    def _put(self, idx, mat, P=None, cols=None):
        if len(idx) == 0:
            return
        keys = list(map(tuple, idx.tolist()))
        if mat is None:
            for k in keys:
                self.vox.pop(k, None)
            return
        if cols is None:
            cols = mat.colour(self.to_model(idx + 0.5) if P is None else P)
        for k, c in zip(keys, cols):
            self.vox[k] = (c, mat)

    def solid(self, inside, lo, hi, mat):
        """Every voxel whose centre (in model coordinates) is in the box lo-hi and inside(x, y, z)."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        W = self.to_world(corners)
        a = np.floor(W.min(0)).astype(int) - 1
        b = np.ceil(W.max(0)).astype(int) + 1
        g = np.stack(np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1]), np.arange(a[2], b[2]),
                                 indexing='ij'), -1).reshape(-1, 3)
        P = self.to_model(g + 0.5)
        m = (P >= lo - 1e-9).all(1) & (P <= hi + 1e-9).all(1)
        g, P = g[m], P[m]
        m = np.asarray(inside(P[:, 0], P[:, 1], P[:, 2]), bool)
        self._put(g[m], mat, P[m])

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        self.solid(lambda x, y, z: (x >= x0) & (x < x1) & (y >= y0) & (y < y1) & (z >= z0) & (z < z1),
                   (x0, y0, z0), (x1, y1, z1), mat)

    def cyl(self, cx, cy, r, z0, z1, mat):
        """Upright cylinder, centre (cx, cy), radius r, z0 <= z < z1."""
        self.solid(lambda x, y, z: ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) & (z >= z0) & (z < z1),
                   (cx - r, cy - r, z0), (cx + r, cy + r, z1), mat)

    def lathe(self, cx, cy, profile, mat):
        """Round upright shape: profile = [(z0, z1, r0, r1), ...], radius from r0 at z0 to r1 at z1."""
        for z0, z1, r0, r1 in profile:
            def inside(x, y, z, z0=z0, z1=z1, r0=r0, r1=r1):
                r = r0 + (r1 - r0) * np.clip((z - z0) / max(z1 - z0, 1e-9), 0, 1)
                return ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) & (z >= z0) & (z < z1)
            rm = max(r0, r1)
            self.solid(inside, (cx - rm, cy - rm, z0), (cx + rm, cy + rm, z1), mat)

    def sphere(self, c, r, mat, r_in=None):
        def inside(x, y, z):
            d2 = (x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2
            return (d2 <= r * r) & (d2 >= (r_in or 0) ** 2)
        self.solid(inside, np.subtract(c, r), np.add(c, r), mat)

    def capsule(self, a, b, r, mat):
        lo = np.minimum(a, b) - r
        hi = np.maximum(a, b) + r
        self.solid(lambda x, y, z: seg_dist(_stack(x, y, z), a, b) <= r, lo, hi, mat)

    def rod(self, a, b, r, mat):
        """Cylinder with flat ends from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        ab = b - a
        L2 = float(ab @ ab)

        def inside(x, y, z):
            P = _stack(x, y, z) - a
            t = (P @ ab) / L2
            d = np.linalg.norm(P - t[:, None] * ab, axis=1)
            return (t >= 0) & (t <= 1) & (d <= r)
        self.solid(inside, np.minimum(a, b) - r, np.maximum(a, b) + r, mat)

    def line(self, a, b, mat):
        """1-voxel line (wire, thin tube) from a to b, drawn in world voxels so it stays unbroken when the
        model is turned. A prime number of samples never lands on a voxel boundary, so mirrored lines come
        out mirrored."""
        A = self.to_world(np.array([a], float))[0]
        B = self.to_world(np.array([b], float))[0]
        n = _prime_at_least(int(np.abs(B - A).max() * 4) + 3)
        t = np.linspace(0.0, 1.0, n + 1)[:, None]
        idx = np.unique(np.floor(A + (B - A) * t).astype(np.int64), axis=0)
        self._put(idx, mat)

    def polyline(self, pts, mat):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, mat)

    def points(self, P, cols, mat):
        """Voxels at model points P with the colours given (the last point in a voxel wins)."""
        idx = np.floor(self.to_world(P)).astype(np.int64)
        self._put(idx, mat, cols=np.asarray(cols, float))

    def keys(self):
        return np.array(list(self.vox.keys()), dtype=np.int64)

    # ---- the finish and the KVX model
    def finish(self, dust=0.25, ao=0.35, grime=0.12, grime_h=3.0, mute=0.08, center=None, seed=0,
               dust_col=(150, 145, 134)):
        """Dust on the faces that look up, sun-fading of plastics, darker cavities, grime near the floor, a
        little desaturation; the model moved so its bottom is z 0 (center: the world x, y that must be the
        footprint's middle, else the bounding box's). Returns (Voxels, colour count)."""
        keys = self.keys()
        vals = list(self.vox.values())
        cols = np.array([v[0] for v in vals], float)
        mats = [v[1] for v in vals]
        lo = keys.min(0)
        hi = keys.max(0) + 1
        if center is not None:
            for a in (0, 1):
                half = max(center[a] - lo[a], hi[a] - center[a])
                lo[a] = int(math.floor(center[a] - half + 1e-9))
                hi[a] = int(math.ceil(center[a] + half - 1e-9))
        keys = keys - lo
        size = hi - lo
        occ = np.zeros(tuple(size + 2), bool)
        occ[keys[:, 0] + 1, keys[:, 1] + 1, keys[:, 2] + 1] = True
        cnt = np.zeros(tuple(size), np.int32)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if dx or dy or dz:
                        cnt += occ[1 + dx:1 + dx + size[0], 1 + dy:1 + dy + size[1], 1 + dz:1 + dz + size[2]]
        n26 = cnt[keys[:, 0], keys[:, 1], keys[:, 2]] / 26.0
        top = ~occ[keys[:, 0] + 1, keys[:, 1] + 1, keys[:, 2] + 2]
        W = keys + 0.5
        dustf = np.array([mt.dust for mt in mats])
        fadef = np.array([mt.fade for mt in mats])
        lum = cols @ np.array([0.3, 0.59, 0.11])
        # sun-faded plastic: top faces paler and greyer
        fa = np.clip(fadef * (0.5 + 1.4 * (fbm(W, 5.0, seed + 1) - 0.5)), 0, 0.9) * top
        faded = (cols * 0.5 + lum[:, None] * 0.5) * 1.1 + 12
        cols = cols * (1 - fa[:, None]) + faded * fa[:, None]
        # dust on the faces that look up
        da = np.clip(dust * dustf * (0.6 + 1.8 * (fbm(W, 3.0, seed + 2) - 0.5)), 0, 0.75) * top
        dcol = np.array(dust_col, float)[None, :] * (0.94 + 0.12 * grain(W, seed + 3))[:, None]
        cols = cols * (1 - da[:, None]) + dcol * da[:, None]
        # cavities darker, outer edges a little lighter
        f = np.clip(1.0 - ao * (n26 - 0.6), 0.8, 1.06)
        # grime near the floor
        f = f * (1.0 - grime * np.clip(1.0 - W[:, 2] / grime_h, 0, 1))
        cols = cols * f[:, None]
        lum = cols @ np.array([0.3, 0.59, 0.11])
        cols = np.clip(lum[:, None] + (cols - lum[:, None]) * (1 - mute), 0, 255)
        ids = {}
        matid = np.array([ids.setdefault(id(mt), len(ids)) for mt in mats])
        c6 = quantise(cols, matid)
        v = Voxels(int(size[0]), int(size[1]), int(size[2]))
        c8 = (c6 << 2) | (c6 >> 4)
        for k, c in zip(map(tuple, keys.tolist()), c8.tolist()):
            v.set(k[0], k[1], k[2], c)
        return v, len(np.unique(c6, axis=0))


def quantise(cols, matid, limit=256):
    """Colours (N, 3, 0-255) -> 6-bit colours, at most `limit` different ones. Each material gets its own share
    of the palette (so small accents keep their colour), cut down by median cut."""
    c6 = np.clip(np.round(cols / 4.0), 0, 63).astype(np.int64)
    if len(np.unique(c6, axis=0)) <= limit:
        return c6
    groups = sorted(set(matid.tolist()))
    total = limit - 4
    cnt = dict((g, int(np.sum(matid == g))) for g in groups)
    uq = dict((g, len(np.unique(c6[matid == g], axis=0))) for g in groups)
    wsum = sum(math.sqrt(cnt[g]) for g in groups)
    bud = dict((g, min(uq[g], max(2, int(total * math.sqrt(cnt[g]) / wsum)))) for g in groups)
    while sum(bud.values()) > total:
        g = max(groups, key=lambda k: bud[k])
        bud[g] -= 1
    spare = total - sum(bud.values())
    while spare > 0:
        cand = [g for g in groups if uq[g] > bud[g]]
        if not cand:
            break
        g = max(cand, key=lambda k: (uq[k] / float(bud[k]), k))
        bud[g] += 1
        spare -= 1
    out = c6.copy()
    for g in groups:
        idx = np.nonzero(matid == g)[0]
        if uq[g] <= bud[g]:
            continue
        sub = ((c6[idx] << 2) | (c6[idx] >> 4)).astype(np.uint8)
        im = Image.fromarray(sub.reshape(1, -1, 3), 'RGB')
        q = im.quantize(colors=bud[g], method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = np.array(q.getpalette(), dtype=np.int64).reshape(-1, 3)
        out[idx] = np.clip(np.round(pal[np.asarray(q).reshape(-1)] / 4.0), 0, 63)
    return out


def tip_angle(keys, axis):
    """The angle an upright model turns through when it is pushed over backwards (axis 0: toward -x) or onto
    its left side (axis 1: toward -y) and comes to rest: it rolls over its outermost floor edge until another
    point touches, and on over that one while its centre of mass is still beyond it."""
    u = keys[:, axis].astype(float)
    z = keys[:, 2].astype(float)
    cu = np.concatenate([u, u + 1, u, u + 1])        # voxel corners in the tipping plane
    cz = np.concatenate([z, z, z + 1, z + 1])
    mu, mz = u.mean() + 0.5, z.mean() + 0.5           # centre of mass
    total = 0.0
    for step in range(16):
        c, s = math.cos(total), math.sin(total)
        ru, rz = c * cu - s * cz, s * cu + c * cz
        z0 = rz.min()
        pivot = ru[rz < z0 + 1e-6].min()
        if step and c * mu - s * mz >= pivot - 1e-9:  # centre of mass over the support: at rest
            break
        m = ru < pivot - 1e-9
        if not m.any():
            break
        total += float(np.arctan2(rz[m] - z0, pivot - ru[m]).min())
    return total


# ---------------------------------------------------------------- 22800 / 22811 shopping cart (repeat 40)

def cart(m, bag=True):
    yc = 11.5                                  # middle of y (23 voxels: 0.6 m); the nose is +x, the handle at x 0
    zinc = Mat((132, 136, 136), var=0.10, scale=3.0, grain=0.07, seed=8001, dust=0.6,
               layers=[spots((100, 96, 88), 6.0, 0.6, 0.1, seed=8011, amount=0.5),            # grime
                       spots((118, 82, 58), 2.5, 0.71, 0.05, seed=8012, amount=0.85,          # rust, low down
                             bias=lambda P: 0.09 * (1 - P[:, 2] / 38.0))])
    rubber = Mat((56, 54, 52), var=0.10, scale=2.0, grain=0.06, seed=8002, dust=0.4)
    hub = Mat((132, 130, 124), var=0.08, scale=2.0, grain=0.05, seed=8003, dust=0.5)
    red = Mat((146, 72, 64), var=0.08, scale=3.0, grain=0.05, seed=8004, fade=0.35, dust=0.7,
              layers=[spots((168, 120, 108), 4.0, 0.6, 0.08, seed=8014, amount=0.7),          # sun-faded
                      spots((84, 64, 60), 1.6, 0.68, 0.05, seed=8015, amount=0.6)])           # scuffs
    bumper = Mat((72, 72, 74), var=0.08, scale=2.5, grain=0.05, seed=8005, dust=0.6)
    ZB, ZT = 19.5, 35.5                        # basket floor and top rim

    def sp(u, v, s):
        """Point on a side of the basket (s -1 left, +1 right): u back -> front, v floor -> rim. The basket
        widens and leans out toward the front and the top."""
        x = lerp(lerp(5.0, 31.0, u), lerp(4.0, 36.0, u), v)
        hw = lerp(lerp(9.0, 6.0, u), lerp(10.0, 7.0, u), v)
        return (x, yc + s * hw, lerp(ZB, ZT, v))

    levels = (ZB, 22.5, 25.5, 28.5, 31.5, 34.5, ZT)
    for s in (-1, 1):                          # sides: wires every 2 voxels upright, every 3 across
        for xb in np.arange(5.5, 31.0, 2.0):
            u = (xb - 5.0) / 26.0
            m.line(sp(u, 0, s), sp(u, 1, s), zinc)
        m.line(sp(1, 0, s), sp(1, 1, s), zinc)
        for z in levels:
            v = (z - ZB) / (ZT - ZB)
            m.line(sp(0, v, s), sp(1, v, s), zinc)
    for k in (-5, -3, -1, 1, 3, 5):            # front
        m.line((31.0, yc + k, ZB), (36.0, yc + k * 7.0 / 6.0, ZT), zinc)
    for z in levels:
        v = (z - ZB) / (ZT - ZB)
        m.line(sp(1, v, -1), sp(1, v, 1), zinc)
    for k in (-7, -5, -3, -1, 1, 3, 5, 7):     # back gate
        m.line((5.0, yc + k, ZB), (4.0, yc + k * 10.0 / 9.0, ZT), zinc)
    for z in levels:
        v = (z - ZB) / (ZT - ZB)
        m.line(sp(0, v, -1), sp(0, v, 1), zinc)
    for k in (-7, -5, -3, -1, 1, 3, 5, 7):     # floor of the basket
        u_end = min(1.0, (9.0 - abs(k)) / 3.0)
        m.line((5.0, yc + k, ZB), (5.0 + 26.0 * u_end, yc + k, ZB), zinc)
    for xb in np.arange(5.5, 31.0, 3.0):
        u = (xb - 5.0) / 26.0
        m.line(sp(u, 0, -1), sp(u, 0, 1), zinc)
    # leg holes of the child seat in the back gate, the seat folded down and its plastic back
    m.solid(lambda x, y, z: (np.abs(y - yc) >= 1.0) & (np.abs(y - yc) <= 6.0) & (z >= 26.5) & (z < 31.5),
            (3, 0, 26), (6.5, 23, 32), None)
    m.box(5, 3, 28, 11, 20, 29, red)
    m.box(10, 3, 27, 11, 20, 28, red)
    m.box(3, 4, 31, 5, 19, 35, red)
    # handle: steel bar ends, faded red plastic grip
    m.box(0, 0, 36, 2, 2, 38, zinc)
    m.box(0, 21, 36, 2, 23, 38, zinc)
    m.box(0, 2, 36, 2, 21, 38, red)
    # frame: uprights from the rear casters to the handle (2 thick), brackets to the rim
    for s in (-1, 1):
        for dx in (0.0, 1.0):
            m.line((6.5 + dx, yc + s * 8, 5.5), (1.0 + dx, yc + s * 10, 36.5), zinc)
        m.line((1.5, yc + s * 10, 36.5), (4.0, yc + s * 10, ZT), zinc)
    # chassis: rails (2 thick) from the rear to the narrower front casters, cross bars, the lower tray
    for s in (-1, 1):
        for z in (5.5, 6.5):
            m.line((6.5, yc + s * 8, z), (32.5, yc + s * 5, z), zinc)
        m.line((32.5, yc + s * 5, 6.5), sp(1, 0, s), zinc)                 # front strut up to the basket
        m.line((19.5, yc + s * 6.5, 6.5), (16.5, yc + s * 7.7, ZB), zinc)  # middle strut
    for x in (6.5, 32.5):
        m.line((x, yc - (8 if x < 10 else 5), 6.5), (x, yc + (8 if x < 10 else 5), 6.5), zinc)
    for k in (-5, -3, -1, 1, 3, 5):
        m.line((8.5, yc + k, 7.5), (30.5, yc + k, 7.5), zinc)
    for x in np.arange(9.5, 31.0, 3.0):
        hw = 8.0 - 3.0 * (x - 6.5) / 26.0
        m.line((x, yc - hw + 0.5, 7.5), (x, yc + hw - 0.5, 7.5), zinc)
    # grey plastic bumper along the front rim
    m.line((36.6, yc - 7.0, ZT - 1), (36.6, yc + 7.0, ZT - 1), bumper)
    m.line((36.6, yc - 7.0, ZT), (36.6, yc + 7.0, ZT), bumper)
    # casters: wheel, hub, fork, mounting plate
    for cx, cy in ((6.5, yc - 8), (6.5, yc + 8), (32.5, yc - 5), (32.5, yc + 5)):
        m.rod((cx, cy - 0.5, 2.2), (cx, cy + 0.5, 2.2), 2.2, rubber)
        m.box(cx - 0.5, cy - 0.5, 2, cx + 0.5, cy + 0.5, 3, hub)
        for s in (-1, 1):
            m.line((cx, cy + s, 2.5), (cx, cy + s, 4.5), zinc)
        m.box(cx - 1.5, cy - 1.5, 5, cx + 1.5, cy + 1.5, 6, zinc)
    if bag:                                    # a crumpled plastic bag on the floor of the basket
        bagm = Mat((176, 172, 160), var=0.22, scale=1.3, grain=0.06, seed=8006, dust=0.5,
                   layers=[spots((156, 110, 98), 2.0, 0.6, 0.06, seed=8016, amount=0.7)])

        def crumple(x, y, z):
            P = _stack(x, y, z)
            d = ((x - 25.5) / 3.4) ** 2 + ((y - (yc - 3.0)) / 2.8) ** 2 + ((z - 21.4) / 2.1) ** 2
            return (d <= 1.0 + 1.8 * (fbm(P, 1.6, 8026) - 0.5)) & (z >= 20)
        m.solid(crumple, (20, 3, 20), (31, 14, 25), bagm)


def make_cart():
    m = Model()
    cart(m, bag=True)
    return m.finish(dust=0.2, grime=0.1, seed=22800)


def make_cart_tipped():
    up = Model()
    cart(up, bag=False)
    m = Model(Rx(tip_angle(up.keys(), 1)))
    cart(m, bag=False)
    return m.finish(dust=0.2, grime=0.1, seed=22811)


# ---------------------------------------------------------------- 22801 / 22810 food court chair (repeat 40)

def chair(m):
    yc = 9.0                                   # 18 voxels wide (0.47 m); the seat faces +x
    plastic = Mat((78, 122, 118), var=0.07, scale=4.0, grain=0.035, seed=8101, fade=0.45,
                  layers=[spots((120, 140, 134), 5.0, 0.58, 0.08, seed=8102, amount=0.6),     # sun-faded
                          spots((70, 78, 76), 1.8, 0.66, 0.05, seed=8103, amount=0.5)])       # scuffs
    steel = Mat((124, 126, 126), var=0.10, scale=2.5, grain=0.06, seed=8104, dust=0.5,
                layers=[spots((114, 80, 58), 2.5, 0.69, 0.05, seed=8105, amount=0.85,
                              bias=lambda P: 0.12 * (1 - P[:, 2] / 16.0))])
    cap = Mat((52, 52, 54), var=0.08, scale=2.0, grain=0.05, seed=8106, dust=0.3)

    def seat(x, y, z):
        ay = np.abs(y - yc)
        cx = np.maximum(x - 16.0, 0)
        cy = np.maximum(ay - 5.0, 0)
        plan = (x >= 2.5) & (x < 20) & (ay <= 8) & (cx * cx + cy * cy <= 3.6 ** 2)
        top = (18.0 - 0.9 * np.exp(-((x - 11) ** 2 / 30.0 + (y - yc) ** 2 / 24.0))
               - np.maximum(x - 17.5, 0) * 0.9)
        return plan & (z <= top) & (z >= top - 2.0)
    m.solid(seat, (2, 0, 13), (20, 18, 19), plastic)

    def back(x, y, z):
        ay = np.abs(y - yc)
        cy = np.maximum(ay - 5.0, 0)
        cz = np.maximum(z - 28.5, 0)
        plan = (ay <= 8) & (z >= 16.5) & (z < 31.5) & (cy * cy + cz * cz <= 3.2 ** 2)
        slot = (ay < 3) & (z >= 26.5) & (z < 28.5)
        xb = 2.6 - (z - 17.0) * 0.17 + 0.03 * (y - yc) ** 2      # leans back, curved round the sitter
        return plan & ~slot & (np.abs(x - xb) <= 0.95)
    m.solid(back, (-2, 0, 16), (6, 18, 32), plastic)
    legs = []
    for s in (-1, 1):
        legs.append(((16.5, yc + s * 5.5, 15.5), (18.5, yc + s * 7.5, 0.5)))
        legs.append(((5.5, yc + s * 5.5, 15.5), (2.5, yc + s * 7.5, 0.5)))
    for a, b in legs:
        m.line(a, b, steel)
        d = np.subtract(a, b) / np.linalg.norm(np.subtract(a, b))
        m.line(b, tuple(np.add(b, d * 0.6)), cap)
    for s in (-1, 1):
        m.line((5.5, yc + s * 5.5, 15.5), (16.5, yc + s * 5.5, 15.5), steel)
    for x in (5.5, 16.5):
        m.line((x, yc - 5.5, 15.5), (x, yc + 5.5, 15.5), steel)


def make_chair():
    m = Model()
    chair(m)
    return m.finish(seed=22801)


def make_chair_fallen():
    up = Model()
    chair(up)
    m = Model(Ry(tip_angle(up.keys(), 0)))
    chair(m)
    return m.finish(seed=22810)


# ---------------------------------------------------------------- 22802 food court table (repeat 40)

def make_table():
    m = Model()
    c = 14.5                                   # 29 voxels across (0.76 m)
    rings = ((9.0, 18.5, 3.2), (19.5, 10.5, 2.6), (12.5, 9.0, 2.4))

    def stains(P, col):
        x, y = P[:, 0], P[:, 1]
        for rx, ry, rr in rings:                       # coffee cup rings
            a = np.clip(1.0 - np.abs(np.hypot(x - rx, y - ry) - rr) / 0.7, 0, 1) * 0.42
            col = col * (1 - a[:, None]) + np.array([132, 104, 76])[None, :] * a[:, None]
        n = fbm(P * np.array([1, 1, 0]), 3.5, 8211)    # dried spills
        a = np.clip((n - 0.6) / 0.08, 0, 1) * 0.35
        col = col * (1 - a[:, None]) + np.array([150, 132, 104])[None, :] * a[:, None]
        burn = np.hypot(x - 20.5, y - 19.5) < 0.8      # a cigarette burn
        col[burn] = np.array([92, 72, 58])
        return col
    lam = Mat((194, 188, 172), var=0.05, scale=5.0, grain=0.035, seed=8201, dust=0.7,
              layers=[stains, spots((170, 166, 152), 1.5, 0.66, 0.04, seed=8202, amount=0.6)])
    edge = Mat((88, 88, 86), var=0.08, scale=2.0, grain=0.05, seed=8203, dust=0.6,
               layers=[spots((128, 126, 120), 1.5, 0.68, 0.05, seed=8213, amount=0.7)])
    board = Mat((126, 106, 82), var=0.1, scale=3.0, grain=0.06, seed=8204, dust=0.3)
    steel = Mat((120, 122, 122), var=0.10, scale=(2, 2, 4), grain=0.06, seed=8205, dust=0.6,
                layers=[spots((112, 78, 56), 2.5, 0.69, 0.05, seed=8215, amount=0.8,
                              bias=lambda P: 0.1 * (1 - P[:, 2] / 6.0))])
    dark = Mat((76, 78, 80), var=0.08, scale=2.0, grain=0.05, seed=8206, dust=0.5)
    glide = Mat((46, 46, 48), var=0.06, scale=2.0, grain=0.04, seed=8207, dust=0.2)
    m.cyl(c, c, 14.3, 26, 27, board)
    m.cyl(c, c, 13.4, 27, 28, lam)
    m.solid(lambda x, y, z: ((x - c) ** 2 + (y - c) ** 2 > 13.4 ** 2) & ((x - c) ** 2 + (y - c) ** 2 <= 14.3 ** 2)
            & (z >= 26) & (z < 28), (0, 0, 26), (29, 29, 28), edge)
    m.cyl(c, c, 3.0, 25, 26, dark)                     # spider bracket under the top
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        m.line((c, c, 25.5), (c + sx * 7, c + sy * 7, 25.5), dark)
    m.cyl(c, c, 1.1, 3, 25, steel)                     # pedestal and its collars
    m.cyl(c, c, 2.2, 23, 25, dark)
    m.cyl(c, c, 2.6, 2, 4, dark)

    def foot(x, y, z):
        out = np.zeros(len(x), bool)
        for a, b in ((x, y), (y, x)):
            t = np.abs(a - c)
            out |= (t <= 11.5) & (np.abs(b - c) <= 1.5) & (z >= 1.0) & (z <= 3.4 - 1.8 * t / 11.5)
        return out
    m.solid(foot, (2, 2, 1), (27, 27, 4), steel)
    for x0, y0 in ((23, 13), (3, 13), (13, 23), (13, 3)):
        m.box(x0, y0, 0, x0 + 3, y0 + 3, 1, glide)
    return m.finish(dust=0.18, seed=22802)


# ---------------------------------------------------------------- 22803 cash register (repeat 32)

def make_register():
    m = Model()
    body = Mat((176, 168, 150), var=0.05, scale=4.0, grain=0.035, seed=8301, fade=0.15,
               layers=[spots((152, 142, 120), 3.0, 0.62, 0.06, seed=8311, amount=0.6), rows(6, 7, 0.84)])
    deck = Mat((164, 160, 150), var=0.05, scale=4.0, grain=0.035, seed=8302,
               layers=[spots((140, 136, 124), 2.0, 0.64, 0.05, seed=8312, amount=0.6)])
    plate = Mat((56, 56, 60), var=0.08, scale=2.0, grain=0.05, seed=8303, dust=1.2)
    keyg = Mat((118, 118, 114), var=0.06, scale=2.0, grain=0.06, seed=8304)
    keyd = Mat((86, 86, 88), var=0.06, scale=2.0, grain=0.06, seed=8305)
    keyr = Mat((140, 80, 70), var=0.06, scale=2.0, grain=0.05, seed=8306)
    keyn = Mat((96, 118, 92), var=0.06, scale=2.0, grain=0.05, seed=8307)
    glass = Mat((44, 58, 52), var=0.1, scale=2.0, grain=0.05, seed=8308, dust=0.8)
    seg = Mat((78, 102, 82), var=0.08, scale=2.0, grain=0.05, seed=8309, dust=0.8)
    tray = Mat((62, 62, 64), var=0.08, scale=2.0, grain=0.05, seed=8310, dust=0.6)
    divider = Mat((98, 98, 100), var=0.08, scale=2.0, grain=0.05, seed=8320)
    silver = Mat((156, 154, 144), var=0.06, scale=1.0, grain=0.06, seed=8321)
    copper = Mat((142, 100, 72), var=0.06, scale=1.0, grain=0.06, seed=8322)
    bill = Mat((124, 134, 112), var=0.08, scale=1.0, grain=0.06, seed=8323)
    paper = Mat((206, 202, 190), var=0.04, scale=2.0, grain=0.03, seed=8324)
    slot = Mat((44, 44, 46), var=0.05, scale=2.0, grain=0.04, seed=8325)
    # base housing with the cash drawer, pulled out 3 voxels (6 cm) at the front (+x, the operator's side)
    m.box(1, 0, 0, 19, 19, 6, body)
    m.box(16, 1, 0, 19, 18, 5, None)
    m.box(14, 1, 0, 21, 18, 3, tray)
    for y0 in (1, 5, 9, 13, 17):
        m.box(14, y0, 3, 21, y0 + 1, 4, divider)
    m.box(19, 3, 3, 20, 4, 4, silver)
    m.box(20, 7, 3, 21, 8, 4, copper)
    m.box(19, 11, 3, 20, 12, 4, silver)
    m.box(17, 14, 3, 21, 17, 4, bill)
    m.box(21, 0, 0, 22, 19, 5, body)
    m.box(21, 2, 4, 22, 17, 5, keyd)                   # finger pull along the drawer's top edge
    m.box(21, 9, 2, 22, 10, 3, slot)                   # drawer lock

    def top(x):
        return np.where(x < 7, 10.0, 10.0 - 2.6 * (x - 7) / 12.0)
    m.solid(lambda x, y, z: (x >= 1) & (x < 19) & (y >= 0) & (y < 19) & (z >= 6) & (z < top(x)),
            (1, 0, 6), (19, 19, 10), body)

    def ktop(i):
        return int(math.ceil(float(top(np.array([i + 0.5]))[0]) - 0.5)) - 1
    # the deck surface (sloping toward the operator) and the key pad in a dark recess
    for i in range(1, 19):
        m.box(i, 0, ktop(i), i + 1, 19, ktop(i) + 1, deck)
    for i in range(9, 18):
        k = ktop(i)
        m.box(i, 2, k, i + 1, 12, k + 1, plate)
        if (i - 9) % 2:
            continue
        for j in range(2, 12, 2):
            mat = keyd
            if 11 <= i <= 15 and 4 <= j <= 8:
                mat = keyg
            if i == 17 and j >= 8:
                mat = keyr
            if i == 17 and j <= 4:
                mat = keyn
            m.box(i, j, k, i + 1, j + 1, k + 1, mat)
    m.box(17, 8, ktop(17), 18, 12, ktop(17) + 1, keyr)  # the big TOTAL key
    # receipt printer on the operator's left: lighter cover, paper slot, a stub of paper
    for i in range(9, 15):
        m.box(i, 13, ktop(i), i + 1, 18, ktop(i) + 1, keyg)
    m.box(11, 13, ktop(11), 12, 18, ktop(11) + 1, slot)
    m.box(11, 14, ktop(11) + 1, 12, 17, ktop(11) + 2, paper)
    m.box(8, 3, ktop(8), 9, 4, ktop(8) + 1, slot)      # mode lock and its key
    m.box(8, 3, ktop(8) + 1, 9, 4, ktop(8) + 2, silver)
    # display housing at the back, its face tilted back toward the operator; customer display on top
    m.box(1, 3, 10, 7, 16, 12, body)
    m.solid(lambda x, y, z: (x - 6.5) + 0.7 * (z - 10.0) > 0, (1, 3, 10), (7, 16, 12), None)
    m.box(1, 7, 12, 4, 12, 14, body)
    for (i, j, k) in list(m.vox.keys()):
        if 1 <= i < 7 and 5 <= j < 14 and 10 <= k < 12 and (i + 1, j, k) not in m.vox:
            m.box(i, j, k, i + 1, j + 1, k + 1, seg if (j % 2 == 0 and k == 10 and 6 <= j <= 12) else glass)
    m.box(1, 8, 12, 2, 11, 14, glass)
    m.box(1, 9, 13, 2, 10, 14, seg)
    return m.finish(dust=0.22, grime=0.05, grime_h=2.0, seed=22803)


# ---------------------------------------------------------------- 22804 gumball machine (repeat 32)

def make_gumball():
    m = Model()
    c = 8.5                                    # 17 voxels across (0.36 m)
    gc = (c, c, 48.0)                          # globe centre, radius 7 (0.3 m)
    iron = Mat((128, 56, 48), var=0.08, scale=3.0, grain=0.05, seed=8401,
               layers=[spots((72, 58, 52), 2.0, 0.64, 0.05, seed=8411),                       # chipped paint
                       spots((114, 72, 50), 2.5, 0.69, 0.05, seed=8412, amount=0.8,           # rust
                             bias=lambda P: 0.1 * (1 - P[:, 2] / 10.0))])
    chrome = Mat((166, 166, 162), var=0.16, scale=1.6, grain=0.06, seed=8402, dust=0.6,
                 layers=[flecks((116, 92, 70), 0.04, 8413)])
    pole = Mat((128, 130, 130), var=0.12, scale=(2, 2, 3), grain=0.06, seed=8403, dust=0.5,
               layers=[spots((112, 80, 60), 2.0, 0.7, 0.05, seed=8414, amount=0.8,
                             bias=lambda P: 0.1 * (1 - P[:, 2] / 20.0))])
    dark = Mat((40, 38, 36), var=0.05, scale=2.0, grain=0.04, seed=8404, dust=0.3)
    label = Mat((196, 188, 160), var=0.05, scale=2.0, grain=0.04, seed=8405)
    balls = np.array([(168, 84, 74), (186, 158, 86), (92, 126, 148), (112, 148, 96), (202, 192, 176),
                      (180, 116, 138), (196, 130, 76)], float)
    light = np.array([0.6, -0.5, 0.62]) / np.linalg.norm([0.6, -0.5, 0.62])

    def globe_col(P):
        n = fbm(P, 3.0, 8406)
        g = np.array([132, 142, 150], float)[None, :] * (0.88 + 0.2 * n)[:, None]
        d = (P - np.array(gc)) / 7.0
        spec = d @ light
        g = np.where((spec > 0.8)[:, None], g * 0.4 + np.array([222, 228, 232])[None, :] * 0.6, g)
        g = np.where(((spec > 0.55) & (spec <= 0.8))[:, None], g * 0.75 + np.array([196, 204, 210])[None, :] * 0.25, g)
        level = 46.4 + 1.0 * (fbm(P * np.array([1, 1, 0]), 2.0, 8407) - 0.5)
        cell = np.floor(P / 1.45).astype(np.int64)
        h = hash3(cell[:, 0], cell[:, 1], cell[:, 2], 8408)
        bc = balls[np.minimum((h * len(balls)).astype(int), len(balls) - 1)]
        gap = hash3(cell[:, 0], cell[:, 1], cell[:, 2], 8409) < 0.18
        bc[gap] = np.array([78, 80, 86])
        a = np.where(P[:, 2] < level, 0.74, 0.0)
        return g * (1 - a[:, None]) + bc * a[:, None]
    glass = Mat((0, 0, 0), grain=0.03, seed=8410, dust=1.6, fn=globe_col)
    m.lathe(c, c, [(0, 1, 8.4, 8.4), (1, 2, 7.6, 7.6), (2, 3, 5.2, 4.6), (3, 4, 3.4, 3.0)], iron)
    m.cyl(c, c, 1.0, 4, 31, pole)
    m.lathe(c, c, [(30, 32, 2.6, 2.6), (32, 33, 3.8, 3.8), (33, 39, 5.0, 5.8), (39, 40, 6.3, 6.3),
                   (40, 42, 5.6, 5.6)], iron)
    m.box(13, 5, 33, 15, 12, 40, chrome)               # coin mechanism
    m.rod((14.5, c, 36.5), (16.0, c, 36.5), 1.5, chrome)
    m.box(16, 7, 36, 17, 10, 37, chrome)               # its turning handle
    m.box(14, 7, 38, 15, 10, 39, dark)                 # coin slot
    m.box(14, 10, 34, 15, 11, 35, label)               # price sticker
    m.box(12, 7, 31, 15, 10, 33, chrome)               # delivery chute
    m.box(14, 8, 32, 15, 9, 33, dark)
    m.sphere(gc, 7.0, glass, r_in=5.8)
    m.lathe(c, c, [(53.6, 55.2, 3.8, 3.4), (55.2, 56.0, 2.8, 2.2), (56.0, 57.0, 1.1, 1.1)], iron)
    return m.finish(dust=0.24, grime=0.08, seed=22804)


# ---------------------------------------------------------------- 22805 candy bin column (repeat 32)

def _bin_glass(zb, fill, pal, seed):
    pal = np.array(pal, float)
    tint = np.array([116, 126, 132], float)

    def fn(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        g = tint[None, :] * (0.9 + 0.18 * fbm(P, 3.0, seed))[:, None]
        level = zb + 4 + fill * 11 + 1.4 * (fbm(P * np.array([1, 1, 0]), 2.5, seed + 1) - 0.5) + (9 - x) * 0.08
        cell = np.floor(P / np.array([1.6, 1.6, 1.25])).astype(np.int64)
        h = hash3(cell[:, 0], cell[:, 1], cell[:, 2], seed + 2)
        cc = pal[np.minimum((h * len(pal)).astype(int), len(pal) - 1)]
        gap = hash3(cell[:, 0], cell[:, 1], cell[:, 2], seed + 3) < 0.14
        cc[gap] = np.array([84, 80, 78])
        full = z < level
        a = np.where(full, 0.78, 0.0)
        col = g * (1 - a[:, None]) + cc * a[:, None]
        corner = ((x < 3) | (x >= 15)) & ((y < 2) | (y >= 17))      # the box's edges: thicker plastic
        col[corner] = col[corner] * 0.55 + np.array([168, 180, 184]) * 0.45
        rim = z >= zb + 14                                          # the top edge under the lid
        col[rim] = col[rim] * 0.6 + np.array([160, 172, 176]) * 0.4
        hl = (x >= 15) & (y >= 3) & (y < 5)                         # a highlight down the front
        col[hl] = col[hl] * 0.6 + np.array([210, 218, 222]) * 0.4
        return col
    return fn


def make_candy():
    m = Model()                                # 19 wide (y, 0.4 m), bins face +x
    stand = Mat((54, 54, 58), var=0.08, scale=3.0, grain=0.05, seed=8501,
                layers=[spots((86, 86, 90), 1.6, 0.67, 0.05, seed=8511, amount=0.7),          # scuffs
                        spots((98, 74, 58), 2.5, 0.7, 0.05, seed=8512, amount=0.8,            # rust
                              bias=lambda P: 0.1 * (1 - P[:, 2] / 8.0))])
    recess = Mat((42, 42, 46), var=0.06, scale=2.0, grain=0.04, seed=8502)
    trim = Mat((72, 72, 76), var=0.07, scale=2.0, grain=0.05, seed=8503, dust=1.4)
    chrome = Mat((160, 160, 156), var=0.14, scale=1.5, grain=0.06, seed=8504, dust=0.6)
    knob = Mat((50, 50, 52), var=0.06, scale=1.0, grain=0.04, seed=8505)
    smoke = Mat((118, 126, 130), var=0.08, scale=2.0, grain=0.05, seed=8506, dust=1.2)
    mouth = Mat((48, 46, 46), var=0.05, scale=1.0, grain=0.04, seed=8507)
    label = Mat((196, 190, 168), var=0.05, scale=2.0, grain=0.04, seed=8508,
                layers=[spots((168, 156, 120), 2.0, 0.6, 0.06, seed=8518, amount=0.6)])
    header = Mat((134, 76, 62), var=0.07, scale=2.5, grain=0.05, seed=8509,
                 layers=[spots((156, 120, 104), 3.0, 0.6, 0.07, seed=8519, amount=0.6)])
    bins = (
        (0.36, ((158, 82, 72), (176, 150, 86), (110, 138, 92), (178, 122, 138), (188, 122, 74),
                (148, 112, 146), (198, 188, 168))),                      # jelly beans
        (0.60, ((110, 76, 56), (130, 92, 66), (92, 64, 48), (160, 130, 96), (150, 88, 72),
                (122, 120, 82))),                                        # coated chocolates
        (0.16, ((200, 192, 182), (184, 152, 158), (150, 172, 160), (196, 186, 160))),  # mints
    )
    m.box(0, 0, 0, 18, 19, 2, stand)                   # plinth
    m.box(1, 1, 2, 17, 18, 26, stand)                  # cabinet, recessed front panel, price card
    m.box(16, 3, 5, 17, 16, 23, None)
    m.box(15, 3, 5, 16, 16, 23, recess)
    m.box(15, 6, 16, 16, 13, 21, label)
    m.box(0, 1, 2, 2, 18, 74, stand)                   # back spine
    for i, (fill, pal) in enumerate(bins):
        zb = 26 + 16 * i
        m.box(2, 1, zb, 16, 18, zb + 4, stand)         # chute block

        def spout(x, y, z, zb=zb):
            t = zb + 3.6 - (x - 16) * 0.7
            return (x >= 16) & (x < 20) & (y >= 6) & (y < 13) & (z < t) & (z >= t - 2.6)
        m.solid(spout, (16, 6, zb - 1), (20, 13, zb + 4), smoke)

        def spout_end(x, y, z, zb=zb):
            t = zb + 3.6 - (x - 16) * 0.7
            return (x >= 19) & (y >= 7) & (y < 12) & (z < t - 0.9) & (z >= t - 2.6)
        m.solid(spout_end, (19, 7, zb - 1), (20, 12, zb + 4), mouth)
        m.box(16, 14, zb + 1, 18, 15, zb + 2, chrome)  # lever
        m.box(17, 14, zb + 2, 18, 15, zb + 3, knob)
        glass = Mat((0, 0, 0), grain=0.03, seed=8520 + i, dust=1.4, fn=_bin_glass(zb, fill, pal, 8530 + 10 * i))
        m.solid(lambda x, y, z: (x < 3) | (x >= 15) | (y < 2) | (y >= 17),
                (2, 1, zb + 4), (16, 18, zb + 15), glass)
        m.box(2, 1, zb + 15, 16, 18, zb + 16, trim)    # lid and its label
        m.box(15, 5, zb + 15, 16, 14, zb + 16, label)
    m.box(0, 1, 74, 18, 18, 76, stand)                 # top cap with a faded header
    m.box(17, 1, 74, 18, 18, 76, header)
    return m.finish(dust=0.24, grime=0.08, seed=22805)


# ---------------------------------------------------------------- 22806 litter bin (repeat 40)

def make_bin():
    m = Model()
    c = 9.5                                    # 19 voxels across (0.5 m)
    paint = Mat((116, 90, 62), var=0.08, scale=(4, 4, 4), grain=0.05, seed=8601,
                layers=[spots((158, 134, 102), (5, 5, 0.7), 0.66, 0.04, seed=8611, amount=0.7),  # scuffs
                        spots((110, 66, 44), 2.5, 0.71, 0.05, seed=8612, amount=0.8,              # rust
                              bias=lambda P: 0.1 * (1 - P[:, 2] / 20.0)),
                        spots((90, 68, 48), (1.5, 1.5, 5), 0.66, 0.06, seed=8613, amount=0.4),  # drips
                        spots((136, 112, 80), (6, 6, 3), 0.6, 0.1, seed=8616, amount=0.35)])   # sheen
    band = Mat((96, 72, 50), var=0.08, scale=2.5, grain=0.05, seed=8602,
               layers=[spots((150, 126, 96), 1.5, 0.67, 0.04, seed=8614, amount=0.7)])
    inner = Mat((40, 36, 32), var=0.1, scale=2.0, grain=0.05, seed=8603, dust=0.2)
    flap = Mat((88, 66, 46), var=0.08, scale=2.0, grain=0.05, seed=8604,
               layers=[spots((140, 118, 90), 1.5, 0.66, 0.05, seed=8615, amount=0.7)])
    m.cyl(c, c, 8.4, 0, 1, band)                       # foot
    m.cyl(c, c, 7.6, 1, 24, inner)
    m.solid(lambda x, y, z: ((x - c) ** 2 + (y - c) ** 2 <= 8.6 ** 2) & ((x - c) ** 2 + (y - c) ** 2 > 7.6 ** 2)
            & (z >= 1) & (z < 24), (0, 0, 1), (19, 19, 24), paint)
    m.cyl(c, c, 9.5, 2, 3, band)                       # bands and the lid's rim
    m.cyl(c, c, 9.5, 21, 22, band)
    m.cyl(c, c, 9.5, 24, 25, band)
    RH, RV = 9.2, 9.4                                  # dome: horizontal, vertical semi-axes

    def dome(x, y, z, shrink=0.0):
        return ((((x - c) ** 2 + (y - c) ** 2) / (RH - shrink) ** 2 + ((z - 25.0) / (RV - shrink)) ** 2 <= 1.0)
                & (z >= 25))
    m.solid(dome, (0, 0, 25), (19, 19, 35), inner)
    m.solid(lambda x, y, z: dome(x, y, z) & ~dome(x, y, z, 1.6), (0, 0, 25), (19, 19, 35), paint)

    def xs(y, z):                                      # the dome's front surface
        return c + np.sqrt(np.maximum(RH * RH * (1 - ((z - 25.0) / RV) ** 2) - (y - c) ** 2, 0))
    m.solid(lambda x, y, z: (y >= 5) & (y < 14) & (z >= 25) & (z < 31) & (x > xs(y, z) - 2.2) & (x > c),
            (c, 5, 25), (19, 14, 31), None)
    m.solid(lambda x, y, z: (y >= 5) & (y < 14) & (z >= 26) & (z < 31)
            & (np.abs(x - (xs(y, z) - 1.3 - (31 - z) * 0.12)) <= 0.55), (c, 5, 26), (19, 14, 31), flap)
    return m.finish(dust=0.22, seed=22806)


# ---------------------------------------------------------------- 22807 mall bench (repeat 40)

def make_bench():
    m = Model()                                # 68 long (y, 1.8 m); the sitter faces +x

    def tone(P, col):                                  # each slat a little different, the odd crack
        h = hash3(np.floor(P[:, 0] / 4).astype(np.int64), np.floor(P[:, 2] / 4).astype(np.int64),
                  np.zeros(len(P), np.int64), 8711)
        col = col * (0.92 + 0.16 * h)[:, None]
        crack = grain(P * np.array([1, 1.0 / 7, 1]), 8712) < 0.05
        col[crack] = col[crack] * 0.62
        return col
    wood = Mat((122, 106, 88), var=0.12, scale=(1.2, 14, 1.2), grain=0.05, seed=8701, dust=0.9,
               layers=[tone, spots((132, 126, 116), (3, 10, 3), 0.6, 0.08, seed=8702, amount=0.7),   # greyed
                       spots((90, 76, 62), (1.5, 6, 1.5), 0.64, 0.06, seed=8703, amount=0.7)])       # stains
    iron = Mat((56, 58, 60), var=0.08, scale=2.5, grain=0.05, seed=8704, dust=0.8,
               layers=[spots((104, 72, 52), 2.0, 0.69, 0.05, seed=8705, amount=0.85,
                             bias=lambda P: 0.1 * (1 - P[:, 2] / 10.0)),                            # rust
                       spots((96, 98, 98), 1.5, 0.68, 0.04, seed=8706, amount=0.8)])                # chips
    segs = (((21.5, 0.5), (20.0, 13.5), 1.1), ((4.0, 0.5), (5.5, 13.5), 1.1),
            ((3.5, 14.0), (22.5, 14.0), 1.0), ((4.5, 15.0), (0.8, 31.0), 1.0))

    def frame(y0, y1):
        def inside(x, y, z):
            P = _stack(x, np.zeros(len(x)), z)
            near = np.zeros(len(x), bool)
            for a, b, r in segs:
                near |= seg_dist(P, (a[0], 0, a[1]), (b[0], 0, b[1])) <= r
            return near & (y >= y0) & (y < y1)
        m.solid(inside, (-1, y0, 0), (24, y1, 32), iron)
        m.box(2, y0, 0, 7, y1, 1, iron)                # feet
        m.box(19, y0, 0, 24, y1, 1, iron)
    for y0, y1 in ((3, 7), (33, 35), (61, 65)):
        frame(y0, y1)
    for x0 in (4, 8, 12, 16, 20):                      # seat slats
        m.box(x0, 0, 15, x0 + 3, 68, 17, wood)
    for z0, z1 in ((18, 21), (22, 25), (26, 29)):      # back slats, leaning back with the posts
        m.solid(lambda x, y, z, z0=z0, z1=z1: (z >= z0) & (z < z1)
                & (np.abs(x - (4.5 - (z - 15.0) * 3.7 / 16.0 + 1.9)) <= 1.0),
                (0, 0, z0), (8, 68, z1), wood)
    return m.finish(dust=0.2, seed=22807)


# ---------------------------------------------------------------- 22808 planter with an agave (repeat 40)

def _agave(m, cx, cy, z0, seed):
    """A rosette of thick, spiny leaves (grey-green with a waxy bloom), the lowest ones dead and flopped over
    the rim. Leaves are swept point clouds; they rest on the soil and the rim, never pass through them."""
    rng = np.random.default_rng(seed)
    green = np.array([100, 126, 104], float)
    bloom = np.array([142, 158, 150], float)
    margin = np.array([150, 148, 112], float)
    tipbrown = np.array([122, 96, 66], float)
    spine = np.array([78, 58, 44], float)
    tooth = np.array([94, 66, 48], float)
    deadc = (np.array([128, 102, 72], float), np.array([110, 92, 70], float), np.array([140, 120, 88], float))
    leaves = []
    for k in range(4):                                 # dead leaves first, the live ones overwrite them
        leaves.append(dict(th=k * math.pi / 2 + 0.5 + rng.uniform(-0.3, 0.3), L=rng.uniform(20, 23),
                           el=math.radians(rng.uniform(34, 40)), droop=math.radians(rng.uniform(95, 110)),
                           w=3.4, rb=3.6, dead=True))
    rings = ((8, (19, 21), (26, 34), 30, 7.0, 3.4), (7, (27, 30), (56, 64), 20, 6.6, 2.4),
             (4, (36, 40), (76, 83), 8, 5.6, 1.2))
    for n, Lr, er, droop, w0, rb in rings:
        off = rng.uniform(0, 2 * math.pi)
        for k in range(n):
            leaves.append(dict(th=off + 2 * math.pi * k / n + rng.uniform(-0.18, 0.18), L=rng.uniform(*Lr),
                               el=math.radians(rng.uniform(*er)),
                               droop=math.radians(droop * rng.uniform(0.7, 1.3)),
                               w=w0 * rng.uniform(0.9, 1.1), rb=rb, dead=False))
    mat = Mat((100, 126, 104), dust=0.45)
    deadmat = Mat((128, 102, 72), dust=0.6)
    for li, lf in enumerate(leaves):
        th, L = lf['th'], lf['L']
        nt = int(L * 3)
        ts = np.linspace(0, 1, nt)
        phi = lf['el'] - lf['droop'] * ts ** 1.6
        d = np.stack([np.cos(phi) * math.cos(th), np.cos(phi) * math.sin(th), np.sin(phi)], 1)
        pos = np.cumsum(d, 0) * (L / nt) + np.array([cx + lf['rb'] * math.cos(th), cy + lf['rb'] * math.sin(th),
                                                      z0])
        side = np.array([-math.sin(th), math.cos(th), 0.0])
        nrm = np.cross(d, side)
        width = lf['w'] * (0.8 + 0.2 * np.minimum(1, ts / 0.25)) * (1 - ts ** 1.4) ** 0.9
        if lf['dead']:
            width = width * 0.7
        dry = rng.uniform(0.0, 1.0)
        tone = rng.uniform(0.25, 0.7)
        pts, cols = [], []
        for ti in range(nt):
            w = width[ti]
            nu = max(2, int(w * 2.5) + 1)
            us = np.linspace(-1, 1, nu)
            layers = (-0.7, 0.0, 0.7) if w > 4.5 else ((-0.45, 0.45) if w > 2.2 else (0.0,))
            for lay in layers:
                p = pos[ti] + side[None, :] * (us[:, None] * w / 2) + nrm[ti][None, :] * (
                    (0.25 * w * us ** 2)[:, None] + lay)
                pts.append(p)
                t = ts[ti]
                if lf['dead']:
                    base = deadc[li % 3]
                    c = np.repeat(base[None, :], nu, 0)
                else:
                    base = green * (1 - tone) + bloom * tone
                    c = np.repeat(base[None, :], nu, 0)
                    mg = (np.abs(us) > 0.75)[:, None]
                    c = np.where(mg, c * 0.55 + margin * 0.45, c)
                    if t > 0.86:
                        a = min(1.0, (t - 0.86) / 0.14) * (0.4 + 0.6 * dry)
                        c = c * (1 - a) + tipbrown * a
                    if dry > 0.75 and t > 0.55:                # a few leaves drying from the tip
                        a = min(1.0, (t - 0.55) / 0.3) * 0.7
                        c = c * (1 - a) + tipbrown * a
                cols.append(c)
        # marginal teeth and the terminal spine
        if not lf['dead']:
            leafc = green * (1 - tone) + bloom * tone
            for t in np.arange(0.1, 0.8, 5.5 / L):
                ti = int(t * (nt - 1))
                for s in (-1, 1):
                    pts.append((pos[ti] + side * s * (width[ti] / 2 + 0.8) + d[ti] * 0.5)[None, :])
                    cols.append((leafc * 0.5 + tooth * 0.5)[None, :])
        for k in range(1, 4):
            pts.append((pos[-1] + d[-1] * k * 0.8)[None, :])
            cols.append(spine[None, :])
        P = np.concatenate(pts, 0)
        C = np.concatenate(cols, 0)
        # noise on every leaf voxel, then rest on the soil and the rim
        C = C * (0.9 + 0.2 * fbm(P, 2.5, seed + li))[:, None] * (0.94 + 0.12 * grain(P, seed + 50 + li))[:, None]
        r = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
        P[:, 2] = np.where(r <= 14.6, np.maximum(P[:, 2], 20.2), P[:, 2])
        P[:, 2] = np.where((r > 14.6) & (r <= 17.9), np.maximum(P[:, 2], 23.2), P[:, 2])
        m.points(P, C, deadmat if lf['dead'] else mat)


def make_planter():
    m = Model()
    c = 23.0                                   # planter 35 across (0.92 m), 23 tall (0.6 m)
    concrete = Mat((144, 140, 130), var=0.07, scale=5.0, grain=0.06, seed=8801, dust=0.8,
                   layers=[spots((112, 108, 100), (2.5, 2.5, 12), 0.6, 0.08, seed=8802),      # water stains
                           spots((96, 98, 80), 3.0, 0.62, 0.1, seed=8803,                     # grime, moss
                                 bias=lambda P: 0.3 * (1 - P[:, 2] / 6.0) - 0.15),
                           flecks((164, 160, 150), 0.05, 8804, 0.6), flecks((118, 114, 106), 0.04, 8805, 0.6)])
    soil = Mat((86, 72, 56), var=0.14, scale=2.0, grain=0.12, seed=8806, dust=0.3,
               layers=[flecks((126, 118, 104), 0.06, 8807), flecks((108, 84, 56), 0.05, 8808)])
    core = Mat((96, 118, 96), var=0.1, scale=2.0, grain=0.06, seed=8809, dust=0.4)
    filt = Mat((184, 140, 92), var=0.05, scale=1.0, grain=0.04, seed=8810)
    paper = Mat((206, 200, 188), var=0.04, scale=1.0, grain=0.04, seed=8811)
    ash = Mat((110, 106, 100), var=0.04, scale=1.0, grain=0.04, seed=8812)
    wrapper = Mat((176, 170, 152), var=0.12, scale=1.0, grain=0.06, seed=8813,
                  layers=[spots((150, 96, 84), 1.2, 0.6, 0.05, seed=8814, amount=0.7)])
    m.lathe(c, c, [(0, 1, 15.8, 15.8), (1, 21, 16.4, 17.0), (21, 23, 17.4, 17.4)], concrete)
    m.cyl(c, c, 14.6, 17, 23, None)
    m.cyl(c, c, 14.6, 17, 20, soil)
    rng = np.random.default_rng(22808)
    for a in rng.uniform(0, 2 * math.pi, 3):          # chips knocked out of the rim
        m.sphere((c + 17.8 * math.cos(a), c + 17.8 * math.sin(a), 22.8), 1.3, None)
    m.box(15, 26, 20, 16, 27, 21, filt)                # cigarette butts, a wrapper, a stub on the rim
    m.box(16, 26, 20, 17, 27, 21, paper)
    m.box(30, 17, 20, 31, 18, 21, filt)
    m.box(30, 18, 20, 31, 19, 21, ash)
    m.box(27, 30, 20, 29, 32, 21, wrapper)
    m.box(7, 21, 23, 8, 22, 24, filt)
    m.box(7, 22, 23, 8, 23, 24, paper)
    m.cyl(c, c, 3.5, 20, 23, core)
    _agave(m, c, c, 20.5, 8820)
    return m.finish(dust=0.2, grime=0.1, center=(c, c), seed=22808)


# ---------------------------------------------------------------- 22809 bar stool (repeat 32)

def make_stool():
    m = Model()
    c = 10.0                                   # 20 voxels across (0.42 m base)

    def cracks(P, col):
        n = fbm(P, 3.5, 8911, 2)
        k = np.abs(n - 0.5) < 0.018
        col[k] = col[k] * 0.62
        return col
    chrome = Mat((156, 158, 160), var=0.18, scale=(2.0, 2.0, 1.2), grain=0.06, seed=8901, dust=0.5,
                 layers=[flecks((112, 86, 66), 0.025, 8902, 0.8),
                         spots((112, 82, 62), 2.0, 0.7, 0.05, seed=8903, amount=0.8,
                               bias=lambda P: 0.1 * (1 - P[:, 2] / 6.0))])
    sleeve = Mat((150, 152, 154), var=0.16, scale=(2.0, 2.0, 1.2), grain=0.06, seed=8904, dust=0.5)
    vinyl = Mat((100, 42, 40), var=0.08, scale=3.0, grain=0.04, seed=8905, dust=0.8, fade=0.2,
                layers=[spots((126, 70, 62), 3.0, 0.6, 0.07, seed=8906, amount=0.7), cracks])
    welt = Mat((80, 34, 32), var=0.08, scale=2.0, grain=0.04, seed=8907, dust=0.8)
    pan = Mat((64, 64, 66), var=0.08, scale=2.0, grain=0.05, seed=8908, dust=0.5)
    foam = Mat((184, 164, 118), var=0.08, scale=1.0, grain=0.05, seed=8909)
    m.cyl(c, c, 9.6, 0, 1, chrome)                     # base
    m.cyl(c, c, 8.0, 1, 2, chrome)
    m.cyl(c, c, 4.0, 2, 3, chrome)
    m.cyl(c, c, 1.0, 3, 31, chrome)                    # post, upper sleeve
    m.cyl(c, c, 1.6, 21, 30, sleeve)
    m.solid(lambda x, y, z: np.hypot(np.hypot(x - c, y - c) - 7.4, z - 13.5) <= 0.75,
            (1.5, 1.5, 12), (18.5, 18.5, 15), chrome)  # foot ring and its spokes
    for a in (45, 135, 225, 315):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.line((c + 0.85 * ca * 1.414, c + 0.85 * sa * 1.414, 13.5), (c + 7.3 * ca, c + 7.3 * sa, 13.5), chrome)
    m.cyl(c, c, 2.4, 29, 30, pan)                      # swivel and seat pan
    m.cyl(c, c, 6.5, 30, 31, pan)
    m.cyl(c, c, 8.6, 31, 35, vinyl)                    # cushion, piping round its edges
    m.cyl(c, c, 7.9, 35, 36, vinyl)
    m.solid(lambda x, y, z: ((x - c) ** 2 + (y - c) ** 2 > 7.9 ** 2) & ((x - c) ** 2 + (y - c) ** 2 <= 8.6 ** 2)
            & ((z < 32) | (z >= 34)),
            (1, 1, 31), (19, 19, 35), welt)
    m.line((6.5, 8.5, 35.5), (11.5, 12.5, 35.5), foam)  # a split showing the foam, a crack
    m.line((7.5, 8.5, 35.5), (10.5, 10.5, 35.5), foam)
    m.line((12.5, 5.5, 35.5), (14.5, 9.5, 35.5), welt)
    return m.finish(dust=0.2, grime=0.08, center=(c, c), seed=22809)


# ---------------------------------------------------------------- the list

# tile, name, recommended xrepeat = yrepeat, maker
PROPS = [
    (22800, 'shopping_cart', 40, make_cart),
    (22801, 'food_court_chair', 40, make_chair),
    (22802, 'food_court_table', 40, make_table),
    (22803, 'cash_register', 32, make_register),
    (22804, 'gumball_machine', 32, make_gumball),
    (22805, 'candy_bin_column', 32, make_candy),
    (22806, 'litter_bin', 40, make_bin),
    (22807, 'mall_bench', 40, make_bench),
    (22808, 'planter_agave', 40, make_planter),
    (22809, 'bar_stool', 32, make_stool),
    (22810, 'food_court_chair_fallen', 40, make_chair_fallen),
    (22811, 'shopping_cart_tipped', 40, make_cart_tipped),
]


def main():
    os.makedirs(VOX, exist_ok=True)
    os.makedirs(TEX, exist_ok=True)
    only = set(sys.argv[1:])
    for tile, name, rep, make in PROPS:
        if only and name not in only and str(tile) not in only:
            continue
        v, ncol = make()
        base = '%d_%s' % (tile, name)
        v.save(os.path.join(VOX, base + '.kvx'), png=os.path.join(TEX, base + '.png'))
        xs, ys, zs = v.size
        u = rep / 4.0
        print('%d %-24s %3dx%3dx%3d voxels, %3d colours, repeat %d: %d x %d units, %d z high'
              % (tile, name, xs, ys, zs, ncol, rep, round(xs * u), round(ys * u), round(zs * u * 16)))


if __name__ == '__main__':
    main()
