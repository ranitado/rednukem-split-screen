"""STARLIGHT MALL overhaul, round 5: the laundromat's sign pylon, its dryers and a notice, a steel stair rail.
Original and procedural (no ROM pixels), lettering only, aged; through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_shops import blur, rr_mask, circ  # noqa: F401
from tex_remake import (YX, up, nz, wash, tint, desat, streaks, stains, rust_runs, ragged, edge_of, screws, bevel,
                        noise_rgb, _dirt_soft)
from tex_remake import _vinyl, hard_alpha, _crack_star


# =====================================================================================
# 22664 the laundromat's sign pylon: painted sheet metal, seen from the street
# =====================================================================================

@tex(22664, 'laundry_pylon')
def laundry_pylon():
    """The face of the laundromat's sign pylon, 64x128, seamless up and down (mapped about 12 units a texel over
    the whole 768-wide face): sheet-metal panels painted a faded pale teal over grey primer, a standing seam at a
    quarter and three quarters, rivet rows along the seams; at both sides the pier's edges, a folded steel corner
    angle catching the light on the left and in shadow on the right, so the column reads as a pier, not a slab;
    the paint chipped to primer and rust in patches (most round the rivets and at the edges), rust runs down from
    the rivets, rain streaks, soot."""
    w, h = 64, 128
    rng = R(664)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (118, 134, 128)), (1, (140, 156, 148))], 6, 3, cy=12))
    c.mul(0.93 + 0.12 * nz(c, 3, 2, rng, cy=8))                              # panels faded unevenly
    # the standing seams: a raised fold, lit on its left, a shadow to its right
    for sx in (16.0, 48.0):
        c.over((168, 180, 172), c.mask().rect(sx - 0.8, 0, sx, h).arr() * 0.7)
        c.over((60, 66, 64), c.mask().rect(sx, 0, sx + 0.9, h).arr() * 0.8)
        c.mul(0.9, c.mask().rect(sx + 0.9, 0, sx + 2.4, h).arr())
    # horizontal panel joints every 64 (seamless), a lap with a shadow under it
    for jy in (0.0, 64.0):
        c.over((70, 76, 74), c.mask().rect(0, jy, w, jy + 0.8).arr() * 0.8)
        c.mul(1.08, c.mask().rect(0, jy + 0.8, w, jy + 1.8).arr())
    # chips: paint gone to grey primer, rust in the middle of the bigger ones
    chips = stretch(nz(c, 14, 3, rng), 0.68, 0.74)
    edgeish = np.clip(1 - np.minimum(X, w - X) / 10.0, 0, 1)
    chips = np.clip(chips + 0.5 * edgeish * (nz(c, 22, 2, rng) > 0.6), 0, 1)
    c.over((128, 126, 120), chips)
    c.over((112, 66, 40), chips * (nz(c, 30, 2, rng) > 0.55) * 0.8)
    # rivets along the seams and the corners, rust running down from them
    pts = []
    for sx in (13.5, 18.5, 45.5, 50.5, 5.5, 58.5):
        for ry in range(4, h, 16):
            pts.append((sx, ry + (2 if sx in (5.5, 58.5) else 0)))
    screws(c, pts, (90, 96, 92), 0.55)
    rust_runs(c, rng, pts[::2], length=14, k=0.45, width=0.7)
    # the pier's edges: a steel corner angle on each side
    c.over(noise_rgb(c, rng, [(0, (92, 98, 96)), (1, (110, 116, 112))], 20, 2), c.mask().rect(0, 0, 3.5, h).arr())
    c.mul(1.25, c.mask().rect(0, 0, 1.2, h).arr())                          # lit
    c.over(noise_rgb(c, rng, [(0, (48, 52, 52)), (1, (62, 66, 64))], 20, 2), c.mask().rect(w - 3.5, 0, w, h).arr())
    c.mul(0.7, c.mask().rect(w - 1.2, 0, w, h).arr())                      # in shadow
    c.over((0, 0, 0), c.mask().rect(3.5, 0, 4.5, h).arr() * 0.25)
    c.over((0, 0, 0), c.mask().rect(w - 4.5, 0, w - 3.5, h).arr() * 0.35)
    # weather: rain streaks and soot down the face
    streaks(c, rng, 0.38, 40, colour=(0.6, 0.6, 0.58))
    wash(c, 0.1 * stretch(nz(c, 4, 2, rng, cy=10), 0.3, 0.9), (70, 70, 68))
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


# =====================================================================================
# 22665 the laundromat's stacked dryers (the washers are 22662's neighbour, 22661)
# =====================================================================================

@tex(22665, 'dryer_row')
def dryer_row():
    """Two coin dryers side by side, 64x64 (each 32 wide; stacked two high on the wall by the mapping): almond
    enamel cabinets gone yellow-grey, a brushed control strip at the top with a coin slide and a dead red
    timer window, a big square-cornered door with a smoked glass porthole set high, the drum's dark louvres
    behind it, a chrome latch; a lint-screen slot below the door, a kick plate at the foot; one door left hanging
    open showing the empty drum; dents, rust at the foot, grime round the handles, an OUT OF ORDER strip of tape
    across the right one's coin slide."""
    w = h = 64
    rng = R(665)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (160, 150, 124)), (1, (178, 168, 140))], 6, 3))
    for x0 in (0.0, 32.0):
        c.over((52, 48, 42), c.mask().rect(x0 + 31.2, 0, x0 + 32, h).arr())          # the gap between cabinets
        c.mul(1.08, c.mask().rect(x0, 0, x0 + 1.0, h).arr())
        # the control strip: brushed steel, a coin slide, the timer window
        strip = c.mask().rect(x0 + 1.5, 2.0, x0 + 30.0, 10.0).arr()
        c.over(noise_rgb(c, rng, [(0, (124, 124, 120)), (1, (146, 146, 140))], 30, 2, cy=2), strip)
        bevel(c, x0 + 1.5, 2.0, x0 + 30.0, 10.0, 0.22)
        c.over((60, 20, 18), c.mask().rect(x0 + 4.0, 4.0, x0 + 10.0, 7.6).arr())          # the dead timer
        c.over((90, 40, 34), c.mask().rect(x0 + 4.0, 4.0, x0 + 10.0, 4.8).arr() * 0.6)
        slide = c.mask().rect(x0 + 14.0, 4.4, x0 + 27.0, 7.4).arr()
        c.over((96, 96, 92), slide)
        bevel(c, x0 + 14.0, 4.4, x0 + 27.0, 7.4, 0.3)
        for k in range(3):
            c.over((40, 40, 38), c.mask().rect(x0 + 15.5 + k * 3.8, 5.3, x0 + 17.6 + k * 3.8, 6.5).arr())  # coin slots
        if x0 == 32.0:
            tape = c.mask().poly([(x0 + 12.0, 3.4), (x0 + 29.0, 5.6), (x0 + 28.6, 8.0), (x0 + 11.6, 5.8)]).arr()
            c.over((196, 186, 150), tape * 0.95)
            c.over((120, 40, 36), c.mask().rect(x0 + 15.0, 5.0, x0 + 26.0, 5.8).arr() * tape * 0.7)   # the scrawl
        c.over((0, 0, 0), c.mask().rect(x0 + 1.5, 10.0, x0 + 30.0, 11.0).arr() * 0.3)
        # the door: a square-cornered frame, a smoked porthole high in it
        bx0, by0, bx1, by1 = x0 + 3.5, 13.0, x0 + 28.5, 44.0
        door = rr_mask(c, bx0, by0, bx1, by1, 3.0) if callable(rr_mask) else c.mask().rect(bx0, by0, bx1, by1).arr()
        c.over((0, 0, 0), blur(np.roll(np.roll(door, c.ss, 0), c.ss // 2, 1), 3) * (1 - door) * 0.3)
        cx, cy = x0 + 16.0, 26.0
        if x0 == 0.0:
            c.over(ramp(np.clip((Y - by0) / (by1 - by0), 0, 1), [(0, (170, 160, 134)), (1, (138, 130, 108))]), door)
            bevel(c, bx0, by0, bx1, by1, 0.25)
            ring = c.mask().circle(cx, cy, 9.0).arr()
            c.over((150, 150, 146), ring)
            glass = c.mask().circle(cx, cy, 7.4).arr()
            c.over((30, 30, 34), glass)
            louv = (np.floor((Y - cy) * 1.2) % 2 == 0).astype(float)
            c.over((46, 46, 50), glass * louv * np.clip(1 - ((X - cx) ** 2 + (Y - cy) ** 2) / 50.0, 0, 1) * 0.7)
            c.over((120, 124, 130), glass * np.clip(1 - np.abs((X - cx) + (Y - cy) + 4) / 1.4, 0, 1) * 0.35)  # glint
            c.over((150, 150, 146), c.mask().rect(bx1 - 4.0, 30.0, bx1 - 2.0, 36.0).arr())             # the latch
            c.over((70, 64, 54), c.mask().rect(bx1 - 4.0, 30.0, bx1 - 2.0, 36.0).arr() * 0.4 * (nz(c, 30, 2, rng) > 0.5))
        else:
            # the door hanging open on its hinge: the empty drum's mouth, the door's edge seen end on at the left
            c.over((96, 92, 80), door)
            mouth = c.mask().circle(cx + 1.0, cy + 1.0, 9.6).arr()
            c.over((20, 20, 22), mouth)
            holes = ((np.round(X * 0.9) % 2 == 0) & (np.round(Y * 0.9) % 2 == 0)).astype(float)
            c.over((40, 40, 44), mouth * holes * np.clip(1 - ((X - cx) ** 2 + (Y - cy) ** 2) / 70.0, 0, 1) * 0.8)
            leaf = c.mask().poly([(bx0 - 2.0, by0 + 1.0), (bx0 + 3.0, by0 + 4.0), (bx0 + 3.0, by1 - 3.0),
                                  (bx0 - 2.0, by1 + 1.0)]).arr()
            c.over((150, 142, 118), leaf)
            c.over((40, 40, 44), c.mask().circle(bx0 + 0.6, cy, 3.0).arr() * leaf * 0.8)          # its porthole, end on
        # the lint screen slot and the kick plate
        c.over((52, 50, 46), c.mask().rect(x0 + 8.0, 47.0, x0 + 24.0, 49.0).arr())
        c.over((120, 114, 96), c.mask().rect(x0 + 8.0, 46.4, x0 + 24.0, 47.0).arr() * 0.8)
        kick = c.mask().rect(x0 + 1.0, 56.0, x0 + 31.0, h).arr()
        c.over((98, 94, 84), kick)
        c.over((104, 64, 40), kick * (nz(c, 24, 2, rng) > 0.55) * 0.7)
        c.over((0, 0, 0), c.mask().rect(x0 + 1.0, 55.4, x0 + 31.0, 56.0).arr() * 0.4)
    # dents and grime
    c.mul(1 - 0.12 * stretch(nz(c, 18, 2, rng), 0.7, 0.8))
    c.over((84, 76, 60), stretch(nz(c, 6, 3, rng), 0.5, 0.85) * 0.25)
    c.over((92, 58, 36), np.clip((Y - 50) / 14, 0, 1) * (nz(c, 16, 3, rng) > 0.5) * 0.4)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


# =====================================================================================
# 22666 a painted notice board inside the laundromat
# =====================================================================================

@tex(22666, 'laundry_prices', kind='sign')
def laundry_prices():
    """The laundromat's price board, 64x32: a painted plywood panel gone grey-cream, two lines of hand-painted
    dark red letters, WASH 75 and DRY 25 (cents), the paint faded and flaking; a darker frame
    strip, screws at the corners with rust runs, water stains, grime."""
    w, h = 64, 32
    rng = R(666)
    c = Canvas(w, h, bg=(70, 64, 54))
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (172, 164, 140)), (1, (190, 182, 158))], 8, 3))
    c.mul(1 - 0.06 * (np.floor(Y / 4.0) % 2) * stretch(nz(c, 30, 2, rng, cy=2), 0.3, 0.8))   # the ply's grain
    frame = np.clip(c.mask().rect(0, 0, w, h).arr() - c.mask().rect(2, 2, w - 2, h - 2).arr(), 0, 1)
    c.over((92, 82, 66), frame)
    bevel(c, 0, 0, w, h, 0.2)
    _vinyl(c, rng, 'WASH 75', 32, 5, 1.05, 1.45, 1.1, (124, 40, 34), spacing=1.2)
    _vinyl(c, rng, 'DRY 25', 32, 18, 1.05, 1.45, 1.1, (124, 40, 34), spacing=1.2)
    stains(c, rng, 0.3, 3)
    screws(c, [(3, 3), (61, 3), (3, 29), (61, 29)], (96, 92, 86), 0.6)
    rust_runs(c, rng, [(3, 3), (61, 3)], length=7, k=0.4, width=0.6)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


