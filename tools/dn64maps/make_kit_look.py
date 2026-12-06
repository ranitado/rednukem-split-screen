"""Draws the map kit's test art for the new-episode looks (original art, generated) into assets/newepisode/kit/:

textures/21010_kit_sky.png      1024x512 sky picture: equirectangular (360 x 180 degrees), clouds, a sun,
                                hills on the horizon (sky_picture test)
textures/21011_kit_glass.png    64x64 glass pane: tinted, half transparent, with a frame (sloped sprite test)
textures/21012_kit_panel.png    64x64 broken wall panel, transparent edges (fallen debris test)
voxels/21020_kit_bench.kvx      park bench, 64x24x32 voxels (1024 x 384 x 512 Build units at repeat 64)
voxels/21021_kit_planter.kvx    concrete planter with a small tree, 40x40x64 voxels
voxels/21022_kit_crate.kvx      wooden crate, 32x32x32 voxels
voxels/21023_kit_bin.kvx        litter bin, 22x22x28 voxels
textures/21020-21023_*.png      each model's front view: its tile picture (size and fallback)

Run: python tools/dn64maps/make_kit_look.py   (deterministic: same files every time)
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mapkit.kvx import Voxels  # noqa: E402

KIT = os.path.normpath(os.path.join(HERE, '..', '..', 'assets', 'newepisode', 'kit'))
TEX = os.path.join(KIT, 'textures')
VOX = os.path.join(KIT, 'voxels')


def _noise(rnd, gw, gh):
    """Value noise grid (wraps in x)."""
    return [[rnd.random() for _ in range(gw)] for _ in range(gh + 1)]


def _sample(grid, u, v):
    gh = len(grid) - 1
    gw = len(grid[0])
    x, y = u * gw, v * gh
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    y0 = min(max(y0, 0), gh - 1)
    a = grid[y0][x0 % gw] * (1 - fx) + grid[y0][(x0 + 1) % gw] * fx
    b = grid[y0 + 1][x0 % gw] * (1 - fx) + grid[y0 + 1][(x0 + 1) % gw] * fx
    return a * (1 - fy) + b * fy


def sky():
    w, h = 1024, 512
    rnd = random.Random(21010)
    octaves = [(_noise(rnd, 8 * 2 ** i, 4 * 2 ** i), 0.5 ** i) for i in range(5)]
    hills = _noise(rnd, 24, 1)
    im = Image.new('RGB', (w, h))
    px = im.load()
    sun_u, sun_p = 0.30, 22.0        # the sun: 0.30 of the way round, 22 degrees up
    zenith, horizon, ground = (52, 86, 140), (176, 186, 196), (70, 74, 78)
    for y in range(h):
        pitch = 90.0 - 180.0 * (y + 0.5) / h
        t = max(0.0, min(1.0, pitch / 70.0)) ** 0.6
        base = [horizon[i] + (zenith[i] - horizon[i]) * t for i in range(3)]
        for x in range(w):
            u = (x + 0.5) / w
            if pitch < 0:
                c = [ground[i] + (horizon[i] - ground[i]) * max(0.0, 1 + pitch / 12.0) for i in range(3)]
            else:
                c = list(base)
                n = sum(_sample(g, u, (y + 0.5) / h) * a for g, a in octaves) / 1.9375
                cover = max(0.0, min(1.0, (n - 0.48) * 3.2)) * min(1.0, pitch / 6.0) * (1.0 - t * 0.35)
                cloud = 232 - 60 * max(0.0, n - 0.62)
                c = [c[i] * (1 - cover) + cloud * cover for i in range(3)]
                # the sun and its glow
                du = min(abs(u - sun_u), 1 - abs(u - sun_u)) * 360.0 * math.cos(math.radians(pitch))
                d = math.hypot(du, pitch - sun_p)
                glow = math.exp(-d / 10.0) * 0.55 + (1.0 if d < 2.6 else 0.0)
                c = [min(255.0, c[i] + (255 - c[i]) * glow) for i in range(3)]
            # hills on the horizon
            hill = 1.5 + 5.0 * _sample(hills, u, 0.5) + 1.5 * math.sin(u * 2 * math.pi * 7)
            if -1.0 < pitch < hill:
                k = 0.55 + 0.1 * (pitch / max(hill, 1.0))
                c = [horizon[i] * k for i in range(3)]
            px[x, y] = tuple(int(v) for v in c)
    im.save(os.path.join(TEX, '21010_kit_sky.png'))


def glass():
    im = Image.new('RGBA', (64, 64), (150, 200, 210, 96))
    d = ImageDraw.Draw(im)
    for i in range(-64, 64, 22):
        d.line([(i, 64), (i + 40, 0)], fill=(220, 245, 250, 140), width=3)
    d.rectangle([0, 0, 63, 63], outline=(60, 70, 74, 255), width=3)
    im.save(os.path.join(TEX, '21011_kit_glass.png'))


def panel():
    rnd = random.Random(21012)
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(2, 4), (60, 2), (62, 40), (50, 46), (56, 62), (6, 60), (10, 30)]
    d.polygon(pts, fill=(120, 116, 104, 255), outline=(60, 56, 50, 255))
    for i in range(160):
        x, y = rnd.randint(4, 58), rnd.randint(4, 58)
        if im.getpixel((x, y))[3]:
            v = rnd.randint(-20, 20)
            im.putpixel((x, y), (110 + v, 106 + v, 96 + v, 255))
    for y in (16, 32, 48):
        d.line([(6, y), (58, y + 2)], fill=(80, 76, 68, 255))
    im.save(os.path.join(TEX, '21012_kit_panel.png'))


def _save(v, tile, name):
    v.save(os.path.join(VOX, '%d_%s.kvx' % (tile, name)), png=os.path.join(TEX, '%d_%s.png' % (tile, name)))


def bench():
    v = Voxels(24, 64, 32)
    metal, dark = (70, 74, 78), (44, 46, 50)
    rnd = random.Random(21020)

    def wood(x, y, z):
        g = rnd.randint(-8, 8)
        return (138 + g, 96 + g, 58 + g)
    for y0 in (4, 56):                       # two cast-iron side frames: legs, arm, back support
        v.box(2, y0, 0, 5, y0 + 4, 14, metal)
        v.box(17, y0, 0, 20, y0 + 4, 14, metal)
        v.box(2, y0, 13, 20, y0 + 4, 15, dark)
        v.box(3, y0, 15, 6, y0 + 4, 31, metal)
    for x0 in (6, 10, 14, 18):               # seat slats (x points forward: the seat's front is at x 23)
        v.box(x0, 0, 15, x0 + 3, 64, 17, wood)
    for z0 in (19, 23, 27):                  # back slats, leaning back
        v.box(1, 0, z0, 4, 64, z0 + 3, wood)
    _save(v, 21020, 'kit_bench')


def planter():
    v = Voxels(40, 40, 64)
    rnd = random.Random(21021)

    def concrete(x, y, z):
        g = rnd.randint(-10, 10)
        return (150 + g, 148 + g, 140 + g)

    def leaves(x, y, z):
        g = rnd.randint(-22, 22)
        return (60 + g // 2, 118 + g, 54 + g // 2)
    v.box(0, 0, 0, 40, 40, 14, concrete)
    v.box(3, 3, 11, 37, 37, 14, (74, 52, 34))      # soil
    v.cylinder(20, 20, 2.5, 14, 40, (92, 66, 44))  # trunk
    v.sphere(20, 20, 46, 15, leaves)
    v.sphere(13, 24, 40, 8, leaves)
    v.sphere(27, 15, 41, 8, leaves)
    _save(v, 21021, 'kit_planter')


def crate():
    v = Voxels(32, 32, 32)
    rnd = random.Random(21022)

    def plank(x, y, z):
        g = rnd.randint(-10, 10)
        return (164 + g, 122 + g, 70 + g)
    v.box(0, 0, 0, 32, 32, 32, plank)
    v.box(2, 2, 2, 30, 30, 30, None)               # hollow: only the shell is drawn anyway
    edge = (110, 76, 40)
    for a in (0, 29):                              # frame edges
        for b in (0, 29):
            v.box(a, b, 0, a + 3, b + 3, 32, edge)
            v.box(a, 0, b, a + 3, 32, b + 3, edge)
            v.box(0, a, b, 32, a + 3, b + 3, edge)
    for i in range(3, 29, 6):                      # gaps between planks on the sides
        v.box(i, 0, 3, i + 1, 32, 29, (96, 66, 36))
        v.box(0, i, 3, 32, i + 1, 29, (96, 66, 36))
    v.box(3, 3, 3, 29, 29, 29, None)
    _save(v, 21022, 'kit_crate')


def litter_bin():
    v = Voxels(22, 22, 28)
    green, dark = (46, 92, 64), (30, 60, 42)
    v.cylinder(11, 11, 10.5, 0, 24, lambda x, y, z: green if (x + y) % 4 else dark)
    v.cylinder(11, 11, 9, 2, 24, None)
    v.cylinder(11, 11, 9, 2, 3, (40, 40, 40))      # bottom inside
    v.cylinder(11, 11, 11, 24, 26, (60, 64, 66))   # lid rim
    v.cylinder(11, 11, 6, 26, 28, (60, 64, 66))
    v.box(8, 8, 26, 14, 14, 28, None)              # the opening in the lid
    _save(v, 21023, 'kit_bin')


def main():
    os.makedirs(TEX, exist_ok=True)
    os.makedirs(VOX, exist_ok=True)
    sky()
    glass()
    panel()
    bench()
    planter()
    crate()
    litter_bin()
    print('make_kit_look: written to', KIT)


if __name__ == '__main__':
    main()
