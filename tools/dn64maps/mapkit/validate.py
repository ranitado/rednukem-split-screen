"""Map checks.  validate(m) builds the map and returns a list of (severity, message); severity is 'error'
(the map will be broken in game), 'warning' (probably a mistake) or 'info'."""
import csv
import math
import os

from . import geometry as G
from . import mapfile
from .builder import PLAYER_HEIGHT
from .tileinfo import U_MAX, category, stored_scale, wall_u

MAX_TRIS = 255          # DN64 renderer: triangles per floor/ceiling (uint8)
MAX_COORD = 65534       # DN64 vertices are int16 world/2

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(_HERE, '..', '..', '..'))
CATALOGUE = os.path.normpath(os.path.join(REPO, '..', 'newepisode-shared', 'tiles', 'index.csv'))


def known_tiles():
    """Set of picnums that exist: ROM catalogue (if present) + new-episode textures in assets/."""
    tiles = set()
    if os.path.exists(CATALOGUE):
        with open(CATALOGUE) as f:
            for r in csv.DictReader(f):
                tiles.add(int(r['picnum']))
    else:
        tiles = None
    root = os.path.join(REPO, 'assets', 'newepisode')
    custom = set()
    if os.path.isdir(root):
        for group in os.listdir(root):
            d = os.path.join(root, group, 'textures')
            if os.path.isdir(d):
                for fn in os.listdir(d):
                    if fn.lower().endswith('.png') and fn.split('_')[0].isdigit():
                        custom.add(int(fn.split('_')[0]))
    return tiles, custom


SKY_TILE = 89           # tiles.SKY


