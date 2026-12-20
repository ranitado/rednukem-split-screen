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
//   - a door the map only paints on a wall can be opened: a new sector in the gap behind it, with
//     the leaves standing open beside it (Hollywood Holocaust's cinema front doors);
//   - player starts and items are moved into the arena;
//   - a few weapons and ammo types the map does not have are added (some in Survival only), and in
//     Survival more pickups (Hollywood Holocaust: every weapon and ammo type; Gun Crazy: about as
//     many as Castle Dukenstein's);
//   - Survival only: more of the map is played (Hollywood Holocaust's restrooms and projection
//     booth, Gun Crazy's gun shop), and two rooms Duke Match plays are shut (the cinema's secret room
//     upstairs, the nuke button's corridor), with edits and sector lists of its own; Duke Match keeps
//     its arena;
//   - Survival only: Gun Crazy's condemned building is down from the start (Duke Match: standing);
//   - Survival only: more security cameras for the viewscreens (Hollywood Holocaust), in played rooms the
//     map's own cameras do not show.
// Every edit checks the board size and the sprite's picnum or the wall's neighbour first; an edit
// that does not match (another ROM region, a changed board) is skipped and counted.
// The sector lists say where players and enemies may be: bots and Survival enemies never path out
// of them, and Survival only spawns ground enemies on the "ground" sectors.

#include "duke3d.h"
#include "osd.h"
#include "arena.h"

enum : uint8_t { AC_NONE, AC_CLOSE, AC_HOLD_OPEN, AC_CLOSE_DM, AC_CLOSE_SV, AC_NONE_DM, AC_NONE_SV, AC_REMOVE_SV };
// AC_CLOSE: the ceiling comes down to the floor (shown closed); AC_HOLD_OPEN: a swinging door, opened
// at the level start and never closed again (Survival holds every swinging door open anyway).
// AC_CLOSE_DM / AC_CLOSE_SV: AC_CLOSE in Duke Match only / in Survival only (the other mode skips the entry).
// AC_NONE_DM / AC_NONE_SV: the lotag change alone, in Duke Match only / in Survival only.
// AC_REMOVE_SV (Survival only): a slab (a sector with its ceiling down on its floor) inside another sector is taken
// away: it gets the floor and ceiling of the sector around it (Arena_RemoveSlab).
struct ArenaSector { int16_t sect, expectLotag, lotag; uint8_t close; };
enum : uint8_t { AW_BLOCK, AW_PICNUM, AW_LOTAG, AW_BLOCK_SV, AW_BLOCK_DM };
struct ArenaWall { int16_t wall, expectNext; uint8_t op; int16_t expectValue, value; };  // AW_BLOCK: wall and nextwall; AW_BLOCK_SV / AW_BLOCK_DM: the same in Survival only / in Duke Match only
enum : uint8_t { AS_DELETE, AS_HITAG, AS_LOTAG, AS_PAL0, AS_MOVE, AS_START, AS_ITEM, AS_ITEM_ALL, AS_LOTAG_SV, AS_SOLID_SV, AS_MOVE_SV, AS_PAL0_SV, AS_CAMERA_SV, AS_DELETE_SV };
// sect: the sector the sprite must be in (AS_DELETE/HITAG/LOTAG/PAL0/SOLID_SV, after any move) or goes to (AS_MOVE/START/ITEM/CAMERA_SV).
// AS_START: value is the new lotag; sprite -1 inserts a new APLAYER. AS_HITAG/AS_LOTAG: value is the new tag.
// AS_LOTAG_SV, AS_MOVE_SV, AS_PAL0_SV, AS_DELETE_SV: AS_LOTAG, AS_MOVE, AS_PAL0, AS_DELETE in Survival only.
// AS_SOLID_SV (Survival only): a breakable panel that no longer breaks (Arena_SpriteSolid).
// AS_ITEM (sprite -1, Survival only): a new pickup of tile expectPic there; it falls to the floor.
// AS_ITEM_ALL: the same in Duke Match too.
// AS_CAMERA_SV (sprite: one of the map's cameras; Survival only): a new camera like it (on the same screens'
// channel, its lotag, with the same tilt, its shade) at x/y/z in sect, facing ang and sweeping value (its hitag;
// 0: still), shown with one player too.
struct ArenaSprite { int16_t sprite, expectPic; uint8_t op; int16_t sect; int32_t x, y, z; int16_t ang; int32_t value; };

