# More of the STARLIGHT MALL's outside (tiles 22380-22389): a blimp over the mall, a TV-show billboard
# across the street, flower beds and shrubs, the cart corral's sign, the parking attendant's booth and its
# barrier, and a glowing briefcase in the security office.  Everything is drawn procedurally for this
# project (parody names, original art).
#   python make_textures.py 22380 22381 ...      (build only these tiles)
import math

import numpy as np

from make_textures import tex, R, yy_xx, NCOL, _panel_bg, _frame, _dirt
from texlib import *  # noqa: F401,F403
from tex_shops import rect, ell, circ, poly, line, rrect, ptext, ptw, glow, px_outline, hard_alpha, vgrad, star_pts, \
    blur, tiny_mask, relief


@tex(22380, 'billboard_world', kind='sign')
def billboard_world():
    """A sun-faded billboard, THE WORLD IS YOURS over a globe in a sunset (a Scarface nod; it was a blimp, paper
    thin from the side): the colours bleached, paper strips peeled off down to the grey backing.  Steel frame and a
    catwalk along the bottom like the other boards."""
    w, h = 256, 128
    rng = R(380)
    c = Canvas(w, h, bg=(40, 42, 40))
    face = c.mask().rect(5, 5, 251, 101).arr()
    c.over(vgrad(w, h, [(0, (176, 150, 150)), (0.45, (206, 160, 128)), (0.8, (214, 186, 140)), (1, (196, 182, 150))],
                 5, 101), face)
    # the globe low on the left, bleached blue with ochre land
    g = c.mask().ellipse(18, 34, 84, 100).arr() * face
    c.over((60, 64, 70), np.clip(dilate(g, 2), 0, 1) * face)
    c.over(vgrad(w, h, [(0, (150, 172, 186)), (1, (104, 128, 146))], 34, 100), g)
    land = stretch(fbm(c.W, c.H, 14, 3, rng), 0.55, 0.62) * g
    c.over((170, 156, 110), land)
    for k in range(1, 4):                                    # meridians
        line(c, (124, 142, 156), [(51 + (k - 2) * 14, 35), (51 + (k - 2) * 18, 67), (51 + (k - 2) * 14, 99)], 0.7)
    line(c, (124, 142, 156), [(19, 67), (83, 67)], 0.7)
    c.over((230, 226, 210), c.mask().ellipse(30, 42, 52, 58).arr() * g * 0.35)
    # the line, faded red over the sky
    draw_text(c, 'THE WORLD', 166, 14, 2.0, 3.0, (176, 70, 60), width=1.3, align='center', outline=(222, 206, 186),
              ow=1.0, shadow=(110, 80, 70), sd=(1, 2))
    draw_text(c, 'IS YOURS', 166, 46, 2.0, 3.0, (176, 70, 60), width=1.3, align='center', outline=(222, 206, 186),
              ow=1.0, shadow=(110, 80, 70), sd=(1, 2))
    rect(c, (150, 132, 116), 112, 82, 226, 92)
    ptext(c, 'PAN-GLOBE AIR', 169, 84, (226, 214, 196), align='center')
    # sun bleach, water streaks and peeled strips down to the grey backing (torn edges, a curl of paper)
    c.mul(1.0 + 0.10 * stretch(fbm(c.W, c.H, 40, 3, rng, cy=2), 0.3, 0.8) * face)
    streak = stretch(fbm(c.W, c.H, 20, 3, rng, cy=3), 0.6, 0.85) * face
    c.over((120, 104, 92), streak * 0.30)
    for (x0, y0, x1, y1) in ((8, 5, 26, 28), (204, 76, 224, 101), (236, 5, 251, 40), (72, 82, 90, 101)):
        torn = c.mask().poly([(x0, y0), (x1, y0), (x1 - 2, (y0 + y1) / 2), (x1 + 1, y1), (x0 + 3, y1),
                              (x0 - 1, (y0 + y1) * 0.55)]).arr() * face
        c.over((112, 112, 106), torn)
        c.over((90, 90, 86), torn * stretch(fbm(c.W, c.H, 6, 2, rng), 0.5, 0.8))
        line(c, (220, 210, 190), [(x1 - 2, (y0 + y1) / 2), (x1 + 4, (y0 + y1) / 2 + 6)], 1.2)
    _frame(c, w, 106, (66, 70, 66), 5)
    c.over((30, 32, 30), c.mask().rect(0, 106, 256, 128).arr())
    c.over((86, 88, 84), c.mask().rect(0, 106, 256, 112).arr())
    slots = c.mask()
    for sx in range(1, 256, 3):
        slots.rect(sx, 107, sx + 1.5, 111)
    c.over((40, 42, 40), slots.arr())
    posts = c.mask()
    for sx in range(8, 256, 30):
        posts.rect(sx, 112, sx + 1.5, 128)
    c.over((80, 82, 78), posts.arr())
    _dirt(c, rng, 0.6, 0.88, 0.3)
    return c.result()


