// Piracy (level 31): Survival spawn spots. Format and rules: svspots.h.
// Curated by hand: points measured off the sector lines (a point lying on a sector's edge reads as unseen
// to cansee, so the grid scan's 0 % there was often false), then checked with screenshots from each spot
// and from the places that see it best. Zones are areas of the map, not octants: 0 west ship stern,
// 1 east building, 2 its south wing, 3 north channel room, 4 south channel room, 5 hut stairwell, 6 hut.
// No flyer spots: flyers can't reach the rooms (doors and transporters), and every place they can reach is
// seen from 7 % or more of the map with nothing to hide behind, so they use the automatic spots.
// The exposure column is sv_spotcheck's: edit the list by hand, then run sv_spotcheck on the map and keep
// that column up to date.

#pragma once

static SvSpotDef_t const s_spotsPiracy[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -59315,  -9547,  50, 1856, SVSPOT_CORRIDOR, SVS_WALK,                    2,  0, 3,  20 },  //  0: west ship, stern: the walkway along the north side of the stern cabin
    { -59827, -10059,  50,   -1, SVSPOT_DEADEND,  SVS_WALK,                    2,  0, 4,  16 },  //  1: west ship, stern: the far end behind the cabin, one way round each side
    { -59315, -11083,  50, 1856, SVSPOT_CORRIDOR, SVS_WALK,                    2,  0, 3,  29 },  //  2: west ship, stern: the walkway along the south side of the stern cabin
    {   6989,   6325,  39, 1345, SVSPOT_DOOR,     SVS_WALK,                    2,  1, 3,  16 },  //  3: east building: just inside the door from the dock (sector 38)
    {   7757,   7093,  12,   -1, SVSPOT_ROOM,     SVS_WALK,                    2,  1, 4,  20 },  //  4: east building: the hall behind the entrance room, four ways out
    {   8525,   6325,   0, 1792, SVSPOT_CORRIDOR, SVS_WALK,                    2,  1, 3,  16 },  //  5: east building: the corridor towards the north-east rooms
    {   8781,   7861,  24,   -1, SVSPOT_CORRIDOR, SVS_WALK,                    1,  2, 3,  33 },  //  6: east building, south wing: the corridor by the metal doors
    {   9549,   7349,  22,   -1, SVSPOT_ROOM,     SVS_WALK,                    1,  2, 4,  37 },  //  7: east building, south wing: the back room
    {   6477,  10677,  60,  512, SVSPOT_PAD,      SVS_WALK,                    2,  3, 3,  12 },  //  8: north channel room: back wall, east end, beside the pad from the north-west ship
    {   5709,  10677,  60,  512, SVSPOT_PAD,      SVS_WALK,                    1,  3, 3,  37 },  //  9: north channel room: back wall, west end, beside the pad from the hut
    {   6477,  14005,  59, 1536, SVSPOT_PAD,      SVS_WALK,                    2,  4, 3,  12 },  // 10: south channel room: back wall, beside the pad from the east building
    {   5709,  14005,  59, 1536, SVSPOT_PAD,      SVS_WALK,                    2,  4, 3,  12 },  // 11: south channel room: back wall, beside the pad from the west ship
    {   4429,  18357,  66,   -1, SVSPOT_DOOR,     SVS_WALK,                    2,  5, 3,  12 },  // 12: hut stairwell, top landing: just inside the door to the south boardwalk
    {   4357,  17245,  68,   -1, SVSPOT_CORRIDOR, SVS_WALK,                    2,  5, 2,  12 },  // 13: hut stairwell: on the stairs down to the hut
    {   6733,  16565,  73,   -1, SVSPOT_ROOM,     SVS_WALK,                    3,  6, 4,   4 },  // 14: hut: the east end, by the pad to the north channel room
    {   5197,  16309,  73,   -1, SVSPOT_ROOM,     SVS_WALK,                    1,  6, 3,  33 },  // 15: hut: the west end, at the foot of the stairs
    {   7429,  15133,  19,   -1, SVSPOT_ROOM,     SVS_WALK,                    3,  6, 2,   8 },  // 16: hut: the closet by the door to the east path
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees.
static int16_t const s_exposedPiracy[] = { 1, 40, 43, 45, 46, 50, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 90, 92, 94, 95, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 109, 111, 112, 113, 114, 115, 116, 117, 118, 138 };

static SvSpotMap_t const s_spotMapPiracy = { 31, 139, 951, s_spotsPiracy, (int16_t)ARRAY_SIZE(s_spotsPiracy), s_exposedPiracy, (int16_t)ARRAY_SIZE(s_exposedPiracy) };
