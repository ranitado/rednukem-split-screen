"""Duke prop recipes: solid props built from sectors (overhaul brief 3), from the newepisode-shared
recipes_proto.py prototype, fixed:

  - every prop sector takes its container's ceiling (indoors: the same ceiling; outdoors: a PARALLAX sky at the
    container's sky height), never a solid tile-89 ceiling at sky height (the prototype's defect);
  - heights are relative to the container's floor (the prototype assumed floor 0) and sectors go in the
    container's layer;
  - rubble uses an existing tile (437), the arcade upright is 352 wide, the gondola 512 deep by default;
  - the sedan follows the DN64 Hollywood car (5 sectors, 2240 x 1024, hood and trunk 8192 tall, roof 12288,
    sloped glass 4166), with the cabin set 64 in from the sides.

Every recipe is recipe(m, cont, x0, y0, ...) -> list of the sectors it made; cont is the sector the prop stands
in (its walls toward the prop get the prop's side textures).  +x is the prop's front unless said otherwise.
Face textures hang from the block's top (a lower wall is anchored at the step's top; bottom-aligned, cstat 4,
it would be pegged to the container's ceiling, which outdoors is the sky: reality_render.cpp ~1993).
Tile numbers are ROM tiles (numbers only); several tops are placeholders for the art rounds.
NOT all of these have been seen in the game yet: overhaul/recipes_check.py validates 20 copies of each."""
import math

from . import geometry as G
from . import tiles as T
from .builder import PARALLAX, RELATIVE, SMOOSH, XFLIP, YFLIP, S_BLOCK, S_FLOOR, S_ONESIDED, S_TRANS, S_WALL, S_YFLIP, \
    Surface, W, W_ALIGNBOTTOM, W_BLOCK, W_MASKED, W_XFLIP, W_YFLIP
from .constructs import ramp

CAR_GLASS = 4166        # cracked glass (the DN64 car's windscreens)
CAR_TOP = 3951          # painted metal top
CAR_SIDE = 3943         # body side
CAR_FRONT = (3944, 3945)  # grille halves (left, right seen from the front)
CAR_TAIL = (3946, 3947)   # tail halves (left, right seen from behind)
CAR_CRUMPLED = 3948
CAR_WHEEL = 3952


# ---------------------------------------------------------------- helpers
def prop_ceil(cont, sky=None):
    """The ceiling a prop sector gets in container cont: the container's own (flat) ceiling indoors; outdoors
    (parallax container) a parallax sky at the container's sky height, or at `sky` if given (a prop taller
    than the container's sky needs its own, higher one)."""
    c = cont.ceil
    if c.stat & PARALLAX or c.picnum == T.SKY or sky is not None:
        return Surface(c.z if sky is None else sky, picnum=T.SKY, stat=PARALLAX)
    return Surface(c.z, picnum=c.picnum, shade=c.shade, pal=c.pal, stat=c.stat & ~2)


def blk(m, cont, outline, top, pic, shade=None, sky=None, **kw):
    """A solid block: floor `top` z units ABOVE the container's floor (top > 0)."""
    z = cont.floor.z - top
    sh = cont.floor.shade if shade is None else shade
    kw.setdefault('layer', cont.layer)
    return m.sector(outline, Surface(z, picnum=pic, shade=sh), prop_ceil(cont, sky), **kw)


def sloped(m, cont, outline, edge, top_edge, top_far, pic, relative=True, shade=None, sky=None, **kw):
    """A block with a sloped top: top_edge above the container's floor along outline edge `edge` (the hinge,
    the sector's first wall), top_far at the farthest point."""
    z0 = cont.floor.z
    kw.setdefault('layer', cont.layer)
    s = ramp(m, outline, edge, z0 - top_edge, z0 - top_far, prop_ceil(cont, sky), floor_tex=pic, **kw)
    if relative:
        s.floor.stat |= RELATIVE
    s.floor.shade = cont.floor.shade if shade is None else shade
    return s