@tex(22381, 'billboard_dollar', kind='sign')
def billboard_dollar():
    """TV billboard, sun-faded: I'D BUY THAT FOR A DOLLAR! in big condensed print over a half-tone photo of a grinning
    host in big glasses, the WEEKNIGHTS 8 PM / ONLY ON CH 6 line by a channel 6 bug.  The paper went in six sheets
    (slightly misregistered at the seams); reds and yellows have bleached, strips have torn or peeled away down to the
    grey backing, rust runs from the bolts.  Steel frame, catwalk with lamps along the bottom (like the OBEY board)."""
    w, h = 256, 128
    rng = R(381)
    c = Canvas(w, h, bg=(40, 42, 40))
    s = c.ss
    Y, X = np.mgrid[0:c.H, 0:c.W] / s
    face = c.mask().rect(5, 5, 251, 101).arr()
    # ---- the print, on its own layer: faded yellow paper, the host's half-tone photo, the lettering
    pc = Canvas(w, h)
    bleach = np.clip(0.42 + 0.35 * fbm(c.W, c.H, 6, 3, rng) + 0.2 * np.clip(1 - (Y - 5) / 60, 0, 1), 0, 1)
    pc.put_rgb(mix(np.ones((c.H, c.W, 3)) * col((238, 196, 76)), np.ones((c.H, c.W, 3)) * col((228, 216, 176)), bleach))
    halo = np.exp(-(((X - 48) / 46) ** 2 + ((Y - 50) / 50) ** 2))
    pc.over((226, 160, 96), halo * 0.35 * (1 - bleach * 0.6))
    # tone of the photo (0 paper .. 1 full ink): round forms lit from the upper left, like a studio portrait
    T = np.zeros((c.H, c.W))
    L = np.array([-0.55, -0.6, 0.58])
    L /= np.linalg.norm(L)

    def ball(cx, cy, rx, ry):
        nx, ny = (X - cx) / rx, (Y - cy) / ry
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        return np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)

    def lay(m, tone):
        nonlocal T
        T = T * (1 - m) + tone * m
    suit = c.mask().poly([(4, 101), (10, 84), (24, 74), (38, 70), (58, 70), (72, 74), (80, 80), (84, 101)]).arr()
    lay(suit, 0.9 - 0.35 * ball(46, 100, 46, 34))
    lay(c.mask().poly([(32, 70), (40, 70), (46, 92), (36, 94)]).poly([(64, 70), (56, 70), (50, 92), (60, 94)]).arr(),
        0.8 - 0.3 * ball(46, 90, 22, 26))
    lay(c.mask().poly([(39, 70), (57, 70), (52, 92), (44, 92)]).arr(), 0.12 + 0.2 * np.clip((X - 46) / 8, 0, 1))
    lay(c.mask().poly([(41, 76), (48, 79), (41, 83)]).poly([(55, 76), (48, 79), (55, 83)]).circle(48, 79, 1.6).arr(), 0.88)
    lay(c.mask().rect(40, 58, 56, 72).arr(), 0.7 - 0.3 * ball(46, 64, 10, 12))
    # the thumbs-up: a sleeve up from the bottom right, the cuff, the fist and thumb
    lay(c.mask().poly([(76, 101), (92, 101), (90, 80), (80, 76)]).arr(), 0.88 - 0.3 * ball(84, 90, 10, 16))
    lay(c.mask().rect(78, 74, 91, 80).arr(), 0.1)
    hand = np.clip(c.mask().ellipse(74, 58, 92, 76).arr() + c.mask().ellipse(79, 44, 86, 62).arr(), 0, 1)
    lay(hand, 0.6 - 0.6 * np.maximum(ball(83, 67, 9, 9), ball(82.5, 53, 3.5, 9)) ** 0.7)
    T = T + 0.2 * c.mask().line([(76, 64), (88, 64)], 0.8).line([(76, 68), (88, 68)], 0.8).line([(77, 72), (88, 72)], 0.8).arr() * hand
    ears = c.mask().ellipse(27, 38, 33, 52).ellipse(63, 38, 69, 52).arr()
    lay(ears, 0.6 - 0.5 * np.maximum(ball(30, 45, 3, 7), ball(66, 45, 3, 7)) ** 0.7)
    head = c.mask().ellipse(30, 18, 66, 68).arr()
    lay(head, 0.56 - 0.6 * ball(47, 42, 18, 25) ** 0.7)
    hair = np.clip(c.mask().ellipse(29, 11, 67, 36).ellipse(30, 24, 33, 42).ellipse(63, 24, 66, 42).arr()
                   - c.mask().ellipse(33, 23, 63, 64).arr(), 0, 1) * np.clip(head + c.mask().rect(0, 0, 256, 30).arr(), 0, 1)
    lay(hair, 0.95 - 0.3 * ball(46, 22, 20, 12))
    T = T + 0.18 * blur(c.mask().ellipse(33, 22, 63, 30).arr(), 6) * head * (1 - hair)
    T = T - 0.3 * blur(c.mask().line([(35, 20), (44, 14), (56, 14.5), (62, 19)], 2.4).arr(), 4) * hair
    T = T + 0.2 * blur(c.mask().ellipse(35, 37, 46, 48).ellipse(51, 37, 62, 48).arr(), 6) * head
    brows = c.mask().line([(35.5, 33), (41, 30.5), (46, 32.5)], 1.6).line([(51, 32.5), (56, 30.5), (61.5, 33)], 1.6).arr()
    T = np.maximum(T, brows * 0.8)
    for gx in (34.5, 50.5):
        rim = np.clip(c.mask().ellipse(gx, 36.5, gx + 13, 48.5).arr() - c.mask().ellipse(gx + 1.2, 37.7, gx + 11.8, 47.3).arr(), 0, 1)
        lens = c.mask().ellipse(gx + 1.2, 37.7, gx + 11.8, 47.3).arr()
        T = np.maximum(T, c.mask().circle(gx + 6.8, 42.8, 1.3).arr() * 0.9)
        T = np.maximum(T, rim * 0.92)
        T = T - 0.7 * lens * c.mask().poly([(gx + 3, 38.5), (gx + 5.5, 38.5), (gx + 3.4, 43), (gx + 2.2, 43)]).arr()
    T = np.maximum(T, c.mask().line([(47.5, 40.5), (50.5, 40.5)], 1.3).arr() * 0.9)
    T = T + 0.3 * blur(c.mask().poly([(49.5, 45), (53, 53), (48, 55)]).arr(), 5) * head
    T = T - 0.15 * blur(c.mask().ellipse(34, 48, 42, 55).ellipse(54, 48, 62, 55).arr(), 6) * head
    mouth = c.mask().ellipse(36, 47, 60, 65).arr() * (1 - c.mask().ellipse(33, 39, 63, 56.5).arr())
    teeth = mouth * c.mask().ellipse(33, 39, 63, 60).arr()
    lay(mouth, 0.97)
    lay(teeth, 0.02 + 0.25 * np.clip((X - 50) / 10, 0, 1))
    lay(mouth * c.mask().ellipse(42, 60, 54, 66).arr(), 0.6)
    T = np.maximum(T, np.clip(c.mask().ellipse(33, 38.5, 63, 57.2).arr() - c.mask().ellipse(33, 39, 63, 56.5).arr(), 0, 1)
                   * c.mask().ellipse(36, 47, 60, 65).arr() * 0.75)
    T = T + 0.3 * blur(c.mask().line([(33.5, 50), (35, 57), (38.5, 63)], 1.4).line([(62.5, 50), (61, 57), (57.5, 63)], 1.4).arr(), 3) * head
    T = T + 0.25 * blur(c.mask().ellipse(38, 66, 58, 72).arr(), 6) * head
    T = blur(T, 3) + 0.08 * (fbm(c.W, c.H, 60, 3, rng) - 0.5)
    T = np.clip(T, 0, 1)
    sil = blur(np.clip(head + hair + suit + hand + c.mask().rect(40, 58, 56, 72).rect(76, 74, 92, 101).arr(), 0, 1), 3)
    skin = blur(np.clip(head + hand - hair, 0, 1), 3) * (1 - mouth)
    # a 45-degree half-tone screen, mixed with the continuous tone (a coarse print seen up close)
    P = 2.4
    u, v = (X + Y) / math.sqrt(2) / P, (X - Y) / math.sqrt(2) / P
    d = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2) * P
    dots = np.clip((P * np.sqrt(T / math.pi) * 1.1 - d) * s * 0.5 + 0.5, 0, 1)
    ink = (0.15 * dots + 0.85 * T) * sil
    pc.over((222, 176, 140), skin * 0.25)
    pc.rgb = pc.rgb * (1 - ink[..., None] * (1 - col((60, 66, 86)) / 255.0))
    # the lettering: sun-bleached red with a faded navy drop shadow, the ink flaking
    flake = 1 - 0.75 * (fbm(c.W, c.H, 70, 2, rng) > 0.66) * (fbm(c.W, c.H, 8, 2, rng) > 0.45)
    for txt, ty in (("I'D BUY THAT", 9), ('FOR A DOLLAR!', 38)):
        x0 = 172 - text_size(txt, 1.9, 3.5)[0] / 2
        m = stroke_text(c, txt, x0, ty, 1.9, 3.5, 1.5)
        pc.over((86, 92, 120), shift_mask(m, 2 * s, 2 * s) * 0.55 * flake)
        pc.over((198, 84, 70), m * flake)
    band = c.mask().rect(102, 70, 246, 96).arr()
    pc.over((70, 82, 112), band * 0.85)
    pc.over((218, 196, 110), c.mask().circle(115, 83, 9.5).arr())
    pc.over((70, 82, 112), stroke_text(c, '6', 115 - 4.5 * 1.8 / 2 - 0.5, 83 - 3.5 * 1.8, 1.8, 1.8, 1.5))
    ptext(pc, 'WEEKNIGHTS 8 PM', 184, 73, (232, 224, 204), font='big', align='center')
    ptext(pc, 'ONLY ON CH 6', 184, 84, (226, 200, 110), font='big', align='center')
    # ---- the six paper sheets, each a little off register and faded its own way; seams
    rgb = c.rgb.copy()
    seams = [5, 46, 87, 128, 169, 210, 251]
    for i in range(6):
        dx, dy = int(rng.integers(-2, 3)), int(rng.integers(-2, 3))
        sh = np.roll(np.roll(pc.rgb, dy, 0), dx, 1) * rng.uniform(0.94, 1.05)
        x0, x1 = seams[i] * s, seams[i + 1] * s
        rgb[:, x0:x1] = sh[:, x0:x1]
    c.over(rgb, face)
    c.mul(1 + 0.08 * stretch(fbm(c.W, c.H, 40, 3, rng, cy=2), 0.3, 0.8) * face)
    sm = c.mask()
    for x in seams[1:-1]:
        sm.rect(x, 5, x + 0.5, 101)
    c.over((236, 228, 206), sm.arr() * face * 0.4)
    c.over((90, 84, 70), shift_mask(sm.arr(), s, 0) * face * 0.25)
    # ---- torn and peeled patches down to the grey backing, a hanging strip, paper edges
    backing = ramp(fbm(c.W, c.H, 30, 3, rng), [(0, (88, 88, 84)), (1, (126, 124, 116))])

    def torn(cx, cy, rx, ry, seed):
        tr = np.random.default_rng(seed)
        pts = []
        for k in range(28):
            a = k / 28 * 2 * math.pi
            f = 1 + 0.28 * math.sin(a * 3 + tr.uniform(0, 6)) + tr.uniform(-0.18, 0.18)
            pts.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
        return c.mask().poly(pts).arr() * face
    holes = [torn(154, 7, 9, 6, 1), torn(246, 60, 9, 18, 2), torn(20, 97, 16, 7, 3), torn(96, 30, 5, 7, 4),
             torn(206, 99, 12, 5, 5)]
    hm = np.clip(sum(holes), 0, 1)
    c.over((236, 230, 214), np.clip(dilate(hm, 3) - hm, 0, 1) * face * 0.9)
    c.over(backing, hm)
    c.over((70, 96, 140), holes[0] * stretch(fbm(c.W, c.H, 10, 2, rng), 0.45, 0.6) * 0.8)
    strip = c.mask().poly([(7, 5), (18, 5), (20, 28), (23, 50), (15, 56), (10, 32)]).arr()
    gone = c.mask().rect(7, 5, 18, 36).arr() * face
    c.over(backing, gone)
    c.over((0, 0, 0), blur(shift_mask(strip, 3 * s, 2 * s), 6) * face * 0.45)
    lit_back = (0.86 + 0.14 * np.clip((Y - 5) / 55, 0, 1))[..., None]
    c.over(col((214, 208, 194))[None, None, :] * lit_back, strip)
    c.over((176, 168, 150), strip * c.mask().poly([(15, 56), (23, 50), (21, 43), (14, 48)]).arr() * 0.8)
    # ---- rust runs from the frame bolts and the seams, grime streaks
    rust = np.zeros((c.H, c.W))
    for x in [rng.uniform(8, 248) for _ in range(9)] + [s_ + 0.5 for s_ in seams[1:-1:2]]:
        ln = rng.uniform(20, 70)
        rust += np.exp(-((X - x) / rng.uniform(0.6, 1.6)) ** 2) * np.clip(1 - (Y - 5) / ln, 0, 1)
    rust = np.clip(rust, 0, 1) * (0.5 + 0.5 * fbm(c.W, c.H, 6, 3, rng, cy=30)) * face
    c.over((132, 74, 40), rust * 0.6)
    grime = stretch(fbm(c.W, c.H, 30, 3, rng, cy=2), 0.55, 0.9) * face
    c.over((96, 86, 70), grime * 0.3)
    # ---- frame and catwalk
    _frame(c, w, 106, (66, 70, 66), 5)
    for bx in range(10, 250, 24):
        circ(c, (96, 92, 84), bx, 2.5, 0.8)
    c.over((30, 32, 30), c.mask().rect(0, 106, 256, 128).arr())
    c.over((86, 88, 84), c.mask().rect(0, 106, 256, 112).arr())
    slots = c.mask()
    for sx in range(1, 256, 3):
        slots.rect(sx, 107, sx + 1.5, 111)
    c.over((40, 42, 40), slots.arr())
    c.over((110, 112, 106), c.mask().rect(0, 117, 256, 118.5).arr())
    posts = c.mask()
    for sx in range(8, 256, 30):
        posts.rect(sx, 112, sx + 1.5, 128)
    c.over((80, 82, 78), posts.arr())
    for b in range(4):
        lx = 30 + b * 64
        line(c, (60, 62, 58), [(lx, 112), (lx + 6, 104)], 1.4)
        rect(c, (200, 200, 190), lx + 3, 102, lx + 11, 105)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


