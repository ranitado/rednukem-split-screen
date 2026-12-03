// Gun Crazy (level 1): Survival spawn spots. Format and rules: svspots.h.
// First made from the game's own sight checks (sv_spotscan) and checked with screenshots (sv_spotshow).
// Each row's note says why the spot was chosen; its percentages are that first inventory's own measure
// (near viewpoints counting more). The exposure column is sv_spotcheck's: edit the list by hand, then
// run sv_spotcheck on the map and keep that column up to date.

#pragma once

static SvSpotDef_t const s_spotsGunCrazy[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -10176,  21312, 303,   25, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  5, 7,  55 },  //  0: corridor, cover: seen from 2.9% of the floor (2.9% counting distance), from 1 start(s) 20 m or more away; corridor; behind a prop; near the middle of the map; 1 m by the way to the nearest start
    { -11712,  20160, 307, 2018, SVSPOT_LEDGE,    SVS_FLY,                      1,  5, 2, 423 },  //  1: ledge, dead end: seen from 37.7% of the floor (33.4% counting distance), from 2 start(s) 20 m or more away; dead end, one way out; up where only flyers come in; near the middle of the map; 12 m by the way to the nearest start
    { -11712,  19392, 306,  154, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           1,  5, 6, 423 },  //  2: door: seen from 37.8% of the floor (33.8% counting distance), from 2 start(s) 20 m or more away; by the door to sector 300,301; near the middle of the map; 12 m by the way to the nearest start
    { -11712,   9024, 306,  440, SVSPOT_NOOK,     SVS_WALK | SVS_FLY | SVS_BIG, 1,  6, 8, 262 },  //  3: nook: seen from 24.3% of the floor (23.2% counting distance), from 1 start(s) 20 m or more away; midway to the middle of the map; 38 m by the way to the nearest start
    { -11328,  10560, 306,  441, SVSPOT_NOOK,     SVS_WALK | SVS_FLY | SVS_BIG, 1,  5, 8, 290 },  //  4: nook: seen from 26.8% of the floor (25.5% counting distance), from 2 start(s) 20 m or more away; midway to the middle of the map; 33 m by the way to the nearest start
    { -11712,   7488, 154,  548, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1,  6, 3, 181 },  //  5: room: seen from 15.4% of the floor (14.7% counting distance), from 1 start(s) 20 m or more away; small room (6 m2, 2 openings); midway to the middle of the map; 25 m by the way to the nearest start
    {  -6720,  12864, 403,  504, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  6, 8, 243 },  //  6: corridor: seen from 20.2% of the floor (20.2% counting distance), from 1 start(s) 20 m or more away; corridor; near the middle of the map; 21 m by the way to the nearest start
    {  -6720,  10944, 403,  507, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  6, 8, 230 },  //  7: corridor: seen from 19.4% of the floor (19.4% counting distance), from 1 start(s) 20 m or more away; corridor; near the middle of the map; 26 m by the way to the nearest start
    {  -6720,   9024, 403,  509, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY | SVS_BIG, 1,  6, 8, 225 },  //  8: corridor, cover: seen from 19.0% of the floor (18.8% counting distance), from 1 start(s) 20 m or more away; corridor; behind a prop; midway to the middle of the map; 31 m by the way to the nearest start
    {  11328,  25920, 260,  745, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  0, 8, 151 },  //  9: nook: seen from 13.2% of the floor (13.1% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 17 m by the way to the nearest start
    {   9792,  25920, 260,  675, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  0, 8,  91 },  // 10: nook: seen from 8.9% of the floor (8.9% counting distance), from no start; near the middle of the map; 15 m by the way to the nearest start
    {   9792,  27456, 260,  733, SVSPOT_NOOK,     SVS_WALK | SVS_FLY | SVS_BIG, 1,  0, 8, 179 },  // 11: nook: seen from 16.3% of the floor (16.3% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 11 m by the way to the nearest start
    {   3264,  33216, 178,  708, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1,  1, 8,  55 },  // 12: room: seen from 3.9% of the floor (3.9% counting distance), from 1 start(s) 20 m or more away; small room (32 m2, 3 openings); near the middle of the map; 4 m by the way to the nearest start
    {  -4800,  30528, 321, 1536, SVSPOT_LEDGE,    SVS_FLY,                      1,  2, 6,  36 },  // 13: ledge, door, dead end: seen from 3.3% of the floor (3.3% counting distance), from 1 start(s) 20 m or more away; by the door to sector 320; dead end, one way out; up where only flyers come in; near the middle of the map; 12 m by the way to the nearest start
    {  -6336,  30144, 322, 1222, SVSPOT_LEDGE,    SVS_FLY,                      2,  2, 8,  23 },  // 14: ledge: seen from 3.1% of the floor (3.1% counting distance), from no start; up where only flyers come in; near the middle of the map; 7 m by the way to the nearest start
    {  -5184,  28992, 322, 1056, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           2,  2, 8,  22 },  // 15: cover: seen from 3.1% of the floor (3.1% counting distance), from no start; behind a prop; near the middle of the map; 9 m by the way to the nearest start
    {  -7104,  27840, 318, 1070, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  3, 5,  32 },  // 16: corridor, room: seen from 2.8% of the floor (2.8% counting distance), from 1 start(s) 20 m or more away; small room (13 m2, 3 openings); corridor; near the middle of the map; 6 m by the way to the nearest start
    {  -8640,  28224, 322, 1835, SVSPOT_WINDOW,   SVS_WALK | SVS_FLY,           2,  3, 8,  27 },  // 17: window: seen from 2.6% of the floor (2.6% counting distance), from 1 start(s) 20 m or more away; behind a window or sill; near the middle of the map; 1 m by the way to the nearest start
    {  -7488,  25920, 298,  105, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  3, 8,  96 },  // 18: nook: seen from 4.4% of the floor (4.4% counting distance), from 1 start(s) 20 m or more away; near the middle of the map; 3 m by the way to the nearest start
    {  -8640,  24768, 296, 1368, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  4, 8, 100 },  // 19: cover: seen from 5.8% of the floor (5.8% counting distance), from no start; behind a prop; near the middle of the map; 9 m by the way to the nearest start
    { -10560,  24384, 296, 1579, SVSPOT_COVER,    SVS_WALK | SVS_FLY | SVS_BIG, 1,  4, 8,  78 },  // 20: cover: seen from 4.7% of the floor (4.7% counting distance), from 1 start(s) 20 m or more away; behind a prop; near the middle of the map; 7 m by the way to the nearest start
    {  -9024,  22848, 296, 1231, SVSPOT_COVER,    SVS_WALK | SVS_FLY | SVS_BIG, 1,  5, 8, 115 },  // 21: cover: seen from 6.2% of the floor (6.2% counting distance), from 1 start(s) 20 m or more away; behind a prop; near the middle of the map; 4 m by the way to the nearest start
    {  -4800,  22848, 291,  688, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           2,  6, 3,  13 },  // 22: door, dead end, cover: seen from 0.7% of the floor (0.7% counting distance), from no start; by the door to sector 292; dead end, one way out; behind a prop; near the middle of the map; 11 m by the way to the nearest start
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedGunCrazy[] = { 130, 154, 155, 173, 174, 177, 182, 258, 259, 260, 261, 262, 278, 302, 306, 307 };

static SvSpotMap_t const s_spotMapGunCrazy = { 1, 432, 2782, s_spotsGunCrazy, (int16_t)ARRAY_SIZE(s_spotsGunCrazy), s_exposedGunCrazy, (int16_t)ARRAY_SIZE(s_exposedGunCrazy) };
