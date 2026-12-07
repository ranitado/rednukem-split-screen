"""STARLIGHT MALL overhaul, round 6b: what the user's play-test of round 6 found ugly, redrawn.

    22205 mall_exterior        the facade (report 6: "the cyan stripes are childish and cheap; something more
                               realistic, less colourful"): no teal band.  Precast concrete panels, 1024 x 1024 a
                               panel: weathered warm grey, a recessed joint round each panel, a reveal across its
                               middle, rain streaks and grime under the joints.
    22060 awning_band          (report 6: "the red and white checks too") the valance of every canopy and kiosk
                               awning: plain faded canvas in a dull brown-olive, a darker hem, stains, two tears.
    22061 awning_top           the canopies' tops seen from above: the same canvas, sun-bleached, leaves, grime.
    22441-22443 pillar_a/b/c   the garage pillars (report 12: "the yellow and black bands seem to flicker"): one
                               picture over the whole height of round 6's deeper garage (32 x 256, 256 x 2048
                               units, bottom-aligned; the top 32 rows over the ceiling), so nothing repeats up the
                               pillar (the 1024-unit picture of round 5b showed its band, letter and hazard foot
                               twice); the section band with its letter and B1 at eye height; the hazard foot's
                               stripes 8 texels wide (64 units), not 4, duller, as the ROM's own hazard tile 355
                               (two stripes a 32-texel tile).  Thin high-contrast diagonals shimmered under the
                               renderer's nearest-neighbour sampling as the player moved.
    22004-22006 pillar_d/e/f   the bigger garage's (report 4) sections D to F, as A-C.
    22228-22245 bay_19..36     its new bays' numbers, drawn as 01-18 (tex_baynums).
    22003 pillar_plain         the pillars' side faces: the concrete and the hazard foot, no letter (the disc and
                               B1 were on all four faces).
    22092 escalator_landing    the escalator foot's comb plate (report 12: "check the other hazard bands"): its
                               yellow strip was teeth 2 texels wide, yellow on black, which shimmered; now a solid
                               dull yellow nosing worn through to the steel, the comb's slots a faint dark line.
    22595 truck_awning         the DUKE DOGS truck's hatch awning (report 6: the red and white scalloped trim
                               "everywhere"): plain faded canvas, a straight hem, a tear.
    faded (_fade)              report 6's audit: every texture the map shows ranked by how much strong colour it
                               has; the decorative ones that read as cartoon faded, their drawing kept: the food
                               court counters' red and yellow band (22307), the cinema's concession counter
                               (22320) and seats (22323), the candy shop's pink and white stripes (22281, faded
                               and lower in contrast, an old wallpaper), the toy shop's red skirting (22420), the
                               lot booth's band (22385), the diner stools (22715), the barrier arm (22386), the
                               escalator steps' yellow edges (22090), the garage's B1 band (22260, wayfinding:
                               kept, faded).  Signs, posters, cars and the arcade cabinets keep their colour.

    22150-22165 bays_*         the arcades' two-storey shop fronts (reports 8 and 9: "flat, muddy and repeated"):
                               the frame only, a bay 1280 x 4480 (128 x 256): two bevelled pilasters 90 wide, a
                               kick plate, the glazing of both storeys dark and empty (real windows cut through it,
                               the ROM's shutters, glass, boards and gates stand in it, by tile number, as wall
                               sprites), the transom, an empty fascia board on each storey, the deck's slab edge.
                               Three materials: concrete (west), steel (east), stone (north).
    22166-22183, 22187-22194   sign plates, one per shop, 128 x 32 (896 x 224 on its fascia): the shops' names,
                               faded colours each, painted or vinyl letters sized to the board; on two the last
                               letter is gone (its unfaded patch).
    22184 optics_frames_wall   OPTICS (report 9: a real shop to walk into): pegboard with spectacle frames on hooks.
    22185 eye_chart            its eye chart.     22186 optics_case   its glass display counters' fronts.
    22195 gable_glazing        the atrium's gable ends (report 5: "a cheap triangular thing"): the eaves beam's face
                               at the foot, the skylight's wired glass and mullions carried down the gable.
    22196 atrium_bulkhead      the bulkhead over the entrance hall's opening: big cladding panels, two courses.
    22197 atrium_clock         the mall's clock on it, stopped at twenty past four.
    22198 traffic_cone         the mall's own traffic cone (report 10: the ROM cone's two dark rows, a shadow as wide
                               as the tile, showed as a black line under every cone): no shadow, a base no wider
                               than the foot.

Original and procedural (no ROM pixels); through the overhaul grade (textures.json)."""
import math
import numpy as np
from make_textures import tex, R, NCOL, TEXTURES, yy_xx  # noqa: F401
from texlib import *  # noqa: F401,F403
from tex_remake import YX, nz, desat, noise_rgb, streaks, vtext, _dirt_soft, _faded  # noqa: F401
from tex_remake_b import _paint_text, HAZ_DULL  # noqa: F401
from tex_shops import blur  # noqa: F401


# ------------------------------------------------------------------------------------------------ facade
@tex(22205, 'mall_exterior')
def mall_exterior():
    """Precast concrete panels, 64x64 (one panel 1024 x 1024 units, bottom-aligned, tiles both ways): warm grey,
    a recessed joint along the top and the left edge (dark line, its lit lip under / right of it), a shallow reveal
    across the middle, rain streaks down from the joints, grime at the foot of each panel."""
    w = h = 64
    rng = R(62050)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (132, 128, 120)), (0.5, (148, 144, 134)), (1, (160, 154, 144))], 4, 4))
    c.over((112, 108, 100), stretch(nz(c, 8, 3, rng), 0.55, 0.85) * 0.5 * np.ones((c.H, c.W)))      # mottling
    # joints: top edge (y 0-1) and left edge (x 0-1); the reveal at y 32
    c.mul(0.52, c.mask().rect(0, 0, w, 1.2).arr())
    c.mul(1.12, c.mask().rect(0, 1.2, w, 2.2).arr())
    c.mul(0.56, c.mask().rect(0, 0, 1.2, h).arr())
    c.mul(1.1, c.mask().rect(1.2, 0, 2.2, h).arr())
    c.mul(0.8, c.mask().rect(0, 32, w, 33).arr())
    c.mul(1.06, c.mask().rect(0, 33, w, 34).arr())
    # rain streaks from the joints down, darker near them; grime gathering at each panel's foot
    streaks(c, rng, 0.42, 12, colour=(0.72, 0.7, 0.66), top=2)
    foot = np.clip((Y - 44) / 20.0, 0, 1)
    c.over((96, 92, 86), stretch(nz(c, 6, 3, rng), 0.4, 0.85) * foot * 0.45)
    desat(c, 0.5)
    _dirt_soft(c, rng, 0.22, 4)
    return c.result()