NCOL[22380] = 24
NCOL[22381] = 24


@tex(22382, 'flower_bed')
def flower_bed():
    """Dark mulch with clumps of leaves and flowers: red, yellow, violet and white (tiles both ways)."""
    w = h = 64
    rng = R(382)
    base = ramp(fbm(w, h, 8, 3, rng), [(0, (48, 32, 22)), (1, (78, 54, 36))])
    c = Canvas(w, h, bg=base)
    cols = [(220, 40, 50), (250, 210, 50), (150, 80, 200), (240, 240, 230)]
    pts = []
    for gy in range(4):
        for gx in range(4):
            pts.append((gx * 16 + 8 + rng.uniform(-3, 3), gy * 16 + 8 + rng.uniform(-3, 3), cols[(gx + gy * 2) % 4]))
    for (x, y, colr) in pts:
        for dx in (-64, 0, 64):
            for dy in (-64, 0, 64):
                if -10 < x + dx < 74 and -10 < y + dy < 74:
                    ell(c, (34, 76, 30), x + dx - 7, y + dy - 5, x + dx + 7, y + dy + 6)
                    ell(c, (60, 120, 46), x + dx - 5, y + dy - 5, x + dx + 3, y + dy + 2)
    for (x, y, colr) in pts:
        for k in range(5):
            fx, fy = x + rng.uniform(-5, 5), y + rng.uniform(-4, 4)
            for dx in (-64, 0, 64):
                for dy in (-64, 0, 64):
                    if -3 < fx + dx < 67 and -3 < fy + dy < 67:
                        circ(c, colr, fx + dx, fy + dy, 1.3)
                        circ(c, (255, 240, 140), fx + dx, fy + dy, 0.4)
    return c.result()


