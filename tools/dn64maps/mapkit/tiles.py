"""DN64 tile numbers (Build picnums, the same as names.h).  Sizes are the Build sizes.

Maps refer to ROM tiles by number only.  The full catalogue (with pictures, made from the ROM, private) is
..\\newepisode-shared\\tiles\\index.csv.  New-episode tiles: kit 21000-21999, mall 22000-22999,
jungle 23000-23999 (assets/newepisode/<group>/textures/<tile>_<name>.png).
"""

# ---- editor markers (invisible in game) ----
SECTOREFFECTOR = 1
ACTIVATOR = 2
TOUCHPLATE = 3
ACTIVATORLOCKED = 4
MUSICANDSFX = 5
LOCATORS = 6
CYCLER = 7
MASTERSWITCH = 8
RESPAWN = 9
GPSPEED = 10
MAPINFO = 21999          # new-episode map info marker (removed at load): sky colours, see Map.sky_colors

# ---- player / enemies ----
APLAYER = 1405
LIZTROOP = 1680          # 55x78, Assault Trooper
OCTABRAIN = 1820
DRONE = 1880
COMMANDER = 1920         # Assault Commander
RECON = 1960
PIGCOP = 2000
LIZMAN = 2120            # Enforcer
NEWBEAST = 4610
EGG = 675                # Protector egg
GREENSLIME = 2370
ROTATEGUN = 2360
BOSS1 = 2630
BOSS3 = 2760

ENEMY_SIZE = 40          # xrepeat/yrepeat the ROM maps give enemies

# ---- weapons, ammo, items ----
FIRSTGUNSPRITE = 21
CHAINGUNSPRITE = 22
RPGSPRITE = 23
FREEZESPRITE = 24
SHRINKERSPRITE = 25
HEAVYHBOMB = 26
TRIPBOMBSPRITE = 27
SHOTGUNSPRITE = 28
DEVISTATORSPRITE = 29
FREEZEAMMO = 37
AMMO = 40                # pistol clip (ROM maps use size 16)
BATTERYAMMO = 41
DEVISTATORAMMO = 42
RPGAMMO = 44
CRYSTALAMMO = 46
HBOMBAMMO = 47
SHOTGUNAMMO = 49
COLA = 51
SIXPAK = 52
FIRSTAID = 53
SHIELD = 54
STEROIDS = 55
AIRTANK = 56
JETPACK = 57
HEATSENSOR = 59
ACCESSCARD = 60          # pal 0 blue, 21 red, 23 yellow
BOOTS = 61
ATOMICHEALTH = 100
HOLODUKE = 1348

ITEM_SIZE = 32

# ---- switches and buttons (DN64 maps place them as wall-aligned sprites) ----
NUKEBUTTON = 142         # level exit
ACCESSSWITCH = 130
ACCESSSWITCH2 = 170
SLOTDOOR = 132
LIGHTSWITCH = 134
DIPSWITCH = 162
DIPSWITCH2 = 164
HANDSWITCH = 1111
PULLSWITCH = 1122
SPACEDOORSWITCH = 136
SPACELIGHTSWITCH = 138
MULTISWITCH = 146

# ---- doors ----
DOORTILE1 = 152          # 128x64
DOORTILE3 = 154
DOORTILE4 = 155
DOORTILE5 = 150          # 128x128
DOORTILE6 = 151          # 64x128
DOORTILE7 = 156
DOORTILE8 = 157
DOORTILE9 = 158
DOORTILE10 = 159
DOORTILE11 = 1178
DOORTILE12 = 1179
DOORTILE14 = 717
DOORTILE16 = 781
DOORTILE17 = 1169
DOORTILE18 = 447
DOORTILE19 = 448
DOORTILE22 = 395
DOORSHOCK = 160
DOORTRACK = 161          # door side track (the ROM's most used door jamb)

# ---- special surfaces ----
GLASS = 503
GLASS2 = 504
W_FORCEFIELD = 663
MASKWALL1 = 285
WATERTILE = 344
WATERTILE2 = 336         # the ROM's water surface
FLOORSLIME = 200
FLOORPLASMA = 1082
PURPLELAVA = 4240
HURTRAIL = 859
SKY = 89                 # picnum the ROM gives parallax (sky) ceilings; DN64 draws its gradient sky instead
MOONSKY1 = 80
BIGORBIT1 = 84

# ---- a few plain ROM textures (see the theme sheets of the catalogue) ----
BRICK = 0                # 64x32
GREY_FLOOR = 191
STONE_FLOOR = 1205
TERRAZZO = 1204
METAL_PLATE = 216
CONCRETE = 241
STONE_SLAB = 814
FLAGSTONES = 801
SAND = 741
DIRT = 771
RUSTY_METAL = 352
DIAMOND_PLATE = 417
DARK_WOOD = 370
CRATE = 884
FLOOR_GRATE = 380
GRATING = 382
TILED_WALL = 189         # 128x128
TECH_WALL = 232
TECHWALL1 = 293
HAZARD_WALL = 354        # 128x128
WOOD_SLATS = 340
PANNEL1 = 342
TAN_MARBLE = 1105

# ---- decorations ----
EXPLODINGBARREL = 1238
FIREBARREL = 1240
SEENINE = 1247
OOZFILTER = 1079
CRACK1 = 546
FIREEXT = 916
TOILET = 569
TREE1 = 908
TREE2 = 910
CACTUS = 911
TIRE = 990
BOX = 951
RUBBERCAN = 1062
WATERDRIP = 660
WATERBUBBLEMAKER = 662
FEMPIC1 = 1280

# ---- MUSICANDSFX sound numbers the ROM maps use ----
SND_DOOR = 129           # (also 130) door sector sound
SND_LIFT = 46            # lift start; the ROM sets hitag 48 (stop)
SND_LIFT_STOP = 48