// Hollywood Holocaust (board 0): 391 sectors, 2469 walls, 711 sprites in the ROM; with the front
// door's sector added, 392 sectors and 2473 walls.
// Playable: the street, the alley, the secret rooms above them, and in the cinema the entrance
// lobby (through the front doors; the box office behind the crack), the drinks lobby behind it
// (its door to the entrance lobby stands open; its counter can be climbed and crossed, and behind
// it only the door into the security camera's room is locked), and the
// hall with the screen and the seats (through the back door from the alley, the hallway and the
// stairs behind it, or from the drinks lobby down the corridor to the hall's back corners).
// Every other door of the drinks lobby is locked, its lifts do not move, the corridor to the
// restrooms is walled up in Duke Match (Survival plays the restrooms and, through the east doors,
// the projection booth too, see below), and the secrets that open with a switch or by pressing on
// a wall are dead: nobody gets into one to hide.
static ArenaSector const Arena0Sectors[] = {
    { 115, 23, 23, AC_HOLD_OPEN },  // door between the entrance lobby and the drinks lobby: open the whole game
    { 116, 23, 23, AC_HOLD_OPEN },  // its other leaf
    { 278, 20, 0, AC_NONE },  // west complex door stays shut
    { 113, 0, 0, AC_CLOSE },  // vent above the alley: shown closed (ceiling down to the floor)
    { 309, 0, 0, AC_CLOSE_DM },  // drinks lobby: the corridor to the restrooms, walled up in Duke Match
    { 319, 0, 0, AC_CLOSE_SV },  // restrooms: the vent behind the grate at the stall row's south end (into the ducts 316/317/134), shown closed
    { 312, 0, 0, AC_CLOSE_SV },  // restrooms: the gap from the top of the stall row's north end 311 into the secret nook 313, shown closed
    { 46, 23, 0, AC_NONE_DM },  // drinks lobby: the doors to the east stairs and the projection booth, locked in Duke Match (open in Survival)
    { 47, 23, 0, AC_NONE_DM },  // their other leaf
    { 70, 20, 0, AC_NONE_SV },  // projection floor: the door from the room east of the booth into the secret rooms 166/167 (and the ducts), locked
    { 372, 20, 0, AC_NONE_SV },  // behind the east doors: the secret door into the closet 371, locked
    { 187, 0, 0, AC_CLOSE_SV },  // the cinema's secret room upstairs (193): its window over the palm trees, shown closed
    { 194, 0, 0, AC_CLOSE_SV },  // its other window
    { 114, 0, 0, AC_CLOSE_SV },  // the porch high on the alley's east side, the way into the nuke button's corridor: shown closed
    { 275, 23, 0, AC_NONE },  // drinks lobby: the door behind the counter into the security camera's room 276, locked
    { 236, 17, 0, AC_NONE },  // drinks lobby: the lift in the north-west corner (up to a secret hatch) does not move
    { 48, 17, 0, AC_NONE },  // drinks lobby: the lift in the south-west alcove (up to the projection floor) does not move
    { 222, 20, 0, AC_NONE },  // drinks lobby: secret door high in the west wall (into 223), locked
    { 258, 20, 0, AC_NONE },  // west building: secret door into the closet 257, locked
};
static ArenaWall const Arena0Walls[] = {
    { 585, 113, AW_BLOCK, 0, 0 },  // vent mouth above the alley (and wall 509)
    { 813, 160, AW_BLOCK, 0, 0 },  // ticket window (players do not fit) (and wall 795)
    { 1321, 8, AW_BLOCK_DM, 0, 0 },  // projection booth window high in the cinema hall's back wall, blocked in Duke Match (and wall 42)
    { 1316, 57, AW_BLOCK, 0, 0 },  // hidden way through the cinema hall's west wall (and wall 250)
    { 1317, 58, AW_BLOCK, 0, 0 },  // its other half (and wall 262)
    { 1188, 247, AW_BLOCK_DM, 0, 0 },  // drinks lobby: the doorway to the doors 46/47, locked in Duke Match (and wall 1410)
    { 1271, 184, AW_BLOCK, 0, 0 },  // drinks lobby: the secret hatch above the lift 236 (and wall 946)
    { 1267, 184, AW_BLOCK, 0, 0 },  // the same hatch from 235 (and wall 947)
    { 1247, 222, AW_BLOCK, 0, 0 },  // drinks lobby: the secret door 222 (and wall 1168)
    { 1248, 222, AW_BLOCK, 0, 0 },  // the same (and wall 1167)
    { 397, 48, AW_BLOCK, 0, 0 },  // drinks lobby: the foot of the lift 48 (and wall 198)
    { 1191, 102, AW_BLOCK, 0, 0 },  // drinks lobby: a wall only a matching C-9 blows open (there is none) (and wall 440)
    { 1197, 103, AW_BLOCK, 0, 0 },  // the same (and wall 443)
    { 333, 102, AW_BLOCK, 0, 0 },  // the same from the corridor (and wall 439)
    { 334, 103, AW_BLOCK, 0, 0 },  // the same (and wall 446)
    { 1853, 319, AW_BLOCK_SV, 0, 0 },  // restrooms: the vent's mouth behind the grate (and wall 1860)
    { 1823, 312, AW_BLOCK_SV, 0, 0 },  // restrooms: the gap into the secret nook (and wall 1828)
    { 959, 357, AW_BLOCK_SV, 0, 0 },  // the secret room's window 187 (and wall 2136)
    { 1007, 357, AW_BLOCK_SV, 0, 0 },  // its window 194 (and wall 2138)
    { 512, 122, AW_BLOCK_SV, 0, 0 },  // the porch 114 above the alley (and wall 587)
    { 1559, 159, AW_BLOCK_SV, 0, 0 },  // the doorway 274 at the west end of the bridge over the alley, into the rooms above it (and wall 786)
};
static ArenaSprite const Arena0Sprites[] = {
    { 318, 1, AS_HITAG, 58, 0, 0, 0, 0, 30190 },  // SE13 in the cinema hall's west wall: the C-9s behind it no longer open it (sector 58, lotag 13, hitag 190)
    { 319, 1, AS_HITAG, 57, 0, 0, 0, 0, 30190 },  // the same (sector 57, lotag 13, hitag 190)
    { 290, 546, AS_HITAG, 353, 0, 0, 0, 0, 0 },  // crack in the cinema screen can no longer be blown open (sector 353, lotag 0, hitag 223)
    { 288, 1, AS_HITAG, 117, 0, 0, 0, 0, 30223 },  // its SE13 (backup) (sector 117, lotag 13, hitag 223)
    { 289, 1, AS_HITAG, 118, 0, 0, 0, 0, 30223 },  // its SE13 (backup) (sector 118, lotag 13, hitag 223)
    { 371, 133, AS_LOTAG_SV, 9, 0, 0, 0, 0, 0 },  // projection booth: its switch does nothing (it opened the curtain and the steps to the platform 75) (sector 9, lotag 135)
    { 456, 2, AS_LOTAG_SV, 124, 0, 0, 0, 0, 0 },  // projection floor: activator of the secret wall 124 (into 123) that the touchplate on the platform 75 opened (sector 124, lotag 235)
    { 185, 2, AS_LOTAG, 184, 0, 0, 0, 0, 0 },  // drinks lobby: activator of the secret hatch above the lift (switch behind the counter) (sector 184, lotag 307)
    { 439, 2, AS_LOTAG, 108, 0, 0, 0, 0, 0 },  // drinks lobby: activator of the secret panel at the counter's west end (switch in the hatch's room) (sector 108, lotag 217)
    { 520, 1, AS_HITAG, 170, 0, 0, 0, 0, 30297 },  // SE13 opening 172 into 175 (sector 170, lotag 13, hitag 297, pal 0)
    { 521, 1, AS_HITAG, 169, 0, 0, 0, 0, 30297 },  // SE13 opening 172 into 175 (sector 169, lotag 13, hitag 297, pal 0)
    { 76, 342, AS_SOLID_SV, 159, 0, 0, 0, 0, 0 },  // the paper panel closing the doorway 274 at the bridge's west end, bridge side: no longer tears
    { 77, 342, AS_SOLID_SV, 129, 0, 0, 0, 0, 0 },  // the same doorway's panel on the rooms' side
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
    { 183, 54, AS_MOVE, 96, -17196, -18528, 8192, 0, 0 },  // from (-18348,-24384,-38912) sector 186 (secret, now shut), lotag 0 pal 0
    { 200, 55, AS_MOVE, 236, -17356, -24704, 8192, 0, 0 },  // from (-32972,-16064,-46080) sector 257 (secret, now shut), lotag 0 pal 0
    // Extra weapons, in both modes, spread over the street, the alley, the cinema hall and the lobbies; no type
    // only in a corner or only on a perch.
    { -1, 29, AS_ITEM_ALL, 354, -14156, -9290, -8192, 0, 0 },  // missile launcher, in the middle of the stage in front of the cinema screen
    { -1, 42, AS_ITEM_ALL, 352, -29388, -9088, 7168, 0, 0 },  // missiles, behind the first pillar of the west arcade
    { -1, 25, AS_ITEM_ALL, 111, -14156, -23872, 8192, 0, 0 },  // shrinker, in the middle of the drinks lobby, under the skylight
    { -1, 45, AS_ITEM_ALL, 162, -21100, -22050, 8192, 0, 0 },  // expander ammo, at the back of the covered corner by the box office crack
    { -1, 27, AS_ITEM_ALL, 282, -34976, -26144, 1024, 0, 0 },  // laser tripbombs, on the taxi's roof in the north-west corner of the street
    { -1, 27, AS_ITEM_ALL, 4, -19900, -10300, 8192, 0, 0 },  // laser tripbombs, in the hallway behind the alley's back door, at the foot of the stairs
    { -1, 28, AS_ITEM_ALL, 239, -14156, -13180, 0, 0, 0 },  // shotgun, in the cinema hall between the second and third seat rows
    { -1, 23, AS_ITEM_ALL, 201, -19400, -21700, 8192, 0, 0 },  // grenade launcher, in the middle of the entrance lobby
    { -1, 22, AS_ITEM_ALL, 238, -12800, -25920, 2048, 0, 0 },  // SMG, on top of the drinks counter, at its east end
    { -1, 47, AS_ITEM_ALL, 10, -14156, -17150, -6144, 0, 0 },  // pipebombs, in the corridor behind the hall, between its two curtained exits
    // Survival only, in the restrooms.
    { -1, 24, AS_ITEM, 364, -4600, -27650, 8192, 0, 0 },  // plasma cannon, where the room with the sinks turns into the aisle in front of the stalls
    { -1, 37, AS_ITEM, 364, -4400, -25200, 8192, 0, 0 },  // plasma ammo, in the aisle in front of the first stall
    // Survival only, more pickups all over, with every weapon and every
    // ammo type, DN64's second ammo types too (Dum Dums 34, explosive shells 50, heat-seekers 43, expander 45).
    // The street:
    { -1, 50, AS_ITEM, 163, -28500, -6000, 8192, 0, 0 },  // explosive shells, at the south end of the street, west side
    { -1, 34, AS_ITEM, 163, -28500, -13000, 8192, 0, 0 },  // Dum Dums, on the street's west side, halfway along
    { -1, 43, AS_ITEM, 164, -28500, -19600, 8192, 0, 0 },  // heat-seekers, at the street's bend, below the west building's window
    { -1, 37, AS_ITEM, 165, -26900, -14500, 9216, 0, 0 },  // plasma ammo, on the street's east side, halfway along
    { -1, 29, AS_ITEM, 355, -31500, -24500, 9216, 0, 0 },  // missile launcher, in the middle of the street's wide north-west part
    { -1, 46, AS_ITEM, 241, -28000, -26300, 8192, 0, 0 },  // shrinker ammo, in the street's north arm
    { -1, 41, AS_ITEM, 352, -29400, -5400, 7168, 0, 0 },  // SMG ammo, in the west arcade, at its south end
    // The west building's rooms behind the window:
    { -1, 46, AS_ITEM, 146, -30800, -16000, -46080, 0, 0 },  // shrinker ammo, in the room south of the window
    { -1, 43, AS_ITEM, 150, -34400, -19400, -46080, 0, 0 },  // heat-seekers, in the room north of the window
    // The alley, the hallway behind its back door and the bridge above it (jetpack):
    { -1, 53, AS_ITEM, 250, -19800, -9150, 8192, 0, 0 },  // portable medkit, just inside the alley's back door
    { -1, 100, AS_ITEM, 122, -19020, -6464, -38912, 0, 0 },  // atomic health, in the middle of the bridge over the alley
    // The cinema: the entrance lobby, the drinks lobby, the corridor behind the hall, the hall, the restrooms:
    { -1, 1348, AS_ITEM, 237, -12500, -24800, 8192, 0, 0 },  // holoduke, in the drinks lobby, east of the counter
    { -1, 42, AS_ITEM, 226, -11300, -22800, 8192, 0, 0 },  // missiles, at the drinks lobby's east end, by the doors to the booth
    { -1, 45, AS_ITEM, 1, -14156, -18050, -6144, 0, 0 },  // expander ammo, in the corridor behind the hall, at the foot of the ramp
    { -1, 44, AS_ITEM, 239, -16600, -14500, 0, 0, 0 },  // grenades, in the hall's west aisle
    { -1, 49, AS_ITEM, 354, -16400, -9300, -8192, 0, 0 },  // shotgun shells, on the stage, at its west end
    { -1, 37, AS_ITEM, 310, -9000, -26500, 8192, 0, 0 },  // plasma ammo, in the corridor to the restrooms
    // The projection booth, its stairs and the hallway behind the drinks lobby's east doors:
    { -1, 50, AS_ITEM, 251, -9300, -22600, 8192, 0, 0 },  // explosive shells, in the hallway just behind the doors
    { -1, 52, AS_ITEM, 370, -9300, -20300, 8192, 0, 0 },  // medkit, in the hallway, on the way to the stairs
    { -1, 22, AS_ITEM, 107, -9300, -18900, 8192, 0, 0 },  // SMG, at the foot of the spiral stairs
    { -1, 25, AS_ITEM, 112, -12300, -19000, -43008, 0, 0 },  // shrinker, in the room at the top of the stairs
    { -1, 24, AS_ITEM, 137, -13300, -19900, -43008, 0, 0 },  // plasma cannon, in the projectors' room, behind the projector
    { -1, 34, AS_ITEM, 16, -13300, -17700, -43008, 0, 0 },  // Dum Dums, in the booth, at its east end
    // Survival only: some of the map's own pickups taken out. With the extra ones above, there is a fifth less to
    // pick up than before, spread over the areas and the kinds; every plasma cannon, plasma ammo and Atomic Health stays.
    { 583, 52, AS_DELETE_SV, 139, 0, 0, 0, 0, 0 },  // medkit, along the west building's front (another one stays there)
    { 287, 23, AS_DELETE_SV, 281, 0, 0, 0, 0, 0 },  // grenade launcher, on the crates in the street's north-west corner (moved there above)
    { 669, 49, AS_DELETE_SV, 352, 0, 0, 0, 0, 0 },  // shotgun shells, in the west arcade (moved there above)
    { 197, 22, AS_DELETE_SV, 155, 0, 0, 0, 0, 0 },  // SMG, in the west building's rooms behind the window
    { 117, 40, AS_DELETE_SV, 162, 0, 0, 0, 0, 0 },  // pistol ammo, in the covered corner by the box office crack
    { 188, 51, AS_DELETE_SV, 59, 0, 0, 0, 0, 0 },  // small health, one of the two in the nook behind the drinks counter
    { 116, 40, AS_DELETE_SV, 239, 0, 0, 0, 0, 0 },  // pistol ammo, one of the two side by side in the cinema hall
    { 137, 55, AS_DELETE_SV, 15, 0, 0, 0, 0, 0 },  // steroids, in the projection booth
    // Survival: more security cameras on the screens' channel (317), in played rooms the map's cameras do not show:
    { 596, 621, AS_PAL0_SV, 112, 0, 0, 0, 0, 0 },  // the camera in the room at the top of the booth's stairs, over the projectors' room: kept with 1 human (sector 112, lotag 317, hitag 256, pal 1)
    { 42, 621, AS_CAMERA_SV, 154, -30100, -14250, -67000, 1460, 0 },  // west building, upstairs: high in the south room's east corner, down the rooms to the north
    { 42, 621, AS_CAMERA_SV, 355, -25500, -3650, -48000, 1536, 0 },  // the street: high on the wall at its south end, up the street to the north
    { 594, 621, AS_CAMERA_SV, 239, -11300, -9750, -60000, 1280, 200 },  // cinema hall: high in the corner of the east wall and the stage's arch, over the seats to the back wall
    { 42, 621, AS_CAMERA_SV, 201, -20338, -18926, -5528, 1739, 200 },  // entrance lobby: under the ceiling in its south-west corner, where the ceiling is low, over the lobby to the door to the drinks lobby
};
// Cinema: entrance lobby 201 with the vestibule 246, the box office 203/202/158 and its crack
// 131/132, and the front door's sector (added, not listed); the leaves 115/116 of the open door to
// the drinks lobby (a player clipping a leaf's edge is inside it); the drinks lobby 245/234/235/237/111
// with the lift nooks 236 and 96/91, the counter 238/61, the floor behind it 233 with the back
// shelf 110 and its nook 59, and the east end 226/227/65/64; the
// corridor from there to the hall's back corners: 76, the ramp 77, 1/13, 10/11/12 and 83/84; the
// back door 71/72 in 250, the hallway 4/100/101/253-255, the stairs 5-7/97-99 with the hidden hole
// 196, the hall's doors 81/82, the hall 239 with its seat rows 17/18/85-88, the alcoves 230/231 at
// its back, and the stage 354. The stage's curtain stays closed: its pieces 348/349 (stretch bridges)
// leave a gap 2048 high under it, too low for anything that moves, and only the projection booth's
// switch (out of the arena) opens it; behind it, the floor in front of the screen and the screen's
// crack stay out of reach.
static int16_t const Arena0List[] = { 0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 17, 18, 59, 61, 64, 65, 71, 72, 76, 77, 81, 82, 83, 84, 85, 86, 87, 88, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 110, 111, 114, 115, 116, 122, 125, 126, 127, 128, 129, 131, 132, 139, 140, 141, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 161, 162, 163, 164, 165, 171, 172, 173, 187, 188, 189, 190, 191, 192, 193, 194, 196, 197, 198, 199, 200, 201, 202, 203, 226, 227, 228, 230, 231, 233, 234, 235, 236, 237, 238, 239, 240, 241, 245, 246, 249, 250, 253, 254, 255, 266, 267, 268, 269, 273, 274, 279, 280, 281, 282, 283, 352, 354, 355, 356, 357 };
static int16_t const Arena0Ground[] = { 0, 1, 4, 5, 6, 7, 10, 11, 12, 13, 64, 65, 76, 77, 83, 84, 91, 96, 97, 98, 99, 100, 101, 111, 122, 139, 158, 162, 163, 164, 165, 198, 201, 203, 226, 227, 230, 231, 234, 235, 237, 239, 240, 241, 245, 246, 250, 253, 254, 255, 352, 354, 355, 356 };
// Survival only, the restrooms, from the drinks lobby's east end: the corridor 309/310, the room 364 with
// the sinks' counter 315 and the ceiling light's square 314, the two stalls 243/244 and their doors
// 68/69 (swinging doors: held open, as every one in Survival), and the top of the stall row (its
// partitions 66/67 and its ends 311/318), a jump up from the floor or a toilet, in sight of the room.
// Behind the stall row the vent 319 with the grate (into the ducts) and the gap 312 into the secret
// nook 313 are shut. The mirror is a solid wall; the room behind it (366 and on) is not played.
// Ground enemies come in only on the corridor's and the room's floor: the open stall doors stick out
// into the aisle almost up to the light's square, and from the stalls, the bays in front of them and
// that square the enemies seldom find the way round them.
// Survival also plays the projection booth, through the drinks lobby's east doors 46/47 (swinging doors: held
// open): the hallway behind them 247/248/251/78/106/252/370/107, the spiral stairs 19-45, and upstairs the
// room 112, the projectors' room 137 with the red card's alcove 133 and the raised platform 75 with its
// steps 135/136 (jetpack, or a jump), and the booth 14/15/16 with the strip 9 at its window. The booth's
// switch is dead, so the curtain stays closed and the steps to the platform stay low. The window 8 over
// the hall is open as in the campaign: once its glass is shot out, a jump from the strip 9 drops into
// the hall (a long fall). It is too low for the enemies' ways (they keep to the stairs). The doors
// to the secret rooms (166/167 and the ducts beyond, the closet 371) are locked, and the platform's
// touchplate no longer opens the wall 124 into the secret room 123.
// Survival does not play the cinema's secret room upstairs (193 with its windows 187/194 over the palm
// trees and its corners 188-192): the windows are shut. Nor the nuke button's corridor (the porch 114
// over the alley, 92, 93, 95 and the button's niche 94): the porch is shut. Nor the rooms above the
// alley (126-129, 171-173, the nook 197) and the doorway 274 into them at the bridge's west end: its
// paper panels (sprites 76/77) no longer tear and the doorway is blocked, so the bridge is a perch
// (jetpack) shut at both ends.
static int16_t const Arena0SurvivalList[] = { 8, 9, 14, 15, 16, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43,
                                              44, 45, 46, 47, 66, 67, 68, 69, 75, 78, 106, 107, 112, 133, 135, 136, 137, 243, 244, 247, 248, 251, 252,
                                              309, 310, 311, 314, 315, 318, 364, 370 };
