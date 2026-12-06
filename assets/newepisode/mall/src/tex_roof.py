# The roof and the front sign, tiles 22460-22464: a water tower on stilts, the HVAC hut's sheet-metal wall, two
# spray-paint tags (WOLVERINES! from Red Dawn; THEY LIVE / WE SLEEP from They Live), and a gooseneck lamp for the
# STARLIGHT sign over the entrance.  Original art for this project.
#   python make_textures.py 22460 22461 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, blur

RUST, RUST_D, RUST_L = (130, 62, 36), (84, 38, 22), (176, 98, 60)
TANK, TANK_D, TANK_L = (150, 168, 176), (96, 110, 120), (196, 210, 216)


@tex(22460, 'water_tower', kind='sprite')
def water_tower():
    """The roof's water tower, 128x256 (a face sprite): a steel tank with a cone roof and a finial, STARLIGHT
    in faded red, a catwalk with a railing, four splayed rust-red legs with cross braces and a ladder."""
    w, h = 128, 256
    rng = R(460)
    c = Canvas(w, h)
    # legs (back pair thinner and darker, then the front pair) and their X braces
    for (xt, xb, wd, colr) in ((44, 36, 3.0, RUST_D), (84, 92, 3.0, RUST_D), (28, 14, 4.4, RUST), (100, 114, 4.4, RUST)):
        line(c, colr, [(xt, 150), (xb, 254)], wd)
    for (y0, y1) in ((158, 190), (190, 222), (222, 252)):
        def lx(y, xt, xb):
            return xt + (xb - xt) * (y - 150) / 104.0
        line(c, RUST_D, [(lx(y0, 28, 14), y0), (lx(y1, 100, 114), y1)], 1.6)
        line(c, RUST_D, [(lx(y0, 100, 114), y0), (lx(y1, 28, 14), y1)], 1.6)
        line(c, RUST, [(lx(y1, 28, 14), y1), (lx(y1, 100, 114), y1)], 2.0)
    for (x, y) in ((14, 254), (114, 254), (36, 254), (92, 254)):         # footings
        rect(c, (110, 108, 104), x - 5, 250, x + 5, 256)
    # ladder up the right front leg to the catwalk
    for x in (104, 110):
        line(c, (70, 70, 74), [(x, 146), (x + 6, 252)], 1.2)
    for y in range(152, 252, 6):
        t = (y - 146) / 106.0
        line(c, (70, 70, 74), [(104 + 6 * t, y), (110 + 6 * t, y)], 1.0)
    # the tank: a cylinder with shading across, plate seams and rivets, rust streaks
    x0, x1, yt, yb = 16, 112, 60, 142
    xx = np.arange(w)
    shade_k = np.clip(1.0 - np.abs((xx - 52) / 60.0) ** 1.6, 0.25, 1.0)
    body = np.zeros((h, w, 3))
    for k in range(3):
        body[..., k] = (TANK_D[k] + (TANK_L[k] - TANK_D[k]) * shade_k)[None, :]
    body *= (0.9 + 0.2 * fbm(w, h, 4, 4, rng))[..., None]
    m = c.mask().rect(x0, yt, x1, yb).arr()
    c.over(body, m)
    ell(c, TANK_D, x0, yb - 6, x1, yb + 6)                                # the rounded bottom
    rect(c, TANK, x0, yb - 6, x1, yb)
    for y in (82, 104, 126):
        rect(c, TANK_D, x0, y, x1, y + 0.8, 0.8)
        for x in range(x0 + 4, x1, 8):
            rect(c, TANK_L, x, y - 1.6, x + 0.8, y - 0.8, 0.8)
    for x in (40, 64, 88):
        rect(c, TANK_D, x, yt, x + 0.8, yb, 0.5)
    # STARLIGHT, faded paint over the middle plates
    draw_text(c, 'STARLIGHT', 64, 87, 1.6, 1.9, (176, 50, 46), width=1.5, align='center', alpha=0.85)
    for x in (24, 47, 71, 95):                                            # rust runs under the rivets
        rect(c, RUST, x, 104 + rng.random() * 4, x + 1.4, 120 + rng.random() * 12, 0.55)
    # cone roof, finial, the catwalk and its railing
    poly(c, TANK_D, [(10, 62), (64, 26), (118, 62)])
    poly(c, TANK, [(14, 60), (64, 30), (64, 60)])
    poly(c, (120, 136, 144), [(64, 30), (114, 60), (64, 60)])
    rect(c, TANK_D, 10, 60, 118, 63)
    rect(c, (60, 60, 64), 63, 16, 65, 30)
    circ(c, (200, 40, 30), 64, 15, 2.2)                                    # the aircraft warning light
    rect(c, (70, 70, 74), 6, 142, 122, 146)                                # catwalk
    rect(c, (110, 110, 116), 6, 142, 122, 143)
    rect(c, (70, 70, 74), 6, 132, 122, 133.4)                              # railing
    for x in range(6, 124, 10):
        rect(c, (70, 70, 74), x, 132, x + 1.2, 142)
    _dirt(c, rng, 0.62, 0.92, 0.18, 4)
    return px_outline(hard_alpha(c.result()), (24, 22, 22))