# ------------------------------------------------------------------------------------------------ awnings
CANVAS = ((104, 92, 72), (122, 110, 88))     # faded brown-olive canvas, dark and light


@tex(22060, 'awning_band', kind='mask')
def awning_band():
    """The awnings' valance, 64x32 (tiles across): plain faded canvas, a straight hem 15 rows down with a darker
    turned edge, vertical stains from the seams, two tears (notches through the hem), dust along the top."""
    w, h = 64, 32
    rng = R(62060)
    c = Canvas(w, h)
    Y, X = YX(c)
    cloth = c.mask().rect(0, 0, w, 15).arr()
    rgb = noise_rgb(c, rng, [(0, CANVAS[0]), (1, CANVAS[1])], 6, 3)
    folds = 0.9 + 0.1 * np.sin(X / 16.0 * 2 * math.pi)
    rgb = rgb * folds[..., None]
    c.put_rgb(np.clip(rgb, 0, 255))
    c.over((70, 62, 48), c.mask().rect(0, 12.5, w, 15).arr())           # the hem, turned and darker
    c.over((86, 80, 70), c.mask().rect(0, 0, w, 1.6).arr())             # the frame's edge at the top
    for x0 in (20.0, 52.0):                                            # seam stains
        c.over((84, 74, 58), c.mask().rect(x0 - 1.2, 1.6, x0 + 1.2, 12.5).arr() * 0.5)
    tears = c.mask().poly([(9, 15), (12, 9), (14, 15)]).poly([(41, 15), (43.5, 11), (45, 15)]).arr()
    alpha = cloth * (1 - tears)
    c.over((90, 84, 72), stretch(nz(c, 10, 3, rng), 0.5, 0.85) * cloth * 0.4)
    desat(c, 0.25)
    c.a = c.a * alpha
    return c.result()


@tex(22061, 'awning_top')
def awning_top():
    """The canopies' tops seen from above, 64x64, tiles both ways: the same canvas, sun-bleached and grey with
    dust, faint seams every 32 texels, water marks, a few dead leaves."""
    w = h = 64
    rng = R(62061)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (114, 106, 90)), (1, (136, 128, 110))], 5, 3))
    c.mul(0.86, c.mask().rect(31.4, 0, 32.6, h).rect(0, 31.4, w, 32.6).arr())
    c.over((96, 90, 78), stretch(nz(c, 4, 3, rng), 0.55, 0.85) * 0.55 * np.ones((c.H, c.W)))   # water marks
    lv = np.kron((rng.random((h, w)) < 0.018).astype(float), np.ones((c.ss, c.ss)))      # leaves, a texel each
    c.over((104, 84, 46), lv)
    desat(c, 0.3)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


# ------------------------------------------------------------------------------------------------ garage pillars
HAZ_6B = ((156, 136, 66), (38, 36, 34))      # the hazard foot, duller than round 5b's (HAZ_DULL), wide stripes


def _pillar_6b(letter, colr, seed):
    """A garage section pillar face, 32x256 (256 x 2048 units, bottom-aligned; the garage is 1792 high, so the top
    32 rows are over the ceiling): stained concrete with form-board lines; the section band (faded, chipped) with
    the letter disc and B1 across rows 150-184, at eye height; the hazard foot rows 224-256 in stripes 8 texels
    wide.  letter None: a side face, concrete and the hazard foot only."""
    w, h = 32, 256
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (94, 92, 88)), (1, (124, 120, 114))], 4, 4))
    c.over((70, 66, 60), stretch(nz(c, 2, 4, rng), 0.5, 0.7) * 0.35 * np.ones((c.H, c.W)))
    for jy in (64, 128, 192):                                          # form-board lifts
        c.mul(0.84, c.mask().rect(0, jy, w, jy + 0.6).arr())
    if letter is not None:
        fc = _faded(colr, 0.6, (120, 116, 110))
        band = c.mask().rect(0, 150, w, 184).arr()
        chip = (nz(c, 16, 3, rng) > 0.64).astype(float)
        edge = np.clip(1 - np.minimum(X, w - X) / 6.0, 0, 1)
        chip = np.maximum(chip, (nz(c, 24, 2, rng) * (0.55 + 0.8 * edge) > 0.62).astype(float))
        c.over(fc, band * (1 - chip))
        c.mul(0.82, c.mask().rect(0, 150, w, 151).rect(0, 183, w, 184).arr())
        disc = c.mask().circle(16, 164, 9.5).arr()
        rim = np.clip(disc - c.mask().circle(16, 164, 8.0).arr(), 0, 1) * (nz(c, 30, 2, rng) > 0.58)
        c.over((168, 164, 154), disc * (1 - chip * 0.8) * (1 - rim))
        lm = vtext(c, letter, 16, 158.5, 1.75, 1.75, 2.2)
        c.over(fc, lm * (1 - chip * 0.6))
        desat(c, 0.25, np.maximum(band, disc))
        _paint_text(c, rng, 'B1', 16, 176.2, 0.9, 0.85, 0.75, (176, 172, 162), flake=0.66)
    foot = c.mask().rect(0, 224, w, h).arr()
    yel = c.mask()
    for k in range(-3, 5):                                             # 45 degrees, 16 a period, 8 a stripe
        x0 = k * 16
        yel.poly([(x0, 256), (x0 + 8, 256), (x0 + 40, 224), (x0 + 32, 224)])
    ym = yel.arr()
    wear = (blur((nz(c, 10, 3, rng) + 0.5 * np.clip((Y - 244) / 12, 0, 1)) > 0.78, 2) > 0.5).astype(float)
    c.over(HAZ_6B[0], ym * foot * (1 - wear))
    c.over(HAZ_6B[1], (1 - ym) * foot * (1 - wear) * 0.9)
    c.over((60, 56, 50), c.mask().rect(0, 223, w, 224).arr())
    streaks(c, rng, 0.4, 8, colour=(0.76, 0.72, 0.66), top=32)
    c.over((112, 106, 96), stretch(nz(c, 8, 2, rng), 0.4, 0.8) * np.clip((Y - 244) / 12, 0, 1) * 0.4)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22441, 'pillar_a')
