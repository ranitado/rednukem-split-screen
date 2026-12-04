// Survival reach test aids (included at the end of survival.cpp; SV_REACH_TEST 0 leaves them out).
//
// How well do the enemies get to a player on a ledge, a roof, a crate, in a secret room or a
// narrow spot? These commands find such places and measure it:
//
// sv_reachmap [file]                    every place a player can get to (walking, jumping or with a
//                                       jetpack) that Survival's walkers can't, grouped in regions,
//                                       with why (step, low ceiling, narrow opening, things in the
//                                       way) and whether flyers can: in the log, and per sector in
//                                       the file (svreach.txt)
// sv_reachpark <player> <sector> [x y]  puts that player in that sector (at its roomiest point, or
//                                       at x y; sector -1: where they stand) and holds them there
//                                       (1000 health every tic); "off" lets go
// sv_reachwatch <player>                from now on, what every enemy does about that player
// sv_reachreport [label]                prints it by kind of enemy (and starts over)

#if SV_REACH_TEST

static uint8_t s_reachClass[SV_CLASSES][MAXSECTORS];  // sv_reachmap: an enemy of this class can get here from a spawn point
static int8_t  s_reachPlayer[MAXSECTORS];             // the climb a player needs to get here (0-3), -1: never

static int32_t s_reachParkPlayer = -1;
static vec3_t  s_reachParkPos;
static int32_t s_reachParkSect = -1;
static int32_t s_reachParkAng;
static int32_t s_reachKnocked;   // times the parked player was pushed off the spot (put back)

static int32_t s_reachWatch = -1;
static int32_t s_reachSince;     // tic the watch (or the last report) started
static int32_t s_reachHintTic;   // first tic the corner said "THEY CAN'T REACH YOU HERE" (or the water hint), -1: never

// (The class of the jumpers, before them the unused wide one; the jump parts only with jumps.)
#ifdef SV_JUMP_RISE
#define SV_REACH_JUMPERS SV_CLASS_JUMP
#define SV_REACH_JUMPTIC(e) ((e).jumpTic)
#else
#define SV_REACH_JUMPERS SV_CLASS_WIDE
#define SV_REACH_JUMPTIC(e) 0
#endif

struct SvReachRec_t
{
    int16_t sprite;
    uint8_t kind, cls;
    int32_t spawnTic;
    int32_t firstTic;    // when the watch first saw it
    int32_t lastPlace;   // e.placeTic: a change is a relocation
    int32_t relocs;
    int32_t aliveTics;
    int32_t reachTic;    // first tic it was right there (-1: never)
    int32_t onTic;       // first tic a walker stood on the player's floor there (within 0.5 m of their feet), a flyer as reachTic
    int32_t minD2, minD3;
    int32_t belowTics;   // within 6 m sideways, more than 2 m below the player's feet
    int32_t sightTics;   // it had a line of sight to the player (checked every 4 tics)
    int32_t noPathTics;  // Survival found no way to any player for it
    int32_t airTics;     // a walker off the ground (a jump or a jetpack)
    int32_t maxRise;     // how far its feet rose above where the watch first saw them
    int32_t startZ;
    int32_t volleys, hits, damage;
    int32_t lastShotTic;
    int32_t jumps;       // jumps up a ledge on its way (Sv_JumpUpLedge)
    int32_t lastJumpTic;
};

#define SV_REACH_MAX_RECS 2048
static SvReachRec_t s_reachRec[SV_REACH_MAX_RECS];
static int32_t      s_reachRecCount;
static int16_t      s_reachRecOf[MAXSPRITES];
static int32_t      s_reachFirstHit = -1;  // the first hit on the watched player since the last report

static inline int32_t Sv_ReachIsLift(int32_t const lotag)
{
    switch (lotag & 0xff)
    {
        case ST_15_WARP_ELEVATOR:
        case ST_16_PLATFORM_DOWN:
        case ST_17_PLATFORM_UP:
        case ST_18_ELEVATOR_DOWN:
        case ST_19_ELEVATOR_UP:
            return 1;
    }
    return 0;
}

// The climb a player needs to go from fromSect through its red wall w: 0 a walk (step 20<<8), 1 a
// bot's jump (40<<8), 2 a player's jump (about 21406: the jump plus the step, see ARENA_SPEC), 3 a
// jetpack; -1: no way (the bots' rules, DukeMatch's Nav_EdgePassable).
static int32_t Sv_ReachPlayerStep(int32_t const fromSect, int32_t const w)
{
    walltype const *const wl = &wall[w];
    int32_t const toSect = wl->nextsector;
    if ((unsigned)toSect >= (unsigned)numsectors || (wl->cstat & 1) || !Arena_SectorAllowed(toSect))
        return -1;
    int32_t const len = FindDistance2D(wall[wl->point2].x - wl->x, wall[wl->point2].y - wl->y);
    if (len < 96)
        return -1;
    if (len < 340)
    {
        int32_t const prev = Sv_PrevWall(fromSect, w);
        if (wall[prev].nextsector < 0 && wall[wl->point2].nextsector < 0)
            return -1;
    }
    int32_t const toLotag = sector[toSect].lotag, fromLotag = sector[fromSect].lotag;
    if ((toLotag == ST_2_UNDERWATER) != (fromLotag == ST_2_UNDERWATER))
        return -1;
    vec2_t const mid = Sv_WallMid(w);
    int32_t const fromFloor = getflorzofslope(fromSect, mid.x, mid.y), fromCeil = getceilzofslope(fromSect, mid.x, mid.y);
    int32_t const toFloor = getflorzofslope(toSect, mid.x, mid.y), toCeil = getceilzofslope(toSect, mid.x, mid.y);
    int32_t const gap = min(fromFloor, toFloor) - max(fromCeil, toCeil);
    int32_t const lift = Sv_ReachIsLift(toLotag) || Sv_ReachIsLift(fromLotag);
    if (gap < (26 << 8))
    {
        if (Sv_IsDoorLotag(toLotag) || lift)
            return 0;
        return -1;
    }
    int32_t const up = fromFloor - toFloor;
    if (up <= (20 << 8) || lift)
        return 0;
    if (up <= (40 << 8))
        return 1;
    if (up <= 21406)
        return 2;
    return 3;
}

