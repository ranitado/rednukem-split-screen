// Shaft (level 32): Survival spawn spots. Format and rules: svspots.h.
// Curated by hand: points measured off the sector lines (a point lying on a sector's edge reads as unseen
// to cansee), then checked with screenshots from each spot and from the places that see it best.
// Zones are areas of the map, not octants: 0 south hub, 1 east room, 2 west room, 3 bottom room (by
// transporter), 4 south-west room (by transporter), 5 north-east closet, 6-7 north-west rooms (flyers only),
// 8 middle tower (flyers only). Everything else is ramps and ledges round the open shaft, seen from 5-23 %
// of the map, or within 8 m of a good start.
// The exposure column is sv_spotcheck's: edit the list by hand, then run sv_spotcheck on the map and keep
// that column up to date.

#pragma once

static SvSpotDef_t const s_spotsShaft[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -13747,  -1867,  65,   -1, SVSPOT_DOOR,     SVS_WALK,                    2,  0, 3,  28 },  //  0: south hub: just inside the door to the west room
    {  -9907,  -1867,  65,   -1, SVSPOT_DOOR,     SVS_WALK,                    1,  0, 3,  32 },  //  1: south hub: just inside the door to the east room
    { -11699,    693,  65,   -1, SVSPOT_DOOR,     SVS_WALK,                    2,  0, 3,  28 },  //  2: south hub: the narrow end, just inside the door to the transporter room
    {  -8371,  -2123,  45,   -1, SVSPOT_DOOR,     SVS_WALK | SVS_FLY | SVS_BIG, 2,  1, 4,  14 },  //  3: east room: just inside the door from the south hub
    {  -5555,  -2123,  10,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY | SVS_BIG, 1,  1, 3,  37 },  //  4: east room: the corner where it turns north up the east passage
    { -15283,  -2123,  46,   -1, SVSPOT_DOOR,     SVS_WALK | SVS_FLY | SVS_BIG, 2,  2, 4,  23 },  //  5: west room: just inside the door from the south hub
    { -35251,  -2891,  91,   -1, SVSPOT_PAD,      SVS_WALK | SVS_BIG,          2,  3, 4,  14 },  //  6: bottom room: the alcove behind the block, beside the pad from the north-east rooms
    { -35251,  -8267,  91,   -1, SVSPOT_DEADEND,  SVS_WALK,                    1,  3, 3,  47 },  //  7: bottom room: the far end of the north passage, by the pool
    { -41907, -27467,  56,   -1, SVSPOT_PAD,      SVS_WALK,                    1,  4, 3,  42 },  //  8: south-west room: beside the pad from the south hub's transporter room
    { -43699, -28235,  56,   -1, SVSPOT_ROOM,     SVS_WALK,                    1,  4, 3,  42 },  //  9: south-west room: the far corner from the pad
    { -41395, -23883,  56,   -1, SVSPOT_ROOM,     SVS_WALK,                    1,  4, 3,  46 },  // 10: south-west room: the south end, past the pool
    {   3149, -27723,  97,   -1, SVSPOT_DEADEND,  SVS_WALK,                    3,  5, 1,   0 },  // 11: north-east: the closet at the end of the row of doors (room for one)
    { -19891, -24395,  63,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     3,  6, 3,   4 },  // 12: north-west rooms (flyers only): the west passage, near its south end
    { -19507, -26315,  63,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     3,  6, 4,   0 },  // 13: north-west rooms (flyers only): the north-west corner of the passage
    { -17203, -26315,  63,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     3,  6, 4,   0 },  // 14: north-west rooms (flyers only): the north passage, west half
    { -14899, -26315,  63,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     3,  7, 4,   0 },  // 15: north-west rooms (flyers only): the north passage, east half
    { -13363, -26315,  63,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     2,  7, 3,  14 },  // 16: north-west rooms (flyers only): the north-east corner of the passage
    { -12979, -24011,  21,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     3,  7, 3,   9 },  // 17: north-west rooms (flyers only): the east passage
    { -17203, -22475,  23,   -1, SVSPOT_CORRIDOR, SVS_FLY,                     1,  6, 3,  32 },  // 18: north-west rooms (flyers only): the way out to the ledge over the shaft
    { -10675, -10955,   1,   -1, SVSPOT_ROOM,     SVS_FLY,                     2,  8, 3,  14 },  // 19: middle tower (flyers only): the south-east room, its inner corner
    { -13747, -14411,   3,   -1, SVSPOT_ROOM,     SVS_FLY,                     2,  8, 3,  28 },  // 20: middle tower (flyers only): the north-west room
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedShaft[] = { 6, 8, 9, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 68 };

static SvSpotMap_t const s_spotMapShaft = { 32, 99, 735, s_spotsShaft, (int16_t)ARRAY_SIZE(s_spotsShaft), s_exposedShaft, (int16_t)ARRAY_SIZE(s_exposedShaft) };
