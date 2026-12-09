"""New episode, level 1: STARLIGHT MALL, section 1 (newep1.map).  Design: assets/newepisode/mall/DESIGN.md.

An abandoned two-storey mall with real stacked floors (map kit layers, DN64 depth-buffer renderer).
Round the atrium run ground-floor arcades (layer 0, floor 0 up to the gallery ceiling, open to the
atrium); the upper gallery is a deck of floor sprites over them at L2 with a railing + fascia edge.  The
arcades' back walls are two-storey shop fronts: ground shops (layer 0) open through the lower front,
upper shops (layer 1) right above them through the upper front, on staggered pieces of wall.

Layout (x right/east, y down/south, Build units; 1 m ~ 390 units):

         north arcade + gallery deck  ----------------------------------
         |  escalator bay: two stopped escalators rise north onto the deck |
  west   |---------------------------------------------------------------|  east
  arcade |  atrium under a pitched skylight (ridge north-south)            |  arcade
  + deck |  planter, kiosk BIG BITE (secret on its roof), banners         |  + deck
         |---------------------------------------------------------------|
         entrance hall (drop ceiling): MEGAVOLT (grille) west, KICKZ east (stockroom, switch,
         shutter closet), restrooms door, glass entrance doors south to the plaza, garage gate SE

  West shops: SPIN CITY (ground, the whole block) under TOY BUNKER (upper, north) and ZAP ZONE (upper,
  south); a back stair behind them climbs from SPIN CITY to TOY BUNKER.  IRON PUMP gym (ground) behind
  the west arcade's north end, a secret stash behind its mirror; VIDEO VAULT (upper) above it, off the
  north arcade, a back room (secret) behind the curtain in its horror wall.
  East shops: AMMO DEPOT (ground) under BRANDT'S (upper, north part); GAME OVER arcade (ground) under
  PET PANIC (upper).
  North block: SUGAR RUSH and BYTE SHACK (ground) either side of the kitchen, the FOOD COURT (upper)
  over all three, a service stair behind them.
  North-east: STARLIGHT 6 (lobby upper, off the east gallery; the auditorium behind the blue door steps
  down to the screen); backstage a freight lift rises to the roof (layer 3), where the exit is.
  Outside (south): plaza, garden, parking lot, street, bus stop (the start); garage B1 (layer 2) under
  the lot with the security office (blue card).  A secret tunnel runs from the restrooms into MEGAVOLT.
  Outside also: a blimp over the mall, flower beds, tree islands and a cart corral in the lot, the
  attendant's booth at the ramp exit, a billboard across the street, a food truck at the kerb.

Heights (z grows down; round 6, K = 1.75 times round 5b's structure): ground 0, ground shops' ceiling
-28672, gallery deck -43008 (upper shops' floor), gallery ceiling and skylight eaves -71680, ridge -96768,
entrance hall ceiling -50176, food court ceiling -82432, cinema roof -82432 (playable), mall roof -75776
(playable), garage B1 +30720.
"""
import collections
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from mapkit import *  # noqa: E402,F401,F403
from mapkit import geometry as G  # noqa: E402
from mapkit import recipes as R  # noqa: E402
from mapkit.constructs import sky as open_sky  # noqa: E402
from mapkit.tileinfo import tile_size  # noqa: E402

# ---------------------------------------------------------------------------------------- new tiles (mall)
FLOOR_CHK, FLOOR_CHK_D, FLOOR_BORDER = 22000, 22001, 22002
CEIL, CEIL_MISS, CEIL_STAIN, CEIL_LIGHT, CEIL_LIGHT_BROKEN, CEIL_CONC = 22010, 22011, 22012, 22013, 22014, 22015
PLASTER, STONE_PANEL, PILLAR, FASCIA, TRIM = 22020, 22021, 22022, 22023, 22024
WIN_LIT, WIN_DARK, SHUTTER, GRILLE, SERVICE_DOOR = 22025, 22026, 22027, 22028, 22029
SIGN_MEGAVOLT, SIGN_KICKZ, SIGN_TOY, SIGN_BIGBITE = 22040, 22041, 22042, 22043
BANNER, OUT_OF_BUSINESS, POSTER_SALE, DIRECTORY, SIGN_PARKING, SIGN_UPPER = 22044, 22045, 22046, 22047, 22048, 22049
AWNING_BAND, AWNING_TOP, KIOSK_WOOD, KIOSK_MENU, KIOSK_FRONT = 22060, 22061, 22062, 22063, 22064
PLANTER_SIDE, PLANTER_SOIL = 22070, 22071
RAILING, RAILING_TALL = 22080, 22081
ESC_STEPS, ESC_SIDE, ESC_LANDING = 22090, 22091, 22092
SKY_GLASS, SKY_BROKEN, BEAM = 22100, 22101, 22102
PLANT_TALL, VINES_LONG, VINES_SHORT = 22111, 22112, 22113        # (round 4, TEX-156: 22110 plant_bush dropped)
LITTER_PAPER, LITTER_CANS, SHARDS, LEAVES, PUDDLE = 22114, 22115, 22116, 22117, 22118
AFRAME, CART, MANNEQUIN = 22120, 22121, 22122
GARAGE_FLOOR, GARAGE_LINE, GARAGE_P1, GARAGE_PILLAR = 22130, 22131, 22132, 22133
FAC_SPIN, FAC_PHARMACY, FAC_DARK, FAC_FOODCOURT = 22140, 22141, 22142, 22143
FAC2_BRANDTS, FAC2_SHUTTER, FAC2_DARK, FAC_LIT = 22144, 22145, 22146, 22147
GALLERY_EDGE = 22082     # deck edge: railing over the fascia (masked, for wall sprites)
# two-storey shop fronts for the arcades' back walls (128x256: upper front, slab band, ground front)
BAYS_PHARMACY, BAYS_OPTICS, BAYS_SPINCITY, BAYS_ZAPZONE = 22150, 22151, 22152, 22153
BAYS_BRANDTS, BAYS_AMMODEPOT, BAYS_FOODCOURT, BAYS_LIT_DARK = 22154, 22155, 22156, 22157
BAYS_CANDY, BAYS_FOODCOURT_UP, BAYS_TECH, BAYS_PETSHOP, BAYS_ARCADE, BAYS_CINEMA_UP = range(22158, 22164)
BAYS_VIDEO_UP, BAYS_LIT_LIT = 22164, 22165

# ---------------------------------------------------------------------------------------- new tiles (outside)
ASPHALT, ASPHALT_LINE, PAVING, CURB, GRASS = 22200, 22201, 22202, 22203, 22204
MALL_EXT, EXT_GLASS, SIGN_STARLIGHT, PYLON = 22205, 22206, 22207, 22208
LAMP_POST, BENCH, PALM, TREE_ROUND = 22209, 22210, 22211, 22212
BUS_AD, BUS_SIGN, FOUNTAIN_STONE, FOUNTAIN_JET = 22213, 22214, 22215, 22216
HEDGE, SKYLINE, FENCE, ROAD, SIDEWALK = 22217, 22218, 22219, 22220, 22221
FIRE_TRACKS, BILLBOARD_OBEY, ENTRANCE_DOOR, SIGN_LONE_PINE, TRASH_EXT, NEWS_BOX = (22222, 22223, 22224, 22225,
                                                                                22226, 22227)
# vehicles (tex_vehicles.py): sector cars (recipes.car3d) in liveries of 7 tiles each (recipes.livery: right and left
# sides, front and tail halves, top), the DUKE DOGS truck (recipes.food_truck, 22590-22595), shared parts
(LIV_RED, LIV_BLUE, LIV_WHITE, LIV_POLICE, LIV_MALLCOP, LIV_BURNED, LIV_SILVER, LIV_ROADSTER,
 LIV_PICKUP) = range(22500, 22590, 10)
# round 3 (EXT-4): the liveries repainted as painted metal with dirt and rust, the wheel arches recessed in the
# paint; two more (olive and cream sedans) and an original wheel at the ROM wheel's size
LIV_OLIVE, LIV_CREAM, WHEEL = 22610, 22620, 22604
# round 3 (EXT-1): the parking structure's deck bays (plain, and with its P), the city's shop signs, the barricade
# board, the vacant lot's dirt
PARK_BAY, PARK_BAY_P, SIGN_COIN_LAUNDRY, SIGN_LIQUOR, SIGN_PAWN, SIGN_FOR_LEASE, ROAD_CLOSED, DIRT_LOT = range(22630, 22638)
C_SLAB = 814                # (EXT-13) the Hollywood sidewalk slab (ROM, by number)
GLASS_DUSK, GLASS_CRACKED = 22638, 22639    # (EXT-16, after the review) shop glass that picks up the dusk sky
LIGHTBAR, CAR_INTERIOR, CAR_INTERIOR_BURNED, CAR_DOOR_INNER = 22600, 22601, 22602, 22603
ROM_WRECK = dict(R.ROM_CAR, side_r=R.CAR_CRUMPLED, side_l=R.CAR_CRUMPLED)   # the DN64 car kit, crumpled sides
# round 5: the crushed cars' own livery (EXT-5: a sun-bleached rose, the sides caved and scraped, instead of the ROM's
# orange crumpled kit); every livery but the burned shell has its cabin glass framed in its paint at base + 7 (the
# windscreen and rear window) and base + 8 (a side window, EXT-151); the step van's back and windscreen (EXT-2), the
# truck's back under the box (EXT-11), a burnt-out car's bare rim and its scorch (EXT-5), skylight shards (INT-65)
LIV_FADED = 22680
VAN_REAR, VAN_SCREEN, TRUCK_REAR_LOW, RIM_BURNT, SCORCH, SHARD_HANG = range(22670, 22676)
# round 5b (tex_round5b_veh.py, tex_round5b_atr.py): the step van's low rear, skirt and cab door, the red flipped
# car's side, the stained checker under the skylight gaps, the burned shell's empty window frames and engine bay,
# the food court palm's wide crown, the vine curtains
VAN_REAR_LOW, VAN_SKIRT, CAR_FLIPPED_RED, FLOOR_CHK_STAIN = range(22689, 22693)
VAN_CAB_DOOR, BURNED_FRAME, ENGINE_BAY, PALM_CROWN_WIDE, VINE_CURTAIN, CAR_FLIPPED_CREAM = range(22693, 22699)
# round 5b, MEA-238 (tex_round5b_map.py): the faces of props rebuilt as sectors, from the old sprites' own art on an
# opaque ground; the ROM's twin floodlight (1061) and plain steel (216) for the lamps, by number
PAY_STATION_COL, TACO_LINE_FRONT, BURGER_GRILL_FRONT, PIZZA_OVEN_FRONT, NEWSBOX_FRONT, CHANGE_MACHINE = range(22707, 22713)
ASPHALT_CRACK, STALL_PAINT = 22713, 22714          # (round 5b, EXT-234: the lot's floor decals)
LAMP_HEAD, POLE_STEEL = 1061, 216
PILLAR_ATRIUM, KITCHEN_STEEL = 22676, 22677     # (round 5: INT-68 the atrium's concrete columns, INT-70 kitchen steel)
SHUTTER_SLATS = 22027           # (the mall's own roll-down shutter, pale slats: the shut kiosk, the kitchens)
SKY_DUSK, SKY_ANG = 22990, 0                    # sky picture (true colour); ang 0 puts its afterglow in the west
FOG_RGB, FOG_START, FOG_END = (62, 62, 76), 4096, 56000    # = the sky picture's horizon haze (make_sky.py HAZE)
GARAGE_WALL_B1, GARAGE_ARROW, SIGN_SECURITY, CCTV = 22260, 22261, 22262, 22263
LOCKER, SEC_DESK, DONUT_BOX, NO_LOITERING = 22264, 22265, 22266, 22267
ROOF_GRAVEL, AC_UNIT, ROOF_VENT = 22270, 22271, 22272
POSTERS = (22311, 22312, 22313, 22314, 22315, 22316, 22317, 22318)   # STARLIGHT 6 movie posters (64x96)
SIGN_STARLIGHT6 = 22310
FEDORA = 22354           # hat and shades (Blues Brothers)
# shops (tex_shops.py)
SIGN_SUGAR_RUSH, CANDY_WALL, GUMBALL, GUMBALL_EMPTY, CANDY_FLOOR, STAY_PUFFY, CANDY_COUNTER = range(22280, 22287)
SIGN_BYTE_SHACK, TV_WALL, PC_SHELF, CRT_MAGIC, GAMES_SHELF, BOOMBOX, POSTER_MOBILE = range(22290, 22297)
SIGN_FOOD_COURT, SIGN_PIZZA, SIGN_TACO, MENU_PIZZA, MENU_TACO, FOOD_TRAY, FOODCOURT_FLOOR, COUNTER_FRONT,     NEON_OPEN = range(22300, 22309)
POPCORN, CONCESSION, BOX_OFFICE, CINEMA_CARPET, SEAT_BACKS, MOVIE_SCREEN, STANCHION, PROJECTOR = range(22319, 22327)
SIGN_GAME_OVER, CAB1, CAB2, CAB3, CAB4, CLAW, ARCADE_CARPET, PRIZE_COUNTER, AIR_HOCKEY = range(22330, 22339)
SIGN_PET_PANIC, AQUARIUM, SHARK_FIN, SIGN_BIGGER_TANK, ALIEN_EGG_CAGE, BIRD_CAGE, KENNEL_WALL, PET_FLOOR =     range(22340, 22348)
MIRROR_REDRUM, POSTER_MAGIC_EYE, SIGN_SHOP_SMART, CARBONITE = 22350, 22351, 22352, 22353
ROSE_BOX, SIGN_IRON_PUMP, WEIGHT_RACK, GYM_MIRROR, RUBBER_FLOOR = 22355, 22356, 22357, 22358, 22359
(SIGN_VIDEO_VAULT, VHS_NEW, VHS_HORROR, VHS_ACTION, VHS_RACK, SIGN_BE_KIND, VIDEO_CARPET, STANDEE_DAWN, BANNER_ASSURE,
 TV_CURSED, VELVET_CURTAIN) = range(22360, 22371)
BILLBOARD_WORLD, BILLBOARD_DOLLAR, FLOWER_BED, SHRUB, SIGN_RETURN_CARTS, BOOTH_WALL, BARRIER_ARM, BRIEFCASE = range(22380, 22388)
(FC_WALL, SIGN_WOK, MENU_WOK, SIGN_CROOK, MENU_CROOK, ARCADE_CEIL, ARCADE_WALL, POSTER_PARANOIDS,
 ZOLTAR) = range(22400, 22409)
(LP_WALL, BIN_FRONT, BIN_TOP, GUITAR_WALL, SIGN_NO_STAIRWAY, BANNER_EMPIRE, GUN_WALL, GUN_CASE,
 SIGN_PLASMA) = range(22410, 22419)
(TOY_WALL, GOOD_GUYS, SIGN_TURBO, CLOTHES_WALL, CLOTHES_RACK, SHOE_WALL, POWER_LACES,
 SHOE_BOXES) = range(22420, 22428)
TOY_GONDOLA = 22429                      # (round 2b) TOY BUNKER's gondola faces: boxed toys, lettering only
(CINEMA_WALL, PIZZA_OVEN, TACO_LINE, BURGER_GRILL, SODA_FOUNTAIN, REGISTER, PIZZA_BOXES,
 KAHUNA_BAG) = range(22430, 22438)
(GARAGE_CEIL, PILLAR_A, PILLAR_B, PILLAR_C, SIGN_EXIT_G, SIGN_FRYE, _, _, _, _,
 PAY_STATION, OIL_STAIN, DECO_CEIL, DECO_LIGHT, SIGN_ELEVATORS) = range(22440, 22455)   # 22446-22449 free
WATER_TOWER, HVAC_WALL, GRAFFITI_WOLV, GRAFFITI_LIVE, SIGN_LAMP = range(22460, 22465)
BAY_NUM = 22470                        # B1 bay numbers 01..18: tiles 22470..22487
BAY_NUM2 = 22228                       # (round 6b) bay numbers 19..36 of the bigger garage: tiles 22228..22245
PILLAR_PLAIN, PILLAR_D, PILLAR_E, PILLAR_F = 22003, 22004, 22005, 22006   # (round 6b) side faces; sections D-F
# (round 6b, play-test reports 8 and 9) the shops' sign plates, OPTICS, and the ROM's shopfront pieces by number
(SIGN_SPIN_CITY, SIGN_ZAP_ZONE, SIGN_BRANDTS, SIGN_AMMO_DEPOT, SIGN_OPTICS, SIGN_PHARMACY, SIGN_SHOE_BARN, SIGN_PHOTO,
 SIGN_CARDS, SIGN_TUX, SIGN_KEYS, SIGN_VITAMIN, SIGN_HOBBY, SIGN_TRAVEL, SIGN_BOOKS, SIGN_YOGURT, SIGN_WATCH,
 SIGN_PERFUME) = range(22166, 22184)
(SIGN_JEWELERS, SIGN_COMICS, SIGN_LUGGAGE, SIGN_CANDLES, SIGN_TOBACCO, SIGN_TAILOR, SIGN_MUSIC_BOX,
 SIGN_HAIR) = range(22187, 22195)
OPTICS_FRAMES, EYE_CHART, OPTICS_CASE = 22184, 22185, 22186
GABLE_GLAZING, ATRIUM_BULKHEAD, ATRIUM_CLOCK = 22195, 22196, 22197     # (round 6b, report 5) the gable ends
ROM_GLASS, SHELF_DARK, FRIDGES, CEREAL, OPTICS_CARPET = 503, 4193, 4181, 3939, 4277   # (ROM by number: glass, bare
#                                                         shelving in the dark, dairy fridges, boxed goods, dark carpet)
FALLOUT_SIGN, PHONE_SCAR, WINDOW_CARD = 22488, 22489, 22490
BREACH, GAS_PAIR = 413, 414             # hitags: the B1 shelter's breach (crack, canister, SE 13); the kitchen's gas

# ---------------------------------------------------------------------------------------- ROM swaps (overhaul 2)
# generic materials are DN64 ROM tiles by number (plaster with grime, marble, plaster pillar, concrete, metal trim,
# shutter, metal door, asphalt, tile paving, curb, overgrowth, glass, hedge, roof gravel, vent, terrazzo, carpets);
# the originals stay only for what is branded or unique.  (The bus shelter's glass stays the original see-through
# sprite; the steel beam and roof vents are sprites too, for a later round.)
PLASTER, STONE_PANEL, PILLAR, CEIL_CONC = 1191, 461, 4322, 241
# (round 3, SHP-101 / SHP-105: the pillars were ROM 4320, a round cracked pillar drawn on black: on a square
# column 128 wide its black sides filled whole faces.  4322 is plain grey plaster with a darker base band, the
# columns anchored to the floor so that band is their grime)
SHUTTER, SERVICE_DOOR = 4206, 4158
EXT_GLASS_PANE = EXT_GLASS
ASPHALT, PAVING, SIDEWALK, CURB, GRASS, EXT_GLASS, HEDGE = 773, 1205, 241, 437, 803, 3397, 747
ROOF_GRAVEL, AC_UNIT, HVAC_WALL = 741, 4176, 726
FOODCOURT_FLOOR, CINEMA_CARPET, VIDEO_CARPET, ARCADE_CARPET, PET_FLOOR = 1204, 4277, 4171, 4277, 191
FC_WALL, GARAGE_CEIL = 857, 757
# round 2: CC0 photos (Poly Haven, assets/newepisode/mall/LICENSES.txt) made into 16-colour tiles by
# src/cc0_tex.py, where they beat the ROM tile or the ROM tile's density is off (validate.py's texel density
# check: 757 and 4206 are stored at half or a quarter of their size, 4154 too, so they turned into big blocks)
CC0_ASPHALT, CC0_GARAGE_FLOOR, CC0_CONCRETE, CC0_PLASTER, CC0_TILES, CC0_CARPET, CC0_SHUTTER = range(22700, 22707)
ASPHALT, PLASTER, SHUTTER, GARAGE_CEIL = CC0_ASPHALT, CC0_PLASTER, CC0_SHUTTER, CC0_CONCRETE
# a wall of its own for every shop (round 2b, SHO-45; they all had CC0_PLASTER), ROM tiles by number: plaster with
# a grimy band and base, plaster with a grimy base, plain plaster, water damage, streaked concrete, riveted panels
WALL_TOY, WALL_VIDEO, WALL_BRANDTS, WALL_PET, WALL_MEGAVOLT, WALL_KICKZ = 1191, 1279, 4322, 754, 757, 1189
CASE_WOOD, CASE_GLASS, GUN_FACES = 4282, 4166, (3752, 3755, 3753)      # AMMO DEPOT's gun case (ROM, by number)
FIXTURE, TUBE_BROKEN = 1206, 703          # a fluorescent fixture with its tubes, a loose tube (ROM, by number)
TUBE_BUSTED = 704                         # a wall light with its tube smashed (ROM, by number): a dead ceiling tube
FIXTURE_DEAD = FIXTURE
# round 2b originals (assets/newepisode/mall/src): placeholders until they are drawn
ARCADE_WALL, ARCADE_WALL_MURAL, CAB_BACK, TOKENS_TICKETS, CLAW_GLASS, CLAW_GLASS_CRACKED = (22406, 22371, 22448, 22449,
                                                                                         22372, 22373)
SKY_PANE_FALLEN, SKY_SHARDS = 22456, 22457     # a fallen skylight pane (cracked wired glass) and its small shards
CANDY_FACE, CANDY_TOP, CANDY_SPILL, CANDY_JAR_BROKEN, WRAPPERS, SIGN_CLOSED_NOTE = 22287, 22288, 22446, 22465, 22114, 22447
BARK, FROND_DEAD, FROND_DRY, PALM_SKIRT = 22466, 22467, 22468, 22469
# (round 3, from the 2b review) an emptied candy bin's tray, the dead palm crown, the cabinets' black laminate
CANDY_EMPTY, PALM_CROWN, CAB_LAMINATE = 22640, 22641, 22642
# round 4: the review's second looted walls, KICKZ's floor, the torn carpet under TOY BUNKER's light, the street
# lamps' lens, the plenum over a missing tile, the burned bus and the flipped car, the laundromat, tower beacons
(GUN_LOOTED_B, VHS_RACK_LOOTED, FLOOR_RUBBER, CARPET_TORN, LAMP_LENS, CEIL_PLENUM, BUS_SIDE, BUS_END, BUS_ROOF,
 CAR_FLIPPED_SIDE, CAR_UNDERSIDE, WASHER_ROW, LAUNDRY_FLOOR, BEACON_RED) = range(22650, 22664)
# round 5: the laundromat's sign pylon, its dryers and price board, the fire stair's rail
LAUNDRY_PYLON, DRYER_ROW, LAUNDRY_PRICES, STAIR_RAIL = range(22664, 22668)
STAIR_TREAD = 22678         # (round 5, NEAR-194) the fire stair's treads drawn on its one sloped floor
GHOST_VALUMART, DOCK_BUMPER = 22668, 22669        # the supermarket's painted name, the dock's bumpers
BAY_NUMBER = 22470                                 # garage B1's painted bay numbers (01-18): the dock's numbers too
# (round 3, SHP-104) looted goods walls, and what lies on the shops' floors: LP sleeves, tapes, a clothes pile, shoes
GUN_LOOTED, VHS_LOOTED, LP_LOOTED, FLOOR_LP, FLOOR_VHS, CLOTHES_PILE, FLOOR_SHOES = range(22643, 22650)
GRATE = 595                 # a cast-iron grate (ROM, by number): over the street trees' pits
PLYWOOD, PLYWOOD_TAGGED, PLANKS = 821, 822, 4428   # boarded-up storefront sheets, one tagged; loose planks (ROM)
SHELF_WOOD_TOP = 4282       # the record bins' wooden rim (ROM wood, by number)
PINBALL_SIDE, PINBALL_FRONT = 22374, 22375   # black laminate pinball side and coin-door front, chrome legs below
CHAINLINK = 913             # a finer chain-link mask (ROM, by number): the corral's fence
# round 3 (EXT-1): the city round the street, ROM facades by number (the brick and stucco of Hollywood and Gun
# Crazy, the Duke-Burger strip mall, the Hollywood office band and dark tower), its concrete and its road kit
C_BRICK, C_STONE_WIN, C_APT_WIN, C_APT_WIN2 = 3407, 764, 3394, 3395
C_STUCCO_WIN, C_STUCCO_RIBBON, C_PLASTER = 794, 763, 1182
C_OFFICE, C_OFFICE_PIER, C_TOWER, C_TOWER_PIER = 743, 742, 723, 722
C_STRIP, C_STRIP_PIER = 4260, 4261       # the strip-mall face: brick parapet, a yellow line, stucco, a red stripe
C_CONC, C_ROLLDOWN, C_GRILLE, C_GLASS, C_DARK = 4151, 3883, 4176, 734, 877
C_MESH, C_NO_ADMITTANCE, C_DEMOLITION, C_SAWHORSE, C_SAWHORSE_DOWN = 962, 841, 849, 904, 1026
C_BRACE, C_TYRES, C_ANTENNA, C_CONDEMNED, C_FINE_CONC = 830, 819, 608, 949, 4275
C_CURB_FACE = 1194                       # the Hollywood kerb face (EXT-13)
SHARK_POOL_FRONT, LP_WALL_B, FLYER_GYM = 22348, 22458, 22459
GARAGE_FLOOR, CINEMA_CARPET, VIDEO_CARPET = CC0_GARAGE_FLOOR, CC0_CARPET, CC0_CARPET
TRIM = 22024                        # (our metal trim again: ROM 4154 is stored 32 wide, 4x blocks on the jambs)
# round 2: shop fittings of sectors (recipes.arcade_cab, shelf_run, bin_gondola) instead of painted walls
ARC_SLATS, CANDY_JARS, WOOD_DARK, PRIZE_BEAR, GLASS_SHARDS = 395, 4230, 880, 4400, (1031, 1032, 1033)
CRT_DEAD = 22297                     # a switched-off arcade tube (tex_shops.py)
# round 2: small props as voxel models (assets/newepisode/mall/src/make_voxels.py, drawn where the map asks for
# voxels: render_features below), and the ROM's trees by number instead of our cartoon palm and round tree
(VOX_CART, VOX_CHAIR, VOX_TABLE, VOX_REGISTER, VOX_GUMBALL, VOX_CANDY_BINS, VOX_LITTER_BIN, VOX_BENCH, VOX_AGAVE,
 VOX_STOOL, VOX_CHAIR_DOWN, VOX_CART_DOWN) = range(22800, 22812)
VOX_REP = {VOX_REGISTER: 32, VOX_GUMBALL: 32, VOX_CANDY_BINS: 32, VOX_STOOL: 32}      # the others: 40
# (round 6, the play-test: the voxel props read as piles of little cubes) Duke's way instead: round props as face
# sprites, square ones as blocks (vox(), make_prop_blocks(); original art, assets/.../tex_round6_props.py).  The
# voxel models stay behind the switch: MALL_PROPS=voxels builds them as round 5b had them; MALL_CHAIRS=blocks
# builds the food court's chairs as blocks rather than face sprites (the comparison shots)
VOXEL_PROPS = os.environ.get('MALL_PROPS', 'sprites') == 'voxels'
CHAIR_BLOCKS = os.environ.get('MALL_CHAIRS', 'sprites') == 'blocks'
(PROP_STOOL, PROP_GUMBALL, PROP_CHAIR, PROP_CHAIR_DOWN, PROP_LITTER_BIN, PROP_AGAVE, BENCH_SLATS, BENCH_SEAT_FACE,
 BENCH_BACK_FACE, TABLE_TOP_ROUND, CHAIR_PLASTIC) = range(22715, 22726)
PROP_SPRITE = {VOX_STOOL: (PROP_STOOL, 24), VOX_GUMBALL: (PROP_GUMBALL, 24), VOX_CHAIR: (PROP_CHAIR, 24),
               VOX_CHAIR_DOWN: (PROP_CHAIR_DOWN, 24), VOX_LITTER_BIN: (PROP_LITTER_BIN, 26),
               VOX_AGAVE: (PROP_AGAVE, 24)}
ROM_TREE = {PALM: (T.TREE1, 1.6), TREE_ROUND: (T.TREE2, 1.1)}     # our tile -> ROM tile, size factor

# ---------------------------------------------------------------------------------------- ROM tiles (by number)
SHELF_GOODS = 866        # store shelves with boxes
SHELF_EMPTY = 4196       # empty shelves
CONC_WALL = CC0_CONCRETE      # (ROM 466 is stored 32 high: 4x blocks up the stair walls)
TILE_FLOOR = 1205
CARPET = 4279
EXIT_SIGN = 961
RESTROOM_SIGN = 1040
EMPLOYEES_ONLY = 4607
COLA_MACHINE = 1215
SNACK_MACHINE = 1212
ATM = 867
PAYPHONE = 967
OUT_OF_ORDER = 1042
GRAND_OPENING = 4553
CLOCK = 1060
# (round 6b, play-test report 10: "the black lines under the cones") the ROM's cone, 978, ends in two opaque dark
# rows as wide as its tile; the DN64 renderer draws a face sprite flat at its middle's depth, so no sinking hides
# them.  The mall's cones are its own picture (tex_round6b), blocking and shootable as the game made the ROM's
# (its spawn code gave every CONE cstat 257); only an explosion no longer sets one alight.
TRAFFIC_CONE = 22198
CONE_CSTAT = S_BLOCK | S_HITSCAN
TOILET = 569
GENERIC_POLE = 977
HYDRANT = 981
FIRE = 2271             # animated flames
DONUTS = 1045
DESKPHONE = 4454
COFFEE_MUG = 4438
COFFEE_MACHINE = 4372
DUKEBURGER_MENU = 4246    # menu board 128x128
DUKEBURGER_DOORS = 4306   # "D D" double doors 128x128
GRILL = 4249
DUKEBURGER = 4570         # the burger statue
TABLE = 1037              # round table (face sprite)
CHAIR3 = 680              # folding chair
OFFICE_CHAIR = 556
RAT = 1267
LIZ_ON_TOILET = 1741
SIGN_ARCADE_NEON = 3679
SIGN_CINEMA_NEON = 3728
# usable / breakable ROM actors (the engine sets them up: drink, pee, break, watch)
STALL = 571               # urinal (wall sprite)
WATERFOUNTAIN = 563       # drinking fountain (face sprite): +1 health a sip, breaks into a spout
VIEWSCREEN = 502          # security monitor (wall sprite): use it to look through the CAMERA1s of its hitag
CAMERA1 = 621             # security camera (face sprite): lotag = group, hitag = pan sweep, shade = tilt (100 + shade)
LIGHTSWITCH = 134
# ambient sounds (MUSICANDSFX lotag; DN64 sound numbers flagged ambient in the ROM, chosen by where the ROM's own maps
# put them): 146 a bubbling loop (water/slime floors), 147 a machine hum loop (by a fan), 152 fire crackling (by flames)
SND_BUBBLES, SND_HUM, SND_FIRE = 146, 147, 152
CAM_GROUP = 801           # the security office's monitor shows the cameras of this group

# ---------------------------------------------------------------------------------------- ROM swaps (report 13)
# (round 6b, play-test report 13, the gallery's shopfronts: "these textures are very basic, they look like cartoons".
# The audit that followed: every texture of ours the map shows that is a plain material (not lettering, a sign,
# goods, a vehicle, a prop, or what a play-test report asked for) is a DN64 ROM tile by number, or one of the
# processed CC0 photos (22700-22706), where one fits; DESIGN.md, "Informe 13", lists them all with what replaced
# what and why the rest stay.)
FLOOR_CHK = FLOOR_CHK_D = FLOOR_CHK_STAIN = 191      # the concourse: grey floor tiles, grimy (was our checker)
FLOOR_BORDER = 1204                                  # terrazzo
CEIL = CEIL_STAIN = CEIL_MISS = 228                  # the drop ceiling: a grey panel, 512 a tile like ours
TRIM = 4255                                          # frames, jambs, sills, rails: dark steel sheet
BEAM = 4259                                          # the skylight's and the bays' beams: dirty steel, bolted
CEIL_PLENUM = 4259                                   # the void over a missing ceiling tile: the metal deck
PLANTER_SIDE, PLANTER_SOIL, FLOWER_BED, DIRT_LOT = 815, 4150, 4150, 741   # stained concrete, dark soil, gravel
KIOSK_WOOD, COUNTER_FRONT, FOUNTAIN_STONE = 2922, 814, 790   # weathered planks, a stone slab, grey stone
MALL_EXT, ATRIUM_BULKHEAD, PILLAR_ATRIUM = 4275, CC0_CONCRETE, 437    # concrete: facade; cast slab; stained columns
ESC_SIDE = KITCHEN_STEEL = 216                       # steel plate
CAB_LAMINATE = CAB_BACK = SEC_DESK = 370             # dark wood
RUBBER_FLOOR, FLOOR_RUBBER, LAUNDRY_FLOOR = 4277, 4276, 191   # dark carpet, dark tread plate, grey tiles
AWNING_TOP = 401                                     # canvas
ARCADE_WALL, CANDY_WALL, CINEMA_WALL = 4277, CC0_PLASTER, 4279    # carpet on the walls, stained plaster, red fabric
SHUTTER_SLATS = 302                                  # the kiosk's and the kitchens' shutters: the ROM's slatted shutter
# the shopfronts (report 13): the frames the ROM's own steel by number, our smoked glass instead of the ROM's
# streaked GLASS where no real window cuts the wall, the shutters weathered
SF_SHEET, SF_POST, SF_RAIL = 4255, 797, 4366         # the bays' back wall, the pilasters, the rails
GLASS_DARK, GLASS_DARK_CRACKED, GLASS_DARK_BROKEN = 22030, 22031, 22032
SHUTTER_WEATHER = (22033, 22034)
PANE_SHADE = 22         # a breakable pane's shade (the ROM's GLASS, 503, which the engine breaks: its streaks dimmed)

# ---------------------------------------------------------------------------------------- dimensions
VX = 3200                # atrium (void) half width: x in [-VX, VX]
LX = 4672                # outer (back) wall of the side galleries
VN, VS = -6144, 4096     # atrium north / south edges
LS = 3968                # south end of the galleries and strips (a column stands between them and the hall)
NL = -7616               # back wall of the north arcade
ESC = 1344               # escalator group half width (outer balustrades)
ESC_BOT = -2304          # bottom edge of the escalators
SKY_N = -2048            # north edge of the skylight (escalator bay north of it)

# (round 6, the player's play-test: "in general we have to be much more generous with heights".  Duke's eye is
# 10240 over the floor, a doorway wants 11264, a jump starts only under more than 14336 (56 << 8) and lifts the eye
# about 16000, so a room of 28672 takes a full jump without a head bump; the stock DN64 boards' rooms have a median
# of 32768.  The mall's whole structure (storeys, fronts and their openings and pictures, the atrium, the hall, the
# food court, the cinema) is K = 1.75 times taller, so the painted two-storey fronts still meet their real doors and
# windows; objects (counters, shelves, people-sized props) keep their size.  Both storeys are 28672 now (16384).
# The garage doubles (B1).  Round 5b's values in the comments.)
K = 1.75


def kz(z):
    """A structural height of round 5b, K times taller (rounded to 32: the renderer's step)."""
    return int(round(z * K / 32.0)) * 32


GC = kz(-16384)          # ground shops' ceiling: -28672 (-16384)
L2 = kz(-24576)          # gallery deck (top of the floor sprites) = upper shops' floor: -43008 (-24576)
L2C = kz(-40960)         # gallery ceiling = skylight eaves: -71680 (-40960)
STRIPF = L2 + 4096       # bottom of the gallery fascia: the deck's slab is 4096 deep, as in round 5b (-20480)
EAVES, RIDGE = L2C, kz(-55296)      # ridge -96768 (-55296)
BAYC = L2C               # escalator bay ceiling
HALL_N, HALL_S = VS, 9216
HALL_W, HALL_E = -3584, 4672
HALLC = kz(-28672)       # entrance hall (drop) ceiling: -50176 (-28672)

FAC_UNITS = (1280, 1280)  # one shop bay picture: 1280 wide, 1280 high (the facade's; round 6: not scaled)

# outside: the mall's south face, plaza, garden, parking lot, street (open sky, layer 0); garage B1 under the
# lot (layer 2, reached by a stair from the vestibule, out by a ramp in a trench east of the lot)
# (round 6) the outdoor sky: over every eye (the mall roof's eye at a jump's top -102000, the cinema roof's -108672):
# a parallax sky under an eye loses the walls of what is under it (shown in game, round 6's sky test).  A multiple
# of 16384, so a facade's bottom-aligned picture (1024 a repeat), pegged to the sky, still meets the ground
SKYZ = -114688
SKY_OLD = -45056         # round 5b's sky: the facades' top then; the annex's and the service wing's roofs, the
                         # laundromat's sign on its pylon
EXT_W, EXT_E = -8192, 14336
FAC_Y = HALL_S + 64      # the mall's south face (the plaza's north edge)
ANNEX_X, ANNEX_Y = 2560, 11264    # garage annex (vestibule, stair, B1 lobby, security office): west / south face
TRENCH_X = 12800         # the garage exit ramp runs south in a trench x TRENCH_X..EXT_E
LOT_N, LOT_S, LOT_Z = 12288, 16896, 768
WALK_S, ROAD_S, FAR_S = 17920, 19968, 20736   # (road centre line at y = 512 mod 1024)
CAN_Z = -17408           # underside of the entrance canopy
B1, B1C = 30720, 2048    # garage level floor / ceiling (round 6: twice as deep, 28672 high; round 5b 16384)
# the city (round 3): the walkable street ends at a fence at STREET_W; beyond it a cross street (road -12800 .. XW,
# its west sidewalk -13312 .. -12800) from CITY_N to CITY_S (also the back of the row of buildings south of the far
# sidewalk); east the street runs into a tunnel (to TUNNEL_X) under a parking structure (EXT_E .. PARK_X)
STREET_W, XW, CITY_N, CITY_S = -10496, -11264, 13312, 23040
PARK_X, TUNNEL_X, PARK_H = 18432, 17920, -SKYZ    # (round 6: up to the sky, as the tunnel's portal face is)
SVC_S, BACK_S = 24832, 28672     # (round 4, E8) the back service road's south edge; the south row's back line
TUNNEL_E, PARK_E = 24576, 25600  # (round 4, EXT-147) the tunnel's barricade end; the parking structure's east face


def gable_z(x):
    """Skylight ceiling z at x (ridge along x = 0, eaves at x = +-VX)."""
    t = (VX - abs(x)) / float(VX)
    return int(round(EAVES + (RIDGE - EAVES) * t))


def gable(x1, x2, pic, off=0, shade=0):
    """Ceiling Surface matching the skylight plane for a rect from x1 to x2 (same half), first wall = its
    west edge (edge 3 of rect())."""
    return Surface(gable_z(x1) + off, picnum=pic, shade=shade).slope_to((x2, 0), gable_z(x2) + off)


DOOR_H = 18432           # (round 6) a back-of-house door's opening: the rooms are 21504 or more now


def fdoor(m, outline, floor_z, tex=T.DOORTILE5, track=T.DOORTRACK, h=DOOR_H, units=None, name='door', layer=0,
          **kw):
    """(round 6) door() held to h by a header 16 thick on each side, inside the same gap (outline: a thin rect
    across it).  A ceiling door opens to its lowest neighbour's ceiling, so between two rooms of 21504 or more it
    opened as tall as they are and the door picture repeated up it; the headers' walls toward the door carry the
    picture (units: its size, default the door's width x h), the rooms see a lintel of their own wall above."""
    xs = sorted(set(q[0] for q in outline))
    ys = sorted(set(q[1] for q in outline))
    x1, x2, y1, y2 = xs[0], xs[-1], ys[0], ys[-1]
    t = 16
    if x2 - x1 <= y2 - y1:          # thin across x
        parts = (rect(x1, y1, x1 + t, y2), rect(x1 + t, y1, x2 - t, y2), rect(x2 - t, y1, x2, y2))
        across = y2 - y1
    else:
        parts = (rect(x1, y1, x2, y1 + t), rect(x1, y1 + t, x2, y2 - t), rect(x1, y2 - t, x2, y2))
        across = x2 - x1
    jamb = W(track, units=512, cstat=W_ALIGNBOTTOM)
    hdrs = [m.sector(r, Surface(floor_z, picnum=track), Surface(floor_z - h, picnum=track), wall=jamb, layer=layer,
                     name=name + '_header') for r in (parts[0], parts[2])]
    d = door(m, parts[1], floor_z=floor_z, tex=tex, track=track, layer=layer, name=name, **kw)
    pic = W(tex, units=units or (across, h // 16))
    for hd in hdrs:
        m.style_between(hd, d, pic)
    return d


def wsprite(m, x, y, ang, pic, z, xr, yr, cstat=S_WALL | S_ONESIDED, **kw):
    """Wall-aligned sprite facing ang (its picture faces that way), bottom at z."""
    return m.sprite(x, y, pic, z=z, ang=ang, cstat=cstat, xrepeat=xr, yrepeat=yr, **kw)


def faces(cont, pts, style):
    """Give every edge of outline pts (a block standing in cont) the face style (the walls of cont round it)."""
    for i in range(len(pts)):
        cont.set_wall(pts[i], pts[(i + 1) % len(pts)], style)


def floor_sprite(m, x, y, pic, xr=32, yr=32, ang=0, **kw):
    # 64 over the floor (alpha): the DN64 renderer rounds heights to steps of 32, so at 8 a decal and its floor
    # came out level and fought (flicker, stripes; round 5b's puddles, ATR-210, were the same)
    return m.sprite(x, y, pic, z=None, z_offset=-64, cstat=S_FLOOR, xrepeat=xr, yrepeat=yr, ang=ang, **kw)


def glazed(m, outline, sill_z, top_z, wall=None, sill_tex=None, top_tex=None, **kw):
    """(round 6b, play-test report 13: the ROM's GLASS, its white diagonal streaks "like a cartoon") A glazed window
    as two thin sectors of one rectangle split along its thickness, the breakable pane between them: the ROM's GLASS
    by number still (the engine breaks a masked wall by that tile, and a broken window's low sill lets a player in),
    with its lighter translucency and the light pass's PANE_SHADE, its streaks dim.  A pane on a window's face would
    share that shade with the sill and the transom of the room's wall; between the halves (same floor and ceiling)
    the wall is the glass alone.  Returns the first half."""
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
    if x2 - x1 <= y2 - y1:
        xm = (x1 + x2) // 2
        ra, rb = rect(x1, y1, xm, y2), rect(xm, y1, x2, y2)
    else:
        ym = (y1 + y2) // 2
        ra, rb = rect(x1, y1, x2, ym), rect(x1, ym, x2, y2)
    a = m.sector(ra, Surface(sill_z, picnum=sill_tex), Surface(top_z, picnum=top_tex), wall=wall, **kw)
    b = m.sector(rb, Surface(sill_z, picnum=sill_tex), Surface(top_z, picnum=top_tex), wall=wall, **kw)
    pane = W(overpicnum=ROM_GLASS, cstat_add=W_MASKED | W_BLOCK | W_HITSCAN | W_TRANS | W_TRANS2)
    m.style_between(a, b, pane)
    m.style_between(b, a, pane)
    return a


def ceiling_light(m, x, y, ceil_z, floor_z, floor_pic, pic=CEIL_LIGHT, shade=-8, floor_shade=0, size=512, stat=0, **kw):
    return m.sector(rect(x, y, x + size, y + size), Surface(floor_z, picnum=floor_pic, shade=floor_shade),
                    Surface(ceil_z, picnum=pic, shade=shade, stat=stat), **kw)


def fixture(m, x, y, ceil_z, floor_z, floor_pic, lit=False, ang=0, **kw):
    """A fluorescent fixture of the ROM (frame and two tubes, 1206) flush in the ceiling, 512 x 256 (along x, or
    along y with ang=512): lit (a pool under it) or dead."""
    w, d = (512, 256) if ang % 1024 == 0 else (256, 512)
    return m.sector(rect(x, y, x + w, y + d), Surface(floor_z, picnum=floor_pic),
                    Surface(ceil_z, picnum=FIXTURE, shade=-6 if lit else 14, stat=RELATIVE | SMOOSH), **kw)


def dead_tube(m, x, y, ceil_z, floor_z, floor_pic, **kw):
    """A busted fluorescent tube of the ROM (704) flush in the ceiling, 512 x 128 along x: dark."""
    return m.sector(rect(x, y, x + 512, y + 128), Surface(floor_z, picnum=floor_pic),
                    Surface(ceil_z, picnum=TUBE_BUSTED, shade=14, stat=RELATIVE | SMOOSH), **kw)


def ceiling_hole(m, x, y, ceil_z, floor_z, floor_pic, depth=2048, floor_shade=0, **kw):
    """A missing ceiling tile: a dark recess above the drop ceiling (round 2b, SHO-57: shade 24 / 20, the slab and
    the tile edges readable, not a black hole; the light pass keeps both: it knows them by their concrete)."""
    return m.sector(rect(x, y, x + 512, y + 512), Surface(floor_z, picnum=floor_pic, shade=floor_shade),
                    Surface(ceil_z - depth, picnum=CEIL_PLENUM, shade=26), wall=W(CEIL_PLENUM, shade=26), **kw)


def planter(m, x1, y1, x2, y2, ceil, plants, floor_tex=FLOOR_CHK, container=None, layer=None):
    """Concrete planter (too high to step on) with soil and plants.  ceil: z or a function (x1, x2) ->
    Surface for sectors under the skylight."""
    def c(a, b):
        return ceil(a, b) if callable(ceil) else Surface(ceil, picnum=CEIL)
    fw = 3 if callable(ceil) else 0
    rim = m.sector(rect(x1, y1, x2, y2), Surface(-5632, picnum=CEIL_CONC, shade=4), c(x1, x2),
                   wall=W(PLANTER_SIDE, units=(512, 512), restart=True), first_wall=fw, name='planter_rim')
    soil = m.sector(rect(x1 + 96, y1 + 96, x2 - 96, y2 - 96), Surface(-5120, picnum=PLANTER_SOIL, shade=6),
                    c(x1 + 96, x2 - 96), wall=W(PLANTER_SIDE, units=(512, 512)), first_wall=fw, name='planter_soil')
    if container is not None:
        m.style_between(container, rim, W(PLANTER_SIDE, units=(512, 512), restart=True))
    for (px, py, pic, size, flip) in plants:
        if pic == TREE_ROUND:                               # (a trunk in the soil, the crown on it)
            street_tree(m, soil, px, py, crown=28, trunk=4096, flip=flip)
            continue
        if pic == VOX_AGAVE:                                # (round 4, TEX-156: the voxel agave)
            vox(m, px, py, VOX_AGAVE, ang=(px // 8 + py // 4 + (1024 if flip else 0)) & 2047,
                **({} if layer is None else dict(layer=layer)))
            continue
        pic, k = ROM_TREE.get(pic, (pic, 1.0))
        size = int(round(size * k))
        m.sprite(px, py, pic, z=None, xrepeat=size, yrepeat=size, cstat=S_XFLIP if flip else 0, shade=4, layer=layer)
    floor_sprite(m, x1 - 160, (y1 + y2) // 2, LEAVES, 28, 28, ang=300, layer=layer)
    return rim, soil


def fit(pic, w, h=None):
    """xrepeat, yrepeat giving a flat sprite of picture pic the size w x h (Build units; h None: keep the
    picture's proportions)."""
    tw, th = tile_size(pic)
    xr = int(round(4.0 * w / tw))
    yr = xr if h is None else int(round(4.0 * h / th))
    return max(1, min(255, xr)), max(1, min(255, yr))


def _cross(p, q, r, t):
    """True if segments pq and rt properly cross."""
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return o(p, q, r) * o(p, q, t) < 0 and o(r, t, p) * o(r, t, q) < 0


def host(m, cx, cy, ang, L, Wd, layer, pad=48, left=0, right=0):
    """The sector a vehicle L x Wd at (cx, cy), nose toward ang, stands in: the smallest sector of the layer that
    holds its footprint (left / right more on those sides, for an open door).  Raises if none does, or if another
    sector comes within pad of it; says which sprites of the layer it covers (they would end up inside the body)."""
    P = R.frame(cx, cy, ang)

    def box(d):
        hu, va, vb = L // 2 + d, -(Wd // 2 + d + left), Wd // 2 + d + right
        return [P(-hu, va), P(hu, va), P(hu, vb), P(-hu, vb)]
    foot, near = box(0), box(pad)
    held = [s for s in m.sectors if s.layer == layer and all(s.contains(p) for p in foot)]
    if not held:
        raise ValueError('vehicle at (%d, %d): no sector of layer %d holds it' % (cx, cy, layer))
    cont = min(held, key=lambda s: s.area)
    edges = list(zip(near, near[1:] + near[:1]))
    for s in m.sectors:
        if s.layer != layer or s in held:
            continue
        for loop in [s.outer] + s.holes:
            if any(G.point_in_polygon(p, near) for p in loop) or any(G.point_in_polygon(p, loop) == 1 for p in near) or                     any(_cross(a, b, c, d) for (c, d) in zip(loop, loop[1:] + loop[:1]) for (a, b) in edges):
                raise ValueError('vehicle at (%d, %d) comes within %d of sector %s' % (cx, cy, pad, s.name))
    for c in held:                          # the container's own walls must stay clear too
        if c is cont:
            for loop in [c.outer] + c.holes:
                if any(_cross(a, b, p, q) for (p, q) in zip(loop, loop[1:] + loop[:1]) for (a, b) in edges):
                    print('  note: vehicle at (%d, %d) is within %d of the edge of %s' % (cx, cy, pad, c.name))
    for sp in m.sprites:
        if sp.layer in (None, layer) and G.point_in_polygon((sp.x, sp.y), foot) != 0:
            print('  note: vehicle at (%d, %d) covers sprite %d at (%d, %d)' % (cx, cy, sp.picnum, sp.x, sp.y))
    return cont


def vehicle(m, cx, cy, ang, layer, L=1984, Wd=864, truck=False, **kw):
    """A sector car (recipes.car3d) or the food truck (recipes.food_truck) in the sector it stands in."""
    d = kw.get('door')
    cont = host(m, cx, cy, ang, L, Wd, layer, left=480 if d == 'fl' else 0, right=480 if d == 'fr' else 0)
    kw.setdefault('wheel', WHEEL)
    liv = kw.get('liv')
    if not truck and liv is not None and liv.get('repeat') is None and liv['side_r'] != LIV_BURNED:
        kw.setdefault('glass', liv['side_r'] + 7)          # (round 5, EXT-151) glass framed in the body's paint
        kw.setdefault('side_glass', liv['side_r'] + 8)
    if truck:
        return R.food_truck(m, cont, cx, cy, ang, L=L, Wd=Wd, **kw)
    return R.car3d(m, cont, cx, cy, ang, L=L, Wd=Wd, **kw)


def ambient(m, x, y, snd, radius, layer=0):
    """An ambient sound (MUSICANDSFX): sound snd plays while a player is within radius (it needs a sector lotag
    under 9).  Keep them few and short-ranged: four split views share one mix."""
    return m.sprite(x, y, T.MUSICANDSFX, z=None, lotag=snd, hitag=radius, xrepeat=64, yrepeat=64, layer=layer)


def camera(m, x, y, ceil_z, ang, group, sweep=200, tilt=-40, layer=0):
    """A security camera hanging from the ceiling (its top at ceil_z), seen through a VIEWSCREEN of hitag group.
    sweep: how far it pans (0: fixed); tilt: the view's horizon (100 + tilt; negative looks down)."""
    return m.sprite(x, y, CAMERA1, z=ceil_z + 2816, ang=ang, lotag=group, hitag=sweep, shade=tilt, xrepeat=32,
                    yrepeat=32, layer=layer)


def light_switch_se(m, sector, x, y, channel, on_shade=0, layer=0):
    """SE 12 (light switch): a switch on `channel` brings the sector's lights up to on_shade (its own shade is
    the lights-off look) and back down."""
    return m.sprite(x, y, T.SECTOREFFECTOR, z=None, lotag=12, hitag=channel, shade=on_shade, xrepeat=64,
                    yrepeat=64, sectnum=sector.index, layer=layer)


def machine(m, rect_pts, front_w, floor_z, ceil_z, pic, ceil_pic=None, shade=2, layer=0, name='machine'):
    """A breakable vending machine: a solid block (floor 11264 up, past the autostep) against a wall whose faces
    show the ROM's COLAMACHINE / VENDMACHINE wall (a shot turns it into the broken picture).  The faces players
    see are the room's walls round the block (`facing=`), pegged to the block's top."""
    st = W(pic, units=(front_w, 704), cstat_remove=W_ALIGNBOTTOM, shade=shade)
    return m.sector(rect_pts, Surface(floor_z - 11264, picnum=CEIL_CONC, shade=shade), Surface(ceil_z, picnum=ceil_pic),
                    wall=st, facing=st, layer=layer, name=name)


def container_at(m, pts, layer=0):
    """The smallest sector of the layer whose area holds every point of pts."""
    held = [s for s in m.sectors if s.layer == layer and all(s.contains(p) for p in pts)]
    if not held:
        raise ValueError('no sector of layer %d holds %r' % (layer, pts[0]))
    return min(held, key=lambda s: s.area)


def solid_hole(m, pts, style, layer=0, then=None):
    """(round 5b, MEA-238) A solid prop cut out of the floor as a hole loop: the renderer's scan never enters a
    hole, so it adds no portals (a raised block adds its walls and the ones it cuts).  Its faces run from the
    floor to the ceiling (or the sky) of the sector holding it, all styled `style`.  Resolved at the end of
    build() (resolve_holes), when every sector is made, so it lands in the smallest sector holding it (a light
    pool made after the call included); then(sector) runs after."""
    if not hasattr(m, 'deferred_holes'):
        m.deferred_holes = []
    m.deferred_holes.append((pts, style, layer, then))


def pole_block(m, pts, top, style, layer=0, then=None, name='pole'):
    """(round 6) A solid post `top` z units high, a raised block with faces styled `style`, made at the end of
    build() like solid_hole (in the smallest sector of its layer holding it; then(sector) runs after).  Under the
    round 6 sky (114688 over the street) a solid hole, whose faces run up to the sky, made the street lamps seven
    storeys tall with their heads floating at the sky."""
    if not hasattr(m, 'deferred_poles'):
        m.deferred_poles = []
    m.deferred_poles.append((pts, top, style, layer, then, name))


def resolve_holes(m):
    for (pts, top, style, layer, then, name) in getattr(m, 'deferred_poles', []):
        cont = container_at(m, pts, layer)
        hp = [(int(px), int(py)) for (px, py) in pts]
        R.blk(m, cont, hp, top, style.attrs['picnum'], shade=style.attrs.get('shade'), name=name)
        faces(cont, hp, style)
        if then is not None:
            then(cont)
    m.deferred_poles = []
    for (pts, style, layer, then) in getattr(m, 'deferred_holes', []):
        cont = container_at(m, pts, layer)
        hp = [(int(px), int(py)) for (px, py) in pts]
        if G.signed_area(hp) > 0:
            hp.reverse()
        cont.holes.append(hp)
        cont.area = G.signed_area(cont.outer) + sum(G.signed_area(h) for h in cont.holes)
        for i in range(len(hp)):
            cont.set_wall(hp[i], hp[(i + 1) % len(hp)], style)
        if then is not None:
            then(cont)
    m.deferred_holes = []


LAMP_TOP = 45056          # a lamp mast's height (round 5b: the outdoor sky's; round 6: a block, the sky is higher)


def lamp(m, x, y, layer=0, ang=512, cross=False, lens=None):
    """Street lamp (round 5b, MEA-238; a blocking face sprite before): a steel pole 48 x 48, LAMP_TOP high (round
    6: a raised block; in 5b a solid hole up to the sky, which stood 45056 over the ground), the ROM's twin
    floodlight on its top, a two-sided wall sprite facing ang (cross: a second one across it); lens: a lit lens
    tile under the head."""
    def head(cont):
        hx, hy = fit(LAMP_HEAD, 448)
        zb = cont.floor.z - LAMP_TOP + 24 * hy * 4 + 384
        def off(a, d=40):                    # (just off the pole's face: a sprite must stand in a sector)
            r = (a & 2047) * math.pi / 1024.0
            return int(round(x + d * math.cos(r))), int(round(y + d * math.sin(r)))
        for a in ((ang, ang + 512) if cross else (ang,)):
            m.sprite(*off(a), LAMP_HEAD, z=zb, ang=a & 2047, cstat=S_WALL, xrepeat=hx, yrepeat=hy, shade=4,
                     layer=layer)
        if lens is not None:
            lx, ly = fit(lens, 176)
            m.sprite(*off(ang, 64), lens, z=zb + 160, xrepeat=lx, yrepeat=ly, cstat=S_NOSHADE, shade=-1, layer=layer)
    pole_block(m, rect(x - 24, y - 24, x + 24, y + 24), LAMP_TOP, W(POLE_STEEL, units=(64, 512), shade=4, restart=True),
               layer, then=head, name='lamp_pole')


def newsbox(m, x, y, ang, layer=0):
    """A newspaper box (round 5b, MEA-238; a blocking face sprite before): a block 192 wide, 160 deep, 6400 high
    (it blocks), its front toward ang the box's picture, plain steel round it."""
    P = R.frame(x, y, ang)
    pts = [P(-80, -96), P(80, -96), P(80, 96), P(-80, 96)]
    cont = container_at(m, pts, layer)
    R.blk(m, cont, pts, 6400, POLE_STEEL, name='newsbox')
    na = dict(restart=True, cstat_remove=W_ALIGNBOTTOM)
    faces(cont, pts, W(POLE_STEEL, units=(192, 400), shade=4, **na))
    cont.set_wall(P(80, -96), P(80, 96), W(NEWSBOX_FRONT, units=(192, 400), **na))


def tree(m, x, y, pic, size, layer=0, flip=False, **kw):
    pic, k = ROM_TREE.get(pic, (pic, 1.0))
    size = int(round(size * k))
    return m.sprite(x, y, pic, z=None, xrepeat=size, yrepeat=size, cstat=S_BLOCK | (S_XFLIP if flip else 0),
                    clipdist=20, layer=layer, **kw)


def street_tree(m, cont, x, y, crown=28, trunk=6144, pit=False, flip=False, stump=False):
    """A tree (round 2b, EXT-3): an 8-sided trunk of bark (blocking) standing in cont, the ROM round crown on top
    with its ragged bottom round the trunk, at about the palms' texel density (its art is drawn at twice their
    pixel size); pit: in a square pit of soil under a cast-iron grate of the ROM, for trees in a sidewalk;
    stump: cut low, no crown."""
    base, layer = cont, cont.layer
    if pit:
        curb_w = W(CURB, units=(512, 32), restart=True)
        base = m.sector(rect(x - 224, y - 224, x + 224, y + 224), Surface(cont.floor.z + 512, picnum=PLANTER_SOIL),
                        cont.ceil.copy(), wall=curb_w, name='tree_pit', layer=layer)
        m.style_between(cont, base, curb_w)
        gx, _ = fit(GRATE, 448)
        m.sprite(x, y, GRATE, z=cont.floor.z - 64, cstat=S_FLOOR, xrepeat=gx, yrepeat=gx, layer=layer)
    h = 2048 if stump else trunk
    pts = R.octagon(x, y, 40 if stump else 48)
    tr = R.blk(m, base, pts, h + (base.floor.z - cont.floor.z), BARK, name='tree_trunk')
    faces(base, pts, W(BARK, units=(128, 256)))
    if not stump:
        tw, th = tile_size(T.TREE2)
        sink = int(th * crown / 4.0 * 16 * 0.22)          # the bottom fifth of the crown hangs round the trunk
        m.sprite(x, y, T.TREE2, z=cont.floor.z - h + sink, xrepeat=crown, yrepeat=crown,
                 cstat=S_XFLIP if flip else 0, layer=layer)
    return tr


def vox(m, x, y, tile, ang=0, z=None, block=True, layer=0, **kw):
    """A small prop standing at (x, y) facing ang (z None: on the floor).  Round 6 (the play-test: the voxel props
    read as piles of little cubes): unless VOXEL_PROPS, the round ones are face sprites (PROP_SPRITE), the bench two
    blocks, the table a round top on a post, the chairs face sprites or (CHAIR_BLOCKS) blocks; the carts, the
    registers and the candy bins stay voxel models.  A voxel blocks at its picture's size."""
    if not VOXEL_PROPS:
        if tile == VOX_CHAIR and CHAIR_BLOCKS and z is None:
            return _defer_block(m, x, y, ang, layer, 'chair', kw)
        if tile in PROP_SPRITE:
            pic, r = PROP_SPRITE[tile]
            kw.setdefault('clipdist', 16)
            return m.sprite(x, y, pic, z=z, ang=int(ang) & 2047, xrepeat=r, yrepeat=r, cstat=S_BLOCK if block else 0,
                            layer=layer, **kw)
        if tile in (VOX_BENCH, VOX_TABLE) and z is None:
            return _defer_block(m, x, y, ang, layer, 'bench' if tile == VOX_BENCH else 'table', kw)
    r = VOX_REP.get(tile, 40)
    kw.setdefault('clipdist', 16)
    return m.sprite(x, y, tile, z=z, ang=int(ang) & 2047, xrepeat=r, yrepeat=r, cstat=S_BLOCK if block else 0,
                    layer=layer, **kw)


def _oriented(cx, cy, ang, d0, d1, half):
    """The rect from d0 to d1 along the facing ang and -half..half across it, round (cx, cy)."""
    a = (ang & 2047) * math.pi / 1024
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    return [(int(round(cx + ux * d + vx * h)), int(round(cy + uy * d + vy * h)))
            for (d, h) in ((d0, -half), (d1, -half), (d1, half), (d0, half))]


def _defer_block(m, x, y, ang, layer, kind, kw):
    """Block props are made at the end of build() (prop_blocks), in the smallest sector holding them then."""
    if not hasattr(m, 'prop_blocks'):
        m.prop_blocks = []
    m.prop_blocks.append((x, y, int(ang) & 2047, layer, kind, kw.get('shade')))


def make_prop_blocks(m):
    """(round 6) The bench (a slatted seat 2816 up, a backrest 5632 up behind it, 1024 long), the table (a post to
    4480, its round top a floor sprite seen from either side) and the block chair (a seat 2880 up, a back 5632 up),
    each in the smallest sector of its layer holding it."""
    seat_w = W(BENCH_SEAT_FACE, units=(1024, 176), cstat_remove=W_ALIGNBOTTOM, shade=4)
    back_w = W(BENCH_BACK_FACE, units=(1024, 352), cstat_remove=W_ALIGNBOTTOM, shade=4)
    plas_w = W(CHAIR_PLASTIC, units=(256, 256), cstat_remove=W_ALIGNBOTTOM, shade=4)
    post_w = W(TRIM, units=(128, 512), shade=6)
    def parts(kind, x, y, ang, g=0):
        """The block parts at (x, y); g: grown by g all round (the clearance test)."""
        if kind == 'bench':
            return [(_oriented(x, y, ang, -128 - g, 192 + g, 512 + g), 2816, BENCH_SLATS, seat_w, 'bench_seat'),
                    (_oriented(x, y, ang, -192 - g, -128 + g, 512 + g), 5632, BENCH_SLATS, back_w, 'bench_back')]
        if kind == 'chair':
            return [(_oriented(x, y, ang, -112 - g, 128 + g, 128 + g), 2880, CHAIR_PLASTIC, plas_w, 'chair_seat'),
                    (_oriented(x, y, ang, -160 - g, -112 + g, 128 + g), 5632, CHAIR_PLASTIC, plas_w, 'chair_back')]
        return [(rect(x - 48 - g, y - 48 - g, x + 48 + g, y + 48 + g), 4480, TRIM, post_w, 'table_post')]

    lines = [t for (t, d) in STREET_CUTS] + list(STREET_TAKEUP)

    def clear(kind, x, y, ang, layer):
        """The sector holding the parts grown by 32, if nothing else of the layer comes that near (no other
        sector's corner in them, none of their corners in another sector, no edges crossing) and no line of the
        street's widening runs through them; else None."""
        grown = [o for (o, _, _, _, _) in parts(kind, x, y, ang, 32)]
        pts = [p for o in grown for p in o]
        ys = [p[1] for p in pts]
        if any(min(ys) < t <= max(ys) for t in lines):
            return None
        try:
            cont = container_at(m, pts, layer)
        except ValueError:
            return None
        bx0, by0 = min(p[0] for p in pts), min(ys)
        bx1, by1 = max(p[0] for p in pts), max(ys)
        loops = [h for h in cont.holes]
        for s in m.sectors:
            if s is cont or s.layer != layer:
                continue
            sx0, sy0, sx1, sy1 = s.bbox
            if sx1 < bx0 or sx0 > bx1 or sy1 < by0 or sy0 > by1:
                continue
            if all(G.point_in_polygon(p, s.outer) == 1 for p in cont.outer):
                continue                                # (one holding the container: it is a hole of it)
            loops.append(s.outer)
        for lp in loops:
            for o in grown:
                if any(G.point_in_polygon(v, o) != 0 for v in lp) or any(G.point_in_polygon(v, lp) != 0 for v in o):
                    return None
                for i in range(len(lp)):
                    for j in range(len(o)):
                        if G.segments_cross(lp[i], lp[(i + 1) % len(lp)], o[j], o[(j + 1) % len(o)]):
                            return None
        return cont

    for (x0, y0, ang, layer, kind, shade) in getattr(m, 'prop_blocks', []):
        a = ang * math.pi / 1024
        ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        cont = None
        for d in (0, 32, 64, 96, 128, 192, 256, 384):           # forward (away from what its back is to), aside
            for sd in (0, 128, -128, 256, -256, 512, -512):
                x, y = int(round(x0 + ux * d + vx * sd)), int(round(y0 + uy * d + vy * sd))
                cont = clear(kind, x, y, ang, layer)
                if cont is not None:
                    break
            if cont is not None:
                break
        if cont is None:
            m.notes.append('prop block %s at (%d, %d): no clear spot near it, a voxel model instead' % (kind, x0, y0))
            tile = {'bench': VOX_BENCH, 'table': VOX_TABLE, 'chair': VOX_CHAIR}[kind]
            m.sprite(x0, y0, tile, z=None, ang=ang, xrepeat=VOX_REP.get(tile, 40), yrepeat=VOX_REP.get(tile, 40),
                     cstat=S_BLOCK, clipdist=16, layer=layer)
            continue
        if (x, y) != (x0, y0):
            m.infos.append('prop block %s at (%d, %d) moved to (%d, %d), clear of what is round it' % (kind, x0, y0,
                                                                                                    x, y))
        for (o, top, pic, face, name) in parts(kind, x, y, ang):
            R.blk(m, cont, o, top, pic, shade=shade, wall=face, facing=face, name=name)
        if kind == 'table':
            m.sprite(x, y, TABLE_TOP_ROUND, z=cont.floor.z - 4480, ang=ang, xrepeat=40, yrepeat=40, cstat=S_FLOOR,
                     layer=layer)
    m.prop_blocks = []


def bench(m, x, y, ang, layer=0, **kw):
    """Bench: its seat facing ang (round 6: two blocks; the voxel bench behind VOXEL_PROPS)."""
    return vox(m, x, y, VOX_BENCH, ang=ang, layer=layer, **kw)


def flat_pair(m, x1, y1, x2, y2, z, top, under, cell=1024, top_shade=0, under_shade=8, lit=(), layer=0,
              noshade=False):
    """A thin horizontal slab of floor sprites (canopies, shelters): blocking tops seen from above at z - 256,
    undersides seen from below at z.  lit: cells (x, y of their middles) whose underside is a ceiling light.
    noshade: the undersides keep under_shade (outdoors a sprite otherwise takes its sector's shade)."""
    for (a, b) in _cuts(x1, x2, cell):
        for (c, d) in _cuts(y1, y2, cell):
            cx, cy, xr, yr = (a + b) // 2, (c + d) // 2, (b - a) // 16, (d - c) // 16
            m.sprite(cx, cy, top, z=z - 256, ang=512, xrepeat=xr, yrepeat=yr, clipdist=0,
                     cstat=S_FLOOR | S_BLOCK | S_HITSCAN | S_ONESIDED, shade=top_shade, layer=layer)
            on = (cx, cy) in lit
            uxr, uyr = fit(CEIL_LIGHT if on else under, b - a, d - c)    # (report 13: the ROM panel is 32 a side)
            m.sprite(cx, cy, CEIL_LIGHT if on else under, z=z, ang=512, xrepeat=uxr, yrepeat=uyr, clipdist=0,
                     cstat=S_FLOOR | S_ONESIDED | S_YFLIP | S_HITSCAN | (S_NOSHADE if noshade and not on else 0),
                     shade=-8 if on else under_shade, layer=layer)


def _cuts(a, b, size):
    n = max(1, int(round((b - a) / float(size))))
    return [(a + (b - a) * i // n, a + (b - a) * (i + 1) // n) for i in range(n)]


ROM_RISER = 756           # (round 6b) the ROM's stair riser, a nosing strip 128 x 32 (24 of its risers; by number)


def flight(m, p0, p1, width, z0, z1, steps, ceil, wall, riser=None, floor_tex=None, ceil_tex=None, **kw):
    """Round 6b (play-test reports 3 and 7: the stairs "a pattern repeated again and again", and "Duke doesn't
    make stairs in the ceiling, its ceilings are more horizontal, even if the headroom varies").  A straight
    flight (the kit's stairs()) under flat ceilings, its side walls one surface.  ceil: one z for the whole flight,
    or a function of the step's index (a few flat levels, where something stands over part of the flight).
    The side walls: the kit pans a texture along each sector's own loop, so every step began the picture again (a
    stripe 150-300 wide, the same on each step, and with the stepped ceilings a staircase of them up the wall);
    here each side wall's xpanning carries on from the step before (its xrepeat the kit's own), and pegged to one
    flat ceiling the picture lines up vertically too.  How the ROM builds its stairs (its 34 boards, numbers only:
    31 flights of 5 steps or more on 13 boards): 8 under one flat ceiling, 2 under a few flat levels, 4 under a
    sloped one, 17 stepped; the side walls' texture runs on across 67 % of the joins between steps; steps 2048
    high and treads 256 deep (medians); risers mostly 802 or the riser strip 756, treads mostly 755."""
    secs = stairs(m, p0, p1, width, z0, z1, steps, ceil=ceil(0) if callable(ceil) else ceil, floor_tex=floor_tex,
                  riser=riser, ceil_tex=ceil_tex, wall=wall, **kw)
    if callable(ceil):
        for i, s in enumerate(secs):
            s.ceil = Surface(ceil(i), picnum=s.ceil.picnum, shade=s.ceil.shade)
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    units = wall.get('units')
    across = units[0] if isinstance(units, (tuple, list)) else units
    tw = tile_size(wall.get('picnum'))[0]
    fwd, back = [], []
    for s in secs:
        o = s.outer
        for (a, b) in zip(o, o[1:] + o[:1]):
            el = math.hypot(b[0] - a[0], b[1] - a[1])
            d = ((b[0] - a[0]) * ux + (b[1] - a[1]) * uy) / el
            if d > 0.99:
                fwd.append((s, a, b, el))
            elif d < -0.99:
                back.append((s, a, b, el))
    assert len(fwd) == len(back) == len(secs), 'flight %s: side walls' % kw.get('name')
    for run in (fwd, back[::-1]):           # each side from the end its walls start at
        xp = 0
        for (s, a, b, el) in run:
            xr = max(1, min(255, int(round(el * tw / (8.0 * across)))))
            s.set_wall(a, b, wall, xpanning=xp & 255, xrepeat=xr)
            xp += xr * 8
    return secs


def outside(m, hall):
    """The mall's south face and what lies before it: entrance canopy and plaza with a fountain, a garden,
    the parking lot, a bus stop, the street; the trench of the garage exit ramp east of the lot.  Layer 0,
    open sky.  Returns the plaza (the entrance doors' neighbour)."""
    def ext(outline, z, pic, shade=0, **kw):
        s = m.sector(outline, Surface(z, picnum=pic, shade=shade), Surface(SKYZ, picnum=T.SKY), **kw)
        open_sky(s)
        return s

    def spr(x, y, pic, **kw):
        kw.setdefault('layer', 0)
        kw.setdefault('z', None)
        return m.sprite(x, y, pic, **kw)

    curb = W(CURB, units=(1024, 512), cstat=W_ALIGNBOTTOM)
    facade = W(MALL_EXT, units=(1024, 1024), cstat=W_ALIGNBOTTOM)
    shopfronts = W(EXT_GLASS, units=(1024, 1024), cstat=W_ALIGNBOTTOM)
    conc = W(CONC_WALL, units=1024, shade=4)
    garden_wall = W(C_CONC, units=(1024, 384), cstat=W_ALIGNBOTTOM, shade=8)     # (EXT-8: was a moss hedge)

    # ------------------------------------------------------------------ plaza + the walk along the annex
    PX = TRENCH_X - 128
    plaza = ext([(HALL_W, FAC_Y), (ANNEX_X, FAC_Y), (ANNEX_X, ANNEX_Y), (PX, ANNEX_Y), (PX, LOT_N), (HALL_W, LOT_N)],
                0, PAVING, wall=conc, walls={0: facade, 1: facade, 2: facade, 5: curb}, name='plaza')
    ext(rect(-3072, FAC_Y, 2048, 10304), 0, PAVING, shade=10, wall=facade, name='canopy_shade')
    # entrance canopy on four columns, its fascia, the big sign above it.  (Round 3, EXT-6: four columns, not
    # two; round 6b, the play-test: the two inner ones stood in front of the doorways, x -1536..-640 and
    # -512..384: now they frame the door bay, out of the walk from the lot)
    for x in (-3072, -2048, 896, 1920):
        col = m.sector(rect(x, 10112, x + 128, 10240), Surface(CAN_Z, picnum=CEIL_CONC), Surface(SKYZ, picnum=T.SKY),
                       wall=W(PILLAR, units=(768, 1536), cstat=W_ALIGNBOTTOM), name='canopy_column')
        open_sky(col)
    flat_pair(m, -3072, FAC_Y, 2048, 10304, CAN_Z, AWNING_TOP, CEIL, under_shade=14, noshade=True)  # (r4, EXT-149)
    for x in range(-2560, 2048, 1024):
        m.sprite(x, 10304 + 8, AWNING_BAND, z=CAN_Z + 1024, ang=512, xrepeat=64, yrepeat=24, cstat=S_WALL, layer=0)
    for (x, ang) in ((-3072 - 8, 1024), (2048 + 8, 0)):
        m.sprite(x, 9792, AWNING_BAND, z=CAN_Z + 1024, ang=ang, xrepeat=64, yrepeat=24, cstat=S_WALL, layer=0)
    for x in (-3264, 2048):                            # the fins: concrete (round 6: closed, up to the sky, either
        fin = m.sector(rect(x, FAC_Y, x + 192, FAC_Y + 128), Surface(SKYZ, picnum=CEIL_CONC),   # side of the tower)
                       Surface(SKYZ, picnum=T.SKY, stat=PARALLAX), name='canopy_fin')
        m.style_between(plaza, fin, W(C_CONC, units=(1024, 512), shade=8, cstat_remove=W_ALIGNBOTTOM))
    xr, yr = fit(SIGN_STARLIGHT, 4096)
    wsprite(m, -512, FAC_Y + 96, 512, SIGN_STARLIGHT, z=-20992, xr=xr, yr=yr, shade=4, layer=0)   # unlit; clear of the headers
    xr, yr = fit(SIGN_LAMP, 384)                       # gooseneck lamps over it, their shades at its top edge
    for dx in (-1536, -512, 512, 1536):
        wsprite(m, -512 + dx, FAC_Y + 192, 512, SIGN_LAMP, z=-35584, xr=xr, yr=yr, shade=10, layer=0)
    # closed for good: the west glass boarded up with a CONDEMNED notice, planks across the east glass, vines down
    # the facade (ROM tiles by number: 821 boarded window, 4428 planks, 949 THIS BUILDING CONDEMNED, 3874-3877
    # hanging vines; static, none is an actor).  (Round 6b, play-test report 2: no police tape: it said "no way
    # through" across bays you walk through, which only confused; the map has no tape where it truly blocks)
    xr, yr = fit(821, 448, 896)
    for x in (-2336, -1888):                           # (round 6: two-sided, seen through the glass from the hall)
        wsprite(m, x, FAC_Y + 4, 512, 821, z=-64, xr=xr, yr=yr, cstat=S_WALL, layer=0)
    xr, yr = fit(4428, 896, 896)
    wsprite(m, 960, FAC_Y + 4, 512, 4428, z=-2048, xr=xr, yr=yr, cstat=S_WALL, layer=0)
    xr, yr = fit(949, 384)
    wsprite(m, -2112, FAC_Y + 7, 512, 949, z=-6144, xr=xr, yr=yr, layer=0)
    xr, yr = fit(3874, 160, 1280)
    for i, x in enumerate((-3504, -3344, 2320, 2480, -3424, 2400)):     # (between the fins and the plaza's ends)
        h = 1280 if i < 4 else 768
        wsprite(m, x, FAC_Y + 4, 512, 3874 + i % 4, z=-43008 + h * 16, xr=xr, yr=int(yr * h / 1280),
                cstat=S_WALL | S_NOSHADE, shade=18, layer=0)          # (their own shade: at the sector's they glowed)
    # the fountain, dry: stone rim (walk on it), an empty basin with leaves and rubble, the pedestal.  (Round 6b,
    # the play-test: "the fountain is too close to the entrance": it stood on the doors' axis, its rim 64 from
    # the canopy; now in the plaza's west half, clear of the door bay and of the walk from the lot)
    fx, fy = -2560, 11328
    ext(regular_polygon(fx, fy, 896, 12, math.pi / 12), -2560, CEIL_CONC,
        wall=W(FOUNTAIN_STONE, units=(512, 160), cstat=W_ALIGNBOTTOM), name='fountain_rim')
    ext(regular_polygon(fx, fy, 768, 12, math.pi / 12), 1024, CEIL_CONC, shade=12,
        wall=W(FOUNTAIN_STONE, units=(512, 224), cstat=W_ALIGNBOTTOM), name='fountain_pool')
    ext(regular_polygon(fx, fy, 192, 8), -3584, CEIL_CONC, wall=W(FOUNTAIN_STONE, units=(384, 288)),
        name='fountain_base')
    for (dx, dy, pic, a) in ((-420, -200, LEAVES, 300), (380, 260, 3819, 900), (150, -470, 3818, 1500),
                             (-300, 420, LITTER_CANS, 200), (470, -150, PUDDLE, 0)):
        floor_sprite(m, fx + dx, fy + dy, pic, 30, 30, ang=a, layer=0)
    bench(m, 1248, 11264, 1024)             # its back to the east planter, facing the open plaza (round 6b: the
                                            # west bench and planter gave way to the fountain)
    ambient(m, fx + 384, fy, SND_BUBBLES, 3000)
    camera(m, 1792, 10176, CAN_Z, 940, CAM_GROUP, sweep=160, tilt=-12)          # under the canopy, on the fountain
    # a planter with a palm east of the doors (round 6b: the west one gave way to the fountain), tree pits along
    # the annex
    sky_ceil = lambda a, b: Surface(SKYZ)
    for (x1, x2) in ((1408, 2432),):
        planter(m, x1, 10624, x2, 11648, sky_ceil, [((x1 + x2) // 2, 11136, PALM, 40, x1 > 0)], floor_tex=PAVING,
                container=plaza, layer=0)
    for x in (4096, 7168, 10240):
        planter(m, x - 384, 11520, x + 384, 12032, sky_ceil, [(x, 11776, TREE_ROUND, 40, x == 7168)], floor_tex=PAVING,
                container=plaza, layer=0)
    for (x, y) in ((-3328, 12032), (2304, 12032), (5632, 12032), (8704, 12032), (11776, 12032)):
        lamp(m, x, y)
    vox(m, -3328, 10432, VOX_LITTER_BIN, ang=1600)         # (round 6b: off the fountain's new rim)
    vox(m, 1856, 10560, VOX_LITTER_BIN, ang=1472)
    newsbox(m, 3200, 11904, 512)                            # (round 5b, MEA-238: a block, its front to the lot)
    # STARLIGHT 6 now showing: poster cases on the annex face, the cinema's sign above them
    for i, x in enumerate((3712, 5248, 6784, 8320, 9856)):
        wsprite(m, x, ANNEX_Y + 8, 512, POSTERS[i], z=-3072, xr=28, yr=28, shade=-4, layer=0)
    wsprite(m, 6784, ANNEX_Y + 72, 512, SIGN_STARLIGHT6, z=-17408, xr=24, yr=24, shade=-10, layer=0)  # (on the pilasters;
    wsprite(m, 12160, ANNEX_Y + 8, 512, SIGN_PARKING, z=-6144, xr=40, yr=40, layer=0)
    # (round 3, EXT-14) concrete pilasters along the annex between the poster cases, a downpipe on two of them
    pil = W(C_CONC, units=(1024, 512), shade=8, cstat_remove=W_ALIGNBOTTOM)   # (4151: 4x taller than stored)
    for x in (4416, 5952, 7488, 9024, 10560, 11520):
        m.sector(rect(x, ANNEX_Y, x + 128, ANNEX_Y + 64), Surface(SKY_OLD - 1024, picnum=CEIL_CONC),
                 Surface(SKYZ, picnum=T.SKY, stat=PARALLAX), facing=pil, name='annex_pilaster')
    for x in (5952 + 128, 9024 + 128):
        m.sector(rect(x, ANNEX_Y, x + 32, ANNEX_Y + 32), Surface(SKY_OLD - 512, picnum=CEIL_CONC),
                 Surface(SKYZ, picnum=T.SKY, stat=PARALLAX), facing=W(TRIM, units=(64, 1024), shade=10),
                 name='downpipe')
    for (x, y, a) in ((-1100, 11700, 300), (900, 11900, 1300), (2900, 11500, 800), (6400, 11700, 100)):
        floor_sprite(m, x, y, LEAVES, 30, 30, ang=a, layer=0)
    floor_sprite(m, -800, 9700, LITTER_PAPER, 30, 30, ang=700, layer=0)
    bed_w = W(CURB, units=(1024, 48), cstat=W_ALIGNBOTTOM)
    def shrub(x, y, flip=False):        # (round 3, TEX-124: the atrium's dry agave, not the clip-art shrub)
        vox(m, x, y, VOX_AGAVE, ang=(x // 8 + y // 4 + (1024 if flip else 0)) & 2047)

    for (x1, x2) in ((-3520, -3136), (2112, 2496)):
        bed = ext(rect(x1, 9472, x2, 10176), -256, FLOWER_BED, wall=bed_w, name='flower_bed')
        m.style_between(plaza, bed, bed_w)
        shrub((x1 + x2) // 2, 9664)
        shrub((x1 + x2) // 2, 10000, True)

    # ------------------------------------------------------------------ garden west of the plaza
    garden = ext(rect(EXT_W, FAC_Y, HALL_W, LOT_N), -256, GRASS, wall=curb, walls={0: facade}, name='garden')
    gx, gy = fit(GLASS_DUSK, 448, 896)                 # (round 3, EXT-16) its ground floor: glass and boards
    for k, x in enumerate(range(-7936, -3583, 512)):
        pic = (PLYWOOD, GLASS_DUSK, GLASS_CRACKED, PLYWOOD_TAGGED, GLASS_DUSK)[k % 5]
        wsprite(m, x, FAC_Y + 4, 512, pic, z=-256, xr=gx, yr=gy, shade=6, layer=0)
    for r in (rect(-7040, 9536, -6272, 10304), rect(-5504, 9472, -4736, 10240)):      # under the palms (EXT-15)
        ext(r, -256, GRASS, shade=16, wall=curb, name='shadow')
    for (x, y, pic, s, flip) in ((-6656, 9920, PALM, 40, False), (-5120, 9856, PALM, 36, True),
                                 (-4992, 10368, T.TREE1, 44, False)):      # (the last moved off the pylon's back)
        tree(m, x, y, pic, s, flip=flip)
    for (x, y, flip) in ((-5888, 10944, False), (-6848, 11712, True)):
        street_tree(m, garden, x, y, crown=28, flip=flip)
    bench(m, -5120, 11520, 512)
    vox(m, -4480, 11520, VOX_LITTER_BIN, ang=896)
    # pylon sign by the lot
    base = ext(rect(-4096, 11776, -3712, 12032), -1024, CEIL_CONC, wall=W(CONC_WALL, units=512), name='pylon_base')
    xr, yr = fit(PYLON, 640, 2560)
    wsprite(m, -3904, 11904 + 4, 512, PYLON, z=-1024, xr=xr, yr=yr, shade=-6, layer=0)
    wsprite(m, -3904, 11904 - 4, 1536, BEAM, z=-1024, xr=40, yr=160, shade=8, layer=0)
    # They Live: an OBEY billboard on two posts; behind it a gap in the hedge, an alley with the glasses
    for y in (9728, 11520):
        post = ext(rect(-7744, y, -7680, y + 64), -10240, CEIL_CONC, wall=W(BEAM, units=512), name='billboard_post')
    xr, yr = fit(BILLBOARD_OBEY, 2560, 1280)
    wsprite(m, -7680 + 8, 10624, 0, BILLBOARD_OBEY, z=-10240, xr=xr, yr=yr, layer=0)
    wsprite(m, -7744 - 8, 10624, 1024, BEAM, z=-10240, xr=160, yr=80, shade=10, layer=0)
    for r in (rect(-7552, 10048, -7104, 11200), rect(-7424, 11968, -4608, 12224)):
        bed = ext(r, -512, FLOWER_BED, wall=bed_w, name='flower_bed')
        m.style_between(garden, bed, bed_w)
    for (x, y) in ((-7328, 10240), (-7328, 11008), (-7040, 12096), (-6016, 12096), (-4992, 12096)):
        shrub(x, y, x % 2048 == 0)

    # ------------------------------------------------------------------ parking lot
    lot = ext([(EXT_W, LOT_N), (PX, LOT_N), (PX, 16128), (EXT_E, 16128), (EXT_E, LOT_S), (EXT_W, LOT_S)],
              LOT_Z, ASPHALT, wall=curb, walls={1: conc}, name='parking_lot')
    bay_secs = [ext(rect(x1, 13312, x2, 15360), LOT_Z, ASPHALT_LINE, name='parking_bays')
                for (x1, x2) in ((-7168, -2048), (1024, 11264))]
    # cars left behind (sectors, bays every 1024 centred on x = 512 mod 1024): the DN64 car kit by number and
    # original liveries, all dusty; flat tyres, a door hanging open, a pickup, a van, a burned shell, a crushed
    # wreck, one on its roof.  (ROM tile 2491 is an actor: it drives off and blows up)
    def lot_car(x, ang, **kw):
        kw.setdefault('shade', 2)
        return vehicle(m, x, 14336, ang, 0, **kw)
    lot_car(-6656, 1536, liv=R.livery(LIV_OLIVE), wheels={'rl': 'flat'}, side_drop=-192, shade=4)
    # (round 6: the blue sedan at x -4608 went, the lot thinned)
    lot_car(-3584, 512, liv=R.livery(LIV_PICKUP), kind='pickup', wheels={'fr': 'flat'}, roof=10752,
            liner=T.METAL_PLATE)                                   # (round 3: a steel bed, not the arcade slats)
    # (round 5, EXT-2) the van a step van: an upright windscreen under the roof's lip, a short hood, its own
    # roll-up back door (the box's sides still the ROM's van side, by number).  (Round 5b, VEH-219: it still read
    # as a sedan with a box on it: the body now only to a belt of 5632 under a box flush with its sides and tail, a
    # plain skirt with the arches, a low rear of bumper, plate and upright lamps, a cab door at the front of each
    # side, the windscreen in the top of a taller cab face over a short low hood)
    lot_car(1536, 1536, liv=R.livery(LIV_WHITE), kind='van', belt=5632, roof=13312, box=4096, box_rear=VAN_REAR,
            box_front=VAN_SCREEN, skirt=VAN_SKIRT, rear_low=VAN_REAR_LOW, cab_door=VAN_CAB_DOOR)
    # (round 5, EXT-5) the burned shell on its bare rims, the hood sprung, the asphalt scorched round it; the
    # crushed wreck in its own faded paint, its glass on the ground
    # (four patches round the body, each centred on the open asphalt so it draws whenever the asphalt does)
    # (a floor sprite at ang 512 spans its tile's width along x)
    # (round 5b, VEH-222: 64 to 112 over the asphalt, each patch at its own height: at 8-14 over it the scorch
    # z-fought with the asphalt in bands from spot 1)
    for i, (x, y, xr, yr, a) in enumerate(((2964, 14336, 34, 76, 512), (4204, 14400, 34, 72, 1536),
                                           (3584, 13150, 48, 28, 1536), (3600, 15520, 46, 28, 512))):
        m.sprite(x, y, SCORCH, z=LOT_Z - 64 - 16 * i, ang=a, xrepeat=xr, yrepeat=yr, cstat=S_FLOOR, shade=6, layer=0)
    # (round 5b, VEH-220: it was crushed to black at spot 1, faces at luma 12-15 and the hood's front at 2: the
    # paint redrawn as ash and rust with the soot round the openings, at the other cars' shade; its cabin empty
    # window frames, its engine bay with an engine in it)
    lot_car(3584, 512, liv=R.livery(LIV_BURNED), glass=CAR_INTERIOR_BURNED, wheel=RIM_BURNT, nose_drop=384,
            hood_pop=1024, side_glass=BURNED_FRAME, bay=ENGINE_BAY, shade=2)
    m.sprite(3584, 15318, FIRE, z=None, xrepeat=20, yrepeat=20, layer=0)   # (EXT-233: under the sprung hood)
    # (round 5b, EXT-234 / EXT-12: the spawn's foreground and the lot's middle were bare asphalt: cracks, oil, a
    # stretch of faded stall line and a puddle, floor sprites 48 or more over the asphalt (VEH-222); grass at the
    # kerb)
    for i, (x, y, pic, xr_, yr_, a) in enumerate(((-900, 16300, ASPHALT_CRACK, 40, 40, 200),
                                                   (300, 15600, ASPHALT_CRACK, 32, 32, 700),
                                                   (-200, 16000, OIL_STAIN, 40, 40, 300),
                                                   (-1300, 15900, STALL_PAINT, 24, 24, 0),
                                                   (600, 16450, PUDDLE, 48, 40, 900),
                                                   (2600, 13300, ASPHALT_CRACK, 36, 36, 1100),
                                                   (5100, 13500, OIL_STAIN, 36, 36, 1500))):
        m.sprite(x, y, pic, z=None, z_offset=-48 - 8 * i, cstat=S_FLOOR, xrepeat=xr_, yrepeat=yr_, ang=a, shade=4,
                 layer=0)
    for (x, s_) in ((-1400, 12), (-150, 10), (900, 13)):
        m.sprite(x, LOT_S - 24, 1219, z=None, xrepeat=s_, yrepeat=s_, shade=4, layer=0)
    # (round 6: the faded sedan at x 5632 and its glass went, the lot thinned)
    # (round 5b, VEH-221: on its roof as the street's wrecks are, 7936 high, the wheels up over its top edge and the
    # ends turned over; it was one 4096 block, its arches hanging black half-ovals and half an end stretched across
    # each end)
    flipped_wreck(m, host(m, 8704, 14336, 512, 1984, 864, 0), 8704, 14336, 512, LIV_RED, CAR_FLIPPED_RED, shade=4)
    # (round 6: the cream sedan at x 10752 went, the lot thinned)
    # Blues Brothers: two mall cop cruisers head-on in the aisle, a hat and shades on the asphalt
    vehicle(m, -5440, 16160, 2016, 0, liv=R.livery(LIV_MALLCOP), lightbar=LIGHTBAR, nose_drop=512, shade=2)
    vehicle(m, -3328, 16040, 1056, 0, liv=R.livery(LIV_MALLCOP), lightbar=LIGHTBAR, nose_drop=640, shade=4)
    floor_sprite(m, -4700, 16700, FEDORA, 20, 20, ang=300, layer=0)
    for (x, y, a) in ((-4400, 15560, 900), (-4380, 16700, 200)):
        floor_sprite(m, x, y, SHARDS, 30, 30, ang=a, layer=0)
    # Back to the Past: a silver gull-wing at the end of two burning tyre tracks
    vehicle(m, 6144, 16256, 1024, 0, L=1920, liv=R.livery(LIV_SILVER), belt=6912, roof=10240, shade=0)
    for i in range(3):
        m.sprite(7936 + i * 1792, 16256, FIRE_TRACKS, z=LOT_Z - 64, ang=0, xrepeat=56, yrepeat=56, cstat=S_FLOOR, layer=0)
    # (round 5b, EXT-233 / EXT-19: the one flame left burned alone on the asphalt: it burns in the burned shell's
    # sprung engine bay now (lot_car(3584, 512) below), and the tracks are cold scorch)
    # a sedan that ran into a lamp post in the north aisle: the post snapped, its top on the asphalt
    vehicle(m, 7100, 12800, 0, 0, liv=R.livery(LIV_WHITE), nose_drop=768, shade=2)
    R.blk(m, lot, rect(8124, 12626, 8172, 12674), 3584, 216, shade=4, name='lamp_stub')
    floor_sprite(m, 9070, 12700, LAMP_POST, 28, 28, ang=40, layer=0)
    for (x, y, a) in ((8060, 12420, 500), (8240, 12960, 1300)):
        floor_sprite(m, x, y, SHARDS, 30, 30, ang=a, layer=0)
    spr(4480, 15616, GENERIC_POLE, xrepeat=24, yrepeat=20, cstat=S_BLOCK, clipdist=8)
    xr, yr = fit(SIGN_LONE_PINE, 768, 384)
    m.sprite(4480, 15600, SIGN_LONE_PINE, z=-8448, ang=512, xrepeat=xr, yrepeat=yr, cstat=S_WALL | S_ONESIDED, layer=0)
    xr, yr = fit(BEAM, 768, 384)                            # its back (the lettering would read mirrored)
    m.sprite(4480, 15632, BEAM, z=-8448, ang=1536, xrepeat=xr, yrepeat=yr, cstat=S_WALL | S_ONESIDED, shade=8, layer=0)
    for x in (-6144, -2048, 2048, 6144, 10240):
        lamp(m, x, 15616)
    for (x, y, a) in ((-1000, 13000, 400), (2600, 16300, 1200), (-3000, 16200, 600), (9300, 12900, 1700)):
        floor_sprite(m, x, y, LITTER_CANS if a > 800 else LITTER_PAPER, 28, 28, ang=a, layer=0)
    floor_sprite(m, 8900, 13000, PUDDLE, 48, 40, layer=0)
    # debris, glass and weeds on the asphalt (ROM 3815-3820 rubble, 4395 a newspaper, 1032/1033 glass)
    for (x, y, pic, a) in ((-1800, 13000, 3819, 0), (300, 12900, 3818, 600), (2700, 14800, 3820, 1200),
                           (9700, 13100, 3815, 300), (7600, 15800, 4395, 1700), (-600, 14000, 4395, 400),
                           (-7600, 16400, 3817, 900), (12100, 16500, 3816, 100)):
        floor_sprite(m, x, y, pic, 32, 32, ang=a, layer=0)
    for (x, y, pic) in ((8300, 12500, 1032), (8420, 12820, 1033), (-4470, 16120, 1032), (-4300, 16260, 1033)):
        m.sprite(x, y, pic, z=LOT_Z - 64, xrepeat=20, yrepeat=20, cstat=S_FLOOR, ang=(x * 7) & 2047, layer=0)
    for (x, y, size) in ((-2048, 12380, 34), (6100, 12380, 30), (11800, 15500, 36), (-7900, 16700, 32)):
        floor_sprite(m, x, y, (1219, 803)[(x // 512) & 1], size, size, ang=(x * 5) & 2047, layer=0)   # (r4, TEX-156)
    # landscaped islands with a tree in empty bays and at the row ends
    for (x1, x2, pic, size) in ((-7936, -7232, PALM, 40), (-3008, -2112, TREE_ROUND, 44), (6208, 7104, TREE_ROUND, 40),
                                (11328, 12160, PALM, 36)):
        isl = ext(rect(x1, 13440, x2, 15232), LOT_Z - 256, GRASS, wall=bed_w, name='lot_island')
        for cont in [lot] + bay_secs:
            m.style_between(cont, isl, bed_w)
        if pic == TREE_ROUND:      # (the one in front of the pylon, seen from the start, is a stump: EXT-7)
            street_tree(m, isl, (x1 + x2) // 2, 14336, crown=28, flip=x1 > 0, stump=x1 == -3008)
        else:
            tree(m, (x1 + x2) // 2, 14336, pic, size, flip=x1 > 0)
        shrub((x1 + x2) // 2, 13696)
        shrub((x1 + x2) // 2, 14976, True)
    # the cart corral by the walk from the bus stop (round 2b, EXT-10): one chain-link section still stands
    # between its posts; the next one is down, folded, half flat on the asphalt and half propped on the carts
    # (about 20 degrees), its two posts lying beside it, weeds through it
    ramp_sprite(m, (-2330, 15880, LOT_Z), (-1890, 15880, LOT_Z - 256), 576, CHAINLINK, layer=0)
    ramp_sprite(m, (-1890, 15880, LOT_Z - 256), (-1350, 15880, LOT_Z - 3328), 576, CHAINLINK, layer=0)
    post_w = W(216, units=(64, 256))
    for (px, py) in ((-1792, 15296), (-1216, 15296)):
        pp = ext(rect(px - 24, py - 24, px + 24, py + 24), LOT_Z - 4608, 216, wall=post_w, name='fence_post')
        m.style_between(lot, pp, post_w)
    xr, yr = fit(CHAINLINK, 576, 288)
    wsprite(m, -1504, 15296, 512, CHAINLINK, z=LOT_Z - 256, xr=xr, yr=yr, cstat=S_WALL | S_TRANS, layer=0)
    for (p0, p1) in (((-2350, 16260), (-1900, 16330)), ((-2200, 15440), (-1950, 15270))):   # fallen posts
        ramp_sprite(m, (p0[0], p0[1], LOT_Z - 8), (p1[0], p1[1], LOT_Z - 40), 40, 216, layer=0)
    # (round 4, TEX-156: an agave there; round 5, EXT-174: it stood loose on the asphalt and hid the lamp's
    # foot: ROM weeds round the corral's posts and the fallen fence instead)
    for (x, y, size) in ((-1700, 16050, 26), (-2250, 16000, 24), (-2100, 15760, 28), (-1820, 15400, 20),
                         (-2380, 15560, 18)):
        floor_sprite(m, x, y, 803, size, size, ang=(x * 3) & 2047, layer=0)
    for k in range(4):
        vox(m, -1216 + (k % 2) * 8, 15488 + k * 128, VOX_CART, ang=512)      # nested in the corral
    spr(-1536, 15344, GENERIC_POLE, xrepeat=24, yrepeat=12, cstat=S_BLOCK, clipdist=8)
    xr, yr = fit(SIGN_RETURN_CARTS, 640)
    m.sprite(-1536, 15328, SIGN_RETURN_CARTS, z=-2560, ang=512, xrepeat=xr, yrepeat=yr, cstat=S_WALL | S_ONESIDED,
             shade=10, layer=0)            # (weathered: EXT-9; low, round 3, LIT-116: the pylon reads over it)
    # the attendant's booth at the top of the garage ramp; its barrier arm snapped, the end on the asphalt
    booth_w = W(BOOTH_WALL, units=(384, 768), cstat=W_ALIGNBOTTOM)
    booth = ext(rect(12416, 16320, 12800, 16704), LOT_Z - 12288, CEIL_CONC, wall=booth_w, name='parking_booth')
    m.style_between(lot, booth, booth_w)
    xr, yr = fit(BARRIER_ARM, 512)
    m.sprite(13056, 16512, BARRIER_ARM, z=LOT_Z - 3072, ang=512, xrepeat=xr, yrepeat=yr, cstat=S_WALL, layer=0)
    xr, yr = fit(BARRIER_ARM, 768)
    floor_sprite(m, 13760, 16704, BARRIER_ARM, xr, yr, ang=200, layer=0)

    # ------------------------------------------------------------------ garage exit ramp (trench)
    deck_top = W(PARK_BAY, units=(1024, 1024), shade=12, cstat_remove=W_ALIGNBOTTOM)
    ext(rect(PX, ANNEX_Y, TRENCH_X, 16128), -5376, CEIL_CONC, wall=conc, walls={0: deck_top}, name='ramp_parapet')
    m.sector(rect(TRENCH_X, ANNEX_Y + 128, EXT_E, ANNEX_Y + 256), Surface(B1, picnum=ASPHALT, shade=6),
             Surface(B1C, picnum=CEIL_CONC, shade=8), wall=W(CONC_WALL, units=1024, shade=6), name='gate_header')
    trench = ramp(m, rect(TRENCH_X, ANNEX_Y + 256, EXT_E, 16128), edge=0, z_low=B1, z_high=LOT_Z,
                  ceil=Surface(SKYZ, picnum=T.SKY), floor_tex=ASPHALT, wall=W(CONC_WALL, units=1024, shade=6),
                  walls={0: deck_top}, name='garage_ramp')
    open_sky(trench)

    # ------------------------------------------------------------------ bus stop, street, boundary
    walk = ext(rect(STREET_W, LOT_S, EXT_E, WALK_S), 0, C_SLAB, wall=curb, name='sidewalk_near')
    for x in (-1536, 448):
        ext(rect(x, 17792, x + 64, 17856), -16384, TRIM, wall=W(TRIM, units=512), name='shelter_post')
    # (round 6) the shelter is 16384 high: at 12288 a player standing on the bench seat (2816) had the eye over
    # its roof sprite, and the clip popped him on top of the roof (the level start is 176 from the seat)
    flat_pair(m, -1536, 17280, 512, 17856, -16384, AWNING_TOP, CEIL, cell=2048)
    xr, yr = fit(EXT_GLASS_PANE, 2048, 896)
    m.sprite(-512, 17856 - 8, EXT_GLASS_PANE, z=-1024, ang=1536, xrepeat=xr, yrepeat=yr, cstat=S_WALL | S_TRANS, layer=0)
    xr, yr = fit(BUS_AD, 448, 896)
    wsprite(m, 64, 17856 - 24, 1536, BUS_AD, z=-1536, xr=xr, yr=yr, shade=-6, layer=0)
    bench(m, -896, 17648, 1536)                             # (round 6: clear of the glass; seat front 176 from the start)
    xr, yr = fit(BUS_SIGN, 320, 1280)
    spr(896, 17472, BUS_SIGN, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=8)
    spr(2560, 17344, HYDRANT, xrepeat=32, yrepeat=32, cstat=S_BLOCK, clipdist=16)
    newsbox(m, -2304, 17408, 1536)                          # (round 5b, MEA-238: a block, its front to the mall)
    vox(m, 1408, 17408, VOX_LITTER_BIN, ang=128)
    # DUKE DOGS: a food truck at the kerb east of the stop, its hatch to the walk; two colas on the kerb
    item(m, 4800, 17760, T.COLA, layer=0)
    item(m, 5056, 17760, T.COLA, layer=0)
    road = m.sector(rect(STREET_W, WALK_S, EXT_E, ROAD_S), Surface(LOT_Z, picnum=ROAD, stat=SWAPXY),
                    Surface(SKYZ, picnum=T.SKY), wall=W(C_CURB_FACE, units=(256, 48), cstat=W_ALIGNBOTTOM),
                    name='road')
    open_sky(road)
    vehicle(m, 4608, 18496, 1024, 0, L=2816, Wd=1024, truck=True, shade=2, skirt_tile=LIV_RED + 6,
            top=LIV_RED + 6, rear_low=TRUCK_REAR_LOW, side_glass=LIV_RED + 8)    # (round 5: EXT-172, EXT-11)   # (red paint)
    far = ext(rect(STREET_W, ROAD_S, EXT_E, FAR_S), 0, C_SLAB, wall=curb, name='sidewalk_far')
    # (round 3, EXT-15) the mall's own lamps are dead; the city's street lamps on the far walk still work: two
    # pools of light under them.  The garden's palms throw a darker patch (below)
    for x in (-4096, 8192):                                  # (midway between the street trees)
        p = ext(rect(x - 640, ROAD_S + 32, x + 640, FAR_S - 128), 0, C_SLAB, shade=0, wall=curb, name='lamp_pool')
        m.style_between(far, p, curb)
        # (round 4, EXT-150: the lit lens under the head; round 5b, MEA-238: a pole and a head across the walk
        # and along it, so it reads from the street and from the walk)
        lamp(m, x, ROAD_S + 256, ang=0, cross=True, lens=LAMP_LENS)
    for x in (-6144, -2048, 2048, 6144, 10240):              # street trees in pits along the far sidewalk
        street_tree(m, far, x, (ROAD_S + FAR_S) // 2, crown=28, pit=True, flip=bool(x % 4096))
    # the garden wall (round 3, EXT-8: it was a hedge of luminous moss): grey concrete, its top at -6144, ivy
    # hanging over it here and there; a gap in it behind the billboard leads to an alley (secret) with the
    # glasses.  Beyond it, the backs of the next street's buildings; the billboards went into the city (city())
    strips = [ext(r, -6144, CEIL_CONC, wall=garden_wall, name='garden_wall')
              for r in (rect(EXT_W - 512, FAC_Y, EXT_W, 10368), rect(EXT_W - 512, 10880, EXT_W, LOT_S))]
    gap = ext(rect(EXT_W - 512, 10368, EXT_W, 10880), -256, GRASS, wall=garden_wall, name='hedge_gap')
    for z in (garden, lot, walk, gap):
        for h in strips:
            m.style_between(z, h, garden_wall)
    xr, yr = fit(3874, 88, 352)
    for (y, k) in ((9600, 0), (11700, 1), (13500, 2), (15300, 3), (16500, 1)):
        wsprite(m, EXT_W + 4, y, 0, 3874 + k, z=-6144 + 352 * 16, xr=xr, yr=yr, cstat=S_WALL | S_NOSHADE, shade=18,
                layer=0)
    alley = ext(rect(EXT_W - 1536, 10112, EXT_W - 512, 11136), -256, GRASS, wall=W(T.BRICK, units=512, shade=8),
                shade=8, name='alley')
    secret(alley)
    city(m, road, far, alley)
    # welcome committee
    enemy(m, -5000, 13600, T.PIGCOP, ang=512, layer=0)
    enemy(m, -6400, 10400, T.LIZTROOP, ang=512, layer=0)
    enemy(m, 8200, 12700, T.LIZTROOP, ang=512, layer=0)
    enemy(m, 12400, 14600, T.PIGCOP, ang=1024, layer=0)       # (away from the burning tracks)
    item(m, -2000, 17600, T.AMMO, layer=0)
    item(m, -7200, 9700, T.FIRSTAID, layer=0)
    item(m, 1400, 16300, T.AMMO, layer=0)
    item(m, EXT_W - 1024, 10624, T.HEATSENSOR, layer=0)
    floor_sprite(m, EXT_W - 900, 10400, LITTER_PAPER, 28, 28, ang=1000, layer=0)
    return plaza


def city(m, road, far, alley):
    """Round 3 (EXT-1): the buildings round the street, its west end (a barricade, a cross street beyond it) and
    its east end (a parking structure, the road running into a tunnel under it).  Layer 0.

    Buildings are open raised blocks with real roofs (so a taller neighbour's side shows above a lower roof),
    their own sky 1024 above the roof (a one-sided edge is a parapet that high; round 4: at the street's sky if
    that is higher, for the laundromat roof's eye), what faces them set by facing=
    (pegged to the block's top).  Masses nobody sees round (the parking structure, the backs of the alley and of
    the vacant lot, the pilasters) are closed sectors: floor = ceiling, the renderer draws their faces and never
    enters them (brief 5.1).  Fences are rows of blocking wall sprites (a masked wall would hide the signs on
    it).  Heights are all above any eye in reach (the food truck's roof: -26000)."""
    F = FAR_S

    def bldg(pts, h, name, face, back=C_BRICK, shade=10):
        # (round 4) a block lower than the street's sky has its sky there, not 1024 over its roof: from the
        # laundromat's roof (eye -44360) a sky under the eye covers the roof below it, and all behind it, with sky
        s = m.sector(pts, Surface(-h, picnum=ROOF_GRAVEL, shade=shade), Surface(min(-h - 1024, SKYZ), picnum=T.SKY),
                     wall=W(back, units=(512, 1024), shade=shade + 4), facing=face, name=name)
        open_sky(s)
        return s

    def closed(pts, h, name, face):
        return m.sector(pts, Surface(-h, picnum=ROOF_GRAVEL), Surface(-h, picnum=T.SKY, stat=PARALLAX), facing=face,
                        name=name)

    def fw(pic, units, shade=10):
        return W(pic, units=units, shade=shade, cstat_remove=W_ALIGNBOTTOM)

    def ground(pts, z, pic, name, shade=12, wall=None):
        s = m.sector(pts, Surface(z, picnum=pic, shade=shade), Surface(SKYZ, picnum=T.SKY),
                     wall=wall or W(C_CURB_FACE, units=(256, 48), cstat=W_ALIGNBOTTOM), name=name)
        open_sky(s)
        return s

    def piers(xs, h, face, w=128, d=64, open_=False):
        for x in xs:
            if open_:     # (round 4: lower than the laundromat roof's eye, so with a real top)
                bldg(rect(x, F - d, x + w, F), h, 'pier', face, back=C_STRIP_PIER)
            else:
                closed(rect(x, F - d, x + w, F), h, 'pier', face)

    def fence(x0, y0, x1, y1, z, ang, n):
        """n blocking chain-link panels from (x0, y0) to (x1, y1), bottom at z, facing ang; posts at the joints."""
        L = math.hypot(x1 - x0, y1 - y0)
        xr, yr = fit(C_MESH, L / n + 16, 896)
        for i in range(n):
            t = (i + 0.5) / n
            m.sprite(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), C_MESH, z=z, ang=ang, xrepeat=xr, yrepeat=yr,
                     cstat=S_WALL | S_BLOCK, layer=0)
        for i in range(n + 1):
            t = i / float(n)
            m.sprite(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), GENERIC_POLE, z=z, xrepeat=24, yrepeat=30,
                     cstat=S_BLOCK, clipdist=8, layer=0)

    def jersey_ns(cont, x0, y0, y1):
        """A run of jersey barriers along y (the brief's jersey_run turned): flank, top, flank."""
        st = fw(C_FINE_CONC, (512, 64), 8)
        for s in (R.sloped(m, cont, rect(x0, y0, x0 + 96, y1), 3, 1024, 4352, C_FINE_CONC, name='jersey'),
                  R.blk(m, cont, rect(x0 + 96, y0, x0 + 160, y1), 5376, C_FINE_CONC, name='jersey'),
                  R.sloped(m, cont, rect(x0 + 160, y0, x0 + 256, y1), 1, 1024, 4352, C_FINE_CONC, name='jersey')):
            m.style_between(cont, s, st)

    # ---- the row south of the far sidewalk, west to east: apartments, an alley, a strip of shops (the billboard
    # on its roof), an office block, a vacant lot (the other billboard), a laundromat block, a dark tower
    # (round 4) every block of the row reaches the back line BACK_S, where the void begins (ring()); the alley
    # runs on to a service road, the laundromat is entered (below); the blocks lower than the street's sky
    # (the strip, the lot's back, the supermarket, the laundromat) are where the far ring shows over the row
    apts = bldg(rect(XW, F, -7680, BACK_S), 57600, 'bldg_apartments', fw(C_APT_WIN, (1024, 1152), 10))
    ally = ground(rect(-7680, F, -6400, CITY_S), 0, C_FINE_CONC, 'city_alley', shade=16)
    strip = bldg(rect(-6400, F, -1536, CITY_S), 32768, 'bldg_strip', fw(C_STRIP, (256, 2048), 8))
    office = bldg(rect(-1536, F, 2560, CITY_S), 73728, 'bldg_office', fw(C_OFFICE, (512, 1152), 10))
    vlot = ground(rect(2560, F, 5632, 22528), -256, DIRT_LOT, 'vacant_lot', shade=14)
    vback = bldg(rect(2560, 22528, 5632, BACK_S), 36864, 'bldg_back', fw(C_BRICK, (512, 1024), 14))
    tower = bldg(rect(9472, F, EXT_E, BACK_S), 89856, 'bldg_tower', fw(C_TOWER, (512, 1152), 12))
    m.style_between(ally, strip, fw(C_BRICK, (512, 1024), 14))         # the strip's side wall in the alley
    piers((-6400, -5184, -3968, -2752), 32768, fw(C_STRIP_PIER, (256, 2048), 6), open_=True)
    piers((-1536, -512, 512, 1536, 2432), 73728, fw(C_OFFICE_PIER, (512, 1152), 8), open_=True)   # (round 6: open,
    piers((9472, 10688, 11904, 13120, EXT_E - 128), 89856, fw(C_TOWER_PIER, (256, 1152), 10), open_=True)  # roof)
    # shop fronts at street level (sprites on the sidewalk, in front of the faces): roll-down shutters, boarded
    # windows, dark glass, grilles
    rx, ry = fit(C_ROLLDOWN, 960)
    px, py = fit(PLYWOOD, 448, 896)
    gx, gy = fit(GLASS_DUSK, 448, 896)
    for (x, kind) in ((-5728, 'shutter'), (-4512, 'boards'), (-3296, 'shutter'), (-2080, 'glass')):
        if kind == 'shutter':
            wsprite(m, x, F - 4, 1536, C_ROLLDOWN, z=0, xr=rx, yr=ry, cstat=S_WALL | S_ONESIDED | S_NOSHADE, shade=16,
                    layer=0)                                   # (own shade: at the walk's they shone like new)
        else:
            for dx in (-232, 232):
                pic = (PLYWOOD if dx < 0 else PLYWOOD_TAGGED) if kind == 'boards' else (GLASS_DUSK, GLASS_CRACKED)[dx > 0]
                wsprite(m, x + dx, F - 4, 1536, pic, z=0, xr=px if kind == 'boards' else gx,
                        yr=py if kind == 'boards' else gy, shade=6, layer=0)
    for x in (-1024, 0, 1024, 2048):                                   # the office lobby: dark glass, two boarded
        for dx in (-224, 224):
            pic = PLYWOOD if (x, dx) in ((0, -224), (1024, 224)) else GLASS_CRACKED if (x, dx) == (2048, -224) else GLASS_DUSK
            wsprite(m, x + dx, F - 4, 1536, pic, z=0, xr=gx, yr=gy, shade=6, layer=0)
    qx, qy = fit(C_GRILLE, 896)
    for x in (6336, 8832):                          # the laundromat block: grilles down (r4: not on the open door)
        wsprite(m, x, F - 4, 1536, C_GRILLE, z=0, xr=qx, yr=qy, cstat=S_WALL | S_ONESIDED | S_NOSHADE, shade=16,
                layer=0)
    for x in (10144, 11360, 12576, 13728):                             # the tower: dark glass
        for dx in (-224, 224):
            wsprite(m, x + dx, F - 4, 1536, GLASS_CRACKED if (x, dx) == (11360, 224) else GLASS_DUSK, z=0, xr=gx, yr=gy,
                    shade=8, layer=0)
    cx, cy = fit(C_CONDEMNED, 384)
    wsprite(m, -9000, F - 4, 1536, C_CONDEMNED, z=-4096, xr=cx, yr=cy, shade=6, layer=0)
    # the shops' signs above their fronts (dead lightboxes and painted boards, lettering only), a FOR LEASE
    # board in the shuttered one
    for (x, pic, w, d) in ((-4512, SIGN_PAWN, 896, 6), (-2080, SIGN_LIQUOR, 896, 6),
                           (7616, SIGN_COIN_LAUNDRY, 704, 8)):        # (round 4: the laundromat's, on its sign tower)
        sx, sy = fit(pic, w)
        wsprite(m, x, F - d, 1536, pic, z=-16384, xr=sx, yr=sy, shade=8, layer=0)
    sx, sy = fit(SIGN_FOR_LEASE, 384)
    wsprite(m, -3296, F - 8, 1536, SIGN_FOR_LEASE, z=-6144, xr=sx, yr=sy, cstat=S_WALL | S_ONESIDED | S_NOSHADE,
            shade=16, layer=0)
    # Scarface: the sun-faded THE WORLD IS YOURS on two posts on the strip's roof (it was a blimp)
    xr, yr = fit(BILLBOARD_WORLD, 2560, 1280)
    for x in (-5248, -3520):
        p = R.blk(m, strip, rect(x, 21632, x + 64, 21696), 10240, CEIL_CONC, name='billboard_post')
        m.style_between(strip, p, W(BEAM, units=512))
    wsprite(m, -4352, 21632 - 8, 1536, BILLBOARD_WORLD, z=-32768 - 10240, xr=xr, yr=yr, layer=0)
    # RoboCop's TV show on two posts at the back of the vacant lot, a rubble heap and weeds; a fence along the walk
    # (round 5, NEAR-195) the board in the lot's north-west corner, by the street fence, on flat ground off the
    # rubble heap (on the heap, NEAR-176's spot, standing heads went through it, and one post stood in a chunk of
    # rubble and took its plaster): its bottom 704 over the lot, over a standing eye; west of the stair's run, so
    # from the street it no longer cuts the upper flight
    for x in (2600, 3600):
        p = R.blk(m, vlot, rect(x, 20864, x + 64, 20928), 11264, CEIL_CONC, name='billboard_post')
        m.style_between(vlot, p, W(BEAM, units=512))
    bx_, by_ = fit(BILLBOARD_DOLLAR, 1280, 640)
    wsprite(m, 3132, 20864 - 8, 1536, BILLBOARD_DOLLAR, z=-256 - 11264, xr=bx_, yr=by_, layer=0)
    # (round 5b, MAP-236: its back, plywood the same size facing south: from the lot and the roof it was two posts)
    px_, py_ = fit(PLYWOOD, 1280, 640)
    wsprite(m, 3132, 20864 - 4, 512, PLYWOOD, z=-256 - 11264, xr=px_, yr=py_, shade=10, layer=0)
    R.rubble(m, vlot, 2688, 20992)
    for (x, y, s) in ((4400, 21300, 36), (3300, 21800, 30), (3000, 21960, 32), (4200, 20950, 28)):
        floor_sprite(m, x, y, (1219, 803)[(x // 512) & 1], s, s, ang=(x * 7) & 2047, layer=0)   # (r4, TEX-156)
    tx, ty = fit(C_TYRES, 384)
    m.sprite(3900, 21300, C_TYRES, z=None, xrepeat=tx, yrepeat=ty, cstat=S_BLOCK, clipdist=24, layer=0)
    fence(2560, F + 8, 4608, F + 8, -256, 1536, 5)     # (open at its east end: the way in to the fire stair)
    # the alley: its fence lies flat across the mouth now (round 4, E8: the way to the service road), a dumpster
    # (the fire escape that was here read as two floating plates)
    for (x, a) in ((-7360, 60), (-6720, 1990)):
        floor_sprite(m, x, F + 300, C_MESH, *fit(C_MESH, 640, 896), ang=a, layer=0)
    for x in (-7680 + 24, -6400 - 24):
        m.sprite(x, F + 8, GENERIC_POLE, z=0, xrepeat=24, yrepeat=30, cstat=S_BLOCK, clipdist=8, layer=0)
    R.dumpster(m, ally, -7456, 21696)
    for (x, y, pic) in ((-6700, 21300, LITTER_PAPER), (-7100, 22300, LITTER_CANS), (-6600, 22200, LEAVES)):
        floor_sprite(m, x, y, pic, 30, 30, ang=(x * 3) & 2047, layer=0)
    # antennas on the roofs (they stand above the rooflines against the sky)
    ax, ay = fit(C_ANTENNA, 160, 1024)
    for (cont, x, y) in ((office, 0, 22016), (office, 1600, 22528), (tower, 12000, 22272), (apts, -9800, 22400)):
        m.sprite(x, y, C_ANTENNA, z=cont.floor.z, xrepeat=ax, yrepeat=ay, layer=0)
    service_road(m, ally, strip, office, fw)
    laundromat(m, far, vlot, vback, fw)

    # ---- the west end: jersey barriers and a fence across the street (you see through it: the road goes on to a
    # cross street, its far side a row of buildings); beyond the garden wall the backs of the next street
    jersey_ns(road, STREET_W + 64, WALK_S + 128, ROAD_S - 128)
    fence(STREET_W + 8, LOT_S, STREET_W + 8, WALK_S, 0, 0, 2)
    fence(STREET_W + 8, WALK_S, STREET_W + 8, ROAD_S, LOT_Z, 0, 4)
    fence(STREET_W + 8, ROAD_S, STREET_W + 8, FAR_S, 0, 0, 2)
    # (round 5, EXT-175: 64 east of the mesh, not 8; round 5b, EXT-229: 480 wide, on one mesh panel's centre: at
    # 960 it straddled two panels and the nearer one sorted over half of it)
    sx, sy = fit(C_NO_ADMITTANCE, 480)
    wsprite(m, STREET_W + 72, 18688, 0, C_NO_ADMITTANCE, z=LOT_Z - 7168, xr=sx, yr=sy, shade=6, cstat=S_WALL, layer=0)
    sx, sy = fit(ROAD_CLOSED, 1024)                    # a ROAD CLOSED board leaning on the barriers
    wsprite(m, STREET_W + 64 + 264, (WALK_S + ROAD_S) // 2 - 512, 0, ROAD_CLOSED, z=LOT_Z - 1536, xr=sx, yr=sy,
            shade=6, layer=0)
    sx, sy = fit(C_DEMOLITION, 512)
    wsprite(m, STREET_W + 16, (LOT_S + WALK_S) // 2, 0, C_DEMOLITION, z=-8192, xr=sx, yr=sy, shade=6, cstat=S_WALL,
            layer=0)
    hx, hy = fit(C_SAWHORSE, 448)
    for (x, y, a) in ((STREET_W + 448, 17200, 0), (STREET_W + 448, 20350, 100)):
        m.sprite(x, y, C_SAWHORSE, z=None, ang=a, xrepeat=hx, yrepeat=hy, cstat=S_BLOCK, clipdist=16, layer=0)
    hx, hy = fit(C_SAWHORSE_DOWN, 448)
    m.sprite(STREET_W + 900, 17600, C_SAWHORSE_DOWN, z=None, xrepeat=hx, yrepeat=hy, layer=0)
    for (x, y) in ((STREET_W + 520, 18200), (STREET_W + 700, 19700), (STREET_W + 1400, 19300)):
        m.sprite(x, y, TRAFFIC_CONE, z=None, xrepeat=24, yrepeat=24, cstat=CONE_CSTAT, clipdist=8, layer=0)
    ground(rect(XW, LOT_S, STREET_W, WALK_S), 0, SIDEWALK, 'cross_sidewalk', shade=14)
    ground(rect(XW, ROAD_S, STREET_W, FAR_S), 0, SIDEWALK, 'cross_sidewalk', shade=14)
    ground(rect(-13312, CITY_N, -12800, CITY_S), 0, SIDEWALK, 'cross_sidewalk', shade=16)
    xst = ground([(-12800, CITY_N), (XW, CITY_N), (XW, WALK_S), (STREET_W, WALK_S), (STREET_W, ROAD_S), (XW, ROAD_S),
                  (XW, CITY_S), (-12800, CITY_S)], LOT_Z, ASPHALT, 'cross_street', shade=16)
    wrecks(m, road, xst)
    bldg(rect(-15360, CITY_N, -13312, 17920), 52992, 'bldg_w1', fw(C_STONE_WIN, (1024, 1152), 12))
    bldg(rect(-15360, 17920, -13312, CITY_S), 65664, 'bldg_w2', fw(C_STUCCO_RIBBON, (1024, 1152), 12))
    bldg(rect(-15360, CITY_S, XW, BACK_S), 57344, 'bldg_s0', fw(C_BRICK, (512, 1024), 12))     # (r4: to the back line)
    corner = bldg(rect(XW, CITY_N, -8704, LOT_S), 40960, 'bldg_corner', fw(C_BRICK, (512, 1024), 8))   # (r4, EXT-152)
    m.sprite(-9900, 14600, C_ANTENNA, z=corner.floor.z, xrepeat=ax, yrepeat=ay, layer=0)
    # (round 5, EXT-173) it was a windowless box closing the west vista: a cornice band under the roofline,
    # boarded windows on its street and east faces, a roll-down shutter at street level, a downpipe
    tx_, ty_ = fit(TRIM, 1280, 96)
    for x in range(XW + 640, -8704, 1280):                                   # the street (south) face
        wsprite(m, x, LOT_S + 6, 512, TRIM, z=-40960 + 1536, xr=tx_, yr=ty_, shade=6, layer=0)
    for y in range(CITY_N + 640, LOT_S, 1280):                               # the east face
        wsprite(m, -8704 + 6, y, 0, TRIM, z=-40960 + 1536, xr=tx_, yr=ty_, shade=4, layer=0)
    px_, py_ = fit(PLYWOOD, 448, 704)
    for (x, z, pic) in ((-10624, -14336, PLYWOOD), (-9408, -14336, PLYWOOD_TAGGED), (-10016, -26624, PLYWOOD)):
        wsprite(m, x, LOT_S + 6, 512, pic, z=z, xr=px_, yr=py_, shade=8, layer=0)
    for (y, z, pic) in ((14336, -14336, PLYWOOD), (15872, -26624, PLYWOOD_TAGGED)):
        wsprite(m, -8704 + 6, y, 0, pic, z=z, xr=px_, yr=py_, shade=6, layer=0)
    rx_, ry_ = fit(C_ROLLDOWN, 1024, 640)
    wsprite(m, -9600, LOT_S + 6, 512, C_ROLLDOWN, z=0, xr=rx_, yr=ry_, cstat=S_WALL | S_ONESIDED | S_NOSHADE,
            shade=14, layer=0)
    m.sprite(-8704 + 40, LOT_S - 360, GENERIC_POLE, z=0, xrepeat=20, yrepeat=80, shade=10, layer=0)   # the downpipe
    nw2 = bldg(rect(-13312, 11136, -8704, CITY_N), 36864, 'bldg_nw2', fw(C_STUCCO_RIBBON, (1024, 1152), 12))
    nwb = bldg(rect(-13312, 10112, -9728, 11136), 45056, 'bldg_nw_back', fw(C_BRICK, (512, 1024), 12))
    nw1 = bldg([(-13312, 8192), (-8192, 8192), (-8192, FAC_Y), (-8704, FAC_Y), (-8704, 10112), (-13312, 10112)],
               41472, 'bldg_nw1', fw(C_STONE_WIN, (1024, 1152), 12))
    for b in (nw1, nwb, nw2):                                          # the secret alley stays brick all round
        m.style_between(alley, b, W(T.BRICK, units=512, shade=8))

    # ---- the east end: the parking structure over the street, the road runs into a dark tunnel under it with
    # jersey barriers across; a concrete wall along the garage ramp in front of it
    deck = fw(PARK_BAY, (1024, 1024), 12)
    pn = closed([(14848, ANNEX_Y), (PARK_E, ANNEX_Y), (PARK_E, WALK_S), (EXT_E, WALK_S), (EXT_E, 16128),
                 (14848, 16128)], PARK_H, 'parking_structure', deck)
    ps = closed(rect(EXT_E, ROAD_S, PARK_E, BACK_S), PARK_H, 'parking_structure', deck)
    rw = ground(rect(EXT_E, ANNEX_Y, 14848, 16128), -6144, CEIL_CONC, 'ramp_wall', shade=10,
                wall=W(CONC_WALL, units=1024, shade=6))
    rw.set_wall((EXT_E, ANNEX_Y), (14848, ANNEX_Y), deck)
    # (round 6) the structure's wing over the garage gate, up to the sky: the trench's face over the gate's header
    # rises to the sky (a covered sector's top wall seen from an outdoor one), so it is the wing's face
    m.sector(rect(TRENCH_X - 128, 10624, 14848, ANNEX_Y), Surface(-PARK_H, picnum=ROOF_GRAVEL),
             Surface(-PARK_H, picnum=T.SKY, stat=PARALLAX), layer=3, name='parking_structure')
    tunnel(m, road, pn, ps, jersey_ns, fence, fw)


def service_road(m, ally, strip, office, fw):
    """Round 4 (E8, E5): the alley's back end opens on a service road behind the strip and the office; on its
    south side the back of a dead supermarket with its loading dock: a raised dock along the wall, four roll-up
    doors over it (one a different make), bumpers, a dumpster and crates; the road ends at the lot's back block.
    Layer 0, open sky (the far ring shows over the strip and the supermarket)."""
    # (round 5, NEAR-183: the ground and the brick backs 6 lighter: it was the darkest exterior, 14 luma brick)
    svc = m.sector(rect(-7680, CITY_S, 2560, SVC_S), Surface(0, picnum=ASPHALT, shade=12), Surface(SKYZ, picnum=T.SKY),
                   wall=W(C_CURB_FACE, units=(256, 48), cstat=W_ALIGNBOTTOM), name='service_road')
    open_sky(svc)
    back_w = fw(C_BRICK, (512, 1024), 10)
    for b_ in (strip, office):
        m.style_between(svc, b_, back_w)
    smkt = m.sector(rect(-7680, SVC_S, 2560, BACK_S), Surface(-40960, picnum=ROOF_GRAVEL, shade=12),
                    Surface(SKYZ, picnum=T.SKY), wall=W(C_BRICK, units=(512, 1024), shade=10),
                    facing=fw(C_CONC, (1536, 640), 8), name='bldg_supermarket')   # (4151 is stored 4x short)
    open_sky(smkt)
    dock = R.blk(m, svc, rect(-4608, SVC_S - 512, 1024, SVC_S), 6144, C_FINE_CONC, shade=16, name='loading_dock')
    m.style_between(svc, dock, W(C_FINE_CONC, units=(512, 384), cstat=W_ALIGNBOTTOM, shade=12))
    # (round 5, NEAR-183) the store's name painted on the wall over the dock, faded; a number over each door
    # (round 5b, EXT-231: 1800 wide from just over the door heads, its top under -29000, so it reads at level pitch
    # from the road: 2560 wide to -36864 it hung over every view of a road 1792 deep)
    gx_, gy_ = fit(GHOST_VALUMART, 1800)
    wsprite(m, -1792, SVC_S - 6, 1536, GHOST_VALUMART, z=-21760, xr=gx_, yr=gy_, shade=8, layer=0)
    # the wall the alley looks at: an air handler and its duct on the supermarket's back
    hx_, hy_ = fit(HVAC_WALL, 768, 512)
    wsprite(m, -7040, SVC_S - 6, 1536, HVAC_WALL, z=-2048, xr=hx_, yr=hy_, shade=10, layer=0)
    m.sprite(-6560, SVC_S - 40, GENERIC_POLE, z=0, xrepeat=24, yrepeat=60, shade=10, layer=0)
    for i, x in enumerate((-3840, -2432, -1024, 384)):
        pic = SHUTTER if i == 2 else 843
        dx_, dy_ = fit(pic, 960, 960)
        wsprite(m, x, SVC_S - 8, 1536, pic, z=-6144, xr=dx_, yr=dy_, shade=14, layer=0)
        # (numbered from the left as the alley sees them: the wall faces north, so west is on the right)
        nx_, ny_ = fit(BAY_NUMBER + 3 - i, 384)          # (round 5b: on the door's upper panel, in front of it)
        wsprite(m, x, SVC_S - 10, 1536, BAY_NUMBER + 3 - i, z=-16896, xr=nx_, yr=ny_, shade=8, layer=0)
        bx_, by_ = fit(DOCK_BUMPER, 128, 192)
        for bx in (x - 560, x + 560):                   # rubber bumpers on the dock's face (round 4: wall sprites;
            # as blocks touching the dock they made portal loops the renderer scans again and again; round 5,
            # NEAR-183: a laminated bumper with its steel plates, not the sneaker shop's floor)
            wsprite(m, bx, SVC_S - 520, 1536, DOCK_BUMPER, z=-1536, xr=bx_, yr=by_, shade=14, layer=0)
    R.dumpster(m, svc, -6656, 24064)
    crate_w = W(884, units=(384, 384), cstat=W_ALIGNBOTTOM, shade=14)
    for (x, y, h) in ((1600, 24192, 6144), (2016, 24320, 6144), (1792, 23552, 6144)):
        c = R.blk(m, svc, rect(x, y, x + 384, y + 384), h, 884, shade=14, name='crate')
        m.style_between(svc, c, crate_w)
    xr, yr = fit(SERVICE_DOOR, 384, 768)               # the strip's and the office's back doors
    for x in (-4800, -2400, 704):
        wsprite(m, x, CITY_S + 8, 512, SERVICE_DOOR, z=0, xr=xr, yr=yr, shade=14, layer=0)
    for (x, y, pic, a) in ((-5200, 23600, LITTER_PAPER, 300), (-1500, 24400, LITTER_CANS, 1200),
                           (-200, 23400, LEAVES, 700), (-6000, 23200, 3819, 0)):
        floor_sprite(m, x, y, pic, 30, 30, ang=a, layer=0)
    return svc


def laundromat(m, far, vlot, vback, fw):
    """Round 4 (E7): the laundromat is entered by its front door, under a sign column: the coin washers along the
    west wall, a back-to-back island, stacked dryers on the east wall, a folding counter, a back room with the
    boiler.  A concrete fire stair climbs from the vacant lot (one straight run along the back of the lot, NEAR-176)
    to the roof (z -34560; the brief's limit -34816), a second vista back over the street, and south over the
    far ring.

    How it is built (the street's sky is SKYZ): the roof, the parapets and the sign column are layer 0, so they
    join the far sidewalk, the lot and the tower next door (the facade is the sidewalk's wall up to the
    parapets' top, the tower's side is the roof's wall); the interior is layer 2 under them (the light pass
    leaves its own shades); the door is layer 2 too, and its top wall up to the street's sky is the sign column's
    face (the column, a board 64 thick 64 behind it, as high as the sky: any one-sided edge there would rise to
    the sky anyway).  The parapets' sky (SKYZ) leaves 8192 over them,
    too little for a player: nobody stands on them; the stair's open sides and the roof's edges block anyway."""
    LX0, LX1, LY1 = 5632, 9472, 24064
    F = FAR_S
    LROOF, LPAR = -34560, -36864          # roof floor; parapet top (2 x 18432: the facade's window rows line up)
    face = fw(C_STUCCO_WIN, (512, 1152), 14)
    face_blk = W(C_STUCCO_WIN, units=(512, 1152), shade=14, cstat_remove=W_ALIGNBOTTOM, cstat_add=W_BLOCK)
    par_w = W(CONC_WALL, units=1024, cstat=W_ALIGNBOTTOM | W_BLOCK, shade=10)
    par_in = W(CONC_WALL, units=1024, cstat=W_ALIGNBOTTOM | W_BLOCK, shade=8)

    def roof_sec(pts, z, pic, name, facing=None, sky=SKYZ, **kw):
        s = m.sector(pts, Surface(z, picnum=pic, shade=10), Surface(sky, picnum=T.SKY), wall=par_w, facing=facing,
                     name=name, layer=0, **kw)
        open_sky(s)
        return s

    def block_both(a, b, st):
        m.style_between(a, b, st)
        m.style_between(b, a, st)

    pars = [roof_sec(rect(LX0, F, 7232, F + 128), LPAR, CEIL_CONC, 'laundry_parapet', facing=face),
            roof_sec(rect(8000, F, LX1, F + 128), LPAR, CEIL_CONC, 'laundry_parapet', facing=face),
            roof_sec(rect(LX0, F + 128, LX0 + 128, 22080), LPAR, CEIL_CONC, 'laundry_parapet', facing=face),
            roof_sec(rect(LX0, 22528, LX0 + 128, LY1), LPAR, CEIL_CONC, 'laundry_parapet', facing=face),
            roof_sec(rect(LX0 + 128, LY1 - 128, LX1, LY1), LPAR, CEIL_CONC, 'laundry_parapet', facing=face)]
    roof_sec(rect(7232, F + 64, 8000, F + 128), SKYZ, CEIL_CONC, 'laundry_sign_column',
             facing=fw(LAUNDRY_PYLON, (768, 1536), 10), sky=SKYZ - 1024)    # (round 5, EXT-170: a sign pylon)
    roof = roof_sec([(LX0 + 128, F + 128), (LX1, F + 128), (LX1, LY1 - 128), (LX0 + 128, LY1 - 128),
                     (LX0 + 128, 22528), (LX0, 22528), (LX0, 22080), (LX0 + 128, 22080)], LROOF, ROOF_GRAVEL,
                    'laundry_roof')
    for p in pars:
        block_both(roof, p, par_in)
    for p in pars[:2]:
        block_both(far, p, face_blk)
    # (round 5, NEAR-196) the west wall over the lot: its painted windows (black in the ROM's picture) get the
    # dusk glass of the front ones.  The picture is set 448 a repeat from the lot's north corner (192 texels over
    # the 128 + 1216 of wall: three whole windows across) so the glass knows where they are
    for (p, xp) in ((pars[0], 0), (pars[2], 16)):
        m.style_between(vlot, p, W(C_STUCCO_WIN, units=(448, 1152), shade=14, cstat_remove=W_ALIGNBOTTOM,
                                   xpanning=xp))
    gx_, gy_ = fit(GLASS_DUSK, 296, 576)
    for k, y in enumerate((20972, 21417, 21863)):
        for zb in (-24527, -5802):
            wsprite(m, LX0 - 4, y, 1024, GLASS_CRACKED if (k, zb) == (1, -5802) else GLASS_DUSK, z=zb, xr=gx_,
                    yr=gy_, shade=10, layer=0)
    # the block behind it, lower than the roof (its gravel top is seen from the roof; the parapets' blocking
    # edges keep players off it)
    yard = m.sector(rect(LX0, LY1, LX1, BACK_S), Surface(-30720, picnum=ROOF_GRAVEL, shade=12),
                    Surface(SKYZ, picnum=T.SKY), wall=W(C_BRICK, units=(512, 1024), shade=16),
                    facing=fw(C_BRICK, (512, 1024), 14), name='bldg_back')
    open_sky(yard)
    # roof clutter: an AC unit, vents, a puddle, leaves
    acw = W(AC_UNIT, units=(640, 352), cstat_remove=W_ALIGNBOTTOM, shade=6)
    roof_sec(rect(6272, 22784, 6912, 23424), LROOF - 5632, ROOF_VENT, 'ac_unit', facing=acw)
    xr, yr = fit(ROOF_VENT, 256)
    for (x, y) in ((8704, 21888), (6400, 21504)):
        m.sprite(x, y, ROOF_VENT, z=LROOF, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=16, layer=0)
    floor_sprite(m, 7700, 23000, PUDDLE, 48, 40, layer=0)
    floor_sprite(m, 8500, 22400, LEAVES, 30, 30, ang=500, layer=0)

    # the door (layer 2): its top wall, seen from the sidewalk, is the sign column's face up to the sky
    ldoor = m.sector(rect(7232, F, 8000, F + 128), Surface(0, picnum=LAUNDRY_FLOOR, shade=16, stat=SMOOSH),
                     Surface(-DOOR_H, picnum=TRIM, shade=14), wall=W(TRIM, units=512, shade=12), layer=2,
                     name='laundry_door')
    # (round 5, EXT-170) the door's top wall, seen from the sidewalk up to the street's sky, is the face of the
    # sign pylon: painted sheet-metal panels with steel corner angles at its edges, rust and rain runs (round 4's
    # plain concrete read as a speckled slab); the door's jambs and lintel are TRIM (the door sector's walls)
    m.style_between(far, ldoor, W(LAUNDRY_PYLON, units=(768, 1536), shade=10))
    # (round 5b, EXT-232: the pylon rises over the roof to the street's sky (it cannot stop at the parapet: the
    # door's top wall reaches the sky), so its top carries the name again, under a TRIM cap along its top edge;
    # the front's upper windows get the west wall's dusk glass (NEAR-196), at the painted windows' places)
    sx, sy = fit(SIGN_COIN_LAUNDRY, 704)
    wsprite(m, 7616, F - 8, 1536, SIGN_COIN_LAUNDRY, z=SKY_OLD + 3072 + sy * 32 * 4, xr=sx, yr=sy, shade=8, layer=0)
    tx_, ty_ = fit(TRIM, 784, 96)
    wsprite(m, 7616, F - 6, 1536, TRIM, z=SKYZ + 96 * 16, xr=tx_, yr=ty_, shade=10, layer=0)
    gx_, gy_ = fit(GLASS_DUSK, 320, 576)
    for x in (6008, 6520, 7032, 8264, 8776, 9288):
        wsprite(m, x, F - 4, 1536, GLASS_DUSK, z=-24527, xr=gx_, yr=gy_, shade=10, layer=0)
    # the door leaf: half open into the room, its glass cracked; the two windows by the door, dusty shop glass
    # from the street and dark glass from inside (they were pure black)
    gx_, gy_ = fit(GLASS_CRACKED, 352, 7680 // 16)
    wsprite(m, 8000 - 32 - 124, F + 128 + 124, 1280, GLASS_CRACKED, z=0, xr=gx_, yr=gy_, cstat=S_WALL, shade=12, layer=2)
    # (round 5b, EXT-230: the east one 104 east, where its painted window is since round 5's pylon face changed the
    # panning carried along the facade: it left a black slot)
    gx_, gy_ = fit(GLASS_DUSK, 320, 9408 // 16)
    for x in (7035, 8264):
        wsprite(m, x, F - 4, 1536, GLASS_DUSK, z=-5760, xr=gx_, yr=gy_, shade=8, layer=0)
        wsprite(m, x, F + 128 + 4, 512, GLASS_DUSK, z=-5760, xr=gx_, yr=gy_, shade=20, layer=2)
    # the interior (layer 2)
    room = m.sector(rect(5760, F + 128, 9344, 23040), Surface(0, picnum=LAUNDRY_FLOOR, shade=16, stat=SMOOSH),
                    Surface(-28672, picnum=CEIL, shade=18), wall=W(PLASTER, units=1024, shade=16), layer=2,
                    name='laundromat')
    back = m.sector(rect(5760, 23104, 9344, LY1 - 128), Surface(0, picnum=T.CONCRETE, shade=20),
                    Surface(-28672, picnum=CEIL_CONC, shade=22), wall=W(CONC_WALL, units=1024, shade=18), layer=2,
                    name='laundromat_back')
    bdoor = m.sector(rect(6528, 23040, 7296, 23104), Surface(0, picnum=T.CONCRETE, shade=18),
                     Surface(-DOOR_H, picnum=TRIM, shade=16), wall=W(TRIM, units=512, shade=14), layer=2,
                     name='laundromat_back_door')
    for nb in (room, back):
        m.style_between(nb, bdoor, W(CONC_WALL, units=1024, shade=16))
    ceiling_light(m, 8192, 21632, -28672, 0, LAUNDRY_FLOOR, pic=CEIL_LIGHT_BROKEN, shade=6, floor_shade=10, layer=2,
                  name='laundromat_light')
    ceiling_light(m, 6144, 23360, -28672, 0, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=12, floor_shade=16,
                  layer=2, name='laundromat_light')
    wash = W(WASHER_ROW, units=(448, 400), shade=14)
    dry = W(DRYER_ROW, units=(448, 400), shade=16)           # (round 5, NEAR-180: not the washers' tile)
    for (r_, h, st) in ((rect(5760, 21248, 6144, 22912), 6400, wash),        # the washers, west wall
                        (rect(7040, 21504, 7680, 22528), 6400, wash),        # the island, back to back
                        (rect(8960, 21248, 9344, 22912), 12800, dry)):       # the dryers, stacked, east wall
        blk = R.blk(m, room, r_, h, T.METAL_PLATE, shade=14, name='washers')
        m.style_between(room, blk, st)
    # (round 5, NEAR-180: 5632 high, a folding counter, not a crate)
    counter = R.blk(m, room, rect(7936, 22656, 8704, 22912), 5632, KIOSK_WOOD, shade=14, name='folding_counter')
    m.style_between(room, counter, W(KIOSK_WOOD, units=(1024, 1024), cstat=W_ALIGNBOTTOM, shade=14))
    px_, py_ = fit(LAUNDRY_PRICES, 512)
    wsprite(m, 9344 - 4, 21056, 1024, LAUNDRY_PRICES, z=-8960, xr=px_, yr=py_, shade=16, layer=2)   # over the dryers' end
    boiler = R.blk(m, back, rect(8448, 23296, 9216, 23808), 12288, T.METAL_PLATE, shade=18, name='boiler')
    m.style_between(back, boiler, W(216, units=(512, 768), shade=18))
    gx, gy = fit(C_GRILLE, 896)
    for x in (6336, 8832):                     # the front windows' grilles, from inside
        wsprite(m, x, F + 128 + 4, 512, C_GRILLE, z=0, xr=gx, yr=gy, shade=18, layer=2)
    vox(m, 6560, 22100, VOX_CHAIR, ang=0, layer=2)
    vox(m, 6880, 21700, VOX_CHAIR_DOWN, ang=700, layer=2)
    vox(m, 8320, 22400, VOX_CART, ang=300, layer=2)
    vox(m, 7700, 23500, VOX_TABLE, ang=0, layer=2)
    for (x, y, pic, a) in ((6700, 22600, LITTER_PAPER, 200), (8000, 21400, LITTER_CANS, 900),
                           (6400, 21100, 3818, 1400), (8800, 23600, LEAVES, 300)):
        floor_sprite(m, x, y, pic, 28, 28, ang=a, layer=2)

    # the fire stair (layer 0, in the vacant lot): one straight run east along the back of the lot, against the
    # brick of the block behind it, from the lot (-256) up to a top landing (-34816); the roof is a step down from
    # that through a gap in the west parapet at y 22080-22528.  A foot pad at the lot's level at the west end,
    # open to the lot (the player is 328 across: it needs a wide way on); every other open side blocks (no falls).
    # (NEAR-176) One run, not two flights side by side.  The renderer's portal scan (RT_ScanSector) marks a wall
    # done (wallbitcheck) only when the wall lies wholly inside the clip window, and it enters a sector again
    # through every portal that opens a new window onto it: two flights next to each other made a ladder of
    # portals whose paths were scanned again and again.  Round 4 had closed the gap between the flights with a
    # closed sector, and its parallax top, 7500 under the roof's eye, drew sky over everything behind it.
    # (round 5, NEAR-194) NEAR-176's 17 steps are one sloped sector now, as the mall's escalators are: each step
    # opened a window of its own onto what lies behind it, a ramp opens one.  The treads are drawn on its floor
    # (STAIR_TREAD: a nosing and the riser's shadow every 128, about 18 treads up the run), and an escalator-style
    # parapet of one sloped sector runs along the lot side, 3584 over the run, its face toward the lot the ROM's
    # rain-streaked concrete (4151) instead of the speckled noise.  Its sky is SKYZ (no closed sector).  The two
    # rail sections on the landing stay; the run's own rail went with the steps.  (The fps it costs: DESIGN.md,
    # round 5, measured as medians of 3 runs.)
    conc = W(CC0_CONCRETE, units=(1024, 1024), shade=12)
    side = W(CC0_CONCRETE, units=(1024, 1024), shade=12, cstat_add=W_BLOCK)
    back_w = W(C_BRICK, units=(512, 1024), shade=14, cstat_remove=W_ALIGNBOTTOM, cstat_add=W_BLOCK)
    SY0, SY1, SX0, SX1 = 22080, 22528, 2560 + 448, LX0 - 312
    PW, PH = 64, 3584                                   # the parapet: its width, its height over the run
    foot = m.sector(rect(2560, SY0, SX0, SY1), Surface(-256, picnum=C_FINE_CONC, shade=8),
                    Surface(SKYZ, picnum=T.SKY), wall=conc, name='fire_stair')
    run = ramp(m, rect(SX0, SY0 + PW, SX1, SY1), edge=3, z_low=-256, z_high=-34816,
               ceil=Surface(SKYZ, picnum=T.SKY), floor_tex=STAIR_TREAD, wall=conc, name='fire_stair')
    par = ramp(m, rect(SX0, SY0, SX1, SY0 + PW), edge=3, z_low=-256 - PH, z_high=-34816 - PH,
               ceil=Surface(SKYZ, picnum=T.SKY), floor_tex=C_FINE_CONC, wall=conc, name='fire_stair_parapet')
    top = m.sector(rect(SX1, SY0, LX0, SY1), Surface(-34816, picnum=C_FINE_CONC),
                   Surface(SKYZ, picnum=T.SKY), wall=conc, name='fire_stair')
    par_face = W(CC0_CONCRETE, units=(1024, 1024), shade=12, cstat_add=W_BLOCK)
    for s_ in (run, foot, top):
        block_both(s_, par, par_face)          # (nobody walks on the parapet)
    block_both(vlot, par, W(C_CONC, units=(1024, 512), shade=12, cstat_add=W_BLOCK))   # (4151 is stored 32 high)
    # the rail on the landing's open (north) side (sprites add no portal paths: NEAR-176)
    rx_, ry_ = fit(STAIR_RAIL, 136, 352)
    for x in (SX1 + 76, SX1 + 228):
        wsprite(m, x, SY0 + 8, 1536, STAIR_RAIL, z=-34816, xr=rx_, yr=ry_, cstat=S_WALL, shade=10, layer=0)
    for s_ in (foot, run, par, top):
        open_sky(s_)
        block_both(vback, s_, back_w)          # (the block's top is 2048 over the landing: it blocks)
    # (round 5b, MAP-237: the landing's lot face in the parapet's concrete, not the pale CC0 one: it read as a
    # separate pier; the run never borders the lot)
    block_both(vlot, top, W(C_CONC, units=(1024, 512), shade=12, cstat_add=W_BLOCK))
    # the landing to the roof is open both ways (round 4's two-flight landing had both walls blocking: the
    # stair led up to the roof but not onto it)
    block_both(roof, top, W(C_FINE_CONC, units=(512, 128), cstat=W_ALIGNBOTTOM, shade=12))
    return roof


def wreck_box(m, cont, cx, cy, ang, L, Wd, h, side, side_u, ends, end_u, top, shade, halves=False):
    """A block L x Wd, h high.  ends: (front, tail) tiles; with halves, ((front_a, front_b), (tail_a,
    tail_b)), a livery's end halves, turned 180 degrees (a car on its roof: car3d's halves, swapped and
    flipped both ways)."""
    P = R.frame(cx, cy, ang)
    u0, u1, v0, v1 = -(L // 2), L - L // 2, -(Wd // 2), Wd - Wd // 2
    if halves:
        pts = [P(u0, v0), P(u1, v0), P(u1, 0), P(u1, v1), P(u0, v1), P(u0, 0)]
    else:
        pts = [P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]
    s = R.blk(m, cont, pts, h, top, shade=shade, name='wreck')
    if halves:                  # (round 5b, VEH-223: the top along the car, its frame rails following it)
        s.floor.stat |= RELATIVE | SWAPXY
    # (round 5b, EXT-227: every face hangs from the block's top; the road's W_ALIGNBOTTOM pegged them to its
    # sky, and the bus showed its wheels at the top and its windows at the ground)
    na = dict(restart=True, cstat_remove=W_ALIGNBOTTOM)
    cont.set_wall(P(u0, v0), P(u1, v0), W(side, units=side_u, shade=shade, **na))
    cont.set_wall(P(u1, v1), P(u0, v1), W(side, units=side_u, shade=shade, **na))
    if halves:
        (fa, fb), (ta, tb) = ends
        rot = W_XFLIP | W_YFLIP
        for (a, b, pic) in ((P(u1, v0), P(u1, 0), fa), (P(u1, 0), P(u1, v1), fb),
                            (P(u0, v0), P(u0, 0), tb), (P(u0, 0), P(u0, v1), ta)):
            cont.set_wall(a, b, W(pic, units=end_u, shade=shade + 2, cstat_add=rot, **na))
    else:
        cont.set_wall(P(u1, v0), P(u1, v1), W(ends[0], units=end_u, shade=shade, **na))
        cont.set_wall(P(u0, v1), P(u0, v0), W(ends[1], units=end_u, shade=shade, **na))
    return s


def flipped_wreck(m, cont, x, y, a, liv, side, shade=10):
    """A car on its roof (round 5, NEAR-179; round 5b, VEH-221 for the lot's): one block 7936 high, its sides
    the upside-down side `side`, its ends the livery liv's halves turned over, the underside on top along the car,
    the wheels in the air as upright wall sprites over the top edge, so the outline breaks above the block."""
    wreck_box(m, cont, x, y, a, 1984, 864, 7936, side, (1984, 496), ((liv + 2, liv + 3), (liv + 4, liv + 5)),
              (432, 496), CAR_UNDERSIDE, shade, halves=True)
    P = R.frame(x, y, a)
    wx_, wy_ = fit(WHEEL, 308, 318)
    for (u, v, fa) in ((560, 440, 512), (-560, 440, 512), (560, -440, -512), (-560, -440, -512)):
        wxy = P(u, v)
        m.sprite(int(wxy[0]), int(wxy[1]), WHEEL, z=cont.floor.z - 7936 + 1792, ang=(a + fa) & 2047,
                 cstat=S_WALL | S_ONESIDED, xrepeat=wx_, yrepeat=wy_, shade=shade + 2, layer=cont.layer)


def wrecks(m, road, xst):
    """Round 4 (E3), moved in rounds 5 and 5b: a burned-out city bus at the stop in the north lane, two cars on
    their roofs in the lanes.  Single blocks (their tops are real: the laundromat's roof looks down on them)."""
    # (round 5, NEAR-178: behind the barricade's mesh the bus read as a dark band: it stands at the stop now, in
    # the north lane against the kerb (x -3800 .. 808), its side to the street: the street's cameras at -8200 and
    # -4000 look west, away from it, and spot 2 sees its end and side from down the street.  The road is 2048
    # wide, so a bus anywhere along it stands next to the street's axis y 18944; here no camera stands beside it)
    wreck_box(m, road, -1496, 18432, 0, 4608, 960, 18432, BUS_SIDE, (4608, 1152), (BUS_END, BUS_END), (960, 1152),
              BUS_ROOF, 10)
    # (round 5, NEAR-179: the cars on their roofs turned 20 degrees off the lane; readable ends (a rusty livery's
    # lamps, bumper and plate, upside down) and their wheels in the air, upright wall sprites over the body's top
    # edge, so the outline breaks above the block)
    # (two now, of round 4's three: the bus took one's place at the stop.  Round 5 moved the one on the tunnel's
    # sight line (x 11008) to x 2000, across the south lane in front of the stop, and with the bus and DUKE DOGS
    # it closed the road to walking from x -3800 to 8380 (every gap under the 328 a player needs).  Round 5b,
    # VEH-224: it stands west of the bus in the south lane, 620 from the bus's end and 490 from the north kerb, so
    # the road in front of the stop is open again between the bus and DUKE DOGS (2392 wide, the south lane clear).
    # VEH-223: each wreck's ends in the paint of its side: the blue-grey side with the blue livery's ends, a cream
    # side with the cream livery's; the lot's red one, VEH-221, is built the same way)
    for (x, y, a, liv, side) in ((7300, 18732, 1934, LIV_BLUE, CAR_FLIPPED_SIDE),
                                 (-5500, 19156, 114, LIV_CREAM, CAR_FLIPPED_CREAM)):
        flipped_wreck(m, road, x, y, a, liv, side)
    for (x, y, pic, a) in ((-4200, 18400, SHARDS, 300), (-8700, 19500, 3817, 900), (-1800, 19160, SHARDS, 1500)):
        floor_sprite(m, x, y, pic, 30, 30, ang=a, layer=0)


def tunnel(m, road, pn, ps, jersey_ns, fence, fw):
    """Round 4 (EXT-147): the road runs 9216 into the tunnel under the parking structure: square columns down
    the middle, the side walls in bays recessed 256 between pilasters, a chain-link fence and a barricade of
    jersey barriers at the end lit by a work lamp (a pool, shade 2), a drum; past it the road goes on into the
    dark.  Layer 0."""
    # (round 5, NEAR-177: two rows off the street's axis y 18944, so from the street they do not stack into one
    # post over the barricade)
    cols = [rect(x - 128, y - 128, x + 128, y + 128) for x in (16384, 18432, 20480) for y in (18304, 19584)]
    under = m.sector(rect(EXT_E, WALK_S, TUNNEL_E, ROAD_S), Surface(LOT_Z, picnum=ROAD, stat=SWAPXY, shade=22),
                     Surface(LOT_Z - 28672, picnum=CEIL_CONC, shade=18), wall=W(C_CONC, units=(1024, 896), shade=20),
                     holes=cols, name='underpass')
    cw = W(C_CONC, units=(1024, 896), shade=18)          # (round 6: was 256 across, 2 units a texel)
    for c in cols:
        under.set_wall(c[3], c[2], cw)
        under.set_wall(c[2], c[1], cw)
        under.set_wall(c[1], c[0], cw)
        under.set_wall(c[0], c[3], cw)
    for p in (pn, ps):
        m.style_between(under, p, W(C_CONC, units=(1024, 896), shade=20))
    m.style_between(road, under, fw(PARK_BAY_P, (1024, 1024), 12))    # the face over the tunnel: the P bays
    bay_w = W(C_CONC, units=(1024, 896), shade=24)
    for (x0, x1) in ((15104, 16128), (16640, 18176), (18688, 20224), (20736, 22272), (22784, 24064)):
        for (y0, y1, cont) in ((WALK_S - 256, WALK_S, pn), (ROAD_S, ROAD_S + 256, ps)):
            bay = m.sector(rect(x0, y0, x1, y1), Surface(LOT_Z, picnum=ROAD, stat=SWAPXY, shade=24),
                           Surface(LOT_Z - 28672, picnum=CEIL_CONC, shade=18), wall=bay_w, name='tunnel_bay')
            m.style_between(bay, cont, bay_w)
    dark = m.sector(rect(TUNNEL_E, WALK_S, PARK_E - 512, ROAD_S), Surface(LOT_Z, picnum=ROAD, stat=SWAPXY, shade=30),
                    Surface(LOT_Z - 28672, picnum=CEIL_CONC, shade=30), wall=W(C_CONC, units=(1024, 896), shade=30),
                    name='tunnel_dark')
    dark.set_wall((PARK_E - 512, WALK_S), (PARK_E - 512, ROAD_S), W(C_DARK, units=512, shade=30))
    # the barricade, lit: a pool on the road before it, the barriers, the fence behind, a lamp on a pole
    pool = m.sector(rect(TUNNEL_E - 2560, WALK_S + 128, TUNNEL_E - 1280, ROAD_S - 128), Surface(LOT_Z, picnum=ROAD, stat=SWAPXY,
                    shade=2), Surface(LOT_Z - 28672, picnum=CEIL_CONC, shade=8), name='pool')
    m.style_between(under, pool, W(C_CONC, units=(1024, 896), shade=4))
    jersey_ns(under, TUNNEL_E - 1280, WALK_S + 64, ROAD_S - 64)
    fence(TUNNEL_E - 512, WALK_S + 8, TUNNEL_E - 512, ROAD_S - 8, LOT_Z, 0, 3)
    sx, sy = fit(ROAD_CLOSED, 1024)
    wsprite(m, TUNNEL_E - 1280 - 8, (WALK_S + ROAD_S) // 2 + 384, 1024, ROAD_CLOSED, z=LOT_Z - 1536, xr=sx, yr=sy,
            shade=4, layer=0)
    hx, hy = fit(C_SAWHORSE, 448)
    m.sprite(TUNNEL_E - 1700, 18300, C_SAWHORSE, z=None, ang=40, xrepeat=hx, yrepeat=hy, cstat=S_BLOCK,
             clipdist=16, layer=0)
    # (round 5, NEAR-182: the lens on top of the pole, over the barricade, not resting on the sawhorse; the pole
    # 10240 high, not through the ceiling)
    m.sprite(TUNNEL_E - 1520, 18120, GENERIC_POLE, z=None, xrepeat=24, yrepeat=20, cstat=S_BLOCK, clipdist=8,
             layer=0)
    lx_, ly_ = fit(LAMP_LENS, 160)
    m.sprite(TUNNEL_E - 1520, 18120, LAMP_LENS, z=LOT_Z - 10240 + 256, xrepeat=lx_, yrepeat=ly_, cstat=S_NOSHADE,
             shade=-1, layer=0)
    drum = R.blk(m, pool, regular_polygon(TUNNEL_E - 1900, 19500, 176, 8), 3584, 216, shade=6, name='drum')
    m.style_between(pool, drum, W(216, units=(160, 224), shade=6))
    for (x, y, a) in ((15500, 18400, 900), (16700, 19300, 300), (19300, 18300, 1700)):
        floor_sprite(m, x, y, LITTER_PAPER, 30, 30, ang=a, layer=0)
    return under


RING_GUARD = 62000          # (brief 5.1 step 5) every ring vertex this near every walkable vertex (far clip 65536)
RING_FACES = ((763, (1024, 1152)), (764, (1024, 1152)), (3394, (1024, 1152)), (3395, (1024, 1152)),
              (3396, (1024, 1152)), (3397, (1024, 1152)), (794, (512, 1152)), (743, (512, 1152)),
              (857, (512, 1152)), (3394, (1024, 1152)), (4097, (1024, 1152)))   # (round 5, RING-188: 850 out)


def _hull(pts):
    """Convex hull (monotone chain) of a point list."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) -
                                   (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]


def _is_ring(s):
    return s.name.startswith(('void', 'ring_', 'mass'))


def walk_hull(m):
    """The hull of every vertex an eye can stand over: sectors with headroom for a player (8192), not the ring,
    not a raised building block (their sky is 1024 over their roof)."""
    pts = []
    for s in m.sectors:
        if _is_ring(s) or s.name.startswith(('bldg', 'pier')) or s.floor.z - s.ceil.z < 8192:
            continue
        pts.extend(tuple(p) for p in s.outer)
    return _hull(pts)


def ring_guard(m, hull=None, limit=RING_GUARD):
    """(brief 5.1 step 5) A note for every ring vertex farther than limit from some walkable vertex."""
    hull = hull or walk_hull(m)
    bad = 0
    for s in m.sectors:
        if not _is_ring(s):
            continue
        for p in s.outer:
            far = max(hull, key=lambda q: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2)
            d = math.hypot(p[0] - far[0], p[1] - far[1])
            if d > limit or abs(p[0]) > 65534 or abs(p[1]) > 65534:
                bad += 1
                if bad <= 8:
                    m.notes.append('ring guard: %s vertex %s is %d from %s (limit %d)' % (s.name, p, d, far, limit))
    return bad


def ring(m):
    """Round 4 (EXT-146, brief 5.1 steps 2-5 and E9): what lies round the play area.

    Two void sectors (not closed: open floor, a low parallax sky, so the portal scan goes on into them) take the
    near ring's outer faces as two-sided walls: on layer 0 a U round the exterior (west of the cross street's
    blocks and north of the NW ones, south of the row's back line, east of the parking structure), on layer 3
    one round the cinema roof's north and east edges (roof_lower's west and south edges stay its one-sided
    screen).  In them: middle-ring masses (closed sectors, ROM facades at true scale, all taller than any eye
    that sees them: 49152 or more on layer 0, whose highest eye is the laundromat's stair at -44616; 65536 or
    more on layer 3, under the roof's eye -56904), and the far ring, closed towers in two staggered rows near
    the voids' outer edges, 65536 to 480000 tall, that the fog turns into the skyline.  A red beacon (shade -1,
    unfogged) high on the tallest few.  Corners are cut so the distance guard holds; ring_guard() checks it."""
    rng = random.Random(4004)
    hull = walk_hull(m)

    def guard_ok(pts):
        return all(max((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in hull) <= (RING_GUARD - 256) ** 2
                   for p in pts)

    void_w = W(C_DARK, units=(1024, 1024), shade=24, cstat=W_BLOCK)

    def void(outline, layer, sky, name):
        """outline: one piece of a void (every edge cut so no wall runs past 4096: the xrepeat rule; the cuts on a
        256 grid, so they meet the blocks' corners or stay 256 off them).  A void is cut in pieces that share edges,
        each under the renderer's 255 triangles a sector."""
        s = m.sector(_subdiv_loop(outline), Surface(0, picnum=ASPHALT, shade=22), Surface(sky, picnum=T.SKY), wall=void_w,
                     layer=layer, name=name)
        open_sky(s)
        return s

    WO, SO, EO, C0 = -24576, 37888, 33792, 6144     # (round 6: corners cut 1024 more: the roof's NW corner)
    voids0 = [void([(-8192, 4608), (-8192, 8192), (-13312, 8192), (-13312, 13312), (-15360, 13312), (-15360, SO),
                    (WO + C0, SO), (WO, SO - C0), (WO, 4608)], 0, SKYZ, 'void'),                   # west
              void(rect(-15360, BACK_S, PARK_E, SO), 0, SKYZ, 'void'),                              # south
              void([(PARK_E, ANNEX_Y), (EO, ANNEX_Y), (EO, SO - C0), (EO - C0, SO), (PARK_E, SO)], 0, SKYZ,
                   'void')]                                                                         # east
    # (round 6) round the mall's roof: the north void runs west to the ring's edge, a west void fills the gap
    # north of voids0's west piece, the east one reaches the parking structure; all under SKYZ
    XW3, YN3, EO3, YS3, C3 = -6144, -26240, 29184, ANNEX_Y, 8192   # (C3: 8192, the street's widening, the guard)
    RN = -12032                                                       # the mall roof's north edge
    CW = 12288                                                        # the north-west corner's cut
    voids3 = [void([(WO, RN), (WO, YN3 + CW), (WO + CW, YN3), (EO3 - C3, YN3), (EO3, YN3 + C3), (EO3, RN)], 3,
                   SKYZ, 'void_roof'),                                                              # north
              void(rect(16896, RN, EO3, YS3), 3, SKYZ, 'void_roof')]                                # east
    voids0.append(void(rect(WO, RN, -8448, 4608), 0, SKYZ, 'void'))                                 # west (round 6)

    placed = []

    def free(r, margin):
        b = (min(p[0] for p in r), min(p[1] for p in r), max(p[0] for p in r), max(p[1] for p in r))
        return all(b[2] + margin <= o[0] or b[0] >= o[2] + margin or b[3] + margin <= o[1] or b[1] >= o[3] + margin
                   for o in placed)

    def inside(r, vs, margin=256):
        """The piece of the void (list vs) that holds rect r whole, margin and all (None if none does)."""
        x0, y0, x1, y1 = r[0][0] - margin, r[0][1] - margin, r[2][0] + margin, r[2][1] + margin
        for v in vs:
            if all(G.point_in_polygon(c, v.outer) == 1 for c in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
                return v
        return None

    def mass(v, r, h, pic, units, shade, name):
        b = (r[0][0], r[0][1], r[2][0], r[2][1])
        placed.append(b)
        if h < 118784:          # (round 6) over every eye: the cinema roof's jump tops out at -108672
            h += 65536
        return m.sector(r, Surface(-h, picnum=ROOF_GRAVEL), Surface(-h, picnum=T.SKY, stat=PARALLAX),
                        facing=W(pic, units=units, shade=shade, cstat_remove=W_ALIGNBOTTOM), layer=v.layer, name=name)

    # the middle ring: masses 2-6k past the near ring (8-14k from the walks), true-scale facades, shade 10-14
    for (v, r, h, pic, units) in (
            (voids0, rect(-12800, 30208, -9216, 33280), 53248, 763, (1024, 1152)),
            (voids0, rect(-5632, 30720, -1536, 33792), 57344, 3394, (1024, 1152)),
            (voids0, rect(2560, 30208, 5632, 32768), 49152, 3395, (1024, 1152)),        # (round 5, RING-188)
            (voids0, rect(9216, 30720, 13312, 34304), 55296, 3396, (1024, 1152)),
            (voids0, rect(17408, 30208, 20992, 33280), 50176, 743, (512, 1152)),
            (voids0, rect(-21504, 14848, -17920, 18944), 53248, 764, (1024, 1152)),
            (voids0, rect(-22016, 22016, -18432, 26112), 59392, 3395, (1024, 1152)),
            (voids0, rect(-20480, 6144, -17408, 9728), 49152, 857, (512, 1152)),
            (voids0, rect(-20992, 29184, -17408, 32768), 51200, 4097, (1024, 1152)),
            (voids3, rect(19456, -16384, 22528, -13312), 69632, 3397, (1024, 1152)),
            (voids3, rect(8192, -18432, 11776, -15360), 73728, 763, (1024, 1152))):
        assert inside(r, v) is not None and guard_ok(r), r
        mass(inside(r, v), r, h, pic, units, rng.randrange(10, 15), 'mass')

    # the far ring: rows near the voids' outer edges, a tower every 1024-4096 with sky between
    towers = []

    def row(vs, axis, fixed, sign, lo, hi):
        t = lo + rng.randrange(0, 1536, 256)
        while t < hi:
            w = rng.choice((1024, 1536, 2048, 2560, 3072, 4096))
            d = rng.choice((1024, 1536, 2048, 3072))
            a, b = sorted((fixed, fixed + sign * d))
            r = rect(t, a, t + w, b) if axis == 'x' else rect(a, t, b, t + w)
            v = inside(r, vs)
            if v is not None and free(r, 768) and guard_ok(r):
                h = rng.randrange(65536, 262144, 4096) if rng.random() < 0.8 else rng.randrange(294912, 491520, 8192)
                pic, units = rng.choice(RING_FACES)
                tw_ = mass(v, r, h, pic, units, rng.randrange(14, 19), 'ring_tower')
                towers.append((tw_, -tw_.floor.z, axis, sign))
            t += w + rng.choice((768, 1024, 1536, 2048, 3072))

    row(voids0, 'x', SO - 1536, -1, WO + 1024, EO - 1024)         # south, outer row
    row(voids0, 'x', SO - 4864, -1, WO + 2048, EO - 2048)         # south, inner row (staggered)
    row(voids0, 'y', WO + 1536, 1, 5632, SO - 1024)               # west, outer
    row(voids0, 'y', WO + 4864, 1, 6144, SO - 2048)               # west, inner
    row(voids0, 'y', EO - 1536, -1, ANNEX_Y + 1024, SO - 1024)    # east (seen only far off, from the laundromat)
    row(voids3, 'x', YN3 + 1536, 1, XW3 + 1024, EO3 - 1024)       # north of the roof, outer
    row(voids3, 'x', YN3 + 4864, 1, XW3 + 2048, EO3 - 2048)       # north, inner
    row(voids3, 'y', EO3 - 1536, -1, YN3 + 1024, YS3 - 1024)      # east of the roof
    # (NEAR-176) three masses in the west void's nook north of the NW blocks, 22-25k north-west of the
    # laundromat's roof: from up there they stand in the gap between the office and the mall, where the fog
    # leaves them as silhouettes (placed after the rows, shades fixed: the rows' random draws stay as they were)
    for (r, h, pic, shade) in ((rect(-12800, 5120, -10752, 7424), 69632, 3394, 12),
                               (rect(-9984, 5376, -8704, 7680), 61440, 764, 13),
                               (rect(-15104, 5120, -13824, 7168), 57344, 3396, 11)):
        assert inside(r, voids0) is not None and guard_ok(r) and free(r, 768), r
        mass(inside(r, voids0), r, h, pic, (1024, 1152), shade, 'mass')
    # (round 5, RING-185) the base of the skyline: a continuous row of closed blocks along each void's outer edge,
    # 65536-131072 high (lower than the towers in front of it), so no gap between towers shows the void's dark
    # wall and floor; blocks that would break the distance guard are left out (the far corners).  Its own random
    # stream: the rows above keep their draws
    rb = random.Random(5005)

    def base_row(vs, axis, lo, hi, a, b):
        t = lo
        while t < hi:
            w = min(rb.choice((1024, 1536, 2048, 2560, 3072)), hi - t)
            if w < 512:
                break
            r = rect(t, a, t + w, b) if axis == 'x' else rect(a, t, b, t + w)
            v = inside(r, vs, margin=64)
            if v is not None and guard_ok(r):
                pic, units = RING_FACES[rb.randrange(len(RING_FACES))]
                mass(v, r, rb.randrange(65536, 135168, 4096), pic, units, rb.randrange(16, 21), 'ring_base')
            t += w
    # (each band 128 inside the void's outer edge and the pieces' joins: a block on a piece's edge has no container)
    base_row(voids0, 'x', -15360 + 128, PARK_E - 128, SO - 1280, SO - 128)            # south
    base_row(voids0, 'x', WO + C0 + 128, -15360 - 128, SO - 1280, SO - 128)           # south, the west void's part
    base_row(voids0, 'y', 4608 + 128, SO - C0 - 128, WO + 128, WO + 1280)             # west
    base_row(voids0, 'y', ANNEX_Y + 128, SO - C0 - 128, EO - 1280, EO - 128)          # east
    base_row(voids3, 'x', XW3 + 128, EO3 - C3 - 128, YN3 + 128, YN3 + 1280)           # north of the roof
    base_row(voids3, 'y', YN3 + C3 + 128, -11904 - 128, EO3 - 1280, EO3 - 128)        # east of the roof (north piece)
    base_row(voids3, 'y', -11904 + 128, YS3 - 128, EO3 - 1280, EO3 - 128)             # east of the roof
    # (round 6) round the mall's roof, west and north-west: the base row along the new edges, masses before it
    base_row(voids0, 'y', RN + 128, 4608 - 128, WO + 128, WO + 1280)                  # west, north of voids0's
    base_row(voids3, 'x', WO + CW + 128, XW3 - 128, YN3 + 128, YN3 + 1280)            # north, its west part
    for (r, h, pic, shade) in ((rect(-13312, -9216, -10240, -6144), 122880, 763, 12),
                               (rect(-14848, -2560, -11776, 512), 131072, 3396, 13),
                               (rect(-20480, -8704, -17408, -5120), 139264, 764, 14),
                               (rect(-20992, -1024, -17920, 2560), 126976, 3395, 13),
                               (rect(-12288, -17920, -9216, -14848), 126976, 3394, 12),
                               (rect(-4096, -18432, -1024, -15360), 135168, 857, 13),
                               (rect(1536, -17920, 4608, -14848), 118784, 3397, 12)):
        v = inside(r, voids0 + voids3)
        if v is not None and guard_ok(r) and free(r, 768):
            mass(v, r, h, pic, (1024, 1152), shade, 'mass')
        else:
            m.notes.append('ring: round 6 mass %s left out (outside a void, past the guard or crowded)' % (r[0],))
    # beacons: on the face toward the mall of the tallest towers, 2048 under the top
    bx, by = fit(BEACON_RED, 320)
    for (layer, n) in ((0, 4), (3, 3)):
        mine = sorted((t for t in towers if t[0].layer == layer), key=lambda t: -t[1])[:n]
        for (s, h, axis, sign) in mine:
            x0, y0, x1, y1 = s.outer[0][0], s.outer[0][1], s.outer[2][0], s.outer[2][1]
            if axis == 'x':          # a row along x: the face toward the mall is the north (void0) / south one
                x, y, a = (x0 + x1) // 2, (y0 - 16 if sign < 0 else y1 + 16), (1536 if sign < 0 else 512)
            else:
                x, y, a = (x1 + 16 if sign > 0 else x0 - 16), (y0 + y1) // 2, (0 if sign > 0 else 1024)
            m.sprite(x, y, BEACON_RED, z=-h + 2048, ang=a, xrepeat=bx, yrepeat=by, cstat=S_WALL | S_NOSHADE,
                     shade=-1, layer=layer)
    ring_guard(m, hull)
    return voids0 + voids3


def _subdiv_loop(pts, n=4096):
    """The loop's vertices plus extra ones so no edge passes n; the edges are axis-aligned or 45 degree, their ends
    on a 256 grid, and so are the new vertices."""
    out = []
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        units = max(abs(dx), abs(dy)) // 256
        k = max(1, int(math.ceil(math.hypot(dx, dy) / float(n))))
        for j in range(k):
            u = int(round(j * units / float(k)))
            out.append((a[0] + dx * u // units, a[1] + dy * u // units) if units else a)
    return out


def garage(m, gv, trench):
    """Garage level B1 under the plaza and the lot: a stair down from the vestibule, the lift lobby, the
    security office (blue keycard), parking bays, and the exit ramp's gate (switch inside).  The annex parts
    (stair, lobby, office, the ramp portal) are layer 0, nothing is above them; the parking hall under the
    lot is layer 2."""
    # (round 6: the level twice as high; the picture 128 x 128 now, 5b's band in its lower half and bare damp
    # concrete over it, so the band keeps its size and place and the texels theirs)
    gwall = W(GARAGE_WALL_B1, units=(2048, 1792), cstat=W_ALIGNBOTTOM, shade=14)
    conc = W(CONC_WALL, units=1024, shade=12)

    # stair from the vestibule's east wall down to the lobby (round 6b, play-test report 3: one flat ceiling, the
    # vestibule's, over the flight, the side walls one surface, the ROM's riser strip; the ceiling stepped down
    # with the treads before, each step's wall beginning the concrete again)
    flight(m, (HALL_E, 9984), (7680, 9984), 1024, B1 // 15, B1, 15, ceil=GC, floor_tex=T.CONCRETE,
           ceil_tex=CEIL_CONC, riser=W(ROM_RISER, units=(1024, 128), shade=10), wall=conc, name='garage_stair')
    wsprite(m, HALL_E - 8, 9216 + 160, 1024, EXIT_SIGN, z=-19456, xr=24, yr=24)    # (seen coming back up)
    # lift lobby (lifts out of order).  Its ceiling is as high as the stair's foot: a lower one stopped players
    # coming down (on the last step the eye still sits a step up, and the lobby's ceiling was 59 units too low)
    lob = m.sector(rect(7680, 8960, 9728, 10688), Surface(B1, picnum=GARAGE_FLOOR, shade=10),
                   Surface(B1C, picnum=CEIL, shade=10), wall=W(CONC_WALL, units=1024, shade=10),
                   walls={0: W(SHUTTER, units=(1024, 1024), shade=8)}, name='b1_lobby')
    ceiling_light(m, 8448, 9600, B1C, B1, GARAGE_FLOOR, shade=-4, floor_shade=8)
    # its south side onto the parking hall: a glass front (breakable panes) round an open doorway, ELEVATORS above
    DOOR_TOP = B1 + kz(-11520)
    OFFC = B1 + kz(-12288)             # the security office's ceiling (round 5b: 4096, 12288 over its floor)
    for (x1, x2) in ((7744, 8128), (9280, 9664)):
        glazed(m, rect(x1, 10688, x2, 10752), sill_z=B1 - 128, top_z=DOOR_TOP, wall=W(TRIM, units=512),
               sill_tex=TRIM, top_tex=TRIM, name='b1_lobby_glass')
    lob_door = m.sector(rect(8192, 10688, 9216, 10752), Surface(B1, picnum=GARAGE_FLOOR, shade=10),
                        Surface(DOOR_TOP, picnum=TRIM, shade=8), wall=W(TRIM, units=512), name='b1_lobby_door')
    wsprite(m, 8704, 8960 + 8, 512, OUT_OF_ORDER, z=B1 - 5120, xr=24, yr=24)
    machine(m, rect(7680, 9104, 7776, 9424), 320, B1, B1C, COLA_MACHINE, ceil_pic=CEIL, shade=8, name='b1_cola_machine')
    wsprite(m, 9728 - 8, 10496, 1024, SIGN_SECURITY, z=B1 - 8704, xr=16, yr=16, shade=-6)
    # security office: monitors, desk, lockers, the blue card; two guards
    sd = fdoor(m, rect(9728, 9472, 9792, 10240), floor_z=B1, tex=SERVICE_DOOR, name='security_door')
    # (round 5b, MEA-238: the lockers a bank 1056 x 192 floor to ceiling, a notch in the east wall (no portals);
    # three wall sprites before.  The second light 128 west, clear of it)
    office = m.sector([(9792, 8960), (12288, 8960), (12288, 9168), (12096, 9168), (12096, 10224), (12288, 10224),
                       (12288, 10688), (9792, 10688)], Surface(B1, picnum=TILE_FLOOR, shade=4),
                      Surface(OFFC, picnum=CEIL, shade=4), wall=W(PLASTER, units=1024, shade=6), name='security_office')
    lk_w = W(LOCKER, units=(1056, 768), cstat=W_ALIGNBOTTOM, shade=4)
    for (a, b) in (((12288, 9168), (12096, 9168)), ((12096, 9168), (12096, 10224)), ((12096, 10224), (12288, 10224))):
        office.set_wall(a, b, lk_w)
    for nb in (lob, office):
        m.style_between(nb, sd, W(SERVICE_DOOR, units=(384, 768)))
    ceiling_light(m, 10048, 10048, OFFC, B1, TILE_FLOOR, shade=-8, floor_shade=4)
    ceiling_light(m, 11520, 9216, OFFC, B1, TILE_FLOOR, shade=-8, floor_shade=4)
    glazed(m, rect(10240, 10688, 11776, 10752), sill_z=B1 - 3072, top_z=B1 + kz(-11264), wall=W(TRIM, units=512),
           sill_tex=TRIM, top_tex=TRIM, name='security_window')
    # (round 5b, FIX-201: every raised counter shows its front through facing=; its own walls face into the
    # block, and Build never draws those, so the room's wall showed instead)
    sd_w = W(SEC_DESK, units=(1024, 192), cstat=W_ALIGNBOTTOM)
    m.sector(rect(10496, 9472, 11520, 9984), Surface(B1 - 3072, picnum=KIOSK_WOOD, shade=4),
             Surface(OFFC, picnum=CEIL, shade=4), wall=sd_w, facing=sd_w, name='security_desk')
    xr, yr = fit(CCTV, 1152)
    # (round 5: every screen dead; round 5b, FIX-202: shade 1, as the texture carries the darkness: at 10 it stacked
    # a second darkening and the bank read as a black slab)
    wsprite(m, 11008, 8960 + 8, 512, CCTV, z=B1 - 4096, xr=xr, yr=yr, shade=1)
    # the working monitor on the desk: use it to watch the mall's cameras (each use: the next camera).  Tall enough
    # to reach eye height: while you watch a camera, 'use' looks for the monitor at the eye only (no lower retries),
    # and a shorter screen ends the camera tour after the first camera
    m.sprite(10560, 9560, VIEWSCREEN, z=B1 - 3072, ang=1024, cstat=S_WALL | S_ONESIDED, hitag=CAM_GROUP, xrepeat=18,
             yrepeat=18, layer=0)
    wsprite(m, 9792 + 8, 9216, 0, NO_LOITERING, z=B1 - 7168, xr=16, yr=16)
    item(m, 11008, 9728, T.ACCESSCARD, z=B1 - 3072, layer=0)                     # blue
    m.sprite(10688, 9600, DONUT_BOX, z=B1 - 3072, xrepeat=16, yrepeat=16, layer=0)
    m.sprite(11330, 9620, DESKPHONE, z=B1 - 3072, xrepeat=24, yrepeat=24, ang=512, layer=0)
    m.sprite(11380, 9860, COFFEE_MUG, z=B1 - 3072, xrepeat=20, yrepeat=20, layer=0)
    m.sprite(9984, 9088, COFFEE_MACHINE, z=B1, xrepeat=28, yrepeat=28, ang=512, layer=0)
    xr, yr = fit(BRIEFCASE, 224)                            # Pulp Fiction
    m.sprite(10720, 9880, BRIEFCASE, z=B1 - 3072, xrepeat=xr, yrepeat=yr, layer=0)     # (round 3, TEX-122: no glow)
    enemy(m, 10560, 10304, T.PIGCOP, ang=1024, layer=0)
    enemy(m, 11904, 9344, T.PIGCOP, ang=1024, layer=0)
    item(m, 12032, 10432, T.SHOTGUNAMMO, layer=0)

    # parking hall (layer 2): pillars on the row fronts, bays, lights.  (Round 6b, play-test report 4: "make the
    # garage 2-3 times bigger, keeping its height": its two rows and the lane carried on west under the plaza and
    # the lot to the lot's west edge, 2.1 times the floor; not south, under the street, which widen_street stretches
    # at the end of the build, cars and pillars with it.  The fallout shelter, a secret behind the old west wall,
    # is now a concrete block standing in the hall, 128 of concrete round it, its cracked face still toward the old
    # hall.  The pillars a grid of six columns, sections A to F west to east, their letter on the lane faces only)
    GW = EXT_W                                         # the hall's west wall now (the lot's west edge)
    BLOCK = rect(1088, 13824, 2688, 15424)             # the shelter's block (64 clear of the south row's bays)
    COLS = (-5376, -2816, -256, 4864, 7424, 10240)     # pillar columns (west edges): sections A..F
    SECTION = dict(zip(COLS, (PILLAR_A, PILLAR_B, PILLAR_C, PILLAR_D, PILLAR_E, PILLAR_F)))
    pillars = [rect(x, y, x + 256, y + 256) for x in COLS for y in (12800, 15104)]
    b1 = m.sector(rect(GW, 10752, TRENCH_X, 17408), Surface(B1, picnum=GARAGE_FLOOR, shade=16),
                  Surface(B1C, picnum=GARAGE_CEIL, shade=18), wall=gwall, holes=pillars + [BLOCK], layer=2,
                  name='garage_b1')
    bay_f, bay_c = Surface(B1, picnum=GARAGE_LINE, shade=16), Surface(B1C, picnum=GARAGE_CEIL, shade=18)
    for r in (rect(GW, 10752, 7680, 12672), rect(9728, 10752, TRENCH_X, 12672), rect(GW, 15488, 1024, 17408),
              rect(2688, 15488, TRENCH_X, 17408)):
        m.sector(r, bay_f, bay_c, wall=gwall, layer=2, name='b1_bays')
    # pillars (round 6b, report 12): one picture up the whole height (it repeated its band and hazard foot twice),
    # the section letter and B1 on the faces toward the lane, the sides plain concrete and the hazard foot
    for p in pillars:
        lw = W(SECTION[p[0][0]], units=(256, 2048), cstat=W_ALIGNBOTTOM, shade=10)
        sw = W(PILLAR_PLAIN, units=(256, 2048), cstat=W_ALIGNBOTTOM, shade=10)
        for (a, b) in zip(p, p[1:] + p[:1]):
            b1.set_wall(a, b, lw if a[1] == b[1] else sw)
    m.style_between(b1, lob_door, W(CONC_WALL, units=1024, shade=10))
    xr, yr = fit(SIGN_ELEVATORS, 320)
    wsprite(m, 8704, 10752 + 8, 512, SIGN_ELEVATORS, z=DOOR_TOP - 96, xr=xr, yr=yr, shade=-6, layer=2)
    # EXIT signs on the lane faces of the north pillars (the ramp is east, through the north-east corner).  (Round
    # 6b, report 12: smaller, centred on the face over the section band, 1024 over the floor; at 224 wide near the
    # ceiling it read as crossing the pillar's corner)
    xr, yr = fit(SIGN_EXIT_G, 160)
    for x in COLS:
        wsprite(m, x + 128, 13056 + 8, 512, SIGN_EXIT_G, z=B1 - 16384, xr=xr, yr=yr, shade=-4, layer=2)
    # lights: a pool of light under each working one inside a softer halo, dark lanes between; the broken ones
    # flicker (SE 4, random lights) over a dark patch
    for (x, y, broken) in ((3584, 13824, False), (6144, 13824, False), (8704, 13824, True), (11264, 13824, False),
                           (8704, 11264, False), (5120, 16384, False), (10240, 16384, True),
                           (-6656, 13824, False), (-4096, 13824, True), (-1536, 13824, False), (-4608, 11264, False),
                           (-5632, 16384, False), (-2560, 16384, True)):
        fpic = GARAGE_LINE if (y > 15488 or (y < 12672 and not 7680 <= x < 9728)) else GARAGE_FLOOR
        if not broken:
            m.sector(rect(x - 384, y - 384, x + 896, y + 896), Surface(B1, picnum=fpic, shade=10),
                     Surface(B1C, picnum=GARAGE_CEIL, shade=14), layer=2, name='b1_light_halo')
        lit = ceiling_light(m, x, y, B1C, B1, fpic, pic=CEIL_LIGHT_BROKEN if broken else CEIL_LIGHT,
                            shade=20 if broken else -4, floor_shade=20 if broken else 4, layer=2)
        if broken:
            m.sprite(x + 256, y + 256, T.SECTOREFFECTOR, z=None, lotag=4, hitag=8, shade=-6, xrepeat=64, yrepeat=64,
                     sectnum=lit.index, layer=2)
    # cars in the bays (centred on the bays, x = 992 mod 1024; clear of the light pools), noses to the walls
    def b1_car(x, y, ang, **kw):
        kw.setdefault('shade', 10)
        return vehicle(m, x, y, ang, 2, L=1792, **kw)
    b1_car(4064, 11712, 1536, liv=R.livery(LIV_RED))
    b1_car(6112, 11712, 1536, liv=R.livery(LIV_FADED), roof_drop=1536, wheels={'fl': None}, nose_drop=384, shade=12)
    b1_car(11232, 11712, 1536, liv=R.livery(LIV_BLUE), wheels={'rr': 'flat'}, side_drop=192)
    b1_car(4064, 16448, 512, liv=R.livery(LIV_WHITE), wheels={'fl': None, 'fr': None}, nose_drop=1024, door='fr')
    b1_car(7136, 16448, 512, liv=R.livery(LIV_ROADSTER), kind='roadster', belt=5632, Wd=800, shade=8)
    b1_car(8160, 16448, 512, liv=R.livery(LIV_POLICE), lightbar=LIGHTBAR)
    b1_car(11264, 16448, 512, liv=R.livery(LIV_MALLCOP), lightbar=LIGHTBAR, wheels={'rl': 'flat'}, side_drop=-160)
    b1_car(12256, 16448, 512, liv=R.livery(LIV_BURNED), glass=CAR_INTERIOR_BURNED,
           wheels=dict(fl=None, fr=None, rl=None, rr=None), nose_drop=320, shade=16)
    # (round 6b) the west half: the rows carried on (the light pools kept clear)
    b1_car(-6176, 11712, 1536, liv=R.livery(LIV_BLUE), wheels={'rl': 'flat'}, side_drop=128)
    b1_car(-3104, 11712, 1536, liv=R.livery(LIV_BURNED), glass=CAR_INTERIOR_BURNED,
           wheels=dict(fl=None, fr=None, rl=None, rr=None), nose_drop=320, shade=16)
    b1_car(-32, 11712, 1536, liv=R.livery(LIV_FADED), roof_drop=1024, shade=12)
    b1_car(2016, 11712, 1536, liv=R.livery(LIV_WHITE))
    b1_car(-7200, 16448, 512, liv=R.livery(LIV_MALLCOP), lightbar=LIGHTBAR, wheels={'fl': None}, nose_drop=640)
    b1_car(-4128, 16448, 512, liv=R.livery(LIV_RED), wheels={'fr': 'flat'}, side_drop=-160)
    b1_car(-1056, 16448, 512, liv=R.livery(LIV_FADED), shade=12)
    # the red roadster in a reserved bay (Ferris Bueller: plate NRVOUS on its tail, seen from the lane)
    xr, yr = fit(SIGN_FRYE, 448)
    wsprite(m, 7136, 17408 - 8, 1536, SIGN_FRYE, z=B1 - 7424, xr=xr, yr=yr, shade=2, layer=2)
    for (x, y, a) in ((3328, 16256, 200), (11904, 11648, 900), (7936, 14720, 1500), (8448, 12032, 400),
                      (-5152, 11800, 700), (-2080, 16300, 1300), (-6176, 16500, 300), (992, 11600, 1800)):
        floor_sprite(m, x, y, OIL_STAIN, 28, 28, ang=a, layer=2, shade=8)
    for (x, y) in ((7000, 12100), (7300, 11800), (9536, 15680), (-2600, 12300), (-2300, 12500)):
        m.sprite(x, y, TRAFFIC_CONE, z=B1, xrepeat=20, yrepeat=20, cstat=CONE_CSTAT, layer=2)
    for (x, y, a) in ((5600, 14200, 300), (9800, 13300, 1100), (3400, 15100, 700), (-5600, 14300, 900),
                      (-800, 13400, 200)):
        floor_sprite(m, x, y, PUDDLE, 48, 40, ang=a, layer=2, shade=8)
    for x in (-6144, -3072, 512, 4096, 7168, 10752):
        floor_sprite(m, x, 14080, GARAGE_ARROW, 40, 40, ang=0, layer=2, shade=6)
    vox(m, -3600, 14900, VOX_CART_DOWN, ang=700, layer=2)
    # painted bay numbers at the mouth of each bay (the bays lie between the floor's lines, x = 480 mod 1024),
    # read from the lane: 01-08 along the north rows, 09-18 along the south row.  Just clear of a parked car's
    # tail (a 1792 car ends 896 from its centre)
    bays = [(x, 11712 + 896 + 104, 1536) for x in (3040, 4064, 5088, 6112, 7136, 10208, 11232, 12256)]
    bays += [(3040 + 1024 * i, 16448 - 896 - 104, 512) for i in range(10)]
    for i, (x, y, a) in enumerate(bays):
        floor_sprite(m, x, y, BAY_NUM + i, 24, 22, ang=a, layer=2, shade=10)
    # (round 6b) the west half: 19-28 along the north row, 29-36 along the south row (tiles BAY_NUM2..)
    bays2 = [(x, 11712 + 896 + 104, 1536) for x in range(-7200, 2688 - 448, 1024)]
    bays2 += [(x, 16448 - 896 - 104, 512) for x in range(-7200, 1024 - 448, 1024)]
    for i, (x, y, a) in enumerate(bays2):
        floor_sprite(m, x, y, BAY_NUM2 + i, 24, 22, ang=a, layer=2, shade=10)
    assert len(bays2) == 18, len(bays2)
    wsprite(m, GW + 8, 13824, 0, T.FIREEXT, z=B1 - 4096, xr=32, yr=32, layer=2)
    wsprite(m, BLOCK[0][0] - 8, 14592, 1024, NO_LOITERING, z=B1 - 7168, xr=20, yr=20, layer=2)
    ambient(m, -3072, 13824, SND_HUM, 6000, layer=2)
    wsprite(m, 2688 + 8, 14080, 0, T.FIREEXT, z=B1 - 4096, xr=32, yr=32, layer=2)   # (the block's face; 6b)
    # set piece: an old fallout shelter behind the west wall.  The wall there is cracked and a gas canister stands
    # by it: a pipe bomb or a rocket at the crack, or a shot at the canister, blows the wall in (SE 13, C-9
    # explosive: the game shuts the breach sector at the start, the blast opens it).  A secret
    breach = m.sector(rect(2560, 14336, 2688, 14976), Surface(B1, picnum=T.CONCRETE, shade=18),
                      Surface(B1 + kz(-11264), picnum=CEIL_CONC, shade=18), wall=W(CONC_WALL, units=1024, shade=16),
                      layer=2, name='shelter_breach')
    shelter = m.sector(rect(1152, 13952, 2560, 15360), Surface(B1, picnum=T.CONCRETE, shade=20),
                       Surface(B1 + kz(-12288), picnum=CEIL_CONC, shade=20), wall=W(CONC_WALL, units=1024, shade=18),
                       layer=2, name='fallout_shelter')
    secret(shelter)
    m.style_between(b1, breach, gwall)
    m.sprite(2624, 14656, T.SECTOREFFECTOR, z=B1, lotag=13, hitag=BREACH, xrepeat=64, yrepeat=64,
             sectnum=breach.index, layer=2)
    wsprite(m, 2688 + 8, 14656, 0, T.CRACK1, z=B1 - 512, xr=44, yr=44, hitag=BREACH, layer=2)
    m.sprite(2950, 14200, T.SEENINE, z=B1, xrepeat=26, yrepeat=26, hitag=BREACH, layer=2)
    ceiling_light(m, 1536, 14464, B1 + kz(-12288), B1, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=14, floor_shade=18,
                  size=384, layer=2)
    wsprite(m, 1152 + 8, 14656, 0, FALLOUT_SIGN, z=B1 - 4608, xr=24, yr=24, shade=4, layer=2)
    for (x, y) in ((1400, 15100), (1400, 14200)):
        m.sprite(x, y, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=16, layer=2)
    item(m, 1900, 14400, T.SHIELD, layer=2)
    item(m, 1900, 14900, T.HBOMBAMMO, layer=2)
    item(m, 2250, 14656, T.FIRSTAID, layer=2)
    camera(m, 2944, 11008, B1C, 256, CAM_GROUP, sweep=200, tilt=-36, layer=2)
    ambient(m, 8192, 13824, SND_HUM, 6000, layer=2)
    wsprite(m, GW + 8, 16000, 0, NO_LOITERING, z=B1 - 7168, xr=20, yr=20, layer=2)    # (the west wall; 6b)
    enemy(m, 5632, 13824, T.LIZTROOP, ang=1536, layer=2)
    # (round 6b: two of the hall's four moved into its new west half, so it is not empty; were at 10752, 14336 and
    # 8192, 15104)
    enemy(m, -4096, 14336, T.LIZTROOP, ang=0, layer=2)
    enemy(m, -1280, 12928, T.PIGCOP, ang=0, layer=2)
    enemy(m, 12032, 12416, T.LIZMAN, ang=1024, layer=2)
    item(m, 11648, 17152, T.SHIELD, layer=2)                      # (between the squad car and the wreck)
    item(m, 3200, 11200, T.FIRSTAID, layer=2)
    item(m, 7936, 13824, T.AMMO, layer=2)
    item(m, 3200, 17000, T.HEAVYHBOMB, layer=2)

    # the exit ramp's portal and gate (opened by a switch beside it, inside)
    # (round 5b, MEA-238: the pay station built into a concrete column, a notch 192 x 128 in the east wall, floor to
    # ceiling (no portals); a wall sprite before)
    nub = m.sector([(TRENCH_X, 10752), (EXT_E, 10752), (EXT_E, 10912), (EXT_E - 128, 10912), (EXT_E - 128, 11104),
                    (EXT_E, 11104), (EXT_E, ANNEX_Y), (TRENCH_X, ANNEX_Y)], Surface(B1, picnum=GARAGE_LINE, shade=10),
                   Surface(B1C, picnum=GARAGE_CEIL, shade=12), wall=conc, name='ramp_portal')
    nub.set_wall((EXT_E - 128, 10912), (EXT_E - 128, 11104),
                 W(PAY_STATION_COL, units=(192, (B1 - B1C) // 16), cstat=W_ALIGNBOTTOM, shade=2, restart=True))
    ch = new_channel()
    gate = door(m, rect(TRENCH_X, ANNEX_Y, EXT_E, ANNEX_Y + 128), floor_z=B1, tex=SHUTTER, channel=ch, autoclose=None,
                speed=96, name='garage_gate')
    for nb in m.sectors:
        if nb is nub or nb.name == 'gate_header':
            m.style_between(nb, gate, W(SHUTTER, units=(768, 768)))
    # (round 6: its ends, the track up the trench's sides to the lot, 2304 high with the deeper B1: 512 a repeat, not
    # square texels from the 128 of the door's depth)
    for (a, b) in (((TRENCH_X, ANNEX_Y), (TRENCH_X, ANNEX_Y + 128)), ((EXT_E, ANNEX_Y), (EXT_E, ANNEX_Y + 128))):
        gate.set_wall(a, b, W(T.DOORTRACK, units=(128, 512), cstat=W_ALIGNBOTTOM))
    # (round 6b, play-test report 11: "this button is very big"; it sat on the red B1 band and hid its 1 and arrow.
    # Now on the ramp portal's plain concrete beside the gate, at the ROM's own smaller size for this tile: its 36
    # DIPSWITCHes are 32 (256 x 256, 19 of them, the size it had) or 24 (192, 12); the middle 512 over the floor,
    # the ROM switches' median)
    switch(m, (TRENCH_X, 10752), (EXT_E, 10752), ch, z=B1 - 6656, picnum=T.DIPSWITCH, t=256.0 / (EXT_E - TRENCH_X),
           xrepeat=24, yrepeat=24, layer=0)
    wsprite(m, 13568, 10752 + 8, 512, GARAGE_ARROW, z=B1 - 6144, xr=20, yr=20, layer=0)    # (round 6: 320, not 640)
    return b1, office


# ---------------------------------------------------------------------------------------- light pass (overhaul 1.4)
# DN64 brightness = (28 - shade) * 9 / 256, and a negative shade is full bright with no distance fade, so only
# emissive things keep one: the working light tiles and the skylight glass, and in the arcade (the one shop with
# power left, the level's one deliberate working light) its neon and the attract screen; the security monitors (B1).
# (round 2b: the OPEN neon, the exit signs and the cinema screen went dark: brief 1.3, nothing else powered.)  Indoors the
# pass decides every shade (round 2b, brief 1.4 as corrected; it used to keep the darker of its value and the
# builder's, which left the shops 16-22): the atrium and the corridors 10, the shops 12, the arcades 8, back rooms
# 16 (14 where an enemy stands), the auditorium 16 until its lights are switched on, dead corners 16 and pools 2 on the floor (4 for
# what stands in them).  Darkness comes from the pools and the dead corners, not from dimming everything.  Walls and
# wall sprites take their zone plus a fake directional light (faces looking north +0, east / west +4, south +8), 4
# less within POOL_R of a pool and 16 or more within DEAD_R of a dead corner; the tops of props 4 less than their
# zone, the floor under the skylight 2 less, ceilings 4 more (the light falls on the floor).  Outdoors the ground 10, prop tops 6 and every ceiling (parallax: what face and floor sprites take there)
# equal to its floor; walls there keep their own shade where it is darker.  Garage B1 (layer 2), the flickering
# sectors (SE 4) and the dark recesses above holes in the drop ceiling keep their own shades.
EMISSIVE = {CEIL_LIGHT, DECO_LIGHT, FIXTURE, TUBE_BROKEN, SKY_GLASS, SKY_BROKEN}
EMISSIVE_SPRITES = EMISSIVE | {SIGN_ARCADE_NEON, SIGN_GAME_OVER, CCTV, LAMP_LENS, BEACON_RED}   # (r4: the lit lenses)
POOL_LIGHTS = {CEIL_LIGHT, DECO_LIGHT, FIXTURE, TUBE_BROKEN}
Z_LIT, Z_SHOP, Z_ARCADE, Z_BACK, Z_BACK_ENEMY, Z_DIM, Z_DEAD, Z_POOL, Z_POOL_FLOOR, Z_CEIL =     11, 12, 8, 16, 14, 16, 16, 4, 2, 4
POOL_R, DEAD_R = 1152, 1024
# tiles whose picture is much darker than their neighbours' (near-black tile, rust-brown pillar): the light pass
# lifts them by this many shade steps so they read at the room's level instead of as a void (INT-70, INT-68)
# (and a negative lift darkens one much paler than the rest: PET PANIC's water-damaged plaster, round 3, GAM-92)
DARK_TILE_LIFT = {FC_WALL: 10, MENU_PIZZA: 4, MENU_TACO: 4, CANDY_FACE: 6, CANDY_JARS: 4, WALL_PET: -8,
                  CONCESSION: 6, POPCORN: 6, PALM_CROWN: 4, PALM_SKIRT: 2,      # (round 4: FIX-141, FIX-142; walls and
                  PLANTER_SIDE: 4, BARK: 3}   # (round 5b: ATR-215 the planters' fronts at L 24, ATR-213 the trunk)
# wall sprites alike).  ROOM_WALL_LIFT: every wall of one sector (the concession's back wall faces south, +8)
ROOM_WALL_LIFT = {'concession': 6}
# (round 5b, ATR-215 / INT-77) the food court's floor 3 darker than its zone: it was the level's brightest surface
ROOM_FLOOR_EXTRA = {'food_court': 3, 'fc_skylight': 3}
Z_ARCADE_CEIL = 9           # (round 4, FIX-140) GAME OVER's and ZAP ZONE's ceilings: zone + 9, the floor + 9
# rooms whose materials are much lighter (KICKZ's pale plaster, BRANDT'S white fixtures) or darker (the cinema's
# burgundy) than the rest: their zone shade, so their spot shots land in the brief's 32-55 (1.4)
ROOM_Z = {'kickz': 12, 'brandts': 14, 'cinema_lobby': 8, 'food_court': 12, 'underpass': 10,
          'tunnel_bay': 12, 'tunnel_dark': 24,
          'pizza_kitchen': 12, 'taco_kitchen': 12, 'burger_kitchen': 12}
# (round 4, EXT-147: the deeper tunnel's bays and its far end; round 5, NEAR-177: the underpass, bays and far end
# were 22 / 25 / 28, which crushed every face to black; INT-70: the recessed kitchens; round 5b, EXT-228: the
# underpass 10 and the bays 12, their ceilings built at 18, under the recess test's 20, so the pass reaches them
# too: the lid was a kept 24, and the pool's ceiling a pale slab in it)
PUBLIC = ('sky_', 'arcade_', 'gallery', 'deck', 'hall', 'escalator', 'landing', 'entrance', 'wind_lobby', 'bay',
          'food_court', 'balcony', 'corridor', 'skylight', 'fc_', 'cinema_lobby')
ARCADES = ('game_over', 'zap_zone')         # (the one shop with power left: its neon and one attract screen)
# (round 5b, FIX-203) ZAP ZONE's ceiling 4 more (room and pool, 17 to 21): CEIL 22010 still read 10 L over its
# carpet; per room, as Z_ARCADE_CEIL is GAME OVER's too
ARCADE_CEIL_EXTRA = {'zap_zone': 4}


def arcade_ceil(name):
    return Z_ARCADE_CEIL - Z_CEIL + ARCADE_CEIL_EXTRA.get(name, 0)
BACK = ('stock', 'closet', 'back', 'maintenance', 'tunnel', 'freight', 'restroom', 'wc_', 'kitchen', 'shelter',
        'stash', 'hole', 'breach', 'stair', 'security_office', 'garage_vest')
DIM = ('auditorium', 'seat_row', 'stage')
# (room, layer, where it should be, kind, half size): a pool in every shop (under a hole in the roof or by the
# broken shop window), one round the broken skylight panel, and dead corners at the ends of the corridors
LIGHT_SPOTS = [
    # (GAME OVER: the two fixtures still lit over the LIZTROOP and the PIGCOP)
    ('sugar_rush', 0, (-2900, -8700), 'pool', 448),       # under the hole in the roof by the counter
    ('spin_city', 0, (-5700, 600), 'pool', 512),          # (round 6b: was at -5900, 200, now OPTICS's wall)
    ('iron_pump', 0, (-6000, -5700), 'pool', 512),
    ('ammo_depot', 0, (6200, -1600), 'pool', 512),
    ('byte_shack', 0, (3400, -9200), 'pool', 448),
    ('kickz', 0, (6200, 6600), 'pool', 512),
    ('megavolt', 0, (-4900, 5900), 'pool', 512),
    ('toy_bunker', 1, (-6000, -1800), 'pool', 512),
    ('video_vault', 1, (-6000, -5700), 'pool', 512),
    ('brandts', 1, (6200, -2900), 'pool', 512),
    ('pet_panic', 1, (5800, 1500), 'pool', 448),         # (round 3, GAM-92: off the south wall)
    ('cinema_lobby', 1, (6200, -6200), 'pool', 512),
    ('sky_w2', 0, (-1792, 896), 'pool', 768, dict(ceil=lambda a, b: gable(a, b, SKY_GLASS), first_wall=3)),
    ('arcade_n', 0, (-4000, -6880), 'dead_corner', 384),
    ('arcade_n', 0, (4000, -6880), 'dead_corner', 384),
    ('hall', 0, (-3000, 8600), 'dead_corner', 384),
    ('hall', 0, (4000, 8600), 'dead_corner', 384),
]
# (round 3, SHP-103 / GAM-98) the shops' ceilings, set after their pools: (room, layer): [(kind, centre wanted)];
# each piece goes in the clear spot nearest its centre (ceiling_piece); the one lit fixture is over the pool
SHOP_CEILINGS = {
    ('spin_city', 0): [('fixture', (-6016, -1824)), ('fixture', (-6176, 3488)), ('tube', (-6016, 1632)),
                       ('gap', (-5376, 3328)), ('gap', (-5400, -3000))],
    ('toy_bunker', 1): [('fixture', (-5600, -600)), ('tube', (-6656, -3200))],      # (its gondolas fill the plan)
    ('iron_pump', 0): [('fixture', (-6144, -6656)), ('tube', (-5376, -4608)), ('gap', (-5300, -7100))],
    ('video_vault', 1): [('tube', (-6400, -6912)), ('fixture', (-5184, -4864))],
    ('ammo_depot', 0): [('fixture', (5472, -3616)), ('tube', (6368, -2592)), ('fixture', (6368, 480)),
                        ('gap', (5400, 900)), ('gap', (5300, -3600))],
    ('brandts', 1): [('fixture', (5888, -3840)), ('tube', (6912, -2048)), ('gap', (6912, -2816))],
    ('pet_panic', 1): [('tube', (5632, -128)), ('fixture', (7000, 2000)), ('gap', (7000, 0))],
    ('byte_shack', 0): [('tube', (4064, -8160))],                    # (no clear 512 square for a missing tile)
    ('kickz', 0): [('fixture', (6912, 7424)), ('gap', (7000, 6000)), ('tube', (5300, 8000))],
    ('sugar_rush', 0): [('fixture', (-3200, -10432))],
}
SHOP_DEBRIS = (4439, 4395, 1031, 1032, 1033, 3885, LITTER_PAPER, LITTER_CANS)   # (ROM by number, and our litter)
# (room, tile, how many, width, (x, y, within), upright): SPIN CITY's sleeves, VIDEO VAULT's tapes, BRANDT'S clothes
# by its fallen rack, KICKZ's shoes (and the looted walls in the shops' code)
SHOP_TOUCHES = [
    (('spin_city', 0), FLOOR_LP, 4, 256, (-6000, 1000, 1400), False),   # (round 6b: OPTICS now at -5900, -400)
    (('video_vault', 1), FLOOR_VHS, 4, 192, (-6000, -5000, 1200), False),
    (('brandts', 1), CLOTHES_PILE, 2, 320, (6050, -2560, 800), True),
    (('kickz', 0), FLOOR_SHOES, 3, 224, (6200, 6600, 1200), False),
    (('ammo_depot', 0), 3885, 3, 256, (5500, -3000, 700), False),        # (round 4, FIX-143: in its shot's view)
    (('video_vault', 1), FLOOR_VHS, 3, 192, (-5900, -5600, 700), False),
]
EXT_GROUND = {'plaza', 'garden', 'parking_lot', 'parking_bays', 'sidewalk_near', 'sidewalk_far', 'road', 'garage_ramp',
              'hedge_gap', 'alley', 'lot_island', 'flower_bed', 'roof', 'roof_lower', 'fountain_pool'}
ENEMIES = {T.DRONE, T.LIZMAN, T.LIZTROOP, T.OCTABRAIN, T.PIGCOP}
S_NOSHADE = 2048          # sprite cstat: a face or floor sprite keeps its own shade (else it takes the sector's)


def light_spot(m, room, prefer, kind='pool', max_half=640, search=1600, margin=64, aspect=1.0, ceil=None, empty=False,
               core=None, **kw):
    """A square inner sector of room (aspect: its width / depth), with the room's own floor and ceiling so its
    outline does not show, that the light pass lights as a pool (kind 'pool': under a hole in the roof, a broken
    shop window or the one working light) or leaves dark (kind 'dead_corner').  It goes where the biggest square
    clear of every other outline (it may hold whole props) fits within search of prefer, nearer prefer first.  ceil:
    a function (x1, x2) -> the ceiling Surface where the room's is sloped (with first_wall=).  empty: nothing may
    stand in it either; core (w, d): nothing in a w x d rectangle (and 32 round it) at its middle, where its light
    goes."""
    def bb(pts):
        return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    rb = bb(room.outer)
    others = []
    for s in m.sectors:
        if s is room or s.layer != room.layer or s.area >= room.area:
            continue
        b = bb(s.outer)
        if b[2] > rb[0] and b[0] < rb[2] and b[3] > rb[1] and b[1] < rb[3]:
            others.append(b)

    def clear(x0, y0, x1, y1):
        e = (x0 - margin, y0 - margin, x1 + margin, y1 + margin)
        if any(G.point_in_polygon(c, room.outer) != 1 for c in ((e[0], e[1]), (e[2], e[1]), (e[2], e[3]), (e[0], e[3]))):
            return False
        if any(e[0] <= p[0] <= e[2] and e[1] <= p[1] <= e[3] for p in room.outer):
            return False
        for b in others:
            if b[2] <= x0 - 32 or b[0] >= x1 + 32 or b[3] <= y0 - 32 or b[1] >= y1 + 32:
                continue                                    # apart
            if not empty and b[0] >= x0 + 32 and b[2] <= x1 - 32 and b[1] >= y0 + 32 and b[3] <= y1 - 32:
                continue                                    # inside: it stands in the patch
            return False
        if core:
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            k = (cx - core[0] // 2 - 32, cy - core[1] // 2 - 32, cx + core[0] // 2 + 32, cy + core[1] // 2 + 32)
            if any(b[2] > k[0] and b[0] < k[2] and b[3] > k[1] and b[1] < k[3] for b in others):
                return False
        return True

    best = None
    px, py = prefer
    for gx in range(int(px) - search, int(px) + search + 1, 128):
        for gy in range(int(py) - search, int(py) + search + 1, 128):
            d2 = (gx - px) ** 2 + (gy - py) ** 2
            if d2 > search * search:
                continue
            for h in range(max_half, 255, -64):
                hx, hy = int(h * aspect) // 64 * 64, h
                if core and 2 * min(hx, hy) < max(core) + 128:
                    break
                if best is not None and h * h - d2 / 4.0 <= best[0]:
                    break
                if clear(gx - hx, gy - hy, gx + hx, gy + hy):
                    best = (h * h - d2 / 4.0, (gx - hx, gy - hy, gx + hx, gy + hy))
                    break
    if best is None:
        if not core:                # (with a core the caller tries again without one)
            m.notes.append('light_spot: no room for a %s in %s near %s' % (kind, room.name, prefer))
        return None
    x0, y0, x1, y1 = best[1]
    return m.sector(rect(x0, y0, x1, y1), room.floor.copy(), ceil(x0, x1) if ceil else room.ceil.copy(), name=kind,
                    layer=room.layer, **kw)


def _bbox(pts):
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


def clear_spot(m, box, want, w, d, search=1024, margin=64, grid=64):
    """(x0, y0) of the w x d rectangle nearest centre want that lies, margin and all, inside sector box and clear of
    every other sector of box's layer smaller than box (None if none does within search); its corner on a grid
    (512: one tile of the drop ceiling)."""
    bb = _bbox(box.outer)
    others = []
    for s in m.sectors:
        if s is box or s.layer != box.layer or s.area >= box.area:
            continue
        b = _bbox(s.outer)
        if b[2] > bb[0] and b[0] < bb[2] and b[3] > bb[1] and b[1] < bb[3]:
            others.append(b)
    others += [_bbox(h) for h in box.holes]             # (AMMO DEPOT's columns)
    wx, wy = want
    def snap(v, size):
        return (int(v) - size // 2) // grid * grid + size // 2
    cands = [(gx, gy) for gx in range(snap(wx - search, w), int(wx) + search + 1, grid)
             for gy in range(snap(wy - search, d), int(wy) + search + 1, grid)]
    cands.sort(key=lambda g: (g[0] - wx) ** 2 + (g[1] - wy) ** 2)
    for (gx, gy) in cands:
        x0, y0 = gx - w // 2, gy - d // 2
        e = (x0 - margin, y0 - margin, x0 + w + margin, y0 + d + margin)
        if any(G.point_in_polygon(c, box.outer) != 1 for c in ((e[0], e[1]), (e[2], e[1]), (e[2], e[3]), (e[0], e[3]))):
            continue
        if any(e[0] <= p[0] <= e[2] and e[1] <= p[1] <= e[3] for p in box.outer):
            continue
        if any(b[2] > e[0] and b[0] < e[2] and b[3] > e[1] and b[1] < e[3] for b in others):
            continue
        return x0, y0
    return None


def ceiling_piece(m, box, kind, want, room=None, lit=False, margin=64, quiet=False):
    """One piece of a shop's ceiling (round 3, SHP-103 / GAM-98) in the clear spot of box nearest want: 'fixture'
    (the ROM's 1206, lit or dead), 'lit_tube' (703, a bare working tube), 'tube' (704, busted) or 'gap' (a missing
    tile: a dark recess, nothing below it).  room: whose floor and ceiling it takes (default box)."""
    room = room or box
    w, d = {'fixture': (512, 256), 'lit_tube': (512, 128), 'tube': (512, 128), 'gap': (512, 512)}[kind]
    at = clear_spot(m, box, want, w, d, **(dict(grid=512, search=1536, margin=16) if kind == 'gap' else
                                           dict(margin=margin)))
    if at is None:
        if not quiet:
            m.notes.append('ceiling_piece: no room for a %s in %s near %s' % (kind, box.name, want))
        return None
    x0, y0 = at
    cz, fz, fp = room.ceil.z, room.floor.z, room.floor.picnum
    if kind == 'fixture':
        return fixture(m, x0, y0, cz, fz, fp, lit=lit, layer=room.layer)
    if kind == 'lit_tube':
        return m.sector(rect(x0, y0, x0 + w, y0 + d), Surface(fz, picnum=fp),
                        Surface(cz, picnum=TUBE_BROKEN, shade=-6, stat=RELATIVE | SMOOSH), layer=room.layer)
    if kind == 'tube':
        return dead_tube(m, x0, y0, cz, fz, fp, layer=room.layer)
    return m.sector(rect(x0, y0, x0 + w, y0 + d), room.floor.copy(), Surface(cz - 2048, picnum=CEIL_PLENUM, shade=26),
                    wall=W(CEIL_PLENUM, shade=26), layer=room.layer, name='tile_gap')     # (round 4, FIX-138)


def scatter(m, room, n, pics, seed, size=24, near=None, face=False):
    """n floor sprites of pics strewn over room's own floor (not on what stands higher in it), the same every
    build (round 3, SHP-104: the shops' debris).  size: the repeat (or (xrepeat, yrepeat)); near (x, y, r): within
    r of there; face: upright sprites standing on the floor."""
    rnd = random.Random(seed)
    xr, yr = size if isinstance(size, tuple) else (size, size)
    bb = _bbox(room.outer)
    if near:
        bb = (max(bb[0], near[0] - near[2]), max(bb[1], near[1] - near[2]), min(bb[2], near[0] + near[2]),
              min(bb[3], near[1] + near[2]))
    raised = [_bbox(s.outer) for s in m.sectors
              if s is not room and s.layer == room.layer and s.area < room.area and s.floor.z != room.floor.z]
    raised += [_bbox(h) for h in room.holes]
    placed = tries = 0
    while placed < n and tries < 600:
        tries += 1
        x, y = rnd.randint(bb[0] + 128, bb[2] - 128), rnd.randint(bb[1] + 128, bb[3] - 128)
        if G.point_in_polygon((x, y), room.outer) != 1:
            continue
        if any(b[0] - 64 <= x <= b[2] + 64 and b[1] - 64 <= y <= b[3] + 64 for b in raised):
            continue
        if face:
            m.sprite(x, y, rnd.choice(pics), z=None, xrepeat=xr, yrepeat=yr, ang=rnd.randint(0, 2047), layer=room.layer)
        else:
            floor_sprite(m, x, y, rnd.choice(pics), xr, yr, ang=rnd.randint(0, 2047), layer=room.layer)
        placed += 1
    if placed < n:
        m.notes.append('scatter: only %d of %d in %s' % (placed, n, room.name))


def light_pass(m):
    """Apply the zone shades above to the built map; returns (changed counts, emissive exceptions by tile)."""
    b = m.build()
    secs, walls, sprites = b['sectors'], b['walls'], b['sprites']
    enemy_secs = {sp['sectnum'] for sp in sprites if sp['picnum'] in ENEMIES}
    flicker = {sp['sectnum'] for sp in sprites if sp['picnum'] == T.SECTOREFFECTOR and sp['lotag'] == 4}
    zone = {}

    def centre(s):
        return (sum(p[0] for p in s.outer) / len(s.outer), sum(p[1] for p in s.outer) / len(s.outer))

    def zone_of(i, depth=0):
        if i in zone:
            return zone[i]
        s = m.sectors[i]
        n = s.name
        if n == 'pool':
            z = Z_POOL
        elif n in ROOM_Z:
            z = ROOM_Z[n]
        elif n == 'dead_corner':
            z = Z_DEAD
        elif n.startswith(PUBLIC):
            z = Z_LIT
        elif n in ARCADES:
            z = Z_ARCADE
        elif any(k in n for k in BACK):
            z = Z_BACK_ENEMY if i in enemy_secs else Z_BACK
        elif n.startswith(DIM):
            z = Z_BACK_ENEMY if i in enemy_secs else Z_DIM
        elif s.area >= 2000000 or depth > 6:
            z = Z_SHOP
        else:                               # a prop, door, window or ceiling detail: its room's zone
            c = getattr(s, 'container', None)
            if c is None:
                hold = [o for o in m.sectors if o is not s and o.layer == s.layer and o.area > s.area and
                        G.point_in_polygon(centre(s), o.outer) == 1]
                c = min(hold, key=lambda o: o.area) if hold else None
            z = zone_of(c.index, depth + 1) if c is not None else Z_LIT
        zone[i] = z
        return z

    # pools (the patches and the working light tiles) and dead corners, by layer
    pools, dead = collections.defaultdict(list), collections.defaultdict(list)
    for i, s in enumerate(m.sectors):
        if s.name == 'pool' or secs[i]['ceilingpicnum'] in POOL_LIGHTS and secs[i]['ceilingshade'] < 0:
            pools[s.layer].append(centre(s))
        elif s.name == 'dead_corner':
            dead[s.layer].append(centre(s))

    def lit(z, layer, x, y):
        """z moved by the pools and dead corners near (x, y)."""
        if z > Z_SHOP:
            return z
        if any((x - px) ** 2 + (y - py) ** 2 < DEAD_R ** 2 for (px, py) in dead[layer]):
            return max(z, Z_DEAD)
        if any((x - px) ** 2 + (y - py) ** 2 < POOL_R ** 2 for (px, py) in pools[layer]):
            return max(0, z - 4)
        return z

    def facing(ny):
        return int(round(4 + 4 * ny))                 # ny +1: the face looks south

    n_sec = n_wall = n_spr = 0
    keep = collections.Counter()
    for i, s in enumerate(m.sectors):
        if s.layer == 2:
            continue
        sec = secs[i]
        outdoors = bool(sec['ceilingstat'] & PARALLAX)
        old = (sec['floorshade'], sec['ceilingshade'])
        own = i in flicker
        if outdoors:
            if s.name != 'lamp_pool':           # (the two working street lamps' pools keep their own, lit shade)
                sec['floorshade'] = max(sec['floorshade'], 10 if s.name in EXT_GROUND else 6)
            sec['ceilingshade'] = sec['floorshade']
            z = 0
        else:
            z = zone_of(i)
            c = getattr(s, 'container', None)
            if own:
                keep['flicker'] += 1
            elif sec['ceilingpicnum'] in POOL_LIGHTS and sec['ceilingshade'] < 0 or s.name == 'pool':
                sec['floorshade'] = Z_POOL_FLOOR
            elif sec['floorpicnum'] in R.GLOW_FLOORS:
                keep[sec['floorpicnum']] += 1          # a cabinet screen keeps its own shade (static dim, attract lit)
            elif c is not None and s.floor.z < c.floor.z - 256:
                sec['floorshade'] = max(0, z - 4)       # the top of a prop
            elif sec['ceilingpicnum'] in (SKY_GLASS, SKY_BROKEN):
                sec['floorshade'] = max(0, z - 2)       # under the skylight
            else:
                sec['floorshade'] = z
            if s.name in ROOM_FLOOR_EXTRA and not own:
                sec['floorshade'] = min(30, sec['floorshade'] + ROOM_FLOOR_EXTRA[s.name])
            if not own:
                if sec['ceilingpicnum'] in EMISSIVE and sec['ceilingshade'] < 0:
                    keep[sec['ceilingpicnum']] += 1
                elif not (sec['ceilingpicnum'] in (CEIL_CONC, CEIL_PLENUM) and sec['ceilingshade'] >= 20):   # (a recess)
                    # (a pool's ceiling is its room's: the light falls on the floor, round 3, SHP-103)
                    zc = z
                    def room_ceil(r_):       # (round 5, FIX-167: in an arcade, the room's darker ceiling)
                        return zone_of(r_.index) + (arcade_ceil(r_.name) if r_.name in ARCADES else 0)
                    pc = getattr(c, 'container', None) if c is not None and c.name == 'pool' else None
                    if s.name == 'pool' and c is not None and sec['ceilingpicnum'] not in (SKY_GLASS, SKY_BROKEN):
                        zc = room_ceil(c)
                    elif pc is not None:     # (round 5, NEAR-182: a prop standing in a pool, the tunnel's drum)
                        zc = room_ceil(pc)
                    elif s.name in ARCADES or (c is not None and c.name in ARCADES and s.name != 'pool'):
                        zc = z + arcade_ceil(s.name if s.name in ARCADES else c.name)   # (round 4, FIX-140)
                    sec['ceilingshade'] = min(30, zc + Z_CEIL)
        n_sec += old != (sec['floorshade'], sec['ceilingshade'])
        if own:
            continue
        for w in range(sec['wallptr'], sec['wallptr'] + sec['wallnum']):
            wl = walls[w]
            if wl['shade'] < 0 and wl['picnum'] in EMISSIVE:
                keep[wl['picnum']] += 1
                continue
            p2 = walls[wl['point2']]
            dx, dy = p2['x'] - wl['x'], p2['y'] - wl['y']
            ny = dx / max(1.0, math.hypot(dx, dy))          # the face looks along (-dy, dx): +1 south
            if outdoors:
                # (round 4, EXT-145: the face's own shade +- 4; round 5, EXT-171: a base under 4 counts as 4, so
                # the mall's base-0 walls keep their 0 / 4 / 8 by orientation)
                sh = min(30, max(0, max(wl['shade'], 4) + facing(ny) - 4))
            elif wl['shade'] >= 18 and wl['picnum'] in (CEIL_CONC, CEIL_PLENUM):
                continue                                      # the recess above a missing ceiling tile
            else:
                f = facing(ny)
                if wl['picnum'] == PILLAR_ATRIUM:       # (round 5b, ATR-211: a column's faces within 4 of its lit
                    f = (f + 1) // 2                    # face: the corner ones ran 16-24, a black bar from the south)
                sh = min(30, lit(z, s.layer, wl['x'] + dx / 2.0, wl['y'] + dy / 2.0) + f)
                sh = min(30, max(0, sh - DARK_TILE_LIFT.get(wl['picnum'], 0) - ROOM_WALL_LIFT.get(s.name, 0)))
            if wl['cstat'] & W_MASKED and wl['overpicnum'] == ROM_GLASS:
                sh = max(sh, PANE_SHADE)                # (report 13: a breakable pane, its streaks dimmed; glazed())
            n_wall += sh != wl['shade']
            wl['shade'] = sh
    for sp in sprites:
        st = sp['cstat'] & 0x30
        i = sp['sectnum']
        s = m.sectors[i]
        if s.layer == 2:
            continue
        if sp['shade'] < 0 and sp['picnum'] in EMISSIVE_SPRITES:
            if st != 0x10:
                sp['cstat'] |= S_NOSHADE          # a glowing face or floor sprite keeps its own shade
            keep[sp['picnum']] += 1
            continue
        if st != 0x10 or secs[i]['ceilingstat'] & PARALLAX:
            if sp['shade'] < 0:                   # (face and floor sprites take their sector's shade)
                sp['shade'] = 0
                n_spr += 1
            continue
        if sp['cstat'] & S_NOSHADE:               # (round 6b: a wall sprite that keeps its own shade indoors too:
            continue                              # the shopfronts' interiors, dark behind glass, gates, shutters)
        a = sp['ang'] * math.pi / 1024.0
        sh = min(30, max(0, lit(zone_of(i), s.layer, sp['x'], sp['y']) + facing(math.sin(a))
                         - DARK_TILE_LIFT.get(sp['picnum'], 0)))
        n_spr += sh != sp['shade']
        sp['shade'] = sh
    return dict(sectors=n_sec, walls=n_wall, sprites=n_spr), dict(keep)


# ---------------------------------------------------------------------------------------- the mall's roof (round 6)
RF = L2C - 4096           # the mall's roof: -75776 (the gallery's ceiling and a slab 4096 deep)
RPAR = RF - 1536          # its parapet's top
FCR = kz(-47104) - 8192   # the food court's raised roof: -90624 (over its skylights' boxes, SLC - 4096)
SVC_RF = SKY_OLD          # the annex's and the service wing's lower roof: round 5b's facade height
STAIR_HEAD = 27648        # the roof stair's headroom (a full jump: 27300)


def mall_roof(m):
    """Round 6 (the play-test: "a playable mall roof, reachable by stairs, room to jump on every roof").

    The roof is layer 3 at RF over the whole mall, a parapet 128 wide and 1536 high all round it (blocking walls,
    as the cinema roof's: nobody falls off or gets onto the cinema's roof, the exit), its edges joined to what is
    round it so the parapet's top is the facade's top: the plaza and the garden (south), the voids (west and
    north, ring()), the cinema's lower roof and the service wing's roof (east).  On it: the food court's raised
    roof (blocking), the skylight's glass over the atrium (a gable of sloped floors inside a blocking curb, the
    gaps dark), AC units and vents.  Over the entrance a tower up to the sky (a closed sector): an opening from
    an outdoor sector into a covered one draws its top wall up to the outdoor sky, so the facade above the doors
    rises to the sky anyway; the tower is that face, and carries the sign.

    The stair: a door in the food court's west wall, two flights round a landing (2048 a step), a landing at the
    top and a door north onto the roof.  It stands in a hole of the roof 128 off its walls (a covered sector and
    an outdoor one sharing an edge would join), whose one-sided edges rise to the sky: the stair house."""
    sky = lambda: Surface(SKYZ, picnum=T.SKY, stat=PARALLAX)
    conc = W(CONC_WALL, units=(1024, 1024), shade=6)
    blk_w = W(CONC_WALL, units=(1024, 1024), cstat=W_BLOCK, shade=6)
    top_w = W(CONC_WALL, units=(1024, 1024), cstat_remove=W_ALIGNBOTTOM, shade=6)    # faces pegged to their top
    tower_w = W(MALL_EXT, units=(1024, 1024), cstat=W_ALIGNBOTTOM, shade=4)
    O = [(-8448, -12032), (-4864, -12032), (-4864, -7744), (4864, -7744), (4864, -12032), (7808, -12032),
         (7808, 5504), (9344, 5504), (9344, 8832), (4800, 8832), (4800, 9280), (2240, 9280), (2240, 8832),
         (-3264, 8832), (-3264, 9280), (-8192, 9280), (-8192, 4608), (-8448, 4608)]
    I = [(-8320, -11904), (-4992, -11904), (-4992, -7616), (4992, -7616), (4992, -11904), (7680, -11904),
         (7680, 5632), (9216, 5632), (9216, 8704), (4672, 8704), (4672, 9152), (2368, 9152), (2368, 8704),
         (-3392, 8704), (-3392, 9152), (-8064, 9152), (-8064, 4480), (-8320, 4480)]
    par = m.sector(O, Surface(RPAR, picnum=CEIL_CONC, shade=4), sky(), wall=blk_w,
                   walls={11: tower_w, 12: tower_w, 13: tower_w}, layer=3, name='mall_roof_parapet')
    hole = rect(-7808, -10752, -5120, -8320)                   # the stair house
    roof = m.sector(I, Surface(RF, picnum=ROOF_GRAVEL, shade=6), sky(), wall=conc, holes=[hole], layer=3,
                    name='mall_roof')
    # the food court's raised roof (its hall is taller than the gallery), blocking all round
    m.sector(rect(-4864, -12032, 4864, -7744), Surface(FCR, picnum=ROOF_GRAVEL, shade=6), sky(), wall=blk_w,
             facing=top_w, layer=3, name='bldg_fc_roof')
    # the entrance tower (closed, up to the sky): the canopy's facade up there is its face
    m.sector(rect(-3264, 8832, 2240, 9280), Surface(SKYZ, picnum=CEIL_CONC), sky(), layer=3, name='entrance_tower')
    # the skylight's top: the glass a slab 4096 over the atrium's gable, inside a curb 1024 high; the gaps dark
    m.sector(rect(-VX - 128, SKY_N - 128, VX + 128, VS + 128), Surface(RF - 1024, picnum=CEIL_CONC, shade=4), sky(),
             wall=blk_w, layer=3, name='skylight_curb')

    def glass(x1, y1, x2, y2, pic, shade, name):
        fl = Surface(gable_z(x1) - 4096, picnum=pic, shade=shade).slope_to((x2, 0), gable_z(x2) - 4096)
        return m.sector(rect(x1, y1, x2, y2), fl, sky(), first_wall=3, wall=W(BEAM, units=512, shade=6), layer=3,
                        name=name)
    glass(-VX, SKY_N, 0, VS, SKY_GLASS, 4, 'skylight_top')
    glass(0, SKY_N, VX, VS, SKY_GLASS, 4, 'skylight_top')
    for (x1, y1, x2, y2) in ((1024, -1984, 2048, -1024), (-3072, 3136, -1024, 4032), (-3072, 128, -2560, 1024),
                             (2048, 128, 3072, 1920), (-2048, 640, -1536, 1152)):    # (the gaps, ATR-208)
        glass(x1, y1, x2, y2, C_DARK, 28, 'skylight_top_gap')
    # roof clutter: AC units (raised blocks, AC_UNIT faces), vents, puddles, leaves
    acw = W(AC_UNIT, units=(640, 352), cstat_remove=W_ALIGNBOTTOM, shade=4)
    for (x1, y1, x2, y2) in ((-6912, -5120, -5632, -4480), (-6400, 1536, -5760, 2816), (5632, -2560, 6272, -1280),
                             (5376, 4352, 6656, 4992), (-1664, 6400, -384, 7040)):
        m.sector(rect(x1, y1, x2, y2), Surface(RF - 5632, picnum=ROOF_VENT, shade=2), sky(), wall=acw, facing=acw,
                 layer=3, name='roof_ac')
    xr, yr = fit(ROOF_VENT, 256)
    for (x, y) in ((-7424, -1024), (-4352, 6912), (6400, 1024), (3840, -6656), (-6656, -11264), (6656, -9216),
                   (-512, -4864)):
        m.sprite(x, y, ROOF_VENT, z=RF, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=16, layer=3)
    for (x, y, pic, a) in ((-4864, 2560, PUDDLE, 0), (4608, -4352, PUDDLE, 700), (-2048, -6400, LEAVES, 300),
                           (6912, 3328, LEAVES, 1200), (-7424, -6656, LEAVES, 900)):
        m.sprite(x, y, pic, z=None, z_offset=-64, cstat=S_FLOOR, xrepeat=44, yrepeat=40, ang=a, layer=3)

    # --- the stair: food court (L2) -> flight A west -> landing -> flight B east -> top landing -> door north
    # (round 6b, play-test report 7: the stair house under one flat ceiling, the top landing's; the first two steps
    # of flight A, under the roof's edge round the house, under the gallery's ceiling height; the ceilings stepped
    # with the treads before.  The side walls one surface, the ROM's riser strip)
    stw = W(CONC_WALL, units=1024, shade=12)
    rise = W(ROM_RISER, units=(1024, 128), shade=10)
    TOPC = RF - STAIR_HEAD
    m.sector(rect(-4800, -9472, -4672, -8448), Surface(L2, picnum=T.CONCRETE, shade=10),
             Surface(L2 - DOOR_H, picnum=TRIM), wall=W(TRIM, units=512, shade=8), layer=1, name='roof_stair_door')
    za0, za1 = L2 - 2048, L2 - 16384                            # flight A: 8 steps of 2048
    flight(m, (-4800, -8960), (-7168, -8960), 1024, za0, za1, 8, ceil=lambda i: L2C if i < 2 else TOPC,
           floor_tex=T.CONCRETE, ceil_tex=CEIL_CONC, riser=rise, wall=stw, layer=1, name='roof_stair')
    zl = za1 - 2048
    m.sector(rect(-7680, -10624, -7168, -8448), Surface(zl, picnum=T.CONCRETE, shade=12),
             Surface(TOPC, picnum=CEIL_CONC, shade=12), wall=stw, layer=1, name='roof_stair_landing')
    zb0 = zl - 2048                                             # flight B: 7 steps of 2048, up to the roof
    flight(m, (-7168, -10112), (-5824, -10112), 1024, zb0, RF, 7, ceil=TOPC,
           floor_tex=T.CONCRETE, ceil_tex=CEIL_CONC, riser=rise, wall=stw, layer=1, name='roof_stair')
    m.sector(rect(-5824, -10624, -5248, -9600), Surface(RF, picnum=T.CONCRETE, shade=12),
             Surface(RF - STAIR_HEAD, picnum=CEIL_CONC, shade=12), wall=stw, layer=1, name='roof_stair_top')
    m.sector(rect(-5792, -10752, -5280, -10624), Surface(RF, picnum=T.CONCRETE, shade=10),
             Surface(RF - DOOR_H, picnum=TRIM), wall=W(TRIM, units=512, shade=8), layer=1, name='roof_stair_exit')
    ceiling_light(m, -7680, -9792, TOPC, zl, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=6, floor_shade=12,
                  layer=1)
    wsprite(m, -4672 + 8, -9856, 0, EMPLOYEES_ONLY, z=L2 - 9216, xr=24, yr=24, layer=1)     # beside the door

    # --- the lower roofs east of it at round 5b's facade height: the annex (the plaza's walls round it are its
    # face up to it) and a service wing filling the gap to the voids; their edges against the parking structure's
    # wing (closed, to the sky) show its deck
    deck_top = W(PARK_BAY, units=(1024, 1024), shade=12, cstat_remove=W_ALIGNBOTTOM)
    m.sector([(2560, 9280), (4800, 9280), (4800, 8832), (12672, 8832), (12672, 11264), (2560, 11264)],
             Surface(SVC_RF, picnum=ROOF_GRAVEL, shade=10), sky(), wall=conc, walls={3: deck_top}, layer=3,
             name='bldg_annex_roof')
    m.sector([(7808, -2432), (16896, -2432), (16896, 11264), (14848, 11264), (14848, 10624), (12672, 10624),
              (12672, 8832), (9344, 8832), (9344, 5504), (7808, 5504)], Surface(SVC_RF, picnum=ROOF_GRAVEL, shade=10),
             sky(), wall=conc, walls={2: deck_top, 3: deck_top, 4: deck_top}, layer=3, name='bldg_service_roof')
    for (x1, y1, x2, y2) in ((10240, 1024, 11520, 1664), (13824, 5632, 14464, 6912)):
        m.sector(rect(x1, y1, x2, y2), Surface(SVC_RF - 5632, picnum=ROOF_VENT, shade=4), sky(), wall=acw,
                 facing=acw, layer=3, name='bldg_ac')
    return roof, par

def settle_looks(m):
    """Round 6 (the play-test: "flicker / overlaps: wall sprites a few units off walls, no coplanar flats").

    The generator's own pass over what mapkit/checks.py finds, run on the built map before the light pass (the
    checks themselves run again in validate and warn about whatever is left):
      wall_gap      a wall sprite closer than 4 units to its wall: moved 8 off it (the ROM's distance);
      wall_wall     two wall sprites on one plane overlapping (rows, a notice on boards): the front one moved
                    forward so 6 units part them (a row comes out alternating);
      flat_surface  a flat sprite less than 64 z units off a floor or ceiling under / over it: moved 64 off (the
                    kit's decal rule: two of the renderer's depth steps);
      flat_flat     two flat sprites overlapping less than 64 z units apart: the upper one moved 64 over the other;
      back_face     a one-sided board, shutter, poster or barrier over an opening (from behind it vanished: "boards
                    one side, glass the other"): two-sided.  Text signs and menus keep one side (mirrored text);
      wall_cut      a wall sprite cutting a wall by up to 160 units at an end: narrowed to clear it.
    Returns the counts it fixed, by check (DESIGN round 6 lists them)."""
    import re
    from mapkit import checks
    names = checks.tile_names()
    fixed = collections.Counter()
    for rnd in range(8):
        m.built = None
        c = checks._Ctx(m)
        hits = []
        checks._check_wall_sprites(c, hits)
        checks._check_flat_sprites(c, hits)
        checks._check_wall_wall(c, hits)
        checks._check_back_faces(c, hits)
        moved = set()
        for h in hits:
            k = h.index
            if h.what != 'sprite' or k in moved:
                continue
            sp, raw = m.sprites[k], c.sprites[k]
            if sp.layer is None:
                sp.layer = c.secs[raw['sectnum']].layer          # where it is now, whatever its z becomes
            if h.check == 'wall_gap':
                wi = int(re.search(r'off wall (\d+)', h.msg).group(1))
                w = c.walls[wi]
                q = c.walls[w['point2']]
                dx, dy = q['x'] - w['x'], q['y'] - w['y']
                ln = math.hypot(dx, dy)
                nx, ny = -dy / ln, dx / ln
                side = (raw['x'] - w['x']) * nx + (raw['y'] - w['y']) * ny
                sgn = 1 if side >= 0 else -1
                sp.x = int(round(raw['x'] + nx * sgn * (8 - abs(side))))
                sp.y = int(round(raw['y'] + ny * sgn * (8 - abs(side))))
            elif h.check == 'wall_wall':
                j = int(re.search(r'wall sprite (\d+)', h.msg).group(1))
                if j in moved:
                    continue
                bk, bj = checks.wall_sprite_box(raw), checks.wall_sprite_box(c.sprites[j])
                fx, fy = bk[4], bk[5]
                d = (bj[0] - bk[0]) * fx + (bj[1] - bk[1]) * fy      # j in front of k along k's facing: d > 0
                front = j if d >= 0 else k
                f = m.sprites[front]
                fb = checks.wall_sprite_box(c.sprites[front])
                step = 6 - abs(d)
                if f.layer is None:
                    f.layer = c.secs[c.sprites[front]['sectnum']].layer
                f.x = int(round(c.sprites[front]['x'] + fb[4] * step))
                f.y = int(round(c.sprites[front]['y'] + fb[5] * step))
                moved.add(front)
            elif h.check == 'flat_surface':
                mt = re.match(r'(\d+) z units from the (floor|ceiling) of .* \(z (-?\d+); needs', h.msg)
                z = int(mt.group(3))
                sp.z = min(raw['z'], z - 64) if mt.group(2) == 'floor' else max(raw['z'], z + 64)
            elif h.check == 'flat_flat':
                j = int(re.search(r'flat sprite (\d+)', h.msg).group(1))
                if j in moved:
                    continue
                up, low = (k, j) if (raw['z'], -k) < (c.sprites[j]['z'], -j) else (j, k)
                u = m.sprites[up]
                if u.layer is None:
                    u.layer = c.secs[c.sprites[up]['sectnum']].layer
                u.z = c.sprites[low]['z'] - 64
                moved.add(up)
            elif h.check == 'back_face':
                nm = names.get(raw['picnum'], '')
                if nm.startswith(('sign', 'menu')) or raw['picnum'] == 961:
                    continue
                sp.cstat &= ~S_ONESIDED
            elif h.check == 'wall_cut':
                mt = re.search(r'cuts through wall \d+ \((\d+) units of it beyond', h.msg)
                if not mt or int(mt.group(1)) > 160:
                    continue
                hw = checks.wall_sprite_box(raw)[6]
                sp.xrepeat = max(1, int(raw['xrepeat'] * (hw - int(mt.group(1)) - 8) / hw))
            else:
                continue
            moved.add(k)
            if rnd == 0 or h.check in ('wall_wall', 'flat_flat'):
                fixed[h.check] += 1
        if not moved:
            break
    m.built = None
    return fixed

# (round 6, the play-test: "widen the lanes and the walkways a little") the street south of the lot, widened by
# moving everything south of three lines: the near walk 512 wider (1024 -> 1536), the road 1024 (two lanes of 1536,
# not 1024; its centre line stays on y = 512 mod 1024, the paint's), the far walk 256 (768 -> 1024)
STREET_CUTS = ((WALK_S, 512), (ROAD_S, 1024), (FAR_S, 256))
# the shift taken back up in the ring's band behind the south row (from the back line to where the ring's corners
# are cut): the ring's masses there come out a little shallower, its cut corners stay where the far-clip guard
# put them
STREET_TAKEUP = (BACK_S, 37888 - 6144)


def widen_street(m, cuts=STREET_CUTS, takeup=STREET_TAKEUP):
    """Move every point and sprite at or south of each cut's line by its amount (summed) as far as takeup[0], then
    less and less (a linear squeeze) to nothing at takeup[1]: sectors that cross a line stretch, everything else
    moves whole.  Run on the finished map (every sector made, holes resolved), so nothing placed later uses the old
    numbers.  A note for a sector crossing a line with an edge that is not axis-aligned (it would bend)."""
    from mapkit import builder as B
    total = sum(d for (t, d) in cuts)
    y1, y2 = takeup

    def dy(y):
        if y >= y2:
            return 0
        if y >= y1:
            return int(round(total * (y2 - y) / float(y2 - y1)))
        return sum(d for (t, d) in cuts if y >= t)

    def piece(y):
        return -1 if y1 <= y < y2 else dy(y)

    def mv(p):
        return (p[0], p[1] + dy(p[1]))

    for s in m.sectors:
        loops = [s.outer] + s.holes
        ys = [p[1] for lp in loops for p in lp]
        if dy(min(ys)) == dy(max(ys)) == 0:
            continue
        if dy(min(ys)) != dy(max(ys)):
            for lp in loops:
                for i, a in enumerate(lp):
                    b = lp[(i + 1) % len(lp)]
                    if a[0] != b[0] and a[1] != b[1] and piece(a[1]) != piece(b[1]):
                        m.notes.append('widen_street: %s has a slanted edge %s-%s across a line' % (s.name, a, b))
        s.outer = [mv(p) for p in s.outer]
        s.holes = [[mv(p) for p in h] for h in s.holes]
        s.first_point, s.first_next = mv(s.first_point), mv(s.first_next)
        s.edge_styles = {B._key(mv(a), mv(b)): st for (a, b), st in s.edge_styles.items()}
        for f in (s.floor, s.ceil):
            if f.slope_target is not None:
                f.slope_target = (mv(f.slope_target[0]), f.slope_target[1])
        s.area = G.signed_area(s.outer) + sum(G.signed_area(h) for h in s.holes)
        xs, ys = [p[0] for p in s.outer], [p[1] for p in s.outer]
        s.bbox = (min(xs), min(ys), max(xs), max(ys))
    for sp in m.sprites:
        sp.y += dy(sp.y)
    m.built = None


def build():
    m = Map('newep1', wall=W(PLASTER, units=1024), floor_tex=FLOOR_CHK, ceil_tex=CEIL)

    # ==================================================================================== the atrium
    # escalator bay (flat ceiling) north of the skylight
    # (west and east of the escalators, which fill the middle)
    bay_w = m.sector(rect(-VX, VN, -ESC, SKY_N), Surface(0, picnum=FLOOR_CHK), Surface(BAYC, picnum=CEIL, shade=6),
                     wall=W(BEAM, units=1024, shade=4), name='escalator_bay_w')
    bay_e = m.sector(rect(ESC, VN, VX, SKY_N), Surface(0, picnum=FLOOR_CHK), Surface(BAYC, picnum=CEIL, shade=6),
                     wall=W(BEAM, units=1024, shade=4), name='escalator_bay_e')
    # skylight: three columns (west half, ridge, east half) x five rows (bay, beam, bay, beam, bay)
    cols = [(-VX, -64, 'w'), (-64, 64, 'r'), (64, VX, 'e')]
    rows = [(SKY_N + 128, -64, 'bay'), (-64, 64, 'beam'), (64, 1984, 'bay'), (1984, 2112, 'beam'), (2112, VS - 128, 'bay')]
    sky = {}
    ridge_z = gable_z(64) + 1024
    for (x1, x2, cn) in cols:
        for ri, (y1, y2, kind) in enumerate(rows):
            if cn == 'r':
                ceil = Surface(ridge_z, picnum=BEAM, shade=6)
                fw = 0
            else:
                pic = BEAM if kind == 'beam' else (SKY_BROKEN if (cn, ri) in (('w', 2), ('e', 0)) else SKY_GLASS)
                ceil = gable(x1, x2, pic, off=2048 if kind == 'beam' else 0, shade=4 if kind == 'beam' else 0)
                fw = 3
            sky[(cn, ri)] = m.sector(rect(x1, y1, x2, y2), Surface(0, picnum=FLOOR_CHK), ceil, first_wall=fw,
                                     wall=W(BEAM, units=1024, shade=4), name='sky_%s%d' % (cn, ri))
    atrium = [bay_w, bay_e] + list(sky.values())
    atrium_rects = [(bay_w, (-VX, VN, -ESC, SKY_N)), (bay_e, (ESC, VN, VX, SKY_N))]
    for (x1, x2, cn) in cols:
        for ri, (y1, y2, kind) in enumerate(rows):
            atrium_rects.append((sky[(cn, ri)], (x1, y1, x2, y2)))

    # the gable ends (round 6b, play-test report 5: the wall over the hall's opening "ugly, repetitive and empty ... a
    # cheap triangular thing; better designed, as a real mall would be"; the north one the beam's picture stretched
    # over a triangle): a steel eaves beam across each end of the skylight, a strip 128 deep whose ceiling, the beam's
    # underside, hangs 256 under the eaves; over it the gable glazed, the skylight's glass and its mullions (every
    # 512) carried down to the beam (one picture, the beam's face along its foot, pegged to the strip's ceiling);
    # under the south one, over the entrance hall's opening, a bulkhead clad in big panels with the mall's clock
    # (with the hall, below).  The north beam's back, seen from the escalator bay, is the beam's picture 256 high.
    beam_z = EAVES + 4096
    beam_n = m.sector(rect(-VX, SKY_N, VX, SKY_N + 128), Surface(0, picnum=FLOOR_CHK), Surface(beam_z, picnum=BEAM, shade=6),
                      wall=W(BEAM, units=1024, shade=4), name='sky_beam_n')
    beam_s = m.sector(rect(-VX, VS - 128, VX, VS), Surface(0, picnum=FLOOR_CHK), Surface(beam_z, picnum=BEAM, shade=6),
                      wall=W(BEAM, units=1024, shade=4), name='sky_beam_s')
    for (x1, x2, cn) in cols:
        m.style_between(sky[(cn, 0)], beam_n, W(GABLE_GLAZING, units=(2048, 2048), shade=2))
        m.style_between(sky[(cn, len(rows) - 1)], beam_s, W(GABLE_GLAZING, units=(2048, 2048), shade=2))
    for bay in (bay_w, bay_e):
        m.style_between(bay, beam_n, W(BEAM, units=1024, shade=4))

    # broken skylight panel open to the sky (west half, middle bay), puddle and shards below it
    hole = m.sector(rect(-2048, 640, -1536, 1152), Surface(0, picnum=FLOOR_CHK_D),
                    Surface(gable_z(-1536) - 1536, picnum=T.SKY), wall=W(BEAM, units=512, shade=8),
                    name='skylight_hole')
    open_sky(hole)
    floor_sprite(m, -1800, 900, PUDDLE, 48, 40)
    floor_sprite(m, -1500, 1250, SHARDS, 36, 36, ang=200)
    floor_sprite(m, -2150, 700, SHARDS, 28, 28, ang=900)
    # the fallen panes (round 2b, INT-64: sloped sprites of cracked wired glass, translucent, jagged): one flat
    # on the rubble, one propped on the other's frame, a third under the other broken pane; shards round them
    ramp_sprite(m, (-1980, 1380, 0), (-1560, 1460, -256), 448, SKY_PANE_FALLEN, cstat=S_TRANS)
    ramp_sprite(m, (-2250, 1080, 0), (-1900, 1240, -1536), 384, SKY_PANE_FALLEN, cstat=S_TRANS)
    ramp_sprite(m, (1500, -1500, 0), (1900, -1380, -128), 416, SKY_PANE_FALLEN, cstat=S_TRANS)
    for (x, y, size, a) in ((-1700, 1100, 160, 300), (-2300, 1400, 128, 1100), (-1400, 1500, 144, 1700),
                            (-2000, 600, 112, 600), (1350, -1650, 144, 200), (2050, -1300, 128, 1300),
                            (1700, -1800, 112, 900)):
        floor_sprite(m, x, y, SKY_SHARDS, *fit(SKY_SHARDS, size), ang=a)
    for (x, y, t) in ((-1600, 1350, 0), (-2400, 900, 1), (1600, -1250, 2)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 20, 20, ang=(x * 7) & 2047)
    # (round 5, INT-65) the skylight half gone in places: gaps of two to four panes on the panes' 512 x 1024 grid,
    # four besides round 2b's.  Each gap is one sector, its sky sloped with the glass 1536 over it, so the bars
    # round it read as a lip 1536 deep all along and a wide gap reads as missing panes, not a light well.
    # (Cut first in strips 512 wide, side by side and open to each other, the gaps were a portal ladder: the
    # four-player atrium view went 88 -> 64 fps, 80 with no gaps; one sector a gap, 72.  Round 5b, ATR-208:
    # each gap sector costs about 0.15 ms a view whatever its size (its 4 walls and the 4 it cuts in its cell),
    # so nine became four bigger ones: the north pair of panes over round 2b's fallen pane, the four panes
    # nearest the reference view, the west pair and a square of four in the east (the two that were stamped
    # as a mirror pair either side of the ridge are gone).  Measured: DESIGN.md, round 5b.)  A shard or two
    # still hangs from the bars at about half the gaps' ends (translucent, ATR-217: 34 shards were a row of
    # icicles and 34 masked sprites); glass, a pane and rainwater on the floor under them.
    # (round 6b: the north and south pairs end 64 short of the new eaves beams, as they ended short of the ends)
    sky_gaps = [(1024, -1856, 2048, -1024), (-3072, 3136, -1024, 3904), (-3072, 128, -2560, 1024),
                (2048, 128, 3072, 1920)]
    shards = [((1024, -1700, 28, 40), (2048, -1300, 24, 32)),               # (x of the bar, y, xr, yr)
              ((-1024, 3400, 30, 40), (-3072, 3800, 24, 32)),
              ((-2560, 500, 26, 36),),
              ((2048, 500, 28, 40), (2048, 1500, 22, 32), (3072, 1100, 26, 36))]
    for k, (x1, y1, x2, y2) in enumerate(sky_gaps):
        # (round 5b, ATR-216: the stained checker under the gaps, tide marks and tiles gone to the screed)
        gap = m.sector(rect(x1, y1, x2, y2), Surface(0, picnum=FLOOR_CHK_STAIN), gable(x1, x2, T.SKY, off=-1536),
                       first_wall=3, wall=W(BEAM, units=512, shade=8), name='skylight_hole')
        open_sky(gap)
        for j, (xe, y, xr_, yr_) in enumerate(shards[k]):
            wsprite(m, xe + (8 if xe == x1 else -8), y, 0 if xe == x1 else 1024, SHARD_HANG,
                    z=gable_z(xe) + 32 * yr_ * 4, xr=xr_, yr=yr_,
                    cstat=S_WALL | S_TRANS | (S_XFLIP if (k + j) % 2 else 0), shade=8)
    for (x, y, size, a) in ((1800, -1600, 128, 500), (-2700, 3500, 160, 1300), (-1700, 3800, 128, 200),
                            (-2800, 560, 112, 1600), (2300, 500, 160, 1000), (2600, 1400, 144, 400),
                            (2850, 800, 128, 1700)):
        floor_sprite(m, x, y, SKY_SHARDS, *fit(SKY_SHARDS, size), ang=a)
    for (x, y, t) in ((-2300, 3700, 0), (2400, 300, 1), (2900, 1700, 2), (-2700, 900, 1), (1300, -1300, 0)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 20, 20, ang=(x * 5) & 2047)
    ramp_sprite(m, (-2100, 3480, 0), (-1740, 3600, -192), 416, SKY_PANE_FALLEN, cstat=S_TRANS)
    ramp_sprite(m, (2200, 1300, 0), (2560, 1180, -1280), 384, SKY_PANE_FALLEN, cstat=S_TRANS)
    # rainwater (round 5b, ATR-210: at 8 over the floor, as every decal, two of the three drew as black combs at
    # mid range, the floor winning the depth test in bands; 64 over it, and the 2b puddle's size)
    for (x, y, a) in ((-1450, 3650, 0), (2560, 1000, 900)):
        m.sprite(x, y, PUDDLE, z=None, z_offset=-64, cstat=S_FLOOR, xrepeat=48, yrepeat=40, ang=a)

    # ==================================================================================== arcades and galleries
    # Ground-floor arcades (layer 0) round the atrium, from the floor up to the gallery ceiling and open to
    # the atrium.  The upper gallery is a deck of floor sprites over them at L2: one-sided tops seen from
    # above (walked on), one-sided ceiling tiles 192 below them seen from below, a railing + fascia sprite
    # row along the edge.  The back walls are two-storey shop fronts (one picture 2560 units high, bottom
    # aligned): ground shops (layer 0) open through the lower front, upper shops (layer 1) through the
    # upper front, never both on the same piece of wall.
    def bays(pic, length=None, n=None):
        # (round 6b, report 13: the painted frames "look like cartoons") the back wall is the ROM's dark steel sheet
        # (SF_SHEET, by number), one panel a bay across and 1344 high (its edges at the transom, the deck and over
        # the upper glazing); the pilasters and rails stand in front of it (the shopfronts below); pic (our painted
        # bay) is no longer drawn
        across = 1280 if length is None else int(round(length / float(n)))
        return W(SF_SHEET, units=(across, 1344), restart=True, cstat=W_ALIGNBOTTOM, shade=2)

    beam = W(BEAM, units=1024, shade=4)
    arc_floor = Surface(0, picnum=FLOOR_CHK, shade=8)
    arc_ceil = Surface(L2C, picnum=CEIL, shade=6)
    pillar_w = W(PILLAR_ATRIUM, units=(1024, 1024), cstat=W_ALIGNBOTTOM, shade=4)   # (INT-68: concrete; r13: the ROM's)

    def pillar(x, y):
        return rect(x, y, x + 128, y + 128)

    arc_w = m.sector([(-LX, VN), (-VX, VN), (-VX, LS), (-LX, LS), (-LX, 2688), (-LX, 128), (-LX, -3712)],
                     arc_floor, arc_ceil, wall=pillar_w,
                     walls={0: beam, 1: beam, 2: bays(BAYS_LIT_DARK, LX - VX, 1), 3: bays(BAYS_ZAPZONE),
                            4: bays(BAYS_SPINCITY), 5: bays(BAYS_OPTICS), 6: bays(BAYS_LIT_LIT, -3712 - VN, 2)},
                     holes=[pillar(-3392, y) for y in (-4928, -2368, 192, 2752)], name='arcade_w')
    arc_e = m.sector([(VX, VN), (LX, VN), (LX, -4864), (LX, -1024), (LX, 1536), (LX, 2752), (LX, LS), (VX, LS)],
                     arc_floor, arc_ceil, wall=pillar_w,
                     walls={0: beam, 1: bays(BAYS_CINEMA_UP), 2: bays(BAYS_BRANDTS), 3: bays(BAYS_AMMODEPOT),
                            4: bays(BAYS_PETSHOP, 1216, 1), 5: bays(BAYS_ARCADE, LS - 2752, 1),
                            6: bays(BAYS_LIT_DARK, LX - VX, 1), 7: beam},
                     holes=[pillar(3264, y) for y in (-4928, -2368, 192, 2752)], name='arcade_e')
    arc_n = m.sector([(-LX, NL), (-2112, NL), (2112, NL), (LX, NL), (LX, VN), (-LX, VN)],
                     arc_floor, arc_ceil, wall=pillar_w,
                     walls={0: bays(BAYS_CANDY), 1: bays(BAYS_FOODCOURT_UP, 4224, 3), 2: bays(BAYS_TECH),
                            3: bays(BAYS_PHARMACY, VN - NL, 1), 4: beam, 5: bays(BAYS_VIDEO_UP, VN - NL, 1)},
                     holes=[pillar(x, VN - 192) for x in (-3392, -2496, 2368, 3264)], name='arcade_n')
    arcades = (arc_w, arc_e, arc_n)
    # lights in the gallery ceiling (seen from the deck) and under the deck (ceiling tiles below)
    # (round 5, INT-66: three still lit, four dead, one broken, one flickering; tiles fallen out of the ceiling
    # onto the deck, one hanging by a corner)
    for (lx, ly), st in zip(((-4096, -5120), (-4096, -2048), (-4096, 1024), (3584, -5120), (3584, -2048), (3584, 1536),
                             (-2560, -7168), (2048, -7168), (-512, -7552)),
                            ('lit', 'dead', 'broken', 'dead', 'lit', 'flicker', 'dead', 'lit', 'dead')):
        if st == 'lit':
            ceiling_light(m, lx, ly, L2C, 0, FLOOR_CHK, floor_shade=8)
        elif st == 'dead':
            ceiling_light(m, lx, ly, L2C, 0, FLOOR_CHK, shade=10, floor_shade=8)
        elif st == 'broken':
            ceiling_light(m, lx, ly, L2C, 0, FLOOR_CHK, pic=CEIL_LIGHT_BROKEN, shade=8, floor_shade=8)
        else:
            fl = ceiling_light(m, lx, ly, L2C, 0, FLOOR_CHK, shade=-6, floor_shade=6)
            m.sprite(lx + 256, ly + 256, T.SECTOREFFECTOR, z=None, lotag=4, hitag=12, shade=-4, xrepeat=64,
                     yrepeat=64, sectnum=fl.index)
    for (hx, hy, fx, fy, fa) in ((-4608, -3840, -4250, -3500, 300), (-4224, 2176, -3900, 2600, 1100),
                                 (3712, -3712, 4000, -3350, 700), (-3968, -7424, -3700, -7000, 1500),
                                 (3456, -7296, 3650, -6950, 200)):
        ceiling_hole(m, hx, hy, L2C, 0, FLOOR_CHK, floor_shade=8)
        m.sprite(fx, fy, CEIL, z=L2 - 8, ang=fa, xrepeat=fit(CEIL, 448)[0], yrepeat=fit(CEIL, 448)[0], cstat=S_FLOOR,
                 shade=8)   # (on the deck)
    ramp_sprite(m, (-3968, 2180, L2C), (-3968, 2420, L2C + 6400), 448, CEIL, shade=10)             # one hanging by its edge

    def cells(a, b, size):
        n = max(1, (b - a) // size)
        rem = (b - a) - n * size
        cuts = [a + i * size for i in range(n + 1)]
        if rem >= 256:
            cuts.append(b)
        else:
            cuts[-1] = b
        return list(zip(cuts[:-1], cuts[1:]))

    under_lights = set()
    under_seen = []
    UNDER_STATES = ('lit', 'dead', 'broken', 'dead', 'lit', 'dead', 'lit', 'dead', 'broken', 'lit', 'dead')

    def deck(xcuts, ycuts, top_pic=lambda x1, y1, x2, y2: FLOOR_CHK_D):
        for (x1, x2) in xcuts:
            for (y1, y2) in ycuts:
                cx, cy, xr, yr = (x1 + x2) // 2, (y1 + y2) // 2, (x2 - x1) // 16, (y2 - y1) // 16
                m.sprite(cx, cy, top_pic(x1, y1, x2, y2), z=L2, ang=512, xrepeat=xr, yrepeat=yr, clipdist=0,
                         cstat=S_FLOOR | S_BLOCK | S_HITSCAN | S_ONESIDED, shade=4)
                lit = (cx, cy) in under_lights
                pic, sh = CEIL, 8
                if lit:                     # (round 5, INT-66: four of the eleven still lit, the rest dead or broken)
                    st = UNDER_STATES[len(under_seen) % len(UNDER_STATES)]
                    under_seen.append((cx, cy))
                    pic, sh = {'lit': (CEIL_LIGHT, -8), 'dead': (CEIL_LIGHT, 10), 'broken': (CEIL_LIGHT_BROKEN, 8)}[st]
                uxr, uyr = fit(pic, x2 - x1, y2 - y1)      # (report 13: the ROM ceiling panel is 32 a side)
                m.sprite(cx, cy, pic, z=L2 + 192, ang=512, xrepeat=uxr, yrepeat=uyr,
                         clipdist=0, cstat=S_FLOOR | S_ONESIDED | S_YFLIP | S_HITSCAN, shade=sh)

    xw = [(-LX, -LX + 736), (-LX + 736, -VX)]
    xe = [(VX, VX + 736), (VX + 736, LX)]
    ys = cells(VN, LS, 736)
    # every third cell of the inner row under the side decks is a light
    for i, (y1, y2) in enumerate(ys):
        if i % 3 == 1:
            under_lights.add(((xw[1][0] + xw[1][1]) // 2, (y1 + y2) // 2))
            under_lights.add(((xe[0][0] + xe[0][1]) // 2, (y1 + y2) // 2))
    deck(xw, ys)
    deck(xe, ys)
    xn = [-LX, -3936, -VX, -2272, -ESC, -448, 448, ESC, 2272, VX, 3936, LX]
    for x in (-2736, 0, 2736):
        under_lights.add((x, (VN - 736 + VN) // 2))
    deck(list(zip(xn[:-1], xn[1:])), [(NL, VN - 736), (VN - 736, VN)],
         top_pic=lambda x1, y1, x2, y2: ESC_LANDING if (y2 == VN and -ESC <= x1 and x2 <= ESC) else FLOOR_CHK_D)

    # deck edge: railing on a fascia (one masked picture, both sides, blocking), widths about 512
    def edge_row(fixed, a, b, vertical, ang):
        L = b - a
        n = max(1, int(round(L / 512.0)))
        base = (L // n) // 16 * 16
        extra = (L - n * base) // 16
        pos = a
        for i in range(n):
            w = base + (16 if i < extra else 0)
            c = pos + w // 2
            x, y = (fixed, c) if vertical else (c, fixed)
            m.sprite(x, y, GALLERY_EDGE, z=STRIPF, ang=ang, xrepeat=w // 16, yrepeat=32, cstat=S_WALL | S_BLOCK)
            pos += w

    edge_row(-VX - 8, VN, LS, True, 0)
    edge_row(VX + 8, VN, 2816, True, 1024)     # no railing beside the kiosk (secret: jump onto its roof)
    edge_row(VN - 8, -VX, -ESC, False, 512)
    edge_row(VN - 8, ESC, VX, False, 512)

    # ==================================================================================== escalators
    esc_ceil = Surface(BAYC, picnum=CEIL, shade=6)
    ramp_w = ramp(m, rect(-1216, VN, -64, ESC_BOT), edge=2, z_low=0, z_high=L2, ceil=esc_ceil, floor_tex=ESC_STEPS,
                  name='escalator_w')
    ramp_e = ramp(m, rect(64, VN, 1216, ESC_BOT), edge=2, z_low=0, z_high=L2, ceil=esc_ceil, floor_tex=ESC_STEPS,
                  name='escalator_e')
    rails = []
    for (x1, x2) in ((-ESC, -1216), (-64, 64), (1216, ESC)):
        rails.append(ramp(m, rect(x1, VN, x2, ESC_BOT), edge=2, z_low=-6144, z_high=L2 - 6144, ceil=esc_ceil,
                          floor_tex=TRIM, name='balustrade'))
    plate = m.sector(rect(-ESC, ESC_BOT, ESC, SKY_N), Surface(0, picnum=ESC_LANDING), Surface(BAYC, picnum=CEIL, shade=6),
                     name='landing_bottom')
    m.style_between(plate, beam_n, W(BEAM, units=1024, shade=4))     # (round 6b: the eaves beam's back)
    for r in rails:
        for bay in (bay_w, bay_e):
            m.style_between(bay, r, W(ESC_SIDE, units=(1024, 512), restart=True))
        m.style_between(plate, r, W(TRIM, units=512))
        m.style_between(arc_n, r, W(TRIM, units=512))
        for e in (ramp_w, ramp_e):
            m.style_between(e, r, W(TRIM, units=(512, 384)))
    for e in (ramp_w, ramp_e):
        m.style_between(arc_n, e, W(ESC_SIDE, units=(1024, 512), restart=True))
    # the glazed gable end above the escalator bay
    for (x1, x2, cn) in cols:
        for nb in (bay_w, bay_e, plate):
            m.style_between(sky[(cn, 0)], nb, W(SKY_GLASS, units=(2048, 2048), shade=2))   # (round 5: 128 x 128)
    # stopped: OUT OF ORDER and cones at the bottom of the west one.  (Round 6b, play-test report 10: "this sign is
    # odd, as if standing up": a face sprite on the floor, turning with the view, and the ROM's picture is a sign
    # hung askew.  Now it is taped to the west balustrade's inner panel at the foot, where a crooked sign belongs;
    # the escalator is walked up, so nothing is strung across it.  The cones are the mall's own, TRAFFIC_CONE: the
    # ROM's ended in a dark line as wide as its tile, a hard black bar under each cone)
    wsprite(m, -1216 + 8, -2428, 0, OUT_OF_ORDER, z=-2800, xr=14, yr=14, shade=2)
    m.sprite(-1000, -2120, TRAFFIC_CONE, z=None, xrepeat=20, yrepeat=20, cstat=CONE_CSTAT)
    m.sprite(-260, -2140, TRAFFIC_CONE, z=None, xrepeat=20, yrepeat=20, cstat=CONE_CSTAT | S_XFLIP)
    wsprite(m, 0, ESC_BOT + 64, 512, SIGN_UPPER, z=-18432, xr=32, yr=32)
    # escalator bay ceiling lights
    # (round 5b, ATR-214 / INT-73: one of the four left lit, the near one; the far pair dead and broken, so the far
    # end is dimmer: a lit tile has no distance fade)
    for (lx, ly, state) in ((-2560, -4608, 'dead'), (2048, -4608, 'broken'), (-2560, -3072, 'broken'),
                            (2048, -3072, 'lit')):
        ceiling_light(m, lx, ly, BAYC, 0, FLOOR_CHK, pic=CEIL_LIGHT_BROKEN if state == 'broken' else CEIL_LIGHT,
                      shade={'lit': -6, 'broken': 4, 'dead': 16}[state])
    # (round 5, INT-66) two tiles gone from the bays' ceiling, on the floor under them; one hangs by its edge
    for (hx, hy, tiles) in ((-2048, -5632, ((-1850, -5300, 400), (-1500, -5500, 1300))),
                            (2560, -3840, ((2800, -3500, 900),))):
        ceiling_hole(m, hx, hy, BAYC, 0, FLOOR_CHK, floor_shade=6)
        for (fx, fy, fa) in tiles:
            floor_sprite(m, fx, fy, CEIL, *fit(CEIL, 448), ang=fa, shade=8)
    ramp_sprite(m, (2816, -3836, BAYC), (2816, -3600, BAYC + 6144), 448, CEIL, shade=10)

    # ==================================================================================== atrium props
    # second planter (west, under the skylight)
    # (round 5b, ATR-218 / FIX-166: no pot on the soil and no loose potted agave beside it: ROM grasses on the soil,
    # and the vine-grown face (ROM 249) on the rim's south side, the foliage over its edge)
    w0 = sky[('w', 0)]
    planter(m, -2816, -1536, -1792, -768, lambda a, b: gable(a, b, SKY_GLASS), [])
    faces(w0, rect(-2816, -1536, -1792, -768), W(PLANTER_SIDE, units=(512, 512), restart=True))
    w0.set_wall((-1792, -768), (-2816, -768), W(249, units=(1024, 1024), restart=True, shade=2,
                                                cstat_remove=W_ALIGNBOTTOM))
    for (gx, gy, pic, size, ga) in ((-2560, -1250, 1219, 22, 300), (-2080, -1000, 803, 20, 1100),
                                    (-2300, -1300, 1219, 16, 1700), (-2620, -960, 803, 16, 500)):
        floor_sprite(m, gx, gy, pic, size, size, ang=ga)
    # kiosk BIG BITE: a solid booth whose canopy roof is a secret (jump down from the east gallery)
    kx1, ky1, kx2, ky2 = 1792, 2560, 2816, 3584
    kiosk = m.sector(rect(kx1, ky1, kx2, ky2), Surface(-16384, picnum=AWNING_TOP, shade=2), gable(kx1, kx2, SKY_GLASS),
                     first_wall=3, wall=W(KIOSK_FRONT, units=(1024, 1024)), name='kiosk')
    m.style_between(sky[('e', 4)], kiosk, W(KIOSK_FRONT, units=(1024, 1024), restart=True))
    secret(kiosk)
    item(m, (kx1 + kx2) // 2, 3072, T.SHIELD)
    # awning band around the roof edge (two sprites per side), sign on top
    kcx = (kx1 + kx2) // 2
    for (cx, cy, ang, horiz) in ((kcx, ky2 + 40, 512, True), (kcx, ky1 - 40, 1536, True),
                                 (kx1 - 40, 3072, 1024, False), (kx2 + 40, 3072, 0, False)):
        for d in (-288, 288):
            x, y = (cx + d, cy) if horiz else (cx, cy + d)
            wsprite(m, x, y, ang, AWNING_BAND, z=-14336, xr=36, yr=32, cstat=S_WALL)
    wsprite(m, kcx, ky2 + 48, 512, SIGN_BIGBITE, z=-18688, xr=24, yr=24)
    wsprite(m, kx1 - 48, 3072, 1024, SIGN_BIGBITE, z=-18688, xr=24, yr=24)
    # banners hanging from the skylight beams (two one-sided sprites back to back)
    for (bx, by) in ((-1700, -1024), (1800, 1300)):
        wsprite(m, bx, by + 2, 512, BANNER, z=L2 - 2048, xr=36, yr=36)
        wsprite(m, bx, by - 2, 1536, BANNER, z=L2 - 2048, xr=36, yr=36)
    # vines hanging from the gallery fascia over the arcades
    def vine(x, y, ang, pic):
        h = 768 if pic == VINES_LONG else 384
        wsprite(m, x, y, ang, pic, z=L2 + 2048 + h * 16, xr=24, yr=24, cstat=S_WALL)
    # (round 5b, ATR-209 / INT-80: 17 thin strands gave a few lines at the gallery edge: now 7 strands, and four
    # dense curtains (22697, two-sided) facing the reference view, two from the escalator bays' lintels and two
    # from the north gallery's fascia, of mixed lengths; vines down three columns' south faces)
    for (y, pic) in ((-4900, VINES_LONG), (-700, VINES_LONG), (1100, VINES_SHORT), (3400, VINES_LONG)):
        vine(-VX - 4, y, 0, pic)
    for (y, pic) in ((-5200, VINES_SHORT), (-1800, VINES_LONG), (1700, VINES_LONG)):
        vine(VX + 4, y, 1024, pic)
    # (round 6b: the north pair from the eaves beam's underside, the lintel now)
    for (x, y, top, xr_, yr_) in ((-2200, SKY_N + 64, beam_z + 256, 32, 26), (2000, SKY_N + 64, beam_z + 256, 28, 20),
                                  (-2900, VN - 8, L2 + 2048, 32, 22), (1900, VN - 8, L2 + 2048, 26, 18)):
        wsprite(m, x, y, 512, VINE_CURTAIN, z=top + 128 * yr_ * 4, xr=xr_, yr=yr_, cstat=S_WALL)
    for (px, py) in ((-3392, 2752), (-3392, 192), (-2496, VN - 192)):
        wsprite(m, px + 64, py + 128 + 4, 512, VINES_LONG, z=L2 + 2048 + 128 * 20 * 4, xr=16, yr=20)
    # fallen A-frame sign, shopping cart, litter
    ramp_sprite(m, (180, 1640, 0), (470, 1930, -224), 320, WOOD_DARK)           # the back leaf, under it
    ramp_sprite(m, (150, 1700, -8), (440, 1990, -232), 320, AFRAME)              # the lettered leaf, face up
    vox(m, -1100, 3250, VOX_CART, ang=300)                       # off the walk to the escalators
    xr, yr = fit(ROSE_BOX, 448)
    m.sprite(-2300, -400, ROSE_BOX, z=None, xrepeat=xr, yrepeat=yr, ang=300)
    item(m, -2050, -300, T.SHOTGUNAMMO)
    for (x, y, pic, s, a) in ((600, 2300, LITTER_PAPER, 30, 100), (-300, 1300, LITTER_CANS, 28, 600),
                              (1200, -400, LITTER_PAPER, 28, 1500), (-1200, -2800, LITTER_CANS, 26, 300),
                              (2400, -1600, LEAVES, 30, 900), (-2700, 2900, LEAVES, 34, 1200),
                              (1300, 3900, LITTER_PAPER, 30, 800), (2800, 1900, LITTER_CANS, 26, 1800),
                              (-2900, -400, LEAVES, 30, 400), (2000, -5200, LITTER_PAPER, 28, 1100)):
        floor_sprite(m, x, y, pic, s, s, ang=a)
    ramp_sprite(m, (900, -640, 0), (1500, -520, -512), 512, BANNER)       # a sale banner come down, on a box
    # (round 5, INT-67) a second kiosk, shut: its roll-down shutters locked on the long sides, its awning torn (one
    # band hanging, one on the floor); a third knocked over on its side; benches (one overturned), carts, litter
    sk = m.sector(rect(2176, -1408, 3008, -768), Surface(-12288, picnum=AWNING_TOP, shade=2), gable(2176, 3008, SKY_GLASS),
                  first_wall=3, wall=W(KIOSK_WOOD, units=(512, 512)), name='kiosk_shut')
    e0 = sky[('e', 0)]
    faces(e0, rect(2176, -1408, 3008, -768), W(KIOSK_WOOD, units=(640, 768), restart=True, shade=2))
    e0.set_wall((2176, -1408), (3008, -1408), W(SHUTTER_SLATS, units=(832, 768), restart=True))
    e0.set_wall((3008, -768), (2176, -768), W(SHUTTER_SLATS, units=(832, 768), restart=True))
    e0.set_wall((3008, -1408), (3008, -768), W(SHUTTER_SLATS, units=(640, 768), restart=True))
    # (round 5b, ATR-212: the bands 2048 lower, their tops at the roof's edge: they stood over it like flags)
    for (x, y, a) in ((2384, -1448, 1536), (2800, -1448, 1536), (2384, -728, 512), (2136, -1088, 1024)):
        wsprite(m, x, y, a, AWNING_BAND, z=-8192, xr=26, yr=32, cstat=S_WALL)
    ramp_sprite(m, (2800, -730, -12032), (2800, -540, -5376), 416, AWNING_BAND)          # torn, hanging
    floor_sprite(m, 3110, -1000, AWNING_BAND, 26, 32, ang=572)
    # (round 5b, ATR-212: it read as a low crate and could be climbed from the east (its low edge 4096, under the
    # step): its high edge at the kiosk's depth, 10240, sloping steeply to 6144, and its faces block, as DESIGN
    # always said; its awning hangs from the high edge, propped down to the floor)
    tk = m.sector(rect(-2944, 2240, -2176, 2880), Surface(-10240, picnum=KIOSK_FRONT, shade=4, stat=RELATIVE | SMOOSH).slope_to((-2176, 0), -6144),
                  gable(-2944, -2176, SKY_GLASS), first_wall=3, wall=W(KIOSK_WOOD, units=(512, 512)), name='kiosk_tipped')
    faces(sky[('w', 4)], rect(-2944, 2240, -2176, 2880), W(KIOSK_WOOD, units=(512, 640), restart=True, shade=4,
                                                           cstat_add=W_BLOCK))
    ramp_sprite(m, (-2960, 2560, -10112), (-3300, 2560, -1024), 576, AWNING_BAND)      # its awning, propped
    floor_sprite(m, -2050, 2950, KIOSK_MENU, *fit(KIOSK_MENU, 384), ang=1400)
    bench(m, -2304, -400, 512)        # (round 6: its back to the planter; a block bench, clear of the light pools)
    bench(m, 2700, 900, 1024)
    m.sprite(2300, 2250, VOX_BENCH, z=None, ang=300, xrepeat=VOX_REP.get(VOX_BENCH, 40),
             yrepeat=VOX_REP.get(VOX_BENCH, 40), cstat=S_BLOCK | S_YFLIP, clipdist=16)   # overturned
    vox(m, 2500, 560, VOX_CART_DOWN, ang=700)
    vox(m, -1500, -1700, VOX_CART, ang=1400)
    for (cx, cy, a) in ((-2200, -1750, 300), (900, -1400, 1200), (-600, 600, 700), (1600, 1500, 100),
                        (-1800, 2550, 1700), (300, 3400, 900), (2650, -300, 400), (-2900, 1350, 1500)):
        for (dx, dy, pic, s) in ((0, 0, LITTER_PAPER, 28), (110, 70, LITTER_CANS, 24), (-90, 120, LEAVES, 30)):
            floor_sprite(m, cx + dx, cy + dy, pic, s, s, ang=(a + dx * 3) & 2047)

    # ==================================================================================== shops (two floors)
    # Inside, a shop's front wall takes the shop's own wall (bottom-aligned: the picture's bands meet above and
    # below the windows).
    # Ground shops (layer 0, floor 0, ceiling GC) under upper shops (layer 1, floor L2).  Each opens on
    # its own piece of the arcade's back wall; where a shop of the other floor fronts the arcade, the ground
    # shop stops 64 units back (x -4800 / 4800) so that wall belongs to the upper shop's openings only.
    jamb = W(SF_POST, units=(256, 1024))    # (report 13) the aluminium post's profile in the reveals
    UP_SILL, UP_TOP = L2 + kz(-2048), L2 + kz(-11520)    # upper shop windows (painted fronts: L2-11520..L2-1024, x K)
    LO_SILL, LO_TOP = kz(-1280), kz(-14080)             # ground shop windows (painted fronts: -14080..-1280, x K)

    def openings(x1, x2, spans, layer, prefix, floor_pic):
        """Window / door sectors in the back wall strip x1..x2 for spans (y1, y2, kind)."""
        up = layer == 1
        for i, (y1, y2, kind) in enumerate(spans):
            r = rect(x1, y1, x2, y2)
            if kind == 'door':
                m.sector(r, Surface(L2 if up else 0, picnum=floor_pic), Surface(UP_TOP if up else LO_TOP, picnum=TRIM),
                         wall=jamb, layer=layer, name='%s_door' % prefix)
            else:
                glazed(m, r, sill_z=UP_SILL if up else LO_SILL, top_z=UP_TOP if up else LO_TOP, wall=jamb,
                       sill_tex=SF_RAIL, top_tex=SF_RAIL, layer=layer, name='%s_window%d' % (prefix, i))

    # --- shopfronts (round 6b, play-test reports 8 and 9: the painted fronts "flat, muddy and repeated"; each shop
    # its own front, "glass with interior visible, a rolling shutter half down, boarded with graffiti/posters, a
    # gate", fewer and thicker frames with real profiles, a proper sign fascia per shop, on every row, ground floor
    # and gallery).  The back walls keep one picture a bay (BAYS_: the frame only now, two bevelled pilasters, the
    # transom, the fascia boards and the deck's slab edge, the glazing dark and empty).  Where no real window or door
    # cuts a storey of a bay, the ROM's own pieces stand in its glazing, by tile number, as wall sprites in front of
    # it (the nearer drawn over the farther): the rolling shutter (3883) down, or half down over bare shelving in the
    # dark (4193); glass (503, translucent) over a dim interior (fridges 4181, boxed goods 3939, shelves 866); planks
    # over a boarded window (4428) or a pair of plywood sheets (821, 822, one tagged), a poster on them; a chain-link
    # gate (962, two leaves) over the dark (4196).  Every shop a sign on its fascia: a new plate, or its own sign
    # from inside; TOY BUNKER and IRON PUMP had theirs.
    SF_GROUND, SF_UPPER = (96, 1216, 1560, 1980), (2912, 3948, 3990, 4300)   # glazing, fascia (z / 16 over the floor)
    SF_WALLS = {'W': (0, lambda d, t: (-LX + d, t)), 'E': (1024, lambda d, t: (LX - d, t)),
                'N': (512, lambda d, t: (t, NL + d)), 'S': (1536, lambda d, t: (t, LS - d))}

    def shopfront(wall, lo, hi, storey, kind=None, sign=None, inside=None, poster=None):
        ang, at = SF_WALLS[wall]
        g0, g1, f0, f1 = SF_UPPER if storey else SF_GROUND
        cw, hz, c = (hi - lo) * 106 // 128, g1 - g0, (lo + hi) // 2      # the glazing inside the frame

        def put(pic, d, t, w, h, u, shade=4, cstat=S_WALL | S_ONESIDED):
            xr, yr = fit(pic, w, h)
            x, y = at(d, t)
            wsprite(m, x, y, ang, pic, z=-16 * u, xr=xr, yr=yr, shade=shade, cstat=cstat, layer=0)

        dim = S_WALL | S_ONESIDED | S_NOSHADE                               # (the interiors keep their own dark)
        # (report 13) the shutters weathered (dirt up the foot, rust from the joints, dents, a lock box: our marks
        # over the ROM's shutter), two with a tag; the glass our smoked pane, two cracked, one broken through
        nth = sf_count[kind] = sf_count.get(kind, -1) + 1
        if kind == 'shutter':
            put(C_ROLLDOWN, 16, c, cw, hz, g0, shade=6)
            put(SHUTTER_WEATHER[nth % 2], 18, c, cw, hz, g0, shade=8)
            if nth in (1, 4):
                tag = GRAFFITI_LIVE if nth == 1 else GRAFFITI_WOLV
                tw, th = tile_size(tag)
                put(tag, 20, c - cw // 8, cw * 5 // 8, cw * 5 // 8 * th // tw, g0 + hz // 4, shade=10)
        elif kind == 'half':
            put(SHELF_DARK, 8, c, cw, hz, g0, shade=22, cstat=dim)
            put(C_ROLLDOWN, 20, c, cw, hz * 11 // 20, g1 - hz * 11 // 20, shade=6)
            put(SHUTTER_WEATHER[(nth + 1) % 2], 22, c, cw, hz * 11 // 20, g1 - hz * 11 // 20, shade=8)
        elif kind == 'glass':
            put(inside, 8, c, cw, hz, g0, shade=18, cstat=dim)
            pane = (GLASS_DARK, GLASS_DARK_CRACKED, GLASS_DARK, GLASS_DARK_BROKEN, GLASS_DARK, GLASS_DARK_CRACKED,
                    GLASS_DARK)[nth % 7]
            put(pane, 20, c, cw, hz, g0, shade=6, cstat=S_WALL | S_ONESIDED | S_TRANS)
        elif kind == 'boards':
            put(PLANKS, 12, c, cw, hz, g0, shade=6)
        elif kind == 'plywood':
            put(PLYWOOD, 12, c - cw // 4, cw // 2, hz, g0, shade=6)
            put(PLYWOOD_TAGGED, 12, c + cw // 4, cw // 2, hz, g0, shade=6)
        elif kind == 'gate':
            put(SHELF_EMPTY, 8, c, cw, hz, g0, shade=24, cstat=dim)
            for k in (-1, 1):
                put(C_MESH, 20, c + k * cw // 4, cw // 2, hz, g0, shade=8)
        if poster is not None:
            tw, th = tile_size(poster)
            put(poster, 24, c + cw // 5, 448 * tw // th, 448, g0 + hz // 4)
        if sign is not None:
            tw, th = tile_size(sign)
            w = min(896, (hi - lo) * 7 // 10, (f1 - f0 - 64) * tw // th)
            h = w * th // tw
            put(sign, 8, c, w, h, f0 + (f1 - f0 - h) // 2, shade=-2)

    # wall, bay (from, to), storey (0 ground, 1 gallery), front where no opening (None: a shop's real windows),
    # sign, interior or poster
    sf_count = {}
    SHOPFRONTS = (
            ('W', -7616, -6144, 0, 'shutter', SIGN_SHOE_BARN, {}),          # (the jammed shutter of the banner)
            ('W', -7616, -6144, 1, None, SIGN_VIDEO_VAULT, {}),
            ('W', -6144, -4928, 1, 'glass', SIGN_HOBBY, dict(inside=CEREAL)),
            ('W', -4928, -3712, 1, 'boards', SIGN_VITAMIN, dict(poster=3586)),
            ('W', -3712, -2432, 0, 'half', SIGN_PHOTO, {}),
            ('W', -2432, -1152, 0, 'gate', SIGN_KEYS, {}),
            ('W', -1152, 128, 0, None, SIGN_OPTICS, {}),
            ('W', -1152, 128, 1, 'glass', None, dict(inside=SHELF_GOODS)),   # (TOY BUNKER's, its sign beside)
            ('W', 128, 1408, 1, 'shutter', SIGN_TRAVEL, {}),
            ('W', 1408, 2688, 0, None, SIGN_SPIN_CITY, {}),
            ('W', 1408, 2688, 1, 'plywood', SIGN_BOOKS, dict(poster=3590)),
            ('W', 2688, 3968, 0, 'boards', None, dict(poster=GRAND_OPENING)),  # (SPIN CITY's end, shut)
            ('W', 2688, 3968, 1, None, SIGN_ZAP_ZONE, {}),
            ('S', -4672, -3200, 0, 'shutter', SIGN_WATCH, {}),
            ('S', -4672, -3200, 1, 'gate', SIGN_PERFUME, {}),
            ('N', -4672, -3392, 0, None, SIGN_SUGAR_RUSH, {}),
            ('N', -4672, -3392, 1, 'glass', SIGN_CARDS, dict(inside=SHELF_GOODS)),
            ('N', -3392, -2112, 1, 'half', None, {}),
            ('N', -2112, -704, 0, 'glass', SIGN_YOGURT, dict(inside=FRIDGES)),
            ('N', -704, 704, 0, 'shutter', SIGN_JEWELERS, {}),
            ('N', -704, 704, 1, None, SIGN_FOOD_COURT, {}),
            ('N', 704, 2112, 0, 'plywood', SIGN_TUX, dict(poster=3587)),
            ('N', 2112, 3392, 1, 'glass', SIGN_COMICS, dict(inside=CEREAL)),
            ('N', 3392, 4672, 0, None, SIGN_BYTE_SHACK, {}),
            ('N', 3392, 4672, 1, 'shutter', None, {}),
            ('E', -7616, -6144, 0, 'gate', SIGN_PHARMACY, {}),
            ('E', -7616, -6144, 1, 'boards', None, dict(poster=3760)),
            ('E', -6144, -4864, 0, 'glass', SIGN_CANDLES, dict(inside=SHELF_GOODS)),
            ('E', -6144, -4864, 1, None, SIGN_CINEMA_NEON, {}),
            ('E', -4864, -3584, 0, 'shutter', SIGN_TOBACCO, {}),
            ('E', -3584, -2304, 0, 'half', SIGN_TAILOR, {}),
            ('E', -3584, -2304, 1, None, SIGN_BRANDTS, {}),
            ('E', -2304, -1024, 0, 'boards', None, dict(poster=GRAND_OPENING)),
            ('E', -1024, 256, 0, None, SIGN_AMMO_DEPOT, {}),
            ('E', -1024, 256, 1, 'glass', SIGN_MUSIC_BOX, dict(inside=CEREAL)),
            ('E', 256, 1536, 1, 'plywood', None, dict(poster=3585)),
            ('E', 1536, 2752, 0, 'gate', SIGN_LUGGAGE, {}),
            ('E', 1536, 2752, 1, None, SIGN_PET_PANIC, {}),
            ('E', 2752, 3968, 0, None, SIGN_GAME_OVER, {}),
            ('E', 2752, 3968, 1, 'boards', SIGN_HAIR, dict(poster=3770)),
            ('S', 3200, 4672, 0, 'half', None, {}),
            ('S', 3200, 4672, 1, 'shutter', None, {}))
    for (wall, lo, hi, storey, kind, sign, kw) in SHOPFRONTS:
        shopfront(wall, lo, hi, storey, kind, sign, **kw)

    # (round 6b, report 13: the painted frames "look like cartoons") the frames are the ROM's own steel, by number,
    # as wall sprites in front of the back wall's steel sheet: a post (SF_POST, an aluminium profile) on every
    # bay's edge, both storeys, floor to the deck or the gallery's ceiling; a rail (SF_RAIL, a steel profile) along
    # the foot and the top of each fascia, and under and over the glazing where the ROM's pieces stand in it (where
    # a shop's real windows and door cut the wall their own jambs are the frame).  The posts 8 in front of the
    # rails, the rails 4 in front of the pieces (the renderer sorts them by their centres)
    def fput(wall, pic, d, t, w, h, u, shade=6):
        ang, at = SF_WALLS[wall]
        xr, yr = fit(pic, w, h)
        x, y = at(d, t)
        wsprite(m, x, y, ang, pic, z=-16 * u, xr=xr, yr=yr, shade=shade, layer=0)

    edges = collections.defaultdict(set)
    for (wall, lo, hi, storey, kind, sign, kw) in SHOPFRONTS:
        edges[wall].update((lo, hi))
    for wall, es in sorted(edges.items()):
        for e in sorted(es)[1:-1]:          # (not at the wall's ends: the corner is the frame there; 64 wide, a post
            fput(wall, SF_POST, 36, e, 64, 2672, 0)                       # cost 4P fps as a tall sprite) (to the
            fput(wall, SF_POST, 36, e, 64, 4480 - 2688, 2688)             # deck's ceiling tiles)
    rails = collections.defaultdict(set)                                # (wall, z) -> the bays it runs along
    for (wall, lo, hi, storey, kind, sign, kw) in SHOPFRONTS:
        g0, g1, f0, f1 = SF_UPPER if storey else SF_GROUND
        for z in (f0, f1):
            rails[wall, z].add((lo, hi))
        if kind is not None:                    # under and over the bay's pieces: one a bay, centred on them (the
            for z in (g0, g1) if f0 - g1 > 64 else (g0,):     # renderer sorts sprites by their centres: a long
                fput(wall, SF_RAIL, 28, (lo + hi) // 2, hi - lo - 96, 48, z - 24, shade=4)    # rail went behind
                # the glass); upstairs the fascia's foot is the glazing's head
    for (wall, lo, hi) in sorted({(w_, l_, h_) for (w_, l_, h_, s_, k_, g_, kw_) in SHOPFRONTS}):
        st = {s_ for (w_, l_, h_, s_, k_, g_, kw_) in SHOPFRONTS if (w_, l_, h_) == (wall, lo, hi)}
        for storey in {0, 1} - st:                                      # (a storey with no entry: its fascia rails)
            g0, g1, f0, f1 = SF_UPPER if storey else SF_GROUND
            for z in (f0, f1):
                rails[wall, z].add((lo, hi))
    # the fascia's rails: one across neighbouring bays, behind their posts, up to 4000 long (xrepeat 250), broken
    # at a post.  (4P fps in the galleries: the rails cost about 7 %, the posts about 3 %; a wall sprite's cost goes
    # with the screen width it spans, not with how many: 168 rails a bay or 82 long ones cost much the same)
    for (wall, z), bays_ in sorted(rails.items()):
        run = []
        for (lo, hi) in sorted(bays_) + [(None, None)]:
            if run and (lo != run[-1][1] or hi - run[0][0] - 96 > 4000):
                a, b = run[0][0], run[-1][1]
                fput(wall, SF_RAIL, 28, (a + b) // 2, b - a - 96, 48, z - 24, shade=4)
                run = []
            if lo is not None:
                run.append((lo, hi))

    # --- SPIN CITY (ground, west): under TOY BUNKER and ZAP ZONE; the record store: LP shelving all round (one
    # picture ceiling to floor), four crate bins of records, a guitar wall; the back stair door
    # (round 6b: OPTICS taken out of its east side, 64 of wall round it; the bins north of it shortened)
    spin = m.sector([(-7232, -3712), (-4800, -3712), (-4800, -1344), (-6272, -1344), (-6272, 128), (-4736, 128),
                     (-4736, 2688), (-4800, 2688), (-4800, 3968), (-7232, 3968)],
                    Surface(0, picnum=TILE_FLOOR, shade=2), Surface(GC, picnum=CEIL, shade=2),
                    wall=W(STONE_PANEL, units=1024, cstat=W_ALIGNBOTTOM, shade=4), name='spin_city')
    for (y0, y1, lp) in ((-3584, -384, LP_LOOTED), (-384, 3072, LP_WALL_B)):   # LP shelving bays (one picked over)
        R.shelf_bays(m, spin, (-7232, y0), (-7232, y1), bay=1024, goods=lp, goods_units=(512, 1024), tiers=1, shade=4)
    bin_w = W(BIN_FRONT, units=(512, 288))          # the room's side of a bin, pegged to the bin's top
    for r in (rect(-6528, -2944, -6272, -1792), rect(-5760, -2944, -5504, -1792),
              rect(-6528, 640, -6272, 2560), rect(-5760, 640, -5504, 2560)):
        b = m.sector(r, Surface(-4608, picnum=SHELF_WOOD_TOP, shade=2), Surface(GC, picnum=CEIL, shade=2),
                     wall=bin_w, name='record_bin')
        m.style_between(spin, b, bin_w)
        (x1, y1), (x2, y2) = r[0], r[2]
        bed = m.sector(rect(x1 + 32, y1 + 32, x2 - 32, y2 - 32), Surface(-4096, picnum=BIN_TOP, shade=4, stat=SWAPXY),
                       Surface(GC, picnum=CEIL, shade=2), wall=W(R.SHELF_WOOD, units=(256, 32), restart=True),
                       name='record_bin_bed')
        m.style_between(b, bed, W(R.SHELF_WOOD, units=(256, 32), restart=True))
    xr, yr = fit(GUITAR_WALL, 1280)
    wsprite(m, -6144, -3712 + 8, 512, GUITAR_WALL, z=-3072, xr=xr, yr=yr, shade=-2, layer=0)
    xr, yr = fit(SIGN_NO_STAIRWAY, 512)                     # Wayne's World
    wsprite(m, -5120, -3712 + 8, 512, SIGN_NO_STAIRWAY, z=-7168, xr=xr, yr=yr, shade=-4, layer=0)
    xr, yr = fit(BANNER_EMPIRE, 1536)                       # Empire Records
    wsprite(m, -6016, 3968 - 8, 1536, BANNER_EMPIRE, z=-9728, xr=xr, yr=yr, shade=-2, layer=0)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(-LX - 64, -LX, [(248, 1288, 'win'), (1528, 1848, 'win'), (1848, 2248, 'door'), (2248, 2568, 'win')],
             0, 'spin', TILE_FLOOR)
    enemy(m, -5300, 400, T.LIZTROOP, ang=0, layer=0)               # (round 6b: was at -5900, 200, by OPTICS's wall)
    item(m, -5100, -3300, T.AMMO, layer=0)
    m.sprite(-6700, -3400, T.BOX, z=None, xrepeat=32, yrepeat=32, layer=0)
    wsprite(m, -7232 + 6, 3584, 0, EXIT_SIGN, z=-15360, xr=32, yr=32, layer=0)

    # --- OPTICS (ground, west; round 6b, play-test report 9: "at least this OPTICS row: one real shop you can walk
    # into, with a proper interior"): an optician's in the third bay of its frontage, taken out of SPIN CITY's east
    # side under TOY BUNKER, 64 of wall round it (TOY BUNKER gave up its window over this bay: a Build wall has one
    # sector behind it).  Window, door, window; inside, two boards of frames on hooks (a third of them gone), the eye
    # chart, two glass display counters either side of the aisle, one case's glass smashed over the floor; its light
    # over the aisle still works (set with the shops' pools, below)
    optics = m.sector(rect(-6208, -1280, -4736, 64), Surface(0, picnum=OPTICS_CARPET, shade=4),
                      Surface(GC, picnum=CEIL, shade=4), wall=W(STONE_PANEL, units=1024, cstat=W_ALIGNBOTTOM, shade=4),
                      name='optics')                    # (the shops' panelling, as SPIN CITY's)
    xr, yr = fit(OPTICS_FRAMES, 512)
    for y in (-864, -352):
        wsprite(m, -6208 + 8, y, 0, OPTICS_FRAMES, z=-6144, xr=xr, yr=yr, layer=0)
    xr, yr = fit(EYE_CHART, 256)
    wsprite(m, -6016, -1280 + 8, 512, EYE_CHART, z=-10240, xr=xr, yr=yr, layer=0)
    for (y0, y1, front) in ((-1088, -896, -896), (-320, -128, -320)):
        case = rect(-5760, y0, -4992, y1)
        R.blk(m, optics, case, 9216, WOOD_DARK, shade=4, name='optics_case')
        faces(optics, case, W(WOOD_DARK, units=(512, 512), shade=6, restart=True))
        optics.set_wall((-5760, front), (-4992, front), W(OPTICS_CASE, units=(768, 576), shade=2, restart=True))
    for (x, y, t) in ((-5500, -820, 0), (-5260, -760, 2), (-5380, -700, 1)):          # the smashed case's glass
        floor_sprite(m, x, y, GLASS_SHARDS[t], 24, 24, ang=(x * 7) & 2047, shade=4, layer=0)
    openings(-LX - 64, -LX, [(-1040, -752, 'win'), (-752, -304, 'door'), (-304, 16, 'win')], 0, 'optics',
             OPTICS_CARPET)

    # --- TOY BUNKER (upper, west): above SPIN CITY's north half; toy shelving, the GOOD GUYS doll (Child's Play),
    # TURBO MAN sold out (Jingle All the Way)
    tb = m.sector(rect(-7232, -3712, -4736, 128), Surface(L2, picnum=CARPET, shade=4), Surface(L2C, picnum=CEIL, shade=4),
                  wall=W(WALL_TOY, units=1024, cstat=W_ALIGNBOTTOM, shade=4), layer=1, name='toy_bunker')
    gg = rect(-6240, -3696, -5792, -3504)                   # the GOOD GUYS box: a block, its front the doll's box
    R.blk(m, tb, gg, 14336, WOOD_DARK, shade=4, name='good_guys_box')
    faces(tb, gg, W(WOOD_DARK, units=(512, 512), shade=6, restart=True))
    tb.set_wall((-6240, -3504), (-5792, -3504), W(GOOD_GUYS, units=(448, 896), shade=-2, restart=True))
    st = dict(goods=TOY_WALL, goods_units=(512, 1024), shade=4)
    R.shelf_run(m, tb, (-7232, -3584), (-7232, -2656), **st)
    R.shelf_bays(m, tb, (-7232, -1952), (-7232, 0), bay=1024, **st)
    for gy in (-2880, -704):                                # gondola islands of boxed toys
        R.bin_gondola(m, tb, -5664, gy, 0, L=1152, bins=TOY_GONDOLA, top=SHELF_GOODS, shade=4,
                      bin_units=(768, 768))
    bx_, by_ = fit(PRIZE_BEAR, 160)
    m.sprite(-5000, -2000, PRIZE_BEAR, z=None, xrepeat=bx_, yrepeat=by_, ang=700, shade=4, layer=1)
    for (x, y, a) in ((-6700, -1500, 300), (-5300, -3300, 1200), (-6050, -400, 1800)):      # bears face down
        floor_sprite(m, x, y, PRIZE_BEAR, bx_, by_, ang=a, layer=1)
    for (x, y) in ((-6800, -2300), (-6700, -900), (-5150, -1400)):                         # toy boxes on the floor
        m.sprite(x, y, T.BOX, z=None, xrepeat=24, yrepeat=24, shade=6, layer=1)
    xr, yr = fit(SIGN_TURBO, 640)
    wsprite(m, -6016, 128 - 8, 1536, SIGN_TURBO, z=L2 - 5120, xr=xr, yr=yr, shade=-4, layer=1)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    # (round 6b: its window at -1032..8 gave way to OPTICS's front, below it)
    openings(-LX - 64, -LX, [(-3592, -2552, 'win'), (-2312, -2032, 'win'), (-2032, -1552, 'door'),
                             (-1552, -1272, 'win')], 1, 'tb', CARPET)
    wsprite(m, -LX + 6, -1792, 0, SIGN_TOY, z=UP_TOP - 128, xr=28, yr=18)
    enemy(m, -6000, -1900, T.LIZTROOP, ang=0, layer=1)
    item(m, -6500, -3400, T.FIRSTAID, layer=1)
    item(m, -6500, -400, T.AMMO, layer=1)
    m.sprite(-5300, -3300, T.BOX, z=None, xrepeat=32, yrepeat=32, layer=1)
    cb = rect(-7216, -2528, -7024, -2080)                   # Star Wars: the carbonite slab as a block
    R.blk(m, tb, cb, 14336, WOOD_DARK, shade=6, name='carbonite')
    faces(tb, cb, W(TRIM, units=(512, 512), shade=8, restart=True))
    tb.set_wall((-7024, -2528), (-7024, -2080), W(CARBONITE, units=(448, 896), shade=-2, restart=True))

    # --- ZAP ZONE (upper, west): a dark pinball lounge above SPIN CITY's south end: black slats, dark carpet,
    # two tables of sectors (sloped playfield, backbox block with the backglass on its step face), one with its
    # glass smashed; one flickering broken light (brief 4.2)
    zz = m.sector(rect(-7232, 2688, -4736, 3968), Surface(L2, picnum=ARCADE_CARPET, shade=18),
                  Surface(L2 + kz(-14336), picnum=CEIL, shade=22),
                  wall=W(ARC_SLATS, units=(512, 512), cstat=W_ALIGNBOTTOM, shade=16),
                  walls={2: W(ARCADE_WALL_MURAL, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=16)},
                  layer=1, name='zap_zone')
    zl = fixture(m, -5856, 3200, L2 + kz(-14336), L2, ARCADE_CARPET, lit=True, ang=512, layer=1)   # over the aisle
    zl.floor.shade = 6
    fixture(m, -5376, 2816, L2 + kz(-14336), L2, ARCADE_CARPET, layer=1)                            # (dead)
    ceiling_hole(m, -5376, 3200, L2 + kz(-14336), L2, ARCADE_CARPET, layer=1)                      # a tile gone (ARC-32)
    # (round 5b, FIX-204 / ARC-35: the near half's corner: a token changer against the south wall, east of the
    # aisle, a block 384 x 192 to 11264 (it blocks: clear of the door, 208 south of its jamb))
    cm = rect(-5184, 3776, -4800, 3968)
    R.blk(m, zz, cm, 11264, CAB_BACK, shade=14, name='change_machine')
    faces(zz, cm, W(CAB_LAMINATE, units=(192, 704), shade=14, restart=True, cstat_remove=W_ALIGNBOTTOM))
    zz.set_wall((-5184, 3776), (-4800, 3776), W(CHANGE_MACHINE, units=(384, 704), shade=8, restart=True,
                                                 cstat_remove=W_ALIGNBOTTOM))
    m.sprite(-5888 + 256, 3072 + 256, T.SECTOREFFECTOR, z=None, lotag=4, hitag=12, shade=-4, xrepeat=64, yrepeat=64,
             sectnum=zl.index, layer=1)                             # (flickers, as the garage's broken lights do)
    openings(-LX - 64, -LX, [(2808, 3088, 'win'), (3088, 3568, 'door'), (3568, 3848, 'win')], 1, 'zap', ARCADE_CARPET)
    for k, y0 in enumerate((2784, 3424)):
        y1 = y0 + 448
        front, back, box = ((5376, 6144, 12288), (3072, 5632, 10240))[k]
        pf = R.sloped(m, zz, rect(-7035, y0, -6171, y1), 1, front, back, 871, shade=14, name='pinball')
        pf.floor.stat |= 8                      # (871 is stored at half its size: half the texels' size)
        bb = R.blk(m, zz, rect(-7216, y0, -7035, y1), box, CAB_BACK, shade=14, name='pinball_backbox')
        m.style_between(pf, bb, W((3615, R.CAB_SMASHED[1])[k], units=(448, 384), shade=12, restart=True))
        side = W(PINBALL_SIDE, units=(864, back // 16), cstat=W_ALIGNBOTTOM, shade=14, restart=True)
        if k == 1:
            ramp_sprite(m, (-6240, y0 + 224, L2 - front - 8), (-6960, y0 + 224, L2 - back - 8), 320, SKY_SHARDS,
                        layer=1)
        for (a, b) in (((-7035, y0), (-6171, y0)), ((-7035, y1), (-6171, y1))):
            zz.set_wall(a, b, side)
        for (a, b) in (((-7216, y0), (-7035, y0)), ((-7216, y1), (-7035, y1))):
            zz.set_wall(a, b, W(CAB_BACK, units=(181, 704), shade=14, restart=True))
        zz.set_wall((-6171, y0), (-6171, y1), W(PINBALL_FRONT, units=(448, front // 16), cstat=W_ALIGNBOTTOM,
                                                 shade=12, restart=True))
        zz.set_wall((-7216, y0), (-7216, y1), W(CAB_BACK, units=(448, 704), shade=14, restart=True))
    for (x, y, t) in ((-6600, 3500, 0), (-6420, 3700, 1), (-6800, 3620, 2), (-6050, 3560, 0)):     # the smashed glass
        floor_sprite(m, x, y, GLASS_SHARDS[t], 24, 24, ang=(x * 7) & 2047, shade=4, layer=1)   # (5b: the table's)
    enemy(m, -5900, 3800, T.LIZTROOP, ang=0, layer=1)
    item(m, -5800, 3330, T.AMMO, layer=1)

    # --- back stair: SPIN CITY (ground) up to TOY BUNKER (upper), behind the shops
    stair_w = W(CONC_WALL, units=1024, shade=12)
    m.sector(rect(-7360, 3200, -7232, 3968), Surface(0, picnum=TILE_FLOOR, shade=6), Surface(kz(-14336), picnum=TRIM),
             wall=jamb, name='stair_door_low')
    # (round 6b, play-test reports 3 and 7: one flat ceiling over the stairwell, the upper floor's, the side walls
    # one surface, the ROM's riser strip; the ceiling stepped up with the treads before)
    m.sector(rect(-8320, 3200, -7360, 3968), Surface(0, picnum=T.CONCRETE, shade=12),
             Surface(L2C, picnum=CEIL_CONC, shade=12), wall=stair_w, name='stair_bottom')
    flight(m, (-7840, 3200), (-7840, -2560), 960, -2048, L2, 20, ceil=L2C, floor_tex=T.CONCRETE,
           ceil_tex=CEIL_CONC, riser=W(ROM_RISER, units=(1024, 135), shade=10), wall=stair_w, name='back_stair')
    m.sector(rect(-8320, -3712, -7360, -2560), Surface(L2, picnum=T.CONCRETE, shade=12),
             Surface(L2C, picnum=CEIL_CONC, shade=12), wall=stair_w, name='stair_top')
    m.sector(rect(-7360, -3712, -7232, -3072), Surface(L2, picnum=CARPET, shade=6), Surface(UP_TOP, picnum=TRIM),
             wall=jamb, layer=1, name='stair_door_high')
    item(m, -7840, -3200, T.FIRSTAID)

    # --- IRON PUMP (ground, north-west): a gym behind the west arcade's north end; a secret behind its mirror
    gym = m.sector(rect(-7232, -7616, -4736, -3776), Surface(0, picnum=RUBBER_FLOOR, shade=4),
                   Surface(GC, picnum=CEIL, shade=4), wall=W(STONE_PANEL, units=1024, shade=6),
                   walls={3: W(GYM_MIRROR, units=(1024, 1024), shade=-2)}, name='iron_pump')     # (front: panels too)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(-LX - 64, -LX, [(-6030, -5726, 'win'), (-5726, -5346, 'door'), (-5346, -5042, 'win'),
                             (-4814, -3826, 'win')], 0, 'gym', RUBBER_FLOOR)
    xr, yr = fit(SIGN_IRON_PUMP, 1536)
    wsprite(m, -LX + 8, -4928, 0, SIGN_IRON_PUMP, z=LO_TOP - 256, xr=xr, yr=yr, shade=-8, layer=0)
    xr, yr = fit(FLYER_GYM, 448)                            # a torn membership flyer (was the sign again: INT-69)
    wsprite(m, -5984, -7616 + 8, 512, FLYER_GYM, z=-7168, xr=xr, yr=yr, layer=0)
    xr, yr = fit(WEIGHT_RACK, 448)
    for x in (-6912, -6336, -5760):                         # dumbbell racks: sloped blocks, the bells on top
        rr_ = rect(x - 224, -4288, x + 224, -4032)
        R.sloped(m, gym, rr_, 0, 2048, 3072, TRIM, shade=6, name='weight_rack')
        faces(gym, rr_, W(TRIM, units=(256, 192), shade=8, restart=True))
        m.sprite(x, -4160, WEIGHT_RACK, z=-2560, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=24, layer=0)
    for (x, y, a) in ((-6400, -5888, 0), (-5632, -6656, 512), (-6656, -5120, 0)):      # weight benches
        wb = rect(x - 320, y - 96, x + 320, y + 96) if a == 0 else rect(x - 96, y - 320, x + 96, y + 320)
        R.blk(m, gym, wb, 2560, RUBBER_FLOOR, shade=6, name='weight_bench')
        faces(gym, wb, W(TRIM, units=(256, 160), shade=8, restart=True))
    enemy(m, -6000, -5600, T.PIGCOP, ang=0, layer=0)
    enemy(m, -6600, -7100, T.LIZTROOP, ang=0, layer=0)
    item(m, -5200, -7300, T.AMMO, layer=0)
    # behind the mirror: the juice bar's stash (secret)
    gdoor = fdoor(m, rect(-7296, -6656, -7232, -6144), floor_z=0, tex=GYM_MIRROR, track=TRIM, units=(1024, 1024),
                  name='gym_secret_door')
    stash = m.sector(rect(-8320, -7104, -7296, -5632), Surface(0, picnum=T.CONCRETE, shade=14),
                     Surface(kz(-14336), picnum=CEIL_CONC, shade=14), wall=W(CONC_WALL, units=1024, shade=14),
                     name='gym_stash')
    secret(stash)
    m.style_between(gym, gdoor, W(GYM_MIRROR, units=(1024, 1024), shade=-2))
    m.style_between(stash, gdoor, W(CONC_WALL, units=1024, shade=14))
    ceiling_light(m, -8064, -6656, kz(-14336), 0, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=8, floor_shade=14, size=448)
    item(m, -7900, -6900, T.STEROIDS)
    item(m, -7600, -6900, T.SHIELD)
    item(m, -7900, -5900, T.SHOTGUNAMMO)
    m.sprite(-8100, -5800, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=14)

    # --- VIDEO VAULT (upper, north-west): the video rental above IRON PUMP, off the north arcade's west end.
    # Walls of tapes by category, island racks, the counter; the shutter below it wears the Clerks bedsheet.
    # A velvet curtain in the horror wall hides the back room (secret), where the cursed tape is playing.
    def tapes(pic):
        return W(pic, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=2)
    vv = m.sector(rect(-7232, -7616, -4736, -3776), Surface(L2, picnum=VIDEO_CARPET, shade=2),
                  Surface(L2C, picnum=CC0_GARAGE_FLOOR, shade=2),          # (round 3: the bare slab, painted dark)
                  wall=W(WALL_VIDEO, units=1024, cstat=W_ALIGNBOTTOM, shade=4),
                  layer=1, name='video_vault')
    sv = dict(tiers=0, goods_units=(512, 1024), shade=4)
    R.shelf_bays(m, vv, (-7104, -7616), (-4864, -7616), goods=VHS_NEW, **sv)        # new releases
    R.shelf_bays(m, vv, (-7104, -3776), (-4864, -3776), goods=VHS_LOOTED, **sv)     # (round 3: half gone)
    R.shelf_run(m, vv, (-7232, -7408), (-7232, -5248), goods=VHS_HORROR, **sv)     # horror, either side of the
    R.shelf_run(m, vv, (-7232, -4480), (-7232, -3984), goods=VHS_HORROR, **sv)     # curtain
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(-LX - 64, -LX, [(-7478, -7110, 'win'), (-7110, -6650, 'door'), (-6650, -6282, 'win')], 1, 'video',
             VIDEO_CARPET)
    for y in (-6032, -5280, -4528):                                     # (round 4, FIX-143: the middle one looted)
        rack_w = W(VHS_RACK_LOOTED if y == -5280 else VHS_RACK, units=(512, 512), cstat=W_ALIGNBOTTOM, shade=2)
        rk = m.sector(rect(-6784, y, -5632, y + 256), Surface(L2 - 8192, picnum=TRIM, shade=4),
                      vv.ceil.copy(), wall=rack_w, layer=1, name='vhs_rack')       # (FIX-139: the bare slab)
        m.style_between(vv, rk, rack_w)
    vc_w = W(COUNTER_FRONT, units=(512, 512), cstat=W_ALIGNBOTTOM, shade=4)         # (round 5b, FIX-201: facing=)
    m.sector(rect(-6144, -7232, -5248, -6976), Surface(L2 - 4608, picnum=KIOSK_WOOD, shade=2),
             vv.ceil.copy(), wall=vc_w, facing=vc_w, layer=1, name='video_counter')
    vox(m, -5500, -7104, VOX_REGISTER, z=L2 - 4608, ang=1536, block=False, layer=1)
    xr, yr = fit(SIGN_BE_KIND, 512)
    wsprite(m, -5696, -6976 + 8, 512, SIGN_BE_KIND, z=L2 - 1024, xr=xr, yr=yr, shade=-2, layer=1)
    xr, yr = fit(SIGN_VIDEO_VAULT, 1024)
    wsprite(m, -4736 - 8, -6880, 1024, SIGN_VIDEO_VAULT, z=UP_TOP - 256, xr=xr, yr=yr, shade=-10, layer=1)
    xr, yr = fit(POSTERS[0], 384)
    for i, y in enumerate((-5632, -4480)):
        wsprite(m, -4736 - 8, y, 1024, POSTERS[2 + i], z=L2 - 2048, xr=xr, yr=yr, shade=-2, layer=1)
    xr, yr = fit(STANDEE_DAWN, 352)                         # Dawn of the Dead
    m.sprite(-5248, -6272, STANDEE_DAWN, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=20, layer=1)
    xr, yr = fit(BANNER_ASSURE, 1024)                       # Clerks: the shutter's jammed, but we're open
    wsprite(m, -LX + 28, -6880, 0, BANNER_ASSURE, z=-4608, xr=xr, yr=yr, shade=2, layer=0)   # (6b: on the shutter)
    enemy(m, -6400, -7300, T.PIGCOP, ang=512, layer=1)
    enemy(m, -6200, -4900, T.LIZTROOP, ang=0, layer=1)
    item(m, -5952, -7104, T.SHOTGUNAMMO, z=L2 - 4608, layer=1)
    item(m, -5120, -4096, T.AMMO, layer=1)
    # behind the curtain: the back room (secret), the cursed tape on the TV, a freezer in a box
    curtain = W(VELVET_CURTAIN, units=(512, 768))
    cdoor = fdoor(m, rect(-7296, -5120, -7232, -4608), floor_z=L2, tex=VELVET_CURTAIN, track=TRIM, layer=1,
                 name='video_curtain')
    back = m.sector(rect(-8320, -5632, -7296, -4096), Surface(L2, picnum=T.CONCRETE, shade=12),
                    Surface(L2 + kz(-12288), picnum=CEIL_CONC, shade=12), wall=W(CONC_WALL, units=1024, shade=12),
                    layer=1, name='video_back_room')
    secret(back)
    m.style_between(vv, cdoor, curtain)
    m.style_between(back, cdoor, W(CONC_WALL, units=1024, shade=12))
    ceiling_light(m, -7936, -5248, L2 + kz(-12288), L2, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=6, floor_shade=12, size=384,
                  layer=1)
    xr, yr = fit(TV_CURSED, 448)                            # The Ring
    m.sprite(-8064, -4864, TV_CURSED, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=20, shade=-16,
             layer=1)
    m.sprite(-8064, -5376, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=18, layer=1)
    m.sprite(-7680, -5440, T.BOX, z=None, xrepeat=28, yrepeat=28, shade=18, layer=1)
    item(m, -7744, -4352, T.FREEZESPRITE, layer=1)
    item(m, -7552, -4352, T.FREEZEAMMO, layer=1)
    item(m, -7680, -5120, T.SHIELD, layer=1)

    # --- AMMO DEPOT (ground, east): under BRANDT'S
    ammo = m.sector([(4736, -1024), (4800, -1024), (4800, -4864), (7744, -4864), (7744, 1536), (4736, 1536)],
                    Surface(0, picnum=CC0_GARAGE_FLOOR, shade=4), Surface(GC, picnum=CEIL, shade=4),   # (r3: concrete)
                    wall=W(STONE_PANEL, units=1024, cstat=W_ALIGNBOTTOM, shade=4),
                    holes=[rect(5760, -4352, 6016, -3072), rect(6656, -4352, 6912, -3072)], name='ammo_depot')
    # the counter: a glass gun case like Gun Crazy's (round 2b, SHO-46; ROM tiles by number).  On the customers'
    # (south) side three sloped glass tops, the old panes cracked (one smashed through), over the display faces of
    # the guns; the cashier's half a wood top at 5632; wood ends and back
    wood = W(CASE_WOOD, units=(512, 768), cstat=W_ALIGNBOTTOM, restart=True)
    R.blk(m, ammo, rect(5632, -2304, 7232, -2176), 5632, CASE_WOOD, name='ammo_counter')
    faces(ammo, rect(5632, -2304, 7232, -2176), wood)
    for i, (x0, x1) in enumerate(((5632, 6176), (6176, 6688), (6688, 7232))):
        R.sloped(m, ammo, rect(x0, -2176, x1, -2048), 0, 5632, 3584, CASE_GLASS, name='ammo_counter')
        ammo.set_wall((x0, -2048), (x1, -2048), W(GUN_FACES[i], units=(272, 224), restart=True))
    for x in (5632, 7232):
        ammo.set_wall((x, -2176), (x, -2048), wood)
    for (x, y, t) in ((6420, -2120, 0), (6500, -1990, 1), (6330, -1940, 2), (6600, -1880, 0)):   # the smashed pane
        floor_sprite(m, x, y, GLASS_SHARDS[t], 20, 20, ang=(x * 11) & 2047, layer=0)
    sa = dict(goods=GUN_WALL, goods_units=(512, 1024), tiers=0, shade=4)        # the gun wall: pegboard ledges
    R.shelf_bays(m, ammo, (7744, -4736), (7744, 1408), bay=1024, **dict(sa, goods=GUN_LOOTED))   # (r3: looted)
    R.shelf_bays(m, ammo, (4928, -4864), (7552, -4864), bay=1024, **dict(sa, goods=GUN_LOOTED_B))   # (r4, FIX-143)
    vox(m, 5900, -2240, VOX_REGISTER, z=-5632, ang=1536, block=False)
    xr, yr = fit(SIGN_PLASMA, 1280)                          # The Terminator, hung over the counter
    wsprite(m, 6432, -2176, 512, SIGN_PLASMA, z=-11264, xr=xr, yr=yr, shade=-4, layer=0)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(LX, LX + 64, [(-904, -584, 'win'), (-584, -184, 'door'), (-184, 136, 'win'), (376, 1416, 'win')],
             0, 'ammo', TILE_FLOOR)
    enemy(m, 6400, -1300, T.PIGCOP, ang=1024, layer=0)
    item(m, 6300, -2800, T.AMMO, layer=0)
    item(m, 7000, -2800, T.HEAVYHBOMB, layer=0)
    m.sprite(7300, 900, T.BOX, z=None, xrepeat=32, yrepeat=32, layer=0)

    # --- BRANDT'S (upper, east): department store above AMMO DEPOT, mannequins on low stands
    br = m.sector(rect(4736, -4864, 7744, -1024), Surface(L2, picnum=CARPET, shade=2), Surface(L2C, picnum=CEIL, shade=2),
                  wall=W(WALL_BRANDTS, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=4), layer=1, name='brandts')
    for (x, y) in ((5376, -3584), (6912, -3328), (6656, -1536), (5248, -2560)):     # round clothes racks: blocks
        rk = R.octagon(x, y, 256)
        R.blk(m, br, rk, 9216, TRIM, shade=4, name='clothes_rack')
        faces(br, rk, W(CLOTHES_WALL, units=(512, 384), shade=4, restart=True))
    fr = R._rr(R.frame(6050, -2560, 100), -448, -160, 448, 160)          # one knocked over
    R.blk(m, br, fr, 2048, TRIM, shade=6, name='clothes_rack_down')
    faces(br, fr, W(CLOTHES_WALL, units=(512, 128), shade=8, restart=True))
    sb = dict(goods=CLOTHES_WALL, goods_units=(448, 896), tiers=1, shade=4)     # folded clothes on wall ledges
    R.shelf_bays(m, br, (7744, -3712), (7744, -1152), bay=1024, **sb)
    R.shelf_bays(m, br, (5504, -4864), (7232, -4864), bay=1024, **sb)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(LX, LX + 64, [(-4744, -3704, 'win'), (-3464, -3184, 'win'), (-3184, -2704, 'door'),
                           (-2704, -2424, 'win'), (-2184, -1144, 'win')], 1, 'brandts', CARPET)
    for (sx, sy) in ((5632, -2048), (6912, -4352)):
        m.sector(rect(sx, sy, sx + 512, sy + 512), Surface(L2 - 1024, picnum=FLOOR_BORDER, shade=2),
                 Surface(L2C, picnum=CEIL, shade=2), wall=W(TRIM, units=512), layer=1, name='brandts_stand')
        mx, my = fit(MANNEQUIN, 160)
        for a in (900, 900 + 512):                      # a crossed pair: one mannequin seen from any side
            m.sprite(sx + 200, sy + 220, MANNEQUIN, z=L2 - 1024, xrepeat=mx, yrepeat=my, ang=a, cstat=S_WALL,
                     layer=1)
        m.sprite(sx + 300, sy + 330, MANNEQUIN, z=L2 - 1088, xrepeat=mx, yrepeat=my, ang=1400, cstat=S_FLOOR,
                 layer=1)                               # its neighbour, toppled
    enemy(m, 6200, -3000, T.PIGCOP, ang=1024, layer=1)
    item(m, 7150, -1400, T.FIRSTAID, layer=1)
    # the big front window's display, lit: two mannequins on a plinth and the window dresser's card (Mannequin)
    m.sector(rect(4800, -4672, 5376, -3904), Surface(L2 - 512, picnum=FLOOR_BORDER, shade=-6),
             Surface(L2C, picnum=CEIL, shade=-4), wall=W(TRIM, units=512), layer=1, name='brandts_window')
    for (x, y, a) in ((5056, -4448, 1024), (5120, -4128, 1100)):
        m.sprite(x, y, MANNEQUIN, z=L2 - 512, xrepeat=24, yrepeat=24, ang=a, shade=-6, layer=1)
    m.sprite(4880, -4080, WINDOW_CARD, z=L2 - 1536, ang=1024, cstat=S_WALL, xrepeat=22, yrepeat=22, shade=-8, layer=1)
    xr, yr = fit(SIGN_SHOP_SMART, 1536)                     # Army of Darkness
    wsprite(m, 6240, -4864 + 8, 512, SIGN_SHOP_SMART, z=L2 - 10752, xr=xr, yr=yr, shade=-6, layer=1)
    item(m, 6240, -4300, T.SHOTGUNAMMO, layer=1)
    # --- PET PANIC (upper, east): above AMMO DEPOT's south part and GAME OVER; tanks, kennels, the shark tank
    pet = m.sector(rect(4736, -960, 7744, 2752), Surface(L2, picnum=PET_FLOOR, shade=2), Surface(L2C, picnum=CEIL, shade=2),
                   wall=W(WALL_PET, units=1024, cstat=W_ALIGNBOTTOM, shade=4),
                   walls={0: W(AQUARIUM, units=(2048, 1024), shade=4),
                          3: W(WALL_PET, units=1024, cstat=W_ALIGNBOTTOM, shade=4)}, layer=1, name='pet_panic')
    kn = dict(goods=KENNEL_WALL, goods_units=(512, 512), tiers=0, top=8192, back=192, shade=4)     # kennel blocks
    R.shelf_bays(m, pet, (7744, -832), (7744, 2624), bay=1152, **kn)
    R.shelf_bays(m, pet, (4864, 2752), (7488, 2752), bay=1152, **kn)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings(LX, LX + 64, [(1650, 1954, 'win'), (1954, 2334, 'door'), (2334, 2638, 'win')], 1, 'pet', PET_FLOOR)
    # "you're gonna need a bigger tank": a raised pool with a fin in it
    rim = m.sector(rect(5888, 256, 7360, 1792), Surface(L2 - 3072, picnum=TRIM, shade=0),
                   Surface(L2C, picnum=CEIL, shade=2), wall=W(SHARK_POOL_FRONT, units=(2048, 192), cstat=W_ALIGNBOTTOM),
                   layer=1, name='shark_tank_rim')
    m.style_between(pet, rim, W(SHARK_POOL_FRONT, units=(2048, 192), cstat=W_ALIGNBOTTOM))
    shallow_water(m, rect(6016, 384, 7232, 1664), L2 - 2560, Surface(L2C, picnum=CEIL, shade=2),
                  wall=W(TRIM, units=512), layer=1, name='shark_tank')
    xr, yr = fit(SHARK_FIN, 256)
    m.sprite(6656, 1100, SHARK_FIN, z=L2 - 2560, xrepeat=xr, yrepeat=yr, layer=1)
    xr, yr = fit(SIGN_BIGGER_TANK, 768)
    wsprite(m, 6624, 1792 + 8, 512, SIGN_BIGGER_TANK, z=L2 - 128, xr=xr, yr=yr, shade=-4, layer=1)
    xr, yr = fit(SIGN_PET_PANIC, 1536)
    wsprite(m, 7744 - 8, 1024, 1024, SIGN_PET_PANIC, z=L2 - 9216, xr=xr, yr=yr, shade=-8, layer=1)
    xr, yr = fit(ALIEN_EGG_CAGE, 448)
    m.sprite(7296, -448, ALIEN_EGG_CAGE, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=32, layer=1)
    xr, yr = fit(BIRD_CAGE, 192, 384)
    for (x, y) in ((5056, -640), (5440, -640), (7424, 2432)):
        m.sprite(x, y, BIRD_CAGE, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=12, layer=1)
    enemy(m, 6200, 2300, T.LIZTROOP, ang=1024, layer=1)
    enemy(m, 5300, 1000, T.OCTABRAIN, ang=0, z=L2 - 9216, layer=1)      # (round 4: off the shark tank's rim, where
    # a rising octabrain sat 3072 under the rim's top: the rim leaves it 13824 to the ceiling, the shop 16384)
    enemy(m, 7200, -200, T.LIZTROOP, ang=1024, layer=1)
    item(m, 7360, 2240, T.SHRINKERSPRITE, layer=1)
    item(m, 5200, 2400, T.FIRSTAID, layer=1)

    # --- GAME OVER (ground, east): the arcade, between AMMO DEPOT and KICKZ.  Black slat walls and a dark carpet;
    # the cabinets' screens and marquees light it (ambient 18, lit pools over the two enemies' starts).  Twelve
    # upright cabinets of sectors: six along the north wall, two back-to-back rows of three in the middle; three
    # screens smashed, one still running its attract loop, two cabinets knocked over; the claw machine (glass
    # on a base) and Zoltar (a booth block) by the door; air hockey and the prize counter (brief 4.2, 3 #4-5)
    # (round 2b: a drop ceiling with two tiles gone and one hanging, tube fixtures of the ROM, the two over the
    # LIZTROOP and the PIGCOP still lit and the rest dead; painted walls over a wainscot, the mural on the back wall)
    awall = W(ARCADE_WALL, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=16)
    arc = m.sector([(4800, 1600), (7744, 1600), (7744, 4800), (4736, 4800), (4736, 2752), (4800, 2752)],
                   Surface(0, picnum=ARCADE_CARPET, shade=18), Surface(GC, picnum=CEIL, shade=22),
                   wall=awall, walls={0: W(ARCADE_WALL_MURAL, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=16)},
                   name='game_over')
    for (lx, ly, lit) in ((5744, 2240, True), (7144, 2944, True), (6400, 2240, False), (5120, 3328, False),
                          (6912, 4480, False)):
        fixture(m, lx, ly, GC, 0, ARCADE_CARPET, lit=lit)
    for (hx, hy) in ((6912, 2368), (4928, 3648)):                   # two drop-ceiling tiles gone
        ceiling_hole(m, hx, hy, GC, 0, ARCADE_CARPET)
    ramp_sprite(m, (7000, 2600, 0), (7300, 2700, -384), 448, CEIL)                    # one on the floor
    ramp_sprite(m, (5184, 3660, GC + 64), (5184, 3920, GC + 3584), 448, CEIL)  # one hanging
    ramp_sprite(m, (7424, 4600, GC + 64), (6912, 4600, GC + 2048), 256, FIXTURE_DEAD)   # a fixture askew
    floor_sprite(m, 6980, 4660, TUBE_BROKEN, 40, 20, ang=300, layer=0)                # its tube on the floor
    openings(LX, LX + 64, [(2866, 3170, 'win'), (3170, 3550, 'door'), (3550, 3854, 'win')], 0, 'arcade',
             ARCADE_CARPET)
    marquees = (CAB1, CAB2, CAB3, CAB4)
    # the island turned (ARC-22): its west row faces the door, so the first thing in view is a row of screens
    # (the attract one in the middle), not the cabinets' sides; the east row back to back with it
    cabs = ([(x, 1856, 512) for x in (5504, 5888, 6272, 6656, 7040, 7424)] +       # along the north wall
            [(5904, y, 1024) for y in (2832, 3216, 3600)] +                       # the island, facing the door
            [(6416, y, 0) for y in (2832, 3216, 3600)])                           # and back to back with it
    smashed = {(6656, 1856), (5904, 3600), (6416, 3600)}
    for i, (x, y, a) in enumerate(cabs):
        # one still runs its attract mode (the level's one working screen), the rest are dead tubes (or smashed)
        if (x, y) == (5904, 3216):
            scr, ssh = R.CAB_ATTRACT, 6
        else:
            scr, ssh = CRT_DEAD, 16
        # (round 2b, ARC-26: the step above the screen shows just the marquee band of the cabinet picture,
        # texels 8..55 across and 2..24 down, so neither the picture's transparent margins, black on a solid wall,
        # nor a cut second line show)
        # (and side cheeks 16 thick to the top, so the marquee step is 320 wide between them)
        mq = W(marquees[i % 4], units=(320 * 64 // 48, 128 * 112 // 23), xpanning=8, ypanning=4, restart=True)
        R.arcade_cab(m, arc, x, y, a, marquee=marquees[i % 4], smashed=(x, y) in smashed, screen=scr,
                     screen_shade=ssh, shade=16, side_pic=R.CAB_SIDE, back_pic=CAB_BACK, side_units=(480, 704),
                     screen_pan=(208, 188), marquee_style=mq, cheek=16, side_cstat=W_ALIGNBOTTOM,
                     edge_pic=CAB_LAMINATE, panel_pic=CAB_LAMINATE)
        # (round 3, GAM-85: the screen picture panned half a tile, so the tube shows its middle, not four corners
        # and the bezel cross; GAM-86: the ROM's black side art with its stripe, not grey speckle carrels)
    # two knocked over: one across the floor inside the door (in view from it), one by the prize counter
    # (round 5b, FIX-205: the one inside the door turned end for end, the same footprint, so its marquee faces the
    # door and it reads as a cabinet from there, not a dark wedge)
    R.arcade_tipped(m, arc, 5216, 2848, 776, marquee=CAB2, shade=16, side_pic=R.CAB_SIDE)
    R.arcade_tipped(m, arc, 7250, 3720, 1950, marquee=CAB4, shade=16, side_pic=R.CAB_SIDE)
    for (x, y, t) in ((5560, 2700, 0), (5480, 3040, 1), (5700, 3720, 2), (6580, 4000, 0), (6560, 3480, 1),
                      (5020, 2620, 2), (7000, 3560, 0)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 24, 24, ang=(x * 5) & 2047, shade=8, layer=0)   # (5b: the floor's)
    # (round 5b, FIX-205: one pile of tickets and one paper moved in front of Zoltar, the floor the 424 view sees)
    for (x, y, a) in ((7000, 4560, 300), (7300, 4600, 1500), (6650, 4620, 900), (5400, 2250, 200)):
        floor_sprite(m, x, y, TOKENS_TICKETS, *fit(TOKENS_TICKETS, 224), ang=a, layer=0)   # spilled at the prize counter
    for (x, y, a) in ((5600, 4000, 700), (5330, 2180, 1300), (5150, 3550, 100)):
        floor_sprite(m, x, y, LITTER_PAPER, 24, 24, ang=a, layer=0)
    floor_sprite(m, 7150, 2620, PUDDLE, 40, 32, layer=0)                             # under the hole
    vox(m, 6700, 4700, VOX_STOOL, ang=600, block=False)
    # Zoltar: a booth block against the west wall, his glass front facing the room (Big: make a wish)
    zb = R.blk(m, arc, rect(4816, 1952, 5200, 2400), 14336, WOOD_DARK, shade=16, name='zoltar')
    arc.set_wall((5200, 1952), (5200, 2400), W(ZOLTAR, units=(448, 896), shade=-6, restart=True))
    for (a, b) in (((4816, 1952), (5200, 1952)), ((4816, 2400), (5200, 2400))):
        arc.set_wall(a, b, W(WOOD_DARK, units=(384, 512), shade=16, restart=True))
    # the claw machine: a base block, four glass panes (translucent blocking wall sprites) to 12288, a lit top,
    # a few prizes left inside
    cl = R.blk(m, arc, rect(4960, 4160, 5472, 4672), 5632, CAB_BACK, shade=16, name='claw_base')
    arc.set_wall((4960, 4160), (5472, 4160), W(R.CAB_FRONT, units=(512, 352), shade=14, restart=True))
    for (a, b) in (((5472, 4160), (5472, 4672)), ((4960, 4672), (5472, 4672)), ((4960, 4160), (4960, 4672))):
        arc.set_wall(a, b, W(CAB_BACK, units=(512, 352), shade=16, restart=True))
    # (ARC-28) metal corner posts to the top, quiet glass (one pane cracked, plush spilled out beside it), a dead
    # light under the top, and a pile of prizes at all heights, some lying down
    for (px, py) in ((4976, 4176), (5424, 4176), (4976, 4624), (5424, 4624)):
        R.blk(m, cl, rect(px, py, px + 32, py + 32), 6656, CAB_BACK, shade=12, name='claw_post')
        faces(cl, rect(px, py, px + 32, py + 32), W(CAB_BACK, units=(64, 512), shade=12))
    gx, gy = fit(CLAW_GLASS, 480, 416)
    for (x, y, a, pic) in ((5216, 4168, 512, CLAW_GLASS), (5216, 4664, 512, CLAW_GLASS), (4968, 4416, 0, CLAW_GLASS),
                           (5464, 4416, 0, CLAW_GLASS_CRACKED)):
        wsprite(m, x, y, a, pic, z=-5632, xr=gx, yr=gy, cstat=S_WALL | S_TRANS | S_BLOCK, layer=0)
    tx, ty = fit(CAB_BACK, 512, 512)
    m.sprite(5216, 4416, CAB_BACK, z=-12288, cstat=S_FLOOR, xrepeat=tx, yrepeat=ty, shade=14, layer=0)
    m.sprite(5216, 4416, FIXTURE_DEAD, z=-12280, cstat=S_FLOOR | S_YFLIP, xrepeat=28, yrepeat=56, shade=12, layer=0)
    bx, by = fit(PRIZE_BEAR, 112)
    for (x, y, z) in ((5120, 4320, -5632), (5330, 4500, -5632), (5080, 4560, -5632), (5250, 4280, -6400),
                      (5180, 4460, -6900), (5360, 4330, -6100)):
        m.sprite(x, y, PRIZE_BEAR, z=z, xrepeat=bx, yrepeat=by, layer=0)
    for (x, y, a) in ((5300, 4380, 300), (5140, 4600, 1200)):
        m.sprite(x, y, PRIZE_BEAR, z=-5696, cstat=S_FLOOR, xrepeat=bx, yrepeat=by, ang=a, layer=0)
    for (x, y, a) in ((5620, 4420, 700), (5700, 4520, 1500)):
        floor_sprite(m, x, y, PRIZE_BEAR, bx, by, ang=a, layer=0)
    for (x, y, t) in ((5560, 4380, 0), (5640, 4300, 2)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 20, 20, ang=x & 2047, layer=0)
    # air hockey: a rim block round a sunken playfield
    pf = m.sector(rect(5824, 4224, 6464, 4480), Surface(-4864, picnum=TRIM, shade=10), R.prop_ceil(arc),
                  name='air_hockey_field')
    for r in (rect(5760, 4160, 6528, 4224), rect(5760, 4480, 6528, 4544), rect(5760, 4224, 5824, 4480),
              rect(6464, 4224, 6528, 4480)):
        rim = R.blk(m, arc, r, 5376, TRIM, shade=14, name='air_hockey')
        m.style_between(pf, rim, W(TRIM, units=(512, 32), shade=12))
    for (a, b) in (((5760, 4160), (6528, 4160)), ((5760, 4544), (6528, 4544)), ((5760, 4160), (5760, 4544)),
                   ((6528, 4160), (6528, 4544))):
        arc.set_wall(a, b, W(R.CAB_SIDE, units=(768, 344), shade=14, restart=True))   # (ARC-29: dark, a blue stripe)
    floor_sprite(m, 6144, 4352, AIR_HOCKEY, 16, 20, ang=0, layer=0)
    pc_w = W(PRIZE_COUNTER, units=(512, 288), cstat=W_ALIGNBOTTOM, shade=4)       # (round 5b, FIX-201: facing=)
    m.sector(rect(6784, 4096, 7552, 4416), Surface(-4608, picnum=KIOSK_WOOD, shade=14),
             R.prop_ceil(arc), wall=pc_w, facing=pc_w, name='prize_counter')
    xr, yr = fit(SIGN_GAME_OVER, 1280)
    wsprite(m, 7168, 4800 - 8, 1536, SIGN_GAME_OVER, z=-10240, xr=xr, yr=yr, shade=-12, layer=0)
    xr, yr = fit(SIGN_ARCADE_NEON, 768)
    wsprite(m, 7744 - 8, 3712, 1024, SIGN_ARCADE_NEON, z=-8704, xr=xr, yr=yr, shade=-16, layer=0)
    xr, yr = fit(POSTER_PARANOIDS, 384)                     # Tron: Flynn's high score
    wsprite(m, 6080, 4800 - 8, 1536, POSTER_PARANOIDS, z=-6656, xr=xr, yr=yr, layer=0)
    enemy(m, 6000, 2400, T.LIZTROOP, ang=1024, layer=0)
    enemy(m, 7400, 3100, T.PIGCOP, ang=1024, layer=0)
    item(m, 7424, 4352, T.HOLODUKE, z=-4608, layer=0)    # (a pickup: the game sets every pickup's size)
    item(m, 7450, 2250, T.SHOTGUNAMMO, layer=0)

    # ==================================================================================== STARLIGHT 6 and the roof
    # The cinema's lobby (upper) fronts the east gallery's north end; its auditorium (behind the blue door,
    # a keycard switch beside it) steps down east to the screen.  Backstage a freight lift rises to the
    # roof (open sky, layer 3, above the auditorium), where the level ends.
    CX0 = 7872                         # auditorium west wall (the blue door is in the gap 7744..7872)
    AUD_N, AUD_S = -8704, -3712
    AUDC = kz(-45056)                  # (round 6: -78848; round 5b -45056)
    ROOFZ = kz(-47104)                 # (round 6: -82432; round 5b -47104)
    FRONT_Z = kz(-12288)               # the auditorium's front, the stage's foot, backstage (round 5b -12288)
    ROOF_SKY = ROOFZ - 40960           # the roof's (parallax) ceiling
    LIFT_TOP = ROOFZ - 18432           # the top of the lift's housing, and the open shaft's sky
    # (round 4) Duke's flyer code holds a rising octabrain 16896 (66<<8) under its sector's ceiling (the drone
    # 12800): with the sky only 12288 over the roof, the roof's octabrain sank 4608 under the roof's floor and
    # stayed there.  So every place a flyer can be keeps at least 18432 between its floor and its ceiling: the
    # roof's sky is 40960 up (22528 over the housing's top), the raised lift has 18432 of open shaft over it.
    dark = W(CINEMA_CARPET, units=1024, shade=18)

    # --- lobby: box office, concession stand, posters, a queue line
    deco = W(CINEMA_WALL, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=2)    # burgundy and gold, the front too
    lobby = m.sector(rect(4736, -7616, 7744, -4928), Surface(L2, picnum=CINEMA_CARPET, shade=4),
                     Surface(L2C, picnum=DECO_CEIL, shade=2), wall=deco, layer=1, name='cinema_lobby')
    # (round 4, FIX-141: the second before the counter; round 5, FIX-165: each lamp's disc whole on its 512 sector,
    # RELATIVE | SMOOSH, and both on the coffers' 512 grid, so a lamp takes the place of one coffer)
    for (lx, ly) in ((5632, -6144), (6656, -7168)):
        ceiling_light(m, lx, ly, L2C, L2, CINEMA_CARPET, pic=DECO_LIGHT, shade=-10, floor_shade=4, stat=RELATIVE | SMOOSH,
                      layer=1)
    openings(LX, LX + 64, [(-6024, -5704, 'win'), (-5704, -5304, 'door'), (-5304, -4984, 'win')], 1, 'cinema',
             CINEMA_CARPET)
    # (round 5b, FIX-199 / FIX-201: the fronts through facing=, so the lobby's walls round the box office and the
    # concession, and the face of FIX-165's lamp sector on the counter, show them: that face took the map's
    # default plaster, and the counter's own walls face into it, never drawn)
    bo_w = W(BOX_OFFICE, units=(768, 768), cstat=W_ALIGNBOTTOM)
    m.sector(rect(5120, -7360, 5888, -6848), Surface(L2 - 12288, picnum=TRIM, shade=4), Surface(L2C, picnum=DECO_CEIL, shade=2),
             wall=bo_w, facing=bo_w, layer=1, name='box_office')
    cn_w = W(CONCESSION, units=(512, 192), cstat=W_ALIGNBOTTOM)
    m.sector(rect(6016, -7616, 7488, -7168), Surface(L2 - 3072, picnum=KIOSK_WOOD, shade=2),
             Surface(L2C, picnum=DECO_CEIL, shade=2), wall=cn_w, facing=cn_w, walls={0: deco}, layer=1,
             name='concession')
    xr, yr = fit(POPCORN, 160, 320)          # (round 3, TEX-123: against the back wall, no longer turning)
    for x in (6272, 7232):
        wsprite(m, x, -7608, 512, POPCORN, z=L2 - 3072, xr=xr, yr=yr, layer=1)
    xr, yr = fit(SIGN_STARLIGHT6, 1536)       # (its foot raised to the machines' tops; round 6: 1536 wide)
    wsprite(m, 6752, -7616 + 8, 512, SIGN_STARLIGHT6, z=L2 - 8192, xr=xr, yr=yr, shade=-12, layer=1)
    xr, yr = fit(POSTERS[0], 384)
    for i, x in enumerate((5248, 5888, 6528, 7168)):
        wsprite(m, x, -4928 - 8, 1536, POSTERS[i], z=L2 - 2048, xr=xr, yr=yr, shade=-4, layer=1)
    for i, y in enumerate((-7232, -5248)):
        wsprite(m, 7744 - 8, y, 1024, POSTERS[4 + i], z=L2 - 2048, xr=xr, yr=yr, shade=-4, layer=1)
    xr, yr = fit(STANCHION, 96, 192)
    for x in range(6016, 7424, 352):
        m.sprite(x, -6720, STANCHION, z=None, xrepeat=xr, yrepeat=yr, layer=1)
    enemy(m, 6400, -6000, T.PIGCOP, ang=1024, layer=1)
    enemy(m, 5400, -5400, T.PIGCOP, ang=0, layer=1)
    enemy(m, 7200, -6900, T.LIZTROOP, ang=1024, layer=1)
    item(m, 5056, -5248, T.AMMO, layer=1)

    # --- the blue door (locked until the keycard switch opens it)
    ch = new_channel()
    bdoor = fdoor(m, rect(7744, -6528, CX0, -5888), floor_z=L2, tex=T.DOORTILE5, channel=ch, autoclose=None, h=20480,
                 layer=1, name='cinema_door')
    m.sprite(7808, -6208, T.ACTIVATORLOCKED, z=None, xrepeat=64, yrepeat=64, lotag=ch, sectnum=bdoor.index)
    switch(m, (7744, -7040), (7744, -6656), ch, z=L2 - 5120, picnum=T.ACCESSSWITCH, t=0.5, layer=1)  # pal 0: blue
    # and a plain switch inside, south of the door: it unlocks and opens the door from the auditorium, so nobody is
    # shut in there (co-op: a second press of the card switch locks the door again; Duke Match starts inside)
    switch(m, (CX0, -5760), (CX0, -5376), ch, z=L2 - 5120, picnum=T.DIPSWITCH, t=0.5, layer=1)

    # --- auditorium: the back (entrance level), five rows of seats down to the front, the stage, the screen
    back = m.sector(rect(CX0, AUD_N, 8960, AUD_S), Surface(L2, picnum=CINEMA_CARPET, shade=16),
                    Surface(AUDC, picnum=CEIL, shade=20), wall=dark, layer=1, name='auditorium_back')
    for nb in (lobby, back):
        m.style_between(nb, bdoor, W(T.DOORTILE5, units=(640, 1024)))
    # (round 5b, MEA-238: each row of seats a seat block 2816 high and a backrest 64 deep, 6144 high, the backs'
    # picture on the backrest's faces; a wall sprite strip before.  Open sectors: the auditorium is far from the
    # atrium)
    na = dict(restart=True, cstat_remove=W_ALIGNBOTTOM)
    for i in range(5):
        x1 = 8960 + 512 * i
        row = m.sector(rect(x1, AUD_N, x1 + 512, AUD_S), Surface(L2 + (FRONT_Z - L2) * (i + 1) // 6, picnum=CINEMA_CARPET, shade=16),
                       Surface(AUDC, picnum=CEIL, shade=20), wall=W(CINEMA_CARPET, units=1024, shade=18), layer=1,
                       name='seat_row')
        bk = rect(x1 + 320, -8192, x1 + 384, -4224)
        st = rect(x1 + 384, -8192, x1 + 480, -4224)
        R.blk(m, row, bk, 6144, CINEMA_CARPET, shade=18, name='seat_backs')
        sts = R.blk(m, row, st, 2816, CINEMA_CARPET, shade=16, name='seat_strip')
        faces(row, bk, W(CINEMA_CARPET, units=1024, shade=18, **na))
        faces(row, st, W(CINEMA_CARPET, units=1024, shade=18, **na))
        row.set_wall((x1 + 320, -8192), (x1 + 320, -4224), W(SEAT_BACKS, units=(1024, 384), shade=10, **na))
        sts.set_wall((x1 + 384, -8192), (x1 + 384, -4224), W(SEAT_BACKS, units=(1024, 208), shade=12, **na))
    front = m.sector(rect(11520, AUD_N, 13312, AUD_S), Surface(FRONT_Z, picnum=CINEMA_CARPET, shade=12),
                     Surface(AUDC, picnum=CEIL, shade=16), wall=dark, layer=1, name='auditorium_front')
    m.sector(rect(12544, AUD_N + 512, 13312, AUD_S - 512), Surface(FRONT_Z - 2048, picnum=KIOSK_WOOD, shade=8),
             Surface(AUDC, picnum=CEIL, shade=16), wall=W(KIOSK_WOOD, units=(512, 512), cstat=W_ALIGNBOTTOM, shade=10),
             walls={1: dark}, layer=1, name='stage')
    xr, yr = fit(MOVIE_SCREEN, 3328)
    wsprite(m, 13312 - 8, -6208, 1024, MOVIE_SCREEN, z=FRONT_Z - 4608, xr=xr, yr=yr, shade=-16, layer=1)
    xr, yr = fit(PROJECTOR, 512)
    wsprite(m, CX0 + 8, -6208, 0, PROJECTOR, z=L2 + kz(-12288), xr=xr, yr=yr, shade=4, layer=1)
    for y in (AUD_N + 256, AUD_S - 256):               # aisle lights on the back wall
        wsprite(m, CX0 + 8, y, 0, EXIT_SIGN, z=L2 - 9216, xr=20, yr=20, shade=-8, layer=1)
    enemy(m, 9700, -7400, T.LIZTROOP, ang=1024, layer=1)
    enemy(m, 10700, -5000, T.LIZTROOP, ang=1024, layer=1)
    enemy(m, 12928, -6800, T.LIZMAN, ang=1024, layer=1)
    enemy(m, 12000, -6208, T.OCTABRAIN, ang=1024, z=FRONT_Z - 14336, layer=1)
    item(m, 12928, -5700, T.RPGSPRITE, layer=1)
    item(m, 8400, -4100, T.FIRSTAID, layer=1)

    # house lights: a light switch on the back wall by the aisle brings the dark auditorium's lights up (and down)
    lights = new_channel()
    for sct in [s_ for s_ in m.sectors if s_.name in ('auditorium_back', 'seat_row', 'auditorium_front', 'stage')]:
        cx = sum(q[0] for q in sct.outer) // len(sct.outer)        # (rects: their middle)
        cy = sum(q[1] for q in sct.outer) // len(sct.outer)
        light_switch_se(m, sct, cx, cy, lights, on_shade=0, layer=1)
    switch(m, (CX0, AUD_N + 1024), (CX0, AUD_N + 1536), lights, z=L2 - 5120, picnum=LIGHTSWITCH, xrepeat=24,
           yrepeat=24, layer=1)

    # --- backstage: a door in the front's north wall, a corridor, the freight lift up to the roof
    conc = W(CONC_WALL, units=1024, shade=12)
    bs_door = fdoor(m, rect(12544, AUD_N - 128, 13056, AUD_N), floor_z=FRONT_Z, tex=SERVICE_DOOR, layer=1,
                   name='backstage_door')
    corridor = m.sector(rect(12160, -10112, 14592, AUD_N - 128), Surface(FRONT_Z, picnum=T.CONCRETE, shade=12),
                        Surface(FRONT_Z + kz(-16384), picnum=CEIL_CONC, shade=12), wall=conc, layer=1, name='backstage')
    for nb in (front, corridor):
        m.style_between(nb, bs_door, W(SERVICE_DOOR, units=(512, 1024)))
    ceiling_light(m, 13312, -9728, FRONT_Z + kz(-16384), FRONT_Z, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=4, floor_shade=12, layer=1)
    wsprite(m, 12800, AUD_N - 8, 512, EMPLOYEES_ONLY, z=FRONT_Z - 9216, xr=24, yr=24, layer=1)
    shaft = rect(14592, -10112, 15360, -9216)
    open_sky(lift(m, shaft, FRONT_Z, ROOFZ, Surface(ROOF_SKY, picnum=T.SKY), side=W(CONC_WALL, units=1024, shade=8),
                  layer=1, name='freight_lift'))   # (round 4: open to the sky, its top level with the housing's)
    item(m, 14000, -9500, T.SHOTGUNAMMO, layer=1)

    # --- the roof (layer 3): the lower roof all round (seen over the parapet), the parapet, the cinema's roof
    gravel = Surface(ROOFZ, picnum=ROOF_GRAVEL, shade=4)
    # (round 6) the lower roof round the cinema's parapet at the mall roof's height (it was at -43008, inside the
    # taller lobby, its sky under the roof's eye), a C open on the mall's roof (west), the service wing's (south)
    # and the voids (north, east): every edge joins something, no screen
    lower = m.sector([(7808, -12032), (16896, -12032), (16896, -2432), (7808, -2432), (7808, -3200), (16128, -3200),
                      (16128, -10752), (7808, -10752)], Surface(RF, picnum=ROOF_GRAVEL, shade=10),
                     Surface(SKYZ, picnum=T.SKY), wall=W(CONC_WALL, units=(1024, 1024), shade=8),
                     layer=3, name='roof_lower')
    parapet = m.sector(rect(7808, -10752, 16128, -3200), Surface(ROOFZ - 1536, picnum=CEIL_CONC, shade=2),
                       Surface(ROOF_SKY, picnum=T.SKY), wall=W(CONC_WALL, units=(1024, 1024), cstat=W_BLOCK, shade=6),
                       layer=3, name='roof_parapet')
    # the shaft is a hole in the roof; the lift's housing west of it is a raised block 18432 high (round 4: it was
    # part of the hole, its walls up to the roof's sky); the exit button is on the housing's south face
    roof = m.sector(rect(8000, -10624, 16000, -3328), gravel, Surface(ROOF_SKY, picnum=T.SKY),
                    wall=W(CONC_WALL, units=(1024, 1024), cstat=W_ALIGNBOTTOM, shade=4),
                    holes=[rect(14592, -10112, 15360, -9216)], layer=3, name='roof')
    for s_ in (lower, parapet, roof):
        open_sky(s_)
    # (round 6b, play-test report 14: "if I cross to this side in front it kills me") the parapet's own walls block
    # (nobody leaves the exit's roof), and the roof's walls into it did not: a player stepped up onto it.  On the
    # west it is 192 wide, wider than the player's clip distance (164), so the centre got in; there both its walls
    # block within the player's box (160 each way), the game's pushmove cannot free him and kills him as squished.
    # The roof's walls block too: nobody gets onto the parapet (checks: no sector one can enter and not stand in).
    m.style_between(roof, parapet, W(cstat_add=W_BLOCK))
    # (round 5, RING-186) a chain-link fence on the north and east curb, where the roof looks out on the city: the
    # edge was an invisible wall at knee height (the curb's walls keep blocking: the roof octabrain stays over it).
    # (round 6b, report 14) on the west and south curb too, over the mall's roof and the service wing's: the curb
    # blocks all round and the fence shows it.
    fx_, fy_ = fit(CHAINLINK, 1032, 576)
    fy_x = fit(CHAINLINK, 944, 576)[0]
    for x in range(7872 + 516, 16128, 1032):
        wsprite(m, x, -10752 + 64, 1536, CHAINLINK, z=ROOFZ - 1536, xr=fx_, yr=fy_, cstat=S_WALL | S_TRANS, shade=6,
                layer=3)
        wsprite(m, x, -3200 - 64, 512, CHAINLINK, z=ROOFZ - 1536, xr=fx_, yr=fy_, cstat=S_WALL | S_TRANS, shade=6,
                layer=3)
    for y in range(-10752 + 472, -3200, 944):
        wsprite(m, 16128 - 64, y, 0, CHAINLINK, z=ROOFZ - 1536, xr=fy_x, yr=fy_, cstat=S_WALL | S_TRANS, shade=6,
                layer=3)
        wsprite(m, 7808 + 64, y, 1024, CHAINLINK, z=ROOFZ - 1536, xr=fy_x, yr=fy_, cstat=S_WALL | S_TRANS, shade=6,
                layer=3)
    housing_w = W(CONC_WALL, units=1024, cstat_remove=W_ALIGNBOTTOM, shade=4)
    open_sky(m.sector(rect(13824, -10112, 14592, -9216), Surface(LIFT_TOP, picnum=CEIL_CONC, shade=4),
                      Surface(ROOF_SKY, picnum=T.SKY), wall=housing_w, facing=housing_w, layer=3,
                      name='lift_housing'))
    acw = W(AC_UNIT, units=(640, 352), cstat=W_ALIGNBOTTOM, shade=2)
    # the roof's own walls round a raised block are what players see (lower walls): pegged to the block's top
    # (with bottom alignment they would peg to the roof's sky ceiling and the picture would wrap)
    acw_f = W(AC_UNIT, units=(640, 352), cstat_remove=W_ALIGNBOTTOM, shade=2)
    for (x1, y1, x2, y2) in ((9472, -9472, 10752, -8832), (11264, -5632, 12544, -4992), (9216, -5248, 9856, -4608)):
        open_sky(m.sector(rect(x1, y1, x2, y2), Surface(ROOFZ - 5632, picnum=ROOF_VENT, shade=2),
                          Surface(ROOF_SKY, picnum=T.SKY), wall=acw, facing=acw_f, layer=3, name='ac_unit'))
    # the HVAC hut (sheet metal, a door, a louvre; WOLVERINES! sprayed on its south face) and the water tower
    hut_w = W(HVAC_WALL, units=(1024, 512), cstat_remove=W_ALIGNBOTTOM, shade=2)   # (facing: the roof's walls round it)
    open_sky(m.sector(rect(8448, -7936, 9472, -6912), Surface(ROOFZ - 8192, picnum=CEIL_CONC, shade=4),
                      Surface(ROOF_SKY, picnum=T.SKY), wall=hut_w, facing=hut_w, layer=3, name='hvac_hut'))
    xr, yr = fit(GRAFFITI_WOLV, 768)
    wsprite(m, 9024, -6912 + 8, 512, GRAFFITI_WOLV, z=ROOFZ - 640, xr=xr, yr=yr, shade=2, layer=3)
    xr, yr = fit(GRAFFITI_LIVE, 512)
    wsprite(m, 13824 - 8, -9664, 1024, GRAFFITI_LIVE, z=ROOFZ - 1024, xr=xr, yr=yr, shade=4, layer=3)
    # (round 3, TEX-136: the water tower, a face sprite of a solid tank, dropped; the roof round may build one)
    xr, yr = fit(ROOF_VENT, 256)
    for (x, y) in ((11776, -8704), (12288, -8704), (10240, -4096), (14848, -5120), (13568, -6656)):
        m.sprite(x, y, ROOF_VENT, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=16, layer=3)
    # the end button on the lift housing's south face, and the EXIT plate over it.  (Round 6b, play-test report 15:
    # "there is an EXIT sign where the end-the-game button is": the plate hung over the button's top half.)  The
    # button is 5952 z tall (tile 142 at yrepeat 16); the plate's bottom sits 1024 z (64 units) over its top, just
    # over eye height (checks: no wall sprite over a switch, an error in validate).
    exit_button(m, (13824, -9216), (14592, -9216), z=ROOFZ - 3584, layer=3)
    wsprite(m, 14208, -9216 + 8, 512, EXIT_SIGN, z=ROOFZ - 3584 - 5952 - 1024, xr=32, yr=32, layer=3)
    enemy(m, 10240, -7168, T.LIZTROOP, ang=0, layer=3)
    enemy(m, 13056, -4608, T.LIZTROOP, ang=1536, layer=3)
    enemy(m, 11776, -6912, T.LIZMAN, ang=0, layer=3)
    enemy(m, 9600, -6000, T.OCTABRAIN, ang=0, z=ROOFZ - 9216, layer=3)
    item(m, 8448, -9984, T.FIRSTAID, layer=3)
    item(m, 15488, -3840, T.AMMO, layer=3)

    # ==================================================================================== north block
    # Behind the north arcade: SUGAR RUSH (candy) and BYTE SHACK (90s computers and games) on the ground floor
    # either side of the food court's kitchen; the FOOD COURT (upper) over all three, its entrance in the
    # middle of the arcade's upper front; a service stair behind them climbs from the kitchen to the food
    # court.  The ground block's front is 64 back from the arcade wall (NB), the openings fill that strip.
    NB = NL - 64                     # ground shops' / food court's south wall
    NK = -10752                      # their north wall
    def openings_h(x_spans, layer, prefix, floor_pic):
        """Like openings(), in the north arcade's back wall strip y NB..NL; spans (x1, x2, kind)."""
        up = layer == 1
        for i, (x1, x2, kind) in enumerate(x_spans):
            r = rect(x1, NB, x2, NL)
            if kind == 'door':
                m.sector(r, Surface(L2 if up else 0, picnum=floor_pic), Surface(UP_TOP if up else LO_TOP, picnum=TRIM),
                         wall=jamb, layer=layer, name='%s_door' % prefix)
            else:
                glazed(m, r, sill_z=UP_SILL if up else LO_SILL, top_z=UP_TOP if up else LO_TOP, wall=jamb,
                       sill_tex=SF_RAIL, top_tex=SF_RAIL, layer=layer, name='%s_window%d' % (prefix, i))

    # --- SUGAR RUSH (ground, west): the candy store, rebuilt (brief 4.1): bays of candy-jar shelving along both
    # long walls, a gravity-bin island and a second one knocked over across the front aisle, the L counter
    # (5632, too high to step onto) with a glass display, stained plaster (report 13: the CC0 photo, was our
    # faded striped wallpaper), a drop ceiling with two tiles
    # gone and one light left over the till; ambient 18, a lit pool over the LIZTROOP's start
    candy = m.sector(rect(-LX, NK, -2112, NB), Surface(0, picnum=CC0_TILES, shade=18),
                     Surface(GC, picnum=CEIL, shade=18), wall=W(CANDY_WALL, units=(1024, 1024), shade=16),
                     walls={2: W(CANDY_WALL, units=(1024, 1024), cstat=W_ALIGNBOTTOM, shade=16)}, name='sugar_rush')
    # (its ceiling lights, the one working over the LIZTROOP: SHOP_CEILINGS, after the light pools, round 3)
    for (hx, hy) in ((-4048, -9744), (-2700, -9700)):                   # two drop-ceiling tiles gone
        m.sector(rect(hx, hy, hx + 384, hy + 384), Surface(0, picnum=CC0_TILES, shade=18),
                 Surface(GC - 2048, picnum=CEIL_PLENUM, shade=26), wall=W(CEIL_PLENUM, shade=26),
                 name='candy_ceiling_hole')
    ramp_sprite(m, (-4020, -9560, 0), (-3700, -9520, -320), 352, CEIL, shade=18)      # one on the floor
    ramp_sprite(m, (-2508, -9690, GC + 64), (-2508, -9480, GC + 4096), 352, CEIL, shade=18)  # one hanging
    ramp_sprite(m, (-2700, -9300, 0), (-2420, -9250, -256), 320, CEIL)               # and a piece of it down
    openings_h([(-4552, -4232, 'win'), (-4232, -3832, 'door'), (-3832, -3512, 'win'), (-3272, -2232, 'win')],
               0, 'candy', CC0_TILES)
    # (round 2b, SHO-38: the shelves' goods are dusty glass jars and bulk bins, the ROM dispensers on two bays;
    # the island's bin tops loose sweets; the second island knocked over across the front aisle, its bins spilled
    # toward the door)
    # (round 3, GAM-87: the loose sweets repainted small and dusty; one bin run each side emptied, crumbs in
    # the trays, and sweets spilled at the lips of the full ones)
    for (y0, y1, goods, top) in ((-10560, -9792, CANDY_FACE, CANDY_TOP), (-9664, -8896, CANDY_JARS, CANDY_TOP),
                                 (-8768, -8000, CANDY_FACE, CANDY_EMPTY)):
        R.shelf_run(m, candy, (-LX, y0), (-LX, y1), goods=goods, goods_units=(512, 512), shade=16,
                    top_pic=top)                                        # west wall (loose sweets on the shelves)
    for (y0, y1, goods, top) in ((-9152, -8384, CANDY_FACE, CANDY_EMPTY), (-8256, -7872, CANDY_JARS, CANDY_TOP)):
        R.shelf_run(m, candy, (-2112, y0), (-2112, y1), goods=goods, goods_units=(512, 512), shade=16,
                    top_pic=top)                                        # east, south of the door
    for (x, y, a) in ((-4180, -10300, 300), (-4160, -9350, 1400), (-3080, -9150, 800), (-3720, -8650, 1900)):
        floor_sprite(m, x, y, CANDY_SPILL, 22, 20, ang=a, layer=0)
    isl = R.bin_gondola(m, candy, -3392, -8896, 512, L=1024, bins=CANDY_FACE, top=CANDY_TOP, shade=16)
    isl[0].floor.picnum = CANDY_EMPTY           # (round 4, FIX-137: the run the door sees, emptied)
    R.toppled_gondola(m, candy, -3264, -8000, 1024, L=1024, D=192, bins=CANDY_FACE, shade=16)
    for (x, y, a) in ((-3560, -7740, 0), (-3080, -7730, 700), (-2840, -7760, 1300), (-3420, -8290, 1800),
                      (-2980, -8300, 400), (-3700, -7790, 1100)):
        floor_sprite(m, x, y, CANDY_SPILL, 26, 24, ang=a, layer=0)
    for (x, y, a) in ((-3200, -7760, 500), (-2700, -7800, 1700), (-3600, -9700, 900)):   # broken jars
        floor_sprite(m, x, y, CANDY_JAR_BROKEN, 20, 20, ang=a, layer=0)
    for (x, y, a) in ((-3300, -7700, 200), (-2700, -8250, 900), (-3850, -8350, 1500), (-2600, -9000, 300)):
        floor_sprite(m, x, y, CANDY_SPILL, 24, 22, ang=a, layer=0)     # (round 2b: the red wrappers read as splats)
    wood = W(WOOD_DARK, units=(512, 352), shade=18, restart=True)
    for (r, pic) in ((rect(-3904, -10176, -3328, -9792), WOOD_DARK), (rect(-3328, -10176, -2752, -9792), KIOSK_WOOD),
                     (rect(-3904, -10624, -3520, -10176), KIOSK_WOOD)):
        R.blk(m, candy, r, 5632, pic, shade=16, name='candy_counter')
        faces(candy, r, wood)
    candy.set_wall((-3904, -9792), (-3328, -9792), W(CANDY_JARS, units=(576, 576), shade=12, restart=True))  # display
    for (x, y, t) in ((-3500, -9500, 0), (-3020, -8000, 1), (-2600, -8200, 2), (-3900, -8300, 0), (-2900, -9300, 1)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 24, 24, ang=(x * 3) & 2047, shade=16, layer=0)
    for (x, y, a) in ((-3700, -9200, 300), (-2950, -8150, 1100), (-4000, -8100, 1700)):
        floor_sprite(m, x, y, LITTER_PAPER, 24, 24, ang=a, shade=16, layer=0)
    xr, yr = fit(SIGN_SUGAR_RUSH, 1536)
    wsprite(m, -3712, NK + 8, 512, SIGN_SUGAR_RUSH, z=-9216, xr=xr, yr=yr, shade=-2)
    xr, yr = fit(STAY_PUFFY, 512)                            # the Stay Puffy standee, torn, face down on the floor
    floor_sprite(m, -2830, -8360, STAY_PUFFY, xr, yr, ang=300, layer=0)
    xr, yr = fit(SIGN_CLOSED_NOTE, 256)                      # taped to the counter front
    wsprite(m, -3040, -9792 + 4, 512, SIGN_CLOSED_NOTE, z=-1792, xr=xr, yr=yr, layer=0)
    for (x, y, a) in ((-3950, -9500, 0), (-2900, -9600, 1536), (-2950, -9100, 1024)):
        vox(m, x, y, VOX_GUMBALL, ang=a, shade=16)
    for x in (-4590, -4420):
        vox(m, x, -7780, VOX_CANDY_BINS, ang=1536, shade=16)
    vox(m, -3040, -9984, VOX_REGISTER, z=-5632, ang=1536, block=False, shade=14)
    enemy(m, -2900, -8700, T.LIZTROOP, ang=512, layer=0)
    item(m, -3080, -10470, T.STEROIDS, layer=0)            # (behind the counter, off its edge: SHO-44)

    # --- BYTE SHACK (ground, east): TVs, PCs, game shelves, the magic word
    tech = m.sector(rect(2112, NK, LX, NB), Surface(0, picnum=TILE_FLOOR, shade=6),
                    Surface(GC, picnum=CEIL, shade=6), wall=W(STONE_PANEL, units=1024, shade=6),
                    walls={2: W(STONE_PANEL, units=1024, cstat=W_ALIGNBOTTOM, shade=6)}, name='byte_shack')
    R.shelf_run(m, tech, (2240, NK), (4544, NK), goods=TV_WALL, goods_units=(1152, 704), tiers=0, back=256,
                top=11264, goods_shade=-4, shade=6)                 # the TV wall: a notch of screens
    sp = dict(goods=PC_SHELF, goods_units=(448, 448), tiers=1, shade=6)
    R.shelf_run(m, tech, (2112, -9600), (2112, -7808), **sp)
    R.shelf_run(m, tech, (LX, -9088), (LX, -7808), **sp)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    openings_h([(2232, 3272, 'win'), (3512, 3832, 'win'), (3832, 4232, 'door'), (4232, 4552, 'win')], 0, 'tech',
               TILE_FLOOR)
    for (x1, y1, x2, y2) in ((2688, -9984, 2944, -8448), (3584, -9984, 3840, -8448)):
        gs_w = W(GAMES_SHELF, units=(512, 384), cstat=W_ALIGNBOTTOM, shade=2)      # (round 5b, FIX-201: facing=)
        gr = m.sector(rect(x1, y1, x2, y2), Surface(-6144, picnum=CASE_GLASS, shade=4),
                      Surface(GC, picnum=CEIL, shade=6), wall=gs_w, facing=gs_w, name='games_rack')
        if x1 == 3584:                          # a monitor on it, its screen kicked in
            mon = rect(3616, -9600, 3808, -9392)
            R.blk(m, gr, mon, 3072, CAB_BACK, name='crt')
            faces(gr, mon, W(CAB_BACK, units=(208, 192), restart=True))
            gr.set_wall((3616, -9392), (3616, -9600), W(R.CAB_SMASHED[0], units=(208, 192), restart=True))
    tc_w = W(KIOSK_FRONT, units=(512, 288), cstat=W_ALIGNBOTTOM)                  # (round 5b, FIX-201: facing=)
    tc = m.sector(rect(4096, -10240, 4544, -9216), Surface(-4608, picnum=CASE_GLASS, shade=4),
                  Surface(GC, picnum=CEIL, shade=6), wall=tc_w, facing=tc_w, name='tech_counter')
    vox(m, 4320, -9960, VOX_REGISTER, z=-4608, ang=0, block=False)
    # a dead CRT on the counter (round 2b): a small block, its west face the dark screen, plastic round it
    crt_pts = rect(4192, -9744, 4480, -9456)
    R.blk(m, tc, crt_pts, 4608, CAB_BACK, name='crt')
    faces(tc, crt_pts, W(CAB_BACK, units=(288, 288), restart=True))
    tc.set_wall((4192, -9456), (4192, -9744), W(CRT_MAGIC, units=(288, 288), restart=True))
    for (x, y) in ((4180, -10100), (4250, -9330)):
        m.sprite(x, y, GLASS_SHARDS[(x // 7) % 3], z=-4672, cstat=S_FLOOR, xrepeat=18, yrepeat=18, ang=(x * 3) & 2047)
    xr, yr = fit(SIGN_BYTE_SHACK, 1280)
    wsprite(m, LX - 8, -9728, 1024, SIGN_BYTE_SHACK, z=-10752, xr=xr, yr=yr, shade=-6)
    xr, yr = fit(POSTER_MOBILE, 448)
    wsprite(m, LX - 8, -8448, 1024, POSTER_MOBILE, z=-11264, xr=xr, yr=yr)
    # the boombox on the games rack (round 2b): a small block, its south face the speakers and tape deck
    rk = [s for s in m.sectors if s.name == 'games_rack' and s.outer[0][0] == 2688][0]
    bb_pts = rect(2712, -9296, 2920, -9184)
    R.blk(m, rk, bb_pts, 1664, CAB_BACK, name='boombox')
    faces(rk, bb_pts, W(CAB_BACK, units=(208, 104), restart=True))
    rk.set_wall((2920, -9184), (2712, -9184), W(BOOMBOX, units=(208, 104), restart=True))
    enemy(m, 3300, -8000, T.PIGCOP, ang=512, layer=0)
    xr, yr = fit(POSTER_MAGIC_EYE, 448)
    wsprite(m, 2112 + 8, -8704, 0, POSTER_MAGIC_EYE, z=-11264, xr=xr, yr=yr, layer=0)
    item(m, 2400, -10400, T.TRIPBOMBSPRITE, layer=0)

    # --- kitchen (ground, between them): the restaurants' back room, a back door from each shop
    kit = m.sector(rect(-2048, NK, 2048, NB), Surface(0, picnum=TILE_FLOOR, shade=14),
                   Surface(GC, picnum=CEIL_STAIN, shade=14), wall=W(T.TILED_WALL, units=1024, shade=12),
                   name='kitchen')
    for (x, prefix) in ((-2112, 'candy_back'), (2048, 'tech_back')):
        d = fdoor(m, rect(x, -10240, x + 64, -9728), floor_z=0, tex=SERVICE_DOOR, name=prefix + '_door')
        for nb in (kit, candy if x < 0 else tech):
            m.style_between(nb, d, W(SERVICE_DOOR, units=(512, 1024)))
    ceiling_light(m, -512, -9472, GC, 0, TILE_FLOOR, pic=CEIL_LIGHT_BROKEN, shade=8, floor_shade=14)
    # (round 5b, MEA-238: the ROM's grill grates (4249, a top view) the top of a steel block on each counter, 512
    # over it; two wall sprites standing in the counters before)
    for (x1, x2, gx) in ((-1792, -256, -1024), (512, 1792, 1152)):
        kc_w = W(COUNTER_FRONT, units=(512, 512), cstat=W_ALIGNBOTTOM, shade=8)     # (round 5b, FIX-201: facing=)
        kc = m.sector(rect(x1, -8448, x2, -8064), Surface(-4608, picnum=TRIM, shade=10),
                      Surface(GC, picnum=CEIL, shade=14), wall=kc_w, facing=kc_w, name='kitchen_counter')
        gp = rect(gx - 384, -8416, gx + 384, -8080)
        R.blk(m, kc, gp, 512, GRILL, shade=6, name='grill').floor.stat |= RELATIVE | SMOOSH
        faces(kc, gp, W(KITCHEN_STEEL, units=(768, 32), shade=8, restart=True, cstat_remove=W_ALIGNBOTTOM))
    for (x, y) in ((-1600, -10400), (1600, -10400), (1300, -10100)):
        m.sprite(x, y, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=12, layer=0)
    wsprite(m, -2112 - 8, -10560, 1024, EMPLOYEES_ONLY, z=-9216, xr=24, yr=24)
    enemy(m, -600, -9800, T.LIZTROOP, ang=512, layer=0)
    enemy(m, 900, -9000, T.LIZTROOP, ang=1024, layer=0)
    item(m, 0, -10400, T.CHAINGUNSPRITE, layer=0)
    for (x, y) in ((1850, -8760), (1680, -8650)):                 # gas for the grills: shoot it, it goes up
        m.sprite(x, y, T.SEENINE, z=None, xrepeat=24, yrepeat=24, hitag=GAS_PAIR, layer=0)

    # --- service stair behind the kitchen: up from the kitchen's north door to the food court
    stair_w2 = W(CONC_WALL, units=1024, shade=12)
    # (round 6b, play-test report 7: one flat ceiling over the stairwell, the side walls one surface, the ROM's
    # riser strip; the ceiling stepped up with the treads before)
    m.sector(rect(-2048, NK - 1088, -1536, NK - 64), Surface(0, picnum=T.CONCRETE, shade=12),
             Surface(L2C, picnum=CEIL_CONC, shade=12), wall=stair_w2, name='service_stair_bottom')
    sd1 = fdoor(m, rect(-2048, NK - 64, -1536, NK), floor_z=0, tex=SERVICE_DOOR, name='service_door_low')
    flight(m, (-1536, NK - 576), (1536, NK - 576), 1024, -2048, L2, 20, ceil=L2C, floor_tex=T.CONCRETE,
           ceil_tex=CEIL_CONC, riser=W(ROM_RISER, units=(1024, 135), shade=10), wall=stair_w2, name='service_stair')
    m.sector(rect(1536, NK - 1088, 2560, NK - 64), Surface(L2, picnum=T.CONCRETE, shade=12),
             Surface(L2C, picnum=CEIL_CONC, shade=12), wall=stair_w2, name='service_stair_top')
    m.sector(rect(1664, NK - 64, 2432, NK), Surface(L2, picnum=FOODCOURT_FLOOR, shade=6), Surface(UP_TOP, picnum=TRIM),
             wall=jamb, layer=1, name='service_door_high')
    item(m, 2048, NK - 576, T.FIRSTAID)

    # --- FOOD COURT (upper, over the three): three counters along the north wall, tables
    FCC = kz(-47104)                 # a tall hall: the food court's ceiling is above the gallery's (-82432; 5b -47104)
    # the walls: one picture from the ceiling to the floor (FCC..L2 = 2464 units), its wainscot at the floor.
    # Bottom-aligned walls of the room put it on the floor; the window walls' upper and lower parts are then
    # aligned to the ceiling, the same place; counters (raised floors) take it top-aligned.
    FC_UNITS = (kz(704 * 16) // 16, (L2 - FCC) // 16)      # (round 6: the picture K times larger, (704, 1408))
    fc_w = W(FC_WALL, units=FC_UNITS, cstat=W_ALIGNBOTTOM)
    fc_w_top = W(FC_WALL, units=FC_UNITS)
    fc = m.sector(rect(-LX, NK, LX, NB), Surface(L2, picnum=FOODCOURT_FLOOR, shade=0),
                  Surface(FCC, picnum=CEIL, shade=0), wall=fc_w, layer=1, name='food_court')
    camera(m, LX - 256, NB - 256, FCC, 1280, CAM_GROUP, sweep=240, tilt=-40, layer=1)
    # three skylights in the tall ceiling, a planter with a palm under the middle one, two lights between
    SLC = FCC - 4096
    for (x1, x2) in ((-3968, -2176), (-896, 896), (2176, 3968)):
        m.sector(rect(x1, -9856, x2, -8320), Surface(L2, picnum=FOODCOURT_FLOOR, shade=-4),
                 Surface(SLC, picnum=SKY_GLASS, shade=-4), wall=W(BEAM, units=1024, shade=4), layer=1,
                 name='fc_skylight')
    for (lx, broken) in ((-1792, False), (1280, True)):
        ceiling_light(m, lx, -8256, FCC, L2, FOODCOURT_FLOOR, pic=CEIL_LIGHT_BROKEN if broken else CEIL_LIGHT,
                      shade=4 if broken else -10, floor_shade=0, layer=1)
    pside = W(PLANTER_SIDE, units=(512, 512), restart=True)
    m.sector(rect(-384, -9344, 384, -8576), Surface(L2 - 5632, picnum=CEIL_CONC, shade=0),
             Surface(SLC, picnum=SKY_GLASS, shade=-4), wall=pside, layer=1, name='fc_planter_rim')
    fc_soil = m.sector(rect(-288, -9248, 288, -8672), Surface(L2 - 5120, picnum=PLANTER_SOIL, shade=2),
                       Surface(SLC, picnum=SKY_GLASS, shade=-4), wall=pside, layer=1, name='fc_planter_soil')
    # the palm (round 2b, INT-62): a trunk of bark from the soil, a skirt of dead fronds hanging under its top,
    # and (round 3, SHP-102) a compact dead crown on it: three crossed two-sided sprites, its fronds a third of the
    # trunk long (the long sloped fronds read as a teepee of guy ropes); one frond fallen on the floor
    soil_z = L2 - 5120
    ptop = soil_z - 13824                               # (round 4, FIX-142: 1536 higher, the crown above the rim)
    R.blk(m, fc_soil, R.octagon(0, -8960, 72), 13824, BARK, name='palm_trunk')
    faces(fc_soil, R.octagon(0, -8960, 72), W(BARK, units=(128, 256)))
    sx, sy = fit(PALM_SKIRT, 176, 384)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        wsprite(m, int(80 * math.cos(a)), -8960 + int(80 * math.sin(a)), int(a * 1024 / math.pi) & 2047, PALM_SKIRT,
                z=ptop + 6400, xr=sx, yr=sy, layer=1)
    # (round 5b, ATR-213: the three 512-wide crowns hung as a fringe round the trunk's top and the four thin fronds
    # read as fishbones: one wide crown (22696, 1024 across), a face sprite so it is whole from every side, its
    # apex (row 26 of 64) on the trunk's top and its fronds radiating out past the trunk)
    m.sprite(0, -8960, PALM_CROWN_WIDE, z=ptop + (64 - 26) * 32 * 4, xrepeat=32, yrepeat=32, cstat=0, shade=4,
             layer=1)
    floor_sprite(m, 620, -8460, FROND_DEAD, 24, 24, ang=1500, layer=1)
    # (round 5, FIX-166: the potted agave stood on the soil in front of the trunk: ROM grasses at its foot instead)
    for (gx, gy, pic, size, ga) in ((-190, -9130, 1219, 22, 300), (180, -8790, 803, 20, 1100), (200, -9110, 1219, 16, 1700),
                                    (-200, -8790, 803, 16, 500)):
        floor_sprite(m, gx, gy, pic, size, size, ang=ga, layer=1)
    xr, yr = fit(3585, 512)
    wsprite(m, -LX + 8, -9216, 0, 3585, z=L2 - 3072, xr=xr, yr=yr, layer=1)            # DUKEYS
    wsprite(m, LX - 8, -8704, 1024, 3585, z=L2 - 3072, xr=xr, yr=yr, layer=1)     # (was x-flipped: read mirrored)
    openings_h([(-1980, -836, 'win'), (-572, -220, 'win'), (-220, 220, 'door'), (220, 572, 'win'), (836, 1980, 'win')],
               1, 'fc', FOODCOURT_FLOOR)
    cf = W(COUNTER_FRONT, units=(512, 512), cstat=W_ALIGNBOTTOM)
    cf_out = W(COUNTER_FRONT, units=(512, 512))      # the court's side of a counter: pegged to the counter top
    # the three north counters: a counter (192 deep, returns at the ends) round a kitchen (320 deep) whose gear stands
    # against the back wall: PIZZA PALACE's brick oven, TACO TERROR's line, DUKE BURGER's grill and fryer.  On the
    # counters: registers, a soda fountain, LITTLE NEROS boxes (Home Alone), a BIG KAHUNA bag (Pulp Fiction).
    # The menus and signs sit above the gear.
    # (round 5, INT-70) the kitchens recessed: 640 deep behind the counter, under a soffit 1024 over the floor (the
    # court's tall ceiling stops at its face; the signs on it); a shutter half down over two of them, a steel hood
    # over the taco line and the grill, a sink and a fryer of stainless steel against the back wall
    KD, CD, SOF = 640, 832, L2 + kz(-16384)
    hoods = {'taco': (-672, 640), 'burger': (2848, 4192)}
    steel = {'pizza': [(-3136, -2624)], 'taco': [(656, 880)], 'burger': []}
    shutters = {'pizza': 416, 'burger': 576}
    gear = {'pizza': [(PIZZA_OVEN, -3584, 640)], 'taco': [(TACO_LINE, 0, 1280)], 'burger': [(BURGER_GRILL, 3520, 1280)]}
    on_top = {'pizza': [(PIZZA_BOXES, -3776, 320), (REGISTER, -2880, 224)],
              'taco': [(SODA_FOUNTAIN, -640, 384), (REGISTER, 576, 224)],
              'burger': [(KAHUNA_BAG, 3008, 288), (REGISTER, 3968, 224)]}
    for (x1, x2, menu, sign, name) in ((-4160, -2368, MENU_PIZZA, SIGN_PIZZA, 'pizza'),
                                       (-1024, 1024, MENU_TACO, SIGN_TACO, 'taco'),
                                       (2688, 4352, DUKEBURGER_MENU, None, 'burger')):
        ctr = m.sector(rect(x1, NK, x2, NK + CD), Surface(L2 - 3072, picnum=KIOSK_WOOD, shade=2),
                       Surface(FCC, picnum=CEIL, shade=0), wall=cf, walls={0: fc_w_top}, layer=1, name=name + '_counter')
        m.style_between(fc, ctr, cf_out)
        kit = m.sector(rect(x1 + 128, NK, x2 - 128, NK + KD), Surface(L2, picnum=TILE_FLOOR, shade=4),
                       Surface(SOF, picnum=CEIL, shade=0), wall=fc_w_top, layer=1, name=name + '_kitchen')
        m.style_between(kit, ctr, W(KIOSK_WOOD, units=(512, 512), shade=8))
        m.style_between(ctr, kit, fc_w_top)                 # the soffit's faces
        if name in hoods:
            hx1, hx2 = hoods[name]
            hd = m.sector(rect(hx1, NK + 16, hx2, NK + 448), Surface(L2, picnum=TILE_FLOOR, shade=4),
                          Surface(L2 - 16384, picnum=T.METAL_PLATE, shade=2), layer=1, name=name + '_kitchen')
            m.style_between(kit, hd, W(T.METAL_PLATE, units=(512, 512)))
        for (ux1, ux2) in steel[name]:
            un = m.sector(rect(ux1, NK + 16, ux2, NK + 336), Surface(L2 - 3072, picnum=T.METAL_PLATE, shade=2),
                          Surface(SOF, picnum=CEIL, shade=0), layer=1, name=name + '_kitchen')
            m.style_between(kit, un, W(KITCHEN_STEEL, units=(512, 192), restart=True))
        if name in shutters:
            drop, sw = shutters[name], x2 - x1 - 256
            wsprite(m, (x1 + x2) // 2, NK + KD - 8, 512, SHUTTER_SLATS, z=SOF + drop * 16, xr=fit(SHUTTER_SLATS, sw)[0],
                    yr=fit(SHUTTER_SLATS, sw, drop)[1], layer=1)
        for (pic, x, wd) in gear[name]:     # (round 5b, MEA-238: blocks 384 deep, the old pictures their fronts)
            fpic = {PIZZA_OVEN: PIZZA_OVEN_FRONT, TACO_LINE: TACO_LINE_FRONT, BURGER_GRILL: BURGER_GRILL_FRONT}[pic]
            tw, th = tile_size(pic)
            gh = int(round(wd * th / tw)) * 16          # (the picture's own proportions)
            gpts = rect(x - wd // 2, NK + 16, x + wd // 2, NK + 400)
            gc = container_at(m, gpts, 1)
            R.blk(m, gc, gpts, gh, T.METAL_PLATE, shade=2, name=name + '_gear')
            na = dict(restart=True, cstat_remove=W_ALIGNBOTTOM)
            faces(gc, gpts, W(KITCHEN_STEEL, units=(384, gh // 16), shade=4, **na))
            gc.set_wall((x - wd // 2, NK + 400), (x + wd // 2, NK + 400), W(fpic, units=(wd, gh // 16), shade=0, **na))
        for (pic, x, wd) in on_top[name]:
            xr, yr = fit(pic, wd)
            wsprite(m, x, NK + 736, 512, pic, z=L2 - 3072, xr=xr, yr=yr, cstat=S_WALL | S_ONESIDED, shade=-2,
                    layer=1)
        cx = (x1 + x2) // 2
        xr, yr = fit(menu, 1024 if menu != DUKEBURGER_MENU else 608)       # (under the soffit)
        wsprite(m, cx, NK + 8, 512, menu, z=L2 - 7680 if menu != DUKEBURGER_MENU else L2 - 6528, xr=xr, yr=yr,
                shade=-6, layer=1)
        if sign is not None:                                                 # (on the soffit's face)
            xr, yr = fit(sign, 1344)
            wsprite(m, cx, NK + KD + 8, 512, sign, z=SOF - 384, xr=xr, yr=yr, shade=-12, layer=1)
    m.sprite(4448, -9984, DUKEBURGER, z=L2, xrepeat=24, yrepeat=24, ang=512, cstat=S_BLOCK, clipdist=20, layer=1)
    # two more counters in the south corners: WOK THIS WAY, and CAPTAIN CROOK's fish and chips (the pirate-hat
    # fish bar in Fast Times at Ridgemont High's mall)
    for (x1, x2, menu, sign, outer, name) in ((-LX, -3328, MENU_WOK, SIGN_WOK, (2, 3), 'wok'),
                                              (3328, LX, MENU_CROOK, SIGN_CROOK, (1, 2), 'crook')):
        ctr = m.sector(rect(x1, NB - 448, x2, NB), Surface(L2 - 3072, picnum=KIOSK_WOOD, shade=2),
                       Surface(FCC, picnum=CEIL, shade=0), wall=cf, walls=dict((i, fc_w_top) for i in outer), layer=1,
                       name=name + '_counter')
        m.style_between(fc, ctr, cf_out)
        cx = (x1 + x2) // 2
        xr, yr = fit(menu, 1024)
        wsprite(m, cx, NB - 8, 1536, menu, z=L2 - 4608, xr=xr, yr=yr, shade=-6, layer=1)
        xr, yr = fit(sign, 1280)
        wsprite(m, cx, NB - 8, 1536, sign, z=L2 - 12800, xr=xr, yr=yr, shade=-12, layer=1)
    xr, yr = fit(NEON_OPEN, 512)
    wsprite(m, -1536, NK + 8, 512, NEON_OPEN, z=L2 - 7168, xr=xr, yr=yr, shade=-16, layer=1)
    xr, yr = fit(SIGN_FOOD_COURT, 1536)               # (round 6: 1536 wide, not 2048)
    wsprite(m, 0, NB - 8, 1536, SIGN_FOOD_COURT, z=L2 - 12800, xr=xr, yr=yr, shade=-10, layer=1)
    # tables and chairs (voxel models): pushed about, some chairs knocked over, trays left behind
    down = {(-2304, 320), (2944, -320), (3712, 320)}
    for i, (tx, ty) in enumerate(((-3584, -8960), (-2304, -9216), (-1280, -8960), (1280, -8960), (2432, -9216),
                                  (3712, -8960), (-2944, -8192), (2944, -8192))):
        vox(m, tx, ty, VOX_TABLE, ang=i * 300, layer=1)
        for (dx, a) in ((-320, 0), (320, 1024)):
            jog = ((tx + dx * 3) % 7 - 3) * 40                  # chairs pushed back at odd angles
            if (tx, dx) in down:
                vox(m, tx + dx * 3 // 2, ty + jog, VOX_CHAIR_DOWN, ang=a + 1024 + jog, layer=1)
            else:
                vox(m, tx + dx + jog // 4, ty + jog, VOX_CHAIR, ang=a + jog * 2, layer=1)
        m.sprite(tx + 40, ty - 30, FOOD_TRAY, z=L2 - 4480 - 8, xrepeat=16, yrepeat=16, cstat=S_FLOOR, layer=1)
    vox(m, -1700, -9800, VOX_CHAIR_DOWN, ang=200, layer=1)                 # knocked over
    for (x1, x2) in ((-LX, -3328), (3328, LX)):                            # stools at the two counters
        for k, sx in enumerate(range(x1 + 256, x2 - 128, 320)):
            vox(m, sx, NB - 448 - 200, VOX_STOOL, ang=sx, layer=1)
    for (x, y, pic, s, a) in ((-1800, -8300, LITTER_PAPER, 30, 300), (600, -9600, LITTER_CANS, 28, 900),
                              (2000, -8100, LITTER_PAPER, 28, 1500), (-3900, -9700, LITTER_CANS, 26, 100)):
        m.sprite(x, y, pic, z=L2 - 64, xrepeat=s, yrepeat=s, ang=a, cstat=S_FLOOR, layer=1)
    enemy(m, -2600, -9600, T.PIGCOP, ang=512, layer=1)
    enemy(m, 2000, -9700, T.PIGCOP, ang=512, layer=1)
    enemy(m, 0, -8100, T.OCTABRAIN, ang=512, z=L2 - 8192, layer=1)
    item(m, -4300, -8500, T.AMMO, layer=1)
    item(m, 4300, -8500, T.SHOTGUNAMMO, layer=1)

    # ==================================================================================== entrance hall
    hall = m.sector(rect(HALL_W, HALL_N, HALL_E, HALL_S), Surface(0, picnum=FLOOR_CHK_D, shade=6),
                    Surface(HALLC, picnum=CEIL, shade=6), wall=W(STONE_PANEL, units=1024, shade=6), name='hall')
    camera(m, HALL_E - 256, HALL_N + 256, HALLC, 768, CAM_GROUP, sweep=200, tilt=-40)
    for a in atrium:
        m.style_between(a, hall, W(PLASTER, units=1024, shade=4))
    # (round 6b, report 5) the bulkhead over the hall's opening, under the south eaves beam, and the mall's clock on it
    m.style_between(beam_s, hall, W(ATRIUM_BULKHEAD, units=(2048, 1088), shade=4))
    xr, yr = fit(ATRIUM_CLOCK, 768)
    wsprite(m, 0, VS - 8, 1536, ATRIUM_CLOCK, z=HALLC - 2048, xr=xr, yr=yr, shade=-2)
    # the column between the hall, the west gallery's end and the atrium
    hall.set_wall((HALL_W, HALL_N), (-VX, HALL_N), W(PILLAR, units=(768, 1536), cstat=W_ALIGNBOTTOM))
    # drop ceiling: lights, a broken one, missing tiles (dark recesses), stained tiles
    for (lx, ly) in ((-2560, 6144), (1536, 6144), (-512, 8192), (2560, 8192)):
        ceiling_light(m, lx, ly, HALLC, 0, FLOOR_CHK_D, floor_shade=6)
    ceiling_light(m, -512, 4608, HALLC, 0, FLOOR_CHK_D, pic=CEIL_LIGHT_BROKEN, shade=6, floor_shade=6)
    for (hx, hy) in ((-1024, 5120), (0, 4608), (512, 5120), (512, 6656)):
        ceiling_hole(m, hx, hy, HALLC, 0, FLOOR_CHK_D, floor_shade=6)
    for (sx, sy) in ((1024, 6656), (-2048, 7680)):
        m.sector(rect(sx, sy, sx + 512, sy + 512), Surface(0, picnum=FLOOR_CHK_D, shade=6),
                 Surface(HALLC, picnum=CEIL_STAIN, shade=6))
    # planter in front of MEGAVOLT (the reference view)
    planter(m, -2688, 4864, -1408, 5632, HALLC, [], container=hall)    # (round 5, FIX-166: no pots on its soil)
    for (gx, gy, pic, size, ga) in ((-2350, 5150, 1219, 26, 200), (-1750, 5300, 803, 24, 900), (-2050, 5050, 803, 18, 1500),
                                    (-1650, 5000, 1219, 18, 600)):
        floor_sprite(m, gx, gy, pic, size, size, ang=ga, layer=0)
    vox(m, -1100, 5000, VOX_AGAVE, ang=900)
    m.sprite(-1250, 5800, T.RUBBERCAN, z=None, xrepeat=24, yrepeat=24)
    # mall directory board
    board = m.sector(rect(1280, 7552, 1664, 7680), Surface(-12288, picnum=TRIM), Surface(HALLC, picnum=CEIL, shade=6),
                     name='directory')
    m.style_between(hall, board, W(DIRECTORY, units=(384, 768), restart=True))

    # MEGAVOLT (closed: grille, dark empty shop behind it)
    mv = m.sector(rect(-6144, 4352, HALL_W - 16, 7424), Surface(0, picnum=FLOOR_CHK_D, shade=12),
                  Surface(GC, picnum=CEIL_MISS, shade=14), wall=W(WALL_MEGAVOLT, units=1024, cstat=W_ALIGNBOTTOM, shade=12),
                  name='megavolt')
    R.shelf_bays(m, mv, (-6144, 4480), (-6144, 7296), bay=1024, goods=SHELF_EMPTY, goods_units=(512, 768), shade=12)
    R.toppled_gondola(m, mv, -4860, 6900, 0, L=1280, D=224, bins=SHELF_EMPTY, shade=12)
    # its front (round 2b, SHO-47): a thin strip between the hall and the shop, shut where plywood sheets cover
    # the grille (a solid face, so the sheets and the notice can stand in front of it as sprites: a sprite in
    # front of a masked wall loses to it), open at the one gap: planks nailed across it, the grille behind
    for (y1, y2, shut) in ((4352, 5696, True), (5696, 6144, False), (6144, 7424, True)):
        strip = m.sector(rect(HALL_W - 16, y1, HALL_W, y2), Surface(-14336 if shut else 0, picnum=FLOOR_CHK_D),
                         Surface(-14336, picnum=CEIL_MISS), wall=W(STONE_PANEL, units=1024, shade=6),
                         name='megavolt_front')
        if shut:
            m.style_between(hall, strip, W(STONE_PANEL, units=1024, shade=6))
            m.style_between(mv, strip, W(WALL_MEGAVOLT, units=1024, cstat=W_ALIGNBOTTOM, shade=12))
        else:
            masked(m, hall, strip, PLANKS)
            masked(m, strip, mv, PLANKS)                # (round 6: the same from both sides)
            m.style_between(hall, strip, W(STONE_PANEL, units=1024, shade=6))
    wsprite(m, HALL_W + 8, 5632, 0, SIGN_MEGAVOLT, z=-14848, xr=28, yr=28)    # (round 6: 1792 wide, not 2816)
    # (round 2b, SHO-47) plywood sheets over the grille, one gone (it lies on the floor in front) with planks
    # nailed across the gap; the notice taped on the sheet beside the gap
    px, py = fit(PLYWOOD, 448, 896)
    for (y, pic) in ((4576, PLYWOOD), (5024, PLYWOOD_TAGGED), (5472, PLYWOOD), (6368, PLYWOOD),
                     (6816, PLYWOOD_TAGGED), (7200, PLYWOOD)):
        wsprite(m, HALL_W + 6, y, 0, pic, z=0, xr=px, yr=py)
    ramp_sprite(m, (HALL_W + 40, 5920, -8), (HALL_W + 900, 5960, -136), 448, PLYWOOD)
    ox, oy = fit(OUT_OF_BUSINESS, 288)
    wsprite(m, HALL_W + 12, 6368, 0, OUT_OF_BUSINESS, z=-7424, xr=ox, yr=oy)
    for (x, y) in ((-5000, 5200), (-5300, 6400), (-4100, 6500)):
        m.sprite(x, y, T.BOX, z=None, xrepeat=32, yrepeat=32, shade=10)
    vox(m, -4600, 5800, VOX_CART_DOWN, ang=900, shade=10)
    item(m, -5300, 4700, T.ATOMICHEALTH)
    item(m, -5000, 4700, T.HEAVYHBOMB)
    enemy(m, -4800, 6200, T.DRONE, ang=0, z=-6144)
    floor_sprite(m, -4200, 5000, LITTER_PAPER, 30, 30, ang=300, shade=10)

    # restrooms: header, service door, small room
    hall_hdr = m.sector(rect(HALL_W - 64, 8064, HALL_W, 8576), Surface(0, picnum=FLOOR_CHK_D, shade=6),
             Surface(GC, picnum=TRIM), wall=W(TRIM, units=512), name='wc_header')
    wcd = fdoor(m, rect(HALL_W - 192, 8064, HALL_W - 64, 8576), floor_z=0, tex=SERVICE_DOOR, track=T.DOORTRACK,
               name='wc_door')
    wc = m.sector(rect(-5120, 7680, HALL_W - 192, 9088), Surface(0, picnum=TILE_FLOOR, shade=10),
                  Surface(GC, picnum=CEIL_STAIN, shade=10), wall=W(T.TILED_WALL, units=1024, shade=10),
                  name='restrooms')
    for nb in (wc, hall_hdr):
        m.style_between(nb, wcd, W(SERVICE_DOOR, units=(512, 1024)))
    wsprite(m, HALL_W + 6, 7860, 0, RESTROOM_SIGN, z=-11264, xr=32, yr=32)
    enemy(m, -4900, 8800, LIZ_ON_TOILET, ang=0)
    m.sprite(-4640, 8850, TOILET, z=None, xrepeat=32, yrepeat=32, ang=0)            # (use: pee; shoot: breaks)
    for x in (-4192, -3936):                                                        # urinals (same)
        wsprite(m, x, 9088 - 8, 1536, STALL, z=0, xr=24, yr=24)
    m.sprite(HALL_W + 160, 7660, WATERFOUNTAIN, z=-3072, xrepeat=40, yrepeat=48)     # drink; shoot: a spout
    item(m, -4400, 7950, T.FIRSTAID)
    wsprite(m, -5120 + 6, 7900, 0, T.FIREEXT, z=-4096, xr=32, yr=32)
    xr, yr = fit(MIRROR_REDRUM, 512)                        # The Shining
    wsprite(m, -4352, 7680 + 8, 512, MIRROR_REDRUM, z=-5120, xr=xr, yr=yr, shade=-2)
    # a tiled panel in the west wall opens (secret): a maintenance tunnel round to MEGAVOLT's back wall
    tile_w = W(T.TILED_WALL, units=1024, shade=10)
    sdoor = fdoor(m, rect(-5184, 8192, -5120, 8576), floor_z=0, tex=T.TILED_WALL, track=T.TILED_WALL, units=(1024, 1024),
                 name='wc_secret_door')
    tun = m.sector(rect(-6656, 8064, -5184, 8704), Surface(0, picnum=T.CONCRETE, shade=16),
                   Surface(kz(-12288), picnum=CEIL_CONC, shade=16), wall=W(CONC_WALL, units=1024, shade=16),
                   name='maintenance_tunnel')
    secret(tun)
    m.style_between(wc, sdoor, tile_w)
    m.style_between(tun, sdoor, W(CONC_WALL, units=1024, shade=16))
    m.sector(rect(-6656, 6400, -6208, 8064), Surface(0, picnum=T.CONCRETE, shade=16),
             Surface(kz(-12288), picnum=CEIL_CONC, shade=16), wall=W(CONC_WALL, units=1024, shade=16), name='maintenance_tunnel')
    m.sector(rect(-6208, 6528, -6144, 7040), Surface(0, picnum=FLOOR_CHK_D, shade=14), Surface(kz(-12288), picnum=CEIL_CONC, shade=14),
             wall=W(CONC_WALL, units=512, shade=14), name='megavolt_hole')
    ceiling_light(m, -5888, 8192, kz(-12288), 0, T.CONCRETE, pic=CEIL_LIGHT_BROKEN, shade=10, floor_shade=16, size=384)
    for (x, y) in ((-6450, 7700), (-6400, 6900)):
        floor_sprite(m, x, y, PUDDLE, 36, 30, shade=14)

    # south wall: vending machines, glass entrance doors, ATM, payphone, EXIT sign
    machine(m, rect(-3460, HALL_S - 96, -3140, HALL_S), 320, 0, HALLC, COLA_MACHINE, name='cola_machine')
    machine(m, rect(-3040, HALL_S - 96, -2720, HALL_S), 320, 0, HALLC, SNACK_MACHINE, name='snack_machine')
    for (x1, x2) in ((-2560, -1664), (512, 1408)):
        glazed(m, rect(x1, HALL_S, x2, HALL_S + 64), sill_z=0, top_z=GC, wall=W(TRIM, units=512), name='entrance')
    # wind lobby inside the two entrance doorways
    m.sector(rect(-1600, 8832, 448, HALL_S), Surface(0, picnum=FLOOR_CHK_D, shade=6), Surface(GC, picnum=CEIL, shade=6),
             wall=W(TRIM, units=512), name='wind_lobby')
    # (round 6, the play-test: "the main door always open, no lift door") the two doorways stand open for good: the
    # glass doors were kicked in, their frames (TRIM jambs) are empty, the glass lies on the floor either side and
    # one leaf, frame and all, lies on the paving outside.  No door sectors: nothing to open or shut
    for (x1, x2) in ((-1536, -640), (-512, 384)):
        m.sector(rect(x1, HALL_S, x2, HALL_S + 64), Surface(0, picnum=FLOOR_CHK_D, shade=8), Surface(GC, picnum=TRIM),
                 wall=W(TRIM, units=512), name='entrance_way')
    for (x, y, t, a) in ((-1300, 9120, 0, 300), (-900, 9420, 1, 1300), (-200, 9050, 2, 700), (150, 9500, 0, 1800),
                         (-1100, 9700, 2, 900)):
        floor_sprite(m, x, y, GLASS_SHARDS[t], 24, 24, ang=a, shade=6, layer=0)
    for (x, y, size, a) in ((-1000, 9180, 144, 400), (-300, 9600, 160, 1500), (200, 9150, 128, 100)):
        floor_sprite(m, x, y, SKY_SHARDS, *fit(SKY_SHARDS, size), ang=a, layer=0)
    ramp_sprite(m, (-60, 9420, 0), (-40, 10140, -320), 896, ENTRANCE_DOOR)     # the leaf on the paving, propped on
    wsprite(m, -576, 8832 - 6, 1536, EXIT_SIGN, z=-17408, xr=32, yr=32)
    wsprite(m, 2112, HALL_S - 6, 1536, ATM, z=-3584, xr=24, yr=24)
    wsprite(m, 1792, HALL_S - 6, 1536, PAYPHONE, z=-3072, xr=24, yr=24)
    # beside it the scar of a phone booth torn off the wall, its payphone on the floor (Commando)
    wsprite(m, 2432, HALL_S - 4, 1536, PHONE_SCAR, z=0, xr=24, yr=24)
    wsprite(m, 2432, HALL_S - 7, 1536, OUT_OF_ORDER, z=-7168, xr=14, yr=14)
    floor_sprite(m, 2350, 8880, PAYPHONE, 24, 24, ang=1800)
    floor_sprite(m, 2560, 8760, SHARDS, 26, 26, ang=300)
    wsprite(m, -3392, HALL_N + 6, 512, GRAND_OPENING, z=-6144, xr=24, yr=24)
    wsprite(m, -3392, HALL_N + 6, 512, CLOCK, z=-17408, xr=24, yr=24)
    wsprite(m, HALL_W + 6, 8900, 0, T.FIREEXT, z=-4096, xr=32, yr=32)
    floor_sprite(m, -1000, 8900, SHARDS, 30, 30, ang=500)
    ramp_sprite(m, (-1260, 8640, 0), (-940, 8760, -224), 448, CEIL)          # drop-ceiling tiles down
    ramp_sprite(m, (-700, 8980, 0), (-520, 9200, -96), 448, CEIL)
    floor_sprite(m, 400, 7600, LITTER_PAPER, 30, 30, ang=1300)
    floor_sprite(m, -2900, 7900, LITTER_CANS, 28, 28, ang=200)
    floor_sprite(m, 2900, 5000, LEAVES, 30, 30, ang=700)
    vox(m, 4250, 8500, VOX_CART, ang=1400)                       # off the walk to the garage vestibule

    # outside: plaza, garden, parking lot, street, garage exit ramp
    plaza = outside(m, hall)

    # KICKZ (open shop: windows, doorway, stockroom with a switch, shutter closet with the shotgun)
    kickz = m.sector(rect(HALL_E + 64, 4864, 7744, 8448), Surface(0, picnum=FLOOR_RUBBER, shade=0),  # (r4, FIX-140)
                  Surface(GC, picnum=CEIL, shade=0), wall=W(WALL_KICKZ, units=(512, 1024), cstat=W_ALIGNBOTTOM, shade=4),
                  name='kickz')
    sz = dict(goods=SHOE_WALL, goods_units=(512, 1024), tiers=1, shade=4)        # shoe walls: ledges
    R.shelf_bays(m, kickz, (4928, 4864), (7616, 4864), bay=1024, **sz)
    R.shelf_bays(m, kickz, (4928, 8448), (7616, 8448), bay=1024, **sz)
    tob = rect(5760, 6528, 6528, 6784)                      # the try-on bench
    R.blk(m, kickz, tob, 2304, WOOD_DARK, shade=4, name='try_on_bench')
    faces(kickz, tob, W(WOOD_DARK, units=(768, 144), shade=6, restart=True))
    pl = rect(6272, 7272, 6528, 7528)                       # Back to the Future Part II: the case, emptied
    R.blk(m, kickz, pl, 2304, WOOD_DARK, shade=4, name='laces_plinth')
    faces(kickz, pl, W(WOOD_DARK, units=(256, 144), shade=6, restart=True))
    gx, gy = fit(CLAW_GLASS, 256, 384)
    for (x, y, a, pic) in ((6400, 7280, 512, CLAW_GLASS_CRACKED), (6280, 7400, 0, CLAW_GLASS),
                           (6520, 7400, 0, CLAW_GLASS_CRACKED)):            # (the front pane is gone)
        wsprite(m, x, y, a, pic, z=-2304, xr=gx, yr=gy, cstat=S_WALL | S_TRANS)
    for (x, y, t, z) in ((6380, 7420, 0, -2368), (6450, 7350, 1, -2368), (6400, 7640, 2, -64), (6300, 7700, 0, -64)):
        m.sprite(x, y, GLASS_SHARDS[t], z=z, cstat=S_FLOOR, xrepeat=20, yrepeat=20, ang=(x * 3) & 2047)
    xr, yr = fit(SHOE_BOXES, 384)
    for (x, y) in ((7450, 5500), (5400, 7850)):
        m.sprite(x, y, SHOE_BOXES, z=None, xrepeat=xr, yrepeat=yr, cstat=S_BLOCK, clipdist=24)
    # (its ceiling lights: SHOP_CEILINGS, set after the light pools, round 3)
    glazed(m, rect(HALL_E, 5248, HALL_E + 64, 6272), sill_z=-2048, top_z=LO_TOP, wall=W(TRIM, units=512), name='kz_window1')
    m.sector(rect(HALL_E, 6400, HALL_E + 64, 7040), Surface(0, picnum=TILE_FLOOR), Surface(LO_TOP, picnum=TRIM),
             wall=W(TRIM, units=512), name='kz_door')
    glazed(m, rect(HALL_E, 7168, HALL_E + 64, 8064), sill_z=-2048, top_z=LO_TOP, wall=W(TRIM, units=512), name='kz_window2')
    wsprite(m, HALL_E - 8, 6656, 1024, SIGN_KICKZ, z=LO_TOP - 1024, xr=24, yr=24)    # (round 6: 1536 wide)
    wsprite(m, HALL_E - 6, 4700, 1024, POSTER_SALE, z=-4608, xr=24, yr=24)
    ramp_sprite(m, (HALL_E - 330, 5640, 0), (HALL_E - 40, 5640, -3584), 448, POSTER_SALE)   # a sale sign fallen
    for (x, y) in ((5100, 5600), (5100, 7700)):
        m.sprite(x, y, MANNEQUIN, z=None, xrepeat=24, yrepeat=24, ang=1024)
    enemy(m, 6300, 6000, T.LIZTROOP, ang=1024)
    item(m, 7200, 7850, T.AMMO)
    # stockroom
    std = fdoor(m, rect(7744, 6272, 7872, 7040), floor_z=0, tex=T.DOORTILE14, name='kz_stock_door')
    st = m.sector(rect(7872, 5632, 9216, 7680), Surface(0, picnum=T.CONCRETE, shade=12),
                  Surface(GC, picnum=CEIL_CONC, shade=12), wall=W(CONC_WALL, units=1024, shade=12), name='kz_stock')
    for nb in (kickz, st):
        m.style_between(nb, std, W(T.DOORTILE14, units=(768, 1024)))
    wsprite(m, 7744 - 6, 7300, 1024, EMPLOYEES_ONLY, z=-9216, xr=24, yr=24)
    ch = new_channel()
    switch(m, (7872, 5632), (9216, 5632), ch, z=-7168, picnum=T.DIPSWITCH, t=0.3)
    shd = door(m, rect(8320, 7680, 9088, 7808), floor_z=0, tex=SHUTTER, channel=ch, autoclose=None, name='kz_shutter')
    closet = m.sector(rect(8320, 7808, 9088, 8448), Surface(0, picnum=T.CONCRETE, shade=16), Surface(kz(-12288), picnum=CEIL_CONC, shade=16),
             wall=W(CONC_WALL, units=1024, shade=16), name='kz_closet')
    for nb in (st, closet):
        m.style_between(nb, shd, W(SHUTTER, units=(768, 1280)))
    item(m, 8560, 8150, T.SHOTGUNSPRITE)
    item(m, 8860, 8150, T.SHOTGUNAMMO)
    item(m, 8700, 8300, T.SHOTGUNAMMO)
    enemy(m, 8700, 6600, T.LIZTROOP, ang=1024)

    # garage access: the vestibule off the hall; a stair down to garage level B1
    gv = m.sector(rect(2688, HALL_S, HALL_E, 10752), Surface(0, picnum=GARAGE_FLOOR, shade=10),
                  Surface(GC, picnum=CEIL_CONC, shade=10), wall=W(CONC_WALL, units=1024, shade=10), name='garage_vest')
    wsprite(m, 3680, HALL_S - 6, 1536, SIGN_PARKING, z=-17408, xr=32, yr=32)
    ceiling_light(m, 3456, 9728, GC, 0, GARAGE_FLOOR, shade=-2, floor_shade=8)
    trench = [s for s in m.sectors if s.name == 'garage_ramp'][0]
    garage(m, gv, trench)

    # ==================================================================================== fight and items
    enemy(m, -600, 1200, T.PIGCOP, ang=512)
    enemy(m, 2300, -3600, T.PIGCOP, ang=512)
    enemy(m, 2300, -6900, T.PIGCOP, ang=512, z=L2)      # on the north gallery deck
    enemy(m, 3900, -2000, T.LIZTROOP, ang=1024, z=L2)   # on the east gallery deck
    item(m, -400, 7000, T.AMMO)
    item(m, -2200, -6900, T.AMMO, z=L2)
    item(m, 2200, -400, T.FIRSTAID)
    item(m, 300, -7000, T.HEAVYHBOMB, z=L2)
    item(m, -4000, 2000, T.AMMO)                        # west arcade, under the deck

    # ==================================================================================== starts
    m.start(-512, 17280, ang=1536, layer=0)              # at the bus stop, the mall ahead
    for (x, y) in ((-1280, 17280), (256, 17280), (-512, 16384)):
        m.coop_start(x, y, ang=1536, layer=0)
    # Duke Match starts, over the whole mall.  The engine takes at most 16 player starts in a game, the header's
    # included, and quits past that ("Too many player sprites"): 15 here, so no more without taking one away
    # (checked below)
    for (x, y, a) in ((-1200, -1000, 0), (-3900, -5000, 512), (3900, 3000, 1536), (0, 6000, 1536)):
        m.dm_start(x, y, ang=a)                         # atrium, west and east arcades, entrance hall
    # the gallery deck, west and north.  A start's z is where the game puts the player's eye (resetpspritevars),
    # so a deck start stands a player's height (38 << 8) above the deck's floor sprites: at the deck's own z the
    # feet were under the sprites and the player fell to the ground floor (alpha, B4)
    for (x, y, a) in ((-3900, 1000, 1536), (2300, -6900, 1024)):
        m.dm_start(x, y, ang=a, z=L2 - (38 << 8))
    m.dm_start(-6000, -3200, ang=0, layer=1)            # TOY BUNKER
    m.dm_start(-1600, -8000, ang=1536, layer=1)         # food court
    m.dm_start(5400, -6000, ang=0, layer=1)             # cinema lobby
    # (alpha, B4: the auditorium's and the roof's starts were behind the blue-card door and the door that closes by
    # itself; bots never open doors and a closed one cut 81 sectors off, so they are outside now: the street's
    # west end and the laundromat's lot, both open to the street)
    m.dm_start(-8000, 18944, ang=0, layer=0)            # the street, west of the wrecks
    m.dm_start(4992, 21440, ang=1536, layer=0)          # the laundromat's lot, under its ramp to the roof
    for (x, y, a) in ((-512, 10000, 512), (9000, 12800, 1024)):
        m.dm_start(x, y, ang=a, layer=0)                # plaza (the bus stop is the header's)
    for (x, y, a) in ((6000, 14000, 0), (11500, 13800, 1024)):
        m.dm_start(x, y, ang=a, layer=2)                # garage B1
    # (alpha) a 17th player start makes the game quit at load (premap.cpp, "Too many player sprites")
    n_starts = 1 + sum(1 for s in m.sprites if s.picnum == T.APLAYER and s.lotag == 0)
    assert n_starts <= 16, 'mall: %d player starts (Duke Match ones and the header\'s), the game takes 16' % n_starts
    # multiplayer only (pal != 0: the game drops them in single player): more guns, ammo and armour for co-op and
    # Duke Match where the single-player route has none
    for (x, y, pic, kw) in ((1000, 9900, T.SHOTGUNSPRITE, dict(layer=0)),     # plaza, under the canopy
                            (-2600, 6600, T.SHIELD, dict(layer=0)),           # entrance hall
                            (2400, -8900, T.SHOTGUNSPRITE, dict(layer=1)),    # food court
                            (-3900, -1800, T.SHOTGUNAMMO, dict(z=L2)),        # west gallery deck
                            (8448, 14336, T.CHAINGUNSPRITE, dict(layer=2)),   # garage B1, in the lane
                            (8704, 14592, T.BATTERYAMMO, dict(layer=2)),
                            (12200, -4700, T.RPGAMMO, dict(layer=1)),         # auditorium
                            (5900, -5600, T.FIRSTAID, dict(layer=1)),         # cinema lobby
                            (13600, -6200, T.SHIELD, dict(layer=3)),          # roof
                            (12400, -8200, T.CHAINGUNSPRITE, dict(layer=3)),
                            (12700, -8000, T.BATTERYAMMO, dict(layer=3))):
        item(m, x, y, pic, pal=1, **kw)

    roof_top, _ = mall_roof(m)              # (round 6) the mall's roof, its stair, the annex's and service roofs
    ring(m)                                 # (round 4) the voids, the middle and far rings (after every walkable sector)
    # light pools and dead corners (round 2b, brief 1.4): invisible patches of floor the light pass lights or darkens
    rooms = dict(((s.name, s.layer), s) for s in m.sectors)
    # (round 3, SHP-103 / GAM-98: a shop's one working light, a lit ROM fixture, goes in first where its pool is
    # wanted, and the pool round it; then the rest of its ceiling: dead fixtures, busted tubes, a missing tile)
    for spot in LIGHT_SPOTS:
        name, layer, prefer, kind, half = spot[:5]
        room, extra = rooms[(name, layer)], (spot[5] if len(spot) > 5 else {})
        if (name, layer) not in SHOP_CEILINGS:
            light_spot(m, room, prefer, kind, max_half=half, **extra)
            continue
        p = light_spot(m, room, prefer, kind, max_half=half, core=(512, 256), **extra)
        if p is not None:                       # the fixture at the middle of its pool
            b = _bbox(p.outer)
            ceiling_piece(m, p, 'fixture', ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), room=room, lit=True, margin=32)
        else:                                   # (a crowded shop: a smaller pool, the fixture as near as it goes)
            p = light_spot(m, room, prefer, kind, max_half=half, **extra)
            b = _bbox(p.outer) if p is not None else (prefer[0], prefer[1]) * 2
            ceiling_piece(m, room, 'fixture', ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), lit=True)
    # (round 4, FIX-140) the arcades' lit fixtures each get a floor pool over the aisle round them (cabinets on
    # every side: placed by hand, as the search above finds no square there; each holds its fixture whole)
    # (round 5, FIX-164: the second ends 64 short of the east wall: on it, its own walls took the map's plaster)
    for (key, r_) in ((('game_over', 0), rect(5632, 2144, 6368, 2608)), (('game_over', 0), rect(6720, 2912, 7680, 3392)),
                      (('zap_zone', 1), rect(-6112, 3008, -5408, 3936))):
        m.sector(r_, rooms[key].floor.copy(), rooms[key].ceil.copy(), name='pool', layer=key[1])
    for key, pieces in SHOP_CEILINGS.items():
        for (kind, want) in pieces:
            ceiling_piece(m, rooms[key], kind, want)
    # and their floors: a few pieces of the ROM's debris in every shop, and one touch of each shop's own (SHP-104)
    for k, key in enumerate(sorted(SHOP_CEILINGS)):
        scatter(m, rooms[key], 10, SHOP_DEBRIS, 1031 + k)
    for k, (key, pic, n, width, near, face) in enumerate(SHOP_TOUCHES):
        scatter(m, rooms[key], n, (pic,), 2003 + k, size=fit(pic, width), near=near, face=face)
    # (round 6b) OPTICS: its light over the aisle, a dead fixture by the frames, a few pieces of debris (after the
    # other shops, a seed of its own, so theirs stay where they were)
    opt = rooms[('optics', 0)]
    p = light_spot(m, opt, (-5376, -608), 'pool', max_half=320, core=(512, 256))
    if p is not None:
        b = _bbox(p.outer)
        ceiling_piece(m, p, 'fixture', ((b[0] + b[2]) // 2, (b[1] + b[3]) // 2), room=opt, lit=True, margin=32)
    ceiling_piece(m, opt, 'fixture', (-6080, -1150))
    scatter(m, opt, 5, SHOP_DEBRIS, 1099)
    # (round 4, FIX-140) TOY BUNKER's carpet torn up; (FIX-137) the loose sweets mapped twice as fine (8 units a
    # texel).  (Round 5b, FIX-200: the whole room's carpet, the light's pool and the fixtures' sectors too, so only
    # the light marks the pool.  Round 5's loop changed the room's picnum while comparing the pool against it,
    # and tore the room and not the pool.)
    toy = rooms[('toy_bunker', 1)]
    def mid(s_):
        return (sum(p[0] for p in s_.outer) // len(s_.outer), sum(p[1] for p in s_.outer) // len(s_.outer))
    carpet = toy.floor.picnum
    for s in [s_ for s_ in m.sectors if s_.layer == toy.layer and s_.floor.picnum == carpet and
              (s_ is toy or G.point_in_polygon(mid(s_), toy.outer) == 1)]:
        s.floor.picnum = CARPET_TORN
    for s in m.sectors:
        if s.floor.picnum == CANDY_TOP:
            s.floor.stat |= SMOOSH
        if s.floor.picnum == LAUNDRY_FLOOR:   # (round 5, MEA-191: 8 units a texel, the light's pool too)
            s.floor.stat |= SMOOSH

    # overhaul palette C, "reference slate" (brief 1.5): a dim slate-blue sky until the towers are built and
    # the dusk palettes A / B are compared (round 5)
    m.sky_colors((60, 64, 96), (88, 92, 126))
    # overhaul round 2 (newep-mapkit looks): the sky picture, an overcast dusk with the afterglow in the west
    # (assets/newepisode/mall/src/make_sky.py), fog toward its horizon haze (far walls outside melt into the sky;
    # indoors, rooms are short, so the fog only darkens the far end a little, like the old fade), 3D props and
    # sloped sprites
    sky_picture(m, SKY_DUSK, ang=SKY_ANG, top=60, bottom=-12)
    # (round 6) the roof (layer 3) lies over the whole mall: a sprite placed with neither layer nor z goes where the
    # kit puts it where layers overlap, on the lowest layer there, as before the roof; said so, not warned about
    for sp in m.sprites:
        if sp.layer is None and sp.z is None:
            at = m.sectors_at(sp.x, sp.y)
            if len(set(s.layer for s in at)) > 1:
                sp.layer = min(s.layer for s in at)
    fog(m, FOG_RGB, end=FOG_END, start=FOG_START)
    render_features(m, voxels=True, sloped_sprites=True)
    make_prop_blocks(m)                      # (round 6) the benches, tables (and block chairs), every sector made
    resolve_holes(m)                         # (round 5b: the solid holes, now that every sector is made)
    widen_street(m)                          # (round 6) the street's lanes and walks, wider
    ring_guard(m)                            # (the ring south of it moved with it: the far-clip guard again)
    m.infos.append('looks settled (round 6): %s' % ', '.join('%s %d' % kv for kv in sorted(settle_looks(m).items())))
    # map format v8 (4096 sectors / 16384 walls; same records as v7, the game reads it): room for the overhaul
    m.version = 8
    changed, kept = light_pass(m)            # last: it edits the built map (adding anything after rebuilds it)
    print('light pass: changed %(sectors)d sectors, %(walls)d walls, %(sprites)d sprites' % changed,
          '; negative (emissive) kept:', kept)
    return m


if __name__ == '__main__':
    mm = build()
    mm.validate()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
    os.makedirs(out, exist_ok=True)
    mm.preview(os.path.join(out, 'newep1.png'))
