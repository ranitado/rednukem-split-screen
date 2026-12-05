"""Top-down PNG of a map (Pillow).  Floors coloured by height (blue = low, red = high), one-sided walls
white, two-sided walls red, sprites as dots (enemies red, items green, effects/markers yellow, player
starts cyan arrows), sector numbers in small print.  layer=n: only that layer's sectors and sprites
(same framing as the whole map, so the pictures of the layers line up)."""
import math

from PIL import Image, ImageDraw

from . import tiles as T

ENEMIES = {T.LIZTROOP, T.OCTABRAIN, T.DRONE, T.COMMANDER, T.RECON, T.PIGCOP, T.LIZMAN, T.NEWBEAST, T.EGG,
           T.GREENSLIME, T.ROTATEGUN, T.BOSS1, T.BOSS3}
MARKERS = set(range(1, 11)) | {T.MAPINFO}


def _height_colour(z, zmin, zmax):
    t = 0.5 if zmax == zmin else (zmax - z) / float(zmax - zmin)   # 1 = highest floor
    r = int(40 + 160 * t)
    g = int(60 + 60 * (1 - abs(t - 0.5) * 2))
    bl = int(200 - 160 * t)
    return (r, g, bl)


def preview(m, path, size=2048, labels=True, layer=None):
    b = m.build()
    walls, sprites = b['walls'], b['sprites']
    xs = [w['x'] for w in walls]
    ys = [w['y'] for w in walls]
    if layer is not None:
        keep = [b['wall_src'][i][0].layer == layer for i in range(len(walls))]
        walls = [dict(w, point2=w['point2'], _keep=k) for w, k in zip(walls, keep)]
        sprites = [sp for sp in sprites if m.sectors[sp['sectnum']].layer == layer]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    pad = 32
    sc = (size - 2 * pad) / float(max(x1 - x0, y1 - y0, 1))
    W_, H_ = int((x1 - x0) * sc) + 2 * pad, int((y1 - y0) * sc) + 2 * pad
    img = Image.new('RGB', (W_, H_), (16, 16, 16))
    d = ImageDraw.Draw(img)

    def P(x, y):
        return (pad + (x - x0) * sc, pad + (y - y0) * sc)

    fz = [s.floor.z for s in m.sectors]
    zmin, zmax = min(fz), max(fz)
    order = sorted((s for s in m.sectors if layer is None or s.layer == layer), key=lambda s: -abs(s.area))
    for s in order:
        col = _height_colour(s.floor.z, zmin, zmax)
        if s.lotag in (1, 2):
            col = (30, 90, 200) if s.lotag == 1 else (20, 40, 120)
        d.polygon([P(*p) for p in s.outer], fill=col)
        for h in s.holes:
            d.polygon([P(*p) for p in h], fill=(16, 16, 16))
    for w in walls:
        bb = walls[w['point2']]
        if w['nextsector'] < 0 and w.get('_keep', True):
            d.line([P(w['x'], w['y']), P(bb['x'], bb['y'])], fill=(235, 235, 235), width=2)
    for w in walls:
        bb = walls[w['point2']]
        if w['nextsector'] >= 0 and w.get('_keep', True):
            if layer is not None and m.sectors[w['nextsector']].layer != layer:
                d.line([P(w['x'], w['y']), P(bb['x'], bb['y'])], fill=(255, 200, 0), width=3)   # to another layer
                continue
            c = (255, 70, 70)
            if w['cstat'] & 16:
                c = (120, 220, 255)
            d.line([P(w['x'], w['y']), P(bb['x'], bb['y'])], fill=c, width=1)
    if labels:
        for s in m.sectors:
            if layer is not None and s.layer != layer:
                continue
            from .geometry import interior_point
            px, py = interior_point(s.outer)
            if s.contains((px, py)):
                d.text(P(px, py), str(s.index), fill=(255, 255, 255))
    for sp in sprites:
        x, y = P(sp['x'], sp['y'])
        pn = sp['picnum']
        if pn == T.APLAYER:
            c = (0, 255, 255)
        elif pn in ENEMIES:
            c = (255, 40, 40)
        elif pn in MARKERS:
            c = (255, 220, 0)
        elif pn < 120 or pn == T.ATOMICHEALTH:
            c = (60, 255, 60)
        else:
            c = (200, 140, 255)
        r = 3
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        if pn == T.APLAYER or sp['cstat'] & 16:
            a = sp['ang'] * math.pi / 1024.0
            d.line([(x, y), (x + 10 * math.cos(a), y + 10 * math.sin(a))], fill=c, width=1)
    sx, sy, sz = b['start']
    x, y = P(sx, sy)
    a = b['ang'] * math.pi / 1024.0
    d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(0, 255, 255), width=2)
    d.line([(x, y), (x + 16 * math.cos(a), y + 16 * math.sin(a))], fill=(0, 255, 255), width=3)
    d.text((8, 8), '%s  %d sectors  %d walls  %d sprites  (1 px = %.1f units)'
           % (m.name, len(b['sectors']), len(walls), len(sprites), 1 / sc), fill=(255, 255, 255))
    img.save(path)
    return path
