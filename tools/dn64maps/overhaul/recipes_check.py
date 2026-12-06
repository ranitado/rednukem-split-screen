"""Check every recipe in mapkit/recipes.py: cost of one copy (sectors / walls / sprites), and 20 copies in one
outdoor container (parallax sky) and one indoor container (solid ceiling) through the kit validator: no
errors (no SKY ceiling without PARALLAX, no texture U overflow ...), and how many copies one container floor
takes before its 255-triangle limit (the holes the props cut in it).  Not a game test.

  python recipes_check.py"""
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..')))
from mapkit import *  # noqa: F401,F403,E402
from mapkit import geometry as G  # noqa: E402
from mapkit import recipes as R  # noqa: E402
from mapkit.validate import validate  # noqa: E402

RECIPES = [
    ('sedan', R.sedan, (2240, 1024)),
    ('sedan nose west', lambda m, c, x, y: R.sedan(m, c, x, y, ang=1024), (2240, 1024)),
    ('sedan_wreck', R.sedan_wreck, (2240, 1024)),
    ('car_flipped', R.car_flipped, (2240, 1024)),
    ('arcade_upright', R.arcade_upright, (352, 480)),
    ('pinball', R.pinball, (544, 1173)),
    ('cockpit', R.cockpit, (640, 1152)),
    ('gondola 1536x512', R.gondola, (1536, 512)),
    ('wall_shelf', R.wall_shelf, (2048, 576)),
    ('counter_register', R.counter_register, (2048, 384)),
    ('kiosk_lite', R.kiosk_lite, (1536, 1024)),
    ('phone_booth', R.phone_booth, (384, 256)),
    ('dumpster', R.dumpster, (1024, 576)),
    ('newsbox', R.newsbox, (192, 160)),
    ('lamp', lambda m, c, x, y: R.lamp(m, c, x + 24, y + 24), (48, 48)),
    ('jersey_run', R.jersey_run, (4096, 256)),
    ('fence_zone_split', R.fence_zone_split, (4096, 32)),
    ('rubble', R.rubble, (1536, 1024)),
    ('billboard', R.billboard, (1984, 64)),
    ('ac_unit', R.ac_unit, (768, 512)),
    ('water_tower', R.water_tower, (896, 896)),
    ('fountain', lambda m, c, x, y: R.fountain(m, c, x + 1536, y + 1536), (3072, 3072)),
    ('building', R.building, (4096, 3072)),
    ('closed_tower', lambda m, c, x, y: R.closed_tower(m, c, G.rect(x, y, x + 2048, y + 2048), 131072),
     (2048, 2048)),
]


def fresh(outdoor, size=60000):
    m = Map('proto', wall=W(0), floor_tex=T.GREY_FLOOR, ceil_tex=T.SKY)
    ceil = Surface(-45056, picnum=T.SKY, stat=PARALLAX) if outdoor else Surface(-24576, picnum=191)
    cont = m.sector(G.rect(-size // 2, -size // 2, size // 2, size // 2), Surface(0, picnum=191), ceil)
    return m, cont


def counts(m):
    b = m.build()
    return len(b['sectors']), len(b['walls']), len(b['sprites'])


def main():
    print('%-18s %4s %5s %4s | %-28s | %s' % ('recipe', 'sect', 'walls', 'spr', 'outdoor x20', 'indoor x20'))
    bad = 0
    for name, fn, (w, h) in RECIPES:
        m0, _ = fresh(True)
        m0.start(-29000, -29000)
        base = counts(m0)
        m, c = fresh(True)
        m.start(-29000, -29000)
        fn(m, c, 0, 0)
        one = [a - b for a, b in zip(counts(m), base)]
        res = []
        for outdoor in (True, False):
            if name in ('building', 'closed_tower', 'water_tower', 'fence_zone_split', 'billboard', 'lamp') and not outdoor:
                res.append('(outdoor only)')
                continue
            m2, c2 = fresh(outdoor)
            m2.start(-29000, -29000)
            for i in range(20):
                fn(m2, c2, -26000 + (i % 5) * (w + 2048), -26000 + (i // 5) * (h + 2048))
            e = [x for x in validate(m2, quiet=True) if x[0] == 'error' and 'triangles per floor' not in x[1]]
            loops = c2.loops()
            nt = sum(len(lp) for lp in loops) + 2 * (len(loops) - 1) - 2
            per = (nt - 2) / 20.0               # the container's triangles per copy (its holes)
            res.append('%2d per container, %s' % (int(253 // per), ('; '.join(x[1][:60] for x in e[:2])) if e else 'ok'))
            bad += bool(e)
        print('%-18s %4d %5d %4d | %-28s | %s' % (name, one[0], one[1], one[2], res[0], res[1]))
    print('errors in %d runs' % bad)
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
