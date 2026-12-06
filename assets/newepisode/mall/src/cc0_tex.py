"""CC0 photo -> DN64-style tile (overhaul brief, the section 9 decisions).

  python -I cc0_tex.py SRC TILE NAME [--size 128] [--box x0,y0,x1,y1] [--grp surf] [--ncol 16] [--seed N]
                       [--desat 0..1] [--gain F] [--out DIR]

Sources: ambientCG and Poly Haven only, CC0, 1K or 2K images.  The raw downloads stay outside git in
newepisode-shared/cc0-src/<asset>/ and are data: this script (which lives here, not there) only decodes
them with Pillow (PNG or JPEG, at most 4096 x 4096) and never runs anything from that folder (-I: neither
the current folder nor the script's goes on the import path; run it from outside cc0-src).  Every asset
used goes into ../LICENSES.txt (the script prints the line to add).

Steps:
  1. crop: --box, or the largest centred square;
  2. down to twice the target size;
  3. made seamless, one axis at a time: the image is blended with a copy rolled by half, the copy taking
     over only in the outer quarter, where the original's edge would show when the tile repeats;
  4. down to the target size (--size, square);
  5. texlib.grade() for the group (contrast, saturation, stains, grain: the same grade as the drawn
     textures, so the photo turns into a worn Duke material, not a sharp photo);
  6. texlib.finish(): ncol colours, RGBA5551, dithered, as every mall texture.
Writes DIR/TILE_NAME.png (DIR defaults to ../textures).  Then run make_grp.py (or set "grp" in
textures.json) and texmetrics.py / gates.py to check it."""
import argparse
import os
import site
import sys

if site.getusersitepackages() not in sys.path:     # python -I drops the user site, where numpy lives
    sys.path.append(site.getusersitepackages())
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)            # python -I / -P leave the script folder out; texlib lives here
import texlib as T  # noqa: E402

MAX_SIDE = 4096


def load(path):
    Image.MAX_IMAGE_PIXELS = MAX_SIDE * MAX_SIDE
    im = Image.open(path)
    if im.format not in ('PNG', 'JPEG'):
        raise SystemExit('%s: %s, only PNG or JPEG' % (path, im.format))
    if max(im.size) > MAX_SIDE:
        raise SystemExit('%s: %dx%d, at most %d a side' % ((path,) + im.size + (MAX_SIDE,)))
    return im.convert('RGB')


def seamless(a):
    """a: float H x W x 3.  Blend each axis with its half-roll in the outer quarters (see the docstring)."""
    for axis in (1, 0):
        n = a.shape[axis]
        d = np.minimum(np.arange(n) + 0.5, n - np.arange(n) - 0.5) / (0.25 * n)
        w = np.clip(d, 0, 1)
        w = w * w * (3 - 2 * w)                                  # smoothstep: 0 at the edges, 1 inside
        w = w[None, :, None] if axis == 1 else w[:, None, None]
        a = a * w + np.roll(a, n // 2, axis=axis) * (1 - w)
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('tile', type=int)
    ap.add_argument('name')
    ap.add_argument('--size', type=int, default=128)
    ap.add_argument('--box')
    ap.add_argument('--grp', default='surf', choices=sorted(T.GRADE))
    ap.add_argument('--ncol', type=int, default=16)
    ap.add_argument('--seed', type=int)
    ap.add_argument('--desat', type=float, default=0.0, help='0..1: blend toward grey before the grade')
    ap.add_argument('--gain', type=float, default=1.0, help='brightness factor before the grade')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'textures'))
    o = ap.parse_args()
    if not 22000 <= o.tile <= 22999:
        raise SystemExit('mall tiles are 22000-22999')
    im = load(o.src)
    if o.box:
        im = im.crop(tuple(int(v) for v in o.box.split(',')))
    else:
        s = min(im.size)
        x0, y0 = (im.width - s) // 2, (im.height - s) // 2
        im = im.crop((x0, y0, x0 + s, y0 + s))
    im = im.resize((2 * o.size, 2 * o.size), Image.LANCZOS)
    a = seamless(np.asarray(im, np.float64))
    if o.desat or o.gain != 1.0:
        y = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])[..., None]
        a = (a + (y - a) * o.desat) * o.gain
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((o.size, o.size), Image.LANCZOS)
    rgba = T.grade(np.asarray(im), o.grp, 'wall', o.tile if o.seed is None else o.seed)
    q = T.finish(rgba, o.ncol, dither=True)
    dst = os.path.join(o.out, '%d_%s.png' % (o.tile, o.name))
    Image.fromarray(q, 'RGBA').save(dst)
    print('wrote', os.path.normpath(dst))
    print('LICENSES.txt: %d_%s  <- %s  (site, asset id, CC0, URL)' % (o.tile, o.name, os.path.basename(o.src)))


if __name__ == '__main__':
    main()