def pillar_a():
    """Section A pillar face (red band, faded and chipped)."""
    return _pillar_6b('A', (190, 40, 36), 441)


@tex(22442, 'pillar_b')
def pillar_b():
    """Section B pillar face (blue band, faded and chipped)."""
    return _pillar_6b('B', (40, 90, 180), 442)


@tex(22443, 'pillar_c')
def pillar_c():
    """Section C pillar face (green band, faded and chipped)."""
    return _pillar_6b('C', (40, 150, 60), 443)


@tex(22003, 'pillar_plain')
def pillar_plain():
    """The pillars' side faces: concrete and the hazard foot."""
    return _pillar_6b(None, None, 22003)


@tex(22004, 'pillar_d')
def pillar_d():
    """Section D pillar face (round 6b, report 4: the bigger garage's six columns; ochre band, faded)."""
    return _pillar_6b('D', (190, 140, 40), 22004)


@tex(22005, 'pillar_e')
def pillar_e():
    """Section E pillar face (violet band, faded)."""
    return _pillar_6b('E', (120, 70, 150), 22005)


@tex(22006, 'pillar_f')
def pillar_f():
    """Section F pillar face (orange band, faded)."""
    return _pillar_6b('F', (200, 100, 40), 22006)


# the bigger garage's bay numbers 19-36 (report 4), drawn as 01-18 (tex_baynums)
from tex_baynums import _bay_number  # noqa: E402
for _i in range(18):
    tex(22228 + _i, 'bay_%02d' % (19 + _i), kind='sprite')(_bay_number(19 + _i))


# ------------------------------------------------------------------------------------------------ the audit: faded
def _fade(tile, sat, contrast=1.0, dark=1.0):
    """Wrap the latest drawing of tile (registered before this module): its colour faded toward grey by sat (0 grey,
    1 as drawn), its contrast round its mean scaled by contrast, its value by dark; the drawing itself kept."""
    _, name, kind, f = [t for t in TEXTURES if t[0] == tile][-1]

    def faded():
        out = f().astype(float)
        rgb = out[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114])
        new = lum[..., None] + (rgb - lum[..., None]) * sat
        if contrast != 1.0:
            on = out[..., 3] > 0
            mu = lum[on].mean() if on.any() else lum.mean()
            new = mu + (new - mu) * contrast
        out[..., :3] = np.clip(new * dark, 0, 255)
        return np.round(out).astype(np.uint8)
    faded.__name__ = name
    faded.__doc__ = '%s, faded (round 6b): sat %.2f, contrast %.2f, value %.2f' % (name, sat, contrast, dark)
    TEXTURES[:] = [t for t in TEXTURES if t[0] != tile]
    TEXTURES.append((tile, name, kind, faded))


for _t, _s, _c, _d in ((22307, 0.2, 1.0, 1.0),       # food court counters: the red and yellow band
                       (22320, 0.25, 1.0, 1.0),       # cinema concession counter
                       (22323, 0.45, 1.0, 0.9),      # cinema seats
                       (22281, 0.45, 0.5, 1.0),      # candy shop wallpaper stripes
                       (22420, 0.5, 1.0, 1.0),       # toy shop wall, the red skirting
                       (22385, 0.3, 1.0, 1.0),       # lot booth
                       (22715, 0.45, 1.0, 1.0),      # diner stools
                       (22386, 0.6, 1.0, 1.0),       # the barrier arm
                       (22090, 0.5, 1.0, 1.0),       # escalator steps' yellow edges
                       (22260, 0.55, 1.0, 1.0)):     # garage B1 band (wayfinding)
    _fade(_t, _s, _c, _d)


# ------------------------------------------------------------------------------------------------ redrawn
@tex(22092, 'escalator_landing')
def escalator_landing():
    """The escalator foot's landing plate, 64x64: worn diamond plate; along the top edge the comb plate's nosing, a
    solid dull yellow strip (rows 0-4) worn through to the steel at the middle where feet go, the comb's slots one
    faint dark line under it.  No fine stripes: the old teeth were 2 texels, yellow on black."""
    w = h = 64
    rng = R(62092)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (100, 100, 98)), (1, (132, 132, 128))], 4, 2))
    a = (np.floor(X + Y) % 8 < 1) & ((np.floor(X / 4) + np.floor(Y / 4)) % 2 == 0)
    b2 = (np.floor(X - Y) % 8 < 1) & ((np.floor(X / 4) + np.floor(Y / 4)) % 2 == 1)
    c.mul(1.22, (a | b2).astype(float) * (Y >= 6))
    nose = c.mask().rect(0, 0, w, 4.6).arr()
    worn = np.clip(1 - np.abs(X - 32) / 18.0, 0, 1) * (nz(c, 12, 3, rng) > 0.45)
    c.over((150, 132, 70), nose * (1 - 0.8 * worn))
    c.over((60, 58, 54), c.mask().rect(0, 4.6, w, 5.8).arr())
    c.over((84, 82, 78), c.mask().rect(0, 5.8, w, 6.6).arr() * 0.6)
    c.over((76, 74, 70), stretch(nz(c, 3, 3, rng), 0.5, 0.85) * 0.45 * np.ones((c.H, c.W)))
    desat(c, 0.2)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


