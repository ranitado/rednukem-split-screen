"""STARLIGHT MALL overhaul, round 6: the small props as Duke-style pictures instead of voxel models.

The play test found the voxel props (22801-22810) read as piles of little cubes.  Duke's own round props (stools,
bins, plants, the food court's table 1037) are face sprites, one picture that always faces the player, and its
square furniture is a few sector blocks.  So:

    22715 bar_stool                face sprite: red vinyl seat, chrome rim and post, ring footrest, round base
    22716 gumball_machine          face sprite: dusty glass globe a third full, red cast-iron cap and body, pole, base
    22717 food_court_chair         face sprite: moulded plastic chair in faded teal, steel legs, three-quarter view
    22718 food_court_chair_fallen  face sprite: the same chair lying on its back, legs in the air
    22719 litter_bin               face sprite: bronze-brown painted steel drum, dome lid with a push flap
    22720 planter_agave            face sprite: round concrete planter bowl, a big dry agave, dead leaves
    22721 bench_slats              surface: weathered wooden slats (the block bench's seat top; seamless)
    22722 bench_seat_face          the block bench's seat faces: the front slat's edge, the shadow under it, iron legs
    22723 bench_back_face          the block bench's backrest faces: slats on iron uprights, the shadow and legs below
    22724 table_top_round          floor sprite: a round laminate table top seen from above (the 3D table option)
    22725 chair_plastic            surface: the chair's teal moulded plastic (the block chair option)

The face sprites are drawn as the object is seen from a standing player's eye: a little from above (tops as
ellipses), light from the upper left, the floor contact on the bottom row; about 6 world units a texel at the
repeat given in each docstring (the mall's other prop sprites run 5-8, the ROM's at repeat 24-32 about 6-8).
Original and procedural (no ROM pixels); through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import blur, circ  # noqa: F401
from tex_remake import (YX, up, nz, wash, tint, desat, noise_rgb, hard_alpha, _dirt_soft, edge_of,  # noqa: F401
                        rust_runs)


# =====================================================================================
# helpers: light, chrome, simple solids
# =====================================================================================
# The light comes from the upper left and in front of the object (view space: x right, y down, z toward the
# viewer); every picture here uses the same one so the props sit together.
LIGHT = np.array([-0.52, -0.55, 0.65])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def _m(c, kind, *a):
    """A coverage mask: _m(c, 'rect', x0, y0, x1, y1), 'ell' (x0, y0, x1, y1), 'poly' (pts), 'circle' (x, y, r)."""
    md = c.mask()
    if kind == 'rect':
        md.rect(*a)
    elif kind == 'ell':
        md.ellipse(*a)
    elif kind == 'poly':
        md.poly(a[0])
    elif kind == 'circle':
        md.circle(*a)
    elif kind == 'line':
        md.line(a[0], a[1])
    return md.arr()


def _cyl(X, x0, x1):
    """Across an upright cylinder seen side on: u (-1 at its left edge .. 1 at its right) and the diffuse term."""
    u = np.clip((X - x0) / max(1e-6, x1 - x0) * 2 - 1, -1, 1)
    n = np.sqrt(np.clip(1 - u * u, 0, 1))
    return u, np.clip(-0.62 * u + 0.78 * n, 0, 1)


def _chrome(u, dull=0.35, lo=46, hi=214):
    """Grey level of dull chrome across a cylinder (u as _cyl): the reflected room as bands, a bright window on
    the left of centre, the dark floor's band right of centre, a rim light at the right edge.  dull pulls every
    band toward the middle grey (dust, haze, an abandoned mall's chrome)."""
    xs = [-1.0, -0.82, -0.6, -0.42, -0.28, -0.05, 0.18, 0.38, 0.62, 0.84, 0.95, 1.0]
    ys = [0.30, 0.48, 0.86, 1.00, 0.70, 0.55, 0.22, 0.30, 0.50, 0.66, 0.42, 0.25]
    v = np.interp(u, xs, ys)
    v = v * (1 - dull) + 0.52 * dull
    return lo + (hi - lo) * v


def _grey(v, tint_=(1.0, 1.01, 1.05)):
    """(H, W) grey levels -> (H, W, 3), a little cool."""
    return np.stack([v * tint_[0], v * tint_[1], v * tint_[2]], -1)


def _sphere(X, Y, cx, cy, r):
    """Normal z, diffuse and a specular term over a sphere seen head on (0 outside)."""
    nx, ny = (X - cx) / r, (Y - cy) / r
    d2 = nx * nx + ny * ny
    nzv = np.sqrt(np.clip(1 - d2, 0, 1))
    lam = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nzv * LIGHT[2], 0, 1)
    h = LIGHT + np.array([0, 0, 1.0])
    h = h / np.linalg.norm(h)
    spec = np.clip(nx * h[0] + ny * h[1] + nzv * h[2], 0, 1) ** 40
    return nzv * (d2 <= 1), lam * (d2 <= 1), spec * (d2 <= 1)


def _disc(c, cx, cy, rx, ry, th):
    """The masks of a flat round disc seen from a little above: its top ellipse, and its rim (the band th pixels
    deep under the front half of that ellipse)."""
    top = _m(c, 'ell', cx - rx, cy - ry, cx + rx, cy + ry)
    side = np.zeros_like(top)
    k = max(1, int(round(th * c.ss)))
    for s in range(0, k + 1):
        side = np.maximum(side, shift_mask(top, 0, s))
    return top, np.clip(side - top, 0, 1)


def _sweep(c, cx, cy0, cy1, rx, ry):
    """An ellipse (centre cx, cy0, radii rx, ry) swept straight down to centre cy1: a short upright cylinder's
    outline."""
    return np.maximum(np.maximum(_m(c, 'ell', cx - rx, cy0 - ry, cx + rx, cy0 + ry),
                                 _m(c, 'ell', cx - rx, cy1 - ry, cx + rx, cy1 + ry)),
                      _m(c, 'rect', cx - rx, cy0, cx + rx, cy1))


def _ring(c, cx, cy, rx, ry, w):
    """A round tube ring seen from a little above (a footrest): masks of its far (upper) half and near (lower)
    half."""
    Y, X = YX(c)
    d = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    rr = np.sqrt(d)
    band = np.clip(1 - np.abs(rr - 1) * min(rx, ry) / (w / 2.0), 0, 1)
    band = np.clip(band * 3, 0, 1)
    return band * (Y < cy), band * (Y >= cy)


def _speck(c, rng, p):
    """White noise at final-pixel size, (H, W)."""
    return up((rng.random((c.h, c.w)) < p).astype(float), c)


def _rust_flecks(c, rng, m, amt, cells=26, colours=((112, 60, 36), (84, 48, 32))):
    for k, colr in enumerate(colours):
        t = stretch(nz(c, cells + 8 * k, 2, rng), 1 - amt - 0.02 * k, 1 - amt + 0.08) * m
        c.over(colr, t * (0.9 - 0.2 * k))


def _dust(c, rng, m, k, colour=(150, 146, 136), cells=10):
    """A dust film over the mask (stronger in patches)."""
    c.over(colour, m * k * (0.55 + 0.45 * nz(c, cells, 2, rng)))


# =====================================================================================
# 22715 bar stool
# =====================================================================================

