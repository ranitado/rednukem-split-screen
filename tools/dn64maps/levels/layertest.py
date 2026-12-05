"""Map kit test map for several floors (layertest.map): rooms above rooms, a sprite gallery, walk links.

Layout (x right, y down, units):
  V   atrium 0..8192 x 0..8192, floor 0, ceiling -36864 (layer 0); player 1 starts here
      stairs along its south side up to a gallery of floor sprites along its east side (z -16384)
  GS  ground-floor shop east of V, open to V (layer 0)
  GR  ground-floor back room behind GS, south of it (layer 0); its front stops 128 short of V
  US  upper shop, floor -16384, ABOVE GS and GR (layer 1): open to V above GR, reached from the gallery
  K1  corridor west of V ending in a walk link (silent SE 7) to K1' far east, floor -8192
  K2  corridor west of V ending in a classic eye-height SE 7 (not on the floor) to K2' far east
Enemies: one in GS, one in GR, one in US straight above the one in GR, one on the gallery.
Co-op starts: V floor, gallery, US, GR (players 3 and 4 one above the other).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from mapkit import *  # noqa: E402,F401,F403

PANEL, SIGN, ARROW = 21000, 21002, 21005
GALLERY_Z = -16384


def build():
    m = Map('layertest', wall=W(T.BRICK), floor_tex=T.GREY_FLOOR, ceil_tex=T.CONCRETE)

    # ---- atrium, ground floor shops, upper shop
    V = m.sector(rect(0, 0, 8192, 8192), floor=0, ceil=-36864, wall=W(PANEL), name='atrium_V')
    GS = m.sector(rect(8192, 0, 12288, 4096), floor=Surface(0, picnum=T.FLAGSTONES), ceil=-14336,
                  wall=W(T.TECH_WALL), name='ground_shop_GS')
    GR = m.sector(rect(8320, 4096, 12288, 8192), floor=Surface(0, picnum=T.FLAGSTONES), ceil=-14336,
                  wall=W(T.TECH_WALL), name='ground_back_GR')
    US = m.sector([(8192, 4096), (8320, 4096), (8320, 0), (12288, 0), (12288, 8192), (8192, 8192)],
                  floor=Surface(GALLERY_Z, picnum=T.WOOD_SLATS), ceil=-30720, wall=W(T.RUSTY_METAL),
                  name='upper_shop_US', layer=1)

    # stairs up to the gallery, the gallery itself (floor sprites over the atrium floor)
    stairs(m, (1024, 6912), (6144, 6912), 2048, -2048, GALLERY_Z, 8, ceil=-36864, floor_tex=T.STONE_SLAB,
           riser=W(T.HAZARD_WALL))
    bridge(m, (7168, 256), (7168, 7936), 2048, GALLERY_Z)

    # ---- walk link (map kit rule: silent SE 7 = same spot, same direction)
    m.sector(rect(-6144, 1024, 0, 3072), floor=0, ceil=-14336, name='corridor_K1')
    walk_link(m, rect(-6656, 1024, -6144, 3072), (37376, 0), 0, -14336, dest_floor_z=-8192, dest_ceil_z=-22528,
              name='link_K1')
    m.sector(rect(24576, 1024, 30720, 3072), floor=-8192, ceil=-22528, wall=W(T.TECH_WALL), name='corridor_K1d')
    m.sector(rect(20480, 0, 24576, 4096), floor=-8192, ceil=-24576, wall=W(T.TECH_WALL), name='room_R1')

    # ---- classic eye-height SE 7 (not on the floor): one way, same spot, no flash.  The far SE must sit
    # 6144 + 1024 above the player's eye there (floor - 9984), or it sends the player straight back.
    m.sector(rect(-6144, 5120, 0, 7168), floor=0, ceil=-14336, name='corridor_K2')
    T2 = m.sector(rect(-6656, 5120, -6144, 7168), floor=0, ceil=-14336, name='eye_T2')
    T2d = m.sector(rect(30720, 5120, 31232, 7168), floor=-8192, ceil=-22528, wall=W(T.TECH_WALL), name='eye_T2d')
    m.sector(rect(24576, 5120, 30720, 7168), floor=-8192, ceil=-22528, wall=W(T.TECH_WALL), name='corridor_K2d')
    m.sector(rect(20480, 4096, 24576, 8192), floor=-8192, ceil=-24576, wall=W(T.TECH_WALL), name='room_R2')
    ch = new_channel()
    m.sprite(-6400, 6144, T.SECTOREFFECTOR, z=-9728, lotag=7, hitag=ch, sectnum=T2.index)
    m.sprite(30976, 6144, T.SECTOREFFECTOR, z=-8192 - 17152, lotag=7, hitag=ch, sectnum=T2d.index)

    # ---- things
    m.start(2048, 2048, ang=0)
    m.coop_start(7168, 3072, ang=1024, z=GALLERY_Z)       # on the gallery
    m.coop_start(10240, 6144, ang=1024, layer=1)          # upper shop
    m.coop_start(10240, 6144, ang=1024, layer=0)          # ground back room, straight below
    m.coop_start(3072, 2048, ang=0)
    enemy(m, 11264, 1536, T.PIGCOP, ang=1024, layer=0)               # GS
    enemy(m, 11264, 7168, T.LIZTROOP, ang=1024, layer=0)             # GR
    enemy(m, 11264, 7168, T.LIZTROOP, ang=1024, layer=1)             # US, above it
    enemy(m, 7168, 1024, T.LIZTROOP, ang=512, z=GALLERY_Z)           # on the gallery
    item(m, 7168, 5120, T.ATOMICHEALTH, z=GALLERY_Z)                 # on the gallery
    item(m, 9216, 2048, T.FIRSTAID, layer=0)
    item(m, 9216, 2048, T.SHIELD, layer=1)
    item(m, 22528, 2048, T.ATOMICHEALTH)
    item(m, 22528, 6144, T.ATOMICHEALTH)
    return m


if __name__ == '__main__':
    mm = build()
    mm.validate()
