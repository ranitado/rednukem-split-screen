"""Mall inventory for the overhaul (brief 3, 6): the sector / wall / sprite budget per area, and every prop
sprite bigger than 256 units that is not a decal, with its tile, type and world size.  Numbers only.

  python inventory.py                  print both and write out/inventory.txt
  python inventory.py --diff OLD.txt   also list what changed against an earlier inventory.txt

Areas come from the section comments in levels/mall.py ("# ---- plaza ...", "# ==== the atrium",
"# --- SPIN CITY ..."): a sector or sprite belongs to the section its call in mall.py sits in.
Left out of the prop list: actors placed by enemy() / item(), markers (effectors, sounds, activators, starts),
invisible sprites, decals (floor sprites lying on the floor) and anything 256 units or smaller.
Sprite size in world units: width = tile width x xrepeat / 4, height = tile height x yrepeat / 4 (x 16 in z)."""
import collections
import inspect
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, 'levels'))
from mapkit import builder  # noqa: E402
from mapkit import tiles as T  # noqa: E402
from mapkit.tileinfo import tile_size  # noqa: E402

MALL_PY = os.path.join(KIT, 'levels', 'mall.py')
TOP = ('build', 'outside', 'garage')
MARKERS = re.compile(r'^\s+# (?:-{6,}|={6,}) (.+?)\s*$|^\s+# --- (.+?)(?:[:(]|$)')
ACTOR_HELPERS = {'enemy', 'item'}
MARK_NAMES = ('SECTOREFFECTOR', 'GPSPEED', 'MUSICANDSFX', 'ACTIVATOR', 'ACTIVATORLOCKED', 'APLAYER',
              'MASTERSWITCH', 'LOCATORS', 'TOUCHPLATE', 'RESPAWN', 'MAPINFO')


def sections():
    """[(first line, function, area name)] from the section comments of mall.py."""
    out = []
    func = None
    for n, line in enumerate(open(MALL_PY, encoding='latin-1'), 1):
        mf = re.match(r'^def (\w+)\(', line)
        if mf:
            func = mf.group(1)
            if func in TOP:
                out.append((n, func, func))
            continue
        mm = MARKERS.match(line)
        if mm and func in TOP:
            name = (mm.group(1) or mm.group(2)).strip().rstrip('.')
            name = re.sub(r'\s+', ' ', name)[:34]
            out.append((n, func, name))
    return out


SECTIONS = sections()


def area_of(site):
    func, line, helper = site
    best = 'other'
    for (n, f, name) in SECTIONS:
        if f == func and n <= line:
            best = name
    return best


def _site():
    helper = None
    for fr in inspect.stack()[2:]:
        if fr.filename.endswith('mall.py'):
            if fr.function in TOP:
                return fr.function, fr.lineno, helper
            if helper is None:
                helper = fr.function
    return None, 0, helper


_osec, _ospr = builder.Map.sector, builder.Map.sprite


def _sec(self, *a, **k):
    s = _osec(self, *a, **k)
    s._site = _site()
    return s


def _spr(self, *a, **k):
    s = _ospr(self, *a, **k)
    s._site = _site()
    return s


def load():
    builder.Map.sector, builder.Map.sprite = _sec, _spr
    import mall
    m = mall.build()
    b = m.build()
    builder.Map.sector, builder.Map.sprite = _osec, _ospr
    return mall, m, b


def names(mall):
    nm = {}
    for k, v in vars(mall).items():
        if k.isupper() and isinstance(v, int) and v > 10:
            nm.setdefault(v, k)
    for k, v in vars(T).items():
        if k.isupper() and isinstance(v, int):
            nm.setdefault(v, 'T.' + k)
    return nm