@tex(22715, 'bar_stool', kind='sprite')
def bar_stool():
    """A diner bar stool, 32x48 alpha, front view a little from above (xrepeat = yrepeat 24: 192 x 288 units, the
    seat about 156 across, 4608 z high): a round seat of cracked dark red vinyl, a rolled piping round its top, a
    ribbed chrome band round the cushion's side; under it the swivel's housing in shadow, a chrome post, a ring
    footrest on two struts, a round chrome base.  Abandoned: the vinyl split across the top to the yellowed foam,
    a strip of grey duct tape over an older split, dust on the seat and on the base, the chrome gone dull and
    pitted with rust at the foot."""
    w, h = 32, 48
    rng = R(715)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx = 16.0
    # ---- the base: a round chrome disc on the floor, a domed hub where the post stands
    top, side = _disc(c, cx, 44.4, 10.6, 2.5, 1.5)
    u, lam = _cyl(X, cx - 10.6, cx + 10.6)
    c.over(_grey(_chrome(u, 0.45) * 0.78), side)
    tv = 128 - 30 * ((Y - 42.0) / 5.0) + 22 * (-(X - cx) / 10.6)
    c.over(_grey(np.clip(tv, 56, 180)), top)
    c.mul(0.7, top * np.clip(1 - np.abs(np.sqrt(((X - cx) / 10.6) ** 2 + ((Y - 44.4) / 2.5) ** 2) - 0.92) * 9, 0, 1))
    hub = _m(c, 'ell', cx - 3.6, 42.6, cx + 3.6, 45.4)
    uh, _ = _cyl(X, cx - 3.6, cx + 3.6)
    c.over(_grey(_chrome(uh, 0.3)), hub)
    _dust(c, rng, top, 0.35)
    c.over((92, 66, 52), np.maximum(top, side) * stretch(nz(c, 20, 2, rng), 0.66, 0.74) * 0.5)   # pitting at the foot
    # ---- the footrest ring: its far half behind the post
    far, near = _ring(c, cx, 31.5, 9.4, 2.4, 1.9)
    ur, _ = _cyl(X, cx - 9.4, cx + 9.4)
    c.over(_grey(_chrome(ur, 0.4) * 0.72), far)
    # ---- the post and the swivel housing
    post = _m(c, 'rect', cx - 1.5, 17.0, cx + 1.5, 43.6)
    up_, _ = _cyl(X, cx - 1.5, cx + 1.5)
    c.over(_grey(_chrome(up_, 0.25)), post)
    c.mul(0.55 + 0.45 * np.clip((Y - 16.5) / 5.0, 0, 1), post)                          # the seat's shadow
    hous = _m(c, 'poly', [(cx - 3.4, 15.6), (cx + 3.4, 15.6), (cx + 2.6, 19.6), (cx - 2.6, 19.6)])
    uq, _ = _cyl(X, cx - 3.4, cx + 3.4)
    c.over(_grey(_chrome(uq, 0.45) * 0.62), hous)
    # the struts from the post out to the ring, and the ring's near half in front of them
    for (x0, x1) in ((cx - 8.9, cx - 1.4), (cx + 1.4, cx + 8.9)):
        st_ = _m(c, 'rect', x0, 31.6, x1, 32.6)
        c.over(_grey(np.full(st_.shape, 120.0)), st_)
        c.over(_grey(np.full(st_.shape, 70.0)), _m(c, 'rect', x0, 32.2, x1, 32.6) * st_)
    c.over(_grey(_chrome(ur, 0.3)), near)
    ring_y = 31.5 + 2.3 * np.sqrt(np.clip(1 - ((X - cx) / 9.4) ** 2, 0, 1)) - 0.5
    c.mul(1.25, near * np.clip(1 - np.abs(Y - ring_y) * 2, 0, 1))                       # the lit top of the tube
    # ---- the seat: a puffy red vinyl top, the cushion's red side, a ribbed chrome band under it
    sx0, sx1, ry = cx - 12.6, cx + 12.6, 3.2
    us, lams = _cyl(X, sx0, sx1)
    top_e = _m(c, 'ell', sx0, 8.0 - ry, sx1, 8.0 + ry)
    side_r = np.clip(_sweep(c, cx, 8.0, 10.4, 12.6, ry) - top_e, 0, 1)
    band = np.clip(_sweep(c, cx, 10.4, 12.6, 12.6, ry) - _sweep(c, cx, 8.0, 10.4, 12.6, ry), 0, 1)
    t = np.clip((X - cx) / 12.6, -1, 1)
    dome = (Y > 8.0 - ry * np.sqrt(np.clip(1 - t * t, 0, 1)) - 1.4 * (1 - t * t)) * (Y < 9.0) * (np.abs(t) < 0.999)
    seat_top = np.maximum(top_e, dome.astype(float))
    ribs = 0.84 + 0.16 * (np.floor((Y - 10.0) * 2.0) % 2)
    c.over(_grey(_chrome(us, 0.3) * ribs), band)
    c.mul(1.2, band * np.clip(1 - np.abs(Y - (10.4 + ry * np.sqrt(np.clip(1 - t * t, 0, 1)))) * 1.6, 0, 1))
    red_lo, red_hi = np.array([64, 15, 17]), np.array([176, 44, 40])
    c.over(red_lo + (red_hi - red_lo) * np.clip(0.22 + 0.8 * lams, 0, 1)[..., None], side_r)
    # the top: lit toward the back left, a soft crest, darker toward the front edge
    ty = np.clip((Y - 3.4) / 8.0, 0, 1)
    lt = np.clip(0.92 - 0.3 * t - 0.42 * ty + 0.3 * np.exp(-((t + 0.3) ** 2 * 5 + (ty - 0.32) ** 2 * 16)), 0, 1.2)
    c.over(red_lo + (red_hi - red_lo) * lt[..., None], seat_top)
    # piping: the rolled seam round the top's front edge (a lit line just inside it, a dark crease under it)
    rim = np.clip(top_e - _m(c, 'ell', sx0 + 0.9, 8.0 - ry + 0.6, sx1 - 0.9, 8.0 + ry - 0.7), 0, 1) * (Y > 8.0)
    c.over((168, 50, 44), rim * 0.7)
    c.over((46, 10, 12), np.clip(shift_mask(top_e, 0, c.ss // 2) - top_e, 0, 1) * 0.6)
    # the vinyl's sheen and wear: a grain, a split across the top to the foam, a duct-taped older split
    vin = np.maximum(seat_top, side_r)
    c.mul(0.93 + 0.12 * nz(c, 16, 2, rng), vin)
    split = _m(c, 'line', [(9.5, 7.6), (12.0, 8.4), (13.6, 8.0), (16.2, 9.0), (18.4, 8.6)], 1.3)
    c.over((176, 156, 104), split * seat_top)
    c.over((60, 16, 16), np.clip(dilate(split, 2) - split, 0, 1) * seat_top * 0.8)
    tape = _m(c, 'poly', [(19.0, 5.6), (23.4, 6.6), (22.6, 9.6), (18.2, 8.6)])
    c.over((128, 126, 118), tape * seat_top)
    c.mul(0.82, _m(c, 'rect', 0, 8.9, w, 9.6) * tape * seat_top)
    _dust(c, rng, seat_top, 0.22, (138, 120, 112))
    # chrome pitting and grime low on the post
    c.over((90, 64, 50), post * (Y > 36) * stretch(nz(c, 24, 2, rng), 0.6, 0.72) * 0.5)
    _dirt_soft(c, rng, 0.12, 4)
    return hard_alpha(c.result())


# =====================================================================================
# 22716 gumball machine
# =====================================================================================

CAST_RED = (np.array([58, 14, 14]), np.array([168, 46, 38]))      # red cast iron: shadow, lit


def _cast_red(c, m, lam, rng, chip=0.12):
    """Red painted cast iron over the mask: shaded by lam, the paint chipped to dark iron and rust here and there."""
    lo, hi = CAST_RED
    c.over(lo + (hi - lo) * np.clip(0.15 + 0.9 * lam, 0, 1.1)[..., None], m)
    c.mul(0.92 + 0.14 * nz(c, 14, 2, rng), m)
    ch = stretch(nz(c, 22, 3, rng), 1 - chip, 1 - chip + 0.04) * m
    c.over((66, 56, 50), ch * 0.9)
    c.over((106, 58, 36), ch * stretch(nz(c, 30, 2, rng), 0.45, 0.7) * 0.8)


@tex(22716, 'gumball_machine', kind='sprite')
def gumball_machine():
    """A coin gumball machine on its stand, 32x76 alpha, front view a little from above (xrepeat = yrepeat 24: 192 x
    456 units, the globe about 130 across, 7296 z high): a red cast-iron lid and knob, a glass globe a third full of
    gumballs gone dull under the dust, a red cast-iron body with a chrome coin plate, its turn handle and the chute's
    flap; a steel pole with red collars into a round red base.  Abandoned: the glass filmed grey with dust
    (thickest on top), a crack across its right shoulder, the red paint chipped to iron and rust on the edges,
    dust on every top."""
    w, h = 32, 76
    rng = R(716)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx = 16.0
    # ---- the base, its step, the pole with its collars
    top, side = _disc(c, cx, 72.6, 11.0, 2.4, 1.6)
    u, lam = _cyl(X, cx - 11.0, cx + 11.0)
    _cast_red(c, side, lam * 0.75, rng)
    _cast_red(c, top, np.clip(0.95 - 0.25 * (Y - 70.2) / 4.8 - 0.2 * (X - cx) / 11.0, 0, 1), rng)
    _dust(c, rng, top, 0.3)
    st_t, st_s = _disc(c, cx, 70.6, 5.6, 1.3, 1.0)
    u2, lam2 = _cyl(X, cx - 5.6, cx + 5.6)
    _cast_red(c, np.maximum(st_t, st_s), lam2, rng)
    pole = _m(c, 'rect', cx - 1.6, 43.0, cx + 1.6, 70.4)
    up_, _ = _cyl(X, cx - 1.6, cx + 1.6)
    c.over(_grey(_chrome(up_, 0.45)), pole)
    c.over((86, 66, 52), pole * stretch(nz(c, 26, 2, rng), 0.62, 0.72) * 0.6)          # pitting
    for (y0, y1, r) in ((42.4, 45.2, 2.6), (67.6, 70.2, 2.9)):
        col_ = _m(c, 'rect', cx - r, y0, cx + r, y1)
        uc, lc = _cyl(X, cx - r, cx + r)
        _cast_red(c, col_, lc, rng, 0.08)
    c.mul(0.6 + 0.4 * np.clip((Y - 44.6) / 4.0, 0, 1), pole)                           # under the body's shadow
    # ---- the body: a red cast-iron housing, a chrome coin plate with the handle, the chute and its flap
    body = _m(c, 'poly', [(9.4, 29.0), (22.6, 29.0), (23.6, 42.2), (8.4, 42.2)])
    ub, lb = _cyl(X, 8.4, 23.6)
    _cast_red(c, body, lb, rng)
    rimb = _m(c, 'rect', 7.8, 40.6, 24.2, 43.0)
    ur_, lr_ = _cyl(X, 7.8, 24.2)
    _cast_red(c, rimb, lr_ * 0.85, rng)
    c.mul(1.25, _m(c, 'rect', 7.8, 40.6, 24.2, 41.2))
    plate = _m(c, 'poly', [(11.8, 30.6), (20.2, 30.6), (20.6, 37.4), (11.4, 37.4)])
    upl, _ = _cyl(X, 11.4, 20.6)
    c.over(_grey(_chrome(upl, 0.55) * 0.95), plate)
    c.mul(1.2, _m(c, 'rect', 11.8, 30.6, 20.2, 31.2))
    c.mul(0.7, _m(c, 'rect', 11.4, 36.8, 20.6, 37.4))
    c.over((34, 32, 32), _m(c, 'rect', 14.4, 31.6, 17.6, 32.3))                       # the coin slot
    hub = _m(c, 'circle', cx, 34.4, 2.3)
    uh, _ = _cyl(X, cx - 2.3, cx + 2.3)
    c.over(_grey(_chrome(uh, 0.3)), hub)
    c.over(_grey(np.full(hub.shape, 70.0)), _m(c, 'circle', cx + 0.2, 34.6, 0.9))
    crank = _m(c, 'line', [(cx, 34.4), (cx + 3.4, 32.4)], 1.0)
    c.over(_grey(np.full(hub.shape, 168.0)), crank)
    chute = _m(c, 'rect', 13.2, 38.0, 18.8, 40.4)
    c.over((26, 22, 22), chute)
    flap = _m(c, 'poly', [(13.2, 38.0), (18.8, 38.0), (18.8, 39.0), (13.2, 39.4)])
    c.over(_grey(np.full(hub.shape, 132.0)), flap)
    # ---- the globe: the dark inside, the gumballs a third up, then the glass over them
    gcx, gcy, gr = cx, 17.6, 11.0
    globe = _m(c, 'circle', gcx, gcy, gr)
    nzs, lams, spec = _sphere(X, Y, gcx, gcy, gr)
    inside = ramp(np.clip((Y - 7.0) / 16.0, 0, 1), [(0, (66, 70, 74)), (1, (40, 42, 46))])
    c.over(inside, globe)
    fill_y = 21.2
    balls = [(11, 22.2), (14.2, 22.0), (17.4, 21.9), (20.6, 22.3), (9.4, 24.6), (12.6, 24.4), (15.8, 24.2),
             (19.0, 24.4), (22.2, 24.8), (8.8, 27.0), (11.0, 26.9), (14.2, 26.8), (17.4, 26.6), (20.6, 26.9),
             (23.2, 27.0), (12.8, 21.0), (16.0, 20.8), (19.2, 21.0), (15.8, 28.6), (12.6, 28.6), (19.0, 28.6),
             (10.6, 20.6), (21.6, 20.8)]
    pal = [(150, 42, 38), (180, 152, 54), (74, 128, 70), (182, 176, 162), (66, 92, 148), (182, 104, 44),
           (168, 92, 112)]
    order = sorted(range(len(balls)), key=lambda i: balls[i][1])
    pile = np.zeros_like(globe)
    for i in order:
        bx, by = balls[i]
        bx += rng.uniform(-0.3, 0.3)
        by += rng.uniform(-0.2, 0.2)
        br = 1.65
        bm = _m(c, 'circle', bx, by, br) * globe
        _, bl, bs = _sphere(X, Y, bx, by, br)
        colr = np.array(pal[int(rng.integers(len(pal)))], float)
        c.over(colr[None, None, :] * np.clip(0.35 + 0.8 * bl, 0, 1.2)[..., None] + 120 * bs[..., None], bm)
        pile = np.maximum(pile, bm)
    c.over((40, 38, 38), globe * (Y > fill_y - 1.2) * (1 - pile) * 0.85)               # gaps between the balls
    edge = np.clip(1 - nzs, 0, 1) * globe
    c.mul(1 - 0.35 * edge ** 2)                                                       # the glass thickens at the rim
    # glass: a grey dust film thickest on top, the rim's reflection, the window's highlight, a crack
    film = (0.22 + 0.3 * np.clip((gcy - Y) / gr, 0, 1)) * (0.7 + 0.5 * nz(c, 8, 2, rng))
    c.over((132, 134, 134), globe * np.clip(film, 0, 0.6))
    c.over((150, 154, 156), globe * edge ** 3 * 0.55)
    win = np.clip(1 - (((X - (gcx - 4.6)) / 2.6) ** 2 + ((Y - (gcy - 4.8)) / 3.6) ** 2), 0, 1) ** 0.7
    win = win * (1 - _m(c, 'circle', gcx - 3.2, gcy - 3.0, 3.2))                     # a crescent
    c.over((214, 216, 214), globe * win * 0.7)
    c.over((236, 236, 232), _m(c, 'circle', gcx - 5.4, gcy - 6.2, 0.8) * 0.9)
    c.over((160, 164, 166), globe * np.clip(1 - (((X - (gcx + 6.0)) / 1.6) ** 2 + ((Y - (gcy + 4.0)) / 3.4) ** 2),
                                            0, 1) * 0.35)
    crack = _m(c, 'line', [(gcx + 3.4, gcy - 9.4), (gcx + 4.6, gcy - 6.8), (gcx + 4.2, gcy - 5.0),
                           (gcx + 6.4, gcy - 2.2), (gcx + 7.2, gcy + 0.6)], 0.5)
    c.over((196, 200, 198), crack * globe * 0.75)
    c.over((210, 212, 210), _m(c, 'line', [(gcx + 4.4, gcy - 5.2), (gcx + 7.6, gcy - 6.0)], 0.4) * globe * 0.5)
    # ---- the collar the globe sits in, the lid and its knob (over the glass)
    col_t, col_s = _disc(c, cx, 27.6, 6.8, 1.6, 1.6)
    uc, lc = _cyl(X, cx - 6.8, cx + 6.8)
    _cast_red(c, np.maximum(col_t, col_s), lc, rng, 0.06)
    lid = np.maximum(_m(c, 'ell', 9.2, 3.0, 22.8, 10.4) * (Y < 7.4), _m(c, 'ell', 8.4, 5.8, 23.6, 9.0))
    ul, ll = _cyl(X, 8.4, 23.6)
    _cast_red(c, lid, np.clip(ll + 0.25 * (Y < 6.0), 0, 1), rng, 0.08)
    c.mul(0.72, _m(c, 'ell', 8.4, 6.6, 23.6, 9.0) * (Y > 8.2))
    knob = _m(c, 'circle', cx, 2.4, 1.7)
    uk, lk = _cyl(X, cx - 1.7, cx + 1.7)
    _cast_red(c, knob, np.clip(lk + 0.2, 0, 1), rng, 0.0)
    _dust(c, rng, np.clip(lid * (Y < 6.4) + knob * (Y < 2.0), 0, 1), 0.35)
    _dirt_soft(c, rng, 0.1, 4)
    return hard_alpha(c.result())


NCOL[22716] = 32                      # the gumballs' mixed colours, the red iron and the glass


# =====================================================================================
# 22717 / 22718 the food court chair, standing and fallen (one small 3D model, drawn flat-shaded)
# =====================================================================================
# The chair is modelled in metres (x to its right, y to its front, z up), turned and tipped, projected
# orthographically from a standing eye a little above it, and filled face by face back to front: so the
# standing chair and the fallen one are the same chair.  63 px a metre = 6 units a texel (380 units a metre).

PX_M = 63.0
TEAL = (np.array([34, 60, 62]), np.array([140, 182, 172]))       # the faded plastic: shadow, lit


def _rot_x(P, a):
    ca, sa = math.cos(a), math.sin(a)
    return np.stack([P[..., 0], P[..., 1] * ca - P[..., 2] * sa, P[..., 1] * sa + P[..., 2] * ca], -1)


def _rot_z(P, a):
    ca, sa = math.cos(a), math.sin(a)
    return np.stack([P[..., 0] * ca - P[..., 1] * sa, P[..., 0] * sa + P[..., 1] * ca, P[..., 2]], -1)


class _View(object):
    """World (x right, y away from the viewer's side.. see below, z up) to the canvas: yaw turns the object about
    z, el is the eye's height angle; y_toward is the axis pointing at the viewer after the turn."""

    def __init__(self, yaw, el, ox, oy, s=PX_M):
        self.yaw, self.ce, self.se, self.ox, self.oy, self.s = yaw, math.cos(el), math.sin(el), ox, oy, s

    def cam(self, P):
        Q = _rot_z(np.asarray(P, float), self.yaw)
        x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
        return np.stack([x, y * self.se - z * self.ce, y * self.ce + z * self.se], -1)   # right, down, toward

    def px(self, P):
        q = self.cam(P)
        return np.stack([self.ox + self.s * q[..., 0], self.oy + self.s * q[..., 1]], -1), q[..., 2]

    def light(self, n):
        """Diffuse term and facing (toward the viewer > 0) of world normals n."""
        q = self.cam(n)
        q = q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
        return np.clip(q @ LIGHT, 0, 1), q[..., 2]


def _rrect(x0, y0, x1, y1, r, n=4):
    """Outline of a rounded rectangle (counter-clockwise), r the corner radius."""
    pts = []
    for (cx, cy, a0) in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


def _chair_parts():
    """The chair as faces: (points (N, 3), outward normal (3,), material) and tubes: (a, b, radius, material)."""
    faces, tubes = [], []
    # the seat: a rounded slab, its front edge rolled down (waterfall)
    ol = _rrect(-0.215, -0.2, 0.215, 0.215, 0.06)
    def ztop(y):
        return 0.47 - 0.022 * np.clip((y - 0.15) / 0.065, 0, 1) ** 2
    top = np.stack([ol[:, 0], ol[:, 1], ztop(ol[:, 1])], -1)
    bot = np.stack([ol[:, 0] * 0.97, ol[:, 1] * 0.97, ztop(ol[:, 1]) - 0.028], -1)
    faces.append((top, np.array([0, 0.05, 1.0]), 'seat'))
    faces.append((bot[::-1], np.array([0, 0, -1.0]), 'under'))
    for i in range(len(ol)):
        j = (i + 1) % len(ol)
        q = np.array([top[i], top[j], bot[j], bot[i]])
        e = top[j] - top[i]
        n = np.array([e[1], -e[0], 0.0])
        faces.append((q, n / max(1e-9, np.linalg.norm(n)), 'edge'))
    # the back: a curved shell rising from the seat's rear, leaning back, its top corners rounded, a hand slot
    S, T = 14, 9
    ss = np.linspace(-1, 1, S + 1)
    ts = np.linspace(0, 1, T + 1)

    def back_pt(s, t, off=0.0):
        r = 1.0 - 0.18 * np.clip((t - 0.78) / 0.22, 0, 1) ** 2 * np.abs(s) ** 6
        x = 0.205 * s * r
        y = -0.19 - 0.075 * t + 0.045 * s * s
        z = 0.465 + 0.355 * t - 0.03 * np.abs(s) ** 8 * (t > 0.8)
        n = np.array([-0.09 * s, 1.0, 0.21])
        n = n / np.linalg.norm(n)
        return np.array([x, y, z]) - n * off, n

    for a in range(S):
        for b in range(T):
            P = [back_pt(ss[a], ts[b])[0], back_pt(ss[a + 1], ts[b])[0], back_pt(ss[a + 1], ts[b + 1])[0],
                 back_pt(ss[a], ts[b + 1])[0]]
            n = back_pt(0.5 * (ss[a] + ss[a + 1]), 0.5 * (ts[b] + ts[b + 1]))[1]
            faces.append((np.array(P), n, 'back'))
            Pr = [back_pt(ss[a], ts[b], 0.02)[0], back_pt(ss[a], ts[b + 1], 0.02)[0],
                  back_pt(ss[a + 1], ts[b + 1], 0.02)[0], back_pt(ss[a + 1], ts[b], 0.02)[0]]
            faces.append((np.array(Pr), -n, 'backrear'))
    for a in range(S):                                                     # the top edge
        P0, n0 = back_pt(ss[a], 1.0)
        P1, _ = back_pt(ss[a + 1], 1.0)
        faces.append((np.array([P0, P1, P1 - n0 * 0.02, P0 - n0 * 0.02]), np.array([0, -0.2, 1.0]), 'edge'))
    for s_ in (-1.0, 1.0):                                                 # the side edges
        for b in range(T):
            P0, n0 = back_pt(s_, ts[b])
            P1, _ = back_pt(s_, ts[b + 1])
            faces.append((np.array([P0, P1, P1 - n0 * 0.02, P0 - n0 * 0.02]), np.array([s_, 0.0, 0.0]), 'edge'))
    hole = [back_pt(s_, t_)[0] for (s_, t_) in ((-0.34, 0.77), (0.34, 0.77), (0.38, 0.82), (0.34, 0.87),
                                                (-0.34, 0.87), (-0.38, 0.82))]
    # legs: steel tubes splayed a little, a rail along each side under the seat, plastic feet
    for sx in (-1, 1):
        fa, fb = np.array([0.165 * sx, 0.155, 0.442]), np.array([0.2 * sx, 0.205, 0.0])
        ra, rb = np.array([0.165 * sx, -0.15, 0.442]), np.array([0.2 * sx, -0.205, 0.0])
        tubes.append((fa, fb, 0.0115, 'steel'))
        tubes.append((ra, rb, 0.0115, 'steel'))
        tubes.append((np.array([0.168 * sx, 0.15, 0.425]), np.array([0.168 * sx, -0.145, 0.425]), 0.009, 'steel'))
        tubes.append((fb + np.array([0, 0, 0.022]), fb, 0.014, 'foot'))
        tubes.append((rb + np.array([0, 0, 0.022]), rb, 0.014, 'foot'))
    tubes.append((np.array([-0.168, 0.15, 0.425]), np.array([0.168, 0.15, 0.425]), 0.009, 'steel'))
    return faces, tubes, np.array(hole)


def _draw_chair(c, rng, V, tip=0.0, lift=0.0, gum=False):
    """Draw the chair through view V, tipped back by tip radians about its back feet's line, resting on the
    floor, fitted to the canvas (its lowest point on the bottom row).  Returns the shell's mask, the drawn items
    and the placing function."""
    faces, tubes, hole = _chair_parts()

    def place(P):
        P = np.asarray(P, float)
        if tip:
            P = _rot_x(P - np.array([0, -0.205, 0]), tip) + np.array([0, -0.205, 0])
        return P + np.array([0, 0, lift])

    def placen(n):
        return _rot_x(np.asarray(n, float), tip) if tip else np.asarray(n, float)

    # fit: the lowest point on the canvas's bottom row, the picture centred across
    allp = np.concatenate([place(f[0]) for f in faces] + [place(np.array([t[0], t[1]])) for t in tubes])
    lift = lift - allp[:, 2].min()
    allp[:, 2] -= allp[:, 2].min() - 0.0
    V.ox, V.oy = 0.0, 0.0
    xy0, _ = V.px(allp)
    V.ox = c.w / 2.0 - 0.5 * (xy0[:, 0].min() + xy0[:, 0].max())
    V.oy = c.h - 0.6 - xy0[:, 1].max()
    items = []
    for (P, n, mat) in faces:
        Pw = place(P)
        lam, facing = V.light(placen(n))
        if facing <= 0.02:
            continue
        xy, d = V.px(Pw)
        items.append((d.mean(), 'face', xy, float(lam), mat))
    for (a, b, r, mat) in tubes:
        A, B = place(a), place(b)
        xy, d = V.px(np.array([A, B]))
        items.append((d.mean(), 'tube', xy, r, mat))
    items.sort(key=lambda it: it[0])
    lo, hi = TEAL
    shell = blank_mask(c)
    Y, X = YX(c)
    for (d, kind, xy, val, mat) in items:
        if kind == 'face':
            m = _m(c, 'poly', [tuple(p) for p in xy])
            if mat in ('seat', 'back', 'edge', 'backrear', 'under'):
                k = {'seat': 1.0, 'back': 1.0, 'edge': 0.9, 'backrear': 0.85, 'under': 0.7}[mat]
                v = np.clip((0.2 + 0.88 * val) * k, 0, 1.15)
                c.over(lo + (hi - lo) * v, m)
                shell = np.maximum(shell, m)
        else:
            (x0, y0), (x1, y1) = xy
            wpx = max(1.0, 2 * val * V.s)
            if mat == 'foot':
                c.over((30, 30, 32), _m(c, 'line', [(x0, y0), (x1, y1)], wpx))
                continue
            m = _m(c, 'line', [(x0, y0), (x1, y1)], wpx)
            c.over((112, 114, 116), m)
            dx, dy = x1 - x0, y1 - y0
            L = max(1e-6, math.hypot(dx, dy))
            nx, ny = -dy / L, dx / L
            if nx > 0:
                nx, ny = -nx, -ny
            o = wpx * 0.3
            lit = _m(c, 'line', [(x0 + nx * o, y0 + ny * o), (x1 + nx * o, y1 + ny * o)], max(0.5, wpx * 0.45))
            c.over((176, 178, 178), lit * m * 0.8)
    # the hand slot: see-through
    hxy, _ = V.px(place(hole))
    hm = _m(c, 'poly', [tuple(p) for p in hxy])
    c.a = c.a * (1 - hm * shell)
    # the plastic: sun-faded unevenly, scuffed, dusty on top, a crack in the back
    c.mul(0.93 + 0.12 * nz(c, 10, 2, rng), shell)
    c.mul(0.93 + 0.14 * up(rng.random((c.h, c.w)), c), shell)                        # the moulding's grain
    wash(c, stretch(nz(c, 5, 2, rng), 0.4, 0.9) * 0.22, (176, 182, 172), shell)
    sc = c.mask()
    for _ in range(9):
        x, y = rng.uniform(0, c.w), rng.uniform(0, c.h)
        a, L = rng.uniform(-0.8, 0.8), rng.uniform(1.0, 3.0)
        sc.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], 0.35)
    c.over((176, 186, 180), sc.arr() * shell * 0.45)
    if gum:
        for _ in range(4):
            gx, gy = rng.uniform(0, c.w), rng.uniform(0, c.h)
            c.over((150, 118, 126), _m(c, 'circle', gx, gy, rng.uniform(0.5, 0.8)) * shell * 0.85)
    return shell, items, place


@tex(22717, 'food_court_chair', kind='sprite')
def food_court_chair():
    """A food court chair, 40x60 alpha, seen from a standing eye three-quarters from its front left (xrepeat =
    yrepeat 24: 240 x 360 units; the chair itself 310 high, its seat 2880 z up; the picture's top is the back's
    top seen from above): a one-piece moulded plastic shell gone a
    chalky faded teal, its front edge rolled down, a hand slot through the back (see-through), four splayed steel
    tube legs with side rails and black plastic feet.  Abandoned: sun-faded unevenly, scuffed, dust on the seat, a
    crack down the back's right side, rust spots on the legs.  (The face sprite turns with the player, like
    Duke's own chairs; x-flip alternate ones.)"""
    w, h = 40, 60
    rng = R(717)
    c = Canvas(w, h)
    V = _View(math.radians(-32), math.radians(20), 0, 0)
    shell, items, place = _draw_chair(c, rng, V)
    Y, X = YX(c)
    # a crack down the back's right side, dust on the seat
    cr = c.mask().line([(26.0, 7.0), (26.6, 10.0), (25.8, 12.4), (26.6, 15.0)], 0.5).arr()
    c.over((40, 66, 64), cr * shell * 0.9)
    seat_m = blank_mask(c)
    for (d, kind, xy, val, mat) in items:
        if kind == 'face' and mat == 'seat':
            seat_m = np.maximum(seat_m, _m(c, 'poly', [tuple(p) for p in xy]))
    _dust(c, rng, seat_m, 0.28, (150, 152, 142))
    legs = np.clip(c.a - shell, 0, 1) * (Y > 30)
    c.over((96, 66, 50), legs * stretch(nz(c, 30, 2, rng), 0.7, 0.76) * 0.55)
    _dirt_soft(c, rng, 0.1, 4)
    return hard_alpha(c.result())


@tex(22718, 'food_court_chair_fallen', kind='sprite')
def food_court_chair_fallen():
    """22717's chair tipped over backwards, 64x40 alpha (xrepeat = yrepeat 24: 384 x 240 units, 3840 z high): lying
    on its back's top edge and its back feet, the seat standing on end, the legs sticking out level toward the
    viewer's right, the underside showing: grime and old gum stuck under the seat.  Seen three-quarters from its
    left front."""
    w, h = 64, 40
    rng = R(718)
    c = Canvas(w, h)
    V = _View(math.radians(-42), math.radians(22), 0, 0)
    shell, items, place = _draw_chair(c, rng, V, tip=math.radians(86), gum=True)
    Y, X = YX(c)
    under = blank_mask(c)
    for (d, kind, xy, val, mat) in items:
        if kind == 'face' and mat in ('under', 'backrear'):
            under = np.maximum(under, _m(c, 'poly', [tuple(p) for p in xy]))
    c.over((60, 62, 56), under * stretch(nz(c, 12, 2, rng), 0.45, 0.85) * 0.4)        # grime underneath
    _dirt_soft(c, rng, 0.12, 4)
    return hard_alpha(c.result())


NCOL[22717] = NCOL[22718] = 24        # (16 merged the steel legs into the teal)


# =====================================================================================
# 22719 litter bin
# =====================================================================================

@tex(22719, 'litter_bin', kind='sprite')
def litter_bin():
    """The mall's outdoor litter bin, 32x52 alpha, front view a little from above (xrepeat = yrepeat 26: 208 x 338
    units, the drum about 180 across, 5408 z high): a steel drum painted bronze-brown with rolled bands at its top
    and foot, shallow vertical flutes, a domed lid with a push flap in its front (hanging a little open on the dark
    inside), a dark plinth ring.  Abandoned: the paint scratched to grey primer and rusting along the bands, rust
    run down from the lid's rim, a dent low on the right, a marker tag, a crumpled paper cup stuck in the flap,
    dust on the lid."""
    w, h = 32, 52
    rng = R(719)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, x0, x1 = 16.0, 2.0, 30.0
    u, lam = _cyl(X, x0, x1)
    paint_lo, paint_hi = np.array([26, 22, 18]), np.array([112, 88, 60])
    # ---- the plinth and the drum
    pl = _sweep(c, cx, 48.6, 49.6, 13.0, 2.0)
    up_, lp = _cyl(X, cx - 13.0, cx + 13.0)
    c.over(np.array([30, 28, 26]) + np.array([46, 42, 38]) * lp[..., None], pl)
    drum = _sweep(c, cx, 15.6, 47.0, 14.0, 2.6)
    flutes = 1.0
    v = np.clip(0.16 + 0.92 * lam, 0, 1.1) * flutes
    c.over(paint_lo + (paint_hi - paint_lo) * v[..., None], drum)
    sheen = np.exp(-((u + 0.42) / 0.13) ** 2) + 0.35 * np.exp(-((u - 0.78) / 0.07) ** 2)
    c.over((168, 150, 120), drum * sheen * 0.4)                                     # the semi-gloss paint's sheen
    c.mul(0.93 + 0.12 * nz(c, 12, 2, rng, cy=20), drum)
    for (by, bh) in ((16.4, 2.4),):                                                   # the rolled band
        bm = _sweep(c, cx, by, by + bh, 14.25, 2.6) * (Y > by - 2.0)
        bm = bm * (1 - _sweep(c, cx, by - 4.0, by, 14.25, 2.6) * (Y < by))
        c.over(paint_lo + (paint_hi - paint_lo) * np.clip(0.2 + 0.95 * lam, 0, 1.15)[..., None], bm)
        t = np.clip((X - cx) / 14.25, -1, 1)
        arc = by + 2.6 * np.sqrt(np.clip(1 - t * t, 0, 1))
        c.mul(1.25, bm * np.clip(1 - np.abs(Y - arc - 0.4) * 1.5, 0, 1))
        c.mul(0.7, bm * np.clip(1 - np.abs(Y - arc - bh + 0.3) * 1.5, 0, 1))
        _rust_flecks(c, rng, bm, 0.32, 18)
    # scratches to primer, rust runs from the lid's rim, a dent, a marker tag
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(4, 28), rng.uniform(20, 44)
        a, L = rng.uniform(-0.5, 0.5) + (math.pi / 2 if rng.random() < 0.3 else 0), rng.uniform(1.0, 3.5)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.4)
    c.over((128, 122, 112), sc.arr() * drum * 0.6)
    rust_runs(c, rng, [(6.0, 18.6), (11.5, 19.6), (21.0, 19.4), (26.0, 18.8)], length=12, k=0.5, width=0.7,
              colour=(110, 58, 32), m=drum)
    dent = np.exp(-(((X - 23.5) / 2.6) ** 2 + ((Y - 38.5) / 3.4) ** 2))
    c.mul(1 - 0.3 * dent * (X > 23.5) * drum + 0.18 * dent * (X <= 23.5) * drum)
    plate = _m(c, 'rect', 11.0, 24.0, 21.0, 28.6)                                     # the LITTER plate
    c.over((150, 144, 128), plate)
    c.mul(1.15, _m(c, 'rect', 11.0, 24.0, 21.0, 24.6))
    c.mul(0.7, _m(c, 'rect', 11.0, 28.0, 21.0, 28.6))
    for k_ in range(6):
        c.over((52, 46, 40), _m(c, 'rect', 12.2 + k_ * 1.4, 25.4, 12.2 + k_ * 1.4 + 0.9, 27.2) * 0.85)
    c.over((110, 62, 36), plate * stretch(nz(c, 30, 2, rng), 0.6, 0.75) * 0.6)
    tag = c.mask().line([(7.0, 36.6), (8.2, 34.8), (9.0, 37.0), (10.2, 35.0), (11.0, 37.4), (12.4, 35.6),
                         (13.0, 37.0)], 0.55).arr()
    c.over((36, 34, 44), tag * drum * 0.8)
    # ---- the lid: a shallow dome, its rim, the push flap in front, a paper cup stuck in it
    rim = _sweep(c, cx, 14.4, 15.8, 14.6, 2.7)
    c.over(paint_lo + (paint_hi - paint_lo) * np.clip(0.25 + 0.9 * lam, 0, 1.15)[..., None], rim)
    c.mul(1.3, rim * (Y < 14.6))
    dome = _m(c, 'ell', cx - 14.0, 3.6, cx + 14.0, 25.6) * (Y < 14.8)
    t = np.clip((X - cx) / 14.0, -1, 1)
    yd = np.clip((Y - 3.6) / 11.2, 0, 1)
    crest = np.exp(-((t + 0.35) ** 2 * 6 + (yd - 0.4) ** 2 * 8))
    dl = np.clip(0.95 - 0.35 * t - 0.25 * (1 - yd) + 0.25 * crest, 0, 1.2)
    c.over(paint_lo + (paint_hi - paint_lo) * dl[..., None], dome)
    _dust(c, rng, dome * (Y < 11.0), 0.3, (146, 136, 120))
    _rust_flecks(c, rng, dome, 0.24, 20)
    opening = _m(c, 'poly', [(10.4, 8.6), (21.6, 8.6), (22.4, 14.4), (9.6, 14.4)])
    c.over((20, 17, 15), opening)
    flap = _m(c, 'poly', [(10.6, 9.8), (21.4, 9.8), (22.0, 14.2), (10.0, 14.2)])
    uf, lf = _cyl(X, 10.0, 22.0)
    c.over(paint_lo + (paint_hi - paint_lo) * np.clip(0.1 + 0.6 * lf, 0, 1)[..., None], flap)
    c.mul(1.25, _m(c, 'rect', 10.6, 9.8, 21.4, 10.4))
    c.over((0, 0, 0), _m(c, 'rect', 9.6, 14.2, 22.4, 14.6) * 0.3)
    cup = _m(c, 'poly', [(17.6, 8.4), (20.4, 7.6), (21.4, 9.0), (20.8, 10.6), (17.8, 10.4)])
    c.over((178, 170, 150), cup)
    c.mul(0.78, cup * (X > 19.6))
    c.over((120, 50, 40), _m(c, 'line', [(18.2, 9.2), (20.6, 8.6)], 0.5) * cup * 0.7)
    _dirt_soft(c, rng, 0.12, 4)
    c.mul(1 - 0.3 * np.clip((Y - 38) / 10.0, 0, 1) * drum)                          # grime toward the foot
    _rust_flecks(c, rng, drum * np.clip((Y - 42) / 5.0, 0, 1), 0.3, 16)
    return hard_alpha(c.result())