# =====================================================================================
# 22667 a steel pipe stair rail, one section (masked wall sprite)
# =====================================================================================

@tex(22667, 'stair_rail', kind='sprite')
def stair_rail():
    """One section of a fire stair's rail, 32x32 alpha (mapped about 136 wide and 3 feet high, one per tread):
    a round steel top rail and a mid rail, two square balusters, painted a dull grey-green gone to rust in
    patches, lit along their tops, shadowed underneath; the rest transparent."""
    w = h = 32
    rng = R(667)
    c = Canvas(w, h)
    rect_ = lambda x0, y0, x1, y1: c.mask().rect(x0, y0, x1, y1).arr()
    m = np.maximum(rect_(0, 1.0, w, 3.6), rect_(0, 15.0, w, 16.8))          # the top rail, the mid rail
    for bx in (7.0, 23.0):
        m = np.maximum(m, rect_(bx - 1.1, 1.0, bx + 1.1, h))
    rgb = noise_rgb(c, rng, [(0, (70, 84, 76)), (1, (88, 102, 92))], 12, 2)
    f = np.ones(m.shape)
    f = f * (1 + 0.3 * rect_(0, 1.0, w, 1.8)) * (1 - 0.3 * rect_(0, 2.9, w, 3.6)) * (1 + 0.2 * rect_(0, 15.0, w, 15.6))
    for bx in (7.0, 23.0):
        f = f * (1 + 0.2 * rect_(bx - 1.1, 3.6, bx - 0.4, h)) * (1 - 0.25 * rect_(bx + 0.4, 3.6, bx + 1.1, h))
    rgb = rgb * f[..., None]
    for colr, k, cells, thr in (((116, 70, 42), 0.85, 16, 0.58), ((86, 52, 34), 0.7, 28, 0.66)):
        t = (nz(c, cells, 2, rng) > thr) * k
        rgb = rgb * (1 - t[..., None]) + np.array(colr)[None, None, :] * t[..., None]
    c.over(np.clip(rgb, 0, 255), m)
    return hard_alpha(c.result())


# =====================================================================================
# 22668 the dead supermarket's painted name over its loading dock (a ghost sign, alpha)
# =====================================================================================

