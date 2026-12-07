"""Look checks: what the DN64 renderer draws wrong in a map that is otherwise valid (STARLIGHT MALL round 6,
after a play test: decals and signs flickering, a switch sunk into its wall, a door that looks different from
each side).  look_checks(m) builds the map and returns a list of Hit; validate() adds one warning per kind of
hit (how many, the worst few); report(m) prints every hit.

The renderer (source/rr/src/n64/reality_render.cpp) draws with a 24-bit depth buffer in view units of half a
Build xy unit, and rounds what it draws to them: wall vertices (x >> 1, z >> 5) and wall sprites' corners
(int16 of x / 2) to 2 xy units, floor sprites' heights to 32 z units ((-z) >> 5).  Two surfaces closer than
one such step can come out as the same plane, and the depth buffer then shows one or the other at random
(flicker, stripes: z-fighting).

The ROM's way, measured on the 34 stock boards (numbers only, no pictures): 2603 of its 2747 wall sprites
carry cstat 16384 (S_ZPUSH), which makes the renderer draw them max(4, distance / 120) view units (8 xy units
or more) forward along their facing; 2263 of those sit 0-1 units off their wall and rely on it.  Of the 78
wall sprites without the bit that stand next to a parallel wall, 77 sit 8 units or more off it.  Every floor
sprite lying on a floor or a ceiling (146 + 8) carries the bit too: the renderer moves a floor sprite with it
whose z is exactly its sector's floor or ceiling height toward the eye.  The kit's own convention: decals 64
over their floor (floor_sprite in levels/mall.py), wall sprites 8 off their wall.

Checks (thresholds and why):
  wall_gap      a wall sprite whose plane lies closer than WALL_GAP = 4 xy units to a parallel wall its extent
                overlaps.  Under 2 units the rounding can put it on
                the wall's plane; 4 (two view units) keeps at least one step between them after rounding, which
                the 24-bit buffer separates at any distance a map has (the ROM keeps 8: S_ZPUSH or 8 off).
                Sprites with S_ZPUSH and the wall behind them are left out (the renderer pushes them off it).
  wall_cut      a wall sprite that cuts through a wall (its extent crosses a wall where the wall is drawn, more
                than STICK units of it on each side), or a one-sided one standing less than FRONT units behind a
                wall it faces (hidden by it), or one sticking out above its sector's ceiling / below its floor
                (more than CUT_Z) where nothing hides it.
  flat_surface  a floor-aligned sprite closer than FLAT_GAP = 64 z units (two rounding steps of 32) to a floor
                or ceiling under / over its footprint (its middle and four corners pulled 20% in).  S_ZPUSH
                sprites exactly at their own sector's floor or ceiling are left out (the ROM's way).
  flat_flat     two flat sprites whose footprints overlap (more than OVERLAP units) less than FLAT_GAP apart.
                Pairs that are never drawn together (one-sided, one seen from above, one from below) are left out.
  wall_wall     two wall sprites on the same plane (less than WALL_GAP apart, within PARALLEL) whose extents
                overlap; pairs of one-sided sprites facing opposite ways are left out.
  size          a wall sprite, or a wall's tile copy, bigger than DN64 draws that kind of thing: switches and
                buttons, signs, other wall decorations.  Limit: the ROM boards' p90 world size for that tile
                (tiles it places 5 times or more; ROM_TILE_P90) or for its kind (ROM_KIND_P90), times MARGIN.
                Wall switches and buttons (wall sprites) are held tighter: the ROM boards' median world size for
                that switch tile (ROM_SWITCH_MEDIAN; the median of every switch, 256 x 256, for the tiles not
                in it), no margin: the play-test found a button at the ROM's p90 too big.
                A tile the map also uses as a wall, floor or ceiling texture is architecture (glass, a beam, a
                shutter): not limited.  Kinds: the ROM's switch tiles; its sign tiles (ROM_SIGNS); new tiles
                whose texture file name says sign / neon / arrow / board / prices / placard / notice / plate;
                everything else decor.
  two_sided     a two-sided wall whose two sides differ in what makes them look or act alike: masked (one side
                see-through, the other drawn as an opening), masked picture, translucency, and on a masked wall
                blocking and hitscan.  (Build and the DN64 renderer draw a masked wall from the side being looked
                at only.)
  one_way       (quiet: report() lists it, validate does not) an unmasked two-sided wall that blocks from one
                side only: void edges, parapets, ledges, mostly on purpose.
  thin_faces    a thin sector (door, window, glass panel: at most THIN units deep between two rooms) whose two
                faces show different things: the closed door's picture on one side and another picture, glass
                or an opening on the other, or two different glasses.  A closed sector counts as a door only
                with a door lotag (20-23, 25, 26); closed sectors that never open are walls, left out.
  back_face     a one-sided wall sprite (boards, a shutter, a sign) at most FRONT units from a two-sided wall
                (in front of it, or behind it seen through it), half its width or more on it and 1024 z or more
                of it in the opening, with room for a player behind it: from behind it is not drawn, and the
                glass or the opening shows instead.  Sprites only poking up over a raised block are left out.

covered_switches(m), apart from the look checks (validate reports each hit as an error): a wall sprite on a switch's
plane or up to COVER units in front of it, over it: a sign or a plate hiding a switch or the level's exit button.
"""
import math
import os
import re

from . import geometry as G
from .builder import PLAYER_HEIGHT
from .tileinfo import ASSETS, tile_size

WALL_GAP = 4        # xy units: a wall sprite's plane at least this far from a parallel wall / wall sprite
FLAT_GAP = 64       # z units: a flat sprite at least this far from a floor, a ceiling or another flat sprite
PARALLEL = 0.035    # |sin| of the angle under which a wall sprite counts as parallel to a wall (2 degrees)
OVERLAP = 8         # xy units two extents / footprints must share to count as overlapping
CUT_Z = 64          # z units a wall sprite may stick out above its ceiling / below its floor
STICK = 16          # xy units of a wall sprite that may end inside a wall it crosses (its end tucked in)
FRONT = 16          # xy units: a one-sided wall sprite this close behind a wall it faces is hidden by it
THIN = 192          # xy units: the depth of a door, window or panel sector
MARGIN = 1.25       # size limits: the ROM's p90 times this
S_ZPUSH = 16384     # sprite cstat bit: the DN64 renderer pushes the sprite toward the eye (see above)

