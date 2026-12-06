# Vehicle liveries for the sector-built cars of the overhaul (round 1, repainted in round 3), tiles 22500-22626.
# Each car is a body block (floor to beltline) with a cabin on top (mapkit.recipes.car3d); these are the flat
# faces of that block as the player sees them: the two sides (lettering reads right on both), the front and the
# tail in two halves each (the body's ends have a vertex in the middle), and the top (hood, trunk and roof).
# Drawn procedurally, no ROM pixels; they go through the overhaul grade like every texture.
#
# Layout of one livery, base B:  B+0 right side (tail at the left), B+1 left side (nose at the left),
#   B+2 / B+3 front, viewer's left / right half, B+4 / B+5 tail, viewer's left / right half, B+6 top,
#   B+7 windscreen and rear window, B+8 side window (round 5; none on the burned shell).
# Side 256x64 = a 2048-long body, floor to beltline (7680 z = 480 units); front and tail halves 64x64 = 432 units.
import math

import numpy as np

from make_textures import tex, R, _dirt, NCOL
from texlib import *  # noqa: F401,F403
from tex_shops import blur

SW, SH = 256, 64                         # side image
# wheel arches: wheels at 384 from the tail and 416 from the nose of a 2048 car, radius 159 units
ARCH_X = (48.0, 204.0)
ARCH_Y, ARCH_RX, ARCH_RY = 42.8, 21.5, 23.0

LIV = {
    'red': dict(paint=(130, 58, 52), trim='chrome', seed=22500, plate='3RD 557', lay=0),
    'blue': dict(paint=(56, 78, 120), trim='black', seed=22510, plate='DKN 064', lay=1),
    'white': dict(paint=(186, 182, 170), trim='black', seed=22520, plate='LA 2391', lay=2),
    'police': dict(paint=(30, 30, 34), door=(200, 198, 190), trim='black', seed=22530, plate='E 4471',
                   text='POLICE', lay=1),
    'mallcop': dict(paint=(188, 186, 178), band=(46, 68, 120), trim='black', seed=22540, plate='MALL 07',
                    text='MALL SECURITY', lay=0),
    'burned': dict(paint=(40, 36, 34), burned=True, trim='rust', seed=22550, plate=None, lay=2),
    'silver': dict(paint=(156, 158, 162), brushed=True, trim='dark', seed=22560, plate='OUTATIME', lay=2),
    'roadster': dict(paint=(136, 50, 46), trim='chrome', seed=22570, plate='NRVOUS', lay=0),
    'pickup': dict(paint=(84, 102, 96), paint2=(166, 156, 132), rust=0.55, trim='chrome', seed=22580,
                   plate='HCK 112', lay=0),
    'olive': dict(paint=(92, 98, 66), trim='black', seed=22610, plate='GRN 1984', rust=0.45, lay=1),
    'cream': dict(paint=(190, 176, 140), trim='chrome', seed=22620, plate='BGE 302', rust=0.4, lay=2),
    # round 5 (EXT-5): the crushed car's own livery (it wore the ROM's orange crumpled side): a red the sun has
    # bleached to a chalky rose, the side caved in and scraped
    'faded': dict(paint=(150, 108, 100), trim='chrome', seed=22680, plate='KRN 518', rust=0.6, lay=1,
                  crushed=True),
}
BASE = {k: 22500 + 10 * i for i, k in enumerate(list(LIV)[:9])}
BASE.update(olive=22610, cream=22620, faded=22680)
TRIM = {'chrome': ((128, 128, 132), (186, 186, 190)), 'black': ((30, 30, 34), (58, 58, 62)),
        'rust': ((84, 48, 28), (116, 70, 40)), 'dark': ((46, 48, 52), (86, 88, 94))}


# ------------------------------------------------------------------------------ paint and wear (round 3)