@tex(22668, 'ghost_valumart', kind='sprite')
def ghost_valumart():
    """VALU-MART painted straight on the supermarket's concrete back wall over the loading dock, 128x32 alpha: tall
    block capitals in a faded brick red on a whitewashed panel gone patchy, the paint chalky, flaked away in
    places and washed out by rain runs; the concrete shows through (transparent) wherever the paint is gone.
    (Round 5: the panel replaces a cream outline round each letter, whose edges were most of the picture's
    contrast: the sprite gate's hfrac went 0.53 -> 0.19.)  Round 5b: bolder strokes, the red faded unevenly, grey
    rain runs on the whitewash, and the U and the T only chipped, never flaked through: VALI / MAR1 no more."""
    from tex_remake import vletters
    w, h = 128, 32
    rng = R(668)
    c = Canvas(w, h)
    pm = c.mask().rect(1, 1.5, w - 1, h - 1.5).arr()
    c.over((172, 164, 142), pm)
    c.mul(0.9 + 0.16 * nz(c, 3, 2, rng, cy=1), pm)                                   # the whitewash, patchy
    tint(c, stretch(nz(c, 30, 3, rng, cy=3), 0.45, 0.9) * 0.35, (0.72, 0.72, 0.74), pm)      # grey rain runs
    c2 = Canvas(w, h)
    letters = _vinyl(c2, rng, 'VALU MART', 64, 4, 2.0, 3.3, 2.8, (140, 62, 50), spacing=1.3)
    wash(c2, stretch(nz(c, 6, 3, rng), 0.3, 0.8) * 0.5, (180, 128, 110))             # the red faded unevenly
    c.over(c2.rgb, letters)
    keep = np.clip((nz(c, 18, 3, rng) > 0.30).astype(float) * (nz(c, 50, 2, rng) > 0.2), 0, 1)
    runs = np.clip(stretch(nz(c, 40, 2, rng, cy=2), 0.55, 0.8), 0, 1)
    # the U and the T keep their shapes (the flaking there is only small chips), so they cannot read as I and 1
    L = vletters(c, 'VALU MART', 64, 4, 2.0, 3.3, 2.8, spacing=1.3)
    uz = dilate(np.maximum(L[3][0], L[8][0]), c.ss // 2)
    keep = np.where(uz > 0.5, (nz(c, 50, 2, rng) > 0.22).astype(float), keep)
    runs = runs * (1 - 0.8 * uz)
    c.a = np.maximum(pm, letters) * keep * (1 - 0.6 * runs) * 0.92
    c.mul(0.94 + 0.12 * nz(c, 8, 2, rng))
    return hard_alpha(c.result())


# =====================================================================================
# 22669 a loading dock's rubber bumper (masked wall sprite on the dock's face)
# =====================================================================================

def _hexbolt(c, x, y, r=1.3):
    """A hex bolt head on its washer: lit on its upper left, shaded lower right."""
    circ(c, (58, 60, 60), x + 0.4, y + 0.5, r + 0.6)                          # the washer, its shadow side
    circ(c, (128, 130, 126), x, y, r + 0.3)
    pts = [(x + r * math.cos(math.radians(a + 30)), y + r * math.sin(math.radians(a + 30))) for a in range(0, 360, 60)]
    m = c.mask().poly(pts).arr()
    c.over((96, 98, 96), m)
    c.over((164, 166, 160), m * c.mask().poly([(x - r, y - r), (x + r * 0.2, y - r), (x - r, y + r * 0.2)]).arr())


@tex(22669, 'dock_bumper', kind='sprite')
def dock_bumper():
    """A laminated rubber dock bumper standing proud of the dock wall, 32x48 alpha (round 5b, EXT-231: it read as a
    dark recessed vent in a pale frame): a stack of grey rubber pads cut from truck tyres, each pad's face bulging
    (its top edge catching the light, a dark seam under it), the ends a little ragged and offset, the stack lit from
    the upper left and scuffed paler in the middle where trailers hit, black tyre marks; clamped between two
    galvanised steel angle plates bolted to the wall (hex heads on washers, a little rust running from them); the
    pads' right-hand ends in shade and a soft-edged shadow on the wall to the right and under it."""
    w, h = 32, 48
    rng = R(669)
    c = Canvas(w, h)
    Y, X = YX(c)
    x0, x1, y0, y1 = 3.0, 27.0, 7.0, 39.0
    # the shadow it throws on the wall (right and below), mid-dark, its edge broken
    shm = c.mask().rect(x1 + 2, y0 + 2, x1 + 4.5, y1 + 6).rect(x0 + 2, y1 + 4, x1 + 4.5, y1 + 7).arr()
    shm = shm * (nz(c, 24, 2, rng) > 0.3)
    c.over((58, 58, 58), shm)
    # the pads: about 4 texels each, offset a little left or right, the ends ragged
    allm = shm.copy()
    yy = y0
    while yy < y1 - 0.5:
        th = 4.0 + rng.uniform(-0.4, 0.4)
        dl, dr = rng.uniform(-0.8, 0.6), rng.uniform(-0.6, 0.9)
        m = c.mask().rect(x0 + dl, yy, x1 + dr, min(yy + th, y1)).arr()
        side = c.mask().rect(x1 + dr, yy + 0.4, x1 + dr + 2.2, min(yy + th, y1) + 0.3).arr()
        base = rng.uniform(82, 96)
        c.over(noise_rgb(c, rng, [(0, (base - 8, base - 8, base - 6)), (1, (base + 8, base + 8, base + 9))], 24, 2, cy=8), m)
        c.over((base * 0.6, base * 0.6, base * 0.62), side)                     # the end face in shade
        v = np.clip((Y - yy) / th, 0, 1)                                       # each pad's face bulges: lit above
        c.mul(1.25 - 0.5 * v, m)
        c.over((base + 44, base + 44, base + 42), m * c.mask().rect(x0 + dl, yy, x1 + dr, yy + 0.8).arr() * 0.9)  # lit edge
        c.over((44, 44, 46), m * c.mask().rect(x0 + dl, yy + th - 0.7, x1 + dr, yy + th).arr() * 0.8)          # the seam
        allm = np.maximum(allm, np.maximum(m, side))
        yy += th
    pad = c.mask().rect(x0 - 1, y0, x1 + 1, y1).arr()
    c.mul(1.16 - 0.36 * np.clip((X - x0) / (x1 - x0), 0, 1), pad)              # lit from the upper left
    c.mul(1.08 - 0.16 * np.clip((Y - y0) / (y1 - y0), 0, 1), pad)
    # the cord in the cut rubber, and where trailers hit: scuffed pale in the middle, black tyre marks
    c.mul(1 + 0.08 * (np.sin(X * 2.1 + 3 * nz(c, 10, 2, rng)) > 0.7), pad)
    scuff = np.exp(-((X - 15) / 7.0) ** 2) * stretch(nz(c, 20, 3, rng), 0.35, 0.8)
    c.over((138, 136, 130), pad * scuff * 0.5)
    c.over((46, 46, 46), pad * stretch(nz(c, 30, 2, rng, cy=12), 0.62, 0.8) * 0.5)
    # the steel angle plates top and bottom (the lower one in the stack's shade), bolted to the wall
    for (py0, py1, pk) in ((y0 - 5, y0, 1.0), (y1, y1 + 5, 0.8)):
        pm = c.mask().rect(1, py0, 31, py1).arr()
        c.over(noise_rgb(c, rng, [(0, (94 * pk, 98 * pk, 100 * pk)), (1, (116 * pk, 120 * pk, 120 * pk))], 30, 2, cy=4), pm)
        c.over((68, 70, 70), c.mask().rect(31, py0 + 0.5, 32, py1 + 0.5).arr())                    # the plate's end, shaded
        bevel(c, 1, py0, 31, py1, 0.28)
        c.over((110, 80, 58), pm * stretch(nz(c, 16, 2, rng), 0.7, 0.85) * 0.45)                   # rust
        for bx in (5.0, 26.0):
            _hexbolt(c, bx, (py0 + py1) / 2.0, 1.5)
        rust_runs(c, rng, [(5.0, py1), (26.0, py1)], length=4, k=0.4, width=0.6, colour=(112, 78, 52))
        allm = np.maximum(allm, pm)
        allm = np.maximum(allm, c.mask().rect(31, py0 + 0.5, 32, py1 + 0.5).arr())
    c.over((150, 146, 136), c.mask().rect(1, y0 - 5, 31, y0 - 4.3).arr() * 0.5)                   # dust on the top plate
    c.a = np.where(allm > 0.5, 1.0, 0.0)
    return hard_alpha(c.result())



# =====================================================================================
# 22670-22671 the step van (EXT-2): its roll-up back door and its upright windscreen
# =====================================================================================

def _shrink(img, w, h):
    """Drawn at 128x64, stored at 112x56: on the van that is 7 units a texel, inside the density norm's floor."""
    from PIL import Image
    return np.asarray(Image.fromarray(img).resize((w, h), Image.LANCZOS))


def _van_paint(c, rng):
    c.put_rgb(noise_rgb(c, rng, [(0, (166, 162, 150)), (1, (186, 182, 170))], 3, 3))
    c.mul(0.95 + 0.07 * nz(c, 2, 2, rng))


@tex(22670, 'van_rear')
def van_rear():
    """The step van's box seen from behind, 112x56 (drawn at 128x64; the box's back face, about 816 wide from the bed to the roof):
    a roll-up door of ribbed white steel slats in a frame of steel rails, a grab handle and a pull strap on its
    bottom slat, the door's rubber bottom seal on the sill; small amber clearance lamps high in the corners, red
    reflectors low on the rails; grime run down from the roof's edge, the slats dented and dirtiest low, rust
    weeping from the rails' bolts."""
    w, h = 128, 64
    rng = R(670)
    c = Canvas(w, h)
    Y, X = YX(c)
    _van_paint(c, rng)
    door = c.mask().rect(10, 5, 118, 60).arr()
    slat = 4.6
    ph = (Y - 5) % slat
    c.over(noise_rgb(c, rng, [(0, (164, 160, 150)), (1, (184, 180, 170))], 8, 2), door)
    c.mul(1 + 0.12 * np.clip(1 - ph / 1.2, 0, 1) - 0.22 * np.clip((ph - slat + 1.0) / 1.0, 0, 1), door)
    for _ in range(3):                                                     # dents
        dx, dy = rng.uniform(20, 108), rng.uniform(30, 56)
        c.mul(1 - 0.18 * blur(c.mask().ellipse(dx - 6, dy - 2.5, dx + 6, dy + 2.5).arr(), 2 * c.ss) * door)
    for x0 in (4, 118):                                                    # the side rails
        rail = c.mask().rect(x0, 2, x0 + 6, 62).arr()
        c.over(noise_rgb(c, rng, [(0, (128, 128, 124)), (1, (150, 150, 144))], 20, 2), rail)
        bevel(c, x0, 2, x0 + 6, 62, 0.25)
        screws(c, [(x0 + 3, y) for y in (10, 26, 42, 56)], (110, 108, 102), 0.6)
        for y in (10, 26, 42, 56):
            c.over((112, 74, 46), blur(c.mask().rect(x0 + 2.4, y, x0 + 3.6, y + 6).arr(), c.ss) * 0.5)
        c.over((120, 36, 30), c.mask().rect(x0 + 1, 47, x0 + 5, 52).arr())   # reflector
    c.over((132, 132, 126), c.mask().rect(4, 1, 124, 5).arr())            # the header
    bevel(c, 4, 1, 124, 5, 0.25)
    for x0 in (6, 116):                                                    # clearance lamps
        c.over((150, 108, 58), c.mask().rect(x0, 1.6, x0 + 6, 4.2).arr())
    c.over((30, 30, 32), c.mask().rect(10, 59, 118, 61).arr())            # bottom seal
    c.over((132, 130, 124), c.mask().rect(56, 53, 72, 56).arr())          # grab handle
    bevel(c, 56, 53, 72, 56, 0.3)
    c.over((40, 38, 36), c.mask().rect(76, 52, 79, 62).arr() * 0.9)       # pull strap
    c.mul(1 - 0.3 * stretch(nz(c, 40, 3, rng, cy=2), 0.5, 0.9) * np.clip(1 - (Y - 5) / 30, 0, 1))   # grime runs
    c.over((104, 94, 80), np.clip((Y - 34) / 26, 0, 1) * stretch(nz(c, 6, 3, rng), 0.3, 0.8) * 0.5)  # road dirt
    return _shrink(c.result(), 112, 56)


@tex(22671, 'van_windscreen')
def van_windscreen():
    """The step van's front above its short hood, 112x56 (drawn at 128x64; 816 wide, the hood's top to the roof): an upright
    two-pane windscreen set back under the roof's lip (a soft shadow along its top), a centre post, two wipers
    parked at the bottom; above it a header panel with the route-board slot (blank, sun-bleached), the corner
    pillars in the white paint, a rubber seal; dust and rain spots on the glass, thickest low."""
    w, h = 128, 64
    rng = R(671)
    c = Canvas(w, h)
    Y, X = YX(c)
    _van_paint(c, rng)
    c.over((150, 146, 136), c.mask().rect(0, 0, w, 3).arr())              # the roof's lip
    c.mul(0.8, c.mask().rect(0, 3, w, 4).arr())
    c.over((70, 70, 72), c.mask().rect(36, 6, 92, 13).arr())              # route-board slot
    c.over((196, 190, 172), c.mask().rect(37, 7, 91, 12).arr() * 0.8)
    bevel(c, 36, 6, 92, 13, 0.2)
    for (x0, x1) in ((9, 62), (66, 119)):
        k = 3.0
        gm = c.mask().poly([(x0 + k, 16), (x1 - k, 16), (x1, 16 + k), (x1, 52), (x0, 52), (x0, 16 + k)]).arr()
        t = np.clip((Y - 16) / 36, 0, 1)
        c.over(ramp(t, [(0, (54, 60, 74)), (0.6, (80, 80, 90)), (1, (104, 94, 88))]), gm)
        band = np.exp(-(((X - x0) - (Y - 16) * 1.3 - 18) / 7.0) ** 2)
        c.over((150, 146, 150), blur(band * gm, 2 * c.ss) * 0.14)
        c.over((128, 120, 106), gm * stretch(nz(c, 8, 3, rng), 0.25, 0.85) * (0.3 + 0.7 * t) * 0.35)
        c.mul(1 - 0.35 * np.clip(1 - (Y - 16) / 6, 0, 1), gm)             # the lip's shadow: set back
        ring = np.clip(dilate(gm, 3) - gm, 0, 1)
        c.over((58, 58, 60), ring * 0.8)
    for (x0, x1) in ((14, 54), (72, 112)):                                # wipers parked
        c.over((34, 34, 36), c.mask().line([(x0, 51), (x1, 49.5)], 0.9).arr())
    c.over((150, 146, 136), c.mask().rect(0, 54, w, 56).arr())            # the cowl
    c.mul(0.82, c.mask().rect(0, 56, w, 57).arr())
    c.mul(1 - 0.25 * stretch(nz(c, 40, 3, rng, cy=2), 0.55, 0.9) * np.clip(1 - Y / 20, 0, 1))
    return _shrink(c.result(), 112, 56)


# =====================================================================================
# 22672 the food truck's back under the box (EXT-11): bumper, rear tyres in the dark
# =====================================================================================

@tex(22672, 'truck_rear_low')
def truck_rear_low():
    """The DUKE DOGS truck's chassis seen from behind, under the box, 128x64 (1024 wide, the box's floor at 6144
    down to the street): the box's steel sill with two red tail lamps, a black steel bumper with the plate on it,
    and under the bumper the dark underside, the back of the twin rear tyres either side, black rubber mud flaps
    hanging behind them, the exhaust's tip, the street's shadow at the bottom."""
    w, h = 128, 64
    rng = R(672)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb((16, 16, 16))
    c.mul(0.8 + 0.4 * np.clip(1 - Y / 64, 0, 1))
    for x0 in (8, 92):                                                     # the twin tyres' backs
        for k in range(2):
            xa = x0 + k * 14
            tm = c.mask().rect(xa, 26, xa + 13, 62).arr()
            c.over(noise_rgb(c, rng, [(0, (48, 48, 50)), (1, (64, 64, 66))], 20, 2), tm)
            c.mul(1 + 0.15 * np.clip(1 - np.abs(X - (xa + 6.5)) / 6.5, 0, 1) ** 2, tm)
            for y in range(28, 62, 3):
                c.mul(0.82, c.mask().rect(xa + 1, y, xa + 12, y + 1).arr() * tm)
        flap = c.mask().rect(x0 - 1, 34, x0 + 28, 58).arr()                # mud flap behind them
        c.over(noise_rgb(c, rng, [(0, (26, 26, 28)), (1, (40, 40, 42))], 12, 2), flap)
        c.over((86, 80, 70), flap * stretch(nz(c, 10, 3, rng), 0.4, 0.9) * np.clip((Y - 40) / 18, 0, 1) * 0.6)
        bevel(c, x0 - 1, 34, x0 + 28, 58, 0.15)
    c.over((44, 42, 40), c.mask().ellipse(76, 46, 86, 51).arr())           # exhaust tip
    c.over((10, 10, 10), c.mask().ellipse(78, 47, 84, 50).arr())
    sill = c.mask().rect(0, 0, w, 12).arr()                               # the box's sill, the truck's red
    c.over(noise_rgb(c, rng, [(0, (116, 50, 42)), (1, (132, 58, 48))], 6, 2), sill)
    bevel(c, 0, 0, w, 12, 0.2)
    for x0 in (6, 104):
        lm = c.mask().rect(x0, 3, x0 + 18, 9).arr()
        c.over((112, 36, 32), lm)
        c.mul(0.88 + 0.12 * np.clip(1 - (Y - 3) / 6, 0, 1), lm)
    bump = c.mask().rect(0, 16, w, 26).arr()                              # black steel bumper
    c.over(noise_rgb(c, rng, [(0, (34, 34, 36)), (1, (50, 50, 52))], 30, 2), bump)
    bevel(c, 0, 16, w, 26, 0.3)
    c.over((112, 74, 46), bump * (nz(c, 24, 2, rng) > 0.62) * 0.7)
    pm = c.mask().rect(48, 15, 80, 24).arr()
    c.over((44, 44, 46), c.mask().rect(47.5, 14.5, 80.5, 24.5).arr())
    c.over((178, 170, 138), pm)
    c.mul(0.8 + 0.2 * nz(c, 6, 2, rng), pm)
    draw_text(c, 'DOGS 1', 64, 16.6, 1.0, 1.0, (52, 56, 90), width=0.9, align='center')
    c.mul(1 - 0.5 * np.clip((Y - 58) / 6, 0, 1))
    return c.result()


# =====================================================================================
# 22673 a burnt-out car's bare rim, 22674 the scorch on the asphalt round it (EXT-5)
# =====================================================================================

@tex(22673, 'rim_burnt', kind='sprite')
def rim_burnt():
    """A steel wheel with its tyre burnt away, 56x49 alpha drawn on the car wheel's canvas (22604, the same
    size on the car: texels 5.5 wide and 6.5 tall), so the rim stands on the ground where the tyre did, smaller:
    about 196 across; rusty and black, the bead's lip, a ring of round holes, the hub and its studs, the tyre's
    steel wire left in a frayed ring round it."""
    w, h = 56, 49
    rng = R(673)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, cy, rx, ry = 28.0, 33.6, 17.8, 15.1
    d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
    rim = (d <= 1.0).astype(float)
    base = noise_rgb(c, rng, [(0, (110, 72, 46)), (0.5, (146, 96, 60)), (1, (96, 86, 78))], 14, 3)   # rust, ash
    c.over(base, rim)
    c.mul(1 + 0.25 * ((d > 0.86) & (d < 0.95)) - 0.35 * ((d > 0.95) & (d <= 1.0)), rim)   # the bead's lip
    c.mul(0.7, rim * ((d > 0.55) & (d < 0.62)))
    for k in range(8):                                                    # the ring of holes
        a = 2 * math.pi * k / 8
        hx, hy = cx + 0.44 * rx * math.cos(a), cy + 0.44 * ry * math.sin(a)
        c.over((16, 14, 12), c.mask().ellipse(hx - 2.2, hy - 1.9, hx + 2.2, hy + 1.9).arr())
    hub = c.mask().ellipse(cx - 5.5, cy - 4.7, cx + 5.5, cy + 4.7).arr()
    c.over((70, 56, 46), hub)
    for k in range(5):
        a = 2 * math.pi * k / 5
        circ(c, (110, 96, 80), cx + 3.2 * math.cos(a), cy + 2.7 * math.sin(a), 0.7)
    c.over((34, 30, 28), rim * stretch(nz(c, 10, 3, rng), 0.5, 0.85) * 0.45)  # soot
    wire = c.mask()
    for k in range(40):                                                   # the frayed steel wire
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0.98, 1.06)
        r1 = r0 + rng.uniform(0.05, 0.16)
        b = a + rng.uniform(-0.15, 0.15)
        wire.line([(cx + r0 * rx * math.cos(a), cy + r0 * ry * math.sin(a)),
                   (cx + r1 * rx * math.cos(b), cy + r1 * ry * math.sin(b))], 0.35)
    wm = wire.arr() * (Y < h - 0.5)
    c.over((150, 118, 86), wm)
    return hard_alpha(c.result())