# ---- the ROM reference (34 stock boards; the sprite records RT_LoadBoard reads, unscaled; world size in xy units:
# width = tile width * xrepeat / 4, height = tile height * yrepeat / 4).  Wall sprites per kind: switch 716 (tiles
# below), sign 53 (ROM_SIGNS), decor 1693 (every other wall sprite whose tile the boards never use as a wall, floor
# or ceiling texture; 279 that do are architecture).  p90 width, height:
ROM_KIND_P90 = {'switch': (512, 372), 'sign': (960, 540), 'decor': (1024, 984)}
# wall switches: the median world size per switch tile over its 716 wall-sprite switches (round 6b: what a wall
# sprite switch may be, no margin; 256 x 256 for switch tiles the boards never place as wall sprites)
ROM_SWITCH_MEDIAN = {
    130: (520, 256), 132: (256, 256), 133: (256, 256), 134: (256, 256), 136: (256, 256), 138: (256, 256),
    139: (256, 256), 140: (256, 256), 141: (256, 256), 142: (452, 372), 146: (256, 256), 162: (256, 256),
    164: (256, 256), 165: (256, 256), 166: (256, 256), 167: (256, 256), 170: (512, 256), 712: (160, 256),
    713: (160, 256), 860: (360, 592), 862: (472, 256), 864: (256, 160), 1111: (256, 256), 1122: (256, 256),
    1142: (320, 320), 1155: (196, 272),
}
ROM_SWITCH_ALL = (256, 256)
ROM_WALL_P90 = {'switch': (853, 745)}     # 97 walls with a switch tile: one tile copy's size on the wall
# the game's switch tiles (names.h: *SWITCH*, *BUTTON*, SLOTDOOR) and their other frames
SWITCH_TILES = frozenset([130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 146, 147, 162, 163, 164,
                          165, 166, 167, 170, 171, 712, 713, 860, 861, 862, 863, 864, 865, 1111, 1112, 1122, 1123, 1142,
                          1143, 1155, 1156])
# ROM tiles that are signs (EXIT, EMPLOYEES ONLY, RESTROOM, OUT OF ORDER, GRAND OPENING, NO ADMITTANCE, DEMOLITION,
# CONDEMNED, the Duke Burger menu board, the arcade and cinema neons)
ROM_SIGNS = frozenset([961, 4607, 1040, 1042, 4553, 841, 849, 949, 4246, 3679, 3728])
# p90 width, height per tile the ROM places as a wall sprite 5 times or more (switches, signs; decor 10 or more)
ROM_TILE_P90 = {
    130: (520, 256), 132: (256, 512), 133: (256, 256), 134: (304, 344), 136: (256, 256), 138: (256, 256),
    139: (256, 256), 140: (328, 344), 142: (678, 604), 162: (256, 256), 164: (256, 304), 165: (256, 256),
    166: (296, 312), 170: (512, 256), 712: (160, 256), 713: (160, 256), 860: (480, 592), 864: (512, 320),
    1111: (272, 304), 1122: (256, 256), 1142: (328, 320), 1155: (288, 340),
    961: (576, 288), 1040: (324, 432), 1042: (560, 450), 4553: (896, 1152), 4607: (1024, 256),
    62: (48, 48), 388: (544, 88), 499: (528, 528), 502: (552, 528), 514: (1536, 736), 544: (744, 480),
    546: (560, 800), 571: (420, 770), 574: (405, 179), 592: (464, 290), 601: (248, 176), 917: (200, 272),
    932: (1008, 1899), 1022: (630, 1070), 1048: (192, 2064), 1053: (160, 320), 1058: (272, 384), 1060: (576, 512),
    1061: (3184, 1074), 1069: (120, 192), 1176: (496, 240), 1177: (576, 272), 1250: (1392, 384),
    2271: (1528, 1361), 2294: (139, 209), 2295: (224, 416), 2302: (1096, 1035), 2303: (1160, 1058),
    2566: (320, 100), 2944: (338, 280), 2966: (384, 256), 2970: (240, 512), 2973: (192, 256), 2979: (216, 288),
    2980: (168, 256), 2985: (176, 256), 2992: (480, 448), 2993: (240, 320), 2994: (480, 320), 3600: (384, 480),
    3610: (192, 224), 3730: (634, 418), 3760: (510, 880), 3895: (464, 221), 3897: (774, 928), 4371: (330, 277),
}
SIGN_NAME = re.compile(r'sign|neon|arrow|board|prices|placard|notice|plate')

CHECKS = ('wall_gap', 'wall_cut', 'flat_surface', 'flat_flat', 'wall_wall', 'size', 'two_sided', 'thin_faces',
          'back_face', 'one_way')
QUIET = frozenset(['one_way'])      # report() lists these, summary() (validate's warnings) does not
DOOR_LOTAGS = frozenset([20, 21, 22, 23, 25, 26])   # sector effectors' door tags: a closed sector that opens


class Hit(object):
    """One finding: check (one of CHECKS), what ('sprite' / 'wall' / 'sector'), index (sprite, wall or sector
    number in the built map), x, y, z, picnum, sector (name), score (bigger = worse, for sorting), msg."""

    def __init__(self, check, what, index, x, y, z, picnum, sector, score, msg):
        self.check, self.what, self.index = check, what, index
        self.x, self.y, self.z, self.picnum, self.sector = x, y, z, picnum, sector
        self.score, self.msg = score, msg

    def line(self):
        return '%s %s %d at (%d, %d, %d) tile %d in %s: %s' % (self.check, self.what, self.index, self.x, self.y,
                                                              self.z, self.picnum, self.sector, self.msg)


_names = None


def tile_names():
    """{tile: name} of the new tiles, from their texture file names (<tile>_<name>.png)."""
    global _names
    if _names is None:
        _names = {}
        if os.path.isdir(ASSETS):
            for group in os.listdir(ASSETS):
                d = os.path.join(ASSETS, group, 'textures')
                if os.path.isdir(d):
                    for fn in os.listdir(d):
                        head, _, rest = fn.partition('_')
                        if fn.lower().endswith('.png') and head.isdigit():
                            _names[int(head)] = rest[:-4]
    return _names


