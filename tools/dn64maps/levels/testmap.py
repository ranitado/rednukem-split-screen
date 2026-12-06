"""Map kit test map (kittest.map): every helper and every custom-texture case in one small level.

Layout (x right, y down, units):
  A  lower hall 0..4096 x 0..4096, floor 0: pillar (hole), deep pool, sign sprite, poster, UV-test floor
  stairs (8 steps) and a lift go east from A up to
  B  upper hall 5120..8192, floor -8192; secret alcove S on its south side
  door + glass window from B into
  C  open-sky yard 8320..10368, floor -8192: shallow water, enemies, a switch for the exit door
  H  exit room behind a switch door, with the nuke button
  ramp south from A up to
  E  raised room, floor -4096, with a fenced cage (alpha-masked walls) holding an item, an animated
     wall and an animated sprite (tiles 21006-21009)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from mapkit import *  # noqa: E402,F401,F403

PANEL, FENCE, SIGN, POSTER, UVTEST, ARROW = 21000, 21001, 21002, 21003, 21004, 21005
ANIM = 21006   # 4 frames, 21006 -> 21009 (assets/newepisode/kit/textures.json)


def build():
    m = Map('kittest', wall=W(T.BRICK), floor_tex=T.GREY_FLOOR, ceil_tex=T.CONCRETE)

    # A: lower hall with a square pillar (explicit hole) and the custom panel wall
    A = m.sector(rect(0, 0, 4096, 4096), floor=Surface(0, picnum=UVTEST), ceil=-20480, wall=W(PANEL),
                 holes=[rect(2816, 768, 3328, 1280)], name='hall_A')
    # deep pool inside A (becomes a hole of A automatically); underwater copy far south
    pool, under = deep_water(m, rect(1024, 2560, 2560, 3584), surface_z=1024, ceil_z=-20480, bottom_z=13312,
                             under_offset=(0, 10240), under_floor=T.SAND, name='pool',
                             wall=W(T.TILED_WALL))
    m.sprite(1200, 13600, T.SEENINE)          # something to look at underwater

    # stairs A -> B (8 steps of 1024) and a lift beside them
    steps = stairs(m, (4096, 1024), (5120, 1024), 1024, -1024, -8192, 8, ceil=-20480, floor_tex=T.STONE_SLAB,
                   riser=W(T.HAZARD_WALL), wall=W(T.BRICK))
    lft = lift(m, rect(4096, 2048, 5120, 3072), low_z=0, high_z=-8192, ceil_z=-20480, side=W(T.RUSTY_METAL),
               name='lift')

    # B: upper hall
    B = m.sector(rect(5120, 0, 8192, 4096), floor=Surface(-8192, picnum=T.FLAGSTONES), ceil=-24576,
                 wall=W(T.TECH_WALL), name='hall_B')
    S = m.sector(rect(7168, 4096, 8192, 4608), floor=-8192, ceil=-20480, name='secret_S')
    secret(S)
    item(m, 7680, 4352, T.ATOMICHEALTH)

    # door and window from B into C
    door(m, rect(8192, 1536, 8320, 2560), floor_z=-8192, tex=T.DOORTILE5, name='door_BC')
    window(m, rect(8192, 512, 8320, 1024), sill_z=-12288, top_z=-18432, name='window_BC')

    # C: yard with open sky and a puddle
    C = m.sector(rect(8320, 0, 10368, 4096), floor=Surface(-8192, picnum=T.DIRT), ceil=-24576, wall=W(T.BRICK),
                 name='yard_C')
    sky(C)
    puddle = shallow_water(m, rect(8832, 2816, 9856, 3840), floor_z=-7680, ceil_z=-24576, name='puddle')
    sky(puddle)   # an inner sector has its own ceiling: give it the sky too

    # exit room H behind a switch-operated door
    ch = new_channel()
    door(m, rect(10368, 1536, 10496, 2560), floor_z=-8192, tex=T.DOORTILE17, channel=ch, autoclose=None,
         name='door_CH')
    H = m.sector(rect(10496, 1024, 11520, 3072), floor=-8192, ceil=-20480, wall=W(T.TECHWALL1), name='exit_H')
    switch(m, (10368, 512), (10368, 1280), ch, z=-8192 - (28 << 8))
    exit_button(m, (11520, 1536), (11520, 2560), z=-8192 - (20 << 8))

    # ramp south from A up to E, E has a fenced cage
    ramp(m, rect(1024, 4096, 2048, 6144), edge=0, z_low=0, z_high=-4096, ceil=-20480, floor_tex=T.METAL_PLATE,
         name='ramp')
    E = m.sector(rect(0, 6144, 4096, 8192), floor=-4096, ceil=-20480, wall=W(T.WOOD_SLATS), name='room_E')
    cage = m.sector(rect(2560, 6656, 3072, 7168), floor=-4096, ceil=-20480, name='cage')
    masked(m, E, cage, FENCE)
    item(m, 2816, 6912, T.SHIELD)
    E.set_wall((0, 8192), (4096, 8192), W(ANIM, units=1024))      # animated wall (south side of E)
    m.sprite(1500, 6600, ANIM, xrepeat=40, yrepeat=40)           # animated face sprite

    # custom sprites: a face sprite (sign) and a wall poster in A, a floor arrow on the ramp
    m.sprite(3500, 2000, SIGN, xrepeat=48, yrepeat=48, cstat=S_BLOCK)
    m.sprite(3500, 2600, SIGN, xrepeat=48, yrepeat=48, cstat=S_TRANS)      # translucent custom sprite
    wall_sprite(m, (0, 0), (4096, 0), POSTER, z=-6144, t=0.3, xrepeat=48, yrepeat=48)
    m.sprite(1536, 5120, ARROW, z=None, z_offset=-16, cstat=S_FLOOR, xrepeat=32, yrepeat=32, ang=1536)

    # enemies and items
    enemy(m, 9400, 1200, T.LIZTROOP, ang=1024)
    enemy(m, 9800, 2200, T.PIGCOP, ang=1024)
    enemy(m, 6600, 3400, T.OCTABRAIN, ang=1024)
    enemy(m, 1000, 7600, T.LIZMAN, ang=0)
    item(m, 600, 1400, T.SHOTGUNSPRITE)
    item(m, 900, 1400, T.SHOTGUNAMMO)
    item(m, 1200, 1400, T.FIRSTAID)
    item(m, 600, 1800, T.AMMO)
    item(m, 6000, 800, T.CHAINGUNSPRITE)
    item(m, 6300, 800, T.BATTERYAMMO)

    # starts: player 1, co-op (lotag 1) and Duke Match (lotag 0)
    m.start(512, 512, ang=256)
    for i, (x, y) in enumerate(((768, 512), (512, 768), (768, 768))):
        m.coop_start(x, y, ang=256)
    for x, y, a in ((3600, 3600, 1280), (6000, 3000, 1024), (9000, 600, 512), (2000, 7600, 1536)):
        m.dm_start(x, y, ang=a)

    m.sky_colors((255, 150, 40), (60, 0, 90))
    return m


if __name__ == '__main__':
    mm = build()
    mm.validate()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
    os.makedirs(out, exist_ok=True)
    mm.preview(os.path.join(out, 'kittest.png'))
