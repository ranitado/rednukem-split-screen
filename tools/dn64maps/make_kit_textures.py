"""Draws the map kit's test textures (original art, generated) into assets/newepisode/kit/textures/.

21000 kit_panelwall   128x128 wall: riveted panels (custom wall test)
21001 kit_fence       64x64   chain-link fence with transparent holes (alpha-masked wall test)
21002 kit_sign        64x96   warning sign on a pole, transparent background (face sprite test)
21003 kit_poster      64x64   torn poster, transparent edges (wall-aligned sprite test)
21004 kit_uvtest      64x64   floor/ceiling orientation test: grid, an 'F' and an arrow pointing +x
21005 kit_arrow       64x64   floor arrow, transparent background (floor-aligned sprite test)
21006-21009 kit_anim0-3  64x64  animation test: 1 to 4 bars on red, green, blue, yellow (textures.json
                                animates 21006 -> 21009)

Run: python tools/dn64maps/make_kit_textures.py   (deterministic: same files every time)
"""
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'assets', 'newepisode', 'kit', 'textures'))


def panel_wall():
    rnd = random.Random(21000)
    im = Image.new('RGBA', (128, 128), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for py in range(0, 128, 64):
        for px in range(0, 128, 64):
            base = (70 + rnd.randint(-6, 6), 98 + rnd.randint(-6, 6), 104 + rnd.randint(-6, 6))
            d.rectangle([px, py, px + 63, py + 63], fill=base)
            d.line([px, py, px + 63, py], fill=(150, 175, 180))
            d.line([px, py, px, py + 63], fill=(150, 175, 180))
            d.line([px, py + 63, px + 63, py + 63], fill=(25, 35, 40))
            d.line([px + 63, py, px + 63, py + 63], fill=(25, 35, 40))
            for rx, ry in ((5, 5), (58, 5), (5, 58), (58, 58)):
                d.ellipse([px + rx - 2, py + ry - 2, px + rx + 2, py + ry + 2], fill=(190, 200, 200))
                d.point((px + rx + 1, py + ry + 1), fill=(40, 40, 40))
            for i in range(40):
                x, y = px + rnd.randint(2, 61), py + rnd.randint(2, 61)
                c = im.getpixel((x, y))
                im.putpixel((x, y), (c[0] - 12, c[1] - 12, c[2] - 12, 255))
    # orange hazard stripe band in the middle
    for x in range(128):
        for y in range(56, 72):
            on = ((x + y) // 8) % 2 == 0
            im.putpixel((x, y), (230, 140, 20, 255) if on else (30, 30, 30, 255))
    return im


def fence():
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wire = (170, 175, 160, 255)
    for k in range(-64, 128, 16):
        d.line([k, 0, k + 64, 64], fill=wire, width=2)
        d.line([k + 64, 0, k, 64], fill=wire, width=2)
    d.rectangle([0, 0, 63, 3], fill=(110, 110, 100, 255))
    d.rectangle([0, 60, 63, 63], fill=(110, 110, 100, 255))
    return im


def sign():
    im = Image.new('RGBA', (64, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([29, 40, 34, 95], fill=(120, 120, 130, 255))
    d.line([29, 40, 29, 95], fill=(170, 170, 180, 255))
    d.polygon([(32, 2), (62, 52), (2, 52)], fill=(20, 20, 20, 255))
    d.polygon([(32, 8), (57, 49), (7, 49)], fill=(245, 200, 30, 255))
    d.rectangle([30, 20, 34, 37], fill=(20, 20, 20, 255))
    d.rectangle([30, 41, 34, 45], fill=(20, 20, 20, 255))
    return im


def poster():
    rnd = random.Random(21003)
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 59, 59], fill=(200, 40, 50, 255))
    d.ellipse([16, 10, 48, 42], fill=(250, 220, 60, 255))
    d.rectangle([12, 46, 52, 50], fill=(250, 250, 250, 255))
    d.rectangle([18, 53, 46, 55], fill=(250, 250, 250, 255))
    # torn edges
    for x in range(4, 60):
        for y in range(4, 4 + rnd.randint(0, 4)):
            im.putpixel((x, y), (0, 0, 0, 0))
        for y in range(59 - rnd.randint(0, 4), 60):
            im.putpixel((x, y), (0, 0, 0, 0))
    for y in range(40, 60):
        for x in range(4, 4 + (y - 40) // 2 + rnd.randint(0, 2)):
            im.putpixel((x, y), (0, 0, 0, 0))
    return im


def uvtest():
    im = Image.new('RGBA', (64, 64), (60, 60, 70, 255))
    d = ImageDraw.Draw(im)
    for i in range(0, 64, 16):
        d.line([i, 0, i, 63], fill=(90, 90, 105, 255))
        d.line([0, i, 63, i], fill=(90, 90, 105, 255))
    d.rectangle([0, 0, 63, 63], outline=(200, 200, 220, 255))
    # an F (shows flips and swaps)
    d.rectangle([10, 10, 15, 40], fill=(240, 240, 240, 255))
    d.rectangle([10, 10, 30, 15], fill=(240, 240, 240, 255))
    d.rectangle([10, 22, 25, 27], fill=(240, 240, 240, 255))
    # arrow towards +u (texture x)
    d.rectangle([34, 48, 54, 52], fill=(240, 60, 60, 255))
    d.polygon([(54, 44), (62, 50), (54, 56)], fill=(240, 60, 60, 255))
    # corner marker at u=0,v=0
    d.rectangle([0, 0, 4, 4], fill=(60, 240, 60, 255))
    return im


def arrow():
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(32, 2), (60, 34), (42, 34), (42, 62), (22, 62), (22, 34), (4, 34)], fill=(40, 220, 90, 255))
    d.polygon([(32, 8), (52, 30), (38, 30), (38, 58), (26, 58), (26, 30), (12, 30)], fill=(120, 255, 160, 255))
    return im


def anim_frame(n):
    colours = ((200, 40, 40), (40, 170, 60), (40, 80, 210), (230, 200, 30))
    im = Image.new('RGBA', (64, 64), colours[n] + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], outline=(250, 250, 250, 255), width=2)
    for i in range(n + 1):
        x = 8 + i * 13
        d.rectangle([x, 12, x + 7, 51], fill=(250, 250, 250, 255))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    frames = tuple((21006 + n, 'kit_anim%d' % n, (lambda n=n: anim_frame(n))) for n in range(4))
    for tile, name, fn in ((21000, 'kit_panelwall', panel_wall), (21001, 'kit_fence', fence),
                           (21002, 'kit_sign', sign), (21003, 'kit_poster', poster),
                           (21004, 'kit_uvtest', uvtest), (21005, 'kit_arrow', arrow)) + frames:
        p = os.path.join(OUT, '%d_%s.png' % (tile, name))
        fn().save(p, optimize=False)
        print(p)


if __name__ == '__main__':
    main()
