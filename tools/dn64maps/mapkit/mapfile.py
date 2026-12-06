"""Build map v7 / v8 files: raw records, writer and reader.

The records are plain dicts with the field names of Build's sectortype/walltype/spritetype (v7 layout,
the one mapster32 and the DN64 .map loader read).  v8 has the same records and only raises the limits; the
game reads it because it is built with MAXSECTORS == MAXSECTORSV8 (engine.cpp engineLoadBoard).
"""
import struct

MAPVERSION = 7
MAXSECTORS = 1024
MAXWALLS = 8192
MAXSPRITES = 4096
LIMITS = {7: (1024, 8192, 4096), 8: (4096, 16384, 16384)}     # sectors, walls, sprites

SECTOR = struct.Struct('<hhiihhhhbBBBhhbBBBBBhhh')
SECTOR_FIELDS = ('wallptr', 'wallnum', 'ceilingz', 'floorz', 'ceilingstat', 'floorstat',
                 'ceilingpicnum', 'ceilingheinum', 'ceilingshade', 'ceilingpal', 'ceilingxpanning', 'ceilingypanning',
                 'floorpicnum', 'floorheinum', 'floorshade', 'floorpal', 'floorxpanning', 'floorypanning',
                 'visibility', 'filler', 'lotag', 'hitag', 'extra')
WALL = struct.Struct('<iihhhhhhbBBBBBhhh')
WALL_FIELDS = ('x', 'y', 'point2', 'nextwall', 'nextsector', 'cstat', 'picnum', 'overpicnum',
               'shade', 'pal', 'xrepeat', 'yrepeat', 'xpanning', 'ypanning', 'lotag', 'hitag', 'extra')
SPRITE = struct.Struct('<iiihhbBBBBBbbhhhhhhhhhh')
SPRITE_FIELDS = ('x', 'y', 'z', 'cstat', 'picnum', 'shade', 'pal', 'clipdist', 'filler',
                 'xrepeat', 'yrepeat', 'xoffset', 'yoffset', 'sectnum', 'statnum', 'ang', 'owner',
                 'xvel', 'yvel', 'zvel', 'lotag', 'hitag', 'extra')
assert SECTOR.size == 40 and WALL.size == 32 and SPRITE.size == 44

# signed 16-bit fields that people like to write as unsigned (65535, 32768 ...)
_S16 = {'lotag', 'hitag', 'extra', 'cstat', 'picnum', 'overpicnum', 'ceilingstat', 'floorstat', 'ceilingheinum',
        'floorheinum', 'ceilingpicnum', 'floorpicnum', 'xvel', 'yvel', 'zvel', 'owner', 'ang', 'sectnum',
        'statnum', 'nextwall', 'nextsector', 'point2', 'wallptr', 'wallnum'}


def _pack(st, fields, rec):
    vals = []
    for f in fields:
        v = int(rec.get(f, 0))
        if f in _S16 and v > 32767:
            v -= 65536
        vals.append(v)
    return st.pack(*vals)


def write_map(path, sectors, walls, sprites, start, start_ang, start_sect, version=MAPVERSION):
    """start = (x, y, z).  version 7 or 8 (same records, bigger limits)."""
    ms, mw, mp = LIMITS[version]
    if len(sectors) > ms or len(walls) > mw or len(sprites) > mp:
        raise ValueError('map too big for v%d: %d sectors (max %d), %d walls (max %d), %d sprites (max %d)'
                         % (version, len(sectors), ms, len(walls), mw, len(sprites), mp))
    out = [struct.pack('<iiiihhH', version, int(start[0]), int(start[1]), int(start[2]),
                       int(start_ang) & 2047, int(start_sect), len(sectors))]
    out += [_pack(SECTOR, SECTOR_FIELDS, s) for s in sectors]
    out.append(struct.pack('<H', len(walls)))
    out += [_pack(WALL, WALL_FIELDS, w) for w in walls]
    out.append(struct.pack('<H', len(sprites)))
    out += [_pack(SPRITE, SPRITE_FIELDS, s) for s in sprites]
    data = b''.join(out)
    with open(path, 'wb') as f:
        f.write(data)
    return data


def read_map(path):
    """Returns dict(version, start=(x,y,z), ang, sectnum, sectors, walls, sprites). v7 and v8."""
    b = open(path, 'rb').read()
    version, x, y, z, ang, sect, nsec = struct.unpack_from('<iiiihhH', b, 0)
    if version not in LIMITS:
        raise ValueError('%s: map version %d, only v7 and v8 are read' % (path, version))
    p = 22
    sectors = []
    for i in range(nsec):
        sectors.append(dict(zip(SECTOR_FIELDS, SECTOR.unpack_from(b, p))))
        p += SECTOR.size
    nwal, = struct.unpack_from('<H', b, p)
    p += 2
    walls = []
    for i in range(nwal):
        walls.append(dict(zip(WALL_FIELDS, WALL.unpack_from(b, p))))
        p += WALL.size
    nspr, = struct.unpack_from('<H', b, p)
    p += 2
    sprites = []
    for i in range(nspr):
        sprites.append(dict(zip(SPRITE_FIELDS, SPRITE.unpack_from(b, p))))
        p += SPRITE.size
    return dict(version=version, start=(x, y, z), ang=ang, sectnum=sect, sectors=sectors, walls=walls,
                sprites=sprites)