@tex(22595, 'truck_awning', kind='sprite')
def truck_awning():
    """The DUKE DOGS truck's hatch awning, a sprite slab 64x16: plain canvas faded to a dusty grey-brown, a straight
    darker hem, folds, a tear at the left; no stripes, no scallops."""
    w, h = 64, 16
    rng = R(62595)
    c = Canvas(w, h)
    Y, X = YX(c)
    cloth = c.mask().rect(0, 0, w, 13).arr()
    rgb = noise_rgb(c, rng, [(0, (112, 100, 82)), (1, (130, 118, 98))], 6, 3)
    rgb = rgb * (0.9 + 0.1 * np.sin(X / 16.0 * 2 * math.pi))[..., None]
    c.put_rgb(np.clip(rgb, 0, 255))
    c.over((78, 70, 56), c.mask().rect(0, 10.5, w, 13).arr())
    c.over((92, 86, 76), c.mask().rect(0, 0, w, 1.4).arr())
    tear = c.mask().poly([(13, 13), (15.5, 8.5), (17, 13)]).arr()
    c.over((94, 88, 76), stretch(nz(c, 10, 3, rng), 0.5, 0.85) * cloth * 0.4)
    desat(c, 0.25)
    c.a = c.a * cloth * (1 - tear)
    return c.result()


# ------------------------------------------------------------------------------------------------ shopfronts
# (reports 8 and 9: "the painted bays look flat, muddy and repeated"; each shop its own front, fewer and thicker
# frames with real profiles, a sign fascia per shop.)  The arcades' back walls keep one picture per wall segment,
# 1280 a bay, but it is the architecture only now: two pilasters with a bevelled profile, the glazing zones of
# both storeys dark and empty (a real shop's windows and door cut through them), a kick plate, a transom, an empty
# fascia board for the sign, the bulkhead and the deck's slab edge.  What stands in each bay comes from the map:
# the ROM's own shutters, plywood, chain-link, shelving and glass by tile number (wall sprites), and a sign plate
# per shop (below).  Three materials, one per arcade.
from tex_remake import vletters, vlayout, stains  # noqa: E402

FRONT_U = 4480.0 / 256        # units a row (the picture is 4480 high, bottom-aligned)
FRONT_MAT = {                 # pilaster, frame, fascia, bulkhead, slab
    'concrete': ((124, 120, 112), (62, 56, 48), (50, 48, 46), (128, 124, 116), (110, 106, 100)),
    'steel': ((98, 102, 100), (70, 74, 72), (40, 44, 46), (116, 118, 114), (96, 98, 96)),
    'stone': ((138, 126, 108), (60, 52, 46), (58, 50, 44), (146, 136, 120), (120, 112, 100)),
}


def _row(u):
    return 256 - u / FRONT_U


def _frontage(mat, seed):
    """One bay of an arcade's two-storey shop frontage, 128x256 (1280 x 4480 units, bottom-aligned)."""
    w, h = 128, 256
    rng = R(seed)
    pil, frm, fas, blk, slab = FRONT_MAT[mat]
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, tuple(int(v * 0.88) for v in blk)), (1, blk)], 6, 6))       # bulkhead plaster
    inner = c.mask().rect(9, 0, w - 9, h).arr()

    def band(u0, u1):
        return c.mask().rect(0, _row(u1), w, _row(u0)).arr()

    def glazing(u0, u1):
        g = c.mask().rect(11, _row(u1), w - 11, _row(u0)).arr()
        rgb = noise_rgb(c, rng, [(0, (18, 20, 24)), (1, (34, 36, 40))], 5, 5)
        refl = np.clip(1 - np.abs(((X - Y * 0.7) % 48) - 10) / 6.0, 0, 1) * 0.12
        c.over(rgb, g)
        c.over((90, 94, 100), g * refl)
        c.over((70, 66, 60), g * np.clip((Y - _row(u0) + 10) / 10, 0, 1) * 0.35)        # dust at the foot
        # the frame round it: a 2-row profile, lit top-left, dark bottom-right
        fr = np.clip(c.mask().rect(9, _row(u1) - 2, w - 9, _row(u0) + 2).arr() - g, 0, 1)
        c.over(frm, fr)
        c.mul(1.35, c.mask().rect(9, _row(u1) - 2, w - 9, _row(u1) - 1).rect(9, _row(u1) - 2, 10, _row(u0) + 2).arr())
        c.mul(0.6, c.mask().rect(9, _row(u0) + 1, w - 9, _row(u0) + 2).rect(w - 10, _row(u1) - 2, w - 9,
                                                                          _row(u0) + 2).arr())

    def board(u0, u1):
        fb = band(u0, u1) * c.mask().rect(10, 0, w - 10, h).arr()
        c.over(np.clip(noise_rgb(c, rng, [(0, tuple(int(v * 0.85) for v in fas)), (1, fas)], 8, 3), 0, 255), fb)
        c.mul(1.3, band(u1 - 20, u1) * c.mask().rect(10, 0, w - 10, h).arr())               # its flashing, lit
        c.mul(0.65, band(u0, u0 + 16) * c.mask().rect(10, 0, w - 10, h).arr())

    # ground storey: kick plate, glazing, transom, fascia board
    c.over(tuple(int(v * 0.8) for v in frm), band(0, 96) * inner)
    glazing(96, 1216)
    c.over(frm, band(1216, 1540) * inner)
    c.mul(0.8, band(1380, 1396) * inner)
    board(1560, 1980)
    # the slab edge under the deck, and its shadow on the bulkhead
    c.over(slab, band(2496, 2688))
    c.mul(1.2, band(2672, 2688))
    c.mul(0.7, band(2440, 2496))
    # upper storey: sill, glazing, fascia
    c.over(tuple(int(v * 0.8) for v in frm), band(2688, 2912) * inner)
    glazing(2912, 3948)
    board(3990, 4300)
    # pilasters, both edges, the whole height: a bevelled profile (lit face, a highlight arris, a shadowed return)
    for (x0, x1, lit) in ((0, 9, True), (w - 9, w, False)):
        pm = c.mask().rect(x0, 0, x1, h).arr()
        c.over(np.clip(noise_rgb(c, rng, [(0, tuple(int(v * 0.86) for v in pil)), (1, pil)], 3, 10), 0, 255), pm)
        if lit:
            c.mul(1.25, c.mask().rect(x1 - 2.2, 0, x1 - 1.2, h).arr())
            c.mul(0.72, c.mask().rect(x1 - 1.2, 0, x1, h).arr())
        else:
            c.mul(0.6, c.mask().rect(x0, 0, x0 + 1.2, h).arr())
            c.mul(1.2, c.mask().rect(x0 + 1.2, 0, x0 + 2.2, h).arr())
        for u in (1540, 2496, 2688, 3948):                                           # joints at the bands
            c.mul(0.78, c.mask().rect(x0, _row(u) - 0.5, x1, _row(u) + 0.5).arr())
    streaks(c, rng, 0.32, 24, colour=(0.74, 0.72, 0.68), top=int(_row(2496)))
    c.over((84, 80, 74), stretch(nz(c, 6, 4, rng), 0.45, 0.85) * 0.3 * np.ones((c.H, c.W)))
    desat(c, 0.35)
    _dirt_soft(c, rng, 0.22, 4)
    return c.result()


