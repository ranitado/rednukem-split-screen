# Garage B1 and the cinema lobby's ceiling, tiles 22440-22454: a garage ceiling with sprinkler pipe, conduit and a
# cable tray; section pillars A, B, C; EXIT, RESERVED (MR. FRYE) and ELEVATORS signs; a red 1960s roadster
# (Ferris Bueller's Day Off: plate NRVOUS) as four car views; a pay station; an oil stain; the lobby's burgundy and
# gold coffered ceiling and its deco lights.  Original art for this project.
#   python make_textures.py 22440 22441 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts

STEEL, STEEL_D, STEEL_L = (150, 156, 164), (90, 96, 104), (206, 212, 220)
GOLD, GOLD_D, GOLD_L = (200, 160, 60), (130, 96, 30), (250, 220, 120)
HAZ_Y, HAZ_K = (214, 180, 40), (30, 28, 26)


def _concrete(w, h, seed, lo=(84, 82, 78), hi=(118, 114, 108)):
    rng = R(seed)
    return ramp(fbm(w, h, 4, 4, rng), [(0, lo), (1, hi)])


# ------------------------------------------------------------------------------------------------ garage
@tex(22440, 'garage_ceiling')
def garage_ceiling():
    """B1's ceiling slab, 64x128 (1024 x 2048 units), seamless: form-board concrete under a red sprinkler main with
    heads, a grey conduit and a ladder cable tray, all running along x."""
    w, h = 64, 128
    rng = R(440)
    c = Canvas(w, h, bg=_concrete(w, h, 440, (70, 68, 64), (100, 96, 90)))
    for y in range(0, h, 16):
        rect(c, (56, 54, 50), 0, y, w, y + 0.8, 0.6)
    # sprinkler main, its hangers and two heads per tile
    rect(c, (30, 26, 24), 0, 21, w, 26, 0.35)                 # its shadow on the slab
    rect(c, (150, 30, 26), 0, 18, w, 23)
    rect(c, (200, 70, 60), 0, 18.6, w, 19.6)
    rect(c, (100, 20, 18), 0, 22, w, 23)
    for x in (8, 40):
        rect(c, (60, 60, 64), x - 0.6, 14, x + 0.6, 18)
        rect(c, (170, 150, 60), x + 14, 22.4, x + 18, 25.6)
        circ(c, (200, 180, 90), x + 16, 25.6, 1.4)
    # conduit
    rect(c, (30, 26, 24), 0, 37, w, 39, 0.3)
    rect(c, (150, 152, 156), 0, 35, w, 37)
    rect(c, (200, 202, 206), 0, 35, w, 35.6)
    for x in (20, 52):
        rect(c, (110, 112, 116), x, 34.4, x + 2, 37.6)
    # cable tray: rails and rungs, cables in it
    rect(c, (30, 26, 24), 0, 56, w, 64, 0.3)
    for y in (52, 60):
        rect(c, (120, 124, 130), 0, y, w, y + 1.4)
    for x in range(2, w, 6):
        rect(c, (100, 104, 110), x, 53.4, x + 1.2, 60)
    for k, colr in enumerate(((30, 30, 34), (40, 40, 120), (30, 30, 34), (140, 40, 30))):
        rect(c, colr, 0, 54.2 + k * 1.4, w, 55.2 + k * 1.4)
    _dirt(c, rng, 0.6, 0.9, 0.2, 4)
    return c.result()


def _pillar(letter, colr, seed):
    """A section pillar face, 32x128 (256 x 1024 units, bottom-aligned; the top 16 rows are above the ceiling):
    concrete, a coloured band with the section letter in a white disc, B1 below it, a hazard band at the foot."""
    w, h = 32, 128
    rng = R(seed)
    c = Canvas(w, h, bg=_concrete(w, h, seed, (98, 96, 92), (132, 128, 122)))
    rect(c, colr, 0, 40, w, 74)
    rect(c, tuple(int(v * 0.7) for v in colr), 0, 40, w, 41.2)
    rect(c, tuple(int(v * 0.7) for v in colr), 0, 72.8, w, 74)
    circ(c, (240, 240, 236), 16, 54, 10)
    draw_text(c, letter, 16, 47.5, 1.4, 1.6, colr, width=2.6, align='center')
    ptext(c, 'B1', 16, 66.4, (240, 240, 236), align='center')
    m = c.mask().rect(0, 104, w, 128).arr()
    yel = c.mask()
    for k in range(-4, 8):
        x0 = k * 8
        yel.poly([(x0, 128), (x0 + 4, 128), (x0 + 28, 104), (x0 + 24, 104)])
    c.over(HAZ_Y, yel.arr() * m)
    stripes = c.mask()
    for k in range(-4, 8):
        x0 = k * 8 + 4
        stripes.poly([(x0, 128), (x0 + 4, 128), (x0 + 28, 104), (x0 + 24, 104)])
    c.over(HAZ_K, stripes.arr() * m)
    rect(c, (60, 56, 50), 0, 103, w, 104.2)
    _dirt(c, rng, 0.6, 0.9, 0.24, 4)
    return c.result()


