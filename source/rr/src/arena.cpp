//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// Arenas for DukeMatch and Survival on Hollywood Holocaust (board 0) and Gun Crazy (board 1).
//
// Only the main street area of each map is played. The patch below edits the board in memory
// right after RT_LoadBoard and before prelevel, so the deleted sprites are never spawned, the
// moved items spawn where they now are and the spawn code reads the new tags:
//   - openings out of the arena are closed: a passage that is small enough is shown closed (its
//     ceiling is lowered to its floor, so the wall above it is drawn down to the ground); the
//     others get a blocking wall (cstat 1) on both sides;
//   - doors, cracks, switches, transporters and cards that would open a way out are made inert
//     or removed;
//   - player starts and items are moved into the arena;
//   - Survival only: a few weapons the map does not have are added, in its harder to reach corners.
// Every edit checks the board size and the sprite's picnum or the wall's neighbour first; an edit
// that does not match (another ROM region, a changed board) is skipped and counted.
// The sector lists say where players and enemies may be: bots and Survival enemies never path out
// of them, and Survival only spawns ground enemies on the "ground" sectors.

#include "duke3d.h"
#include "osd.h"
#include "arena.h"

struct ArenaSector { int16_t sect, expectLotag, lotag; uint8_t close; };  // close: ceiling down to the floor
enum : uint8_t { AW_BLOCK, AW_PICNUM, AW_LOTAG };
struct ArenaWall { int16_t wall, expectNext; uint8_t op; int16_t expectValue, value; };  // AW_BLOCK: wall and nextwall
enum : uint8_t { AS_DELETE, AS_HITAG, AS_LOTAG, AS_PAL0, AS_MOVE, AS_START, AS_ITEM };
// sect: the sector the sprite must be in (AS_DELETE/HITAG/LOTAG/PAL0) or goes to (AS_MOVE/START/ITEM).
// AS_START: value is the new lotag; sprite -1 inserts a new APLAYER. AS_HITAG/AS_LOTAG: value is the new tag.
// AS_ITEM (sprite -1, Survival only): a new pickup of tile expectPic there; it falls to the floor.
struct ArenaSprite { int16_t sprite, expectPic; uint8_t op; int16_t sect; int32_t x, y, z; int16_t ang; int32_t value; };

