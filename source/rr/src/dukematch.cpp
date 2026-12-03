//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// Local DukeMatch: match rules, Duke Bots and a small test harness.
//
// Duke Bots are driven through the normal input path: every game tic each bot fills an input_t
// exactly like a gamepad would, so they obey the same movement, weapon and pickup rules as humans.
//
// Navigation uses the sector graph: a Dijkstra search from the bot's sector over red walls the
// player can pass (steps, jumps, doors) and teleporters. The first edge of the path gives the
// point to steer to; the search distances also rank items and enemies to go for.

#include "duke3d.h"
#include "osd.h"
#include "premap.h"
#include "menus.h"
#include "screens.h"
#include "screenshot.h"
#include "cmdline.h"
#include "dukematch.h"
#ifdef REALITY
#include "n64/reality.h"
#include "sdl_inc.h"
#endif

extern void M_ResetReplayCampaignProgress(void);
extern void P_RedSplitResetRespawnState(int32_t playerNum);
extern void RedSplit_ClearPlayerQuakes(void);

int32_t g_redSplitDukeMatchLimit    = 0;
int32_t g_redSplitDukeMatchBotSkill = 1;
int32_t g_redSplitDukeMatchLevel    = 30;

// Console variables (registered in osdcmds.cpp).
int32_t g_dukeMatchLog      = 0;  // dm_log: 1 = match events and periodic status, 2 = also bot decisions
int32_t g_dukeMatchBotPlay  = 0;  // dm_botplay: the bot AI also plays the human slots (soak tests)
int32_t g_dukeMatchStatusSeconds = 10;

static int32_t const s_dukeMatchLevels[] = { 27, 30, 31, 32, 33 };

//////////////////////////////////////////////////////////////////////////////
// Player slots
//////////////////////////////////////////////////////////////////////////////

int32_t DukeMatch_HumanCount(void)
{
    return g_fakeMultiMode > 1 ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;
}

static int32_t DukeMatch_BotCount(void)
{
    if (!g_redSplitDukeMatchMode)
        return 0;

    return clamp<int32_t>(g_redSplitDukeMatchBots, 0, MAXPLAYERS - DukeMatch_HumanCount());
}

int32_t DukeMatch_IsBot(int32_t const playerNum)
{
    int32_t const bots = DukeMatch_BotCount();
    if (bots <= 0 || (unsigned)playerNum >= MAXPLAYERS)
        return 0;

    int32_t const humans = DukeMatch_HumanCount();
    return playerNum >= humans && playerNum < humans + bots && playerNum < ud.multimode;
}

int32_t DukeMatch_BotsActive(void)
{
    return DukeMatch_BotCount() > 0 && ud.multimode > DukeMatch_HumanCount() && numplayers < 2;
}

int32_t RedSplit_LocalMatch(void)
{
    return g_fakeMultiMode > 1 || DukeMatch_BotsActive();
}

int32_t DukeMatch_BotControlsPlayer(int32_t const playerNum)
{
    if (DukeMatch_IsBot(playerNum))
        return 1;

    return g_dukeMatchBotPlay && g_redSplitDukeMatchMode && (unsigned)playerNum < (unsigned)ud.multimode
           && g_player[playerNum].ps != nullptr;
}

static inline int32_t DukeMatch_PlayerValid(int32_t const playerNum)
{
    return (unsigned)playerNum < (unsigned)ud.multimode && g_player[playerNum].ps != nullptr
           && (unsigned)g_player[playerNum].ps->i < MAXSPRITES;
}

static inline int32_t DukeMatch_PlayerAlive(int32_t const playerNum)
{
    if (!DukeMatch_PlayerValid(playerNum))
        return 0;

    DukePlayer_t const *const ps = g_player[playerNum].ps;
    spritetype const *const   s  = &sprite[ps->i];
    return s->extra > 0 && ps->dead_flag == 0 && s->statnum != MAXSTATUS && (s->cstat & 32768) == 0;
}

static char const *DukeMatch_PlayerName(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS)
        return "?";

    if (g_player[playerNum].user_name[0] != '\0')
        return g_player[playerNum].user_name;

    static char name[MAXPLAYERS][16];
    Bsnprintf(name[playerNum], sizeof(name[playerNum]), "Player %d", playerNum + 1);
    return name[playerNum];
}

static void DukeMatch_RebuildConnectChain(int32_t const playerCount)
{
    connecthead = 0;

    for (int32_t playerNum = 0; playerNum < MAXPLAYERS; ++playerNum)
        connectpoint2[playerNum] = -1;

    for (int32_t playerNum = 0; playerNum < playerCount - 1; ++playerNum)
        connectpoint2[playerNum] = playerNum + 1;
}

static int32_t DukeMatch_BotColor(int32_t const playerNum, int32_t const humans)
{
    // Player palettes 9..16; humans keep theirs, bots take the free ones first.
    int32_t used = 0;
    for (int32_t i = 0; i < humans && i < MAXPLAYERS; ++i)
    {
        int32_t const pal = g_player[i].pcolor != 0 ? g_player[i].pcolor : 9 + i;
        if (pal >= 9 && pal <= 16)
            used |= 1 << (pal - 9);
    }

    int32_t const botIndex = playerNum - humans;
    int32_t freeCount = 0;
    int32_t freePal[8];
    for (int32_t pal = 9; pal <= 16; ++pal)
        if ((used & (1 << (pal - 9))) == 0)
            freePal[freeCount++] = pal;

    if (freeCount == 0)
        return 9 + (playerNum & 7);

    return freePal[botIndex % freeCount];
}

//////////////////////////////////////////////////////////////////////////////
// Logging
//////////////////////////////////////////////////////////////////////////////

#define DMLOG(level, ...) do { if (g_dukeMatchLog >= (level)) OSD_Printf("DM: " __VA_ARGS__); } while (0)

static int32_t s_matchTics;         // game tics played in the current match
static int32_t s_matchOver;
static int32_t s_matchOverTics;
static int32_t s_matchWinner = -1;  // -1: draw
static int32_t s_pendingNextMap;
static int32_t s_lives[MAXPLAYERS];
static int32_t s_scoreboardHeld[MAXPLAYERS];
static int32_t s_humanFireWasDown[MAXPLAYERS];

static int32_t s_botFireTics[MAXPLAYERS];  // statistics for the status log
static int32_t s_botStuckEvents[MAXPLAYERS];

// Aim statistics for the status log, per player, kept for the whole match: bullets and pellets
// fired (hitscan weapons), how many hit a player, how many of those hit within a second of the
// shooter spotting its target, and the tics a bot had a visible target.
static int32_t s_statShots[MAXPLAYERS];
static int32_t s_statHits[MAXPLAYERS];
static int32_t s_statQuickHits[MAXPLAYERS];
static int32_t s_statEngagedTics[MAXPLAYERS];

// Test aid (dm_botskill): a bot's own skill plus 1 instead of the match's; 0 = the match's.
static int32_t s_botSkill[MAXPLAYERS];
static uint64_t s_botThinkNanos;  // time spent in the bot AI since the last status line
static int32_t s_botThinkCalls;

// Sound load for the status log, sampled every tic while logging: playing voices and DN64 decoder
// entries in use (peaks since the last status line) and the tics with every voice busy.
static int32_t s_soundVoicesPeak, s_soundSlotsPeak, s_soundFullTics;

//////////////////////////////////////////////////////////////////////////////
// Bot randomness (kept apart from the game's random seed)
//////////////////////////////////////////////////////////////////////////////

static uint32_t s_botSeed = 0x2545F491u;

static uint32_t DukeBot_Rand(void)
{
    s_botSeed ^= s_botSeed << 13;
    s_botSeed ^= s_botSeed >> 17;
    s_botSeed ^= s_botSeed << 5;
    return s_botSeed;
}

static int32_t DukeBot_RandRange(int32_t const n)
{
    return n > 0 ? (int32_t)(DukeBot_Rand() % (uint32_t)n) : 0;
}

static int32_t DukeBot_RandSigned(int32_t const n)
{
    return n > 0 ? DukeBot_RandRange(2 * n + 1) - n : 0;
}

//////////////////////////////////////////////////////////////////////////////
// Navigation
//////////////////////////////////////////////////////////////////////////////

enum
{
    NAV_ACT_NONE    = 0,
    NAV_ACT_JUMP    = 1,  // step too high to walk up
    NAV_ACT_OPEN    = 2,  // door in the way
    NAV_ACT_CROUCH  = 4,  // low opening
    NAV_ACT_DIVE    = 8,  // water surface transporter
    NAV_ACT_SURFACE = 16, // underwater transporter
    NAV_ACT_LIFT    = 32, // lift: call it and wait
};

#define NAV_STEP_HEIGHT  (20 << 8)
#define NAV_JUMP_HEIGHT  (40 << 8)
#define NAV_STAND_HEIGHT (40 << 8)
#define NAV_CROUCH_HEIGHT (26 << 8)
#define NAV_UNREACHABLE  0x3fffffff

static int16_t s_navTeleDest[MAXSECTORS];    // destination sector of a transporter in this sector
static int16_t s_navTeleSprite[MAXSECTORS];  // the transporter sprite
static uint8_t s_navTeleAction[MAXSECTORS];
static uint8_t s_navHazard[MAXSECTORS];

static int32_t s_navWallPenalty[MAXWALLS];  // learned: openings bots got stuck at

static int32_t s_navStamp;
static int32_t s_navVisit[MAXSECTORS];
static int32_t s_navClosed[MAXSECTORS];
static int32_t s_navCost[MAXSECTORS];
static int16_t s_navParent[MAXSECTORS];
static int16_t s_navParentWall[MAXSECTORS];
static int16_t s_navParentTele[MAXSECTORS];
static uint8_t s_navParentAction[MAXSECTORS];
static vec2_t  s_navEntry[MAXSECTORS];

struct NavHeapNode_t
{
    int32_t cost;
    int16_t sect;
};

static NavHeapNode_t s_navHeap[MAXWALLS + MAXSECTORS];
static int32_t       s_navHeapSize;

static void NavHeap_Push(int32_t const cost, int16_t const sect)
{
    if (s_navHeapSize >= (int32_t)ARRAY_SIZE(s_navHeap))
        return;

    int32_t i = s_navHeapSize++;
    while (i > 0)
    {
        int32_t const parent = (i - 1) >> 1;
        if (s_navHeap[parent].cost <= cost)
            break;
        s_navHeap[i] = s_navHeap[parent];
        i = parent;
    }
    s_navHeap[i].cost = cost;
    s_navHeap[i].sect = sect;
}

static NavHeapNode_t NavHeap_Pop(void)
{
    NavHeapNode_t const top  = s_navHeap[0];
    NavHeapNode_t const last = s_navHeap[--s_navHeapSize];

    int32_t i = 0;
    for (;;)
    {
        int32_t child = 2 * i + 1;
        if (child >= s_navHeapSize)
            break;
        if (child + 1 < s_navHeapSize && s_navHeap[child + 1].cost < s_navHeap[child].cost)
            ++child;
        if (s_navHeap[child].cost >= last.cost)
            break;
        s_navHeap[i] = s_navHeap[child];
        i = child;
    }
    if (s_navHeapSize > 0)
        s_navHeap[i] = last;

    return top;
}

static inline int32_t Nav_IsDoorLotag(int32_t const lotag)
{
    switch (lotag & 0xff)
    {
        case ST_9_SLIDING_ST_DOOR:
        case ST_20_CEILING_DOOR:
        case ST_21_FLOOR_DOOR:
        case ST_22_SPLITTING_DOOR:
        case ST_23_SWINGING_DOOR:
        case ST_25_SLIDING_DOOR:
        case ST_26_SPLITTING_ST_DOOR:
        case ST_29_TEETH_DOOR:
            return 1;
    }
    return 0;
}

static inline int32_t Nav_IsLiftLotag(int32_t const lotag)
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

static int32_t Nav_SectorIsHazard(int32_t const sectNum)
{
    sectortype const *const sec = &sector[sectNum];

    switch (DYNAMICTILEMAP(sec->floorpicnum))
    {
        case HURTRAIL__STATIC:
        case FLOORSLIME__STATIC:
        case FLOORPLASMA__STATIC:
            return 1;
    }

    if (!RR && (sec->floorpicnum == PURPLELAVA || sec->ceilingpicnum == PURPLELAVA))
        return 1;

    if (G_CheckForSpaceFloor(sectNum) || G_CheckForSpaceCeiling(sectNum))
        return 1;

    return 0;
}

static void Nav_BuildLevelData(void)
{
    for (int32_t i = 0; i < MAXSECTORS; ++i)
    {
        s_navTeleDest[i]   = -1;
        s_navTeleSprite[i] = -1;
        s_navTeleAction[i] = NAV_ACT_NONE;
        s_navHazard[i]     = 0;
        s_navVisit[i]      = 0;
        s_navClosed[i]     = 0;
    }
    s_navStamp = 0;
    Bmemset(s_navWallPenalty, 0, sizeof(s_navWallPenalty));

    for (int32_t i = 0; i < numsectors; ++i)
        s_navHazard[i] = Nav_SectorIsHazard(i);

    int32_t teleCount = 0;
    for (int32_t spriteNum = headspritestat[STAT_TRANSPORT]; spriteNum >= 0; spriteNum = nextspritestat[spriteNum])
    {
        int32_t const owner = sprite[spriteNum].owner;
        if (owner == spriteNum || (unsigned)owner >= MAXSPRITES)
            continue;

        int32_t const sectNum = sprite[spriteNum].sectnum;
        int32_t const destSect = sprite[owner].sectnum;
        if ((unsigned)sectNum >= (unsigned)numsectors || (unsigned)destSect >= (unsigned)numsectors)
            continue;

        int32_t const lotag = sector[sectNum].lotag;
        uint8_t action = NAV_ACT_NONE;
        if (lotag == ST_1_ABOVE_WATER)
            action = NAV_ACT_DIVE;
        else if (lotag == ST_2_UNDERWATER)
            action = NAV_ACT_SURFACE;
        else if (lotag != 0)
            continue;
        else if (!actor[spriteNum].t_data[4])
        {
            // Not on the floor: it takes players whose eyes are near its height. Usable only if
            // standing on the floor is enough (the others are for falling through).
            int32_t const eyeZ = getflorzofslope(sectNum, sprite[spriteNum].x, sprite[spriteNum].y) - PHEIGHT;
            if (klabs(sprite[spriteNum].z - eyeZ) >= 6144 - 512)
                continue;
        }

        s_navTeleDest[sectNum]   = destSect;
        s_navTeleSprite[sectNum] = spriteNum;
        s_navTeleAction[sectNum] = action;
        ++teleCount;
    }

    DMLOG(1, "navigation: %d sectors, %d walls, %d transporters, %d spawn points\n", numsectors, numwalls, teleCount, g_playerSpawnCnt);
}

static inline vec2_t Nav_WallMid(int32_t const wallNum)
{
    walltype const *const w = &wall[wallNum];
    vec2_t const mid = { (w->x + wall[w->point2].x) >> 1, (w->y + wall[w->point2].y) >> 1 };
    return mid;
}

// Can a player go from sector fromSect through red wall wallNum? Fills the action needed.
static int32_t Nav_EdgePassable(int32_t const fromSect, int32_t const wallNum, uint8_t *const pAction, int32_t *const pPenalty)
{
    walltype const *const w = &wall[wallNum];
    int32_t const toSect = w->nextsector;

    *pAction  = NAV_ACT_NONE;
    *pPenalty = 0;

    if ((unsigned)toSect >= (unsigned)numsectors)
        return 0;

    if (w->cstat & 1)  // blocking (invisible barrier, railing)
        return 0;

    // Openings too narrow for a player (164 units each way from its center). An opening can be
    // made of several red walls in a row; a short one between solid walls is too narrow.
    int32_t const wallLen = FindDistance2D(wall[w->point2].x - w->x, wall[w->point2].y - w->y);
    if (wallLen < 96)
        return 0;
    if (wallLen < 340)
    {
        int32_t prev = wallNum - 1;
        if (prev < sector[fromSect].wallptr || wall[prev].point2 != wallNum)
        {
            prev = wallNum;
            while (wall[prev].point2 != wallNum)
                prev = wall[prev].point2;
        }
        if (wall[prev].nextsector < 0 && wall[w->point2].nextsector < 0)
            return 0;
    }

    vec2_t const mid = Nav_WallMid(wallNum);
    int32_t const fromFloor = getflorzofslope(fromSect, mid.x, mid.y);
    int32_t const fromCeil  = getceilzofslope(fromSect, mid.x, mid.y);
    int32_t const toFloor   = getflorzofslope(toSect, mid.x, mid.y);
    int32_t const toCeil    = getceilzofslope(toSect, mid.x, mid.y);

    int32_t const toLotag = sector[toSect].lotag;
    int32_t const fromLotag = sector[fromSect].lotag;

    // Water: underwater sectors are only entered through transporters.
    if ((toLotag == ST_2_UNDERWATER) != (fromLotag == ST_2_UNDERWATER))
        return 0;

    int32_t const gap = min(fromFloor, toFloor) - max(fromCeil, toCeil);

    if (gap < NAV_CROUCH_HEIGHT)
    {
        if (Nav_IsDoorLotag(toLotag))
            *pAction |= NAV_ACT_OPEN, *pPenalty += 512;
        else if (Nav_IsLiftLotag(toLotag) || Nav_IsLiftLotag(fromLotag))
            *pAction |= NAV_ACT_LIFT, *pPenalty += 2048;
        else
            return 0;
    }
    else if (gap < NAV_STAND_HEIGHT)
        *pAction |= NAV_ACT_CROUCH, *pPenalty += 256;

    int32_t const stepUp = fromFloor - toFloor;
    if (stepUp > NAV_STEP_HEIGHT && (*pAction & (NAV_ACT_OPEN|NAV_ACT_LIFT)) == 0)
    {
        if (stepUp <= NAV_JUMP_HEIGHT)
            *pAction |= NAV_ACT_JUMP, *pPenalty += 384;
        else if (Nav_IsLiftLotag(toLotag) || Nav_IsLiftLotag(fromLotag))
            *pAction |= NAV_ACT_LIFT, *pPenalty += 2048;
        else
            return 0;
    }
    else if (stepUp < -(96 << 8))
        *pPenalty += 1536;  // long drop: allowed, but not the first choice

    if (s_navHazard[toSect])
        *pPenalty += 16384;

    return 1;
}

// Dijkstra from startSect, entering at startPos. Fills s_navCost/s_navParent* for reached sectors.
static void Nav_Search(int32_t const startSect, vec2_t const startPos, int32_t const *const blockedWalls, int32_t const blockedCount)
{
    if (++s_navStamp == 0x7fffffff)
    {
        Bmemset(s_navVisit, 0, sizeof(s_navVisit));
        Bmemset(s_navClosed, 0, sizeof(s_navClosed));
        s_navStamp = 1;
    }

    s_navHeapSize = 0;

    if ((unsigned)startSect >= (unsigned)numsectors)
        return;

    s_navVisit[startSect]        = s_navStamp;
    s_navCost[startSect]         = 0;
    s_navParent[startSect]       = -1;
    s_navParentWall[startSect]   = -1;
    s_navParentTele[startSect]   = -1;
    s_navParentAction[startSect] = NAV_ACT_NONE;
    s_navEntry[startSect]        = startPos;
    NavHeap_Push(0, startSect);

    while (s_navHeapSize > 0)
    {
        NavHeapNode_t const node = NavHeap_Pop();
        int32_t const sectNum = node.sect;

        if (s_navClosed[sectNum] == s_navStamp || node.cost > s_navCost[sectNum])
            continue;
        s_navClosed[sectNum] = s_navStamp;

        vec2_t const entry = s_navEntry[sectNum];
        int32_t const startWall = sector[sectNum].wallptr;
        int32_t const endWall   = startWall + sector[sectNum].wallnum;

        for (int32_t wallNum = startWall; wallNum < endWall; ++wallNum)
        {
            int32_t const nextSect = wall[wallNum].nextsector;
            if ((unsigned)nextSect >= (unsigned)numsectors || s_navClosed[nextSect] == s_navStamp)
                continue;

            int32_t blocked = 0;
            for (int32_t b = 0; b < blockedCount; ++b)
                if (blockedWalls[b] == wallNum)
                    blocked = 1;
            if (blocked)
                continue;

            uint8_t action;
            int32_t penalty;
            if (!Nav_EdgePassable(sectNum, wallNum, &action, &penalty))
                continue;

            vec2_t const mid = Nav_WallMid(wallNum);
            int32_t const cost = node.cost + FindDistance2D(mid.x - entry.x, mid.y - entry.y) + penalty + s_navWallPenalty[wallNum] + 16;

            if (s_navVisit[nextSect] != s_navStamp || cost < s_navCost[nextSect])
            {
                s_navVisit[nextSect]        = s_navStamp;
                s_navCost[nextSect]         = cost;
                s_navParent[nextSect]       = sectNum;
                s_navParentWall[nextSect]   = wallNum;
                s_navParentTele[nextSect]   = -1;
                s_navParentAction[nextSect] = action;
                s_navEntry[nextSect]        = mid;
                NavHeap_Push(cost, nextSect);
            }
        }

        int32_t const teleDest = s_navTeleDest[sectNum];
        if (teleDest >= 0 && s_navClosed[teleDest] != s_navStamp)
        {
            spritetype const *const tele = &sprite[s_navTeleSprite[sectNum]];
            spritetype const *const dest = &sprite[sprite[s_navTeleSprite[sectNum]].owner];
            int32_t const cost = node.cost + FindDistance2D(tele->x - entry.x, tele->y - entry.y) + 256;

            if (s_navVisit[teleDest] != s_navStamp || cost < s_navCost[teleDest])
            {
                s_navVisit[teleDest]        = s_navStamp;
                s_navCost[teleDest]         = cost;
                s_navParent[teleDest]       = sectNum;
                s_navParentWall[teleDest]   = -1;
                s_navParentTele[teleDest]   = s_navTeleSprite[sectNum];
                s_navParentAction[teleDest] = s_navTeleAction[sectNum];
                s_navEntry[teleDest].x      = dest->x;
                s_navEntry[teleDest].y      = dest->y;
                NavHeap_Push(cost, teleDest);
            }
        }
    }
}

