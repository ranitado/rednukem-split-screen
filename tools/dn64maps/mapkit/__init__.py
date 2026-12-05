"""dn64maps.mapkit: build Duke Nukem 64 (Rednukem REALITY mode) levels as Build v7 .map files from Python.

    from mapkit import *
    m = Map('demo', wall=W(T.BRICK), floor_tex=T.GREY_FLOOR, ceil_tex=T.CONCRETE)
    m.sector(rect(0, 0, 4096, 4096), floor=0, ceil=-16384)
    m.start(2048, 2048, ang=0)
    m.validate(); m.preview('demo.png'); m.save('demo.map')

See tools/dn64maps/README.md.
"""
from . import tiles
from . import tiles as T
from .geometry import rect, regular_polygon, signed_area, build_angle
from .builder import (Map, Sector, Sprite, Surface, W, BuildError, ZSCALE, PLAYER_HEIGHT, MAX_STEP,
                      PARALLAX, SLOPED, SWAPXY, SMOOSH, XFLIP, YFLIP, RELATIVE,
                      W_BLOCK, W_SWAPBOTTOM, W_ALIGNBOTTOM, W_XFLIP, W_MASKED, W_ONEWAY, W_HITSCAN, W_TRANS,
                      W_YFLIP, W_TRANS2,
                      S_BLOCK, S_TRANS, S_XFLIP, S_YFLIP, S_WALL, S_FLOOR, S_ONESIDED, S_CENTER, S_HITSCAN,
                      S_TRANS2, S_INVISIBLE)
from .constructs import (door, lift, elevator, stairs, ramp, window, masked, shallow_water, deep_water, wall_sprite, switch,
                         exit_button, secret, sky, enemy, item, new_channel, GLASS_STYLE, bridge, walk_link)
from .mapfile import read_map, write_map
from .atmosphere import sky_picture, fog, render_features, sloped_sprite, ramp_sprite, heinum, S_SLOPE
from .kvx import Voxels

API_VERSION = 3   # 2: layers (sectors above sectors), bridge(), walk_link(); 3: sky_picture(), fog(),
                  # render_features(), sloped_sprite(), ramp_sprite(), Voxels; everything of 1 and 2 unchanged