def tile_kind(pic, surfaces=()):
    """'switch', 'sign', 'decor', or 'arch' (a tile also used as a surface texture of the map: not limited)."""
    if pic in SWITCH_TILES:
        return 'switch'
    if pic in ROM_SIGNS or (pic >= 20000 and SIGN_NAME.search(tile_names().get(pic, ''))):
        return 'sign'
    if pic in surfaces:
        return 'arch'
    return 'decor'


def size_limit(pic, kind, on_wall=False):
    if kind == 'switch' and not on_wall:
        return ROM_SWITCH_MEDIAN.get(pic, ROM_SWITCH_ALL)
    if on_wall and kind in ROM_WALL_P90:
        w, h = ROM_WALL_P90[kind]
    else:
        w, h = ROM_TILE_P90.get(pic) or ROM_KIND_P90[kind]
    return w * MARGIN, h * MARGIN


# ------------------------------------------------------------------------------------------------ geometry

def _s8(v):
    return v - 256 if v > 127 else v


def wall_sprite_box(sp):
    """(x, y, ux, uy, fx, fy, half width, top z, bottom z) of a wall-aligned sprite: its plane runs along (ux, uy),
    it faces (fx, fy).  As RT_DrawSpriteFlat: width = tile width * xrepeat / 4, height = tile height * yrepeat * 4
    z units, bottom at z (cstat 128: centred on z), yoffset raises it."""
    tw, th = tile_size(sp['picnum'])
    a = (sp['ang'] & 2047) * math.pi / 1024.0
    fx, fy = math.cos(a), math.sin(a)
    hw = tw * sp['xrepeat'] / 8.0
    h = th * sp['yrepeat'] * 4.0
    bot = sp['z'] - _s8(sp['yoffset']) * sp['yrepeat'] * 4.0
    if sp['cstat'] & 128:
        bot += h / 2.0
    return sp['x'], sp['y'], -fy, fx, fx, fy, hw, bot - h, bot


def flat_sprite_corners(sp, shrink=1.0):
    """Corners of a floor-aligned sprite's footprint (as RT_DrawSpriteFloor: the picture's width across ang, its
    height along ang), pulled toward the middle by `shrink` (1 = the full footprint)."""
    tw, th = tile_size(sp['picnum'])
    a = (sp['ang'] & 2047) * math.pi / 1024.0
    ax, ay = math.cos(a), math.sin(a)            # along ang: the picture's height
    hx, hy = -ay, ax                             # across: its width
    hl = th * sp['yrepeat'] / 8.0 * shrink
    hw = tw * sp['xrepeat'] / 8.0 * shrink
    x, y = sp['x'], sp['y']
    return [(x + ax * hl + hx * hw, y + ay * hl + hy * hw), (x - ax * hl + hx * hw, y - ay * hl + hy * hw),
            (x - ax * hl - hx * hw, y - ay * hl - hy * hw), (x + ax * hl - hx * hw, y + ay * hl - hy * hw)]


def _sat_overlap(p, q):
    """Smallest penetration depth of two convex quads along their edge normals (<= 0: apart)."""
    best = None
    for poly in (p, q):
        for i in range(len(poly)):
            ex, ey = poly[(i + 1) % len(poly)][0] - poly[i][0], poly[(i + 1) % len(poly)][1] - poly[i][1]
            L = math.hypot(ex, ey)
            if L < 1e-9:
                continue
            nx, ny = -ey / L, ex / L
            a = [v[0] * nx + v[1] * ny for v in p]
            b = [v[0] * nx + v[1] * ny for v in q]
            d = min(max(a), max(b)) - max(min(a), min(b))
            if best is None or d < best:
                best = d
    return best if best is not None else 0


def _overlap(a0, a1, b0, b1):
    return min(max(a0, a1), max(b0, b1)) - max(min(a0, a1), min(b0, b1))


class _Grid(object):
    def __init__(self, cell=1024):
        self.cell, self.d = cell, {}

    def add(self, item, x0, y0, x1, y1):
        c = self.cell
        for cx in range(int(math.floor(min(x0, x1) / c)), int(math.floor(max(x0, x1) / c)) + 1):
            for cy in range(int(math.floor(min(y0, y1) / c)), int(math.floor(max(y0, y1) / c)) + 1):
                self.d.setdefault((cx, cy), []).append(item)

    def near(self, x0, y0, x1, y1):
        c, seen = self.cell, set()
        for cx in range(int(math.floor(min(x0, x1) / c)), int(math.floor(max(x0, x1) / c)) + 1):
            for cy in range(int(math.floor(min(y0, y1) / c)), int(math.floor(max(y0, y1) / c)) + 1):
                for it in self.d.get((cx, cy), ()):
                    if it not in seen:
                        seen.add(it)
                        yield it


class _Ctx(object):
    """The built map with what the checks share: wall -> sector, drawn spans of walls, grids."""

    def __init__(self, m):
        self.m = m
        b = m.build()
        self.b = b
        self.walls, self.sectors, self.sprites = b['walls'], b['sectors'], b['sprites']
        self.secs = m.sectors
        self.sect_of = [b['wall_src'][i][0].index for i in range(len(self.walls))]
        self.seg_grid = _Grid(512)
        for i, w in enumerate(self.walls):
            if 0 <= w['nextwall'] < i:
                continue                      # one entry per wall pair
            q = self.walls[w['point2']]
            self.seg_grid.add(i, w['x'], w['y'], q['x'], q['y'])
        self.surfaces = set()
        for sct in self.sectors:
            self.surfaces.add(sct['floorpicnum'])
            if not sct['ceilingstat'] & 1:
                self.surfaces.add(sct['ceilingpicnum'])
        for w in self.walls:
            self.surfaces.add(w['picnum'])
            if w['cstat'] & (16 | 32):
                self.surfaces.add(w['overpicnum'])

    def name(self, sn):
        s = self.secs[sn]
        return '%s#%d(L%d)' % (s.name, sn, s.layer)

    def ends(self, i):
        w = self.walls[i]
        q = self.walls[w['point2']]
        return (w['x'], w['y']), (q['x'], q['y'])

    def spans(self, i, x, y):
        """z spans (top, bottom) where wall i (and its other side) is drawn at (x, y): a one-sided wall floor to
        ceiling; a two-sided one its upper and lower parts (no upper part between two sky ceilings) and, where
        either side is masked or one-way, the opening."""
        w = self.walls[i]
        s = self.secs[self.sect_of[i]]
        if w['nextsector'] < 0:
            return [(s.ceil_z_at(x, y), s.floor_z_at(x, y))]
        n = self.secs[w['nextsector']]
        c1, c2, f1, f2 = s.ceil_z_at(x, y), n.ceil_z_at(x, y), s.floor_z_at(x, y), n.floor_z_at(x, y)
        out = []
        sky = self.sectors[s.index]['ceilingstat'] & 1 and self.sectors[n.index]['ceilingstat'] & 1
        if c1 != c2 and not sky:
            out.append((min(c1, c2), max(c1, c2)))
        if f1 != f2:
            out.append((min(f1, f2), max(f1, f2)))
        nw = self.walls[w['nextwall']]
        if (w['cstat'] | nw['cstat']) & (16 | 32) and max(c1, c2) < min(f1, f2):
            out.append((max(c1, c2), min(f1, f2)))
        return out

    def find(self, x, y, z, layer):
        k = self.m.find_sector(x, y, z, layer)
        return k


