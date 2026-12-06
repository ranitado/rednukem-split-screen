# Stacked floors of the mall around section 1 (design drawing, not a map).
#   python make_floors.py -> ../plan_floors.png
# Plans in real Build coordinates (the same as tools/dn64maps/levels/mall.py): x east, y south.
# Sections: z grows down, heights exaggerated (see VZ).
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'plan_floors.png'))

U = 40                      # Build xy units per pixel in the plans and along the sections
VZ = 128                    # Build z units per pixel in the sections (heights x5)
X0, X1 = -9216, 10240
Y0, Y1 = -13824, 12800
Z0, Z1 = -64512, 22528      # top and bottom of the sections
PAD = 30
TOP = 34

COL = {
    'public': (176, 172, 162), 'void': (96, 120, 150), 'shop': (214, 196, 156), 'closed': (120, 112, 104),
    'service': (150, 160, 140), 'garage': (130, 132, 136), 'outside': (120, 150, 110), 'stairs': (200, 170, 80),
    'roof': (150, 146, 140), 'pier': (74, 72, 70),
}
BG, GRID, GRID2 = (34, 34, 38), (44, 44, 50), (58, 58, 66)
NEW, LATER = (255, 220, 40), (150, 150, 160)

font = ImageFont.load_default(size=11)
font_b = ImageFont.load_default(size=15)
font_s = ImageFont.load_default(size=9)

# ------------------------------------------------------------------------------------------ data
# (floor, (x1, y1, x2, y2), kind, label, sub, status) - status: built | new (section 1) | later
L2C = -40960
R = []


def room(fl, r, kind, label=None, sub=None, status='built', tech=None):
    R.append((fl, r, kind, label, sub, status, tech))


# B1 (floor +18432, ceiling +2048)
room('B1', (2688, 4864, 9728, 12800), 'garage', 'GARAJE B1', 'bajo KICKZ, vestibulo y plaza', 'new', 'A')
room('B1', (4672, 9472, 7680, 10496), 'stairs', 'rampa en recodo', '0 -> +18432', 'new')
room('B1', (4864, -9728, 5888, 4864), 'service', 'tunel', None, 'later')
room('B1', (3584, -9728, 4864, -8704), 'stairs', 'esc.', None, 'later')
# L1 (floor 0; ceilings -20480 under the L2 slab)
room('L1', (-3200, -6144, 3200, 4096), 'void', 'ATRIO', 'abierto hasta la claraboya')
room('L1', (-1216, -6144, -64, -2304), 'stairs')
room('L1', (64, -6144, 1216, -2304), 'stairs')
room('L1', (1792, 2560, 2816, 3584), 'shop', 'BIG', 'BITE')
room('L1', (-3584, 4096, 4672, 9216), 'public', 'VESTIBULO', 'techo -28672, nada encima')
room('L1', (-6144, 4352, -3584, 7424), 'closed', 'MEGAVOLT', 'S1')
room('L1', (-5120, 7680, -3776, 9088), 'service', 'ASEOS')
room('L1', (4736, 4864, 7744, 8448), 'shop', 'KICKZ')
room('L1', (7872, 5632, 9216, 7680), 'service', 'almacen')
room('L1', (2688, 9216, 4672, 10752), 'public', 'garaje', None)
room('L1', (-3584, 9280, 2560, 12288), 'outside', 'PLAZA')
room('L1', (-4672, 3328, -3200, 4096), 'public', 'recodo', None, 'new')
room('L1', (-7232, -1024, -3264, 3328), 'shop', 'SPIN CITY', 'discos', 'new', 'A')
room('L1', (3200, 3328, 4672, 4096), 'public', 'recodo', None, 'new')
room('L1', (3264, 1280, 7744, 3328), 'shop', 'KICKZ norte', None, 'new', 'A')
room('L1', (4736, 3328, 7744, 4864), 'shop', None, None, 'new')
room('L1', (-7232, -7616, -3264, -1024), 'closed', 'FARMACIA', 'conducto', 'later', 'A')
room('L1', (3264, -7616, 9728, 1280), 'shop', "BRANDT'S L1", 'escalera interior', 'later', 'A')
room('L1', (-4672, -12288, 4672, -7680), 'service', 'COCINAS / MUELLE', None, 'later', 'A')
room('L1', (-3264, -7616, 3264, -6208), 'service', None, None, 'later')
# L2 (floor -24576, ceiling -40960)
room('L2', (-4672, -7616, -3264, 3328), 'public', None, None)
room('L2', (3264, -7616, 4672, 3328), 'public', None, None)
room('L2', (-3264, -7616, 3264, -6144), 'public', 'galeria norte')
room('L2', (-3200, -6144, 3200, 4096), 'void', 'hueco del atrio')
room('L2', (-4672, 3328, -3200, 4096), 'pier', None, None, 'new')
room('L2', (3200, 3328, 4672, 4096), 'pier', None, None, 'new')
room('L2', (-7232, -3840, -4736, 0), 'shop', 'TOY BUNKER')
room('L2', (-7232, 1280, -4736, 3328), 'shop', 'ZAP ZONE', 'recreativos', 'new', 'A')
room('L2', (-7232, 0, -4736, 1280), 'closed', 'almacen', None, 'later')
room('L2', (-7232, -7616, -4736, -3840), 'service', 'OFICINAS', None, 'later')
room('L2', (4736, -7616, 7744, -3840), 'service', 'SEGURIDAD', 'puerta azul', 'later')
room('L2', (4736, -3840, 9728, -1280), 'shop', "BRANDT'S L2", 'tarjeta azul', 'later')
room('L2', (4736, -1280, 7744, 1280), 'shop', 'AMMO DEPOT', 'S4', 'later')
room('L2', (4736, 1280, 7744, 3328), 'closed', 'almacen', None, 'later')
room('L2', (-4672, -12288, 4672, -7680), 'public', 'FOOD COURT', 'UPPER LEVEL', 'later', 'A')
# L3 + roof (L3 floor -45056; roof deck -45056 over the L2 blocks)
room('L3', (-7232, -7616, -3264, 3328), 'roof', 'tejado', None, 'later')
room('L3', (3264, -7616, 9728, 3328), 'roof', 'tejado', None, 'later')
room('L3', (-3200, -6144, 3200, 4096), 'void', 'CLARABOYA', 'paneles rotos: SE7 al atrio', 'later', 'C')
room('L3', (-4672, -13312, 4672, -7680), 'shop', 'CINE (L3)', 'STARLIGHT 6, puerta roja', 'later', 'A')

