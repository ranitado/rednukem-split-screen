"""Kit stress map for the overhaul (brief 6, round 0): what the new exterior will ask of the renderer, in one
small map, to measure in the game (PC now, Series S by the coordinator) and to see the new constructions work.

  - a parking lot with 14 sector cars (8 intact, some nose west, 3 wrecks, 2 flipped, 1 burned);
  - a street with a block taller than the street's sky (its own higher sky): is it drawn to the top?
  - a south strip with 6 open buildings with real roofs (mapkit.recipes.building);
  - the play area's edge: two-sided blocking walls into 4 void sectors (never closed), and 40 closed towers in
    them in staggered rings (mapkit.recipes.closed_tower): drawn to full height with no sky clip?
  - the distance guard: every tower vertex within 62000 of every walkable vertex (far clip at 65536).

  python stress_map.py [out.map]     (default out/stress.map; NOT packed: copy it next to the game and load it
                                      with -map stress.map)
Camera spots (dn64cam x y z ang horiz) are printed at the end."""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..')))
from mapkit import *  # noqa: F401,F403,E402
from mapkit import geometry as G  # noqa: E402
from mapkit import recipes as R  # noqa: E402

E = 12288                     # the play area is the square -E..E
SKY = -45056                  # street sky
VOID_FLOOR, VOID_SKY = 16384, 14336     # the void lies low: its outer wall stays a thin band under the horizon
OUTER = 40960                 # the void's outer square (corners cut 45 degrees)
CUT = 14336
GUARD = 62000
ASPHALT, PAVING, CURB = 773, 1205, 437
FACADES = (763, 764, 850, 3394, 3395, 3396, 794, 743, 857, 4097)


