# Top-down design sketch of the whole mall level (not a map: a drawing for the design doc).
#   python make_plan.py -> ../plan_mall.png
# Grid: 1 cell = 512 Build units (about 1.5 m with Duke's proportions). North is up.
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'plan_mall.png'))

CELL = 12
GW, GH = 48, 40
PAD = 28

COL = {
    'public': (176, 172, 162),   # atrium, corridors, galleries
    'void': (96, 120, 150),      # open to the floor below / skylight
    'shop': (214, 196, 156),     # shops you can enter
    'closed': (120, 112, 104),   # shuttered / out of business
    'service': (150, 160, 140),  # restrooms, kitchens, offices, booths
    'garage': (130, 132, 136),
    'outside': (120, 150, 110),
    'stairs': (200, 170, 80),
    'roof': (150, 146, 140),
}

font = ImageFont.load_default(size=11)
font_b = ImageFont.load_default(size=16)
font_s = ImageFont.load_default(size=9)


def panel(title, x0, y0):
    img = Image.new('RGB', (GW * CELL + 2 * PAD, GH * CELL + 2 * PAD + 10), (34, 34, 38))
    d = ImageDraw.Draw(img)
    for gx in range(GW + 1):
        d.line([(PAD + gx * CELL, PAD), (PAD + gx * CELL, PAD + GH * CELL)], fill=(44, 44, 50) if gx % 4 else (56, 56, 64))
    for gy in range(GH + 1):
        d.line([(PAD, PAD + gy * CELL), (PAD + GW * CELL, PAD + gy * CELL)], fill=(44, 44, 50) if gy % 4 else (56, 56, 64))
    d.text((PAD, 6), title, fill=(250, 230, 140), font=font_b)
    return img, d


def P(x, y):
    return PAD + x * CELL, PAD + y * CELL


def room(d, x0, y0, x1, y1, kind, label=None, sub=None, outline=(30, 30, 30), ldy=0.0):
    d.rectangle([*P(x0, y0), P(x1, y1)[0] - 1, P(x1, y1)[1] - 1], fill=COL[kind], outline=outline, width=2)
    if label:
        cx = (P(x0, y0)[0] + P(x1, y1)[0]) / 2
        cy = (P(x0, y0)[1] + P(x1, y1)[1]) / 2 + ldy * CELL
        tb = d.textbbox((0, 0), label, font=font)
        dy = -7 if sub else 0
        d.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 + dy), label, fill=(20, 20, 20), font=font)
        if sub:
            tb2 = d.textbbox((0, 0), sub, font=font_s)
            d.text((cx - (tb2[2] - tb2[0]) / 2, cy + 3), sub, fill=(40, 40, 40), font=font_s)


def door(d, x0, y0, x1, y1, colour=(240, 240, 240), w=4):
    d.line([P(x0, y0), P(x1, y1)], fill=colour, width=w)


def shutter(d, x0, y0, x1, y1):
    a, b = P(x0, y0), P(x1, y1)
    d.line([a, b], fill=(60, 60, 60), width=5)
    n = 8
    for i in range(n + 1):
        t = i / n
        x = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        d.line([(x - 2, y - 2), (x + 2, y + 2)], fill=(210, 200, 60), width=2)


def marker(d, x, y, text, colour, r=7, tcol=(0, 0, 0)):
    cx, cy = P(x, y)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(0, 0, 0))
    tb = d.textbbox((0, 0), text, font=font_s)
    d.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - 1), text, fill=tcol, font=font_s)


def arrow(d, pts, colour=(255, 120, 60), w=3):
    pp = [P(x, y) for x, y in pts]
    d.line(pp, fill=colour, width=w)
    (x1, y1), (x2, y2) = pp[-2], pp[-1]
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    L = 9
    d.polygon([(x2, y2), (x2 - L * math.cos(a - 0.45), y2 - L * math.sin(a - 0.45)),
               (x2 - L * math.cos(a + 0.45), y2 - L * math.sin(a + 0.45))], fill=colour)


def dashed_rect(d, x0, y0, x1, y1, colour=(255, 220, 40), w=3, dash=10):
    a, b = P(x0, y0), P(x1, y1)
    for (p, q) in (((a[0], a[1]), (b[0], a[1])), ((b[0], a[1]), (b[0], b[1])), ((b[0], b[1]), (a[0], b[1])), ((a[0], b[1]), (a[0], a[1]))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1]))
        n = int(L // dash)
        for i in range(0, n, 2):
            t0, t1 = i / n, min(1, (i + 1) / n)
            d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0),
                    (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=colour, width=w)


