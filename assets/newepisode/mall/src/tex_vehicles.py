# Vehicle liveries for the sector-built cars of the overhaul (round 1), tiles 22500-22609.
# Each car is a body block (floor to beltline) with a cabin on top (mapkit.recipes.car3d); these are the flat
# faces of that block as the player sees them: the two sides (lettering reads right on both), the front and the
# tail in two halves each (the body's ends have a vertex in the middle), and the top (hood, trunk and roof).
# Drawn procedurally, no ROM pixels; they go through the overhaul grade like every texture.
#
# Layout of one livery, base B:  B+0 right side (tail at the left), B+1 left side (nose at the left),
#   B+2 / B+3 front, viewer's left / right half, B+4 / B+5 tail, viewer's left / right half, B+6 top.
# Side 256x64 = a 2048-long body, floor to beltline (7680 z = 480 units); front and tail halves 64x64 = 432 units.
import math

import numpy as np

from make_textures import tex, R, _dirt
from texlib import *  # noqa: F401,F403

SW, SH = 256, 64                         # side image
# wheel arches: wheels at 384 from the tail and 416 from the nose of a 2048 car, radius 159 units
ARCH_X = (48.0, 204.0)
ARCH_Y, ARCH_RX, ARCH_RY = 42.8, 21.5, 23.0

LIV = {
    'red': dict(paint=(146, 42, 36), trim='chrome', seed=22500, plate='3RD 557'),
    'blue': dict(paint=(52, 78, 126), trim='black', seed=22510, plate='DKN 064'),
    'white': dict(paint=(184, 180, 168), trim='black', seed=22520, plate='LA 2391'),
    'police': dict(paint=(28, 28, 32), door=(206, 204, 196), trim='black', seed=22530, plate='E 4471',
                   text='POLICE'),
    'mallcop': dict(paint=(190, 188, 180), band=(42, 66, 124), trim='black', seed=22540, plate='MALL 07',
                    text='MALL SECURITY'),
    'burned': dict(paint=(40, 36, 34), burned=True, trim='rust', seed=22550, plate=None),
    'silver': dict(paint=(160, 162, 166), brushed=True, trim='dark', seed=22560, plate='OUTATIME'),
    'roadster': dict(paint=(152, 30, 28), trim='chrome', seed=22570, plate='NRVOUS'),
    'pickup': dict(paint=(84, 104, 98), paint2=(168, 158, 134), rust=0.55, trim='chrome', seed=22580,
                   plate='HCK 112'),
}
BASE = {k: 22500 + 10 * i for i, k in enumerate(LIV)}
TRIM = {'chrome': ((150, 150, 156), (216, 216, 222)), 'black': ((30, 30, 34), (66, 66, 72)),
        'rust': ((84, 48, 28), (116, 70, 40)), 'dark': ((46, 48, 52), (86, 88, 94))}


# ------------------------------------------------------------------------------ paint and wear