FLOORS = [('B1', 'SOTANO (B1)  suelo +18432'), ('L1', 'PLANTA BAJA (L1)  suelo 0'),
          ('L2', 'PLANTA ALTA (L2)  suelo -24576'), ('L3', 'PLANTA 3 (L3) Y TEJADO  suelo -45056')]
ORDER = ['B1', 'L1', 'L2', 'L3']


def overlap(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    return (x1, y1, x2, y2) if x1 < x2 and y1 < y2 else None


# ------------------------------------------------------------------------------------------ drawing
def dashed_poly(d, pts, colour, w=2, dash=7):
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L // dash))
        for i in range(0, n, 2):
            t0, t1 = i / n, min(1.0, (i + 1) / n)
            d.line([(ax + (bx - ax) * t0, ay + (by - ay) * t0), (ax + (bx - ax) * t1, ay + (by - ay) * t1)],
                   fill=colour, width=w)


def hatch(d, box, colour, step=7):
    x1, y1, x2, y2 = box
    for k in range(int(x1 - (y2 - y1)), int(x2), step):
        # line from (k, y2) going up-right, clipped to the box
        ax, ay, bx, by = k, y2, k + (y2 - y1), y1
        if ax < x1:
            ay -= x1 - ax
            ax = x1
        if bx > x2:
            by += bx - x2
            bx = x2
        if ax < bx:
            d.line([(ax, ay), (bx, by)], fill=colour, width=1)


def text_c(d, cx, cy, s, f, fill):
    tb = d.textbbox((0, 0), s, font=f)
    d.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2), s, fill=fill, font=f)


