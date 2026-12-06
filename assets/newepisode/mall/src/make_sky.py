"""The mall's sky picture (overhaul round 2): an overcast dusk over Los Angeles, original and generated.

  python -P make_sky.py        writes ../textures/22990_sky_dusk.png (2048 x 512, true colour, not quantised)

A strip of sky for mapkit.atmosphere.sky_picture(m, 22990, top=TOP, bottom=BOTTOM): its top row is TOP degrees
above the horizon, its bottom row BOTTOM degrees below (the engine repeats the first and last rows beyond).
What it shows, left to right is the full 360 degrees (the map turns it with SKY_ANG so the glow sits in the
west, where the sun went down):
  - a slate-blue overcast, darker toward the top, with a low, stretched stratocumulus deck (fbm noise squashed
    toward the horizon, so the clouds recede); cloud undersides lit a dull rose-orange in the west;
  - a warm band of afterglow low in the west, and the sodium haze of the city low all round (stronger in the
    north-east, downtown);
  - at and below the horizon, the haze colour HAZE, which is also the map's fog colour (mall.py), so fogged
    walls far away melt into the sky.
No skyline silhouettes: the city around the mall is built from geometry (brief 5), the sky only lights it."""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'textures', '22990_sky_dusk.png'))
W, H = 2048, 512
TOP, BOTTOM = 60, -12                 # degrees of the top and bottom rows
HAZE = (62, 62, 76)                   # horizon haze = fog colour (mall.py FOG_RGB)
WEST_U = 0.5                          # where in the picture (0..1) the afterglow is centred
DOWNTOWN_U = 0.875                    # the city's glow


def fbm(w, h, cells, octaves, rng, pers=0.55):
    """Tileable value noise sum (wraps in x and y), 0..1."""
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cx, cy = cells[0] * 2 ** o, cells[1] * 2 ** o
        g = rng.random((cy, cx))
        xs = np.arange(w) * cx / w
        ys = np.arange(h) * cy / h
        x0 = np.floor(xs).astype(int)
        y0 = np.floor(ys).astype(int)
        fx = xs - x0
        fy = ys - y0
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        x1 = (x0 + 1) % cx
        a = g[y0][:, x0]
        b = g[y0][:, x1]
        y1 = (y0 + 1) % cy
        c = g[y1][:, x0]
        d = g[y1][:, x1]
        top = a + (b - a) * fx[None, :]
        bot = c + (d - c) * fx[None, :]
        out += amp * (top + (bot - top) * fy[:, None])
        tot += amp
        amp *= pers
    return out / tot


def lerp(a, b, t):
    return a + (b - a) * t


def main():
    rng = np.random.default_rng(990)
    deg = TOP - (np.arange(H) + 0.5) * (TOP - BOTTOM) / H            # elevation of each row
    u = (np.arange(W) + 0.5) / W
    E = np.repeat(deg[:, None], W, 1)
    U = np.repeat(u[None, :], H, 0)

    def around(c, width):
        d = np.abs((U - c + 0.5) % 1.0 - 0.5)
        return np.exp(-(d / width) ** 2)

    haze = np.array(HAZE, float)
    zenith = np.array((30, 33, 48), float)
    mid = np.array((52, 55, 72), float)
    t = np.clip(E / TOP, 0, 1)[..., None]
    sky = np.where(t > 0.35, lerp(mid, zenith, (t - 0.35) / 0.65), lerp(haze, mid, t / 0.35))
    sky = np.where(E[..., None] <= 0, haze, sky)

    # afterglow in the west and the city's sodium haze, both low
    low = np.exp(-np.clip(E, 0, None) / 7.0)
    glow = (1.2 * around(WEST_U, 0.16) * low)[..., None] * np.array((70, 34, 14), float)
    city = ((0.35 + 0.65 * around(DOWNTOWN_U, 0.12)) * np.exp(-np.clip(E, 0, None) / 4.0))[..., None] * \
        np.array((26, 16, 4), float)
    sky = sky + glow + city

    # the cloud deck: a plane of 2D noise over the eye, each pixel's ray meets it at distance 1/tan(elevation),
    # so the clouds recede and squash toward the horizon and join up all round
    grid = fbm(1024, 1024, (6, 6), 6, rng)
    fine = fbm(1024, 1024, (24, 24), 4, rng)
    th = U * 2 * np.pi
    d = 1.0 / np.tan(np.radians(np.clip(E, 0.8, None)))
    qx = d * np.cos(th) * 70.0
    qy = d * np.sin(th) * 70.0

    def samp(g, x, y):
        x, y = x % 1024, y % 1024
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - x0, y - y0
        x1, y1 = (x0 + 1) % 1024, (y0 + 1) % 1024
        return (g[y0, x0] * (1 - fx) * (1 - fy) + g[y0, x1] * fx * (1 - fy) + g[y1, x0] * (1 - fx) * fy +
                g[y1, x1] * fx * fy)
    deck = samp(grid, qx, qy) * 0.75 + samp(fine, qx * 1.7, qy * 1.7) * 0.25
    persp = np.clip(1.0 - E / TOP, 0, 1)                                 # 0 at the top, 1 at the horizon
    cover = np.clip((deck - 0.40) / 0.16, 0, 1) * np.clip(E / 2.5, 0, 1)
    lit = (0.8 * around(WEST_U, 0.22) * persp ** 1.5)[..., None] * np.array((80, 40, 22), float)
    under = np.array((30, 31, 42), float) + lit
    edge = np.clip((deck - 0.52) / 0.25, 0, 1)[..., None]
    cloud = under * (1 - 0.2 * edge) + (0.3 * persp)[..., None] * haze + edge * np.array((22, 21, 24), float)
    sky = sky * (1 - 0.85 * cover[..., None]) + cloud * (0.85 * cover[..., None])

    # fade everything into the haze in the last few degrees
    hz = np.clip(1 - E / 3.0, 0, 1)[..., None]
    sky = lerp(sky, haze, hz)
    sky += rng.normal(0, 1.2, sky.shape)                                 # break up banding
    Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), 'RGB').save(OUT, optimize=True)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