static void Sv_ReachPlayerFlood(int32_t const jetpack)
{
    static int16_t queue[MAXSECTORS];
    static uint8_t seen[MAXSECTORS];
    for (int32_t i = 0; i < MAXSECTORS; ++i)
        s_reachPlayer[i] = -1;
    for (int32_t level = 0; level <= (jetpack ? 3 : 2); ++level)
    {
        Bmemset(seen, 0, sizeof(seen));
        int32_t head = 0, tail = 0;
        for (int32_t k = 0; k < g_playerSpawnCnt; ++k)
        {
            int32_t const sect = g_playerSpawnPoints[k].sect;
            if ((unsigned)sect < (unsigned)numsectors && !seen[sect] && Arena_SectorAllowed(sect))
                seen[sect] = 1, queue[tail++] = (int16_t)sect;
        }
        while (head < tail)
        {
            int32_t const sect = queue[head++];
            if (s_reachPlayer[sect] < 0)
                s_reachPlayer[sect] = (int8_t)level;
            for (int32_t w = sector[sect].wallptr, end = w + sector[sect].wallnum; w < end; ++w)
            {
                int32_t const next = wall[w].nextsector;
                if ((unsigned)next >= (unsigned)numsectors || seen[next])
                    continue;
                int32_t const step = Sv_ReachPlayerStep(sect, w);
                if (step < 0 || step > level)
                    continue;
                seen[next] = 1;
                queue[tail++] = (int16_t)next;
            }
            int32_t const dest = s_teleDest[sect];
            if (dest >= 0 && !seen[dest])
                seen[dest] = 1, queue[tail++] = (int16_t)dest;
        }
    }
}

// Every sector an enemy of this class can get to from a spawn point that fits it (Survival's own
// rules, Sv_EdgePassable, and the transporters walkers take).
static void Sv_ReachClassFlood(int32_t const cls)
{
    static int16_t queue[MAXSECTORS];
    uint8_t *const r = s_reachClass[cls];
    Bmemset(r, 0, MAXSECTORS);
    int32_t head = 0, tail = 0;
    for (int32_t c = 0; c < s_candCount; ++c)
        if (Sv_CandidateFits(s_cand[c], cls) && !r[s_cand[c].sect])
            r[s_cand[c].sect] = 1, queue[tail++] = s_cand[c].sect;
    while (head < tail)
    {
        int32_t const sect = queue[head++];
        for (int32_t w = sector[sect].wallptr, end = w + sector[sect].wallnum; w < end; ++w)
        {
            int32_t const next = wall[w].nextsector;
            int32_t pen;
            if ((unsigned)next >= (unsigned)numsectors || r[next] || !Sv_EdgePassable(cls, sect, w, &pen))
                continue;
            r[next] = 1;
            queue[tail++] = (int16_t)next;
        }
        int32_t const dest = s_teleDest[sect];
        if (cls != SV_CLASS_FLY && dest >= 0 && !r[dest])
            r[dest] = 1, queue[tail++] = (int16_t)dest;
    }
}

enum
{
    SV_RWHY_STEP,      // a step up too high for it
    SV_RWHY_LOW,       // the ceiling too low for it
    SV_RWHY_NARROW,    // an opening too narrow
    SV_RWHY_THINGS,    // posts, crates or other things in the way
    SV_RWHY_WALL,      // a blocking wall (railing, invisible wall)
    SV_RWHY_WATER,
    SV_RWHY_OTHER,
    SV_RWHY_COUNT
};
static char const *const s_reachWhyName[SV_RWHY_COUNT] = { "step", "low ceiling", "narrow", "things in the way", "blocking wall", "water", "other" };

// Why can't a walker of this class go from fromSect through its red wall w (Sv_EdgePassable's
// rules in its order)? *pClimb: the step up there.
static int32_t Sv_ReachWhy(int32_t const cls, int32_t const fromSect, int32_t const w, int32_t *const pClimb)
{
    walltype const *const wl = &wall[w];
    int32_t const toSect = wl->nextsector;
    SvClassInfo_t const &ci = s_classInfo[cls];
    vec2_t const mid = Sv_WallMid(w);
    int32_t const fromFloor = getflorzofslope(fromSect, mid.x, mid.y);
    int32_t const toFloor = getflorzofslope(toSect, mid.x, mid.y), toCeil = getceilzofslope(toSect, mid.x, mid.y);
    *pClimb = fromFloor - toFloor;
    if (wl->cstat & 1)
        return SV_RWHY_WALL;
    if (sector[toSect].lotag == ST_2_UNDERWATER || sector[fromSect].lotag == ST_2_UNDERWATER || sector[toSect].lotag == ST_1_ABOVE_WATER)
        return SV_RWHY_WATER;
    if (!Sv_IsDoorLotag(sector[toSect].lotag) && !Sv_IsDoorLotag(sector[fromSect].lotag))
    {
        int32_t const len = FindDistance2D(wall[wl->point2].x - wl->x, wall[wl->point2].y - wl->y);
        if (len < 2 * ci.radius + 48 && wall[Sv_PrevWall(fromSect, w)].nextsector < 0 && wall[wl->point2].nextsector < 0)
            return SV_RWHY_NARROW;
    }
    int32_t const midZ = fromFloor - ci.halfH;
    if (toFloor < midZ + 1024 + 256)
        return SV_RWHY_STEP;
    if (toCeil > midZ - 1024 - 256 || toFloor - toCeil < ci.halfH + 1024 + 256)
        return SV_RWHY_LOW;
    if (Sv_OpeningBlocked(cls, fromSect, w))
        return SV_RWHY_THINGS;
    return SV_RWHY_OTHER;
}