static inline int32_t Nav_Reached(int32_t const sectNum)
{
    return (unsigned)sectNum < (unsigned)numsectors && s_navVisit[sectNum] == s_navStamp;
}

static int32_t Nav_CostTo(int32_t const sectNum, vec2_t const pos)
{
    if (!Nav_Reached(sectNum))
        return NAV_UNREACHABLE;

    return s_navCost[sectNum] + FindDistance2D(pos.x - s_navEntry[sectNum].x, pos.y - s_navEntry[sectNum].y);
}

//////////////////////////////////////////////////////////////////////////////
// Items
//////////////////////////////////////////////////////////////////////////////

static int32_t DukeBot_HasWeapon(DukePlayer_t const *const ps, int32_t const weaponNum)
{
    return (unsigned)weaponNum < MAX_WEAPONS && (ps->gotweapon & (1 << weaponNum)) && ps->ammo_amount[weaponNum] > 0;
}

static int32_t DukeBot_AmmoFraction(DukePlayer_t const *const ps, int32_t const weaponNum)
{
    if ((unsigned)weaponNum >= MAX_WEAPONS || ps->max_ammo_amount[weaponNum] <= 0)
        return 100;

    return scale(ps->ammo_amount[weaponNum], 100, ps->max_ammo_amount[weaponNum]);
}

static int32_t DukeBot_WeaponPickupValue(DukePlayer_t const *const ps, int32_t const weaponNum, int32_t const base)
{
    if (!(ps->gotweapon & (1 << weaponNum)))
        return base;

    int32_t const ammo = DukeBot_AmmoFraction(ps, weaponNum);
    return ammo >= 90 ? 0 : (base * (100 - ammo)) / 250;
}

static int32_t DukeBot_AmmoPickupValue(DukePlayer_t const *const ps, int32_t const weaponNum, int32_t const base)
{
    if (!(ps->gotweapon & (1 << weaponNum)))
        return base / 4;

    int32_t const ammo = DukeBot_AmmoFraction(ps, weaponNum);
    return ammo >= 95 ? 0 : (base * (100 - ammo)) / 100;
}

// How much a bot wants a pickup (0 = not at all).
static int32_t DukeBot_ItemValue(DukePlayer_t const *const ps, int32_t const spriteNum)
{
    spritetype const *const s = &sprite[spriteNum];
    int32_t const health    = sprite[ps->i].extra;
    int32_t const maxHealth = ps->max_player_health > 0 ? ps->max_player_health : 100;
    int32_t const hurt      = clamp<int32_t>(maxHealth - health, 0, maxHealth);

    switch (DYNAMICTILEMAP(s->picnum))
    {
        case RPGSPRITE__STATIC:        return DukeBot_WeaponPickupValue(ps, RPG_WEAPON, 95);
        case DEVISTATORSPRITE__STATIC: return DukeBot_WeaponPickupValue(ps, DEVISTATOR_WEAPON, 90);
        case CHAINGUNSPRITE__STATIC:   return DukeBot_WeaponPickupValue(ps, CHAINGUN_WEAPON, 85);
        case SHOTGUNSPRITE__STATIC:    return DukeBot_WeaponPickupValue(ps, SHOTGUN_WEAPON, 80);
        case FREEZESPRITE__STATIC:     return DukeBot_WeaponPickupValue(ps, FREEZE_WEAPON, 70);
        case SHRINKERSPRITE__STATIC:   return DukeBot_WeaponPickupValue(ps, SHRINKER_WEAPON, 60);
        case GROWSPRITEICON__STATIC:   return DukeBot_WeaponPickupValue(ps, GROW_WEAPON, 50);
        case FIRSTGUNSPRITE__STATIC:   return DukeBot_WeaponPickupValue(ps, PISTOL_WEAPON, 25);
        case TRIPBOMBSPRITE__STATIC:   return 5;
        case HBOMBAMMO__STATIC:        return 10;

        case RPGAMMO__STATIC:          return DukeBot_AmmoPickupValue(ps, RPG_WEAPON, 55);
        case DEVISTATORAMMO__STATIC:   return DukeBot_AmmoPickupValue(ps, DEVISTATOR_WEAPON, 50);
        case BATTERYAMMO__STATIC:      return DukeBot_AmmoPickupValue(ps, CHAINGUN_WEAPON, 45);
        case SHOTGUNAMMO__STATIC:      return DukeBot_AmmoPickupValue(ps, SHOTGUN_WEAPON, 45);
        case FREEZEAMMO__STATIC:       return DukeBot_AmmoPickupValue(ps, FREEZE_WEAPON, 40);
        case CRYSTALAMMO__STATIC:      return DukeBot_AmmoPickupValue(ps, SHRINKER_WEAPON, 30);
        case GROWAMMO__STATIC:         return DukeBot_AmmoPickupValue(ps, GROW_WEAPON, 25);
        case AMMO__STATIC:
        case AMMOLOTS__STATIC:         return DukeBot_AmmoPickupValue(ps, PISTOL_WEAPON, 20);
        case DN64TILE34__STATIC:       return DukeBot_AmmoPickupValue(ps, BOWLINGBALL_WEAPON, 25);
        case DN64TILE50__STATIC:       return DukeBot_AmmoPickupValue(ps, MOTORCYCLE_WEAPON, 35);
        case DN64TILE43__STATIC:       return DukeBot_AmmoPickupValue(ps, BOAT_WEAPON, 40);

        case ATOMICHEALTH__STATIC:     return 20 + hurt;
        case FIRSTAID__STATIC:         return ps->inv_amount[GET_FIRSTAID] < 100 ? 25 + hurt / 2 : 0;
        case SIXPAK__STATIC:           return hurt > 0 ? 10 + hurt : 0;
        case COLA__STATIC:             return hurt > 0 ? 5 + hurt / 3 : 0;
        case SHIELD__STATIC:           return ps->inv_amount[GET_SHIELD] < (ps->max_shield_amount > 0 ? ps->max_shield_amount : 100) ? 45 : 0;
        case STEROIDS__STATIC:         return ps->inv_amount[GET_STEROIDS] == 0 ? 15 : 0;
        case HOLODUKE__STATIC:
        case JETPACK__STATIC:
        case HEATSENSOR__STATIC:
        case BOOTS__STATIC:
        case AIRTANK__STATIC:          return 4;
    }

    return 0;
}

static inline int32_t DukeBot_ItemAvailable(int32_t const spriteNum)
{
    spritetype const *const s = &sprite[spriteNum];
    return s->statnum != MAXSTATUS && (s->cstat & 32768) == 0 && s->xrepeat > 0 && (unsigned)s->sectnum < (unsigned)numsectors;
}

//////////////////////////////////////////////////////////////////////////////
// Weapons
//////////////////////////////////////////////////////////////////////////////

struct DukeBotWeaponInfo_t
{
    int32_t base;      // preference
    int32_t minDist;   // too close below this (splash hurts the shooter too)
    int32_t maxDist;   // useless beyond this
    int32_t idealDist; // distance the bot tries to keep
    int32_t splash;
    int32_t projSpeed; // 0 = hitscan
};

static DukeBotWeaponInfo_t DukeBot_WeaponInfo(int32_t const weaponNum)
{
    DukeBotWeaponInfo_t info = { 0, 0, 0, 2048, 0, 0 };

    switch (DYNAMICWEAPONMAP(weaponNum))
    {
        case KNEE_WEAPON__STATIC:        info = { 5,    0,   420,   256, 0,   0 }; break;
        case PISTOL_WEAPON__STATIC:      info = { 30,   0,  9000,  2500, 0,   0 }; break;
        case BOWLINGBALL_WEAPON__STATIC: info = { 40,   0,  9000,  2500, 0,   0 }; break;
        case SHOTGUN_WEAPON__STATIC:     info = { 70,   0,  3500,  1200, 0,   0 }; break;
        case MOTORCYCLE_WEAPON__STATIC:  info = { 78, 900,  6000,  2400, 1, 700 }; break;
        case CHAINGUN_WEAPON__STATIC:    info = { 75,   0,  9000,  2200, 0,   0 }; break;
        case RPG_WEAPON__STATIC:         info = { 85, 2100, 14000, 3800, 1, 640 }; break;  // blast radius 1780
        case BOAT_WEAPON__STATIC:        info = { 88, 1400, 14000, 3500, 1, 600 }; break;
        case DEVISTATOR_WEAPON__STATIC:  info = { 82, 1600, 9000,  3000, 1, 700 }; break;
        case FREEZE_WEAPON__STATIC:      info = { 72,   0,  8000,  2600, 0, 800 }; break;
        case SHRINKER_WEAPON__STATIC:    info = { 62,   0,  7000,  2400, 0, 700 }; break;
        case GROW_WEAPON__STATIC:        info = { 55,   0,  7000,  2400, 0, 700 }; break;
        default: break;  // pipe bombs, trip bombs and the remote: not used by bots
    }

    return info;
}

static int32_t DukeBot_WeaponScore(DukePlayer_t const *const ps, int32_t const weaponNum, int32_t const targetDist, int32_t const targetShrunk)
{
    if (weaponNum != KNEE_WEAPON && !DukeBot_HasWeapon(ps, weaponNum))
        return -1;

    DukeBotWeaponInfo_t const info = DukeBot_WeaponInfo(weaponNum);
    if (info.base <= 0)
        return -1;

    int32_t score = info.base;

    if (targetDist >= 0)
    {
        if (targetDist < info.minDist)
            score -= 70;
        if (targetDist > info.maxDist)
            score -= 40;
        if (weaponNum == SHOTGUN_WEAPON && targetDist < 1600)
            score += 20;
        if (weaponNum == KNEE_WEAPON && targetDist < 360)
            score += 40;
    }

    if (targetShrunk && (weaponNum == SHRINKER_WEAPON || weaponNum == GROW_WEAPON))
        score -= 60;

    if (ps->ammo_amount[weaponNum] <= 2 && weaponNum != KNEE_WEAPON)
        score -= 10;

    return score;
}

//////////////////////////////////////////////////////////////////////////////
// Bot state
//////////////////////////////////////////////////////////////////////////////

#define DUKEBOT_MAX_BLOCKED 4
#define DUKEBOT_RUN_SPEED   80  // same as a gamepad held fully forward while running

enum
{
    BOTGOAL_NONE = 0,
    BOTGOAL_ITEM,
    BOTGOAL_ENEMY,
    BOTGOAL_ROAM,
    BOTGOAL_LASTSEEN,
};

#define DUKEBOT_MAX_PATH 48

struct DukeBotState_t
{
    int32_t target;
    int32_t targetVisible;
    int32_t targetLastSeen;
    vec3_t  targetLastPos;
    int16_t targetLastSect;
    int32_t reaction;
    int32_t aimErrorAng, aimErrorHoriz, aimErrorTimer;
    int32_t acquireClock;  // when the target was last spotted after being out of sight
    int32_t settle, settleSide;  // aim that starts off to one side after spotting the target
    int32_t burstTimer, burstPause;

    int32_t goalKind;
    int32_t goalSprite;
    int32_t goalPlayer;
    vec2_t  goalPos;
    int16_t goalSect;
    int32_t goalTimer;
    int32_t replanTimer;
    int16_t planSect;

    int16_t stepSect;      // next sector on the path, -1 = go straight to the goal
    int16_t stepWall;      // wall of our sector leading to stepSect
    int16_t stepTele;      // transporter sprite leading to stepSect
    uint8_t stepAction;

    // The planned path, kept per bot: the search buffers are shared by all bots.
    int32_t pathLen;
    int16_t pathSect[DUKEBOT_MAX_PATH];
    int16_t pathWall[DUKEBOT_MAX_PATH];
    int16_t pathTele[DUKEBOT_MAX_PATH];
    uint8_t pathAction[DUKEBOT_MAX_PATH];

    vec2_t  detour;        // corner to go round when the straight line is blocked
    int32_t detourTimer;
    int32_t detourValid;

    vec2_t  stuckPos;
    int16_t stuckSect;
    int32_t stuckStepDist;
    int32_t stuckTimer, stuckLevel, unstickTics, unstickAng;
    int32_t arrivedTics;  // standing on an item it cannot take (shrunk, or out of reach)
    int32_t avoidSprite[DUKEBOT_MAX_BLOCKED];  // items it could not get to
    int32_t avoidUntil[DUKEBOT_MAX_BLOCKED];
    int32_t blockedWall[DUKEBOT_MAX_BLOCKED];
    int32_t blockedUntil[DUKEBOT_MAX_BLOCKED];

    int32_t strafeDir, strafeTimer;
    int32_t chargeTics, chargeGoal;
    int32_t openTimer;
    int32_t respawnWait;
    int32_t jumpTimer;
    int32_t itemUseTimer;
    int32_t weaponTimer;
    int32_t lastHealth;
    int32_t lastAttacker;
    int32_t lastHurtClock;
    int32_t wasDead;
};

static DukeBotState_t s_bot[MAXPLAYERS];

static void DukeBot_ResetState(int32_t const playerNum)
{
    DukeBotState_t &b = s_bot[playerNum];
    Bmemset(&b, 0, sizeof(b));
    b.target = -1;
    b.goalSprite = -1;
    b.goalPlayer = -1;
    b.goalSect = -1;
    b.planSect = -1;
    b.stepSect = -1;
    b.stepWall = -1;
    b.stepTele = -1;
    b.lastAttacker = -1;
    b.stuckSect = -1;
    for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
        b.avoidSprite[i] = -1;
    b.strafeDir = (DukeBot_Rand() & 1) ? 1 : -1;
    b.respawnWait = -1;
    b.replanTimer = playerNum;  // spread the path searches over different tics
}

void DukeBot_ResetAll(void)
{
    for (int32_t i = 0; i < MAXPLAYERS; ++i)
        DukeBot_ResetState(i);
}

static int32_t DukeBot_Skill(int32_t const botNum)
{
    int32_t const own = (unsigned)botNum < MAXPLAYERS ? s_botSkill[botNum] : 0;
    return clamp<int32_t>(own > 0 ? own - 1 : g_redSplitDukeMatchBotSkill, 0, 3);
}

static int32_t DukeBot_SkillTurnRate(int32_t const skill)
{
    static int32_t const rates[4] = { 36, 60, 96, 160 };
    return rates[skill];
}

// Bots shoot with auto aim, which puts a bullet on a target up to AUTO_AIM_ANGLE (48) away from
// where they point. So only an aim error beyond that cone misses: the steady error of the lower
// skills is larger than the cone, and skill 3's stays inside it.
static int32_t DukeBot_SkillAimError(int32_t const skill)
{
    static int32_t const errors[4] = { 150, 110, 75, 10 };
    return errors[skill];
}

// After spotting a target (also one that comes out of cover), the aim starts this far off to one
// side and closes in over the given tics, so the first shots tend to miss.
static int32_t DukeBot_SkillSettleError(int32_t const skill)
{
    static int32_t const errors[4] = { 260, 200, 130, 30 };
    return errors[skill];
}

static int32_t DukeBot_SkillSettleTics(int32_t const skill)
{
    static int32_t const tics[4] = { 45, 36, 24, 8 };
    return tics[skill];
}

// Tics of fire and of pause: the lower skills shoot in bursts. Skill 3 holds the trigger.
static int32_t DukeBot_SkillBurst(int32_t const skill, int32_t const pause)
{
    static int32_t const fireTics[4] = { 14, 21, 34, 0 };
    static int32_t const pauseTics[4] = { 12, 9, 6, 0 };
    return pause ? pauseTics[skill] : fireTics[skill];
}

static int32_t DukeBot_SkillReaction(int32_t const skill)
{
    static int32_t const tics[4] = { 24, 16, 9, 4 };
    return tics[skill];
}

static int32_t DukeBot_SkillViewCone(int32_t const skill)
{
    // Half angle of what the bot notices without being shot at (2048 = full turn).
    static int32_t const cones[4] = { 300, 380, 460, 560 };
    return cones[skill];
}

//////////////////////////////////////////////////////////////////////////////
// Senses
//////////////////////////////////////////////////////////////////////////////

static inline vec3_t DukeBot_Eye(DukePlayer_t const *const ps)
{
    return ps->pos;
}

static inline vec3_t DukeBot_Chest(int32_t const playerNum)
{
    DukePlayer_t const *const ps = g_player[playerNum].ps;
    vec3_t chest = ps->pos;
    spritetype const *const s = &sprite[ps->i];

    // A shrunk player is a small target near the floor.
    if (s->yrepeat < 32)
        chest.z = s->z - (4 << 8);
    else
        chest.z += (12 << 8);

    return chest;
}

static int32_t DukeBot_CanSeePlayer(int32_t const botNum, int32_t const otherNum)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    DukePlayer_t const *const os = g_player[otherNum].ps;
    vec3_t const eye   = DukeBot_Eye(ps);
    vec3_t const chest = DukeBot_Chest(otherNum);
    spritetype const *const otherSprite = &sprite[os->i];

    if (cansee(eye.x, eye.y, eye.z, ps->cursectnum, chest.x, chest.y, chest.z, otherSprite->sectnum))
        return 1;

    // Head check: someone behind a low wall.
    return cansee(eye.x, eye.y, eye.z, ps->cursectnum, os->pos.x, os->pos.y, os->pos.z, otherSprite->sectnum);
}

// Is the first thing along the aim line a wall/floor closer than minDist? (splash weapons)
static int32_t DukeBot_AimBlockedWithin(DukePlayer_t const *const ps, int32_t const ang, int32_t const minDist)
{
    hitdata_t hit;
    vec3_t const start = ps->pos;
    int32_t const zvel = fix16_to_int(F16(100) - ps->q16horiz - ps->q16horizoff) << 11;

    hitscan(&start, ps->cursectnum, sintable[(ang + 512) & 2047], sintable[ang & 2047], zvel, &hit, CLIPMASK1);

    if (hit.sprite >= 0 && sprite[hit.sprite].picnum == APLAYER)
        return 0;

    return FindDistance2D(hit.x - start.x, hit.y - start.y) < minDist;
}

static int32_t DukeBot_PickTarget(int32_t const botNum, int32_t *const pVisible)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    DukeBotState_t &b = s_bot[botNum];
    int32_t const myAng = fix16_to_int(ps->q16ang) & 2047;
    int32_t const cone = DukeBot_SkillViewCone(DukeBot_Skill(botNum));

    int32_t best = -1;
    int64_t bestScore = INT64_MAX;

    for (int32_t TRAVERSE_CONNECT(other))
    {
        if (other == botNum || !DukeMatch_PlayerAlive(other) || DukeMatch_IsEliminated(other))
            continue;

        DukePlayer_t const *const os = g_player[other].ps;
        int32_t const dx = os->pos.x - ps->pos.x;
        int32_t const dy = os->pos.y - ps->pos.y;
        int32_t const dist = FindDistance2D(dx, dy);

        int32_t const angDelta = klabs(G_GetAngleDelta(myAng, getangle(dx, dy)));
        int32_t const attackedRecently = b.lastAttacker == other && (int32_t)(g_moveThingsCount - b.lastHurtClock) < REALGAMETICSPERSEC * 3;
        int32_t const current = b.target == other && b.targetVisible;

        // Notice: inside the view cone, very close (heard), shot at us, or already our target.
        if (angDelta > cone && dist > 1536 && !attackedRecently && !current)
            continue;

        if (!DukeBot_CanSeePlayer(botNum, other))
            continue;

        int64_t score = dist;
        if (current)
            score -= 2048;
        if (attackedRecently)
            score -= 3072;
        if (sprite[os->i].yrepeat < 32)  // shrunk: easy frag
            score -= 1024;

        if (score < bestScore)
        {
            bestScore = score;
            best = other;
        }
    }

    *pVisible = best >= 0;
    return best;
}

//////////////////////////////////////////////////////////////////////////////
// Planning
//////////////////////////////////////////////////////////////////////////////

static void DukeBot_ExpireBlocks(DukeBotState_t &b, int32_t *const blocked, int32_t *const blockedCount)
{
    *blockedCount = 0;
    for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
    {
        if (b.blockedUntil[i] > (int32_t)g_moveThingsCount && b.blockedWall[i] >= 0)
            blocked[(*blockedCount)++] = b.blockedWall[i];
        else
            b.blockedWall[i] = -1;
    }
}

static void DukeBot_BlockWall(DukeBotState_t &b, int32_t const wallNum)
{
    if (wallNum < 0)
        return;

    int32_t slot = 0;
    for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
        if (b.blockedUntil[i] < b.blockedUntil[slot])
            slot = i;

    b.blockedWall[slot] = wallNum;
    b.blockedUntil[slot] = g_moveThingsCount + REALGAMETICSPERSEC * 8;
}

static void DukeBot_AvoidSprite(DukeBotState_t &b, int32_t const spriteNum)
{
    if (spriteNum < 0)
        return;

    int32_t slot = 0;
    for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
    {
        if (b.avoidSprite[i] == spriteNum || b.avoidSprite[i] < 0 || (int32_t)(b.avoidUntil[i] - g_moveThingsCount) <= 0)
        {
            slot = i;
            break;
        }
        if (b.avoidUntil[i] < b.avoidUntil[slot])
            slot = i;
    }

    b.avoidSprite[slot] = spriteNum;
    b.avoidUntil[slot] = g_moveThingsCount + REALGAMETICSPERSEC * 15;
}

static int32_t DukeBot_Avoided(DukeBotState_t const &b, int32_t const spriteNum)
{
    for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
        if (b.avoidSprite[i] == spriteNum && (int32_t)(b.avoidUntil[i] - g_moveThingsCount) > 0)
            return 1;
    return 0;
}

static int32_t DukeBot_HealthLow(DukePlayer_t const *const ps)
{
    return sprite[ps->i].extra < 45;
}

static int32_t DukeBot_ArmedWell(DukePlayer_t const *const ps)
{
    static int32_t const goodWeapons[] = { 2, 3, 4, 7, 9, 13, 14 };
    for (int32_t const w : goodWeapons)
        if (DukeBot_HasWeapon(ps, w) && ps->ammo_amount[w] >= 5)
            return 1;
    return 0;
}