static int16_t const Arena0SurvivalGround[] = { 14, 15, 16, 78, 106, 107, 112, 137, 248, 251, 252, 309, 310, 364, 370 };
static int16_t const Arena0SurvivalOut[] = { 92, 93, 94, 95, 114, 126, 127, 128, 129, 171, 172, 173, 187, 188, 189, 190, 191, 192, 193, 194, 197, 274 };

// The cinema's front doors: the street (162) and the entrance lobby (201) each have a solid wall
// painted with them, 128 apart. An open doorway sector goes in between.
struct ArenaDoor { int16_t wallA, sectA, wallB, sectB; int32_t ax1, ay1, ax2, ay2; int16_t jambPic, edgePic; };
static ArenaDoor const Arena0Doors[] = {
    { 804, 162, 1041, 201, -20812, -22336, -20812, -20288, 827, 797 },  // four leaves, swung out into the covered corner of the street; edges as the back door's
};

// Gun Crazy (board 1): 432 sectors, 2782 walls, 928 sprites in the ROM
// Playable: the street and all that is reached without opening a door, the ledges and rooftops a
// jump reaches, and the Duke Burger's ground floor. The Duke Burger's stairs up are shut, and so is
// the gun shop's doorway in Duke Match; the jetpacks are gone, and the condemned building on the
// east lot can't be brought down (its master switch is gone, the power switch is dead).
// Survival only: the gun shop's main room is played (see Arena1SurvivalList), and the condemned
// building (129/170/205) is down from the start: its three SE13s, which stand it up at the level
// start, are deleted, so its sectors keep the map's rubble floors under the sky, and its CONDEMNED sign
// is gone. The lot's two walls to the rubble block (170 is a 2 m jump up from the lot and leads on to
// the yard 181 and its pit).
// Survival has more pickups too, about as many as Castle Dukenstein.
static ArenaSector const Arena1Sectors[] = {
    { 47, 0, 0, AC_CLOSE_DM },  // gun shop doorway: shown closed in Duke Match (ceiling down to the floor); open in Survival
    { 430, 0, 0, 1 },  // foot of the Duke Burger stairs: shown closed (ceiling down to the floor)
    // Survival only, the gun shop (see Arena1SurvivalList):
    { 57, 30, 0, AC_REMOVE_SV },  // the revolving door in the vestibule: taken away
    { 33, 0, 0, AC_CLOSE_SV },  // the wide passage at the north end of the sales floor, to the restrooms: shown closed
    { 44, 20, 0, AC_NONE_SV },  // behind the counter: the PRIVATE PROPERTY door to the corridor to the elevator, locked
    { 123, 23, 0, AC_CLOSE_SV },  // the east wall's shelf that swings open into the secret room 122: locked, the crawl space above it shown closed
    { 124, 0, 0, AC_CLOSE_SV },  // the crawl space on top of the east wall's shelves (a jump up): shown closed
    { 125, 0, 0, AC_CLOSE_SV },  // the same
    { 183, 0, 0, AC_CLOSE_SV },  // the same
    { 386, 0, 0, AC_CLOSE_SV },  // behind the counter: the crawl space on top of the south wall's shelves, shown closed
    { 387, 0, 0, AC_CLOSE_SV },  // the same, west part
    { 120, 20, 0, AC_NONE_SV },  // the secret door at its west end (into 119), locked
    { 389, 20, 0, AC_NONE_SV },  // the secret door at the back of the shelves' alcove 390 (into 388), locked
};
static ArenaWall const Arena1Walls[] = {
    { 245, 116, AW_BLOCK_DM, 0, 0 },  // gun shop doorway, in Duke Match (and wall 635)
    { 1072, 33, AW_BLOCK_SV, 0, 0 },  // gun shop: the passage 33 to the restrooms (and wall 183)
    { 1074, 184, AW_BLOCK_SV, 0, 0 },  // gun shop: the crawl space's north end 184, a security camera's nook (and wall 1066)
    { 44, 431, AW_BLOCK_SV, 0, 0 },  // gun shop: the shelf island 7, 1.8 m high: a player could jump onto it, out of every enemy's reach (and wall 2781)
    { 45, 431, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2780)
    { 46, 431, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2779)
    { 47, 431, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2778)
    { 2380, 374, AW_BLOCK_SV, 0, 0 },  // gun shop: the gun display cases 371-383 in the sales floor 373: enemies don't get up their sloped glass tops (they stopped at the edge, on a way straight over them) (and wall 2404)
    { 2381, 374, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2403)
    { 2382, 379, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2423)
    { 2383, 381, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2431)
    { 2384, 380, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2427)
    { 2385, 378, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2419)
    { 2386, 377, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2415)
    { 2387, 377, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2418)
    { 2388, 371, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2373)
    { 2389, 371, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2372)
    { 2390, 372, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2376)
    { 2391, 382, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2435)
    { 2392, 383, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2439)
    { 2393, 376, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2411)
    { 2394, 375, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2407)
    { 2395, 375, AW_BLOCK_SV, 0, 0 },  // the same (and wall 2410)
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
    { 1547, 170, AW_BLOCK_SV, 0, 0 },  // Survival: the collapsed building's rubble 170, a jump up from the east lot (and wall 960)
    { 1548, 129, AW_BLOCK_SV, 0, 0 },  // Survival: its rubble 129 (and wall 703)
};
static ArenaSprite const Arena1Sprites[] = {
    { 238, 8, AS_DELETE, 260, 0, 0, 0, 0, 0 },  // master switch that collapses the building (sector 260, lotag 317, hitag 0, pal 0)
    { 374, 1, AS_DELETE_SV, 129, 0, 0, 0, 0, 0 },  // Survival: the building is down from the start: the SE13 that stands it up (sector 129, lotag 13, hitag 296)
    { 375, 1, AS_DELETE_SV, 170, 0, 0, 0, 0, 0 },  // the same (sector 170)
    { 662, 1, AS_DELETE_SV, 205, 0, 0, 0, 0, 0 },  // the same (sector 205)
    { 364, 949, AS_DELETE_SV, 260, 0, 0, 0, 0, 0 },  // its THIS BUILDING CONDEMNED sign, gone with it as when it comes down (hitag 296)
    { 545, 2, AS_DELETE, 57, 0, 0, 0, 0, 0 },  // revolving door can never turn (sector 57, lotag 247, hitag 0, pal 0)
    { 547, 1, AS_DELETE_SV, 57, 0, 0, 0, 0, 0 },  // Survival: the revolving door's rotating SE0 (it is taken away)
    { 546, 1, AS_DELETE_SV, 57, 0, 0, 0, 0, 0 },  // its pivot SE1
    { 544, 1, AS_DELETE_SV, 57, 0, 0, 0, 0, 0 },  // its auto-close SE10
    { 212, 5, AS_DELETE_SV, 57, 0, 0, 0, 0, 0 },  // its sound
    { 235, 162, AS_LOTAG_SV, 385, 0, 0, 0, 0, 0 },  // Survival: dip switch of the PRIVATE PROPERTY door's lock (ACTIVATORLOCKED 539, lotag 243)
    { 236, 162, AS_LOTAG_SV, 32, 0, 0, 0, 0, 0 },  // the same
    { 237, 162, AS_LOTAG_SV, 32, 0, 0, 0, 0, 0 },  // the same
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
    { 70, 4495, AS_MOVE_SV, 298, -4352, 26240, 8192, 0, 0 },  // from (-4352,26368,8192): a 1.2 m high prop just outside the kitchen's way out (329), with the doorway's corner, boxed in all that came out as wide as a trooper and lower than its top (walkers, Assault Commanders); 0.4 m further from it in Survival
    { -1, 24, AS_ITEM_ALL, 231, -6400, 10368, -1024, 0, 0 },  // plasma cannon, up on a ledge in the alley by the gun shop
    { -1, 37, AS_ITEM_ALL, 404, -6400, 12160, -1024, 0, 0 },  // plasma ammo, on the next ledge
    { -1, 29, AS_ITEM_ALL, 290, -4672, 23488, 3072, 0, 0 },  // missile launcher, on the ledge of Duke Burger's side room
    { -1, 42, AS_ITEM_ALL, 291, -5500, 23500, 8192, 0, 0 },  // missiles, in that room
    { -1, 25, AS_ITEM_ALL, 312, -7136, 30624, 3072, 0, 0 },  // shrinker, up behind Duke Burger's counter
    { -1, 45, AS_ITEM_ALL, 310, -6432, 30560, 2048, 0, 0 },  // expander ammo, beside it
    // Survival only: the ammo types and the weapon the arena has none of, over the street and the lot.
    { -1, 34, AS_ITEM, 259, -5120, 18432, 9216, 0, 0 },    // Dum Dums, on the street, west part
    { -1, 27, AS_ITEM, 259, 3584, 18944, 9216, 0, 0 },     // laser tripbombs, on the street, east part
    { -1, 50, AS_ITEM, 258, -10240, 9728, 9216, 0, 0 },    // explosive shells, at the north end of the west street
    { -1, 46, AS_ITEM, 401, 4608, 14848, 8192, 0, 0 },     // shrinker ammo, on the north sidewalk
    { -1, 43, AS_ITEM, 260, 10240, 29696, 9216, 0, 0 },    // heat-seekers, in the east lot
    // Survival only: more pickups, about as many as on Castle Dukenstein: every weapon (the expander too) and as
    // much ammo, health and armor, over the gun shop's main room, the street, the lot and the Duke Burger.
    // The gun shop's main room:
    { -1, 28, AS_ITEM, 385, -2048, 10880, 8192, 0, 0 },    // shotgun, on the shop floor, in front of the shelves
    { -1, 49, AS_ITEM, 385, -1280, 11392, 8192, 0, 0 },    // shotgun shells, by the counter's open east end
    { -1, 23, AS_ITEM, 385, -4480, 9984, 8192, 0, 0 },     // grenade launcher, in the shop's north-west corner, past the entrance
    { -1, 29, AS_ITEM, 373, -3328, 9216, 8192, 0, 0 },     // missile launcher, in front of the gun display cases
    { -1, 42, AS_ITEM, 373, -2048, 9216, 8192, 0, 0 },     // missiles, in front of the display cases, east
    { -1, 44, AS_ITEM, 32, -3072, 13056, 8192, 0, 0 },     // grenades, behind the counter
    { -1, 50, AS_ITEM, 32, -1536, 13184, 8192, 0, 0 },     // explosive shells, behind the counter, east
    { -1, 54, AS_ITEM, 32, -4864, 13312, 8192, 0, 0 },     // armor, behind the counter, west
    // The street:
    { -1, 34, AS_ITEM, 258, -10240, 13312, 9216, 0, 0 },   // Dum Dums, on the west street
    { -1, 53, AS_ITEM, 258, -9216, 15360, 9216, 0, 0 },    // portable medkit, on the west street, further south
    { -1, 43, AS_ITEM, 258, -8192, 18432, 9216, 0, 0 },    // heat-seekers, at the west street's south corner
    { -1, 55, AS_ITEM, 403, -6656, 14080, 8192, 0, 0 },    // steroids, at the alley's south end
    { -1, 37, AS_ITEM, 401, -3584, 14848, 8192, 0, 0 },    // plasma ammo, on the north sidewalk
    { -1, 53, AS_ITEM, 306, -2560, 19968, 8192, 0, 0 },    // portable medkit, on the south sidewalk
    { -1, 44, AS_ITEM, 259, 1024, 17920, 9216, 0, 0 },     // grenades, in the middle of the street
    { -1, 53, AS_ITEM, 259, 5632, 17408, 9216, 0, 0 },     // portable medkit, on the street, east part
    // The east street and the lot:
    { -1, 42, AS_ITEM, 261, 4096, 20480, 9216, 0, 0 },     // missiles, at the east street's north end
    { -1, 100, AS_ITEM, 261, 3840, 26624, 9216, 0, 0 },    // Atomic Health, at the east street's south end
    { -1, 43, AS_ITEM, 401, 7680, 23552, 8192, 0, 0 },     // heat-seekers, on the east sidewalk
    { -1, 45, AS_ITEM, 260, 6144, 28160, 9216, 0, 0 },     // expander ammo, in the lot, north-west
    { -1, 46, AS_ITEM, 260, 8960, 28160, 9216, 0, 0 },     // shrinker ammo, in the lot, north
    { -1, 27, AS_ITEM, 260, 8960, 31232, 9216, 0, 0 },     // laser tripbombs, in the middle of the lot
    { -1, 32, AS_ITEM, 260, 5120, 32768, 9216, 0, 0 },     // expander, in the lot, south-west
    // The Duke Burger:
    { -1, 100, AS_ITEM, 298, -8064, 26240, 8192, 0, 0 },   // Atomic Health, in the room by the kitchen, west end
    { -1, 59, AS_ITEM, 322, -6144, 28160, 8192, 0, 0 },    // night vision, in the kitchen, in front of the north counter
};
static int16_t const Arena1List[] = { 97, 130, 149, 154, 155, 171, 172, 173, 174, 175, 176, 177, 178, 179, 182, 192, 193, 194, 195, 231, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 310, 312, 313, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 327, 328, 329, 400, 401, 403, 404 };
static int16_t const Arena1Ground[] = { 149, 154, 155, 178, 179, 258, 259, 260, 261, 262, 264, 265, 266, 267, 268, 270, 279, 280, 281, 282, 283, 286, 287, 291, 293, 294, 295, 296, 297, 298, 302, 303, 306, 315, 317, 318, 321, 322, 323, 324, 327, 329, 401, 403 };
// Survival only, the gun shop's main room, from the street through the doorway 47: the vestibule 116 (its
// revolving door 57 taken away, so enemies walk in and out too), the room 115, the sales floor 385/373/431/185
// with the gun display cases 371-383 and the shelf island 7, the counter 166 with the cash register 6, the
// floor behind the counter 32 (open to the sales floor at the counter's east end) with the nook 45 at the
// locked door 44, and the shelves' alcove 390. The rest of the shop is shut: the passage 33 north to the
// restrooms, the PRIVATE PROPERTY door 44 to the corridor to the elevator (its lock's dip switches are
// dead), the crawl spaces on top of the shelves (124/125/183, 386/387; the camera's nook 184 is blocked)
// and the secret doors (the swinging shelf 123, 120, 389). The shelf island 7 and the gun display cases
// can't be climbed onto (their walls block): the island's top was out of every enemy's reach, and the
// enemies' way ran straight over the cases' sloped glass, which they don't get up. The vestibule is 64 px
// high: full size bosses don't fit, as everywhere indoors on this map.
static int16_t const Arena1SurvivalList[] = { 6, 7, 32, 45, 47, 57, 115, 116, 166, 185, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 385, 390, 431 };
static int16_t const Arena1SurvivalGround[] = { 32, 115, 116, 185, 373, 385, 431 };


