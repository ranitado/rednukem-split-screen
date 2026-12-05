# Garage B1 and the cinema lobby's ceiling, tiles 22440-22454: a garage ceiling with sprinkler pipe, conduit and a
# cable tray; section pillars A, B, C; EXIT, RESERVED (MR. FRYE) and ELEVATORS signs; a pay station; an oil
# stain; the lobby's burgundy and gold coffered ceiling and its deco lights.  Original art for this project.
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
    """A hanging garage sign, 64x32: EXIT and an arrow on green, TO STREET below; years of exhaust and damp:
    the green sun-faded and chalky, the white gone grey, enamel chipped to rust at the edges and the hanger
    holes, rust running down, soot along the top."""
    from tex_remake import wash, streaks, rust_runs, nz, _dirt_soft
    w, h = 64, 32
    rng = R(444)
    c = Canvas(w, h, bg=(44, 100, 64))
    c.mul(0.9 + 0.2 * fbm(c.W, c.H, 6, 2, rng))
    wh = (206, 206, 196)
    rect(c, wh, 1, 1, 63, 2)
    rect(c, wh, 1, 30, 63, 31)
    rect(c, wh, 1, 1, 2, 31)
    rect(c, wh, 62, 1, 63, 31)
    draw_text(c, 'EXIT', 26, 5, 1.1, 1.3, (214, 214, 204), width=2.0, align='center')
    _arrow(c, 52, 12, 1, (214, 214, 204), 1.3)
    ptext(c, 'TO STREET', 32, 22, (186, 196, 182), align='center')
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    edge = np.clip(1 - np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) / 3.0, 0, 1)
    chip = (nz(c, 28, 3, rng) > 0.62).astype(float) * edge
    for hx in (8, 56):
        chip = np.maximum(chip, c.mask().circle(hx, 3.5, 2.0).arr() * (nz(c, 28, 3, rng) > 0.45))
    c.over((110, 74, 48), chip)
    for hx in (8, 56):
        circ(c, (30, 26, 24), hx, 3.5, 0.9)
    rust_runs(c, rng, [(8, 4.5), (56, 4.5), (2, 30), (62, 30)], length=9, k=0.45, width=0.7)
    wash(c, 0.3 * (0.6 + 0.6 * nz(c, 3, 2, rng)), (160, 168, 156))
    streaks(c, rng, 0.35, 20, colour=(0.72, 0.7, 0.64), top=0)
    c.mul(1 - 0.3 * np.clip(1 - Y / 6, 0, 1) * (0.6 + 0.4 * nz(c, 10, 2, rng)))  # exhaust soot along the top
    _dirt_soft(c, rng, 0.3, 5)
    _dirt(c, rng, 0.62, 0.9, 0.25)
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


# ------------------------------------------------------------------------------------------------ exit and floor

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