static int32_t Sv_ReachSectorArea(int32_t const sectNum)
{
    int64_t a = 0;
    for (int32_t w = sector[sectNum].wallptr, end = w + sector[sectNum].wallnum; w < end; ++w)
        a += (int64_t)wall[w].x * wall[wall[w].point2].y - (int64_t)wall[wall[w].point2].x * wall[w].y;
    a = klabs(a) / 2;
    return (int32_t)(a / ((int64_t)SV_METER * SV_METER));  // m²
}

// The roomiest point of a sector (a 16 x 16 grid over its box): where a player is put.
static vec2_t Sv_ReachRoomyPoint(int32_t const sectNum, int32_t *const pClear)
{
    int32_t x0 = INT32_MAX, y0 = INT32_MAX, x1 = INT32_MIN, y1 = INT32_MIN;
    for (int32_t w = sector[sectNum].wallptr, end = w + sector[sectNum].wallnum; w < end; ++w)
        x0 = min<int32_t>(x0, wall[w].x), y0 = min<int32_t>(y0, wall[w].y), x1 = max<int32_t>(x1, wall[w].x), y1 = max<int32_t>(y1, wall[w].y);
    vec2_t best = { (x0 + x1) / 2, (y0 + y1) / 2 };
    int32_t bestClear = -1;
    for (int32_t i = 0; i < 16; ++i)
        for (int32_t j = 0; j < 16; ++j)
        {
            int32_t const x = x0 + (x1 - x0) * (2 * i + 1) / 32, y = y0 + (y1 - y0) * (2 * j + 1) / 32;
            if (inside(x, y, sectNum) != 1)
                continue;
            int32_t const c = Sv_Clearance(sectNum, x, y);
            if (c > bestClear)
                bestClear = c, best = { x, y };
        }
    if (pClear)
        *pClear = bestClear;
    return best;
}

// The highest point of a sloped floor (the top row of a stand) with room for a player.
static vec2_t Sv_ReachTopPoint(int32_t const sectNum, int32_t *const pClear)
{
    int32_t x0 = INT32_MAX, y0 = INT32_MAX, x1 = INT32_MIN, y1 = INT32_MIN;
    for (int32_t w = sector[sectNum].wallptr, end = w + sector[sectNum].wallnum; w < end; ++w)
        x0 = min<int32_t>(x0, wall[w].x), y0 = min<int32_t>(y0, wall[w].y), x1 = max<int32_t>(x1, wall[w].x), y1 = max<int32_t>(y1, wall[w].y);
    vec2_t best = Sv_ReachRoomyPoint(sectNum, pClear);
    int32_t bestZ = INT32_MAX;
    for (int32_t i = 0; i < 32; ++i)
        for (int32_t j = 0; j < 32; ++j)
        {
            int32_t const x = x0 + (x1 - x0) * (2 * i + 1) / 64, y = y0 + (y1 - y0) * (2 * j + 1) / 64;
            if (inside(x, y, sectNum) != 1)
                continue;
            int32_t const c = Sv_Clearance(sectNum, x, y);
            int32_t const z = getflorzofslope(sectNum, x, y);
            if (c >= 256 && z < bestZ)
                bestZ = z, best = { x, y }, *pClear = c;
        }
    return best;
}

// A walker of the class as set now (sv_reachmap sets a trooper's size) that can also jump: which
// sectors does it get to? An opening counts when only its step stops the walker, the step is no
// higher than the jump, and there is room for the body above the top on both sides.
static void Sv_ReachJumpFlood(int32_t const jump, uint8_t *const r)
{
    static int16_t queue[MAXSECTORS];
    Bmemset(r, 0, MAXSECTORS);
    int32_t const body = 2 * s_classInfo[SV_CLASS_WALK].halfH;
    int32_t head = 0, tail = 0;
    for (int32_t c = 0; c < s_candCount; ++c)
        if (Sv_CandidateFits(s_cand[c], SV_CLASS_WALK) && !r[s_cand[c].sect])
            r[s_cand[c].sect] = 1, queue[tail++] = s_cand[c].sect;
    while (head < tail)
    {
        int32_t const sect = queue[head++];
        for (int32_t w = sector[sect].wallptr, end = w + sector[sect].wallnum; w < end; ++w)
        {
            int32_t const next = wall[w].nextsector;
            int32_t pen;
            if ((unsigned)next >= (unsigned)numsectors || r[next])
                continue;
            int32_t pass = Sv_EdgePassable(SV_CLASS_WALK, sect, w, &pen);
            int32_t climb;
            if (!pass && Sv_ReachWhy(SV_CLASS_WALK, sect, w, &climb) == SV_RWHY_STEP && climb <= jump)
            {
                vec2_t const mid = Sv_WallMid(w);
                int32_t const toFloor = getflorzofslope(next, mid.x, mid.y);
                pass = toFloor - getceilzofslope(next, mid.x, mid.y) >= body + 256 && toFloor - getceilzofslope(sect, mid.x, mid.y) >= body + 256
                       && !Sv_OpeningBlocked(SV_CLASS_WALK, sect, w);
            }
            if (!pass)
                continue;
            r[next] = 1;
            queue[tail++] = (int16_t)next;
        }
        int32_t const dest = s_teleDest[sect];
        if (dest >= 0 && !r[dest])
            r[dest] = 1, queue[tail++] = (int16_t)dest;
    }
}

