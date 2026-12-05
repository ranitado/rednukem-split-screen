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
from .builder import PARALLAX, RELATIVE, S_BLOCK, S_FLOOR, S_ONESIDED, S_TRANS, S_WALL, S_YFLIP, \
    Surface, W, W_BLOCK, W_MASKED, W_YFLIP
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