# ---------------------------------------------------------------- vehicles
def sedan(m, cont, x0, y0, L=2240, Wd=1024, belt=8192, roof=12288, ang=0, shade=0, wheels=True, roof_drop=0,
          crushed=0, glass=CAR_GLASS, top=CAR_TOP, side=CAR_SIDE, front=CAR_FRONT, tail=CAR_TAIL):
    """A parked car after the DN64 Hollywood car: body block (beltline = hood and trunk top, 8192), cabin of
    rear window | roof | windscreen set 64 in from the sides, roof 12288 (just above eye height).  The body's
    sides, nose and tail are the container's walls; wheels are one-sided wall sprites.  ang: 0 = nose east
    (+x), 1024 = nose west (the footprint stays x0..x0+L, y0..y0+Wd).  roof_drop caves the roof in (V),
    crushed lowers the nose."""
    x1, y1 = x0 + L, y0 + Wd
    ym = (y0 + y1) // 2
    ins = 64
    yA, yB = y0 + ins, y1 - ins
    flip = ang == 1024
    # stations along the car from the tail: trunk 448 | rear window 384 | roof 640 | windscreen 384 | hood 384
    st = [0, 448, 832, 1472, 1856, L]
    if flip:
        X = lambda d: x1 - d        # noqa: E731
    else:
        X = lambda d: x0 + d        # noqa: E731
    def rx(a, b):
        xa, xb = sorted((X(a), X(b)))
        return xa, xb
    zt = cont.floor.z
    body_pts = [(x0, y0), (x1, y0), (x1, ym), (x1, y1), (x0, y1), (x0, ym)]
    # first wall = a tail-end wall: the hinge if the nose is crushed (sloped down toward the nose)
    body = blk(m, cont, body_pts, belt, top, shade=shade + 2, name='car_body', first_wall=5 if not flip else 1)
    out = [body]
    xa, xb = rx(st[1], st[2])
    rear = sloped(m, cont, G.rect(xa, yA, xb, yB), 1 if not flip else 3,      # hinge on the roof side
                  roof - roof_drop // 2, belt + 256, glass, shade=shade + 6)
    xa, xb = rx(st[2], st[3])
    if roof_drop:
        xm = (xa + xb) // 2
        ra = sloped(m, cont, G.rect(xa, yA, xm, yB), 3, roof - roof_drop // 2, roof - roof_drop, top, shade=shade + 10)
        rb = sloped(m, cont, G.rect(xm, yA, xb, yB), 1, roof - roof_drop // 2, roof - roof_drop, top, shade=shade + 10)
        roofs = [ra, rb]
    else:
        roofs = [blk(m, cont, G.rect(xa, yA, xb, yB), roof, top, shade=shade + 10, name='car_roof')]
    xa, xb = rx(st[3], st[4])
    ws = sloped(m, cont, G.rect(xa, yA, xb, yB), (3 if not flip else 1), roof - roof_drop // 2, belt, glass,
                shade=shade + 4)
    out += [rear] + roofs + [ws]
    if crushed:
        nx = x1 if not flip else x0
        body.floor.slope_to((nx, y0), zt - belt + crushed)
    # cabin sides and the window frames: the body's walls toward the cabin
    frame = W(glass, units=(512, 256), shade=shade + 16)          # side windows: dark glass
    for c in out[1:]:
        m.style_between(body, c, frame)
    # body walls (the container's walls round the car): lower walls whose texture hangs from the car's top
    # (not bottom-aligned: a bottom-aligned lower wall is pegged to the container's sky and slides), and each
    # face starts its own texture (restart: no running panning carried over from the walls before it)
    sd = W(side, units=(512, belt // 16), shade=shade + 4, restart=True)
    cont.set_wall((x0, y0), (x1, y0), sd)
    cont.set_wall((x0, y1), (x1, y1), sd.merged(W(shade=shade + 8)))
    def end(xe, pics, sh):
        cont.set_wall((xe, y0), (xe, ym), W(pics[0], units=(512, belt // 16), shade=sh, restart=True))
        cont.set_wall((xe, ym), (xe, y1), W(pics[1], units=(512, belt // 16), shade=sh, restart=True))
    nose_x, tail_x = (x1, x0) if not flip else (x0, x1)
    # seen from the front (looking at the nose) the left half is the y1 side for a nose pointing east
    end(nose_x, (front[1], front[0]) if not flip else (front[0], front[1]), shade + 4)
    end(tail_x, (tail[0], tail[1]) if not flip else (tail[1], tail[0]), shade + 4)
    if wheels:
        for d in (416, L - 448):
            xw = X(d)
            for yy, a in ((y0 - 1, 1536), (y1 + 1, 512)):
                m.sprite(xw, yy, CAR_WHEEL, z=zt, ang=a, cstat=S_WALL | S_ONESIDED, xrepeat=25, yrepeat=29,
                         shade=shade + 6, layer=cont.layer)
    return out


def sedan_wreck(m, cont, x0, y0, **kw):
    """A wrecked sedan: roof caved in, nose crushed, crumpled panels, one side's wheels gone."""
    kw.setdefault('roof_drop', 2048)
    kw.setdefault('crushed', 2048)
    kw.setdefault('shade', 4)
    kw.setdefault('side', CAR_CRUMPLED)
    return sedan(m, cont, x0, y0, **kw)


def car_flipped(m, cont, x0, y0, L=2240, Wd=1024, h=4096, shade=6):
    """A car on its roof: one block (the crushed cabin hidden), underbody on top, sides upside down."""
    b = blk(m, cont, G.rect(x0, y0, x0 + L, y0 + Wd), h, 4282, shade=shade + 6, name='car_flipped')
    sd = W(CAR_SIDE, units=(512, h // 16), shade=shade + 6, cstat_add=W_YFLIP, restart=True)
    for a, c in (((x0, y0), (x0 + L, y0)), ((x0, y0 + Wd), (x0 + L, y0 + Wd))):
        cont.set_wall(a, c, sd)
    cont.set_wall((x0, y0), (x0, y0 + Wd), W(CAR_TAIL[0], units=(1024, h // 16), shade=shade + 6, cstat_add=W_YFLIP,
                                            restart=True))
    cont.set_wall((x0 + L, y0), (x0 + L, y0 + Wd), W(CAR_FRONT[0], units=(1024, h // 16), shade=shade + 6,
                                                    cstat_add=W_YFLIP, restart=True))
    for d in (416, L - 448):                        # wheels up in the air: floor sprites on the underbody
        m.sprite(x0 + d, y0 + 160, CAR_WHEEL, z=cont.floor.z - h - 8, cstat=S_FLOOR, xrepeat=22, yrepeat=26,
                 shade=shade + 8, layer=cont.layer)
        m.sprite(x0 + d, y0 + Wd - 160, CAR_WHEEL, z=cont.floor.z - h - 8, cstat=S_FLOOR, xrepeat=22,
                 yrepeat=26, shade=shade + 8, layer=cont.layer)
    return [b]


# ---------------------------------------------------------------- vehicles at any angle (overhaul round 1)
# A car in its own frame: u along the car (tail -L/2 .. nose +L/2), v across it (+v = the car's right-hand
# side, ang + 512); P(u, v) turns that into map points, so the car can stand at any angle.  Rectangles in the
# frame keep G.rect's edge order: 0 = left side (v0), 1 = nose end (u1), 2 = right side (v1), 3 = tail end (u0).

def frame(cx, cy, ang):
    a = ang * math.pi / 1024.0
    c, s = math.cos(a), math.sin(a)

    def P(u, v):
        return (int(round(cx + u * c - v * s)), int(round(cy + u * s + v * c)))
    return P


def _rr(P, u0, v0, u1, v1):
    return [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]


def _cw(pts):
    return pts if G.signed_area(pts) > 0 else pts[::-1]


ROM_CAR = dict(side_r=CAR_SIDE, side_l=CAR_SIDE, front=CAR_FRONT, tail=CAR_TAIL, top=CAR_TOP, repeat=512)


def livery(base):
    """An original livery drawn as 7 tiles from base: right side, left side, front halves (viewer's left,
    right), tail halves, top (assets/newepisode/mall/src/tex_vehicles.py)."""
    return dict(side_r=base, side_l=base + 1, front=(base + 2, base + 3), tail=(base + 4, base + 5), top=base + 6,
                repeat=None)


WHEEL_XR, WHEEL_YR = 22, 26          # 3952 at this size: a wheel 308 wide, 318 tall (radius 159)


def car3d(m, cont, cx, cy, ang, liv=ROM_CAR, kind='sedan', L=2048, Wd=864, belt=7680, roof=11264, shade=0,
          glass=CAR_GLASS, wheels=None, nose_drop=0, side_drop=0, roof_drop=0, door=None, lightbar=None,
          interior=None, liner=395, box=None, box_rear=None, wheel=None, side_glass=None, box_front=None,
          hood_pop=0, bay=None, skirt=None, rear_low=None, cab_door=None):
    """A car of sectors standing in cont, centred at (cx, cy), nose toward ang (any angle).

    kind: 'sedan' (body block to the beltline, cabin of rear glass | roof | windscreen set 64 in from the sides),
    'van' (a box to `roof` behind a sloped windscreen and a short hood; box / box_rear: its side and back tiles),
    'pickup' (cab, windscreen, hood and an open bed lined with `liner`), 'roadster' (no roof: an open cockpit
    showing `interior`, a low windscreen) or 'flipped' (on its roof: one 4096 block, underbody on top).
    liv: ROM_CAR (the DN64 car kit by number, its side repeating every 512) or livery(base).
    glass: the windscreen and rear window tile (4166 cracked glass, or an interior tile when the glass is gone).
    wheels: {'fl'|'fr'|'rl'|'rr': 'ok'|'flat'|None}, front/rear, left/right (default: all 'ok').
    nose_drop: the nose sits that much lower (missing front wheels, a crash); side_drop: the right side (> 0)
    or the left (< 0) sits lower (flat tyres).  roof_drop caves the roof in.
    door: 'fl' or 'fr', that front door hangs open (a thin block, inside face `door` trim 22603).
    lightbar: a tile for a light bar across the roof (police).  wheel: the wheel tile (default the ROM's 3952;
    another must be drawn at its size).  side_glass: a side-window tile drawn as one window (body-colour pillars
    at its ends, the roof rail along its top), laid once along each piece of the cabin (default: the glass tile
    repeated).  box_front: the step van's upright windscreen face (kind 'van').  hood_pop: the hood sprung, its
    front edge lifted that much over the beltline, the dark engine bay showing under it (bay: its tile, drawn
    with engine shapes; default the burned interior, darker).  Step van only: skirt (its low sides, both the same
    tile, wheel arches drawn in), rear_low (its low rear face, one tile across), cab_door (the front 512 of each
    box side).  Every face hangs from
    the top of its block: the container's W_ALIGNBOTTOM (the street's, the
    lot's) would peg it to the sky and shift it by whatever the sky's height leaves over.  Returns the sectors
    made."""
    P = frame(cx, cy, ang)
    ca, sa = math.cos(ang * math.pi / 1024.0), math.sin(ang * math.pi / 1024.0)
    P_inv = lambda p: int(round((p[0] - cx) * ca + (p[1] - cy) * sa))     # noqa: E731  u of a map point
    u0, u1 = -(L // 2), L - L // 2
    v0, v1 = -(Wd // 2), Wd - Wd // 2
    zt = cont.floor.z
    S = lambda d: u0 + int(round(d * L / 2048.0))          # noqa: E731  station on a 2048 car, from the tail
    if kind == 'flipped':
        return _car_flipped3d(m, cont, P, u0, u1, v0, v1, liv, shade)
    body_pts = [P(u0, v0), P(u1, v0), P(u1, 0), P(u1, v1), P(u0, v1), P(u0, 0)]
    first = 0 if side_drop > 0 else 3 if side_drop < 0 else 5        # the hinge: the side that stays up
    one_tail = kind == 'van' and rear_low is not None                # (the van's low rear: one face, one tile)
    if one_tail:
        body_pts = body_pts[:5]
        first = min(first, 4)
    body = blk(m, cont, body_pts, belt, liv['top'], shade=shade + 2, name='car_body', first_wall=first)
    out = [body]
    frame_w = W(glass, units=(512, 256), shade=shade + (16 if glass == CAR_GLASS else 10), cstat_remove=W_ALIGNBOTTOM)   # side windows
    ins = 64
    vA, vB = v0 + ins, v1 - ins
    cab = []
    if kind == 'sedan':
        st = [S(410), S(761), S(1346), S(1697)]
        cab.append(sloped(m, cont, _rr(P, st[0], vA, st[1], vB), 1, roof - roof_drop // 2, belt + 256, glass,
                          shade=shade + 6))
        if roof_drop:
            um = (st[1] + st[2]) // 2
            cab.append(sloped(m, cont, _rr(P, st[1], vA, um, vB), 3, roof - roof_drop // 2, roof - roof_drop,
                              liv['top'], shade=shade + 10))
            cab.append(sloped(m, cont, _rr(P, um, vA, st[2], vB), 1, roof - roof_drop // 2, roof - roof_drop,
                              liv['top'], shade=shade + 10))
        elif lightbar:
            um = (st[1] + st[2]) // 2
            ra = blk(m, cont, _rr(P, st[1], vA, um - 40, vB), roof, liv['top'], shade=shade + 10, name='car_roof')
            bar = blk(m, cont, _rr(P, um - 40, vA, um + 40, vB), roof + 448, 4282, shade=shade + 6, name='lightbar')
            rb = blk(m, cont, _rr(P, um + 40, vA, st[2], vB), roof, liv['top'], shade=shade + 10, name='car_roof')
            for r in (ra, rb):
                m.style_between(r, bar, W(lightbar, units=(vB - vA, 28), shade=shade + 2))
            cab += [ra, bar, rb]
        else:
            cab.append(blk(m, cont, _rr(P, st[1], vA, st[2], vB), roof, liv['top'], shade=shade + 10, name='car_roof'))
        cab.append(sloped(m, cont, _rr(P, st[2], vA, st[3], vB), 3, roof - roof_drop // 2, belt, glass,
                          shade=shade + 4))
    elif kind == 'van':
        # (round 5, EXT-2) a step van: the box from the tail to an upright windscreen (box_front) set back under
        # the roof's lip, a short hood in front of it (was a sloped windscreen like a car's).  (Round 5b, VEH-219:
        # the box 8 in from the body's sides and tail, so it reads flush, not a crate on a car (it was 24 / 32 in,
        # a ledge all round); with cab_door the front 512 of each side is the cab's door)
        ub = u1 - int(round(448 * L / 2048.0))
        ua = u0 + 8
        vA, vB = v0 + 8, v1 - 8
        uc = ub - 512 if cab_door is not None else None
        if uc is None:
            box_pts = _rr(P, ua, vA, ub, vB)
        else:
            box_pts = [P(ua, vA), P(uc, vA), P(ub, vA), P(ub, vB), P(uc, vB), P(ua, vB)]
        bx = blk(m, cont, box_pts, roof, liv['top'], shade=shade + 8, name='van_box')
        out.append(bx)                      # (its faces are per edge: no glass round the box)
        bh = (roof - belt) // 16
        body.set_wall(P(ub, vA), P(ub, vB), W(box_front or glass, units=(vB - vA, bh), shade=shade + 4,
                                              restart=True, cstat_remove=W_ALIGNBOTTOM))
        lx, ly = P(ub + 24, 0)              # the roof's lip over the windscreen (a floor sprite, seen from below)
        m.sprite(lx, ly, liv['top'], z=zt - roof - 16, ang=ang & 2047, cstat=S_FLOOR, xrepeat=(vB - vA) // 16,
                 yrepeat=6, shade=shade + 14, layer=cont.layer)
        sw = W(box or liv['side_r'], units=(1024, bh), shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM)
        body.set_wall(P(ua, vA), P(uc or ub, vA), sw)
        body.set_wall(P(ua, vB), P(uc or ub, vB), sw)
        if uc is not None:
            for v_, fl in ((vA, 0), (vB, W_XFLIP)):
                body.set_wall(P(uc, v_), P(ub, v_), W(cab_door, units=(512, bh), shade=shade + 4, restart=True,
                                                      cstat_add=fl, cstat_remove=W_ALIGNBOTTOM))
        body.set_wall(P(ua, vA), P(ua, vB), W(box_rear or liv['tail'][0], units=(vB - vA, bh),
                                              shade=shade + 6, restart=True, cstat_remove=W_ALIGNBOTTOM))
    elif kind == 'pickup':
        c0, c1, uw = S(864), S(1312), S(1664)
        cab.append(blk(m, cont, _rr(P, c0, vA, c1, vB), roof, liv['top'], shade=shade + 10, name='pickup_cab'))
        cab.append(sloped(m, cont, _rr(P, c1, vA, uw, vB), 3, roof, belt + 256, glass, shade=shade + 4))
        bed = m.sector(_rr(P, u0 + 64, v0 + 56, c0 - 64, v1 - 56), Surface(zt - 4096, picnum=liner, shade=shade + 8),
                       prop_ceil(cont), layer=cont.layer, name='pickup_bed')
        m.style_between(bed, body, W(liner, units=(512, (belt - 4096) // 16), shade=shade + 10))
        out.append(bed)
    elif kind == 'roadster':
        p0, p1 = S(560), S(1240)
        pit = m.sector(_rr(P, p0, v0 + 96, p1, v1 - 96), Surface(zt - 4352, picnum=interior or 22601, shade=shade + 8),
                       prop_ceil(cont), layer=cont.layer, name='roadster_cockpit')
        m.style_between(pit, body, W(22603, units=(512, (belt - 4352) // 16), shade=shade + 10))
        cab.append(blk(m, cont, _rr(P, p1, v0 + 96, p1 + 48, v1 - 96), belt + 2048, CAR_TOP, shade=shade + 8,
                       name='roadster_screen'))
        out.append(pit)
    out += cab
    for c in cab:
        if side_glass:              # (round 5, EXT-151) one window per cabin piece, hanging from its top
            us = [P_inv(p) for p in c.outer]
            span = max(us) - min(us)
            m.style_between(body, c, W(side_glass, units=(span, max(1, (roof - belt) // 16)), shade=shade + 6,
                                       restart=True, cstat_remove=W_ALIGNBOTTOM))
        else:
            m.style_between(body, c, frame_w)
    # the body's faces: the container's walls round the car (hanging from the car's top, each face restarting)
    hu = belt // 16
    full = liv.get('repeat') is None
    su = (L if full else liv['repeat'], hu)
    cont.set_wall(P(u0, v0), P(u1, v0), W(skirt or liv['side_l'], units=su, shade=shade + 4, restart=True,
                                          cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u0, v1), P(u1, v1), W(skirt or liv['side_r'], units=su, shade=shade + 8, restart=True,
                                          cstat_remove=W_ALIGNBOTTOM))
    eu = (Wd // 2, hu)
    # seen from the front the viewer's left half is the car's right side (v1); from behind it is the left (v0)
    cont.set_wall(P(u1, v0), P(u1, 0), W(liv['front'][1], units=eu, shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u1, 0), P(u1, v1), W(liv['front'][0], units=eu, shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM))
    if one_tail:
        cont.set_wall(P(u0, v0), P(u0, v1), W(rear_low, units=(Wd, hu), shade=shade + 6, restart=True,
                                              cstat_remove=W_ALIGNBOTTOM))
    else:
        cont.set_wall(P(u0, v0), P(u0, 0), W(liv['tail'][0], units=eu, shade=shade + 6, restart=True,
                                             cstat_remove=W_ALIGNBOTTOM))
        cont.set_wall(P(u0, 0), P(u0, v1), W(liv['tail'][1], units=eu, shade=shade + 6, restart=True,
                                             cstat_remove=W_ALIGNBOTTOM))
    if hood_pop:                    # (round 5, EXT-5) the hood sprung, the engine bay dark under it
        hu0 = S(1697) + 24
        hd = sloped(m, cont, _rr(P, hu0, v0 + 40, u1 - 40, v1 - 40), 3, belt + 48, belt + hood_pop, liv['top'],
                    shade=shade + 6)
        m.style_between(body, hd, W(bay or 22602, units=(512, 64), shade=shade + (6 if bay else 14),
                                    cstat_remove=W_ALIGNBOTTOM))
        out.append(hd)
    if nose_drop:
        body.floor.slope_to(P(u1, 0), zt - belt + nose_drop)
    elif side_drop:
        body.floor.slope_to(P(0, v1 if side_drop > 0 else v0), zt - belt + abs(side_drop))
    # wheels: one-sided wall sprites just outside the body, facing out (8 off it, not 1: at 1 the GL renderer let
    # the side wall win the depth test from some distances and the painted arch showed empty)
    wh = dict(fl='ok', fr='ok', rl='ok', rr='ok')
    wh.update(wheels or {})
    for key, u in (('r', S(384)), ('f', u1 - int(round(416 * L / 2048.0)))):
        for side, v, a in (('l', v0 - 8, 1536), ('r', v1 + 8, 512)):
            state = wh[key + side]
            if not state:
                continue
            x, y = P(u, v)
            xr, yr = (WHEEL_XR + 3, WHEEL_YR - 8) if state == 'flat' else (WHEEL_XR, WHEEL_YR)
            m.sprite(x, y, wheel or CAR_WHEEL, z=zt, ang=(ang + a) & 2047, cstat=S_WALL | S_ONESIDED, xrepeat=xr, yrepeat=yr,
                     shade=shade + 6, layer=cont.layer)
    if door:
        out.append(_car_door(m, cont, P, u1, v0, v1, L, belt, liv, shade, door))
    return out


def _car_door(m, cont, P, u1, v0, v1, L, belt, liv, shade, which):
    """A front door hanging open 50 degrees: a 40-thick block hinged at the A-pillar, 16 off the body."""
    sgn = -1 if which == 'fl' else 1
    uh = u1 - int(round(700 * L / 2048.0))
    vh = (v0 - 16) if sgn < 0 else (v1 + 16)
    a = math.radians(50)
    du, dv = -math.cos(a), sgn * math.sin(a)
    n = (math.sin(a), sgn * math.cos(a))                    # toward the nose side of the door
    ln, th = 560, 40
    H = (uh, vh)
    E = (uh + du * ln, vh + dv * ln)
    pts = [P(*H), P(*E), P(E[0] + n[0] * th, E[1] + n[1] * th), P(H[0] + n[0] * th, H[1] + n[1] * th)]
    pts = _cw(pts)
    d = blk(m, cont, pts, belt + 1024, liv['top'], shade=shade + 6, name='car_door')
    hu = (belt + 1024) // 16
    cont.set_wall(P(*H), P(*E), W(liv['top'], units=(ln, hu), shade=shade + 6, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(E[0] + n[0] * th, E[1] + n[1] * th), P(H[0] + n[0] * th, H[1] + n[1] * th),
                  W(22603, units=(ln, hu), shade=shade + 8, restart=True, cstat_remove=W_ALIGNBOTTOM))
    return d


def _car_flipped3d(m, cont, P, u0, u1, v0, v1, liv, shade, h=4096):
    """A car on its roof: one block (the crushed cabin hidden), underbody 4282 on top, the sides upside down,
    the wheels in the air (floor sprites on the underbody)."""
    b = blk(m, cont, _rr(P, u0, v0, u1, v1), h, 395, shade=shade + 6, name='car_flipped')
    hu = h // 16
    full = liv.get('repeat') is None
    su = (u1 - u0 if full else liv['repeat'], hu)
    cont.set_wall(P(u0, v0), P(u1, v0), W(liv['side_l'], units=su, shade=shade + 6, cstat_add=W_YFLIP, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u0, v1), P(u1, v1), W(liv['side_r'], units=su, shade=shade + 8, cstat_add=W_YFLIP, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u1, v0), P(u1, v1), W(liv['front'][0], units=(v1 - v0, hu), shade=shade + 6, cstat_add=W_YFLIP,
                                          restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u0, v0), P(u0, v1), W(liv['tail'][0], units=(v1 - v0, hu), shade=shade + 6, cstat_add=W_YFLIP,
                                          restart=True, cstat_remove=W_ALIGNBOTTOM))
    L = u1 - u0
    for u in (u0 + int(round(384 * L / 2048.0)), u1 - int(round(416 * L / 2048.0))):
        for v in (v0 + 150, v1 - 150):
            x, y = P(u, v)
            m.sprite(x, y, CAR_WHEEL, z=cont.floor.z - h - 8, cstat=S_FLOOR, xrepeat=20, yrepeat=24,
                     shade=shade + 8, layer=cont.layer)
    return [b]


def food_truck(m, cont, cx, cy, ang, L=2816, Wd=1024, belt=6144, box_top=16000, cab_roof=11776, shade=0,
               side=(22590, 22591), rear=22592, cab_side=22593, front=22594, top=CAR_TOP, glass=CAR_GLASS,
               awning=22595, skirt_tile=CAR_TOP, wheel=None, side_glass=None, rear_low=None):
    """A box food truck (DUKE DOGS): chassis block to the beltline, the box (inset 24) behind a cab with a
    sloped windscreen and a short hood; side = (right, left) box tiles; the awning over the serving hatch is
    a sprite slab on the right-hand side.  rear_low: the chassis's back face under the box (bumper, the rear
    tyres in the dark under the body, the plate); default the skirt tile.  Returns the sectors made."""
    P = frame(cx, cy, ang)
    u0, u1 = -(L // 2), L - L // 2
    v0, v1 = -(Wd // 2), Wd - Wd // 2
    zt = cont.floor.z
    ub = u1 - 768                     # box front
    body = blk(m, cont, [P(u0, v0), P(ub, v0), P(u1, v0), P(u1, v1), P(ub, v1), P(u0, v1)], belt,
               top, shade=shade + 2, name='truck_chassis')      # (round 4, EXT-155: the nose one wall, not two)
    vA, vB = v0 + 24, v1 - 24
    bx = blk(m, cont, _rr(P, u0 + 24, vA, ub, vB), box_top, top, shade=shade + 8, name='truck_box')
    cabb = blk(m, cont, _rr(P, ub, vA, u1 - 448, vB), cab_roof, top, shade=shade + 8, name='truck_cab')
    ws = sloped(m, cont, _rr(P, u1 - 448, vA, u1 - 160, vB), 3, cab_roof, belt + 256, glass, shade=shade + 4)
    bh = (box_top - belt) // 16
    body.set_wall(P(u0 + 24, vB), P(ub, vB), W(side[0], units=(ub - u0 - 24, bh), shade=shade + 6, restart=True, cstat_remove=W_ALIGNBOTTOM))
    body.set_wall(P(u0 + 24, vA), P(ub, vA), W(side[1], units=(ub - u0 - 24, bh), shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM))
    body.set_wall(P(u0 + 24, vA), P(u0 + 24, vB), W(rear, units=(vB - vA, bh), shade=shade + 6, restart=True, cstat_remove=W_ALIGNBOTTOM))
    if side_glass:                  # (round 5) one side window along the cab and one along the windscreen's side
        for a, b in ((ub, u1 - 448), (u1 - 448, u1 - 160)):
            sg = W(side_glass, units=(b - a, (cab_roof - belt) // 16), shade=shade + 6, restart=True,
                   cstat_remove=W_ALIGNBOTTOM)
            body.set_wall(P(a, vA), P(b, vA), sg)
            body.set_wall(P(a, vB), P(b, vB), sg)
        body.set_wall(P(u1 - 160, vA), P(u1 - 160, vB), W(top, units=(512, 512), shade=shade + 8,
                                                          cstat_remove=W_ALIGNBOTTOM))     # the cowl
    else:
        for piece in (cabb, ws):
            m.style_between(body, piece, W(CAR_GLASS, units=(512, 512), shade=shade + 16, cstat_remove=W_ALIGNBOTTOM))
    m.style_between(cabb, bx, W(side[0], units=(ub - u0 - 24, bh), shade=shade + 8, cstat_remove=W_ALIGNBOTTOM))
    # the chassis: a dark painted skirt under the box and at the back (bumper), the cab's doors under the cab
    hu = belt // 16
    skirt = W(skirt_tile, units=(512, 512), shade=shade + 12, restart=True, cstat_remove=W_ALIGNBOTTOM)
    cont.set_wall(P(u0, v0), P(ub, v0), skirt)
    cont.set_wall(P(u0, v1), P(ub, v1), skirt)
    cont.set_wall(P(ub, v0), P(u1, v0), W(cab_side, units=(u1 - ub, hu), shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(ub, v1), P(u1, v1), W(cab_side, units=(u1 - ub, hu), shade=shade + 8, restart=True, cstat_add=W_XFLIP, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u1, v0), P(u1, v1), W(front, units=(Wd, hu), shade=shade + 4, restart=True, cstat_remove=W_ALIGNBOTTOM))
    cont.set_wall(P(u0, v0), P(u0, v1), W(rear_low, units=(Wd, hu), shade=shade + 6, restart=True,
                                          cstat_remove=W_ALIGNBOTTOM) if rear_low else skirt)
    for u in (u0 + 512, u1 - 480):
        for v, a in ((v0 - 8, 1536), (v1 + 8, 512)):
            x, y = P(u, v)
            m.sprite(x, y, wheel or CAR_WHEEL, z=zt, ang=(ang + a) & 2047, cstat=S_WALL | S_ONESIDED,
                     xrepeat=WHEEL_XR + 2, yrepeat=WHEEL_YR + 2, shade=shade + 6, layer=cont.layer)
    # the awning over the hatch (drawn on the box at 30-80 % of its length, its top 17 % down): a two-sided
    # floor-sprite slab sticking out of the right-hand side
    hu_ = u0 + 24 + int(0.67 * (ub - u0 - 24))
    hx, hy = P(hu_, v1 + 200)
    m.sprite(hx, hy, awning, z=zt - box_top + (box_top - belt) * 15 // 100, ang=ang & 2047, cstat=S_FLOOR,
             xrepeat=52, yrepeat=100, shade=shade + 4, layer=cont.layer)
    return [body, bx, cabb, ws]


# ---------------------------------------------------------------- arcade, shops
def arcade_upright(m, cont, x0, y0, Wd=352):
    """Faces north (-y).  Panel 128 deep, screen 160 (steep RELATIVE slope, glowing), top 192 with the marquee
    on its step face; side art bottom-aligned."""
    x1 = x0 + Wd
    panel = sloped(m, cont, G.rect(x0, y0, x1, y0 + 128), 0, 5376, 5888, 4146)
    scr = sloped(m, cont, G.rect(x0, y0 + 128, x1, y0 + 288), 0, 6144, 9472, 268, shade=-16)
    top = blk(m, cont, G.rect(x0, y0 + 288, x1, y0 + 480), 11264, 873)
    m.style_between(scr, top, W(3615, units=(Wd, 112)))
    sideart = W(873, restart=True)          # anchored at the cabinet top (brief R3)
    for (a, b) in (((x0, y0), (x0, y0 + 480)), ((x1, y0), (x1, y0 + 480))):
        cont.set_wall(a, b, sideart)
    cont.set_wall((x0, y0), (x1, y0), W(874, units=(Wd, 336)))
    cont.set_wall((x0, y0 + 480), (x1, y0 + 480), W(873, restart=True))
    return [panel, scr, top]


def gondola(m, cont, x0, y0, L=1536, D=512, pic=880, side=866):
    """Island shelving along x: two sloped tiers each side and a spine.  D 512: tiers 128 @ 2304-2816 and
    96 @ 4864-5376 each side, spine 64 @ 9216 (brief 4.1)."""
    sp = 64                                  # spine
    t1 = (D - sp) // 2 * 4 // 7              # low tier (128 for D 512)
    t2 = (D - sp) // 2 - t1                  # high tier (96)
    y = y0
    out = []
    for depth, za, zb in ((t1, 2304, 2816), (t2, 4864, 5376)):
        out.append(sloped(m, cont, G.rect(x0, y, x0 + L, y + depth), 0, za, zb, pic))
        y += depth
    out.append(blk(m, cont, G.rect(x0, y, x0 + L, y + sp), 9216, pic))
    y += sp
    for depth, za, zb in ((t2, 4864, 5376), (t1, 2304, 2816)):
        out.append(sloped(m, cont, G.rect(x0, y, x0 + L, y + depth), 2, za, zb, pic))
        y += depth
    for i in range(1, len(out)):
        m.style_between(out[i - 1], out[i], W(side, units=(512, 160)))
        m.style_between(out[i], out[i - 1], W(side, units=(512, 160)))
    pts = G.rect(x0, y0, x0 + L, y)
    for i in range(4):
        cont.set_wall(pts[i], pts[(i + 1) % 4], W(side, units=(512, 160), cstat_add=W_BLOCK))
    return out


def wall_shelf(m, cont, x0, y0, L=2048, pic=880):
    """Shelving against the container's north wall: back 128 @ 10240, tiers 192 @ 4864-5376 and 256 @
    2304-2816 sloped toward the room."""
    a = blk(m, cont, G.rect(x0, y0, x0 + L, y0 + 128), 10240, pic)
    b = sloped(m, cont, G.rect(x0, y0 + 128, x0 + L, y0 + 320), 2, 4864, 5376, pic)
    c = sloped(m, cont, G.rect(x0, y0 + 320, x0 + L, y0 + 576), 2, 2304, 2816, pic)
    return [a, b, c]


def counter_register(m, cont, x0, y0, L=2048, top=3951):
    c = blk(m, cont, G.rect(x0, y0, x0 + L, y0 + 384), 5632, top)
    keys = sloped(m, cont, G.rect(x0 + 256, y0 + 64, x0 + 512, y0 + 256), 0, 5888, 6400, 4146)
    disp = blk(m, cont, G.rect(x0 + 320, y0 + 256, x0 + 448, y0 + 320), 7680, 216)
    return [c, keys, disp]


def kiosk_lite(m, cont, x0, y0, top=3951):
    """1536 x 1024: U counter (one sector, 192 thick @ 5632, gate in the left arm), back/sign unit @ 14336,
    2 front posts 64 @ 14336, canopy = 2 floor sprites + 1 valance wall sprite."""
    x1, y1 = x0 + 1536, y0 + 1024
    yb = y1 - 256
    U = [(x0, y0), (x1, y0), (x1, yb), (x1 - 192, yb), (x1 - 192, y0 + 192), (x0 + 192, y0 + 192),
         (x0 + 192, yb - 192), (x0, yb - 192)]
    ctr = blk(m, cont, U, 5632, top)
    back = blk(m, cont, G.rect(x0, yb, x1, y1), 14336, top)
    p1 = blk(m, cont, G.rect(x0 + 64, y0 + 64, x0 + 128, y0 + 128), 14336, 216)
    p2 = blk(m, cont, G.rect(x1 - 128, y0 + 64, x1 - 64, y0 + 128), 14336, 216)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    z = cont.floor.z - 14336
    m.sprite(cx, cy, 726, z=z - 256, xrepeat=112, yrepeat=80, cstat=S_FLOOR | S_BLOCK | S_ONESIDED, clipdist=0,
             layer=cont.layer)
    m.sprite(cx, cy, 726, z=z, xrepeat=112, yrepeat=80, cstat=S_FLOOR | S_ONESIDED | S_YFLIP, clipdist=0,
             layer=cont.layer)
    m.sprite(cx, y0 - 128, 4160, z=z + 1024, ang=1536, cstat=S_WALL, xrepeat=56, yrepeat=8, layer=cont.layer)
    return [ctr, back, p1, p2]


def pinball(m, cont, x0, y0):
    pf = sloped(m, cont, G.rect(x0, y0, x0 + 544, y0 + 992), 0, 6656, 7168, 871)
    bb = blk(m, cont, G.rect(x0, y0 + 992, x0 + 544, y0 + 1173), 15360, 873)
    m.style_between(pf, bb, W(3615, units=(544, 512)))
    return [pf, bb]


def cockpit(m, cont, x0, y0):
    """640 x 1152: tiers 12288 (screen), 2048 well, 4096 seat, 8192 back (the ROM E1L1 cockpit cabinet)."""
    s1 = blk(m, cont, G.rect(x0, y0, x0 + 640, y0 + 384), 12288, 873)
    s2 = blk(m, cont, G.rect(x0, y0 + 384, x0 + 640, y0 + 640), 2048, 873)
    s3 = blk(m, cont, G.rect(x0, y0 + 640, x0 + 640, y0 + 896), 4096, 873)
    s4 = blk(m, cont, G.rect(x0, y0 + 896, x0 + 640, y0 + 1152), 8192, 873)
    m.style_between(s2, s1, W(268, units=(640, 256)))
    return [s1, s2, s3, s4]



# ---------------------------------------------------------------- shop fittings at any angle (overhaul round 2)
CAB_SIDE, CAB_FRONT, CAB_PANEL, CAB_SCREEN, CAB_ATTRACT = 873, 874, 4146, 268, 3602
CAB_SMASHED = (357, 501)
CAB_MARQUEE = 3615
SHELF_WOOD = 880                     # dark wood planks (shelf ends, bases, kick plates)
SHELF_TOP = 395                      # dark slats: the shelves' and gondolas' tops (880 is stored at half height)
GLOW_FLOORS = {CAB_SCREEN, CAB_ATTRACT}   # floors that glow (a level's shade pass should keep their shade)


def _edge_index(pts, a, b):
    """Index of the outline edge joining points a and b (either way round)."""
    n = len(pts)
    for i in range(n):
        if {pts[i], pts[(i + 1) % n]} == {a, b}:
            return i
    raise ValueError('no edge %r-%r in %r' % (a, b, pts))


def arcade_cab(m, cont, cx, cy, ang, Wd=352, screen=CAB_SCREEN, marquee=None, smashed=False, shade=None,
               screen_shade=-12, side_pic=CAB_SIDE, back_pic=CAB_SIDE, side_units=(480, 704), back_units=None,
               screen_pan=(0, 0), marquee_style=None, cheek=0, side_cstat=0, edge_pic=None, panel_pic=CAB_PANEL):
    """An upright arcade cabinet of sectors standing in cont, centred at (cx, cy), its front toward ang (any
    angle), 480 deep: the control panel (4146, sloped 5376 at the front -> 5888), the screen (160 deep, steep,
    glowing; smashed: a broken one, dark), the top 192 deep at 11264 with the marquee on its step face above
    the screen (marquee: a cabinet picture whose top band is a marquee, drawn at units (Wd, 576) so the step
    shows that band; default the ROM backglass 3615), the coin door front (874) and side art (873) hung from
    the cabinet's top; side_pic / back_pic (and their units) for other side and back panels; marquee_style: the step face's
    whole style (units and panning that frame the marquee band of the picture); cheek: side panels that
    thick, to the cabinet's top, along the screen and the panel (the screen and the marquee between them are
    then Wd - 2 cheek wide; DN64 draws nothing where it looks into the screen sector from the side over the
    slope, so open sides showed black).  side_cstat: extra wall cstat for the side panels (W_ALIGNBOTTOM: their
    stripe level with the front's); edge_pic: the cheeks' front edges and inner faces (default side_pic);
    panel_pic: the control panel's top.
    Returns [panel, screen, top]."""
    P = frame(cx, cy, ang)
    h = Wd // 2
    sh = cont.floor.shade if shade is None else shade
    if smashed:
        screen = CAB_SMASHED[(abs(cx) // 64 + abs(cy) // 64) % 2]
        screen_shade = sh + 4
    hs = h - cheek
    panel = sloped(m, cont, _rr(P, 112, -hs, 240, hs), 1, 5376, 5888, panel_pic, shade=sh, name='cab_panel')
    scr = sloped(m, cont, _rr(P, -48, -hs, 112, hs), 1, 6144, 9472, screen, shade=screen_shade, name='cab_screen')
    cheeks = []
    if cheek:
        inner = W(edge_pic or side_pic, units=(288, 704), shade=sh + 4, restart=True, cstat_remove=W_ALIGNBOTTOM)
        for (v0, v1) in ((-h, -hs), (hs, h)):
            c = blk(m, cont, _rr(P, -48, v0, 240, v1), 11264, CAB_SIDE, shade=sh, name='cab_cheek')
            m.style_between(scr, c, inner)
            m.style_between(panel, c, inner)
            cheeks.append(c)
    # 8 units a texel (the 64-px screen picture fits the tube, not one third of it), turned so its top is the
    # high end of the slope (relative alignment puts the picture's top at the hinge by the panel)
    scr.floor.stat |= SMOOSH | XFLIP | YFLIP
    scr.floor.xpan, scr.floor.ypan = screen_pan        # (1/4 texel: centres the picture in the tube)
    top = blk(m, cont, _rr(P, -240, -h, -48, h), 11264, CAB_SIDE, shade=sh, name='cab_top')
    if marquee_style is not None:
        mq = marquee_style
    elif marquee:
        mq = W(marquee, units=(Wd, 576), restart=True)
    else:
        mq = W(CAB_MARQUEE, units=(Wd, 112), restart=True)
    m.style_between(scr, top, mq.merged(W(shade=min(sh, 0))))
    m.style_between(panel, scr, W(CAB_SIDE, units=(Wd, 256), shade=sh + 4, restart=True))
    side = W(side_pic, units=side_units, shade=sh + 2, restart=True, cstat_add=side_cstat)
    for (u0, u1) in ((112, 240), (-48, 112), (-240, -48)):
        cont.set_wall(P(u0, -h), P(u1, -h), side)
        cont.set_wall(P(u0, h), P(u1, h), side)
    cont.set_wall(P(240, -h), P(240, h), W(CAB_FRONT, units=(Wd, 336), shade=sh, restart=True))
    if cheek:
        cont.set_wall(P(240, -hs), P(240, hs), W(CAB_FRONT, units=(2 * hs, 336), shade=sh, restart=True))
        for (v0, v1) in ((-h, -hs), (hs, h)):
            cont.set_wall(P(240, v0), P(240, v1), W(edge_pic or side_pic, units=(cheek * 4, 704), shade=sh + 2,
                                                    restart=True))
    cont.set_wall(P(-240, -h), P(-240, h), W(back_pic, units=back_units or (Wd, 704), shade=sh + 4, restart=True))
    return [panel, scr, top]


def arcade_tipped(m, cont, cx, cy, ang, Wd=352, marquee=None, shade=None, side_pic=CAB_SIDE):
    """A cabinet knocked over onto its back, lying along ang (its top end toward ang): 704 long, Wd wide, 480
    high (7680), its front face up in three blocks (the coin door, the control panel, the smashed screen: a
    cabinet, not a black slab), the side art along both long sides, the coin door at the base end and the
    marquee at the top end."""
    P = frame(cx, cy, ang)
    sh = cont.floor.shade if shade is None else shade
    hw = Wd // 2
    b = blk(m, cont, _rr(P, -352, -hw, -112, hw), 7680, CAB_FRONT, shade=sh, name='cab_tipped')
    blk(m, cont, _rr(P, -112, -hw, 32, hw), 7680, CAB_PANEL, shade=sh, name='cab_tipped')
    blk(m, cont, _rr(P, 32, -hw, 352, hw), 7680, CAB_SMASHED[1], shade=sh, name='cab_tipped')
    sideart = W(side_pic, units=(704, 480), shade=sh + 2, restart=True)
    cont.set_wall(P(-352, -hw), P(352, -hw), sideart)
    cont.set_wall(P(-352, hw), P(352, hw), sideart)
    cont.set_wall(P(352, -hw), P(352, hw), W(marquee or CAB_MARQUEE, units=(Wd, 480 if marquee else 112),
                                             shade=sh + 2, restart=True))
    cont.set_wall(P(-352, -hw), P(-352, hw), W(CAB_FRONT, units=(Wd, 480), shade=sh + 2, restart=True))
    return [b]


def _inward(cont, a, b):
    """Unit normal of segment a-b pointing into cont (tested a little off the segment's middle)."""
    nx, ny = G.inward_normal(a, b)
    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    if cont.contains((mx + nx * 40, my + ny * 40)):
        return nx, ny
    return -nx, -ny


def shelf_run(m, cont, a, b, goods, goods_low=None, top=10240, gap=16, shade=None, goods_units=(512, 512),
              wood=SHELF_WOOD, tiers=2, back=128, goods_shade=None, top_pic=SHELF_TOP):
    """Shelving against a wall of cont, from a to b along the wall line (gap units off it, so the blocks stay
    holes of cont): a back unit `back` deep to `top`, and in front of it, sloped toward the room, tiers=2: a
    shelf 192 deep at 4864 -> 5376 and one 256 deep at 2304 -> 2816; tiers=1: the low one only; tiers=0: none
    (a ledge or a notch: the goods face is the unit's front).  The goods picture (goods_low for the lower step,
    default goods) is on the step faces, hung from each step's top, so a floor-to-ceiling goods picture shows a
    shelf or two, not a painted wall; wood on the ends and the kick plate.  Returns the sectors."""
    nx, ny = _inward(cont, a, b)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L

    def Q(u, v):
        return (int(round(a[0] + ux * u + nx * v)), int(round(a[1] + uy * u + ny * v)))

    def piece(v0, v1, z0, z1=None):
        pts = _cw([Q(0, v0), Q(L, v0), Q(L, v1), Q(0, v1)])
        if z1 is None:
            return blk(m, cont, pts, z0, top_pic, shade=sh, name='shelf')
        return sloped(m, cont, pts, _edge_index(pts, Q(0, v1), Q(L, v1)), z0, z1, top_pic, shade=sh, name='shelf')
    sh = cont.floor.shade if shade is None else shade
    low = goods_low or goods
    woodw = W(wood, units=(512, 512), shade=sh + 2, restart=True)
    gsh = sh + 2 if goods_shade is None else goods_shade
    gw = W(goods, units=goods_units, shade=gsh, restart=True)
    lw = W(low, units=goods_units, shade=gsh, restart=True)
    v = gap + back
    unit = piece(gap, v, top)
    out = [unit]
    ends = [(gap, v)]
    prev = unit
    steps = ((192, 4864, 5376), (256, 2304, 2816))[2 - tiers:] if tiers else ()
    for k, (d, z0, z1) in enumerate(steps):
        t = piece(v, v + d, z0, z1)
        m.style_between(t, prev, gw if prev is unit else lw)
        ends.append((v, v + d))
        out.append(t)
        prev = t
        v += d
    cont.set_wall(Q(0, v), Q(L, v), woodw if tiers else gw)
    for (v0, v1) in ends:
        cont.set_wall(Q(0, v0), Q(0, v1), woodw)
        cont.set_wall(Q(L, v0), Q(L, v1), woodw)
    cont.set_wall(Q(0, gap), Q(L, gap), woodw)
    return out


def shelf_bays(m, cont, a, b, bay=1024, pilaster=128, **kw):
    """shelf_run bays bay long along a wall from a to b, pilaster apart (the wall shows between them)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    n = max(1, int((L + pilaster) // (bay + pilaster)))
    bl = (L - pilaster * (n - 1)) / n
    out = []
    for i in range(n):
        u0 = i * (bl + pilaster)
        p0 = (int(round(a[0] + ux * u0)), int(round(a[1] + uy * u0)))
        p1 = (int(round(a[0] + ux * (u0 + bl))), int(round(a[1] + uy * (u0 + bl))))
        out += shelf_run(m, cont, p0, p1, **kw)
    return out


def octagon(cx, cy, r):
    """A regular 8-sided outline of radius r (Build orientation)."""
    pts = []
    for k in range(8):
        a = (k + 0.5) * math.pi / 4
        pts.append((int(round(cx + r * math.cos(a))), int(round(cy + r * math.sin(a)))))
    return _cw(pts)


def bin_gondola(m, cont, cx, cy, ang, L=1536, D=512, bins=4230, side=SHELF_WOOD, shade=None, top=None,
                spine=SHELF_TOP, bin_units=(512, 512)):
    """A gravity-bin island along ang (any angle): a row of bins each side, their tops sloped 3584 at the aisle
    -> 4608 at the middle (top: their loose-goods picture, default bins), and a spine 64 wide to 9216 between
    them (brief 4.1).  bin_units: the bins picture's world size on the spine (the fronts take 7/8 of its
    height); a 128-texel picture wants 768 to stay at 6 world units a texel.  Returns the sectors."""
    P = frame(cx, cy, ang)
    sh = cont.floor.shade if shade is None else shade
    hl, hd = L // 2, D // 2
    a = sloped(m, cont, _rr(P, -hl, -hd, hl, -32), 0, 3584, 4608, top or bins, shade=sh, name='gondola')
    sp = blk(m, cont, _rr(P, -hl, -32, hl, 32), 9216, spine, shade=sh, name='gondola')
    c = sloped(m, cont, _rr(P, -hl, 32, hl, hd), 2, 3584, 4608, top or bins, shade=sh, name='gondola')
    endw = W(side, units=(512, 512), shade=sh + 2, restart=True)
    m.style_between(a, sp, W(bins, units=bin_units, shade=sh + 2, restart=True))
    m.style_between(c, sp, W(bins, units=bin_units, shade=sh + 2, restart=True))
    face = W(bins, units=(bin_units[0], bin_units[1] * 7 // 8), shade=sh + 2, restart=True)
    cont.set_wall(P(-hl, -hd), P(hl, -hd), face)
    cont.set_wall(P(-hl, hd), P(hl, hd), face)
    for u in (-hl, hl):
        for (v0, v1) in ((-hd, -32), (-32, 32), (32, hd)):
            cont.set_wall(P(u, v0), P(u, v1), endw)
    return [a, sp, c]


def toppled_gondola(m, cont, cx, cy, ang, L=1536, D=448, bins=4230, side=SHELF_WOOD, shade=None):
    """A gondola knocked over: one block lying along ang, its top sloped across from 1024 (the spilled bins'
    side, v0) to 4096 (the back panel, v1), wood on top.  Returns the sector."""
    P = frame(cx, cy, ang)
    sh = cont.floor.shade if shade is None else shade
    hl = L // 2
    s = sloped(m, cont, _rr(P, -hl, -D, hl, D), 0, 1024, 4096, SHELF_TOP, shade=sh + 2, name='gondola_down')
    cont.set_wall(P(-hl, -D), P(hl, -D), W(bins, units=(512, 256), shade=sh + 4, restart=True))
    endw = W(side, units=(512, 512), shade=sh + 4, restart=True)
    cont.set_wall(P(-hl, -D), P(-hl, D), endw)
    cont.set_wall(P(hl, -D), P(hl, D), endw)
    cont.set_wall(P(-hl, D), P(hl, D), W(side, units=(512, 512), shade=sh + 6, restart=True))
    return [s]


# ---------------------------------------------------------------- street furniture
def dumpster(m, cont, x0, y0):
    body = blk(m, cont, G.rect(x0, y0, x0 + 1024, y0 + 576), 6656, 216)
    lid = sloped(m, cont, G.rect(x0 + 32, y0 + 32, x0 + 992, y0 + 544), 0, 7168, 7680, 216)
    return [body, lid]


def newsbox(m, cont, x0, y0):
    return [sloped(m, cont, G.rect(x0, y0, x0 + 192, y0 + 160), 0, 6400, 6656, 216)]


def lamp(m, cont, x, y, h=28672):
    s = blk(m, cont, G.rect(x - 24, y - 24, x + 24, y + 24), h, 216)
    m.sprite(x, y + 160, 4160, z=cont.floor.z - h + 256, cstat=S_WALL, xrepeat=16, yrepeat=8, ang=0,
             layer=cont.layer)
    return [s]


def phone_booth(m, cont, x0, y0):
    """Open payphone stand: back panel 384 x 64 @ 14336, phone wall sprite, translucent side glass, roof."""
    back = blk(m, cont, G.rect(x0, y0, x0 + 384, y0 + 64), 14336, 216)
    z = cont.floor.z
    m.sprite(x0 + 192, y0 - 1, 967, z=z - 6144, ang=1536, cstat=S_WALL | S_ONESIDED, xrepeat=32, yrepeat=32,
             layer=cont.layer)
    for xx in (x0 + 8, x0 + 376):
        m.sprite(xx, y0 - 192, 503, z=z, ang=0, cstat=S_WALL | S_TRANS | S_BLOCK, xrepeat=24, yrepeat=48,
                 layer=cont.layer)
    m.sprite(x0 + 192, y0 - 160, 216, z=z - 14336, cstat=S_FLOOR | S_ONESIDED | S_YFLIP, xrepeat=24, yrepeat=24,
             clipdist=0, layer=cont.layer)
    return [back]


def jersey_run(m, cont, x0, y0, L=4096):
    """Jersey barrier run along x: flank 96 sloped (1024 -> 4352 high), top 64 @ 5376, flank back down."""
    a = sloped(m, cont, G.rect(x0, y0, x0 + L, y0 + 96), 0, 1024, 4352, 241)
    t = blk(m, cont, G.rect(x0, y0 + 96, x0 + L, y0 + 160), 5376, 241)
    b = sloped(m, cont, G.rect(x0, y0 + 160, x0 + L, y0 + 256), 2, 1024, 4352, 241)
    return [a, t, b]


def fence_zone_split(m, cont, x0, y0, L=4096, h=12288, pic=913):
    """Chain-link fence: a 32-thick strip whose PARALLAX ceiling is the fence top; masked blocking fence on both
    long sides (a masked wall spans from the lower ceiling to the higher floor)."""
    f = m.sector(G.rect(x0, y0, x0 + L, y0 + 32), Surface(cont.floor.z, picnum=191),
                 Surface(cont.floor.z - h, picnum=T.SKY, stat=PARALLAX), layer=cont.layer)
    st = W(overpicnum=pic, cstat_add=W_MASKED | W_BLOCK)
    cont.set_wall((x0, y0), (x0 + L, y0), st)
    cont.set_wall((x0, y0 + 32), (x0 + L, y0 + 32), st)
    f.set_wall((x0, y0), (x0 + L, y0), st)
    f.set_wall((x0, y0 + 32), (x0 + L, y0 + 32), st)
    return [f]


def rubble(m, cont, x0, y0, pic=437):
    """Irregular sloped chunks round a 1536 x 1024 footprint (six triangles about a middle point)."""
    P = {'a': (x0, y0 + 512), 'b': (x0 + 448, y0), 'c': (x0 + 1088, y0 + 64), 'd': (x0 + 1536, y0 + 576),
         'e': (x0 + 1152, y0 + 1024), 'f': (x0 + 384, y0 + 960), 'm': (x0 + 704, y0 + 480)}
    tris = [('a', 'b', 'm', 2560), ('b', 'c', 'm', 3072), ('c', 'd', 'm', 2304),
            ('d', 'e', 'm', 1536), ('e', 'f', 'm', 2048), ('f', 'a', 'm', 1024)]
    return [sloped(m, cont, [P[p], P[q], P[r]], 0, 256, zt, pic) for p, q, r, zt in tris]


def billboard(m, cont, x0, y0, h=36864, pic=4160):
    a = blk(m, cont, G.rect(x0, y0, x0 + 64, y0 + 64), h, 216)
    b = blk(m, cont, G.rect(x0 + 1920, y0, x0 + 1984, y0 + 64), h, 216)
    cx = x0 + 1024
    z = cont.floor.z - h
    m.sprite(cx, y0 - 2, pic, z=z, ang=1536, cstat=S_WALL | S_ONESIDED, xrepeat=128, yrepeat=128, layer=cont.layer)
    m.sprite(cx, y0 + 66, pic, z=z, ang=512, cstat=S_WALL | S_ONESIDED, xrepeat=128, yrepeat=128, layer=cont.layer)
    m.sprite(cx, y0 - 128, 216, z=z, cstat=S_FLOOR | S_BLOCK, xrepeat=128, yrepeat=16, clipdist=0, layer=cont.layer)
    return [a, b]


def ac_unit(m, cont, x0, y0):
    b = blk(m, cont, G.rect(x0, y0, x0 + 768, y0 + 512), 4096, 216)
    f = blk(m, cont, G.rect(x0 + 192, y0 + 64, x0 + 576, y0 + 448), 5120, 216)
    return [b, f]


def water_tower(m, cont, x0, y0):
    """Roof water tower: 4 leg posts 64 (sectors) to the tank bottom 12288 up, tank = 8 wall sprites (r 512,
    8192 tall) + top and bottom floor sprites.  The legs get their own sky well above the tank."""
    z0 = cont.floor.z
    legs = []
    for (px, py) in ((x0, y0), (x0 + 832, y0), (x0, y0 + 832), (x0 + 832, y0 + 832)):
        legs.append(blk(m, cont, G.rect(px, py, px + 64, py + 64), 12288, 216, sky=min(cont.ceil.z, z0 - 40960)))
    cx, cy, r = x0 + 448, y0 + 448, 512
    zb = z0 - 12288
    for k in range(8):
        a = (k * 256 + 128) & 2047
        an = a * math.pi / 1024
        sx, sy = cx + r * math.cos(an) * 0.924, cy + r * math.sin(an) * 0.924
        m.sprite(int(sx), int(sy), 884, z=zb, ang=(a + 512) & 2047, cstat=S_WALL | S_ONESIDED, xrepeat=28,
                 yrepeat=128, layer=cont.layer)
    m.sprite(cx, cy, 884, z=zb - 8192, cstat=S_FLOOR | S_ONESIDED, xrepeat=64, yrepeat=64, clipdist=0,
             layer=cont.layer)
    m.sprite(cx, cy, 884, z=zb, cstat=S_FLOOR | S_ONESIDED | S_YFLIP, xrepeat=64, yrepeat=64, clipdist=0,
             layer=cont.layer)
    return legs


def fountain(m, cont, cx, cy, n=12):
    rim = blk(m, cont, G.regular_polygon(cx, cy, 1536, n), 2048, 241)
    water = m.sector(G.regular_polygon(cx, cy, 1408, n), Surface(cont.floor.z - 768, picnum=T.WATERTILE2),
                     prop_ceil(cont), layer=cont.layer)
    ped = blk(m, cont, G.regular_polygon(cx, cy, 384, n), 6144, 241)
    t2 = blk(m, cont, G.regular_polygon(cx, cy, 256, n), 8192, 241)
    t3 = blk(m, cont, G.regular_polygon(cx, cy, 128, n), 10240, 241)
    return [rim, water, ped, t2, t3]


# ---------------------------------------------------------------- buildings
def building(m, cont, x0, y0, Wd=4096, D=3072, height=49152, bays=6, facade=763, roof_pic=241, shade=8):
    """A street block you can see from above: an open raised sector with a real roof (brief 5.1).  Facade with
    recessed window bays (64 deep) on the street side (+y), parapet ring 128 thick 1024 above the roof,
    penthouse, AC unit.  Its own sky 40960 above the roof (no wall between two parallax ceilings)."""
    x1, y1 = x0 + Wd, y0 + D
    top = height
    sky = cont.floor.z - top - 40960
    pts = [(x0, y0), (x1, y0), (x1, y1)]
    pitch = Wd // bays
    for i in range(bays - 1, -1, -1):
        bx0 = x0 + i * pitch + 128
        bx1 = x0 + (i + 1) * pitch - 128
        pts += [(bx1, y1), (bx1, y1 - 64), (bx0, y1 - 64), (bx0, y1)]
    pts += [(x0, y1)]
    roof = blk(m, cont, G.rect(x0 + 128, y0 + 128, x1 - 128, y1 - 192), top, roof_pic, shade=shade, sky=sky,
               name='bldg_roof')
    parapet = blk(m, cont, pts, top + 1024, roof_pic, shade=shade, sky=sky, name='bldg_parapet')
    pent = blk(m, cont, G.rect(x0 + 512, y0 + 384, x0 + 1792, y0 + 1408), top + 16384, roof_pic, shade=shade,
               sky=sky)
    acb = blk(m, cont, G.rect(x1 - 1280, y0 + 512, x1 - 512, y0 + 1024), top + 4096, 216, shade=shade, sky=sky)
    acf = blk(m, cont, G.rect(x1 - 1088, y0 + 576, x1 - 704, y0 + 960), top + 5120, 216, shade=shade, sky=sky)
    fac = W(facade, units=(pitch, 1024), shade=shade)      # hangs from the parapet top
    for i in range(len(pts)):
        cont.set_wall(pts[i], pts[(i + 1) % len(pts)], fac)
    return [roof, parapet, pent, acb, acf]


def closed_tower(m, void, outline, height, facade=764, shade=12, roof_pic=241, units=1024):
    """A far-ring mass nobody sees from above (brief 5.1 step 3): a CLOSED sector (floor = ceiling = roof,
    PARALLAX ceiling) standing in an open void sector.  The renderer never enters it, and the void's wall
    into it draws a lower wall from the void floor up to the roof, with no sky clip.  Sprites inside it
    never draw: put roof clutter in the void."""
    z = void.floor.z - height
    t = m.sector(outline, Surface(z, picnum=roof_pic, shade=shade), Surface(z, picnum=T.SKY, stat=PARALLAX),
                 layer=void.layer, name='tower')
    m.style_between(void, t, W(facade, units=units, shade=shade))     # hangs from the roof line
    return [t]