for _t, _n, _mat in ((22150, 'bays_pharmacy', 'stone'), (22151, 'bays_optics', 'concrete'),
                     (22152, 'bays_spincity', 'concrete'), (22153, 'bays_zapzone', 'concrete'),
                     (22154, 'bays_brandts', 'steel'), (22155, 'bays_ammodepot', 'steel'),
                     (22156, 'bays_foodcourt', 'stone'), (22157, 'bays_lit_dark', 'concrete'),
                     (22158, 'bays_candy', 'stone'), (22159, 'bays_foodcourt_up', 'stone'),
                     (22160, 'bays_tech', 'stone'), (22161, 'bays_petshop', 'steel'),
                     (22162, 'bays_arcade', 'steel'), (22163, 'bays_cinema_up', 'steel'),
                     (22164, 'bays_video_up', 'stone'), (22165, 'bays_lit_lit', 'concrete')):
    TEXTURES[:] = [t for t in TEXTURES if t[0] != _t]
    tex(_t, _n)((lambda mat=_mat, s=_t: _frontage(mat, s)))


# sign plates, one per shop (128x32, faded): the shops behind real openings that had their name painted in the bays,
# and names for the shops whose fronts are shut (22166-22183, 22187-22194)
SIGNS = [   # tile, name, text, fascia, letters
    (22166, 'sign_spin_city', 'SPIN CITY', (40, 38, 44), (170, 96, 132)),
    (22167, 'sign_zap_zone', 'ZAP ZONE', (30, 32, 46), (116, 150, 148)),
    (22168, 'sign_brandts', 'BRANDTS', (168, 158, 138), (72, 52, 42)),
    (22169, 'sign_ammo_depot', 'AMMO DEPOT', (60, 62, 44), (176, 166, 136)),
    (22170, 'sign_optics', 'OPTICS', (34, 44, 66), (188, 188, 182)),
    (22171, 'sign_pharmacy', 'PHARMACY', (164, 166, 160), (62, 116, 80)),
    (22172, 'sign_shoe_barn', 'SHOE BARN', (106, 54, 46), (182, 170, 146)),
    (22173, 'sign_photo', 'PHOTO 1 HOUR', (164, 146, 74), (108, 42, 38)),
    (22174, 'sign_cards', 'GREETING CARDS', (148, 112, 110), (70, 40, 54)),
    (22175, 'sign_tux', 'TUX RENTAL', (30, 30, 32), (160, 160, 158)),
    (22176, 'sign_keys', 'KEY CUTTING', (116, 118, 116), (36, 36, 38)),
    (22177, 'sign_vitamin', 'VITAMIN HUT', (62, 92, 60), (178, 170, 140)),
    (22178, 'sign_hobby', 'HOBBY SHOP', (56, 70, 104), (182, 170, 118)),
    (22179, 'sign_travel', 'TRAVEL', (70, 94, 98), (186, 186, 180)),
    (22180, 'sign_books', 'BOOK NOOK', (88, 66, 48), (168, 140, 84)),
    (22181, 'sign_yogurt', 'FROZEN YOGURT', (156, 148, 164), (82, 56, 92)),
    (22182, 'sign_watch', 'WATCH REPAIR', (36, 52, 44), (170, 148, 90)),
    (22183, 'sign_perfume', 'PERFUMERY', (28, 26, 30), (170, 118, 136)),
    (22187, 'sign_jewelers', 'JEWELERS', (24, 24, 28), (172, 156, 104)),
    (22188, 'sign_comics', 'COMICS', (150, 52, 40), (196, 184, 120)),
    (22189, 'sign_luggage', 'LUGGAGE', (84, 62, 44), (180, 168, 140)),
    (22190, 'sign_candles', 'CANDLES', (150, 128, 96), (70, 46, 34)),
    (22191, 'sign_tobacco', 'TOBACCO', (48, 30, 24), (182, 150, 96)),
    (22192, 'sign_tailor', 'TAILOR', (40, 44, 58), (176, 172, 160)),
    (22193, 'sign_music_box', 'MUSIC BOX', (92, 44, 70), (190, 176, 150)),
    (22194, 'sign_hair', 'HAIR SALON', (170, 160, 156), (96, 50, 72)),
]


GONE = {'TUX RENTAL': 9, 'GREETING CARDS': 13}   # the letters gone, on two of the eighteen (the last letter)


def _sign_plate(text, bg, fg, seed):
    """A shop's fascia sign, 128x32: a painted board with a steel edge, the name in vinyl or painted letters
    sized to the board, faded, on two of them the last letter gone (its unfaded patch), flaking, rain runs, grime."""
    w, h = 128, 32
    rng = R(seed)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, tuple(int(v * 0.84) for v in bg)), (1, bg)], 6, 3))
    edge = np.clip(c.mask().rect(0, 0, w, h).arr() - c.mask().rect(1.6, 1.6, w - 1.6, h - 1.6).arr(), 0, 1)
    c.over((88, 88, 86), edge)
    c.mul(1.25, c.mask().rect(0, 0, w, 0.8).arr())
    _, tot = vlayout(text, 0, 0, 1.0, 1.0, 1.3)
    sw = min(2.4, 112.0 / tot)
    sh = min(2.6, sw * 1.15)
    y0 = (h - 6 * sh) / 2
    gone = GONE.get(text, -1)
    for i, (lm, box) in enumerate(vletters(c, text, w / 2, y0, sw, sh, max(1.3, sw * 0.72), spacing=1.3)):
        if lm is None:
            continue
        if i == gone:      # the vinyl letter gone: the board under it never faded, a clean patch with a dirt rim
            c.over(tuple(min(255, int(v * 1.22 + 6)) for v in bg), lm * 0.9)
            c.mul(0.8, np.clip(blur(lm, 1) - lm, 0, 1))
            continue
        fl = (nz(c, 30, 3, rng) > 0.66).astype(float)
        c.over(fg, lm * (1 - fl) * 0.9)
        c.over(fg, lm * fl * 0.3)
    streaks(c, rng, 0.35, 30, colour=(0.7, 0.68, 0.64), top=2)
    stains(c, rng, 0.14, 3)
    desat(c, 0.3)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


