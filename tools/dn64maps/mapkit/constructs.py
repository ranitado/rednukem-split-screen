"""Ready-made pieces: doors, lifts, stairs, windows, water, switches, exits, secrets, skies, wall sprites.

Every helper returns what it made (sectors / sprites), so you can tweak attributes afterwards.  They follow
the conventions of the DN64 ROM maps (surveyed from all 34 boards): see README.md.
"""
import math

from . import geometry as G
from . import tiles as T
from .builder import (W, Surface, S_WALL, S_ONESIDED, S_INVISIBLE, W_ALIGNBOTTOM, W_MASKED, W_BLOCK, W_HITSCAN,
                      W_TRANS, PARALLAX)

_channel = [1000]


def new_channel(m=None):
    """A fresh lotag/hitag channel number (for switch->door links, water pairs ...)."""
    _channel[0] += 1
    return _channel[0]


def _marker(m, x, y, picnum, z=None, **kw):
    kw.setdefault('xrepeat', 64)
    kw.setdefault('yrepeat', 64)
    return m.sprite(x, y, picnum, z=z, **kw)


def _in(sector):
    """Marker sprites go into the sector they belong to (also where layers overlap)."""
    return dict(sectnum=sector.index)


def _center(outline):
    p = G.interior_point([(int(round(a)), int(round(b))) for a, b in outline])
    return int(p[0]), int(p[1])


# ------------------------------------------------------------------------------------------------ doors

def door(m, outline, floor_z, tex=T.DOORTILE5, track=T.DOORTRACK, ceil_tex=None, floor_tex=None, speed=176,
         autoclose=128, sound=T.SND_DOOR, channel=None, **kw):
    """Ceiling door (sector lotag 20): a sector between two rooms whose ceiling is down on the floor.
    Opens (use key, or a switch on `channel`) up to the lowest neighbouring ceiling.
    tex: the door picture, put on the walls of the neighbouring rooms facing the door (moves with the door).
    track: the door sector's own one-sided walls (jambs), aligned to the floor.  autoclose: delay before it
    closes again (SE 10 hitag), None = stays open.  speed: GPSPEED lotag (ROM default 176)."""
    s = m.sector(outline, Surface(floor_z, picnum=floor_tex), Surface(floor_z, picnum=ceil_tex if ceil_tex is not None else tex),
                 wall=W(track, cstat=W_ALIGNBOTTOM), facing=W(tex, cstat=0), lotag=20, **kw)
    cx, cy = _center(outline)
    _marker(m, cx, cy, T.GPSPEED, lotag=speed, **_in(s))
    if autoclose:
        _marker(m, cx, cy, T.SECTOREFFECTOR, lotag=10, hitag=autoclose, **_in(s))
    if sound:
        _marker(m, cx, cy, T.MUSICANDSFX, lotag=sound, **_in(s))
    if channel is not None:
        _marker(m, cx, cy, T.ACTIVATOR, lotag=channel, **_in(s))
    return s


# ------------------------------------------------------------------------------------------------ lifts

def lift(m, outline, low_z, high_z, ceil_z, tex=T.FLOOR_GRATE, start_high=False, speed=None, sound=T.SND_LIFT,
         side=None, channel=None, **kw):
    """Platform lift (sector lotag 17): its floor goes between the floors of its neighbours (use key inside or
    next to it, or a switch on `channel`).  It must touch a room whose floor is low_z and one whose floor is
    high_z.  side: wall style of its own walls (shaft)."""
    s = m.sector(outline, Surface(high_z if start_high else low_z, picnum=tex), ceil_z, lotag=17, wall=side, **kw)
    cx, cy = _center(outline)
    if speed:
        _marker(m, cx, cy, T.GPSPEED, lotag=speed, **_in(s))
    if sound:
        _marker(m, cx, cy, T.MUSICANDSFX, lotag=sound, hitag=T.SND_LIFT_STOP, **_in(s))
    if channel is not None:
        _marker(m, cx, cy, T.ACTIVATOR, lotag=channel, **_in(s))
    return s


