# Food court and arcade dressing (tiles 22400-22408): the food court's Memphis wallpaper, two more counters on its
# south wall (WOK THIS WAY; CAPTAIN CROOK fish and chips, after the pirate-hat fish bar of Fast Times at Ridgemont
# High's mall), and the GAME OVER arcade's blacklight look (ceiling, neon-striped walls, a SPACE PARANOIDS poster
# after Tron, a ZOLTAR fortune-teller machine after Big).  Original art for this project.
#   python make_textures.py 22400 22401 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, NCOL, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, glow, px_outline, hard_alpha, vgrad, star_pts, sub, \
    blur, _fascia, _cap_strip, _box_letters, _lightbox, _soft, _blobs, _photo, _menu_light, _taped_note

TEAL, PINK, YELLOW, PEACH = (20, 170, 170), (240, 80, 150), (250, 210, 60), (250, 214, 196)


# ------------------------------------------------------------------------------------------------ food court
@tex(22400, 'fc_wall')
def fc_wall():
    """Food court wall, 64x128, one picture from the ceiling to the floor (22528 high: 704 x 1408 units, square
    pixels), seamless across: a teal cove band, peach plaster with Memphis confetti, a pink stripe, a chrome rail
    and a teal and white tile wainscot over a dark skirting."""
    w, h = 64, 128
    rng = R(400)
    base = ramp(fbm(w, h, 4, 3, rng), [(0, (236, 198, 180)), (1, (252, 220, 204))])
    c = Canvas(w, h, bg=base)
    # Memphis confetti, wrapped across the seam
    shapes = []
    for gy in range(4):
        for gx in range(2):
            shapes.append((gx * 32 + rng.uniform(4, 28), 18 + gy * 19 + rng.uniform(0, 12), (gx + gy) % 4,
                           rng.uniform(0, 6.3)))
    for (x, y, kind, a) in shapes:
        for dx in (-64, 0, 64):
            px = x + dx
            if kind == 0:      # teal squiggle
                line(c, TEAL, [(px - 6 + k * 2, y + 1.6 * math.sin(k * 1.4 + a)) for k in range(7)], 1.0)
            elif kind == 1:    # yellow triangle with a dark edge
                pts = [(px + 4.2 * math.cos(a + k * 2.094), y + 4.2 * math.sin(a + k * 2.094)) for k in range(3)]
                poly(c, (60, 40, 50), [(p[0] + 0.6, p[1] + 0.6) for p in pts])
                poly(c, YELLOW, pts)
            elif kind == 2:    # pink dot ring
                circ(c, PINK, px, y, 2.6)
                circ(c, PEACH, px, y, 1.2)
            else:              # black zigzag
                line(c, (40, 30, 40), [(px - 5 + k * 2.5, y + (1.5 if k % 2 else -1.5)) for k in range(5)], 0.8)
    for k in range(10):        # sprinkles
        x, y = rng.uniform(0, 64), rng.uniform(14, 94)
        colr = (TEAL, PINK, (120, 90, 200))[k % 3]
        for dx in (-64, 0, 64):
            rect(c, colr, x + dx, y, x + dx + 1.2, y + 1.2)
    # the top: a dark cove, the teal band, a white line
    rect(c, (40, 70, 76), 0, 0, w, 6)
    rect(c, TEAL, 0, 6, w, 10.5)
    rect(c, (250, 250, 240), 0, 10.5, w, 12)
    # the pink stripe and the chrome rail
    rect(c, PINK, 0, 95, w, 98.5)
    rect(c, (255, 150, 200), 0, 95, w, 95.8)
    rect(c, (190, 194, 200), 0, 98.5, w, 101)
    rect(c, (240, 242, 246), 0, 98.8, w, 99.5)
    rect(c, (110, 114, 120), 0, 100.4, w, 101)
    # the wainscot: 4-pixel tiles, teal and white in a check
    for ty in range(5):
        for tx in range(16):
            colr = (40, 170, 170) if (tx + ty) % 2 == 0 else (236, 240, 236)
            rect(c, colr, tx * 4, 101 + ty * 4.6, tx * 4 + 3.6, 101 + ty * 4.6 + 4.2)
    rect(c, (150, 150, 146), 0, 101, w, 124, 0.0)
    rect(c, (30, 30, 36), 0, 124, w, 128)
    rect(c, (70, 70, 80), 0, 124, w, 124.8)
    _dirt(c, rng, 0.6, 0.88, 0.16, 4)
    return c.result()