def _paint(L, w, h, rng, two_tone_row=None, key='paint', dull=False):
    """Smooth, sun-faded body paint: the colour with only a very soft large-scale variation, a soft highlight
    band along the shoulder, the body darkening toward the sill, chalky oxidation on the upper surfaces.
    dull (round 3b, the liveries): the colour further greyed by _dull."""
    p = col(L[key])
    yy = np.arange(h)[:, None] / max(1, h - 1) * np.ones((1, w))
    rgb = p * (0.95 + 0.07 * fbm(w, h, 2, 2, rng))[..., None]
    if L.get('brushed'):
        rgb *= (0.95 + 0.07 * fbm(w, h, 1, 2, rng, cy=max(2, h // 4)))[..., None]
    if two_tone_row is not None and L.get('paint2'):
        top = (np.arange(h) < two_tone_row)[:, None]
        rgb = np.where(top[..., None], col(L['paint2']) * (0.95 + 0.07 * fbm(w, h, 2, 2, rng))[..., None], rgb)
    shade = 1.0 + 0.2 * np.exp(-((yy - 0.07) / 0.07) ** 2) - 0.34 * np.clip((yy - 0.42) / 0.58, 0, 1) ** 1.2
    rgb = rgb * shade[..., None]
    chalk = (0.18 + 0.2 * fbm(w, h, 3, 3, rng)) * np.clip(1.15 - yy * 1.5, 0, 1)
    rgb = mix(rgb, col((176, 172, 164)), chalk)
    return _dull(rgb) if dull else rgb


def _burned(w, h, rng):
    """A burned-out shell: charred metal, rust blooms with crisp flaking rims, ash streaks, a blue heat tint,
    pitting and a few sharp-edged blisters of the old paint (round 2: finer and crisper, so it holds up close)."""
    def F(cells, octaves):                      # square features on any tile shape
        return fbm(w, h, cells, octaves, rng, cy=max(1, int(round(cells * h / w))))
    base = ramp(F(9, 4), [(0, (24, 22, 22)), (0.6, (48, 44, 42)), (1, (70, 64, 58))])
    rust_n = F(13, 4)
    rust = stretch(rust_n, 0.52, 0.57)
    base = mix(base, ramp(F(26, 2), [(0, (90, 46, 26)), (1, (146, 82, 44))]), rust * 0.9)
    rim = np.clip(1 - np.abs(rust_n - 0.545) * 36, 0, 1)
    base = mix(base, col((152, 98, 62)), rim * 0.45)
    heat = stretch(F(6, 3), 0.62, 0.7)
    base = mix(base, col((66, 70, 92)), heat * 0.3)
    ash = stretch(F(18, 3), 0.7, 0.75)
    base = mix(base, col((122, 118, 112)), ash * 0.55)
    paint = stretch(F(20, 3), 0.79, 0.82)
    base = mix(base, col((112, 42, 34)), paint * 0.8)
    pits = (rng.random(base.shape[:2]) > 0.93).astype(float)
    return base * (1 - 0.35 * pits)[..., None]


def _rust_spots(c, rng, region, n, rmin=0.6, rmax=1.8):
    """Rust spots inside region (an (H, W) mask): small blisters with a dark core and a stain bleeding down."""
    ys, xs = np.nonzero(region > 0.5)
    if not len(xs):
        return
    m = c.mask()
    for _ in range(n):
        i = rng.integers(0, len(xs))
        x, y = xs[i] / c.ss, ys[i] / c.ss
        r = rng.uniform(rmin, rmax)
        m.ellipse(x - r, y - r * 0.8, x + r, y + r * 0.8)
    mk = m.arr()
    run = blur(np.maximum(mk, shift_mask(mk, 0, 2 * c.ss) * 0.6), 3)
    c.over((92, 62, 44), run * 0.35)
    c.over((98, 56, 34), mk * 0.85)
    c.over((58, 34, 22), shift_mask(mk, 0, c.ss) * mk * 0.5)


def _wear(c, rng, w, h, amount=1.0, rust=0.3, burned=False):
    """A few fine scratches, dirt gathering low (the bottom third), rust at the sills."""
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    for _ in range(int(4 * amount)):
        x0, y0 = rng.uniform(0, w), rng.uniform(4, h * 0.6)
        ln = rng.uniform(6, 24)
        a = rng.uniform(-0.2, 0.2)
        c.over((190, 186, 176), c.mask().line([(x0, y0), (x0 + ln * math.cos(a), y0 + ln * math.sin(a))], 0.4).arr() * 0.25)
    low = np.clip((Y - h * 0.55) / (h * 0.4), 0, 1)
    d = stretch(fbm(c.W, c.H, 6, 3, rng, cy=max(1, int(6 * h / w))), 0.3, 0.8)
    c.over((104, 94, 80), low * (0.35 + 0.5 * d) * 0.6 * amount)
    if rust:
        sill = (Y > h * 0.72).astype(float) * (Y < h * 0.92)
        _rust_spots(c, rng, sill, int(10 * rust * amount))
    if burned:
        _dirt(c, rng, 0.55, 0.85, 0.32 * amount, 5)


def _bevel_h(c, y, x0, x1, light=(1.18,), dark=0.62):
    """A soft horizontal crease: a light row over a dark row (no black line)."""
    c.mul(light[0], c.mask().rect(x0, y - 1, x1, y).arr())
    c.mul(dark, c.mask().rect(x0, y, x1, y + 1).arr())


def _bevel_v(c, x, y0, y1, dark=0.72):
    """A door seam: a thin shadow line with a faint lit edge beside it (no black line)."""
    c.mul(dark, c.mask().rect(x, y0, x + 0.7, y1).arr())
    c.mul(1.08, c.mask().rect(x + 0.7, y0, x + 1.4, y1).arr())


def _plate(c, x0, y0, x1, y1, text, rng):
    from tex_remake import vtext, fit_sw
    if text is None:
        c.over((30, 28, 26), c.mask().rect(x0, y0, x1, y1).arr())
        return
    pm = c.mask().rect(x0, y0, x1, y1).arr()
    c.over((44, 44, 46), c.mask().rect(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5).arr())
    c.over((178, 170, 138), pm)                                    # yellowed, grimy plate
    c.mul(0.78 + 0.22 * fbm(c.W, c.H, 6, 2, rng), pm)
    sw = min(1.0, fit_sw(text, x1 - x0 - 3, 1.3))
    sh = (y1 - y0) * 0.62 / 6.0
    c.over((52, 56, 90), vtext(c, text, (x0 + x1) / 2, y0 + (y1 - y0 - 6 * sh) / 2, sw, sh, 0.85, spacing=1.3) * pm * 0.85)
    c.mul(0.85, c.mask().rect(x0, y1 - 1.2, x1, y1).arr())                  # grime along its lower edge


def _shadow_band(c, w, h, rows=4):
    t = np.clip((np.arange(c.H) / c.ss - (h - rows)) / rows, 0, 1)[:, None] * np.ones((1, c.W))
    c.mul(1 - 0.55 * t)


def _arches(c, rng, xs, burned=False, rust_k=0.3, seed=0):
    """The wheel openings: a soft dark recess (a half-ellipse above the wheel centre, straight down to the floor
    below it), darkest up in the well; no ring, no wheel.  Rust along the lip, mud thrown up behind.  Round 3b: the
    lip's rust bubbles up through the paint in a ragged band round the opening (the opening itself unchanged)."""
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    rx, ry = ARCH_RX + 1.5, ARCH_RY + 1.5
    for ax in xs:
        hole = np.maximum(c.mask().ellipse(ax - rx, ARCH_Y - ry, ax + rx, ARCH_Y + ry).arr(),
                          c.mask().rect(ax - rx, ARCH_Y, ax + rx, SH + 1).arr())
        soft = blur(hole, 3)
        well = ramp(np.clip((Y - (ARCH_Y - ry)) / (SH - (ARCH_Y - ry)), 0, 1),
                    [(0, (9, 9, 9)), (0.6, (14, 13, 13)), (1, (20, 19, 18))])
        c.over(well, soft)
        lip = np.clip(blur(hole, 6) - hole, 0, 1) * (Y < ARCH_Y + 4)
        lipk = lip * stretch(fbm(c.W, c.H, 30, 2, rng), 0.45, 0.75)
        if not burned:
            _rust_spots(c, rng, (lipk > 0.25).astype(float), 7, 0.5, 1.4)
            c.mul(1 - 0.25 * lipk)
        if not burned:                                    # round 3b: rust bubbling through the paint round the lip
            ar = R(int(ax * 7) + 5 + seed)
            band = np.clip(blur(hole, 16) * 2.2 - hole * 3, 0, 1)
            f = fbm(c.W, c.H, 40, 3, ar, cy=10) + 0.25 * band
            lo = 0.8 - 0.16 * rust_k
            patch = stretch(f, lo, lo + 0.06) * band * (1 - hole)
            bub = np.clip(blur(patch, 5) - patch, 0, 1) * (ar.random((c.H, c.W)) < 0.35) * (1 - hole)
            c.over((150, 128, 110), blur(bub.astype(float), 1) * 0.35)
            c.over((128, 84, 44), patch * 0.9)
            c.over((74, 44, 28), patch * (fbm(c.W, c.H, 60, 2, ar) > 0.5) * 0.75)
            c.over((104, 66, 44), blur(shift_mask(patch, 0, 2 * c.ss), 4) * (1 - patch) * (1 - hole) * 0.3)
        mud = c.mask()
        for k in range(5):
            mx = ax + rng.choice((-1, 1)) * rng.uniform(rx + 1, rx + 14)
            my = rng.uniform(44, 60)
            mud.ellipse(mx - 2.5, my - 0.9, mx + 2.5, my + 1.2)
        c.over((92, 82, 68), blur(mud.arr(), 3) * 0.45)


def _dull(rgb, k=0.24, to=(132, 128, 122)):
    """Round 3b: paint that has stood out for years: a share of its colour gone grey, a grey film over it (on top
    of _paint's chalk), so no livery reads as fresh, even, toy-like enamel."""
    Yl = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
    return (rgb * (1 - k) + Yl * k) * 0.93 + col(to) * 0.07


def _trim_gap(L, w, left):
    """Where a car's body strip has come away (sides only): (x0, x1) of the missing length and the length of the
    loose piece after it, from their own random stream so nothing else on the side moves."""
    r = R(L['seed'] + 40 + (1 if left else 0))
    gx0 = r.uniform(84, 128)
    gl = r.uniform(18, 30)
    return gx0, gx0 + gl, r.uniform(9, 14)


def _trim_damage(c, L, tr, gap):
    """Round 3b, before the side is mirrored: where the strip has come away, the cleaner paint it kept from the
    sun, old glue and its clip holes with rust bleeding from them; the next length hanging loose, its end at the gap
    dropped four rows, its shadow on the paint under it."""
    sr = R(L['seed'] + 50)
    gx0, gx1, sag = gap
    paint = col(L['paint'])
    clean = c.mask().rect(gx0, 27, gx1, 29).arr()
    c.over(tuple(np.minimum(_dull(paint[None, None, :], 0.12)[0, 0] * 1.02, 255)), clean * 0.45)
    c.over((150, 140, 116), c.mask().rect(gx0, 27.6, gx1, 28.3).arr() * (sr.random() * 0.2 + 0.35))   # old glue
    holes = blank_mask(c)
    for k in range(int((gx1 - gx0 - 4) // 7.5) + 1):
        holes = np.maximum(holes, c.mask().circle(gx0 + 3 + k * 7.5, 28.0, 0.55).arr())
    c.over((112, 70, 46), blur(np.maximum(holes, shift_mask(holes, 0, 2 * c.ss) * 0.7), 3) * 0.4)
    c.over((34, 30, 28), holes * 0.9)
    piece = c.mask().poly([(gx1, 30.4), (gx1 + sag, 27), (gx1 + sag, 29), (gx1, 32.4)]).arr()
    c.over((0, 0, 0), blur(shift_mask(piece, int(0.6 * c.ss), int(1.4 * c.ss)), 3) * (1 - piece) * 0.4)
    c.over(tr[0], piece)
    c.over(tr[1], c.mask().poly([(gx1, 30.4), (gx1 + sag, 27), (gx1 + sag, 27.7), (gx1, 31.1)]).arr() * 0.55)


def _trim_age(c, L, tr, keep):
    """Round 3b, before the side is mirrored: the strip, handles and bumper ends weathered with the paint: chrome
    gone milky and pitted with rust freckles, rubber gone grey and chalky; dust lying on their top edges."""
    sr = R(L['seed'] + 70)
    m = np.maximum(c.mask().rect(0, 27, SW, 29).arr() * keep, c.mask().rect(0, 30, 8, 38).arr())
    m = np.maximum(m, c.mask().rect(248, 30, 256, 38).arr())
    for x in (82, 130):
        m = np.maximum(m, c.mask().rect(x, 10, x + 7, 12).arr())
    f = fbm(c.W, c.H, 50, 2, sr, cy=12)
    if L['trim'] == 'chrome':
        c.mul(0.74 + 0.16 * f, m)
        c.over((118, 112, 102), m * stretch(fbm(c.W, c.H, 20, 2, sr, cy=5), 0.3, 0.8) * 0.4)
        pits = (sr.random((c.H, c.W)) < 0.05) * (f > 0.45) * m
        c.over((112, 70, 42), blur(pits.astype(float), 2) * 0.75)
        c.over((70, 44, 30), pits * 0.6)
    else:
        c.over((92, 90, 86), m * stretch(f, 0.3, 0.9) * 0.3)
    top_e = np.clip(m - shift_mask(m, 0, c.ss), 0, 1)
    c.over((134, 128, 116), top_e * 0.35)


def _side_age(c, rng, w, h, L):
    """Round 3b: the side of a car left out for years (after the lettering, before the arches): dirt run down from
    the window seals in narrow streaks of different lengths and grime along the strip; rust bubbling up through
    the sills, blistered paint round it, a hole or two rusted through at the bottom, a stain running down."""
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    sr = R(L['seed'] + 60)
    rust_k = L.get('rust', 0.3)
    paint = col(L['paint'])
    st = stretch(fbm(c.W, c.H, 64, 2, sr, cy=1), 0.5, 0.85)
    ln = 8 + 28 * stretch(fbm(c.W, c.H, 10, 2, sr, cy=1), 0.15, 0.9)
    fade = np.clip(1 - Y / ln, 0, 1) ** 0.8
    c.mul(1 - 0.34 * st * fade)
    c.over((98, 92, 82), st * fade * 0.16)
    c.mul(1 - 0.18 * np.exp(-((Y - 26.2) / 1.0) ** 2) * stretch(fbm(c.W, c.H, 24, 2, sr, cy=1), 0.3, 0.8))
    f = fbm(c.W, c.H, 26, 3, sr, cy=7) + 0.32 * np.clip((Y - 46) / 14, 0, 1) - 0.25 * (Y < 44)
    lo = 0.83 - 0.18 * rust_k
    patch = stretch(f, lo, lo + 0.05) * (Y > 40)
    bubble = np.clip(blur(patch, 6) - patch, 0, 1) * (sr.random((c.H, c.W)) < 0.35)
    c.over(tuple(np.minimum(paint * 0.9 + 40, 255)), blur(bubble.astype(float), 1) * 0.45)          # blistered paint
    c.over((128, 84, 44), patch * 0.9)
    c.over((74, 44, 28), patch * (fbm(c.W, c.H, 60, 2, sr) > 0.5) * 0.75)
    c.over((30, 22, 18), stretch(f, lo + 0.1, lo + 0.13) * (Y > 52) * 0.9)                        # rusted through
    c.over((106, 68, 46), blur(shift_mask(patch, 0, 2 * c.ss), 4) * (1 - patch) * 0.3)              # the stain under it


def _crumple(c, rng, w, h):
    """Round 5 (EXT-5): the side of a car something heavy came down on: the doors caved in a broad dent (dark
    where it turns from the light), creases running down from the beltline, the top edge pinched where the roof
    pushed it, long scrapes to bare metal with rust in them."""
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    cx = rng.uniform(100, 150)
    dent = blur(c.mask().ellipse(cx - 62, -8, cx + 62, 40).arr(), 8 * c.ss)
    c.mul(1 - 0.16 * dent * np.clip((Y + 4) / 30, 0, 1))
    c.mul(1 + 0.12 * blur(c.mask().ellipse(cx - 70, 30, cx + 70, 44).arr(), 4 * c.ss) * (1 - dent))
    for _ in range(7):
        xa = cx + rng.uniform(-70, 70)
        xb = xa + rng.uniform(-24, 24)
        pts = [(xa, rng.uniform(-1, 4)), ((xa + xb) / 2 + rng.uniform(-6, 6), rng.uniform(14, 24)),
               (xb, rng.uniform(32, 50))]
        c.mul(1 - 0.5 * blur(c.mask().line(pts, 1.6).arr(), c.ss // 2))
        c.mul(1 + 0.32 * blur(c.mask().line([(x + 1.6, y) for x, y in pts], 1.0).arr(), c.ss // 2))
    c.mul(1 - 0.3 * blur(c.mask().poly([(cx - 50, 0), (cx + 50, 0), (cx + 30, 5), (cx - 34, 5)]).arr(), 2 * c.ss))
    for _ in range(5):
        y = rng.uniform(16, 46)
        x0 = rng.uniform(0, w - 60)
        ln = rng.uniform(30, 90)
        sc = c.mask().line([(x0, y), (x0 + ln, y + rng.uniform(-3, 3))], rng.uniform(0.6, 1.4)).arr()
        c.over((146, 142, 134), sc * 0.55)
        c.over((118, 74, 46), sc * stretch(fbm(c.W, c.H, 30, 2, rng), 0.5, 0.8) * 0.7)


# ------------------------------------------------------------------------------ the faces

def side(L, left=False):
    rng = R(L['seed'] + (1 if left else 0))
    w, h = SW, SH
    burned = L.get('burned')
    c = Canvas(w, h, bg=_burned(w, h, rng) if burned else _paint(L, w, h, rng, two_tone_row=20, dull=True))
    tr = TRIM[L['trim']]
    if L.get('door'):                                       # police: white doors between the seams
        c.over(_paint(dict(L, paint=L['door']), w, h, R(L['seed'] + 5), dull=True), c.mask().rect(74, 0, 172, 52).arr())
    if L.get('band'):
        c.over(_paint(dict(L, paint=L['band']), w, h, R(L['seed'] + 7), dull=True), c.mask().rect(0, 17, w, 25).arr())
    # the strip along the body: chrome or rubber, a soft lit top edge; round 3b: a length of it gone and the next
    # piece hanging loose (drawn by _trim_damage), except on the burned shell
    gap = None if burned else _trim_gap(L, w, left)
    keep = np.ones((c.H, c.W)) if gap is None else 1 - c.mask().rect(gap[0], 26, gap[1] + gap[2], 30.2).arr()
    c.over(tr[0], c.mask().rect(0, 27, w, 29).arr() * keep)
    c.over(tr[1], c.mask().rect(0, 27, w, 27.8).arr() * 0.6 * keep)
    c.mul(0.8, c.mask().rect(0, 29, w, 29.8).arr() * keep)
    # door seams and handles only (4-door; the nose is at the right in the right-side image)
    for x in (74, 122, 172):
        _bevel_v(c, x, 1, 52)
    for x in (82, 130):
        c.over(tr[0], c.mask().rect(x, 10, x + 7, 12).arr())
        c.over(tr[1], c.mask().rect(x, 10, x + 7, 10.8).arr() * 0.5)
    c.mul(0.85, c.mask().circle(28, 9, 2.6).arr() - c.mask().circle(28, 9, 2.0).arr() * 1.0)     # fuel door
    # dead side markers at the ends, bumper ends
    c.over((96, 30, 26) if not burned else (24, 20, 18), c.mask().rect(0, 4, 4, 12).arr())
    c.over((150, 110, 56) if not burned else (36, 30, 26), c.mask().rect(252, 6, 256, 11).arr())
    for x0, x1 in ((0, 8), (248, 256)):
        c.over(tr[0], c.mask().rect(x0, 30, x1, 38).arr())
        c.over(tr[1], c.mask().rect(x0, 30, x1, 31.5).arr() * 0.5)
    if gap is not None:
        _trim_damage(c, L, tr, gap)
    if not burned:
        _trim_age(c, L, tr, keep)
    if left:                                                  # mirror the geometry, not the lettering
        c.rgb = c.rgb[:, ::-1].copy()
        c.a = c.a[:, ::-1].copy()
    if L.get('text'):                                         # police, mall security: faded door lettering
        from tex_remake import vtext
        txt = L['text']
        if L.get('door'):
            cx = 147 if not left else w - 147
            t = vtext(c, txt, cx, 31, 1.4, 1.5, 1.2, spacing=1.35)
            c.over((40, 40, 46), t * (0.8 + 0.2 * fbm(c.W, c.H, 30, 2, rng)))
        else:
            t = vtext(c, txt, w / 2, 32.5, 1.25, 1.35, 1.1, spacing=1.35)
            c.over(col(L['band']) * 0.9, t * (0.8 + 0.2 * fbm(c.W, c.H, 30, 2, rng)))
    if not burned:
        _side_age(c, rng, w, h, L)
    if L.get('crushed'):
        _crumple(c, R(L['seed'] + 90 + (1 if left else 0)), w, h)
    _wear(c, rng, w, h, amount=1.6 if burned else 1.0, rust=0.9 if burned else L.get('rust', 0.3), burned=burned)
    _arches(c, rng, [w - ax for ax in ARCH_X] if left else ARCH_X, burned, L.get('rust', 0.3), L['seed'])
    _shadow_band(c, w, h)
    return c.result()


def _inset(c, m, halo=0.2):
    """Round 5 (TEX-157): a lamp or grille pressed into the body with no dark frame round it: a faint soft
    shadow in the paint round it and a soft lit lip along its lower edge (call before filling it)."""
    c.mul(1 - halo * np.clip(blur(m, 2 * c.ss) - m, 0, 1))
    lip = np.clip(shift_mask(m, 0, c.ss) - m, 0, 1)
    c.mul(1 + 0.14 * blur(lip, c.ss // 2))


def _inset_top(c, m):
    """After the fill: the lens or grille a little darker just inside its upper edge (the body's lip shades it)."""
    top_in = np.clip(m - shift_mask(m, 0, c.ss), 0, 1)
    c.mul(1 - 0.22 * blur(top_in, c.ss // 2) * m)


def _lens(c, m, y0, y1, hi, lo, X=None, flute=None):
    """A lens: a soft vertical gradient (no highlight square), the grime film thickest low."""
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    t = np.clip((Y - y0) / max(1.0, y1 - y0), 0, 1)
    c.over(ramp(t, [(0, hi), (1, lo)]), m)
    if flute is not None and X is not None:
        c.mul(0.94 + 0.06 * np.cos(X * 2 * math.pi / flute), m)
    c.over((96, 86, 70), m * np.clip((t - 0.45) / 0.55, 0, 1) * 0.35)


def _broken(c, rng, m, cx, cy, kind, glass, socket=(58, 56, 52)):
    """One broken lamp, varied per car (round 5, TEX-157): 'smashed' (a piece of the lens gone along a jagged
    edge, the dull reflector behind it), 'cracked' (the lens whole, a star of cracks) or 'missing' (the whole lens
    gone: the empty bowl, grey and dusty, the bulb socket in it; no black hole)."""
    from tex_round3 import _crack_paths, _crack_mask
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    if kind == 'missing':
        r = np.hypot(X - cx, Y - cy)
        c.over(ramp(np.clip(r / 8.0, 0, 1), [(0, tuple(v * 0.8 for v in socket)), (1, socket)]), m)
        c.over((40, 38, 36), c.mask().circle(cx, cy, 1.3).arr() * m)
        c.over((120, 114, 100), m * stretch(fbm(c.W, c.H, 12, 2, rng), 0.5, 0.9) * 0.3)      # dust in the bowl
        return
    if kind == 'smashed':
        pts = []
        for k in range(9):
            a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
            rr = rng.uniform(2.5, 6.0)
            pts.append((cx + 1.5 + rr * math.cos(a), cy - 1 + rr * 0.8 * math.sin(a)))
        brk = c.mask().poly(pts).arr() * m
        c.over(socket, brk)
        c.mul(0.9 + 0.1 * ((np.hypot(X - cx, Y - cy) % 2.0) < 1.0), brk)
        c.over(tuple(min(255, v + 30) for v in glass), np.clip(dilate(brk, c.ss // 2) - brk, 0, 1) * m * 0.7)
    else:
        brk = 0
    paths = _crack_paths(rng, cx, cy, rng.uniform(0, 2 * math.pi), 9, step=(1.2, 2.2), wander=0.35, fork=0.3)
    paths += _crack_paths(rng, cx, cy, rng.uniform(0, 2 * math.pi), 7, step=(1.2, 2.2), wander=0.35, fork=0.2,
                          depth=1)
    c.over(tuple(min(255, v + 40) for v in glass), _crack_mask(c, paths) * m * (1 - brk) * 0.6)


def _end(L, front):
    """Front or tail, 128x64, split into two 64x64 halves by the caller.  Round 5 (TEX-157): three layouts so the
    cars are not one face repeated (L['lay']): 0 twin round lamps a side, a barred grille with a badge; 1 wide
    rectangular lamps with the indicators under them, an egg-crate grille; 2 slim lamps wrapping round the corners,
    a low mesh grille.  Tails: 0 wide lights with moulded ribs, 1 tall lights up the corners, 2 twin round lights.
    The lamps sit pressed into the paint (a soft shadow and lip, no dark frames), the lenses take no highlight
    square, and which lamp is broken, and how, changes from car to car."""
    rng = R(L['seed'] + (2 if front else 3))
    br = R(L['seed'] + (82 if front else 83))
    w, h = 128, 64
    lay = L.get('lay', 0)
    burned = L.get('burned')
    c = Canvas(w, h, bg=_burned(w, h, rng) if burned else _paint(L, w, h, rng, two_tone_row=20, dull=True))
    tr = TRIM[L['trim']]
    dead = (34, 30, 28)
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    bside = int(br.integers(2))                                   # which side's lamp is broken
    bkind = ('smashed', 'cracked', 'missing')[int(br.integers(3))]
    if front:
        if lay == 0:
            lamps = [('c', x, 17, 5.6) for x in (13, 27, 101, 115)]
            grille = (36, 9, 92, 27)
            bump, plate = (31, 40), (46, 31, 82, 41)
            ind = [(6, 33, 18, 36), (110, 33, 122, 36)]
        elif lay == 1:
            lamps = [('r', 6, 10, 34, 22), ('r', 94, 10, 122, 22)]
            grille = (37, 10, 91, 27)
            bump, plate = (30, 40), (46, 30, 82, 40)
            ind = [(9, 24, 31, 27), (97, 24, 119, 27)]
        else:
            lamps = [('r', 3, 12, 36, 19), ('r', 92, 12, 125, 19)]
            grille = (42, 16, 86, 28)
            bump, plate = (32, 42), (46, 32, 82, 42)
            ind = [(0, 12, 3, 19), (125, 12, 128, 19)]
            _bevel_h(c, 6, 0, w, light=(1.1,), dark=0.8)          # the hood's front edge
        gm = c.mask().rect(*grille).arr()
        if not burned:
            _inset(c, gm, 0.25)
        c.over((38, 36, 34) if not burned else (22, 20, 18), gm)
        if lay == 0:                                               # horizontal bars and a badge
            for y in range(grille[1] + 2, grille[3] - 1, 3):
                c.over(tr[1] if not burned else (60, 46, 36), c.mask().rect(grille[0] + 1, y, grille[2] - 1, y + 1.2).arr() * 0.55)
            c.over(tr[1] if not burned else (54, 44, 36), c.mask().circle(64, 18, 2.6).arr() * 0.8)
        elif lay == 1:                                             # egg-crate
            for y in range(grille[1] + 3, grille[3], 4):
                c.over(tr[0] if not burned else (56, 44, 34), c.mask().rect(grille[0], y, grille[2], y + 1).arr() * 0.7)
            for x in range(grille[0] + 3, grille[2], 6):
                c.over(tr[0] if not burned else (56, 44, 34), c.mask().rect(x, grille[1], x + 1, grille[3]).arr() * 0.7)
        else:                                                      # fine mesh
            mesh = ((np.floor(X * 1.0) + np.floor(np.arange(c.H)[:, None] / c.ss * 1.0)) % 2 < 1) * gm
            c.over((70, 68, 64) if not burned else (40, 34, 30), mesh * 0.5)
        if not burned:
            _inset_top(c, gm)
        for k, lp in enumerate(lamps):
            if lp[0] == 'c':
                _, cx, cy, r = lp
                lm = c.mask().circle(cx, cy, r).arr()
                y0, y1 = cy - r, cy + r
            else:
                _, x0, y0, x1, y1 = lp
                lm = c.mask().rect(x0, y0, x1, y1).arr()
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if not burned:
                _inset(c, lm)
            if burned:
                c.over(dead, lm)
                continue
            _lens(c, lm, y0, y1, (140, 138, 126), (110, 106, 94), X, 2.4 if lp[0] == 'r' else None)
            _inset_top(c, lm)
            on_side = (k < len(lamps) // 2) == (bside == 0)
            if on_side and (lp[0] == 'r' or k in (0, len(lamps) - 1)):
                _broken(c, br, lm, cx, cy, bkind, (126, 122, 110))
        for x0, y0, x1, y1 in ind:                                 # indicators, amber gone dull
            im = c.mask().rect(x0, y0, x1, y1).arr()
            c.over((132, 96, 58) if not burned else dead, im)
            c.mul(0.86, im * (np.arange(c.H)[:, None] / c.ss > (y0 + y1) / 2))
    else:
        if lay == 0:
            lamps = [(4, 8, 34, 22), (94, 8, 124, 22)]
            bump, plate = (34, 44), (46, 21, 82, 31)
        elif lay == 1:
            lamps = [(2, 4, 15, 30), (113, 4, 126, 30)]
            bump, plate = (34, 44), (46, 20, 82, 30)
        else:
            lamps = None
            bump, plate = (34, 44), (46, 21, 82, 31)
        if lamps is None:                                          # twin round lights a side
            rounds = [(x, 15, 5.4) for x in (12, 26, 102, 116)]
            for k, (cx, cy, r) in enumerate(rounds):
                lm = c.mask().circle(cx, cy, r).arr()
                if burned:
                    c.over(dead, lm)
                    continue
                _inset(c, lm)
                outer = k in (0, 3)
                _lens(c, lm, cy - r, cy + r, (124, 42, 36) if outer else (140, 120, 104), (92, 30, 26) if outer else (112, 92, 80))
                ring = c.mask().circle(cx, cy, r * 0.55).arr()
                c.mul(0.9, np.clip(lm - ring, 0, 1) * ((np.hypot(X - cx, np.arange(c.H)[:, None] / c.ss - cy) % 1.6) < 0.8))
                _inset_top(c, lm)
                if outer and (k == 0) == (bside == 0):
                    _broken(c, br, lm, cx, cy, bkind, (120, 50, 44), socket=(70, 64, 58))
        else:
            for k, (x0, y0, x1, y1) in enumerate(lamps):
                lm = c.mask().rect(x0, y0, x1, y1).arr()
                if burned:
                    c.over(dead, lm)
                    continue
                _inset(c, lm)
                _lens(c, lm, y0, y1, (124, 42, 36), (92, 30, 26))
                if lay == 0:                                       # moulded ribs, a reverse lamp inboard
                    for y in range(y0 + 1, y1, 2):
                        c.mul(0.86, c.mask().rect(x0, y, x1, y + 0.6).arr())
                    rx = (x1 - 9, x1 - 1) if k == 0 else (x0 + 1, x0 + 9)
                    rm = c.mask().rect(rx[0], y0 + 1, rx[1], y1 - 1).arr()
                    _lens(c, rm, y0, y1, (150, 144, 134), (118, 112, 102))
                else:                                              # red over amber over the reverse lamp
                    am = c.mask().rect(x0, y1 - 9, x1, y1 - 5).arr()
                    c.over((134, 92, 54), am)
                    wm = c.mask().rect(x0, y1 - 5, x1, y1).arr()
                    _lens(c, wm, y1 - 5, y1, (148, 142, 132), (116, 110, 100))
                _inset_top(c, lm)
                if k == bside:
                    _broken(c, br, lm, (x0 + x1) / 2, (y0 + y1) / 2 - 2, bkind, (120, 50, 44), socket=(70, 64, 58))
        c.mul(0.8, c.mask().rect(6, 3.0, 122, 3.6).arr())                 # boot lid shut line
        c.mul(1.07, c.mask().rect(6, 3.6, 122, 4.2).arr())
        c.over((62, 62, 66), c.mask().circle(64, 13 if lay != 1 else 12, 2.0).arr() * 0.6)  # the lock
        pr = c.mask().rect(plate[0] - 6, plate[1] - 1, plate[2] + 6, plate[3] + 2).arr()   # plate recess, soft
        c.mul(1 - 0.25 * blur(pr, c.ss))
        c.over((40, 38, 36), c.mask().ellipse(98, 46, 108, 51).arr())    # exhaust
        c.over((12, 12, 12), c.mask().ellipse(100, 47, 106, 50).arr())
    c.over(tr[0], c.mask().rect(0, bump[0], w, bump[1]).arr())
    c.over(tr[1], c.mask().rect(0, bump[0], w, bump[0] + 1.6).arr() * 0.5)
    c.mul(0.8, c.mask().rect(0, bump[1] - 1.5, w, bump[1]).arr())
    if not burned:
        corners = (c.mask().rect(0, bump[0], 10, bump[1]).arr() + c.mask().rect(118, bump[0], 128, bump[1]).arr())
        _rust_spots(c, rng, corners, 6, 0.5, 1.3)
    if not burned:                                                 # pressed metal and moulded plastic: no razor edges
        for ch in range(3):
            c.rgb[..., ch] = blur(c.rgb[..., ch], 2)
    _plate(c, *plate, L.get('plate'), rng)
    if not burned:
        pz = blur(c.mask().rect(plate[0] - 2, plate[1] - 2, plate[2] + 2, plate[3] + 2).arr(), 2)
        for ch in range(3):
            c.rgb[..., ch] = c.rgb[..., ch] * (1 - pz) + blur(c.rgb[..., ch], 1) * pz
    _wear(c, rng, w, h, amount=1.4 if burned else 0.9, rust=0.8 if burned else L.get('rust', 0.25), burned=burned)
    _shadow_band(c, w, h)
    return c.result()


# ------------------------------------------------------------------------------ cabin glass (round 5, EXT-151)
# The windscreen and rear window (a sloped block, RELATIVE alignment at 16 units a texel: x across the car from its
# first wall, y down the slope from the roof) and the side windows (the wall between the body and each cabin piece,
# hanging from the piece's top, one window along it).  Both framed in the body's own paint: no black frames, no
# glint squares; old glass reflecting the dusk, a film of dust, a seal of grey rubber.

def _dusk_glass(c, rng, gm, x0, y0, x1, y1, side=False):
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    t = np.clip((Y - y0) / max(1.0, y1 - y0), 0, 1)
    if side:
        g = ramp(t, [(0, (64, 70, 82)), (0.6, (52, 56, 64)), (1, (60, 58, 60))])
    else:
        g = ramp(t, [(0, (62, 70, 86)), (0.55, (88, 86, 94)), (1, (112, 98, 90))])   # the dusk sky in it
    c.over(g, gm)
    band = np.exp(-(((X - x0) - (Y - y0) * 1.6 - (x1 - x0) * 0.35) / ((x1 - x0) * 0.12)) ** 2)
    c.over((150, 146, 150), blur(band * gm, 2 * c.ss) * (0.12 if side else 0.16))     # a broad soft reflection
    if side:                                                       # a headrest's shadow behind the glass
        c.mul(0.82, blur(c.mask().ellipse(x0 + (x1 - x0) * 0.42, y0 + (y1 - y0) * 0.35,
                                          x0 + (x1 - x0) * 0.62, y1 + 2).arr(), 2 * c.ss) * gm)
    film = stretch(fbm(c.W, c.H, 8, 3, rng), 0.25, 0.85) * (0.4 + 0.6 * t)
    c.over((128, 120, 106), gm * film * 0.32)                     # dust, thickest low
    for _ in range(18):                                            # dried rain spots
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        c.over((140, 132, 118), c.mask().circle(x, y, rng.uniform(0.3, 0.6)).arr() * gm * 0.35)
    c.mul(1 - 0.25 * np.clip(blur(1 - gm, c.ss) - (1 - gm), 0, 1) * gm)                 # the edge in the seal's shade


def _seal(c, gm, k=0.8):
    ring = np.clip(dilate(gm, max(1, int(0.7 * c.ss))) - gm, 0, 1)
    c.over((58, 58, 60), ring * k)


def _frame_paint(L, w, h, rng):
    if L.get('door') is not None and L.get('roof_paint'):
        p = col(L['roof_paint'])
    else:
        p = col(L['paint'])
    rgb = p * (0.95 + 0.07 * fbm(w, h, 2, 2, rng))[..., None] * np.ones((h, w, 1))
    return _dull(mix(rgb, col((170, 166, 158)), 0.14), 0.26)


def glass(L):
    """The windscreen / rear window, 64x64: on a car 864 wide the glass spans 46 x 25 texels from the corner, the
    glass in x 3-43, y 3-21 with rounded corners, the body's paint round it (the pillars, the roof's edge, the cowl
    under it), a thin grey seal; the rest of the tile is paint."""
    rng = R(L['seed'] + 7)
    w, h = 64, 64
    c = Canvas(w, h, bg=_frame_paint(L, w, h, rng))
    x0, y0, x1, y1 = 3, 3, 43, 21.5
    k = 2.2
    gm = c.mask().poly([(x0 + k, y0), (x1 - k, y0), (x1, y0 + k), (x1, y1 - k * 0.6), (x1 - k * 0.6, y1),
                        (x0 + k * 0.6, y1), (x0, y1 - k * 0.6), (x0, y0 + k)]).arr()
    _inset(c, gm, 0.15)
    _dusk_glass(c, rng, gm, x0, y0, x1, y1)
    if rng.random() < 0.5:                                         # some windscreens cracked across
        from tex_round3 import _crack_paths, _crack_mask
        sx, sy = rng.uniform(x0 + 8, x1 - 8), rng.uniform(y0 + 4, y1 - 4)
        paths = _crack_paths(rng, sx, sy, rng.uniform(0, 6.28), 16, step=(1.6, 3.0), wander=0.3, fork=0.25)
        paths += _crack_paths(rng, sx, sy, rng.uniform(0, 6.28), 12, step=(1.6, 3.0), wander=0.3, fork=0.2)
        c.over((160, 156, 150), _crack_mask(c, paths) * gm * 0.5)
    _seal(c, gm)
    c.mul(1.08, c.mask().rect(0, 0, w, 1.0).arr())                  # the roof's edge catching the light
    c.mul(0.86, c.mask().rect(0, 23, w, 24).arr())                 # the cowl's seam under the glass
    _wear(c, rng, w, h, amount=0.5, rust=L.get('rust', 0.25) * 0.5)
    return c.result()


def window(L):
    """A side window, 64x32, laid once along each piece of the cabin (beltline to roof): the pillars in the body's
    paint at the ends (x 0-5 and 58-63), the roof rail along the top (rows 0-2), the glass between (rows 3-26),
    a trim strip along the sill, paint under it."""
    rng = R(L['seed'] + 8)
    w, h = 64, 32
    c = Canvas(w, h, bg=_frame_paint(L, w, h, rng))
    tr = TRIM[L['trim']]
    x0, y0, x1, y1 = 6, 3, 58, 26.5
    k = 1.8
    gm = c.mask().poly([(x0 + k, y0), (x1 - k, y0), (x1, y0 + k), (x1, y1), (x0, y1), (x0, y0 + k)]).arr()
    _inset(c, gm, 0.15)
    _dusk_glass(c, rng, gm, x0, y0, x1, y1, side=True)
    _seal(c, gm, 0.6)          # (the texture gates: a softer seal and more wear spread the grain, hfconc <= .68)
    c.mul(0.84, c.mask().rect(0, 2.2, w, 2.8).arr() * (1 - gm))   # the drip rail
    c.over(tr[0], c.mask().rect(0, 27, w, 28.6).arr())             # the sill strip
    c.over(tr[1], c.mask().rect(0, 27, w, 27.6).arr() * 0.5)
    for xx in (0, 63):                                             # the pillars' edges, soft
        c.mul(0.88, c.mask().rect(xx, 0, xx + 1, h).arr())
    _wear(c, rng, w, h, amount=0.8, rust=0)
    return c.result()


def top(L):
    """The top (hood, trunk and roof), 64x64, seamless both ways.  Round 3b: no pastel sheen: the paint chalked and
    dulled by the sun, then years of weather on it: a patchy film of dust (dried rain spots in it), grime, clear
    coat flaking, rust spots (more on the rustier cars), bird mess, a few dead leaves and scratches."""
    from tex_remake import _stamp, _bar_poly, _ell_pts
    rng = R(L['seed'] + 6)
    w, h = 64, 64
    if L.get('burned'):
        c = Canvas(w, h, bg=_burned(w, h, rng))
        _wear(c, rng, w, h, amount=1.0, rust=0.6, burned=True)
        return c.result()
    p = col(L['paint'])
    rgb = p * (0.95 + 0.07 * fbm(w, h, 2, 2, rng))[..., None] * np.ones((h, w, 1))
    if L.get('brushed'):
        rgb *= (0.95 + 0.07 * fbm(w, h, 1, 2, rng, cy=16))[..., None]
    chalk = 0.16 + 0.12 * fbm(w, h, 2, 2, rng)                            # the roof takes the most sun
    rgb = mix(rgb, col((170, 166, 158)), chalk)
    c = Canvas(w, h, bg=_dull(rgb, 0.3))
    peel = stretch(fbm(c.W, c.H, 5, 3, rng), 0.66, 0.71)                   # clear coat flaking off
    c.over(tuple(np.minimum(p * 0.7 + 58, 255)), peel * 0.4)
    c.mul(1 - 0.2 * stretch(fbm(c.W, c.H, 6, 3, rng), 0.55, 0.85))         # grime
    drift = stretch(fbm(c.W, c.H, 4, 3, rng), 0.25, 0.85)                  # dust, patchy
    c.over((138, 130, 116), 0.14 + 0.3 * drift)
    for _ in range(26):                                                    # dried rain spots in the dust
        r = rng.uniform(0.6, 1.4)
        _stamp(c, rng.uniform(0, w), rng.uniform(0, h), [_ell_pts(0, 0, r, r * 0.9, 0, 10)], (150, 142, 128),
               R=3, lit=False, alpha=0.3)
    for _ in range(int(4 + 12 * L.get('rust', 0.3))):                      # rust spots, a halo and a dark core
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.6, 1.5)
        blob = [(r * rng.uniform(0.7, 1.2) * math.cos(t), r * rng.uniform(0.7, 1.2) * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
        _stamp(c, x, y, [[(px * 1.8, py * 1.8) for px, py in blob]], (112, 76, 52), R=4, lit=False, alpha=0.35)
        _stamp(c, x, y, [blob], (106, 60, 36), R=4, lit=False, alpha=0.9)
        _stamp(c, x + 0.2, y + 0.2, [[(px * 0.45, py * 0.45) for px, py in blob]], (66, 38, 26), R=4, lit=False, alpha=0.8)
    for _ in range(4):                                                     # bird mess: a splat, a drop or two
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1.1, 2.0)
        splat = [(r * rng.uniform(0.55, 1.25) * math.cos(t), r * rng.uniform(0.55, 1.25) * math.sin(t))
                 for t in np.linspace(0, 2 * math.pi, 11, endpoint=False)]
        _stamp(c, x, y, [splat], (190, 188, 178), R=4, lit=False, alpha=0.85)
        _stamp(c, x + rng.uniform(-0.4, 0.4), y + rng.uniform(-0.4, 0.4), [[(px * 0.4, py * 0.4) for px, py in splat]],
               (96, 92, 84), R=4, lit=False, alpha=0.75)
        for _ in range(int(rng.integers(1, 3))):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(r + 0.8, r + 2.4)
            _stamp(c, x + d * math.cos(a), y + d * math.sin(a), [_ell_pts(0, 0, 0.5, 0.4, a, 6)], (184, 182, 172),
                   R=3, lit=False, alpha=0.8)
    for _ in range(5):                                                     # dead leaves
        _stamp(c, rng.uniform(0, w), rng.uniform(0, h), [_ell_pts(0, 0, 1.6, 0.8, rng.uniform(0, 3), 10)],
               (90, 72, 48), R=3, lit=True, ao=0.3, hi=0.0, edge=0.8, alpha=0.8)
    for _ in range(4):                                                     # scratches
        L_ = rng.uniform(5, 16)
        a = rng.uniform(-0.4, 0.4)
        _stamp(c, rng.uniform(0, w), rng.uniform(0, h),
               [_bar_poly(-L_ / 2 * math.cos(a), -L_ / 2 * math.sin(a), L_ / 2 * math.cos(a), L_ / 2 * math.sin(a), 0.35)],
               (176, 172, 162), R=9, lit=False, alpha=0.3)
    return c.result()


def _halves(img):
    return img[:, :64], img[:, 64:]


_CACHE = {}


def _get(name, part):
    k = (name, part)
    if k not in _CACHE:
        L = LIV[name]
        if part in ('front', 'tail'):
            _CACHE[k] = _halves(_end(L, part == 'front'))
        elif part == 'sideL':
            _CACHE[k] = side(L, True)
        elif part == 'sideR':
            _CACHE[k] = side(L, False)
        else:
            _CACHE[k] = top(L)
    return _CACHE[k]


def _register(name):
    b = BASE[name]
    tex(b + 0, 'car_%s_side_r' % name, kind='sign')(lambda: _get(name, 'sideR'))
    tex(b + 1, 'car_%s_side_l' % name, kind='sign')(lambda: _get(name, 'sideL'))
    tex(b + 2, 'car_%s_front_a' % name, kind='sign')(lambda: _get(name, 'front')[0])
    tex(b + 3, 'car_%s_front_b' % name, kind='sign')(lambda: _get(name, 'front')[1])
    tex(b + 4, 'car_%s_tail_a' % name, kind='sign')(lambda: _get(name, 'tail')[0])
    tex(b + 5, 'car_%s_tail_b' % name, kind='sign')(lambda: _get(name, 'tail')[1])
    tex(b + 6, 'car_%s_top' % name, kind='wall')(lambda: _get(name, 'top'))
    if not LIV[name].get('burned'):                 # round 5 (EXT-151): the cabin glass in the body's paint
        tex(b + 7, 'car_%s_glass' % name, kind='wall')(lambda: glass(LIV[name]))
        tex(b + 8, 'car_%s_window' % name, kind='wall')(lambda: window(LIV[name]))


for _n in LIV:
    _register(_n)
    NCOL[BASE[_n]] = NCOL[BASE[_n] + 1] = 24        # round 3b: the rust, grime and paint need the extra shades


# ------------------------------------------------------------------------------ parts shared by all cars

@tex(22600, 'car_lightbar', kind='sign')
def car_lightbar():
    """A police light bar, 64x16: red and blue lenses on a black bar, dusty, one lens smashed."""
    rng = R(22600)
    c = Canvas(64, 16, bg=(30, 30, 34))
    for x0, colr in ((3, (150, 30, 28)), (17, (190, 186, 176)), (33, (190, 186, 176)), (47, (36, 52, 140))):
        c.over(colr, c.mask().rect(x0, 3, x0 + 14, 12).arr())
        c.mul(1.25, c.mask().rect(x0 + 1, 4, x0 + 13, 6).arr() * 0.6)
    c.over((18, 18, 20), c.mask().rect(48, 3, 61, 12).arr() * 0.7)
    for k in range(4):
        a = rng.uniform(0, math.pi)
        c.over((110, 114, 124), c.mask().line([(54, 7.5), (54 + 6 * math.cos(a), 7.5 + 4 * math.sin(a))], 0.4).arr() * 0.6)
    _dirt(c, rng, 0.5, 0.85, 0.35, 4)
    return c.result()


@tex(22601, 'car_interior', kind='sign')
def car_interior():
    """Seen through a missing windscreen: the dashboard, the steering wheel, torn seats, 64x64."""
    rng = R(22601)
    c = Canvas(64, 64, bg=ramp(fbm(64, 64, 4, 3, rng), [(0, (20, 18, 18)), (1, (40, 36, 34))]))
    c.over((34, 30, 28), c.mask().rect(0, 0, 64, 16).arr())                 # dash
    c.over((54, 50, 46), c.mask().rect(0, 14, 64, 16).arr())
    ring = np.clip(c.mask().circle(18, 24, 8).arr() - c.mask().circle(18, 24, 6.4).arr(), 0, 1)
    c.over((16, 16, 16), ring)
    for x0 in (4, 36):                                                    # seats, torn foam
        c.over((62, 46, 36), c.mask().rect(x0, 30, x0 + 24, 60).arr())
        c.mul(0.7, c.mask().rect(x0 + 11, 30, x0 + 13, 60).arr())
        c.over((150, 132, 92), c.mask().ellipse(x0 + 6, 40, x0 + 14, 46).arr() * 0.8)
    glass = c.mask()
    for _ in range(14):
        x, y = rng.uniform(0, 64), rng.uniform(0, 64)
        glass.rect(x, y, x + 1, y + 1)
    c.over((150, 168, 176), glass.arr() * 0.7)
    _dirt(c, rng, 0.5, 0.85, 0.3, 5)
    return c.result()


@tex(22602, 'car_interior_burned', kind='sign')
def car_interior_burned():
    """A burned-out cabin: bare seat springs and ash, 64x64."""
    rng = R(22602)
    c = Canvas(64, 64, bg=_burned(64, 64, rng) * 0.6)
    for x0 in (4, 36):
        sp = c.mask()
        for k in range(6):
            sp.line([(x0, 32 + k * 5), (x0 + 24, 32 + k * 5)], 0.6)
            sp.line([(x0 + k * 4.5, 30), (x0 + k * 4.5, 60)], 0.6)
        c.over((96, 64, 42), sp.arr() * 0.8)
    _dirt(c, rng, 0.5, 0.85, 0.3, 5)
    return c.result()


@tex(22603, 'car_door_inner', kind='sign')
def car_door_inner():
    """The inside of a car door left open: trim panel, pull handle, window crank, 64x64."""
    rng = R(22603)
    c = Canvas(64, 64, bg=ramp(fbm(64, 64, 3, 3, rng), [(0, (46, 40, 36)), (1, (70, 62, 54))]))
    c.over((34, 30, 28), c.mask().rect(0, 0, 64, 6).arr())
    _bevel_h(c, 22, 4, 60)
    c.over((90, 86, 80), c.mask().rect(40, 26, 54, 29).arr())
    c.over((130, 126, 120), c.mask().circle(16, 34, 2.4).arr())
    c.over((24, 22, 20), c.mask().rect(6, 44, 58, 56).arr() * 0.6)          # map pocket
    _dirt(c, rng, 0.5, 0.85, 0.35, 5)
    _shadow_band(c, 64, 64)
    return c.result()


# ------------------------------------------------------------------------------ DUKE DOGS food truck (22590-)

TRUCK_RED = (128, 54, 46)            # round 4 (EXT-155): the truck's red dulled about a third (was 150, 42, 34)


def _truck_box(left):
    """The box side, 256x80 (2048 long, beltline to roof 6144..16000 z): faded cream with a red band, the
    DUKE DOGS name (lettering only) over SINCE 1979, the closed serving hatch with its counter.  Round 4 (EXT-155):
    the reds dulled about a third like the cab, the mustard rule over the band faded to a dirty ochre."""
    rng = R(22590 + left)
    w, h = 256, 80
    base = col((198, 186, 150)) * (0.88 + 0.16 * fbm(w, h, 4, 3, rng))[..., None] * np.ones((h, w, 1))
    c = Canvas(w, h, bg=base)
    c.over(TRUCK_RED, c.mask().rect(0, 58, w, 68).arr())
    c.over((170, 146, 92), c.mask().rect(0, 56, w, 58).arr())
    hx = 120 if not left else 32                       # the hatch toward the nose (nose at the right on the right side)
    c.over((88, 86, 82), c.mask().rect(hx, 14, hx + 104, 50).arr())         # roll-up hatch, closed
    for y in range(16, 50, 3):
        c.mul(0.72, c.mask().rect(hx + 1, y, hx + 103, y + 1).arr())
    c.over((140, 136, 128), c.mask().rect(hx - 4, 50, hx + 108, 53).arr())  # counter
    tx = 60 if not left else w - 60
    draw_text(c, 'DUKE', tx, 7, 3.2, 2.3, (150, 62, 52), width=1.25, align='center', shadow=(70, 44, 34), sd=(1, 1))
    draw_text(c, 'DOGS', tx, 25, 3.2, 2.3, (150, 62, 52), width=1.25, align='center', shadow=(70, 44, 34), sd=(1, 1))
    draw_text(c, 'SINCE 1979', tx, 45, 1.1, 1.0, (120, 60, 40), width=0.9, align='center')
    draw_text(c, 'HOT DOGS - CHILI - SODA', w / 2, 70, 0.9, 0.8, (60, 30, 24), align='center')
    _wear(c, rng, w, h, amount=1.3, rust=0.5)
    c.mul(0.8, c.mask().rect(0, 0, w, 3).arr())
    return c.result()


@tex(22590, 'truck_box_side_r', kind='sign')
def truck_box_side_r():
    return _truck_box(0)


@tex(22591, 'truck_box_side_l', kind='sign')
def truck_box_side_l():
    return _truck_box(1)


@tex(22592, 'truck_box_rear', kind='sign')
def truck_box_rear():
    """The box's back doors, 128x80: two panels, hinges, a latch bar, the name on a sticker."""
    rng = R(22592)
    c = Canvas(128, 80, bg=col((190, 178, 144)) * (0.88 + 0.16 * fbm(128, 80, 3, 3, rng))[..., None] * np.ones((80, 128, 1)))
    _bevel_v(c, 63, 4, 76)
    for x in (6, 120):
        for y in (14, 62):
            c.over((90, 88, 84), c.mask().rect(x, y, x + 3, y + 6).arr())
    c.over((120, 118, 112), c.mask().rect(58, 36, 70, 40).arr())
    c.over(TRUCK_RED, c.mask().rect(0, 58, 128, 68).arr())
    draw_text(c, 'DUKE DOGS', 32, 26, 0.8, 0.9, (140, 62, 52), width=1.1, align='center')
    _wear(c, rng, 128, 80, amount=1.2, rust=0.5)
    return c.result()


@tex(22593, 'truck_cab_side', kind='sign')
def truck_cab_side():
    """The cab's door below the window, 64x64 (a 384-long cab, beltline 6144..floor), red with a step.  Round 4
    (EXT-155): the red dulled about a third."""
    L = dict(paint=TRUCK_RED, trim='chrome', seed=22593)
    rng = R(22593)
    c = Canvas(64, 64, bg=_dull(_paint(L, 64, 64, rng), 0.12))
    _bevel_v(c, 6, 0, 46)
    _bevel_v(c, 56, 0, 46)
    c.over(TRIM['chrome'][0], c.mask().rect(14, 10, 22, 12).arr())
    c.over((24, 24, 26), c.mask().rect(0, 46, 64, 54).arr())                 # step
    _wear(c, rng, 64, 64, amount=1.1, rust=0.5)
    _shadow_band(c, 64, 64)
    return c.result()


@tex(22594, 'truck_front', kind='sign')
def truck_front():
    """The truck's nose, 128x64: a tall grille, headlights, bumper with the plate.  Round 4 (EXT-155: two round
    lamps, one white and one black, either side of the slats on bright red read as a face): rectangular sealed-beam
    lamps in dull bezels, both lenses yellowed and filmed with grime, the right one cracked, a piece broken out of
    its corner along a jagged edge showing the dull reflector behind (no dark hole); the grille's slats dull grey steel, grime packed between them, rust at their feet, one slat bent; the red
    dulled about a third; a hood line, rust and dirt."""
    from tex_round3 import _crack_paths, _crack_mask
    L = dict(paint=TRUCK_RED, trim='chrome', seed=22594, plate='DOGS 1')
    rng = R(22594)
    w, h = 128, 64
    c = Canvas(w, h, bg=_dull(_paint(L, w, h, rng), 0.12))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    _bevel_h(c, 4, 0, w, light=(1.12,), dark=0.74)                          # the hood's front edge
    # the grille: a dark recess, dull steel slats with grime between them, rust at their feet, one slat bent
    gm = c.mask().rect(40, 7, 88, 34).arr()
    c.over((40, 38, 36), gm)
    c.over((70, 64, 56), gm * stretch(fbm(c.W, c.H, 20, 2, rng, cy=12), 0.4, 0.8) * 0.6)    # packed grime
    sl = c.mask()
    for k, x in enumerate(range(42, 88, 4)):
        if k == 7:
            sl.poly([(x, 8), (x + 2, 8), (x + 3.2, 20), (x + 2, 33), (x, 33), (x + 1.2, 20)])
        else:
            sl.rect(x, 8, x + 2, 33)
    slm = sl.arr()
    c.over(ramp(fbm(c.W, c.H, 6, 2, rng), [(0, (104, 102, 98)), (1, (130, 128, 122))]), slm)
    c.mul(1.15, slm * (np.roll(slm, c.ss // 2, 1) < 0.5))                   # their lit left edges
    c.mul(0.78, slm * np.clip((Y - 24) / 9, 0, 1))
    c.over((112, 74, 48), slm * stretch(fbm(c.W, c.H, 30, 2, rng), 0.5, 0.8) * np.clip((Y - 25) / 8, 0, 1) * 0.8)
    c.over((134, 128, 116), slm * np.clip(1 - (Y - 8) / 1.5, 0, 1) * 0.5)   # dust on their tops
    frame = np.clip(c.mask().rect(38, 5, 90, 36).arr() - gm, 0, 1)
    c.over((96, 94, 90), frame)
    c.mul(1.15, frame * (Y < 6))
    # the headlights: rectangular sealed beams in dull bezels
    lamps = ((6, 12, 32, 25), (96, 12, 122, 25))
    for i, (x0, y0, x1, y1) in enumerate(lamps):
        bez = c.mask().rect(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5).arr()
        c.over((88, 86, 82), bez)
        c.mul(0.82, bez * (Y > y1))
        lm = c.mask().rect(x0, y0, x1, y1).arr()
        c.over(ramp(np.clip((Y - y0) / (y1 - y0), 0, 1), [(0, (138, 134, 116)), (1, (112, 106, 88))]), lm)
        flutes = 0.93 + 0.07 * np.cos((X - x0) * 2 * math.pi / 2.2)      # the lens's moulded fluting
        c.mul(flutes, lm)
        c.mul(0.92, lm * (np.abs(Y - (y0 + y1) / 2) < 0.4))
        c.over((92, 84, 68), lm * np.clip((Y - y0 - 6) / 7, 0, 1) * 0.5)  # grime film, thickest low
        c.over((150, 148, 136), lm * np.exp(-((X - x0 - 4) / 2.0) ** 2) * np.clip(1 - (Y - y0) / 6, 0, 1) * 0.25)
        if i == 1:                                                         # cracked, a corner broken out
            brk = c.mask().poly([(x1, y0), (x1 - 9.5, y0), (x1 - 8.0, y0 + 2.2), (x1 - 9.4, y0 + 3.6),
                                 (x1 - 6.2, y0 + 5.0), (x1 - 6.8, y0 + 7.4), (x1 - 3.6, y0 + 7.0),
                                 (x1 - 2.0, y0 + 9.8), (x1, y0 + 8.4)]).arr() * lm
            c.over((76, 74, 70), brk)                                      # the reflector, dull and dusty
            ring = (((X - (x1 - 3)) ** 2 + (Y - (y0 + 3)) ** 2) ** 0.5) % 2.0
            c.mul(0.9 + 0.1 * (ring < 1.0), brk)
            c.over((156, 152, 140), np.clip(dilate(brk, c.ss // 2) - brk, 0, 1) * lm * 0.7)  # the broken edge
            paths = _crack_paths(rng, x1 - 7.0, y0 + 6.0, 2.6, 18, step=(1.4, 2.6), wander=0.3, fork=0.25)
            paths += _crack_paths(rng, x1 - 9.0, y0 + 2.5, 3.4, 10, step=(1.4, 2.4), wander=0.3, fork=0.2, depth=1)
            ck = _crack_mask(c, paths) * lm * (1 - brk)
            c.over((170, 166, 150), ck * 0.7)
    c.over(TRIM['chrome'][0], c.mask().rect(0, 38, w, 46).arr())
    c.over(TRIM['chrome'][1], c.mask().rect(0, 38, w, 39.4).arr() * 0.4)
    c.mul(0.8, c.mask().rect(0, 44.6, w, 46).arr())
    c.mul(0.76 + 0.16 * fbm(c.W, c.H, 40, 2, rng, cy=6), c.mask().rect(0, 38, w, 46).arr())   # milky, pitted
    _plate(c, 46, 39, 82, 47, L['plate'], rng)
    _wear(c, rng, w, h, amount=1.2, rust=0.5)
    _shadow_band(c, w, h)
    return c.result()


@tex(22595, 'truck_awning', kind='sprite')
def truck_awning():
    """The hatch's awning, a sprite slab 64x16: faded red and cream stripes with a scalloped edge."""
    rng = R(22595)
    c = Canvas(64, 16)
    for i in range(8):
        c.over(TRUCK_RED if i % 2 == 0 else (198, 188, 158), c.mask().rect(i * 8, 0, i * 8 + 8, 12).arr())
    sc = c.mask()
    for i in range(8):
        sc.ellipse(i * 8, 9, i * 8 + 8, 15)
    c.over(TRUCK_RED, sc.arr() * c.mask().rect(0, 9, 64, 16).arr())
    _dirt(c, rng, 0.5, 0.85, 0.35, 4)
    return c.result()