# =====================================================================================
# 22720 agave in a round concrete planter
# =====================================================================================

def _row_u(m, X):
    """Across each row of a mask: u from -1 at its left edge to 1 at its right (a lathe's silhouette)."""
    on = m > 0.5
    big = 1e9
    xl = np.where(on, X, big).min(axis=1, keepdims=True)
    xr = np.where(on, X, -big).max(axis=1, keepdims=True)
    mid, half = 0.5 * (xl + xr), np.maximum(0.5 * (xr - xl), 0.5)
    return np.clip((X - mid) / half, -1, 1) * on


def _offset(pts, widths, side):
    """One edge of a leaf: its centreline (screen points) offset by side * width / 2."""
    pts = np.asarray(pts, float)
    d = np.gradient(pts, axis=0)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-d[:, 1], d[:, 0]], -1)
    return pts + nrm * (np.asarray(widths)[:, None] * side / 2)


def _poly_pts(a, b):
    return [tuple(p) for p in np.concatenate([np.asarray(a), np.asarray(b)[::-1]])]


@tex(22720, 'planter_agave', kind='sprite')
def planter_agave():
    """A big agave in a round concrete planter, 88x80 alpha, front view a little from above (xrepeat = yrepeat 24:
    528 x 480 units, 7680 z to the leaf tips; the bowl about 340 across and 190 high): a cast concrete bowl with a
    rolled rim tapering to a foot, its dry soil showing inside the rim with cigarette butts in it; the agave's
    rosette of thick fleshy pointed leaves, glaucous blue-green, each folded along its middle (one half lit, one in
    shade) with dark toothed margins and a dark spine at the tip, the inner leaves upright, the outer ones arching
    out; four dead leaves gone brown and papery grey, two hanging over the rim; yellowed tips.  Abandoned: water
    stains run down from the rim, moss at the foot, a chip out of the rim, dust on the leaves."""
    w, h = 88, 96
    rng = R(720)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, k = 44.0, 0.26                                  # k = ry / rx of every ring: the eye's height angle
    el = math.asin(k)
    # ---- the bowl: rim lip, tapering body, foot
    prof = [(66.0, 28.0), (70.0, 28.0), (70.6, 26.6), (80.0, 24.6), (88.0, 22.0), (88.4, 23.0), (90.8, 23.0)]
    bowl = blank_mask(c)
    for (ya, ra), (yb, rb) in zip(prof[:-1], prof[1:]):
        n = max(2, int(abs(yb - ya) * 3))
        for t in np.linspace(0, 1, n):
            yy, rr = ya + (yb - ya) * t, ra + (rb - ra) * t
            bowl = np.maximum(bowl, _m(c, 'ell', cx - rr, yy - k * rr, cx + rr, yy + k * rr))
    u = _row_u(bowl, X)
    nzu = np.sqrt(np.clip(1 - u * u, 0, 1))
    lam = np.clip(-0.62 * u + 0.78 * nzu, 0, 1)
    conc = noise_rgb(c, rng, [(0, (120, 116, 108)), (1, (148, 144, 134))], 10, 3)
    c.over(conc * np.clip(0.28 + 0.82 * lam, 0, 1.1)[..., None], bowl)
    c.mul(1 - 0.1 * _speck(c, rng, 0.1) + 0.07 * _speck(c, rng, 0.05), bowl)          # aggregate
    t = np.clip((X - cx) / 26.6, -1, 1)
    lip_y = 70.6 + k * 26.6 * np.sqrt(np.clip(1 - t * t, 0, 1))
    c.mul(1 - 0.4 * np.clip(1 - np.abs(Y - lip_y - 0.9) * 0.8, 0, 1) * bowl * (np.abs(X - cx) < 26.6))   # under the lip
    t2 = np.clip((X - cx) / 28.0, -1, 1)
    rim_y = 66.0 + k * 28.0 * np.sqrt(np.clip(1 - t2 * t2, 0, 1))
    c.mul(1.15, np.clip(1 - np.abs(Y - rim_y - 0.6) * 1.2, 0, 1) * bowl)                 # the rim's lit edge
    # water stains down from the rim, moss at the foot, a hairline crack
    runs = stretch(nz(c, 22, 3, rng, cy=2), 0.5, 0.85) * np.clip(1.2 - (Y - 72) / 18.0, 0, 1) * (Y > 70)
    tint(c, runs * 0.4, (0.74, 0.72, 0.68), bowl)
    moss = stretch(nz(c, 12, 3, rng), 0.5, 0.8) * np.clip((Y - 84) / 6.0, 0, 1)
    c.over((64, 74, 48), moss * bowl * 0.5)
    crk = c.mask().line([(54.0, 76.0), (55.2, 79.0), (54.6, 81.6), (55.8, 85.0)], 0.5).arr()
    c.over((64, 62, 58), crk * bowl * 0.7)
    # ---- the rim's top and the soil inside it
    rim_top = _m(c, 'ell', cx - 28, 66 - k * 28, cx + 28, 66 + k * 28)
    hole = _m(c, 'ell', cx - 25.0, 65.4 - k * 25.0, cx + 25.0, 65.4 + k * 25.0)
    c.over(conc * np.clip(1.0 - 0.18 * t2 - 0.1 * (Y - 58) / 16.0, 0, 1.1)[..., None], rim_top)
    soil = noise_rgb(c, rng, [(0, (40, 32, 26)), (1, (64, 52, 40))], 20, 3)
    c.over(soil, hole)
    c.mul(0.55 + 0.45 * np.clip((Y - (65.4 - k * 25.0)) / 4.0, 0, 1), hole)             # the rim's shadow on it
    for (bx, by, a) in ((26.0, 66.4, 0.3), (54.0, 68.0, -0.4), (62.0, 65.6, 0.1), (35.0, 68.6, 0.9)):
        p0, p1 = (bx, by), (bx + 2.2 * math.cos(a), by + 1.1 * math.sin(a))
        c.over((186, 178, 156), _m(c, 'line', [p0, p1], 0.9) * hole)
        c.over((164, 108, 60), _m(c, 'circle', p0[0], p0[1], 0.5) * hole)
    chip = _m(c, 'poly', [(58.0, 70.4), (63.0, 68.6), (65.0, 71.0), (62.6, 74.0), (59.0, 73.4)])
    c.over((100, 96, 88), chip * bowl)
    c.mul(0.8 + 0.3 * _speck(c, rng, 0.3), chip * bowl)
    # ---- the agave: fleshy leaves from the rosette's heart, drawn back to front
    base = np.array([cx, 64.6])
    ce, se = math.cos(el), math.sin(el)
    leaves = []
    n = 17
    for i in range(n):
        phi = 2 * math.pi * (i + 0.5) / n + rng.uniform(-0.1, 0.1)
        inner = i % 3 == 1
        beta = math.radians(rng.uniform(66, 82) if inner else rng.uniform(36, 58))
        L = rng.uniform(42, 52) if inner else rng.uniform(46, 56)
        bend = math.radians(rng.uniform(8, 18) if inner else rng.uniform(22, 40))
        leaves.append((phi, beta, L, bend, rng.uniform(7.4, 9.2), 'live'))
    for phi in (math.radians(75), math.radians(100), math.radians(40), math.radians(140)):   # low ones at the front
        leaves.append((phi + rng.uniform(-0.1, 0.1), math.radians(rng.uniform(16, 24)), rng.uniform(26, 32),
                       math.radians(rng.uniform(20, 32)), rng.uniform(7.6, 8.8), 'live'))
    for (phi, droop) in ((math.radians(62), 1), (math.radians(122), 1), (math.radians(205), 0), (math.radians(338), 0)):
        leaves.append((phi, math.radians(26), rng.uniform(30, 36), math.radians(100 if droop else 58), 8.4, 'dead'))
    drawn = []
    for (phi, beta, L, bend, w0, kind) in leaves:
        N = 20
        p = np.zeros(3)
        pts, ws, ds = [], [], []
        for j in range(N + 1):
            tt = j / N
            b = beta - bend * tt ** 1.4
            d = np.array([math.cos(b) * math.cos(phi), math.cos(b) * math.sin(phi), math.sin(b)])
            if j:
                p = p + d * (L / N)
            pts.append((base[0] + p[0], base[1] + p[1] * se - p[2] * ce))
            ws.append(w0 * (1 - tt) ** 0.85 * (0.7 + 0.3 * min(1.0, tt * 5)) + 0.3)
            ds.append(p[1] * ce + p[2] * se)
        pts = np.array(pts)
        pts[:, 0] = np.clip(pts[:, 0], 1.0, w - 1.0)
        pts[:, 1] = np.clip(pts[:, 1], 1.0, h - 1.0)
        bm = beta - bend * 0.5
        nrm_up = np.array([-math.sin(bm) * math.cos(phi), -math.sin(bm) * math.sin(phi), math.cos(bm)])
        cam = np.array([nrm_up[0], nrm_up[1] * se - nrm_up[2] * ce, nrm_up[1] * ce + nrm_up[2] * se])
        drawn.append((float(np.mean(ds)), pts, np.array(ws), float(np.clip(cam @ LIGHT, 0, 1)), kind,
                      cam[2] < 0, math.cos(phi)))
    drawn.sort(key=lambda d_: d_[0])
    live_lo, live_hi = np.array([34, 50, 48]), np.array([150, 174, 156])
    dead_lo, dead_hi = np.array([52, 42, 32]), np.array([158, 134, 96])
    leafm = blank_mask(c)
    for (dep, pts, ws, lam_l, kind, under, side) in drawn:
        e1, e2 = _offset(pts, ws, 1), _offset(pts, ws, -1)
        m = _m(c, 'poly', _poly_pts(e1, e2))
        # the half facing the light (the leaf's left half as it points) is lit, the other in shade
        h1 = _m(c, 'poly', _poly_pts(e1, pts))
        lit_half = h1 if side < 0.2 else np.clip(m - h1, 0, 1)
        lo, hi = (live_lo, live_hi) if kind == 'live' else (dead_lo, dead_hi)
        v = (0.3 + 0.7 * lam_l) * (0.75 if under else 1.0)
        Lp = float(np.sum(np.hypot(*np.diff(pts, axis=0).T)))
        dist = np.sqrt((X - pts[0][0]) ** 2 + (Y - pts[0][1]) ** 2) / max(1.0, Lp)
        g = np.clip(0.55 + 0.6 * dist, 0, 1.1)                                           # darker at the heart
        c.over(lo + (hi - lo) * np.clip(v * g * 0.62, 0, 1.1)[..., None], m)
        c.over(lo + (hi - lo) * np.clip(v * g * 1.05, 0, 1.15)[..., None], lit_half)
        c.over((0, 0, 0), edge_of(m, c, 0.45) * 0.3)                                     # the dark margin
        if kind == 'live':
            c.mul(0.94 + 0.1 * nz(c, 20, 2, rng, cy=20), m)
            if rng.random() < 0.45:
                c.over((150, 140, 92), np.clip((dist - 0.7) / 0.3, 0, 1) * m * 0.6)       # a yellowed tip
            c.over((66, 44, 32), _m(c, 'line', [tuple(pts[-3]), tuple(pts[-1])], 0.8))    # the terminal spine
            for j in range(3, len(pts) - 4, 2):                                          # teeth on the margin
                for e in (e1, e2):
                    c.over((58, 46, 36), _m(c, 'circle', e[j][0], e[j][1], 0.33) * 0.8)
        else:
            c.mul(0.82 + 0.34 * nz(c, 30, 2, rng, cy=6), m)
            c.over((112, 106, 94), stretch(nz(c, 18, 2, rng), 0.55, 0.8) * m * 0.55)     # gone grey and papery
            c.over((48, 38, 28), _m(c, 'line', [tuple(q) for q in pts[3:-2]], 0.5) * m * 0.5)
        leafm = np.maximum(leafm, m)
    _dust(c, rng, leafm * np.clip((60 - Y) / 30.0, 0, 1), 0.18, (150, 152, 140))
    _dirt_soft(c, rng, 0.1, 5)
    return hard_alpha(c.result())[16:]                  # (drawn 96 high: the top 16 rows stay empty)


