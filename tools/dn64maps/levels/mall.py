"""New episode, level 1: STARLIGHT MALL, section 1 (newep1.map).  Design: assets/newepisode/mall/DESIGN.md.

An abandoned two-storey mall.  Build v7 has no room over room, so the upper floor is a U of raised
galleries around the atrium: below each gallery the atrium sees a ground-floor shop front (a picture on
the gallery's base, with the slab's fascia set back 64 units above it and the railing on top).

Layout (x right/east, y down/south, Build units; 1 m ~ 390 units):

         north gallery (L2)  ---------------------------------
         |  escalator bay: two stopped escalators rise north   |
  west   |  to the north gallery                               |  east
  gallery|-----------------------------------------------------|  gallery
  (L2)   |  atrium under a pitched skylight (ridge north-south)|  (L2)
  TOY    |  planter, kiosk BIG BITE (secret on its roof), banners
  BUNKER |-----------------------------------------------------|
         entrance hall (drop ceiling): MEGAVOLT (grille) west, KICKZ east (stockroom, switch,
         shutter closet), restrooms door, glass entrance doors south to the plaza, garage gate SE

Heights (z grows down): ground 0, shop fronts up to -20480, gallery floor -24576, gallery ceiling and
skylight eaves -40960, ridge -55296, entrance hall ceiling -28672.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from mapkit import *  # noqa: E402,F401,F403
from mapkit.constructs import sky as open_sky  # noqa: E402

# ---------------------------------------------------------------------------------------- new tiles (mall)
FLOOR_CHK, FLOOR_CHK_D, FLOOR_BORDER = 22000, 22001, 22002
CEIL, CEIL_MISS, CEIL_STAIN, CEIL_LIGHT, CEIL_LIGHT_BROKEN, CEIL_CONC = 22010, 22011, 22012, 22013, 22014, 22015
PLASTER, STONE_PANEL, PILLAR, FASCIA, TRIM = 22020, 22021, 22022, 22023, 22024
WIN_LIT, WIN_DARK, SHUTTER, GRILLE, SERVICE_DOOR = 22025, 22026, 22027, 22028, 22029
SIGN_MEGAVOLT, SIGN_KICKZ, SIGN_TOY, SIGN_BIGBITE = 22040, 22041, 22042, 22043
BANNER, OUT_OF_BUSINESS, POSTER_SALE, DIRECTORY, SIGN_PARKING, SIGN_UPPER = 22044, 22045, 22046, 22047, 22048, 22049
AWNING_BAND, AWNING_TOP, KIOSK_WOOD, KIOSK_MENU, KIOSK_FRONT = 22060, 22061, 22062, 22063, 22064
PLANTER_SIDE, PLANTER_SOIL = 22070, 22071
RAILING, RAILING_TALL = 22080, 22081
ESC_STEPS, ESC_SIDE, ESC_LANDING = 22090, 22091, 22092
SKY_GLASS, SKY_BROKEN, BEAM = 22100, 22101, 22102
PLANT_BUSH, PLANT_TALL, VINES_LONG, VINES_SHORT = 22110, 22111, 22112, 22113
LITTER_PAPER, LITTER_CANS, SHARDS, LEAVES, PUDDLE = 22114, 22115, 22116, 22117, 22118
AFRAME, CART, MANNEQUIN = 22120, 22121, 22122
GARAGE_FLOOR, GARAGE_LINE, GARAGE_P1, GARAGE_PILLAR = 22130, 22131, 22132, 22133
FAC_SPIN, FAC_PHARMACY, FAC_DARK, FAC_FOODCOURT = 22140, 22141, 22142, 22143
FAC2_BRANDTS, FAC2_SHUTTER, FAC2_DARK, FAC_LIT = 22144, 22145, 22146, 22147

# ---------------------------------------------------------------------------------------- ROM tiles (by number)
SHELF_GOODS = 866        # store shelves with boxes
SHELF_EMPTY = 4196       # empty shelves
CONC_WALL = 466
TILE_FLOOR = 1205
CARPET = 4279
EXIT_SIGN = 961
RESTROOM_SIGN = 1040
EMPLOYEES_ONLY = 4607
COLA_MACHINE = 1215
SNACK_MACHINE = 1212
ATM = 867
PAYPHONE = 967
OUT_OF_ORDER = 1042
GRAND_OPENING = 4553
CLOCK = 1060
CONE = 978
TOILET = 569

# ---------------------------------------------------------------------------------------- dimensions
VX = 3200                # atrium (void) half width: x in [-VX, VX]
SW = 64                  # slab strip between the atrium and a gallery (fascia set back by SW)
LX = 4672                # outer (back) wall of the side galleries
VN, VS = -6144, 4096     # atrium north / south edges
LS = 3968                # south end of the galleries and strips (a column stands between them and the hall)
NL = -7616               # back wall of the north gallery
ESC = 1344               # escalator group half width (outer balustrades)
ESC_BOT = -2304          # bottom edge of the escalators
SKY_N = -2048            # north edge of the skylight (escalator bay north of it)

L2 = -24576              # gallery floor
L2C = -40960             # gallery ceiling = skylight eaves
STRIPF = -20480          # top of the ground-floor shop fronts (slab strip floor)
EAVES, RIDGE = L2C, -55296
BAYC = L2C               # escalator bay ceiling
HALL_N, HALL_S = VS, 9216
HALL_W, HALL_E = -3584, 4672
HALLC = -28672           # entrance hall (drop) ceiling

FAC_UNITS = (1280, 1280)  # one shop bay picture: 1280 wide, 1280 high


def gable_z(x):
    """Skylight ceiling z at x (ridge along x = 0, eaves at x = +-VX)."""
    t = (VX - abs(x)) / float(VX)
    return int(round(EAVES + (RIDGE - EAVES) * t))


def gable(x1, x2, pic, off=0, shade=0):
    """Ceiling Surface matching the skylight plane for a rect from x1 to x2 (same half), first wall = its
    west edge (edge 3 of rect())."""
    return Surface(gable_z(x1) + off, picnum=pic, shade=shade).slope_to((x2, 0), gable_z(x2) + off)


def wsprite(m, x, y, ang, pic, z, xr, yr, cstat=S_WALL | S_ONESIDED, **kw):
    """Wall-aligned sprite facing ang (its picture faces that way), bottom at z."""
    return m.sprite(x, y, pic, z=z, ang=ang, cstat=cstat, xrepeat=xr, yrepeat=yr, **kw)


def floor_sprite(m, x, y, pic, xr=32, yr=32, ang=0, **kw):
    return m.sprite(x, y, pic, z=None, z_offset=-8, cstat=S_FLOOR, xrepeat=xr, yrepeat=yr, ang=ang, **kw)


def ceiling_light(m, x, y, ceil_z, floor_z, floor_pic, pic=CEIL_LIGHT, shade=-8, floor_shade=0, size=512):
    return m.sector(rect(x, y, x + size, y + size), Surface(floor_z, picnum=floor_pic, shade=floor_shade),
                    Surface(ceil_z, picnum=pic, shade=shade))


def ceiling_hole(m, x, y, ceil_z, floor_z, floor_pic, depth=2048, floor_shade=0):
    """A missing ceiling tile: a dark recess above the drop ceiling."""
    return m.sector(rect(x, y, x + 512, y + 512), Surface(floor_z, picnum=floor_pic, shade=floor_shade),
                    Surface(ceil_z - depth, picnum=CEIL_CONC, shade=30), wall=W(CEIL_CONC, shade=30))


def planter(m, x1, y1, x2, y2, ceil, plants, floor_tex=FLOOR_CHK, container=None):
    """Concrete planter (too high to step on) with soil and plants.  ceil: z or a function (x1, x2) ->
    Surface for sectors under the skylight."""
    def c(a, b):
        return ceil(a, b) if callable(ceil) else Surface(ceil, picnum=CEIL)
    fw = 3 if callable(ceil) else 0
    rim = m.sector(rect(x1, y1, x2, y2), Surface(-5632, picnum=CEIL_CONC, shade=4), c(x1, x2),
                   wall=W(PLANTER_SIDE, units=(512, 352), restart=True), first_wall=fw, name='planter_rim')
    soil = m.sector(rect(x1 + 96, y1 + 96, x2 - 96, y2 - 96), Surface(-5120, picnum=PLANTER_SOIL, shade=6),
                    c(x1 + 96, x2 - 96), wall=W(PLANTER_SIDE, units=(512, 352)), first_wall=fw, name='planter_soil')
    if container is not None:
        m.style_between(container, rim, W(PLANTER_SIDE, units=(512, 352), restart=True))
    for (px, py, pic, size, flip) in plants:
        m.sprite(px, py, pic, z=None, xrepeat=size, yrepeat=size, cstat=S_XFLIP if flip else 0, shade=4)
    floor_sprite(m, x1 - 160, (y1 + y2) // 2, LEAVES, 28, 28, ang=300)
    return rim, soil


def build():
    m = Map('newep1', wall=W(PLASTER, units=1024), floor_tex=FLOOR_CHK, ceil_tex=CEIL)

    # ==================================================================================== the atrium
    # escalator bay (flat ceiling) north of the skylight
    # (west and east of the escalators, which fill the middle)
    bay_w = m.sector(rect(-VX, VN, -ESC, SKY_N), Surface(0, picnum=FLOOR_CHK), Surface(BAYC, picnum=CEIL, shade=6),
                     wall=W(BEAM, units=1024, shade=4), name='escalator_bay_w')
    bay_e = m.sector(rect(ESC, VN, VX, SKY_N), Surface(0, picnum=FLOOR_CHK), Surface(BAYC, picnum=CEIL, shade=6),
                     wall=W(BEAM, units=1024, shade=4), name='escalator_bay_e')
    # skylight: three columns (west half, ridge, east half) x five rows (bay, beam, bay, beam, bay)
    cols = [(-VX, -64, 'w'), (-64, 64, 'r'), (64, VX, 'e')]
    rows = [(SKY_N, -64, 'bay'), (-64, 64, 'beam'), (64, 1984, 'bay'), (1984, 2112, 'beam'), (2112, VS, 'bay')]
    sky = {}
    ridge_z = gable_z(64) + 1024
    for (x1, x2, cn) in cols:
        for ri, (y1, y2, kind) in enumerate(rows):
            if cn == 'r':
                ceil = Surface(ridge_z, picnum=BEAM, shade=6)
                fw = 0
            else:
                pic = BEAM if kind == 'beam' else (SKY_BROKEN if (cn, ri) in (('w', 2), ('e', 0)) else SKY_GLASS)
                ceil = gable(x1, x2, pic, off=2048 if kind == 'beam' else 0, shade=4 if kind == 'beam' else 0)
                fw = 3
            sky[(cn, ri)] = m.sector(rect(x1, y1, x2, y2), Surface(0, picnum=FLOOR_CHK), ceil, first_wall=fw,
                                     wall=W(BEAM, units=1024, shade=4), name='sky_%s%d' % (cn, ri))
    atrium = [bay_w, bay_e] + list(sky.values())
    atrium_rects = [(bay_w, (-VX, VN, -ESC, SKY_N)), (bay_e, (ESC, VN, VX, SKY_N))]
    for (x1, x2, cn) in cols:
        for ri, (y1, y2, kind) in enumerate(rows):
            atrium_rects.append((sky[(cn, ri)], (x1, y1, x2, y2)))

    # broken skylight panel open to the sky (west half, middle bay), puddle and shards below it
    hole = m.sector(rect(-2048, 640, -1536, 1152), Surface(0, picnum=FLOOR_CHK_D),
                    Surface(gable_z(-1536) - 1536, picnum=T.SKY), wall=W(BEAM, units=512, shade=8),
                    name='skylight_hole')
    open_sky(hole)
    floor_sprite(m, -1800, 900, PUDDLE, 48, 40)
    floor_sprite(m, -1500, 1250, SHARDS, 36, 36, ang=200)
    floor_sprite(m, -2150, 700, SHARDS, 28, 28, ang=900)

    # ==================================================================================== galleries (L2)
    gal_wall = W(PLASTER, units=1024, shade=6)
    fac2 = lambda pic: W(pic, units=FAC_UNITS, restart=True, cstat=W_ALIGNBOTTOM, shade=2)  # noqa: E731
    u = [  # (point, style of the edge from this point to the next)
        ((-LX, LS), fac2(FAC2_DARK)),            # west back wall, south part
        ((-LX, 1280), fac2(FAC2_SHUTTER)),
        ((-LX, 0), W(TRIM, units=512, shade=4)),  # TOY BUNKER front (windows and doorway link here)
        ((-LX, -3840), fac2(FAC2_SHUTTER)),
        ((-LX, NL), fac2(FAC2_BRANDTS)),          # north back wall
        ((-1280, NL), fac2(FAC2_DARK)),
        ((1280, NL), fac2(FAC2_BRANDTS)),
        ((LX, NL), fac2(FAC2_SHUTTER)),           # east back wall
        ((LX, -3840), fac2(FAC2_BRANDTS)),
        ((LX, -1280), fac2(FAC2_DARK)),
        ((LX, 1280), fac2(FAC2_SHUTTER)),
        ((LX, LS), gal_wall),                     # south end, east gallery
        ((VX + SW, LS), gal_wall),                # east railing edge
        ((VX + SW, VN - SW), gal_wall),
        ((ESC, VN - SW), gal_wall),
        ((ESC, VN), gal_wall),                    # escalator landings
        ((-ESC, VN), gal_wall),
        ((-ESC, VN - SW), gal_wall),
        ((-VX - SW, VN - SW), gal_wall),          # west railing edge
        ((-VX - SW, LS), gal_wall),               # south end, west gallery
    ]
    gallery = m.sector([p for p, _ in u], Surface(L2, picnum=FLOOR_CHK_D, shade=4), Surface(L2C, picnum=CEIL, shade=6),
                       wall=gal_wall, walls=dict((i, st) for i, (_, st) in enumerate(u)), name='gallery')
    # gallery lights
    for (lx, ly) in ((-4096, -5120), (-4096, -2048), (-4096, 1024), (3584, -5120), (3584, -2048), (3584, 1536),
                     (-2560, -7168), (2048, -7168), (-512, -7552)):
        ceiling_light(m, lx, ly, L2C, L2, FLOOR_CHK_D, floor_shade=4)
    # escalator landing plates on the north gallery
    m.sector(rect(-ESC, VN - 640, ESC, VN), Surface(L2, picnum=ESC_LANDING, shade=2), Surface(L2C, picnum=CEIL, shade=6),
             name='landing_top')

    # slab strips between the atrium and the galleries: shop fronts below (seen from the atrium),
    # fascia above, railing on the gallery edge.  The shop front pictures are world-aligned (one bay
    # every 1280 units from the atrium's corners) with xpanning, so the columns line up across sectors.
    strips = []

    def strip(side, a1, a2, face_pic, railing=True):
        if side == 'w':
            r = (-VX - SW, a1, -VX, a2)
        elif side == 'e':
            r = (VX, a1, VX + SW, a2)
        else:
            r = (a1, VN - SW, a2, VN)
        s = m.sector(rect(*r), Surface(STRIPF, picnum=CEIL_CONC, shade=8), Surface(L2C, picnum=CEIL, shade=6),
                     wall=W(FASCIA, units=1024, shade=4), name='strip_' + side)
        strips.append((s, side, r, face_pic, railing))
        return s

    for (y1, y2, pic) in ((VN, -3584, FAC_PHARMACY), (-3584, -1024, FAC_DARK), (-1024, 1536, FAC_LIT),
                          (1536, LS, FAC_SPIN)):
        strip('w', y1, y2, pic)
    for (y1, y2, pic) in ((VN, -3584, FAC_LIT), (-3584, -1024, FAC_SPIN), (-1024, 1536, FAC_DARK),
                          (1536, 2816, FAC_LIT), (2816, LS, FAC_PHARMACY)):
        # the railing is broken beside the kiosk (secret: jump onto its roof)
        strip('e', y1, y2, pic, railing=(y1 != 2816))
    strip('n', -VX - SW, -ESC, FAC_FOODCOURT)
    strip('n', ESC, VX + SW, FAC_LIT)

    for s, side, (x1, y1, x2, y2), pic, railing in strips:
        length = max(x2 - x1, y2 - y1)
        xr = max(1, int(round(length / 128.0)))
        if railing:
            masked(m, gallery, s, RAILING_TALL)
        m.style_between(s, gallery, W(FASCIA, xrepeat=xr, yrepeat=16, ypanning=0, shade=4))
        m.style_between(gallery, s, W(PLASTER, xrepeat=xr, yrepeat=16, ypanning=0))
        for a, (ax1, ay1, ax2, ay2) in atrium_rects:
            if side == 'w' and ax1 == -VX:
                lo, hi = max(ay1, y1), min(ay2, y2)
                u0 = (VS - hi) / 10.0          # wall runs north from its south end
            elif side == 'e' and ax2 == VX:
                lo, hi = max(ay1, y1), min(ay2, y2)
                u0 = (lo - VN) / 10.0          # wall runs south from its north end
            elif side == 'n' and ay1 == VN:
                lo, hi = max(ax1, x1), min(ax2, x2)
                u0 = (lo + VX) / 10.0          # wall runs east from its west end
            else:
                continue
            if hi <= lo:
                continue
            m.style_between(a, s, W(pic, units=FAC_UNITS, xpanning=int(round(u0)) % 128, shade=0))

    # ==================================================================================== escalators
    esc_ceil = Surface(BAYC, picnum=CEIL, shade=6)
    ramp_w = ramp(m, rect(-1216, VN, -64, ESC_BOT), edge=2, z_low=0, z_high=L2, ceil=esc_ceil, floor_tex=ESC_STEPS,
                  name='escalator_w')
    ramp_e = ramp(m, rect(64, VN, 1216, ESC_BOT), edge=2, z_low=0, z_high=L2, ceil=esc_ceil, floor_tex=ESC_STEPS,
                  name='escalator_e')
    rails = []
    for (x1, x2) in ((-ESC, -1216), (-64, 64), (1216, ESC)):
        rails.append(ramp(m, rect(x1, VN, x2, ESC_BOT), edge=2, z_low=-6144, z_high=L2 - 6144, ceil=esc_ceil,
                          floor_tex=TRIM, name='balustrade'))
    plate = m.sector(rect(-ESC, ESC_BOT, ESC, SKY_N), Surface(0, picnum=ESC_LANDING), Surface(BAYC, picnum=CEIL, shade=6),
                     name='landing_bottom')
    for r in rails:
        for bay in (bay_w, bay_e):
            m.style_between(bay, r, W(ESC_SIDE, units=(1024, 512), restart=True))
        m.style_between(plate, r, W(TRIM, units=512))
        m.style_between(gallery, r, W(TRIM, units=512))
        for e in (ramp_w, ramp_e):
            m.style_between(e, r, W(TRIM, units=(512, 384)))
    # the glazed gable end above the escalator bay
    for (x1, x2, cn) in cols:
        for nb in (bay_w, bay_e, plate):
            m.style_between(sky[(cn, 0)], nb, W(SKY_GLASS, units=(1024, 1024), shade=2))
    # stopped: OUT OF ORDER and cones at the bottom of the west one
    m.sprite(-640, -2180, OUT_OF_ORDER, z=None, xrepeat=22, yrepeat=22)
    m.sprite(-1000, -2120, CONE, z=None, xrepeat=20, yrepeat=20)
    m.sprite(-260, -2140, CONE, z=None, xrepeat=20, yrepeat=20, cstat=S_XFLIP)
    wsprite(m, 0, ESC_BOT + 64, 512, SIGN_UPPER, z=-18432, xr=32, yr=32)
    # escalator bay ceiling lights
    for (lx, ly, broken) in ((-2560, -4608, False), (2048, -4608, False), (-2560, -3072, True), (2048, -3072, False)):
        ceiling_light(m, lx, ly, BAYC, 0, FLOOR_CHK, pic=CEIL_LIGHT_BROKEN if broken else CEIL_LIGHT,
                      shade=4 if broken else -6)

    # ==================================================================================== atrium props
    # second planter (west, under the skylight)
    planter(m, -2816, -1536, -1792, -768, lambda a, b: gable(a, b, SKY_GLASS),
            [(-2560, -1200, PLANT_BUSH, 40, False), (-2100, -1100, PLANT_TALL, 36, True)], container=sky[('w', 0)])
    # kiosk BIG BITE: a solid booth whose canopy roof is a secret (jump down from the east gallery)
    kx1, ky1, kx2, ky2 = 1792, 2560, 2816, 3584
    kiosk = m.sector(rect(kx1, ky1, kx2, ky2), Surface(-16384, picnum=AWNING_TOP, shade=2), gable(kx1, kx2, SKY_GLASS),
                     first_wall=3, wall=W(KIOSK_FRONT, units=(1024, 1024)), name='kiosk')
    m.style_between(sky[('e', 4)], kiosk, W(KIOSK_FRONT, units=(1024, 1024), restart=True))
    secret(kiosk)
    item(m, (kx1 + kx2) // 2, 3072, T.SHIELD)
    # awning band around the roof edge (two sprites per side), sign on top
    kcx = (kx1 + kx2) // 2
    for (cx, cy, ang, horiz) in ((kcx, ky2 + 40, 512, True), (kcx, ky1 - 40, 1536, True),
                                 (kx1 - 40, 3072, 1024, False), (kx2 + 40, 3072, 0, False)):
        for d in (-288, 288):
            x, y = (cx + d, cy) if horiz else (cx, cy + d)
            wsprite(m, x, y, ang, AWNING_BAND, z=-14336, xr=36, yr=32, cstat=S_WALL)
    wsprite(m, kcx, ky2 + 48, 512, SIGN_BIGBITE, z=-18688, xr=24, yr=24)
    wsprite(m, kx1 - 48, 3072, 1024, SIGN_BIGBITE, z=-18688, xr=24, yr=24)
    # banners hanging from the skylight beams (two one-sided sprites back to back)
    for (bx, by) in ((-1700, -1024), (1800, 1300)):
        wsprite(m, bx, by + 2, 512, BANNER, z=-26624, xr=36, yr=36)
        wsprite(m, bx, by - 2, 1536, BANNER, z=-26624, xr=36, yr=36)
    # vines hanging from the galleries over the shop fronts
    for (y, pic) in ((-4900, VINES_LONG), (-3300, VINES_SHORT), (-2500, VINES_LONG), (-700, VINES_LONG),
                     (400, VINES_SHORT), (1100, VINES_LONG), (2600, VINES_SHORT), (3400, VINES_LONG)):
        h = 768 if pic == VINES_LONG else 384
        wsprite(m, -VX + 6, y, 0, pic, z=L2 + h * 16, xr=24, yr=24, cstat=S_WALL)
    for (y, pic) in ((-5200, VINES_SHORT), (-4100, VINES_LONG), (-1800, VINES_LONG), (-300, VINES_SHORT),
                     (1700, VINES_LONG), (3700, VINES_SHORT)):
        h = 768 if pic == VINES_LONG else 384
        wsprite(m, VX - 6, y, 1024, pic, z=L2 + h * 16, xr=24, yr=24, cstat=S_WALL)
    for (x, pic) in ((-2600, VINES_LONG), (-1900, VINES_SHORT), (1900, VINES_LONG), (2700, VINES_SHORT)):
        h = 768 if pic == VINES_LONG else 384
        wsprite(m, x, VN + 6, 512, pic, z=L2 + h * 16, xr=24, yr=24, cstat=S_WALL)
    # fallen A-frame sign, shopping cart, litter
    m.sprite(300, 1800, AFRAME, z=None, xrepeat=22, yrepeat=22, ang=1700)
    m.sprite(-600, 3300, CART, z=None, xrepeat=22, yrepeat=22, cstat=S_XFLIP)
    for (x, y, pic, s, a) in ((600, 2300, LITTER_PAPER, 30, 100), (-300, 1300, LITTER_CANS, 28, 600),
                              (1200, -400, LITTER_PAPER, 28, 1500), (-1200, -2800, LITTER_CANS, 26, 300),
                              (2400, -1600, LEAVES, 30, 900), (-2700, 2900, LEAVES, 34, 1200),
                              (1300, 3900, LITTER_PAPER, 30, 800), (2800, 1900, LITTER_CANS, 26, 1800),
                              (-2900, -400, LEAVES, 30, 400), (2000, -5200, LITTER_PAPER, 28, 1100)):
        floor_sprite(m, x, y, pic, s, s, ang=a)

    # ==================================================================================== TOY BUNKER (L2 west)
    tb = m.sector(rect(-7232, -3840, -4736, 0), Surface(L2, picnum=CARPET, shade=4), Surface(L2C, picnum=CEIL, shade=4),
                  wall=W(SHELF_GOODS, units=(1024, 1024), shade=2), name='toy_bunker')
    ceiling_light(m, -6144, -2560, L2C, L2, CARPET, floor_shade=4)
    ceiling_light(m, -6144, -1024, L2C, L2, CARPET, floor_shade=4, pic=CEIL_LIGHT_BROKEN, shade=4)
    window(m, rect(-4736, -3712, -4672, -2432), sill_z=L2 - 2048, top_z=L2 - 11520, name='tb_window1',
           wall=W(TRIM, units=512))
    m.sector(rect(-4736, -2304, -4672, -1536), Surface(L2, picnum=CARPET), Surface(L2 - 11520, picnum=TRIM),
             wall=W(TRIM, units=512), name='tb_door')
    window(m, rect(-4736, -1408, -4672, -128), sill_z=L2 - 2048, top_z=L2 - 11520, name='tb_window2',
           wall=W(TRIM, units=512))
    wsprite(m, -LX + 6, -1920, 0, SIGN_TOY, z=-36224, xr=28, yr=18)
    enemy(m, -6000, -1900, T.LIZTROOP, ang=0)
    item(m, -6800, -3400, T.FIRSTAID)
    item(m, -6800, -400, T.AMMO)

    # ==================================================================================== entrance hall
    hall = m.sector(rect(HALL_W, HALL_N, HALL_E, HALL_S), Surface(0, picnum=FLOOR_CHK_D, shade=6),
                    Surface(HALLC, picnum=CEIL, shade=6), wall=W(STONE_PANEL, units=1024, shade=6), name='hall')
    for a in atrium:
        m.style_between(a, hall, W(PLASTER, units=1024, shade=4))
    # the column between the hall, the west gallery's end and the atrium
    hall.set_wall((HALL_W, HALL_N), (-VX, HALL_N), W(PILLAR, units=(512, 1024)))
    # drop ceiling: lights, a broken one, missing tiles (dark recesses), stained tiles
    for (lx, ly) in ((-2560, 6144), (1536, 6144), (-512, 8192), (2560, 8192)):
        ceiling_light(m, lx, ly, HALLC, 0, FLOOR_CHK_D, floor_shade=6)
    ceiling_light(m, -512, 4608, HALLC, 0, FLOOR_CHK_D, pic=CEIL_LIGHT_BROKEN, shade=6, floor_shade=6)
    for (hx, hy) in ((-1024, 5120), (0, 4608), (512, 5120), (512, 6656)):
        ceiling_hole(m, hx, hy, HALLC, 0, FLOOR_CHK_D, floor_shade=6)
    for (sx, sy) in ((1024, 6656), (-2048, 7680)):
        m.sector(rect(sx, sy, sx + 512, sy + 512), Surface(0, picnum=FLOOR_CHK_D, shade=6),
                 Surface(HALLC, picnum=CEIL_STAIN, shade=6))
    # planter in front of MEGAVOLT (the reference view)
    planter(m, -2688, 4864, -1408, 5632, HALLC, [(-2350, 5150, PLANT_BUSH, 44, False),
                                                  (-1750, 5300, PLANT_BUSH, 40, True),
                                                  (-2050, 5050, PLANT_TALL, 36, False)], container=hall)
    m.sprite(-1250, 5800, T.RUBBERCAN, z=None, xrepeat=24, yrepeat=24)
    # mall directory board
    board = m.sector(rect(1280, 7552, 1664, 7680), Surface(-12288, picnum=TRIM), Surface(HALLC, picnum=CEIL, shade=6),
                     name='directory')
    m.style_between(hall, board, W(DIRECTORY, units=(384, 768), restart=True))

    # MEGAVOLT (closed: grille, dark empty shop behind it)
    mv = m.sector(rect(-6144, 4352, HALL_W, 7424), Surface(0, picnum=FLOOR_CHK_D, shade=12),
                  Surface(-14336, picnum=CEIL_MISS, shade=14), wall=W(SHELF_EMPTY, units=(1024, 896), shade=10),
                  name='megavolt')
    masked(m, hall, mv, GRILLE)
    m.style_between(hall, mv, W(STONE_PANEL, units=512, shade=6))
    m.style_between(mv, hall, W(STONE_PANEL, units=1024, shade=16))
    wsprite(m, HALL_W + 6, 5632, 0, SIGN_MEGAVOLT, z=-14848, xr=44, yr=44)
    wsprite(m, HALL_W + 48, 6300, 0, OUT_OF_BUSINESS, z=-2048, xr=34, yr=34)
    for (x, y) in ((-5000, 5200), (-5600, 6600), (-4300, 6900)):
        m.sprite(x, y, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=10)
    m.sprite(-4600, 5800, CART, z=None, xrepeat=22, yrepeat=22, shade=10)
    floor_sprite(m, -4200, 5000, LITTER_PAPER, 30, 30, ang=300, shade=10)

    # restrooms: header, service door, small room
    hall_hdr = m.sector(rect(HALL_W - 64, 8064, HALL_W, 8576), Surface(0, picnum=FLOOR_CHK_D, shade=6),
             Surface(-16384, picnum=TRIM), wall=W(TRIM, units=512), name='wc_header')
    wcd = door(m, rect(HALL_W - 192, 8064, HALL_W - 64, 8576), floor_z=0, tex=SERVICE_DOOR, track=T.DOORTRACK,
               name='wc_door')
    wc = m.sector(rect(-5120, 7680, HALL_W - 192, 9088), Surface(0, picnum=TILE_FLOOR, shade=10),
                  Surface(-16384, picnum=CEIL_STAIN, shade=10), wall=W(T.TILED_WALL, units=1024, shade=10),
                  name='restrooms')
    for nb in (wc, hall_hdr):
        m.style_between(nb, wcd, W(SERVICE_DOOR, units=(512, 1024)))
    wsprite(m, HALL_W + 6, 7860, 0, RESTROOM_SIGN, z=-11264, xr=32, yr=32)
    m.sprite(-4900, 8800, TOILET, z=None, xrepeat=32, yrepeat=32, ang=0)
    item(m, -4400, 7950, T.FIRSTAID)
    wsprite(m, -5120 + 6, 8300, 0, T.FIREEXT, z=-4096, xr=32, yr=32)

    # south wall: vending machines, glass entrance doors, ATM, payphone, EXIT sign
    wsprite(m, -3300, HALL_S - 24, 1536, COLA_MACHINE, z=None, xr=20, yr=22, cstat=S_WALL | S_ONESIDED | S_BLOCK)
    wsprite(m, -2880, HALL_S - 24, 1536, SNACK_MACHINE, z=None, xr=20, yr=22, cstat=S_WALL | S_ONESIDED | S_BLOCK)
    for (x1, x2) in ((-2560, -1664), (-1536, -640), (-512, 384), (512, 1408)):
        window(m, rect(x1, HALL_S, x2, HALL_S + 64), sill_z=0, top_z=-16384, wall=W(TRIM, units=512), name='entrance')
    wsprite(m, -576, HALL_S - 6, 1536, EXIT_SIGN, z=-17408, xr=32, yr=32)
    wsprite(m, 2112, HALL_S - 6, 1536, ATM, z=-3584, xr=24, yr=24)
    wsprite(m, 1792, HALL_S - 6, 1536, PAYPHONE, z=-3072, xr=24, yr=24)
    wsprite(m, -3392, HALL_N + 6, 512, GRAND_OPENING, z=-6144, xr=24, yr=24)
    wsprite(m, -3392, HALL_N + 6, 512, CLOCK, z=-17408, xr=24, yr=24)
    wsprite(m, HALL_W + 6, 8900, 0, T.FIREEXT, z=-4096, xr=32, yr=32)
    floor_sprite(m, -1000, 8900, SHARDS, 30, 30, ang=500)
    floor_sprite(m, 400, 7600, LITTER_PAPER, 30, 30, ang=1300)
    floor_sprite(m, -2900, 7900, LITTER_CANS, 28, 28, ang=200)
    floor_sprite(m, 2900, 5000, LEAVES, 30, 30, ang=700)
    m.sprite(3600, 8400, CART, z=None, xrepeat=22, yrepeat=22)

    # plaza outside the glass doors (open sky, not part of the route yet)
    plaza = m.sector(rect(HALL_W, HALL_S + 64, 2560, 12288), Surface(0, picnum=T.CONCRETE, shade=0),
                     Surface(-32768, picnum=T.SKY), wall=W(T.BRICK, units=512), name='plaza')
    open_sky(plaza)
    m.sprite(-2400, 11600, T.TREE2, z=None, xrepeat=48, yrepeat=48)
    m.sprite(1400, 11700, T.TREE1, z=None, xrepeat=48, yrepeat=48)

    # KICKZ (open shop: windows, doorway, stockroom with a switch, shutter closet with the shotgun)
    kz = m.sector(rect(HALL_E + 64, 4864, 7744, 8448), Surface(0, picnum=TILE_FLOOR, shade=0),
                  Surface(-16384, picnum=CEIL, shade=0), wall=W(SHELF_GOODS, units=(1024, 1024), shade=0), name='kickz')
    for (lx, ly) in ((5632, 5632), (6656, 7168)):
        ceiling_light(m, lx, ly, -16384, 0, TILE_FLOOR, shade=-10)
    window(m, rect(HALL_E, 5248, HALL_E + 64, 6272), sill_z=-2048, top_z=-14336, wall=W(TRIM, units=512), name='kz_window1')
    m.sector(rect(HALL_E, 6400, HALL_E + 64, 7040), Surface(0, picnum=TILE_FLOOR), Surface(-14336, picnum=TRIM),
             wall=W(TRIM, units=512), name='kz_door')
    window(m, rect(HALL_E, 7168, HALL_E + 64, 8064), sill_z=-2048, top_z=-14336, wall=W(TRIM, units=512), name='kz_window2')
    wsprite(m, HALL_E - 6, 6656, 1024, SIGN_KICKZ, z=-15360, xr=32, yr=32)
    wsprite(m, HALL_E - 6, 4700, 1024, POSTER_SALE, z=-4608, xr=24, yr=24)
    for (x, y) in ((5100, 5600), (5100, 7700)):
        m.sprite(x, y, MANNEQUIN, z=None, xrepeat=24, yrepeat=24, ang=1024)
    enemy(m, 6300, 6000, T.LIZTROOP, ang=1024)
    item(m, 7200, 8100, T.AMMO)
    # stockroom
    std = door(m, rect(7744, 6272, 7872, 7040), floor_z=0, tex=T.DOORTILE14, name='kz_stock_door')
    st = m.sector(rect(7872, 5632, 9216, 7680), Surface(0, picnum=T.CONCRETE, shade=12),
                  Surface(-16384, picnum=CEIL_CONC, shade=12), wall=W(CONC_WALL, units=1024, shade=12), name='kz_stock')
    for nb in (kz, st):
        m.style_between(nb, std, W(T.DOORTILE14, units=(768, 1024)))
    wsprite(m, 7744 - 6, 7300, 1024, EMPLOYEES_ONLY, z=-9216, xr=24, yr=24)
    ch = new_channel()
    switch(m, (7872, 5632), (9216, 5632), ch, z=-7168, picnum=T.DIPSWITCH, t=0.3)
    shd = door(m, rect(8320, 7680, 9088, 7808), floor_z=0, tex=SHUTTER, channel=ch, autoclose=None, name='kz_shutter')
    closet = m.sector(rect(8320, 7808, 9088, 8448), Surface(0, picnum=T.CONCRETE, shade=16), Surface(-12288, picnum=CEIL_CONC, shade=16),
             wall=W(CONC_WALL, units=1024, shade=16), name='kz_closet')
    for nb in (st, closet):
        m.style_between(nb, shd, W(SHUTTER, units=(768, 768)))
    item(m, 8560, 8150, T.SHOTGUNSPRITE)
    item(m, 8860, 8150, T.SHOTGUNAMMO)
    item(m, 8700, 8300, T.SHOTGUNAMMO)
    enemy(m, 8700, 6600, T.LIZTROOP, ang=1024)

    # garage access: vestibule, closed gate, ramp down to the dark garage (P1)
    gv = m.sector(rect(2688, HALL_S, HALL_E, 10752), Surface(0, picnum=GARAGE_FLOOR, shade=10),
                  Surface(-16384, picnum=CEIL_CONC, shade=10), wall=W(CONC_WALL, units=1024, shade=10), name='garage_vest')
    gr = ramp(m, rect(HALL_E, 9472, 7680, 10496), edge=3, z_low=0, z_high=8192, ceil=None, floor_tex=GARAGE_LINE,
              ceil_slope=(-16384, -8192), wall=W(GARAGE_PILLAR, units=1024, shade=18), name='garage_ramp')
    gr.floor.shade = 12
    masked(m, gv, gr, GRILLE)
    m.style_between(gv, gr, W(CONC_WALL, units=1024, shade=10))
    wsprite(m, 3680, HALL_S - 6, 1536, SIGN_PARKING, z=-17408, xr=32, yr=32)
    gar = m.sector(rect(7680, 8960, 9728, 11264), Surface(8192, picnum=GARAGE_FLOOR, shade=14),
                   Surface(-9216, picnum=CEIL_CONC, shade=16), wall=W(GARAGE_PILLAR, units=1024, shade=14),
                   holes=[rect(8448, 9600, 8704, 9856)], name='garage')
    ceiling_light(m, 8960, 9984, -9216, 8192, GARAGE_FLOOR, shade=0, floor_shade=10)
    gar.set_wall((9728, 8960), (9728, 11264), W(GARAGE_P1, units=(2048, 1024), shade=10))

    # ==================================================================================== fight and items
    enemy(m, -600, 1200, T.PIGCOP, ang=512)
    enemy(m, 2300, -3600, T.PIGCOP, ang=512)
    enemy(m, 2300, -6900, T.PIGCOP, ang=512)
    enemy(m, 3900, -2000, T.LIZTROOP, ang=1024)
    item(m, -400, 7000, T.AMMO)
    item(m, -2200, -6900, T.AMMO)
    item(m, 2200, -400, T.FIRSTAID)
    item(m, 300, -7000, T.HEAVYHBOMB)

    # ==================================================================================== starts
    m.start(-1024, 8448, ang=1536)
    for x in (-512, 0, 512):
        m.coop_start(x, 8448, ang=1536)
    for (x, y, a) in ((-1200, -1000, 0), (2000, -4000, 1024), (-3900, -5000, 512), (3900, 3000, 1536),
                      (0, 6000, 1536), (6200, 7600, 1024), (-6000, -3200, 0), (0, -6900, 512)):
        m.dm_start(x, y, ang=a)

    m.sky_colors((86, 98, 122), (176, 180, 186))
    return m


if __name__ == '__main__':
    mm = build()
    mm.validate()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
    os.makedirs(out, exist_ok=True)
    mm.preview(os.path.join(out, 'newep1.png'))