# The two counters on the south wall share the food court's worn look (the helpers live in tex_shops.py): dark
# fascias with dusty backlit letters, backlit menu boards with faded food photos, a dead lamp and a taped note.

@tex(22401, 'sign_wok', kind='sign')
def sign_wok():
    """WOK THIS WAY: dusty gold backlit letters (the H dead, the Y on a dying tube) on a dark lacquer-red fascia with
    a chipped gold key border, a round logo can with a faded wok of noodles over a flame."""
    w, h = 128, 32
    rng = R(401)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (74, 26, 22), (50, 18, 16)))
    chip = stretch(fbm(c.W, c.H, 34, 3, rng), 0.3, 0.62)
    key = c.mask()
    for x in range(30, w - 2, 6):          # the key pattern, faded gold paint
        for y0, d in ((2, 1), (29, -1)):
            key.rect(x, y0, x + 4, y0 + 0.8)
            key.rect(x + 3.2, min(y0, y0 + 2 * d), x + 4, max(y0 + 0.8, y0 + 2 * d + 0.8))
    c.over((176, 132, 66), key.arr() * chip * 0.75)

    def wok_logo(cc, fm):
        box = cc.mask().poly([(8.5, 12), (21.5, 12), (19.5, 24.5), (10.5, 24.5)]).arr() * fm
        cc.over((60, 20, 16), blur(shift_mask(box, 4, 4), 4) * fm * 0.4)
        _soft(cc, box, (236, 226, 204), rng, r=10, k=3, light=0.45, tex=0.12)
        flaps = cc.mask().poly([(8.5, 12), (15, 12), (11, 8.5)]).poly([(15, 12), (21.5, 12), (19, 8.5)]).arr() * fm
        _soft(cc, flaps, (214, 204, 182), rng, r=4, light=0.5, tex=0.1)
        cc.over((150, 140, 130), cc.mask().line([(11, 9), (15, 3.5), (19, 9)], 0.6).arr() * fm * 0.8)
        cc.over((176, 60, 44), blur(cc.mask().poly([(12.5, 16), (17.5, 16), (18.5, 17.5), (15, 16.8), (11.5, 17.5)])
                                    .rect(13.6, 17.4, 16.4, 21.5).arr(), 2) * box * 0.7)
    _lightbox(c, rng, 15, 16, 11, wok_logo, plastic=(208, 84, 54), lit=0.95)
    _box_letters(c, 'WOK THIS WAY', 78, 7, 1.36, 2.45, (240, 190, 92), rng, width=1.3, dead=(5,), dim=(11,),
                 spill=0.55)
    _dirt(c, rng, 0.6, 0.88, 0.25)
    return c.result()


