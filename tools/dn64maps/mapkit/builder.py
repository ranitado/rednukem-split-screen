"""Map builder: describe sectors as polygons, the builder makes a valid Build v7 board.

What the builder does for you (Map.build / Map.save):
  * orients loops the Build way (outer loops clockwise on screen, holes counter-clockwise);
  * splits walls at T-junctions (a vertex of another sector lying on a wall) so shared edges match;
  * links every shared edge into a two-sided wall pair (nextwall / nextsector);
  * a sector lying inside another one becomes a hole of it automatically (adjacent inner sectors
    become one hole), so a pool, a raised platform or a pillar room is just "draw it inside";
  * wall texture repeats from wall length (square texels, continuous along each loop);
  * sprite sector and floor height from its position.
"""
import math

from . import geometry as G
from . import mapfile
from . import tiles as T
from .tileinfo import U_MAX, tile_size, u_scale, wall_u

# ---- surface flags (sector floorstat / ceilingstat) ----
PARALLAX = 1
SLOPED = 2
SWAPXY = 4
SMOOSH = 8          # double texture density
XFLIP = 16
YFLIP = 32
RELATIVE = 64       # texture aligned to the sector's first wall
MASKED_FLOOR = 128  # (Build) not drawn by DN64

# ---- wall cstat ----
W_BLOCK = 1
W_SWAPBOTTOM = 2
W_ALIGNBOTTOM = 4   # one-sided: texture anchored to the floor; upper part: to own ceiling (does not move)
W_XFLIP = 8
W_MASKED = 16
W_ONEWAY = 32
W_HITSCAN = 64
W_TRANS = 128
W_YFLIP = 256
W_TRANS2 = 512

# ---- sprite cstat ----
S_BLOCK = 1
S_TRANS = 2
S_XFLIP = 4
S_YFLIP = 8
S_WALL = 16         # wall-aligned (flat, vertical)
S_FLOOR = 32        # floor-aligned (flat, horizontal)
S_ONESIDED = 64
S_CENTER = 128
S_HITSCAN = 256
S_TRANS2 = 512
S_INVISIBLE = 32768

ZSCALE = 16          # z units per xy unit
PLAYER_HEIGHT = 40 << 8   # eye height above floor (z units)
MAX_STEP = 20 << 8        # highest step a player walks up (z units); in water 4<<8


class Surface(object):
    """A floor or a ceiling.  z in Build z units (16 per xy unit, grows DOWNWARDS)."""

    def __init__(self, z, picnum=None, shade=0, pal=0, xpan=0, ypan=0, stat=0, heinum=0):
        self.z = int(z)
        self.picnum = picnum
        self.shade = shade
        self.pal = pal
        self.xpan = xpan
        self.ypan = ypan
        self.stat = stat
        self.heinum = heinum
        self.slope_target = None   # (point, z): heinum computed at build time from the first wall

    def copy(self, **kw):
        s = Surface(self.z, self.picnum, self.shade, self.pal, self.xpan, self.ypan, self.stat, self.heinum)
        s.slope_target = self.slope_target
        s.auto_tex = getattr(self, 'auto_tex', False)
        for k, v in kw.items():
            setattr(s, k, v)
        return s

    def slope_to(self, point, z):
        """Slope the surface so it is at height z at point (and at self.z along the sector's first wall)."""
        self.slope_target = (point, int(z))
        return self


def _surface(v, default_picnum):
    if isinstance(v, Surface):
        s = v.copy()
    elif isinstance(v, dict):
        s = Surface(**v)
    else:
        s = Surface(v)
    s.auto_tex = s.picnum is None
    if s.picnum is None:
        s.picnum = default_picnum
    return s


class W(object):
    """Wall style.  Only the attributes you give override the ones below it
    (map default < sector wall style < per-edge style < facing/between rules).

    Build attributes: picnum, overpicnum, shade, pal, cstat, xpanning, ypanning, lotag, hitag, extra,
                      xrepeat, yrepeat (omit them to get square texels from the wall length)
    Extras: scale (texels per 16 units, default 1; 2 = double density),
            units (world units one repeat of the texture covers: 512, or (across, up) in xy units;
                   uses the tile's size, so ROM and new tiles can be mixed at the same density),
            cstat_add / cstat_remove (bits OR-ed / cleared after cstat), restart (start the texture
            at 0 on this wall instead of continuing from the previous wall of the loop)
    """
    KEYS = ('picnum', 'overpicnum', 'shade', 'pal', 'cstat', 'xpanning', 'ypanning', 'lotag', 'hitag', 'extra',
            'xrepeat', 'yrepeat', 'scale', 'units', 'cstat_add', 'cstat_remove', 'restart')

    def __init__(self, picnum=None, **kw):
        self.attrs = {}
        if picnum is not None:
            self.attrs['picnum'] = picnum
        for k, v in kw.items():
            if k not in self.KEYS:
                raise TypeError('unknown wall attribute %r' % k)
            self.attrs[k] = v

    def merged(self, other):
        r = W()
        r.attrs = dict(self.attrs)
        if other is not None:
            if not isinstance(other, W):
                other = W(other) if isinstance(other, int) else W(**other)
            for k, v in other.attrs.items():
                if k == 'cstat_add':
                    r.attrs[k] = r.attrs.get(k, 0) | v
                elif k == 'cstat_remove':
                    r.attrs[k] = r.attrs.get(k, 0) | v
                else:
                    r.attrs[k] = v
        return r

    def get(self, k, d=None):
        return self.attrs.get(k, d)