def _vert_overlap(spans, top, bot, need=32):
    return max([min(bot, b) - max(top, t) for (t, b) in spans] or [-1]) > need


# ------------------------------------------------------------------------------------------------ the checks

def _check_wall_sprites(c, hits):
    for k, sp in enumerate(c.sprites):
        if sp['cstat'] & 48 != 16 or sp['cstat'] & 32768 or sp['picnum'] <= 10:
            continue
        x, y, ux, uy, fx, fy, hw, top, bot = wall_sprite_box(sp)
        if hw < 1:
            continue
        sec = c.secs[sp['sectnum']]
        where = c.name(sp['sectnum'])
        p0 = (x - ux * hw, y - uy * hw)
        p1 = (x + ux * hw, y + uy * hw)
        one = bool(sp['cstat'] & 64)
        gap = None
        cut = None
        for i in c.seg_grid.near(p0[0] - 16, p0[1] - 16, p1[0] + 16, p1[1] + 16):
            a, b = c.ends(i)
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            if L < 1:
                continue
            sin = (dx * uy - dy * ux) / L
            if abs(sin) < PARALLEL:
                s0 = (a[0] - x) * ux + (a[1] - y) * uy
                s1 = (b[0] - x) * ux + (b[1] - y) * uy
                if _overlap(s0, s1, -hw, hw) < OVERLAP:
                    continue
                d = abs((x - a[0]) * dy - (y - a[1]) * dx) / L
                front = one and (a[0] - x) * fx + (a[1] - y) * fy > 0     # the wall is in front of a one-sided sprite
                if d >= (FRONT if front else WALL_GAP):
                    continue
                # test the wall's drawn spans at the middle of the part both share
                mid = (max(min(s0, s1), -hw) + min(max(s0, s1), hw)) / 2.0
                if not _vert_overlap(c.spans(i, x + ux * mid, y + uy * mid), top, bot):
                    continue
                if front and d >= 0.5:
                    hid = _overlap(s0, s1, -hw, hw)          # how much of its width the wall hides
                    if cut is None or hid > cut[0]:
                        cut = (hid, i, 'stands %.0f units behind wall %d, facing it (%.0f units of its width hidden '
                                       'where the wall is drawn)' % (d, i, hid))
                    continue
                if sp['cstat'] & S_ZPUSH and one:
                    continue                      # the renderer pushes it off the wall behind it
                if gap is None or d < gap[0]:
                    gap = (d, i)
            else:
                # crossing: the sprite's extent and the wall cross strictly inside both
                den = dx * uy - dy * ux
                t = ((x - a[0]) * uy - (y - a[1]) * ux) / den        # along the wall 0..1
                u = ((x - a[0]) * dy - (y - a[1]) * dx) / den        # along the sprite -hw..hw
                if not (2.0 / L < t < 1 - 2.0 / L):
                    continue
                stick = min(hw - u, hw + u)       # the shorter end beyond the wall
                if stick < STICK:
                    continue
                if not _vert_overlap(c.spans(i, a[0] + dx * t, a[1] + dy * t), top, bot):
                    continue
                if cut is None or stick > cut[0]:
                    cut = (stick, i, 'cuts through wall %d (%.0f units of it beyond the wall)' % (i, stick))
        if gap is not None:
            d, i = gap
            hits.append(Hit('wall_gap', 'sprite', k, x, y, sp['z'], sp['picnum'], where, WALL_GAP - d + hw / 256.0,
                            '%.1f units off wall %d (needs %d, or cstat %d as the ROM does); %.0f x %.0f'
                            % (d, i, WALL_GAP, S_ZPUSH, 2 * hw, (bot - top) / 16.0)))
        # above the ceiling / below the floor of its sector (not under an open sky)
        cz, fz = sec.ceil_z_at(x, y), sec.floor_z_at(x, y)
        if top < cz - CUT_Z and not c.sectors[sp['sectnum']]['ceilingstat'] & 1:
            st = (cz - top) / 16.0
            if cut is None or st > cut[0]:
                cut = (st, -1, 'sticks out %.0f units above its ceiling (top z %d, ceiling %d)' % (st, top, cz))
        if bot > fz + CUT_Z:
            st = (bot - fz) / 16.0
            if cut is None or st > cut[0]:
                cut = (st, -1, 'sticks out %.0f units below its floor (bottom z %d, floor %d)' % (st, bot, fz))
        if cut is not None:
            hits.append(Hit('wall_cut', 'sprite', k, x, y, sp['z'], sp['picnum'], where, cut[0],
                            cut[2] + '; %.0f x %.0f' % (2 * hw, (bot - top) / 16.0)))


