# The DUKE DOGS food truck parked on the street outside the STARLIGHT MALL (tiles 22390-22394): a step van with
# a serving hatch and a giant hot dog on its roof, drawn like the cars (a side, a front, a rear and a top view,
# front at the right / at the top), about 20 units per pixel.  Original art for this project.
#   python make_textures.py 22390 22391 ...      (build only these tiles)
import numpy as np

from make_textures import tex, R, NCOL, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, px_outline, hard_alpha

WHITE, WHITE_D = (236, 232, 220), (176, 172, 162)
RED, YELLOW = (200, 30, 30), (250, 200, 40)
GLASS = (60, 90, 120)
TYRE, HUB = (22, 22, 24), (150, 150, 156)
BUN, BUN_D, DOG, MUSTARD = (226, 170, 90), (180, 120, 60), (170, 60, 40), (250, 210, 40)


def _side(left):
    """Side view 128x64: box with the serving hatch at the back, the cab at the front.  left: drawn facing left
    (front at the left) with readable lettering; the texture is that picture mirrored, as the map flips it."""
    w, h = 128, 64
    rng = R(390)
    c = Canvas(w, h)

    def X(x):
        return x if not left else w - x

    def box(colr, x0, y0, x1, y1, a=1.0):
        rect(c, colr, min(X(x0), X(x1)), y0, max(X(x0), X(x1)), y1, a)

    def pts(p):
        return [(X(x), y) for x, y in p]

    # the giant hot dog on two posts over the box
    for px in (36, 64):
        box((60, 60, 66), px, 10, px + 2, 14)
    ell(c, (40, 20, 10), min(X(20), X(80)) - 1, 1, max(X(20), X(80)) + 1, 13)
    ell(c, BUN, min(X(22), X(78)), 5, max(X(22), X(78)), 13)
    ell(c, DOG, min(X(18), X(82)), 2.5, max(X(18), X(82)), 8.5)
    ell(c, (220, 110, 80), min(X(24), X(70)), 3, max(X(24), X(70)), 5, 0.8)
    line(c, MUSTARD, pts([(26, 5), (30, 3.5), (34, 5), (38, 3.5), (42, 5), (46, 3.5), (50, 5), (54, 3.5), (58, 5),
                          (62, 3.5), (66, 5), (70, 3.5), (74, 5)]), 0.9)
    ell(c, BUN_D, min(X(22), X(78)), 10, max(X(22), X(78)), 13, 0.7)
    # body: the box, the cab
    poly(c, (40, 40, 44), pts([(3, 13), (93, 13), (93, 21), (111, 21), (125, 33), (127, 52), (3, 52)]))
    poly(c, WHITE, pts([(4, 14), (92, 14), (92, 22), (110, 22), (124, 34), (126, 51), (4, 51)]))
    box(WHITE_D, 4, 14, 92, 15)
    box(WHITE_D, 92, 22, 93, 51)
    # the serving hatch: propped awning, dark inside, the grill's glow, the counter
    poly(c, RED, pts([(20, 14), (76, 14), (80, 20), (16, 20)]))
    for k in range(7):
        sx = 18 + k * 8.6
        poly(c, (250, 246, 236), pts([(sx + 2, 14), (sx + 6, 14), (sx + 7, 20), (sx + 3, 20)]))
    box((30, 22, 18), 22, 20, 74, 36)
    box((250, 140, 40), 30, 31, 60, 34, 0.8)
    box((255, 220, 120), 34, 32, 56, 33)
    box((240, 230, 200), 54, 22, 70, 29)
    for k in range(3):
        box((60, 40, 30), 56, 23.5 + k * 2, 68, 24.2 + k * 2)
    box((190, 190, 198), 20, 36, 76, 38)
    box((120, 120, 128), 20, 37.4, 76, 38)
    # stripes, skirt
    box(RED, 4, 46.5, 126, 48.5)
    box(YELLOW, 4, 48.5, 126, 51)
    # the cab: side window, door, mirror, headlight, bumper
    poly(c, GLASS, pts([(96, 25), (109, 25), (120, 35), (96, 35)]))
    poly(c, (150, 180, 210), pts([(98, 26), (102, 26), (99, 33), (97, 33)]), 0.6)
    line(c, (140, 136, 128), pts([(95, 24), (95, 45)]), 0.6)
    line(c, (140, 136, 128), pts([(119, 36), (119, 45)]), 0.6)
    box((80, 80, 86), 112, 38, 115, 39)
    box((40, 40, 44), 120, 30, 122, 34)
    box((255, 250, 210), 124, 38, 127, 42)
    box((30, 30, 34), 118, 50, 127, 53)
    box((30, 30, 34), 2, 50, 10, 53)
    # wheels
    for wx in (24, 106):
        circ(c, (16, 16, 18), X(wx), 54, 8.2)
        circ(c, TYRE, X(wx), 54, 7.4)
        circ(c, HUB, X(wx), 54, 3.6)
        circ(c, (90, 90, 96), X(wx), 54, 1.4)
    box((10, 10, 12), 14, 50, 34, 52)
    box((10, 10, 12), 96, 50, 116, 52)
    # lettering (drawn readable whichever way the truck faces)
    _dirt(c, rng, 0.62, 0.9, 0.2, 4)
    ptext(c, 'DUKE DOGS', X(48), 38.6, RED, font='big', align='center', shadow=(90, 10, 10))
    out = px_outline(hard_alpha(c.result()), (20, 18, 16))
    return out[:, ::-1].copy() if left else out