for _t, _n, _txt, _bg, _fg in SIGNS:
    tex(_t, _n, kind='sign')((lambda a=_txt, b=_bg, f=_fg, s=_t: _sign_plate(a, b, f, s)))


# ------------------------------------------------------------------------------------------------ OPTICS (report 9)
@tex(22184, 'optics_frames_wall')
def optics_frames_wall():
    """OPTICS's frame wall, 64x64 (512 x 512): tan pegboard, three rows of spectacle frames on hooks, black,
    tortoiseshell and gold, faded; a third of them gone (bare hooks), a few hanging askew."""
    w = h = 64
    rng = R(62184)
    c = Canvas(w, h)
    Y, X = YX(c)
    c.put_rgb(noise_rgb(c, rng, [(0, (132, 112, 84)), (1, (150, 130, 100))], 6, 6))
    holes = c.mask()
    for yy in range(2, 64, 4):
        for xx in range(2, 64, 4):
            holes.circle(xx + 0.5, yy + 0.5, 0.45)
    c.mul(0.55, holes.arr())
    for row, yy in enumerate((12, 32, 52)):
        c.over((110, 108, 104), c.mask().rect(0, yy - 7, w, yy - 6.2).arr())         # the hook rail
        for k in range(4):
            cx = 8 + k * 16 + (row % 2) * 2
            c.over((90, 90, 88), c.mask().line([(cx, yy - 6.5), (cx, yy - 3)], 0.5).arr())   # the hook
            if rng.random() < 0.33:
                continue
            colr = [(36, 34, 32), (96, 60, 36), (150, 128, 70)][int(rng.integers(0, 3))]
            tilt = rng.uniform(-2, 2) if rng.random() < 0.2 else 0
            fr = c.mask().ellipse(cx - 6, yy - 2 + tilt, cx - 1, yy + 2 + tilt).ellipse(
                cx + 1, yy - 2 - tilt, cx + 6, yy + 2 - tilt).arr()
            inn = c.mask().ellipse(cx - 5.2, yy - 1.2 + tilt, cx - 1.8, yy + 1.2 + tilt).ellipse(
                cx + 1.8, yy - 1.2 - tilt, cx + 5.2, yy + 1.2 - tilt).arr()
            c.over(colr, np.clip(fr - inn, 0, 1))
            c.over((70, 72, 76), inn * 0.35)                                            # the lenses
            c.over(colr, c.mask().line([(cx - 1, yy - 0.5), (cx + 1, yy - 0.5)], 0.6).arr())
    desat(c, 0.3)
    _dirt_soft(c, rng, 0.3, 4)
    return c.result()


@tex(22185, 'eye_chart', kind='sign')
def eye_chart():
    """An eye chart, 32x48: a card gone cream, rows of letters smaller and smaller, a water stain, a curled
    corner."""
    w, h = 32, 48
    rng = R(62185)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (176, 168, 148)), (1, (194, 186, 166))], 4, 4))
    y = 3.0
    for text, s in (('E', 2.2), ('FP', 1.25), ('TOZ', 0.9), ('LPED', 0.7), ('PECFD', 0.55), ('EDFCZP', 0.45)):
        _paint_text(c, rng, text, 16, y, s, s, max(0.5, s * 0.55), (40, 38, 36), spacing=1.5, flake=0.8)
        y += 6 * s + 2.2
    stains(c, rng, 0.3, 2, bloom=(184, 166, 128), tide=(140, 118, 84))
    c.over((150, 142, 124), c.mask().poly([(32, 40), (32, 48), (24, 48)]).arr())
    c.mul(0.7, c.mask().line([(24, 48), (32, 40)], 0.6).arr())
    _dirt_soft(c, rng, 0.25, 3)
    return c.result()


@tex(22186, 'optics_case')
def optics_case():
    """The display counter's front, 64x32 (1024 x 512, bottom-aligned): a dark wood plinth, a brushed steel trim,
    the glass case over it (dark, a few frames on a felt shelf, the glass cracked across one pane)."""
    w, h = 64, 32
    rng = R(62186)
    c = Canvas(w, h)
    c.put_rgb(noise_rgb(c, rng, [(0, (56, 40, 30)), (1, (74, 54, 40))], 8, 3))
    glass = c.mask().rect(1, 1, w - 1, 15).arr()
    c.over(noise_rgb(c, rng, [(0, (24, 26, 30)), (1, (40, 42, 46))], 5, 3), glass)
    c.over((70, 30, 34), c.mask().rect(1, 11, w - 1, 15).arr() * 0.8)                   # the felt shelf
    for cx in (9, 22, 41, 54):
        fr = c.mask().ellipse(cx - 4, 8, cx - 0.5, 11).ellipse(cx + 0.5, 8, cx + 4, 11).arr()
        c.over((120, 110, 90), fr * 0.7)
    c.over((150, 150, 146), c.mask().rect(0, 0, w, 1).rect(0, 15, w, 16.5).arr())          # steel trim
    c.over((150, 150, 146), c.mask().rect(0, 0, 1, 16).rect(w - 1, 0, w, 16).rect(31.5, 0, 32.5, 16).arr())
    c.over((170, 176, 180), c.mask().line([(36, 2), (44, 9), (50, 14)], 0.35).line([(44, 9), (52, 5)], 0.3).arr() * 0.7)
    c.mul(0.75, c.mask().rect(0, 16.5, w, 18).arr())
    for xx in (16, 48):
        c.mul(0.8, c.mask().rect(xx - 0.4, 18, xx + 0.4, h).arr())
    streaks(c, rng, 0.25, 20, colour=(0.8, 0.76, 0.7), top=18)
    _dirt_soft(c, rng, 0.25, 4)
    return c.result()