@tex(22461, 'hvac_wall')
def hvac_wall():
    """The roof's HVAC hut, 128x64 wall (1024 x 512 units, bottom-aligned): ribbed grey sheet metal, a steel door
    with a DANGER - HIGH VOLTAGE plate, an intake louvre, HVAC 2 stencilled, a rust line at the foot."""
    w, h = 128, 64
    rng = R(461)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 2, rng), [(0, (120, 124, 126)), (1, (150, 154, 156))]))
    for x in range(0, w, 4):                                               # ribs
        rect(c, (176, 180, 182), x, 0, x + 1, h)
        rect(c, (96, 100, 102), x + 2.6, 0, x + 3.4, h)
    rect(c, (90, 92, 94), 0, 0, w, 2)                                      # the roof's drip edge
    rect(c, RUST_D, 0, 60, w, 64, 0.7)
    for x in range(2, w, 9):
        rect(c, RUST, x, 52 + rng.random() * 4, x + 1.2, 60, 0.4)
    # door
    rect(c, (40, 40, 44), 17, 13, 45, 64)
    rect(c, (104, 112, 118), 18, 14, 44, 64)
    rect(c, (130, 138, 144), 19, 15, 43, 16)
    rect(c, (40, 40, 44), 39, 38, 42, 41)                                  # handle
    rect(c, (226, 190, 40), 22, 20, 40, 30)                                # danger plate
    rect(c, (30, 28, 26), 22, 20, 40, 23.6)
    ptext(c, 'DANGER', 31, 20.4, (226, 190, 40), align='center')
    poly(c, (30, 28, 26), [(31.6, 24), (29, 27.4), (31, 27.4), (30, 30), (33.4, 26), (31.4, 26), (32.6, 24)])
    # louvre
    rect(c, (40, 40, 44), 59, 17, 99, 47)
    for y in range(19, 46, 3):
        rect(c, (150, 154, 156), 60, y, 98, y + 1.4)
        rect(c, (70, 72, 74), 60, y + 1.4, 98, y + 2.2)
    # stencil
    draw_text(c, 'HVAC 2', 113, 24, 0.82, 1.1, (220, 220, 214), width=1.1, align='center', alpha=0.85)
    _dirt(c, rng, 0.6, 0.9, 0.2, 4)
    return c.result()


def _spray(c, text, x, y, cw, chh, colr, seed, drips=6):
    """Spray-paint letters: a soft halo of overspray, the stroke, paint runs below."""
    rng = R(seed)
    m = stroke_text(c, text, x - text_size(text, cw, chh, 1, 0.18)[0] / 2, y, cw, chh, 1.1, 0.18, 1, 0.25, seed)
    c.over(colr, np.clip(blur(m, 3) * 0.45, 0, 1))
    c.over(colr, m)
    ys, xs = np.nonzero(m > 0.5)
    if len(xs):
        for _ in range(drips):
            k = rng.integers(len(xs))
            px, py = xs[k] / c.ss, ys[k] / c.ss
            if py > y + chh * 0.6:
                rect(c, colr, px - 0.5, py, px + 0.5, py + 2 + rng.random() * 6, 0.9)


@tex(22462, 'graffiti_wolverines', kind='sprite')
def graffiti_wolverines():
    """A red spray-paint tag, 128x32: WOLVERINES! (Red Dawn), runs dripping."""
    w, h = 128, 32
    c = Canvas(w, h)
    _spray(c, 'WOLVERINES!', 64, 6, 1.8, 2.4, (196, 24, 20), 462, drips=12)
    out = c.result()
    out[..., 3] = np.where(out[..., 3] >= 96, 255, 0)
    return out


@tex(22464, 'sign_lamp', kind='sprite')
def sign_lamp():
    """A gooseneck sign lamp, 32x32 (seen from the front): a faded green enamel shade on a curved arm, rust at
    its rim, and under it only the dull, dusty inside of the shade and a dead grey bulb (nothing lit).  Round 3:
    no contour line round the shade and the arm; the shade is shaded across instead, chalky and rust-spotted."""
    from tex_remake import YX, nz, wash
    w, h = 32, 32
    rng = R(464)
    c = Canvas(w, h)
    Y, X = YX(c)
    arm = c.mask().line([(16, 0), (16, 8), (16.6, 13)], 2.2).arr()             # the arm from the wall above
    c.over(ramp(np.clip((X - 14.8) / 2.6, 0, 1), [(0, (60, 70, 60)), (0.4, (78, 90, 78)), (1, (48, 56, 50))]), arm)
    shade_pts = [(6, 22), (10, 13), (22, 13), (26, 22)]
    sm = c.mask().poly(shade_pts).arr()                                       # the shade, chalky enamel
    c.over(ramp(np.clip((X - 6) / 20, 0, 1), [(0, (62, 80, 66)), (0.35, (86, 106, 90)), (1, (54, 68, 58))]), sm)
    c.over((92, 112, 96), c.mask().rect(10, 13, 22, 14.4).arr())
    c.mul(0.9 + 0.2 * fbm(c.W, c.H, 6, 2, rng), sm)
    chip = (nz(c, 24, 2, rng) > 0.68).astype(float) * sm                      # enamel chipped to rust
    c.over((102, 74, 52), chip * 0.75)
    wash(c, 0.22 * (0.6 + 0.6 * nz(c, 4, 2, rng)) * sm, (150, 150, 138))       # chalky, dusty
    rim = c.mask().ellipse(6, 20, 26, 24).arr()                               # the rim, rusty
    c.over((84, 80, 70), rim)
    c.over((106, 74, 50), rim * stretch(nz(c, 16, 2, rng), 0.4, 0.8) * 0.6)
    ell(c, (56, 56, 52), 9, 21, 23, 24)                                      # the dull, dusty inside
    ell(c, (96, 94, 88), 13.5, 21.4, 18.5, 23.6)                             # the dead bulb
    ell(c, (118, 114, 104), 14.5, 21.6, 16.5, 22.6, 0.5)
    _dirt(c, rng, 0.62, 0.9, 0.2, 4)
    out = c.result()
    out[..., 3] = np.where(out[..., 3] >= 110, 255, 0)
    return out
