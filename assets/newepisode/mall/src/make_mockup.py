# Flat elevation of the atrium's west side built only from the mall textures, to judge how they
# read together before the map exists. 1 texel = 8 Build units (a 64 px wall texture = 512 units).
#   python make_mockup.py -> ../mockup_atrium.png
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.normpath(os.path.join(HERE, '..', 'textures'))
OUT = os.path.normpath(os.path.join(HERE, '..', 'mockup_atrium.png'))


def t(name):
    for f in os.listdir(TEX):
        if f.endswith(name + '.png'):
            return Image.open(os.path.join(TEX, f)).convert('RGBA')
    raise KeyError(name)


def tile(img, w, h, sx=1.0, sy=1.0):
    im = img.resize((max(1, int(img.size[0] * sx)), max(1, int(img.size[1] * sy))), Image.NEAREST)
    out = Image.new('RGBA', (w, h))
    for y in range(0, h, im.size[1]):
        for x in range(0, w, im.size[0]):
            out.alpha_composite(im, (x, y)) if False else out.paste(im, (x, y), im)
    return out


def darken(img, f):
    a = np.asarray(img).astype(float)
    a[..., :3] *= f
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def scaled(img, s):
    return img.resize((int(img.size[0] * s), int(img.size[1] * s)), Image.NEAREST)


W, H = 1024, 820
FLOOR = H - 40          # ground floor level (y)
L1H = 208               # ground floor height (~4.5 m)
SLAB = 40               # slab + fascia
L2 = FLOOR - L1H - SLAB  # upper floor level
L2H = 200

img = Image.new('RGBA', (W, H), (20, 20, 24, 255))