@tex(22441, 'pillar_a')
def pillar_a():
    """Section A pillar (red)."""
    return _pillar('A', (190, 40, 36), 441)


@tex(22442, 'pillar_b')
def pillar_b():
    """Section B pillar (blue)."""
    return _pillar('B', (40, 90, 180), 442)


@tex(22443, 'pillar_c')
def pillar_c():
    """Section C pillar (green)."""
    return _pillar('C', (40, 140, 70), 443)


def _arrow(c, x, y, d, colr, s=1.0):
    """A chunky arrow centred at x, y pointing right (d=1), left (-1) or up (d=0)."""
    if d == 0:
        poly(c, colr, [(x, y - 5 * s), (x + 4 * s, y - 1 * s), (x + 1.6 * s, y - 1 * s), (x + 1.6 * s, y + 5 * s),
                       (x - 1.6 * s, y + 5 * s), (x - 1.6 * s, y - 1 * s), (x - 4 * s, y - 1 * s)])
    else:
        poly(c, colr, [(x + 5 * s * d, y), (x + 1 * s * d, y - 4 * s), (x + 1 * s * d, y - 1.6 * s),
                       (x - 5 * s * d, y - 1.6 * s), (x - 5 * s * d, y + 1.6 * s), (x + 1 * s * d, y + 1.6 * s),
                       (x + 1 * s * d, y + 4 * s)])


@tex(22444, 'sign_exit_garage', kind='sign')
def sign_exit_garage():
    """A hanging garage sign, 64x32: EXIT and an arrow on green, TO STREET below."""
    w, h = 64, 32
    rng = R(444)
    c = Canvas(w, h, bg=(30, 120, 60))
    rect(c, (240, 240, 236), 1, 1, 63, 2)
    rect(c, (240, 240, 236), 1, 30, 63, 31)
    rect(c, (240, 240, 236), 1, 1, 2, 31)
    rect(c, (240, 240, 236), 62, 1, 63, 31)
    draw_text(c, 'EXIT', 26, 5, 1.1, 1.3, (255, 255, 255), width=2.0, align='center')
    _arrow(c, 52, 12, 1, (255, 255, 255), 1.3)
    ptext(c, 'TO STREET', 32, 22, (220, 240, 220), align='center')
    _dirt(c, rng, 0.66, 0.92, 0.14)
    return c.result()


@tex(22445, 'sign_reserved_frye', kind='sign')
def sign_reserved_frye():
    """A bay sign, 64x32: RESERVED in red over MR. FRYE (Ferris Bueller's Day Off), a no-parking roundel."""
    w, h = 64, 32
    rng = R(445)
    c = Canvas(w, h, bg=(236, 236, 230))
    rect(c, (40, 60, 140), 0, 0, w, 2)
    rect(c, (40, 60, 140), 0, 30, w, 32)
    draw_text(c, 'RESERVED', 36, 5, 0.75, 1.1, (190, 30, 30), width=1.5, align='center')
    ptext(c, 'MR. FRYE', 36, 19, (30, 40, 90), align='center')
    circ(c, (190, 30, 30), 8, 16, 6)
    circ(c, (40, 60, 140), 8, 16, 4.6)
    line(c, (190, 30, 30), [(4.4, 12.4), (11.6, 19.6)], 1.4)
    _dirt(c, rng, 0.66, 0.92, 0.16)
    return c.result()


@tex(22454, 'sign_elevators', kind='sign')
def sign_elevators():
    """Over the lift lobby's doors, 64x32: ELEVATORS - TO MALL with an up arrow, white on navy."""
    w, h = 64, 32
    rng = R(454)
    c = Canvas(w, h, bg=(26, 36, 80))
    rect(c, (240, 240, 236), 1, 1, 63, 2)
    rect(c, (240, 240, 236), 1, 30, 63, 31)
    draw_text(c, 'ELEVATORS', 37, 5, 0.7, 1.1, (255, 255, 255), width=1.5, align='center')
    ptext(c, 'TO MALL', 37, 20, (250, 210, 60), align='center')
    _arrow(c, 8, 16, 0, (250, 210, 60), 1.4)
    _dirt(c, rng, 0.66, 0.92, 0.14)
    return c.result()