def _check_flat_sprites(c, hits):
    flats = []
    for k, sp in enumerate(c.sprites):
        if sp['cstat'] & 48 != 32 or sp['cstat'] & 32768 or sp['picnum'] <= 10:
            continue
        flats.append(k)
        layer = c.secs[sp['sectnum']].layer
        own = c.sectors[sp['sectnum']]
        if sp['cstat'] & S_ZPUSH and sp['z'] in (own['floorz'], own['ceilingz']):
            continue
        pts = [(sp['x'], sp['y'])] + flat_sprite_corners(sp, 0.8)
        worst = None
        for (px, py) in pts:
            sn = c.find(px, py, sp['z'], layer)
            if sn < 0:
                continue
            s = c.secs[sn]
            for what, z in (('floor', s.floor_z_at(px, py)), ('ceiling', s.ceil_z_at(px, py))):
                if what == 'ceiling' and c.sectors[sn]['ceilingstat'] & 1:
                    continue
                d = abs(z - sp['z'])
                if d < FLAT_GAP and (worst is None or d < worst[0]):
                    worst = (d, what, sn, z)
        if worst is not None:
            d, what, sn, z = worst
            tw, th = tile_size(sp['picnum'])
            hits.append(Hit('flat_surface', 'sprite', k, sp['x'], sp['y'], sp['z'], sp['picnum'],
                            c.name(sp['sectnum']), FLAT_GAP - d + tw * sp['xrepeat'] / 1024.0,
                            '%d z units from the %s of %s (z %d; needs %d)' % (d, what, c.name(sn), z, FLAT_GAP)))
    # pairs
    grid = _Grid(512)
    boxes = {}
    for k in flats:
        q = flat_sprite_corners(c.sprites[k])
        boxes[k] = q
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        grid.add(k, min(xs), min(ys), max(xs), max(ys))
    done = set()
    for k in flats:
        a = c.sprites[k]
        q = boxes[k]
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        for j in grid.near(min(xs), min(ys), max(xs), max(ys)):
            if j == k or (min(j, k), max(j, k)) in done:
                continue
            done.add((min(j, k), max(j, k)))
            bsp = c.sprites[j]
            dz = abs(a['z'] - bsp['z'])
            if dz >= FLAT_GAP:
                continue
            if a['cstat'] & 64 and bsp['cstat'] & 64 and (a['cstat'] & 8) != (bsp['cstat'] & 8):
                continue                          # one seen from above only, the other from below only
            pen = _sat_overlap(q, boxes[j])
            if pen < OVERLAP:
                continue
            hits.append(Hit('flat_flat', 'sprite', k, a['x'], a['y'], a['z'], a['picnum'], c.name(a['sectnum']),
                            pen / 16.0 + (FLAT_GAP - dz) / 64.0,
                            'overlaps flat sprite %d (tile %d at (%d, %d, %d)) by %.0f units, %d z units apart'
                            % (j, bsp['picnum'], bsp['x'], bsp['y'], bsp['z'], pen, dz)))


def _check_wall_wall(c, hits):
    grid = _Grid(512)
    box = {}
    for k, sp in enumerate(c.sprites):
        if sp['cstat'] & 48 != 16 or sp['cstat'] & 32768 or sp['picnum'] <= 10:
            continue
        box[k] = wall_sprite_box(sp)
        x, y, ux, uy, fx, fy, hw, top, bot = box[k]
        grid.add(k, x - abs(ux) * hw - 8, y - abs(uy) * hw - 8, x + abs(ux) * hw + 8, y + abs(uy) * hw + 8)
    done = set()
    for k, (x, y, ux, uy, fx, fy, hw, top, bot) in box.items():
        for j in grid.near(x - abs(ux) * hw - 8, y - abs(uy) * hw - 8, x + abs(ux) * hw + 8, y + abs(uy) * hw + 8):
            if j == k or (min(j, k), max(j, k)) in done:
                continue
            done.add((min(j, k), max(j, k)))
            x2, y2, ux2, uy2, fx2, fy2, hw2, top2, bot2 = box[j]
            if abs(ux * uy2 - uy * ux2) > PARALLEL:
                continue
            d = abs((x2 - x) * fx + (y2 - y) * fy)
            if d >= WALL_GAP:
                continue
            s = (x2 - x) * ux + (y2 - y) * uy
            if _overlap(-hw, hw, s - hw2, s + hw2) < OVERLAP or min(bot, bot2) - max(top, top2) < 32:
                continue
            a, b = c.sprites[k], c.sprites[j]
            if a['cstat'] & 64 and b['cstat'] & 64 and fx * fx2 + fy * fy2 < 0:
                continue                          # back to back, each seen from its own side only
            hits.append(Hit('wall_wall', 'sprite', k, x, y, a['z'], a['picnum'], c.name(a['sectnum']),
                            WALL_GAP - d + min(hw, hw2) / 128.0,
                            'on the plane of wall sprite %d (tile %d at (%d, %d, %d)), %.1f units apart, extents overlap'
                            % (j, b['picnum'], b['x'], b['y'], b['z'], d)))


def _check_sizes(c, hits):
    names = tile_names()
    for k, sp in enumerate(c.sprites):
        if sp['cstat'] & 48 != 16 or sp['cstat'] & 32768 or sp['picnum'] <= 10:
            continue
        kind = tile_kind(sp['picnum'], c.surfaces)
        if kind == 'arch':
            continue
        tw, th = tile_size(sp['picnum'])
        w, h = tw * sp['xrepeat'] / 4.0, th * sp['yrepeat'] / 4.0
        lw, lh = size_limit(sp['picnum'], kind)
        if w > lw or h > lh:
            r = max(w / lw, h / lh)
            hits.append(Hit('size', 'sprite', k, sp['x'], sp['y'], sp['z'], sp['picnum'], c.name(sp['sectnum']), r,
                            '%s %s %.0f x %.0f, limit %.0f x %.0f (%s; %.1fx)'
                            % (kind, names.get(sp['picnum'], ''), w, h, lw, lh,
                               'ROM median of this switch' if kind == 'switch' else
                               'ROM p90 of this tile' if sp['picnum'] in ROM_TILE_P90 else 'ROM p90 of its kind', r)))
    for i, wl in enumerate(c.walls):
        for pic in (wl['picnum'], wl['overpicnum'] if wl['cstat'] & (16 | 32) else None):
            if pic is None:
                continue
            kind = tile_kind(pic)
            if kind not in ('switch', 'sign'):
                continue
            (ax, ay), (bx, by) = c.ends(i)
            L = math.hypot(bx - ax, by - ay)
            tw, th = tile_size(pic)
            w, h = L * tw / (8.0 * max(1, wl['xrepeat'])), th * 128.0 / max(1, wl['yrepeat'])
            lw, lh = size_limit(pic, kind, on_wall=True)
            if w > lw or h > lh:
                r = max(w / lw, h / lh)
                hits.append(Hit('size', 'wall', i, (ax + bx) // 2, (ay + by) // 2, 0, pic, c.name(c.sect_of[i]), r,
                                '%s %s on a wall: one copy %.0f x %.0f, limit %.0f x %.0f (%.1fx)'
                                % (kind, names.get(pic, ''), w, h, lw, lh, r)))