// Hollywood Holocaust (board 0): 391 sectors, 2469 walls, 711 sprites in the ROM
static ArenaSector const Arena0Sectors[] = {
    { 71, 23, 0, 0 },  // back door leaf: never opens
    { 72, 23, 0, 0 },  // back door leaf: never opens
    { 278, 20, 0, 0 },  // west complex door stays shut
    { 113, 0, 0, 1 },  // vent above the alley: shown closed (ceiling down to the floor)
};
static ArenaWall const Arena0Walls[] = {
    { 1426, 250, AW_BLOCK, 0, 0 },  // alley strip to the back door alcove (navigation) (and wall 1430)
    { 585, 113, AW_BLOCK, 0, 0 },  // vent mouth above the alley (and wall 509)
    { 813, 160, AW_BLOCK, 0, 0 },  // ticket window (players do not fit) (and wall 795)
};
static ArenaSprite const Arena0Sprites[] = {
    { 254, 546, AS_HITAG, 203, 0, 0, 0, 0, 0 },  // crack can no longer be blown open (sector 203, lotag 0, hitag 237, pal 0)
    { 471, 546, AS_HITAG, 203, 0, 0, 0, 0, 0 },  // crack can no longer be blown open (sector 203, lotag 0, hitag 237, pal 0)
    { 469, 1, AS_HITAG, 132, 0, 0, 0, 0, 30237 },  // crack SE13 (backup) (sector 132, lotag 13, hitag 237, pal 0)
    { 470, 1, AS_HITAG, 131, 0, 0, 0, 0, 30237 },  // crack SE13 (backup) (sector 131, lotag 13, hitag 237, pal 0)
    { 520, 1, AS_HITAG, 170, 0, 0, 0, 0, 30297 },  // SE13 opening 172 into 175 (sector 170, lotag 13, hitag 297, pal 0)
    { 521, 1, AS_HITAG, 169, 0, 0, 0, 0, 30297 },  // SE13 opening 172 into 175 (sector 169, lotag 13, hitag 297, pal 0)
    { 575, 1, AS_DELETE, 198, 0, 0, 0, 0, 0 },  // transporter to the rooftop (sector 198, lotag 7, hitag 252, pal 0)
    { 175, 1, AS_DELETE, 208, 0, 0, 0, 0, 0 },  // transporter to the rooftop (sector 208, lotag 7, hitag 252, pal 0)
    { 686, 60, AS_DELETE, 133, 0, 0, 0, 0, 0 },  // red card out of reach (sector 133, lotag 0, hitag 0, pal 21)
    { 197, 22, AS_PAL0, 155, 0, 0, 0, 0, 0 },  // kept with 1 human (sector 155, lotag 0, hitag 0, pal 1)
    { 295, 28, AS_PAL0, 114, 0, 0, 0, 0, 0 },  // kept with 1 human (sector 114, lotag 0, hitag 0, pal 1)
    { 623, 59, AS_PAL0, 159, 0, 0, 0, 0, 0 },  // kept with 1 human (sector 159, lotag 0, hitag 0, pal 1)
    { 293, 1405, AS_START, 122, -17996, -8256, 8192, 1265, 0 },  // was (-17996,-8256) sector 122 lotag 0
    { 559, 1405, AS_START, 122, -17996, -8256, 8192, 1265, 1 },  // was (19193,13829) sector 242 lotag 1
    { 613, 1405, AS_START, 241, -22348, -24128, 8192, 666, 0 },  // was (-22348,-24128) sector 241 lotag 0
    { 560, 1405, AS_START, 241, -22348, -24128, 8192, 666, 1 },  // was (17150,14994) sector 242 lotag 1
    { 152, 1405, AS_START, 241, -36232, -28976, 8192, 302, 0 },  // was (-4748,-28224) sector 364 lotag 0
    { 561, 1405, AS_START, 241, -36232, -28976, 8192, 302, 1 },  // was (20145,14172) sector 242 lotag 1
    { 294, 1405, AS_START, 163, -28552, -13872, 8192, 1786, 0 },  // was (-11340,-16192) sector 239 lotag 0
    { 562, 1405, AS_START, 163, -28552, -13872, 8192, 1786, 1 },  // was (17327,14519) sector 242 lotag 1
    { 333, 1405, AS_START, 165, -27272, -3888, 9216, 1557, 0 },  // was (-11468,-9920) sector 239 lotag 0
    { 563, 1405, AS_START, 165, -27272, -3888, 9216, 1557, 1 },  // was (19672,13997) sector 242 lotag 1
    { 440, 1405, AS_START, 355, -31112, -22064, 9216, 300, 0 },  // was (-16972,-9280) sector 354 lotag 0
    { 467, 1405, AS_START, 356, -22920, -17456, 8192, 898, 0 },  // was (-18508,-19008) sector 201 lotag 0
    { 564, 1405, AS_START, 122, -21640, -3888, 8192, 1412, 0 },  // was (16988,15479) sector 242 lotag 1
    { 565, 1405, AS_START, 139, -36488, -22576, 8192, 190, 0 },  // was (20636,14338) sector 242 lotag 1
    { 374, 28, AS_MOVE, 163, -28500, -17500, 8192, 0, 0 },  // from (-10188,-25856,2048) sector 73, lotag 0 pal 0
    { 688, 22, AS_MOVE, 122, -20000, -5500, 8192, 0, 0 },  // from (-17152,-7936,-8192) sector 121, lotag 0 pal 1
    { 287, 23, AS_MOVE, 281, -35840, -26112, -3072, 0, 0 },  // from (-16204,-18880,-43008) sector 123, lotag 0 pal 0
    { 103, 47, AS_MOVE, 273, -35340, -22272, -6144, 0, 0 },  // from (-15616,-17920,-16384) sector 223, lotag 0 pal 0
    { 669, 49, AS_MOVE, 352, -29388, -7744, 7168, 0, 0 },  // from (-17152,-7424,-8192) sector 121, lotag 0 pal 0
    { 195, 54, AS_MOVE, 352, -29400, -6400, 7168, 0, 0 },  // from (-11276,-9312,-8192) sector 354, lotag 0 pal 0
    { 146, 41, AS_MOVE, 164, -28364, -19392, 8192, 0, 0 },  // from (-19148,-18624,8192) sector 201, lotag 0 pal 1
    { 574, 44, AS_MOVE, 279, -36352, -26240, 1024, 0, 0 },  // from (-9932,-28608,2048) sector 138, lotag 0 pal 1
    { 336, 53, AS_MOVE, 241, -28352, -25984, 8192, 0, 0 },  // from (-6476,-24896,-10240) sector 313, lotag 0 pal 0
    { 606, 52, AS_MOVE, 139, -34060, -21824, 8192, 0, 0 },  // from (-11340,-16448,0) sector 239, lotag 0 pal 0
    { 272, 57, AS_MOVE, 355, -30000, -24500, 9216, 0, 0 },  // from (-10496,-7744,-14336) sector 130, lotag 0 pal 0
    { -1, 29, AS_ITEM, 352, -29388, -4096, 7168, 0, 0 },  // missile launcher, behind the last pillar of the west arcade
    { -1, 42, AS_ITEM, 352, -29388, -9088, 7168, 0, 0 },  // missiles, behind its first pillar
    { -1, 25, AS_ITEM, 162, -21100, -21750, 8192, 0, 0 },  // shrinker, at the back of the covered corner by the crack
    { -1, 45, AS_ITEM, 162, -21100, -22050, 8192, 0, 0 },  // expander ammo, beside it
    { -1, 27, AS_ITEM, 282, -34976, -26144, 1024, 0, 0 },  // laser tripbombs, on the taxi's roof in the north-west corner
};
static int16_t const Arena0List[] = { 0, 2, 3, 92, 93, 94, 95, 114, 122, 125, 126, 127, 128, 129, 139, 140, 141, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 159, 161, 162, 163, 164, 165, 171, 172, 173, 187, 188, 189, 190, 191, 192, 193, 194, 197, 198, 199, 200, 228, 240, 241, 249, 256, 257, 258, 266, 267, 268, 269, 273, 274, 279, 280, 281, 282, 283, 352, 355, 356, 357 };
static int16_t const Arena0Ground[] = { 0, 122, 139, 162, 163, 164, 165, 198, 240, 241, 352, 355, 356 };