@tex(22674, 'scorch', kind='sprite')
def scorch():
    """The scorch a burnt-out car leaves on asphalt, 128x128 alpha (a floor sprite about 2600 x 1800 under the
    car): soot black in the middle fading to brown at a ragged edge, tongues of it reaching out where the fire
    ran with the wind, the tar blistered in rings, ash flecks."""
    w, h = 128, 128
    rng = R(674)
    c = Canvas(w, h)
    Y, X = YX(c)
    r = np.sqrt(((X - 64) / 60) ** 2 + ((Y - 64) / 60) ** 2)
    ang = np.arctan2(Y - 64, X - 64)
    edge = 0.84 + 0.1 * np.sin(ang * 3 + 0.7) + 0.08 * np.sin(ang * 7 + 2.1) + 0.12 * (nz(c, 6, 3, rng) - 0.5)
    m = np.clip((edge - r) / 0.06, 0, 1)
    t = np.clip(r / edge, 0, 1)
    c.over(ramp(t, [(0, (18, 16, 14)), (0.55, (30, 26, 22)), (0.85, (52, 44, 36)), (1, (66, 58, 48))]), m)
    c.mul(1 - 0.18 * ((np.sin(r * 60) > 0.6) * (r < 0.6)) * m)                # tar blistered in rings
    flecks = (rng.random((c.H, c.W)) < 0.004) * m
    c.over((132, 126, 114), blur(flecks.astype(float), 1) * 0.9)
    c.a = c.a * np.clip(1 - 0.5 * (t > 0.8) * (nz(c, 30, 2, rng) > 0.55), 0, 1)
    return hard_alpha(c.result())