def _check_two_sided(c, hits):
    for i, w in enumerate(c.walls):
        j = w['nextwall']
        if j < i:
            continue
        v = c.walls[j]
        a, b = c.ends(i)
        diffs = []
        if (w['cstat'] ^ v['cstat']) & 16:
            m_, o_ = (i, j) if w['cstat'] & 16 else (j, i)
            diffs.append((3, 'masked (tile %d) only from %s: from %s an opening'
                          % (c.walls[m_]['overpicnum'], c.name(c.sect_of[m_]), c.name(c.sect_of[o_]))))
        elif w['cstat'] & 16:
            if w['overpicnum'] != v['overpicnum']:
                diffs.append((3, 'masked tile %d from %s, %d from %s' % (w['overpicnum'], c.name(c.sect_of[i]),
                                                                         v['overpicnum'], c.name(c.sect_of[j]))))
            if (w['cstat'] ^ v['cstat']) & (128 | 512):
                diffs.append((1, 'translucency cstat %d / %d' % (w['cstat'] & 640, v['cstat'] & 640)))
        masked = (w['cstat'] | v['cstat']) & (16 | 32)
        block = None
        if (w['cstat'] ^ v['cstat']) & 1:
            block = 'blocking only from %s' % c.name(c.sect_of[i if w['cstat'] & 1 else j])
            if masked:                            # glass / grille that stops you from one side only
                diffs.append((2, block))
        if (w['cstat'] ^ v['cstat']) & 64 and masked:
            diffs.append((1, 'stops shots only from %s' % c.name(c.sect_of[i if w['cstat'] & 64 else j])))
        pos = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
        where = 'wall %d (%d,%d)-(%d,%d) / %d: ' % (i, a[0], a[1], b[0], b[1], j)
        if diffs:
            sc = sum(d[0] for d in diffs)
            hits.append(Hit('two_sided', 'wall', i, pos[0], pos[1], 0,
                            w['overpicnum'] if w['cstat'] & 16 else v['overpicnum'], c.name(c.sect_of[i]), sc,
                            where + '; '.join(d[1] for d in diffs)))
        elif block:                               # an open edge you may cross one way only (void edges, ledges)
            hits.append(Hit('one_way', 'wall', i, pos[0], pos[1], 0, w['picnum'], c.name(c.sect_of[i]), 0,
                            where + block))


def _face(c, si, wi, across):
    """What a viewer outside thin sector si sees through its wall wi at the wall's middle: ('door', pic) the
    closed sector's face (the outside wall's picture), ('mask', pic, trans) a masked wall, ('pic', pic) a solid
    wall, ('open', sector) an opening.  across: the thin sector's walls on the far side."""
    w = c.walls[wi]
    (ax, ay), (bx, by) = c.ends(wi)
    mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
    s = c.secs[si]
    if w['nextsector'] < 0:
        return None
    ow = c.walls[w['nextwall']]                  # the outside room's wall facing the thin sector
    if s.floor_z_at(mx, my) - s.ceil_z_at(mx, my) <= 0:
        if c.sectors[si]['lotag'] not in DOOR_LOTAGS:
            return None                          # closed for good: a wall, not a door
        return ('door', ow['picnum'])
    if ow['cstat'] & 16:
        return ('mask', ow['overpicnum'], ow['cstat'] & 640)
    if ow['cstat'] & 32:
        return ('pic', ow['overpicnum'])
    # through the near side: the far side's wall straight across
    for fj in across:
        (cx, cy), (dx, dy) = c.ends(fj)
        ex, ey = dx - cx, dy - cy
        L2 = ex * ex + ey * ey
        if not L2:
            continue
        t = ((mx - cx) * ex + (my - cy) * ey) / float(L2)
        if 0 <= t <= 1:
            f = c.walls[fj]
            if f['cstat'] & 16:
                return ('mask', f['overpicnum'], f['cstat'] & 640)
            if f['nextsector'] < 0:
                return ('pic', f['picnum'])
            if f['cstat'] & 32:
                return ('pic', f['overpicnum'])
            return ('open', f['nextsector'])
    return None


