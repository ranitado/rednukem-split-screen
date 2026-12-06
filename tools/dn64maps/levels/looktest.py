"""Map kit test map for the new-episode looks (looktest.map): sky picture, colour fog, 3D props, sloped sprites.

Layout (x right, y down, units):
  C   courtyard 0..12288 x 0..12288, floor 0, open sky (the kit's sky picture, tile 21010); player 1 starts
      at its west side looking east
      3D props (voxel models 21020-21023): benches, planters, crates (two stacked), litter bins
  P   raised platform 8192..11264 x 1024..4608, floor -4096, inside C; glass balustrade panels leaning
      outwards (sloped sprites, tile 21011) along its west and south edges; a plank ramp (a blocking
      sloped sprite) up to it from the west; fallen wall panels (sloped sprites, tile 21012) at its foot
  H   hall 12288..36864 x 5120..7168, east of C: 24576 long for the fog; crates and atomic healths along
      it; at its far end two signs, one full bright (shade -8: never fogged), one normal (fogged out)
Fog: the sky picture's horizon colour, from 2048 to 24000 units.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from mapkit import *  # noqa: E402,F401,F403

PANEL, SIGN = 21000, 21002
SKY_PIC, GLASS, DEBRIS = 21010, 21011, 21012
BENCH, PLANTER, CRATE, BIN = 21020, 21021, 21022, 21023
PLATFORM_Z = -4096
CRATE_REP = 48                     # 32 voxels x 12 units: 384 units, 6144 z units high


def build():
    m = Map('looktest', wall=W(T.BRICK), floor_tex=T.FLAGSTONES, ceil_tex=T.CONCRETE)
    sky_picture(m, SKY_PIC)
    fog(m, (176, 186, 196), end=24000, start=2048)
    render_features(m, voxels=True, sloped_sprites=True)

    # ---- courtyard, platform, hall
    C = sky(m.sector(rect(0, 0, 12288, 12288), floor=0, ceil=-32768, name='courtyard_C'))
    sky(m.sector(rect(8192, 1024, 11264, 4608), floor=Surface(PLATFORM_Z, picnum=T.STONE_SLAB), ceil=-32768,
                 wall=W(T.CONCRETE), name='platform_P'))
    m.sector(rect(12288, 5120, 36864, 7168), floor=Surface(0, picnum=T.CONCRETE), ceil=-12288,
             wall=W(T.TECH_WALL), name='hall_H')
    assert C.index == 0

    # ---- 3D props in the courtyard
    for x, y, a in ((4608, 4864, 1024), (4608, 7424, 1024), (2560, 10752, 1536), (7680, 10240, 1800)):
        m.sprite(x, y, BENCH, ang=a, xrepeat=40, yrepeat=40)
    for x, y in ((3584, 2560), (3584, 9728), (6656, 2560), (10752, 11264)):
        m.sprite(x, y, PLANTER, ang=(x * 7 + y) & 2047, xrepeat=48, yrepeat=48)
    for x, y, a in ((5888, 6144, 100), (6400, 5376, 300), (6912, 6656, 1700)):
        m.sprite(x, y, CRATE, ang=a, xrepeat=CRATE_REP, yrepeat=CRATE_REP, cstat=S_BLOCK)
    m.sprite(5888, 6144, CRATE, z=-CRATE_REP * 32 * 4, ang=260, xrepeat=CRATE_REP, yrepeat=CRATE_REP)   # stacked
    for x, y in ((4608, 6144), (2048, 8960)):
        m.sprite(x, y, BIN, xrepeat=40, yrepeat=40)

    # ---- sloped sprites: a plank ramp up to the platform (players walk up it)
    ramp_sprite(m, (6144, 2816, 0), (8192, 2816, PLATFORM_Z), 640, T.WOOD_SLATS, cstat=S_BLOCK | S_HITSCAN)
    # glass balustrade leaning outwards: bottom edge on the platform, top edge 128 units out, 288 units up
    for y0, y1 in ((1024, 2432), (3200, 4608)):              # west edge (leaves room for the ramp)
        for k in range(2):
            yc = y0 + (y1 - y0) * (k + 0.5) / 2
            ramp_sprite(m, (8192 + 32, yc, PLATFORM_Z), (8192 - 96, yc, PLATFORM_Z - 4608), (y1 - y0) / 2 - 16, GLASS)
    for k in range(4):                                        # south edge
        xc = 8192 + 768 * (k + 0.5)
        ramp_sprite(m, (xc, 4608 - 32, PLATFORM_Z), (xc, 4608 + 96, PLATFORM_Z - 4608), 752, GLASS)
    # fallen wall panels at the platform's foot: their low edge on the floor, leaning at 8, 25 and 50 degrees
    for x, y, a, deg in ((8960, 5120, 1536, 8), (9984, 4864, 1536, 25), (10880, 4736, 1600, 50)):
        h = heinum(deg)
        sloped_sprite(m, x, y, -h // 2, DEBRIS, h, ang=a, xrepeat=16, yrepeat=16)   # 256 x 256 units

    # ---- hall: crates and atomic healths (face sprites) along it, two signs at the far end
    for i, x in enumerate(range(16384, 36864, 4096)):
        m.sprite(x, 5632 if i % 2 == 0 else 6656, CRATE, ang=i * 150, xrepeat=CRATE_REP, yrepeat=CRATE_REP,
                 cstat=S_BLOCK)
        item(m, x - 2048, 6144, T.ATOMICHEALTH)
    far = ((36864, 5120), (36864, 7168))
    wall_sprite(m, far[0], far[1], SIGN, z=-2048, t=0.3, xrepeat=40, yrepeat=40, shade=-8)
    wall_sprite(m, far[0], far[1], SIGN, z=-2048, t=0.7, xrepeat=40, yrepeat=40)

    # ---- players
    m.start(1536, 6144, ang=0)
    m.coop_start(1536, 4096, ang=0)
    m.coop_start(1536, 8192, ang=0)
    m.coop_start(7168, 2816, ang=0)
    m.coop_start(13312, 6144, ang=0)
    return m


if __name__ == '__main__':
    mm = build()
    mm.validate()