struct ArenaPatch
{
    int16_t level, numSectors, numWalls, numSprites;              // guard: the board as it is in the USA ROM
    int16_t startSect; int32_t startX, startY; int16_t startAng;  // board start (spawn point 0)
    ArenaSector const *sectors; int16_t sectorCount;
    ArenaWall const *walls; int16_t wallCount;
    ArenaSprite const *sprites; int16_t spriteCount;
    int16_t const *arena; int16_t arenaCount;
    int16_t const *ground; int16_t groundCount;
    ArenaDoor const *doors; int16_t doorCount;
    int16_t const *svArena; int16_t svArenaCount;    // Survival only: more of the map in the arena,
    int16_t const *svGround; int16_t svGroundCount;  // and the ground among it,
    int16_t const *svOut; int16_t svOutCount;        // and the arena's sectors it does not play
};

#define ARENA_COUNT(a) ((int16_t)ARRAY_SIZE(a))

static ArenaPatch const s_arenaPatches[] = {
    { 0, 391, 2469, 711, 355, -24200, -9264, 1429,
      Arena0Sectors, ARENA_COUNT(Arena0Sectors), Arena0Walls, ARENA_COUNT(Arena0Walls), Arena0Sprites, ARENA_COUNT(Arena0Sprites),
      Arena0List, ARENA_COUNT(Arena0List), Arena0Ground, ARENA_COUNT(Arena0Ground), Arena0Doors, ARENA_COUNT(Arena0Doors),
      Arena0SurvivalList, ARENA_COUNT(Arena0SurvivalList), Arena0SurvivalGround, ARENA_COUNT(Arena0SurvivalGround),
      Arena0SurvivalOut, ARENA_COUNT(Arena0SurvivalOut) },
    { 1, 432, 2782, 928, 259, -2048, 17408, 0,  // facing east, down the street
      Arena1Sectors, ARENA_COUNT(Arena1Sectors), Arena1Walls, ARENA_COUNT(Arena1Walls), Arena1Sprites, ARENA_COUNT(Arena1Sprites),
      Arena1List, ARENA_COUNT(Arena1List), Arena1Ground, ARENA_COUNT(Arena1Ground), nullptr, 0,
      Arena1SurvivalList, ARENA_COUNT(Arena1SurvivalList), Arena1SurvivalGround, ARENA_COUNT(Arena1SurvivalGround), nullptr, 0 },
};