def _grid_edges(walls):
    CELL = 2048
    grid = {}
    for i, w in enumerate(walls):
        b = walls[w['point2']]
        for cx in range(min(w['x'], b['x']) // CELL, max(w['x'], b['x']) // CELL + 1):
            for cy in range(min(w['y'], b['y']) // CELL, max(w['y'], b['y']) // CELL + 1):
                grid.setdefault((cx, cy), []).append(i)
    return grid


def validate(m, check_tiles=True, quiet=False):
    out = []

    def add(sev, msg):
        out.append((sev, msg))

    b = m.build()
    sectors, walls, sprites = b['sectors'], b['walls'], b['sprites']
    secs = m.sectors
    for n in m.notes:
        add('warning', n)
    for n in getattr(m, 'infos', ()):
        add('info', n)
    # limits
    ver = getattr(m, 'version', mapfile.MAPVERSION)
    if ver not in mapfile.LIMITS:
        add('error', 'map version %r: only 7 and 8 are written' % (ver,))
        ver = mapfile.MAPVERSION
    maxs, maxw, maxp = mapfile.LIMITS[ver]
    if len(sectors) > maxs:
        add('error', '%d sectors (max %d in v%d)' % (len(sectors), maxs, ver))
    if len(walls) > maxw:
        add('error', '%d walls (max %d in v%d)' % (len(walls), maxw, ver))
    if len(sprites) > maxp - 64:
        add('error', '%d sprites (max %d in v%d, keep 64 free for the game)' % (len(sprites), maxp - 64, ver))
    for w in walls:
        if abs(w['x']) > MAX_COORD or abs(w['y']) > MAX_COORD:
            add('error', 'vertex (%d, %d) out of range (|x|, |y| <= %d)' % (w['x'], w['y'], MAX_COORD))
            break

    # loops
    for s in secs:
        loops = s.loops()
        for li, loop in enumerate(loops):
            if len(loop) < 3:
                add('error', '%s: loop %d has %d points' % (s.name, li, len(loop)))
                continue
            si = G.self_intersections(loop)
            if si:
                add('error', '%s: loop %d crosses itself (edges %s)' % (s.name, li, si[:4]))
            if li == 0 and G.signed_area(loop) <= 0:
                add('error', '%s: outer loop has no area' % s.name)
        for li in range(1, len(loops)):
            h = loops[li]
            for p in h:
                if G.point_in_polygon(p, s.outer) != 1:
                    add('error', '%s: hole %d touches or leaves the outer loop at %s (an inner sector touching '
                                 'its surrounding sector\'s outline: draw the outline around it instead)'
                        % (s.name, li, p))
                    break
        nt = sum(len(l) for l in loops) + 2 * (len(loops) - 1) - 2
        if nt > MAX_TRIS:
            add('error', '%s: about %d triangles per floor (max %d): split it into smaller sectors'
                % (s.name, nt, MAX_TRIS))
        elif nt > MAX_TRIS - 40:
            add('warning', '%s: %d walls, close to the %d triangles limit' % (s.name, sum(map(len, loops)), MAX_TRIS))

    # edges crossing other sectors' edges / duplicated edges
    grid = _grid_edges(walls)
    seen_pairs = set()
    dup = {}
    for i, w in enumerate(walls):
        bb = walls[w['point2']]
        key = (w['x'], w['y'], bb['x'], bb['y'])
        dup.setdefault(key, []).append(i)
    for key, lst in dup.items():
        if len(lst) > 1:
            by_layer = {}
            for j in lst:
                s = b['wall_src'][j][0]
                by_layer.setdefault(s.layer, set()).add(s.name)
            for layer, names in sorted(by_layer.items()):
                if len(names) > 1:
                    add('error', 'sectors %s overlap (same wall (%d,%d)->(%d,%d) in both; sectors meant to overlap '
                                 'need different layer= numbers)' % ((sorted(names),) + key))
    sect_of = [b['wall_src'][i][0].index for i in range(len(walls))]
    layer_of = [secs[k].layer for k in sect_of]
    for cell, lst in grid.items():
        for ii in range(len(lst)):
            i = lst[ii]
            a1 = (walls[i]['x'], walls[i]['y'])
            a2 = (walls[walls[i]['point2']]['x'], walls[walls[i]['point2']]['y'])
            for jj in range(ii + 1, len(lst)):
                j = lst[jj]
                if (i, j) in seen_pairs or layer_of[i] != layer_of[j]:
                    continue     # (layers overlap on purpose)
                c1 = (walls[j]['x'], walls[j]['y'])
                c2 = (walls[walls[j]['point2']]['x'], walls[walls[j]['point2']]['y'])
                if G.segments_cross(a1, a2, c1, c2):
                    seen_pairs.add((i, j))
                    add('error', 'walls cross: %s %s-%s and %s %s-%s' % (secs[sect_of[i]].name, a1, a2,
                                                                       secs[sect_of[j]].name, c1, c2))
                elif sect_of[i] != sect_of[j] and walls[i]['nextwall'] != j and G.collinear_overlap(a1, a2, c1, c2) \
                        and not (a1 == c2 and a2 == c1):
                    seen_pairs.add((i, j))
                    add('error', 'walls overlap without being linked: %s %s-%s and %s %s-%s'
                        % (secs[sect_of[i]].name, a1, a2, secs[sect_of[j]].name, c1, c2))
    # one-sided walls with another sector right behind them
    for i, w in enumerate(walls):
        if w['nextsector'] >= 0:
            continue
        bb = walls[w['point2']]
        a, c = (w['x'], w['y']), (bb['x'], bb['y'])
        nx, ny = G.inward_normal(a, c)
        mx, my = (a[0] + c[0]) / 2.0 - nx * 2, (a[1] + c[1]) / 2.0 - ny * 2
        k = m.find_sector(mx, my, layer=layer_of[i])
        if k >= 0 and k != sect_of[i]:
            add('error', '%s: wall %s-%s has sector %s behind it but is not linked (overlapping sectors?)'
                % (secs[sect_of[i]].name, a, c, secs[k].name))

    # heights
    for si, s in enumerate(secs):
        lo = None
        for p in s.outer:
            gap = s.floor_z_at(*p) - s.ceil_z_at(*p)
            lo = gap if lo is None else min(lo, gap)
        if lo < 0:
            add('error', '%s: floor above ceiling (by %d z units)' % (s.name, -lo))
        elif lo < PLAYER_HEIGHT + 1024 and s.lotag not in (20, 21, 22, 23, 25, 26, 29) and lo > 0:
            add('info', '%s: only %d z units high: too low to walk in (player needs %d)' % (s.name, lo, PLAYER_HEIGHT + 1024))

    # sky ceilings: tile SKY (89) without the parallax flag is drawn as a solid tile-89 ceiling (an explicit
    # picnum turns off the kit's automatic sky, so a prop given Surface(z, picnum=T.SKY) needs stat=PARALLAX)
    nosky = [secs[i].name for i, sct in enumerate(sectors)
             if sct['ceilingpicnum'] == SKY_TILE and not sct['ceilingstat'] & 1]
    if nosky:
        add('error', '%d sector(s) with a SKY ceiling but no PARALLAX flag (drawn as a solid ceiling): %s'
            % (len(nosky), ', '.join(nosky[:8])))

    # wall texture U overflow: the DN64 renderer stores U = 32 * (xpanning + 8 * xrepeat) / tilescale in an int16
    # (reality_render.cpp RT_SetWallGlobals, rt_vertex_t), so (xpanning + 8 * xrepeat) / tilescale must stay
    # <= 1023 or the texture smears along the wall.  tilescale = Build width / stored width (1 for our tiles).
    over = []
    for i, w in enumerate(walls):
        u = wall_u(walls, i)
        if u > U_MAX:
            over.append((i, secs[sect_of[i]].name, w['picnum'], w['xrepeat'], w['xpanning'], u))
    for (i, name, pic, xr, xp, u) in over[:12]:
        bb = walls[walls[i]['point2']]
        add('error', '%s: wall %d (%d,%d)->(%d,%d) tile %d xrepeat %d xpanning %d: texture U %.0f > %d '
                     '(split the wall or use bigger units)' % (name, i, walls[i]['x'], walls[i]['y'], bb['x'],
                                                             bb['y'], pic, xr, xp, u, U_MAX))
    if len(over) > 12:
        add('error', '... %d more walls with texture U overflow' % (len(over) - 12))

    # texel density (overhaul brief 1.3): world units per STORED texel, against DN64's own mapping of a full-size
    # tile (16 units per texel: walls at square texels, floors and ceilings by default).  The ROM's walls and
    # floors sit at 16-32; liveries, goods and signs may go to 8.  A surface 2x coarser than the norm (>= 32 units
    # per texel: big blurry pixel blocks) or well over 2x finer (< 6: a cartoon-fine drawing next to ROM tiles)
    # is listed once per tile, with how many surfaces and one sector that has it.  Surfaces under 512 x 512 units
    # (car glass, door jambs) are left out, and so are the ROM's whole-object pictures (catalogue category prop or
    # screen: a vending machine front drawn whole, as the ROM draws it) when they are only finer.
    dens = {}

    def note_density(kind, pic, d, name):
        if d < 6 and category(pic) in ('prop', 'screen'):
            return
        if d >= 32 or d < 6:
            e = dens.setdefault((kind, pic), [d, d, 0, name])
            e[0], e[1], e[2] = min(e[0], d), max(e[1], d), e[2] + 1
    for i, w in enumerate(walls):
        sct = sectors[sect_of[i]]
        parts = []
        if w['nextsector'] < 0:
            parts.append((w['picnum'], sct['floorz'] - sct['ceilingz']))
        else:
            ns = sectors[w['nextsector']]
            if ns['floorz'] < sct['floorz']:
                parts.append((w['picnum'], sct['floorz'] - ns['floorz']))
            if ns['ceilingz'] > sct['ceilingz'] and not (sct['ceilingstat'] & 1 and ns['ceilingstat'] & 1):
                parts.append((w['picnum'], ns['ceilingz'] - sct['ceilingz']))
            if w['cstat'] & 16:
                parts.append((w['overpicnum'], 4096))
        bb = walls[w['point2']]
        L = math.hypot(bb['x'] - w['x'], bb['y'] - w['y'])
        for pic, h in parts:
            if L * h / 16.0 < 262144 or pic == SKY_TILE:        # (small faces: car glass, jambs)
                continue
            sx, sy = stored_scale(pic)
            du = L / (8.0 * max(1, w['xrepeat'])) * sx
            dv = 128.0 / max(1, w['yrepeat']) * sy
            note_density('wall', pic, max(du, dv) if max(du, dv) >= 32 else min(du, dv), secs[sect_of[i]].name)
    for si, sct in enumerate(sectors):
        for which, stat, pic in (('floor', sct['floorstat'], sct['floorpicnum']),
                                 ('ceiling', sct['ceilingstat'], sct['ceilingpicnum'])):
            if stat & 1 or pic == SKY_TILE or secs[si].area < 262144:
                continue
            sx, sy = stored_scale(pic)
            d = 16.0 * max(sx, sy) / (2.0 if stat & 8 else 1.0)
            note_density(which, pic, d, secs[si].name)
    for (kind, pic), (lo, hi, n, name) in sorted(dens.items(), key=lambda kv: -max(kv[1][1], 64.0 / kv[1][0])):
        add('warning', 'texel density: %s tile %d at %.0f-%.0f world units per stored texel on %d surface(s), e.g. %s '
                       '(DN64 norm 16-32; use W(units=...) / a finer tile, or a coarser texture)' % (kind, pic, lo, hi,
                                                                                                  n, name))

    # sprites
    for k, sp in enumerate(sprites):
        s = secs[sp['sectnum']]
        if not s.contains((sp['x'], sp['y'])):
            add('warning', 'sprite %d (picnum %d) at (%d, %d) is not inside its sector %s'
                % (k, sp['picnum'], sp['x'], sp['y'], s.name))
    sx, sy, sz = b['start']
    s = secs[b['sectnum']]
    if s.floor_z_at(sx, sy) - s.ceil_z_at(sx, sy) < PLAYER_HEIGHT:
        add('warning', 'player start sector %s is too low' % s.name)

    # tiles
    if check_tiles:
        rom, custom = known_tiles()
        used = set()
        for sct in sectors:
            used.add(sct['floorpicnum'])
            if not sct['ceilingstat'] & 1:
                used.add(sct['ceilingpicnum'])
        for w in walls:
            used.add(w['picnum'])
            if w['cstat'] & 16:
                used.add(w['overpicnum'])
        for sp in sprites:
            if sp['picnum'] > 10:
                used.add(sp['picnum'])
        if rom is None:
            add('info', 'tile catalogue not found (%s): ROM tile numbers not checked' % CATALOGUE)
        else:
            bad = sorted(t for t in used if t not in rom and t not in custom)
            if bad:
                add('warning', 'tiles with no picture (not in the ROM, no PNG in assets/newepisode): %s' % bad[:20])
    # look checks (checks.py): one warning per kind of hit with the worst few; checks.report(m) lists them all
    from .checks import look_checks, summary
    for msg in summary(look_checks(m)):
        add('warning', msg)
    # player traps (traps.py): a sector a player can step into and not stand in (the game kills him as squished)
    from .traps import player_traps
    for (k, name, (x, y), n) in player_traps(m):
        add('error', '%s (sector %d): a player stepping in from %s (sector %d) cannot stand in it (at %d, %d): the '
                     'game squishes him; make the walls into it block or give it room' % (
                         name, k, m.sectors[n].name, n, x, y))
    # covered switches (checks.py): a wall sprite over a switch or the level's exit button hides it
    from .checks import covered_switches
    for hit in covered_switches(m):
        add('error', hit[-1])
    if not quiet:
        report(out, m.name)
    return out


def report(out, name=''):
    errors = sum(1 for s, _ in out if s == 'error')
    warnings = sum(1 for s, _ in out if s == 'warning')
    for sev, msg in out:
        print('%s: %s: %s' % (name, sev.upper(), msg))
    print('%s: %d errors, %d warnings' % (name, errors, warnings))