# =====================================================================================
# 22675 a shard of skylight glass hanging from its frame (INT-65)
# =====================================================================================

def _shard_poly(rng, xl, xr, ln, tipf, fork=False):
    """A jagged glass shard hanging from a straight top edge xl..xr, its point ln rows down at tipf across: each
    side breaks down to the point in uneven steps (the edge bows in and out, here and there a step broken out of
    it); fork: the blade splits into a second, shorter point."""
    tip = (xl + (xr - xl) * tipf, ln)
    left, right = [], []
    for side, pts in ((0, left), (1, right)):
        x0 = xl if side == 0 else xr
        n = int(rng.integers(3, 5))
        for k in range(1, n + 1):
            t = k / (n + 1) + rng.uniform(-0.06, 0.06)
            x = x0 + (tip[0] - x0) * t
            y = ln * t
            bulge = rng.uniform(-0.5, 2.2) * (1 if side == 0 else -1)
            pts.append((x - bulge, max(1.0, y + rng.uniform(-1.2, 1.2))))
            if rng.random() < 0.35:
                pts.append((x + (rng.uniform(1.2, 2.4) if side == 0 else -rng.uniform(1.2, 2.4)), y + rng.uniform(0.8, 2.0)))
    if fork:
        fx = xl + (xr - xl) * (tipf + 0.32)
        mid = (tip[0] + (fx - tip[0]) * 0.5, ln * 0.55)
        return [(xl, 0)] + left + [tip, mid, (fx, ln * 0.72)] + right[len(right) // 2:][::-1] + [(xr, 0)]
    return [(xl, 0)] + left + [tip] + right[::-1] + [(xr, 0)]


@tex(22675, 'glass_shard_hang', kind='sprite')
def glass_shard_hang():
    """What is left of a broken skylight pane hanging from its glazing bar, 64x32 alpha (a wall sprite under the bar,
    about 448 x 320 units; round 5b, ATR-217: it read as an even row of thin pale icicles): four irregular shards,
    points down, of clearly different widths and lengths (a long wide blade, a short one, a mid one splitting into
    two points, a sliver), unevenly spaced with gaps between them, their tops straight where the glazing strip
    still grips them; dusty grey-green glass, lighter near the bar and darker toward the points, a reflection across
    each, a crack down the bigger ones, the broken edge on one side a texel lighter.  Mid luma, not white."""
    w, h = 64, 32
    rng = R(675)
    c = Canvas(w, h)
    Y, X = YX(c)
    # (left, right, length, point across, forked)
    shards = [(1.0, 20.0, 30.0, 0.62, False), (24.0, 33.0, 13.0, 0.35, False), (36.5, 53.0, 22.0, 0.25, True),
              (56.5, 61.5, 8.0, 0.55, False)]
    allm = blank_mask(c)
    k = int(c.ss)
    for i, (xl, xr, ln, tf, fk) in enumerate(shards):
        sm = c.mask().poly(_shard_poly(rng, xl, xr, ln, tf, fk)).arr()
        t = np.clip(Y / 32.0, 0, 1)
        glass = ramp(np.clip(0.6 * nz(c, 10, 3, rng) + 0.5 * t - 0.1, 0, 1),
                     [(0, (112, 126, 112)), (0.45, (80, 94, 86)), (1, (50, 62, 56))])
        c.over(glass * rng.uniform(0.92, 1.06), sm)
        c.over((122, 126, 116), sm * stretch(nz(c, 20, 3, rng), 0.55, 0.85) * 0.45)         # dust on it
        ang = rng.uniform(0.5, 1.0)                                                        # a reflection across
        refl = np.exp(-(((X - (xl + xr) / 2) * math.cos(ang) + (Y - ln * 0.35) * math.sin(ang)) / 1.4) ** 2)
        c.over((150, 162, 148), sm * refl * 0.8)
        # the broken edge on one side lit (two canvas texels in, so the hard alpha keeps it), the other shaded
        lit = np.clip(sm - shift_mask(sm, 2 * k if i % 2 == 0 else -2 * k, 0), 0, 1)
        c.over((170, 180, 162), lit)
        dk = np.clip(sm - shift_mask(sm, -k if i % 2 == 0 else k, 0), 0, 1)
        c.over((54, 62, 58), dk * 0.35)
        if ln > 12:                                                                        # a crack down the blade
            cx = xl + (xr - xl) * rng.uniform(0.3, 0.7)
            cr = c.mask().line([(cx, 2), (cx + rng.uniform(-3, 3), ln * 0.45), (cx + rng.uniform(-4, 4), ln * 0.7)], 0.6).arr() * sm
            c.over((60, 70, 64), shift_mask(cr, c.ss // 2, 0) * 0.6)
            c.over((150, 160, 146), cr * 0.85)
        allm = np.maximum(allm, sm)
    # the glazing strip still gripping the tops of the shards
    top = c.mask().rect(0, 0, w, 2).arr() * dilate(allm, c.ss)
    c.over((70, 72, 70), top)
    c.over((96, 98, 94), c.mask().rect(0, 0, w, 1).arr() * top * 0.7)
    c.a = np.maximum(allm, top)
    return hard_alpha(c.result())



# =====================================================================================
# 22100 / 22101 the atrium skylight, redrawn (INT-65, ATR-206): dusty grey-blue glass, eight panes a tile
# =====================================================================================
# The skylight's real holes are now sky sectors cut in the roof (mall.py); these tiles only draw glass.  A tile is
# 128x128 (2048 units on the ceiling at 16 a texel): four panes across, two down, each pane 32x64 (512 x 1024
# units, the old pane's size, its bars on the same 512 / 1024 grid, so the holes still fall on panes).  The old
# 64x64 tiles (make_textures.py, tex_remake_b.py) are dropped from the list here: this module loads last.
# Round 5b (ATR-206): round 5's dusk (violet over a pink band on every pane) made the roof an opaque purple slab
# (median luma 70); back to round 4's value in a cool, dusty grey-blue (output median about (99, 107, 132)), no
# band shared by the panes, the bars 3 texels and clearly darker, the panes told apart by dirt, wire mesh and
# cracks (value, not hue); only one or two panes a tile of tar or plywood.  The food court's skylights use the
# same tile at a brighter shade, so it stays grey-blue, never cyan.
from make_textures import TEXTURES  # noqa: E402
TEXTURES[:] = [t for t in TEXTURES if t[0] not in (22100, 22101)]


def _sky_crack(c, rng, px, py, r, m):
    """Cracks radiating from an impact point inside mask m, value only: pale hairlines, a soft shadow beside them."""
    cm = c.mask()
    n = int(rng.integers(5, 8))
    for j in range(n):
        a = j * 2 * math.pi / n + rng.uniform(-0.35, 0.35)
        L = r * rng.uniform(0.45, 1.0)
        pts = [(px, py)]
        x, y = px, py
        seg = int(rng.integers(3, 5))
        for s in range(seg):
            a += rng.uniform(-0.3, 0.3)
            x += math.cos(a) * L / seg
            y += math.sin(a) * L / seg
            pts.append((x, y))
        cm.line(pts, 0.75)
    rr = r * rng.uniform(0.25, 0.4)
    pts = [(px + rr * rng.uniform(0.8, 1.15) * math.cos(a), py + rr * rng.uniform(0.8, 1.15) * math.sin(a))
           for a in np.linspace(0, 2 * math.pi, 9)]
    cm.line(pts, 0.6)
    k = cm.arr() * m
    c.over((58, 68, 77), shift_mask(k, c.ss // 2, c.ss // 2) * (1 - k) * 0.7)
    c.over((164, 174, 184), k)


def _pane(c, rng, x0, y0, kind, tone=1.0):
    """One pane of old skylight glass seen from below, 29x61 inside its bars from (x0, y0): cool grey-blue daylight
    through a film of dust, each pane dirtied on its own (in value, never in hue): a soft gradient across it, specks
    of grit, a ragged band of grime along one edge (a different edge, a different width each pane), rain runs, the
    glass a shade darker against the bars.  kind: 'clear', 'grimy', 'wired' (the mesh of wired glass), 'cracked',
    'leaves' (dead leaves lying on the glass, dark against the light), 'patched' (a crack taped over with strips of
    tar tape), 'board' (the pane gone, weathered plywood screwed over the gap) or 'tarp' (tar paper).  tone: the
    pane's own brightness."""
    from tex_remake import rot_mask
    Y, X = YX(c)
    xa, ya, xb, yb = x0 + 2, y0 + 2, x0 + 31, y0 + 63
    m = c.mask().rect(xa, ya, xb, yb).arr()
    u = np.clip((X - xa) / (xb - xa), 0, 1)
    v = np.clip((Y - ya) / (yb - ya), 0, 1)
    if kind == 'board':
        c.over(noise_rgb(c, rng, [(0, (90, 85, 76)), (1, (111, 104, 93))], 6, 2, cy=2), m)
        c.mul(0.93 + 0.07 * np.sin((X - x0) * 1.1 + 5 * nz(c, 4, 2, rng, cy=2)), m)         # the plies' grain
        c.over((70, 70, 64), m * stretch(nz(c, 8, 3, rng), 0.55, 0.85) * 0.5)              # water stains
        c.mul(0.82, c.mask().rect(xa, ya, xb, ya + 1).rect(xa, ya, xa + 1, yb).arr() * m)    # shadow of the bars
        screws(c, [(xa + 2.5, ya + 3), (xb - 2.5, ya + 3), (xa + 2.5, yb - 3), (xb - 2.5, yb - 3),
                   (xa + 2.5, (ya + yb) / 2), (xb - 2.5, (ya + yb) / 2)], (70, 70, 70), 0.6)
        return
    if kind == 'tarp':
        c.over(noise_rgb(c, rng, [(0, (52, 60, 64)), (1, (66, 74, 78))], 8, 3), m)
        wr = np.abs(np.sin((X * 0.7 + Y * 0.25) + 6 * nz(c, 5, 2, rng)))                   # creases
        c.mul(1 + 0.12 * (wr > 0.92) - 0.08 * (wr < 0.12), m)
        c.over((94, 102, 104), m * stretch(nz(c, 12, 3, rng), 0.6, 0.9) * 0.4)               # dust on it
        c.mul(1.1, c.mask().rect(xa, ya + 30, xb, ya + 31.5).arr() * m)                     # a seam
        return
    ang = rng.uniform(0, 2 * math.pi)
    g = 0.5 + np.cos(ang) * (u - 0.5) + np.sin(ang) * (v - 0.5)
    base = ramp(0.55 * nz(c, 12, 3, rng) + 0.45 * g, [(0, (98, 107, 134)), (0.5, (115, 124, 152)), (1, (131, 140, 166))])
    c.over(base * tone, m)
    # the dust film: patchy, near-neutral (a touch of the glass's blue), lightens and greys it
    dust = {'clear': 0.18, 'grimy': 0.5, 'wired': 0.28, 'cracked': 0.3, 'leaves': 0.32, 'patched': 0.35}[kind]
    wash(c, dust * stretch(nz(c, 16, 3, rng), 0.25, 0.85), (108, 118, 127), m)
    c.mul(1 - 0.18 * up((rng.random((c.h, c.w)) < 0.05).astype(float), c), m)                    # specks of grit
    # grime along one edge, ragged, in value only (green above red in every grime colour: never violet)
    side = int(rng.integers(0, 4))
    d = [v, 1 - v, u * 2.1, (1 - u) * 2.1][side]
    th = rng.uniform(0.08, 0.3) * (1.6 if kind == 'grimy' else 1.0)
    gr = np.clip((th - d) / th + 0.6 * (nz(c, 20, 3, rng) - 0.5), 0, 1)
    c.over((64, 75, 86), m * gr * rng.uniform(0.45, 0.75))
    run = stretch(nz(c, 40, 3, rng, cy=3), 0.5, 0.9)                                     # rain runs
    c.mul(1 - 0.12 * run * (0.3 + 0.7 * v), m)
    c.mul(0.88, edge_of(m, c, 1.0))                                                       # darker against the bars
    if kind == 'wired':
        mesh = ((((X - xa) % 4.0) < 0.5) | (((Y - ya) % 4.0) < 0.5)) * m
        c.over((62, 72, 79), mesh * 0.5)
    if kind == 'cracked':
        _sky_crack(c, rng, xa + rng.uniform(8, 21), ya + rng.uniform(14, 46), rng.uniform(12, 20), m)
    if kind == 'patched':
        _sky_crack(c, rng, xa + rng.uniform(10, 19), ya + rng.uniform(20, 40), rng.uniform(10, 14), m)
        cx, cy = xa + rng.uniform(11, 18), ya + rng.uniform(24, 36)
        tp = blank_mask(c)
        for k in range(3):                                                                # tar tape over a crack
            oy = (k - 1) * 2.6 + rng.uniform(-0.4, 0.4)
            sk = rng.uniform(-1.5, 1.5)
            tp = np.maximum(tp, c.mask().line([(cx - 10, cy - 7 + oy + sk), (cx + 10, cy + 6 + oy - sk)], 2.6).arr())
        tp = tp * m
        c.over((56, 62, 66), tp)
        c.over((84, 90, 94), tp * (nz(c, 30, 2, rng) > 0.62) * 0.6)
    if kind in ('leaves', 'grimy'):
        for _ in range(int(rng.integers(3, 7)) if kind == 'leaves' else 2):               # dark against the light
            lx, ly = xa + rng.uniform(3, 26), ya + rng.uniform(4, 57)
            a = rng.uniform(0, math.pi)
            L = rng.uniform(1.6, 2.8)
            lm = c.mask().ellipse(lx - L, ly - L * 0.45, lx + L, ly + L * 0.45).arr()
            lm = rot_mask(c, lm, lx, ly, math.degrees(a)) * m
            c.over((58, 64, 68), lm * 0.85)


def _skylight_tile(seed, kinds, tones):
    """Eight panes (kinds, tones: per pane, left to right, top row first) in aluminium glazing bars 3 texels wide,
    dark, a lit texel on one side, pale oxide on them; seamless (the bars sit on the tile's edges)."""
    w = h = 128
    rng = R(seed)
    c = Canvas(w, h)
    c.put_rgb((62, 66, 74))
    for r in range(2):
        for q in range(4):
            _pane(c, rng, q * 32, r * 64, kinds[r * 4 + q], tones[r * 4 + q])
    bars = c.mask()
    for q in range(5):
        bars.rect(q * 32 - 1, 0, q * 32 + 2, h)
    for r in range(3):
        bars.rect(0, r * 64 - 1, w, r * 64 + 2)
    bm = bars.arr()
    c.over(noise_rgb(c, rng, [(0, (52, 60, 66)), (1, (64, 73, 79))], 20, 2), bm)
    lit = c.mask()
    for q in range(5):
        lit.rect(q * 32 + 1, 0, q * 32 + 2, h)
    for r in range(3):
        lit.rect(0, r * 64 + 1, w, r * 64 + 2)
    c.over((76, 86, 93), lit.arr() * bm)
    c.over((100, 108, 112), bm * (nz(c, 30, 2, rng) > 0.7) * 0.45)                     # pale oxide on the bars
    return c.result()


@tex(22100, 'skylight_glass')
def skylight_glass():
    """The atrium skylight's glass, 128x128: eight panes of dusty grey-blue glass (two clear, a grimy one, two
    wired, one with leaves lying on it, one cracked, one crack taped over with tar tape) in dark aluminium bars."""
    return _skylight_tile(100, ['clear', 'grimy', 'wired', 'leaves', 'wired', 'cracked', 'clear', 'patched'],
                          [1.04, 0.9, 1.0, 0.97, 0.95, 1.02, 1.08, 0.96])


@tex(22101, 'skylight_broken')
def skylight_broken():
    """The worst bays of the skylight, 128x128, a little darker: three panes cracked, one grimy, one wired, one with
    leaves on it, one gone and boarded over with plywood, one patched with tar paper (the gaps that let the sky in
    are sectors, not drawn here)."""
    return _skylight_tile(101, ['cracked', 'board', 'grimy', 'cracked', 'wired', 'leaves', 'tarp', 'cracked'],
                          [0.97, 1.0, 0.9, 0.97, 0.95, 0.94, 1.0, 0.99])


# =====================================================================================
# 22676 the atrium's columns (INT-68): grey concrete, a steel kick-plate at the foot
# =====================================================================================

@tex(22676, 'pillar_atrium')
def pillar_atrium():
    """One face of an atrium column, 16x160, the floor to the gallery ceiling in one picture (128 x 2560 units,
    bottom-aligned): smooth grey cast concrete, faint form-board joints, its edges a touch lighter (worn smooth)
    and darker (grime) on the two sides; a brushed-steel kick-plate the bottom six texels, dented and scuffed,
    screwed on, grime above it where mops and feet reached; a shadow line at the top under the ceiling."""
    w, h = 16, 160
    rng = R(676)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (122, 120, 116)), (1, (142, 140, 134))], 3, 3, cy=20))
    c.mul(0.95 + 0.06 * nz(c, 2, 2, rng, cy=12))
    for jy in (40, 80, 120):                                                          # form-board joints
        c.mul(0.9, c.mask().rect(0, jy, w, jy + 0.5).arr())
    c.mul(1.06, c.mask().rect(0, 0, 1, h).arr())
    c.mul(0.9, c.mask().rect(15, 0, 16, h).arr())
    c.over((92, 86, 76), np.clip((Y - 136) / 18.0, 0, 1) * stretch(nz(c, 6, 3, rng), 0.3, 0.9) * 0.5)
    streaks(c, rng, 0.18, 8, colour=(0.82, 0.8, 0.76), top=2)
    kp = c.mask().rect(0, 154, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (118, 120, 122)), (1, (146, 148, 150))], 30, 2, cy=1), kp)
    c.mul(1 + 0.08 * np.sin(Y * 9.0), kp)                                             # brushed
    c.over((176, 178, 180), c.mask().rect(0, 154, w, 154.6).arr() * 0.6)
    c.mul(0.8, c.mask().rect(0, 159.4, w, h).arr())
    c.over((70, 70, 72), kp * (nz(c, 20, 2, rng) > 0.62) * 0.6)                       # scuffs
    screws(c, [(3, 157), (13, 157)], (90, 92, 94), 0.5)
    c.mul(0.78, c.mask().rect(0, 0, w, 1.2).arr())
    return c.result()