def build():
    m = Map('stress', wall=W(CURB, units=1024), floor_tex=ASPHALT, ceil_tex=T.SKY)
    sky = Surface(SKY, picnum=T.SKY, stat=PARALLAX)
    lot = m.sector(G.rect(-E, -E, E, -2048), Surface(0, picnum=ASPHALT, shade=10), sky.copy(), name='lot')
    street = m.sector(G.rect(-E, -2048, E, 4096), Surface(0, picnum=796, shade=10), sky.copy(), name='street')
    strip = m.sector(G.rect(-E, 4096, E, E), Surface(0, picnum=PAVING, shade=10), sky.copy(), name='strip')
    for s in (lot, street, strip):
        s.ceil.shade = s.floor.shade
    # ---- 14 cars in two rows
    rnd = random.Random(14)
    kinds = ['ok', 'west', 'ok', 'wreck', 'ok', 'flip', 'west', 'ok', 'burn', 'wreck', 'west', 'ok', 'flip', 'wreck']
    for i, k in enumerate(kinds):
        row, col = divmod(i, 7)
        x = -E + 640 + col * 3392
        y = -10752 + row * 4352
        if k == 'ok':
            R.sedan(m, lot, x, y)
        elif k == 'west':
            R.sedan(m, lot, x, y, ang=1024)
        elif k == 'burn':
            R.sedan(m, lot, x, y, shade=16)
        elif k == 'wreck':
            R.sedan_wreck(m, lot, x, y, ang=rnd.choice((0, 1024)))
        else:
            R.car_flipped(m, lot, x, y)
    # ---- a block taller than the street's sky (top 61440 above the street, its own sky higher still)
    R.blk(m, street, G.rect(4096, 0, 5120, 1024), 61440, 241, shade=8, sky=-65536 - 8192)
    # ---- 6 open buildings along the strip
    for i in range(6):
        x = -E + 512 + i * 4096
        h = (49152, 57344, 40960, 53248, 45056, 57344)[i]
        R.building(m, strip, x, 7680, Wd=3072, D=3072, height=h, bays=4, facade=FACADES[i % len(FACADES)])
    # ---- the void: 4 trapezoids round the play area (corners cut), blocking edge
    o, c = OUTER, OUTER - CUT
    ring = {
        'void_n': [(-c, -o), (c, -o), (E, -E), (-E, -E)],
        'void_e': [(o, -c), (o, c), (E, E), (E, -E)],
        'void_s': [(c, o), (-c, o), (-E, E), (E, E)],
        'void_w': [(-o, c), (-o, -c), (-E, -E), (-E, E)],
    }
    voids = []
    for name, pts in ring.items():
        if name in ('void_n', 'void_s'):
            pts = pts[:2] + [(o, -c) if name == 'void_n' else (-o, c)] + pts[2:] + \
                  [(-o, -c) if name == 'void_n' else (o, c)]
        v = m.sector(pts, Surface(VOID_FLOOR, picnum=ASPHALT, shade=20),
                     Surface(VOID_SKY, picnum=T.SKY, stat=PARALLAX), name=name)
        voids.append(v)
    edge = W(CURB, units=1024, cstat_add=W_BLOCK)
    for s in (lot, street, strip):
        for v in voids:
            m.style_between(s, v, edge)
            m.style_between(v, s, W(CURB, units=1024, shade=24))
    # ---- 40 closed towers: 3 staggered rings, inside their void, within the distance guard
    walk = [(x, y) for x in (-E, E) for y in (-E, E)]
    towers = []
    rnd = random.Random(40)
    for ring_i, (r, n) in enumerate(((19000, 12), (25000, 14), (31000, 16), (36000, 16))):
        for k in range(n):
            a = 2 * math.pi * (k + 0.5 * (ring_i % 2)) / n
            cx, cy = int(r * math.cos(a)), int(r * math.sin(a))
            w = rnd.choice((1024, 1536, 2048, 3072, 4096))
            d = rnd.choice((1024, 2048, 3072))
            pts = G.rect(cx - w // 2, cy - d // 2, cx + w // 2, cy + d // 2)
            if max(math.hypot(px - wx, py - wy) for (px, py) in pts for (wx, wy) in walk) > GUARD:
                continue
            host = [v for v in voids if all(G.point_in_polygon(p, v.outer) == 1 for p in pts)]
            if not host:
                continue
            h = rnd.choice((65536, 98304, 131072, 196608, 262144, 393216, 524288))
            towers.append(R.closed_tower(m, host[0], pts, h + VOID_FLOOR, facade=rnd.choice(FACADES),
                                         shade=rnd.choice((8, 10, 12)))[0])
            if len(towers) == 40:
                break
        if len(towers) == 40:
            break
    # beacons: unfaded wall sprites (shade -1) on a few tower tops, standing in the void
    for t in towers[::6]:
        x0, y0, x1, y1 = t.bbox
        z = t.floor.z
        host = [v for v in voids if v.contains((x0 - 64, (y0 + y1) // 2))]
        if host:
            m.sprite(x0 - 64, (y0 + y1) // 2, 3672, z=z, cstat=S_WALL, ang=0, xrepeat=8, yrepeat=8, shade=-1,
                     layer=0)
    m.start(0, 1024, ang=1536)
    m.sky_colors((60, 64, 96), (88, 92, 126))
    m.version = 8
    m.towers = towers
    return m


SPOTS = [                     # the round 0 acceptance shots (shots 199-204) and the fps spots, in this order
    ('a car tail up close', (-6800, -8400, -9800, 1800, 92)),
    ('the car row from the side', (-7136, -7400, -9800, 1536, 94)),
    ('the towers north over the cars', (0, -1600, -9800, 1536, 96)),
    ('the buildings south', (0, 1200, -9800, 512, 96)),
    ('the tall block, east', (-2000, 1800, -9800, 0, 92)),
    ('a car nose west, front', (-9900, -8700, -9800, 1760, 92)),
    ('the lot from the street, east', (-11500, -1200, -9800, 0, 98)),
]


def main(argv):
    m = build()
    res = m.validate(quiet=True)
    errs = [r for r in res if r[0] == 'error']
    for r in res:
        if r[0] != 'info':
            print('%s: %s' % r)
    b = m.build()
    print('stress: %d sectors, %d walls, %d sprites, %d towers; %d errors' % (
        len(b['sectors']), len(b['walls']), len(b['sprites']), len(m.towers), len(errs)))
    if errs:
        return 1
    out = argv[1] if len(argv) > 1 else os.path.join(HERE, 'out', 'stress.map')
    m.save(out)
    print('saved', out)
    for name, s in SPOTS:
        print('dn64cam %d %d %d %d %d   # %s' % (s + (name,)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