// Copies the path to the goal out of the shared search buffers, first step first.
static void DukeBot_StorePath(int32_t const botNum)
{
    DukeBotState_t &b = s_bot[botNum];
    int32_t const startSect = b.planSect;

    b.pathLen = 0;
    if (b.goalSect < 0 || b.goalSect == startSect || !Nav_Reached(b.goalSect))
        return;

    static int16_t chain[MAXSECTORS];
    int32_t chainLen = 0;
    for (int32_t sectNum = b.goalSect; sectNum >= 0 && sectNum != startSect && chainLen < MAXSECTORS; sectNum = s_navParent[sectNum])
        chain[chainLen++] = sectNum;

    // Long paths keep their first part; the bot plans again long before it gets to the end.
    for (int32_t i = chainLen - 1; i >= 0 && b.pathLen < DUKEBOT_MAX_PATH; --i)
    {
        int32_t const sectNum = chain[i];
        b.pathSect[b.pathLen]   = sectNum;
        b.pathWall[b.pathLen]   = s_navParentWall[sectNum];
        b.pathTele[b.pathLen]   = s_navParentTele[sectNum];
        b.pathAction[b.pathLen] = s_navParentAction[sectNum];
        ++b.pathLen;
    }

    // Two openings into the same sector often cost about the same, and the cheaper one changes
    // as the bot walks: keep the one it was already heading for, so it does not turn back and forth.
    int32_t const oldWall = b.stepWall;
    if (b.pathLen > 0 && oldWall >= 0 && b.stepTele < 0 && b.pathTele[0] < 0 && b.pathSect[0] == b.stepSect
        && b.pathWall[0] != oldWall && oldWall >= sector[startSect].wallptr
        && oldWall < sector[startSect].wallptr + sector[startSect].wallnum && wall[oldWall].nextsector == b.stepSect
        && s_navWallPenalty[oldWall] == 0)
    {
        int32_t blockedNow = 0;
        for (int32_t i = 0; i < DUKEBOT_MAX_BLOCKED; ++i)
            if (b.blockedWall[i] == oldWall && b.blockedUntil[i] > (int32_t)g_moveThingsCount)
                blockedNow = 1;

        uint8_t action;
        int32_t penalty;
        if (!blockedNow && Nav_EdgePassable(startSect, oldWall, &action, &penalty))
        {
            b.pathWall[0] = oldWall;
            b.pathAction[0] = action;
        }
    }
}

// Choose what to walk to: an item, an enemy, or a random spot. Runs a path search.
static void DukeBot_Plan(int32_t const botNum)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    DukeBotState_t &b = s_bot[botNum];

    int32_t blocked[DUKEBOT_MAX_BLOCKED];
    int32_t blockedCount;
    DukeBot_ExpireBlocks(b, blocked, &blockedCount);

    vec2_t const myPos = { ps->pos.x, ps->pos.y };
    Nav_Search(ps->cursectnum, myPos, blocked, blockedCount);
    b.planSect = ps->cursectnum;

    int32_t const armed = DukeBot_ArmedWell(ps);
    int32_t const healthLow = DukeBot_HealthLow(ps);
    int32_t const shrunk = sprite[ps->i].yrepeat < 32;

    int32_t bestKind = BOTGOAL_NONE, bestSprite = -1, bestPlayer = -1, bestSect = -1, bestCost = 0;
    vec2_t bestPos = myPos;
    int64_t bestScore = 0;

    // Keep the current goal unless something clearly better turns up.
    int32_t const keepBonus = 130;

    static int32_t const itemStats[] = { STAT_ACTOR, STAT_ZOMBIEACTOR };
    for (int32_t const statNum : itemStats)
    {
        for (int32_t spriteNum = headspritestat[statNum]; spriteNum >= 0; spriteNum = nextspritestat[spriteNum])
        {
            if (!DukeBot_ItemAvailable(spriteNum) || DukeBot_Avoided(b, spriteNum))
                continue;

            int32_t value = DukeBot_ItemValue(ps, spriteNum);
            if (value <= 0)
                continue;

            if (healthLow)
            {
                switch (DYNAMICTILEMAP(sprite[spriteNum].picnum))
                {
                    case ATOMICHEALTH__STATIC:
                    case FIRSTAID__STATIC:
                    case SIXPAK__STATIC:
                    case COLA__STATIC:
                    case SHIELD__STATIC:
                        value *= 2;
                        break;
                }
            }

            spritetype const *const s = &sprite[spriteNum];
            vec2_t const pos = { s->x, s->y };
            int32_t const cost = Nav_CostTo(s->sectnum, pos);
            if (cost >= NAV_UNREACHABLE)
                continue;

            int64_t score = (int64_t)value * 100000 / (cost + 1500);
            if (b.goalKind == BOTGOAL_ITEM && b.goalSprite == spriteNum)
                score = score * keepBonus / 100;

            if (score > bestScore)
            {
                bestScore = score;
                bestKind = BOTGOAL_ITEM;
                bestSprite = spriteNum;
                bestPlayer = -1;
                bestSect = s->sectnum;
                bestPos = pos;
                bestCost = cost;
            }
        }
    }

    // Hunt: bots know roughly where everyone is, but the less armed the less they want a fight.
    if (!shrunk)
    {
        int32_t const huntValue = healthLow ? 8 : (armed ? 70 : 30);

        for (int32_t TRAVERSE_CONNECT(other))
        {
            if (other == botNum || !DukeMatch_PlayerAlive(other) || DukeMatch_IsEliminated(other))
                continue;

            DukePlayer_t const *const os = g_player[other].ps;
            vec2_t const pos = { os->pos.x, os->pos.y };
            int32_t const cost = Nav_CostTo(os->cursectnum, pos);
            if (cost >= NAV_UNREACHABLE)
                continue;

            int32_t value = huntValue;
            if (sprite[os->i].yrepeat < 32)
                value += 60;  // shrunk: go stomp
            if (b.lastAttacker == other && (int32_t)(g_moveThingsCount - b.lastHurtClock) < REALGAMETICSPERSEC * 5)
                value += 30;

            int64_t score = (int64_t)value * 100000 / (cost + 1500);
            if (b.goalKind == BOTGOAL_ENEMY && b.goalPlayer == other)
                score = score * keepBonus / 100;

            if (score > bestScore)
            {
                bestScore = score;
                bestKind = BOTGOAL_ENEMY;
                bestSprite = -1;
                bestPlayer = other;
                bestSect = os->cursectnum;
                bestPos = pos;
                bestCost = cost;
            }
        }
    }

    // Chase the last place we saw our target for a while.
    if (b.target >= 0 && !b.targetVisible && (int32_t)(g_moveThingsCount - b.targetLastSeen) < REALGAMETICSPERSEC * 4
        && !shrunk && !healthLow)
    {
        vec2_t const pos = { b.targetLastPos.x, b.targetLastPos.y };
        int32_t const cost = Nav_CostTo(b.targetLastSect, pos);
        if (cost < NAV_UNREACHABLE)
        {
            int64_t const score = (int64_t)90 * 100000 / (cost + 1500);
            if (score > bestScore)
            {
                bestScore = score;
                bestKind = BOTGOAL_LASTSEEN;
                bestSprite = -1;
                bestPlayer = -1;
                bestSect = b.targetLastSect;
                bestPos = pos;
                bestCost = cost;
            }
        }
    }

    if (bestKind == BOTGOAL_NONE)
    {
        // Roam to a random reachable spawn point.
        if (b.goalKind == BOTGOAL_ROAM && b.goalTimer > 0 && Nav_Reached(b.goalSect))
        {
            DukeBot_StorePath(botNum);
            return;
        }

        for (int32_t tries = 0; tries < 8 && g_playerSpawnCnt > 0; ++tries)
        {
            playerspawn_t const &spawn = g_playerSpawnPoints[DukeBot_RandRange(g_playerSpawnCnt)];
            if (spawn.sect != ps->cursectnum && Nav_Reached(spawn.sect))
            {
                bestKind = BOTGOAL_ROAM;
                bestSect = spawn.sect;
                bestPos.x = spawn.pos.x;
                bestPos.y = spawn.pos.y;
                bestCost = Nav_CostTo(spawn.sect, bestPos);
                break;
            }
        }

        if (bestKind == BOTGOAL_NONE)
        {
            b.goalKind = BOTGOAL_NONE;
            b.goalSect = -1;
            return;
        }
    }

    if (bestKind != b.goalKind || bestSprite != b.goalSprite || bestPlayer != b.goalPlayer)
    {
        // Time to get there: a running player covers about 24 units a tic; plus some slack.
        b.goalTimer = clamp<int32_t>(REALGAMETICSPERSEC * 3 + bestCost / 20, REALGAMETICSPERSEC * 4, REALGAMETICSPERSEC * 25);
        DMLOG(2, "%s goal %s %d (sector %d)\n", DukeMatch_PlayerName(botNum),
              bestKind == BOTGOAL_ITEM ? "item" : bestKind == BOTGOAL_ENEMY ? "enemy" : bestKind == BOTGOAL_LASTSEEN ? "lastseen" : "roam",
              bestKind == BOTGOAL_ITEM ? sprite[bestSprite].picnum : bestPlayer, bestSect);
    }

    b.goalKind   = bestKind;
    b.goalSprite = bestSprite;
    b.goalPlayer = bestPlayer;
    b.goalSect   = bestSect;
    b.goalPos    = bestPos;

    DukeBot_StorePath(botNum);
}

// Recompute the next step towards the current goal from the last search.
static void DukeBot_UpdateStep(int32_t const botNum)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    DukeBotState_t &b = s_bot[botNum];

    b.stepSect = -1;
    b.stepWall = -1;
    b.stepTele = -1;
    b.stepAction = NAV_ACT_NONE;

    if (b.goalKind == BOTGOAL_NONE || b.goalSect < 0 || ps->cursectnum == b.goalSect)
        return;

    // Where are we on the path? At its start, or in one of its sectors.
    int32_t next = -1;
    if (ps->cursectnum == b.planSect)
        next = 0;
    else
    {
        for (int32_t i = 0; i < b.pathLen; ++i)
            if (b.pathSect[i] == ps->cursectnum)
            {
                next = i + 1;
                break;
            }
    }

    if (next < 0 || next >= b.pathLen)
    {
        b.replanTimer = 0;  // off the path, or at its end before the goal: search again
        return;
    }

    b.stepSect   = b.pathSect[next];
    b.stepWall   = b.pathWall[next];
    b.stepTele   = b.pathTele[next];
    b.stepAction = b.pathAction[next];
}

// Point to walk to for the current step.
static vec2_t DukeBot_StepPoint(int32_t const botNum, int32_t *const pFinal)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    DukeBotState_t &b = s_bot[botNum];
    vec2_t const me = { ps->pos.x, ps->pos.y };

    *pFinal = 0;

    if (b.stepTele >= 0)
    {
        vec2_t const p = { sprite[b.stepTele].x, sprite[b.stepTele].y };
        return p;
    }

    if (b.stepWall >= 0)
    {
        walltype const *const w = &wall[b.stepWall];
        vec2_t const a = { w->x, w->y };
        vec2_t const c = { wall[w->point2].x, wall[w->point2].y };
        int32_t const dx = c.x - a.x, dy = c.y - a.y;
        int32_t const len = max(1, FindDistance2D(dx, dy));

        // Closest point of the opening, kept away from its ends: the player is 164 units wide
        // each way from its center.
        int64_t t = ((int64_t)(me.x - a.x) * dx + (int64_t)(me.y - a.y) * dy) * 1024 / ((int64_t)len * len);
        int32_t const margin = min(len / 2, 224) * 1024 / len;
        t = clamp<int64_t>(t, margin, 1024 - margin);

        vec2_t const onWall = { a.x + (int32_t)(dx * t / 1024), a.y + (int32_t)(dy * t / 1024) };

        // Push the point into the next sector. Sector walls run clockwise on the map (y down), so
        // our own sector is at (-dy, dx) from the wall and the next one at (dy, -dx). Thin
        // sectors (stairs) get a shorter push, so the point stays in the step's sector.
        static int32_t const pushes[] = { 192, 96, 32 };
        vec2_t p = onWall;
        for (int32_t const push : pushes)
        {
            p.x = onWall.x + dy * push / len;
            p.y = onWall.y - dx * push / len;
            if (inside(p.x, p.y, b.stepSect) == 1)
                break;
        }
        return p;
    }

    *pFinal = 1;
    return b.goalPos;
}

static int32_t s_lineClearWhy, s_lineClearWhat;  // debug: why the last DukeBot_LineClear failed

// Blocking sprites (pillars, crates, ...) of a sector in the way of the segment a-b?
static int32_t DukeBot_SpriteBlocks(int32_t const sectNum, vec2_t const a, vec2_t const b)
{
    int64_t const rx = b.x - a.x, ry = b.y - a.y;
    int64_t const len2 = max<int64_t>(1, rx * rx + ry * ry);

    for (int32_t i = headspritesect[sectNum]; i >= 0; i = nextspritesect[i])
    {
        spritetype const *const s = &sprite[i];
        if ((s->cstat & (1 | 32768)) != 1 || (s->cstat & 48) == 32 || s->statnum == STAT_PLAYER || s->picnum == APLAYER)
            continue;

        if ((s->cstat & 48) == 16)
        {
            // Wall sprite: a thin wall of its own.
            int32_t const half = tilesiz[s->picnum].x * s->xrepeat / 8;
            int32_t const ux = sintable[s->ang & 2047], uy = sintable[(s->ang + 1536) & 2047];
            vec2_t const e1 = { s->x - mulscale14(ux, half), s->y - mulscale14(uy, half) };
            vec2_t const e2 = { s->x + mulscale14(ux, half), s->y + mulscale14(uy, half) };
            int64_t const sx = e2.x - e1.x, sy = e2.y - e1.y;
            int64_t const den = rx * sy - ry * sx;
            if (den != 0)
            {
                int64_t const qx = e1.x - a.x, qy = e1.y - a.y;
                double const tt = (double)(qx * sy - qy * sx) / (double)den;
                double const uu = (double)(qx * ry - qy * rx) / (double)den;
                if (tt >= 0.0 && tt <= 1.0 && uu >= -0.05 && uu <= 1.05)
                {
                    s_lineClearWhy = 1, s_lineClearWhat = i;
                    return 1;
                }
            }
            continue;
        }

        int64_t t = ((int64_t)(s->x - a.x) * rx + (int64_t)(s->y - a.y) * ry) * 1024 / len2;
        t = clamp<int64_t>(t, 0, 1024);
        int32_t const px = a.x + (int32_t)(rx * t / 1024), py = a.y + (int32_t)(ry * t / 1024);
        if (FindDistance2D(s->x - px, s->y - py) < (s->clipdist << 2) + 128)
        {
            s_lineClearWhy = 1, s_lineClearWhat = i;
            return 1;
        }
    }
    return 0;
}

// Can the bot walk straight from (from, fromSect) to (to, toSect)? Follows the segment through the
// sectors it crosses: every crossing must be a walkable opening (no wall, railing, high step or low
// ceiling), and no blocking sprite may stand in the way. okWall may need a jump, a door or a lift:
// that is the opening of the planned step, the bot takes care of it there.
static int32_t DukeBot_LineClear(vec2_t const from, int32_t const fromSect, vec2_t const to, int32_t const toSect, int32_t const okWall)
{
    if ((unsigned)fromSect >= (unsigned)numsectors || (unsigned)toSect >= (unsigned)numsectors)
        return 0;

    int64_t const rx = to.x - from.x, ry = to.y - from.y;
    int32_t sectNum = fromSect;
    double tPos = 0.0;

    for (int32_t guard = 0; guard < 32; ++guard)
    {
        if (DukeBot_SpriteBlocks(sectNum, from, to))
            return 0;

        // Where does the segment leave this sector?
        int32_t exitWall = -1;
        double exitT = 2.0;
        int32_t const startWall = sector[sectNum].wallptr;
        int32_t const endWall = startWall + sector[sectNum].wallnum;

        for (int32_t w = startWall; w < endWall; ++w)
        {
            int64_t const sx = wall[wall[w].point2].x - wall[w].x, sy = wall[wall[w].point2].y - wall[w].y;
            int64_t const den = rx * sy - ry * sx;
            if (den == 0)
                continue;

            int64_t const qx = wall[w].x - from.x, qy = wall[w].y - from.y;
            double const t = (double)(qx * sy - qy * sx) / (double)den;
            double const u = (double)(qx * ry - qy * rx) / (double)den;
            if (u < 0.0 || u > 1.0 || t <= tPos + 1e-6 || t > 1.0 || t >= exitT)
                continue;

            exitT = t;
            exitWall = w;
        }

        if (exitWall < 0)
        {
            s_lineClearWhy = 5, s_lineClearWhat = sectNum;
            return sectNum == toSect;  // the segment ends in this sector
        }

        s_lineClearWhat = exitWall;
        int32_t const nextSect = wall[exitWall].nextsector;
        if (nextSect < 0)
            return s_lineClearWhy = 2, 0;

        uint8_t action;
        int32_t penalty;
        if (!Nav_EdgePassable(sectNum, exitWall, &action, &penalty))
            return s_lineClearWhy = 3, 0;
        if ((action & ~NAV_ACT_CROUCH) != 0 && exitWall != okWall)
            return s_lineClearWhy = 4, 0;

        sectNum = nextSect;
        tPos = exitT;
    }

    return 0;
}

// Sectors are often not convex (L-shaped rooms, pillars): when the straight line to the steering
// point is blocked, walk to the corner of our sector that gets us there instead.
static int32_t DukeBot_FindDetour(int32_t const botNum, vec2_t const target, int32_t const targetSect, int32_t const okWall, vec2_t *const pOut)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;
    int32_t const sectNum = ps->cursectnum;
    vec2_t const me = { ps->pos.x, ps->pos.y };

    int32_t const startWall = sector[sectNum].wallptr;
    int32_t const endWall   = startWall + sector[sectNum].wallnum;

    int32_t bestCost = INT32_MAX;
    for (int32_t w = startWall; w < endWall; ++w)
    {
        // Corner at the start of wall w; the previous wall of the same loop ends there.
        int32_t prev = w - 1;
        if (prev < startWall || wall[prev].point2 != w)
        {
            // w starts a loop: find the loop's last wall.
            prev = w;
            while (wall[prev].point2 != w && prev + 1 < endWall)
                ++prev;
        }

        vec2_t const v = { wall[w].x, wall[w].y };
        int32_t const d1x = wall[w].x - wall[prev].x, d1y = wall[w].y - wall[prev].y;
        int32_t const d2x = wall[wall[w].point2].x - wall[w].x, d2y = wall[wall[w].point2].y - wall[w].y;
        int32_t const l1 = max(1, FindDistance2D(d1x, d1y)), l2 = max(1, FindDistance2D(d2x, d2y));

        // Inward normals of both walls, summed: points into the sector, away from the corner.
        int32_t nx = -d1y * 1024 / l1 - d2y * 1024 / l2;
        int32_t ny = d1x * 1024 / l1 + d2x * 1024 / l2;
        int32_t const nl = FindDistance2D(nx, ny);
        if (nl < 64)
            continue;

        vec2_t const c = { v.x + nx * 320 / nl, v.y + ny * 320 / nl };
        if (inside(c.x, c.y, sectNum) != 1)
            continue;

        int32_t const toCorner = FindDistance2D(c.x - me.x, c.y - me.y);
        if (toCorner < 224)
            continue;

        int32_t cost = toCorner + FindDistance2D(target.x - c.x, target.y - c.y);
        if (cost >= bestCost)
            continue;
        if (!DukeBot_LineClear(c, sectNum, target, targetSect, okWall))
            cost += 8192;
        if (cost >= bestCost || !DukeBot_LineClear(me, sectNum, c, sectNum, -1))
            continue;

        bestCost = cost;
        *pOut = c;
    }

    return bestCost != INT32_MAX;
}

//////////////////////////////////////////////////////////////////////////////
// Input
//////////////////////////////////////////////////////////////////////////////

static void DukeBot_SetMove(input_t *const out, DukePlayer_t const *const ps, int32_t const moveAng, int32_t const speed)
{
    int32_t const facing = fix16_to_int(ps->q16ang) & 2047;

    out->fvel = mulscale9(speed, sintable[(moveAng + 512) & 2047]) + ps->fric.x;
    out->svel = mulscale9(speed, sintable[moveAng & 2047]) + ps->fric.y;

    if (speed != 0)
    {
        int32_t const rel = (moveAng - facing) & 2047;
        int32_t const fwd = sintable[(rel + 512) & 2047];
        int32_t const side = sintable[rel];
        out->extbits = (fwd > 4096) | ((fwd < -4096) << 1) | ((side > 4096) << 2) | ((side < -4096) << 3);
    }
}

static void DukeBot_Turn(input_t *const out, DukePlayer_t const *const ps, int32_t const wantAng, int32_t const rate)
{
    int32_t const facing = fix16_to_int(ps->q16ang) & 2047;
    int32_t const delta = G_GetAngleDelta(facing, wantAng & 2047);
    out->q16avel = fix16_from_int(clamp<int32_t>(delta, -rate, rate));
}

static void DukeBot_Pitch(input_t *const out, DukePlayer_t const *const ps, int32_t const wantHoriz)
{
    int32_t const horiz = fix16_to_int(ps->q16horiz);
    int32_t const delta = clamp<int32_t>(wantHoriz, 0, 200) - horiz;
    out->q16horz = fix16_from_int(clamp<int32_t>(delta / 2 + ksgn(delta), -24, 24));
}

static int32_t DukeBot_ChooseWeapon(int32_t const botNum, int32_t const targetDist, int32_t const targetShrunk)
{
    DukePlayer_t const *const ps = g_player[botNum].ps;

    int32_t bestWeapon = -1, bestScore = -1;
    for (int32_t weaponNum = 0; weaponNum < MAX_WEAPONS; ++weaponNum)
    {
        int32_t score = DukeBot_WeaponScore(ps, weaponNum, targetDist, targetShrunk);
        if (weaponNum == ps->curr_weapon && score >= 0)
            score += 12;  // hysteresis
        if (score > bestScore)
        {
            bestScore = score;
            bestWeapon = weaponNum;
        }
    }

    return bestWeapon;
}