// Gun Crazy (board 1): 432 sectors, 2782 walls, 928 sprites in the ROM
static ArenaSector const Arena1Sectors[] = {
    { 47, 0, 0, 1 },  // gun shop doorway: shown closed (ceiling down to the floor)
    { 430, 0, 0, 1 },  // foot of the Duke Burger stairs: shown closed (ceiling down to the floor)
};
static ArenaWall const Arena1Walls[] = {
    { 245, 116, AW_BLOCK, 0, 0 },  // gun shop doorway (and wall 635)
    { 2760, 429, AW_BLOCK, 0, 0 },  // foot of the Duke Burger stairs (and wall 2756)
    { 2370, 298, AW_BLOCK, 0, 0 },  // vent 370 high in the wall: Survival enemies got pushed in (and wall 1827)
    { 2365, 317, AW_BLOCK, 0, 0 },  // vent 369, the same (and wall 1977)
    { 2366, 318, AW_BLOCK, 0, 0 },  // vent 369, the same (and wall 1983)
    { 1595, 430, AW_PICNUM, 750, 757 },  // the closed stair foot looks like the walls beside it (was 750)
    { 641, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
    { 642, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
    { 643, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
    { 644, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
    { 645, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
    { 646, 57, AW_LOTAG, 247, 0 },  // revolving door trigger inside the gun shop
};
static ArenaSprite const Arena1Sprites[] = {
    { 238, 8, AS_DELETE, 260, 0, 0, 0, 0, 0 },  // master switch that collapses the building (sector 260, lotag 317, hitag 0, pal 0)
    { 545, 2, AS_DELETE, 57, 0, 0, 0, 0, 0 },  // revolving door can never turn (sector 57, lotag 247, hitag 0, pal 0)
    { 72, 2, AS_DELETE, 299, 0, 0, 0, 0, 0 },  // door 299 becomes a push door (sector 299, lotag 707, hitag 0, pal 0)
    { 883, 2, AS_DELETE, 328, 0, 0, 0, 0, 0 },  // door 328 becomes a push door (sector 328, lotag 696, hitag 0, pal 0)
    { 605, 60, AS_DELETE, 319, 0, 0, 0, 0, 0 },  // access card (sector 319, lotag 0, hitag 0, pal 21)
    { 655, 60, AS_DELETE, 181, 0, 0, 0, 0, 0 },  // access card (sector 181, lotag 0, hitag 0, pal 23)
    { 784, 60, AS_DELETE, 198, 0, 0, 0, 0, 0 },  // access card (sector 198, lotag 0, hitag 0, pal 0)
    { 520, 57, AS_DELETE, 304, 0, 0, 0, 0, 0 },  // jetpack reachable by jumping (sector 304, lotag 0, hitag 0, pal 1)
    { 764, 57, AS_DELETE, 158, 0, 0, 0, 0, 0 },  // jetpack (sector 158, lotag 0, hitag 0, pal 0)
    { 536, 130, AS_LOTAG, 179, 0, 0, 0, 0, 0 },  // yellow door switch (sector 179, lotag 255, hitag 169, pal 23)
    { 234, 130, AS_LOTAG, 174, 0, 0, 0, 0, 0 },  // switch (sector 174, lotag 315, hitag 169, pal 0)
    { 686, 864, AS_LOTAG, 172, 0, 0, 0, 0, 0 },  // power switch (sector 172, lotag 317, hitag 0, pal 0)
    { 687, 162, AS_LOTAG, 175, 0, 0, 0, 0, 0 },  // dip switch (sector 175, lotag 316, hitag 1, pal 0)
    { 688, 162, AS_LOTAG, 175, 0, 0, 0, 0, 0 },  // dip switch (sector 175, lotag 316, hitag 0, pal 0)
    { 689, 162, AS_LOTAG, 176, 0, 0, 0, 0, 0 },  // dip switch (sector 176, lotag 316, hitag 1, pal 0)
    { 690, 162, AS_LOTAG, 176, 0, 0, 0, 0, 0 },  // dip switch (sector 176, lotag 316, hitag 0, pal 0)
    { 198, 23, AS_PAL0, 322, 0, 0, 0, 0, 0 },  // kept with 1 human (sector 322, lotag 0, hitag 0, pal 1)
    { 129, 47, AS_PAL0, 195, 0, 0, 0, 0, 0 },  // kept with 1 human (sector 195, lotag 0, hitag 0, pal 1)
    { 138, 2, AS_DELETE, 199, 0, 0, 0, 0, 0 },  // activator in an excluded area (sector 199, lotag 320, hitag 0, pal 0)
    { 543, 2, AS_DELETE, 9, 0, 0, 0, 0, 0 },  // activator in an excluded area (sector 9, lotag 320, hitag 0, pal 0)
    { 603, 2, AS_DELETE, 112, 0, 0, 0, 0, 0 },  // activator in an excluded area (sector 112, lotag 320, hitag 0, pal 0)
    { 783, 2, AS_DELETE, 89, 0, 0, 0, 0, 0 },  // activator in an excluded area (sector 89, lotag 320, hitag 0, pal 0)
    { 882, 140, AS_LOTAG, 329, 0, 0, 0, 0, 0 },  // switch in an excluded area (sector 329, lotag 696, hitag 0, pal 0)
    { 449, 1405, AS_START, 322, -8448, 28672, 8192, 0, 0 },  // was (-2048,12672) sector 32 lotag 0
    { 450, 1405, AS_START, 258, -10496, 16384, 9216, 0, 0 },  // was (-3328,2048) sector 18 lotag 0
    { 493, 1405, AS_START, 261, 5632, 21504, 9216, 1024, 0 },  // was (-25344,31744) sector 75 lotag 0
    { 431, 1405, AS_START, 260, 7168, 30720, 9216, 1280, 0 },  // was (-8512,30496) sector 429 lotag 0
    { -1, 1405, AS_START, 303, -10240, 21760, 8192, 0, 0 },  // new
    { -1, 1405, AS_START, 298, -6144, 26368, 8192, 1024, 0 },  // new
    { 412, 28, AS_MOVE, 258, -9216, 12288, 9216, 0, 0 },  // from (-5120,12288,8192) sector 32, lotag 0 pal 0
    { 451, 22, AS_MOVE, 261, 5120, 24576, 9216, 0, 0 },  // from (3936,13952,-33792) sector 168, lotag 0 pal 0
    { 111, 22, AS_MOVE, 260, 8192, 32768, 9216, 0, 0 },  // from (-17472,27584,-32768) sector 229, lotag 0 pal 0
    { 645, 54, AS_MOVE, 259, 3072, 16384, 9216, 0, 0 },  // from (32,6688,8192) sector 122, lotag 0 pal 0
    { 646, 47, AS_MOVE, 179, 2304, 30208, 8192, 0, 0 },  // from (32,7168,8192) sector 122, lotag 0 pal 0
    { 128, 44, AS_MOVE, 322, -7808, 28160, 8192, 0, 0 },  // from (384,37504,-8192) sector 98, lotag 0 pal 0
    { 578, 53, AS_MOVE, 296, -7424, 23552, 8192, 0, 0 },  // from (-24000,30784,-65536) sector 139, lotag 0 pal 0
    { 762, 55, AS_MOVE, 171, 1792, 25600, -24576, 0, 0 },  // from (3136,40640,10240) sector 158, lotag 0 pal 0
    { 245, 49, AS_MOVE, 258, -8704, 12288, 9216, 0, 0 },  // from (-13568,27840,-32768) sector 225, lotag 0 pal 0
    { 110, 41, AS_MOVE, 261, 5632, 24576, 9216, 0, 0 },  // from (-17792,27840,-32768) sector 229, lotag 0 pal 0
    { 668, 41, AS_MOVE, 260, 8704, 32768, 9216, 0, 0 },  // from (-64,12800,-29696) sector 31, lotag 0 pal 0
    { -1, 24, AS_ITEM, 231, -6400, 10368, -1024, 0, 0 },  // plasma cannon, up on a ledge in the alley by the gun shop
    { -1, 37, AS_ITEM, 404, -6400, 12160, -1024, 0, 0 },  // plasma ammo, on the next ledge
    { -1, 29, AS_ITEM, 290, -4672, 23488, 3072, 0, 0 },  // missile launcher, on the ledge of Duke Burger's side room
    { -1, 42, AS_ITEM, 291, -5500, 23500, 8192, 0, 0 },  // missiles, in that room
    { -1, 25, AS_ITEM, 312, -7136, 30624, 3072, 0, 0 },  // shrinker, up behind Duke Burger's counter
    { -1, 45, AS_ITEM, 310, -6432, 30560, 2048, 0, 0 },  // expander ammo, beside it
};
static int16_t const Arena1List[] = { 97, 130, 149, 154, 155, 171, 172, 173, 174, 175, 176, 177, 178, 179, 182, 192, 193, 194, 195, 231, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 310, 312, 313, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 327, 328, 329, 400, 401, 403, 404 };
static int16_t const Arena1Ground[] = { 149, 154, 155, 178, 179, 258, 259, 260, 261, 262, 264, 265, 266, 267, 268, 270, 279, 280, 281, 282, 283, 286, 287, 291, 293, 294, 295, 296, 297, 298, 302, 303, 306, 315, 317, 318, 321, 322, 323, 324, 327, 329, 401, 403 };


struct ArenaPatch
{
    int16_t level, numSectors, numWalls, numSprites;              // guard: the board as it is in the USA ROM
    int16_t startSect; int32_t startX, startY; int16_t startAng;  // board start (spawn point 0)
    ArenaSector const *sectors; int16_t sectorCount;
    ArenaWall const *walls; int16_t wallCount;
    ArenaSprite const *sprites; int16_t spriteCount;
    int16_t const *arena; int16_t arenaCount;
    int16_t const *ground; int16_t groundCount;
};

#define ARENA_COUNT(a) ((int16_t)ARRAY_SIZE(a))

static ArenaPatch const s_arenaPatches[] = {
    { 0, 391, 2469, 711, 355, -24200, -9264, 1429,
      Arena0Sectors, ARENA_COUNT(Arena0Sectors), Arena0Walls, ARENA_COUNT(Arena0Walls), Arena0Sprites, ARENA_COUNT(Arena0Sprites),
      Arena0List, ARENA_COUNT(Arena0List), Arena0Ground, ARENA_COUNT(Arena0Ground) },
    { 1, 432, 2782, 928, 259, -2048, 17408, 0,  // facing east, down the street
      Arena1Sectors, ARENA_COUNT(Arena1Sectors), Arena1Walls, ARENA_COUNT(Arena1Walls), Arena1Sprites, ARENA_COUNT(Arena1Sprites),
      Arena1List, ARENA_COUNT(Arena1List), Arena1Ground, ARENA_COUNT(Arena1Ground) },
};

enum { ARENA_ALLOWED = 1, ARENA_GROUND = 2 };
static uint8_t s_arenaMask[MAXSECTORS];
static int32_t s_arenaActive;

int32_t Arena_Active(void) { return s_arenaActive; }

int32_t Arena_SectorAllowed(int32_t const sectNum)
{
    if (!s_arenaActive)
        return 1;
    return (unsigned)sectNum < (unsigned)numsectors && (s_arenaMask[sectNum] & ARENA_ALLOWED);
}

int32_t Arena_GroundSpawn(int32_t const sectNum)
{
    if (!s_arenaActive)
        return 1;
    return (unsigned)sectNum < (unsigned)numsectors && (s_arenaMask[sectNum] & ARENA_GROUND);
}

// Leak log (dm_log / sv_log): each sprite seen outside the arena is reported once per sector.
#define ARENA_MAX_LEAKS 256
static int32_t s_leakCount;
static int16_t s_leakSprite[ARENA_MAX_LEAKS], s_leakSect[ARENA_MAX_LEAKS];
static int32_t s_arenaTic;

// Test input (arena_input): replaces a player's input, a queue of steps of a number of tics each.
#define ARENA_INPUT_STEPS 8
struct ArenaTestInput { int32_t tics, fvel, svel, avel; uint32_t bits; };
static ArenaTestInput s_testInput[MAXPLAYERS][ARENA_INPUT_STEPS];
static int32_t s_testInputCount[MAXPLAYERS];

static int32_t Arena_BoardSprites(void)
{
    int32_t n = 0;
    for (int32_t i = 0; i < MAXSPRITES; ++i)
        n += sprite[i].statnum < MAXSTATUS;
    return n;
}

static int32_t Arena_ApplySprite(ArenaSprite const &e, int32_t const level)
{
    if (e.sprite < 0)  // a new player start or (AS_ITEM) pickup
    {
        if ((unsigned)e.sect >= (unsigned)numsectors)
            return 0;
        int32_t const i = insertsprite(e.sect, 0);
        if (i < 0)
            return 0;
        spritetype *const s = &sprite[i];
        int16_t const sect = s->sectnum, stat = s->statnum;
        Bmemset(s, 0, sizeof(spritetype));
        s->sectnum = sect;
        s->statnum = stat;
        s->picnum = e.op == AS_ITEM ? e.expectPic : APLAYER;
        s->x = e.x;
        s->y = e.y;
        s->z = e.z;
        s->ang = e.ang;
        s->lotag = e.op == AS_ITEM ? 0 : e.value;
        s->owner = -1;
        s->xrepeat = s->yrepeat = e.op == AS_ITEM ? 32 : 42;
        return 1;
    }

    if ((unsigned)e.sprite >= MAXSPRITES)
        return 0;
    spritetype *const s = &sprite[e.sprite];
    if (s->statnum >= MAXSTATUS || s->picnum != e.expectPic)
    {
        OSD_Printf("arena patch: level %d sprite %d is pic %d, expected %d\n", level, e.sprite, (int32_t)s->picnum, e.expectPic);
        return 0;
    }

    switch (e.op)
    {
        case AS_DELETE:
        case AS_HITAG:
        case AS_LOTAG:
        case AS_PAL0:
            if (s->sectnum != e.sect)
            {
                OSD_Printf("arena patch: level %d sprite %d is in sector %d, expected %d\n", level, e.sprite, (int32_t)s->sectnum, e.sect);
                return 0;
            }
            if (e.op == AS_DELETE)
                deletesprite(e.sprite);
            else if (e.op == AS_HITAG)
                s->hitag = e.value;
            else if (e.op == AS_LOTAG)
                s->lotag = e.value;
            else
                s->pal = 0;
            return 1;

        case AS_MOVE:
        case AS_START:
            if ((unsigned)e.sect >= (unsigned)numsectors)
                return 0;
            s->x = e.x;
            s->y = e.y;
            s->z = e.z;
            if (e.op == AS_START)
            {
                s->ang = e.ang;
                s->lotag = e.value;
            }
            else
            {
                s->lotag = 0;
                s->pal = 0;
            }
            if (s->sectnum != e.sect)
                changespritesect(e.sprite, e.sect);
            return 1;
    }
    return 0;
}

void Arena_ApplyBoardPatch(void)
{
    s_arenaActive = 0;
    Bmemset(s_arenaMask, 0, sizeof(s_arenaMask));
    s_leakCount = 0;
    Bmemset(s_testInputCount, 0, sizeof(s_testInputCount));

    if (!REALITY || !(g_redSplitDukeMatchMode || g_survivalMode))
        return;

    ArenaPatch const *p = nullptr;
    for (auto const &patch : s_arenaPatches)
        if (patch.level == rt_levelnum)
            p = &patch;
    if (p == nullptr)
        return;

    int32_t const boardSprites = Arena_BoardSprites();
    if (numsectors != p->numSectors || numwalls != p->numWalls || boardSprites != p->numSprites)
    {
        OSD_Printf("arena patch: level %d not applied: the board has %d sectors, %d walls, %d sprites (expected %d, %d, %d)\n",
                   p->level, numsectors, numwalls, boardSprites, p->numSectors, p->numWalls, p->numSprites);
        return;
    }

    int32_t done = 0, skipped = 0;

    for (int32_t k = 0; k < p->sectorCount; ++k)
    {
        ArenaSector const &e = p->sectors[k];
        sectortype *const sec = &sector[e.sect];
        if (sec->lotag != e.expectLotag)
        {
            OSD_Printf("arena patch: level %d sector %d has lotag %d, expected %d\n", p->level, e.sect, (int32_t)sec->lotag, e.expectLotag);
            ++skipped;
            continue;
        }
        sec->lotag = e.lotag;
        if (e.close)
        {
            sec->ceilingz = sec->floorz;
            sec->ceilingstat &= ~2;  // flat, so it meets the (flat) floor everywhere
        }
        ++done;
    }

    for (int32_t k = 0; k < p->wallCount; ++k)
    {
        ArenaWall const &e = p->walls[k];
        walltype *const w = &wall[e.wall];
        int32_t const value = e.op == AW_PICNUM ? w->picnum : e.op == AW_LOTAG ? w->lotag : 0;
        if (w->nextsector != e.expectNext || value != e.expectValue)
        {
            OSD_Printf("arena patch: level %d wall %d leads to sector %d with value %d, expected %d and %d\n", p->level, e.wall,
                       (int32_t)w->nextsector, value, e.expectNext, e.expectValue);
            ++skipped;
            continue;
        }
        if (e.op == AW_BLOCK)
        {
            w->cstat |= 1;
            if (w->nextwall >= 0)
                wall[w->nextwall].cstat |= 1;
        }
        else if (e.op == AW_PICNUM)
            w->picnum = e.value;
        else
            w->lotag = e.value;
        ++done;
    }

    // Tags, palettes, moves and starts first, deletions last.
    for (int32_t pass = 0; pass < 2; ++pass)
        for (int32_t k = 0; k < p->spriteCount; ++k)
        {
            ArenaSprite const &e = p->sprites[k];
            if ((e.op == AS_DELETE) != (pass == 1) || (e.op == AS_ITEM && !g_survivalMode))
                continue;
            if (Arena_ApplySprite(e, p->level))
                ++done;
            else
                ++skipped;
        }

    // The board start becomes spawn point 0 in resetpspritevars.
    DukePlayer_t *const ps = g_player[0].ps;
    ps->pos.x = p->startX;
    ps->pos.y = p->startY;
    ps->pos.z = getflorzofslope(p->startSect, p->startX, p->startY) - PHEIGHT;
    ps->q16ang = fix16_from_int(p->startAng);
    ps->cursectnum = p->startSect;
    ++done;

    for (int32_t k = 0; k < p->arenaCount; ++k)
        s_arenaMask[p->arena[k]] |= ARENA_ALLOWED;
    for (int32_t k = 0; k < p->groundCount; ++k)
        s_arenaMask[p->ground[k]] |= ARENA_GROUND;

    s_arenaActive = 1;
    s_arenaTic = 0;
    OSD_Printf("arena patch: level %d, %d edits, %d skipped\n", p->level, done, skipped);
}

static void Arena_ReportLeak(int32_t const spriteNum, int32_t const sectNum)
{
    for (int32_t k = 0; k < s_leakCount; ++k)
        if (s_leakSprite[k] == spriteNum && s_leakSect[k] == sectNum)
            return;
    if (s_leakCount < ARENA_MAX_LEAKS)
    {
        s_leakSprite[s_leakCount] = spriteNum;
        s_leakSect[s_leakCount] = sectNum;
        ++s_leakCount;
    }
    spritetype const *const s = &sprite[spriteNum];
    OSD_Printf("ARENA LEAK: sprite %d (pic %d) in sector %d at (%d, %d, %d)\n", spriteNum, (int32_t)s->picnum, sectNum, (int32_t)s->x,
               (int32_t)s->y, (int32_t)s->z);
}

void Arena_Tick(void)
{
    if (!s_arenaActive || !(g_dukeMatchLog || g_survivalLog))
        return;
    if (++s_arenaTic % GAMETICSPERSEC)
        return;

    for (int32_t TRAVERSE_CONNECT(p))
    {
        DukePlayer_t const *const ps = g_player[p].ps;
        if (ps == nullptr || ps->i < 0)
            continue;
        int32_t const sect = sprite[ps->i].sectnum;
        if (sect >= 0 && !Arena_SectorAllowed(sect))
            Arena_ReportLeak(ps->i, sect);
    }

    if (g_survivalMode)
        for (int32_t i = headspritestat[STAT_ACTOR]; i >= 0; i = nextspritestat[i])
            if (A_CheckEnemySprite(&sprite[i]) && sprite[i].sectnum >= 0 && !Arena_SectorAllowed(sprite[i].sectnum))
                Arena_ReportLeak(i, sprite[i].sectnum);
}

void Arena_OverrideInput(int32_t const playerNum, input_t *const in)
{
    if ((unsigned)playerNum >= MAXPLAYERS || s_testInputCount[playerNum] <= 0)
        return;
    ArenaTestInput const t = s_testInput[playerNum][0];
    if (--s_testInput[playerNum][0].tics <= 0)
    {
        --s_testInputCount[playerNum];
        Bmemmove(&s_testInput[playerNum][0], &s_testInput[playerNum][1], sizeof(ArenaTestInput) * s_testInputCount[playerNum]);
    }
    // As P_GetInput does: forward/sideways along the way the player faces, turned into the world.
    DukePlayer_t const *const ps = g_player[playerNum].ps;
    int32_t const ang = fix16_to_int(ps->q16ang) & 2047;
    in->fvel = mulscale9(t.fvel, sintable[(ang + 2560) & 2047]) + mulscale9(t.svel, sintable[(ang + 2048) & 2047]) + ps->fric.x;
    in->svel = mulscale9(t.fvel, sintable[(ang + 2048) & 2047]) + mulscale9(t.svel, sintable[(ang + 1536) & 2047]) + ps->fric.y;
    in->q16avel = fix16_from_int(t.avel);
    in->q16horz = 0;
    in->bits = t.bits;
    in->extbits = (t.fvel > 0) | ((t.fvel < 0) << 1) | ((t.svel > 0) << 2) | ((t.svel < 0) << 3);
}

//////////////////////////////////////////////////////////////////////////////
// Test aids
//////////////////////////////////////////////////////////////////////////////

static int32_t Arena_PlayerArg(char const *const arg)
{
    int32_t const p = Batol(arg) - 1;
    if ((unsigned)p >= MAXPLAYERS || g_player[p].ps == nullptr || g_player[p].ps->i < 0)
        return -1;
    return p;
}

// arena_setpos <player 1-8> <x> <y> <z|f> <ang> [horiz]: puts a player there (z = eye height; f = standing on the floor).
static int osdcmd_arena_setpos(osdcmdptr_t parm)
{
    if (parm->numparms < 5)
        return OSDCMD_SHOWHELP;
    int32_t const p = Arena_PlayerArg(parm->parms[0]);
    if (p < 0)
        return OSDCMD_SHOWHELP;
    DukePlayer_t *const ps = g_player[p].ps;
    int32_t const x = Batol(parm->parms[1]), y = Batol(parm->parms[2]);
    int32_t const onFloor = parm->parms[3][0] == 'f';
    int16_t sect = ps->cursectnum;
    // A given z picks the right one of stacked rooms (the HH alley runs under the alley-building rooms).
    if (onFloor)
        updatesector(x, y, &sect);
    else
        updatesectorz(x, y, Batol(parm->parms[3]), &sect);
    if (sect < 0)
    {
        OSD_Printf("arena_setpos: (%d, %d) is in no sector\n", x, y);
        return OSDCMD_OK;
    }
    int32_t const z = onFloor ? getflorzofslope(sect, x, y) - PHEIGHT : Batol(parm->parms[3]);
    ps->pos.x = ps->opos.x = x;
    ps->pos.y = ps->opos.y = y;
    ps->pos.z = ps->opos.z = z;
    ps->vel.x = ps->vel.y = ps->vel.z = 0;
    ps->q16ang = ps->oq16ang = fix16_from_int(Batol(parm->parms[4]) & 2047);
    if (parm->numparms > 5)
        ps->q16horiz = ps->oq16horiz = fix16_from_int(Batol(parm->parms[5]));
    ps->cursectnum = sect;
    vec3_t const spos = { x, y, z + PHEIGHT };
    setsprite(ps->i, &spos);
    actor[ps->i].bpos = spos;
    OSD_Printf("arena_setpos: player %d at (%d, %d, %d) sector %d%s\n", p + 1, x, y, z, sect,
               Arena_SectorAllowed(sect) ? "" : " (outside the arena)");
    return OSDCMD_OK;
}

// arena_step <player 1-8> <distance>: moves a player that far ahead (back if negative), standing on the floor.
static int osdcmd_arena_step(osdcmdptr_t parm)
{
    if (parm->numparms != 2)
        return OSDCMD_SHOWHELP;
    int32_t const p = Arena_PlayerArg(parm->parms[0]);
    if (p < 0)
        return OSDCMD_SHOWHELP;
    DukePlayer_t const *const ps = g_player[p].ps;
    int32_t const dist = Batol(parm->parms[1]), ang = fix16_to_int(ps->q16ang) & 2047;
    char x[16], y[16], a[16];
    Bsprintf(x, "%d", ps->pos.x + mulscale14(dist, sintable[(ang + 512) & 2047]));
    Bsprintf(y, "%d", ps->pos.y + mulscale14(dist, sintable[ang]));
    Bsprintf(a, "%d", ang);
    char const *parms[5] = { parm->parms[0], x, y, "f", a };
    osdfuncparm_t moved = *parm;
    moved.numparms = 5;
    moved.parms = parms;
    return osdcmd_arena_setpos(&moved);
}

// arena_input <player 1-8> <tics> <fvel> [svel] [avel] [bits]: replaces that player's input for
// a number of tics, after the steps already queued (fvel forward, svel to the left, as the keys
// give them: 40 walking, 80 running, 90 at most; avel: turn per tic; bits: 1 jump, 2 crouch,
// 4 fire, 0x2000000 jetpack, 0x20000000 open). 0 tics clears the queue.
static int osdcmd_arena_input(osdcmdptr_t parm)
{
    if (parm->numparms < 3)
        return OSDCMD_SHOWHELP;
    int32_t const p = Arena_PlayerArg(parm->parms[0]);
    if (p < 0)
        return OSDCMD_SHOWHELP;
    if (Batol(parm->parms[1]) <= 0)
    {
        s_testInputCount[p] = 0;
        return OSDCMD_OK;
    }
    if (s_testInputCount[p] >= ARENA_INPUT_STEPS)
        return OSDCMD_OK;
    ArenaTestInput &t = s_testInput[p][s_testInputCount[p]++];
    t.tics = Batol(parm->parms[1]);
    t.fvel = Batol(parm->parms[2]);
    t.svel = parm->numparms > 3 ? Batol(parm->parms[3]) : 0;
    t.avel = parm->numparms > 4 ? Batol(parm->parms[4]) : 0;
    t.bits = parm->numparms > 5 ? (uint32_t)Bstrtoul(parm->parms[5], nullptr, 0) : 0;
    return OSDCMD_OK;
}

// arena_jetpack <player 1-8>: gives a full jetpack.
static int osdcmd_arena_jetpack(osdcmdptr_t parm)
{
    if (parm->numparms != 1)
        return OSDCMD_SHOWHELP;
    int32_t const p = Arena_PlayerArg(parm->parms[0]);
    if (p < 0)
        return OSDCMD_SHOWHELP;
    g_player[p].ps->inv_amount[GET_JETPACK] = 1600;
    g_player[p].ps->inven_icon = ICON_JETPACK;
    return OSDCMD_OK;
}

// arena_where: every player's position and sector.
static int osdcmd_arena_where(osdcmdptr_t parm)
{
    UNREFERENCED_CONST_PARAMETER(parm);
    for (int32_t TRAVERSE_CONNECT(p))
    {
        DukePlayer_t const *const ps = g_player[p].ps;
        if (ps == nullptr || ps->i < 0)
            continue;
        int32_t const sect = sprite[ps->i].sectnum;
        OSD_Printf("arena_where: player %d at (%d, %d, %d) ang %d sector %d%s health %d\n", p + 1, ps->pos.x, ps->pos.y, ps->pos.z,
                   fix16_to_int(ps->q16ang) & 2047, sect, Arena_SectorAllowed(sect) ? "" : " OUTSIDE", (int32_t)sprite[ps->i].extra);
    }
    return OSDCMD_OK;
}

void Arena_RegisterOsdCommands(void)
{
    OSD_RegisterFunction("arena_setpos", "arena_setpos <player> <x> <y> <z|f> <ang> [horiz]: moves a player (test aid)", osdcmd_arena_setpos);
    OSD_RegisterFunction("arena_step", "arena_step <player> <distance>: moves a player ahead (back if negative) (test aid)", osdcmd_arena_step);
    OSD_RegisterFunction("arena_input", "arena_input <player> <tics> <fvel> [svel] [avel] [bits]: drives a player (test aid)", osdcmd_arena_input);
    OSD_RegisterFunction("arena_jetpack", "arena_jetpack <player>: gives a full jetpack (test aid)", osdcmd_arena_jetpack);
    OSD_RegisterFunction("arena_where", "arena_where: prints every player's position and sector", osdcmd_arena_where);
}