def dashed_line(d, pts, colour=(120, 220, 255), w=2, dash=6):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        a, b = P(x0, y0), P(x1, y1)
        L = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        n = max(1, int(L // dash))
        for i in range(0, n, 2):
            t0, t1 = i / n, min(1, (i + 1) / n)
            d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                    (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=colour, width=w)


def section1(d):
    # the first playable section: entrance + atrium + the shops on its sides + the garage lobby
    dashed_rect(d, 7.6, 11.6, 40.4, 35.4)


# ------------------------------------------------------------------ ground floor (L1)
def ground():
    img, d = panel('PLANTA BAJA (L1)  -  1 celda = 512 unidades Build', 0, 0)
    room(d, 18, 36, 30, 40, 'outside', 'PLAZA EXTERIOR', 'coches, farolas')
    room(d, 14, 0, 34, 2, 'service', 'cocinas / pasillo de servicio')
    room(d, 14, 2, 20, 5, 'closed', 'PIZZA BOMB')
    room(d, 21, 2, 27, 5, 'closed', 'WOK N ROLL')
    room(d, 28, 2, 34, 5, 'closed', 'TACO TOWN')
    room(d, 14, 5, 34, 12, 'public', 'FOOD COURT', 'fuente seca, mesas volcadas', ldy=-2.2)
    d.ellipse([*P(22.5, 8), *P(25.5, 11)], fill=COL['void'], outline=(30, 30, 30))
    room(d, 16, 12, 32, 30, 'public')
    room(d, 18, 14, 30, 28, 'void')
    d.text(P(22.4, 26.6), 'ATRIO (2 alturas)', fill=(250, 250, 250), font=font)
    for ex in (21, 25):
        room(d, ex, 14, ex + 2, 19, 'stairs')
    d.text(P(20.6, 19.2), 'escaleras mec.', fill=(20, 20, 20), font=font_s)
    room(d, 26, 22, 29, 25, 'shop', 'BIG', 'BITE')
    room(d, 19, 21, 22, 23, 'outside')
    room(d, 19, 25.5, 22, 27.5, 'outside')
    d.text(P(18.7, 23.2), 'jardineras', fill=(20, 20, 20), font=font_s)
    room(d, 8, 12, 16, 14, 'public', 'pasillo oeste')
    room(d, 0, 8, 8, 28, 'shop', 'ZAP ZONE', 'recreativos')
    room(d, 8, 14, 16, 20, 'service', 'ASEOS')
    room(d, 8, 20, 16, 30, 'closed', 'MEGAVOLT', 'cerrada, persiana reja')
    room(d, 32, 12, 40, 14, 'public', 'pasillo este')
    room(d, 32, 14, 40, 22, 'closed', 'FARMACIA', 'persiana')
    room(d, 32, 22, 40, 30, 'shop', 'KICKZ', 'zapatos')
    room(d, 36, 30, 40, 33, 'service', 'almacen')
    room(d, 40, 4, 48, 34, 'shop', "BRANDT'S", 'gran almacen')
    room(d, 20, 30, 28, 36, 'public', 'ENTRADA SUR', 'vestibulo')
    room(d, 30, 30, 34, 34, 'stairs', 'ACCESO', 'GARAJE')
    shutter(d, 20, 12, 28, 12)
    shutter(d, 16, 12.2, 16, 13.8)
    shutter(d, 32, 12.2, 32, 13.8)
    shutter(d, 16, 21, 16, 29)
    door(d, 22, 36, 26, 36, (220, 240, 255))
    door(d, 32, 23, 32, 29)
    door(d, 30, 31, 30, 33, (80, 80, 80), 5)
    marker(d, 24, 34.5, 'START', (90, 210, 90), r=13)
    marker(d, 44, 8, 'AZUL', (70, 120, 240), r=12, tcol=(255, 255, 255))
    marker(d, 9.5, 19, 'S3', (250, 210, 60))
    marker(d, 9.5, 29, 'S1', (250, 210, 60))
    marker(d, 4, 22, 'S5', (250, 210, 60))
    marker(d, 29.6, 21.6, 'S2', (250, 210, 60))
    dashed_line(d, [(9.5, 15), (9.5, 28)])
    arrow(d, [(24, 33), (24, 29), (31, 26), (36, 26)])
    arrow(d, [(33, 13), (41, 13), (44, 10)])
    section1(d)
    return img


# ------------------------------------------------------------------ upper floor (L2)
def upper():
    img, d = panel('PLANTA ALTA (L2)', 0, 0)
    room(d, 16, 8, 32, 12, 'service', 'OFICINAS DIRECCION', 'ventanas al food court')
    room(d, 16, 12, 32, 30, 'public')
    room(d, 18, 14, 30, 28, 'void')
    d.text(P(18.4, 14.3), 'hueco del atrio', fill=(250, 250, 250), font=font)
    d.text(P(16.1, 29.0), 'galeria con barandilla', fill=(20, 20, 20), font=font_s)
    for ex in (21, 25):
        room(d, ex, 12, ex + 2, 14, 'stairs')
    room(d, 0, 8, 8, 30, 'shop', 'CINE', 'STARLIGHT 6')
    room(d, 8, 12, 16, 14, 'public', 'pasillo oeste')
    room(d, 8, 14, 16, 20, 'closed', 'SPIN CITY', 'discos')
    room(d, 8, 20, 16, 30, 'shop', 'TOY BUNKER', 'juguetes')
    room(d, 32, 12, 40, 14, 'public', 'pasillo este')
    room(d, 32, 14, 38, 20, 'service', 'SEGURIDAD', 'camaras + interruptor')
    room(d, 32, 22, 40, 30, 'shop', 'AMMO DEPOT', 'armeria')
    room(d, 38, 14, 40, 20, 'service')
    room(d, 40, 4, 48, 34, 'shop', "BRANDT'S L2", 'tarjeta azul')
    room(d, 20, 30, 28, 33, 'service', 'tejadillo')
    door(d, 8, 12.2, 8, 13.8, (230, 60, 50), 6)
    door(d, 32, 15, 32, 19, (70, 120, 240), 6)
    marker(d, 44, 24, 'AZUL', (70, 120, 240), r=12, tcol=(255, 255, 255))
    marker(d, 6, 10, 'subir', (200, 200, 200), r=12)
    marker(d, 39, 26, 'S4', (250, 210, 60))
    marker(d, 36.8, 19, 'sw', (240, 240, 240), r=8)
    d.text(P(1, 36.5), 'puerta ROJA (cine) -> sala -> proyeccion -> escalera al tejado', fill=(240, 120, 110), font=font)
    d.text(P(33, 20.3), 'puerta AZUL', fill=(140, 170, 255), font=font_s)
    arrow(d, [(22, 19), (22, 13), (17, 13)])
    section1(d)
    return img


# ------------------------------------------------------------------ garage (B1)
def garage():
    img, d = panel('SOTANO (B1) - GARAJE', 0, 0)
    room(d, 14, 0, 20, 4, 'stairs', 'escalera', 'servicio')
    room(d, 14, 4, 20, 18, 'service', 'TUNEL', 'servicio')
    room(d, 20, 16, 48, 40, 'garage')
    d.text(P(21, 16.4), 'GARAJE P1 (oscuro, pilares, coches)', fill=(240, 240, 240), font=font)
    for px in range(24, 48, 6):
        for py in range(20, 40, 6):
            d.rectangle([*P(px, py), *P(px + 1, py + 1)], fill=(70, 70, 74))
    room(d, 34, 24, 37, 27, 'service', 'cabina')
    room(d, 30, 30, 34, 34, 'stairs', 'ascensor', 'escalera')
    room(d, 44, 34, 48, 40, 'outside', 'rampa', 'calle')
    room(d, 37, 27, 40, 29, 'closed')
    marker(d, 35.5, 25.5, 'ROJA', (230, 60, 50), r=12, tcol=(255, 255, 255))
    marker(d, 38.5, 28, 'S6', (250, 210, 60))
    arrow(d, [(17, 2), (17, 16), (24, 22), (33, 25)])
    arrow(d, [(36, 28), (32, 31)], (120, 220, 120))
    d.text(P(21, 36), 'vuelta por el ascensor al atrio (atajo)', fill=(150, 230, 150), font=font)
    d.text(P(1, 2), 'cocina del food court', fill=(220, 220, 220), font=font_s)
    d.text(P(1, 3.2), '-> escalera de servicio', fill=(220, 220, 220), font=font_s)
    return img


# ------------------------------------------------------------------ roof
def roof():
    img, d = panel('TEJADO', 0, 0)
    room(d, 0, 8, 8, 30, 'roof', 'tejado del cine')
    room(d, 16, 8, 32, 32, 'roof')
    room(d, 18, 14, 30, 28, 'void')
    d.text(P(18.4, 14.3), 'CLARABOYA (paneles rotos)', fill=(250, 250, 250), font=font)
    d.text(P(18.4, 15.4), 'se puede caer al atrio', fill=(250, 250, 250), font=font_s)
    room(d, 8, 14, 16, 18, 'roof', 'pasarela')
    room(d, 34, 10, 40, 16, 'service', 'climatizacion')
    room(d, 32, 12, 34, 14, 'roof')
    room(d, 20, 32, 28, 36, 'service', 'LETRERO', ldy=-0.8)
    marker(d, 6, 10, 'llega', (200, 200, 200), r=12)
    marker(d, 24, 34.9, 'EXIT', (230, 50, 40), r=11, tcol=(255, 255, 255))
    marker(d, 24, 21, 'S7', (250, 210, 60))
    arrow(d, [(6, 12), (6, 16), (17, 16), (17, 30), (24, 31), (24, 33.6)])
    d.text(P(1, 37), 'combate final en el tejado (Assault Commander + troopers)', fill=(240, 160, 120), font=font)
    d.text(P(1, 38.3), 'boton nuclear dentro del cuarto del letrero', fill=(240, 160, 120), font=font)
    return img


def legend(w):
    img = Image.new('RGB', (w, 120), (34, 34, 38))
    d = ImageDraw.Draw(img)
    items = [('public', 'zonas publicas'), ('void', 'hueco / claraboya'), ('shop', 'tiendas abiertas'),
             ('closed', 'cerradas'), ('service', 'servicio / oficinas'), ('stairs', 'escaleras / ascensor'),
             ('garage', 'garaje'), ('outside', 'exterior / plantas')]
    for i, (k, t) in enumerate(items):
        x = 20 + (i % 4) * 300
        y = 12 + (i // 4) * 24
        d.rectangle([x, y, x + 18, y + 14], fill=COL[k], outline=(0, 0, 0))
        d.text((x + 26, y), t, fill=(230, 230, 230), font=font)
    y = 64
    d.line([(20, y + 8), (50, y + 8)], fill=(255, 220, 40), width=3)
    d.text((58, y + 1), 'SECCION 1 (lo que se construye primero)', fill=(255, 220, 40), font=font)
    d.line([(380, y + 8), (410, y + 8)], fill=(60, 60, 60), width=5)
    d.text((418, y + 1), 'persiana cerrada', fill=(230, 230, 230), font=font)
    d.line([(560, y + 8), (590, y + 8)], fill=(120, 220, 255), width=2)
    d.text((598, y + 1), 'conducto (vent)', fill=(230, 230, 230), font=font)
    d.ellipse([740, y + 1, 754, y + 15], fill=(250, 210, 60), outline=(0, 0, 0))
    d.text((760, y + 1), 'S = secreto', fill=(230, 230, 230), font=font)
    d.line([(880, y + 8), (910, y + 8)], fill=(255, 120, 60), width=3)
    d.text((918, y + 1), 'ruta principal', fill=(230, 230, 230), font=font)
    d.text((20, 92), 'STARLIGHT MALL - nivel 1 del nuevo episodio. Boceto de diseno, no a escala exacta.',
           fill=(180, 180, 180), font=font)
    return img


if __name__ == '__main__':
    a, b, c, e = ground(), upper(), garage(), roof()
    W = a.size[0] * 2
    out = Image.new('RGB', (W, a.size[1] * 2 + 120), (34, 34, 38))
    out.paste(a, (0, 0))
    out.paste(b, (a.size[0], 0))
    out.paste(c, (0, a.size[1]))
    out.paste(e, (a.size[0], a.size[1]))
    out.paste(legend(W), (0, a.size[1] * 2))
    out.save(OUT)
    print(OUT, out.size)