static void DukeBot_SelectWeapon(int32_t const botNum, int32_t const weaponNum)
{
    DukePlayer_t *const ps = g_player[botNum].ps;
    DukeBotState_t &b = s_bot[botNum];

    if (weaponNum < 0 || weaponNum == ps->curr_weapon || b.weaponTimer > 0 || b.chargeTics > 0)
        return;

    if (ps->kickback_pic != 0 || ps->weapon_pos != 0 || ps->holster_weapon || ps->wantweaponfire >= 0)
        return;

    // Same as picking it on the weapon wheel: P_HandleKeys/P_CheckWeapon do the switch.
    ps->wantweaponfire = weaponNum;
    b.weaponTimer = REALGAMETICSPERSEC;
    DMLOG(2, "%s switches to weapon %d\n", DukeMatch_PlayerName(botNum), weaponNum);
}

static void DukeBot_DeadInput(int32_t const botNum, input_t *const out)
{
    DukeBotState_t &b = s_bot[botNum];

    if (!b.wasDead)
    {
        b.wasDead = 1;
        b.respawnWait = REALGAMETICSPERSEC * 2 + 6 + DukeBot_RandRange(REALGAMETICSPERSEC);
        b.target = -1;
        b.goalKind = BOTGOAL_NONE;
        b.chargeTics = 0;
    }

    if (b.respawnWait > 0)
    {
        --b.respawnWait;
        return;
    }

    // The respawn button is edge triggered: tap it.
    if ((g_moveThingsCount & 3) == 0)
        out->bits |= BIT(SK_OPEN);
}

static void DukeBot_Think(int32_t const botNum, input_t *const out)
{
    DukePlayer_t *const ps = g_player[botNum].ps;
    spritetype const *const mySprite = &sprite[ps->i];
    DukeBotState_t &b = s_bot[botNum];

    if (b.wasDead)
    {
        b.wasDead = 0;
        b.lastHealth = mySprite->extra;
        b.stuckLevel = 0;
        b.replanTimer = 0;
        b.planSect = -1;
    }

    // Who hurt us?
    if (mySprite->extra < b.lastHealth)
    {
        int32_t const attacker = ps->frag_ps;
        if ((unsigned)attacker < MAXPLAYERS && attacker != botNum)
        {
            b.lastAttacker = attacker;
            b.lastHurtClock = g_moveThingsCount;
        }
    }
    b.lastHealth = mySprite->extra;

    if (b.weaponTimer > 0)
        --b.weaponTimer;
    if (b.goalTimer > 0)
        --b.goalTimer;
    if (b.itemUseTimer > 0)
        --b.itemUseTimer;

    int32_t const skill  = DukeBot_Skill(botNum);
    int32_t const shrunk = mySprite->yrepeat < 32;
    int32_t const facing = fix16_to_int(ps->q16ang) & 2047;
    int32_t const underwater = (unsigned)ps->cursectnum < (unsigned)numsectors && sector[ps->cursectnum].lotag == ST_2_UNDERWATER;

    out->bits |= BIT(SK_AIMMODE);

    // --- Target ---
    int32_t visible = 0;
    int32_t const target = DukeBot_PickTarget(botNum, &visible);

    if (target >= 0)
    {
        if (target != b.target || !b.targetVisible)
        {
            b.reaction = DukeBot_SkillReaction(skill) + DukeBot_RandRange(DukeBot_SkillReaction(skill) / 2 + 1);
            b.acquireClock = g_moveThingsCount;
            b.settle = DukeBot_SkillSettleTics(skill);
            b.settleSide = (DukeBot_Rand() & 1) ? 1 : -1;
            b.aimErrorTimer = 0;
            b.burstPause = 0;
            b.burstTimer = DukeBot_SkillBurst(skill, 0);
            if (target != b.target)
                DMLOG(2, "%s sees %s\n", DukeMatch_PlayerName(botNum), DukeMatch_PlayerName(target));
        }
        b.target = target;
        b.targetVisible = 1;
        b.targetLastSeen = g_moveThingsCount;
        b.targetLastPos = g_player[target].ps->pos;
        b.targetLastSect = g_player[target].ps->cursectnum;
    }
    else
    {
        b.targetVisible = 0;
        if (b.target >= 0 && (!DukeMatch_PlayerAlive(b.target) || (int32_t)(g_moveThingsCount - b.targetLastSeen) > REALGAMETICSPERSEC * 4))
            b.target = -1;
    }

    if (b.reaction > 0)
        --b.reaction;

    // --- Planning ---
    int32_t goalGone = 0;
    if (b.goalKind == BOTGOAL_ITEM && (b.goalSprite < 0 || !DukeBot_ItemAvailable(b.goalSprite) || DukeBot_ItemValue(ps, b.goalSprite) <= 0))
        goalGone = 1;
    if (b.goalKind == BOTGOAL_ENEMY && !DukeMatch_PlayerAlive(b.goalPlayer))
        goalGone = 1;
    if (b.goalKind == BOTGOAL_ENEMY && DukeMatch_PlayerAlive(b.goalPlayer))
    {
        b.goalPos.x = g_player[b.goalPlayer].ps->pos.x;
        b.goalPos.y = g_player[b.goalPlayer].ps->pos.y;
        if (g_player[b.goalPlayer].ps->cursectnum != b.goalSect)
        {
            b.goalSect = g_player[b.goalPlayer].ps->cursectnum;
            b.replanTimer = 0;  // goal moved to another sector: search again
        }
    }
    if ((b.goalKind == BOTGOAL_ROAM || b.goalKind == BOTGOAL_LASTSEEN) && ps->cursectnum == b.goalSect
        && FindDistance2D(b.goalPos.x - ps->pos.x, b.goalPos.y - ps->pos.y) < 512)
        goalGone = 1;
    if (b.goalTimer <= 0 && b.goalKind != BOTGOAL_NONE)
    {
        // Out of time: an item it did not get to is skipped for a while.
        if (b.goalKind == BOTGOAL_ITEM && !goalGone)
        {
            DukeBot_AvoidSprite(b, b.goalSprite);
            DMLOG(2, "%s gives up on item %d\n", DukeMatch_PlayerName(botNum), b.goalSprite);
        }
        goalGone = 1;
    }

    if (--b.replanTimer <= 0 || goalGone)
    {
        if (goalGone)
            b.goalKind = BOTGOAL_NONE;
        DukeBot_Plan(botNum);
        b.replanTimer = REALGAMETICSPERSEC / 2 + (botNum & 3);
    }

    DukeBot_UpdateStep(botNum);

    // --- Movement target ---
    int32_t finalStep = 0;
    vec2_t steer = DukeBot_StepPoint(botNum, &finalStep);
    int32_t wantMove = b.goalKind != BOTGOAL_NONE;

    // Just came out of the transporter we want to take: it only works again once we leave its
    // sector, so step out through the nearest opening first.
    if (wantMove && b.stepTele >= 0 && ps->transporter_hold != 0 && ps->cursectnum == sprite[b.stepTele].sectnum)
    {
        int32_t bestDist = INT32_MAX;
        int32_t const startWall = sector[ps->cursectnum].wallptr;
        for (int32_t w = startWall; w < startWall + sector[ps->cursectnum].wallnum; ++w)
        {
            uint8_t action;
            int32_t penalty;
            if (wall[w].nextsector < 0 || !Nav_EdgePassable(ps->cursectnum, w, &action, &penalty) || (action & ~NAV_ACT_CROUCH))
                continue;

            vec2_t const mid = Nav_WallMid(w);
            int32_t const d = FindDistance2D(mid.x - ps->pos.x, mid.y - ps->pos.y);
            if (d < bestDist)
            {
                int32_t const dx = wall[wall[w].point2].x - wall[w].x, dy = wall[wall[w].point2].y - wall[w].y;
                int32_t const len = max(1, FindDistance2D(dx, dy));
                bestDist = d;
                steer.x = mid.x + dy * 256 / len;
                steer.y = mid.y - dx * 256 / len;
            }
        }
        finalStep = 0;
    }

    // Doors, jumps and the like are done at the opening itself, wherever the detours go.
    int32_t const stepPointDist = FindDistance2D(steer.x - ps->pos.x, steer.y - ps->pos.y);
    int32_t const stepPointAng = getangle(steer.x - ps->pos.x, steer.y - ps->pos.y);

    if (wantMove && (b.stepTele < 0 || ps->transporter_hold == 0))
    {
        vec2_t const me = { ps->pos.x, ps->pos.y };
        int32_t const steerSect = b.stepTele >= 0 ? sprite[b.stepTele].sectnum : finalStep ? b.goalSect : b.stepSect;

        if (b.detourValid && (b.detourTimer <= 0 || FindDistance2D(b.detour.x - me.x, b.detour.y - me.y) < 200))
            b.detourValid = 0;
        if (b.detourTimer > 0)
            --b.detourTimer;

        // Look again every few tics: a straight line wins as soon as it is free.
        if (((g_moveThingsCount + botNum) & 3) == 0 || !b.detourValid)
        {
            if (DukeBot_LineClear(me, ps->cursectnum, steer, steerSect, b.stepWall))
                b.detourValid = 0;
            else if (!b.detourValid && DukeBot_FindDetour(botNum, steer, steerSect, b.stepWall, &b.detour))
            {
                b.detourValid = 1;
                b.detourTimer = REALGAMETICSPERSEC * 2;
            }
        }

        if (b.detourValid)
        {
            steer = b.detour;
            finalStep = 0;
        }
    }
    else
        b.detourValid = 0;

    int32_t const steerDist = FindDistance2D(steer.x - ps->pos.x, steer.y - ps->pos.y);
    int32_t moveAng = getangle(steer.x - ps->pos.x, steer.y - ps->pos.y);
    int32_t speed = DUKEBOT_RUN_SPEED;

    if (finalStep && steerDist < 64)
    {
        wantMove = 0;

        // On the item and it is still there: a shrunk player cannot take items, and some sit
        // out of reach above or below. Skip it for a while.
        if (b.goalKind == BOTGOAL_ITEM && ++b.arrivedTics > REALGAMETICSPERSEC)
        {
            DMLOG(2, "%s cannot take item %d\n", DukeMatch_PlayerName(botNum), b.goalSprite);
            DukeBot_AvoidSprite(b, b.goalSprite);
            b.goalKind = BOTGOAL_NONE;
            b.replanTimer = 0;
            b.arrivedTics = 0;
        }
    }
    else
        b.arrivedTics = 0;

    // --- Combat ---
    int32_t faceAng = moveAng;
    int32_t wantHoriz = 100;
    int32_t fire = 0;
    int32_t const targetAlive = b.target >= 0 && DukeMatch_PlayerAlive(b.target);

    if (targetAlive && b.targetVisible)
    {
        ++s_statEngagedTics[botNum];

        DukePlayer_t const *const ts = g_player[b.target].ps;
        vec3_t const chest = DukeBot_Chest(b.target);
        int32_t const dx = chest.x - ps->pos.x;
        int32_t const dy = chest.y - ps->pos.y;
        int32_t const dist = max(1, FindDistance2D(dx, dy));
        int32_t const targetShrunk = sprite[ts->i].yrepeat < 32;

        int32_t const weaponNum = DukeBot_ChooseWeapon(botNum, dist, targetShrunk);
        DukeBot_SelectWeapon(botNum, weaponNum);
        DukeBotWeaponInfo_t const info = DukeBot_WeaponInfo(ps->curr_weapon);

        // Lead moving targets with slow projectiles.
        int32_t aimX = chest.x, aimY = chest.y;
        if (info.projSpeed > 0 && skill >= 1)
        {
            int32_t const leadTics = min(dist / info.projSpeed, 24);
            aimX += mulscale14(ts->vel.x, leadTics);
            aimY += mulscale14(ts->vel.y, leadTics);
        }

        if (--b.aimErrorTimer <= 0)
        {
            int32_t const err = DukeBot_SkillAimError(skill);
            b.aimErrorAng = DukeBot_RandSigned(err);
            b.aimErrorHoriz = DukeBot_RandSigned(err / 6);
            b.aimErrorTimer = 6 + DukeBot_RandRange(12);
        }

        int32_t settleError = 0;
        if (b.settle > 0)
        {
            settleError = b.settleSide * DukeBot_SkillSettleError(skill) * b.settle / DukeBot_SkillSettleTics(skill);
            --b.settle;
        }

        int32_t const aimAng = (getangle(aimX - ps->pos.x, aimY - ps->pos.y) + b.aimErrorAng + settleError) & 2047;
        faceAng = aimAng;
        wantHoriz = 100 - scale(chest.z - ps->pos.z, 8, dist) + b.aimErrorHoriz;

        int32_t const aimDelta = klabs(G_GetAngleDelta(facing, aimAng));
        int32_t const fireCone = 48 + (info.splash ? 0 : 16);

        if (targetShrunk && !shrunk)
        {
            // Run over and stomp it instead of wasting ammo.
            steer.x = ts->pos.x;
            steer.y = ts->pos.y;
            moveAng = getangle(steer.x - ps->pos.x, steer.y - ps->pos.y);
            wantMove = 1;
            fire = dist > 3000 && ps->curr_weapon != SHRINKER_WEAPON && ps->curr_weapon != GROW_WEAPON;
        }
        else if (!shrunk && b.reaction <= 0 && aimDelta < fireCone && s_matchTics > REALGAMETICSPERSEC * 3 / 2)
        {
            fire = 1;

            if (info.splash && (dist < info.minDist || DukeBot_AimBlockedWithin(ps, facing, info.minDist)))
                fire = 0;
            if (ps->curr_weapon == KNEE_WEAPON && dist > 420)
                fire = 0;
            // Pipe bombs, trip bombs, the remote: a pickup can switch to them; never use them.
            if (info.base <= 0 && ps->curr_weapon != KNEE_WEAPON)
                fire = 0;

            // Bursts: hold the trigger, then let go for a moment.
            if (fire && DukeBot_SkillBurst(skill, 0) > 0)
            {
                if (--b.burstTimer <= 0)
                {
                    b.burstPause = !b.burstPause;
                    int32_t const length = DukeBot_SkillBurst(skill, b.burstPause);
                    b.burstTimer = length + DukeBot_RandRange(length / 2 + 1);
                }
                if (b.burstPause)
                    fire = 0;
            }
        }

        // Fight movement: keep the weapon's distance and strafe, unless we are going for an item.
        if (!shrunk && !(targetShrunk) && (b.goalKind != BOTGOAL_ITEM || !DukeBot_HealthLow(ps)))
        {
            if (--b.strafeTimer <= 0)
            {
                b.strafeDir = -b.strafeDir;
                b.strafeTimer = 12 + DukeBot_RandRange(skill >= 2 ? 30 : 50);
            }

            int32_t const toTarget = getangle(dx, dy);
            int32_t radial = 0;
            if (dist > info.idealDist * 5 / 4)
                radial = 1;
            else if (dist < info.idealDist * 3 / 4)
                radial = -1;

            int32_t mx = 0, my = 0;
            if (radial > 0 && b.goalKind == BOTGOAL_ENEMY && b.goalPlayer == b.target && !finalStep)
            {
                // Target is not straight ahead on the path: follow the path.
                mx += sintable[(moveAng + 512) & 2047];
                my += sintable[moveAng & 2047];
            }
            else
            {
                mx += radial * sintable[(toTarget + 512) & 2047];
                my += radial * sintable[toTarget & 2047];
            }
            mx += b.strafeDir * sintable[(toTarget + 1024) & 2047] * 3 / 4;
            my += b.strafeDir * sintable[(toTarget + 512) & 2047] * 3 / 4;

            moveAng = getangle(mx, my);
            wantMove = 1;

            if (skill >= 2 && b.jumpTimer <= 0 && DukeBot_RandRange(100) < 3)
            {
                out->bits |= BIT(SK_JUMP);
                b.jumpTimer = REALGAMETICSPERSEC;
            }
        }
    }
    else if (b.target >= 0 && !b.targetVisible && b.goalKind != BOTGOAL_ITEM)
    {
        // Look where we last saw it.
        faceAng = getangle(b.targetLastPos.x - ps->pos.x, b.targetLastPos.y - ps->pos.y);
        if (FindDistance2D(b.targetLastPos.x - ps->pos.x, b.targetLastPos.y - ps->pos.y) > 4096)
            faceAng = moveAng;
    }
    else
    {
        // No fight: get the best weapon out for later.
        DukeBot_SelectWeapon(botNum, DukeBot_ChooseWeapon(botNum, 2500, 0));
    }

    if (shrunk && targetAlive)
    {
        // Small and helpless: run away from the target.
        DukePlayer_t const *const ts = g_player[b.target].ps;
        moveAng = (getangle(ts->pos.x - ps->pos.x, ts->pos.y - ps->pos.y) + 1024 + b.strafeDir * 200) & 2047;
        faceAng = moveAng;
        wantMove = 1;
    }

    // --- Charge weapon (DN64 freezer: hold to charge, release to fire) ---
    if (ps->curr_weapon == FREEZE_WEAPON)
    {
        if (b.chargeTics > 0)
        {
            if (--b.chargeTics > 0 && targetAlive)
                fire = 1;
            else
            {
                fire = 0;  // release: shot goes off
                b.chargeTics = 0;
            }
        }
        else if (fire && ps->kickback_pic == 0)
        {
            b.chargeTics = 10 + DukeBot_RandRange(20);
        }
        else
            fire = 0;
    }
    else
        b.chargeTics = 0;

    if (fire)
    {
        out->bits |= BIT(SK_FIRE);
        ++s_botFireTics[botNum];
    }

    // --- Path actions: doors, jumps, crouching, water ---
    if (b.stepSect >= 0)
    {
        int32_t const toStep = b.stepTele < 0 ? stepPointDist : INT32_MAX;

        if ((b.stepAction & NAV_ACT_OPEN) && toStep < 900)
        {
            // Face the door to use it, and tap the use button.
            if (!(targetAlive && b.targetVisible))
                faceAng = stepPointAng;
            if (klabs(G_GetAngleDelta(facing, stepPointAng)) < 200 && ++b.openTimer >= 6)
            {
                out->bits |= BIT(SK_OPEN);
                b.openTimer = 0;
            }
            if (toStep < 300)
                speed /= 3;
        }
        if ((b.stepAction & NAV_ACT_LIFT) && toStep < 700)
        {
            if (++b.openTimer >= 10)
            {
                out->bits |= BIT(SK_OPEN);
                b.openTimer = 0;
            }
        }
        if ((b.stepAction & NAV_ACT_JUMP) && toStep < 320 && b.jumpTimer <= 0)
        {
            out->bits |= BIT(SK_JUMP);
            b.jumpTimer = 12;
        }
        if ((b.stepAction & NAV_ACT_CROUCH) && toStep < 512)
            out->bits |= BIT(SK_CROUCH);
        if (b.stepAction & NAV_ACT_DIVE)
            out->bits |= BIT(SK_CROUCH);
        if (b.stepAction & NAV_ACT_SURFACE)
            out->bits |= BIT(SK_JUMP);
    }

    // Underwater: jump swims up and crouch swims down. Swim to the height of the next opening,
    // of the item or of the enemy; go up for air before drowning.
    if (underwater && !(b.stepAction & (NAV_ACT_DIVE | NAV_ACT_SURFACE)))
    {
        int32_t wantZ = INT32_MIN;
        int32_t const needAir = !ps->scuba_on && ps->airleft < REALGAMETICSPERSEC * 4;

        if (needAir)
            wantZ = INT32_MIN;
        else if (b.stepWall >= 0 && b.stepTele < 0 && !finalStep && (unsigned)wall[b.stepWall].nextsector < (unsigned)numsectors)
        {
            int32_t const nextSect = wall[b.stepWall].nextsector;
            vec2_t const mid = Nav_WallMid(b.stepWall);
            int32_t const top = max(getceilzofslope(ps->cursectnum, mid.x, mid.y), getceilzofslope(nextSect, mid.x, mid.y));
            int32_t const bottom = min(getflorzofslope(ps->cursectnum, mid.x, mid.y), getflorzofslope(nextSect, mid.x, mid.y));
            wantZ = (top + bottom) / 2;
        }
        else if (targetAlive && b.targetVisible)
            wantZ = g_player[b.target].ps->pos.z;
        else if (b.goalKind == BOTGOAL_ITEM && b.goalSprite >= 0 && sprite[b.goalSprite].sectnum == ps->cursectnum)
            wantZ = sprite[b.goalSprite].z - (12 << 8);
        else if (b.goalKind == BOTGOAL_ENEMY && DukeMatch_PlayerAlive(b.goalPlayer))
            wantZ = g_player[b.goalPlayer].ps->pos.z;

        if (wantZ == INT32_MIN)
        {
            if (needAir || b.stepTele < 0)
                out->bits |= BIT(SK_JUMP);
        }
        else if (ps->pos.z > wantZ + 2048)
            out->bits |= BIT(SK_JUMP);
        else if (ps->pos.z < wantZ - 2048)
            out->bits |= BIT(SK_CROUCH);
    }

    if (b.jumpTimer > 0)
        --b.jumpTimer;

    // --- Stuck handling ---
    // Progress is a new sector or getting closer to the next opening; fighting does not count.
    if (wantMove && !(targetAlive && b.targetVisible))
    {
        if (++b.stuckTimer >= 12)
        {
            b.stuckTimer = 0;
            int32_t const moved = FindDistance2D(ps->pos.x - b.stuckPos.x, ps->pos.y - b.stuckPos.y);
            int32_t const progress = moved >= 64 && (ps->cursectnum != b.stuckSect || stepPointDist < b.stuckStepDist - 160);
            b.stuckPos.x = ps->pos.x;
            b.stuckPos.y = ps->pos.y;
            b.stuckSect = ps->cursectnum;
            b.stuckStepDist = stepPointDist;

            if (progress)
                b.stuckLevel = 0;
            else if (ps->knee_incs == 0 && ps->access_incs == 0 && b.unstickTics <= 0)
            {
                ++b.stuckLevel;
                ++s_botStuckEvents[botNum];
                DMLOG(2, "%s stuck (level %d) in sector %d\n", DukeMatch_PlayerName(botNum), b.stuckLevel, ps->cursectnum);
                DMLOG(3, "  pos %d,%d,%d steer %d,%d (dist %d, final %d, detour %d) step %d/%d/%d act %d goal %d/%d at %d,%d hold %d\n",
                      ps->pos.x, ps->pos.y, ps->pos.z, steer.x, steer.y, steerDist, finalStep, b.detourValid, b.stepSect, b.stepWall,
                      b.stepTele, b.stepAction, b.goalKind, b.goalSect, b.goalPos.x, b.goalPos.y, ps->transporter_hold);

                if (g_dukeMatchLog >= 4 && b.stuckLevel == 2)
                {
                    vec2_t const me = { ps->pos.x, ps->pos.y };
                    vec2_t const stepPt = DukeBot_StepPoint(botNum, &finalStep);
                    int32_t const clear = DukeBot_LineClear(me, ps->cursectnum, stepPt, b.stepTele >= 0 ? sprite[b.stepTele].sectnum : finalStep ? b.goalSect : b.stepSect, b.stepWall);
                    OSD_Printf("DM:    line to step point %d,%d clear %d (why %d what %d)\n", stepPt.x, stepPt.y, clear, s_lineClearWhy, s_lineClearWhat);
                    // What is around? Blocking sprites and walls close by.
                    for (int32_t i = 0; i < MAXSPRITES; ++i)
                    {
                        spritetype const *const s = &sprite[i];
                        if (s->statnum == MAXSTATUS || !(s->cstat & 257) || i == ps->i)
                            continue;
                        int32_t const d = FindDistance2D(s->x - ps->pos.x, s->y - ps->pos.y);
                        if (d < 700)
                            OSD_Printf("DM:    sprite %d pic %d stat %d cstat %d clip %d at %d,%d,%d dist %d sect %d\n", i, (int32_t)s->picnum,
                                       (int32_t)s->statnum, (int32_t)s->cstat, (int32_t)s->clipdist, (int32_t)s->x, (int32_t)s->y,
                                       (int32_t)s->z, d, (int32_t)s->sectnum);
                    }
                    int32_t const sectNum = ps->cursectnum;
                    for (int32_t w = sector[sectNum].wallptr; w < sector[sectNum].wallptr + sector[sectNum].wallnum; ++w)
                    {
                        int32_t const ns = wall[w].nextsector;
                        OSD_Printf("DM:    wall %d (%d,%d)-(%d,%d) next %d cstat %d%s\n", w, (int32_t)wall[w].x, (int32_t)wall[w].y,
                                   (int32_t)wall[wall[w].point2].x, (int32_t)wall[wall[w].point2].y, ns, (int32_t)wall[w].cstat,
                                   ns >= 0 ? "" : " (solid)");
                        if (ns >= 0)
                            OSD_Printf("DM:      next floor %d ceil %d lotag %d (ours %d/%d)\n", (int32_t)sector[ns].floorz,
                                       (int32_t)sector[ns].ceilingz, (int32_t)sector[ns].lotag, (int32_t)sector[sectNum].floorz,
                                       (int32_t)sector[sectNum].ceilingz);
                    }
                }

                switch (b.stuckLevel)
                {
                    case 1:
                        out->bits |= BIT(SK_JUMP);
                        b.jumpTimer = 12;
                        break;
                    case 2:
                    case 3:
                        // Something in the way: use it (a door?), then step aside and try again.
                        out->bits |= BIT(b.stuckLevel == 2 ? SK_OPEN : SK_JUMP);
                        b.unstickTics = 10 + DukeBot_RandRange(12);
                        b.unstickAng = (moveAng + ((b.stuckLevel == 2) == (b.strafeDir > 0) ? 512 : -512) + DukeBot_RandSigned(200)) & 2047;
                        break;
                    default:
                        // Give up on this way: block the opening, or the goal, and plan again.
                        if (b.stepWall >= 0)
                        {
                            DukeBot_BlockWall(b, b.stepWall);
                            s_navWallPenalty[b.stepWall] = min(s_navWallPenalty[b.stepWall] + 6000, 60000);
                            DMLOG(2, "%s gives up on wall %d (penalty now %d)\n", DukeMatch_PlayerName(botNum), b.stepWall,
                                  s_navWallPenalty[b.stepWall]);
                        }
                        if (b.goalKind == BOTGOAL_ITEM)
                            DukeBot_AvoidSprite(b, b.goalSprite);
                        b.goalKind = BOTGOAL_NONE;
                        b.replanTimer = 0;
                        b.detourValid = 0;
                        b.stuckLevel = 0;
                        break;
                }
            }
        }
    }
    else
    {
        b.stuckTimer = 0;
        b.stuckLevel = 0;
    }

    if (b.unstickTics > 0)
    {
        --b.unstickTics;
        moveAng = b.unstickAng;
        wantMove = 1;
    }

    // --- Items ---
    if (b.itemUseTimer <= 0 && mySprite->extra < 40 && ps->inv_amount[GET_FIRSTAID] > 0)
    {
        out->bits |= BIT(SK_MEDKIT);
        b.itemUseTimer = REALGAMETICSPERSEC;
    }

    // --- Output ---
    if (wantMove)
    {
        DukeBot_SetMove(out, ps, moveAng, speed);
        out->bits |= BIT(SK_RUN);
    }

    DukeBot_Turn(out, ps, faceAng, DukeBot_SkillTurnRate(skill));
    DukeBot_Pitch(out, ps, (targetAlive && b.targetVisible) ? wantHoriz : 100);
}

