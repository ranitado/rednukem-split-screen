"""Fill in the "grp" field (surf / sign / sprite) of every mall texture in assets/newepisode/mall/textures.json,
the group texmetrics.py and gates.py judge it by (overhaul brief 1.3).  Keeps every other option and every grp
already set; only textures without one get a grp:
  - sprite: kind 'sprite' or 'mask' in make_textures.py (cut-outs, grilles), or more than 5 % transparent;
  - sign:   kind 'sign' (one-off art), and the branded wall art: shop facades and bay strips (facade_*, bays_*)
            and the TV wall;
  - surf:   everything else (repeating materials), and the two garage wall panels drawn as kind 'sign'.
Run after adding textures:  python make_grp.py   (then check the new entries)."""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
MALL = os.path.join(REPO, 'assets', 'newepisode', 'mall')
SRC = os.path.join(MALL, 'src')
JSON = os.path.join(MALL, 'textures.json')

SURF_NAMES = {'garage_wall_p1', 'garage_wall_b1'}
SIGN_PREFIX = ('facade_', 'bays_', 'tv_wall')


def kinds():
    sys.path.insert(0, SRC)
    argv, sys.argv = sys.argv, ['make_textures']
    cwd = os.getcwd()
    os.chdir(SRC)
    try:
        import make_textures as mt
    finally:
        os.chdir(cwd)
        sys.argv = argv
    return {tile: (name, kind) for tile, name, kind, f in mt.TEXTURES}


def main():
    opts = json.load(open(JSON)) if os.path.exists(JSON) else {}
    k = kinds()
    added = []
    for fn in sorted(os.listdir(os.path.join(MALL, 'textures'))):
        if not fn.endswith('.png') or not fn.split('_')[0].isdigit():
            continue
        tile = fn.split('_')[0]
        o = opts.setdefault(tile, {})
        if o.get('grp') in ('surf', 'sign', 'sprite'):
            continue
        name, kind = k.get(int(tile), (fn[len(tile) + 1:-4], 'wall'))
        a = np.asarray(Image.open(os.path.join(MALL, 'textures', fn)).convert('RGBA'))[..., 3]
        transp = float((a < 128).mean())
        if kind in ('sprite', 'mask') or transp > 0.05:
            g = 'sprite'
        elif name in SURF_NAMES:
            g = 'surf'
        elif kind == 'sign' or name.startswith(SIGN_PREFIX):
            g = 'sign'
        else:
            g = 'surf'
        o['grp'] = g
        added.append('%s %s %s' % (tile, name, g))
    out = {}
    for key in sorted(opts, key=lambda s: (s != '*', int(s) if s.isdigit() else 0)):
        out[key] = opts[key]
    with open(JSON, 'w', newline='\n') as f:
        json.dump(out, f, indent=1, sort_keys=False)
        f.write('\n')
    print('%d textures given a grp' % len(added))
    for a in added:
        print('  ' + a)


if __name__ == '__main__':
    main()