# =====================================================================================
# 22677 the food court kitchens' stainless units (INT-70): a fryer's and a sink's front
# =====================================================================================

@tex(22677, 'kitchen_steel')
def kitchen_steel():
    """The front of a stainless kitchen unit, 64x32 (512 x 192 units, a counter's height): brushed steel panels,
    a door with a bar handle at the left, the fryer's control strip with three dead knobs at the top right, a
    drip edge; grease runs, fingerprints of grime, a dent, the kick space dark at the foot."""
    w, h = 64, 32
    rng = R(677)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (118, 120, 122)), (1, (142, 144, 146))], 30, 2, cy=2))
    c.mul(1 + 0.06 * np.sin(Y * 7.0 + 2 * nz(c, 4, 2, rng)))                           # brushed
    c.over((150, 152, 154), c.mask().rect(0, 0, w, 1.2).arr())                       # the drip edge
    c.mul(0.8, c.mask().rect(0, 1.2, w, 2.0).arr())
    for x in (0, 32, 63):                                                             # panel seams
        c.mul(0.82, c.mask().rect(x, 2, x + 0.7, 28).arr())
    c.over((96, 98, 100), c.mask().rect(6, 6, 26, 7.4).arr())                         # bar handle
    c.over((170, 172, 174), c.mask().rect(6, 6, 26, 6.4).arr() * 0.6)
    c.over((44, 44, 46), c.mask().rect(36, 4, 60, 10).arr())                          # control strip
    for kx in (40, 48, 56):
        circ(c, (24, 24, 26), kx, 7, 1.6)
        circ(c, (110, 110, 112), kx - 0.3, 6.7, 0.6)
    c.over((92, 74, 44), stretch(nz(c, 30, 3, rng, cy=2), 0.55, 0.9) * np.clip((Y - 3) / 20, 0, 1) * 0.45)  # grease
    c.mul(1 - 0.15 * blur(c.mask().ellipse(16, 14, 24, 19).arr(), 2 * c.ss))          # a dent
    c.over((22, 22, 22), c.mask().rect(0, 28, w, h).arr())                            # kick space
    return c.result()