static input_t s_lastBotInput[MAXPLAYERS];

static void DukeBot_BuildInput(int32_t const playerNum, input_t *const out)
{

    if (!DukeMatch_PlayerValid(playerNum) || (unsigned)g_player[playerNum].ps->cursectnum >= (unsigned)numsectors)
        return;

    DukePlayer_t *const ps = g_player[playerNum].ps;

    if (DukeMatch_MatchOver() || (ps->gm & MODE_GAME) == 0 && playerNum != myconnectindex)
        return;

    if (sprite[ps->i].extra <= 0 || ps->dead_flag)
    {
        DukeBot_DeadInput(playerNum, out);
        return;
    }

    DukeBot_Think(playerNum, out);
}

void DukeBot_GetInput(int32_t const playerNum, input_t *const out)
{
    uint64_t const start = timerGetNanoTicks();
    Bmemset(out, 0, sizeof(input_t));
    DukeBot_BuildInput(playerNum, out);
    s_botThinkNanos += timerGetNanoTicks() - start;
    ++s_botThinkCalls;
    if ((unsigned)playerNum < MAXPLAYERS)
        s_lastBotInput[playerNum] = *out;
}

//////////////////////////////////////////////////////////////////////////////
// Match rules
//////////////////////////////////////////////////////////////////////////////

int32_t DukeMatch_LimitDefault(int32_t const type)
{
    switch (type)
    {
        case DM_TYPE_TIMELIMIT: return 10;  // minutes
        case DM_TYPE_FRAGLIMIT: return 20;  // frags
        case DM_TYPE_SURVIVOR:  return 3;   // lives
    }
    return 0;
}

int32_t DukeMatch_GetScore(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return 0;

    DukePlayer_t const *const ps = g_player[playerNum].ps;
    return (int32_t)ps->frag - (int32_t)ps->fraggedself;
}

int32_t DukeMatch_GetDeaths(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return 0;

    return g_player[playerNum].frags[playerNum] + g_player[playerNum].ps->fraggedself;
}

int32_t DukeMatch_LivesLeft(int32_t const playerNum)
{
    if (g_redSplitDukeMatchType != DM_TYPE_SURVIVOR || (unsigned)playerNum >= MAXPLAYERS)
        return -1;

    return s_lives[playerNum];
}

int32_t DukeMatch_IsEliminated(int32_t const playerNum)
{
    return g_redSplitDukeMatchMode && g_redSplitDukeMatchType == DM_TYPE_SURVIVOR && g_redSplitDukeMatchLimit > 0
           && (unsigned)playerNum < MAXPLAYERS && s_lives[playerNum] <= 0;
}

int32_t DukeMatch_MatchOver(void)
{
    return g_redSplitDukeMatchMode && s_matchOver;
}

int32_t DukeMatch_CanRespawn(int32_t const playerNum)
{
    if (!g_redSplitDukeMatchMode)
        return 1;

    return !s_matchOver && !DukeMatch_IsEliminated(playerNum);
}

int32_t DukeMatch_TimeLeftSeconds(void)
{
    if (!g_redSplitDukeMatchMode || g_redSplitDukeMatchType != DM_TYPE_TIMELIMIT || g_redSplitDukeMatchLimit <= 0)
        return -1;

    int32_t const total = g_redSplitDukeMatchLimit * 60 * REALGAMETICSPERSEC;
    return max(0, (total - s_matchTics + REALGAMETICSPERSEC - 1) / REALGAMETICSPERSEC);
}

static int32_t DukeMatch_CompareRank(int32_t const a, int32_t const b)
{
    if (g_redSplitDukeMatchType == DM_TYPE_SURVIVOR)
    {
        int32_t const la = s_lives[a], lb = s_lives[b];
        if (la != lb)
            return lb - la;
    }

    int32_t const sa = DukeMatch_GetScore(a), sb = DukeMatch_GetScore(b);
    if (sa != sb)
        return sb - sa;

    int32_t const da = DukeMatch_GetDeaths(a), db = DukeMatch_GetDeaths(b);
    if (da != db)
        return da - db;

    return a - b;
}

static int32_t DukeMatch_SortedPlayers(int32_t *const order)
{
    int32_t count = 0;
    for (int32_t TRAVERSE_CONNECT(i))
        if (g_player[i].ps != nullptr)
            order[count++] = i;

    for (int32_t i = 1; i < count; ++i)
    {
        int32_t const value = order[i];
        int32_t j = i - 1;
        while (j >= 0 && DukeMatch_CompareRank(order[j], value) > 0)
        {
            order[j + 1] = order[j];
            --j;
        }
        order[j + 1] = value;
    }

    return count;
}

int32_t DukeMatch_GetRank(int32_t const playerNum, int32_t *const outOf)
{
    int32_t order[MAXPLAYERS];
    int32_t const count = DukeMatch_SortedPlayers(order);

    if (outOf)
        *outOf = count;

    // Ties share the better rank.
    int32_t rank = 1;
    for (int32_t i = 0; i < count; ++i)
    {
        if (i > 0 && DukeMatch_CompareRank(order[i - 1], order[i]) != 0
            && !(DukeMatch_GetScore(order[i - 1]) == DukeMatch_GetScore(order[i])
                 && (g_redSplitDukeMatchType != DM_TYPE_SURVIVOR || s_lives[order[i - 1]] == s_lives[order[i]])))
            rank = i + 1;
        if (order[i] == playerNum)
            return rank;
    }

    return count;
}

static void DukeMatch_QuoteAllHumans(char const *const text)
{
    if (apStrings[QUOTE_RESERVED4] == NULL)
        apStrings[QUOTE_RESERVED4] = (char *)Xcalloc(MAXQUOTELEN, sizeof(uint8_t));
    Bstrncpyz(apStrings[QUOTE_RESERVED4], text, MAXQUOTELEN);
    for (int32_t i = 0; i < DukeMatch_HumanCount() && i < ud.multimode; ++i)
        if (g_player[i].ps != nullptr)
            P_DoQuote(QUOTE_RESERVED4, g_player[i].ps);
}

static void DukeMatch_EndMatch(char const *const reason)
{
    if (s_matchOver)
        return;

    s_matchOver = 1;
    s_matchOverTics = 0;

    for (int32_t TRAVERSE_CONNECT(i))
        if (g_player[i].ps != nullptr && g_player[i].ps->ftq == QUOTE_DEAD)
            g_player[i].ps->fta = 0;

    int32_t order[MAXPLAYERS];
    int32_t const count = DukeMatch_SortedPlayers(order);

    s_matchWinner = count > 0 ? order[0] : -1;
    if (count > 1 && DukeMatch_GetScore(order[0]) == DukeMatch_GetScore(order[1])
        && (g_redSplitDukeMatchType != DM_TYPE_SURVIVOR || s_lives[order[0]] == s_lives[order[1]]))
        s_matchWinner = -1;

    char text[96];
    if (s_matchWinner >= 0)
        Bsnprintf(text, sizeof(text), "%s wins!", DukeMatch_PlayerName(s_matchWinner));
    else
        Bsnprintf(text, sizeof(text), "Draw!");
    DukeMatch_QuoteAllHumans(text);

    OSD_Printf("DM: match over (%s) after %d s: %s\n", reason, s_matchTics / REALGAMETICSPERSEC, text);
    for (int32_t i = 0; i < count; ++i)
        OSD_Printf("DM:   %d. %-16s score %3d  deaths %3d%s\n", i + 1, DukeMatch_PlayerName(order[i]),
                   DukeMatch_GetScore(order[i]), DukeMatch_GetDeaths(order[i]), DukeMatch_IsBot(order[i]) ? "  (bot)" : "");
}

void DukeMatch_OnFrag(int32_t const killer, int32_t const victim)
{
    if (!g_redSplitDukeMatchMode || s_matchOver)
        return;

    if (killer == victim)
        DMLOG(1, "%s died (score %d)\n", DukeMatch_PlayerName(victim), DukeMatch_GetScore(victim));
    else
        DMLOG(1, "%s fragged %s (weapon %d, score %d)\n", DukeMatch_PlayerName(killer), DukeMatch_PlayerName(victim),
              (unsigned)killer < MAXPLAYERS && g_player[killer].ps ? g_player[killer].ps->curr_weapon : -1, DukeMatch_GetScore(killer));

    if (g_redSplitDukeMatchType == DM_TYPE_SURVIVOR && g_redSplitDukeMatchLimit > 0 && (unsigned)victim < MAXPLAYERS)
    {
        if (s_lives[victim] > 0 && --s_lives[victim] == 0)
        {
            if (g_player[victim].ps != nullptr && g_player[victim].ps->ftq == QUOTE_DEAD)
                g_player[victim].ps->fta = 0;
            char text[96];
            Bsnprintf(text, sizeof(text), "%s is out!", DukeMatch_PlayerName(victim));
            DukeMatch_QuoteAllHumans(text);
            DMLOG(1, "%s eliminated\n", DukeMatch_PlayerName(victim));
        }
    }

    if (g_redSplitDukeMatchType == DM_TYPE_FRAGLIMIT && g_redSplitDukeMatchLimit > 0 && (unsigned)killer < MAXPLAYERS
        && killer != victim && DukeMatch_GetScore(killer) >= g_redSplitDukeMatchLimit)
        DukeMatch_EndMatch("frag limit");
}

void DukeMatch_OnStomp(int32_t const stomper, int32_t const victim)
{
    if (g_redSplitDukeMatchMode)
        DMLOG(1, "%s stomped %s\n", DukeMatch_PlayerName(stomper), DukeMatch_PlayerName(victim));
}

char const *DukeMatch_QuoteText(int32_t const q, char const *const text)
{
    // In a match, Open brings a dead player back; the game's own quote says it restarts the level.
    if (g_redSplitDukeMatchMode && q == QUOTE_DEAD)
        return "Press Open to respawn";
    return text;
}

void DukeMatch_OnHitscanShot(int32_t const shooterSprite, int32_t const hitSprite)
{
    if (!g_redSplitDukeMatchMode || (unsigned)shooterSprite >= MAXSPRITES || sprite[shooterSprite].picnum != APLAYER)
        return;

    int32_t const shooter = P_Get(shooterSprite);
    if ((unsigned)shooter >= MAXPLAYERS)
        return;

    ++s_statShots[shooter];

    if ((unsigned)hitSprite < MAXSPRITES && hitSprite != shooterSprite && sprite[hitSprite].picnum == APLAYER)
    {
        ++s_statHits[shooter];
        if ((int32_t)(g_moveThingsCount - s_bot[shooter].acquireClock) < REALGAMETICSPERSEC)
            ++s_statQuickHits[shooter];
    }
}

// Duke Nukem 64 never removes shell casings. With many players shooting all match long they filled
// the sprite list (about 1000 a minute with 12 players) until the game quit with "Too many sprites
// spawned". In a match only the newest ones stay; G_MoveMisc deletes a casing whose xrepeat is 0.
#define DM_MAX_SHELLS 256
static int16_t s_shellQueue[DM_MAX_SHELLS];
static int32_t s_shellQueuePos;

static void DukeMatch_ResetShellQueue(void)
{
    for (int16_t &s : s_shellQueue)
        s = -1;
    s_shellQueuePos = 0;
}

void DukeMatch_OnShellSpawned(int32_t const spriteNum)
{
    if (!g_redSplitDukeMatchMode || (unsigned)spriteNum >= MAXSPRITES)
        return;

    int32_t const oldest = s_shellQueue[s_shellQueuePos];
    if ((unsigned)oldest < MAXSPRITES && oldest != spriteNum && sprite[oldest].statnum == STAT_MISC
        && (sprite[oldest].picnum == SHELL || sprite[oldest].picnum == SHOTGUNSHELL))
        sprite[oldest].xrepeat = 0;

    s_shellQueue[s_shellQueuePos] = spriteNum;
    s_shellQueuePos = (s_shellQueuePos + 1) % DM_MAX_SHELLS;
}

int32_t DukeMatch_ShouldPlaySoundGlobally(int32_t const playerNum)
{
    // Split-screen plays a human's own pickup/global sounds at full volume; a bot's must stay positional.
    return !DukeMatch_IsBot(playerNum);
}

int32_t DukeMatch_ShowDeadQuote(DukePlayer_t const *const ps)
{
    if (!g_redSplitDukeMatchMode || ps == nullptr)
        return 1;
    if (s_matchOver)
        return 0;
    int32_t const playerNum = (unsigned)ps->i < MAXSPRITES ? P_Get(ps->i) : -1;
    return !DukeMatch_IsEliminated(playerNum);
}

int32_t DukeMatch_SaveBlocked(void)
{
    return DukeMatch_BotsActive();
}

void DukeMatch_EndForLoad(void)
{
    if (!g_redSplitDukeMatchMode)
        return;

    int32_t const humans = DukeMatch_HumanCount();
    int32_t const hadBots = DukeMatch_BotCount();

    for (int32_t i = humans; i < MAXPLAYERS; ++i)
        g_player[i].playerquitflag = 0;

    g_redSplitDukeMatchMode = 0;
    g_redSplitDukeMatchBots = 0;
    ud.multimode = humans;
    DukeMatch_RebuildConnectChain(humans);
    DukeBot_ResetAll();

    s_matchOver = 0;
    s_pendingNextMap = 0;
    Bmemset(s_scoreboardHeld, 0, sizeof(s_scoreboardHeld));

    DMLOG(1, "loading a saved game: match ended, %d bot(s) removed\n", hadBots);
}

void DukeMatch_SetScoreboardHeld(int32_t const playerNum, int32_t const held)
{
    if ((unsigned)playerNum < MAXPLAYERS)
        s_scoreboardHeld[playerNum] = held;
}

int32_t DukeMatch_ScoreboardVisible(void)
{
    if (!g_redSplitDukeMatchMode)
        return 0;

    if (s_matchOver && s_matchOverTics > REALGAMETICSPERSEC)
        return 1;

    for (int32_t i = 0; i < MAXPLAYERS; ++i)
        if (s_scoreboardHeld[i])
            return 1;

    return 0;
}

//////////////////////////////////////////////////////////////////////////////
// Spawning
//////////////////////////////////////////////////////////////////////////////

static int32_t DukeMatch_SpawnPointScore(int32_t const spawnIndex, int32_t const playerNum)
{
    playerspawn_t const &spawn = g_playerSpawnPoints[spawnIndex];
    int32_t nearest = INT32_MAX;

    for (int32_t TRAVERSE_CONNECT(other))
    {
        if (other == playerNum || !DukeMatch_PlayerAlive(other))
            continue;

        DukePlayer_t const *const os = g_player[other].ps;
        int32_t dist = FindDistance2D(os->pos.x - spawn.pos.x, os->pos.y - spawn.pos.y) + (klabs(os->pos.z - spawn.pos.z) >> 4);

        // Someone who can see the spot counts as much closer.
        if (cansee(os->pos.x, os->pos.y, os->pos.z, os->cursectnum, spawn.pos.x, spawn.pos.y, spawn.pos.z - (24 << 8), spawn.sect))
            dist /= 2;

        nearest = min(nearest, dist);
    }

    return nearest;
}

int32_t DukeMatch_PickSpawnPoint(int32_t const playerNum)
{
    if (!g_redSplitDukeMatchMode || g_playerSpawnCnt <= 0)
        return -1;

    int32_t scores[MAXPLAYERS];
    int32_t bestScore = -1;

    for (int32_t i = 0; i < g_playerSpawnCnt; ++i)
    {
        scores[i] = DukeMatch_SpawnPointScore(i, playerNum);
        bestScore = max(bestScore, scores[i]);
    }

    // Random among the spots that are nearly as safe as the safest one.
    int32_t candidates[MAXPLAYERS];
    int32_t candidateCount = 0;
    int64_t const threshold = (int64_t)bestScore * 7 / 10;

    for (int32_t i = 0; i < g_playerSpawnCnt; ++i)
        if (scores[i] >= threshold)
            candidates[candidateCount++] = i;

    if (candidateCount == 0)
        return DukeBot_RandRange(g_playerSpawnCnt);

    return candidates[DukeBot_RandRange(candidateCount)];
}

static void DukeMatch_PlaceAtSpawn(int32_t const playerNum, int32_t const spawnIndex)
{
    DukePlayer_t *const ps = g_player[playerNum].ps;
    playerspawn_t const &spawn = g_playerSpawnPoints[spawnIndex];

    ps->pos = spawn.pos;
    ps->opos = spawn.pos;
    ps->bobpos.x = spawn.pos.x;
    ps->bobpos.y = spawn.pos.y;
    ps->q16ang = ps->oq16ang = fix16_from_int(spawn.ang);
    ps->cursectnum = spawn.sect;

    spritetype *const s = &sprite[ps->i];
    vec3_t const spritePos = { spawn.pos.x, spawn.pos.y, spawn.pos.z + PHEIGHT };
    setsprite(ps->i, &spritePos);
    s->ang = spawn.ang;
    actor[ps->i].bpos = spritePos;
}

