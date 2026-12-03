// Piracy (level 31): Survival spawn spots. Format and rules: svspots.h.
// First made from the game's own sight checks (sv_spotscan) and checked with screenshots (sv_spotshow).
// Each row's note says why the spot was chosen; its percentages are that first inventory's own measure
// (near viewpoints counting more). The exposure column is sv_spotcheck's: edit the list by hand, then
// run sv_spotcheck on the map and keep that column up to date.

#pragma once

static SvSpotDef_t const s_spotsPiracy[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -59712,  -9792,  50, 1879, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           2,  4, 5,  16 },  //  0: dead end: seen from 3.4% of the floor (3.4% counting distance), from no start; dead end, one way out; far from the middle of the map; 31 m by the way to the nearest start
    { -58944,  -8256,  50, 1831, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           1,  4, 8, 145 },  //  1: dead end: seen from 13.4% of the floor (12.9% counting distance), from 1 start(s) 20 m or more away; dead end, one way out; far from the middle of the map; 32 m by the way to the nearest start
    { -58944, -11328,  50, 1911, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           1,  4, 6,  49 },  //  2: dead end: seen from 6.1% of the floor (6.1% counting distance), from 1 start(s) 20 m or more away; dead end, one way out; far from the middle of the map; 27 m by the way to the nearest start
    {   2880, -12096,  43,  743, SVSPOT_LEDGE,    SVS_FLY,                      3, 14, 3,   0 },  //  3: ledge, dead end: seen from 0.0% of the floor (0.0% counting distance), from no start; dead end, one way out; up where only flyers come in; far from the middle of the map; no walk to a start
    {   9408,   5568,  15, 1769, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           2,  0, 6,  16 },  //  4: door, room: seen from 1.7% of the floor (1.7% counting distance), from no start; by the door to sector 14; small room (13 m2, 2 openings); midway to the middle of the map; 6 m by the way to the nearest start
    {   7488,   6336,  39,  576, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           2,  0, 8,  16 },  //  5: door, room: seen from 1.5% of the floor (1.5% counting distance), from no start; by the door to sector 38; small room (8 m2, 2 openings); midway to the middle of the map; 11 m by the way to the nearest start
    {   4800,   7104,  88, 1700, SVSPOT_DEADEND,  SVS_WALK | SVS_FLY,           1,  0, 7, 120 },  //  6: dead end, window, cover: seen from 12.8% of the floor (12.1% counting distance), from no start; dead end, one way out; behind a window or sill; behind a prop; near the middle of the map; 13 m by the way to the nearest start
    {   6336,  10944,  60, 1088, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1,  1, 6,  58 },  //  7: room, window: seen from 1.1% of the floor (1.1% counting distance), from no start; small room (9 m2, 3 openings); behind a window or sill; midway to the middle of the map; 10 m by the way to the nearest start
    {  10560,  14784,   4,  311, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 2,  50 },  //  8: ledge, dead end: seen from 0.6% of the floor (0.6% counting distance), from no start; dead end, one way out; up where only flyers come in; far from the middle of the map; 12 m by the way to the nearest start
    {  11712,  15936,   4,  367, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 3,  58 },  //  9: ledge, dead end: seen from 0.6% of the floor (0.6% counting distance), from no start; dead end, one way out; up where only flyers come in; far from the middle of the map; 7 m by the way to the nearest start
    {   6336,  14016,  59,  994, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  1, 6,  12 },  // 10: room, window: seen from 1.1% of the floor (1.1% counting distance), from no start; small room (9 m2, 3 openings); behind a window or sill; far from the middle of the map; 10 m by the way to the nearest start
    {   7488,  15168,  19,  688, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           3,  1, 2,   8 },  // 11: door, room: seen from 1.0% of the floor (1.0% counting distance), from no start; by the door to sector 20; small room (6 m2, 2 openings); far from the middle of the map; 7 m by the way to the nearest start
    {   9024,  18240,  45, 1280, SVSPOT_EDGE,     SVS_WALK | SVS_FLY,           1,  1, 4,  75 },  // 12: edge: seen from 2.5% of the floor (2.5% counting distance), from no start; far from the middle of the map; 7 m by the way to the nearest start
    {   6720,  17856, 120,  836, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  1, 7,  70 },  // 13: corridor: seen from 2.9% of the floor (2.9% counting distance), from no start; corridor; far from the middle of the map; 14 m by the way to the nearest start
    {   6720,  16704,  73, 1137, SVSPOT_EDGE,     SVS_WALK | SVS_FLY,           3,  1, 2,   4 },  // 14: edge: seen from 1.0% of the floor (1.0% counting distance), from no start; far from the middle of the map; 4 m by the way to the nearest start
    {   7488,  20160,  46, 1561, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 8,  70 },  // 15: ledge: seen from 5.7% of the floor (5.7% counting distance), from no start; up where only flyers come in; far from the middle of the map; 14 m by the way to the nearest start
    {   4416,  19776, 120, 1769, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  2, 5, 120 },  // 16: corridor: seen from 7.1% of the floor (7.1% counting distance), from 1 start(s) 20 m or more away; corridor; far from the middle of the map; 13 m by the way to the nearest start
    {   5952,  19392, 120, 1248, SVSPOT_LEDGE,    SVS_FLY,                      1,  2, 8, 117 },  // 17: ledge: seen from 7.6% of the floor (7.6% counting distance), from 1 start(s) 20 m or more away; up where only flyers come in; far from the middle of the map; 12 m by the way to the nearest start
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedPiracy[] = { 1, 40, 43, 45, 46, 50, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 90, 92, 94, 95, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 109, 111, 112, 113, 114, 115, 116, 117, 118, 138 };

static SvSpotMap_t const s_spotMapPiracy = { 31, 139, 951, s_spotsPiracy, (int16_t)ARRAY_SIZE(s_spotsPiracy), s_exposedPiracy, (int16_t)ARRAY_SIZE(s_exposedPiracy) };