# =====================================================================================
# 22678 the fire stair's treads, drawn on its one sloped floor (NEAR-194)
# =====================================================================================

@tex(22678, 'stair_tread')
def stair_tread():
    """The fire stair's run as one sloped floor, 64x64 world-aligned at 16 units a texel: eight treads 128 deep
    across the tile, the bands running north-south across the east-west slope.  Each tread: a pale worn nosing
    line at its front (west) edge, the riser's shadow in the two texels before it (what the foot of the stair
    sees), cast concrete between, rain stains and grime collecting at the back of each tread.  The pattern is
    shifted four texels so a nosing falls on the run's foot (x 3008 = 188 texels, 4 past a band)."""
    w = h = 64
    rng = R(678)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (116, 113, 106)), (1, (142, 138, 130))], 4, 3))
    c.mul(0.93 + 0.09 * nz(c, 2, 2, rng))
    for k in range(8):
        x0 = (4 + 8 * k) % 64
        sh = c.mask().rect(x0 - 2.4, 0, x0, h).arr() if x0 >= 2.4 else \
            np.maximum(c.mask().rect(0, 0, x0, h).arr(), c.mask().rect(64 - (2.4 - x0), 0, 64, h).arr())
        c.over((58, 56, 52), sh * 0.85)                                                # the riser's shadow
        c.over((92, 86, 74), c.mask().rect(x0 + 5.0, 0, x0 + 5.6, h).arr() * 0.5)      # grime at the tread's back
        c.over((178, 174, 164), c.mask().rect(x0, 0, x0 + 0.9, h).arr() * 0.85)        # the worn nosing
    c.over((88, 78, 62), stretch(nz(c, 5, 3, rng), 0.55, 0.9) * 0.35)                 # rain stains
    return c.result()