static uint8_t s_reachTroop[MAXSECTORS];  // sv_reachmap: a trooper's body can get here (its own step height)

// Player sectors that reached[] leaves out, joined through their red walls into regions: their
// size, how a player gets there, why walkers don't (the walkers' class as it is set now), whether
// flyers and Survival's walkers' way do. Returns how many.
static int32_t Sv_ReachRegions(uint8_t const *const reached, char const *const label, int16_t *const region)
{
    static int16_t queue[MAXSECTORS];
    for (int32_t s = 0; s < MAXSECTORS; ++s)
        region[s] = -1;
    int32_t regions = 0;
    for (int32_t s0 = 0; s0 < numsectors; ++s0)
    {
        if (s_reachPlayer[s0] < 0 || reached[s0] || region[s0] >= 0)
            continue;
        int32_t const r = regions++;
        int32_t head = 0, tail = 0;
        region[s0] = (int16_t)r;
        queue[tail++] = (int16_t)s0;
        while (head < tail)
        {
            int32_t const sect = queue[head++];
            for (int32_t w = sector[sect].wallptr, end = w + sector[sect].wallnum; w < end; ++w)
            {
                int32_t const next = wall[w].nextsector;
                if ((unsigned)next >= (unsigned)numsectors || region[next] >= 0 || s_reachPlayer[next] < 0 || reached[next] || (wall[w].cstat & 1))
                    continue;
                region[next] = (int16_t)r;
                queue[tail++] = (int16_t)next;
            }
        }

        int32_t area = 0, level = 3, flyer = 0, big = 0, wayGoes = 0, mainSect = -1, mainArea = -1, why[SV_RWHY_COUNT] = {};
        int32_t minClimb = INT32_MAX, maxClimb = INT32_MIN, edges = 0;
        char list[160];
        int32_t len = 0;
        list[0] = 0;
        for (int32_t k = 0; k < tail; ++k)
        {
            int32_t const sect = queue[k];
            int32_t const a = Sv_ReachSectorArea(sect);
            area += a;
            level = min<int32_t>(level, s_reachPlayer[sect]);
            flyer |= s_reachClass[SV_CLASS_FLY][sect];
            big |= s_reachClass[SV_CLASS_BIG][sect];
            wayGoes |= s_reachClass[SV_CLASS_WALK][sect];
            if (a > mainArea)
                mainArea = a, mainSect = sect;
            if (len < (int32_t)sizeof(list) - 8)
                len += Bsnprintf(list + len, sizeof(list) - len, "%s%d", k ? "," : "", sect);
            // Its openings from the ground they do get to.
            for (int32_t w = sector[sect].wallptr, end = w + sector[sect].wallnum; w < end; ++w)
            {
                int32_t const from = wall[w].nextsector, back = wall[w].nextwall;
                if ((unsigned)from >= (unsigned)numsectors || (unsigned)back >= (unsigned)numwalls || !reached[from])
                    continue;
                int32_t climb;
                int32_t const y = Sv_ReachWhy(SV_CLASS_WALK, from, back, &climb);
                ++why[y];
                ++edges;
                if (y == SV_RWHY_STEP)
                    minClimb = min(minClimb, climb), maxClimb = max(maxClimb, climb);
            }
        }
        int32_t clear;
        vec2_t const park = Sv_ReachRoomyPoint(mainSect, &clear);
        char whyText[200];
        int32_t wl = 0;
        whyText[0] = 0;
        for (int32_t y = 0; y < SV_RWHY_COUNT; ++y)
            if (why[y])
                wl += Bsnprintf(whyText + wl, sizeof(whyText) - wl, "%s%s %d", wl ? ", " : "", s_reachWhyName[y], why[y]);
        if (!edges)
            Bstrcpy(whyText, "no opening from their ground");
        if (minClimb != INT32_MAX)
            Bsnprintf(whyText + Bstrlen(whyText), sizeof(whyText) - Bstrlen(whyText), " (steps %.1f-%.1f m)", minClimb / (16.0 * SV_METER),
                      maxClimb / (16.0 * SV_METER));
        static char const *const levelName[4] = { "walk", "bot jump", "jump", "jetpack" };
        OSD_Printf("SVR: %s region %d: %d sector(s) [%s], %d m2, player: %s; %s: %s\n", label, r, tail, list, area, levelName[clamp<int32_t>(level, 0, 3)],
                   label, whyText);
        OSD_Printf("SVR:   flyers %s, big %s, walkers' way %s; park: sector %d at %d %d (room %d), floor %d\n", flyer ? "yes" : "no", big ? "yes" : "no",
                   wayGoes ? "goes there" : "no", mainSect, park.x, park.y, clear, (int32_t)sector[mainSect].floorz);
    }
    return regions;
}