# ------------------------------------------------------------------------------------------------ the atrium's gable ends
# (report 5: "this wall is ugly, repetitive and empty ... a cheap triangular thing; make it better designed, as a real
# mall would be").  At both ends of the skylight a steel eaves beam across the atrium (a strip of ceiling 256 under the
# eaves: its underside and its face), the skylight's glazing carried down the gable above it, and over the entrance
# hall's opening a clad bulkhead under the beam with the mall's clock.
@tex(22195, 'gable_glazing')
def gable_glazing():
    """The gable glazing, 128x128 (2048 x 2048, pegged to the beam's underside): the eaves beam's face along the foot
    (256: steel, a top flange, bolts, a splice plate every 1024, rust run from the bolts), a sill rail, then wired
    glass in four lights a 2048 (mullions every 512, as the roof's), a transom; lit by the night like the roof;
    one pane gone (its shards in the frame), two cracked, grime at the panes' feet."""
    w = h = 128
    rng = R(62195)
    c = Canvas(w, h)
    Y, X = YX(c)
    GL = 108                                                    # glass rows 0..108, the sill 108..112, the beam 112..
    glass = (Y < GL).astype(float)
    c.put_rgb(noise_rgb(c, rng, [(0, (80, 90, 114)), (1, (106, 116, 142))], 5, 9))
    c.over((128, 136, 160), glass * np.clip(1 - Y / 70.0, 0, 1) * 0.35)                # brighter toward the sky
    wire = ((np.abs(((X + Y) % 3.0) - 1.5) < 0.22) | (np.abs(((X - Y) % 3.0) - 1.5) < 0.22)).astype(float)
    c.over((150, 156, 176), wire * glass * 0.22)
    # one pane gone (third light, upper row): the night through it, a ragged rim of glass left in the frame
    gone = c.mask().rect(66, 1, 94, 52).arr()
    rim = (nz(c, 6, 6, rng) > 0.45).astype(float)
    c.over((20, 24, 38), gone * np.clip(1 - rim * c.mask().rect(66, 1, 94, 52).arr() *
                                         (1 - c.mask().rect(69, 4, 91, 49).arr()), 0, 1))
    # two cracked
    c.over((176, 182, 198), c.mask().line([(8, 70), (18, 80), (26, 98)], 0.35).line([(18, 80), (28, 74)], 0.3).arr())
    c.over((176, 182, 198), c.mask().line([(100, 10), (110, 26), (122, 30)], 0.35).line([(110, 26), (106, 44)], 0.3).arr())
    # grime at the feet of the panes (both rows), a dirty film in the lower corners
    for foot in (53, GL):
        c.over((72, 70, 64), glass * np.clip((Y - (foot - 8)) / 8.0, 0, 1) * (Y < foot) * 0.55)
    # mullions (every 32: 512), the transom (rows 53..57), the frame's top rail
    mm = c.mask()
    for k in range(5):
        mm.rect(k * 32 - 1.6, 0, k * 32 + 1.6, GL)
    mm.rect(0, 53, w, 57).rect(0, 0, w, 1.2)
    fr = mm.arr()
    c.over((54, 58, 64), fr)
    lit = c.mask()
    for k in range(5):
        lit.rect(k * 32 - 1.6, 0, k * 32 - 0.8, GL)
    c.mul(1.45, lit.rect(0, 53, w, 53.8).arr() * fr)
    # the sill rail
    c.over((118, 122, 126), c.mask().rect(0, GL, w, 112).arr())
    c.mul(0.6, c.mask().rect(0, GL, w, GL + 0.8).arr())
    # the beam's face: steel, the top flange lit, the bottom flange in shadow, splice plates and bolts
    beam = c.mask().rect(0, 112, w, h).arr()
    c.over(noise_rgb(c, rng, [(0, (76, 78, 80)), (1, (94, 96, 98))], 8, 2), beam)
    c.mul(1.3, c.mask().rect(0, 112, w, 113.4).arr())
    c.mul(0.62, c.mask().rect(0, 126.4, w, h).arr())
    for x0 in (0, 64):
        pl = c.mask().rect(x0 + 26, 113.6, x0 + 38, 126.2).arr()
        c.over((104, 106, 108), pl)
        c.mul(0.7, c.mask().rect(x0 + 37.2, 113.6, x0 + 38, 126.2).arr())
        for (bx, by) in ((x0 + 28.5, 116), (x0 + 35.5, 116), (x0 + 28.5, 123.5), (x0 + 35.5, 123.5)):
            c.over((60, 60, 62), c.mask().circle(bx, by, 0.9).arr())
            c.over((138, 84, 52), np.clip(1 - np.abs(X - bx) / 0.9, 0, 1) * (Y > by) * (Y < by + 3 + (bx % 3)) * 0.6)
    for bx in range(8, 128, 16):
        if bx % 64 in (24, 40):
            continue
        c.over((64, 64, 66), c.mask().circle(bx, 119.5, 0.8).arr())
    c.over((120, 78, 50), beam * (nz(c, 20, 3, rng) > 0.7) * 0.35)                   # rust patches
    desat(c, 0.25)
    _dirt_soft(c, rng, 0.2, 4)
    return c.result()


@tex(22196, 'atrium_bulkhead')
def atrium_bulkhead():
    """The bulkhead over the entrance hall's opening, under the eaves beam, 128x64 (2048 x 1088): big composite
    cladding panels 512 wide in two courses, warm grey, each a touch apart in tone, dark reveals, the top edge of
    each course catching the light, rain run down from the beam, grime along the foot."""
    w, h = 128, 64
    rng = R(62196)
    c = Canvas(w, h)
    base = (124, 120, 112)
    c.put_rgb(noise_rgb(c, rng, [(0, (114, 110, 102)), (1, (132, 128, 120))], 8, 6))
    for i in range(4):
        for j in range(2):
            t = rng.uniform(-9, 9)
            c.over(tuple(int(v + t) for v in base), c.mask().rect(i * 32, j * 32, i * 32 + 32, j * 32 + 32).arr() * 0.5)
    rv = c.mask()
    for i in range(5):
        rv.rect(i * 32 - 0.6, 0, i * 32 + 0.6, h)
    for j in range(3):
        rv.rect(0, j * 32 - 0.6, w, j * 32 + 0.6)
    c.over((44, 42, 40), rv.arr())
    lit = c.mask()
    for j in range(2):
        lit.rect(0, j * 32 + 0.6, w, j * 32 + 1.4)
    c.mul(1.15, lit.arr())
    streaks(c, rng, 0.32, 18, colour=(0.72, 0.68, 0.62), top=0)
    _dirt_soft(c, rng, 0.25, 4)
    desat(c, 0.3)
    return c.result()