def _paint(L, w, h, rng, two_tone_row=None):
    """Body paint: the base colour with a soft sheen, sun-fading toward the top, and dust settling low."""
    p = col(L['paint'])
    rgb = p * (0.9 + 0.16 * fbm(w, h, 3, 3, rng))[..., None] * np.ones((h, w, 1))
    if L.get('brushed'):
        rgb *= (0.9 + 0.14 * fbm(w, h, 1, 3, rng, cy=max(2, h // 2)))[..., None]
    if two_tone_row is not None and L.get('paint2'):
        top = (np.arange(h) < two_tone_row)[:, None]
        rgb = np.where(top[..., None], col(L['paint2']) * (0.9 + 0.12 * fbm(w, h, 3, 2, rng))[..., None], rgb)
    yy = np.arange(h)[:, None] / max(1, h - 1)
    fade = np.clip(1 - yy * 1.4, 0, 1) * 0.18                          # sun-faded shoulders
    rgb = mix(rgb, col((176, 172, 164)), np.broadcast_to(fade, (h, w)))
    dust = np.clip((yy - 0.45) * 1.6, 0, 1) * (0.35 + 0.4 * fbm(w, h, 6, 3, rng))
    rgb = mix(rgb, col((112, 100, 84)), dust * 0.55)
    return rgb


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


def _wear(c, rng, w, h, amount=1.0, rust=0.3):
    """Scratches, rust bubbles low down, a dent and general grime."""
    for _ in range(int(5 * amount)):
        x0, y0 = rng.uniform(0, w), rng.uniform(4, h * 0.7)
        ln = rng.uniform(8, 30)
        a = rng.uniform(-0.25, 0.25)
        c.over((196, 192, 182), c.mask().line([(x0, y0), (x0 + ln * math.cos(a), y0 + ln * math.sin(a))], 0.5).arr() * 0.35)
    if rust:
        m = c.mask()
        for _ in range(int(14 * rust * amount)):
            x, y = rng.uniform(0, w), rng.uniform(h * 0.55, h * 0.92)
            r = rng.uniform(0.8, 2.4)
            m.ellipse(x - r, y - r * 0.8, x + r, y + r * 0.8)
        mk = m.arr()
        c.over((104, 56, 30), mk * 0.8)
        c.over((66, 34, 20), shift_mask(mk, 0, c.ss) * mk * 0.5)
    _dirt(c, rng, 0.55, 0.85, 0.32 * amount, 5)


def _bevel_h(c, y, x0, x1, light=(1.18,), dark=0.62):
    """A soft horizontal crease: a light row over a dark row (no black line)."""
    c.mul(light[0], c.mask().rect(x0, y - 1, x1, y).arr())
    c.mul(dark, c.mask().rect(x0, y, x1, y + 1).arr())


def _bevel_v(c, x, y0, y1, dark=0.6):
    c.mul(dark, c.mask().rect(x, y0, x + 1, y1).arr())
    c.mul(1.16, c.mask().rect(x + 1, y0, x + 2, y1).arr())


def _plate(c, x0, y0, x1, y1, text, rng):
    if text is None:
        c.over((30, 28, 26), c.mask().rect(x0, y0, x1, y1).arr())
        return
    c.over((44, 44, 46), c.mask().rect(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5).arr())
    c.over((206, 196, 150), c.mask().rect(x0, y0, x1, y1).arr())
    c.mul(0.82 + 0.18 * fbm(c.w, c.h, 6, 2, rng), c.mask().rect(x0, y0, x1, y1).arr())
    import pixfont
    cw = min(1.0, (x1 - x0 - 3) / float(pixfont.text_width(text, 1)))
    chh = (y1 - y0) * 0.6 / 7.0
    draw_text(c, text, (x0 + x1) / 2, y0 + (y1 - y0 - 7 * chh) / 2, cw, chh, (40, 44, 92), width=0.95,
              align='center')


def _shadow_band(c, w, h, rows=4):
    t = np.clip((np.arange(c.H) / c.ss - (h - rows)) / rows, 0, 1)[:, None] * np.ones((1, c.W))
    c.mul(1 - 0.62 * t)


# ------------------------------------------------------------------------------ the faces

def side(L, left=False):
    rng = R(L['seed'] + (1 if left else 0))
    w, h = SW, SH
    burned = L.get('burned')
    c = Canvas(w, h, bg=_burned(w, h, rng) if burned else _paint(L, w, h, rng, two_tone_row=20))
    tr = TRIM[L['trim']]
    if L.get('door'):                                       # police: white doors between the seams
        c.over(_paint(dict(L, paint=L['door']), w, h, R(L['seed'] + 5)), c.mask().rect(74, 0, 172, 50).arr())
    if L.get('band'):
        c.over(col(L['band']) * 0.95, c.mask().rect(0, 17, w, 25).arr())
    # shoulder highlight, crease, trim strip, rocker
    c.mul(1.14, c.mask().rect(0, 0, w, 2).arr())
    _bevel_h(c, 14, 0, w)
    c.over(tr[0], c.mask().rect(0, 27, w, 29).arr())
    c.over(tr[1], c.mask().rect(0, 27, w, 28).arr() * 0.7)
    c.mul(0.72, c.mask().rect(0, 50, w, 58).arr())
    # doors: seams and handles (4-door; the nose is at the right in the right-side image)
    for x in (74, 122, 172):
        _bevel_v(c, x, 0, 50)
    for x in (82, 130):
        c.over(tr[0], c.mask().rect(x, 10, x + 7, 12).arr())
        c.over(tr[1], c.mask().rect(x, 10, x + 7, 11).arr() * 0.6)
    c.over(tuple(v * 0.8 for v in L['paint']), c.mask().circle(28, 9, 2.6).arr())     # fuel door
    _bevel_h(c, 7, 24, 33, light=(1.1,), dark=0.8)
    # lamps at the ends, bumper ends
    c.over((150, 26, 22) if not burned else (24, 20, 18), c.mask().rect(0, 4, 5, 14).arr())
    c.over((200, 60, 40) if not burned else (36, 30, 26), c.mask().rect(0, 5, 3, 9).arr() * 0.8)
    c.over((210, 150, 60) if not burned else (36, 30, 26), c.mask().rect(251, 6, 256, 12).arr())
    for x0, x1 in ((0, 8), (248, 256)):
        c.over(tr[0], c.mask().rect(x0, 30, x1, 38).arr())
        c.over(tr[1], c.mask().rect(x0, 30, x1, 32).arr() * 0.6)
    # wheel arches: the tyre well is dark, a lip of paint round it
    for ax in ARCH_X:
        c.mul(0.7, c.mask().ellipse(ax - ARCH_RX - 2, ARCH_Y - ARCH_RY - 2, ax + ARCH_RX + 2, ARCH_Y + ARCH_RY + 2).arr())
        c.over((14, 13, 13), c.mask().ellipse(ax - ARCH_RX, ARCH_Y - ARCH_RY, ax + ARCH_RX, ARCH_Y + ARCH_RY).arr())
        # mud thrown up behind the wheel
        mud = c.mask()
        back = -1
        for k in range(6):
            mx = ax + back * rng.uniform(ARCH_RX, ARCH_RX + 16)
            my = rng.uniform(36, 56)
            mud.ellipse(mx - 2.5, my - 1, mx + 2.5, my + 1.4)
        c.over((86, 72, 56), mud.arr() * 0.55)
    if left:                                                  # mirror the geometry, not the lettering
        c.rgb = c.rgb[:, ::-1].copy()
        c.a = c.a[:, ::-1].copy()
    # lettering (police, mall security): on the front doors, reading right on both sides
    if L.get('text'):
        txt = L['text']
        cx = 147 if not left else w - 147
        if L.get('door'):
            draw_text(c, txt, cx, 30, 1.0, 1.0, (24, 24, 30), width=1.1, align='center')
        else:
            draw_text(c, txt, w / 2, 33, 0.9, 0.9, col(L['band']) * 0.9, width=1.1, align='center')
        sx = 98 if not left else w - 98                          # star badge on the rear door
        star = [(sx + 5.5 * math.cos(-math.pi / 2 + k * math.pi / 5) * (1 if k % 2 == 0 else 0.45),
                 34 + 5.5 * math.sin(-math.pi / 2 + k * math.pi / 5) * (1 if k % 2 == 0 else 0.45)) for k in range(10)]
        c.over((176, 146, 64), c.mask().poly(star).arr())
    _wear(c, rng, w, h, amount=1.6 if burned else 1.0, rust=0.9 if burned else L.get('rust', 0.3))
    _shadow_band(c, w, h)
    out = c.result()
    return out


def _end(L, front):
    """Front or tail, 128x64, split into two 64x64 halves by the caller."""
    rng = R(L['seed'] + (2 if front else 3))
    w, h = 128, 64
    burned = L.get('burned')
    c = Canvas(w, h, bg=_burned(w, h, rng) if burned else _paint(L, w, h, rng, two_tone_row=20))
    tr = TRIM[L['trim']]
    c.mul(1.14, c.mask().rect(0, 0, w, 2).arr())
    _bevel_h(c, 4, 0, w)
    dead = (16, 14, 14)
    if front:
        for x0 in (6, 96):                                         # headlights (the right one smashed)
            c.over((26, 26, 28), c.mask().rect(x0 - 1, 9, x0 + 27, 23).arr())
            if burned or x0 == 96:
                c.over(dead, c.mask().rect(x0, 10, x0 + 26, 22).arr())
                for k in range(4):
                    a = rng.uniform(0, math.pi)
                    c.over((120, 124, 128), c.mask().line([(x0 + 13, 16), (x0 + 13 + 9 * math.cos(a), 16 + 5 * math.sin(a))], 0.5).arr() * 0.6)
            else:
                c.over((170, 168, 150), c.mask().rect(x0, 10, x0 + 26, 22).arr())
                c.over((222, 220, 196), c.mask().rect(x0 + 3, 12, x0 + 12, 18).arr() * 0.8)
            c.over((176, 112, 44) if not burned else dead, c.mask().rect(x0 + 4, 24, x0 + 22, 27).arr())
        c.over((22, 22, 24), c.mask().rect(36, 10, 92, 27).arr())        # grille
        for y in range(12, 27, 3):
            c.over(tr[1] if not burned else (60, 46, 36), c.mask().rect(37, y, 91, y + 1).arr() * 0.8)
        bump = (30, 40)
        plate = (46, 31, 82, 41)
    else:
        for x0 in (4, 94):                                         # tail lights (the left one cracked)
            c.over((30, 22, 22), c.mask().rect(x0 - 1, 7, x0 + 31, 23).arr())
            c.over((132, 24, 22) if not burned else dead, c.mask().rect(x0, 8, x0 + 30, 22).arr())
            if not burned:
                c.over((200, 200, 196), c.mask().rect(x0 + 20 if x0 < 64 else x0 + 2, 9, x0 + 28 if x0 < 64 else x0 + 10, 15).arr() * 0.7)
                c.over((176, 110, 42), c.mask().rect(x0 + 2 if x0 < 64 else x0 + 20, 16, x0 + 10 if x0 < 64 else x0 + 28, 21).arr() * 0.8)
            if x0 == 4 or burned:
                for k in range(5):
                    a = rng.uniform(0, 2 * math.pi)
                    c.over((40, 20, 18), c.mask().line([(x0 + 15, 15), (x0 + 15 + 10 * math.cos(a), 15 + 6 * math.sin(a))], 0.45).arr() * 0.8)
        c.over((62, 62, 66), c.mask().circle(64, 13, 2.2).arr() * 0.7)  # badge / lock
        c.mul(0.62, c.mask().rect(40, 20, 88, 33).arr())                # plate recess
        bump = (34, 44)
        plate = (46, 21, 82, 31)
        c.over((40, 38, 36), c.mask().ellipse(98, 46, 108, 51).arr())    # exhaust
        c.over((12, 12, 12), c.mask().ellipse(100, 47, 106, 50).arr())
    c.over(tr[0], c.mask().rect(0, bump[0], w, bump[1]).arr())
    c.over(tr[1], c.mask().rect(0, bump[0], w, bump[0] + 2).arr() * 0.6)
    c.mul(0.78, c.mask().rect(0, bump[1] - 2, w, bump[1]).arr())
    _plate(c, *plate, L.get('plate'), rng)
    c.mul(0.7, c.mask().rect(0, 48, w, 58).arr())
    _wear(c, rng, w, h, amount=1.4 if burned else 0.9, rust=0.8 if burned else L.get('rust', 0.25))
    _shadow_band(c, w, h)
    return c.result()


def top(L):
    rng = R(L['seed'] + 6)
    w, h = 64, 64
    if L.get('burned'):
        c = Canvas(w, h, bg=_burned(w, h, rng))
    else:
        rgb = col(L['paint']) * (0.88 + 0.18 * fbm(w, h, 2, 3, rng))[..., None] * np.ones((h, w, 1))
        if L.get('brushed'):
            rgb *= (0.9 + 0.14 * fbm(w, h, 1, 3, rng, cy=32))[..., None]
        c = Canvas(w, h, bg=rgb)
        c.mul(1.2, c.mask().poly([(0, 20), (64, 0), (64, 10), (0, 34)]).arr() * 0.6)   # sheen
        c.over((150, 140, 120), np.broadcast_to(stretch(fbm(c.W, c.H, 4, 4, rng), 0.45, 0.85), (c.H, c.W)) * 0.45)
        leaves = c.mask()
        for _ in range(9):                                        # dead leaves and droppings
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            leaves.ellipse(x - 1.6, y - 0.9, x + 1.6, y + 0.9)
        c.over((86, 64, 36), leaves.arr() * 0.8)
        drops = c.mask()
        for _ in range(5):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            drops.circle(x, y, rng.uniform(0.5, 1.1))
        c.over((206, 204, 196), drops.arr() * 0.8)
    _wear(c, rng, w, h, amount=1.0, rust=0.2 if not L.get('burned') else 0.6)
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


for _n in LIV:
    _register(_n)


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

def _truck_box(left):
    """The box side, 256x80 (2048 long, beltline to roof 6144..16000 z): faded cream with a red band, the
    DUKE DOGS name, a hot dog, the closed serving hatch with its counter, menu boards."""
    rng = R(22590 + left)
    w, h = 256, 80
    base = col((198, 186, 150)) * (0.88 + 0.16 * fbm(w, h, 4, 3, rng))[..., None] * np.ones((h, w, 1))
    c = Canvas(w, h, bg=base)
    c.over((150, 40, 32), c.mask().rect(0, 58, w, 68).arr())
    c.over((206, 164, 60), c.mask().rect(0, 56, w, 58).arr())
    hx = 120 if not left else 32                       # the hatch toward the nose (nose at the right on the right side)
    c.over((88, 86, 82), c.mask().rect(hx, 14, hx + 104, 50).arr())         # roll-up hatch, closed
    for y in range(16, 50, 3):
        c.mul(0.72, c.mask().rect(hx + 1, y, hx + 103, y + 1).arr())
    c.over((140, 136, 128), c.mask().rect(hx - 4, 50, hx + 108, 53).arr())  # counter
    tx = 60 if not left else w - 60
    draw_text(c, 'DUKE', tx, 7, 3.2, 2.3, (176, 40, 32), width=1.25, align='center', shadow=(60, 30, 20), sd=(1, 1))
    draw_text(c, 'DOGS', tx, 25, 3.2, 2.3, (176, 40, 32), width=1.25, align='center', shadow=(60, 30, 20), sd=(1, 1))
    # the hot dog
    bx = tx
    c.over((176, 116, 60), c.mask().ellipse(bx - 26, 42, bx + 26, 52).arr())
    c.over((150, 60, 40), c.mask().ellipse(bx - 30, 44, bx + 30, 49).arr())
    c.over((210, 180, 50), c.mask().line([(bx - 22, 46), (bx - 12, 45), (bx - 2, 47), (bx + 8, 45), (bx + 20, 46)], 0.9).arr())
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
    c.over((150, 40, 32), c.mask().rect(0, 58, 128, 68).arr())
    draw_text(c, 'DUKE DOGS', 32, 26, 0.8, 0.9, (150, 40, 32), width=1.1, align='center')
    _wear(c, rng, 128, 80, amount=1.2, rust=0.5)
    return c.result()


@tex(22593, 'truck_cab_side', kind='sign')
def truck_cab_side():
    """The cab's door below the window, 64x64 (a 384-long cab, beltline 6144..floor), red with a step."""
    L = dict(paint=(150, 42, 34), trim='chrome', seed=22593)
    rng = R(22593)
    c = Canvas(64, 64, bg=_paint(L, 64, 64, rng))
    _bevel_v(c, 6, 0, 46)
    _bevel_v(c, 56, 0, 46)
    c.over(TRIM['chrome'][0], c.mask().rect(14, 10, 22, 12).arr())
    c.over((24, 24, 26), c.mask().rect(0, 46, 64, 54).arr())                 # step
    _wear(c, rng, 64, 64, amount=1.1, rust=0.5)
    _shadow_band(c, 64, 64)
    return c.result()


@tex(22594, 'truck_front', kind='sign')
def truck_front():
    """The truck's nose, 128x64: a tall chrome grille, round headlights, bumper with the plate."""
    L = dict(paint=(150, 42, 34), trim='chrome', seed=22594, plate='DOGS 1')
    rng = R(22594)
    c = Canvas(128, 64, bg=_paint(L, 128, 64, rng))
    c.over((30, 30, 32), c.mask().rect(40, 6, 88, 34).arr())
    for x in range(42, 88, 4):
        c.over((180, 180, 186), c.mask().rect(x, 7, x + 2, 33).arr() * 0.8)
    for cx in (18, 110):
        c.over((26, 26, 28), c.mask().circle(cx, 18, 9).arr())
        c.over((176, 172, 150) if cx == 18 else (18, 16, 16), c.mask().circle(cx, 18, 7).arr())
    c.over(TRIM['chrome'][0], c.mask().rect(0, 38, 128, 46).arr())
    _plate(c, 46, 39, 82, 47, L['plate'], rng)
    _wear(c, rng, 128, 64, amount=1.0, rust=0.4)
    _shadow_band(c, 128, 64)
    return c.result()


@tex(22595, 'truck_awning', kind='sprite')
def truck_awning():
    """The hatch's awning, a sprite slab 64x16: faded red and cream stripes with a scalloped edge."""
    rng = R(22595)
    c = Canvas(64, 16)
    for i in range(8):
        c.over((156, 46, 36) if i % 2 == 0 else (206, 196, 162), c.mask().rect(i * 8, 0, i * 8 + 8, 12).arr())
    sc = c.mask()
    for i in range(8):
        sc.ellipse(i * 8, 9, i * 8 + 8, 15)
    c.over((156, 46, 36), sc.arr() * c.mask().rect(0, 9, 64, 16).arr())
    _dirt(c, rng, 0.5, 0.85, 0.35, 4)
    return c.result()