def inventory():
    mall, m, b = load()
    nm = names(mall)
    mark = set(getattr(T, n) for n in MARK_NAMES if hasattr(T, n))
    area = collections.OrderedDict((name, collections.Counter()) for (_, _, name) in SECTIONS)
    for s in m.sectors:
        a = area_of(getattr(s, '_site', (None, 0, None)))
        area.setdefault(a, collections.Counter())
        area[a]['sectors'] += 1
        area[a]['walls'] += b['sectors'][s.index]['wallnum']
    props = collections.Counter()
    for sp, raw in zip(m.sprites, b['sprites']):
        site = getattr(sp, '_site', (None, 0, None))
        a = area_of(site)
        area.setdefault(a, collections.Counter())
        c = sp.cstat
        actor = site[2] in ACTOR_HELPERS
        if sp.picnum in mark or c & 32768 or actor:
            area[a]['spr_other'] += 1
            continue
        kind = 'wall' if c & 16 else ('floor' if c & 32 else 'face')
        area[a]['spr_' + kind] += 1
        tw, th = tile_size(sp.picnum)
        w, h = tw * sp.xrepeat / 4.0, th * sp.yrepeat / 4.0
        if max(w, h) <= 256:
            continue
        if kind == 'floor':
            fz = m.sectors[raw['sectnum']].floor_z_at(raw['x'], raw['y'])
            if abs(raw['z'] - fz) <= 128:
                continue                                    # a decal on the floor
        key = (a, nm.get(sp.picnum, str(sp.picnum)), sp.picnum, kind, int(round(w / 16.0)) * 16,
               int(round(h / 16.0)) * 16)
        props[key] += 1
    return area, props, b


def fmt(area, props, b):
    L = ['TOTAL sectors %d, walls %d, sprites %d' % (len(b['sectors']), len(b['walls']), len(b['sprites'])), '',
         '%-36s %5s %6s | %5s %5s %5s %6s' % ('area', 'sect', 'walls', 'wall', 'floor', 'face', 'other')]
    tot = collections.Counter()
    for a, c in area.items():
        if not c:
            continue
        L.append('%-36s %5d %6d | %5d %5d %5d %6d' % (a, c['sectors'], c['walls'], c['spr_wall'], c['spr_floor'],
                                                     c['spr_face'], c['spr_other']))
        tot.update(c)
    L.append('%-36s %5d %6d | %5d %5d %5d %6d' % ('SUM', tot['sectors'], tot['walls'], tot['spr_wall'],
                                                 tot['spr_floor'], tot['spr_face'], tot['spr_other']))
    kinds = collections.Counter()
    for k, v in props.items():
        kinds[k[3]] += v
    L += ['', 'PROPS (sprites over 256 units, not decals): %d  (wall %d, face %d, floor above the floor %d)'
          % (sum(props.values()), kinds['wall'], kinds['face'], kinds['floor']),
          '%-36s %-22s %5s %-5s %11s %4s' % ('area', 'tile', 'pic', 'type', 'w x h', 'n')]
    for k in sorted(props, key=lambda k: (list(area).index(k[0]) if k[0] in area else 999, k[1], k[3], k[4])):
        L.append('%-36s %-22s %5d %-5s %5dx%-5d %4d' % (k[0], k[1][:22], k[2], k[3], k[4], k[5], props[k]))
    return L


def parse(path):
    out = collections.Counter()
    on = False
    for line in open(path):
        if line.startswith('PROPS'):
            on = True
            continue
        if not on or line.startswith('area') or not line.strip():
            continue
        parts = line.rstrip('\n')
        key = parts[:-5].rstrip()
        out[re.sub(r'\s+', ' ', key)] += int(parts[-5:])
    return out


def main(argv):
    area, props, b = inventory()
    L = fmt(area, props, b)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    path = os.path.join(HERE, 'out', 'inventory.txt')
    if '--diff' in argv:
        old = parse(argv[argv.index('--diff') + 1])
        txt = '\n'.join(L) + '\n'
        tmp = path + '.new'
        open(tmp, 'w', newline='\n').write(txt)
        new = parse(tmp)
        os.remove(tmp)
        D = ['', 'DIFF against %s (+ added, - removed)' % argv[argv.index('--diff') + 1]]
        for k in sorted(set(old) | set(new)):
            d = new[k] - old[k]
            if d:
                D.append('%+4d  %s' % (d, k))
        if len(D) == 2:
            D.append('  no change')
        L += D
    text = '\n'.join(L)
    print(text)
    with open(path, 'w', newline='\n') as f:
        f.write(text + '\n')


if __name__ == '__main__':
    main(sys.argv)