@tex(22402, 'menu_wok', kind='sign')
def menu_wok():
    """WOK THIS WAY menu board: faded photos of egg rolls, kung pao and a lo mein takeout box with prices (the lo
    mein panel's lamp is dead), FREE FORTUNE COOKIE along the bottom, a NO MSG note taped on."""
    w, h = 128, 64
    rng = R(402)
    c = Canvas(w, h, bg=(34, 26, 24))
    rect(c, (164, 42, 32), 2, 2, 126, 11)
    ptext(c, 'WOK THIS WAY', 64, 3, (240, 206, 120), font='big', align='center')

    def egg_rolls(pc):
        _soft(pc, pc.mask().ellipse(22, 11, 34, 18).arr(), (214, 210, 196), rng, r=6, light=0.4)
        _soft(pc, pc.mask().ellipse(23.5, 12, 32.5, 16).arr(), (196, 70, 40), rng, r=3, light=-0.2, spec=0.4)
        for k, (x0, y0) in enumerate(((3, 9), (6, 4))):
            pc.over((30, 18, 12), blur(pc.mask().poly([(x0, y0 + 6), (x0 + 20, y0 + 1), (x0 + 21, y0 + 7), (x0 + 1, y0 + 12)]).arr(), 5) * 0.5)
            roll = pc.mask().poly([(x0, y0 + 4), (x0 + 19, y0 - 1), (x0 + 21, y0 + 4), (x0 + 2, y0 + 9)]).arr()
            _soft(pc, roll, (196, 128, 52), rng, r=10, k=3, light=0.6, tex=0.35, hi=(236, 186, 104), cells=28, spec=0.3)

    def bowl(food):
        def draw(pc):
            pc.over((30, 18, 12), blur(pc.mask().ellipse(5, 14, 33, 21).arr(), 5) * 0.5)
            b = np.clip(pc.mask().ellipse(5, 5, 31, 12).poly([(5, 8.5), (31, 8.5), (26, 19), (10, 19)]).arr(), 0, 1)
            _soft(pc, b, (226, 222, 212), rng, r=12, k=3, light=0.5, spec=0.3)
            pc.over((70, 100, 150), pc.mask().rect(5, 13, 31, 14.4).arr() * b * 0.6)
            top = pc.mask().ellipse(6.5, 5.8, 29.5, 11).arr()
            food(pc, top)
            pc.over((120, 80, 50), blur(pc.mask().line([(18, -1), (31, 8)], 0.9).line([(21, -1), (33, 6)], 0.9).arr(), 2) * 0.9)
        return draw

    def kung_pao(pc, top):
        _soft(pc, top, (150, 70, 34), rng, r=3, light=0.2, tex=0.3)
        _soft(pc, _blobs(pc, rng, 18, 8.4, 10, 2, 12, 1.2, 1.9, 0.7) * top, (204, 120, 54), rng, r=3, light=0.6, spec=0.5)
        _soft(pc, _blobs(pc, rng, 18, 8.4, 10, 2, 5, 0.7, 1.0, 0.7) * top, (190, 40, 30), rng, r=2, light=0.5, spec=0.4)
        _soft(pc, _blobs(pc, rng, 18, 8.4, 10, 2, 5, 0.6, 0.9, 0.7) * top, (90, 140, 60), rng, r=2, light=0.4)

    def lo_mein(pc):
        pc.over((30, 18, 12), blur(pc.mask().ellipse(8, 15, 30, 21).arr(), 5) * 0.5)
        box = pc.mask().poly([(9, 7), (27, 7), (25, 19.5), (11, 19.5)]).arr()
        _soft(pc, box, (226, 222, 210), rng, r=10, k=3, light=0.5, tex=0.12)
        pc.over((170, 50, 40), blur(pc.mask().poly([(15, 11), (21, 11), (22, 13), (18, 12.2), (14, 13)]).rect(16.4, 13, 19.6, 17).arr(), 2) * box * 0.6)
        nd = pc.mask()
        for k in range(7):
            x = 10 + k * 2.4
            nd.line([(x, 8), (x + 1.4, 4 - (k % 3)), (x + 2.6, 5.5 + (k % 2)), (x + 3.4, 8)], 0.9)
        _soft(pc, nd.arr(), (230, 200, 120), rng, r=3, light=0.5, spec=0.3)
        _soft(pc, _blobs(pc, rng, 18, 6, 6, 1.5, 4, 0.6, 0.9), (90, 140, 60), rng, r=2, light=0.4)
        pc.over((150, 104, 60), blur(pc.mask().line([(20, 9), (31, -2)], 0.9).line([(22, 9), (34, 0)], 0.9).arr(), 2) * 0.9)

    items = (('EGG ROLL', '$0.99', egg_rolls), ('KUNG PAO', '$2.99', bowl(kung_pao)), ('LO MEIN', '$2.49', lo_mein))
    panels = []
    for i, (name, price, pic) in enumerate(items):
        x0 = 3 + i * 41
        rect(c, (236, 228, 206), x0, 13, x0 + 40, 52)
        sub(c, _photo(36, 21, rng, ((120, 46, 36), (70, 30, 24)), pic, fade=0.12), x0 + 2, 15)
        ptext(c, name, x0 + 20, 38, (126, 94, 78), align='center')
        ptext(c, price, x0 + 20, 44, (204, 54, 36), font='big', align='center')
        panels.append((x0, 13, x0 + 40, 52))
    rect(c, (206, 170, 76), 2, 54, 126, 62)
    ck = c.mask().ellipse(6, 55, 16, 61).arr()
    _soft(c, ck, (214, 158, 70), rng, r=6, light=0.5, tex=0.2, hi=(240, 196, 110))
    c.over((150, 100, 40), blur(c.mask().line([(8, 58.5), (11, 57.5), (14, 58.5)], 0.5).arr(), 2) * 0.6)
    ptext(c, 'FREE FORTUNE COOKIE', 68, 56, (150, 56, 34), align='center')
    panels += [(2, 2, 126, 11), (2, 54, 126, 62)]
    c.mul(col((1.0, 0.96, 0.84)))
    _menu_light(c, panels, rng, dead=(2,))
    _frame(c, w, h, (88, 82, 76), 2)
    _taped_note(c, rng, 4, 13.5, 17, 13, ['NO', 'MSG'], tilt=-0.07)
    c.mul(1 - 0.2 * stretch(fbm(c.W, c.H, 6, 4, rng), 0.55, 0.9))
    _dirt(c, rng, 0.62, 0.9, 0.18)
    return c.result()