static int osdcmd_sv_reachmap(osdcmdptr_t parm)
{
    if (!g_survivalMode)
        return OSDCMD_OK;
    char const *const fileName = parm->numparms >= 1 ? parm->parms[0] : "svreach.txt";

    Sv_RefreshBlockers(1);
    int32_t jetpack = 0;
    for (int32_t j = 0; j < MAXSPRITES; ++j)
        if (sprite[j].statnum < MAXSTATUS && sprite[j].picnum == JETPACK && (unsigned)sprite[j].sectnum < (unsigned)numsectors
            && Arena_SectorAllowed(sprite[j].sectnum))
            ++jetpack;
    Sv_ReachPlayerFlood(jetpack > 0);
    for (int32_t c = 0; c < SV_CLASSES; ++c)
        Sv_ReachClassFlood(c);

    OSD_Printf("SVR: map %d: %d sectors, %d spawn points, %d player starts, %d jetpack(s)\n", s_level, numsectors, s_candCount, g_playerSpawnCnt, jetpack);
    // How high each kind can step (A_MoveSprite clips at its middle, 4 units up: 2 * tile height *
    // repeat - 1024), and the walkers' class (Sv_EdgePassable).
    static int32_t const kindTiles[][2] = { { LIZTROOP, 40 }, { PIGCOP, 40 }, { LIZMAN, 40 }, { NEWBEAST, 40 }, { BOSS1, 40 }, { BOSS3, 40 }, { BOSS1, 80 }, { BOSS3, 80 } };
    for (auto const &kt : kindTiles)
        OSD_Printf("SVR: tile %d at repeat %d: steps up to %.2f m\n", kt[0], kt[1], (2 * tilesiz[kt[0]].y * kt[1] - 1024) / (16.0 * SV_METER));
    for (int32_t c = 0; c < SV_CLASSES; ++c)
        if (!s_classInfo[c].fly)
            OSD_Printf("SVR: class %d: Survival's way takes steps up to %.2f m\n", c, (s_classInfo[c].halfH - 1280) / (16.0 * SV_METER));

    int32_t playerSects = 0, counts[SV_CLASSES] = {};
    for (int32_t s = 0; s < numsectors; ++s)
    {
        if (s_reachPlayer[s] < 0)
            continue;
        ++playerSects;
        for (int32_t c = 0; c < SV_CLASSES; ++c)
            counts[c] += s_reachClass[c][s];
    }
    OSD_Printf("SVR: a player gets to %d sectors (walk %d, bot jump %d, jump %d, jetpack %d); walkers %d, jumpers %d, flyers %d, big %d of them\n", playerSects,
               [&] { int n = 0; for (int s = 0; s < numsectors; ++s) n += s_reachPlayer[s] == 0; return n; }(),
               [&] { int n = 0; for (int s = 0; s < numsectors; ++s) n += s_reachPlayer[s] == 1; return n; }(),
               [&] { int n = 0; for (int s = 0; s < numsectors; ++s) n += s_reachPlayer[s] == 2; return n; }(),
               [&] { int n = 0; for (int s = 0; s < numsectors; ++s) n += s_reachPlayer[s] == 3; return n; }(),
               counts[SV_CLASS_WALK], counts[SV_REACH_JUMPERS], counts[SV_CLASS_FLY], counts[SV_CLASS_BIG]);

    // Regions walkers can't get to by Survival's way; then those a trooper's body can't climb to
    // (it steps 0.91 m, the walkers' way plans steps up to the tallest walker's).
    static int16_t region[MAXSECTORS], regionTroop[MAXSECTORS];
    int32_t const regions = Sv_ReachRegions(s_reachClass[SV_CLASS_WALK], "walkers", region);
    int32_t const savedHalfH = s_classInfo[SV_CLASS_WALK].halfH;
    s_classInfo[SV_CLASS_WALK].halfH = 2 * tilesiz[LIZTROOP].y * 40 + 256;  // its step (A_MoveSprite) with the way's 256 margin
    static uint8_t troop[MAXSECTORS];
    Bmemcpy(troop, s_reachClass[SV_CLASS_WALK], sizeof(troop));
    Sv_ReachClassFlood(SV_CLASS_WALK);
    Bmemcpy(s_reachTroop, s_reachClass[SV_CLASS_WALK], sizeof(s_reachTroop));
    Bmemcpy(s_reachClass[SV_CLASS_WALK], troop, sizeof(troop));
    int32_t const regionsTroop = Sv_ReachRegions(s_reachTroop, "troopers", regionTroop);
    // With a jump: which of those regions would troopers get to?
    static int32_t const jumpsCm[] = { 140, 200, 250, 300, 370 };
    for (int32_t const cm : jumpsCm)
    {
        static uint8_t jumped[MAXSECTORS];
        Sv_ReachJumpFlood(cm * SV_METER * 16 / 100, jumped);
        int32_t got = 0, total = 0;
        char opened[200];
        int32_t len = 0;
        opened[0] = 0;
        static uint8_t regionDone[MAXSECTORS];
        Bmemset(regionDone, 0, sizeof(regionDone));
        for (int32_t s = 0; s < numsectors; ++s)
        {
            if (s_reachPlayer[s] < 0)
                continue;
            ++total;
            got += jumped[s];
            int32_t const rt = regionTroop[s];
            if (rt >= 0 && jumped[s] && !regionDone[rt] && len < (int32_t)sizeof(opened) - 8)
            {
                regionDone[rt] = 1;
                len += Bsnprintf(opened + len, sizeof(opened) - len, "%s%d", len ? "," : "", rt);
            }
        }
        OSD_Printf("SVR: troopers jumping %.1f m get to %d of %d player sectors; troopers regions reached: [%s]\n", cm / 100.0, got, total, opened);
    }
    s_classInfo[SV_CLASS_WALK].halfH = savedHalfH;

    FILE *const fp = fopen(fileName, "w");
    if (fp)
    {
        fprintf(fp, "# sector floorz ceilz area player_level walk jump fly big region troop troop_region\n");
        for (int32_t s = 0; s < numsectors; ++s)
            fprintf(fp, "%d %d %d %d %d %d %d %d %d %d %d %d\n", s, (int32_t)sector[s].floorz, (int32_t)sector[s].ceilingz, Sv_ReachSectorArea(s),
                    (int32_t)s_reachPlayer[s], s_reachClass[SV_CLASS_WALK][s], s_reachClass[SV_REACH_JUMPERS][s], s_reachClass[SV_CLASS_FLY][s],
                    s_reachClass[SV_CLASS_BIG][s], (int32_t)region[s], s_reachTroop[s], (int32_t)regionTroop[s]);
        fclose(fp);
    }
    OSD_Printf("SVR: %d region(s) walkers can't get to, %d troopers can't; per sector in %s\n", regions, regionsTroop, fileName);
    return OSDCMD_OK;
}