enum { ARENA_ALLOWED = 1, ARENA_GROUND = 2, ARENA_HOLD_OPEN = 4, ARENA_SV_CLOSED = 8 };
static uint8_t s_arenaMask[MAXSECTORS];
static int32_t s_arenaActive;
static int32_t s_svClosedActive;  // Survival closed a room of a map without a patch (s_svClosedRooms)
static int32_t s_arenaDoorsOpened;  // the AC_HOLD_OPEN doors were opened (first game tic)

// The patch counts only in Duke Match and Survival: a campaign save loaded after an arena game, or
// any level after those modes ended, never sees a stale arena (Arena_Reset clears it too).
static int32_t Arena_On(void) { return s_arenaActive && (g_redSplitDukeMatchMode || g_survivalMode); }

int32_t Arena_Active(void) { return Arena_On(); }

// Survival only, on a map without an arena patch: rooms taken out of play. The ceilings of their
// doorways come down to the floor (shown closed, as AC_CLOSE), and their sectors count as outside
// the arena (Arena_SectorAllowed), so no enemy comes in there and nothing in them is used.
struct ArenaSvClosedRoom
{
    int16_t level, numSectors, numWalls;
    int16_t const *doorways; int16_t doorwayCount;
    int16_t const *sectors; int16_t sectorCount;
};

// Castle Dukenstein (board 30): the green-brick wing in the north-east (the corridor 28, the hall 65,
// the rooms of its two teleporter pads 29 and 32, the barred room 30 and the battlements 12-27 and
// 31, 66-69 above), a dead end in Survival with the pads off, closed at its only doorway (10) from
// the hall with the fireplace (208); and the flooded tunnel under the castle (121, 123-126), which
// its two pools (64, 122) no longer take anybody down to (G_MoveTransports, Arena_SurvivalClosed).
static int16_t const Castle_SvClosedDoorways[] = { 10 };
static int16_t const Castle_SvClosedSectors[] = { 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
                                                  65, 66, 67, 68, 69, 121, 123, 124, 125, 126 };

static ArenaSvClosedRoom const s_svClosedRooms[] = {
    { 30, 217, 1644, Castle_SvClosedDoorways, ARENA_COUNT(Castle_SvClosedDoorways), Castle_SvClosedSectors,
      ARENA_COUNT(Castle_SvClosedSectors) },
};

// A sector of a room Survival closed.
static int32_t Arena_SvClosed(int32_t const sectNum)
{
    return s_svClosedActive && g_survivalMode && (unsigned)sectNum < (unsigned)numsectors && (s_arenaMask[sectNum] & ARENA_SV_CLOSED);
}

int32_t Arena_SurvivalClosed(int32_t const sectNum) { return Arena_SvClosed(sectNum); }

int32_t Arena_SectorAllowed(int32_t const sectNum)
{
    if (!Arena_On())
        return !Arena_SvClosed(sectNum);
    return (unsigned)sectNum < (unsigned)numsectors && (s_arenaMask[sectNum] & ARENA_ALLOWED);
}

int32_t Arena_GroundSpawn(int32_t const sectNum)
{
    if (!Arena_On())
        return !Arena_SvClosed(sectNum);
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
    if (e.sprite < 0)  // a new player start or (AS_ITEM, AS_ITEM_ALL) pickup
    {
        if ((unsigned)e.sect >= (unsigned)numsectors)
            return 0;
        int32_t const item = e.op == AS_ITEM || e.op == AS_ITEM_ALL;
        int32_t const i = insertsprite(e.sect, 0);
        if (i < 0)
            return 0;
        spritetype *const s = &sprite[i];
        int16_t const sect = s->sectnum, stat = s->statnum;
        Bmemset(s, 0, sizeof(spritetype));
        s->sectnum = sect;
        s->statnum = stat;
        s->picnum = item ? e.expectPic : APLAYER;
        s->x = e.x;
        s->y = e.y;
        s->z = e.z;
        s->ang = e.ang;
        s->lotag = item ? 0 : e.value;
        s->owner = -1;
        s->xrepeat = s->yrepeat = item ? 32 : 42;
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
        case AS_DELETE_SV:
        case AS_HITAG:
        case AS_LOTAG:
        case AS_LOTAG_SV:
        case AS_PAL0:
        case AS_PAL0_SV:
        case AS_SOLID_SV:
            if (s->sectnum != e.sect)
            {
                OSD_Printf("arena patch: level %d sprite %d is in sector %d, expected %d\n", level, e.sprite, (int32_t)s->sectnum, e.sect);
                return 0;
            }
            if (e.op == AS_DELETE || e.op == AS_DELETE_SV)
                deletesprite(e.sprite);
            else if (e.op == AS_HITAG)
                s->hitag = e.value;
            else if (e.op == AS_LOTAG || e.op == AS_LOTAG_SV)
                s->lotag = e.value;
            else if (e.op == AS_PAL0 || e.op == AS_PAL0_SV)
                s->pal = 0;
            return 1;  // AS_SOLID_SV: nothing to change, Arena_SpriteSolid reads the list

        case AS_MOVE:
        case AS_MOVE_SV:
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

        case AS_CAMERA_SV:
        {
            if ((unsigned)e.sect >= (unsigned)numsectors)
                return 0;
            int32_t const i = insertsprite(e.sect, 0);
            if (i < 0)
                return 0;
            spritetype *const c = &sprite[i];
            int16_t const sect = c->sectnum, stat = c->statnum;
            Bmemcpy(c, s, sizeof(spritetype));
            c->sectnum = sect;
            c->statnum = stat;
            c->x = e.x;
            c->y = e.y;
            c->z = e.z;
            c->ang = e.ang;
            c->hitag = e.value;
            c->pal = 0;
            return 1;
        }
    }
    return 0;
}

