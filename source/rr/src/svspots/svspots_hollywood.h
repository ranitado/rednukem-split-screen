// Hollywood Holocaust (level 0): Survival spawn spots. Format and rules: svspots.h.
// First made from the game's own sight checks (sv_spotscan) and checked with screenshots (sv_spotshow).
// Each row's note says why the spot was chosen; its percentages are that first inventory's own measure
// (near viewpoints counting more). The exposure column is sv_spotcheck's: edit the list by hand, then
// run sv_spotcheck on the map and keep that column up to date.

#pragma once

static SvSpotDef_t const s_spotsHollywood[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -36672, -22464, 139,  191, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  5, 6, 429 },  //  0: corridor: seen from 27.1% of the floor (25.4% counting distance), from 5 start(s) 20 m or more away; corridor; near the middle of the map; 0 m by the way to the nearest start
    { -36672, -24000, 355,  283, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  5, 8, 452 },  //  1: nook: seen from 29.2% of the floor (27.1% counting distance), from 5 start(s) 20 m or more away; near the middle of the map; 53 m by the way to the nearest start
    { -35136, -23232, 355,  295, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  5, 8, 463 },  //  2: nook: seen from 29.6% of the floor (28.5% counting distance), from 5 start(s) 20 m or more away; near the middle of the map; 49 m by the way to the nearest start
    { -36288, -26688, 355,  314, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  5, 8, 474 },  //  3: nook: seen from 31.8% of the floor (28.7% counting distance), from 5 start(s) 20 m or more away; near the middle of the map; 59 m by the way to the nearest start
    { -36672, -29376, 241,  240, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  5, 6, 497 },  //  4: corridor: seen from 33.6% of the floor (28.3% counting distance), from 5 start(s) 20 m or more away; corridor; near the middle of the map; 1 m by the way to the nearest start
    { -20160, -20928, 190, 1100, SVSPOT_LEDGE,    SVS_FLY,                      3,  7, 3,   0 },  //  5: ledge, corridor, dead end, cover: seen from 0.0% of the floor (0.0% counting distance), from no start; dead end, one way out; corridor; behind a prop; up where only flyers come in; near the middle of the map; no walk to a start
    { -18624,  -8256, 122,    0, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  1, 8,  67 },  //  6: nook: seen from 4.4% of the floor (4.4% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 1 m by the way to the nearest start
    { -16320,  -6720,  92,  663, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 8,  78 },  //  7: ledge, room: seen from 4.1% of the floor (4.1% counting distance), from 1 start(s) 20 m or more away; small room (13 m2, 2 openings); up where only flyers come in; near the middle of the map; 14 m by the way to the nearest start
    { -14784,  -6336,  93, 1243, SVSPOT_LEDGE,    SVS_FLY,                      2,  1, 6,  22 },  //  8: ledge, room: seen from 2.1% of the floor (2.1% counting distance), from no start; small room (3 m2, 2 openings); up where only flyers come in; near the middle of the map; 18 m by the way to the nearest start
    { -21312,  -8256, 171,  507, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 5,  33 },  //  9: ledge, room, cover: seen from 0.9% of the floor (0.9% counting distance), from no start; small room (24 m2, 2 openings); behind a prop; up where only flyers come in; near the middle of the map; 19 m by the way to the nearest start
    { -19392,  -6720, 122, 1776, SVSPOT_NOOK,     SVS_WALK | SVS_FLY | SVS_BIG, 1,  1, 8,  67 },  // 10: nook: seen from 4.4% of the floor (4.4% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 5 m by the way to the nearest start
    { -21312,  -6720, 129,    0, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 7,  73 },  // 11: ledge, room: seen from 4.3% of the floor (4.3% counting distance), from no start; small room (3 m2, 3 openings); up where only flyers come in; near the middle of the map; 15 m by the way to the nearest start
    { -20160,  -5184, 122, 1736, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  1, 8,  72 },  // 12: nook: seen from 5.1% of the floor (5.1% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 10 m by the way to the nearest start
    { -21312,  -4800, 159, 1611, SVSPOT_LEDGE,    SVS_FLY,                      1,  1, 5,  94 },  // 13: ledge, corridor: seen from 4.6% of the floor (4.6% counting distance), from no start; corridor; up where only flyers come in; near the middle of the map; 17 m by the way to the nearest start
    { -29376,  -6336, 352, 1852, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  2, 8, 471 },  // 14: corridor, dead end: seen from 33.3% of the floor (30.1% counting distance), from 5 start(s) 20 m or more away; dead end, one way out; corridor; near the middle of the map; 21 m by the way to the nearest start
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedHollywood[] = { 122, 139, 140, 162, 163, 164, 165, 198, 200, 228, 241, 273, 279, 281, 282, 283, 352, 355, 356 };

static SvSpotMap_t const s_spotMapHollywood = { 0, 391, 2469, s_spotsHollywood, (int16_t)ARRAY_SIZE(s_spotsHollywood), s_exposedHollywood, (int16_t)ARRAY_SIZE(s_exposedHollywood) };