def plan_panel(img, d, ox, oy, fl, title):
    W, H = (X1 - X0) // U, (Y1 - Y0) // U

    def P(x, y):
        return ox + (x - X0) / U, oy + (y - Y0) / U

    d.text((ox, oy - 22), title, fill=(250, 230, 140), font=font_b)
    d.rectangle([ox, oy, ox + W, oy + H], fill=BG)
    for gx in range(X0 - X0 % 2048, X1 + 1, 2048):
        if gx >= X0:
            d.line([P(gx, Y0), P(gx, Y1)], fill=GRID2 if gx == 0 else GRID)
    for gy in range(Y0 - Y0 % 2048, Y1 + 1, 2048):
        if gy >= Y0:
            d.line([P(X0, gy), P(X1, gy)], fill=GRID2 if gy == 0 else GRID)
    mine = [r for r in R if r[0] == fl]
    others = [r for r in R if r[0] != fl and r[2] not in ('void',)]
    for (_, r, kind, label, sub, status, tech) in mine:
        a, b = P(r[0], r[1]), P(r[2], r[3])
        d.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=COL[kind], outline=(28, 28, 28))
    # hatch: something on another floor above or below (not the open atrium)
    for (_, r, kind, *_rest) in mine:
        if kind == 'void':
            continue
        for o in others:
            ov = overlap(r, o[1])
            if ov:
                a, b = P(ov[0], ov[1]), P(ov[2], ov[3])
                hatch(d, (a[0], a[1], b[0] - 1, b[1] - 1), tuple(max(0, c - 60) for c in COL[kind]))
    for (_, r, kind, label, sub, status, tech) in mine:
        a, b = P(r[0], r[1]), P(r[2], r[3])
        if tech:
            tag(d, a[0] + 11, a[1] + 11, tech)
        if status != 'built':
            dashed_poly(d, [a, (b[0], a[1]), b, (a[0], b[1])], NEW if status == 'new' else LATER, w=3 if status == 'new' else 2)
        if label:
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            tc = (250, 250, 250) if kind in ('void', 'pier', 'garage', 'closed') else (16, 16, 16)
            text_c(d, cx, cy - (6 if sub else 0), label, font, tc)
            if sub:
                text_c(d, cx, cy + 7, sub, font_s, tc)
    return P


def arrow(d, pts, colour=(255, 120, 60), w=3):
    d.line(pts, fill=colour, width=w)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    L = 8
    d.polygon([(x2, y2), (x2 - L * math.cos(a - 0.45), y2 - L * math.sin(a - 0.45)),
               (x2 - L * math.cos(a + 0.45), y2 - L * math.sin(a + 0.45))], fill=colour)


def tag(d, x, y, s, colour=(255, 120, 60)):
    d.rectangle([x - 8, y - 8, x + 8, y + 8], fill=colour, outline=(0, 0, 0))
    text_c(d, x, y - 1, s, font, (0, 0, 0))


# sections: list of (a1, a2, z_floor, z_ceil, kind, label, status) along the cut
def section_panel(d, ox, oy, a0, a1, blocks, title, axis, slabs=(), gable=None, notes=()):
    W, H = (a1 - a0) // U, (Z1 - Z0) // VZ

    def P(a, z):
        return ox + (a - a0) / U, oy + (z - Z0) / VZ

    d.text((ox, oy - 22), title, fill=(250, 230, 140), font=font_b)
    d.rectangle([ox, oy, ox + W, oy + H], fill=BG)
    for z, name in ((18432, 'B1 +18432'), (0, 'L1 0'), (-24576, 'L2 -24576'), (-45056, 'L3 / tejado -45056')):
        d.line([P(a0, z), P(a1, z)], fill=GRID2)
        d.text((ox + W + 4, P(a0, z)[1] - 6), name, fill=(170, 170, 180), font=font_s)
    # earth below ground
    d.rectangle([P(a0, 0)[0], P(a0, 0)[1], P(a1, Z1)[0], P(a1, Z1)[1]], fill=(52, 46, 40))
    for (b1, b2, zf, zc, kind, label, status) in blocks:
        a, b = P(b1, zc), P(b2, zf)
        d.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=COL[kind], outline=(28, 28, 28))
        if status != 'built':
            dashed_poly(d, [a, (b[0], a[1]), b, (a[0], b[1])], NEW if status == 'new' else LATER, w=3 if status == 'new' else 2)
        if label:
            tc = (250, 250, 250) if kind in ('void', 'pier', 'garage', 'closed') else (16, 16, 16)
            text_c(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, label, font_s, tc)
    for (b1, b2, za, zb) in slabs:
        a, b = P(b1, min(za, zb)), P(b2, max(za, zb))
        d.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=(92, 90, 88))
    if gable:
        d.line([P(a, z) for a, z in gable], fill=(150, 190, 230), width=3)
    for (a, z, s) in notes:
        x, y = P(a, z)
        d.text((x, y), s, fill=(235, 235, 235), font=font_s)
    d.text((ox, oy + H + 4), axis, fill=(170, 170, 180), font=font_s)
    return P