static void Sv_ReachPutBack(void)
{
    int32_t const p = s_reachParkPlayer;
    Sv_MovePlayerTo(p, s_reachParkPos, s_reachParkSect, s_reachParkAng);
    g_player[p].ps->vel = { 0, 0, 0 };
}

static int osdcmd_sv_reachpark(osdcmdptr_t parm)
{
    if (!g_survivalMode || parm->numparms < 1)
        return OSDCMD_SHOWHELP;
    if (!Bstrcasecmp(parm->parms[0], "off"))
    {
        s_reachParkPlayer = -1;
        return OSDCMD_OK;
    }
    if (parm->numparms < 2)
        return OSDCMD_SHOWHELP;
    int32_t const p = Batol(parm->parms[0]) - 1;
    if (!Sv_PlayerAlive(p))
        return OSDCMD_OK;
    // Sector -1: where they stand.
    int32_t const here = Batol(parm->parms[1]) < 0;
    int32_t const sect = here ? sprite[g_player[p].ps->i].sectnum : Batol(parm->parms[1]);
    if ((unsigned)sect >= (unsigned)numsectors)
        return OSDCMD_OK;
    int32_t clear = -1;
    vec2_t pos = here ? vec2_t{ g_player[p].ps->pos.x, g_player[p].ps->pos.y }
               : parm->numparms >= 4 ? vec2_t{ Batol(parm->parms[2]), Batol(parm->parms[3]) }
               : (parm->numparms >= 3 && !Bstrcasecmp(parm->parms[2], "top")) ? Sv_ReachTopPoint(sect, &clear)
               : Sv_ReachRoomyPoint(sect, &clear);
    s_reachParkPlayer = p;
    s_reachParkSect = sect;
    s_reachParkPos = { pos.x, pos.y, getflorzofslope(sect, pos.x, pos.y) - PHEIGHT_DUKE };
    // Facing the most open way.
    s_reachParkAng = fix16_to_int(g_player[p].ps->q16ang);
    s_reachKnocked = 0;
    Sv_ReachPutBack();
    OSD_Printf("SVR: player %d parked in sector %d at %d %d (floor %d there, room %d)\n", p + 1, sect, pos.x, pos.y, s_reachParkPos.z + PHEIGHT_DUKE, clear);
    return OSDCMD_OK;
}

static int osdcmd_sv_reachwatch(osdcmdptr_t parm)
{
    if (!g_survivalMode || parm->numparms < 1)
        return OSDCMD_SHOWHELP;
    s_reachWatch = Batol(parm->parms[0]) - 1;
    s_reachSince = s_tic;
    s_reachHintTic = -1;
    s_reachFirstHit = -1;
    s_reachRecCount = 0;
    for (int32_t i = 0; i < MAXSPRITES; ++i)
        s_reachRecOf[i] = -1;
    OSD_Printf("SVR: watching player %d\n", s_reachWatch + 1);
    return OSDCMD_OK;
}

static int32_t Sv_ReachCmp(void const *a, void const *b) { return *(int32_t const *)a - *(int32_t const *)b; }