static void DukeMatch_SpreadStartPositions(void)
{
    if (g_playerSpawnCnt <= 1)
        return;

    // Shuffled spawn order, then each player takes the free spot farthest from those placed already.
    uint8_t used[MAXPLAYERS] = {};
    int32_t placed[MAXPLAYERS];
    int32_t placedCount = 0;

    for (int32_t TRAVERSE_CONNECT(playerNum))
    {
        if (!DukeMatch_PlayerValid(playerNum))
            continue;

        int32_t best = -1, bestDist = -1;
        int32_t const start = DukeBot_RandRange(g_playerSpawnCnt);

        for (int32_t k = 0; k < g_playerSpawnCnt; ++k)
        {
            int32_t const i = (start + k) % g_playerSpawnCnt;
            if (used[i] && placedCount < g_playerSpawnCnt)
                continue;

            int32_t nearest = INT32_MAX;
            for (int32_t p = 0; p < placedCount; ++p)
            {
                playerspawn_t const &other = g_playerSpawnPoints[placed[p]];
                nearest = min(nearest, FindDistance2D(other.pos.x - g_playerSpawnPoints[i].pos.x, other.pos.y - g_playerSpawnPoints[i].pos.y));
            }

            if (nearest > bestDist)
            {
                bestDist = nearest;
                best = i;
            }
        }

        if (best < 0)
            continue;

        used[best] = 1;
        placed[placedCount++] = best;
        DukeMatch_PlaceAtSpawn(playerNum, best);
    }

    RedSplit_BeginSpawnPlayerClipGrace();
}

//////////////////////////////////////////////////////////////////////////////
// Starting, ticking and level changes
//////////////////////////////////////////////////////////////////////////////

static int32_t s_cmdStartPending;
static int32_t s_cmdHumans = 1, s_cmdBots = 3, s_cmdLevel = 30, s_cmdSkill = 1, s_cmdType = 0, s_cmdLimit = -1;
static int32_t s_cmdWindowed, s_cmdWindowW = 960, s_cmdWindowH = 540;
static int32_t s_cmdQuitSeconds;
static int32_t s_cmdShotSeconds[16];
static int32_t s_cmdShotCount;
static int32_t s_cmdExecSeconds[32];
static char    s_cmdExecText[32][64];
static int32_t s_cmdExecCount;
static uint8_t s_cmdExecDone[32];
static int32_t s_cmdShotsTaken;
static int32_t s_cmdView = -1;
static int32_t s_cmdQuitRequested;
static int32_t s_cmdTotalTics;     // game tics since the first match started, across map changes
static int32_t s_cmdEndShotTaken;  // the end-of-match scoreboard of this map was captured
static int32_t s_cmdBurstLeft, s_cmdBurstEvery, s_cmdBurstNextTic;  // dm_shots

int32_t DukeMatch_RunInBackground(void)
{
    return s_cmdQuitSeconds > 0;
}
static int32_t s_lastStatusSecond;

static int32_t DukeMatch_ValidLevel(int32_t const levelNum)
{
    for (int32_t const level : s_dukeMatchLevels)
        if (level == levelNum)
            return levelNum;

    return s_dukeMatchLevels[1];
}

static int32_t DukeMatch_NextLevel(int32_t const levelNum)
{
    int32_t const count = (int32_t)ARRAY_SIZE(s_dukeMatchLevels);
    for (int32_t i = 0; i < count; ++i)
        if (s_dukeMatchLevels[i] == levelNum)
            return s_dukeMatchLevels[(i + 1) % count];

    return s_dukeMatchLevels[0];
}

static void DukeMatch_SetupBotSlot(int32_t const playerNum, int32_t const humans)
{
    G_MaybeAllocPlayer(playerNum);

    playerdata_t *const pd = &g_player[playerNum];
    pd->playerquitflag = 1;
    pd->pcolor = DukeMatch_BotColor(playerNum, humans);
    pd->pteam = playerNum & 1;
    Bmemset(pd->frags, 0, sizeof(pd->frags));
    Bsnprintf(pd->user_name, sizeof(pd->user_name), "Duke Bot %d", playerNum - humans + 1);

    g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
    g_redSplitPlayerInputManual[playerNum] = 0;

    if (pd->ps != nullptr)
    {
        pd->ps->team = pd->pteam;
        pd->ps->palookup = pd->pcolor;
        pd->ps->weaponswitch = 3;
        pd->ps->auto_aim = 1;
        pd->ps->aim_mode = 1;
    }

    DukeBot_ResetState(playerNum);
}

void DukeMatch_StartMatch(int32_t humans, int32_t bots, int32_t const skill, int32_t const type, int32_t const limit, int32_t const level)
{
    humans = clamp<int32_t>(humans, 1, 4);
    bots = clamp<int32_t>(bots, 0, min<int32_t>(DUKEMATCH_MAX_BOTS, MAXPLAYERS - humans));
    if (humans == 1 && bots == 0)
        bots = 1;  // a DukeMatch needs somebody to frag

    int32_t const totalPlayers = humans + bots;

    g_redSplitDukeMatchMode = 1;
    g_redSplitDukeMatchBots = 0;  // no bots yet: the player count code below must not move them
    g_redSplitDukeMatchHumanPlayers = humans;
    g_redSplitDukeMatchType = clamp<int32_t>(type, 0, 3);
    g_redSplitDukeMatchLimit = limit < 0 ? DukeMatch_LimitDefault(g_redSplitDukeMatchType) : limit;
    g_redSplitDukeMatchBotSkill = clamp<int32_t>(skill, 0, 3);
    g_redSplitDukeMatchLevel = DukeMatch_ValidLevel(level);

    Bmemset(s_botSkill, 0, sizeof(s_botSkill));
    Bmemset(s_statShots, 0, sizeof(s_statShots));
    Bmemset(s_statHits, 0, sizeof(s_statHits));
    Bmemset(s_statQuickHits, 0, sizeof(s_statQuickHits));
    Bmemset(s_statEngagedTics, 0, sizeof(s_statEngagedTics));

    ud.m_volume_number = 0;
    ud.m_level_number = g_redSplitDukeMatchLevel;
    // Bot skill is separate: the game skill only decides which items a map places, keep it fixed.
    ud.m_player_skill = 2;
    ud.m_coop = 0;
    ud.m_marker = 1;
    ud.m_noexits = 1;
    ud.playerai = bots > 0;
    ud.m_respawn_monsters = 0;
    ud.m_monsters_off = ud.monsters_off = 1;
    ud.m_respawn_items = 1;
    ud.m_respawn_inventory = 1;

    RedSplit_AssignInputsForPlayerCount(humans);
    RedSplit_SetPlayerCount(humans);

    for (int32_t playerNum = humans; playerNum < totalPlayers; ++playerNum)
        DukeMatch_SetupBotSlot(playerNum, humans);

    g_redSplitDukeMatchBots = bots;
    ud.multimode = totalPlayers;
    g_mostConcurrentPlayers = totalPlayers;
    DukeMatch_RebuildConnectChain(totalPlayers);
    RedSplit_ResetInputQueues();

    OSD_Printf("DM: starting DukeMatch: %d human(s), %d bot(s), bot skill %d, type %d, limit %d, level %d\n",
               humans, bots, g_redSplitDukeMatchBotSkill, g_redSplitDukeMatchType, g_redSplitDukeMatchLimit, g_redSplitDukeMatchLevel);

    M_ResetReplayCampaignProgress();
    G_NewGame_EnterLevel();
}

void DukeMatch_OnLevelEntered(void)
{
    DukeMatch_ResetShellQueue();
    s_cmdEndShotTaken = 0;
    s_matchTics = 0;
    s_matchOver = 0;
    s_matchOverTics = 0;
    s_matchWinner = -1;
    s_pendingNextMap = 0;
    s_lastStatusSecond = 0;
    Bmemset(s_scoreboardHeld, 0, sizeof(s_scoreboardHeld));
    Bmemset(s_humanFireWasDown, 0, sizeof(s_humanFireWasDown));
    Bmemset(s_botFireTics, 0, sizeof(s_botFireTics));
    Bmemset(s_botStuckEvents, 0, sizeof(s_botStuckEvents));

    for (int32_t i = 0; i < MAXPLAYERS; ++i)
        s_lives[i] = g_redSplitDukeMatchType == DM_TYPE_SURVIVOR ? max<int32_t>(g_redSplitDukeMatchLimit, 1) : 0;

    DukeBot_ResetAll();

    if (!g_redSplitDukeMatchMode)
        return;

    g_redSplitDukeMatchLevel = REALITY ? rt_levelnum : ud.level_number;
    Nav_BuildLevelData();
    DukeMatch_SpreadStartPositions();

    for (int32_t TRAVERSE_CONNECT(i))
        if (DukeMatch_IsBot(i) && g_player[i].ps != nullptr)
        {
            g_player[i].ps->auto_aim = 1;
            g_player[i].ps->aim_mode = 1;
        }

    DMLOG(1, "level %d entered: %d players (%d bots), type %d, limit %d\n", g_redSplitDukeMatchLevel, ud.multimode,
          DukeMatch_BotCount(), g_redSplitDukeMatchType, g_redSplitDukeMatchLimit);
}

static void DukeMatch_LogStatus(void)
{
    // Bot AI cost: average per bot per tic, from the nanosecond timer.
    double const thinkUs = s_botThinkCalls > 0 ? (double)s_botThinkNanos * 1000000.0 / (double)timerGetNanoTickRate() / s_botThinkCalls : 0.0;
    OSD_Printf("DM: status t=%ds fps=%.0f players=%d bots=%d sprites=%d ai=%.0fus/bot/tic\n", s_matchTics / REALGAMETICSPERSEC,
               (double)g_frameRate, ud.multimode, DukeMatch_BotCount(), Numsprites, thinkUs);
    s_botThinkNanos = 0;
    s_botThinkCalls = 0;

    // Sound: voices and steals (a voice stopped early for a new one), DN64 decoder entries in use
    // and sounds not played because none was free (both totals since startup).
    OSD_Printf("DM:   sound: voices=%d peak=%d/%d full=%dtics steals=%d rtslots=%d peak=%d/%d failed=%d\n", FX_SoundsPlaying(),
               s_soundVoicesPeak, ud.config.NumVoices, s_soundFullTics, MV_VoiceSteals, RT_SoundSlotsInUse(), s_soundSlotsPeak,
               MAXRTSOUNDINSTANCES, rt_soundSlotFailures);
    s_soundVoicesPeak = s_soundSlotsPeak = s_soundFullTics = 0;

    // Aim by bot skill, over the whole match: hit% of bullets and pellets, the share of hits that
    // came within a second of spotting the target, and frags and deaths per minute of play.
    for (int32_t skill = 0; skill < 4; ++skill)
    {
        int32_t bots = 0, shots = 0, hits = 0, quick = 0, engaged = 0, frags = 0, deaths = 0;
        for (int32_t TRAVERSE_CONNECT(i))
            if (DukeMatch_IsBot(i) || g_dukeMatchBotPlay)
                if (DukeBot_Skill(i) == skill)
                {
                    ++bots;
                    shots += s_statShots[i];
                    hits += s_statHits[i];
                    quick += s_statQuickHits[i];
                    engaged += s_statEngagedTics[i];
                    frags += DukeMatch_GetScore(i);
                    deaths += DukeMatch_GetDeaths(i);
                }
        if (bots == 0)
            continue;
        double const minutes = max(1, s_matchTics) / (60.0 * REALGAMETICSPERSEC) * bots;
        OSD_Printf("DM:   skill %d: bots=%d shots=%d hits=%d (%.0f%%) quick=%.0f%% engaged=%.0f%% frags/min=%.2f deaths/min=%.2f\n",
                   skill, bots, shots, hits, shots ? 100.0 * hits / shots : 0.0, hits ? 100.0 * quick / hits : 0.0,
                   100.0 * engaged / max(1.0, minutes * 60.0 * REALGAMETICSPERSEC), frags / minutes, deaths / minutes);
    }

    if (g_dukeMatchLog >= 2)
    {
        // The most common sprites (tile/statnum), to spot sprites that pile up during a match.
        static uint16_t counts[MAXTILES];
        static uint8_t stats[MAXTILES];
        Bmemset(counts, 0, sizeof(counts));
        for (int32_t s = 0; s < MAXSPRITES; ++s)
            if (sprite[s].statnum != MAXSTATUS && (unsigned)sprite[s].picnum < MAXTILES)
            {
                ++counts[sprite[s].picnum];
                stats[sprite[s].picnum] = (uint8_t)sprite[s].statnum;
            }
        char line[256];
        int32_t len = Bsnprintf(line, sizeof(line), "DM:   top sprites:");
        for (int32_t n = 0; n < 8 && len < (int32_t)sizeof(line) - 24; ++n)
        {
            int32_t best = -1;
            for (int32_t t = 0; t < MAXTILES; ++t)
                if (counts[t] > 0 && (best < 0 || counts[t] > counts[best]))
                    best = t;
            if (best < 0)
                break;
            len += Bsnprintf(line + len, sizeof(line) - len, " %d/s%d=%d", best, stats[best], counts[best]);
            counts[best] = 0;
        }
        OSD_Printf("%s\n", line);
    }

    for (int32_t TRAVERSE_CONNECT(i))
    {
        DukePlayer_t const *const ps = g_player[i].ps;
        if (ps == nullptr || (unsigned)ps->i >= MAXSPRITES)
            continue;

        DukeBotState_t const &b = s_bot[i];
        OSD_Printf("DM:   %-12s %s hp=%3d wpn=%2d score=%3d deaths=%3d sect=%4d goal=%d/%d tgt=%d fire=%d stuck=%d size=%d\n",
                   DukeMatch_PlayerName(i), DukeMatch_IsBot(i) ? "bot" : "hum", (int32_t)sprite[ps->i].extra, ps->curr_weapon,
                   DukeMatch_GetScore(i), DukeMatch_GetDeaths(i), ps->cursectnum, b.goalKind, b.goalSect, b.target,
                   s_botFireTics[i], s_botStuckEvents[i], (int32_t)sprite[ps->i].yrepeat);
        if (g_dukeMatchLog >= 3)
        {
            input_t const &in = s_lastBotInput[i];
            OSD_Printf("DM:     gm=%x pos=%d,%d,%d ang=%d in: fvel=%d svel=%d avel=%d bits=%x step=%d/%d act=%d\n", ps->gm,
                       ps->pos.x, ps->pos.y, ps->pos.z, fix16_to_int(ps->q16ang), in.fvel, in.svel, fix16_to_int(in.q16avel),
                       in.bits, b.stepSect, b.stepWall, b.stepAction);
        }
    }
}

// Test aid for weapon changes while firing (DN64), queued by dm_trials. Each trial brings out a
// weapon with full ammo, holds fire, presses the change <delay> tics after the first shot starts and
// logs one DM: trial line: press-to-switch time, the old weapon's shots and ammo after the press and
// the new weapon's first shot with fire still held.
enum { TRIAL_IDLE, TRIAL_EQUIP, TRIAL_FIRE, TRIAL_COOLDOWN };
struct DukeMatchTrial_t { int8_t weapon, delay, pressTics, bits; int16_t ammo; };
static DukeMatchTrial_t s_trial[128];
static int32_t s_trialCount, s_trialNext, s_trialPlayer, s_trialPhase, s_trialTic, s_trialReady;
static int32_t s_trialFirstShot, s_trialPress, s_trialPressFrame, s_trialSwitch, s_trialNewShot, s_trialNewWeapon;
static int32_t s_trialFrame[3], s_trialOldShots, s_trialOldAmmo[2], s_trialNewAmmo, s_trialChanges, s_trialCurr;

static void DukeMatch_TrialEnd(DukePlayer_t const *const ps, char const *const result)
{
    DukeMatchTrial_t const &t = s_trial[s_trialNext];
    char press[8];
    if (t.bits == 11 || t.bits == 12 || t.bits == 13)
        Bstrcpy(press, t.bits == 11 ? "prev" : t.bits == 12 ? "next" : "alt");
    else
        Bsprintf(press, "b%d", t.bits);
    char head[96], tail[256];
    Bsnprintf(head, sizeof(head), "DM: trial %03d p%d wpn %2d %s x%d @%2d (frame %2d) -> ", s_trialNext, s_trialPlayer, t.weapon, press, t.pressTics,
               t.delay, s_trialPressFrame);
    if (result)
        Bsnprintf(tail, sizeof(tail), "%s (curr %d kick %d pos %d last %d want %d sel %d/%d)\n", result, ps->curr_weapon, ps->kickback_pic,
                   ps->weapon_pos, ps->last_weapon, ps->wantweaponfire, ps->dn64_372, ps->dn64_376);
    else if (s_trialSwitch < 0)
        Bsnprintf(tail, sizeof(tail), "NO SWITCH | old shots %d ammo %d->%d\n", s_trialOldShots, s_trialOldAmmo[0], ps->ammo_amount[t.weapon]);
    else
        Bsnprintf(tail, sizeof(tail), "wpn %2d in %3d tics (frames %d,%d) | old shots %d ammo %d->%d | new shot %+d ammo %d->%d | changes %d final %d snd265 %d dn388 %d\n",
                   s_trialNewWeapon, s_trialSwitch - s_trialPress, s_trialFrame[1], s_trialFrame[0], s_trialOldShots,
                   s_trialOldAmmo[0], s_trialOldAmmo[1], s_trialNewShot >= 0 ? s_trialNewShot - s_trialSwitch : -999,
                   s_trialNewAmmo, ps->ammo_amount[s_trialNewWeapon], s_trialChanges, ps->curr_weapon, A_CheckSoundPlaying(ps->i, 265), ps->dn_388);
    OSD_Printf("%s%s", head, tail);
    s_trialPhase = TRIAL_COOLDOWN;
    s_trialTic = 0;
}

static void DukeMatch_TrialTick(void)
{
    if (s_trialNext >= s_trialCount)
        return;
    if (!DukeMatch_PlayerValid(s_trialPlayer) || sprite[g_player[s_trialPlayer].ps->i].extra <= 0)
        return;

    DukePlayer_t *const ps = g_player[s_trialPlayer].ps;
    uint32_t &bits = g_player[s_trialPlayer].inputBits->bits;
    DukeMatchTrial_t const &t = s_trial[s_trialNext];
    int32_t const frame = ps->kickback_pic;
    ++s_trialTic;

    switch (s_trialPhase)
    {
        case TRIAL_IDLE:
            if (t.weapon != KNEE_WEAPON)
                ps->gotweapon |= 1 << t.weapon;
            for (int32_t w = 1; w < MAX_WEAPONS; ++w)
                if (ps->gotweapon & (1 << w))
                    ps->ammo_amount[w] = ps->max_ammo_amount[w];
            if (t.ammo > 0)
                ps->ammo_amount[t.weapon] = min<int32_t>(t.ammo, ps->max_ammo_amount[t.weapon]);
            if (ps->curr_weapon != t.weapon)
                ps->wantweaponfire = t.weapon;
            s_trialPhase = TRIAL_EQUIP;
            s_trialTic = s_trialReady = 0;
            return;

        case TRIAL_EQUIP:
            if (ps->curr_weapon != t.weapon || frame || ps->weapon_pos || ps->last_weapon >= 0 || ps->wantweaponfire >= 0
                || ps->dn64_376 > 0 || ps->dn64_378 > 0 || ps->dn64_374 || ps->interface_toggle_flag || ps->quick_kick
                || ps->holster_weapon || ps->rapid_fire_hold)
            {
                s_trialReady = 0;
                if (s_trialTic > 150)
                {
                    s_trialPressFrame = -1;
                    DukeMatch_TrialEnd(ps, "NOT READY");
                }
                return;
            }
            if (++s_trialReady < 4)
                return;
            s_trialPhase = TRIAL_FIRE;
            s_trialTic = 0;
            s_trialFirstShot = s_trialPress = s_trialSwitch = s_trialNewShot = s_trialNewWeapon = -1;
            s_trialPressFrame = -1;
            s_trialFrame[0] = s_trialFrame[1] = s_trialFrame[2] = 0;
            s_trialOldShots = s_trialChanges = 0;
            s_trialCurr = ps->curr_weapon;
            fallthrough__;

        case TRIAL_FIRE:
            bits |= BIT(SK_FIRE);
            if (ps->curr_weapon != s_trialCurr)
            {
                ++s_trialChanges;
                s_trialCurr = ps->curr_weapon;
            }
            if (s_trialFirstShot < 0)
            {
                if (frame != 0 && ps->curr_weapon == t.weapon)
                    s_trialFirstShot = s_trialTic;
                else if (s_trialTic > 30)
                {
                    DukeMatch_TrialEnd(ps, "NO SHOT");
                    return;
                }
            }
            if (s_trialFirstShot >= 0 && s_trialPress < 0 && s_trialTic - s_trialFirstShot >= t.delay)
            {
                s_trialPress = s_trialTic;
                s_trialPressFrame = frame;
                s_trialOldAmmo[0] = ps->ammo_amount[t.weapon];
            }
            if (s_trialPress >= 0 && s_trialTic - s_trialPress < t.pressTics)
                bits = (bits & ~(15u << SK_WEAPON_BITS)) | ((uint32_t)t.bits << SK_WEAPON_BITS);
            if (s_trialPress >= 0 && s_trialTic > s_trialPress && s_trialSwitch < 0 && ps->curr_weapon == t.weapon && frame != 0
                && (s_trialFrame[0] == 0 || frame < s_trialFrame[0]))
                ++s_trialOldShots;
            if (s_trialPress >= 0 && s_trialSwitch < 0 && ps->curr_weapon != t.weapon)
            {
                s_trialSwitch = s_trialTic;
                s_trialNewWeapon = ps->curr_weapon;
                s_trialOldAmmo[1] = ps->ammo_amount[t.weapon];
                s_trialNewAmmo = ps->ammo_amount[s_trialNewWeapon];
                s_trialFrame[1] = s_trialFrame[2];
            }
            else if (s_trialSwitch < 0)
                s_trialFrame[2] = s_trialFrame[0];
            if (s_trialSwitch >= 0 && ps->curr_weapon == s_trialNewWeapon && frame != 0 && ps->weapon_pos == 0)
            {
                s_trialNewShot = s_trialTic;
                DukeMatch_TrialEnd(ps, nullptr);
                return;
            }
            s_trialFrame[0] = frame;
            if (s_trialPress >= 0 && s_trialTic - s_trialPress > 90)
                DukeMatch_TrialEnd(ps, nullptr);
            return;

        case TRIAL_COOLDOWN:
            if (s_trialTic < 30)
                return;
            ++s_trialNext;
            s_trialPhase = TRIAL_IDLE;
            if (s_trialNext >= s_trialCount)
            {
                OSD_Printf("DM: trials done\n");
                if (s_cmdQuitSeconds > 0)
                    s_cmdQuitSeconds = 1;  // -dmquit: end the run now
            }
            return;
    }
}

