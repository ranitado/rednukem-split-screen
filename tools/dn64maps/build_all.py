"""Build every level script in tools/dn64maps/levels/ (or the ones named), then pack dn64newepisode.pk3.

Each levels/<name>.py defines build() returning a mapkit.Map; the map is validated (errors stop the build),
saved to assets/newepisode/maps/<map.name>.map, and previewed to tools/dn64maps/out/<map.name>.png.

Usage: python tools/dn64maps/build_all.py [level ...] [--no-pack] [--no-preview] [--all]
--all: pack every map and texture (the kit's tests too), not only the release (see pack.py)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pack  # noqa: E402

LEVELS = os.path.join(HERE, 'levels')
MAPS = os.path.join(pack.ASSETS, 'maps')
OUT = os.path.join(HERE, 'out')


def build_level(path, preview=True):
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location('level_' + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    m = mod.build()
    res = m.validate()
    if any(sev == 'error' for sev, _ in res):
        print('%s: NOT saved (errors)' % m.name)
        return False
    os.makedirs(MAPS, exist_ok=True)
    m.save(os.path.join(MAPS, m.name + '.map'))
    if preview:
        os.makedirs(OUT, exist_ok=True)
        m.preview(os.path.join(OUT, m.name + '.png'))
        layers = sorted(set(s.layer for s in m.sectors))
        if len(layers) > 1:     # several floors on top of each other: one picture per layer too
            for n in layers:
                m.preview(os.path.join(OUT, '%s_layer%d.png' % (m.name, n)), layer=n)
    b = m.build()
    print('%s: saved %s.map (%d sectors, %d walls, %d sprites)' % (m.name, m.name, len(b['sectors']),
                                                                    len(b['walls']), len(b['sprites'])))
    return True


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    names = args or sorted(os.path.splitext(f)[0] for f in os.listdir(LEVELS)
                           if f.endswith('.py') and not f.startswith('_'))
    ok = True
    for n in names:
        p = os.path.join(LEVELS, n if n.endswith('.py') else n + '.py')
        ok = build_level(p, preview='--no-preview' not in argv) and ok
    if '--no-pack' not in argv:
        ok = pack.main(['pack'] + (['--all'] if '--all' in argv else [])) == 0 and ok
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
