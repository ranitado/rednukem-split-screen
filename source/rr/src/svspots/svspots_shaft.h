// Shaft (level 32): Survival spawn spots. Format and rules: svspots.h.
// First made from the game's own sight checks (sv_spotscan) and checked with screenshots (sv_spotshow).
// Each row's note says why the spot was chosen; its percentages are that first inventory's own measure
// (near viewpoints counting more). The exposure column is sv_spotcheck's: edit the list by hand, then
// run sv_spotcheck on the map and keep that column up to date.

#pragma once

static SvSpotDef_t const s_spotsShaft[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -61632, -15552,  94,  440, SVSPOT_EDGE,     SVS_WALK | SVS_FLY,           2,  4, 8,  18 },  //  0: edge: seen from 4.9% of the floor (4.9% counting distance), from 1 start(s) 20 m or more away; far from the middle of the map; 12 m by the way to the nearest start
    { -58560, -16320,  94,  641, SVSPOT_EDGE,     SVS_WALK | SVS_FLY,           3,  4, 8,   9 },  //  1: edge: seen from 2.7% of the floor (2.7% counting distance), from no start; far from the middle of the map; 15 m by the way to the nearest start
    { -14016, -28608,  62,  919, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           3,  6, 3,   0 },  //  2: door, room: seen from 0.6% of the floor (0.6% counting distance), from no start; by the door to sector 64; small room (6 m2, 2 openings); far from the middle of the map; 17 m by the way to the nearest start
    { -12864, -24384,  21, 1641, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           3,  7, 8,   9 },  //  3: room: seen from 4.2% of the floor (4.2% counting distance), from no start; small room (41 m2, 2 openings); midway to the middle of the map; 28 m by the way to the nearest start
    { -12864, -21696,  89,  700, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           3,  7, 8,   9 },  //  4: dead end: seen from 1.3% of the floor (1.3% counting distance), from no start; dead end, one way out; near the middle of the map; 37 m by the way to the nearest start
    {    960, -25536,  90,   36, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY | SVS_BIG, 2, 15, 6,  14 },  //  5: dead end: seen from 1.3% of the floor (1.3% counting distance), from no start; dead end, one way out; far from the middle of the map; 35 m by the way to the nearest start
    {    960, -22848,  15,  423, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1, 15, 8,  70 },  //  6: room: seen from 4.6% of the floor (4.6% counting distance), from no start; small room (57 m2, 2 openings); far from the middle of the map; 26 m by the way to the nearest start
    { -10560, -12480,   1,  349, SVSPOT_LEDGE,    SVS_FLY,                      3,  0, 8,   9 },  //  7: ledge, room: seen from 0.2% of the floor (0.2% counting distance), from no start; small room (41 m2, 2 openings); up where only flyers come in; near the middle of the map; no walk to a start
    { -10944, -10944,   1,   96, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 8,  32 },  //  8: ledge, room: seen from 2.5% of the floor (2.5% counting distance), from no start; small room (41 m2, 2 openings); up where only flyers come in; near the middle of the map; no walk to a start
    {  -9408, -10560,   1, 1211, SVSPOT_LEDGE,    SVS_FLY,                      3,  1, 8,   4 },  //  9: ledge, room: seen from 0.3% of the floor (0.3% counting distance), from no start; small room (41 m2, 2 openings); up where only flyers come in; midway to the middle of the map; no walk to a start
    {  -7104,  -9024,  39,  751, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 3,  51 },  // 10: ledge, room: seen from 2.1% of the floor (2.1% counting distance), from 1 start(s) 20 m or more away; small room (4 m2, 3 openings); up where only flyers come in; midway to the middle of the map; 12 m by the way to the nearest start
    {  -7872,  -2496,  45,  105, SVSPOT_ROOM,     SVS_WALK | SVS_FLY | SVS_BIG, 2,  9, 8,  14 },  // 11: room: seen from 3.8% of the floor (3.8% counting distance), from no start; small room (48 m2, 2 openings); far from the middle of the map; 23 m by the way to the nearest start
    { -10176,  -2112,  65,  666, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           2,  1, 8,  28 },  // 12: door: seen from 4.8% of the floor (4.8% counting distance), from no start; by the door to sector 42,43,67; far from the middle of the map; 19 m by the way to the nearest start
    { -10944,    192,  65,  768, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           1,  1, 8,  32 },  // 13: door: seen from 5.1% of the floor (5.1% counting distance), from no start; by the door to sector 42,43,67; far from the middle of the map; 13 m by the way to the nearest start
    { -12864,  -2112,  65,  403, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           2,  2, 8,  28 },  // 14: door: seen from 4.8% of the floor (4.8% counting distance), from no start; by the door to sector 42,43,67; far from the middle of the map; 19 m by the way to the nearest start
    { -15552,  -2496,  46,  926, SVSPOT_ROOM,     SVS_WALK | SVS_FLY | SVS_BIG, 2,  2, 8,  23 },  // 15: room: seen from 3.8% of the floor (3.8% counting distance), from no start; small room (46 m2, 2 openings); far from the middle of the map; 22 m by the way to the nearest start
    { -17088,  -2496,  46,  677, SVSPOT_ROOM,     SVS_WALK | SVS_FLY | SVS_BIG, 1,  2, 8,  47 },  // 16: room: seen from 4.9% of the floor (4.9% counting distance), from no start; small room (46 m2, 2 openings); far from the middle of the map; 18 m by the way to the nearest start
    { -35136,  -3264,  91, 1546, SVSPOT_EDGE,     SVS_WALK | SVS_FLY,           2,  3, 8,  14 },  // 17: edge: seen from 1.3% of the floor (1.3% counting distance), from no start; far from the middle of the map; 5 m by the way to the nearest start
    { -59712, -15168,  93, 1054, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           3,  4, 8,   0 },  // 18: dead end: seen from 1.7% of the floor (1.7% counting distance), from no start; dead end, one way out; far from the middle of the map; 13 m by the way to the nearest start
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedShaft[] = { 6, 8, 9, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 68 };

static SvSpotMap_t const s_spotMapShaft = { 32, 99, 735, s_spotsShaft, (int16_t)ARRAY_SIZE(s_spotsShaft), s_exposedShaft, (int16_t)ARRAY_SIZE(s_exposedShaft) };
