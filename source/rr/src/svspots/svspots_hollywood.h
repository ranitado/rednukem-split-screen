// Hollywood Holocaust (level 0): Survival spawn spots. Format and rules: svspots.h.
// Curated by hand from sv_spotcheck's measure of a probe on every metre of the arena's rooms, then checked
// with screenshots from each spot and from the street points that see it best (sv_spotshow).
// The arena is the street round the cinema, open from end to end, the back alley, and inside the cinema its lobbies,
// its hall, the corridor behind the hall and the restrooms. No spot is on the street (it is seen from 30-52 % of the
// map): the rooms behind the west building's window (walkers only: they come out the way players get in, over the
// awning and the car), the cinema's upstairs corridors and its secret room, the rooms above the alley, the drinks
// lobby and the corridor from it down the ramp to the hall's back corners, and the restrooms off the drinks lobby.
// The cinema and the alley rooms are 20 m or more from the street's north arm (sector 241), so squads still have
// spots when the players stand there.
// Zones are room groups, so a wave's squads come from different parts of the map:
//    0: west building, rooms north of the window
//    1: west building, rooms south of the window
//    2: cinema upstairs, the corridors
//    3: cinema upstairs, the secret room
//    4: rooms above the alley, north
//    5: rooms above the alley, south
//    6: rooms above the alley, east
//    7: cinema drinks lobby
//    8: cinema corridor, the ramp
//    9: cinema corridor behind the hall
//   10: cinema hall, the alcoves at its back corners
//   11: cinema restrooms (open in Survival only), the far end of the room with the sinks
// The exposure column is sv_spotcheck's: edit the list by hand, then run sv_spotcheck on the map and keep
// that column up to date.

#pragma once