def _check_thin_faces(c, hits):
    names = tile_names()

    def tname(p):
        return '%d%s' % (p, (' ' + names[p]) if p in names else '')

    for si, sct in enumerate(c.sectors):
        ws = list(range(sct['wallptr'], sct['wallptr'] + sct['wallnum']))
        xs = [c.walls[i]['x'] for i in ws]
        ys = [c.walls[i]['y'] for i in ws]
        bw, bh = max(xs) - min(xs), max(ys) - min(ys)
        if min(bw, bh) > THIN or max(bw, bh) < 2 * min(bw, bh) or c.secs[si].holes or c.secs[si].auto_holes:
            continue
        if abs(abs(G.signed_area(c.secs[si].outer)) - bw * bh) > 0.05 * bw * bh:
            continue                              # not a rectangle
        horiz = bw >= bh                          # thin in y: the faces are its north and south sides
        lo_side, hi_side = [], []
        for i in ws:
            (ax, ay), (bx, by) = c.ends(i)
            if horiz and ay == by == min(ys) or not horiz and ax == bx == min(xs):
                lo_side.append(i)
            elif horiz and ay == by == max(ys) or not horiz and ax == bx == max(xs):
                hi_side.append(i)
        for near, far in ((lo_side, hi_side),):   # each pair once, from the low side
            for wi in near:
                if c.walls[wi]['nextsector'] < 0:
                    continue
                f1 = _face(c, si, wi, far)
                # the opposite face at the same place along the sector
                (ax, ay), (bx, by) = c.ends(wi)
                mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
                f2 = None
                for fj in far:
                    (cx, cy), (dx, dy) = c.ends(fj)
                    t = ((mx - cx) * (dx - cx) + (my - cy) * (dy - cy)) / float((dx - cx) ** 2 + (dy - cy) ** 2 or 1)
                    if 0 <= t <= 1:
                        if c.walls[fj]['nextsector'] >= 0:
                            f2 = _face(c, si, fj, near)
                        break
                if f1 is None or f2 is None:
                    continue
                k1, k2 = f1[0], f2[0]
                if f1[:2] == f2[:2] or (k1 == 'open' and k2 == 'open'):
                    continue
                # an open window seen against the far pane's glass is the same glass from both sides
                if {k1, k2} <= {'mask', 'open'} and 'open' in (k1, k2):
                    continue
                n1 = c.name(c.walls[wi]['nextsector'])
                fj_side = [fj for fj in far if c.walls[fj]['nextsector'] >= 0]
                n2 = c.name(c.walls[fj_side[0]]['nextsector']) if fj_side else '?'

                def desc(f):
                    if f[0] == 'door':
                        return 'the closed door\'s picture %s' % tname(f[1])
                    if f[0] == 'mask':
                        return 'masked %s%s' % (tname(f[1]), ' (translucent)' if f[2] else '')
                    if f[0] == 'pic':
                        return 'a solid %s' % tname(f[1])
                    return 'an opening into %s' % c.name(f[1])
                sc = 3 if 'mask' in (k1, k2) and ('door' in (k1, k2) or 'pic' in (k1, k2)) else 2
                secret = any(c.sectors[c.walls[k]['nextsector']]['lotag'] == 32767
                             for k in ws if c.walls[k]['nextsector'] >= 0)
                hits.append(Hit('thin_faces', 'sector', si, int(mx), int(my), sct['floorz'],
                                f1[1] if k1 != 'open' else f2[1], c.name(si), sc,
                                'from %s: %s; from %s: %s%s' % (n1, desc(f1), n2, desc(f2),
                                                                ' (a secret behind it)' if secret else '')))


def _check_back_faces(c, hits):
    """One-sided wall sprites (boards, shutters, signs) on a wall the far side sees through: from there the sprite
    is not drawn and the glass or the opening shows instead (a boarded-up door from one side, glass from the
    other)."""
    names = tile_names()
    for si, sp in enumerate(c.sprites):
        if sp['cstat'] & 48 != 16 or not sp['cstat'] & 64 or sp['cstat'] & 32768:
            continue
        x, y, ux, uy, fx, fy, hw, top, bot = wall_sprite_box(sp)
        best = None
        for i in c.seg_grid.near(x - hw - FRONT, y - hw - FRONT, x + hw + FRONT, y + hw + FRONT):
            w = c.walls[i]
            if w['nextsector'] < 0:
                continue
            a, b = c.ends(i)
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy)
            if not L or abs(dx * uy - dy * ux) / L > PARALLEL:
                continue
            behind = -((a[0] - x) * fx + (a[1] - y) * fy)      # how far behind the sprite (against its facing)
            if not -FRONT <= behind <= FRONT:                    # on it, or just in front (seen through it)
                continue
            ov = _overlap((a[0] - x) * ux + (a[1] - y) * uy, (b[0] - x) * ux + (b[1] - y) * uy, -hw, hw)
            if ov < max(OVERLAP, hw):                           # at least half its width on this wall
                continue
            if best is None or abs(behind) < abs(best[0]):
                best = (behind, i, ov)
        if best is None:
            continue
        behind, i, ov = best
        w = c.walls[i]
        j = w['nextwall']
        # the far side, where its back is seen from: the wall's side against the sprite's facing (Build: a wall's
        # own sector lies to its right, y pointing south)
        (ax, ay), (bx, by) = c.ends(i)
        into_i = -(by - ay) * -fx + (bx - ax) * -fy > 0
        near_s, far_s = (c.sect_of[j], c.sect_of[i]) if into_i else (c.sect_of[i], c.sect_of[j])
        sn, sf = c.secs[near_s], c.secs[far_s]
        oz0 = max(sn.ceil_z_at(x, y), sf.ceil_z_at(x, y))
        oz1 = min(sn.floor_z_at(x, y), sf.floor_z_at(x, y))
        dz = min(bot, oz1) - max(top, oz0)
        if dz < 1024 or sf.floor_z_at(x, y) - sf.ceil_z_at(x, y) < PLAYER_HEIGHT or sf.floor_z_at(x, y) < bot - 1024:
            continue                          # little of it in the opening, nobody stands behind it, or it only
                                              # pokes up over a raised block (a car, a barrier, a counter)
        v = c.walls[j]
        glass = [k for k in (i, j) if c.walls[k]['cstat'] & 16]
        what = 'masked %d' % c.walls[glass[0]]['overpicnum'] if glass else 'an opening'
        # a thin sector behind (a window): what its far face shows
        fs = c.sectors[far_s]
        for k in range(fs['wallptr'], fs['wallptr'] + fs['wallnum']):
            q = c.walls[k]
            if k != j and q['nextsector'] >= 0 and q['cstat'] & 16 and abs(
                    (q['x'] - x) * fx + (q['y'] - y) * fy) <= THIN + FRONT:
                (qa, qb) = c.ends(k)
                if abs((qb[0] - qa[0]) * uy - (qb[1] - qa[1]) * ux) <= PARALLEL * math.hypot(qb[0] - qa[0], qb[1] - qa[1]):
                    what += ', then masked %d (wall %d) into %s' % (q['overpicnum'], k, c.name(q['nextsector']))
                    break
        hits.append(Hit('back_face', 'sprite', si, x, y, sp['z'], sp['picnum'], c.name(sp['sectnum']),
                        ov * dz / 16.0 / 1000.0,
                        '%s, one-sided, %.0f units %s wall %d: from %s it vanishes and you see %s '
                        '(%.0f x %.0f of it over the opening)' % (
                            names.get(sp['picnum'], 'tile %d' % sp['picnum']), abs(behind),
                            'in front of' if behind >= 0 else 'behind (seen through)', i, c.name(far_s), what,
                            ov, dz / 16.0)))