@tex(22197, 'atrium_clock', kind='sign')
def atrium_clock():
    """The mall's clock on the bulkhead, 64x64: a steel rim, the dial gone yellow, bar ticks for the hours, the
    hands stopped at twenty past four, the glass cracked across, a run of rust from the rim's bottom."""
    w = h = 64
    rng = R(62197)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx = cy = 32
    r = np.hypot(X - cx, Y - cy)
    rim = c.mask().circle(cx, cy, 31).arr()
    c.over((96, 98, 100), rim)
    c.mul(1.3, rim * np.clip((cy - Y) / 31.0, 0, 1) * (r > 27))
    dial = c.mask().circle(cx, cy, 27).arr()
    c.over(noise_rgb(c, rng, [(0, (176, 166, 132)), (1, (194, 184, 150))], 4, 4), dial)
    for k in range(12):
        a = k * np.pi / 6
        l0 = 20 if k % 3 else 17
        p0 = (cx + l0 * np.sin(a), cy - l0 * np.cos(a))
        p1 = (cx + 24.5 * np.sin(a), cy - 24.5 * np.cos(a))
        c.over((36, 34, 32), c.mask().line([p0, p1], 1.3 if k % 3 == 0 else 0.8).arr())
    for (ang_, l, wd) in ((4.33 / 12, 13, 1.5), (20 / 60.0, 20, 1.0)):
        a = ang_ * 2 * np.pi
        c.over((30, 28, 26), c.mask().line([(cx, cy), (cx + l * np.sin(a), cy - l * np.cos(a))], wd).arr())
    c.over((30, 28, 26), c.mask().circle(cx, cy, 1.6).arr())
    c.over((210, 214, 220), c.mask().line([(10, 22), (26, 30), (40, 28), (55, 40)], 0.35).line([(26, 30), (30, 44)],
                                                                                                0.3).arr() * 0.8)
    c.over((200, 204, 210), dial * np.clip(1 - np.hypot(X - 22, Y - 20) / 14.0, 0, 1) * 0.18)        # the glass's sheen
    c.over((130, 82, 50), np.clip(1 - np.abs(X - 36) / 1.2, 0, 1) * (Y > 58) * rim * 0.6)
    desat(c, 0.25)
    _dirt_soft(c, rng, 0.2, 3)
    return c.result()


# ------------------------------------------------------------------------------------------------ the traffic cone
# (report 10: "the black lines under the cones").  The ROM's cone (978) ends in two opaque dark rows as wide as the
# whole tile, a shadow; the DN64 renderer draws a face sprite flat on the screen at its middle's depth, so sinking
# the sprite does not hide them: the mall's own cone, its base no wider than its foot, nothing under it.
@tex(22198, 'traffic_cone', kind='sprite')
def traffic_cone():
    """A traffic cone, 32x40 (the ROM cone's size at the same repeats): faded orange plastic, lit from the left
    like a cylinder, one dull reflective collar gone grey, scuffs, grime toward the foot; the square rubber base
    seen edge on, three rows, hardly wider than the foot, its top edge lit; transparent round it."""
    w, h = 32, 40
    rng = R(62198)
    c = Canvas(w, h)
    Y, X = YX(c)
    cx, top, foot = 16.0, 1.2, 37.0
    hw = np.clip(1.4 + (Y - top) / (foot - top) * (12.4 - 1.4), 0.5, None)        # the body's half width by row
    body = c.mask().poly([(cx - 1.4, top), (cx + 1.4, top), (cx + 12.4, foot), (cx - 12.4, foot)]).circle(
        cx, top + 0.6, 1.4).arr()
    s = np.clip((X - cx) / hw, -1, 1)
    lit = np.clip(0.62 + 0.5 * np.cos(np.arcsin(s) + 0.55), 0.35, 1.12)            # a cylinder lit from the left
    plastic = noise_rgb(c, rng, [(0, (198, 94, 36)), (1, (214, 108, 46))], 6, 4)
    c.over(plastic, body)
    collar = c.mask().rect(0, 13, w, 19.5).arr() * body
    c.over(noise_rgb(c, rng, [(0, (150, 148, 138)), (1, (168, 166, 156))], 5, 3), collar)
    c.mul(0.78, c.mask().rect(0, 19.5, w, 20.3).arr() * body)                       # the collar's lower edge
    c.mul(lit, body)
    # scuffs and scratches, a faded patch, grime gathered toward the foot
    for (x0, y0, x1, y1) in ((11, 24, 14, 27), (19, 9, 20.5, 12), (9, 31, 13, 33), (20, 28, 23, 30.5)):
        c.over((206, 170, 132), c.mask().line([(x0, y0), (x1, y1)], 0.45).arr() * body * 0.7)
    c.over((150, 110, 84), body * (nz(c, 7, 9, rng) > 0.66) * 0.3)
    c.mul(np.clip(1 - np.clip((Y - 26) / 11.0, 0, 1) * 0.32, 0, 1), body)
    # the base, edge on: dark rubber, its top edge catching the light, no wider than the foot by more than a texel
    base = c.mask().poly([(cx - 13.4, foot - 0.4), (cx + 13.4, foot - 0.4), (cx + 14.2, h), (cx - 14.2, h)]).arr()
    c.over(noise_rgb(c, rng, [(0, (60, 58, 54)), (1, (72, 70, 64))], 4, 2), base)
    c.mul(1.35, c.mask().rect(0, foot - 0.4, w, foot + 0.5).arr() * base)
    c.mul(0.8, c.mask().rect(0, h - 0.8, w, h).arr() * base)
    desat(c, 0.15)                              # (a prop, as the signs and cars: its colour mostly kept)
    _dirt_soft(c, rng, 0.15, 3)
    return c.result()