// The N64 renderer draws a sector's floor and ceiling from its own triangles (rt_sector,
// rt_sectvtx); the new door sector gets two of each, textured as a neighbour's: u and v follow
// the neighbour's triangle nearest to the door, the winding matches it (back faces are culled).
struct ArenaTri { rt_vertex_t const *v; int32_t sign; };

static ArenaTri Arena_NearestTri(int32_t const sectNum, int32_t const ceiling, int32_t const cx, int32_t const cy)
{
    ArenaTri best = { nullptr, 0 };
    rt_sectortype const &rs = rt_sector[sectNum];
    int32_t const count = ceiling ? rs.ceilingvertexnum : rs.floorvertexnum;
    int32_t const ptr = ceiling ? rs.ceilingvertexptr : rs.floorvertexptr;
    int64_t bestDist = INT64_MAX;
    for (int32_t t = 0; t < count; ++t)
    {
        rt_vertex_t const *const v = &rt_sectvtx[ptr + 3 * t];
        int64_t const area = (int64_t)(v[1].x - v[0].x) * (v[2].y - v[0].y) - (int64_t)(v[1].y - v[0].y) * (v[2].x - v[0].x);
        if (area == 0)
            continue;
        int64_t const dx = (v[0].x + v[1].x + v[2].x) / 3 - cx, dy = (v[0].y + v[1].y + v[2].y) / 3 - cy;
        if (dx * dx + dy * dy < bestDist)
        {
            bestDist = dx * dx + dy * dy;
            best.v = v;
            best.sign = area > 0 ? 1 : -1;
        }
    }
    return best;
}