# ------------------------------------------------------------------------------------------------ the roadster
RED, RED_D, RED_L = (176, 22, 20), (110, 12, 12), (226, 70, 60)
CHROME, CHROME_L = (176, 178, 186), (236, 236, 240)
TAN = (196, 156, 104)


def _wheel(c, x, y, r):
    circ(c, (20, 20, 22), x, y, r)
    circ(c, CHROME, x, y, r * 0.66)
    for k in range(12):                                        # wire spokes
        a = k * math.pi / 6
        line(c, (110, 112, 118), [(x, y), (x + r * 0.62 * math.cos(a), y + r * 0.62 * math.sin(a))], 0.4)
    circ(c, CHROME_L, x, y, r * 0.22)
    rect(c, CHROME_L, x - r * 0.42, y - 0.4, x + r * 0.42, y + 0.4)    # the knock-off


@tex(22446, 'car_roadster_side', kind='sprite')
def car_roadster_side():
    """A red 1960s roadster in profile, 128x40, front at the right: long bonnet, low windscreen, tan seats, wire
    wheels, a side vent behind the front wheel, chrome bumpers."""
    w, h = 128, 40
    rng = R(446)
    c = Canvas(w, h)
    body = [(3, 27), (6, 23.6), (20, 22.4), (44, 22), (60, 21.6), (100, 22.2), (118, 23.4), (125, 26), (125.6, 30),
            (123, 34), (4, 34), (2.6, 30)]
    poly(c, RED, body)
    for (x, r) in ((26, 7.6), (101, 7.6)):                     # wheel arches
        circ(c, (18, 16, 16), x, 33, r)
    rect(c, RED_L, 8, 23, 120, 24.2)                           # the shoulder catching the light
    line(c, RED_D, [(4, 30.6), (124, 30.6)], 0.6)
    # cockpit: windscreen, seat backs, the dash
    poly(c, (60, 64, 70), [(66, 22), (70, 12.6), (71.4, 12.6), (68.6, 22)])
    poly(c, (130, 160, 190), [(68.6, 21.6), (71.4, 13.4), (74, 13.4), (72, 21.6)], 0.55)
    rect(c, CHROME, 66.6, 12.2, 74.4, 13.2)
    rrect(c, TAN, 44, 15, 50, 22.4, 1.6)
    rrect(c, TAN, 52, 16, 58, 22.4, 1.6)
    rect(c, (30, 20, 16), 60, 19.6, 66, 22)
    circ(c, (30, 30, 34), 63.5, 18.6, 2.4)                     # the wheel's rim
    # door, handle, vent, lamps, bumpers
    line(c, RED_D, [(50, 22.6), (50, 31)], 0.5)
    line(c, RED_D, [(74, 22.6), (74, 31)], 0.5)
    rect(c, CHROME_L, 68, 24.6, 71.4, 25.4)
    for k in range(3):
        rect(c, (40, 10, 10), 82 + k * 2.4, 25, 83.4 + k * 2.4, 29)
    ell(c, (250, 246, 220), 118, 23.6, 124, 27)
    ell(c, (200, 30, 26), 2.6, 25, 6, 28)
    rect(c, CHROME, 116, 30, 127, 31.6)
    rect(c, CHROME, 1, 30, 10, 31.6)
    for (x, r) in ((26, 6.2), (101, 6.2)):
        _wheel(c, x, 33, r)
    _dirt(c, rng, 0.7, 0.94, 0.08, 4)
    return px_outline(hard_alpha(c.result()), (30, 6, 6))