@tex(22403, 'sign_crook', kind='sign')
def sign_crook():
    """CAPTAIN CROOK / FISH & CHIPS: cream backlit letters (the second O dead) and FISH & CHIPS in amber ones on a
    faded navy fascia with painted waves along the bottom, a logo can with a faded fish in a tricorn."""
    w, h = 128, 32
    rng = R(403)
    c = Canvas(w, h, bg=_fascia(w, h, rng, (40, 50, 74), (26, 34, 54)))
    _cap_strip(c, rng, 0, 1.5, (100, 98, 92))
    xs = np.arange(c.W) / c.ss
    Y = np.arange(c.H)[:, None] / c.ss
    crest = 27.5 + 1.3 * np.sin(xs * 0.75)[None, :] + 0.6 * np.sin(xs * 0.23 + 1)[None, :]
    wave = blur(np.clip((Y - crest) * 1.5, 0, 1), 3) * (1 - 0.5 * stretch(fbm(c.W, c.H, 26, 3, rng), 0.5, 0.75))
    c.over((60, 98, 130), wave * 0.75)
    foam = blur(np.clip(1 - np.abs(Y - crest) * 1.6, 0, 1), 2) * stretch(fbm(c.W, c.H, 30, 3, rng), 0.35, 0.7)
    c.over((176, 188, 190), foam * 0.5)

    def fish_logo(cc, fm):
        body = cc.mask().ellipse(5, 13, 22, 23).poly([(20, 18), (27, 13), (26.5, 23)]).arr() * fm
        _soft(cc, np.clip(body, 0, 1), (226, 150, 60), rng, r=10, k=3, light=0.5, tex=0.18, hi=(244, 196, 110))
        cc.over((70, 40, 24), blur(cc.mask().circle(9.6, 17, 1.1).arr(), 2) * fm)
        cc.over((150, 80, 40), blur(cc.mask().line([(6, 20.5), (9, 21.5), (12, 20.8)], 0.5).arr(), 2) * fm * 0.7)
        hat = cc.mask().poly([(4, 13.5), (8, 8), (13.5, 6), (19, 8), (23, 13.5), (13.5, 11.5)]).arr() * fm
        _soft(cc, hat, (60, 54, 60), rng, r=6, k=2, light=0.5, tex=0.15)
        cc.over((200, 170, 100), blur(cc.mask().line([(4, 13.5), (13.5, 11.5), (23, 13.5)], 0.5).arr(), 2) * fm * 0.6)
    _lightbox(c, rng, 15, 15.5, 11, fish_logo, plastic=(214, 222, 220), lit=0.88)
    _box_letters(c, 'CAPTAIN CROOK', 78, 3, 1.08, 1.7, (232, 222, 190), rng, width=1.3, dead=(10,), spill=0.45,
                 spill_r=8, ret=(1, 2), hot=0.35)
    _box_letters(c, 'FISH & CHIPS', 78, 17.5, 1.2, 0.95, (240, 178, 74), rng, width=1.3, spill=0.4, spill_r=6,
                 ret=(1, 2), hot=0.4)
    _dirt(c, rng, 0.6, 0.88, 0.25)
    return c.result()