NCOL[22382] = 16


@tex(22383, 'shrub', kind='sprite')
def shrub():
    """A trimmed round shrub with lit clumps and a few red berries; sits on the ground."""
    w, h = 64, 32
    rng = R(383)
    c = Canvas(w, h)
    body = c.mask().ellipse(2, 4, 62, 34).arr()
    c.over((24, 44, 22), body)
    for i in range(40):
        a = rng.uniform(math.pi, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x, y = 32 + math.cos(a) * rr * 26, 22 + math.sin(a) * rr * 15
        r = rng.uniform(3, 5.5)
        c.over((44, 80, 36), c.mask().circle(x, y, r).arr() * body)
        if y < 20:
            c.over((80, 124, 52), c.mask().circle(x - r * 0.3, y - r * 0.35, r * 0.5).arr() * body)
    for i in range(7):
        circ(c, (200, 30, 30), rng.uniform(10, 54), rng.uniform(10, 26), 0.9)
    out = c.result()
    out[30:, :, 3] = np.where(out[30:, :, 3] > 0, 255, 0)
    return px_outline(hard_alpha(out), (14, 24, 12))


@tex(22384, 'sign_return_carts', kind='sign')
def sign_return_carts():
    """Blue lot sign: a white shopping cart, RETURN CARTS HERE, an arrow down."""
    w, h = 128, 64
    rng = R(384)
    c = Canvas(w, h, bg=_panel_bg(w, h, (40, 90, 200), (26, 60, 150), rng, 0.2))
    wh = (250, 250, 246)
    line(c, wh, [(8, 14), (14, 14), (22, 38), (46, 38)], 2.2)
    poly(c, wh, [(16, 18), (52, 18), (47, 33), (21, 33)])
    grid = c.mask()
    for gx in range(22, 50, 5):
        grid.rect(gx, 19.5, gx + 1, 32)
    grid.rect(18, 25, 50, 26)
    c.over((40, 90, 200), grid.arr())
    circ(c, wh, 25, 45, 3.2)
    circ(c, wh, 43, 45, 3.2)
    circ(c, (40, 90, 200), 25, 45, 1.2)
    circ(c, (40, 90, 200), 43, 45, 1.2)
    ptext(c, 'RETURN', 90, 8, wh, font='big', align='center')
    ptext(c, 'CARTS', 90, 20, wh, font='big', align='center')
    ptext(c, 'HERE', 90, 32, wh, font='big', align='center')
    poly(c, (250, 210, 40), [(82, 44), (98, 44), (98, 50), (104, 50), (90, 60), (76, 50), (82, 50)])
    _frame(c, w, h, (230, 230, 236), 2)
    _dirt(c, rng, 0.62, 0.9, 0.25)
    return c.result()


@tex(22385, 'booth_wall')
def booth_wall():
    """Parking attendant's booth panel, 64x64 = 512 x 12288 units: a red roof band, a dark window with a
    reflection and a PAY HERE sticker, a beige steel panel below with a vent."""
    w = h = 64
    rng = R(385)
    c = Canvas(w, h, bg=ramp(fbm(w, h, 4, 3, rng), [(0, (196, 186, 160)), (1, (220, 212, 188))]))
    rect(c, (180, 30, 34), 0, 0, 64, 8)
    rect(c, (230, 70, 70), 0, 0, 64, 1.5)
    rect(c, (110, 20, 24), 0, 7, 64, 8)
    rect(c, (60, 60, 66), 3, 11, 61, 37)
    glass = vgrad(w, h, [(0, (40, 60, 80)), (1, (14, 20, 30))], 12, 36)
    c.over(glass, c.mask().rect(4, 12, 60, 36).arr())
    c.over((200, 220, 240), c.mask().poly([(10, 12), (18, 12), (8, 36), (0, 36)]).poly([(22, 12), (25, 12), (15, 36), (12, 36)]).arr() * c.mask().rect(4, 12, 60, 36).arr() * 0.25)
    rect(c, (250, 240, 120), 40, 26, 58, 34)
    ptext(c, 'PAY', 49, 27, (180, 30, 34), align='center')
    rect(c, (150, 140, 120), 0, 38, 64, 40)
    for k in range(4):
        rect(c, (120, 112, 96), 20, 46 + k * 3, 44, 47 + k * 3)
    rect(c, (90, 86, 76), 0, 61, 64, 64)
    rect(c, (130, 124, 108), 0, 0, 1, 64)
    _dirt(c, rng, 0.6, 0.9, 0.3, 4)
    return c.result()


@tex(22386, 'barrier_arm', kind='sprite')
def barrier_arm():
    """A snapped parking barrier arm: red and white stripes, a jagged broken end on the right."""
    w, h = 128, 16
    c = Canvas(w, h)
    arm = c.mask().poly([(0, 5), (112, 5), (116, 3), (119, 7), (124, 4), (121, 9), (126, 11), (110, 11), (0, 11)]).arr()
    c.over((20, 20, 22), dilate(arm, 2))
    stripes = np.zeros((c.H, c.W))
    X = np.arange(c.W)[None, :] / c.ss * np.ones((c.H, 1))
    Y = np.arange(c.H)[:, None] / c.ss * np.ones((1, c.W))
    stripes = (((X + Y) // 12) % 2 == 0).astype(float)
    c.over((240, 240, 236), arm)
    c.over((210, 30, 30), arm * stripes)
    c.over((0, 0, 0), arm * c.mask().rect(0, 9.5, 128, 11).arr() * 0.35)
    c.over((255, 255, 255), arm * c.mask().rect(0, 5, 128, 6).arr() * 0.3)
    return px_outline(hard_alpha(c.result()), (18, 18, 20))


@tex(22387, 'briefcase_glow', kind='sprite')
def briefcase_glow():
    """An open black briefcase, lid up, a golden glow pouring out of it (what's in it? nobody knows)."""
    w, h = 64, 32
    c = Canvas(w, h)
    poly(c, (14, 14, 16), [(12, 2), (52, 2), (50, 18), (14, 18)])      # the lid, its inside lit gold
    c.over(vgrad(w, h, [(0, (120, 90, 30)), (1, (230, 180, 70))], 4, 18), c.mask().poly([(15, 4), (49, 4), (47.5, 17), (16.5, 17)]).arr())
    for (a, b, colr) in (((22, 18), (8, 0), (255, 200, 70)), ((32, 18), (32, 0), (255, 220, 110)), ((42, 18), (56, 0), (255, 200, 70))):
        poly(c, colr, [(a[0] - 3, a[1]), (a[0] + 3, a[1]), (b[0] + 4, b[1]), (b[0] - 4, b[1])])
    poly(c, (255, 246, 200), [(26, 18), (38, 18), (40, 8), (24, 8)])
    rect(c, (255, 240, 170), 15, 15.5, 49, 19)                        # the glowing contents
    rrect(c, (12, 12, 14), 10, 18, 54, 30, 2)                          # the case
    rect(c, (40, 40, 46), 11, 18.5, 53, 20)
    for lx in (18, 45):
        rect(c, (200, 180, 100), lx - 2, 19, lx + 2, 22)
    line(c, (30, 30, 34), [(26, 30), (26, 31.5), (38, 31.5), (38, 30)], 1.2)
    return px_outline(hard_alpha(c.result()), (8, 8, 10))


NCOL[22387] = 16