def look_checks(m):
    """Every hit of every check on map m (built if needed), worst first within each check."""
    c = _Ctx(m)
    hits = []
    _check_wall_sprites(c, hits)
    _check_flat_sprites(c, hits)
    _check_wall_wall(c, hits)
    _check_sizes(c, hits)
    _check_two_sided(c, hits)
    _check_thin_faces(c, hits)
    _check_back_faces(c, hits)
    hits.sort(key=lambda h: (CHECKS.index(h.check), -h.score))
    return hits


SUMMARY = {
    'wall_gap': 'wall sprites closer than %d units to their wall (z-fight; ROM: cstat %d or 8 off)' % (WALL_GAP, S_ZPUSH),
    'wall_cut': 'wall sprites cutting through a wall, facing into it, or sticking out of their ceiling / floor',
    'flat_surface': 'flat sprites closer than %d z units to a floor or ceiling under them (z-fight)' % FLAT_GAP,
    'flat_flat': 'pairs of overlapping flat sprites closer than %d z units (z-fight)' % FLAT_GAP,
    'wall_wall': 'pairs of wall sprites on the same plane, overlapping (z-fight)',
    'size': 'wall sprites / walls bigger than DN64 draws that kind (ROM p90 x %.2f)' % MARGIN,
    'two_sided': 'two-sided walls whose sides differ (masked, picture, translucency; blocking on masked walls)',
    'thin_faces': 'door / window / panel sectors whose two faces show different things',
    'back_face': 'one-sided wall sprites on glass / an opening: from behind they vanish (boards one side, glass the other)',
    'one_way': 'unmasked two-sided walls blocking from one side only (void edges, ledges; usually on purpose)',
}


def summary(hits, worst=3):
    """One line per check with hits: how many and the worst few (for validate's warnings)."""
    out = []
    for ck in CHECKS:
        hs = [h for h in hits if h.check == ck]
        if hs and ck not in QUIET:
            eg = []
            for h in hs:                          # the worst few, each sprite / wall / sector once
                if len(eg) < worst and all(e.index != h.index for e in eg):
                    eg.append(h)
            out.append('looks: %d %s, e.g. %s' % (len(hs), SUMMARY[ck], '; '.join(
                '%s %d (%d, %d) tile %d in %s' % (h.what, h.index, h.x, h.y, h.picnum, h.sector) for h in eg)))
    return out


def report(m, hits=None, out=None):
    """Print (or write to the file object out) every hit, by check."""
    hits = look_checks(m) if hits is None else hits
    lines = []
    for ck in CHECKS:
        hs = [h for h in hits if h.check == ck]
        lines.append('== %s: %d (%s)' % (ck, len(hs), SUMMARY[ck]))
        lines.extend('  ' + h.line() for h in hs)
    text = '\n'.join(lines) + '\n'
    if out is None:
        print(text)
    else:
        out.write(text)
    return hits


# ------------------------------------------------------------------------------------------------ covered switches

COVER = 256         # xy units: a wall sprite this far in front of a switch (or on its plane) and over it hides it


def covered_switches(m):
    """Wall sprites drawn over a switch or button (a wall sprite with one of the game's switch tiles, the level's
    exit among them).  STARLIGHT MALL round 6b, play-test report 15 ("there is an EXIT sign where the end-the-game
    button is"): the EXIT plate, 8 units off the lift housing, hung over the top half of the nuke button, 1 off.

    A hit: another wall sprite (not invisible) whose span, clipped to the slab from WALL_GAP behind the switch's
    plane to COVER in front of it, overlaps the switch's width by OVERLAP or more and its height by 32 z or more.
    One-sided sprites with their back to the switch's front are left out (not drawn from there); sprites further
    behind are drawn under the switch.  validate() reports every hit as an error.
    Returns [(switch sprite, other sprite, depth in front, covered width, covered height in z, message)]."""
    b = m.build()
    sprites = b['sprites']
    boxes = {}
    for k, sp in enumerate(sprites):
        if sp['cstat'] & 48 != 16 or sp['cstat'] & 32768 or sp['picnum'] <= 10:
            continue
        boxes[k] = wall_sprite_box(sp)
    out = []
    for k, (x, y, ux, uy, fx, fy, hw, top, bot) in sorted(boxes.items()):
        if sprites[k]['picnum'] not in SWITCH_TILES:
            continue
        for j, (x2, y2, ux2, uy2, fx2, fy2, hw2, top2, bot2) in sorted(boxes.items()):
            if j == k:
                continue
            dz = min(bot, bot2) - max(top, top2)
            if dz < 32:
                continue
            if sprites[j]['cstat'] & 64 and fx * fx2 + fy * fy2 < 0:
                continue                          # one-sided, its back to whoever looks at the switch
            # the other sprite's two ends in the switch's frame: s along its plane, d in front of it
            (s0, d0), (s1, d1) = [((x2 + ux2 * e - x) * ux + (y2 + uy2 * e - y) * uy,
                                   (x2 + ux2 * e - x) * fx + (y2 + uy2 * e - y) * fy) for e in (-hw2, hw2)]
            if abs(d1 - d0) < 1e-6:
                if not -WALL_GAP <= d0 <= COVER:
                    continue
                t0, t1 = 0.0, 1.0
            else:
                ta, tb = (-WALL_GAP - d0) / (d1 - d0), (COVER - d0) / (d1 - d0)
                t0, t1 = max(0.0, min(ta, tb)), min(1.0, max(ta, tb))
                if t0 > t1:
                    continue
            ov = _overlap(-hw, hw, s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t1)
            if ov < OVERLAP:
                continue
            d = d0 + (d1 - d0) * (t0 + t1) / 2.0
            a, o = sprites[k], sprites[j]
            out.append((k, j, d, ov, dz, 'switch sprite %d (tile %d at (%d, %d, %d)) is covered by wall sprite %d (tile '
                        '%d at (%d, %d, %d), %.0f units in front): %.0f units of its width and %.0f of its height; '
                        'move one off the other' % (k, a['picnum'], a['x'], a['y'], a['z'], j, o['picnum'], o['x'],
                                                     o['y'], o['z'], d, ov, dz / 16.0)))
    return out
