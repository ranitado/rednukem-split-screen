# Garage B1's painted bay numbers, tiles 22470-22487: 01 to 18 in worn yellow road paint, for floor sprites at the
# lane end of each bay (one tile per bay: one sprite each).  Original art for this project.
#   python make_textures.py 22470 22471 ...      (build only these tiles)
import numpy as np

from make_textures import tex, R
from texlib import *  # noqa: F401,F403

PAINT = (222, 196, 72)
BAY_FIRST, BAY_COUNT = 22470, 18


def _bay_number(n):
    def make():
        """A bay number, 64x32 (drawn flat, read from the lane: the top of the tile points into the bay): two
        stencil digits in yellow road paint, worn by tyres, with a short bar under them."""
        w, h = 64, 32
        rng = R(470 + n)
        c = Canvas(w, h)
        draw_text(c, '%02d' % n, 32, 3, 2.4, 3.0, PAINT, width=2.0, spacing=3, align='center')
        c.over(PAINT, c.mask().rect(14, 26, 50, 29).arr())
        out = c.result()
        wear = fbm(w, h, 6, 3, rng) > 0.2                            # tyre wear: patches with no paint left
        speck = rng.random((h, w)) > 0.04
        keep = wear & speck
        out[..., 3] = np.where((out[..., 3] >= 110) & keep, 255, 0)
        out[..., :3] = (out[..., :3] * (0.82 + 0.18 * rng.random((h, w, 1)))).astype(out.dtype)
        return out
    make.__name__ = 'bay_%02d' % n
    return make


for _i in range(BAY_COUNT):
    tex(BAY_FIRST + _i, 'bay_%02d' % (_i + 1), kind='sprite')(_bay_number(_i + 1))