def elevator(m, outline, floor_z, ceil_z, tex=T.FLOOR_GRATE, speed=None, sound=T.SND_LIFT, channel=None, **kw):
    """Elevator cabin (sector lotag 18): floor and ceiling move together to the next neighbouring floor."""
    s = m.sector(outline, Surface(floor_z, picnum=tex), ceil_z, lotag=18, **kw)
    cx, cy = _center(outline)
    if speed:
        _marker(m, cx, cy, T.GPSPEED, lotag=speed, **_in(s))
    if sound:
        _marker(m, cx, cy, T.MUSICANDSFX, lotag=sound, hitag=T.SND_LIFT_STOP, **_in(s))
    if channel is not None:
        _marker(m, cx, cy, T.ACTIVATOR, lotag=channel, **_in(s))
    return s


# ------------------------------------------------------------------------------------------------ stairs

def stairs(m, p0, p1, width, z0, z1, steps, ceil, floor_tex=None, riser=None, ceil_tex=None, wall=None,
           first_step=True, **kw):
    """A straight flight of `steps` step sectors from the line through p0 to the line through p1 (p0/p1 are
    the middles of the bottom and top edges, width across).  Floors go from z0 (just after p0) to z1 (the
    last step, ending at p1).  ceil: one z for every step, or (c0, c1) to slope with the stairs.
    riser: wall style of the step fronts (the walls the player sees going up).
    Max step height a player walks up: 5120 (20<<8) z units; ROM stairs use 1024-2048."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy * width / 2.0, ux * width / 2.0
    out = []
    for i in range(steps):
        t0, t1 = i / float(steps), (i + 1) / float(steps)
        a = (x0 + dx * t0, y0 + dy * t0)
        b = (x0 + dx * t1, y0 + dy * t1)
        poly = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
        z = z0 + (z1 - z0) * i // max(1, steps - 1) if steps > 1 else z1
        if isinstance(ceil, (tuple, list)):
            c = int(ceil[0] + (ceil[1] - ceil[0]) * i / float(max(1, steps - 1)))
        else:
            c = ceil
        s = m.sector(poly, Surface(z, picnum=floor_tex), Surface(c, picnum=ceil_tex), wall=wall, **kw)
        out.append(s)
    if riser is not None:
        for i in range(1, steps):
            m.style_between(out[i - 1], out[i], riser)
    return out


def ramp(m, outline, edge, z_low, z_high, ceil, floor_tex=None, ceil_tex=None, ceil_slope=None, **kw):
    """Sloped sector.  The floor is at z_low along outline edge `edge` and z_high at the farthest point.
    ceil: z (flat) or a Surface.  ceil_slope=(z_at_edge, z_far) slopes the ceiling the same way."""
    pts = [(int(round(x)), int(round(y))) for x, y in outline]
    a, b = pts[edge % len(pts)], pts[(edge + 1) % len(pts)]
    far = max(pts, key=lambda p: abs(G.cross(a, b, p)))
    fl = Surface(z_low, picnum=floor_tex).slope_to(far, z_high)
    if ceil_slope is not None:
        cl = Surface(ceil_slope[0], picnum=ceil_tex).slope_to(far, ceil_slope[1])
    elif isinstance(ceil, Surface):
        cl = ceil
    else:
        cl = Surface(ceil, picnum=ceil_tex)
    return m.sector(outline, fl, cl, first_wall=edge, **kw)


# ------------------------------------------------------------------------------------------------ windows

GLASS_STYLE = W(overpicnum=T.GLASS, cstat_add=W_MASKED | W_BLOCK | W_HITSCAN | W_TRANS)


def window(m, outline, sill_z, top_z, glass=True, sill_tex=None, top_tex=None, **kw):
    """A window: a thin sector between two rooms with a raised floor (sill_z) and lowered ceiling (top_z).
    glass=True puts breakable glass (GLASS, masked + translucent + blocking) on the pane between the window
    and its first neighbouring room (both sides of that wall); 'both' on both panes; False = open hole
    (players can't pass if the sill is high enough)."""
    s = m.sector(outline, Surface(sill_z, picnum=sill_tex), Surface(top_z, picnum=top_tex), **kw)
    if glass:
        m.rules.append(('pane', s, glass, GLASS_STYLE))
    return s


def masked(m, a, b, picnum, block=True, translucent=False, hitscan=False):
    """Masked (see-through, alpha) wall picnum on the shared walls between sectors a and b, both sides:
    fences, railings, grilles.  block: players can't pass; hitscan: stops bullets."""
    st = W(overpicnum=picnum, cstat_add=W_MASKED | (W_BLOCK if block else 0) | (W_TRANS if translucent else 0)
           | (W_HITSCAN if hitscan else 0))
    m.style_between(a, b, st)
    m.style_between(b, a, st)
    return st


# ------------------------------------------------------------------------------------------------ water

def shallow_water(m, outline, floor_z, ceil_z, tex=T.WATERTILE2, **kw):
    """Wading water (sector lotag 1, no diving): the player walks lower, footsteps splash."""
    return m.sector(outline, Surface(floor_z, picnum=tex), ceil_z, lotag=1, **kw)


def deep_water(m, outline, surface_z, ceil_z, bottom_z, under_offset, tex=T.WATERTILE2, under_floor=None,
               under_wall=None, channel=None, **kw):
    """Diveable water.  Two sectors of the same shape: the surface (sector lotag 1, floor = water at surface_z)
    and the underwater copy moved by under_offset=(dx, dy) to an empty place of the map (sector lotag 2,
    ceiling = water at surface_z, floor bottom_z, blue tint).  Linked by two SE 7 sprites on `channel`:
    crouch on the surface to dive, swim up to the ceiling to come out.  Returns (surface, under)."""
    ch = channel if channel is not None else new_channel()
    top = m.sector(outline, Surface(surface_z, picnum=tex), ceil_z, lotag=1, **kw)
    ox, oy = under_offset
    moved = [(x + ox, y + oy) for x, y in outline]
    under = m.sector(moved, Surface(bottom_z, picnum=under_floor), Surface(surface_z, picnum=tex), lotag=2,
                     wall=under_wall, name=(kw.get('name') or 'water') + '_under', layer=kw.get('layer', 0))
    cx, cy = _center(outline)
    _marker(m, cx, cy, T.SECTOREFFECTOR, z=surface_z, lotag=7, hitag=ch, **_in(top))
    _marker(m, cx + ox, cy + oy, T.SECTOREFFECTOR, z=bottom_z, lotag=7, hitag=ch, **_in(under))
    return top, under


def walk_link(m, outline, offset, floor_z, ceil_z, dest_floor_z=None, dest_ceil_z=None, channel=None,
              dest_layer=None, **kw):
    """A walk-through link to a floor somewhere else in the plan (silent SE 7 pair, no flash, no sound).
    Two strip sectors of the same shape: `outline` here, and a copy moved by offset=(dx, dy) there (its floor
    dest_floor_z, default floor_z).  Stepping onto one strip puts you on the same spot of the other one,
    same direction, same height above the floor, and you walk on (map kit rule, see README "Several
    floors"); you have to step off the strip before it can take you back.  Put the strips where the view
    beyond them looks the same on both sides (round a corner, inside a doorway).  Enemies follow when no
    player stands on either strip; shots fly through.  layer= / dest_layer= where layers overlap.
    Returns (here, there)."""
    ch = channel if channel is not None else new_channel()
    df = floor_z if dest_floor_z is None else dest_floor_z
    dc = ceil_z if dest_ceil_z is None else dest_ceil_z
    a = m.sector(outline, floor_z, ceil_z, **kw)
    ox, oy = offset
    kw2 = dict(kw)
    kw2['name'] = (kw.get('name') or 'link') + '_there'
    if dest_layer is not None:
        kw2['layer'] = dest_layer
    b = m.sector([(x + ox, y + oy) for x, y in outline], df, dc, **kw2)
    cx, cy = _center(outline)
    _marker(m, cx, cy, T.SECTOREFFECTOR, lotag=7, hitag=ch, pal=1, **_in(a))
    _marker(m, cx + ox, cy + oy, T.SECTOREFFECTOR, lotag=7, hitag=ch, pal=1, **_in(b))
    return a, b


# ------------------------------------------------------------------------------------------------ wall sprites

def wall_sprite(m, a, b, picnum, z, t=0.5, off=1, xrepeat=32, yrepeat=32, cstat=S_WALL | S_ONESIDED, **kw):
    """A flat sprite on the wall a->b (points of a sector outline, given in the sector's walking order is not
    needed: the sprite is put on the side of the wall where the sector containing it lies).  t: 0..1 along
    the wall, off: distance from the wall, z: height of the sprite's bottom (z units).  layer=n where
    layers overlap."""
    ax, ay = a
    bx, by = b
    px, py = ax + (bx - ax) * t, ay + (by - ay) * t
    nx, ny = G.inward_normal(a, b)
    # pick the side that is inside a sector
    for sgn in (1, -1):
        qx, qy = px + nx * off * sgn * 4, py + ny * off * sgn * 4
        if m.find_sector(qx, qy, z, kw.get('layer')) >= 0:
            break
    ang = G.build_angle(nx * sgn, ny * sgn)
    return m.sprite(px + nx * off * sgn, py + ny * off * sgn, picnum, z=z, ang=ang, cstat=cstat, xrepeat=xrepeat,
                    yrepeat=yrepeat, **kw)


def switch(m, a, b, channel, z, picnum=T.DIPSWITCH, t=0.5, **kw):
    """Wall switch (DN64 style: a wall-aligned sprite) operating every ACTIVATOR on `channel`
    (door(..., channel=c), lift(..., channel=c))."""
    return wall_sprite(m, a, b, picnum, z, t=t, lotag=channel, **kw)


def exit_button(m, a, b, z, t=0.5, secret_level=None, **kw):
    """The level exit (NUKEBUTTON) on wall a->b.  secret_level: a level number to go to instead (pal 14)."""
    if secret_level is not None:
        return wall_sprite(m, a, b, T.NUKEBUTTON, z, t=t, xrepeat=16, yrepeat=16, lotag=secret_level, pal=14, **kw)
    return wall_sprite(m, a, b, T.NUKEBUTTON, z, t=t, xrepeat=16, yrepeat=16, lotag=-1, **kw)


# ------------------------------------------------------------------------------------------------ bridges

def bridge(m, p0, p1, width, z, picnum=T.METAL_PLATE, tile_units=512, hitscan=True, shade=0, **kw):
    """A walkable bridge, gallery or catwalk of flat sprites from p0 to p1 (middles of its two ends), `width`
    across, its top at height z, over open space (the sector below keeps its own floor: players and enemies
    stand on the sprites, and can fall off the sides).  Floor-aligned, blocking, two-sided (seen from above
    and below); hitscan=True stops bullets.  One sprite per tile_units x tile_units square of the picture
    (64x64 tiles; tile_units 512 = 8 units per texel).  layer=n where layers overlap.  Returns the sprites."""
    from .builder import S_FLOOR, S_BLOCK, S_HITSCAN
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    n_along = max(1, int(math.ceil(L / float(tile_units))))
    n_across = max(1, int(math.ceil(width / float(tile_units))))
    step_a, step_c = L / n_along, width / float(n_across)
    ang = int(round(math.atan2(uy, ux) * 1024 / math.pi)) & 2047
    cstat = S_FLOOR | S_BLOCK | (S_HITSCAN if hitscan else 0)
    # floor sprite size: picture width x xrepeat / 4 units (64-texel tiles: xrepeat = units / 16)
    xr = max(1, min(255, int(round(step_c * 4 / 64.0))))
    yr = max(1, min(255, int(round(step_a * 4 / 64.0))))
    out = []
    for i in range(n_along):
        for j in range(n_across):
            ta = (i + 0.5) * step_a
            tc = (j + 0.5) * step_c - width / 2.0
            x = x0 + ux * ta - uy * tc
            y = y0 + uy * ta + ux * tc
            out.append(m.sprite(x, y, picnum, z=z, cstat=cstat, ang=ang, xrepeat=xr, yrepeat=yr, shade=shade,
                                clipdist=0, **kw))
    return out


# ------------------------------------------------------------------------------------------------ misc

def secret(sector):
    """Mark a sector as a secret place (sector lotag 32767, counted on the level end screen)."""
    sector.lotag = 32767
    return sector


def sky(sector, picnum=T.SKY):
    """Open sky above this sector (parallax ceiling).  DN64 draws its gradient sky (Map.sky_colors)."""
    sector.ceil.stat |= PARALLAX
    sector.ceil.picnum = picnum
    return sector


def enemy(m, x, y, picnum, ang=0, **kw):
    kw.setdefault('xrepeat', T.ENEMY_SIZE)
    kw.setdefault('yrepeat', T.ENEMY_SIZE)
    return m.sprite(x, y, picnum, ang=ang, **kw)


def item(m, x, y, picnum, **kw):
    size = 16 if picnum == T.AMMO else T.ITEM_SIZE
    kw.setdefault('xrepeat', size)
    kw.setdefault('yrepeat', size)
    return m.sprite(x, y, picnum, **kw)