@tex(22404, 'menu_crook', kind='sign')
def menu_crook():
    """CAPTAIN CROOK menu on a ship's plank board: faded photos of fish and chips, a clam basket and fried shrimp with
    prices (the shrimp panel's lamp is dead), CREW WANTED - HAT PROVIDED along the bottom, a GONE FISHIN' note."""
    w, h = 128, 64
    rng = R(404)
    Yp, Xp = np.mgrid[0:h, 0:w]
    grain = fbm(w, h, 2, 4, rng, cy=16)
    planks = ramp(grain, [(0, (70, 46, 28)), (0.5, (104, 70, 42)), (1, (128, 88, 54))])
    planks = shade(planks, 0.9 + 0.2 * stretch(fbm(w, h, 24, 3, rng, cy=2), 0.2, 0.8))
    for y in (12, 25, 38, 51):
        planks[y] *= 0.55
        planks[y + 1] *= 0.85
    c = Canvas(w, h, bg=planks)
    for (x, y) in ((6, 15), (122, 15), (6, 41), (122, 41), (64, 28), (64, 54)):
        circ(c, (60, 50, 44), x, y, 0.8)
        circ(c, (120, 110, 100), x - 0.3, y - 0.3, 0.35)
    rect(c, (40, 54, 88), 2, 2, 126, 11)
    ptext(c, 'CAPTAIN CROOK', 64, 3, (236, 222, 180), font='big', align='center')

    def fish_chips(pc):
        pc.over((20, 24, 30), blur(pc.mask().ellipse(2, 14, 34, 21).arr(), 5) * 0.5)
        bask = pc.mask().poly([(2, 10), (34, 10), (31, 19.5), (5, 19.5)]).arr()
        _soft(pc, bask, (226, 214, 190), rng, r=8, k=3, light=0.4)
        fries = pc.mask()
        for k in range(8):
            x = 4 + k * 1.7
            fries.line([(x, 11), (x + rng.uniform(-1.5, 1.5), 3 + (k % 3))], 1.0)
        _soft(pc, fries.arr(), (234, 196, 100), rng, r=2, light=0.5, tex=0.2)
        fish = pc.mask().ellipse(14, 4, 33, 12).arr()
        _soft(pc, fish, (196, 128, 56), rng, r=10, k=3, light=0.6, tex=0.4, hi=(236, 190, 110), cells=30, spec=0.35)
        _soft(pc, pc.mask().poly([(28, 12), (33, 9), (33.5, 14)]).arr(), (234, 220, 110), rng, r=3, light=0.5)

    def clams(pc):
        pc.over((20, 24, 30), blur(pc.mask().ellipse(2, 14, 34, 21).arr(), 5) * 0.5)
        boat = pc.mask().poly([(2, 11), (34, 11), (30, 19.5), (6, 19.5)]).arr()
        _soft(pc, boat, (228, 222, 210), rng, r=8, k=3, light=0.4)
        pile = _blobs(pc, rng, 18, 8.5, 13, 3.5, 22, 1.4, 2.4, 0.8)
        _soft(pc, pile * (1 - pc.mask().rect(0, 12.5, 36, 21).arr()), (200, 136, 62), rng, r=4, light=0.6, tex=0.35,
              hi=(236, 190, 110), cells=30, spec=0.3)

    def shrimp(pc):
        pc.over((20, 24, 30), blur(pc.mask().ellipse(2, 14, 34, 21).arr(), 5) * 0.5)
        bask = pc.mask().poly([(2, 11), (34, 11), (31, 19.5), (5, 19.5)]).arr()
        _soft(pc, bask, (200, 176, 130), rng, r=8, k=3, light=0.4, tex=0.3)
        for k in range(3):
            x = 4 + k * 9.5
            curl = pc.mask().ellipse(x, 4, x + 9, 12).arr() * (1 - pc.mask().ellipse(x + 3, 6.5, x + 7.5, 11).arr())
            _soft(pc, curl, (204, 136, 60), rng, r=4, light=0.6, tex=0.35, hi=(236, 186, 104), cells=30)
            _soft(pc, pc.mask().poly([(x + 7, 11), (x + 10, 10), (x + 9.5, 13)]).arr(), (220, 100, 60), rng, r=2)
        _soft(pc, pc.mask().poly([(27, 12), (33, 8.5), (33.5, 14)]).arr(), (234, 220, 110), rng, r=3, light=0.5)

    items = (('FISH+CHIPS', '$2.99', fish_chips), ('CLAMS', '$3.49', clams), ('SHRIMP', '$3.99', shrimp))
    panels = []
    for i, (name, price, pic) in enumerate(items):
        x0 = 3 + i * 41
        rect(c, (234, 226, 200), x0, 13, x0 + 40, 52)
        sub(c, _photo(36, 21, rng, ((70, 104, 140), (40, 64, 92)), pic, fade=0.12), x0 + 2, 15)
        ptext(c, name, x0 + 20, 38, (100, 100, 120), align='center')
        ptext(c, price, x0 + 20, 44, (200, 58, 40), font='big', align='center')
        panels.append((x0, 13, x0 + 40, 52))
    rect(c, (206, 172, 82), 2, 54, 126, 62)
    ptext(c, 'CREW WANTED - HAT PROVIDED', 64, 56, (90, 92, 120), align='center')
    panels += [(2, 2, 126, 11), (2, 54, 126, 62)]
    c.mul(col((1.0, 0.96, 0.85)))
    _menu_light(c, panels, rng, dead=(2,))
    _frame(c, w, h, (60, 40, 26), 2)
    _taped_note(c, rng, 93, 14, 30, 13, ['GONE', "FISHIN'"], tilt=0.05)
    c.mul(1 - 0.2 * stretch(fbm(c.W, c.H, 6, 4, rng), 0.55, 0.9))
    _dirt(c, rng, 0.62, 0.9, 0.18)
    return c.result()