// Two triangles over the quad q[0..3] (half-scale x, y), into out[6]. 0 if u or v do not fit.
static int32_t Arena_QuadTris(ArenaTri const &ref, int32_t const (*q)[2], rt_vertex_t *out)
{
    rt_vertex_t const *const r = ref.v;
    double const det = (double)(r[1].x - r[0].x) * (r[2].y - r[0].y) - (double)(r[1].y - r[0].y) * (r[2].x - r[0].x);
    double const ua = ((r[1].u - r[0].u) * (double)(r[2].y - r[0].y) - (r[2].u - r[0].u) * (double)(r[1].y - r[0].y)) / det;
    double const ub = ((r[2].u - r[0].u) * (double)(r[1].x - r[0].x) - (r[1].u - r[0].u) * (double)(r[2].x - r[0].x)) / det;
    double const va = ((r[1].v - r[0].v) * (double)(r[2].y - r[0].y) - (r[2].v - r[0].v) * (double)(r[1].y - r[0].y)) / det;
    double const vb = ((r[2].v - r[0].v) * (double)(r[1].x - r[0].x) - (r[1].v - r[0].v) * (double)(r[2].x - r[0].x)) / det;

    double u[4], v[4], uMid = 0, vMid = 0;
    for (int32_t k = 0; k < 4; ++k)
    {
        u[k] = r[0].u + ua * (q[k][0] - r[0].x) + ub * (q[k][1] - r[0].y);
        v[k] = r[0].v + va * (q[k][0] - r[0].x) + vb * (q[k][1] - r[0].y);
        uMid += u[k] * 0.25;
        vMid += v[k] * 0.25;
    }
    // Whole texture repeats (4096, as RT_AdjustFloorPanning wraps) bring them near zero.
    double const uShift = 4096.0 * floor(uMid / 4096.0 + 0.5), vShift = 4096.0 * floor(vMid / 4096.0 + 0.5);

    int32_t const quadSign = ((int64_t)(q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (int64_t)(q[1][1] - q[0][1]) * (q[2][0] - q[0][0])) > 0 ? 1 : -1;
    int32_t const order[2][6] = { { 0, 1, 2, 0, 2, 3 }, { 0, 2, 1, 0, 3, 2 } };
    int32_t const *const o = order[quadSign != ref.sign];
    for (int32_t k = 0; k < 6; ++k)
    {
        double const uu = u[o[k]] - uShift, vv = v[o[k]] - vShift;
        if (uu < -32760.0 || uu > 32760.0 || vv < -32760.0 || vv > 32760.0)
            return 0;
        out[k].x = q[o[k]][0];
        out[k].y = q[o[k]][1];
        out[k].z = r[0].z;
        out[k].u = (int16_t)Blrintf((float)uu);
        out[k].v = (int16_t)Blrintf((float)vv);
    }
    return 1;
}

// The open doorway's leaves: the painted door shows one leaf per repeat of its tile (four on the
// cinema). Half of them stand swung out into sectA from each end of the doorway, one after the
// other and a little away from the side wall, a bit lower than the doorway: a slab as thick as the
// map's swinging doors, its faces that tile and its two ends the edge tile (as the cinema's back
// door), all wall sprites. Nothing bumps into them, shoots them or walks round them.
static void Arena_AddDoorLeaves(ArenaDoor const &d, walltype const &painted, int32_t const floorZ, int32_t const ceilZ)
{
    int32_t const pic = painted.picnum, tileX = tilesiz[pic].x, tileY = tilesiz[pic].y, edgeX = tilesiz[d.edgePic].x;
    int32_t const leaves = tileX > 0 ? painted.xrepeat * 8 / tileX : 0;
    if (leaves < 2 || tileY <= 0 || edgeX <= 0)
        return;
    int32_t const width = FindDistance2D(d.ax2 - d.ax1, d.ay2 - d.ay1) / leaves, perSide = leaves / 2;
    int32_t const doorAng = getangle(d.ax2 - d.ax1, d.ay2 - d.ay1), outAng = doorAng + 512;  // out into sectA
    int32_t const swing = 48;  // short of a right angle (about 8 degrees), clear of the street's side walls
    int32_t const thick = 32;  // as the back door's leaves
    int32_t const yrepeat = (floorZ - ceilZ) / (tileY * 4) - 1;

    auto addSprite = [&](int32_t const x, int32_t const y, int32_t const ang, int32_t const picnum, int32_t const xrepeat, int32_t const flip) {
        int16_t sect = d.sectA;
        updatesector(x, y, &sect);
        int32_t const i = sect >= 0 ? insertsprite(sect, 0) : -1;
        if (i < 0)
            return;
        spritetype *const sp = &sprite[i];
        int16_t const stat = sp->statnum;
        Bmemset(sp, 0, sizeof(spritetype));
        sp->sectnum = sect;
        sp->statnum = stat;
        sp->picnum = picnum;
        sp->x = x;
        sp->y = y;
        sp->z = floorZ;
        sp->ang = ang & 2047;
        sp->cstat = 16 | (flip ? 4 : 0);  // wall sprite; not blocking, not hitscan
        sp->shade = painted.shade;
        sp->xrepeat = xrepeat;
        sp->yrepeat = yrepeat;
        sp->owner = -1;
    };

    for (int32_t end = 0; end < 2; ++end)
    {
        // The slab's middle line starts on the doorway's line, thick in from the jamb (its wall side half that).
        int32_t const toward = end ? doorAng + 1024 : doorAng, ang = (end ? outAng + swing : outAng - swing) & 2047;
        int32_t const sx = (end ? d.ax2 : d.ax1) + mulscale14(thick, sintable[(toward + 512) & 2047]);
        int32_t const sy = (end ? d.ay2 : d.ay1) + mulscale14(thick, sintable[toward & 2047]);
        auto at = [&](int32_t const along, int32_t const across, int32_t *const x, int32_t *const y) {
            *x = sx + mulscale14(along, sintable[(ang + 512) & 2047]) + mulscale14(across, sintable[(ang + 1024) & 2047]);
            *y = sy + mulscale14(along, sintable[ang]) + mulscale14(across, sintable[(ang + 512) & 2047]);
        };
        int32_t x, y;
        for (int32_t n = 0; n < perSide; ++n)
            for (int32_t face = -1; face <= 1; face += 2)
            {
                at(width / 2 + n * width, face * thick / 2, &x, &y);
                addSprite(x, y, ang + 512, pic, width * 4 / tileX, end);  // mirrored on the other side of the doorway
            }
        for (int32_t edge = 0; edge < 2; ++edge)
        {
            at(edge * perSide * width, 0, &x, &y);
            addSprite(x, y, ang, d.edgePic, thick * 4 / edgeX, 0);
        }
    }
}

// A door sector in the gap between two solid walls that face each other: wallA (in sectA, from
// (ax1,ay1) to (ax2,ay2)) and wallB (in sectB, the same length the other way). Its loop is
// A2 -> A1 (onto sectA), A1 -> B2 (jamb), B2 -> B1 (onto sectB), B1 -> A2 (jamb).
// Always open (lotag 0, the ceiling where the door would open to), its leaves swung out.
static int32_t Arena_AddDoor(ArenaDoor const &d, int32_t const level)
{
    sectortype const &sa = sector[d.sectA], &sb = sector[d.sectB];
    walltype *const wa = &wall[d.wallA], *const wb = &wall[d.wallB];
    int32_t const bx1 = wb->x, by1 = wb->y, bx2 = wall[wb->point2].x, by2 = wall[wb->point2].y;
    int32_t const ns = numsectors, nw = numwalls;

    if (d.wallA < sa.wallptr || d.wallA >= sa.wallptr + sa.wallnum || d.wallB < sb.wallptr || d.wallB >= sb.wallptr + sb.wallnum
        || wa->nextwall >= 0 || wb->nextwall >= 0 || wa->x != d.ax1 || wa->y != d.ay1 || wall[wa->point2].x != d.ax2
        || wall[wa->point2].y != d.ay2 || bx2 - bx1 != d.ax1 - d.ax2 || by2 - by1 != d.ay1 - d.ay2 || sa.floorz != sb.floorz
        || ((sa.floorstat | sb.floorstat) & 2) || ns + 1 > MAXSECTORS || nw + 4 > MAXWALLS || rt_vtxnum + 12 > INT16_MAX)
    {
        OSD_Printf("arena patch: level %d door between walls %d and %d does not fit\n", level, d.wallA, d.wallB);
        return 0;
    }

    // Floor as sectA's (the street), ceiling as sectB's (the lobby), unless that is sky.
    int32_t const q[4][2] = { { d.ax2 >> 1, d.ay2 >> 1 }, { d.ax1 >> 1, d.ay1 >> 1 }, { bx2 >> 1, by2 >> 1 }, { bx1 >> 1, by1 >> 1 } };
    int32_t const cx = (q[0][0] + q[2][0]) / 2, cy = (q[0][1] + q[2][1]) / 2;
    int32_t const ceilSect = (sb.ceilingstat & 1) ? d.sectA : d.sectB;
    ArenaTri const floorRef = Arena_NearestTri(d.sectA, 0, cx, cy);
    ArenaTri const ceilRef = Arena_NearestTri(ceilSect, 1, cx, cy);
    rt_vertex_t tris[12];
    if (floorRef.v == nullptr || ceilRef.v == nullptr || (sector[ceilSect].ceilingstat & 1) || !Arena_QuadTris(floorRef, q, tris)
        || !Arena_QuadTris(ceilRef, q, tris + 6))
    {
        OSD_Printf("arena patch: level %d door between walls %d and %d: no floor or ceiling to copy\n", level, d.wallA, d.wallB);
        return 0;
    }

    rt_sector = (rt_sectortype *)Xrealloc(rt_sector, sizeof(rt_sectortype) * (ns + 1));
    rt_wall = (rt_walltype *)Xrealloc(rt_wall, sizeof(rt_walltype) * (nw + 4));
    rt_sectvtx = (rt_vertex_t *)Xrealloc(rt_sectvtx, sizeof(rt_vertex_t) * (rt_vtxnum + 12));

    rt_sectortype &rs = rt_sector[ns];
    Bmemset(&rs, 0, sizeof(rs));
    rs.floorvertexptr = rt_vtxnum;
    rs.floorvertexnum = 2;
    rs.ceilingvertexptr = rt_vtxnum + 6;
    rs.ceilingvertexnum = 2;
    Bmemcpy(&rt_sectvtx[rt_vtxnum], tris, sizeof(tris));
    rt_vtxnum += 12;

    sectortype &s = sector[ns];
    Bmemset(&s, 0, sizeof(s));
    s.wallptr = nw;
    s.wallnum = 4;
    s.floorz = sa.floorz;
    s.floorstat = sa.floorstat;
    s.floorpicnum = sa.floorpicnum;
    s.floorshade = sa.floorshade;
    s.floorpal = sa.floorpal;
    s.floorxpanning = sa.floorxpanning;
    s.floorypanning = sa.floorypanning;
    s.ceilingpicnum = sector[ceilSect].ceilingpicnum;
    s.ceilingshade = sector[ceilSect].ceilingshade;
    s.ceilingpal = sector[ceilSect].ceilingpal;
    s.visibility = sb.visibility;

    // Walls: the two door faces copy the painted door, the jambs are a thin door track.
    int32_t const corner[4][2] = { { d.ax2, d.ay2 }, { d.ax1, d.ay1 }, { bx2, by2 }, { bx1, by1 } };
    int16_t const face[4] = { d.wallA, -1, d.wallB, -1 };
    for (int32_t k = 0; k < 4; ++k)
    {
        walltype &w = wall[nw + k];
        Bmemset(&w, 0, sizeof(w));
        Bmemset(&rt_wall[nw + k], 0, sizeof(rt_walltype));
        rt_wall[nw + k].sectnum = ns;
        w.x = corner[k][0];
        w.y = corner[k][1];
        w.point2 = nw + ((k + 1) & 3);
        w.nextwall = w.nextsector = -1;
        if (face[k] >= 0)
        {
            walltype &f = wall[face[k]];
            f.cstat &= ~(1 | 4 | 16 | 32 | 64);  // passable; the door's texture rides on its ceiling
            f.nextwall = nw + k;
            f.nextsector = ns;
            w.nextwall = face[k];
            w.nextsector = face[k] == d.wallA ? d.sectA : d.sectB;
            w.picnum = f.picnum;
            w.shade = f.shade;
            w.pal = f.pal;
            w.cstat = f.cstat & (8 | 256);
            w.xrepeat = f.xrepeat;
            w.yrepeat = f.yrepeat;
            w.xpanning = f.xpanning;
            w.ypanning = f.ypanning;
        }
        else
        {
            w.picnum = d.jambPic;
            w.shade = wa->shade;
            w.xrepeat = 1;
            w.yrepeat = 8;
        }
    }
    numsectors = ns + 1;
    numwalls = nw + 4;

    int32_t const up = nextsectorneighborz(ns, s.floorz, -1, -1);
    s.ceilingz = up >= 0 ? sector[up].ceilingz : sa.ceilingz;
    Arena_AddDoorLeaves(d, *wa, s.floorz, s.ceilingz);
    s_arenaMask[ns] |= ARENA_ALLOWED;
    OSD_Printf("arena patch: level %d door sector %d between sectors %d and %d (%d floor vertices)\n", level, ns, d.sectA, d.sectB, rt_vtxnum);
    return 1;
}

// AC_REMOVE_SV: a slab (floor = ceiling, a rectangle) inside the sector its walls face is taken away: it gets that
// sector's floor and ceiling, with triangles of its own for the N64 renderer (it had only its top), textured as that
// sector's nearest ones.
static int32_t Arena_RemoveSlab(int32_t const sectNum, int32_t const level)
{
    sectortype &s = sector[sectNum];
    int32_t const outer = wall[s.wallptr].nextsector;
    int32_t x1 = INT32_MAX, y1 = INT32_MAX, x2 = INT32_MIN, y2 = INT32_MIN;
    for (int32_t w = s.wallptr; w < s.wallptr + s.wallnum; ++w)
    {
        x1 = min<int32_t>(x1, wall[w].x), y1 = min<int32_t>(y1, wall[w].y);
        x2 = max<int32_t>(x2, wall[w].x), y2 = max<int32_t>(y2, wall[w].y);
    }
    int32_t const q[4][2] = { { x1 >> 1, y1 >> 1 }, { x2 >> 1, y1 >> 1 }, { x2 >> 1, y2 >> 1 }, { x1 >> 1, y2 >> 1 } };
    int32_t const cx = (x1 + x2) >> 2, cy = (y1 + y2) >> 2;
    ArenaTri const floorRef = outer >= 0 ? Arena_NearestTri(outer, 0, cx, cy) : ArenaTri{ nullptr, 0 };
    ArenaTri const ceilRef = outer >= 0 ? Arena_NearestTri(outer, 1, cx, cy) : ArenaTri{ nullptr, 0 };
    rt_vertex_t tris[12];
    if (outer < 0 || s.floorz != s.ceilingz || rt_vtxnum + 12 > INT16_MAX || floorRef.v == nullptr || ceilRef.v == nullptr
        || !Arena_QuadTris(floorRef, q, tris) || !Arena_QuadTris(ceilRef, q, tris + 6))
    {
        OSD_Printf("arena patch: level %d slab sector %d can't be taken away\n", level, sectNum);
        return 0;
    }
    rt_sectvtx = (rt_vertex_t *)Xrealloc(rt_sectvtx, sizeof(rt_vertex_t) * (rt_vtxnum + 12));
    Bmemcpy(&rt_sectvtx[rt_vtxnum], tris, sizeof(tris));
    rt_sectortype &rs = rt_sector[sectNum];
    rs.floorvertexptr = rt_vtxnum;
    rs.floorvertexnum = 2;
    rs.ceilingvertexptr = rt_vtxnum + 6;
    rs.ceilingvertexnum = 2;
    rt_vtxnum += 12;

    // Its walls (both sides) no longer draw anything: no masked or one-way face is left standing in the open.
    for (int32_t w = s.wallptr; w < s.wallptr + s.wallnum; ++w)
    {
        wall[w].cstat &= ~(16 | 32);
        if (wall[w].nextwall >= 0)
            wall[wall[w].nextwall].cstat &= ~(16 | 32);
    }

    sectortype const &o = sector[outer];
    s.floorz = o.floorz;
    s.floorstat = o.floorstat;
    s.floorpicnum = o.floorpicnum;
    s.floorshade = o.floorshade;
    s.floorpal = o.floorpal;
    s.ceilingz = o.ceilingz;
    s.ceilingstat = o.ceilingstat;
    s.ceilingpicnum = o.ceilingpicnum;
    s.ceilingshade = o.ceilingshade;
    s.ceilingpal = o.ceilingpal;
    s.visibility = o.visibility;
    return 1;
}

void Arena_Reset(void)
{
    s_arenaActive = 0;
    s_svClosedActive = 0;
    s_arenaDoorsOpened = 0;
    Bmemset(s_arenaMask, 0, sizeof(s_arenaMask));
    s_leakCount = 0;
    Bmemset(s_testInputCount, 0, sizeof(s_testInputCount));
}

// The patch for the current level, in Duke Match and Survival only.
static ArenaPatch const *Arena_LevelPatch(void)
{
    if (!REALITY || !(g_redSplitDukeMatchMode || g_survivalMode))
        return nullptr;
    for (auto const &patch : s_arenaPatches)
        if (patch.level == rt_levelnum)
            return &patch;
    return nullptr;
}

int32_t Arena_SpriteSolid(int32_t const spriteNum)
{
    ArenaPatch const *const p = Arena_On() && g_survivalMode ? Arena_LevelPatch() : nullptr;
    for (int32_t k = 0; p != nullptr && k < p->spriteCount; ++k)
        if (p->sprites[k].op == AS_SOLID_SV && p->sprites[k].sprite == spriteNum)
            return 1;
    return 0;
}

// The sectors players and enemies may be in, and those ground enemies may come in.
static void Arena_MarkLists(ArenaPatch const &p)
{
    for (int32_t k = 0; k < p.arenaCount; ++k)
        s_arenaMask[p.arena[k]] |= ARENA_ALLOWED;
    for (int32_t k = 0; k < p.groundCount; ++k)
        s_arenaMask[p.ground[k]] |= ARENA_GROUND;
    for (int32_t k = 0; g_survivalMode && k < p.svArenaCount; ++k)
        s_arenaMask[p.svArena[k]] |= ARENA_ALLOWED;
    for (int32_t k = 0; g_survivalMode && k < p.svGroundCount; ++k)
        s_arenaMask[p.svGround[k]] |= ARENA_GROUND;
    for (int32_t k = 0; g_survivalMode && k < p.svOutCount; ++k)
        s_arenaMask[p.svOut[k]] &= ~(ARENA_ALLOWED | ARENA_GROUND);
}

// An entry of the other mode's (Duke Match only, Survival only) is skipped.
static int32_t Arena_OtherModeSector(ArenaSector const &e)
{
    return g_survivalMode ? (e.close == AC_CLOSE_DM || e.close == AC_NONE_DM)
                          : (e.close == AC_CLOSE_SV || e.close == AC_NONE_SV || e.close == AC_REMOVE_SV);
}

static int32_t Arena_OtherModeWall(ArenaWall const &e) { return e.op == (g_survivalMode ? AW_BLOCK_DM : AW_BLOCK_SV); }

// Survival: the rooms it closes on this map (s_svClosedRooms).
static void Arena_CloseSurvivalRooms(void)
{
    if (!REALITY || !g_survivalMode)
        return;
    for (auto const &room : s_svClosedRooms)
    {
        if (room.level != rt_levelnum)
            continue;
        if (numsectors != room.numSectors || numwalls != room.numWalls)
        {
            OSD_Printf("survival rooms: level %d not closed: the board has %d sectors, %d walls (expected %d, %d)\n", room.level,
                       numsectors, numwalls, room.numSectors, room.numWalls);
            continue;
        }
        for (int32_t k = 0; k < room.doorwayCount; ++k)
        {
            sectortype *const sec = &sector[room.doorways[k]];
            sec->ceilingz = sec->floorz;
            sec->ceilingstat &= ~2;  // flat, so it meets the (flat) floor everywhere
        }
        for (int32_t k = 0; k < room.sectorCount; ++k)
            s_arenaMask[room.sectors[k]] |= ARENA_SV_CLOSED;
        s_svClosedActive = 1;
        OSD_Printf("survival rooms: level %d, %d doorways closed, %d sectors out of play\n", room.level, room.doorwayCount,
                   room.sectorCount);
    }
}

void Arena_ApplyBoardPatch(void)
{
    Arena_Reset();
    Arena_CloseSurvivalRooms();

    ArenaPatch const *const p = Arena_LevelPatch();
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
        if (Arena_OtherModeSector(e))
            continue;
        sectortype *const sec = &sector[e.sect];
        if (sec->lotag != e.expectLotag)
        {
            OSD_Printf("arena patch: level %d sector %d has lotag %d, expected %d\n", p->level, e.sect, (int32_t)sec->lotag, e.expectLotag);
            ++skipped;
            continue;
        }
        if (e.close == AC_REMOVE_SV && !Arena_RemoveSlab(e.sect, p->level))
        {
            ++skipped;
            continue;
        }
        sec->lotag = e.lotag;
        if (e.close == AC_HOLD_OPEN)
            s_arenaMask[e.sect] |= ARENA_HOLD_OPEN;
        else if (e.close == AC_CLOSE || e.close == AC_CLOSE_DM || e.close == AC_CLOSE_SV)
        {
            sec->ceilingz = sec->floorz;
            sec->ceilingstat &= ~2;  // flat, so it meets the (flat) floor everywhere
        }
        ++done;
    }

    for (int32_t k = 0; k < p->wallCount; ++k)
    {
        ArenaWall const &e = p->walls[k];
        if (Arena_OtherModeWall(e))
            continue;
        walltype *const w = &wall[e.wall];
        int32_t const value = e.op == AW_PICNUM ? w->picnum : e.op == AW_LOTAG ? w->lotag : 0;
        if (w->nextsector != e.expectNext || value != e.expectValue)
        {
            OSD_Printf("arena patch: level %d wall %d leads to sector %d with value %d, expected %d and %d\n", p->level, e.wall,
                       (int32_t)w->nextsector, value, e.expectNext, e.expectValue);
            ++skipped;
            continue;
        }
        if (e.op == AW_BLOCK || e.op == AW_BLOCK_SV || e.op == AW_BLOCK_DM)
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

    // New sectors last among the board edits: the edits above use the ROM's numbering.
    for (int32_t k = 0; k < p->doorCount; ++k)
    {
        if (Arena_AddDoor(p->doors[k], p->level))
            ++done;
        else
            ++skipped;
    }
    if (p->doorCount)
        calc_sector_reachability();

    // Tags, palettes, moves and starts first, deletions last.
    for (int32_t pass = 0; pass < 2; ++pass)
        for (int32_t k = 0; k < p->spriteCount; ++k)
        {
            ArenaSprite const &e = p->sprites[k];
            int32_t const survivalOnly = e.op == AS_ITEM || e.op == AS_LOTAG_SV || e.op == AS_SOLID_SV || e.op == AS_MOVE_SV || e.op == AS_PAL0_SV || e.op == AS_CAMERA_SV || e.op == AS_DELETE_SV;
            if ((e.op == AS_DELETE || e.op == AS_DELETE_SV) != (pass == 1) || (survivalOnly && !g_survivalMode))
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

    Arena_MarkLists(*p);

    s_arenaActive = 1;
    s_arenaDoorsOpened = 0;
    s_arenaTic = 0;
    OSD_Printf("arena patch: level %d, %d edits, %d skipped\n", p->level, done, skipped);
}

// G_LoadPlayer, once the save's game mode is back: a Duke Match save of an arena map (Survival can't be
// saved) brings back the patched board, and this brings back the arena's own state (the sector lists,
// the doors held open) without editing the board again. A campaign save leaves it all off.
void Arena_RestoreAfterLoad(void)
{
    Arena_Reset();

    ArenaPatch const *const p = Arena_LevelPatch();
    if (p == nullptr)
        return;

    // Only the patched board: the added door sectors come after the ROM's, the sector tags are the
    // patched ones (a door's open bit aside) and the walls are blocked.
    int32_t patched = numsectors >= p->numSectors && numsectors <= p->numSectors + p->doorCount;
    for (int32_t k = 0; patched && k < p->sectorCount; ++k)
        patched = Arena_OtherModeSector(p->sectors[k]) || (sector[p->sectors[k].sect].lotag & 0x7fff) == p->sectors[k].lotag;
    for (int32_t k = 0; patched && k < p->wallCount; ++k)
        patched = (p->walls[k].op != AW_BLOCK && p->walls[k].op != AW_BLOCK_DM) || (wall[p->walls[k].wall].cstat & 1);
    if (!patched)
    {
        OSD_Printf("arena patch: level %d: the loaded board isn't the patched one, no arena\n", p->level);
        return;
    }

    for (int32_t k = 0; k < p->sectorCount; ++k)
        if (p->sectors[k].close == AC_HOLD_OPEN)
            s_arenaMask[p->sectors[k].sect] |= ARENA_HOLD_OPEN;
    for (int32_t i = p->numSectors; i < numsectors; ++i)
        s_arenaMask[i] |= ARENA_ALLOWED;
    Arena_MarkLists(*p);

    // Arena_OpenHeldDoors on the next tic opens only a held door that is shut; one standing open stays.
    s_arenaActive = 1;
    s_arenaDoorsOpened = 0;
    s_arenaTic = 0;
    OSD_Printf("arena patch: level %d: arena back after loading a save\n", p->level);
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

// G_OperateSectors: a door the patch holds open stays open (once it has been opened).
int32_t Arena_KeepDoorOpen(int32_t const sectNum)
{
    return Arena_On() && s_arenaDoorsOpened && (unsigned)sectNum < (unsigned)numsectors && (s_arenaMask[sectNum] & ARENA_HOLD_OPEN)
           && (sector[sectNum].lotag & 0x8000);
}

// First game tic: the doors held open are opened (operating one leaf turns its whole door).
static void Arena_OpenHeldDoors(void)
{
    int32_t const spriteNum = g_player[0].ps ? g_player[0].ps->i : -1;
    for (int32_t i = 0; i < numsectors; ++i)
        if ((s_arenaMask[i] & ARENA_HOLD_OPEN) && sector[i].lotag == ST_23_SWINGING_DOOR)
            G_OperateSectors(i, spriteNum);
    s_arenaDoorsOpened = 1;
}

void Arena_Tick(void)
{
    // The leak log covers the rooms Survival closed on a map without a patch too.
    if (!Arena_On() && !(s_svClosedActive && g_survivalMode))
        return;
    if (Arena_On() && !s_arenaDoorsOpened)
        Arena_OpenHeldDoors();
    if (!(g_dukeMatchLog || g_survivalLog))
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