void DukeMatch_Tick(void)
{
    if (!g_redSplitDukeMatchMode || ud.pause_on)
        return;

    ++s_cmdTotalTics;
    DukeMatch_TrialTick();

    if (!s_matchOver)
    {
        ++s_matchTics;

        if (g_redSplitDukeMatchType == DM_TYPE_TIMELIMIT && g_redSplitDukeMatchLimit > 0
            && s_matchTics >= g_redSplitDukeMatchLimit * 60 * REALGAMETICSPERSEC)
            DukeMatch_EndMatch("time limit");

        if (g_redSplitDukeMatchType == DM_TYPE_SURVIVOR && g_redSplitDukeMatchLimit > 0)
        {
            int32_t standing = 0;
            for (int32_t TRAVERSE_CONNECT(i))
                if (!DukeMatch_IsEliminated(i))
                    ++standing;
            if (standing <= 1)
                DukeMatch_EndMatch("last one standing");
        }

        if (g_dukeMatchLog)
        {
            int32_t const voices = FX_SoundsPlaying();
            s_soundVoicesPeak = max(s_soundVoicesPeak, voices);
            s_soundSlotsPeak = max(s_soundSlotsPeak, RT_SoundSlotsInUse());
            if (voices >= ud.config.NumVoices)
                ++s_soundFullTics;
        }

        if (g_dukeMatchLog && g_dukeMatchStatusSeconds > 0 && s_matchTics / REALGAMETICSPERSEC >= s_lastStatusSecond + g_dukeMatchStatusSeconds)
        {
            s_lastStatusSecond = s_matchTics / REALGAMETICSPERSEC;
            DukeMatch_LogStatus();
        }
        return;
    }

    ++s_matchOverTics;

    // The scoreboard shows the winner: take the quote off the views when it comes up.
    if (s_matchOverTics == REALGAMETICSPERSEC)
        for (int32_t TRAVERSE_CONNECT(i))
            if (g_player[i].ps != nullptr && g_player[i].ps->ftq == QUOTE_RESERVED4)
                g_player[i].ps->fta = 0;

    // Everybody freezes while the scores are up; humans can skip with fire/jump/use after a moment.
    int32_t skip = 0;
    for (int32_t TRAVERSE_CONNECT(i))
    {
        input_t *const in = g_player[i].inputBits;
        if (in == nullptr)
            continue;

        if (!DukeMatch_IsBot(i))
        {
            int32_t const down = (in->bits & (BIT(SK_FIRE) | BIT(SK_JUMP) | BIT(SK_OPEN))) != 0;
            if (down && !s_humanFireWasDown[i] && s_matchOverTics > REALGAMETICSPERSEC * 3)
                skip = 1;
            s_humanFireWasDown[i] = down;
        }

        uint32_t const keep = in->bits & BIT(SK_ESCAPE);
        Bmemset(in, 0, sizeof(input_t));
        in->bits = keep;
    }

    if (skip || s_matchOverTics > REALGAMETICSPERSEC * 12)
        s_pendingNextMap = 1;
}

//////////////////////////////////////////////////////////////////////////////
// Humans joining or leaving with bots in the game
//////////////////////////////////////////////////////////////////////////////

struct DukeMatchSlot_t
{
    DukePlayer_t   ps;
    int32_t        pcolor, pteam;
    char           playerquitflag;
    uint8_t        frags[MAXPLAYERS];
    uint8_t        wchoice[MAX_WEAPONS];
    char           user_name[32];
    DukeBotState_t bot;
    int32_t        lives;
};

static DukeMatchSlot_t s_slotTemp[MAXPLAYERS];

static void DukeMatch_ApplyRemap(int32_t const *const remap, int32_t const count)
{
    // Frag table columns, attacker references and sprite owners follow the moved slots.
    for (int32_t i = 0; i < count; ++i)
    {
        uint8_t frags[MAXPLAYERS];
        Bmemcpy(frags, g_player[i].frags, sizeof(frags));
        for (int32_t j = 0; j < count; ++j)
            g_player[i].frags[remap[j]] = frags[j];

        DukePlayer_t *const ps = g_player[i].ps;
        if (ps == nullptr)
            continue;

        if (ps->frag_ps < count)
            ps->frag_ps = remap[ps->frag_ps];

        // Free slots can hold a stale sprite number, leave those sprites alone.
        if (g_player[i].playerquitflag && (unsigned)ps->i < MAXSPRITES && sprite[ps->i].picnum == APLAYER)
            sprite[ps->i].yvel = i;

        DukeBotState_t &b = s_bot[i];
        if ((unsigned)b.target < (unsigned)count)
            b.target = remap[b.target];
        if ((unsigned)b.goalPlayer < (unsigned)count)
            b.goalPlayer = remap[b.goalPlayer];
        if ((unsigned)b.lastAttacker < (unsigned)count)
            b.lastAttacker = remap[b.lastAttacker];
    }
}

// Rotates the player slots first..last by one. direction +1: every slot moves up one and the last
// one wraps to first; -1: every slot moves down one and the first wraps to last.
static void DukeMatch_RotateSlots(int32_t const first, int32_t const last, int32_t const direction)
{
    if (first >= last || first < 0 || last >= MAXPLAYERS)
        return;

    for (int32_t i = first; i <= last; ++i)
    {
        G_MaybeAllocPlayer(i);

        DukeMatchSlot_t &t = s_slotTemp[i];
        playerdata_t const *const pd = &g_player[i];
        t.ps = *pd->ps;
        t.pcolor = pd->pcolor;
        t.pteam = pd->pteam;
        t.playerquitflag = pd->playerquitflag;
        Bmemcpy(t.frags, pd->frags, sizeof(t.frags));
        Bmemcpy(t.wchoice, pd->wchoice, sizeof(t.wchoice));
        Bmemcpy(t.user_name, pd->user_name, sizeof(t.user_name));
        t.bot = s_bot[i];
        t.lives = s_lives[i];
    }

    int32_t remap[MAXPLAYERS];
    for (int32_t i = 0; i < MAXPLAYERS; ++i)
        remap[i] = i;

    for (int32_t i = first; i <= last; ++i)
    {
        int32_t const to = direction > 0 ? (i == last ? first : i + 1) : (i == first ? last : i - 1);
        remap[i] = to;

        DukeMatchSlot_t const &t = s_slotTemp[i];
        playerdata_t *const pd = &g_player[to];
        *pd->ps = t.ps;
        pd->pcolor = t.pcolor;
        pd->pteam = t.pteam;
        pd->playerquitflag = t.playerquitflag;
        Bmemcpy(pd->frags, t.frags, sizeof(t.frags));
        Bmemcpy(pd->wchoice, t.wchoice, sizeof(t.wchoice));
        Bmemcpy(pd->user_name, t.user_name, sizeof(t.user_name));
        s_bot[to] = t.bot;
        s_lives[to] = t.lives;
        P_RedSplitResetRespawnState(to);
    }

    DukeMatch_ApplyRemap(remap, max<int32_t>(last + 1, ud.multimode));
}

static int32_t DukeMatch_InGameWithBots(void)
{
    return g_redSplitDukeMatchMode && g_redSplitDukeMatchBots > 0 && g_player[myconnectindex].ps != nullptr
           && (g_player[myconnectindex].ps->gm & MODE_GAME) && numplayers < 2;
}

void DukeMatch_BeforeHumanCountChange(int32_t const oldHumans, int32_t const newHumans)
{
    if (!DukeMatch_InGameWithBots() || newHumans <= oldHumans)
        return;

    int32_t const bots = clamp<int32_t>(g_redSplitDukeMatchBots, 0, MAXPLAYERS - newHumans);
    g_redSplitDukeMatchBots = bots;

    // Move the bots up so the new human slots are free.
    for (int32_t step = 0; step < newHumans - oldHumans; ++step)
        DukeMatch_RotateSlots(oldHumans + step, oldHumans + step + bots, 1);

    DMLOG(1, "humans %d -> %d: bots moved to slots %d..%d\n", oldHumans, newHumans, newHumans, newHumans + bots - 1);
}

static int32_t s_humansBeforeChange = -1;

void DukeMatch_AfterHumanCountChange(int32_t const newHumans)
{
    if (!DukeMatch_InGameWithBots())
        return;

    int32_t const bots = clamp<int32_t>(g_redSplitDukeMatchBots, 0, MAXPLAYERS - newHumans);
    int32_t const oldHumans = s_humansBeforeChange >= 0 ? s_humansBeforeChange : newHumans;
    s_humansBeforeChange = -1;

    // A human left: the bots still sit after the old human slots, move them down.
    for (int32_t step = 0; step < oldHumans - newHumans; ++step)
        DukeMatch_RotateSlots(oldHumans - 1 - step, oldHumans - 1 - step + bots, -1);

    g_redSplitDukeMatchBots = bots;
    g_redSplitDukeMatchHumanPlayers = newHumans;
    ud.multimode = newHumans + bots;
    g_mostConcurrentPlayers = max<int32_t>(g_mostConcurrentPlayers, ud.multimode);

    for (int32_t i = newHumans; i < newHumans + bots; ++i)
    {
        g_player[i].playerquitflag = 1;
        g_redSplitPlayerInput[i] = RN_SPLIT_INPUT_NONE;
        g_redSplitPlayerInputManual[i] = 0;
        if (g_player[i].ps != nullptr && (unsigned)g_player[i].ps->i < MAXSPRITES)
            sprite[g_player[i].ps->i].yvel = i;
    }
    for (int32_t i = newHumans + bots; i < MAXPLAYERS; ++i)
        g_player[i].playerquitflag = 0;

    DukeMatch_RebuildConnectChain(ud.multimode);
    RedSplit_ResetInputQueues();

    DMLOG(1, "humans now %d, bots %d, players %d\n", newHumans, bots, ud.multimode);
}

// Called by RedSplit_DisconnectPlayer before it changes anything.
void DukeMatch_NoteHumanCount(int32_t const humans)
{
    s_humansBeforeChange = humans;
}

//////////////////////////////////////////////////////////////////////////////
// Scoreboard
//////////////////////////////////////////////////////////////////////////////

static char const *DukeMatch_LevelName(int32_t const levelNum)
{
    switch (levelNum)
    {
        case 27: return "Stadium";
        case 30: return "Castle Dukenstein";
        case 31: return "Piracy";
        case 32: return "Shaft";
        case 33: return "Noctis Labyrinthus";
    }
    return "DukeMatch";
}

void DukeMatch_DrawScoreboard(void)
{
    if (!DukeMatch_ScoreboardVisible())
        return;

    int32_t order[MAXPLAYERS];
    int32_t const count = DukeMatch_SortedPlayers(order);
    int32_t const survivor = g_redSplitDukeMatchType == DM_TYPE_SURVIVOR && g_redSplitDukeMatchLimit > 0;
    int32_t const orient = 2 + 8 + 16 + ROTATESPRITE_MAX;

#ifdef REALITY
    if (REALITY)
        RT_DisablePolymost(0);
#endif

    // Darken the game behind the table.
    videoFadeToBlack(1);
    int32_t const top = count > 10 ? 14 : 34;

    char text[96];
    if (s_matchOver)
    {
        if (s_matchWinner >= 0)
            Bsnprintf(text, sizeof(text), "%s wins!", DukeMatch_PlayerName(s_matchWinner));
        else
            Bsnprintf(text, sizeof(text), "Draw!");
    }
    else
        Bsnprintf(text, sizeof(text), "DukeMatch");
    gametext_center(top + 4, text);
    gametext_center(top + 14, DukeMatch_LevelName(g_redSplitDukeMatchLevel));

    int32_t const headerY = top + 28;
    minitext(52, headerY, "Name", 8, orient);
    minitext(170, headerY, "Score", 8, orient);
    minitext(206, headerY, "Deaths", 8, orient);
    if (survivor)
        minitext(246, headerY, "Lives", 8, orient);

    int32_t y = headerY + 9;
    for (int32_t i = 0; i < count; ++i, y += 9)
    {
        int32_t const p = order[i];
        int32_t const pal = g_player[p].ps != nullptr ? g_player[p].ps->palookup : 0;

        Bsnprintf(text, sizeof(text), "%d. %s", DukeMatch_GetRank(p, nullptr), DukeMatch_PlayerName(p));
        minitext(52, y, text, pal, orient);

        Bsnprintf(text, sizeof(text), "%d", DukeMatch_GetScore(p));
        minitext(170, y, text, 2, orient);

        Bsnprintf(text, sizeof(text), "%d", DukeMatch_GetDeaths(p));
        minitext(206, y, text, 2, orient);

        if (survivor)
        {
            Bsnprintf(text, sizeof(text), DukeMatch_IsEliminated(p) ? "Out" : "%d", s_lives[p]);
            minitext(246, y, text, DukeMatch_IsEliminated(p) ? 2 : 0, orient);
        }
    }

    if (s_matchOver)
    {
        Bsnprintf(text, sizeof(text), "Next: %s", DukeMatch_LevelName(DukeMatch_NextLevel(g_redSplitDukeMatchLevel)));
        minitext(52, y + 4, text, 0, orient);
        if (s_matchOverTics > REALGAMETICSPERSEC * 3)
            minitext(170, y + 4, "Fire to continue", 0, orient);
    }
    else if (g_redSplitDukeMatchType == DM_TYPE_TIMELIMIT && g_redSplitDukeMatchLimit > 0)
    {
        int32_t const left = DukeMatch_TimeLeftSeconds();
        Bsnprintf(text, sizeof(text), "Time left %d:%02d", left / 60, left % 60);
        minitext(52, y + 4, text, 0, orient);
    }
    else if (g_redSplitDukeMatchType == DM_TYPE_FRAGLIMIT && g_redSplitDukeMatchLimit > 0)
    {
        Bsnprintf(text, sizeof(text), "Score limit %d", g_redSplitDukeMatchLimit);
        minitext(52, y + 4, text, 0, orient);
    }

#ifdef REALITY
    if (REALITY)
        RT_EnablePolymost();
#endif
}

//////////////////////////////////////////////////////////////////////////////
// Command line, console and test harness
//////////////////////////////////////////////////////////////////////////////

// Virtual test pads (-vpads, -vp), see DukeMatch_VirtualPadPump.
static int32_t s_vpadCount, s_vpadStartMs = -1, s_vpStepCount, s_vpStepNext;
static int32_t s_vpStepMs[64];
static char s_vpStepText[64][48];