NCOL[22720] = 32                      # the leaves' blue-greens, the dead browns, the concrete and the soil


# =====================================================================================
# 22721-22723 the bench as two sector blocks: a seat block and a backrest block behind it
# =====================================================================================
# Seat block about 640 x 176, its top 2560 z over the floor (22721 on top, 22722 on its faces); backrest block
# 640 x 48 behind it, its top 5120 z (22723 on its faces, anchored at the top: the slats over the seat, the shadow
# and the legs under it).  Weathered wooden slats on black cast-iron ends, like the voxel bench (22807) was.

WOOD = (np.array([52, 44, 36]), np.array([150, 128, 102]))       # weathered wood: shadow, lit


def _wood(c, rng, m, lit=1.0, cy=None):
    """Weathered wood over the mask: grey-brown, the old brown stain left in the grain, grain streaks along x."""
    lo, hi = WOOD
    gr = nz(c, 2, 4, rng, cy=cy or max(4, c.h // 2))
    rgb = lo + (hi - lo) * np.clip((0.55 + 0.45 * gr) * lit, 0, 1.1)[..., None]
    c.over(rgb, m)
    streak = stretch(nz(c, 1, 3, rng, cy=max(8, c.h)), 0.45, 0.8)
    c.mul(1 - 0.18 * streak, m)
    tint(c, stretch(nz(c, 3, 3, rng), 0.5, 0.85) * 0.35, (1.06, 0.92, 0.78), m)      # the stain's remains
    wash(c, stretch(nz(c, 4, 3, rng), 0.45, 0.8) * 0.25, (138, 134, 126), m)         # silvered by weather


@tex(22721, 'bench_slats')
def bench_slats():
    """The block bench's seat top, 32x32 seamless (a floor texture; at the 8-unit smoosh 256 units a repeat, four
    slats of about 52 units with 12-unit gaps, along x: SWAPXY for a bench along y): weathered wooden slats gone
    silver-grey with the old brown stain in the grain, dark gaps between them, splits along the grain, a few
    screw heads gone to rust, bird droppings."""
    w = h = 32
    rng = R(721)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.over((30, 26, 24), c.mask().rect(0, 0, w, h).arr())
    for k in range(4):
        y0 = k * 8.0
        sm = c.mask().rect(0, y0, w, y0 + 6.4).arr()
        _wood(c, rng, sm, lit=rng.uniform(0.9, 1.05), cy=16)
        c.mul(1.15, c.mask().rect(0, y0, w, y0 + 0.8).arr())
        c.mul(0.78, c.mask().rect(0, y0 + 5.6, w, y0 + 6.4).arr())
        sx = rng.uniform(0, w)
        split = c.mask().line([(sx, y0 + 2.6), (sx + 9, y0 + 3.0), (sx + 14, y0 + 2.7)], 0.45).arr()
        split = np.maximum(split, shift_mask(split, -w * c.ss, 0))
        c.over((40, 34, 30), split * 0.8)
        for xs in (5.0, 21.0):
            circ(c, (94, 60, 40), xs + k * 0.6, y0 + 3.2, 0.6)
    for (dx, dy) in ((10.4, 11.6), (24.0, 26.2)):
        c.over((176, 172, 160), _m(c, 'circle', dx, dy, 0.9) * 0.8)
        c.over((150, 146, 136), _m(c, 'circle', dx + 0.9, dy + 0.4, 0.5) * 0.7)
    return c.result()


def _iron_leg(c, rng, x0, x1, y0, y1, k=1.0):
    """A cast-iron bench end seen from the front: a dark upright, lit down its left edge, a flared foot."""
    m = np.maximum(c.mask().rect(x0, y0, x1, y1).arr(),
                   c.mask().poly([(x0 - 0.8, y1), (x1 + 0.8, y1), (x1, y1 - 3.0), (x0, y1 - 3.0)]).arr())
    c.over(np.array([34, 33, 34]) * k, m)
    c.mul(1.6, m * c.mask().rect(x0, y0, x0 + 0.9, y1).arr())
    c.mul(0.7, m * c.mask().rect(x1 - 0.8, y0, x1, y1).arr())
    c.over((92, 58, 40), m * stretch(nz(c, 20, 2, rng), 0.62, 0.72) * 0.6)
    return m


def _under(c, rng, y0, y1):
    """The shadow under a bench's seat, from y0 down to the floor at y1: near black under the slats, the floor
    under the bench showing in shade below that, a dark ground band at the very bottom (R7)."""
    t = np.clip((YX(c)[0] - y0) / max(1e-6, y1 - y0), 0, 1)
    c.over(ramp(t, [(0, (22, 20, 18)), (0.3, (42, 39, 35)), (1, (76, 72, 64))]), c.mask().rect(0, y0, c.w, y1).arr())
    c.mul(0.9 + 0.16 * nz(c, 6, 2, rng, cy=3), c.mask().rect(0, y0, c.w, y1).arr())
    c.mul(0.86 + 0.28 * up(rng.random((c.h, c.w)), c), c.mask().rect(0, y0, c.w, y1).arr())   # grit on the floor
    c.mul(0.7, c.mask().rect(0, y1 - 1.5, c.w, y1).arr())


@tex(22722, 'bench_seat_face', kind='sign')
def bench_seat_face():
    """The block bench seat's faces, 64x32 (mapped once over 640 x 160 units, the block's height 2560 z): the front
    slat's rounded edge along the top, its gap, then the shadow under the seat with the two black cast-iron ends
    standing in it at either side (the far ends dimmer, deeper in), a dark ground band at the foot.  On the
    176-deep end faces it shows its left quarter: one iron end in the shadow."""
    w, h = 64, 32
    rng = R(722)
    c = Canvas(w, h)
    _under(c, rng, 6.4, h)
    for x0 in (9.0, 51.0):
        _iron_leg(c, rng, x0, x0 + 3.0, 7.0, h - 1.0, 0.55)
    for x0 in (1.5, 57.5):
        _iron_leg(c, rng, x0, x0 + 5.0, 6.0, h, 1.0)
    sl = c.mask().rect(0, 0, w, 5.6).arr()
    _wood(c, rng, sl, 1.0, cy=6)
    c.mul(1.25, c.mask().rect(0, 0, w, 1.0).arr())
    c.mul(0.7, c.mask().rect(0, 4.6, w, 5.6).arr())
    c.over((20, 18, 16), c.mask().rect(0, 5.6, w, 6.4).arr())
    for xs in (4.0, 60.0):
        circ(c, (90, 58, 40), xs, 2.8, 0.7)
    return c.result()


@tex(22723, 'bench_back_face', kind='sign')
def bench_back_face():
    """The block bench backrest's faces, 64x32 (mapped once over 1024 x 352 units, 5632 z, anchored at the block's
    top): three weathered slats with dark gaps on the black cast-iron uprights at either end (the upper half: what
    shows over the seat), then the seat's rear slat edge and the shadow under it with the legs to the floor (the
    lower half: the rear face, seen from behind the bench).  Drawn 64x64 and halved in height (round 6: at 64 rows
    over 352 units it came out 5.5 units a texel, finer than the ROM's walls beside it)."""
    w, h = 64, 64
    rng = R(723)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.over((22, 20, 18), c.mask().rect(0, 0, w, 32).arr())                            # the gaps: dark
    for k, (y0, y1) in enumerate(((3.0, 10.0), (12.0, 19.0), (21.0, 28.0))):
        sm = c.mask().rect(0, y0, w, y1).arr()
        _wood(c, rng, sm, rng.uniform(0.92, 1.05), cy=8)
        c.mul(1.22, c.mask().rect(0, y0, w, y0 + 0.9).arr())
        c.mul(0.72, c.mask().rect(0, y1 - 0.9, w, y1).arr())
    c.over((176, 172, 160), _m(c, 'line', [(30.0, 3.4), (30.6, 6.0), (30.2, 8.0)], 0.9) * 0.6)   # a dropping's run
    _under(c, rng, 38.4, h)
    sl = c.mask().rect(0, 32.0, w, 37.6).arr()
    _wood(c, rng, sl, 0.85, cy=6)
    c.mul(1.2, c.mask().rect(0, 32.0, w, 32.9).arr())
    c.over((18, 16, 14), c.mask().rect(0, 37.6, w, 38.4).arr())
    for x0 in (1.5, 57.5):
        _iron_leg(c, rng, x0, x0 + 5.0, 0.0, h, 1.0)
        c.over((40, 38, 38), _m(c, 'circle', x0 + 2.5, 1.6, 2.4) * (Y < 3.0))         # the end's rounded top
        for y in (6.5, 15.5, 24.5):
            circ(c, (88, 58, 40), x0 + 2.5, y, 0.7)
    rust_runs(c, rng, [(4.0, 8.0), (60.0, 17.0)], length=8, k=0.35, width=0.6, colour=(100, 60, 38))
    r = c.result().astype(float)
    return np.clip(np.round((r[0::2] + r[1::2]) / 2), 0, 255).astype(np.uint8)


# =====================================================================================
# 22724 the round table top (the 3D table option), 22725 the chair's plastic (the block chair option)
# =====================================================================================

@tex(22724, 'table_top_round', kind='sprite')
def table_top_round():
    """A food court table's round top seen from above, 64x64 alpha, for a floor sprite (xrepeat = yrepeat 19: 304
    across) on a pedestal block, with a dark copy under it if wanted (flat_pair): cream laminate with a fine fleck
    pattern, an aluminium edge band lit on its upper left; coffee rings, a dried soda spill, sticky dark smears, a
    cigarette burn, scratches, dust thickest where nobody wiped."""
    w = h = 64
    rng = R(724)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx = cy = 32.0
    disc = _m(c, 'circle', cx, cy, 31.6)
    top = _m(c, 'circle', cx, cy, 29.8)
    rr = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
    ang = np.arctan2(Y - cy, X - cx)
    lit = np.cos(ang - math.radians(225))
    c.over(_grey(np.clip(112 + 56 * lit, 52, 180)), disc)                              # the edge band
    c.mul(0.7, np.clip(disc - _m(c, 'circle', cx, cy, 30.8), 0, 1))
    c.mul(0.6, np.clip(_m(c, 'circle', cx, cy, 30.4) - top, 0, 1))                    # its groove
    c.over(noise_rgb(c, rng, [(0, (164, 156, 138)), (1, (182, 174, 156))], 6, 3), top)
    fl = rng.random((h, w))
    c.mul(1 - 0.12 * up((fl < 0.08).astype(float), c) + 0.06 * up((fl > 0.95).astype(float), c), top)
    c.mul(1 - 0.28 * stretch(nz(c, 4, 3, rng), 0.4, 0.9), top)                        # grime in patches
    for _ in range(60):                                                                 # the laminate's flecks
        fx, fy = rng.uniform(4, 60), rng.uniform(4, 60)
        c.over((104, 96, 84), _m(c, 'circle', fx, fy, rng.uniform(0.35, 0.6)) * top * 0.7)
    for (rx_, ry_, r_, k_) in ((22.0, 40.0, 4.2, 0.6), (25.0, 43.0, 4.0, 0.4), (44.0, 20.0, 3.8, 0.5)):  # coffee rings
        ring = np.clip(1 - np.abs(np.sqrt((X - rx_) ** 2 + (Y - ry_) ** 2) - r_) * 2.2, 0, 1)
        c.over((96, 66, 42), ring * top * min(1.0, k_ * 1.5) * (0.6 + 0.4 * nz(c, 16, 2, rng)))
    spill = stretch(nz(c, 5, 3, rng), 0.66, 0.72) * np.exp(-(((X - 40) / 12.0) ** 2 + ((Y - 42) / 9.0) ** 2))
    c.over((112, 78, 50), spill * top * 0.7)
    c.over((90, 64, 44), np.clip(edge_of(spill, c, 0.6) * 1.5, 0, 1) * top * 0.4)
    for _ in range(3):                                                                  # sticky smears
        sx, sy = rng.uniform(14, 50), rng.uniform(14, 50)
        smear = _m(c, 'line', [(sx, sy), (sx + rng.uniform(-6, 6), sy + rng.uniform(-3, 3))], 1.4)
        c.over((84, 76, 66), smear * top * 0.35)
    c.over((62, 44, 32), _m(c, 'circle', 16.0, 22.0, 1.0) * 0.9)                       # a cigarette burn
    c.over((120, 92, 66), np.clip(_m(c, 'circle', 16.0, 22.0, 2.0) - _m(c, 'circle', 16.0, 22.0, 1.0), 0, 1) * 0.5)
    sc = c.mask()
    for _ in range(16):
        sx, sy = rng.uniform(6, 58), rng.uniform(6, 58)
        a, L = rng.uniform(0, math.pi), rng.uniform(2, 7)
        sc.line([(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))], 0.35)
    c.over((128, 122, 108), sc.arr() * top * 0.5)
    dust = np.clip((rr - 18) / 12.0, 0, 1) * (0.6 + 0.4 * nz(c, 8, 2, rng))
    c.over((150, 146, 136), dust * top * 0.35)
    return hard_alpha(c.result())


@tex(22725, 'chair_plastic')
def chair_plastic():
    """The food court chair's moulded plastic for the block chair option, 32x32 seamless: the same faded chalky
    teal as 22717, sun-bleached unevenly, fine scuffs and dark scratches, grime in patches."""
    w = h = 32
    rng = R(725)
    c = Canvas(w, h)
    lo, hi = TEAL
    c.over(lo + (hi - lo) * np.clip(0.62 + 0.25 * nz(c, 3, 3, rng), 0, 1)[..., None], c.mask().rect(0, 0, w, h).arr())
    wash(c, stretch(nz(c, 2, 3, rng), 0.45, 0.9) * 0.25, (176, 182, 172))
    sc = c.mask()
    for _ in range(14):
        sx, sy = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(0, math.pi), rng.uniform(1.5, 4.5)
        pts = [(sx, sy), (sx + L * math.cos(a), sy + L * math.sin(a))]
        for dx in (-w, 0, w):
            for dy in (-h, 0, h):
                sc.line([(p[0] + dx, p[1] + dy) for p in pts], 0.35)
    c.over((176, 186, 180), sc.arr() * 0.4)
    c.mul(1 - 0.18 * stretch(nz(c, 4, 3, rng), 0.55, 0.85))
    return c.result()
