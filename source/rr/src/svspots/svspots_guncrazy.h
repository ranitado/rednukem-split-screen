// Gun Crazy (level 1): Survival spawn spots. Format and rules: svspots.h.
// Curated by hand from sv_spotcheck's measure of a probe on every metre of the arena's rooms, then checked
// with screenshots from each spot and from the street points that see it best (sv_spotshow).
// The arena is the L of street round the Duke Burger, open from end to end (every street point is seen
// from 8-60 % of the map), and the roofs are as open or can't be left, so every spot is inside the Duke
// Burger: the kitchen (flyers only: walkers can't get out of it), the restrooms, the dining room behind its
// tables, plants and booths, and behind the counter. Two of the starts are in the Duke Burger, and the 8 m
// rule leaves its front room and the room by the kitchen without spots. For players who stay at the Duke
// Burger's entrance, where every spot inside it is too close or in sight, three spots stand in the dead-end
// pocket at the street's east end, about 50 m away round the corner (8-10 %, kept as corridors: the open
// ground nearer the Duke Burger is seen from it).
// Zones are room groups, so a wave's squads come from different parts of the map:
//    0: Duke Burger kitchen, west half
//    1: Duke Burger kitchen, east half
//    2: Duke Burger restrooms
//    3: Duke Burger dining room, north part
//    4: Duke Burger dining room, south part
//    5: Duke Burger counter
//    6: Duke Burger booths along the west wall
//    7: the street's east corner
// The exposure column is sv_spotcheck's: edit the list by hand, then run sv_spotcheck on the map and keep
// that column up to date.

#pragma once

static SvSpotDef_t const s_spotsGunCrazy[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    {  -8895,  29207, 265,   -1, SVSPOT_NOOK,     SVS_FLY,                      2,  0, 2,  13 },  //  0: nook: Duke Burger kitchen, west half, sector 265; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -7963,  29003, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      2,  0, 6,  23 },  //  1: room: Duke Burger kitchen, west half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -6800,  29808, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      2,  0, 6,  23 },  //  2: room: Duke Burger kitchen, west half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -8411,  28197, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      2,  0, 6,  23 },  //  3: room: Duke Burger kitchen, west half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -7605,  30435, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      1,  0, 6,  32 },  //  4: room: Duke Burger kitchen, west half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -4741,  29719, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      2,  1, 6,  13 },  //  5: room: Duke Burger kitchen, east half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -4383,  28645, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      1,  1, 6,  32 },  //  6: room: Duke Burger kitchen, east half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -5726,  29808, 322,   -1, SVSPOT_ROOM,     SVS_FLY,                      1,  1, 6,  36 },  //  7: room: Duke Burger kitchen, east half, sector 322; flyers only; hidden from outside the kitchen; no eye point 20 m or more away sees it
    {  -5225,  23095, 291,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           3,  2, 4,   0 },  //  8: room: Duke Burger restrooms, sector 291; walkers and flyers; seen from nowhere outside the restroom; no eye point 20 m or more away sees it
    {  -4155,  22881, 291,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           3,  2, 4,   4 },  //  9: room: Duke Burger restrooms, sector 291; walkers and flyers; seen from nowhere outside the restroom; no eye point 20 m or more away sees it
    {  -4680,  23100, 291,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  2, 4,  13 },  // 10: room: Duke Burger restrooms, sector 291; walkers and flyers; seen only through the restroom door, from 2 points 7-13 m away; no eye point 20 m or more away sees it
    {  -4897,  21555, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  3, 6,  82 },  // 11: cover: Duke Burger dining room, north part, sector 296; walkers and flyers; lines to it pass 9 big props; no eye point 20 m or more away sees it
    {  -7761,  23345, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY | SVS_BIG, 1,  3, 6,  97 },  // 12: cover: Duke Burger dining room, north part, sector 296; walkers and flyers; lines to it pass 4 big props; no eye point 20 m or more away sees it
    {  -5657,  22091, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  3, 6,  97 },  // 13: cover: Duke Burger dining room, north part, sector 296; walkers and flyers; lines to it pass 8 big props; no eye point 20 m or more away sees it
    { -11091,  24665, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  4, 6,  73 },  // 14: cover: Duke Burger dining room, south part, sector 296; walkers and flyers; lines to it pass 6 big props; no eye point 20 m or more away sees it
    {  -9947,  24951, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  4, 6,  91 },  // 15: cover: Duke Burger dining room, south part, sector 296; walkers and flyers; lines to it pass 5 big props; no eye point 20 m or more away sees it
    {  -8803,  24379, 296,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  4, 6,  96 },  // 16: cover: Duke Burger dining room, south part, sector 296; walkers and flyers; lines to it pass 5 big props; no eye point 20 m or more away sees it
    {  -4925,  22251, 281,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  5, 2,  64 },  // 17: cover: Duke Burger counter, sector 281; walkers and flyers; lines to it pass 6 big props; no eye point 20 m or more away sees it
    {  -6919,  21955, 303,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  5, 6, 112 },  // 18: cover: Duke Burger counter, sector 303; walkers and flyers; lines to it pass 9 big props; no eye point 20 m or more away sees it
    {  -6847,  22763, 287,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  5, 2, 112 },  // 19: cover: Duke Burger counter, sector 287; walkers and flyers; lines to it pass 8 big props; no eye point 20 m or more away sees it
    { -10625,  25011, 273,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  6, 2,  78 },  // 20: cover: Duke Burger booths along the west wall, sector 273; walkers and flyers; lines to it pass 7 big props; no eye point 20 m or more away sees it
    {  -9365,  24493, 284,   -1, SVSPOT_COVER,    SVS_WALK | SVS_FLY,           1,  6, 2, 115 },  // 21: cover: Duke Burger booths along the west wall, sector 284; walkers and flyers; lines to it pass 4 big props; no eye point 20 m or more away sees it
    {   9599,  25921, 260,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  7, 4,  78 },  // 22: corridor: the street's east corner, sector 260; walkers and flyers; the dead-end pocket north of the east street, round the corner from the Duke Burger
    {   9599,  26563, 260,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  7, 4,  87 },  // 23: corridor: the street's east corner, sector 260; walkers and flyers; the dead-end pocket north of the east street, round the corner from the Duke Burger
    {  10241,  25921, 260,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  7, 4, 100 },  // 24: corridor: the street's east corner, sector 260; walkers and flyers; the dead-end pocket north of the east street, round the corner from the Duke Burger
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees (sv_spotcheck's exposedsuggest).
static int16_t const s_exposedGunCrazy[] = { 130, 154, 155, 173, 174, 177, 182, 258, 259, 260, 261, 262, 278, 302, 306, 307 };

static SvSpotMap_t const s_spotMapGunCrazy = { 1, 432, 2782, s_spotsGunCrazy, (int16_t)ARRAY_SIZE(s_spotsGunCrazy), s_exposedGunCrazy, (int16_t)ARRAY_SIZE(s_exposedGunCrazy) };