// -dukematch humans,bots,level,skill,type,limit   start a DukeMatch right away (all fields optional)
// -dmwindowed [WxH]                              windowed (960x540 or WxH) instead of the forced fullscreen
// -dmlog [level]                                 log DukeMatch events to the console/log file, with
//                                                hit rates per bot skill every 10 s; 2 adds bot
//                                                decisions and the most common sprites, 3 bot input.
//                                                With -dmcmd "1,dm_botskill mix" every skill plays.
// -dmbotplay                                     the bot AI also plays the human slots (soak test)
// -dmquit seconds                                quit after this many seconds (all maps together)
// -dmshot seconds                                take a screenshot at this time (repeatable); with
//                                                any -dmshot, every end-of-match scoreboard too
// -dmview player                                watch that player (a bot) in the full-screen view
// -dmcmd seconds,command                         run a console command at this time (repeatable),
//                                                e.g. -dmcmd "20,dm_humans 2"
int32_t DukeMatch_ParseCommandLineArg(char const *const arg, int32_t const argc, char const *const *const argv, int32_t *const index)
{
    auto nextValue = [&](void) -> char const * {
        if (*index + 1 < argc && argv[*index + 1][0] != '-')
            return argv[++*index];
        return nullptr;
    };

    if (!Bstrcasecmp(arg, "dukematch"))
    {
        s_cmdStartPending = 1;
        if (char const *const spec = nextValue())
        {
            int32_t values[6] = { s_cmdHumans, s_cmdBots, s_cmdLevel, s_cmdSkill, s_cmdType, s_cmdLimit };
            char const *p = spec;
            for (int32_t i = 0; i < 6 && *p; ++i)
            {
                if (*p != ',')
                    values[i] = Batol(p);
                while (*p && *p != ',')
                    ++p;
                if (*p == ',')
                    ++p;
            }
            s_cmdHumans = values[0];
            s_cmdBots = values[1];
            s_cmdLevel = values[2];
            s_cmdSkill = values[3];
            s_cmdType = values[4];
            s_cmdLimit = values[5];
        }
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmwindowed"))
    {
        s_cmdWindowed = 1;
        if (char const *const size = nextValue())
        {
            int32_t w = 0, h = 0;
            if (sscanf(size, "%dx%d", &w, &h) == 2 && w >= 320 && h >= 200)
            {
                s_cmdWindowW = w;
                s_cmdWindowH = h;
            }
        }
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmlog"))
    {
        char const *const value = nextValue();
        g_dukeMatchLog = value ? max<int32_t>(1, Batol(value)) : 1;
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmview"))
    {
        char const *const value = nextValue();
        s_cmdView = value ? Batol(value) : -1;
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmbotplay"))
    {
        g_dukeMatchBotPlay = 1;
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmquit"))
    {
        char const *const value = nextValue();
        s_cmdQuitSeconds = value ? Batol(value) : 60;
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmshot"))
    {
        char const *const value = nextValue();
        if (value && s_cmdShotCount < (int32_t)ARRAY_SIZE(s_cmdShotSeconds))
            s_cmdShotSeconds[s_cmdShotCount++] = Batol(value);
        ++*index;
        return 1;
    }

    if (!Bstrcasecmp(arg, "vpads"))
    {
        char const *const value = nextValue();
        s_vpadCount = value ? clamp(Batol(value), 0, 4) : 2;
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "vp"))
    {
        char const *const value = nextValue();
        char const *const comma = value ? Bstrchr(value, ',') : nullptr;
        if (comma && s_vpStepCount < ARRAY_SSIZE(s_vpStepMs))
        {
            s_vpStepMs[s_vpStepCount] = Batol(value);
            Bstrncpyz(s_vpStepText[s_vpStepCount], comma + 1, sizeof(s_vpStepText[0]));
            ++s_vpStepCount;
        }
        ++*index;
        return 1;
    }
    if (!Bstrcasecmp(arg, "dmcmd"))
    {
        char const *const value = nextValue();
        char const *const comma = value ? Bstrchr(value, ',') : nullptr;
        if (comma && s_cmdExecCount < (int32_t)ARRAY_SIZE(s_cmdExecSeconds))
        {
            s_cmdExecSeconds[s_cmdExecCount] = Batol(value);
            Bstrncpyz(s_cmdExecText[s_cmdExecCount], comma + 1, sizeof(s_cmdExecText[0]));
            ++s_cmdExecCount;
        }
        ++*index;
        return 1;
    }

    return 0;
}

void DukeMatch_ApplyStartupOverrides(void)
{
    if (!s_cmdWindowed)
        return;

    ud.setup.fullscreen = 0;
    ud.setup.xdim = s_cmdWindowW;
    ud.setup.ydim = s_cmdWindowH;
}

int32_t DukeMatch_ConsumeCommandLineStart(void)
{
    if (!s_cmdStartPending)
        return 0;

    s_cmdStartPending = 0;
    DukeMatch_StartMatch(s_cmdHumans, s_cmdBots, s_cmdSkill, s_cmdType, s_cmdLimit, s_cmdLevel);
    return 1;
}

// Test aid for the pads that start a game: virtual SDL game controllers driven by a script, so menu
// starts can be tested without real pads. -vpads <n> attaches n virtual controllers at the first
// frame; -vp "<ms>,<action>" (up to 64) runs <action> <ms> after that frame: "p<pad>:<button>[:<ms>]"
// holds a button of virtual pad <pad> (1-based; a b x y back start up down left right, or lsup
// lsdown lsleft lsright for the left stick) for 120 ms or <ms>; "k:<key>[:<ms>]" presses a key
// (enter up down left right esc) through SDL's event queue; anything else is a console command.
// Run with SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1 when the window has no focus.
static SDL_Joystick *s_vpad[4];
static int32_t s_vpadReleaseMs[4][SDL_CONTROLLER_BUTTON_MAX + 4];
static int32_t s_vpKeyReleaseMs[6];
static MenuID_t s_vpLastMenu = (MenuID_t)-100;
static SDL_Scancode const s_vpKeyScancodes[6] = { SDL_SCANCODE_RETURN, SDL_SCANCODE_UP, SDL_SCANCODE_DOWN,
                                                  SDL_SCANCODE_LEFT, SDL_SCANCODE_RIGHT, SDL_SCANCODE_ESCAPE };

static void DukeMatch_VirtualKeySet(int32_t const key, int32_t const down)
{
    SDL_Event ev;
    Bmemset(&ev, 0, sizeof(ev));
    ev.type = down ? SDL_KEYDOWN : SDL_KEYUP;
    ev.key.state = down ? SDL_PRESSED : SDL_RELEASED;
    ev.key.keysym.scancode = s_vpKeyScancodes[key];
    ev.key.keysym.sym = SDL_GetKeyFromScancode(s_vpKeyScancodes[key]);
    SDL_PushEvent(&ev);
}

static void DukeMatch_VirtualPadSet(int32_t const pad, int32_t const control, int32_t const down)
{
    if (control < SDL_CONTROLLER_BUTTON_MAX)
        SDL_JoystickSetVirtualButton(s_vpad[pad], control, down);
    else  // the left stick: 0 lsup, 1 lsdown, 2 lsleft, 3 lsright
    {
        int32_t const dir = control - SDL_CONTROLLER_BUTTON_MAX;
        SDL_JoystickSetVirtualAxis(s_vpad[pad], dir < 2 ? SDL_CONTROLLER_AXIS_LEFTY : SDL_CONTROLLER_AXIS_LEFTX,
                                   down ? ((dir & 1) ? 32767 : -32768) : 0);
    }
}

void DukeMatch_VirtualPadPump(void)
{
    if (s_vpadCount <= 0 && s_vpStepCount <= 0)
        return;

    int32_t const now = (int32_t)timerGetTicks();
    if (s_vpadStartMs < 0)
    {
        s_vpadStartMs = now;
        for (int32_t i = 0; i < s_vpadCount; ++i)
        {
            SDL_VirtualJoystickDesc desc;
            Bmemset(&desc, 0, sizeof(desc));
            desc.version = SDL_VIRTUAL_JOYSTICK_DESC_VERSION;
            desc.type = SDL_JOYSTICK_TYPE_GAMECONTROLLER;
            desc.naxes = SDL_CONTROLLER_AXIS_MAX;
            desc.nbuttons = SDL_CONTROLLER_BUTTON_MAX;
            desc.name = "Rednukem test pad";
            int32_t const deviceIndex = SDL_JoystickAttachVirtualEx(&desc);
            s_vpad[i] = deviceIndex >= 0 ? SDL_JoystickOpen(deviceIndex) : nullptr;
            OSD_Printf("VP: virtual pad %d attached as SDL device %d%s\n", i + 1, deviceIndex, s_vpad[i] ? "" : " (open failed)");
        }
    }

    for (int32_t pad = 0; pad < s_vpadCount; ++pad)
        for (int32_t c = 0; c < SDL_CONTROLLER_BUTTON_MAX + 4; ++c)
            if (s_vpad[pad] && s_vpadReleaseMs[pad][c] > 0 && now >= s_vpadReleaseMs[pad][c])
            {
                s_vpadReleaseMs[pad][c] = 0;
                DukeMatch_VirtualPadSet(pad, c, 0);
            }
    for (int32_t key = 0; key < ARRAY_SSIZE(s_vpKeyReleaseMs); ++key)
        if (s_vpKeyReleaseMs[key] > 0 && now >= s_vpKeyReleaseMs[key])
        {
            s_vpKeyReleaseMs[key] = 0;
            DukeMatch_VirtualKeySet(key, 0);
        }

    if (g_currentMenu != s_vpLastMenu)
    {
        s_vpLastMenu = g_currentMenu;
        OSD_Printf("VP: %d ms: menu %d\n", now - s_vpadStartMs, (int32_t)g_currentMenu);
    }

    while (s_vpStepNext < s_vpStepCount && now - s_vpadStartMs >= s_vpStepMs[s_vpStepNext])
    {
        char const *const text = s_vpStepText[s_vpStepNext++];
        OSD_Printf("VP: %d ms: %s\n", now - s_vpadStartMs, text);
        if (text[0] == 'k' && text[1] == ':')
        {
            static char const *const keyNames[] = { "enter", "up", "down", "left", "right", "esc" };
            char name[16];
            Bstrncpyz(name, text + 2, sizeof(name));
            char *const colon = Bstrchr(name, ':');
            int32_t const holdMs = colon ? Batol(colon + 1) : 120;
            if (colon)
                *colon = 0;
            int32_t key = -1;
            for (int32_t i = 0; i < ARRAY_SSIZE(keyNames) && key < 0; ++i)
                if (!Bstrcasecmp(name, keyNames[i]))
                    key = i;
            if (key < 0)
                OSD_Printf("VP: bad step %s\n", text);
            else
            {
                DukeMatch_VirtualKeySet(key, 1);
                s_vpKeyReleaseMs[key] = now + max<int32_t>(holdMs, 1);
            }
            continue;
        }
        if (text[0] != 'p' || text[1] < '1' || text[1] > '4' || text[2] != ':')
        {
            OSD_Dispatch(text);
            continue;
        }
        int32_t const pad = text[1] - '1';
        static char const *const names[] = { "a", "b", "x", "y", "back", "guide", "start", "ls", "rs", "lb", "rb",
                                             "up", "down", "left", "right" };
        static char const *const stickNames[] = { "lsup", "lsdown", "lsleft", "lsright" };
        char name[16];
        Bstrncpyz(name, text + 3, sizeof(name));
        char *const colon = Bstrchr(name, ':');
        int32_t const holdMs = colon ? Batol(colon + 1) : 120;
        if (colon)
            *colon = 0;
        int32_t control = -1;
        for (int32_t i = 0; i < ARRAY_SSIZE(names) && control < 0; ++i)
            if (!Bstrcasecmp(name, names[i]))
                control = i;
        for (int32_t i = 0; i < ARRAY_SSIZE(stickNames) && control < 0; ++i)
            if (!Bstrcasecmp(name, stickNames[i]))
                control = SDL_CONTROLLER_BUTTON_MAX + i;
        if (pad >= s_vpadCount || !s_vpad[pad] || control < 0)
        {
            OSD_Printf("VP: bad step %s\n", text);
            continue;
        }
        DukeMatch_VirtualPadSet(pad, control, 1);
        s_vpadReleaseMs[pad][control] = now + max<int32_t>(holdMs, 1);
    }
}

static char const *DukeMatch_InputName(int32_t const inputSource)
{
    static char const *const names[] = { "none", "kbm", "pad1", "pad2", "pad3", "pad4", "pad5" };
    return (unsigned)(inputSource + 1) < ARRAY_SIZE(names) ? names[inputSource + 1] : "?";
}

// dm_inputs: the four player slots' inputs (in use / saved, * = manual) and the connected pads.
static int osdcmd_dm_inputs(osdcmdptr_t UNUSED(parm))
{
    UNREFERENCED_CONST_PARAMETER(parm);
    char text[256];
    int32_t len = Bsnprintf(text, sizeof(text), "VP: inputs (%d pads, %d players, menu %d, ingame %d):", joyGetConnectedGamepadCount(),
                            ud.multimode, (int32_t)g_currentMenu,
                            g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME) ? 1 : 0);
    for (int32_t i = 0; i < 4; ++i)
        len += Bsnprintf(text + len, sizeof(text) - len, " P%d %s%s/%s%s", i + 1, DukeMatch_InputName(g_redSplitPlayerInput[i]),
                         g_redSplitPlayerInputManual[i] ? "*" : "", DukeMatch_InputName(g_redSplitSavedPlayerInput[i]),
                         g_redSplitSavedPlayerInputManual[i] ? "*" : "");
    OSD_Printf("%s\n", text);
    for (int32_t i = 0; i < SDL_NumJoysticks(); ++i)
        OSD_Printf("VP: SDL device %d: %s\n", i, SDL_JoystickNameForIndex(i));
    return OSDCMD_OK;
}

// dm_setinput <slot 1-4> <none|kbm|pad1-pad5> [manual]: sets a player slot's saved input, as the
// Controls menu would.
static int osdcmd_dm_setinput(osdcmdptr_t parm)
{
    if (parm->numparms < 2)
        return OSDCMD_SHOWHELP;
    int32_t const slot = Batol(parm->parms[0]) - 1;
    int32_t input = -2;
    for (int32_t i = -1; i <= RN_SPLIT_INPUT_PAD5; ++i)
        if (!Bstrcasecmp(parm->parms[1], DukeMatch_InputName(i)))
            input = i;
    if ((unsigned)slot >= MAXPLAYERS || input < -1)
        return OSDCMD_SHOWHELP;
    int32_t const manual = parm->numparms > 2 ? Batol(parm->parms[2]) : (input != RN_SPLIT_INPUT_NONE);
    g_redSplitSavedPlayerInput[slot] = g_redSplitPlayerInput[slot] = input;
    g_redSplitSavedPlayerInputManual[slot] = g_redSplitPlayerInputManual[slot] = manual;
    return OSDCMD_OK;
}

// dm_pos: every player's position and angle (to see who moves).
static int osdcmd_dm_pos(osdcmdptr_t UNUSED(parm))
{
    UNREFERENCED_CONST_PARAMETER(parm);
    char text[256];
    int32_t len = Bsnprintf(text, sizeof(text), "VP: positions:");
    for (int32_t TRAVERSE_CONNECT(i))
        if (g_player[i].ps != nullptr && len < (int32_t)sizeof(text))
            len += Bsnprintf(text + len, sizeof(text) - len, " P%d %d,%d a%d", i + 1, g_player[i].ps->pos.x, g_player[i].ps->pos.y,
                             fix16_to_int(g_player[i].ps->q16ang));
    OSD_Printf("%s\n", text);
    return OSDCMD_OK;
}

void DukeMatch_MainLoopUpdate(void)
{
    DukeMatch_VirtualPadPump();

    if (s_pendingNextMap && g_redSplitDukeMatchMode)
    {
        s_pendingNextMap = 0;
        int32_t const nextLevel = DukeMatch_NextLevel(g_redSplitDukeMatchLevel);
        DMLOG(1, "next map: %d\n", nextLevel);
        DukeMatch_StartMatch(DukeMatch_HumanCount(), DukeMatch_BotCount(), g_redSplitDukeMatchBotSkill,
                             g_redSplitDukeMatchType, g_redSplitDukeMatchLimit, nextLevel);
        return;
    }

    if (!g_redSplitDukeMatchMode)
        return;

    // Test aid: watch another player (a bot) in the full-screen view.
    if (s_cmdView >= 0 && g_fakeMultiMode < 2 && DukeMatch_PlayerValid(s_cmdView))
        screenpeek = s_cmdView;

    // Test runs count time across map changes.
    int32_t const seconds = s_cmdTotalTics / REALGAMETICSPERSEC;

    if (s_cmdShotsTaken < s_cmdShotCount && seconds >= s_cmdShotSeconds[s_cmdShotsTaken])
    {
        ++s_cmdShotsTaken;
        videoCaptureScreen("dukematch0000.png", 0);
        OSD_Printf("DM: screenshot at %d s\n", seconds);
    }

    if (s_cmdBurstLeft > 0 && s_cmdTotalTics >= s_cmdBurstNextTic)
    {
        --s_cmdBurstLeft;
        s_cmdBurstNextTic = s_cmdTotalTics + s_cmdBurstEvery;
        videoCaptureScreen("dukematch0000.png", 0);
    }

    for (int32_t i = 0; i < s_cmdExecCount; ++i)
    {
        if (s_cmdExecDone[i] || seconds < s_cmdExecSeconds[i])
            continue;
        s_cmdExecDone[i] = 1;
        OSD_Printf("DM: -dmcmd at %d s: %s\n", seconds, s_cmdExecText[i]);
        OSD_Dispatch(s_cmdExecText[i]);
    }

    // With -dmshot, also capture each end-of-match scoreboard.
    if (s_cmdShotCount > 0 && s_matchOver && !s_cmdEndShotTaken && s_matchOverTics >= REALGAMETICSPERSEC * 2)
    {
        s_cmdEndShotTaken = 1;
        videoCaptureScreen("dukematch0000.png", 0);
        OSD_Printf("DM: end of match screenshot at %d s\n", seconds);
    }

    if (s_cmdQuitSeconds > 0 && seconds >= s_cmdQuitSeconds && !s_cmdQuitRequested)
    {
        s_cmdQuitRequested = 1;
        DukeMatch_LogStatus();
        OSD_Printf("DM: -dmquit time reached, quitting\n");
        G_GameExit("");  // an empty message skips the end-of-game score screen
    }
}

static int osdcmd_dm_status(osdcmdptr_t UNUSED(parm))
{
    UNREFERENCED_CONST_PARAMETER(parm);

    if (!g_redSplitDukeMatchMode)
    {
        OSD_Printf("Not in a DukeMatch.\n");
        return OSDCMD_OK;
    }

    DukeMatch_LogStatus();
    return OSDCMD_OK;
}

static int osdcmd_dm_start(osdcmdptr_t parm)
{
    int32_t values[6] = { 1, 3, 30, 1, 0, -1 };
    for (int32_t i = 0; i < parm->numparms && i < 6; ++i)
        values[i] = Batol(parm->parms[i]);

    DukeMatch_StartMatch(values[0], values[1], values[3], values[4], values[5], values[2]);
    return OSDCMD_OK;
}

static int osdcmd_dm_humans(osdcmdptr_t parm)
{
    if (parm->numparms != 1)
        return OSDCMD_SHOWHELP;

    int32_t const wanted = clamp<int32_t>(Batol(parm->parms[0]), 1, 4);
    int32_t const current = DukeMatch_HumanCount();

    if (wanted > current)
        RedSplit_SetPlayerCount(wanted);
    else
        for (int32_t i = current; i > wanted; --i)
            RedSplit_DisconnectPlayer(i - 1);

    OSD_Printf("Humans: %d, players: %d\n", DukeMatch_HumanCount(), ud.multimode);
    return OSDCMD_OK;
}

// Test aid: a shrinker hit on a player, as if the shooter had fired it (for stomp tests).
static int osdcmd_dm_botskill(osdcmdptr_t parm)
{
    if (parm->numparms == 1 && !Bstrcasecmp(parm->parms[0], "mix"))
    {
        // Every skill in one match, to compare them against the same opponents.
        int32_t n = 0;
        for (int32_t TRAVERSE_CONNECT(i))
            if (DukeMatch_IsBot(i) || g_dukeMatchBotPlay)
                s_botSkill[i] = (n++ % 4) + 1;
    }
    else if (parm->numparms == 2 && DukeMatch_PlayerValid(Batol(parm->parms[0])))
        s_botSkill[Batol(parm->parms[0])] = clamp<int32_t>(Batol(parm->parms[1]), 0, 3) + 1;
    else
        return OSDCMD_SHOWHELP;

    for (int32_t TRAVERSE_CONNECT(i))
        if (s_botSkill[i] > 0)
            OSD_Printf("DM: %s plays at skill %d\n", DukeMatch_PlayerName(i), s_botSkill[i] - 1);
    return OSDCMD_OK;
}

static int osdcmd_dm_shrink(osdcmdptr_t parm)
{
    if (parm->numparms != 2)
        return OSDCMD_SHOWHELP;

    int32_t const victim = Batol(parm->parms[0]);
    int32_t const shooter = Batol(parm->parms[1]);
    if (!g_redSplitDukeMatchMode || !DukeMatch_PlayerValid(victim) || !DukeMatch_PlayerValid(shooter) || victim == shooter)
        return OSDCMD_OK;

    int32_t const victimSprite = g_player[victim].ps->i;
    spritetype const *const v = &sprite[victimSprite];
    int32_t const spark = A_InsertSprite(v->sectnum, v->x, v->y, v->z, SHRINKSPARK, -16, 28, 28, v->ang, 0, 0,
                                         g_player[shooter].ps->i, STAT_MISC);
    sprite[spark].extra = 1;  // the pending hit starts at -1: this makes it 0, a hit that does no damage
    A_DamageObject(victimSprite, spark);
    A_DeleteSprite(spark);

    OSD_Printf("DM: %s shrinks %s\n", DukeMatch_PlayerName(shooter), DukeMatch_PlayerName(victim));
    return OSDCMD_OK;
}

// Test aid for the out-of-ammo weapon switch: dm_ammo 0 all 0 2 20 3 30 empties everything but the
// knee, then gives the shotgun 20 and the SMG 30 (slot numbers as in dm_status's wpn=).
static int osdcmd_dm_ammo(osdcmdptr_t parm)
{
    if (parm->numparms < 3 || !(parm->numparms & 1))
        return OSDCMD_SHOWHELP;

    int32_t const playerNum = Batol(parm->parms[0]);
    if (!g_redSplitDukeMatchMode || !DukeMatch_PlayerValid(playerNum))
        return OSDCMD_OK;

    DukePlayer_t *const ps = g_player[playerNum].ps;
    for (int32_t i = 1; i + 1 < parm->numparms; i += 2)
    {
        int32_t const all = !Bstrcasecmp(parm->parms[i], "all");
        int32_t const weaponNum = all ? 1 : Batol(parm->parms[i]);
        int32_t const lastWeapon = all ? MAX_WEAPONS - 1 : weaponNum;
        for (int32_t w = weaponNum; w <= lastWeapon && (unsigned)w < MAX_WEAPONS; ++w)
            ps->ammo_amount[w] = clamp(Batol(parm->parms[i + 1]), 0, ps->max_ammo_amount[w]);
    }

    OSD_Printf("DM: %s ammo now", DukeMatch_PlayerName(playerNum));
    for (int32_t w = 0; w < 15 && w < MAX_WEAPONS; ++w)
        OSD_Printf(" %d", ps->ammo_amount[w]);
    OSD_Printf(" (curr %d)\n", ps->curr_weapon);
    return OSDCMD_OK;
}

// Test aid for weapon art: dm_shots 8 2 takes 8 screenshots, one every 2 game tics, starting now.
// With -dmcmd "10,gamefunc_fire;dm_shots 8 2" it captures the firing frames.
static int osdcmd_dm_shots(osdcmdptr_t parm)
{
    if (parm->numparms != 2)
        return OSDCMD_SHOWHELP;

    s_cmdBurstLeft = clamp(Batol(parm->parms[0]), 0, 64);
    s_cmdBurstEvery = max<int32_t>(Batol(parm->parms[1]), 1);
    s_cmdBurstNextTic = s_cmdTotalTics;
    return OSDCMD_OK;
}

// dm_trials <player> <next|prev|alt|bN> <press tics> <ammo, 0 = full> <delays,...> <weapon slots,...>
// queues a weapon-change trial for each slot and delay (see DukeMatch_TrialTick).
static int osdcmd_dm_trials(osdcmdptr_t parm)
{
    if (parm->numparms != 6)
        return OSDCMD_SHOWHELP;

    char const *const press = parm->parms[1];
    int32_t const bits = !Bstrcasecmp(press, "prev") ? 11 : !Bstrcasecmp(press, "next") ? 12 : !Bstrcasecmp(press, "alt") ? 13
                       : (press[0] == 'b' ? Batol(press + 1) : 0);
    if (bits < 1 || bits > 15)
        return OSDCMD_SHOWHELP;

    if (s_trialNext >= s_trialCount)
        s_trialCount = s_trialNext = 0;
    s_trialPlayer = Batol(parm->parms[0]);

    for (char const *w = parm->parms[5]; *w;)
    {
        for (char const *d = parm->parms[4]; *d;)
        {
            if (s_trialCount < ARRAY_SSIZE(s_trial))
            {
                DukeMatchTrial_t &t = s_trial[s_trialCount++];
                t.weapon = Batol(w);
                t.delay = Batol(d);
                t.pressTics = clamp(Batol(parm->parms[2]), 1, 100);
                t.bits = bits;
                t.ammo = Batol(parm->parms[3]);
            }
            while (*d && *d != ',')
                ++d;
            if (*d == ',')
                ++d;
        }
        while (*w && *w != ',')
            ++w;
        if (*w == ',')
            ++w;
    }
    OSD_Printf("DM: %d trials queued\n", s_trialCount - s_trialNext);
    return OSDCMD_OK;
}

static int osdcmd_dm_view(osdcmdptr_t parm)
{
    s_cmdView = parm->numparms > 0 ? Batol(parm->parms[0]) : -1;
    if (s_cmdView < 0)
        screenpeek = myconnectindex;
    return OSDCMD_OK;
}

static int osdcmd_dm_endmatch(osdcmdptr_t UNUSED(parm))
{
    UNREFERENCED_CONST_PARAMETER(parm);
    if (g_redSplitDukeMatchMode)
        DukeMatch_EndMatch("console");
    return OSDCMD_OK;
}

void DukeMatch_RegisterOsdCommands(void)
{
    OSD_RegisterFunction("dm_status", "dm_status: prints the DukeMatch players, scores and bot states", osdcmd_dm_status);
    OSD_RegisterFunction("dm_start", "dm_start [humans] [bots] [level] [skill] [type] [limit]: starts a local DukeMatch", osdcmd_dm_start);
    OSD_RegisterFunction("dm_humans", "dm_humans <1-4>: joins or disconnects split-screen humans in the running match", osdcmd_dm_humans);
    OSD_RegisterFunction("dm_shrink", "dm_shrink <player> <shooter>: test aid, a shrinker hit on a player", osdcmd_dm_shrink);
    OSD_RegisterFunction("dm_ammo", "dm_ammo <player> <slot|all> <amount> [<slot> <amount>]...: test aid, sets a player's ammo", osdcmd_dm_ammo);
    OSD_RegisterFunction("dm_trials", "dm_trials <player> <next|prev|alt|bN> <press tics> <ammo> <delays,...> <slots,...>: test aid, weapon changes while firing", osdcmd_dm_trials);
    OSD_RegisterFunction("dm_inputs", "dm_inputs: test aid, prints the player inputs and the pads", osdcmd_dm_inputs);
    OSD_RegisterFunction("dm_setinput", "dm_setinput <slot 1-4> <none|kbm|pad1-pad5> [manual]: test aid, sets a player's saved input", osdcmd_dm_setinput);
    OSD_RegisterFunction("dm_pos", "dm_pos: test aid, prints the player positions", osdcmd_dm_pos);
    OSD_RegisterFunction("dm_shots", "dm_shots <count> <every tics>: test aid, a burst of screenshots starting now", osdcmd_dm_shots);
    OSD_RegisterFunction("dm_botskill", "dm_botskill mix | <player> <skill 0-3>: test aid, bots of different skills in one match", osdcmd_dm_botskill);
    OSD_RegisterFunction("dm_view", "dm_view [player]: watch another player in the full-screen view (no argument: back to yours)", osdcmd_dm_view);
    OSD_RegisterFunction("dm_endmatch", "dm_endmatch: ends the running DukeMatch now", osdcmd_dm_endmatch);
}