static void Sv_ReachReport(char const *const label)
{
    double const secs = (s_tic - s_reachSince) / (double)SV_TICS;
    OSD_Printf("SVR: report %s: %.0f s, wave %d, map %d, parked in %d, knocked off %d, hint %s", label, secs, s_wave, s_level, s_reachParkSect, s_reachKnocked,
               s_reachHintTic >= 0 ? "" : "never\n");
    if (s_reachHintTic >= 0)
        OSD_Printf("after %.1f s\n", (s_reachHintTic - s_reachSince) / (double)SV_TICS);
    if (s_reachFirstHit >= 0)
        OSD_Printf("SVR: first hit after %.1f s\n", (s_reachFirstHit - s_reachSince) / (double)SV_TICS);
    else
        OSD_Printf("SVR: first hit never\n");
#ifdef SV_JUMP_RISE
    OSD_Printf("SVR: jumps so far %d, fell short %d\n", s_jumpCount, s_jumpMisses);
#endif
    OSD_Printf("SVR: sent to a place in sight %d times so far\n", s_sightUses);
    for (int32_t kind = 0; kind < SVK_COUNT; ++kind)
    {
        int32_t n = 0, reached = 0, times[SV_REACH_MAX_RECS], tn = 0, d2[SV_REACH_MAX_RECS], d3[SV_REACH_MAX_RECS], onTimes[SV_REACH_MAX_RECS], on = 0;
        int64_t alive = 0, sight = 0, below = 0, noPath = 0, air = 0;
        int32_t relocs = 0, volleys = 0, hits = 0, damage = 0, rise = 0, jumps = 0;
        for (int32_t i = 0; i < s_reachRecCount; ++i)
        {
            SvReachRec_t const &r = s_reachRec[i];
            if (r.kind != kind)
                continue;
            d2[n] = r.minD2;
            d3[n] = r.minD3;
            ++n;
            if (r.reachTic >= 0)
                ++reached, times[tn++] = r.reachTic - r.firstTic;
            if (r.onTic >= 0)
                onTimes[on++] = r.onTic - r.firstTic;
            alive += r.aliveTics, sight += r.sightTics, below += r.belowTics, noPath += r.noPathTics, air += r.airTics;
            relocs += r.relocs, volleys += r.volleys, hits += r.hits, damage += r.damage, jumps += r.jumps;
            rise = max(rise, r.maxRise);
        }
        if (!n)
            continue;
        qsort(times, tn, sizeof(int32_t), Sv_ReachCmp);
        qsort(onTimes, on, sizeof(int32_t), Sv_ReachCmp);
        qsort(d2, n, sizeof(int32_t), Sv_ReachCmp);
        qsort(d3, n, sizeof(int32_t), Sv_ReachCmp);
        auto pct = [&](int64_t const v) { return alive ? (int32_t)(100 * v / alive) : 0; };
        OSD_Printf("SVR:   %-17s %2d: reached %2d (median %5.1f s), on top %2d (median %5.1f s), closest 3D %4.1f m (median %4.1f), sideways %4.1f m; in sight %2d%%, below %2d%%, no way %2d%%, airborne %2d%%, rose %.1f m; "
                   "volleys %d, hits %d, damage %d, relocations %d, jumps %d\n",
                   s_kinds[kind].name, n, reached, tn ? (times[tn / 2] / (double)SV_TICS) : -1.0, on, on ? (onTimes[on / 2] / (double)SV_TICS) : -1.0, d3[0] / (double)SV_METER, d3[n / 2] / (double)SV_METER,
                   d2[0] / (double)SV_METER, pct(sight), pct(below), pct(noPath), pct(air), rise / (16.0 * SV_METER), volleys, hits, damage, relocs, jumps);
    }
}

static int osdcmd_sv_reachreport(osdcmdptr_t parm)
{
    if (!g_survivalMode || s_reachWatch < 0)
        return OSDCMD_OK;
    Sv_ReachReport(parm->numparms >= 1 ? parm->parms[0] : "-");
    s_reachSince = s_tic;
    s_reachHintTic = -1;
    s_reachFirstHit = -1;
    s_reachRecCount = 0;
    for (int32_t i = 0; i < MAXSPRITES; ++i)
        s_reachRecOf[i] = -1;
    return OSDCMD_OK;
}

static void Sv_ReachNoteHit(int32_t const playerNum, int32_t const attackerSprite, int32_t const damage)
{
    if (playerNum != s_reachWatch || (unsigned)attackerSprite >= MAXSPRITES || s_reachRecOf[attackerSprite] < 0)
        return;
    SvReachRec_t &r = s_reachRec[s_reachRecOf[attackerSprite]];
    ++r.hits;
    r.damage += damage;
    if (s_reachFirstHit < 0)
        s_reachFirstHit = s_tic;
}