@tex(22447, 'car_roadster_front', kind='sprite')
def car_roadster_front():
    """The roadster from the front, 64x40: an oval mesh grille, covered headlamps, bumperettes, the windscreen."""
    w, h = 64, 40
    rng = R(447)
    c = Canvas(w, h)
    rect(c, (18, 16, 16), 6, 30, 13, 39)                       # tyres
    rect(c, (18, 16, 16), 51, 30, 58, 39)
    poly(c, (60, 64, 70), [(14, 22), (18, 12), (46, 12), (50, 22)])
    poly(c, (130, 160, 190), [(16, 21.4), (19.4, 13.4), (44.6, 13.4), (48, 21.4)], 0.5)
    rect(c, CHROME, 17.6, 11.6, 46.4, 12.8)
    poly(c, RED, [(4, 26), (10, 21.6), (54, 21.6), (60, 26), (60, 33), (4, 33)])
    rect(c, RED_L, 10, 22, 54, 23)
    ell(c, (24, 20, 20), 22, 25, 42, 33)
    for x in range(23, 42, 2):                                 # the egg-crate
        line(c, (90, 90, 96), [(x, 25.4), (x, 32.6)], 0.4)
    for y in (27, 29, 31):
        line(c, (90, 90, 96), [(22.4, y), (41.6, y)], 0.4)
    for x in (10, 54):
        ell(c, (250, 246, 220), x - 4, 23.6, x + 4, 28.6)
        ell(c, (180, 200, 220), x - 3, 24.2, x + 1, 26.4, 0.6)
    rect(c, CHROME, 6, 31, 20, 33)
    rect(c, CHROME, 44, 31, 58, 33)
    _dirt(c, rng, 0.7, 0.94, 0.08, 4)
    return px_outline(hard_alpha(c.result()), (30, 6, 6))


@tex(22448, 'car_roadster_rear', kind='sprite')
def car_roadster_rear():
    """The roadster from behind, 64x40: twin round tail lamps each side, the boot, the plate NRVOUS (Ferris
    Bueller's Day Off), a chrome bumper and twin exhausts."""
    w, h = 64, 40
    rng = R(448)
    c = Canvas(w, h)
    rect(c, (18, 16, 16), 6, 30, 13, 39)
    rect(c, (18, 16, 16), 51, 30, 58, 39)
    poly(c, (60, 64, 70), [(16, 22), (19, 15), (45, 15), (48, 22)], 0.8)
    rrect(c, TAN, 20, 16, 30, 22.4, 1.6)
    rrect(c, TAN, 34, 16, 44, 22.4, 1.6)
    poly(c, RED, [(4, 27), (9, 21.6), (55, 21.6), (60, 27), (60, 34), (4, 34)])
    rect(c, RED_L, 9, 22, 55, 23)
    line(c, RED_D, [(18, 24), (46, 24)], 0.5)
    for x in (9, 15, 49, 55):
        circ(c, (200, 30, 26), x, 27, 2.4)
        circ(c, (240, 90, 80), x - 0.6, 26.4, 0.8)
    rect(c, (30, 30, 34), 17, 25.4, 47, 32.6)                  # the plate
    rect(c, (240, 236, 210), 18, 26, 46, 32)
    ptext(c, 'NRVOUS', 32, 26.6, (30, 30, 80), align='center')
    rect(c, CHROME, 4, 32.8, 60, 34.4)
    for x in (24, 40):
        rect(c, CHROME, x - 1.6, 34.4, x + 1.6, 36)
        circ(c, (20, 20, 22), x, 35.2, 0.8)
    _dirt(c, rng, 0.7, 0.94, 0.08, 4)
    return px_outline(hard_alpha(c.result()), (30, 6, 6))


@tex(22449, 'car_roadster_top', kind='sprite')
def car_roadster_top():
    """The roadster from above, 64x128, front at the top (the map keeps it as the invisible lid's size)."""
    w, h = 64, 128
    c = Canvas(w, h)
    rrect(c, RED, 6, 4, 58, 124, 14)
    rrect(c, (60, 64, 70), 12, 50, 52, 58, 3)
    rrect(c, TAN, 14, 60, 30, 76, 4)
    rrect(c, TAN, 34, 60, 50, 76, 4)
    rect(c, RED_L, 30, 6, 34, 48)
    return hard_alpha(c.result())


# ------------------------------------------------------------------------------------------------ exit and floor
@tex(22450, 'pay_station', kind='sprite')
def pay_station():
    """The exit's pay station, 32x64: a yellow pillar box with PAY HERE, a lit screen, a ticket slot, buttons."""
    w, h = 32, 64
    rng = R(450)
    c = Canvas(w, h)
    rect(c, (60, 60, 64), 8, 58, 24, 64)
    rrect(c, (226, 186, 40), 4, 4, 28, 60, 3)
    rect(c, (150, 120, 20), 4, 56, 28, 60)
    rect(c, (30, 30, 34), 4, 4, 28, 17)
    ptext(c, 'PAY', 16, 5, (250, 230, 120), align='center')
    ptext(c, 'HERE', 16, 11, (250, 230, 120), align='center')
    rect(c, (30, 40, 30), 8, 18.6, 24, 24.6)
    m = c.mask().rect(8, 18.6, 24, 24.6).arr()
    glow(c, m, (120, 255, 140), 2, 0.5)
    ptext(c, '$3', 16, 19.4, (140, 255, 150), align='center')
    rect(c, (30, 30, 34), 9, 27, 23, 29)                       # the ticket slot
    rect(c, (240, 240, 236), 13, 26, 19, 27.4)
    for r in range(3):
        for k in range(3):
            rect(c, (60, 60, 64), 10 + k * 4.4, 32 + r * 4, 12.6 + k * 4.4, 34.4 + r * 4)
    rect(c, (30, 30, 34), 9, 46, 23, 50)                       # the coin and card mouths
    rect(c, (200, 40, 30), 12, 52, 20, 54)
    _dirt(c, rng, 0.66, 0.92, 0.16, 4)
    return px_outline(hard_alpha(c.result()), (30, 26, 14))


