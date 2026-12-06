"""New-episode looks of the DN64 renderer, which a map has to ask for (map info sprites lotag 4-6, read by
reality_usermap.cpp; drawn by reality_render.cpp in the new episode's levels only, so ROM levels never
change). See README "Sky picture, colour fog, 3D props, sloped sprites".

    sky_picture(m, 21010)                              # a 360-degree true-colour picture that turns with the view
    fog(m, (96, 104, 120), end=20000, start=2048)      # fade toward a colour instead of black
    render_features(m, voxels=True, sloped_sprites=True)
    sloped_sprite(m, x, y, z, picnum, slope=4096, ang=512)     # 45 degrees, rising toward angle 512
    ramp_sprite(m, (x0, y0, z0), (x1, y1, z1), width, picnum)  # a sloped sprite from one edge to another
"""
import math

from .builder import BuildError
from .tileinfo import tile_size

S_SLOPE = 48     # sprite cstat: sloped (floor-aligned 32 + wall-aligned 16)


def _info(m, lotag, **kw):
    m.map_info[:] = [i for i in m.map_info if i['lotag'] != lotag]
    kw['lotag'] = lotag
    m.map_info.append(kw)


def sky_picture(m, tile, ang=0, repeat=1, top=90, bottom=-90):
    """The map's sky is this picture (a tile with a true-colour texture, e.g. textures/<tile>_sky.png)
    instead of the N64 two-colour gradient, on a sphere round the eye: it turns with the view.
    ang: the Build angle the picture's left edge faces; repeat: times it goes round the horizon;
    top/bottom: degrees above the horizon of its top and bottom edges (90/-90: an equirectangular
    picture, width = 2 x height; e.g. 45/-10 for a strip of skyline, clamped above and below).
    Sides of the picture: powers of two."""
    if not (-90 <= bottom < top <= 90):
        raise BuildError('sky_picture: need -90 <= bottom < top <= 90 (got %r, %r)' % (bottom, top))
    if not (1 <= repeat <= 16):
        raise BuildError('sky_picture: repeat 1-16')
    if top == 90 and bottom == -90:
        top = bottom = 0    # the game's default
    _info(m, 4, hitag=int(tile), ang=int(ang) & 2047, xvel=int(repeat), yvel=int(top), zvel=int(bottom))


def fog(m, color, end, start=0):
    """Colour fog: surfaces, sprites and 3D props fade toward color (r, g, b 0-255) from distance start
    (Build units, from the eye, in 3D) to distance end, where they are that colour; replaces the fade to
    black. Shade -1 or less (lit signs, lamps) stays full bright and unfogged. The sky is not fogged:
    choose a fog colour close to the sky's horizon."""
    if not (0 <= start < end <= 32767 * 16):
        raise BuildError('fog: need 0 <= start < end <= 524272 (got %r, %r)' % (start, end))
    r, g, b = (max(0, min(255, int(c))) for c in color)
    _info(m, 5, xvel=r, yvel=g, zvel=b, extra=int(start) // 16, hitag=int(end) // 16)


def render_features(m, voxels=True, sloped_sprites=True):
    """voxels: sprites whose tile has a voxel model (pack.py: <group>/voxels/<tile>_<name>.kvx) are drawn
    as that model; sloped_sprites: sprites with cstat 48 (sloped_sprite, ramp_sprite) are drawn."""
    _info(m, 6, xvel=(1 if voxels else 0) | (2 if sloped_sprites else 0))


def heinum(degrees):
    """Slope (heinum, 4096 = 45 degrees) of a surface rising at this angle."""
    return int(round(math.tan(math.radians(degrees)) * 4096))


def sloped_sprite(m, x, y, z, picnum, slope, ang=0, cstat=0, **kw):
    """A sloped sprite (needs render_features(sloped_sprites=True)): a floor sprite tilted by slope (heinum,
    4096 = 45 degrees; > 0 rises toward ang). z = its height at (x, y), its middle. Its picture is laid
    on the slope: the tile's width across ang, its height along ang, each texel xrepeat/4 (yrepeat/4)
    Build units measured flat (seen from above). The heinum is kept in xoffset/yoffset (Build's way).
    cstat: S_BLOCK (players stand on it), S_ONESIDED (seen from above only), S_TRANS..."""
    h = int(slope) & 0xFFFF
    lo, hi = h & 255, (h >> 8) & 255
    kw['xoffset'] = lo - 256 if lo > 127 else lo
    kw['yoffset'] = hi - 256 if hi > 127 else hi
    return m.sprite(x, y, picnum, z=int(z), ang=int(ang) & 2047, cstat=(int(cstat) & ~S_SLOPE) | S_SLOPE, **kw)


def ramp_sprite(m, p0, p1, width, picnum, cstat=0, **kw):
    """A sloped sprite from the edge through p0 = (x0, y0, z0) to the edge through p1 = (x1, y1, z1)
    (z grows downwards), width wide: a slanted glass pane, a fallen panel, a plank ramp. Repeats come
    from the tile size (texture stretched to fit)."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 16:
        raise BuildError('ramp_sprite: the two edges are too close (seen from above)')
    ang = int(round(math.atan2(dy, dx) * 1024 / math.pi)) & 2047
    h = int(round((z0 - z1) * 256.0 / length))      # z falls (the sprite rises) toward p1 when z1 < z0
    if abs(h) > 32767:
        raise BuildError('ramp_sprite: too steep (heinum %d)' % h)
    tw, th = tile_size(picnum)
    kw.setdefault('xrepeat', max(1, min(255, int(round(width * 4.0 / tw)))))
    kw.setdefault('yrepeat', max(1, min(255, int(round(length * 4.0 / th)))))
    return sloped_sprite(m, (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0, picnum, h, ang=ang, cstat=cstat, **kw)