static void Sv_ReachTick(void)
{
    int32_t const p = s_reachParkPlayer;
    if (p >= 0 && Sv_PlayerAlive(p))
    {
        DukePlayer_t const *const ps = g_player[p].ps;
        if (FindDistance2D(ps->pos.x - s_reachParkPos.x, ps->pos.y - s_reachParkPos.y) > 128 || sprite[ps->i].sectnum != s_reachParkSect)
        {
            ++s_reachKnocked;
            Sv_ReachPutBack();
        }
        // Never dies: health back up every tic (god mode would drop the enemies' shots before
        // Survival_ScalePlayerDamage counts them).
        sprite[ps->i].extra = 1000;
    }

    int32_t const wp = s_reachWatch;
    if (wp < 0 || !Sv_PlayerAlive(wp) || s_state != SV_STATE_WAVE)
        return;
    if (s_reachHintTic < 0 && Sv_WaterHint(wp))
        s_reachHintTic = s_tic;

    DukePlayer_t const *const ps = g_player[wp].ps;
    int32_t const feetZ = ps->pos.z + PHEIGHT_DUKE;
    for (int32_t i = 0; i < s_enemyCount; ++i)
    {
        SvEnemy_t const &e = s_enemy[i];
        spritetype const *const s = &sprite[e.sprite];
        if (!Sv_EnemyAlive(e) || s->extra <= 0)
            continue;
        int32_t ri = s_reachRecOf[e.sprite];
        if (ri < 0 || s_reachRec[ri].spawnTic != e.spawnTic)
        {
            if (s_reachRecCount >= SV_REACH_MAX_RECS)
                continue;
            ri = s_reachRecCount++;
            s_reachRecOf[e.sprite] = (int16_t)ri;
            SvReachRec_t &n = s_reachRec[ri];
            n = {};
            n.sprite = e.sprite, n.kind = e.kind, n.cls = e.cls, n.spawnTic = e.spawnTic, n.firstTic = s_tic, n.lastPlace = e.placeTic;
            n.reachTic = n.onTic = -1, n.minD2 = n.minD3 = INT32_MAX, n.startZ = s->z, n.lastShotTic = s_shotTic[e.sprite];
            n.lastJumpTic = SV_REACH_JUMPTIC(e);
        }
        SvReachRec_t &r = s_reachRec[ri];
        ++r.aliveTics;
        if (e.placeTic != r.lastPlace)
        {
            ++r.relocs;
            r.lastPlace = e.placeTic;
            r.startZ = s->z;
        }
        if (SV_REACH_JUMPTIC(e) != r.lastJumpTic)
        {
            r.lastJumpTic = SV_REACH_JUMPTIC(e);
            ++r.jumps;
        }
        if (s_shotTic[e.sprite] != r.lastShotTic)
        {
            r.lastShotTic = s_shotTic[e.sprite];
            ++r.volleys;
        }
        int32_t const dzFeet = s->z - feetZ;  // > 0: it stands lower than the player
        int32_t const d2 = FindDistance2D(s->x - ps->pos.x, s->y - ps->pos.y);
        int32_t const d3 = FindDistance3D(s->x - ps->pos.x, s->y - ps->pos.y, dzFeet);  // (it scales the height itself)
        r.minD2 = min(r.minD2, d2);
        r.minD3 = min(r.minD3, d3);
        int32_t const there = e.cls == SV_CLASS_FLY ? d3 < 4 * SV_METER : (d2 < 3 * SV_METER && klabs(dzFeet) < (2 * SV_METER) << 4);
        if (there && r.reachTic < 0)
            r.reachTic = s_tic;
        if (there && r.onTic < 0 && (e.cls == SV_CLASS_FLY || klabs(dzFeet) < (SV_METER / 2) << 4))
            r.onTic = s_tic;
        if (d2 < 6 * SV_METER && dzFeet > (2 * SV_METER) << 4)
            ++r.belowTics;
        if (e.target < 0)
            ++r.noPathTics;
        if (e.cls != SV_CLASS_FLY && s->z < actor[e.sprite].floorz - (16 << 8))
            ++r.airTics;
        r.maxRise = max(r.maxRise, r.startZ - s->z);
        if (((s_tic + i) & 3) == 0)
        {
            int32_t const halfH = s_classInfo[e.cls].halfH;
            if (cansee(s->x, s->y, s->z - halfH - (halfH >> 1), s->sectnum, ps->pos.x, ps->pos.y, ps->pos.z, ps->cursectnum))
                r.sightTics += 4;
        }
    }
}

// The sectors whose floor slopes more than a metre (stands, ramps): their top, for sv_reachpark ... top.
static int osdcmd_sv_reachslopes(osdcmdptr_t parm)
{
    (void)parm;
    for (int32_t s = 0; s < numsectors; ++s)
    {
        if (!(sector[s].floorstat & 2))
            continue;
        int32_t low = INT32_MIN, clear = -1;
        for (int32_t w = sector[s].wallptr, end = w + sector[s].wallnum; w < end; ++w)
            low = max(low, getflorzofslope(s, wall[w].x, wall[w].y));
        vec2_t const top = Sv_ReachTopPoint(s, &clear);
        int32_t const topZ = getflorzofslope(s, top.x, top.y);
        if (low - topZ > SV_METER * 16)
            OSD_Printf("SVR: slope sector %d: top %d %d at %.1f m above its lowest point (floor %d there, room %d)\n", s, top.x, top.y,
                       (low - topZ) / (16.0 * SV_METER), topZ, clear);
    }
    return OSDCMD_OK;
}

#ifdef SV_JUMP_RISE
static int osdcmd_sv_jumpdist(osdcmdptr_t parm)
{
    if (parm->numparms >= 1)
        s_jumpDist = clamp<int32_t>(Batol(parm->parms[0]), 0, 4096);
    OSD_Printf("sv_jumpdist %d (jumps made: %d, fell short: %d)\n", s_jumpDist, s_jumpCount, s_jumpMisses);
    return OSDCMD_OK;
}
#endif

static void Sv_ReachRegisterOsd(void)
{
    for (int32_t i = 0; i < MAXSPRITES; ++i)
        s_reachRecOf[i] = -1;
    OSD_RegisterFunction("sv_reachmap", "sv_reachmap [file]: the places a player can get to and Survival's walkers can't (test aid)", osdcmd_sv_reachmap);
    OSD_RegisterFunction("sv_reachpark", "sv_reachpark <player> <sector | -1: here> [x y | top] | off: puts that player there and holds them, 1000 health every tic (test aid)", osdcmd_sv_reachpark);
    OSD_RegisterFunction("sv_reachwatch", "sv_reachwatch <player>: records what every enemy does about that player (test aid)", osdcmd_sv_reachwatch);
    OSD_RegisterFunction("sv_reachslopes", "sv_reachslopes: the sectors whose floor slopes more than a metre, and their top (test aid)", osdcmd_sv_reachslopes);
#ifdef SV_JUMP_RISE
    OSD_RegisterFunction("sv_jumpdist", "sv_jumpdist [units]: how far past their radius from a ledge Enforcers and Protector Drones jump up it (test aid)", osdcmd_sv_jumpdist);
#endif
    OSD_RegisterFunction("sv_reachreport", "sv_reachreport [label]: prints the record by kind of enemy and starts over (test aid)", osdcmd_sv_reachreport);
}

#else
static void Sv_ReachTick(void) {}
static void Sv_ReachNoteHit(int32_t, int32_t, int32_t) {}
static void Sv_ReachRegisterOsd(void) {}
#endif