@tex(22451, 'oil_stain', kind='sprite')
def oil_stain():
    """An oil stain for the floor, 64x64 (drawn flat): a dark blotch with drips and a faint rainbow sheen."""
    w, h = 64, 64
    rng = R(451)
    c = Canvas(w, h)
    n = fbm(w, h, 3, 3, rng)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - 32) / 26.0, (yy - 32) / 20.0)
    m = np.clip((1.0 - d) * 2.2 + (n - 0.5) * 1.6, 0, 1)
    sheen = ramp(fbm(w, h, 2, 2, R(452)), [(0, (40, 30, 60)), (0.5, (30, 50, 40)), (1, (60, 46, 24))])
    base = np.ones((h, w, 3)) * col((16, 14, 14))
    rgb = mix(base, sheen, np.clip(m - 0.6, 0, 1) * 0.8)
    big = np.repeat(np.repeat(m, c.ss, 0), c.ss, 1)
    c.over(rgb, big)
    for (x, y, r) in ((10, 16, 3), (54, 48, 2.4), (50, 12, 2), (8, 50, 1.6)):
        circ(c, (16, 14, 14), x, y, r)
    out = c.result()
    out[..., 3] = np.where(out[..., 3] >= 100, 255, 0)
    return out


# ------------------------------------------------------------------------------------------------ cinema lobby
@tex(22452, 'deco_ceiling')
def deco_ceiling():
    """STARLIGHT 6's lobby ceiling, 64x64 (1024 units), seamless: four deep burgundy coffers in a gold grid, a gold
    star in each."""
    w, h = 64, 64
    rng = R(452)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (70, 12, 26)), (1, (96, 22, 38))]))
    for k in (0, 32):
        rect(c, GOLD_D, k, 0, k + 3, h)
        rect(c, GOLD_D, 0, k, w, k + 3)
        rect(c, GOLD, k + 0.6, 0, k + 2.4, h)
        rect(c, GOLD, 0, k + 0.6, w, k + 2.4)
    for cx in (17.5, 49.5):
        for cy in (17.5, 49.5):
            rect(c, (50, 8, 18), cx - 11, cy - 11, cx + 11, cy - 10)      # the coffer's shaded upper lip
            rect(c, (50, 8, 18), cx - 11, cy - 11, cx - 10, cy + 11)
            rect(c, (120, 36, 50), cx - 11, cy + 10, cx + 11, cy + 11)
            poly(c, GOLD_L, star_pts(cx, cy, 3.4, 1.4))
    _dirt(c, rng, 0.7, 0.94, 0.08, 4)
    return c.result()


@tex(22453, 'deco_light')
def deco_light():
    """A lobby ceiling light, 64x64 (512 units): a round frosted glow in a gold sunburst frame on burgundy."""
    w, h = 64, 64
    rng = R(453)
    c = Canvas(w, h, bg=(80, 16, 30))
    for k in range(24):
        a = k * math.pi / 12
        line(c, GOLD, [(32, 32), (32 + 31 * math.cos(a), 32 + 31 * math.sin(a))], 1.2)
    circ(c, GOLD_D, 32, 32, 21)
    circ(c, GOLD_L, 32, 32, 19)
    m = c.mask().circle(32, 32, 17).arr()
    glow(c, m, (255, 230, 170), 4, 0.6)
    circ(c, (255, 244, 214), 32, 32, 17)
    circ(c, (255, 255, 240), 32, 32, 10)
    rect(c, GOLD_D, 0, 0, w, 1)
    rect(c, GOLD_D, 0, 63, w, 64)
    rect(c, GOLD_D, 0, 0, 1, h)
    rect(c, GOLD_D, 63, 0, 64, h)
    _dirt(c, rng, 0.8, 0.96, 0.05, 4)
    return c.result()


for _t in range(22440, 22455):
    NCOL[_t] = 32