def build():
    pw, ph = (X1 - X0) // U, (Y1 - Y0) // U
    sh = (Z1 - Z0) // VZ
    colw = pw + PAD + 70
    width = PAD + 3 * colw + 160
    height = TOP + ph + 40 + sh + 40 + 175
    img = Image.new('RGB', (width, height), (26, 26, 30))
    d = ImageDraw.Draw(img)
    d.text((PAD, 8), 'STARLIGHT MALL - plantas superpuestas alrededor de la seccion 1 (coordenadas Build reales, '
           'cuadricula 2048)', fill=(240, 240, 240), font=font_b)
    oy = TOP + 26
    Ps = {}
    for i, (fl, title) in enumerate(FLOORS[:3]):
        Ps[fl] = plan_panel(img, d, PAD + i * colw, oy, fl, title)
    oy2 = oy + ph + 52
    Ps['L3'] = plan_panel(img, d, PAD, oy2, 'L3', FLOORS[3][1])

    # entries around a corner and techniques
    P1 = Ps['L1']
    arrow(d, [P1(-2600, 3700), P1(-4400, 3700), P1(-4400, 3000)])        # SW: atrium -> dogleg -> SPIN CITY
    arrow(d, [P1(2600, 3700), P1(4300, 3700), P1(4300, 3000)])          # SE: atrium -> dogleg -> KICKZ north
    arrow(d, [P1(6200, 5200), P1(6200, 4200)])                          # KICKZ -> KICKZ north
    P2 = Ps['L2']
    arrow(d, [P2(-3800, 2300), P2(-5300, 2300)])                        # gallery -> ZAP ZONE
    arrow(d, [P2(-3800, -1900), P2(-5300, -1900)])                      # gallery -> TOY BUNKER
    PB = Ps['B1']
    arrow(d, [PB(4000, 10000), PB(7000, 10000), PB(7000, 9000)])
    P3 = Ps['L3']
    d.line([P3(0, -6144), P3(0, 4096)], fill=(255, 150, 80), width=3)
    tag(d, *P3(0, -4600), 'B')
    d.text((P3(300, -4900)), 'pasarela de sprites', fill=(255, 190, 120), font=font_s)
    d.text((P3(300, -4500)), 'sobre la viga (S7)', fill=(255, 190, 120), font=font_s)

    # W-E section at y = 2000
    g = [(-3200, L2C), (0, -55296), (3200, L2C)]
    we = [
        (-7232, -4736, -24576, -40960, 'shop', 'ZAP ZONE', 'new'),
        (-7232, -3264, 0, -20480, 'shop', 'SPIN CITY', 'new'),
        (-4672, -3264, -24576, -40960, 'public', 'galeria', 'built'),
        (-3200, 3200, 0, L2C, 'void', 'ATRIO', 'built'),
        (3264, 4672, -24576, -40960, 'public', 'galeria', 'built'),
        (3264, 7744, 0, -20480, 'shop', 'KICKZ norte', 'new'),
        (4736, 7744, -24576, -40960, 'closed', 'almacen', 'later'),
        (-7232, -3264, -45056, -49152, 'roof', 'tejado', 'later'),
        (3264, 7744, -45056, -49152, 'roof', 'tejado', 'later'),
    ]
    slabs = [(-7232, -3264, -20480, -24576), (3264, 7744, -20480, -24576),
             (-7232, -3264, -40960, -45056), (3264, 7744, -40960, -45056),
             (-3264, -3200, -20480, -24576), (3200, 3264, -20480, -24576)]
    section_panel(d, PAD + colw, oy2, X0, X1, we, 'CORTE OESTE-ESTE en y = 2000', 'oeste <-  x  -> este',
                  slabs=slabs, gable=g,
                  notes=[(-2900, -9000, 'fachadas'), (-2900, -6800, 'pintadas'),
                         (-8900, -21500, 'A: nunca se ven'), (-8900, -19600, 'a la vez')])
    # N-S section at x = 3968
    ns = [
        (-12288, -7680, 0, -20480, 'service', 'cocinas', 'later'),
        (-12288, -7680, -24576, -40960, 'public', 'FOOD COURT', 'later'),
        (-13312, -7680, -45056, -61440, 'shop', 'CINE L3', 'later'),
        (-7616, 1280, 0, -20480, 'shop', "BRANDT'S L1", 'later'),
        (-7616, 3328, -24576, -40960, 'public', 'galeria este', 'built'),
        (1280, 3328, 0, -20480, 'shop', 'KICKZ n.', 'new'),
        (3328, 4096, 0, -12288, 'public', '', 'new'),
        (3328, 4096, -12288, L2C, 'pier', 'pilar', 'new'),
        (4096, 9216, 0, -28672, 'public', 'VESTIBULO', 'built'),
        (9216, 10752, 0, -16384, 'public', 'acceso', 'built'),
        (4864, 12800, 18432, 2048, 'garage', 'GARAJE B1', 'new'),
        (-9728, -8704, 18432, 0, 'stairs', '', 'later'),
        (-7616, 3328, -45056, -49152, 'roof', 'tejado', 'later'),
    ]
    slabs2 = [(-12288, -7680, -20480, -24576), (-12288, -7680, -40960, -45056), (-7616, 3328, -20480, -24576),
              (-7616, 3328, -40960, -45056), (4864, 12800, 2048, 0)]
    ox3 = PAD + 2 * colw
    section_panel(d, ox3, oy2, Y0, Y1, ns, 'CORTE NORTE-SUR en x = 3968', 'norte <-  y  -> sur',
                  slabs=slabs2)

    # legend
    ly = height - 130
    items = [('public', 'zonas publicas, galerias'), ('void', 'hueco abierto / claraboya'), ('shop', 'tiendas abiertas'),
             ('closed', 'cerradas / almacenes'), ('service', 'servicio, oficinas'), ('stairs', 'escaleras, rampas'),
             ('garage', 'garaje'), ('roof', 'tejado'), ('pier', 'pilar macizo hasta el techo')]
    for i, (k, s) in enumerate(items):
        x, y = PAD + (i % 5) * 300, ly + (i // 5) * 22
        d.rectangle([x, y, x + 18, y + 14], fill=COL[k], outline=(0, 0, 0))
        d.text((x + 26, y + 1), s, fill=(225, 225, 225), font=font)
    y = ly + 50
    d.rectangle([PAD, y, PAD + 18, y + 14], fill=COL['shop'])
    hatch(d, (PAD, y, PAD + 18, y + 14), (120, 100, 70), step=5)
    d.text((PAD + 26, y + 1), 'rayado: hay otra planta encima o debajo (solape)', fill=(225, 225, 225), font=font)
    dashed_poly(d, [(PAD + 400, y), (PAD + 418, y), (PAD + 418, y + 14), (PAD + 400, y + 14)], NEW, w=3)
    d.text((PAD + 426, y + 1), 'nuevo en la seccion 1', fill=(225, 225, 225), font=font)
    dashed_poly(d, [(PAD + 640, y), (PAD + 658, y), (PAD + 658, y + 14), (PAD + 640, y + 14)], LATER, w=2)
    d.text((PAD + 666, y + 1), 'mas adelante (nivel completo)', fill=(225, 225, 225), font=font)
    d.line([(PAD + 900, y + 7), (PAD + 930, y + 7)], fill=(255, 120, 60), width=3)
    d.text((PAD + 938, y + 1), 'entrada en recodo', fill=(225, 225, 225), font=font)
    y += 26
    for i, s in enumerate(['A = sectores solapados en capas que nunca se ven a la vez (entrada en recodo)',
                           'B = puente de sprites de suelo (pasarela sobre el vacio)',
                           'C = capa con teletransporte SE7 silencioso (caer por la claraboya rota)']):
        tag(d, PAD + 10, y + 8 + i * 18, s[0])
        d.text((PAD + 24, y + 2 + i * 18), s[4:], fill=(225, 225, 225), font=font)
    img.save(OUT)
    print('->', OUT, img.size)


if __name__ == '__main__':
    build()