# ------------------------------------------------------------------------------------------------ GAME OVER
NEON = [(255, 50, 190), (40, 230, 255), (255, 230, 40), (120, 255, 90), (150, 90, 255)]


@tex(22405, 'arcade_ceil')
def arcade_ceil():
    """The arcade's black-painted ceiling, seamless: dark tiles with purple seams and blacklight stars."""
    w = h = 64
    rng = R(405)
    base = ramp(fbm(w, h, 6, 3, rng), [(0, (10, 8, 18)), (1, (24, 20, 36))])
    c = Canvas(w, h, bg=base)
    for k in (0, 32):
        rect(c, (50, 30, 80), k, 0, k + 1, h)
        rect(c, (50, 30, 80), 0, k, w, k + 1)
    for i in range(10):
        x, y = rng.uniform(0, 64), rng.uniform(0, 64)
        colr = NEON[i % len(NEON)]
        r = rng.uniform(0.9, 1.3)
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                if i % 3 == 0:
                    poly(c, colr, star_pts(x + dx, y + dy, r * 1.6, r * 0.7))
                    circ(c, (255, 255, 255), x + dx, y + dy, 0.4)
                else:
                    circ(c, colr, x + dx, y + dy, r * 0.55)
    return c.result()


@tex(22406, 'arcade_wall')
def arcade_wall():
    """The arcade's wall, 64x128 from the ceiling to the floor (512 x 1024 units), seamless across: black paint
    with a cyan neon tube at the top, a pink one over the cabinets, blacklight squiggles, a purple skirting."""
    w, h = 64, 128
    rng = R(406)
    base = ramp(fbm(w, h, 4, 3, rng), [(0, (12, 8, 20)), (1, (30, 22, 44))])
    c = Canvas(w, h, bg=base)
    # blacklight paint: squiggles, triangles, rings, zigzags
    for i in range(10):
        x, y = (i % 2) * 32 + rng.uniform(6, 26), 44 + (i // 2) * 14 + rng.uniform(0, 6)
        colr = NEON[i % len(NEON)]
        a = rng.uniform(0, 6.3)
        kind = i % 4
        for dx in (-64, 0, 64):
            px = x + dx
            if kind == 0:
                line(c, colr, [(px - 6 + k * 2, y + 1.8 * math.sin(k * 1.3 + a)) for k in range(7)], 1.5)
            elif kind == 1:
                poly(c, colr, [(px + 4 * math.cos(a + k * 2.094), y + 4 * math.sin(a + k * 2.094)) for k in range(3)])
            elif kind == 2:
                circ(c, colr, px, y, 3.0)
                circ(c, (20, 14, 30), px, y, 1.5)
            else:
                line(c, colr, [(px - 5 + k * 2.5, y + (1.8 if k % 2 else -1.8)) for k in range(5)], 1.4)
    # neon tubes: a tight glow on the black paint, the tube, a white-hot core
    for (y, colr, core) in ((7, (40, 230, 255), (230, 255, 255)), (33, (255, 50, 190), (255, 225, 245))):
        m = c.mask().rect(0, y - 1.5, w, y + 1.5).arr()
        glow(c, m, colr, 3, 0.9, wrap=True)
        c.over(colr, m)
        c.over(core, c.mask().rect(0, y - 0.6, w, y + 0.6).arr())
        for bx in (8, 40):         # tube clips
            rect(c, (110, 110, 120), bx, y - 2, bx + 2, y + 2)
    rect(c, (60, 30, 110), 0, 116, w, 119)
    rect(c, (150, 90, 255), 0, 116, w, 116.8)
    rect(c, (10, 8, 14), 0, 119, w, 128)
    _dirt(c, rng, 0.62, 0.9, 0.18, 4)
    return c.result()


@tex(22407, 'poster_paranoids', kind='sign')
def poster_paranoids():
    """SPACE PARANOIDS arcade poster: a wireframe tank on a glowing grid under a dark sky, HIGH SCORE FLYNN."""
    w, h = 64, 96
    rng = R(407)
    c = Canvas(w, h, bg=vgrad(w, h, [(0, (6, 4, 20)), (0.6, (20, 10, 50)), (1, (4, 4, 12))]))
    for i in range(18):
        circ(c, (200, 220, 255), rng.uniform(2, 62), rng.uniform(16, 50), rng.uniform(0.3, 0.6))
    # the grid: lines to the vanishing point and receding cross lines
    hz, vx = 56, 32
    gm = c.mask()
    for k in range(-8, 9):
        gm.line([(vx, hz), (vx + k * 9, 96)], 0.6)
    yv = hz
    for k in range(9):
        yv += 1.2 + k * 1.1
        gm.line([(0, yv), (64, yv)], 0.6)
    g = gm.arr()
    glow(c, g, (20, 160, 255), 4, 1.0)
    c.over((80, 200, 255), g)
    rect(c, (255, 120, 30), 0, hz - 0.5, w, hz + 0.5)
    # the tank: an angular wireframe, glowing orange
    tm = c.mask()
    body = [(14, 70), (50, 70), (54, 64), (46, 58), (18, 58), (10, 64), (14, 70)]
    tm.line(body, 0.9)
    tm.line([(22, 58), (26, 51), (40, 51), (43, 58)], 0.9)
    tm.line([(33, 54), (58, 49)], 1.0)
    for k in range(4):
        tm.line([(16 + k * 10, 70), (18 + k * 10, 64)], 0.6)
    t = tm.arr()
    glow(c, t, (255, 100, 20), 5, 1.2)
    c.over((255, 160, 60), t)
    draw_text(c, 'SPACE', 32, 4, 1.4, 1.5, (255, 170, 50), width=1.2, align='center', outline=(80, 20, 0), ow=0.7,
              grad=((255, 230, 120), (255, 110, 20)))
    draw_text(c, 'PARANOIDS', 32, 16, 0.98, 1.3, (80, 210, 255), width=1.2, align='center', outline=(0, 30, 80),
              ow=0.7)
    rect(c, (0, 0, 0), 4, 80, 60, 92, 0.6)
    ptext(c, 'HIGH SCORE', 32, 81, (255, 255, 255), align='center')
    ptext(c, 'FLYNN', 32, 87, (255, 220, 60), align='center')
    _frame(c, w, h, (200, 200, 210), 1)
    _dirt(c, rng, 0.6, 0.88, 0.25)
    return c.result()


@tex(22408, 'zoltar', kind='sprite')
def zoltar():
    """ZOLTAR fortune-teller machine, 64x128: a gilded booth with a glass case, the turbaned seer with his crystal
    ball inside, bulbs round the crest, the ZOLTAR SPEAKS plaque, coin and card slots on the cabinet."""
    w, h = 64, 128
    rng = R(408)
    c = Canvas(w, h)
    WOOD, WOOD_D, GOLD, GOLD_D = (120, 30, 30), (70, 16, 18), (240, 190, 70), (160, 110, 30)
    # crest
    poly(c, GOLD_D, [(4, 22), (8, 10), (20, 4), (32, 2), (44, 4), (56, 10), (60, 22)])
    poly(c, WOOD, [(7, 22), (10, 12), (21, 7), (32, 5), (43, 7), (54, 12), (57, 22)])
    for k in range(9):
        a = math.pi * (0.1 + 0.8 * k / 8)
        bx, by = 32 - 25 * math.cos(a), 22 - 17 * math.sin(a)
        circ(c, (255, 250, 200), bx, by, 1.3)
    draw_text(c, 'ZOLTAR', 32, 12, 0.92, 1.05, GOLD, width=1.3, align='center', outline=(60, 10, 10), ow=0.6)
    # the glass case
    rect(c, GOLD_D, 3, 22, 61, 72)
    rect(c, (30, 14, 40), 6, 25, 58, 69)
    glow_m = c.mask().ellipse(16, 30, 48, 66).arr()
    c.over((80, 40, 110), glow_m * 0.6)
    # the seer: turban, face, beard, robe, hands round the ball
    poly(c, (90, 20, 100), [(14, 69), (18, 52), (46, 52), (50, 69)])
    poly(c, (130, 40, 140), [(20, 69), (24, 54), (40, 54), (44, 69)])
    ell(c, (200, 150, 110), 24, 36, 40, 54)
    ell(c, (170, 30, 30), 21, 27, 43, 41)
    ell(c, (220, 60, 50), 23, 28, 41, 38)
    circ(c, (60, 220, 120), 32, 35, 1.6)
    rect(c, (240, 220, 120), 31.4, 30, 32.6, 34)
    for ex in (28.5, 35.5):
        rect(c, (20, 10, 10), ex - 2, 42, ex + 2, 42.8)
        circ(c, (255, 240, 120), ex, 44, 1.1)
        circ(c, (20, 10, 10), ex, 44, 0.5)
    poly(c, (20, 12, 12), [(25, 47), (32, 48), (39, 47), (37, 50), (32, 49.5), (27, 50)])
    poly(c, (20, 12, 12), [(29, 51), (35, 51), (32, 58)])
    circ(c, (80, 160, 255), 32, 62, 5.0)
    circ(c, (190, 230, 255), 30.5, 60.5, 1.6)
    rect(c, (60, 50, 60), 27, 66, 37, 68)
    for hx in (24, 40):
        ell(c, (200, 150, 110), hx - 3, 57, hx + 3, 63)
    rect(c, (255, 255, 255), 8, 26, 10, 66, 0.25)
    rect(c, GOLD, 3, 22, 61, 23.5)
    # the cabinet
    rect(c, WOOD_D, 4, 72, 60, 124)
    rect(c, WOOD, 6, 74, 58, 122)
    rrect(c, GOLD_D, 12, 76, 52, 92, 2)
    rrect(c, (40, 10, 14), 13, 77, 51, 91, 1.5)
    ptext(c, 'ZOLTAR', 32, 78, GOLD, align='center')
    ptext(c, 'SPEAKS', 32, 85, (255, 240, 200), align='center')
    rect(c, GOLD_D, 15, 94, 27, 104)
    rect(c, (30, 30, 34), 20, 96, 22, 102)
    ptext(c, '25C', 21, 105, GOLD, align='center')
    rect(c, GOLD_D, 36, 96, 50, 102)
    rect(c, (20, 20, 24), 38, 98, 48, 100)
    rect(c, (240, 230, 200), 41, 99, 45, 103)
    for k in range(3):
        rect(c, GOLD, 6, 108 + k * 4, 58, 108.6 + k * 4)
    rect(c, (20, 14, 14), 2, 122, 62, 127)
    rect(c, GOLD_D, 2, 122, 62, 123)
    _dirt(c, rng, 0.62, 0.9, 0.22, 4)
    return px_outline(hard_alpha(c.result()), (20, 12, 12))


for _t in range(22400, 22409):
    NCOL[_t] = 32