def _wstyle(v):
    if v is None:
        return None
    if isinstance(v, W):
        return v
    if isinstance(v, int):
        return W(v)
    return W(**v)


def _key(a, b):
    return (a, b) if a <= b else (b, a)


class Sector(object):
    def __init__(self, m, index, outline, floor, ceil, wall=None, walls=None, holes=(), lotag=0, hitag=0,
                 extra=-1, visibility=0, first_wall=0, name=None, facing=None, layer=0):
        self.map = m
        self.index = index
        self.name = name or 'sector%d' % index
        self.layer = layer      # sectors of different layers may overlap (rooms above rooms), see README
        pts = [(int(round(x)), int(round(y))) for x, y in outline]
        pts = _dedupe(pts)
        if len(pts) < 3:
            raise ValueError('%s: a sector needs at least 3 points' % self.name)
        self.first_point = pts[first_wall % len(pts)]
        self.first_next = pts[(first_wall + 1) % len(pts)]
        if G.signed_area(pts) < 0:
            pts.reverse()
            self.first_point, self.first_next = self.first_next, self.first_point
        # rotate so the chosen first wall comes first
        i = pts.index(self.first_point)
        pts = pts[i:] + pts[:i]
        if pts[1] != self.first_next:
            # (only happens for degenerate input)
            pass
        self.outer = pts
        self.holes = []
        for h in holes:
            hp = _dedupe([(int(round(x)), int(round(y))) for x, y in h])
            if G.signed_area(hp) > 0:
                hp.reverse()
            self.holes.append(hp)
        self.floor = _surface(floor, m.default_floor)
        self.ceil = _surface(ceil, m.default_ceil)
        self.wall = m.default_wall.merged(_wstyle(wall))
        self.edge_styles = {}
        for k, v in (walls or {}).items():
            # k: edge index into the outline as given, or a pair of points
            if isinstance(k, int):
                a = (int(round(outline[k % len(outline)][0])), int(round(outline[k % len(outline)][1])))
                b = (int(round(outline[(k + 1) % len(outline)][0])), int(round(outline[(k + 1) % len(outline)][1])))
            else:
                a, b = (tuple(map(int, k[0])), tuple(map(int, k[1])))
            self.edge_styles[_key(a, b)] = _wstyle(v)
        self.lotag = lotag
        self.hitag = hitag
        self.extra = extra
        self.visibility = visibility
        self.facing = _wstyle(facing)
        self.area = G.signed_area(self.outer) + sum(G.signed_area(h) for h in self.holes)
        xs = [p[0] for p in self.outer]
        ys = [p[1] for p in self.outer]
        self.bbox = (min(xs), min(ys), max(xs), max(ys))
        self.auto_holes = []    # filled by build

    # -- convenience --
    def set_wall(self, a, b, style=None, **kw):
        """Style for the edge (or the part of an edge) between points a and b of this sector's outline/holes."""
        st = _wstyle(style) if style is not None else W(**kw)
        if style is not None and kw:
            st = st.merged(W(**kw))
        self.edge_styles[_key(tuple(map(int, a)), tuple(map(int, b)))] = st
        return self

    def loops(self):
        return [self.outer] + self.holes + self.auto_holes

    def contains(self, p):
        """True if p is inside this sector's area (inside the outer loop, outside every hole)."""
        if G.point_in_polygon(p, self.outer) == 0:
            return False
        for h in self.holes + self.auto_holes:
            if G.point_in_polygon(p, h) == 1:
                return False
        return True

    def floor_z_at(self, x, y):
        return self._z_at(self.floor, x, y)

    def ceil_z_at(self, x, y):
        return self._z_at(self.ceil, x, y)

    def _z_at(self, s, x, y):
        heinum = self._heinum(s)
        if not heinum:
            return s.z
        a, b = self.outer[0], self.outer[1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        d = (dx * (y - a[1]) - dy * (x - a[0])) / L
        return int(s.z + heinum * d / 256.0)

    def _heinum(self, s):
        if s.slope_target is not None:
            (px, py), z = s.slope_target
            a, b = self.outer[0], self.outer[1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            d = (dx * (py - a[1]) - dy * (px - a[0])) / L
            if abs(d) < 1:
                raise ValueError('%s: slope target point lies on the first wall' % self.name)
            return int(round((z - s.z) * 256.0 / d))
        return s.heinum


class Sprite(object):
    FIELDS = ('x', 'y', 'z', 'cstat', 'picnum', 'shade', 'pal', 'clipdist', 'xrepeat', 'yrepeat', 'xoffset',
              'yoffset', 'sectnum', 'statnum', 'ang', 'owner', 'xvel', 'yvel', 'zvel', 'lotag', 'hitag', 'extra')

    def __init__(self, x, y, z=None, picnum=0, **kw):
        self.x, self.y, self.z = int(round(x)), int(round(y)), z
        self.picnum = picnum
        self.cstat = 0
        self.shade = 0
        self.pal = 0
        self.clipdist = 32
        self.xrepeat = 64
        self.yrepeat = 64
        self.xoffset = 0
        self.yoffset = 0
        self.sectnum = None
        self.statnum = 0
        self.ang = 0
        self.owner = -1
        self.xvel = self.yvel = self.zvel = 0
        self.lotag = self.hitag = 0
        self.extra = -1
        self.z_offset = 0   # added to the floor height when z is None
        self.layer = None   # which layer's sector it is in, where layers overlap (else: from z, else layer 0)
        for k, v in kw.items():
            if k not in self.FIELDS and k not in ('z_offset', 'layer'):
                raise TypeError('unknown sprite attribute %r' % k)
            setattr(self, k, v)


def _dedupe(pts):
    out = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    while len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


class BuildError(Exception):
    pass


class Map(object):
    """A map being built.

    m = Map('mymap', wall=W(T.BIGORBIT1 ...), floor_tex=..., ceil_tex=...)
    room = m.sector(G.rect(0, 0, 2048, 2048), floor=0, ceil=-16384)
    m.start(1024, 1024, ang=0)
    m.save('assets/newepisode/maps/mymap.map')
    """

    def __init__(self, name='map', wall=None, floor_tex=0, ceil_tex=0):
        self.name = name
        self.default_wall = W(picnum=0).merged(_wstyle(wall))
        self.default_floor = floor_tex
        self.default_ceil = ceil_tex
        self.sectors = []
        self.sprites = []
        self.rules = []       # (kind, a, b, style)
        self.start_pos = None
        self.start_ang = 0
        self.start_layer = None
        self.sky = None
        self.map_info = []  # more map info sprites (dicts of Sprite fields): sky picture, fog... (atmosphere.py)
        self.built = None
        self.notes = []     # warnings (validate)
        self.infos = []     # information (validate)
        self.split_long_walls = True    # split walls whose texture U would overflow (see _split_u_overflow)
        self.version = mapfile.MAPVERSION   # 7, or 8 for the bigger limits (4096 sectors, 16384 walls)

    # ---- content ----
    def sector(self, outline, floor, ceil, **kw):
        """Add a sector.  outline: list of (x, y) points (any orientation).  floor/ceil: z (int, Build z units,
        grows downwards) or Surface(...).  Keyword args: wall (W style or picnum), walls ({edge index: W}),
        holes (list of outlines of solid pillars inside), lotag, hitag, extra, visibility,
        first_wall (edge index used as the slope hinge / relative-alignment wall), name,
        facing (W style applied to the walls of other sectors that face this one, e.g. door textures),
        layer (default 0: sectors of different layers may overlap, e.g. an upper floor's rooms above the
        ground floor's; see README "Several floors")."""
        s = Sector(self, len(self.sectors), outline, floor, ceil, **kw)
        self.sectors.append(s)
        self.built = None
        return s

    def sprite(self, x, y, picnum, z=None, **kw):
        """Add a sprite.  z=None: on the floor (plus z_offset).  layer=n: in that layer's sector where layers
        overlap (else the sector whose height span holds z, else layer 0).  Other keywords: Build sprite
        fields."""
        s = Sprite(x, y, z, picnum, **kw)
        self.sprites.append(s)
        self.built = None
        return s

    def start(self, x, y, ang=0, z=None, layer=None):
        """Player 1 start (the map header).  Co-op/Duke Match starts: coop_start / dm_start."""
        self.start_pos = (int(x), int(y), z)
        self.start_ang = int(ang) & 2047
        self.start_layer = layer

    def coop_start(self, x, y, ang=0, **kw):
        return self.sprite(x, y, T.APLAYER, ang=ang, lotag=1, xrepeat=40, yrepeat=40, **kw)

    def dm_start(self, x, y, ang=0, **kw):
        return self.sprite(x, y, T.APLAYER, ang=ang, lotag=0, xrepeat=40, yrepeat=40, **kw)

    def sky_colors(self, color0, color1):
        """The DN64 sky gradient of this map (two RGB triples, see README).  Default = Hollywood Holocaust's."""
        self.sky = (tuple(color0), tuple(color1))

    def style_between(self, a, b, style):
        """Style the walls of sector a that face sector b (after linking)."""
        self.rules.append(('between', a, b, _wstyle(style)))

    # ---- build ----
    def build(self):
        if self.built is not None:
            return self.built
        secs = self.sectors
        if not secs:
            raise BuildError('no sectors')
        nnotes, ninfos = len(self.notes), len(self.infos)
        for attempt in range(4):
            del self.notes[nnotes:], self.infos[ninfos:]
            for s in secs:
                s.auto_holes = []
            _split_t_junctions(secs)
            _auto_holes(self, secs)
            sectors, walls, wall_src = _emit(self, secs)
            _link(walls, wall_src, secs, self)
            _apply_styles(self, secs, walls, wall_src)
            # walls too long for the renderer's int16 texture U: split them and build again (the T-junction
            # pass splits the sector on the other side to match; the running panning keeps the texture whole)
            if not self.split_long_walls or not _split_u_overflow(secs, walls):
                break
        sprites = _emit_sprites(self, secs)
        sx, sy, sz, ssect = self._start(secs)
        self.built = dict(sectors=sectors, walls=walls, sprites=sprites, wall_src=wall_src,
                          start=(sx, sy, sz), ang=self.start_ang, sectnum=ssect)
        return self.built

    def sectors_at(self, x, y):
        """Every sector containing (x, y) (several where layers overlap; needs build())."""
        return [s for s in self.sectors
                if s.bbox[0] <= x <= s.bbox[2] and s.bbox[1] <= y <= s.bbox[3] and s.contains((x, y))]

    def find_sector(self, x, y, z=None, layer=None):
        """Index of the sector containing (x, y), or -1 (needs build()).  Where layers overlap: the sector of
        `layer`, else the one whose floor-to-ceiling span holds z, else the lowest layer's."""
        cands = self.sectors_at(x, y)
        if layer is not None:
            cands = [s for s in cands if s.layer == layer]
        if not cands:
            return -1
        if z is not None and len(set(s.layer for s in cands)) > 1:
            inz = [s for s in cands if s.ceil_z_at(x, y) - 256 <= z <= s.floor_z_at(x, y) + 256]
            if inz:
                cands = inz
        low = min(s.layer for s in cands)
        return min((s for s in cands if s.layer == low), key=lambda s: s.area).index

    def _start(self, secs):
        if self.start_pos is None:
            s = secs[0]
            p = G.interior_point(s.outer)
            self.start_pos = (int(p[0]), int(p[1]), None)
            self.notes.append('no start given: player starts in sector 0')
        x, y, z = self.start_pos
        sn = self.find_sector(x, y, z, self.start_layer)
        if sn < 0:
            raise BuildError('player start (%d, %d) is not inside any sector' % (x, y))
        if z is None:
            z = secs[sn].floor_z_at(x, y) - PLAYER_HEIGHT
        return x, y, z, sn

    def save(self, path):
        b = self.build()
        sprites = list(b['sprites'])
        # map info: this map follows the map kit rules (walk-through silent SE 7, sectors on several layers)
        sprites.append(_raw_sprite(Sprite(b['start'][0], b['start'][1], b['start'][2], T.MAPINFO, lotag=3,
                                          xvel=1, cstat=S_INVISIBLE, sectnum=b['sectnum'])))
        for kw in self.map_info:
            sprites.append(_raw_sprite(Sprite(b['start'][0], b['start'][1], b['start'][2], T.MAPINFO,
                                              cstat=S_INVISIBLE, sectnum=b['sectnum'], **kw)))
        if self.sky is not None:
            for i, c in enumerate(self.sky):
                sprites.append(_raw_sprite(Sprite(b['start'][0], b['start'][1], b['start'][2], T.MAPINFO,
                                                  lotag=i + 1, xvel=c[0], yvel=c[1], zvel=c[2],
                                                  cstat=S_INVISIBLE, sectnum=b['sectnum'])))
        return mapfile.write_map(path, b['sectors'], b['walls'], sprites, b['start'], b['ang'], b['sectnum'],
                                 version=self.version)

    def validate(self, **kw):
        from .validate import validate
        return validate(self, **kw)

    def preview(self, path, **kw):
        from .preview import preview
        return preview(self, path, **kw)


# ---------------------------------------------------------------------------------------------------------

def _all_loops(secs):
    for s in secs:
        yield s, s.outer
        for h in s.holes:
            yield s, h


def _lattice_points(a, b, n):
    """n - 1 integer points exactly on segment a-b, spread as evenly as the integer lattice allows."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    g = math.gcd(abs(dx), abs(dy))
    if g < 2:
        return []
    sx, sy = dx // g, dy // g
    js = sorted(set(max(1, min(g - 1, int(round(k * g / float(n))))) for k in range(1, n)))
    return [(a[0] + j * sx, a[1] + j * sy) for j in js]


def _split_u_overflow(secs, walls):
    """Insert points into every sector loop edge carrying a wall whose texture U overflows (tileinfo.wall_u):
    enough pieces that each stays under U_MAX even with the largest running panning (255).  Returns the number
    of edges split."""
    cut = {}
    for i, w in enumerate(walls):
        u = wall_u(walls, i)
        if u <= U_MAX:
            continue
        b = walls[w['point2']]
        a2, b2 = (w['x'], w['y']), (b['x'], b['y'])
        pics = [w['picnum']] + ([w['overpicnum']] if w['cstat'] & 16 else [])
        sc = min(u_scale(p) for p in pics)
        per = max(1.0, (U_MAX * sc - 255) / 8.0)          # largest xrepeat per piece
        n = int(math.ceil(w['xrepeat'] / per)) + (1 if w['xrepeat'] >= 255 else 0)
        key = (min(a2, b2), max(a2, b2))
        cut[key] = max(cut.get(key, 2), n, 2)
    if not cut:
        return 0
    done = [0]

    def split_loop(loop):
        out = []
        for k in range(len(loop)):
            a, c = loop[k], loop[(k + 1) % len(loop)]
            out.append(a)
            n = cut.get((min(a, c), max(a, c)))
            if n:
                pts = _lattice_points(a, c, n)
                if pts:
                    out.extend(pts)
                    done[0] += 1
        return out

    for s in secs:
        s.outer = split_loop(s.outer)
        s.holes = [split_loop(h) for h in s.holes]
    return done[0]


def _split_t_junctions(secs):
    """Insert into every loop edge the vertices of other loops that lie strictly inside it."""
    CELL = 1024
    grid = {}
    for s, loop in _all_loops(secs):
        for p in loop:
            grid.setdefault((p[0] // CELL, p[1] // CELL), set()).add(p)

    def split_loop(loop):
        out = []
        n = len(loop)
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            out.append(a)
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            found = []
            for cx in range(x0 // CELL, x1 // CELL + 1):
                for cy in range(y0 // CELL, y1 // CELL + 1):
                    for p in grid.get((cx, cy), ()):
                        if G.strictly_inside_segment(p, a, b):
                            found.append(p)
            if found:
                dx, dy = b[0] - a[0], b[1] - a[1]
                found = sorted(set(found), key=lambda p: (p[0] - a[0]) * dx + (p[1] - a[1]) * dy)
                out.extend(found)
        return out

    for s in secs:
        s.outer = split_loop(s.outer)
        s.holes = [split_loop(h) for h in s.holes]


def _auto_holes(m, secs):
    """A sector inside another one becomes (part of) a hole of the smallest sector containing it."""
    container = {}
    for s in secs:
        best = None
        ip = G.interior_point(s.outer)
        for c in secs:
            if c is s or c.area <= 0 or c.layer != s.layer:
                continue     # (a sector of another layer overlaps on purpose)
            if not (c.bbox[0] <= s.bbox[0] and c.bbox[1] <= s.bbox[1] and c.bbox[2] >= s.bbox[2]
                    and c.bbox[3] >= s.bbox[3]):
                continue
            if abs(G.signed_area(c.outer)) <= abs(G.signed_area(s.outer)):
                continue
            if G.point_in_polygon(ip, c.outer) != 1:
                continue
            if any(G.point_in_polygon(ip, h) == 1 for h in c.holes):
                continue
            if not all(G.point_in_polygon(p, c.outer) != 0 for p in s.outer):
                continue   # overlaps the outline: reported by validate
            if best is None or abs(G.signed_area(c.outer)) < abs(G.signed_area(best.outer)):
                best = c
        if best is not None:
            container[s.index] = best
    # Cut every group of inner sectors out of its container: region(C) minus region(members), by edge
    # cancellation.  Members inside C go along C's boundary in the same direction where they touch it,
    # so their reversed edges cancel C's edges there (the inner sector then borders whatever is beyond);
    # shared member-member edges cancel too.  Away from C's boundary the result is a hole.
    orig = dict((s.index, list(s.outer)) for s in secs)
    groups = {}
    for si, c in container.items():
        groups.setdefault(c.index, []).append(secs[si])
    for ci, members in sorted(groups.items(), key=lambda g: -abs(G.signed_area(orig[g[0]]))):
        c = secs[ci]
        # a sector under an open sky, at the sky's height and with no ceiling texture of its own, gets the sky
        if c.ceil.stat & PARALLAX:
            for s in members:
                if s.ceil.z == c.ceil.z and not s.ceil.stat & PARALLAX and getattr(s.ceil, 'auto_tex', False):
                    s.ceil.stat |= PARALLAX
                    s.ceil.picnum = c.ceil.picnum
        edges = {}

        def add(a, b):
            if edges.get((b, a)):
                edges[(b, a)] -= 1
                if not edges[(b, a)]:
                    del edges[(b, a)]
            else:
                edges[(a, b)] = edges.get((a, b), 0) + 1

        for loop in [orig[c.index]] + c.holes:
            for i in range(len(loop)):
                add(loop[i], loop[(i + 1) % len(loop)])
        for s in members:
            loop = orig[s.index]
            for i in range(len(loop)):
                add(loop[(i + 1) % len(loop)], loop[i])
        loops = _trace_loops(edges)
        outers = [l for l in loops if G.signed_area(l) > 0]
        holes = [l for l in loops if G.signed_area(l) < 0]
        if len(outers) != 1:
            m.notes.append('sectors %s cut %s into %d pieces: a sector must be one piece (split it into several '
                           'sectors)' % ([s.name for s in members], c.name, len(outers)))
            if not outers:
                continue
            outers.sort(key=lambda l: -G.signed_area(l))
        new = outers[0]
        # keep the first wall if it survived (slope hinge / relative alignment)
        fp, fn = c.outer[0], c.outer[1]
        start = None
        for i in range(len(new)):
            if new[i] == fp and G.on_segment(new[(i + 1) % len(new)], fp, fn) or \
                    new[i] == fp and G.on_segment(fn, fp, new[(i + 1) % len(new)]):
                start = i
                break
        if start is None:
            for i in range(len(new)):
                if G.on_segment(new[i], fp, fn) and G.on_segment(new[(i + 1) % len(new)], fp, fn):
                    start = i
                    break
        if start is None:
            start = 0
            if c.floor.slope_target or c.floor.heinum or c.ceil.slope_target or c.ceil.heinum or \
                    (c.floor.stat | c.ceil.stat) & RELATIVE:
                m.notes.append('%s: its first wall is covered by an inner sector, so its slope/relative '
                               'alignment uses another wall: give it first_wall=' % c.name)
        c.outer = new[start:] + new[:start]
        c.holes = holes
        c.auto_holes = []
        c.area = G.signed_area(c.outer) + sum(G.signed_area(h) for h in c.holes)
        for s in members:
            s.container = c


def _trace_loops(edges):
    """Chain directed edges {(a, b): count} into closed loops.  Where several edges leave a vertex, take
    the first one clockwise from the way back, which keeps regions that touch at a point apart."""
    out_of = {}
    for (a, b), n in edges.items():
        for _ in range(n):
            out_of.setdefault(a, []).append(b)
    loops = []
    while out_of:
        a = next(iter(out_of))
        b = out_of[a].pop()
        if not out_of[a]:
            del out_of[a]
        loop = [a]
        prev, cur = a, b
        while cur != a:
            loop.append(cur)
            cands = out_of.get(cur)
            if not cands:
                break
            if len(cands) == 1:
                nxt = cands[0]
            else:
                back = math.atan2(prev[1] - cur[1], prev[0] - cur[0])

                def cw(p):
                    d = (back - math.atan2(p[1] - cur[1], p[0] - cur[0])) % (2 * math.pi)
                    return d if d > 1e-12 else 2 * math.pi
                nxt = min(cands, key=cw)
            cands.remove(nxt)
            if not cands:
                del out_of[cur]
            prev, cur = cur, nxt
        if len(loop) >= 3 and cur == a:
            loops.append(loop)
    return loops


def _emit(m, secs):
    sectors = []
    walls = []
    wall_src = []     # per wall: (sector, loop index, point index in loop)
    for s in secs:
        wallptr = len(walls)
        for li, loop in enumerate(s.loops()):
            first = len(walls)
            n = len(loop)
            for i, p in enumerate(loop):
                walls.append(dict(x=p[0], y=p[1], point2=first + (i + 1) % n, nextwall=-1, nextsector=-1, cstat=0,
                                  picnum=0, overpicnum=0, shade=0, pal=0, xrepeat=8, yrepeat=8, xpanning=0,
                                  ypanning=0, lotag=0, hitag=0, extra=-1))
                wall_src.append((s, li, i))
        fl, cl = s.floor, s.ceil
        fh, ch = s._heinum(fl), s._heinum(cl)
        fstat = fl.stat | (SLOPED if fh else 0)
        cstat = cl.stat | (SLOPED if ch else 0)
        if not fh:
            fstat &= ~SLOPED
        if not ch:
            cstat &= ~SLOPED
        if abs(fh) > 32767 or abs(ch) > 32767:
            raise BuildError('%s: slope too steep' % s.name)
        sectors.append(dict(wallptr=wallptr, wallnum=len(walls) - wallptr, ceilingz=cl.z, floorz=fl.z,
                            ceilingstat=cstat, floorstat=fstat, ceilingpicnum=cl.picnum, ceilingheinum=ch,
                            ceilingshade=cl.shade, ceilingpal=cl.pal, ceilingxpanning=cl.xpan & 255,
                            ceilingypanning=cl.ypan & 255, floorpicnum=fl.picnum, floorheinum=fh,
                            floorshade=fl.shade, floorpal=fl.pal, floorxpanning=fl.xpan & 255,
                            floorypanning=fl.ypan & 255, visibility=s.visibility, filler=0, lotag=s.lotag,
                            hitag=s.hitag, extra=s.extra))
    return sectors, walls, wall_src


def _opening(sa, sb, a, b):
    """Height (z units) of the gap two sectors have in common at the middle of edge a-b."""
    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    return min(sa.floor_z_at(mx, my), sb.floor_z_at(mx, my)) - max(sa.ceil_z_at(mx, my), sb.ceil_z_at(mx, my))


def _link(walls, wall_src, secs, m=None):
    """Shared edges become two-sided walls.  Sectors of the same layer always link; sectors of different
    layers link where their floor-to-ceiling spans overlap there (stairs from one floor up to the next).
    A Build wall has one sector behind it: where several could link, same layer first, then the biggest
    common opening."""
    index = {}
    for i, w in enumerate(walls):
        b = walls[w['point2']]
        index.setdefault(((w['x'], w['y']), (b['x'], b['y'])), []).append(i)
    pairs = []
    for i, w in enumerate(walls):
        b = walls[w['point2']]
        a2, b2 = (w['x'], w['y']), (b['x'], b['y'])
        si = wall_src[i][0]
        for j in index.get((b2, a2), []):
            sj = wall_src[j][0]
            if j <= i or sj is si:
                continue
            if si.layer == sj.layer:
                pairs.append(((1, 0), i, j))
            else:
                gap = _opening(si, sj, a2, b2)
                if gap > 0:
                    pairs.append(((0, gap), i, j))
    pairs.sort(key=lambda p: (-p[0][0], -p[0][1], p[1], p[2]))
    for score, i, j in pairs:
        wi, wj = walls[i], walls[j]
        if wi['nextwall'] < 0 and wj['nextwall'] < 0:
            wi['nextwall'], wi['nextsector'] = j, wall_src[j][0].index
            wj['nextwall'], wj['nextsector'] = i, wall_src[i][0].index
        elif m is not None and score[0] == 0:
            si, sj = wall_src[i][0], wall_src[j][0]
            b = walls[wi['point2']]
            m.infos.append('%s and %s (layers %d, %d) meet at (%d, %d)-(%d, %d) but that wall already opens '
                           'into another sector (a Build wall has one sector behind it): it stays solid there'
                           % (si.name, sj.name, si.layer, sj.layer, wi['x'], wi['y'], b['x'], b['y']))


def _edge_style(s, a, b):
    """Per-edge style of sector s for the (sub)wall a->b: the style of the original edge containing it."""
    st = s.edge_styles.get(_key(a, b))
    if st is not None:
        return st
    for (p, q), v in s.edge_styles.items():
        if G.on_segment(a, p, q) and G.on_segment(b, p, q):
            return v
    return None


def _apply_styles(m, secs, walls, wall_src):
    # 'pane' rules (windows): glass on the wall pair between the window and its first (or every) neighbour
    pane = {}
    for kind, ra, rb, rst in m.rules:
        if kind != 'pane':
            continue
        sec_walls = [i for i, w in enumerate(walls) if wall_src[i][0] is ra and w['nextsector'] >= 0]
        nbs = sorted(set(walls[i]['nextsector'] for i in sec_walls))
        if not nbs:
            m.notes.append('window %s has no neighbours' % ra.name)
            continue
        targets = set(nbs) if rb == 'both' else {nbs[0]}
        for i in sec_walls:
            if walls[i]['nextsector'] in targets:
                pane[i] = rst
                pane[walls[i]['nextwall']] = rst
    for i, w in enumerate(walls):
        s = wall_src[i][0]
        b = walls[w['point2']]
        a2, b2 = (w['x'], w['y']), (b['x'], b['y'])
        st = s.wall
        es = _edge_style(s, a2, b2)
        if es is not None:
            st = st.merged(es)
        ns = w['nextsector']
        if ns >= 0:
            # the other side's own edge style for this edge also styles the facing wall when asked
            other = secs[ns]
            if other.facing is not None:
                st = st.merged(other.facing)
            for kind, ra, rb, rst in m.rules:
                if kind == 'between' and ra is s and rb is other:
                    st = st.merged(rst)
        if i in pane:
            st = st.merged(pane[i])
        w['_style'] = st
    # textures: repeats and continuous panning along each loop
    for i, w in enumerate(walls):
        st = w.pop('_style')
        for k in ('picnum', 'overpicnum', 'shade', 'pal', 'cstat', 'ypanning', 'lotag', 'hitag', 'extra'):
            v = st.get(k)
            if v is not None:
                w[k] = v
        w['cstat'] = (w['cstat'] | st.get('cstat_add', 0)) & ~st.get('cstat_remove', 0)
        w['_st'] = st
    # loops: consecutive walls sharing point2 chains
    seen = set()
    for i in range(len(walls)):
        if i in seen:
            continue
        loop = []
        j = i
        while j not in seen:
            seen.add(j)
            loop.append(j)
            j = walls[j]['point2']
        cum = 0
        for j in loop:
            w = walls[j]
            st = w.pop('_st')
            b = walls[w['point2']]
            L = math.hypot(b['x'] - w['x'], b['y'] - w['y'])
            scale = st.get('scale', 1.0)
            units = st.get('units')
            if units is not None:
                ux, uy = units if isinstance(units, (tuple, list)) else (units, units)
                tw, th = tile_size(w['picnum'])
                xr0, yr0 = L * tw / (8.0 * ux), th * 128.0 / uy
            else:
                xr0, yr0 = L * scale / 128.0, 8 * scale
            xr = st.get('xrepeat')
            if xr is None:
                xr = max(1, min(255, int(round(xr0))))
            yr = st.get('yrepeat')
            if yr is None:
                yr = max(1, min(255, int(round(yr0))))
            w['xrepeat'], w['yrepeat'] = xr, yr
            if st.get('restart'):
                cum = 0
            xp = st.get('xpanning')
            w['xpanning'] = (xp if xp is not None else cum) & 255
            cum += xr * 8


def _raw_sprite(sp):
    return dict(x=sp.x, y=sp.y, z=sp.z, cstat=sp.cstat, picnum=sp.picnum, shade=sp.shade, pal=sp.pal,
                clipdist=sp.clipdist, filler=0, xrepeat=sp.xrepeat, yrepeat=sp.yrepeat, xoffset=sp.xoffset,
                yoffset=sp.yoffset, sectnum=sp.sectnum, statnum=sp.statnum, ang=sp.ang & 2047, owner=sp.owner,
                xvel=sp.xvel, yvel=sp.yvel, zvel=sp.zvel, lotag=sp.lotag, hitag=sp.hitag, extra=sp.extra)


def _emit_sprites(m, secs):
    out = []
    for sp in m.sprites:
        sn = sp.sectnum
        if sn is None:
            sn = m.find_sector(sp.x, sp.y, sp.z, sp.layer)
            if sn < 0:
                raise BuildError('sprite (picnum %d) at (%d, %d) is not inside any sector%s'
                                 % (sp.picnum, sp.x, sp.y, '' if sp.layer is None else ' of layer %d' % sp.layer))
            if sp.layer is None and sp.z is None and len(set(s.layer for s in m.sectors_at(sp.x, sp.y))) > 1:
                m.notes.append('sprite (picnum %d) at (%d, %d) is where layers overlap: put in layer %d; give it '
                               'layer= (or z=)' % (sp.picnum, sp.x, sp.y, secs[sn].layer))
        z = sp.z
        if z is None:
            z = secs[sn].floor_z_at(sp.x, sp.y) + sp.z_offset
        r = _raw_sprite(sp)
        r['sectnum'] = sn
        r['z'] = int(z)
        out.append(r)
    return out