static SvSpotDef_t const s_spotsHollywood[] = {
    //   x       y   sect  ang  kind             classes                    cover zone cap exposure
    { -33673, -18627, 153,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  0, 4,  23 },  //  0: room: west building, rooms north of the window, sector 153; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -34076, -19741, 150,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  0, 3,  23 },  //  1: room: west building, rooms north of the window, sector 150; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -35017, -19472, 151,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  0, 3,  23 },  //  2: room: west building, rooms north of the window, sector 151; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -32585, -18179, 152,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  0, 3,  27 },  //  3: room: west building, rooms north of the window, sector 152; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -32815, -19056, 153,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  0, 4,  27 },  //  4: room: west building, rooms north of the window, sector 153; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -31241, -15568, 146,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  1, 4,  20 },  //  5: room: west building, rooms south of the window, sector 146; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -31241, -14378, 154,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  1, 3,  23 },  //  6: room: west building, rooms south of the window, sector 154; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -30383, -15146, 155,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  1, 3,  23 },  //  7: room: west building, rooms south of the window, sector 155; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -30812, -16426, 146,   -1, SVSPOT_ROOM,     SVS_WALK,                     2,  1, 4,  27 },  //  8: room: west building, rooms south of the window, sector 146; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -31196, -18320, 156,   -1, SVSPOT_ROOM,     SVS_WALK,                     1,  1, 4,  34 },  //  9: room: west building, rooms south of the window, sector 156; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -30767, -17462, 156,   -1, SVSPOT_ROOM,     SVS_WALK,                     1,  1, 4,  34 },  // 10: room: west building, rooms south of the window, sector 156; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -29804, -17056, 144,   -1, SVSPOT_DOOR,     SVS_WALK,                     1,  1, 2,  34 },  // 11: door: west building, rooms south of the window, sector 144; walkers only; behind the west building's window; no point of the 4 m floor grid sees it
    { -20214, -20285, 189,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  2, 2,  13 },  // 12: corridor: cinema upstairs, the corridors, sector 189; walkers and flyers; upstairs over the cinema entrance; no point of the 4 m floor grid sees it
    { -21804, -17312, 194,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  2, 2,  13 },  // 13: corridor: cinema upstairs, the corridors, sector 194; walkers and flyers; upstairs over the cinema entrance; no point of the 4 m floor grid sees it
    { -21804, -18720, 187,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  2, 2,  17 },  // 14: corridor: cinema upstairs, the corridors, sector 187; walkers and flyers; upstairs over the cinema entrance; no point of the 4 m floor grid sees it
    { -21366, -20970, 188,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  2, 2,  17 },  // 15: corridor: cinema upstairs, the corridors, sector 188; walkers and flyers; upstairs over the cinema entrance; no point of the 4 m floor grid sees it
    { -20396, -21024, 190,   -1, SVSPOT_CORRIDOR, SVS_FLY,                      2,  2, 2,  20 },  // 16: corridor: cinema upstairs, the corridors, sector 190; flyers only; upstairs over the cinema entrance; no point of the 4 m floor grid sees it
    { -20528, -16197, 193,   -1, SVSPOT_SECRET,   SVS_WALK | SVS_FLY,           2,  3, 6,  23 },  // 17: secret: cinema upstairs, the secret room, sector 193; walkers and flyers; the cinema's secret room; no point of the 4 m floor grid sees it
    { -20528, -17771, 193,   -1, SVSPOT_SECRET,   SVS_WALK | SVS_FLY,           2,  3, 6,  23 },  // 18: secret: cinema upstairs, the secret room, sector 193; walkers and flyers; the cinema's secret room; no point of the 4 m floor grid sees it
    { -21129, -10474, 172,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  4, 3,  13 },  // 19: room: rooms above the alley, north, sector 172; walkers and flyers; above the alley; no point of the 4 m floor grid sees it
    { -21129,  -8464, 171,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  4, 4,  17 },  // 20: room: rooms above the alley, north, sector 171; walkers and flyers; above the alley; no point of the 4 m floor grid sees it
    { -21129,  -9616, 172,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  4, 3,  17 },  // 21: room: rooms above the alley, north, sector 172; walkers and flyers; above the alley; no point of the 4 m floor grid sees it
    { -21129,  -7606, 171,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  4, 4,  23 },  // 22: room: rooms above the alley, north, sector 171; walkers and flyers; above the alley; seen from 1 grid point, up to 12 m away; none 20 m or more away
    { -21129,  -5738, 127,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  5, 2,  27 },  // 23: room: rooms above the alley, south, sector 127; walkers and flyers; above the alley; seen from 2 grid points, up to 11 m away; none 20 m or more away
    { -20598,  -6333, 274,   -1, SVSPOT_WINDOW,   SVS_WALK | SVS_FLY,           1,  5, 2,  64 },  // 24: window: rooms above the alley, south, sector 274; walkers and flyers; above the alley; seen from 9 grid points, up to 10 m away; none 20 m or more away
    { -14710,  -6333,  93,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  6, 2,  13 },  // 25: room: rooms above the alley, east, sector 93; walkers and flyers; above the alley; no point of the 4 m floor grid sees it
    { -15805,  -6333,  92,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1,  6, 3,  34 },  // 26: room: rooms above the alley, east, sector 92; walkers and flyers; above the alley; seen from 5 grid points, up to 26 m away
    { -16841,  -6333, 114,   -1, SVSPOT_WINDOW,   SVS_WALK | SVS_FLY,           1,  6, 4,  61 },  // 27: window: rooms above the alley, east, sector 114; walkers and flyers; above the alley; seen from 8 grid points, up to 20 m away
    { -16841,  -5475, 114,   -1, SVSPOT_WINDOW,   SVS_WALK | SVS_FLY,           1,  6, 4,  68 },  // 28: window: rooms above the alley, east, sector 114; walkers and flyers; above the alley; seen from 12 grid points, up to 31 m away
    { -12828, -21437, 227,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  7, 3,  13 },  // 29: room: cinema drinks lobby, sector 227; walkers and flyers; inside the cinema; seen from 2 grid points, up to 6 m away; none 20 m or more away
    { -16410, -20294, 234,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  7, 6,  23 },  // 30: room: cinema drinks lobby, sector 234; walkers and flyers; inside the cinema; seen from 6 grid points, up to 13 m away; none 20 m or more away
    { -16410, -18862, 234,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2,  7, 6,  23 },  // 31: room: cinema drinks lobby, sector 234; walkers and flyers; inside the cinema; seen from 5 grid points, up to 17 m away; none 20 m or more away
    { -17126, -19578, 234,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           1,  7, 6,  37 },  // 32: room: cinema drinks lobby, sector 234; walkers and flyers; inside the cinema; seen from 7 grid points, up to 16 m away; none 20 m or more away
    { -13852, -21181,  65,   -1, SVSPOT_NOOK,     SVS_WALK | SVS_FLY,           1,  7, 3,  37 },  // 33: nook: cinema drinks lobby, sector 65; walkers and flyers; inside the cinema; seen from 3 grid points, up to 9 m away; none 20 m or more away
    { -13852, -18877,  77,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  8, 4,  27 },  // 34: corridor: cinema corridor, the ramp, sector 77; walkers and flyers; inside the cinema; seen from 2 grid points, up to 5 m away; none 20 m or more away
    { -13852, -20157,  76,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  8, 4,  27 },  // 35: corridor: cinema corridor, the ramp, sector 76; walkers and flyers; inside the cinema; seen from 2 grid points, up to 2 m away; none 20 m or more away
    { -12745, -17213,  84,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           2,  9, 2,  23 },  // 36: corridor: cinema corridor behind the hall, sector 84; walkers and flyers; inside the cinema; seen from 1 grid point, up to 2 m away; none 20 m or more away
    { -15478, -17213,  83,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  9, 2,  30 },  // 37: corridor: cinema corridor behind the hall, sector 83; walkers and flyers; inside the cinema; seen from 2 grid points, up to 7 m away; none 20 m or more away
    { -13762, -17258,  10,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  9, 3,  37 },  // 38: corridor: cinema corridor behind the hall, sector 10; walkers and flyers; inside the cinema; seen from 2 grid points, up to 9 m away; none 20 m or more away
    { -14281, -17642,  13,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  9, 2,  41 },  // 39: corridor: cinema corridor behind the hall, sector 13; walkers and flyers; inside the cinema; seen from 3 grid points, up to 8 m away; none 20 m or more away
    { -13852, -18026,   1,   -1, SVSPOT_CORRIDOR, SVS_WALK | SVS_FLY,           1,  9, 2,  44 },  // 40: corridor: cinema corridor behind the hall, sector 1; walkers and flyers; inside the cinema; seen from 4 grid points, up to 8 m away; none 20 m or more away
    { -11977, -17213, 230,   -1, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           1, 10, 3, 105 },  // 41: door: cinema hall, the alcoves at its back corners, sector 230; walkers and flyers; door mouth at the back of the hall; seen from 17 grid points, up to 25 m away
    { -16073, -16784, 231,   -1, SVSPOT_DOOR,     SVS_WALK | SVS_FLY,           1, 10, 3, 105 },  // 42: door: cinema hall, the alcoves at its back corners, sector 231; walkers and flyers; door mouth at the back of the hall; seen from 18 grid points, up to 23 m away
    {  -3850, -27550, 364,   -1, SVSPOT_ROOM,     SVS_WALK | SVS_FLY,           2, 11, 3,  33 },  // 43: room: cinema restrooms, the far end of the room with the sinks, where it turns into the aisle, sector 364; walkers and flyers; down the corridor from the drinks lobby; seen from 10 of sv_spotcheck's eye points, the nearest 3 m away; none 20 m or more away
};

// Sectors whose automatic spawn point is never used: open ground much of the map sees (sv_spotcheck's exposedsuggest).
static int16_t const s_exposedHollywood[] = { 122, 139, 140, 162, 163, 164, 165, 198, 200, 201, 228, 241, 245, 273, 279, 281, 282, 283, 352, 354, 355, 356, 391 };

static SvSpotMap_t const s_spotMapHollywood = { 0, 392, 2473, s_spotsHollywood, (int16_t)ARRAY_SIZE(s_spotsHollywood), s_exposedHollywood, (int16_t)ARRAY_SIZE(s_exposedHollywood) };