def _end(rear):
    """Front (cab, the box behind and above it) or rear (two doors) view, 64x64."""
    w, h = 64, 64
    rng = R(392 + rear)
    c = Canvas(w, h)
    # the hot dog's end over the box
    rect(c, (60, 60, 66), 30, 10, 34, 14)
    ell(c, (40, 20, 10), 21, 2, 43, 13)
    ell(c, BUN, 22, 5, 42, 13)
    circ(c, DOG, 32, 6, 4.2)
    circ(c, (220, 110, 80), 31, 5, 1.6)
    rect(c, (40, 40, 44), 2, 13, 62, 52)
    rect(c, WHITE, 3, 14, 61, 51)
    rect(c, RED, 3, 45, 61, 48)
    rect(c, YELLOW, 3, 48, 61, 51)
    if not rear:
        ptext(c, 'DUKE DOGS', 32, 16, RED, align='center')
        rect(c, (40, 40, 44), 7, 25, 57, 52)
        rect(c, WHITE, 8, 26, 56, 51)
        rect(c, GLASS, 11, 28, 53, 38)
        poly(c, (150, 180, 210), [(14, 28), (20, 28), (15, 38), (11, 38)], 0.5)
        line(c, (30, 30, 34), [(32, 28), (32, 38)], 0.8)
        rect(c, (170, 170, 178), 22, 41, 42, 47)
        for k in range(4):
            rect(c, (60, 60, 66), 23, 42 + k * 1.4, 41, 42.6 + k * 1.4)
        for hx in (15, 49):
            circ(c, (30, 30, 34), hx, 44, 3.4)
            circ(c, (255, 250, 210), hx, 44, 2.6)
        rect(c, RED, 8, 45, 22, 48)
        rect(c, RED, 42, 45, 56, 48)
        rect(c, (30, 30, 34), 6, 50, 58, 54)
        rect(c, (240, 240, 230), 26, 50.5, 38, 53.5)
        for k in range(4):
            rect(c, (30, 30, 34), 27.5 + k * 2.5, 51.5, 28.5 + k * 2.5, 52.5)
        for mx in (2, 58):
            rect(c, (30, 30, 34), mx, 30, mx + 4, 36)
    else:
        line(c, (130, 126, 118), [(32, 16), (32, 50)], 0.8)
        for hx in (29, 35):
            rect(c, (150, 150, 158), hx - 1, 30, hx + 1, 35)
        ptext(c, 'HONK IF', 17, 22, RED, align='center')
        ptext(c, 'HUNGRY', 17, 28, RED, align='center')
        rect(c, (240, 240, 230), 40, 22, 56, 30)
        ptext(c, 'DUKE', 48, 23.5, (30, 30, 34), align='center')
        for tx in (4, 56):
            rect(c, (120, 10, 10), tx, 36, tx + 4, 45)
            rect(c, (255, 60, 50), tx + 0.5, 36.5, tx + 3.5, 41)
            rect(c, (250, 160, 40), tx + 0.5, 41.5, tx + 3.5, 44.5)
        rect(c, (30, 30, 34), 2, 50, 62, 54)
    for wx in (6, 58):
        rect(c, TYRE, wx - 4, 52, wx + 4, 62)
        rect(c, (60, 60, 66), wx - 4, 52, wx + 4, 53)
    _dirt(c, rng, 0.62, 0.9, 0.14, 4)
    return px_outline(hard_alpha(c.result()), (20, 18, 16))


def _top():
    """Roof seen from above, 64x128, front at the top: the cab's hood and windscreen, the box roof with a vent
    and the giant hot dog lying along it."""
    w, h = 64, 128
    rng = R(394)
    c = Canvas(w, h)
    rect(c, (40, 40, 44), 1, 0, 63, 128)
    rect(c, WHITE, 2, 1, 62, 127)
    rect(c, WHITE_D, 2, 30, 62, 31)
    rect(c, GLASS, 6, 20, 58, 29)
    rect(c, (150, 180, 210), 10, 21, 18, 28, 0.5)
    rect(c, (30, 30, 34), 0, 22, 2, 26)
    rect(c, (30, 30, 34), 62, 22, 64, 26)
    rect(c, (170, 170, 178), 44, 36, 56, 48)
    for k in range(4):
        rect(c, (90, 90, 98), 45, 37.5 + k * 2.6, 55, 38.5 + k * 2.6)
    ell(c, (40, 20, 10), 15, 43, 41, 119)
    ell(c, BUN, 16, 44, 40, 118)
    ell(c, BUN_D, 34, 46, 40, 116, 0.6)
    ell(c, DOG, 21, 38, 35, 124)
    ell(c, (220, 110, 80), 23, 42, 27, 118, 0.7)
    zig = [(26 + (4 if k % 2 else -2), 48 + k * 5) for k in range(14)]
    line(c, MUSTARD, zig, 1.2)
    rect(c, RED, 2, 122, 62, 124)
    _dirt(c, rng, 0.62, 0.9, 0.25, 4)
    return px_outline(hard_alpha(c.result()), (20, 18, 16))


tex(22390, 'truck_dukedogs_side', kind='sprite')(lambda: _side(False))
tex(22391, 'truck_dukedogs_front', kind='sprite')(lambda: _end(False))
tex(22392, 'truck_dukedogs_rear', kind='sprite')(lambda: _end(True))
tex(22393, 'truck_dukedogs_top', kind='sprite')(_top)
tex(22394, 'truck_dukedogs_side_l', kind='sprite')(lambda: _side(True))
for _t in (22390, 22391, 22392, 22393, 22394):
    NCOL[_t] = 24