# --- skylight gable above the upper floor
gable_top = L2 - L2H - 150
sky = tile(t('skylight_glass'), W, 150)
sky_b = tile(t('skylight_broken'), W, 150)
mask = Image.new('L', (W, 150), 0)
ImageDraw.Draw(mask).polygon([(0, 150), (W // 2, 0), (W, 150)], fill=255)
mixsky = sky.copy()
mixsky.paste(sky_b.crop((384, 0, 640, 150)), (384, 0))
mixsky.paste(sky_b.crop((128, 64, 256, 150)), (128, 64))
img.paste(darken(mixsky, 0.9), (0, gable_top), mask)
beam = t('steel_beam')
d = ImageDraw.Draw(img)
d.line([(0, gable_top + 150), (W // 2, gable_top), (W, gable_top + 150)], fill=(60, 64, 70), width=8)

# --- upper floor back wall: plaster, then shop fronts
img.paste(darken(tile(t('wall_plaster'), W, L2H), 0.75), (0, L2 - L2H))
img.paste(darken(tile(t('steel_beam'), W, 24), 0.8), (0, L2 - L2H - 2))
# TOY BUNKER front (left) and a dark papered shop (right)
img.paste(darken(tile(t('shop_window_lit'), 384, 128), 0.85), (64, L2 - 128))
img.paste(t('sign_toybunker').resize((384, 96), Image.NEAREST), (64, L2 - 128 - 96))
img.paste(tile(t('wall_pillar'), 64, L2H), (0, L2 - L2H))
img.paste(tile(t('wall_pillar'), 64, L2H), (448, L2 - L2H))
img.paste(darken(tile(t('shop_window_dark'), 384, 128), 0.8), (512, L2 - 128))
img.paste(tile(t('metal_trim'), 384, 32), (512, L2 - 160))
img.paste(tile(t('wall_pillar'), 64, L2H), (896, L2 - L2H))
up = t('sign_upper_level').resize((192, 48), Image.NEAREST)
img.alpha_composite(up, (608, L2 - 128 - 64))

# --- railing along the gallery edge, vines over it
rail = tile(t('railing'), W, 64, 1.0, 0.75)
img.alpha_composite(rail, (0, L2 - 48))

# --- slab with the fascia
img.paste(tile(t('gallery_fascia'), W, SLAB, 1.0, SLAB / 64), (0, L2))

# --- ground floor: MEGAVOLT (shuttered), pillar, KICKZ (lit), garage sign
gf_top = FLOOR - L1H
img.paste(darken(tile(t('wall_stone_panel'), W, L1H), 0.85), (0, gf_top))
# MEGAVOLT: dark interior behind the grille
inside = darken(tile(t('shop_window_dark'), 448, 144), 0.45)
img.paste(inside, (32, FLOOR - 144))
img.alpha_composite(tile(t('shutter_grille'), 448, 144), (32, FLOOR - 144))
img.paste(t('sign_megavolt').resize((448, 64), Image.NEAREST), (32, FLOOR - 144 - 64))
img.alpha_composite(scaled(t('sign_out_of_business'), 1.3), (330, FLOOR - 126))
img.paste(tile(t('wall_pillar'), 64, L1H), (480, gf_top))
# KICKZ
img.paste(tile(t('shop_window_lit'), 384, 144), (544, FLOOR - 144))
img.paste(t('sign_kickz').resize((384, 64), Image.NEAREST), (544, FLOOR - 144 - 64))
img.paste(tile(t('wall_pillar'), 64, L1H), (960, gf_top))
img.alpha_composite(t('poster_closing_sale'), (704, FLOOR - 120))

# --- hanging banners and vines in front
ban = scaled(t('banner_starlight'), 1.25)
for bx in (200, 760):
    img.alpha_composite(ban, (bx, L2 - L2H - 20))
vl = scaled(t('vines_long'), 1.25)
vs = scaled(t('vines_short'), 1.25)
for vx, v in ((40, vl), (330, vs), (420, vl), (600, vs), (880, vl)):
    img.alpha_composite(v, (vx, L2 - 52))

# --- ground floor props in front: planter with plants, kiosk, litter
pl_w, pl_h = 256, 56
planter = tile(t('planter_side'), pl_w, pl_h, 1.0, pl_h / 64)
bush = scaled(t('plant_tall'), 2.0)          # plant_bush (22110) was dropped in round 4
tall = scaled(t('plant_tall'), 2.2)
img.alpha_composite(tall, (110, FLOOR - pl_h - tall.size[1] + 22))
img.alpha_composite(bush, (180, FLOOR - pl_h - bush.size[1] + 26))
img.alpha_composite(bush.transpose(Image.FLIP_LEFT_RIGHT), (40, FLOOR - pl_h - bush.size[1] + 30))
img.paste(planter, (60, FLOOR - pl_h))
# kiosk
kx, kw, kh = 640, 256, 72
img.paste(tile(t('kiosk_wood'), kw, kh, 1.0, kh / 64), (kx, FLOOR - kh))
img.paste(darken(tile(t('metal_trim'), 12, 120), 0.9), (kx + 4, FLOOR - kh - 120))
img.paste(darken(tile(t('metal_trim'), 12, 120), 0.9), (kx + kw - 16, FLOOR - kh - 120))
img.paste(darken(Image.new('RGBA', (kw - 32, 110), (60, 50, 40, 255)), 1.0), (kx + 16, FLOOR - kh - 110))
img.alpha_composite(t('kiosk_menu').resize((128, 64), Image.NEAREST), (kx + 64, FLOOR - kh - 104))
img.alpha_composite(tile(t('awning_band'), kw + 32, 48, 1.0, 1.5), (kx - 16, FLOOR - kh - 150))
img.paste(t('sign_bigbite').resize((192, 48), Image.NEAREST), (kx + 32, FLOOR - kh - 196))
img.alpha_composite(scaled(t('litter_cans'), 1.5), (880, FLOOR - 40))
img.alpha_composite(scaled(t('litter_paper'), 1.5), (300, FLOOR - 40))
img.alpha_composite(scaled(t('aframe_sign'), 1.2), (440, FLOOR - 70))
img.alpha_composite(scaled(t('shopping_cart'), 1.3), (520, FLOOR - 80))

# --- floor strip
img.paste(darken(tile(t('floor_checker_dirty'), W, 40), 0.8), (0, FLOOR))

# slight top-down darkening for mood
a = np.asarray(img).astype(float)
yy = np.linspace(0, 1, H)[:, None]
a[..., :3] *= (0.62 + 0.38 * yy)[..., None] ** 0.6
img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
d = ImageDraw.Draw(img)
f = ImageFont.load_default(size=13)
d.text((8, 6), 'Alzado del lado oeste del atrio (solo texturas propias, sin perspectiva).', fill=(230, 230, 200), font=f)
img.convert('RGB').save(OUT)
print(OUT)
