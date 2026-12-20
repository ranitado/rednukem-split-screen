//-------------------------------------------------------------------------
/*
Copyright (C) 2016 EDuke32 developers and contributors

This file is part of EDuke32.

EDuke32 is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program; if not, write to the Free Software
Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.
*/
//-------------------------------------------------------------------------

#define game_c_

#include "duke3d.h"
#include "compat.h"
#include "renderlayer.h"
#include "osdfuncs.h"
#include "osdcmds.h"
#include "crc32.h"
#include "net.h"
#include "menus.h"
#include "savegame.h"
#include "anim.h"
#include "demo.h"
#include "grpscan.h"
#include "input.h"
#include "colmatch.h"
#include "cheats.h"
#include "sbar.h"
#include "screens.h"
#include "cmdline.h"
#include "palette.h"
#include "al_midi.h"
#include "playmve.h"
#include "n64/reality_render.h"
#include "n64/reality_sbar.h"
#include "devfeedback.h"

#ifdef __ANDROID__
#include "android.h"
#endif

// Uncomment to prevent anything except mirrors from drawing. It is sensible to
// also uncomment ENGINE_CLEAR_SCREEN in build/src/engine_priv.h.
//#define DEBUG_MIRRORS_ONLY

#if KRANDDEBUG
# define GAME_INLINE
# define GAME_STATIC
#else
# define GAME_INLINE inline
# define GAME_STATIC static
#endif

#ifdef _WIN32
# include <shellapi.h>
# define UPDATEINTERVAL 604800 // 1w
# include "winbits.h"
#else
# ifndef GEKKO
#  include <sys/ioctl.h>
# endif
#endif /* _WIN32 */

const char* AppProperName = APPNAME;
const char* AppTechnicalName = APPBASENAME;

int32_t g_quitDeadline = 0;

void M_RecordReplayCurrentLevelCompleted(void);

int32_t g_cameraDistance = 0, g_cameraClock = 0;
static int32_t g_quickExit;
static int32_t g_redSplitPlayerQuakeTime[MAXPLAYERS] = {};
static int32_t g_redSplitSpawnPlayerClipActive = 0;
static int32_t g_redSplitSpawnPlayerClipTimer = 0;

char boardfilename[BMAX_PATH] = {0}, currentboardfilename[BMAX_PATH] = {0};

int32_t voting = -1;
int32_t vote_map = -1, vote_episode = -1;

int32_t g_Debug = 0;

const char *defaultrtsfilename[GAMECOUNT] = { "DUKE.RTS", "REDNECK.RTS", "REDNECK.RTS", "NAM.RTS", "NAPALM.RTS", "WW2GI.RTS" };

int32_t g_Shareware = 0;

// This was 32 for a while, but I think lowering it to 24 will help things like the Dingoo.
// Ideally, we would look at our memory usage on our most cramped platform and figure out
// how much of that is needed for the underlying OS and things like SDL instead of guessing
#ifndef GEKKO
int32_t MAXCACHE1DSIZE = (96*1024*1024*2);
#else
int32_t MAXCACHE1DSIZE = (8*1024*1024);
#endif

int32_t tempwallptr;

static int32_t nonsharedtimer;

int32_t ticrandomseed;

GAME_STATIC GAME_INLINE int32_t G_MoveLoop(void);

int32_t hud_showmapname = 1;

int32_t g_levelTextTime = 0;

#if defined(RENDERTYPEWIN) && defined(USE_OPENGL)
extern char forcegl;
#endif

void M32RunScript(const char *s) { UNREFERENCED_PARAMETER(s); };  // needed for linking since it's referenced from build/src/osd.c

static void RedSplit_DelayGlobalAmbientSoundsAfterResume(void)
{
    for (int spriteNum = headspritestat[STAT_FX]; spriteNum >= 0; spriteNum = nextspritestat[spriteNum])
    {
        spritetype const *const pSprite = &sprite[spriteNum];
        int const soundNum = pSprite->lotag;

        if (pSprite->picnum != MUSICANDSFX || (unsigned)soundNum > (unsigned)g_highestSoundIdx)
            continue;

        if (g_sounds[soundNum].m & SF_GLOBAL)
            actor[spriteNum].t_data[4] = GAMETICSPERSEC * 8 + ((spriteNum * 37) % (GAMETICSPERSEC * 8));
    }
}

static bool RedSplit_HandleInactiveResumeAudio(void)
{
    static char wasActive = 1;
    static uint32_t lastTickMs = 0;

    uint32_t const nowMs = timerGetTicks();
    bool const longSleepGap = lastTickMs != 0 && (uint32_t)(nowMs - lastTickMs) > 2000;
    lastTickMs = nowMs;

    if (!appactive)
    {
        if (wasActive)
            S_PauseSounds(true);

        ototalclock = totalclock;
        lockclock = (int32_t)totalclock;
        wasActive = 0;
        return true;
    }

    if (!wasActive || longSleepGap)
    {
        S_PauseSounds(false);
        S_StopAllNonMusicSounds();
        RedSplit_DelayGlobalAmbientSoundsAfterResume();
        ototalclock = totalclock;
        lockclock = (int32_t)totalclock;
    }

    wasActive = 1;
    return false;
}

const char *G_DefaultRtsFile(void)
{
    if (DUKE)
        return defaultrtsfilename[GAME_DUKE];
    else if (NAPALM)
    {
        if (!testkopen(defaultrtsfilename[GAME_NAPALM],0) && testkopen(defaultrtsfilename[GAME_NAM],0))
            return defaultrtsfilename[GAME_NAM]; // NAM/NAPALM Sharing
        else
            return defaultrtsfilename[GAME_NAPALM];
    }
    else if (NAM)
    {
        if (!testkopen(defaultrtsfilename[GAME_NAM],0) && testkopen(defaultrtsfilename[GAME_NAPALM],0))
            return defaultrtsfilename[GAME_NAPALM]; // NAM/NAPALM Sharing
        else
            return defaultrtsfilename[GAME_NAM];
    }
    else if (RR)
        return defaultrtsfilename[GAME_RR];

    return defaultrtsfilename[0];
}

enum gametokens
{
    T_INCLUDE = 0,
    T_INTERFACE = 0,
    T_LOADGRP = 1,
    T_MODE = 1,
    T_CACHESIZE = 2,
    T_ALLOW = 2,
    T_NOAUTOLOAD,
    T_INCLUDEDEFAULT,
    T_MUSIC,
    T_SOUND,
    T_FILE,
    T_CUTSCENE,
    T_ANIMSOUNDS,
    T_NOFLOORPALRANGE,
    T_ID,
    T_MINPITCH,
    T_MAXPITCH,
    T_PRIORITY,
    T_TYPE,
    T_DISTANCE,
    T_VOLUME,
    T_DELAY,
    T_RENAMEFILE,
    T_GLOBALGAMEFLAGS,
    T_ASPECT,
    T_FORCEFILTER,
    T_FORCENOFILTER,
    T_TEXTUREFILTER,
};

static void gameTimerHandler(void)
{
    S_Cleanup();
    MUSIC_Update();

    G_HandleSpecialKeys();
}

void G_HandleSpecialKeys(void)
{
    // we need CONTROL_GetInput in order to pick up joystick button presses
    if (CONTROL_Started && !(g_player[myconnectindex].ps->gm & MODE_GAME))
    {
        ControlInfo noshareinfo;
        CONTROL_GetInput(&noshareinfo);
    }

//    CONTROL_ProcessBinds();

    if (/*g_networkMode != NET_DEDICATED_SERVER && */ALT_IS_PRESSED && KB_KeyPressed(sc_Enter))
    {
        if (videoSetGameMode(!ud.setup.fullscreen,ud.setup.xdim,ud.setup.ydim,ud.setup.bpp,ud.detail))
        {
            OSD_Printf(OSD_ERROR "Failed setting fullscreen video mode.\n");
            if (videoSetGameMode(ud.setup.fullscreen, ud.setup.xdim, ud.setup.ydim, ud.setup.bpp, ud.detail))
                G_GameExit("Failed to recover from failure to set fullscreen video mode.\n");
        }
        else ud.setup.fullscreen = !ud.setup.fullscreen;
        KB_ClearKeyDown(sc_Enter);
        g_restorePalette = 1;
        G_UpdateScreenArea();
    }

    if (KB_UnBoundKeyPressed(sc_F12))
    {
        KB_ClearKeyDown(sc_F12);
        videoCaptureScreen(
        "duke0000.tga"
        ,
        0);
        P_DoQuote(QUOTE_SCREEN_SAVED, g_player[myconnectindex].ps);
    }

    // only dispatch commands here when not in a game
    if (!(g_player[myconnectindex].ps->gm & MODE_GAME))
        OSD_DispatchQueued();

    if (g_quickExit == 0 && KB_KeyPressed(sc_LeftControl) && KB_KeyPressed(sc_LeftAlt) && (KB_KeyPressed(sc_Delete)||KB_KeyPressed(sc_End)))
    {
        g_quickExit = 1;
        G_GameExit("Quick Exit.");
    }
}

void G_GameQuit(void)
{
    G_GameExit("");
}


int32_t A_CheckInventorySprite(spritetype *s)
{
    switch (DYNAMICTILEMAP(s->picnum))
    {
    case FIRSTAID__STATIC:
    case STEROIDS__STATIC:
    case HEATSENSOR__STATIC:
    case BOOTS__STATIC:
    case JETPACK__STATIC:
    case HOLODUKE__STATIC:
    case AIRTANK__STATIC:
        return 1;
    default:
        return 0;
    }
}

void G_OnMotorcycle(DukePlayer_t *pPlayer, int spriteNum)
{
    if (!pPlayer->on_motorcycle && !(sector[pPlayer->cursectnum].lotag == 2))
    {
        if (spriteNum)
        {
            pPlayer->pos.x = sprite[spriteNum].x;
            pPlayer->pos.y = sprite[spriteNum].y;
            pPlayer->q16ang = F16(sprite[spriteNum].ang);
            pPlayer->ammo_amount[MOTORCYCLE_WEAPON] = sprite[spriteNum].owner;
            A_DeleteSprite(spriteNum);
        }
        pPlayer->over_shoulder_on = 0;
        pPlayer->on_motorcycle = 1;
        pPlayer->last_full_weapon = pPlayer->curr_weapon;
        pPlayer->curr_weapon = MOTORCYCLE_WEAPON;
        pPlayer->gotweapon |= (1 << MOTORCYCLE_WEAPON);
        pPlayer->vel.x = 0;
        pPlayer->vel.y = 0;
        pPlayer->q16horiz = F16(100);
    }
    if (!A_CheckSoundPlaying(pPlayer->i,186))
        A_PlaySound(186, pPlayer->i);
}

void G_OffMotorcycle(DukePlayer_t *pPlayer)
{
    int j;
    if (pPlayer->on_motorcycle)
    {
        if (A_CheckSoundPlaying(pPlayer->i,188))
            S_StopEnvSound(188,pPlayer->i);
        if (A_CheckSoundPlaying(pPlayer->i,187))
            S_StopEnvSound(187,pPlayer->i);
        if (A_CheckSoundPlaying(pPlayer->i,186))
            S_StopEnvSound(186,pPlayer->i);
        if (A_CheckSoundPlaying(pPlayer->i,214))
            S_StopEnvSound(214,pPlayer->i);
        if (!A_CheckSoundPlaying(pPlayer->i,42))
            A_PlaySound(42, pPlayer->i);
        pPlayer->on_motorcycle = 0;
        pPlayer->gotweapon &= ~(1<<MOTORCYCLE_WEAPON);
        pPlayer->curr_weapon = pPlayer->last_full_weapon;
        P_CheckWeapon(pPlayer);
        pPlayer->q16horiz = F16(100);
        pPlayer->moto_do_bump = 0;
        pPlayer->moto_speed = 0;
        pPlayer->tilt_status = 0;
        pPlayer->moto_drink = 0;
        pPlayer->moto_bump_target = 0;
        pPlayer->moto_bump = 0;
        pPlayer->moto_turb = 0;
        pPlayer->vel.x = 0;
        pPlayer->vel.y = 0;
        pPlayer->vel.x -= sintable[(fix16_to_int(pPlayer->q16ang)+512)&2047]<<7;
        pPlayer->vel.y -= sintable[fix16_to_int(pPlayer->q16ang)&2047]<<7;
        pPlayer->moto_underwater = 0;
        j = A_Spawn(pPlayer->i, EMPTYBIKE);
        sprite[j].ang = fix16_to_int(pPlayer->q16ang);
        sprite[j].xvel += sintable[(fix16_to_int(pPlayer->q16ang)+512)&2047]<<7;
        sprite[j].yvel += sintable[fix16_to_int(pPlayer->q16ang)&2047]<<7;
        sprite[j].owner = pPlayer->ammo_amount[MOTORCYCLE_WEAPON];
    }
}

void G_OnBoat(DukePlayer_t *pPlayer, int spriteNum)
{
    if (!pPlayer->on_boat)
    {
        if (spriteNum)
        {
            pPlayer->pos.x = sprite[spriteNum].x;
            pPlayer->pos.y = sprite[spriteNum].y;
            pPlayer->q16ang = F16(sprite[spriteNum].ang);
            pPlayer->ammo_amount[BOAT_WEAPON] = sprite[spriteNum].owner;
            deletesprite(spriteNum);
        }
        pPlayer->over_shoulder_on = 0;
        pPlayer->on_boat = 1;
        pPlayer->last_full_weapon = pPlayer->curr_weapon;
        pPlayer->curr_weapon = BOAT_WEAPON;
        pPlayer->gotweapon |= (1<<BOAT_WEAPON);
        pPlayer->vel.x = 0;
        pPlayer->vel.y = 0;
        pPlayer->q16horiz = F16(100);
    }
}

void G_OffBoat(DukePlayer_t *pPlayer)
{
    int j;
    if (pPlayer->on_boat)
    {
        pPlayer->on_boat = 0;
        pPlayer->gotweapon &= ~(1<<BOAT_WEAPON);
        pPlayer->curr_weapon = pPlayer->last_full_weapon;
        P_CheckWeapon(pPlayer);
        pPlayer->q16horiz = F16(100);
        pPlayer->moto_do_bump = 0;
        pPlayer->moto_speed = 0;
        pPlayer->tilt_status = 0;
        pPlayer->moto_drink = 0;
        pPlayer->moto_bump_target = 0;
        pPlayer->moto_bump = 0;
        pPlayer->moto_turb = 0;
        pPlayer->vel.x = 0;
        pPlayer->vel.y = 0;
        pPlayer->vel.x -= sintable[(fix16_to_int(pPlayer->q16ang)+512)&2047]<<7;
        pPlayer->vel.y -= sintable[fix16_to_int(pPlayer->q16ang)&2047]<<7;
        j = A_Spawn(pPlayer->i, EMPTYBOAT);
        sprite[j].ang = fix16_to_int(pPlayer->q16ang);
        sprite[j].xvel += sintable[(fix16_to_int(pPlayer->q16ang)+512)&2047]<<7;
        sprite[j].yvel += sintable[fix16_to_int(pPlayer->q16ang)&2047]<<7;
        sprite[j].owner = pPlayer->ammo_amount[BOAT_WEAPON];
    }
}

void app_exit(int returnCode)
{
#ifndef NETCODE_DISABLE
    enet_deinitialize();
#endif
    if (returnCode == EXIT_SUCCESS)
    {
        exit(EXIT_SUCCESS);
    }
    else
    {
        Bexit(returnCode);
    }
}

void G_GameExit(const char *msg)
{
    if (*msg != 0) g_player[myconnectindex].ps->palette = BASEPAL;

    if (ud.recstat == 1)
        G_CloseDemoWrite();
    else if (ud.recstat == 2)
        MAYBE_FCLOSE_AND_NULL(g_demo_filePtr);
    // JBF: fixes crash on demo playback
    // PK: modified from original

    if (!g_quickExit)
    {
        if (g_mostConcurrentPlayers > 1 && g_player[myconnectindex].ps->gm&MODE_GAME && GTFLAGS(GAMETYPE_SCORESHEET) && *msg == ' ')
        {
            G_BonusScreen(1);
            videoSetGameMode(ud.setup.fullscreen,ud.setup.xdim,ud.setup.ydim,ud.setup.bpp,ud.detail);
        }

        // shareware and TEN screens
        if (*msg != 0 && *(msg+1) != 'V' && *(msg+1) != 'Y')
            G_DisplayExtraScreens();
    }

    if (*msg != 0) initprintf("%s\n",msg);

    if (in3dmode())
        G_Shutdown();

    if (*msg != 0)
    {
        if (!(msg[0] == ' ' && msg[1] == 0))
        {
            char titlebuf[256];
            Bsprintf(titlebuf,HEAD2 " %s",s_buildRev);
            wm_msgbox(titlebuf, "%s", msg);
        }
    }

    Bfflush(NULL);

    app_exit(EXIT_SUCCESS);
}


#ifdef YAX_DEBUG
// ugh...
char m32_debugstr[64][128];
int32_t m32_numdebuglines=0;

static void M32_drawdebug(void)
{
    int i, col=paletteGetClosestColor(255,255,255);
    int x=4, y=8;

    if (m32_numdebuglines>0)
    {
        videoBeginDrawing();
        for (i=0; i<m32_numdebuglines && y<ydim-8; i++, y+=8)
            printext256(x,y,col,0,m32_debugstr[i],xdim>640?0:1);
        videoEndDrawing();
    }
    m32_numdebuglines=0;
}
#endif


// (reach: how far back the camera goes, 1024 for F7; clipMask: what stops it, walls and sprites for F7.)
static int32_t G_DoThirdPerson(const DukePlayer_t *pp, vec3_t *vect, int16_t *vsectnum, int16_t ang, int16_t horiz, int32_t const reach = 1024,
                               int32_t const clipMask = CLIPMASK1)
{
    spritetype *sp = &sprite[pp->i];
    int32_t i, hx, hy;
    int32_t bakcstat = sp->cstat;
    hitdata_t hit;

    vec3_t n = {
        mulscale14(sintable[(ang+1536)&2047], reach),
        mulscale14(sintable[(ang+1024)&2047], reach),
        scale(horiz-100, 128 * reach, 1024)
    };

    updatesectorz(vect->x,vect->y,vect->z,vsectnum);

    sp->cstat &= ~0x101;
    hitscan(vect, *vsectnum, n.x,n.y,n.z, &hit, clipMask);
    sp->cstat = bakcstat;

    if (*vsectnum < 0)
        return -1;

    hx = hit.x-(vect->x);
    hy = hit.y-(vect->y);

    if (klabs(n.x)+klabs(n.y) > klabs(hx)+klabs(hy))
    {
        *vsectnum = hit.sect;

        if (hit.wall >= 0)
        {
            int32_t daang = getangle(wall[wall[hit.wall].point2].x-wall[hit.wall].x,
                             wall[wall[hit.wall].point2].y-wall[hit.wall].y);

            i = n.x*sintable[daang] + n.y*sintable[(daang+1536)&2047];

            if (klabs(n.x) > klabs(n.y))
                hx -= mulscale28(n.x,i);
            else hy -= mulscale28(n.y,i);
        }
        else if (hit.sprite < 0)
        {
            if (klabs(n.x) > klabs(n.y))
                hx -= (n.x>>5);
            else hy -= (n.y>>5);
        }

        if (klabs(n.x) > klabs(n.y))
            i = divscale16(hx,n.x);
        else i = divscale16(hy,n.y);

        if (i < CAMERADIST)
            CAMERADIST = i;
    }

    vect->x += mulscale16(n.x,CAMERADIST);
    vect->y += mulscale16(n.y,CAMERADIST);
    vect->z += mulscale16(n.z,CAMERADIST);

    CAMERADIST = min(CAMERADIST+(((int32_t) totalclock-CAMERACLOCK)<<10),65536);
    CAMERACLOCK = (int32_t) totalclock;

    updatesectorz(vect->x,vect->y,vect->z,vsectnum);

    return 0;
}

// Survival: a down player's camera (Survival_DownCamera). 1, behind: the view above, farther back
// and higher than F7's (Duke whole at the bottom, under the prompt in the middle), turned round him
// and up or down with the player's right stick (Survival_DownCameraTurn), with each split view's own
// pull-back (CAMERADIST is F7's, one for the game): from the Duke's eyes again for a new Duke to
// watch. It goes along one line from his eyes, so that where a wall or a ceiling is in the way it is
// only nearer, Duke where he was on the screen. Sprites do not stop it: enemies round the body filled
// the view, and a decoration on a wall (a vine) left it black. 2, cinematic (G_DownCinematic).
#define SV_DOWNCAM_DISTANCE     1662   // from his eyes along the line (22.5 degrees up: 1536 back; F7: 1024 back)
#define SV_DOWNCAM_LOOKOVER     0.327f // the view looks over his eyes by this (the tangent of 18 degrees): him at the bottom
#define SV_DOWNCAM_FADE         19     // on their own body, the death fade (64: black) at most this (cinematic: none)
#define SV_DOWNCAM_DIM          30     // on a team mate, the dimming (first person: 55; cinematic: none)
#define SV_DOWNCAM_BAR          10     // the cinematic camera's black bars at the top and the bottom (% of the view)

// The cinematic camera: shots of a few seconds from places round the Duke, cut from one to the next
// in a shuffled order, never the same kind twice in a row, and never from behind and above him (the
// camera behind's place): low on the floor past an enemy near him, low on the floor behind him or in
// front of him (both following him), high above him (going slowly round), or still, a few metres off
// and up, turning after him like a security camera. Every place sees him, with open space between: a
// wall, a floor or a ceiling stops it short (G_DownCamReach), and no enemy stands across the line. A
// still shot that loses him for a moment, or that he leaves far behind, cuts to the next, so does any
// shot once an enemy (or one dying, or a body) has hidden him for as long, and one with an enemy, a
// fire or anything else as tall right at the lens (a blur filling the view) once it has been on for a
// second.
#define SV_DOWNCAM_METRE        358              // (build units; z: 16 times more)
#define SV_DOWNCAM_ZMETRE       (SV_DOWNCAM_METRE << 4)
#define SV_DOWNCAM_MARGIN       100              // short of a wall, floor or ceiling in the way
#define SV_DOWNCAM_CLEAR        1024             // under a ceiling, over a floor
#define SV_DOWNCAM_LOW          (SV_DOWNCAM_ZMETRE / 2)  // a low shot over the floor (over most bodies lying there)
#define SV_DOWNCAM_CHEST        2048             // where it looks: this far under his eyes
#define SV_DOWNCAM_LIFT         26               // split views: looking this much under him (horiz), him above the prompt
#define SV_DOWNCAM_NEAR         (SV_DOWNCAM_METRE * 11 / 10)  // a sprite this near the lens...
#define SV_DOWNCAM_TALL         (SV_DOWNCAM_ZMETRE * 2 / 5)   // ...and this tall is in the way
#define SV_DOWNCAM_BODY         (SV_DOWNCAM_METRE / 4)  // the Duke's half width (G_DownCamHidden)
#define SV_DOWNCAM_FAR          (20 * SV_DOWNCAM_METRE)  // a still shot ends when he is farther
enum { SV_SHOT_ENEMY = 1, SV_SHOT_BEHIND, SV_SHOT_FRONT, SV_SHOT_HIGH, SV_SHOT_STILL, SV_SHOTS };
static struct
{
    int32_t target, mode, dist, clock;              // the Duke watched, the camera, the camera behind's pull-back
    int32_t shot, last, bag, begin, end, lastClock, lost;  // the shot (from begin until end), the one before, the kinds left this round
    int32_t hidden;                                 // since when an enemy hides him (G_DownCamHidden)
    int32_t straight;                               // the camera behind turned, drawn from straight behind (its line short)
    vec3_t pos;                                     // a still shot's place (one that follows him: the last it had)
    int16_t sect, enemy, enemyPic;                  // (enemy: the sprite a shot by an enemy is by, and its tile then)
    float side, follow, ang, horiz;                 // which side of him, his angle followed slowly, where it looks
} s_downCamView[MAXPLAYERS];
static uint32_t s_downCamRandom = 0x2545F491;      // (its own numbers: the game's stay as they are)

static int32_t G_DownCamRandom(int32_t const n)
{
    s_downCamRandom = s_downCamRandom * 1664525u + 1013904223u;
    return n > 0 ? (int32_t)((s_downCamRandom >> 8) % (uint32_t)n) : 0;
}

static float G_DownCamAngleTo(float const from, float const to)  // (-1024 to 1024)
{
    float d = fmodf(to - from, 2048.f);
    return d >= 1024.f ? d - 2048.f : d < -1024.f ? d + 2048.f : d;
}

// From 'from' (in 'sect') toward 'to': the farthest place on the way short of the walls, floors and
// ceilings in it (sprites do not count), inside a sector and clear of its floor and ceiling. 0: none.
static int32_t G_DownCamReach(vec3_t const &from, int16_t const sect, vec3_t const &to, vec3_t *const out, int16_t *const outSect)
{
    vec3_t const d = { to.x - from.x, to.y - from.y, to.z - from.z };
    float const len = sqrtf((float)d.x * d.x + (float)d.y * d.y + (d.z / 16.f) * (d.z / 16.f));
    if (len < 16.f)
        return 0;
    hitdata_t hit;
    hitscan(&from, sect, d.x, d.y, d.z, &hit, CLIPMASK1 & 0xffff);
    float space = len;
    if (hit.sect >= 0)
    {
        float const hx = (float)(hit.x - from.x), hy = (float)(hit.y - from.y), hz = (hit.z - from.z) / 16.f;
        space = sqrtf(hx * hx + hy * hy + hz * hz) - SV_DOWNCAM_MARGIN;
    }
    for (float f = min(1.f, space / len); f > 0.1f; f *= 0.7f)
    {
        vec3_t p = { from.x + (int32_t)(d.x * f), from.y + (int32_t)(d.y * f), from.z + (int32_t)(d.z * f) };
        int16_t s = sect;
        updatesectorz(p.x, p.y, p.z, &s);
        if (s < 0)
            continue;
        int32_t cz, fz;
        getzsofslope(s, p.x, p.y, &cz, &fz);
        if (fz - cz < 3 * SV_DOWNCAM_CLEAR)
            continue;
        p.z = clamp(p.z, cz + SV_DOWNCAM_CLEAR, fz - SV_DOWNCAM_CLEAR);
        *out = p, *outSect = s;
        return 1;
    }
    return 0;
}

static int32_t G_DownCamSees(vec3_t const &cam, int16_t const camSect, vec3_t const &aim, int16_t const aimSect)
{
    return cansee(cam.x, cam.y, cam.z, camSect, aim.x, aim.y, aim.z, aimSect);
}

// A low shot: on the floor there (a little higher when he can't be seen from the floor).
static int32_t G_DownCamLow(vec3_t *const cam, int16_t const camSect, vec3_t const &aim, int16_t const aimSect)
{
    int32_t cz, fz;
    getzsofslope(camSect, cam->x, cam->y, &cz, &fz);
    for (int32_t const h : { SV_DOWNCAM_LOW, SV_DOWNCAM_LOW * 7 / 4, SV_DOWNCAM_LOW * 5 / 2 })
    {
        cam->z = max(fz - h, cz + SV_DOWNCAM_CLEAR);
        if (G_DownCamSees(*cam, camSect, aim, aimSect))
            return 1;
    }
    return 0;
}

// (In a split view he is a little above the middle, clear of the prompt under it.)
static void G_DownCamLook(vec3_t const &cam, vec3_t const &aim, float *const ang, float *const horiz)
{
    float const dx = (float)(aim.x - cam.x), dy = (float)(aim.y - cam.y);
    *ang = atan2f(dy, dx) * (1024.f / fPI);
    if (*ang < 0.f)
        *ang += 2048.f;
    float const d = max(sqrtf(dx * dx + dy * dy), 32.f);
    float const lift = g_redSplitDrawingView >= 0 ? SV_DOWNCAM_LIFT : 0.f;
    *horiz = clamp(100.f + 128.f * ((cam.z - aim.z) / 16.f) / d - lift, REALITY_HORIZ_MIN + 8.f, REALITY_HORIZ_MAX - 8.f);
}

// An enemy, a fire or anything else as tall at the lens (not a player: the Duke it is on; not a
// sprite flat on a floor; not one facing the lens from behind it, out of the view). The enemy a
// shot is by ('framed') only right at the lens: its own size left out, as it is meant to be near.
static int32_t G_DownCamCrowded(vec3_t const &cam, vec3_t const &aim, int32_t const framed)
{
    for (int32_t stat = 0; stat < MAXSTATUS; ++stat)
        for (int32_t i = headspritestat[stat]; i >= 0; i = nextspritestat[i])
        {
            spritetype const &s = sprite[i];
            int32_t const dx = s.x - cam.x, dy = s.y - cam.y;
            if ((s.cstat & 32768) || (s.cstat & 48) == 32 || s.picnum == APLAYER
                || FindDistance2D(dx, dy) >= SV_DOWNCAM_NEAR + (i == framed ? 0 : tilesiz[s.picnum].x * s.xrepeat >> 3)
                || ((s.cstat & 48) == 0 && (int64_t)dx * (aim.x - cam.x) + (int64_t)dy * (aim.y - cam.y) <= 0))
                continue;
            int32_t const height = tilesiz[s.picnum].y * s.yrepeat << 2;
            if (height >= SV_DOWNCAM_TALL && cam.z > s.z - height - SV_DOWNCAM_ZMETRE / 2 && cam.z < s.z + SV_DOWNCAM_ZMETRE / 2)
                return 1;
        }
    return 0;
}

// An enemy between the lens and his chest, standing across the line (cansee does not see sprites),
// wide enough there to hide all of him: him hidden behind it. So does one dying (still standing) and
// a body (an actor too: a low shot's lens is right over the ones on the floor), never a player.
static int32_t G_DownCamHidden(vec3_t const &cam, vec3_t const &aim)
{
    float const lx = (float)(aim.x - cam.x), ly = (float)(aim.y - cam.y), lz = (float)(aim.z - cam.z);
    float const len2 = lx * lx + ly * ly;
    if (len2 < 1.f)
        return 0;
    for (int32_t i = headspritestat[STAT_ACTOR]; i >= 0; i = nextspritestat[i])
    {
        spritetype const &s = sprite[i];
        if ((s.cstat & (32768 | 48)) || s.picnum == APLAYER)  // (not one flat on a floor or a wall)
            continue;
        float const t = ((float)(s.x - cam.x) * lx + (float)(s.y - cam.y) * ly) / len2;  // (0 at the lens, 1 at him)
        if (t <= 0.f || t >= 1.f)
            continue;
        float const ox = cam.x + lx * t - s.x, oy = cam.y + ly * t - s.y, z = cam.z + lz * t;
        float const wide = (float)(tilesiz[s.picnum].x * s.xrepeat) / 8.f - SV_DOWNCAM_BODY * t;  // (its half width, less his there)
        if (wide > 0.f && ox * ox + oy * oy < wide * wide && z < s.z && z > s.z - (tilesiz[s.picnum].y * s.yrepeat << 2))
            return 1;
    }
    return 0;
}

// This frame's place for the shot, round his chest at 'aim': 0 when it has none (a cut to the next).
static int32_t G_DownCamPlace(int32_t const viewer, vec3_t const &aim, int16_t const aimSect, int32_t const starting,
                              vec3_t *const cam, int16_t *const camSect)
{
    auto &v = s_downCamView[viewer];
    int32_t const clock = (int32_t)totalclock;
    int32_t placed = 0;
    switch (v.shot)
    {
    case SV_SHOT_ENEMY:
    case SV_SHOT_STILL:
        *cam = v.pos, *camSect = v.sect;
        updatesectorz(cam->x, cam->y, cam->z, camSect);  // (a door that shuts on it, a sector that moves)
        if (*camSect < 0 || FindDistance2D(cam->x - aim.x, cam->y - aim.y) > SV_DOWNCAM_FAR)
            return 0;
        if (G_DownCamSees(*cam, *camSect, aim, aimSect))
            v.lost = 0;
        else if (!v.lost)
            v.lost = clock;
        else if (clock - v.lost > TICRATE * 6 / 10)
            return 0;
        placed = 1;
        break;
    case SV_SHOT_BEHIND:
    case SV_SHOT_FRONT:
    {
        float const a = (v.follow + (v.shot == SV_SHOT_BEHIND ? 1024.f : 0.f) + v.side) * (fPI / 1024.f);
        float const reach = (v.shot == SV_SHOT_BEHIND ? 2.2f : 2.6f) * SV_DOWNCAM_METRE;
        vec3_t const to = { aim.x + (int32_t)(cosf(a) * reach), aim.y + (int32_t)(sinf(a) * reach), aim.z };
        placed = G_DownCamReach(aim, aimSect, to, cam, camSect) && FindDistance2D(cam->x - aim.x, cam->y - aim.y) >= SV_DOWNCAM_METRE
                 && G_DownCamLow(cam, *camSect, aim, aimSect);
        break;
    }
    case SV_SHOT_HIGH:
    {
        float const a = v.side * (fPI / 1024.f);
        vec3_t const to = { aim.x + (int32_t)(cosf(a) * 2.5f * SV_DOWNCAM_METRE), aim.y + (int32_t)(sinf(a) * 2.5f * SV_DOWNCAM_METRE),
                            aim.z - 6 * SV_DOWNCAM_ZMETRE };
        placed = G_DownCamReach(aim, aimSect, to, cam, camSect) && aim.z - cam->z >= (starting ? 2 : 1) * SV_DOWNCAM_ZMETRE
                 && G_DownCamSees(*cam, *camSect, aim, aimSect);
        break;
    }
    }
    if (v.shot != SV_SHOT_ENEMY && v.shot != SV_SHOT_STILL && !starting)
    {
        // One that follows him and loses its place for a moment (a corner, a doorway) stays where it was.
        if (placed)
            v.lost = 0, v.pos = *cam, v.sect = *camSect;
        else
        {
            if (!v.lost)
                v.lost = clock;
            *cam = v.pos, *camSect = v.sect;
            updatesectorz(cam->x, cam->y, cam->z, camSect);  // (a sector that moves: not left outside it)
            placed = *camSect >= 0 && clock - v.lost <= TICRATE / 2 && G_DownCamSees(*cam, *camSect, aim, aimSect);
        }
    }
    // An enemy in front of him: no start there, and a cut once it has hidden him as long as a wall may.
    if (placed && G_DownCamHidden(*cam, aim))
    {
        if (!v.hidden)
            v.hidden = clock;
        placed = !starting && clock - v.hidden <= TICRATE * 6 / 10;
    }
    else
        v.hidden = 0;
    // (The enemy the shot is by while it is still that one, alive: its sprite may be another's by now.)
    spritetype const *const framed = v.shot == SV_SHOT_ENEMY && v.enemy >= 0 ? &sprite[v.enemy] : nullptr;
    int32_t const framedLive = framed && framed->statnum == STAT_ACTOR && framed->extra > 0 && framed->picnum == v.enemyPic;
    return placed && !((starting || clock - v.begin >= TICRATE) && G_DownCamCrowded(*cam, aim, framedLive ? v.enemy : -1));
}

// A new shot of this kind, if it finds a place (in *cam).
static int32_t G_DownCamStart(int32_t const viewer, int32_t const shot, vec3_t const &aim, int16_t const aimSect, float const dukeAng,
                              vec3_t *const cam, int16_t *const camSect)
{
    auto &v = s_downCamView[viewer];
    static int32_t const seconds[SV_SHOTS][2] = { { 0, 0 }, { 4, 6 }, { 4, 6 }, { 3, 5 }, { 4, 6 }, { 5, 8 } };
    v.shot = shot, v.lost = v.hidden = 0, v.enemy = -1, v.follow = dukeAng, v.begin = (int32_t)totalclock;
    v.end = v.begin + seconds[shot][0] * TICRATE + G_DownCamRandom((seconds[shot][1] - seconds[shot][0]) * TICRATE + 1);
    v.side = shot == SV_SHOT_HIGH ? (float)G_DownCamRandom(2048) : (float)(G_DownCamRandom(321) - 160);  // (low: up to 28 degrees off his line)
    int32_t found = 0;
    if (shot == SV_SHOT_ENEMY)
    {
        // 1.5 m past one of the 4 nearest enemies 1.5 to 6 m from him (him not tiny, in the reach of a
        // still shot), to its side (him clear of it), where nothing stops it before it is past the
        // enemy (it in the view).
        int32_t nearest[4], nearDist[4], count = 0;
        for (int32_t i = headspritestat[STAT_ACTOR]; i >= 0; i = nextspritestat[i])
        {
            spritetype const &s = sprite[i];
            if (s.extra <= 0 || !A_CheckEnemySprite(&s))
                continue;
            int32_t const dist = FindDistance2D(s.x - aim.x, s.y - aim.y);
            if (dist < SV_DOWNCAM_METRE * 3 / 2 || dist > SV_DOWNCAM_METRE * 6 || (count == 4 && dist >= nearDist[3]))
                continue;
            int32_t k = count < 4 ? count++ : 3;
            for (; k > 0 && nearDist[k - 1] > dist; --k)
                nearest[k] = nearest[k - 1], nearDist[k] = nearDist[k - 1];
            nearest[k] = i, nearDist[k] = dist;
        }
        int32_t const first = G_DownCamRandom(count);
        for (int32_t k = 0; k < count && !found; ++k)
        {
            int32_t const n = (first + k) % count;
            spritetype const &s = sprite[nearest[n]];
            float const dx = (s.x - aim.x) / (float)nearDist[n], dy = (s.y - aim.y) / (float)nearDist[n];
            float const across = (G_DownCamRandom(2) ? 1.2f : -1.2f) * SV_DOWNCAM_METRE;
            float const past = 1.5f * SV_DOWNCAM_METRE;
            vec3_t const to = { s.x + (int32_t)(dx * past - dy * across), s.y + (int32_t)(dy * past + dx * across), aim.z };
            v.enemy = nearest[n], v.enemyPic = s.picnum;
            found = G_DownCamReach(aim, aimSect, to, cam, camSect) && FindDistance2D(cam->x - aim.x, cam->y - aim.y) >= nearDist[n] + SV_DOWNCAM_METRE
                    && G_DownCamLow(cam, *camSect, aim, aimSect) && !G_DownCamHidden(*cam, aim) && !G_DownCamCrowded(*cam, aim, v.enemy);
        }
    }
    else if (shot == SV_SHOT_STILL)
    {
        // 3.5 to 7 m off in any direction, 2.5 m up on the way, no nearer than 2.5 m.
        for (int32_t tries = 0; tries < 12 && !found; ++tries)
        {
            float const a = G_DownCamRandom(2048) * (fPI / 1024.f), reach = (float)((7 + G_DownCamRandom(8)) * SV_DOWNCAM_METRE / 2);
            vec3_t const to = { aim.x + (int32_t)(cosf(a) * reach), aim.y + (int32_t)(sinf(a) * reach), aim.z - SV_DOWNCAM_ZMETRE * 5 / 2 };
            found = G_DownCamReach(aim, aimSect, to, cam, camSect) && FindDistance2D(cam->x - aim.x, cam->y - aim.y) >= SV_DOWNCAM_METRE * 5 / 2
                    && G_DownCamSees(*cam, *camSect, aim, aimSect) && !G_DownCamHidden(*cam, aim) && !G_DownCamCrowded(*cam, aim, -1);
        }
    }
    else
        found = G_DownCamPlace(viewer, aim, aimSect, 1, cam, camSect);
    if (!found)
    {
        v.shot = 0;
        return 0;
    }
    v.pos = *cam, v.sect = *camSect;
    G_DownCamLook(*cam, aim, &v.ang, &v.horiz);  // (a cut: straight at him)
    return 1;
}

// The next shot: a kind not shown yet this round (all of them once each), never the one just shown.
static int32_t G_DownCamNext(int32_t const viewer, vec3_t const &aim, int16_t const aimSect, float const dukeAng, vec3_t *const cam,
                             int16_t *const camSect)
{
    auto &v = s_downCamView[viewer];
    int32_t const only = Survival_DownCameraTestShot(viewer);
    if (only > 0 && only < SV_SHOTS)
        return G_DownCamStart(viewer, only, aim, aimSect, dukeAng, cam, camSect);
    for (int32_t round = 0; round < 2; ++round)
    {
        if (round)
            v.bag = ((1 << SV_SHOTS) - 1) & ~1;
        for (int32_t kinds; (kinds = v.bag & ~(1 << v.last)) != 0;)
        {
            int32_t list[SV_SHOTS], n = 0;
            for (int32_t k = 1; k < SV_SHOTS; ++k)
                if (kinds & (1 << k))
                    list[n++] = k;
            int32_t const shot = list[G_DownCamRandom(n)];
            v.bag &= ~(1 << shot);
            if (G_DownCamStart(viewer, shot, aim, aimSect, dukeAng, cam, camSect))
            {
                v.last = shot;
                return 1;
            }
        }
    }
    return v.last && G_DownCamStart(viewer, v.last, aim, aimSect, dukeAng, cam, camSect);
}

// The cinematic camera on the Duke whose eyes are at *pos (in *sect, facing *ang): where it is and
// where it looks, in their place. 0 when no shot finds a place (the camera behind instead).
static int32_t G_DownCinematic(int32_t const viewer, vec3_t *const pos, int16_t *const sect, fix16_t *const ang, fix16_t *const horiz)
{
    auto &v = s_downCamView[viewer];
    int32_t const clock = (int32_t)totalclock;
    float const dt = (float)clamp(clock - v.lastClock, 0, TICRATE) / TICRATE;  // (seconds)
    v.lastClock = clock;

    // Where it looks: his chest (a body on the floor: just over it).
    vec3_t aim = *pos;
    int16_t aimSect = *sect;
    updatesector(aim.x, aim.y, &aimSect);  // (his eyes can be under the floor: shrunk)
    if (aimSect < 0)
        return 0;
    int32_t cz, fz;
    getzsofslope(aimSect, aim.x, aim.y, &cz, &fz);
    aim.z = max(min(aim.z + SV_DOWNCAM_CHEST, fz - SV_DOWNCAM_CLEAR), cz + SV_DOWNCAM_CLEAR);
    float const dukeAng = fix16_to_float(*ang & 0x7FFFFFF);
    v.follow += G_DownCamAngleTo(v.follow, dukeAng) * min(1.f, dt * 1.5f);
    if (v.shot == SV_SHOT_HIGH)
        v.side += dt * (2048.f / 40.f);  // (once round him in 40 seconds)

    vec3_t cam;
    int16_t camSect;
    if (v.shot && clock < v.end && G_DownCamPlace(viewer, aim, aimSect, 0, &cam, &camSect))
    {
        // A still camera turns after him, the others look straight at him.
        float lookAng, lookHoriz;
        G_DownCamLook(cam, aim, &lookAng, &lookHoriz);
        float const ease = v.shot == SV_SHOT_ENEMY || v.shot == SV_SHOT_STILL ? min(1.f, dt * 3.f) : 1.f;
        v.ang = fmodf(v.ang + G_DownCamAngleTo(v.ang, lookAng) * ease + 2048.f, 2048.f);
        v.horiz += (lookHoriz - v.horiz) * ease;
    }
    else if (!v.shot && clock < v.end)
        return 0;  // (none had a place a moment ago: the camera behind for now)
    else
    {
        int32_t const found = G_DownCamNext(viewer, aim, aimSect, dukeAng, &cam, &camSect);
        if (g_survivalLog >= 1)
        {
            static char const *const names[SV_SHOTS] = { "none (the camera behind)", "by an enemy", "low behind", "low in front", "high", "still" };
            OSD_Printf("SV: player %d cinematic shot: %s\n", viewer + 1, names[found ? v.shot : 0]);
        }
        if (!found)
        {
            v.shot = 0, v.end = clock + TICRATE / 2;
            return 0;
        }
    }
    *pos = cam, *sect = camSect;
    *ang = fix16_from_float(v.ang), *horiz = fix16_from_float(v.horiz);
    return 1;
}

// The camera behind, turned by yaw and tilt (Survival_DownCameraTurn): where it looks (from his angle
// in *ang) and its line from his eyes for G_DoThirdPerson.
static void G_DownCamBehind(int32_t const yaw, int32_t const tilt, fix16_t *const ang, fix16_t *const horiz, int32_t *const line,
                            int32_t *const reach)
{
    float const up = tilt / (128.f * 65536.f);  // (the tangent of its height over his eyes)
    *ang = (*ang + yaw) & 0x7FFFFFF;
    *horiz = fix16_from_float(100.f - 128.f * (up - SV_DOWNCAM_LOOKOVER) / (1.f + up * SV_DOWNCAM_LOOKOVER));
    *line = 100 - Blrintf(up * 128.f);
    *reach = Blrintf(SV_DOWNCAM_DISTANCE / sqrtf(1.f + up * up));
}

static int32_t s_downCamDrawing;  // G_DrawRooms is drawing a down player's camera (the Duke it is on solid; -1: half see-through, it is near)

int32_t SE150_TempSectorZ[MAXSECTORS];
int32_t SE150_TempSectorPicnum[MAXSECTORS];

static void G_SE150_Draw(int32_t spnum, int32_t x, int32_t y, int32_t z, int32_t a, int32_t h, int32_t smoothratio)
{
    int32_t i = 13, j, k = 0;
    int32_t floor1 = spnum, floor2 = 0, ok = 0, fofmode;
    int32_t offx, offy;

    if (sprite[spnum].ang != 512) return;

    tilesiz[13].x = 0;
    tilesiz[13].y = 0;
    tileDelete(13);
    if (!(gotpic[i >> 3] & (1 << (i & 7)))) return;
    gotpic[i >> 3] &= ~(1 << (i & 7));

    floor1 = spnum;

    if (sprite[spnum].lotag == 152) fofmode = 150;
    if (sprite[spnum].lotag == 153) fofmode = 151;
    if (sprite[spnum].lotag == 154) fofmode = 150;
    if (sprite[spnum].lotag == 155) fofmode = 151;

    // fofmode=sprite[spnum].lotag-2;

    // sectnum=sprite[j].sectnum;
    // sectnum=cursectnum;
    ok++;

    /*  recursive?
     for(j=0;j<MAXSPRITES;j++)
     {
      if(
         sprite[j].sectnum==sectnum &&
         sprite[j].picnum==1 &&
         sprite[j].lotag==110
        ) { DrawFloorOverFloor(j); break;}
     }
    */

    // if(ok==0) { Message("no fof",RED); return; }

    for (j = 0; j < MAXSPRITES; j++)
    {
        if (
            sprite[j].picnum == 1 &&
            sprite[j].lotag == fofmode &&
            sprite[j].hitag == sprite[floor1].hitag
            ) {
            floor1 = j; fofmode = sprite[j].lotag; ok++; break;
        }
    }
    // if(ok==1) { Message("no floor1",RED); return; }

    if (fofmode == 150) k = 151; else k = 150;

    for (j = 0; j < MAXSPRITES; j++)
    {
        if (
            sprite[j].picnum == 1 &&
            sprite[j].lotag == k &&
            sprite[j].hitag == sprite[floor1].hitag
            ) {
            floor2 = j; ok++; break;
        }
    }

    // if(ok==2) { Message("no floor2",RED); return; }

    for (j = 0; j < MAXSPRITES; j++)  // raise ceiling or floor
    {
        if (sprite[j].picnum == 1 &&
            sprite[j].lotag == k + 2 &&
            sprite[j].hitag == sprite[floor1].hitag
            )
        {
            if (k == 150)
            {
                SE150_TempSectorZ[sprite[j].sectnum] = sector[sprite[j].sectnum].floorz;
                sector[sprite[j].sectnum].floorz += (((z - sector[sprite[j].sectnum].floorz) / 32768) + 1) * 32768;
                SE150_TempSectorPicnum[sprite[j].sectnum] = sector[sprite[j].sectnum].floorpicnum;
                sector[sprite[j].sectnum].floorpicnum = 13;
            }
            else if (k == 151)
            {
                SE150_TempSectorZ[sprite[j].sectnum] = sector[sprite[j].sectnum].ceilingz;
                sector[sprite[j].sectnum].ceilingz += (((z - sector[sprite[j].sectnum].ceilingz) / 32768) - 1) * 32768;
                SE150_TempSectorPicnum[sprite[j].sectnum] = sector[sprite[j].sectnum].ceilingpicnum;
                sector[sprite[j].sectnum].ceilingpicnum = 13;
            }
        }
    }

    i = floor1;
    offx = x - sprite[i].x;
    offy = y - sprite[i].y;
    i = floor2;
#ifdef POLYMER
    if (videoGetRenderMode() == REND_POLYMER)
        polymer_setanimatesprites(G_DoSpriteAnimations, offx + sprite[i].x, offy + sprite[i].y, z, fix16_to_int(a), smoothratio);
#endif

    renderDrawRoomsQ16(offx + sprite[i].x, offy + sprite[i].y, z, a, h, sprite[i].sectnum);
    G_DoSpriteAnimations(offx + sprite[i].x, offy + sprite[i].y, z, fix16_to_int(a), smoothratio);
    renderDrawMasks();

    for (j = 0; j < MAXSPRITES; j++)  // restore ceiling or floor
    {
        if (sprite[j].picnum == 1 &&
            sprite[j].lotag == k + 2 &&
            sprite[j].hitag == sprite[floor1].hitag
            )
        {
            if (k == 150)
            {
                sector[sprite[j].sectnum].floorz = SE150_TempSectorZ[sprite[j].sectnum];
                sector[sprite[j].sectnum].floorpicnum = SE150_TempSectorPicnum[sprite[j].sectnum];
            }
            else if (k == 151)
            {
                sector[sprite[j].sectnum].ceilingz = SE150_TempSectorZ[sprite[j].sectnum];
                sector[sprite[j].sectnum].ceilingpicnum = SE150_TempSectorPicnum[sprite[j].sectnum];
            }
        }
    }
}
void G_SE150(int32_t x, int32_t y, int32_t z, int32_t a, int32_t h, int32_t smoothratio)
{
    for (int i = headspritestat[STAT_RAROR]; i >= 0; i = nextspritestat[i])
    {
        switch(sprite[i].lotag)
        {
//            case 40:
//            case 41:
//                SE40_Draw(i,x,y,a,smoothratio);
//                break;
            case 152:
            case 153:
            case 154:
            case 155:
                if(g_player[screenpeek].ps->cursectnum == sprite[i].sectnum)
                    G_SE150_Draw(i,x,y,z,a,h,smoothratio);
                break;
        }
    }
}

#ifdef LEGACY_ROR
char ror_protectedsectors[MAXSECTORS];
static int32_t drawing_ror = 0;
static int32_t ror_sprite = -1;

static void G_OROR_DupeSprites(const spritetype *sp)
{
    // dupe the sprites touching the portal to the other sector
    int32_t k;
    const spritetype *refsp;

    if ((unsigned)sp->yvel >= (unsigned)g_mostConcurrentPlayers)
        return;

    refsp = &sprite[sp->yvel];

    for (SPRITES_OF_SECT(sp->sectnum, k))
    {
        if (spritesortcnt >= maxspritesonscreen)
            break;

        if (sprite[k].picnum != SECTOREFFECTOR && sprite[k].z >= sp->z)
        {
            tspriteptr_t tsp = renderAddTSpriteFromSprite(k);

            tsp->x += (refsp->x - sp->x);
            tsp->y += (refsp->y - sp->y);
            tsp->z += -sp->z + actor[sp->yvel].ceilingz;
            tsp->sectnum = refsp->sectnum;

//            OSD_Printf("duped sprite of pic %d at %d %d %d\n",tsp->picnum,tsp->x,tsp->y,tsp->z);
        }
    }
}

static int16_t SE40backupStat[MAXSECTORS];
static int32_t SE40backupZ[MAXSECTORS];

static void G_SE40(int32_t smoothratio)
{
    if ((unsigned)ror_sprite < MAXSPRITES)
    {
        int32_t x, y, z;
        int16_t sect;
        int32_t level = 0;
        const spritetype *const sp = &sprite[ror_sprite];
        const int32_t sprite2 = sp->yvel;

        if ((unsigned)sprite2 >= MAXSPRITES)
            return;

        if (klabs(sector[sp->sectnum].floorz - sp->z) < klabs(sector[sprite[sprite2].sectnum].floorz - sprite[sprite2].z))
            level = 1;

        x = CAMERA(pos.x) - sp->x;
        y = CAMERA(pos.y) - sp->y;
        z = CAMERA(pos.z) - (level ? sector[sp->sectnum].floorz : sector[sp->sectnum].ceilingz);

        sect = sprite[sprite2].sectnum;
        updatesector(sprite[sprite2].x + x, sprite[sprite2].y + y, &sect);

        if (sect != -1)
        {
            int32_t renderz, picnum;
            // XXX: PK: too large stack allocation for my taste
            int32_t i;
            int32_t pix_diff, newz;
            //                initprintf("drawing ror\n");

            if (level)
            {
                // renderz = sector[sprite[sprite2].sectnum].ceilingz;
                renderz = sprite[sprite2].z - (sprite[sprite2].yrepeat * tilesiz[sprite[sprite2].picnum].y<<1);
                picnum = sector[sprite[sprite2].sectnum].ceilingpicnum;
                sector[sprite[sprite2].sectnum].ceilingpicnum = 562;
                tilesiz[562].x = tilesiz[562].y = 0;

                pix_diff = klabs(z) >> 8;
                newz = - ((pix_diff / 128) + 1) * (128<<8);

                for (i = 0; i < numsectors; i++)
                {
                    SE40backupStat[i] = sector[i].ceilingstat;
                    SE40backupZ[i] = sector[i].ceilingz;
                    if (!ror_protectedsectors[i] || sp->lotag == 41)
                    {
                        sector[i].ceilingstat = 1;
                        sector[i].ceilingz += newz;
                    }
                }
            }
            else
            {
                // renderz = sector[sprite[sprite2].sectnum].floorz;
                renderz = sprite[sprite2].z;
                picnum = sector[sprite[sprite2].sectnum].floorpicnum;
                sector[sprite[sprite2].sectnum].floorpicnum = 562;
                tilesiz[562].x = tilesiz[562].y = 0;

                pix_diff = klabs(z) >> 8;
                newz = ((pix_diff / 128) + 1) * (128<<8);

                for (i = 0; i < numsectors; i++)
                {
                    SE40backupStat[i] = sector[i].floorstat;
                    SE40backupZ[i] = sector[i].floorz;
                    if (!ror_protectedsectors[i] || sp->lotag == 41)
                    {
                        sector[i].floorstat = 1;
                        sector[i].floorz = +newz;
                    }
                }
            }

#ifdef POLYMER
            if (videoGetRenderMode() == REND_POLYMER)
                polymer_setanimatesprites(G_DoSpriteAnimations, CAMERA(pos.x), CAMERA(pos.y), CAMERA(pos.z), fix16_to_int(CAMERA(q16ang)), smoothratio);
#endif
            renderDrawRoomsQ16(sprite[sprite2].x + x, sprite[sprite2].y + y,
                      z + renderz, CAMERA(q16ang), CAMERA(q16horiz), sect);
            drawing_ror = 1 + level;

            if (drawing_ror == 2) // viewing from top
                G_OROR_DupeSprites(sp);

            G_DoSpriteAnimations(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothratio);
            renderDrawMasks();

            if (level)
            {
                sector[sprite[sprite2].sectnum].ceilingpicnum = picnum;
                for (i = 0; i < numsectors; i++)
                {
                    sector[i].ceilingstat = SE40backupStat[i];
                    sector[i].ceilingz = SE40backupZ[i];
                }
            }
            else
            {
                sector[sprite[sprite2].sectnum].floorpicnum = picnum;

                for (i = 0; i < numsectors; i++)
                {
                    sector[i].floorstat = SE40backupStat[i];
                    sector[i].floorz = SE40backupZ[i];
                }
            }
        }
    }
}
#endif

void G_HandleMirror(int32_t x, int32_t y, int32_t z, fix16_t a, fix16_t q16horiz, int32_t smoothratio)
{
    if ((gotpic[MIRROR>>3]&(1<<(MIRROR&7)))
#ifdef POLYMER
        && (videoGetRenderMode() != REND_POLYMER)
#endif
        )
    {
        if (g_mirrorCount == 0)
        {
            // NOTE: We can have g_mirrorCount==0 but gotpic'd MIRROR,
            // for example in LNGA2.
            gotpic[MIRROR>>3] &= ~(1<<(MIRROR&7));
            return;
        }

        int32_t i = 0, dst = INT32_MAX;

        for (bssize_t k=g_mirrorCount-1; k>=0; k--)
        {
            if (!wallvisible(x, y, g_mirrorWall[k]))
                continue;

            const int32_t j =
                klabs(wall[g_mirrorWall[k]].x - x) +
                klabs(wall[g_mirrorWall[k]].y - y);

            if (j < dst)
                dst = j, i = k;
        }

        if (wall[g_mirrorWall[i]].overpicnum != MIRROR)
        {
            // Try to find a new mirror wall in case the original one was broken.

            int32_t startwall = sector[g_mirrorSector[i]].wallptr;
            int32_t endwall = startwall + sector[g_mirrorSector[i]].wallnum;

            for (bssize_t k=startwall; k<endwall; k++)
            {
                int32_t j = wall[k].nextwall;
                if (j >= 0 && (wall[j].cstat&32) && wall[j].overpicnum==MIRROR)  // cmp. premap.c
                {
                    g_mirrorWall[i] = j;
                    break;
                }
            }
        }

        if (wall[g_mirrorWall[i]].overpicnum == MIRROR)
        {
            int32_t tposx, tposy;
            fix16_t tang;

            renderPrepareMirror(x, y, z, a, q16horiz, g_mirrorWall[i], &tposx, &tposy, &tang);

            int32_t j = g_visibility;
            g_visibility = (j>>1) + (j>>2);

            if (videoGetRenderMode() == REND_CLASSIC)
            {
                int32_t didmirror;

                yax_preparedrawrooms();
                didmirror = renderDrawRoomsQ16(tposx,tposy,z,tang,q16horiz,g_mirrorSector[i]+MAXSECTORS);
                yax_drawrooms(G_DoSpriteAnimations, g_mirrorSector[i], didmirror, smoothratio);
            }
#ifdef USE_OPENGL
            else
                renderDrawRoomsQ16(tposx,tposy,z,tang,q16horiz,g_mirrorSector[i]+MAXSECTORS);
            // XXX: Sprites don't get drawn with TROR/Polymost
#endif
            display_mirror = 1;
            G_DoSpriteAnimations(tposx,tposy,z,fix16_to_int(tang),smoothratio);
            display_mirror = 0;

            renderDrawMasks();
            renderCompleteMirror();   //Reverse screen x-wise in this function
            g_visibility = j;
        }

#ifdef SPLITSCREEN_MOD_HACKS
        if (!g_fakeMultiMode)
#endif
        {
            // HACK for splitscreen mod: this is so that mirrors will be drawn
            // from showview commands. Ugly, because we'll attempt do draw mirrors
            // each frame then. But it's better than not drawing them, I guess.
            // XXX: fix the sequence of setting/clearing this bit. Right now,
            // we always draw one frame without drawing the mirror, after which
            // the bit gets set and drawn subsequently.
            gotpic[MIRROR>>3] &= ~(1<<(MIRROR&7));
        }
    }
}

static void G_AllocateSaveShotTile(void)
{
    walock[TILE_SAVESHOT] = CACHE1D_PERMANENT;

    if (waloff[TILE_SAVESHOT] == 0)
        g_cache.allocateBlock(&waloff[TILE_SAVESHOT], 200 * 320, &walock[TILE_SAVESHOT]);

    tilesiz[TILE_SAVESHOT].x = 200;
    tilesiz[TILE_SAVESHOT].y = 320;
}

#ifdef USE_OPENGL
static void G_ReadGLFrame(void)
{
    // Save OpenGL screenshot with Duke3D palette
    // NOTE: maybe need to move this to the engine...
    palette_t *const frame = (palette_t *)Xcalloc(xdim * ydim, sizeof(palette_t));
    char *const pic = (char *) waloff[TILE_SAVESHOT];

    int const xf = divscale16(xdim, 320);
    int const yf = divscale16(ydim, 200);

    if (!frame)
    {
        Bmemset(pic, 0, 320 * 200);
        return;
    }

    videoBeginDrawing();
    glReadPixels(0, 0, xdim, ydim, GL_RGBA, GL_UNSIGNED_BYTE, frame);
    videoEndDrawing();

    for (int y = 0; y < 200; y++)
    {
        int32_t const sourceY = clamp<int32_t>(ydim - 1 - mulscale16(y, yf), 0, ydim - 1);
        int32_t const base = sourceY * xdim;

        for (int x = 0; x < 320; x++)
        {
            int32_t const sourceX = clamp<int32_t>(mulscale16(x, xf), 0, xdim - 1);
            const palette_t *pix = &frame[base + sourceX];
            pic[320 * y + x] = paletteGetClosestColor(pix->r, pix->g, pix->b);
        }
    }

    Xfree(frame);
}
#endif

static void G_ReadClassicFrame(void)
{
    char *const pic = (char *)waloff[TILE_SAVESHOT];
    int const xf = divscale16(xdim, 320);
    int const yf = divscale16(ydim, 200);

    videoBeginDrawing();
    for (int y = 0; y < 200; y++)
    {
        int32_t const sourceY = clamp<int32_t>(mulscale16(y, yf), 0, ydim - 1);
        auto const row = (uint8_t const *)(frameplace + ylookup[sourceY]);

        for (int x = 0; x < 320; x++)
        {
            int32_t const sourceX = clamp<int32_t>(mulscale16(x, xf), 0, xdim - 1);
            pic[320 * y + x] = row[sourceX];
        }
    }
    videoEndDrawing();
}

static void G_ReadFrameIntoSaveShot(void)
{
    G_AllocateSaveShotTile();

    if (videoGetRenderMode() == REND_CLASSIC)
        G_ReadClassicFrame();
#ifdef USE_OPENGL
    else
        G_ReadGLFrame();
#endif

    tileInvalidate(TILE_SAVESHOT, 0, 255);
}

// Survival: each view's camera as DN64's renderer last drew it, to put marks on enemies.
struct RedSplitViewCamera_t
{
    int32_t valid;
    float   m[16];           // world (x/4, y/4, z/64) to clip coordinates
    int32_t x1, y1, x2, y2;  // the view in screen pixels
    int32_t smoothRatio;
    int32_t drawn;           // the view's 3D picture was drawn with it this frame (no marks without one)
};
static RedSplitViewCamera_t g_redSplitViewCamera[MAXPLAYERS];

void G_DrawRooms(int32_t playerNum, int32_t smoothRatio)
{
    DukePlayer_t *const pPlayer = g_player[playerNum].ps;

    // (Set again below once the 3D picture is drawn: not under the full map, for one.)
    int32_t const cameraViewer = g_redSplitDrawingView >= 0 ? g_redSplitDrawingView : screenpeek;
    if ((unsigned)cameraViewer < MAXPLAYERS)
        g_redSplitViewCamera[cameraViewer].drawn = 0;

    int viewingRange = viewingrange;

    //if (g_networkMode == NET_DEDICATED_SERVER) return;

    totalclocklock = totalclock;

    if (pub > 0 || videoGetRenderMode() >= REND_POLYMOST) // JBF 20040101: redraw background always
    {
#ifndef EDUKE32_TOUCH_DEVICES
        if (ud.screen_size >= 8)
#endif
            G_DrawBackground();
        pub = 0;
    }

    if (ud.overhead_on == 2 || ud.show_help || (pPlayer->cursectnum == -1 && videoGetRenderMode() != REND_CLASSIC))
        return;

    // Survival: a down player sees this Duke in the third-person view, not all under the death fade
    // (both back as they were at the end), and solid, not see-through as for F7.
    int32_t const downCam = (unsigned)cameraViewer < MAXPLAYERS ? Survival_DownCamera(cameraViewer) : 0;
    uint8_t const ownShoulder = pPlayer->over_shoulder_on;
    char const ownFade = pPlayer->pals.f;
    s_downCamDrawing = downCam;
    if (downCam)
        pPlayer->over_shoulder_on = 1, pPlayer->pals.f = min<int32_t>(pPlayer->pals.f, downCam == 2 ? 0 : SV_DOWNCAM_FADE);
    else if ((unsigned)cameraViewer < MAXPLAYERS)
        s_downCamView[cameraViewer].target = -1;
    int32_t downCinematic = 0;  // (the cinematic camera found a shot: its own place, not one by the Duke's)

    if (r_usenewaspect)
    {
        newaspect_enable = 1;
        videoSetCorrectedAspect();
    }

    if (ud.pause_on || pPlayer->on_crane > -1)
        smoothRatio = 65536;
    else
        smoothRatio = calc_smoothratio(totalclock, ototalclock);

    if (RRRA && g_fogType)
        pPlayer->visibility = ud.const_visibility;

    int const playerVis = pPlayer->visibility;
    g_visibility        = (playerVis <= 0) ? 0 : (int32_t)(playerVis * (numplayers > 1 ? 1.f : r_ambientlightrecip));

    CAMERA(sect) = pPlayer->cursectnum;

    G_DoInterpolations(smoothRatio);
    G_AnimateCamSprite(smoothRatio);

    if (ud.camerasprite >= 0)
    {
        spritetype *const pSprite = &sprite[ud.camerasprite];

        // XXX: what?
        if (pSprite->yvel < 0) pSprite->yvel = -100;
        else if (pSprite->yvel > 199) pSprite->yvel = 300;

        CAMERA(q16ang) = fix16_from_int(actor[ud.camerasprite].tempang
                                      + mulscale16(((pSprite->ang + 1024 - actor[ud.camerasprite].tempang) & 2047) - 1024, smoothRatio));

#ifdef LEGACY_ROR
        if (!RR)
            G_SE40(smoothRatio);
#endif
#ifdef POLYMER
        if (videoGetRenderMode() == REND_POLYMER)
            polymer_setanimatesprites(G_DoSpriteAnimations, pSprite->x, pSprite->y, pSprite->z, fix16_to_int(CAMERA(q16ang)), smoothRatio);
#endif
        yax_preparedrawrooms();
        renderDrawRoomsQ16(pSprite->x, pSprite->y, pSprite->z - ZOFFSET6, CAMERA(q16ang), fix16_from_int(pSprite->yvel), pSprite->sectnum);
        yax_drawrooms(G_DoSpriteAnimations, pSprite->sectnum, 0, smoothRatio);
        G_DoSpriteAnimations(pSprite->x, pSprite->y, pSprite->z, fix16_to_int(CAMERA(q16ang)), smoothRatio);
        renderDrawMasks();
    }
    else
    {
        int32_t floorZ, ceilZ;
        int32_t tiltcx, tiltcy, tiltcs=0;    // JBF 20030807

        int vr            = divscale22(1, RR ? 64 : (sprite[pPlayer->i].yrepeat + 28));
        int screenTilting = (videoGetRenderMode() == REND_CLASSIC && (((ud.screen_tilting && pPlayer->rotscrnang) || (RR && pPlayer->drink_amt > 89)
#ifdef SPLITSCREEN_MOD_HACKS
                                                                  && !g_fakeMultiMode
#endif
                                                                  )));

        if (RRRA && pPlayer->drug_mode > 0)
        {
            while (pPlayer->drug_timer < totalclock && !(pPlayer->gm & MODE_MENU) && !ud.pause_on)
            {
                int aspect;
                if (pPlayer->drug_stat[0] == 0)
                {
                    pPlayer->drug_stat[1]++;
                    aspect = vr + pPlayer->drug_stat[1] * 5000;
                    if (vr * 3 < aspect)
                    {
                        pPlayer->drug_aspect = vr * 3;
                        pPlayer->drug_stat[0] = 2;
                    }
                    else
                    {
                        pPlayer->drug_aspect = aspect;
                    }
                    P_UpdateScreenPal(pPlayer);
                }
                else if (pPlayer->drug_stat[0] == 3)
                {
                    pPlayer->drug_stat[1]--;
                    aspect = vr + pPlayer->drug_stat[1] * 5000;
                    if (aspect < vr)
                    {
                        pPlayer->drug_mode = 0;
                        pPlayer->drug_stat[0] = 0;
                        pPlayer->drug_stat[2] = 0;
                        pPlayer->drug_stat[1] = 0;
                        pPlayer->drug_aspect = vr;
                    }
                    else
                    {
                        pPlayer->drug_aspect = aspect;
                    }
                    P_UpdateScreenPal(pPlayer);
                }
                else if (pPlayer->drug_stat[0] == 2)
                {
                    if (pPlayer->drug_stat[2] > 30)
                    {
                        pPlayer->drug_stat[0] = 1;
                    }
                    else
                    {
                        pPlayer->drug_stat[2]++;
                        aspect = pPlayer->drug_stat[2] * 500 + vr * 3;
                        pPlayer->drug_aspect = aspect;
                        P_UpdateScreenPal(pPlayer);
                    }
                }
                else
                {
                    if (pPlayer->drug_stat[2] < 1)
                    {
                        pPlayer->drug_stat[0] = 2;
                        pPlayer->drug_mode--;
                        if (pPlayer->drug_mode == 1)
                            pPlayer->drug_stat[0] = 3;
                    }
                    else
                    {
                        pPlayer->drug_stat[2]--;
                        aspect = pPlayer->drug_stat[2] * 500 + vr * 3;
                        pPlayer->drug_aspect = aspect;
                        P_UpdateScreenPal(pPlayer);
                    }
                }

                pPlayer->drug_timer += TICSPERFRAME / 2;
            }
            vr = pPlayer->drug_aspect;
            P_UpdateScreenPal(pPlayer);
        }

        vr = Blrintf(float(vr) * tanf(ud.fov * (PI/360.f)));

        if (!r_usenewaspect)
            renderSetAspect(vr, yxaspect);
        else
            renderSetAspect(mulscale16(vr,viewingrange), yxaspect);

        if (g_screenCapture)
        {
            walock[TILE_SAVESHOT] = CACHE1D_PERMANENT;
            if (waloff[TILE_SAVESHOT] == 0)
                g_cache.allocateBlock(&waloff[TILE_SAVESHOT],200*320,&walock[TILE_SAVESHOT]);

            if (videoGetRenderMode() == REND_CLASSIC)
                renderSetTarget(TILE_SAVESHOT, 200, 320);
        }
        else if (screenTilting)
        {
            int32_t oviewingrange = viewingrange;  // save it from renderSetAspect()
            const int16_t tang = (ud.screen_tilting) ? pPlayer->rotscrnang : 0;

            if (tang == 1024)
                screenTilting = 2;
            else
            {
                // Maximum possible allocation size passed to allocache() below
                // since there is no equivalent of free() for allocache().
#if MAXYDIM >= 640
                int const maxTiltSize = 640*640;
#else
                int const maxTiltSize = 320*320;
#endif
                // To render a tilted screen in high quality, we need at least
                // 640 pixels of *Y* dimension.
#if MAXYDIM >= 640
                // We also need
                //  * xdim >= 640 since tiltcx will be passed as setview()'s x2
                //    which must be less than xdim.
                //  * ydim >= 640 (sic!) since the tile-to-draw-to will be set
                //    up with dimension 400x640, but the engine's arrays like
                //    lastx[] are alloc'd with *xdim* elements! (This point is
                //    the dynamic counterpart of the #if above since we now
                //    allocate these engine arrays tightly.)
                // XXX: The engine should be in charge of setting up everything
                // so that no oob access occur.
                if (xdim >= 640 && ydim >= 640 && (!RRRA || pPlayer->drink_amt <= 89))
                {
                    tiltcs = 2;
                    tiltcx = 640;
                    tiltcy = 400;
                }
                else
#endif
                {
                    // JBF 20030807: Increased tilted-screen quality
                    tiltcs = 1;

                    // NOTE: The same reflections as above apply here, too.
                    // TILT_SETVIEWTOTILE_320.
                    tiltcx = 320;
                    tiltcy = 200;
                }

                // If the view is rotated (not 0 or 180 degrees modulo 360 degrees),
                // we render onto a square tile and display a portion of that
                // rotated on-screen later on.
                const int32_t viewtilexsiz = (tang&1023) ? tiltcx : tiltcy;
                const int32_t viewtileysiz = tiltcx;

                walock[TILE_TILT] = CACHE1D_PERMANENT;
                if (waloff[TILE_TILT] == 0)
                    g_cache.allocateBlock(&waloff[TILE_TILT], maxTiltSize, &walock[TILE_TILT]);

                renderSetTarget(TILE_TILT, viewtilexsiz, viewtileysiz);

                if ((tang&1023) == 512)
                {
                    //Block off unscreen section of 90ø tilted screen
                    int const j = tiltcx-(60*tiltcs);
                    for (bssize_t i=(60*tiltcs)-1; i>=0; i--)
                    {
                        startumost[i] = 1;
                        startumost[i+j] = 1;
                        startdmost[i] = 0;
                        startdmost[i+j] = 0;
                    }
                }

                int vRange = (tang & 511);

                if (vRange > 256)
                    vRange = 512 - vRange;

                vRange = sintable[vRange + 512] * 8 + sintable[vRange] * 5;
                renderSetAspect(mulscale16(oviewingrange, vRange >> 1), yxaspect);
            }
        }
        else if (videoGetRenderMode() >= REND_POLYMOST)
        {
            if (ud.screen_tilting
#ifdef SPLITSCREEN_MOD_HACKS
        && !g_fakeMultiMode
#endif
            )
            {
#ifdef USE_OPENGL
                renderSetRollAngle(pPlayer->orotscrnang + mulscale16(((pPlayer->rotscrnang - pPlayer->orotscrnang + 1024)&2047)-1024, smoothRatio));
#endif
                pPlayer->orotscrnang = pPlayer->rotscrnang;
            }
#ifdef USE_OPENGL
            else
            {
                renderSetRollAngle(0);
            }
#endif
        }

        if (pPlayer->newowner < 0)
        {
            if (playerNum == myconnectindex && numplayers > 1)
            {
                vec3_t const camVect = { omypos.x + mulscale16(mypos.x - omypos.x, smoothRatio),
                                         omypos.y + mulscale16(mypos.y - omypos.y, smoothRatio),
                                         omypos.z + mulscale16(mypos.z - omypos.z, smoothRatio) };

                CAMERA(pos)      = camVect;
                CAMERA(q16ang)   = omyang
                                 + mulscale16(((myang + F16(1024) - omyang) & 0x7FFFFFF) - F16(1024), smoothRatio)
                                 + fix16_from_int(pPlayer->look_ang);
                CAMERA(q16horiz) = omyhoriz + omyhorizoff
                                 + mulscale16((myhoriz + myhorizoff - omyhoriz - omyhorizoff), smoothRatio);
                CAMERA(sect)     = mycursectnum;
            }
            else
            {
                vec3_t const camVect = { pPlayer->opos.x + mulscale16(pPlayer->pos.x - pPlayer->opos.x, smoothRatio),
                                         pPlayer->opos.y + mulscale16(pPlayer->pos.y - pPlayer->opos.y, smoothRatio),
                                         pPlayer->opos.z + mulscale16(pPlayer->pos.z - pPlayer->opos.z, smoothRatio) };

                CAMERA(pos)      = camVect;
                CAMERA(q16ang)   = pPlayer->oq16ang
                                 + mulscale16(((pPlayer->q16ang + F16(1024) - pPlayer->oq16ang) & 0x7FFFFFF) - F16(1024), smoothRatio)
                                 + fix16_from_int(pPlayer->look_ang);
                CAMERA(q16horiz) = pPlayer->oq16horiz + pPlayer->oq16horizoff
                                 + mulscale16((pPlayer->q16horiz + pPlayer->q16horizoff - pPlayer->oq16horiz - pPlayer->oq16horizoff), smoothRatio);
            }

            if (ud.viewbob)
            {
                int zAdd = (pPlayer->opyoff + mulscale16(pPlayer->pyoff-pPlayer->opyoff, smoothRatio));

                if (pPlayer->over_shoulder_on)
                    zAdd >>= 3;

                CAMERA(pos.z) += zAdd;
            }

            if (pPlayer->over_shoulder_on)
            {
                int32_t const ownDist = CAMERADIST, ownClock = CAMERACLOCK;
                int32_t line = fix16_to_int(CAMERA(q16horiz)), reach = 1024;
                fix16_t const dukeAng = CAMERA(q16ang);
                int32_t yaw0, tilt0, turned = 0;
                Survival_DownCameraTurn(-1, 0, &yaw0, &tilt0);  // (-1: the camera behind not turned)
                if (downCam)
                {
                    auto &view = s_downCamView[cameraViewer];
                    if (view.target != playerNum)
                        view.target = playerNum, view.mode = 0, view.dist = 0, view.clock = (int32_t)totalclock, view.straight = 0;
                    if (downCam == 2 && view.mode != 2)
                        view.shot = view.last = view.bag = view.end = 0, view.lastClock = (int32_t)totalclock;
                    view.mode = downCam;
                    downCinematic = downCam == 2 && G_DownCinematic(cameraViewer, &CAMERA(pos), &CAMERA(sect), &CAMERA(q16ang), &CAMERA(q16horiz));
                    if (!downCinematic)
                    {
                        // Behind him, as the right stick turned it.
                        int32_t yaw, tilt;
                        Survival_DownCameraTurn(cameraViewer, smoothRatio, &yaw, &tilt);
                        turned = yaw != yaw0 || tilt != tilt0;
                        G_DownCamBehind(yaw, tilt, &CAMERA(q16ang), &CAMERA(q16horiz), &line, &reach);
                        CAMERADIST = view.dist, CAMERACLOCK = view.clock;
                    }
                }

                if (!downCinematic)
                {
                    int32_t const raise = downCam ? 0 : 3072;
                    int32_t const clipMask = downCam ? CLIPMASK1 & 0xffff : CLIPMASK1;  // (no sprites: walls, floors, ceilings)
                    vec3_t const eyes = CAMERA(pos);
                    int16_t const eyesSect = CAMERA(sect);
                    CAMERA(pos.z) -= raise;

                    if (G_DoThirdPerson(pPlayer, &CAMERA(pos), &CAMERA(sect), fix16_to_int(CAMERA(q16ang)), line, reach, clipMask) < 0)
                    {
                        CAMERA(pos.z) += raise;
                        G_DoThirdPerson(pPlayer, &CAMERA(pos), &CAMERA(sect), fix16_to_int(CAMERA(q16ang)), line, reach, clipMask);
                    }

                    if (downCam)
                    {
                        auto &view = s_downCamView[cameraViewer];
                        view.dist = CAMERADIST, view.clock = CAMERACLOCK;
                        // A turned line that a wall or a slope stops within a metre of his eyes (him out of
                        // the view, the camera at his eyes looking away): straight behind him for now, the
                        // turn kept, until the line has half a metre more (not one and the other in turn).
                        float const gx = (float)(CAMERA(pos.x) - eyes.x), gy = (float)(CAMERA(pos.y) - eyes.y), gz = (CAMERA(pos.z) - eyes.z) / 16.f;
                        float const shortLine = (view.straight ? 1.5f : 1.f) * SV_DOWNCAM_METRE;
                        view.straight = turned && gx * gx + gy * gy + gz * gz < shortLine * shortLine;
                        if (view.straight)
                        {
                            CAMERA(pos) = eyes, CAMERA(sect) = eyesSect, CAMERA(q16ang) = dukeAng;
                            G_DownCamBehind(yaw0, tilt0, &CAMERA(q16ang), &CAMERA(q16horiz), &line, &reach);
                            CAMERADIST = 65536, CAMERACLOCK = (int32_t)totalclock;
                            G_DoThirdPerson(pPlayer, &CAMERA(pos), &CAMERA(sect), fix16_to_int(CAMERA(q16ang)), line, reach, clipMask);
                        }
                        CAMERADIST = ownDist, CAMERACLOCK = ownClock;
                        // Within a metre of his eyes (his back to a wall; a moment after a change of Duke, as
                        // it pulls back) he is half see-through, more than for F7: solid, he would fill the view.
                        float const fx = (float)(CAMERA(pos.x) - eyes.x), fy = (float)(CAMERA(pos.y) - eyes.y), fz = (CAMERA(pos.z) - eyes.z) / 16.f;
                        if (fx * fx + fy * fy + fz * fz < (float)SV_DOWNCAM_METRE * SV_DOWNCAM_METRE)
                            s_downCamDrawing = -1;
                    }
                }
            }
        }
        else
        {
            vec3_t const camVect = G_GetCameraPosition(pPlayer->newowner, smoothRatio);
            if (REALITY)
            {
                auto pCamSprite = &sprite[pPlayer->newowner];
                CAMERA(pos) = camVect;
                CAMERA(q16ang) = fix16_from_int(pCamSprite->ang);
                CAMERA(q16horiz) = fix16_from_int(100 + pCamSprite->shade);
                CAMERA(sect) = pCamSprite->sectnum;
            }
            else
            {
                // looking through viewscreen
                CAMERA(pos)      = camVect;
                CAMERA(q16ang)   = pPlayer->q16ang + fix16_from_int(pPlayer->look_ang);
                CAMERA(q16horiz) = fix16_from_int(100 + sprite[pPlayer->newowner].shade);
                CAMERA(sect)     = sprite[pPlayer->newowner].sectnum;
            }
        }

        ceilZ  = actor[pPlayer->i].ceilingz;
        floorZ = actor[pPlayer->i].floorz;

        int32_t const quakeTime = g_fakeMultiMode >= 2 ? g_redSplitPlayerQuakeTime[clamp<int32_t>(screenpeek, 0, MAXPLAYERS - 1)] : g_earthquakeTime;

        if (quakeTime > 0 && (REALITY || pPlayer->on_ground == 1))
        {
            CAMERA(pos.z) += 256 - ((quakeTime & 1) << 9);
            CAMERA(q16ang)   += fix16_from_int((2 - (quakeTime & 2)) << 2);
        }

        if (sprite[pPlayer->i].pal == 1)
            CAMERA(pos.z) -= (18<<8);

        if (REALITY && pPlayer->newowner < 0 && !downCam)  // (the down camera does not jolt with the watched Duke's shots)
            CAMERA(q16horiz) += fix16_from_int(pPlayer->dn64_370);

        if (pPlayer->newowner < 0 && pPlayer->spritebridge == 0 && !downCinematic)
        {
            // NOTE: when shrunk, p->pos.z can be below the floor.  This puts the
            // camera into the sector again then.

            if (CAMERA(pos.z) < (pPlayer->truecz + ZOFFSET6))
                CAMERA(pos.z) = ceilZ + ZOFFSET6;
            else if (CAMERA(pos.z) > (pPlayer->truefz - ZOFFSET6))
                CAMERA(pos.z) = floorZ - ZOFFSET6;
        }

        while (CAMERA(sect) >= 0)  // if, really
        {
            getzsofslope(CAMERA(sect),CAMERA(pos.x),CAMERA(pos.y),&ceilZ,&floorZ);
#ifdef YAX_ENABLE
            if (yax_getbunch(CAMERA(sect), YAX_CEILING) >= 0)
            {
                if (CAMERA(pos.z) < ceilZ)
                {
                    updatesectorz(CAMERA(pos.x), CAMERA(pos.y), CAMERA(pos.z), &CAMERA(sect));
                    break;  // since CAMERA(sect) might have been updated to -1
                    // NOTE: fist discovered in WGR2 SVN r134, til' death level 1
                    //  (Lochwood Hollow).  A problem REMAINS with Polymost, maybe classic!
                }
            }
            else
#endif
                if (CAMERA(pos.z) < ceilZ+ZOFFSET6)
                    CAMERA(pos.z) = ceilZ+ZOFFSET6;

#ifdef YAX_ENABLE
            if (yax_getbunch(CAMERA(sect), YAX_FLOOR) >= 0)
            {
                if (CAMERA(pos.z) > floorZ)
                    updatesectorz(CAMERA(pos.x), CAMERA(pos.y), CAMERA(pos.z), &CAMERA(sect));
            }
            else
#endif
                if (CAMERA(pos.z) > floorZ-ZOFFSET6)
                    CAMERA(pos.z) = floorZ-ZOFFSET6;

            break;
        }

        CAMERA(q16horiz) = fix16_clamp(CAMERA(q16horiz),
                                        F16(REALITY ? REALITY_HORIZ_MIN : HORIZ_MIN),
                                        F16(REALITY ? REALITY_HORIZ_MAX : HORIZ_MAX));

        G_HandleMirror(CAMERA(pos.x), CAMERA(pos.y), CAMERA(pos.z), CAMERA(q16ang), CAMERA(q16horiz), smoothRatio);
#ifdef LEGACY_ROR
        if (!RR)
            G_SE40(smoothRatio);
#endif
        if (RRRA)
            G_SE150(CAMERA(pos.x), CAMERA(pos.y), CAMERA(pos.z), CAMERA(q16ang), CAMERA(q16horiz), smoothRatio);
#ifdef POLYMER
        if (videoGetRenderMode() == REND_POLYMER)
            polymer_setanimatesprites(G_DoSpriteAnimations, CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothRatio);
#endif
        // for G_PrintCoords
        dr_viewingrange = viewingrange;
        dr_yxaspect = yxaspect;
#ifdef DEBUG_MIRRORS_ONLY
        gotpic[MIRROR>>3] |= (1<<(MIRROR&7));
#else
        if (RR && sector[CAMERA(sect)].lotag == 848)
        {
            yax_preparedrawrooms();
            renderDrawRoomsQ16(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),CAMERA(q16ang),CAMERA(q16horiz),CAMERA(sect));
            yax_drawrooms(G_DoSpriteAnimations, CAMERA(sect), 0, smoothRatio);

            G_DoSpriteAnimations(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothRatio);

            renderDrawMasks();

            int geoSector = 0;

            for (bsize_t gs = 0; gs < g_geoSectorCnt; gs++)
            {
                int spriteNum = headspritesect[g_geoSector[gs]];
                while (spriteNum != -1)
                {
                    int spriteNext = nextspritesect[spriteNum];
                    changespritesect(spriteNum, g_geoSectorWarp[gs]);
                    sprite[spriteNum].x -= g_geoSectorX[gs];
                    sprite[spriteNum].y -= g_geoSectorY[gs];
                    setsprite(spriteNum, (vec3_t*)&sprite[spriteNum]);
                    spriteNum = spriteNext;
                }
                if (CAMERA(sect) == g_geoSector[gs])
                    geoSector = gs;
            }

            CAMERA(pos.x) -= g_geoSectorX[geoSector];
            CAMERA(pos.y) -= g_geoSectorY[geoSector];
            yax_preparedrawrooms();
            renderDrawRoomsQ16(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),CAMERA(q16ang),CAMERA(q16horiz),g_geoSectorWarp[geoSector]);
            yax_drawrooms(G_DoSpriteAnimations, g_geoSectorWarp[geoSector], 0, smoothRatio);
            CAMERA(pos.x) += g_geoSectorX[geoSector];
            CAMERA(pos.y) += g_geoSectorY[geoSector];
                
            for (bsize_t gs = 0; gs < g_geoSectorCnt; gs++)
            {
                int spriteNum = headspritesect[g_geoSectorWarp[gs]];
                while (spriteNum != -1)
                {
                    int spriteNext = nextspritesect[spriteNum];
                    changespritesect(spriteNum, g_geoSector[gs]);
                    sprite[spriteNum].x += g_geoSectorX[gs];
                    sprite[spriteNum].y += g_geoSectorY[gs];
                    setsprite(spriteNum, (vec3_t*)&sprite[spriteNum]);
                    spriteNum = spriteNext;
                }
            }

            G_DoSpriteAnimations(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothRatio);

            renderDrawMasks();

            for (bsize_t gs = 0; gs < g_geoSectorCnt; gs++)
            {
                int spriteNum = headspritesect[g_geoSector[gs]];
                while (spriteNum != -1)
                {
                    int spriteNext = nextspritesect[spriteNum];
                    changespritesect(spriteNum, g_geoSectorWarp2[gs]);
                    sprite[spriteNum].x -= g_geoSectorX2[gs];
                    sprite[spriteNum].y -= g_geoSectorY2[gs];
                    setsprite(spriteNum, (vec3_t*)&sprite[spriteNum]);
                    spriteNum = spriteNext;
                }
                if (CAMERA(sect) == g_geoSector[gs])
                    geoSector = gs;
            }

            CAMERA(pos.x) -= g_geoSectorX2[geoSector];
            CAMERA(pos.y) -= g_geoSectorY2[geoSector];
            yax_preparedrawrooms();
            renderDrawRoomsQ16(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),CAMERA(q16ang),CAMERA(q16horiz),g_geoSectorWarp2[geoSector]);
            yax_drawrooms(G_DoSpriteAnimations, g_geoSectorWarp2[geoSector], 0, smoothRatio);
            CAMERA(pos.x) += g_geoSectorX2[geoSector];
            CAMERA(pos.y) += g_geoSectorY2[geoSector];
                
            for (bsize_t gs = 0; gs < g_geoSectorCnt; gs++)
            {
                int spriteNum = headspritesect[g_geoSectorWarp2[gs]];
                while (spriteNum != -1)
                {
                    int spriteNext = nextspritesect[spriteNum];
                    changespritesect(spriteNum, g_geoSector[gs]);
                    sprite[spriteNum].x += g_geoSectorX2[gs];
                    sprite[spriteNum].y += g_geoSectorY2[gs];
                    setsprite(spriteNum, (vec3_t*)&sprite[spriteNum]);
                    spriteNum = spriteNext;
                }
            }

            G_DoSpriteAnimations(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothRatio);

            renderDrawMasks();
        }
        else if (REALITY)
        {
            {
                // dn64cam: a fixed camera for map makers' screenshots
                vec3_t camPos = CAMERA(pos);
                fix16_t camAng = CAMERA(q16ang), camHoriz = CAMERA(q16horiz);
                int16_t camSect = CAMERA(sect);
                RT_DebugCamera(g_redSplitDrawingView >= 0 ? g_redSplitDrawingView : screenpeek, &camPos, &camAng, &camHoriz, &camSect);
                RT_DrawRooms(camPos.x,camPos.y,camPos.z,camAng,camHoriz,camSect,smoothRatio);
            }
            // (Survival puts its marks on enemies through this camera.)
            int32_t const viewer = g_redSplitDrawingView >= 0 ? g_redSplitDrawingView : screenpeek;
            if ((unsigned)viewer < MAXPLAYERS)
            {
                RedSplitViewCamera_t &cam = g_redSplitViewCamera[viewer];
                RT_GetViewProjection(cam.m);
                cam.x1 = windowxy1.x;
                cam.y1 = windowxy1.y;
                cam.x2 = windowxy2.x;
                cam.y2 = windowxy2.y;
                cam.smoothRatio = smoothRatio;
                cam.valid = 1;
                cam.drawn = 1;
            }
        }
        else
        {
            yax_preparedrawrooms();
            renderDrawRoomsQ16(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),CAMERA(q16ang),CAMERA(q16horiz),CAMERA(sect));
            yax_drawrooms(G_DoSpriteAnimations, CAMERA(sect), 0, smoothRatio);
#ifdef LEGACY_ROR
            if (!RR && (unsigned)ror_sprite < MAXSPRITES && drawing_ror == 1)  // viewing from bottom
                G_OROR_DupeSprites(&sprite[ror_sprite]);
#endif
            G_DoSpriteAnimations(CAMERA(pos.x),CAMERA(pos.y),CAMERA(pos.z),fix16_to_int(CAMERA(q16ang)),smoothRatio);
#ifdef LEGACY_ROR
            drawing_ror = 0;
#endif
            renderDrawMasks();
#endif
        }

        if (g_screenCapture)
        {
            g_screenCapture = 0;

            tileInvalidate(TILE_SAVESHOT, 0, 255);

            if (videoGetRenderMode() == REND_CLASSIC)
            {
                renderRestoreTarget();
//                walock[TILE_SAVESHOT] = 1;
            }
#ifdef USE_OPENGL
            else
                G_ReadGLFrame();
#endif
        }
        else if (screenTilting)
        {
            const int16_t tang = (ud.screen_tilting) ? pPlayer->rotscrnang : 0;

            if (screenTilting == 2)  // tang == 1024
            {
                videoBeginDrawing();
                {
                    const int32_t height = windowxy2.y-windowxy1.y+1;
                    const int32_t width = windowxy2.x-windowxy1.x+1;

                    uint8_t *f = (uint8_t *)(frameplace + ylookup[windowxy1.y]);
                    int32_t x, y;

                    for (y=0; y < (height>>1); y++)
                        swapbufreverse(f + y*bytesperline + windowxy2.x,
                                       f + (height-1-y)*bytesperline + windowxy1.x,
                                       width);

                    f += (height>>1)*bytesperline + windowxy1.x;

                    if (height&1)
                        for (x=0; x<(width>>1); x++)
                            swapchar(&f[x], &f[width-1-x]);
                }
                videoEndDrawing();
            }
            else
            {
                renderRestoreTarget();
                picanm[TILE_TILT].xofs = picanm[TILE_TILT].yofs = 0;

                int tiltZoom = (tang&511);

                if (tiltZoom > 256)
                    tiltZoom = 512 - tiltZoom;

                tiltZoom = sintable[tiltZoom + 512] * 8 + sintable[tiltZoom] * 5;
                tiltZoom >>= tiltcs;  // JBF 20030807

                rotatesprite_win(160 << 16, 100 << 16, tiltZoom, tang + 512, TILE_TILT, 0, 0, 4 + 2 + 64 + 1024);
                walock[TILE_TILT] = 199;
            }
        }
    }

    G_RestoreInterpolations();

    if (!RRRA || !g_fogType)
    {
        // Totalclock count of last step of p->visibility converging towards
        // ud.const_visibility.
        static int32_t lastvist;
        const int32_t visdif = ud.const_visibility-pPlayer->visibility;

        // Check if totalclock was cleared (e.g. restarted game).
        if (totalclock < lastvist)
            lastvist = 0;

        // Every 2nd totalclock increment (each 1/60th second), ...
        while (totalclock >= lastvist+2)
        {
            // ... approximately three-quarter the difference between
            // p->visibility and ud.const_visibility.
            const int32_t visinc = visdif>>2;

            if (klabs(visinc) == 0)
            {
                pPlayer->visibility = ud.const_visibility;
                break;
            }

            pPlayer->visibility += visinc;
            lastvist = (int32_t) totalclock;
        }
    }

    if (r_usenewaspect)
    {
        newaspect_enable = 0;
        renderSetAspect(viewingRange, tabledivide32_noinline(65536 * ydim * 8, xdim * 5));
    }

    pPlayer->over_shoulder_on = ownShoulder;
    pPlayer->pals.f = ownFade;
    s_downCamDrawing = 0;
}

int32_t g_redSplitDrawingView = -1;
int32_t g_redSplitHudDrawingView = -1;
int32_t g_redSplitHudX1 = 0;
int32_t g_redSplitHudY1 = 0;
int32_t g_redSplitHudX2 = 0;
int32_t g_redSplitHudY2 = 0;
int32_t g_redSplitQuoteTextDrawing = 0;
int32_t g_redSplitDukeMatchMode = 0;
int32_t g_redSplitDukeMatchHumanPlayers = 1;
int32_t g_redSplitDukeMatchBots = 0;
int32_t g_redSplitDukeMatchType = 0;
int32_t g_redSplitExtraMenuPlayer = -1;
int32_t g_redSplitExtraMenuPage = 0;
int32_t g_redSplitExtraMenuSelection = 0;
static int32_t g_redSplitExtraMenuOpen[MAXPLAYERS] = {};
static int32_t g_redSplitExtraMenuPages[MAXPLAYERS] = {};
static int32_t g_redSplitExtraMenuSelections[MAXPLAYERS] = {};
int32_t g_redSplitDeferHud = 0;
int32_t g_redSplitSuppressMenuDraw = 0;
int32_t g_redSplitSuppressGameplayFireFrames = 0;
int32_t g_redSplitSkipNextMenuLogo = 0;
static int32_t g_redSplitCapturingSaveShot = 0;
int32_t g_redSplitLookSensitivityX[MAXPLAYERS] = { 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5 };
int32_t g_redSplitLookSensitivityY[MAXPLAYERS] = { 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 };
int32_t g_redSplitInvertAim[MAXPLAYERS] = {};
int32_t g_redSplitViewCentering[MAXPLAYERS] = {};
int32_t g_redSplitAutoRun[MAXPLAYERS] = {};
int32_t g_redSplitWeaponSwitchSet[MAXPLAYERS] = {};

// 2-player split (Display Setup "2P Split"): 0 horizontal (one view above the other),
// 1 vertical (side by side). Saved in the config. The override (-splitvertical, -splithorizontal,
// r_split2p) is for tests and never saved; -1 means none.
int32_t g_redSplitTwoPlayerLayout = 0;
int32_t g_redSplitTwoPlayerLayoutOverride = -1;
// Test cvars for the vertical split, not saved: the 3D view's FOV rule (0 A, 1 B capped, 2 B
// uncapped, 3 C), the weapon's scale percent and its Y offset in N64 units.
int32_t g_redSplitTwoPlayerFovRule = 1;
int32_t g_redSplitTwoPlayerWeaponScale = 100;
int32_t g_redSplitTwoPlayerWeaponY = 0;

// Only these ask for the option: RedSplit_GetViewport, the divider, the text drawn once over both
// views and the menu. Everything else asks whether its rect is tall (RedSplit_IsTallRect).
int32_t RedSplit_TwoPlayerVertical(void)
{
    return (g_redSplitTwoPlayerLayoutOverride >= 0 ? g_redSplitTwoPlayerLayoutOverride : g_redSplitTwoPlayerLayout) == 1;
}

int32_t RedSplit_HudIsTall(void)
{
    return g_fakeMultiMode >= 2 && g_redSplitHudDrawingView >= 0
        && RedSplit_IsTallRect(g_redSplitHudX2 - g_redSplitHudX1 + 1, g_redSplitHudY2 - g_redSplitHudY1 + 1);
}

// The keyboard/mouse player's auto run is the game's own setting (ud.auto_run): P_GetInput
// reads it and the Auto Run key toggles it. Each controller player, player 1 included,
// has their own.
int32_t RedSplit_GetAutoRun(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS)
        return 0;

    return g_redSplitPlayerInput[playerNum] == RN_SPLIT_INPUT_KBM ? ud.auto_run : g_redSplitAutoRun[playerNum];
}

void RedSplit_SetAutoRun(int32_t const playerNum, int32_t const autoRun)
{
    if ((unsigned)playerNum >= MAXPLAYERS)
        return;

    if (g_redSplitPlayerInput[playerNum] == RN_SPLIT_INPUT_KBM)
        ud.auto_run = autoRun != 0;
    else
        g_redSplitAutoRun[playerNum] = autoRun != 0;
}
int32_t g_redSplitWeaponWideOffsetX = -39;
int32_t g_redSplitWeaponPerWeaponWideOffsetX[MAX_WEAPONS] = { -39, -39, -39, -39, -39, -39, -39, -39, -39, -39, -39, 8, -39, -39, -39, -39, -39 };
int32_t g_redSplitWeaponWideTopOffsetY = 15;
int32_t g_redSplitWeaponWideScalePercent = 70;
int32_t g_redSplitWeaponPerWeaponWideScalePercent[MAX_WEAPONS] = { 70, 70, 70, 70, 70, 70, 70, 70, 97, 70, 70, 70, 70, 70, 70, 70, 70 };
int32_t g_redSplitWeaponQuarterLeftOffsetX = 12;
int32_t g_redSplitWeaponQuarterRightOffsetX = 12;
int32_t g_redSplitWeaponQuarterOffsetY = 10;
int32_t g_redSplitWeaponQuarterScalePercent = 50;
int32_t g_redSplitWeaponWheelQuarterScalePercent = 75;
int32_t g_redSplitWeaponPerWeaponQuarterOffsetX[MAX_WEAPONS] = { 0, 0, 1, 0, 0, 22, -8, -8, -6, 3, 7 };
int32_t g_redSplitWeaponPerWeaponQuarterOffsetY[MAX_WEAPONS] = { 0, -3, -3, -3, -5, 6, -1, -1, 10, -7, -2 };
int32_t g_redSplitWeaponPerWeaponOffsetX[MAX_WEAPONS] = { 0, 0, 0, 0, 0, 0, -62, -2, 40, 37, 13 };
int32_t g_redSplitWeaponPerWeaponOffsetY[MAX_WEAPONS] = { 0, 0, -2, -4, -10, -8, -28, -28, 14, -32, -14 };
int32_t g_redSplitWeaponFlashWideOffsetX = 15;
int32_t g_redSplitWeaponFlashWideOffsetY = -16;
int32_t g_redSplitWeaponPerWeaponFlashWideOffsetX[MAX_WEAPONS] = { 15, 13, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15 };
int32_t g_redSplitWeaponPerWeaponFlashWideOffsetY[MAX_WEAPONS] = { -16, -15, -16, -12, -16, -16, -16, -16, -16, -16, -16, -16, -16, -16, -16, -16, -16 };

// DN64 draws Dum Dums, explosive shells and heat-seeking missiles with the pistol, shotgun and missile
// launcher art. Each layer of a weapon has its own id: the weapon slot, or the slot shifted left by 1
// to 3. This gives the id of the same layer with the normal ammo, so every per-weapon table here
// serves both ammo types. The expander keeps its own entries: it has its own tuning.
int32_t RedSplit_WeaponTuningID(int32_t const id)
{
    if (!REALITY || id <= 0)
        return id;

    for (int32_t shift = 0; shift <= 3; ++shift)
    {
        if (id == (BOWLINGBALL_WEAPON << shift))
            return PISTOL_WEAPON << shift;
        if (id == (MOTORCYCLE_WEAPON << shift))
            return SHOTGUN_WEAPON << shift;
        if (id == (BOAT_WEAPON << shift))
            return RPG_WEAPON << shift;
    }

    return id;
}
int32_t g_redSplitWeaponFlashWideTopOffsetX = 0;
int32_t g_redSplitWeaponFlashWideTopOffsetY = 0;
int32_t g_redSplitWeaponFlashWideBottomOffsetX = 0;
int32_t g_redSplitWeaponFlashWideBottomOffsetY = 0;
int32_t g_redSplitWeaponFlashQuarterLeftOffsetX = 12;
int32_t g_redSplitWeaponFlashQuarterRightOffsetX = 12;
int32_t g_redSplitWeaponFlashDualLeftOffsetX = 34;
int32_t g_redSplitWeaponFlashDualRightOffsetX = 3;
int32_t g_redSplitWeaponDualLeftWeaponOffsetX = 8;
int32_t g_redSplitWeaponFlashPistolOffsetX = 0;
int32_t g_redSplitWeaponFlashPistolOffsetY = 0;
int32_t g_redSplitWeaponAlienGlowOffsetX[MAX_WEAPONS] = { 0, 0, 0, 0, 0, 0, 87, 1 };
int32_t g_redSplitWeaponAlienGlowOffsetY = -26;
int32_t g_redSplitWeaponAlienGlowSpreadPercent = 100;
int32_t g_redSplitWeaponAlienGlowSmall1OffsetX = 0;
int32_t g_redSplitWeaponAlienGlowSmall1OffsetY = 6;
int32_t g_redSplitWeaponAlienGlowSmall2OffsetX = -2;
int32_t g_redSplitWeaponAlienGlowSmall2OffsetY = 16;
int32_t g_redSplitWeaponMissileRightOffsetX = 1;
int32_t g_redSplitWeaponMissileRightOffsetY = -62;
int32_t g_redSplitWeaponMissileQuarterRightOffsetX = 73;
int32_t g_redSplitWeaponMissileQuarterRightOffsetY = -62;
int32_t g_redSplitWeaponMissileRocketOffsetX = -10;
int32_t g_redSplitWeaponMissileRocketOffsetY = -34;
int32_t g_redSplitWeaponMissileQuarterRocketOffsetX = 45;
int32_t g_redSplitWeaponMissileQuarterRocketOffsetY = -36;
int32_t g_redSplitWeaponMissileFlashOffsetX = 0;
int32_t g_redSplitWeaponMissileFlashOffsetY = -7;
int32_t g_redSplitWeaponMissileQuarterFlashOffsetX = 33;
int32_t g_redSplitWeaponMissileQuarterFlashOffsetY = -7;
int32_t g_redSplitWeaponTripLeftOffsetX = 0;
int32_t g_redSplitWeaponTripLeftOffsetY = 14;
int32_t g_redSplitWeaponTripRightOffsetX = 0;
int32_t g_redSplitWeaponTripRightOffsetY = 14;
int32_t g_redSplitWeaponTripMineScalePercent = 103;
int32_t g_redSplitWeaponTripQuarterLeftOffsetX = -97;
int32_t g_redSplitWeaponTripQuarterLeftOffsetY = 14;
int32_t g_redSplitWeaponTripQuarterRightOffsetX = 97;
int32_t g_redSplitWeaponTripQuarterRightOffsetY = 14;
int32_t g_redSplitWeaponTripQuarterMineScalePercent = 103;
int32_t g_redSplitWeaponKickArmedOffsetX = 40;
int32_t g_redSplitWeaponKickUnarmedOffsetX = -10;
int32_t g_redSplitWeaponAnchor = 1;

void RedSplit_ClearPlayerQuakes(void)
{
    Bmemset(g_redSplitPlayerQuakeTime, 0, sizeof(g_redSplitPlayerQuakeTime));
}

void RedSplit_SetPlayerQuake(int32_t const playerNum, int32_t const duration)
{
    if ((unsigned)playerNum >= MAXPLAYERS || duration <= 0)
        return;

    g_redSplitPlayerQuakeTime[playerNum] = max<int32_t>(g_redSplitPlayerQuakeTime[playerNum], duration);
}

void RedSplit_SetAllPlayerQuakes(int32_t const duration)
{
    g_earthquakeTime = max<int32_t>(g_earthquakeTime, duration);

    if (g_fakeMultiMode < 2 || duration <= 0)
        return;

    for (int32_t playerNum = 0, playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4); playerNum < playerCount; ++playerNum)
        RedSplit_SetPlayerQuake(playerNum, duration);
}

void RedSplit_SetPlayerQuakeFromSprite(int32_t const spriteNum, int32_t const duration)
{
    g_earthquakeTime = max<int32_t>(g_earthquakeTime, duration);

    if (g_fakeMultiMode < 2 || duration <= 0)
        return;

    if ((unsigned)spriteNum >= MAXSPRITES)
    {
        RedSplit_SetAllPlayerQuakes(duration);
        return;
    }

    static int32_t const quakeNearDistance = 8192;
    static int32_t const quakeFallbackDistance = 16384;
    int32_t nearestPlayer = -1;
    int32_t nearestDistance = INT32_MAX;
    int32_t const playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4);

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        DukePlayer_t const * const ps = g_player[playerNum].ps;
        if (ps == nullptr)
            continue;

        int32_t const distance = FindDistance3D(ps->pos.x - sprite[spriteNum].x, ps->pos.y - sprite[spriteNum].y, ps->pos.z - sprite[spriteNum].z);

        if (distance < nearestDistance)
        {
            nearestDistance = distance;
            nearestPlayer = playerNum;
        }

        if (distance <= quakeNearDistance)
            RedSplit_SetPlayerQuake(playerNum, duration);
    }

    if (nearestPlayer >= 0 && nearestDistance <= quakeFallbackDistance)
        RedSplit_SetPlayerQuake(nearestPlayer, duration);
}

static int32_t RedSplit_IsActivePlayerSprite(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS)
        return 0;

    DukePlayer_t const * const ps = g_player[playerNum].ps;
    if (ps == nullptr || (unsigned)ps->i >= MAXSPRITES)
        return 0;

    spritetype const * const pSprite = &sprite[ps->i];
    return ps->dead_flag == 0 && pSprite->statnum != MAXSTATUS && pSprite->picnum == APLAYER && pSprite->extra > 0;
}

static int32_t RedSplit_SpawnPlayersStillOverlapping(void)
{
    int32_t const playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4);

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        if (!RedSplit_IsActivePlayerSprite(playerNum))
            continue;

        DukePlayer_t const * const ps = g_player[playerNum].ps;

        for (int32_t otherPlayer = playerNum + 1; otherPlayer < playerCount; ++otherPlayer)
        {
            if (!RedSplit_IsActivePlayerSprite(otherPlayer))
                continue;

            DukePlayer_t const * const otherPs = g_player[otherPlayer].ps;
            if (klabs(ps->pos.z - otherPs->pos.z) < PHEIGHT && FindDistance2D(ps->pos.x - otherPs->pos.x, ps->pos.y - otherPs->pos.y) < 768)
                return 1;
        }
    }

    return 0;
}

static void RedSplit_ApplySpawnPlayerClipGrace(void)
{
    int32_t const playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4);

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        if (!RedSplit_IsActivePlayerSprite(playerNum))
            continue;

        spritetype * const pSprite = &sprite[g_player[playerNum].ps->i];

        if (g_redSplitSpawnPlayerClipActive)
            pSprite->cstat &= ~CSTAT_SPRITE_BLOCK;
        else if ((pSprite->cstat & CSTAT_SPRITE_INVISIBLE) == 0)
            pSprite->cstat |= CSTAT_SPRITE_BLOCK | CSTAT_SPRITE_BLOCK_HITSCAN;
    }
}

void RedSplit_BeginSpawnPlayerClipGrace(void)
{
    if (g_fakeMultiMode < 2)
        return;

    g_redSplitSpawnPlayerClipActive = 1;
    g_redSplitSpawnPlayerClipTimer = GAMETICSPERSEC * 2;
    RedSplit_ApplySpawnPlayerClipGrace();
}

void RedSplit_UpdateSpawnPlayerClipGrace(void)
{
    if (g_fakeMultiMode < 2)
    {
        if (g_redSplitSpawnPlayerClipActive)
        {
            g_redSplitSpawnPlayerClipActive = 0;
            RedSplit_ApplySpawnPlayerClipGrace();
        }
        g_redSplitSpawnPlayerClipActive = 0;
        g_redSplitSpawnPlayerClipTimer = 0;
        return;
    }

    if (g_redSplitSpawnPlayerClipTimer > 0)
        --g_redSplitSpawnPlayerClipTimer;

    if (g_redSplitSpawnPlayerClipActive && g_redSplitSpawnPlayerClipTimer <= 0 && !RedSplit_SpawnPlayersStillOverlapping())
        g_redSplitSpawnPlayerClipActive = 0;

    RedSplit_ApplySpawnPlayerClipGrace();
}

enum RedSplitExtraMenuPage_t
{
    REDSPLIT_EXTRA_MENU_MAIN,
    REDSPLIT_EXTRA_MENU_PLAYER,
    REDSPLIT_EXTRA_MENU_CONTROLLER,
};

static char const * const RedSplitColorNames[] = { "Auto", "Blue", "Red", "Green", "Gray", "Dark Gray", "Dark Green", "Brown", "Dark Blue", "Bright Red", "Yellow" };
static int32_t const RedSplitColorValues[] = { 0, 9, 10, 11, 12, 13, 14, 15, 16, 21, 23 };
static char const * const RedSplitViewCenteringNames[] = { "Off", "Slow", "Med", "Fast" };

static int32_t g_redSplitHudTuningOpen = 0;
static int32_t g_redSplitHudTuningSelection = 0;
static int32_t g_redSplitWeaponTuningOpen = 0;
static int32_t g_redSplitWeaponTuningSelection = 0;
static int32_t g_redSplitDebugScreenType = 0;
static int32_t g_redSplitWeaponDebugWeapon = PISTOL_WEAPON;
static int32_t *g_redSplitWeaponDebugOffsetX = &g_redSplitWeaponPerWeaponOffsetX[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugOffsetY = &g_redSplitWeaponPerWeaponOffsetY[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugWideOffsetX = &g_redSplitWeaponPerWeaponWideOffsetX[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugWideScalePercent = &g_redSplitWeaponPerWeaponWideScalePercent[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugFlashWideOffsetX = &g_redSplitWeaponPerWeaponFlashWideOffsetX[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugFlashWideOffsetY = &g_redSplitWeaponPerWeaponFlashWideOffsetY[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugAlienGlowOffsetX = &g_redSplitWeaponAlienGlowOffsetX[PISTOL_WEAPON];
static int32_t *g_redSplitWeaponDebugMissileRightOffsetX = &g_redSplitWeaponMissileRightOffsetX;
static int32_t *g_redSplitWeaponDebugMissileRightOffsetY = &g_redSplitWeaponMissileRightOffsetY;
static int32_t *g_redSplitWeaponDebugMissileRocketOffsetX = &g_redSplitWeaponMissileRocketOffsetX;
static int32_t *g_redSplitWeaponDebugMissileRocketOffsetY = &g_redSplitWeaponMissileRocketOffsetY;
static int32_t *g_redSplitWeaponDebugMissileFlashOffsetX = &g_redSplitWeaponMissileFlashOffsetX;
static int32_t *g_redSplitWeaponDebugMissileFlashOffsetY = &g_redSplitWeaponMissileFlashOffsetY;
static int32_t *g_redSplitWeaponDebugTripLeftOffsetX = &g_redSplitWeaponTripLeftOffsetX;
static int32_t *g_redSplitWeaponDebugTripLeftOffsetY = &g_redSplitWeaponTripLeftOffsetY;
static int32_t *g_redSplitWeaponDebugTripRightOffsetX = &g_redSplitWeaponTripRightOffsetX;
static int32_t *g_redSplitWeaponDebugTripRightOffsetY = &g_redSplitWeaponTripRightOffsetY;
static int32_t *g_redSplitWeaponDebugTripMineScalePercent = &g_redSplitWeaponTripMineScalePercent;

static int32_t RedSplit_VisibleWeaponDebugMax(void)
{
    if (REALITY)
        return clamp<int32_t>(max<int32_t>(GROW_WEAPON, HANDREMOTE_WEAPON), 0, MAX_WEAPONS - 1);

    return MAX_WEAPONS - 1;
}

static int32_t g_redSplitHudHealthIconTile = 3;
static int32_t g_redSplitHudHealthIconX = -48;
static int32_t g_redSplitHudHealthIconY = 87;
static int32_t g_redSplitHudHealthIconScale = 58;
static int32_t g_redSplitHudHealthTextX = -31;
static int32_t g_redSplitHudHealthTextY = 88;
static int32_t g_redSplitHudHealthTextScale = 66;
static int32_t g_redSplitHudArmorIconX = 20;
static int32_t g_redSplitHudArmorIconY = 85;
static int32_t g_redSplitHudArmorIconScale = 45;
static int32_t g_redSplitHudArmorTextX = 35;
static int32_t g_redSplitHudArmorTextY = 88;
static int32_t g_redSplitHudArmorTextScale = 66;
static int32_t g_redSplitHudAmmoIconX = 327;
static int32_t g_redSplitHudAmmoIconY = 86;
static int32_t g_redSplitHudAmmoIconScale = 54;
static int32_t g_redSplitHudAmmoTextX = 367;
static int32_t g_redSplitHudAmmoTextY = 88;
static int32_t g_redSplitHudAmmoTextScale = 66;
static int32_t g_redSplitHudAccessIconX = 345;
static int32_t g_redSplitHudAccessIconY = 68;
static int32_t g_redSplitHudAccessIconScale = 45;
static int32_t g_redSplitHudInventoryIconX = 82;
static int32_t g_redSplitHudInventoryIconY = 98;
static int32_t g_redSplitHudInventoryIconScale = 36;
static int32_t g_redSplitHudInventoryTextX = 104;
static int32_t g_redSplitHudInventoryTextY = 94;
static int32_t g_redSplitHudInventoryTextScale = 60;
static int32_t g_redSplitHudInventoryTextSpacing = 3;
static int32_t g_redSplitHudInventoryStateX = 106;
static int32_t g_redSplitHudInventoryStateY = 87;
static int32_t g_redSplitHudInventoryStateScale = 60;
static int32_t g_redSplitExtraMenuBgOpacity = 75;
static int32_t g_redSplitHudGlobalX = 0;
static int32_t g_redSplitHudGlobalY = 0;
static int32_t g_redSplitHudGlobalScale = 100;
static int32_t g_redSplitHudTextSpacing = 0;

static int32_t g_redSplitHudQuarterHealthIconX = -47;
static int32_t g_redSplitHudQuarterHealthIconY = 88;
static int32_t g_redSplitHudQuarterHealthIconScale = 110;
static int32_t g_redSplitHudQuarterHealthTextX = -19;
static int32_t g_redSplitHudQuarterHealthTextY = 89;
static int32_t g_redSplitHudQuarterHealthTextScale = 120;
static int32_t g_redSplitHudQuarterArmorIconX = 40;
static int32_t g_redSplitHudQuarterArmorIconY = 86;
static int32_t g_redSplitHudQuarterArmorIconScale = 91;
static int32_t g_redSplitHudQuarterArmorTextX = 67;
static int32_t g_redSplitHudQuarterArmorTextY = 89;
static int32_t g_redSplitHudQuarterArmorTextScale = 120;
static int32_t g_redSplitHudQuarterAmmoIconX = 301;
static int32_t g_redSplitHudQuarterAmmoIconY = 86;
static int32_t g_redSplitHudQuarterAmmoIconScale = 96;
static int32_t g_redSplitHudQuarterAmmoTextX = 364;
static int32_t g_redSplitHudQuarterAmmoTextY = 89;
static int32_t g_redSplitHudQuarterAmmoTextScale = 110;
static int32_t g_redSplitHudQuarterAccessIconX = 332;
static int32_t g_redSplitHudQuarterAccessIconY = 75;
static int32_t g_redSplitHudQuarterAccessIconScale = 74;
static int32_t g_redSplitHudQuarterInventoryIconX = 124;
static int32_t g_redSplitHudQuarterInventoryIconY = 96;
static int32_t g_redSplitHudQuarterInventoryIconScale = 72;
static int32_t g_redSplitHudQuarterInventoryTextX = 158;
static int32_t g_redSplitHudQuarterInventoryTextY = 93;
static int32_t g_redSplitHudQuarterInventoryTextScale = 120;
static int32_t g_redSplitHudQuarterInventoryTextSpacing = 4;
static int32_t g_redSplitHudQuarterInventoryStateX = 158;
static int32_t g_redSplitHudQuarterInventoryStateY = 87;
static int32_t g_redSplitHudQuarterInventoryStateScale = 123;
static int32_t g_redSplitHudQuarterGlobalX = 0;
static int32_t g_redSplitHudQuarterGlobalY = 0;
static int32_t g_redSplitHudQuarterGlobalScale = 100;
static int32_t g_redSplitHudQuarterDrawScale = 180;
static int32_t g_redSplitHudQuarterTextSpacing = 0;

void RedSplit_SuppressGameplayFireBriefly(void)
{
    if (!REALITY)
        return;

    g_redSplitSuppressGameplayFireFrames = 4;
    CONTROL_ClearButton(gamefunc_Fire);
    g_mouseClickState = MOUSE_IDLE;
}

static int32_t *g_redSplitHudDebugHealthIconX = &g_redSplitHudHealthIconX;
static int32_t *g_redSplitHudDebugHealthIconY = &g_redSplitHudHealthIconY;
static int32_t *g_redSplitHudDebugHealthIconScale = &g_redSplitHudHealthIconScale;
static int32_t *g_redSplitHudDebugHealthTextX = &g_redSplitHudHealthTextX;
static int32_t *g_redSplitHudDebugHealthTextY = &g_redSplitHudHealthTextY;
static int32_t *g_redSplitHudDebugHealthTextScale = &g_redSplitHudHealthTextScale;
static int32_t *g_redSplitHudDebugArmorIconX = &g_redSplitHudArmorIconX;
static int32_t *g_redSplitHudDebugArmorIconY = &g_redSplitHudArmorIconY;
static int32_t *g_redSplitHudDebugArmorIconScale = &g_redSplitHudArmorIconScale;
static int32_t *g_redSplitHudDebugArmorTextX = &g_redSplitHudArmorTextX;
static int32_t *g_redSplitHudDebugArmorTextY = &g_redSplitHudArmorTextY;
static int32_t *g_redSplitHudDebugArmorTextScale = &g_redSplitHudArmorTextScale;
static int32_t *g_redSplitHudDebugAmmoIconX = &g_redSplitHudAmmoIconX;
static int32_t *g_redSplitHudDebugAmmoIconY = &g_redSplitHudAmmoIconY;
static int32_t *g_redSplitHudDebugAmmoIconScale = &g_redSplitHudAmmoIconScale;
static int32_t *g_redSplitHudDebugAmmoTextX = &g_redSplitHudAmmoTextX;
static int32_t *g_redSplitHudDebugAmmoTextY = &g_redSplitHudAmmoTextY;
static int32_t *g_redSplitHudDebugAmmoTextScale = &g_redSplitHudAmmoTextScale;
static int32_t *g_redSplitHudDebugAccessIconX = &g_redSplitHudAccessIconX;
static int32_t *g_redSplitHudDebugAccessIconY = &g_redSplitHudAccessIconY;
static int32_t *g_redSplitHudDebugAccessIconScale = &g_redSplitHudAccessIconScale;
static int32_t *g_redSplitHudDebugInventoryIconX = &g_redSplitHudInventoryIconX;
static int32_t *g_redSplitHudDebugInventoryIconY = &g_redSplitHudInventoryIconY;
static int32_t *g_redSplitHudDebugInventoryIconScale = &g_redSplitHudInventoryIconScale;
static int32_t *g_redSplitHudDebugInventoryTextX = &g_redSplitHudInventoryTextX;
static int32_t *g_redSplitHudDebugInventoryTextY = &g_redSplitHudInventoryTextY;
static int32_t *g_redSplitHudDebugInventoryTextScale = &g_redSplitHudInventoryTextScale;
static int32_t *g_redSplitHudDebugInventoryTextSpacing = &g_redSplitHudInventoryTextSpacing;
static int32_t *g_redSplitHudDebugInventoryStateX = &g_redSplitHudInventoryStateX;
static int32_t *g_redSplitHudDebugInventoryStateY = &g_redSplitHudInventoryStateY;
static int32_t *g_redSplitHudDebugInventoryStateScale = &g_redSplitHudInventoryStateScale;
static int32_t *g_redSplitHudDebugGlobalX = &g_redSplitHudGlobalX;
static int32_t *g_redSplitHudDebugGlobalY = &g_redSplitHudGlobalY;
static int32_t *g_redSplitHudDebugGlobalScale = &g_redSplitHudGlobalScale;
static int32_t *g_redSplitHudDebugTextSpacing = &g_redSplitHudTextSpacing;

static int32_t const g_redSplitHudHealthIconTiles[] = { FIRSTAID, FIRSTAID_ICON, SIXPAK, COLA, ATOMICHEALTH };

struct RedSplitHudTuningParam_t
{
    char const *name;
    int32_t *value;
    int32_t minValue;
    int32_t maxValue;
};

static RedSplitHudTuningParam_t g_redSplitHudTuningParams[] = {
    { "Screen 0=1/2 1=1/4", &g_redSplitDebugScreenType, 0, 1 },
    { "Health icon tile", &g_redSplitHudHealthIconTile, 0, (int32_t)ARRAY_SIZE(g_redSplitHudHealthIconTiles) - 1 },
    { "Health icon X", g_redSplitHudDebugHealthIconX, -220, 560 },
    { "Health icon Y", g_redSplitHudDebugHealthIconY, -40, 140 },
    { "Health icon scale", g_redSplitHudDebugHealthIconScale, 1, 400 },
    { "Health text X", g_redSplitHudDebugHealthTextX, -220, 560 },
    { "Health text Y", g_redSplitHudDebugHealthTextY, -40, 140 },
    { "Health text scale", g_redSplitHudDebugHealthTextScale, 1, 400 },
    { "Armor icon X", g_redSplitHudDebugArmorIconX, -220, 560 },
    { "Armor icon Y", g_redSplitHudDebugArmorIconY, -40, 140 },
    { "Armor icon scale", g_redSplitHudDebugArmorIconScale, 1, 400 },
    { "Armor text X", g_redSplitHudDebugArmorTextX, -220, 560 },
    { "Armor text Y", g_redSplitHudDebugArmorTextY, -40, 140 },
    { "Armor text scale", g_redSplitHudDebugArmorTextScale, 1, 400 },
    { "Ammo icon X", g_redSplitHudDebugAmmoIconX, -220, 560 },
    { "Ammo icon Y", g_redSplitHudDebugAmmoIconY, -40, 140 },
    { "Ammo icon scale", g_redSplitHudDebugAmmoIconScale, 1, 400 },
    { "Ammo text X", g_redSplitHudDebugAmmoTextX, -220, 560 },
    { "Ammo text Y", g_redSplitHudDebugAmmoTextY, -40, 140 },
    { "Ammo text scale", g_redSplitHudDebugAmmoTextScale, 1, 400 },
    { "Access icon X", g_redSplitHudDebugAccessIconX, -220, 560 },
    { "Access icon Y", g_redSplitHudDebugAccessIconY, -40, 140 },
    { "Access icon scale", g_redSplitHudDebugAccessIconScale, 1, 400 },
    { "Item icon X", g_redSplitHudDebugInventoryIconX, -220, 560 },
    { "Item icon Y", g_redSplitHudDebugInventoryIconY, -40, 140 },
    { "Item icon scale", g_redSplitHudDebugInventoryIconScale, 1, 400 },
    { "Item amount X", g_redSplitHudDebugInventoryTextX, -220, 560 },
    { "Item amount Y", g_redSplitHudDebugInventoryTextY, -40, 140 },
    { "Item amount scale", g_redSplitHudDebugInventoryTextScale, 1, 400 },
    { "Item amount spacing", g_redSplitHudDebugInventoryTextSpacing, 1, 16 },
    { "Item state X", g_redSplitHudDebugInventoryStateX, -220, 560 },
    { "Item state Y", g_redSplitHudDebugInventoryStateY, -40, 140 },
    { "Item state scale", g_redSplitHudDebugInventoryStateScale, 1, 400 },
    { "HUD all X", g_redSplitHudDebugGlobalX, -220, 220 },
    { "HUD all Y", g_redSplitHudDebugGlobalY, -120, 120 },
    { "HUD all scale", g_redSplitHudDebugGlobalScale, 50, 400 },
    { "HUD text spacing", g_redSplitHudDebugTextSpacing, -8, 20 },
    { "HUD 1/4 draw scale", &g_redSplitHudQuarterDrawScale, 50, 400 },
    { "Extra bg opacity", &g_redSplitExtraMenuBgOpacity, 0, 100 },
};

static RedSplitHudTuningParam_t g_redSplitWeaponTuningParams[] = {
    { "Screen 0=1/2 1=1/4", &g_redSplitDebugScreenType, 0, 1 },
    { "Weapon", &g_redSplitWeaponDebugWeapon, 0, MAX_WEAPONS - 1 },
    { "Weapon X", g_redSplitWeaponDebugOffsetX, -220, 220 },
    { "Weapon Y", g_redSplitWeaponDebugOffsetY, -160, 180 },
    { "Wide X", g_redSplitWeaponDebugWideOffsetX, -180, 180 },
    { "Wide top Y", &g_redSplitWeaponWideTopOffsetY, -120, 160 },
    { "Wide scale", g_redSplitWeaponDebugWideScalePercent, 20, 140 },
    { "Quarter left X", &g_redSplitWeaponQuarterLeftOffsetX, -180, 180 },
    { "Quarter right X", &g_redSplitWeaponQuarterRightOffsetX, -180, 180 },
    { "Quarter Y", &g_redSplitWeaponQuarterOffsetY, -120, 160 },
    { "Quarter scale", &g_redSplitWeaponQuarterScalePercent, 20, 140 },
    { "Flash wide X", g_redSplitWeaponDebugFlashWideOffsetX, -180, 180 },
    { "Flash wide Y", g_redSplitWeaponDebugFlashWideOffsetY, -120, 160 },
    { "Flash wide top X", &g_redSplitWeaponFlashWideTopOffsetX, -180, 180 },
    { "Flash wide top Y", &g_redSplitWeaponFlashWideTopOffsetY, -120, 160 },
    { "Flash wide bottom X", &g_redSplitWeaponFlashWideBottomOffsetX, -180, 180 },
    { "Flash wide bottom Y", &g_redSplitWeaponFlashWideBottomOffsetY, -120, 160 },
    { "Flash quarter left X", &g_redSplitWeaponFlashQuarterLeftOffsetX, -180, 180 },
    { "Flash quarter right X", &g_redSplitWeaponFlashQuarterRightOffsetX, -180, 180 },
    { "Flash dual left X", &g_redSplitWeaponFlashDualLeftOffsetX, -180, 180 },
    { "Flash dual right X", &g_redSplitWeaponFlashDualRightOffsetX, -180, 180 },
    { "Flash pistol X", &g_redSplitWeaponFlashPistolOffsetX, -180, 180 },
    { "Flash pistol Y", &g_redSplitWeaponFlashPistolOffsetY, -120, 160 },
    { "Alien glow X", g_redSplitWeaponDebugAlienGlowOffsetX, -180, 180 },
    { "Alien glow Y", &g_redSplitWeaponAlienGlowOffsetY, -120, 160 },
    { "Alien glow spread", &g_redSplitWeaponAlienGlowSpreadPercent, 25, 250 },
    { "Alien glow S1 X", &g_redSplitWeaponAlienGlowSmall1OffsetX, -180, 180 },
    { "Alien glow S1 Y", &g_redSplitWeaponAlienGlowSmall1OffsetY, -120, 160 },
    { "Alien glow S2 X", &g_redSplitWeaponAlienGlowSmall2OffsetX, -180, 180 },
    { "Alien glow S2 Y", &g_redSplitWeaponAlienGlowSmall2OffsetY, -120, 160 },
    { "Missile right X", g_redSplitWeaponDebugMissileRightOffsetX, -180, 180 },
    { "Missile right Y", g_redSplitWeaponDebugMissileRightOffsetY, -120, 160 },
    { "Missile rocket X", g_redSplitWeaponDebugMissileRocketOffsetX, -180, 180 },
    { "Missile rocket Y", g_redSplitWeaponDebugMissileRocketOffsetY, -120, 160 },
    { "Missile flash X", g_redSplitWeaponDebugMissileFlashOffsetX, -180, 180 },
    { "Missile flash Y", g_redSplitWeaponDebugMissileFlashOffsetY, -120, 160 },
    { "Trip left X", g_redSplitWeaponDebugTripLeftOffsetX, -180, 180 },
    { "Trip left Y", g_redSplitWeaponDebugTripLeftOffsetY, -120, 160 },
    { "Trip right X", g_redSplitWeaponDebugTripRightOffsetX, -180, 180 },
    { "Trip right Y", g_redSplitWeaponDebugTripRightOffsetY, -120, 160 },
    { "Trip mine scale", g_redSplitWeaponDebugTripMineScalePercent, 20, 180 },
    { "Dual left weapon X", &g_redSplitWeaponDualLeftWeaponOffsetX, -180, 180 },
    { "Kick armed X", &g_redSplitWeaponKickArmedOffsetX, -180, 180 },
    { "Kick unarmed X", &g_redSplitWeaponKickUnarmedOffsetX, -180, 180 },
    { "Anchor 0L 1S 2R", &g_redSplitWeaponAnchor, 0, 2 },
    { "Wheel 1/4 scale", &g_redSplitWeaponWheelQuarterScalePercent, 20, 200 },
};

void RedSplit_OpenExtraMenu(int32_t const playerNum)
{
    if (playerNum < 0 || playerNum >= MAXPLAYERS)
        return;

    g_redSplitExtraMenuPlayer = playerNum;
    g_redSplitExtraMenuOpen[playerNum] = 1;
    g_redSplitExtraMenuPages[playerNum] = REDSPLIT_EXTRA_MENU_MAIN;
    g_redSplitExtraMenuSelections[playerNum] = 0;
    g_redSplitExtraMenuPage = g_redSplitExtraMenuPages[playerNum];
    g_redSplitExtraMenuSelection = g_redSplitExtraMenuSelections[playerNum];
    S_MenuSound();
}

void RedSplit_CloseExtraMenuForPlayer(int32_t const playerNum)
{
    if (playerNum < 0 || playerNum >= MAXPLAYERS)
        return;

    g_redSplitExtraMenuOpen[playerNum] = 0;
    g_redSplitExtraMenuPages[playerNum] = REDSPLIT_EXTRA_MENU_MAIN;
    g_redSplitExtraMenuSelections[playerNum] = 0;

    if (g_redSplitExtraMenuPlayer == playerNum)
    {
        g_redSplitExtraMenuPlayer = -1;
        g_redSplitExtraMenuPage = REDSPLIT_EXTRA_MENU_MAIN;
        g_redSplitExtraMenuSelection = 0;
    }
}

void RedSplit_CloseExtraMenu(void)
{
    Bmemset(g_redSplitExtraMenuOpen, 0, sizeof(g_redSplitExtraMenuOpen));
    Bmemset(g_redSplitExtraMenuPages, 0, sizeof(g_redSplitExtraMenuPages));
    Bmemset(g_redSplitExtraMenuSelections, 0, sizeof(g_redSplitExtraMenuSelections));
    g_redSplitExtraMenuPlayer = -1;
    g_redSplitExtraMenuPage = REDSPLIT_EXTRA_MENU_MAIN;
    g_redSplitExtraMenuSelection = 0;
}

int32_t RedSplit_IsExtraMenuOpenForPlayer(int32_t const playerNum)
{
    return playerNum >= 0 && playerNum < MAXPLAYERS && g_redSplitExtraMenuOpen[playerNum];
}

static void RedSplit_OpenSharedPauseMenu(MenuID_t const menuId, int32_t const playerNum)
{
    RedSplit_CloseExtraMenu();
    g_redSplitExtraMenuPlayer = playerNum;
    S_PauseSounds(true);
    Menu_Open(myconnectindex);

    if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
        ready2send = 0;

    Menu_Change(menuId);
    screenpeek = myconnectindex;
    Menu_SuppressPauseMenuInputBriefly((playerNum >= 0 && playerNum < MAXPLAYERS) ? g_redSplitPlayerInput[playerNum] : RN_SPLIT_INPUT_KBM);
    S_MenuSound();
}

void RedSplit_OpenPauseMenuFromExtra(int32_t const playerNum)
{
    RedSplit_OpenSharedPauseMenu(MENU_MAIN_INGAME, playerNum);
}

static int32_t RedSplit_ExtraMenuMaxSelection(int32_t const page)
{
    switch (page)
    {
    case REDSPLIT_EXTRA_MENU_PLAYER:
        return 2;
    case REDSPLIT_EXTRA_MENU_CONTROLLER:
        return 3;
    default:
        return 3;
    }
}

void RedSplit_MoveExtraMenuSelection(int32_t const playerNum, int32_t const direction)
{
    if (!RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        return;

    int32_t const maxSelection = RedSplit_ExtraMenuMaxSelection(g_redSplitExtraMenuPages[playerNum]);
    int32_t const oldSelection = g_redSplitExtraMenuSelections[playerNum];
    g_redSplitExtraMenuSelections[playerNum] = clamp(g_redSplitExtraMenuSelections[playerNum] + direction, 0, maxSelection);
    g_redSplitExtraMenuPlayer = playerNum;
    g_redSplitExtraMenuPage = g_redSplitExtraMenuPages[playerNum];
    g_redSplitExtraMenuSelection = g_redSplitExtraMenuSelections[playerNum];
    if (g_redSplitExtraMenuSelections[playerNum] != oldSelection)
        S_MenuSound();
}

static int32_t RedSplit_CurrentColorIndex(int32_t const playerNum)
{
    int32_t const currentColor = g_player[playerNum].pcolor;
    for (int32_t i = 0; i < (int32_t)ARRAY_SIZE(RedSplitColorValues); ++i)
        if (RedSplitColorValues[i] == currentColor)
            return i;

    return 0;
}

static void RedSplit_SetPlayerColor(int32_t const playerNum, int32_t const colorIndex)
{
    if ((unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return;

    int32_t const color = RedSplitColorValues[clamp(colorIndex, 0, (int32_t)ARRAY_SIZE(RedSplitColorValues) - 1)];
    g_player[playerNum].pcolor = color;
    g_player[playerNum].ps->palookup = color;

    // Player 1's colour is also the game's own setting, the one Player Setup edits and the config saves.
    if (playerNum == 0)
        ud.color = color;

    if ((unsigned)g_player[playerNum].ps->i < MAXSPRITES && sprite[g_player[playerNum].ps->i].picnum == APLAYER && sprite[g_player[playerNum].ps->i].pal != 1)
        sprite[g_player[playerNum].ps->i].pal = color;
}

void RedSplit_ChangeExtraMenuOption(int32_t const playerNum, int32_t const direction)
{
    if (!RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        return;

    int32_t const page = g_redSplitExtraMenuPages[playerNum];
    int32_t const selection = g_redSplitExtraMenuSelections[playerNum];
    g_redSplitExtraMenuPlayer = playerNum;
    g_redSplitExtraMenuPage = page;
    g_redSplitExtraMenuSelection = selection;

    // What changed is saved right away as this player number's default (CONFIG_WriteRedSplitPlayerOptions).
    uint32_t changedOptions = 0;

    switch (page)
    {
    case REDSPLIT_EXTRA_MENU_PLAYER:
        switch (selection)
        {
        case 0:
        {
            int32_t const colorIndex = (RedSplit_CurrentColorIndex(playerNum) + direction + ARRAY_SIZE(RedSplitColorValues)) % ARRAY_SIZE(RedSplitColorValues);
            RedSplit_SetPlayerColor(playerNum, colorIndex);
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_COLOR);
            break;
        }
        case 1:
            RedSplit_SetAutoRun(playerNum, !RedSplit_GetAutoRun(playerNum));
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_AUTO_RUN);
            break;
        case 2:
            g_player[playerNum].ps->weaponswitch ^= 1;
            if (playerNum == 0)
                ud.weaponswitch = (ud.weaponswitch & ~(1 | 4)) | (g_player[0].ps->weaponswitch & 1);
            else
                g_redSplitWeaponSwitchSet[playerNum] = 1;
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_EQUIP_PICKUPS);
            break;
        }
        break;
    case REDSPLIT_EXTRA_MENU_CONTROLLER:
        switch (selection)
        {
        case 0:
            g_redSplitLookSensitivityX[playerNum] = clamp(g_redSplitLookSensitivityX[playerNum] + direction, 1, 10);
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_X);
            break;
        case 1:
            g_redSplitLookSensitivityY[playerNum] = clamp(g_redSplitLookSensitivityY[playerNum] + direction, 1, 10);
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_Y);
            break;
        case 2:
            g_redSplitInvertAim[playerNum] = !g_redSplitInvertAim[playerNum];
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_INVERT_AIM);
            break;
        case 3:
            g_redSplitViewCentering[playerNum] = (g_redSplitViewCentering[playerNum] + direction + 4) % 4;
            changedOptions = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_VIEW_CENTERING);
            break;
        }
        break;
    }

    CONFIG_WriteRedSplitPlayerOptions(playerNum, changedOptions);
    S_MenuSound();
}

void RedSplit_BackExtraMenu(int32_t const playerNum)
{
    if (!RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        return;

    if (g_redSplitExtraMenuPages[playerNum] == REDSPLIT_EXTRA_MENU_MAIN)
        RedSplit_CloseExtraMenuForPlayer(playerNum);
    else
    {
        g_redSplitExtraMenuPages[playerNum] = REDSPLIT_EXTRA_MENU_MAIN;
        g_redSplitExtraMenuSelections[playerNum] = 0;
        g_redSplitExtraMenuPlayer = playerNum;
        g_redSplitExtraMenuPage = g_redSplitExtraMenuPages[playerNum];
        g_redSplitExtraMenuSelection = g_redSplitExtraMenuSelections[playerNum];
    }

    S_MenuSound();
}

void RedSplit_ActivateExtraMenuSelection(int32_t const playerNum)
{
    if (!RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        return;

    int32_t const page = g_redSplitExtraMenuPages[playerNum];
    int32_t const selection = g_redSplitExtraMenuSelections[playerNum];

    if (page != REDSPLIT_EXTRA_MENU_MAIN)
    {
        RedSplit_ChangeExtraMenuOption(playerNum, 1);
        return;
    }

    g_redSplitExtraMenuPlayer = playerNum;
    g_redSplitExtraMenuPage = page;
    g_redSplitExtraMenuSelection = selection;

    switch (selection)
    {
    case 0:
        RedSplit_OpenSharedPauseMenu(MENU_MAIN_INGAME, playerNum);
        break;
    case 1:
        g_redSplitExtraMenuPages[playerNum] = REDSPLIT_EXTRA_MENU_PLAYER;
        g_redSplitExtraMenuSelections[playerNum] = 0;
        g_redSplitExtraMenuPage = g_redSplitExtraMenuPages[playerNum];
        g_redSplitExtraMenuSelection = g_redSplitExtraMenuSelections[playerNum];
        break;
    case 2:
        g_redSplitExtraMenuPages[playerNum] = REDSPLIT_EXTRA_MENU_CONTROLLER;
        g_redSplitExtraMenuSelections[playerNum] = 0;
        g_redSplitExtraMenuPage = g_redSplitExtraMenuPages[playerNum];
        g_redSplitExtraMenuSelection = g_redSplitExtraMenuSelections[playerNum];
        break;
    case 3:
        RedSplit_CloseExtraMenuForPlayer(playerNum);
        RedSplit_DisconnectPlayer(playerNum);
        break;
    }

    if (RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        S_MenuSound();
}

struct RedSplitViewport_t
{
    int32_t x1, y1, x2, y2;
};

static int32_t RedSplit_ViewWidth(RedSplitViewport_t const &view)
{
    return view.x2 - view.x1 + 1;
}

static int32_t RedSplit_ViewHeight(RedSplitViewport_t const &view)
{
    return view.y2 - view.y1 + 1;
}

static int32_t RedSplit_IsQuarterViewport(RedSplitViewport_t const &view)
{
    return RedSplit_ViewWidth(view) < scale(xdim, 75, 100) && RedSplit_ViewHeight(view) < scale(ydim, 75, 100);
}

static int32_t RedSplit_ToVirtualX(int32_t const absoluteX)
{
    return scale(absoluteX, 320, xdim);
}

static int32_t RedSplit_ToVirtualY(int32_t const absoluteY)
{
    return scale(absoluteY, 200, ydim);
}

static int32_t RedSplit_ViewXFrom320(RedSplitViewport_t const &view, int32_t const x)
{
    return RedSplit_ToVirtualX(view.x1 + scale(x, RedSplit_ViewWidth(view), 320));
}

static int32_t RedSplit_ViewYFrom100(RedSplitViewport_t const &view, int32_t const y)
{
    return RedSplit_ToVirtualY(view.y1 + scale(y, RedSplit_ViewHeight(view), 100));
}

static int32_t RedSplit_HudDrawXFrom320(RedSplitViewport_t const &view, int32_t const x)
{
    return RedSplit_IsQuarterViewport(view) ? x : RedSplit_ViewXFrom320(view, x);
}

static int32_t RedSplit_HudDrawYFrom100(RedSplitViewport_t const &view, int32_t const y)
{
    return RedSplit_IsQuarterViewport(view) ? scale(y, 200, 100) : RedSplit_ViewYFrom100(view, y);
}

static int32_t RedSplit_ViewScalePercent(RedSplitViewport_t const &view, int32_t const basePercent)
{
    int32_t const widthPercent  = scale(RedSplit_ViewWidth(view), 100, xdim);
    int32_t const heightPercent = scale(RedSplit_ViewHeight(view), 200, ydim);
    return scale(basePercent, min(widthPercent, heightPercent), 100);
}

static int32_t RedSplit_HudDrawScalePercent(RedSplitViewport_t const &view, int32_t const basePercent)
{
    int32_t scalePercent = RedSplit_ViewScalePercent(view, basePercent);

    if (RedSplit_IsQuarterViewport(view))
        scalePercent = scale(scalePercent, clamp<int32_t>(g_redSplitHudQuarterDrawScale, 50, 400), 100);

    return scalePercent;
}

static int32_t RedSplit_HudRotateFlags(RedSplitViewport_t const &view)
{
    return 2 | 8 | 16 | ROTATESPRITE_FULL16 | (RedSplit_IsQuarterViewport(view) ? RS_STRETCH : 0);
}

static int32_t RedSplit_HudIconRotateFlags(RedSplitViewport_t const &view)
{
    return RedSplit_IsQuarterViewport(view) ? (2 | 16 | ROTATESPRITE_FULL16) : (2 | 8 | 16 | ROTATESPRITE_FULL16);
}

static int32_t RedSplit_HudTextRotateFlags(void)
{
    return 2 | 8 | 16 | ROTATESPRITE_FULL16;
}

static bool RedSplit_DrawScreenBlackRectangle(int32_t const left, int32_t const top, int32_t const right, int32_t const bottom,
                                              int32_t const opacityPercent = -1)
{
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST && in3dmode())
    {
        int32_t const opacity = clamp(opacityPercent >= 0 ? opacityPercent : g_redSplitExtraMenuBgOpacity, 0, 100);

        if (opacity <= 0)
            return true;

        renderDisableFog();
        polymostSet2dView();
        buildgl_setDisabled(GL_TEXTURE_2D);
        buildgl_setDisabled(GL_ALPHA_TEST);
        buildgl_setDisabled(GL_DEPTH_TEST);
        buildgl_setEnabled(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glColor4f(0.f, 0.f, 0.f, (float)opacity * (1.f / 100.f));
        glRecti(left, top, right, bottom);
        glColor4f(1.f, 1.f, 1.f, 1.f);
        buildgl_setEnabled(GL_TEXTURE_2D);
        renderEnableFog();
        return true;
    }
#else
    UNREFERENCED_PARAMETER(left);
    UNREFERENCED_PARAMETER(top);
    UNREFERENCED_PARAMETER(right);
    UNREFERENCED_PARAMETER(bottom);
    UNREFERENCED_PARAMETER(opacityPercent);
#endif

    return false;
}

// Many filled triangles in screen pixels in one go (OpenGL only): Begin, then RedSplit_ScreenTri or
// RedSplit_ScreenRect any number of times, then End.
static bool RedSplit_ScreenTrisBegin(void)
{
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST && in3dmode())
    {
        renderDisableFog();
        polymostSet2dView();
        buildgl_setDisabled(GL_TEXTURE_2D);
        buildgl_setDisabled(GL_ALPHA_TEST);
        buildgl_setDisabled(GL_DEPTH_TEST);
        buildgl_setEnabled(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        polymost_useColorOnly(true);
        glBegin(GL_TRIANGLES);
        return true;
    }
#endif
    return false;
}

static void RedSplit_ScreenTri(float const x0, float const y0, float const x1, float const y1, float const x2, float const y2,
                               float const *const rgba)
{
#ifdef USE_OPENGL
    glColor4f(rgba[0], rgba[1], rgba[2], rgba[3]);
    glVertex2f(x0, y0);
    glVertex2f(x1, y1);
    glVertex2f(x2, y2);
#else
    UNREFERENCED_PARAMETER(x0);
    UNREFERENCED_PARAMETER(y0);
    UNREFERENCED_PARAMETER(x1);
    UNREFERENCED_PARAMETER(y1);
    UNREFERENCED_PARAMETER(x2);
    UNREFERENCED_PARAMETER(y2);
    UNREFERENCED_PARAMETER(rgba);
#endif
}

// A rectangle between two corners (either way round), grown by grow on every side.
static void RedSplit_ScreenRect(float const ax, float const ay, float const bx, float const by, float const grow, float const *const rgba)
{
    float const x1 = min(ax, bx) - grow, x2 = max(ax, bx) + grow;
    float const y1 = min(ay, by) - grow, y2 = max(ay, by) + grow;
    RedSplit_ScreenTri(x1, y1, x2, y1, x2, y2, rgba);
    RedSplit_ScreenTri(x1, y1, x2, y2, x1, y2, rgba);
}

static void RedSplit_ScreenTrisEnd(void)
{
#ifdef USE_OPENGL
    glEnd();
    polymost_useColorOnly(false);
    glColor4f(1.f, 1.f, 1.f, 1.f);
    buildgl_setEnabled(GL_TEXTURE_2D);
    renderEnableFog();
#endif
}

static void RedSplit_GetViewport(int32_t const viewIndex, int32_t const playerCount, RedSplitViewport_t * const view)
{
    int32_t const halfW = xdim / 2;
    int32_t const halfH = ydim / 2;

    switch (playerCount)
    {
    case 2:
        // 2P Split Vertical: P1 on the left, P2 on the right, both full height (an odd xdim gives
        // the extra column to the right view).
        if (RedSplit_TwoPlayerVertical())
        {
            view->x1 = viewIndex == 0 ? 0 : halfW;
            view->x2 = viewIndex == 0 ? halfW - 1 : xdim - 1;
            view->y1 = 0;
            view->y2 = ydim - 1;
            break;
        }
        fallthrough__;
    default:
        view->x1 = 0;
        view->x2 = xdim - 1;
        view->y1 = viewIndex == 0 ? 0 : halfH;
        view->y2 = viewIndex == 0 ? halfH - 1 : ydim - 1;
        break;

    case 3:
        if (viewIndex == 0)
        {
            view->x1 = 0;
            view->x2 = xdim - 1;
            view->y1 = 0;
            view->y2 = halfH - 1;
        }
        else
        {
            view->x1 = viewIndex == 1 ? 0 : halfW;
            view->x2 = viewIndex == 1 ? halfW - 1 : xdim - 1;
            view->y1 = halfH;
            view->y2 = ydim - 1;
        }
        break;

    case 4:
        view->x1 = (viewIndex & 1) ? halfW : 0;
        view->x2 = (viewIndex & 1) ? xdim - 1 : halfW - 1;
        view->y1 = (viewIndex >= 2) ? halfH : 0;
        view->y2 = (viewIndex >= 2) ? ydim - 1 : halfH - 1;
        break;
    }
}

static void RedSplit_DrawBlackRectangle(RedSplitViewport_t const &view, int32_t const x, int32_t const y, int32_t const w, int32_t const h,
                                        int32_t const opacityPercent = -1)
{
    int32_t const realX1 = view.x1 + scale(x, RedSplit_ViewWidth(view), 320);
    int32_t const realY1 = view.y1 + scale(y, RedSplit_ViewHeight(view), 100);
    int32_t const realX2 = view.x1 + scale(x + w, RedSplit_ViewWidth(view), 320);
    int32_t const realY2 = view.y1 + scale(y + h, RedSplit_ViewHeight(view), 100);
    int32_t const screenLeft   = clamp(realX1, view.x1, view.x2 + 1);
    int32_t const screenTop    = clamp(realY1, view.y1, view.y2 + 1);
    int32_t const screenRight  = clamp(realX2, view.x1, view.x2 + 1);
    int32_t const screenBottom = clamp(realY2, view.y1, view.y2 + 1);

    if (screenRight <= screenLeft || screenBottom <= screenTop)
        return;

    if (RedSplit_DrawScreenBlackRectangle(screenLeft, screenTop, screenRight, screenBottom, opacityPercent))
        return;

    int32_t const left   = RedSplit_ToVirtualX(screenLeft);
    int32_t const top    = RedSplit_ToVirtualY(screenTop);
    int32_t const right  = RedSplit_ToVirtualX(screenRight);
    int32_t const bottom = RedSplit_ToVirtualY(screenBottom);

    if (right <= left || bottom <= top)
        return;

    int32_t const xscale = divscale16((right - left) << 16, tilesiz[0].x << 16);
    int32_t const yscale = divscale16((bottom - top) << 16, tilesiz[0].y << 16);
    int32_t const topLeftX = left << 16;
    int32_t const topLeftY = top << 16;
    int32_t const passes = clamp(((opacityPercent >= 0 ? opacityPercent : g_redSplitExtraMenuBgOpacity) + 24) / 25, 0, 4);

    for (int32_t i = 0; i < passes; ++i)
        rotatesprite_(topLeftX, topLeftY, max(xscale, yscale), 0, 0, 127, ud.shadow_pal, 1 | 2 | 8 | 16 | 32,
                      0, 0, view.x1, view.y1, view.x2, view.y2);
}

static void RedSplit_DrawExtraMenuText(RedSplitViewport_t const &view, int32_t const y, char const * const text, int32_t const selected,
                                       int32_t const baseScalePercent = 95)
{
    int32_t shade = selected ? (sintable[((int32_t)totalclock << 5) & 2047] >> 12) : MF_Redfont.shade_deselected;
    int32_t pal = selected ? MF_Redfont.pal_selected : MF_Redfont.pal_deselected;
    int32_t const scalePercent = max<int32_t>(RedSplit_ViewScalePercent(view, baseScalePercent), RedSplit_ViewWidth(view) <= xdim / 2 ? 56 : 48);
    int32_t const zoom = scale(MF_Redfont.zoom, scalePercent, 100);
    int32_t const quarterView = RedSplit_IsQuarterViewport(view);
    int32_t const savedQuoteTextDrawing = g_redSplitQuoteTextDrawing;

    g_redSplitQuoteTextDrawing = 6;

    G_ScreenText(MF_Redfont.tilenum, 160 << 16, y << 16, zoom, 0, 0, text, shade, pal,
        RedSplit_HudTextRotateFlags(), 0,
        scale(MF_Redfont.emptychar.x, scalePercent, 100), scale(MF_Redfont.emptychar.y, scalePercent, 100),
        scale(MF_Redfont.between.x, scalePercent, 100), scale(MF_Redfont.between.y, scalePercent, 100),
        MF_Redfont.textflags | TEXT_XCENTER | TEXT_LITERALESCAPE | TEXT_RRMENUTEXTHACK,
          view.x1, view.y1, view.x2, view.y2);

    g_redSplitQuoteTextDrawing = savedQuoteTextDrawing;
}

static int32_t RedSplit_HudTextTile(char ch)
{
    if (ch >= 'a' && ch <= 'z')
        ch = ch - 'a' + 'A';

    if (ch >= '0' && ch <= '9')
        return MF_Redfont.tilenum - 10 + (ch - '0');
    if (ch >= 'A' && ch <= 'Z')
        return MF_Redfont.tilenum + (ch - 'A');

    switch (ch)
    {
    case '-':
        return MF_Redfont.tilenum - 11;
    case ':':
        return MF_Redfont.tilenum + (BIGCOLIN - BIGALPHANUM);
    case '%':
        return MF_Redfont.tilenum + 69;
    case '/':
        return MF_Redfont.tilenum + 68;
    case '.':
        return MF_Redfont.tilenum + (BIGPERIOD - BIGALPHANUM);
    case ',':
        return MF_Redfont.tilenum + (BIGCOMMA - BIGALPHANUM);
    case '!':
        return MF_Redfont.tilenum + (BIGX_ - BIGALPHANUM);
    case '?':
        return MF_Redfont.tilenum + (BIGQ - BIGALPHANUM);
    case '\'':
        return MF_Redfont.tilenum + (BIGAPPOS - BIGALPHANUM);
    default:
        return -1;
    }
}

// spaceWidth: the advance of a space or of a character the font lacks, before zooming.
static int32_t RedSplit_HudTextGlyphAdvance(char ch, int32_t const zoom, int32_t const spaceWidth = 5)
{
    int32_t const tile = RedSplit_HudTextTile(ch);

    if (tile < 0 || (unsigned)tile >= MAXTILES || tilesiz[tile].x <= 0)
        return mulscale16(spaceWidth, zoom);

    return max<int32_t>(1, mulscale16(tilesiz[tile].x + 1, zoom));
}

static int32_t RedSplit_HudTextWidth(char const * const text, int32_t const zoom, int32_t const charSpacing, int32_t const spaceWidth = 5)
{
    int32_t width = 0;

    for (char const *ch = text; ch != nullptr && *ch != '\0'; ++ch)
    {
        width += RedSplit_HudTextGlyphAdvance(*ch, zoom, spaceWidth);
        if (*(ch + 1) != '\0')
            width += charSpacing;
    }

    return width;
}

static void RedSplit_DrawMinimalHudTextSprites(RedSplitViewport_t const &view, int32_t x, int32_t const y, char const * const text,
                                               int32_t const flags, int32_t const baseScalePercent, int32_t const spaceWidth = 5,
                                               int32_t const pal = -1)
{
    if (text == nullptr)
        return;

    int32_t const scalePercent = RedSplit_HudDrawScalePercent(view, baseScalePercent);
    int32_t const zoom = scale(65536, scalePercent, 100);
    int32_t const charSpacing = RedSplit_IsQuarterViewport(view) ? g_redSplitHudQuarterTextSpacing : g_redSplitHudTextSpacing;

    if (flags & TEXT_XRIGHT)
        x -= RedSplit_HudTextWidth(text, zoom, charSpacing, spaceWidth);
    else if (flags & TEXT_XCENTER)
        x -= RedSplit_HudTextWidth(text, zoom, charSpacing, spaceWidth) / 2;

    for (char const *ch = text; *ch != '\0'; ++ch)
    {
        int32_t const tile = RedSplit_HudTextTile(*ch);

        if (tile >= 0 && (unsigned)tile < MAXTILES && tilesiz[tile].x > 0 && tilesiz[tile].y > 0)
        {
            rotatesprite_(RedSplit_HudDrawXFrom320(view, x) << 16, RedSplit_HudDrawYFrom100(view, y) << 16,
                zoom, 0, tile, 0, pal >= 0 ? pal : MF_Redfont.pal_deselected, RedSplit_HudIconRotateFlags(view),
                0, 0, view.x1, view.y1, view.x2, view.y2);
        }

        x += RedSplit_HudTextGlyphAdvance(*ch, zoom, spaceWidth);
        if (*(ch + 1) != '\0')
            x += charSpacing;
    }
}

// spaceWidth: 0 = the font's own space; the DukeMatch lines need a wider one to keep words apart.
// pal: -1 = the font's own.
static void RedSplit_DrawMinimalHudText(RedSplitViewport_t const &view, int32_t const x, int32_t const y, char const * const text, int32_t const flags = 0, int32_t const baseScalePercent = 66, int32_t const spaceWidth = 0,
                                        int32_t const pal = -1)
{
    if (RedSplit_IsQuarterViewport(view))
    {
        RedSplit_DrawMinimalHudTextSprites(view, x, y, text, flags, baseScalePercent, spaceWidth > 0 ? spaceWidth : 5, pal);
        return;
    }

    int32_t const scalePercent = RedSplit_HudDrawScalePercent(view, baseScalePercent);
    int32_t const zoom = scale(MF_Redfont.zoom, scalePercent, 100);

    G_ScreenText(MF_Redfont.tilenum, RedSplit_ViewXFrom320(view, x) << 16, RedSplit_ViewYFrom100(view, y) << 16, zoom, 0, 0, text, 0, pal >= 0 ? pal : MF_Redfont.pal_deselected,
        RedSplit_HudTextRotateFlags(), 0,
        scale(spaceWidth > 0 ? spaceWidth << 16 : MF_Redfont.emptychar.x, scalePercent, 100), scale(MF_Redfont.emptychar.y, scalePercent, 100),
        scale(MF_Redfont.between.x, scalePercent, 100), scale(MF_Redfont.between.y, scalePercent, 100),
        MF_Redfont.textflags | TEXT_LITERALESCAPE | TEXT_RRMENUTEXTHACK | flags,
        view.x1, view.y1, view.x2, view.y2);
}

static void RedSplit_DrawMinimalHudTile(RedSplitViewport_t const &view, int32_t const x, int32_t const y, int32_t const tile, int32_t const scalePercent, int32_t const pal = 0);
static int32_t RedSplit_HudTileVisualWidth(int32_t const tile);
static int32_t RedSplit_HudTileVisualHeight(int32_t const tile);

static int32_t RedSplit_HudRealityInventoryTile(char const ch)
{
    if (ch >= '0' && ch <= '9')
        return 3689 + ch;

    return ch == '%' ? 3736 : -1;
}

static int32_t RedSplit_HudRealityInventoryStateTile(char const * const text)
{
    if (text == nullptr)
        return -1;

    if (!Bstrcmp(text, "ON"))
        return 3749;
    if (!Bstrcmp(text, "OFF"))
        return 3748;
    if (!Bstrcmp(text, "AUTO"))
        return 3747;

    return -1;
}

static int32_t RedSplit_HudRealityInventoryTextSpacing(RedSplitViewport_t const &view)
{
    return max<int32_t>(RedSplit_IsQuarterViewport(view) ? g_redSplitHudQuarterInventoryTextSpacing : g_redSplitHudInventoryTextSpacing, 1);
}

static int32_t RedSplit_HudRealityInventoryTextWidth(RedSplitViewport_t const &view, char const * const text)
{
    if (text == nullptr || text[0] == '\0')
        return 0;

    int32_t const len = Bstrlen(text);
    int32_t const spacing = RedSplit_HudRealityInventoryTextSpacing(view);

    return (len - 1) * spacing;
}

static void RedSplit_DrawMinimalHudRealityInventoryText(RedSplitViewport_t const &view, int32_t x, int32_t const y, char const * const text,
                                                        int32_t const flags, int32_t const baseScalePercent)
{
    if (text == nullptr || text[0] == '\0')
        return;

    int32_t const stateTile = RedSplit_HudRealityInventoryStateTile(text);
    if (stateTile >= 0)
    {
        int32_t drawX = x;
        if (flags & TEXT_XRIGHT)
        {
            if ((unsigned)stateTile < MAXTILES && tilesiz[stateTile].x > 0)
                drawX -= tilesiz[stateTile].x / 2;
        }
        else if (flags & TEXT_XCENTER)
        {
            if ((unsigned)stateTile < MAXTILES && tilesiz[stateTile].x > 0)
                drawX -= tilesiz[stateTile].x / 4;
        }

        RedSplit_DrawMinimalHudTile(view, drawX, y, stateTile, baseScalePercent);
        return;
    }

    if (flags & TEXT_XRIGHT)
        x -= RedSplit_HudRealityInventoryTextWidth(view, text);
    else if (flags & TEXT_XCENTER)
        x -= RedSplit_HudRealityInventoryTextWidth(view, text) / 2;

    int32_t const spacing = RedSplit_HudRealityInventoryTextSpacing(view);
    for (char const *ch = text; *ch != '\0'; ++ch)
    {
        int32_t const tile = RedSplit_HudRealityInventoryTile(*ch);

        if (tile >= 0)
            RedSplit_DrawMinimalHudTile(view, x, y, tile, baseScalePercent);

        x += spacing;
    }
}

static void RedSplit_DrawMinimalHudMiniText(RedSplitViewport_t const &view, int32_t const x, int32_t const y, char const * const text,
                                            int32_t const flags = 0, int32_t const baseScalePercent = 100)
{
    if (text == nullptr || text[0] == '\0')
        return;

    RedSplit_DrawMinimalHudRealityInventoryText(view, x, y, text, flags, baseScalePercent);
}

static void RedSplit_DrawMinimalHudTile(RedSplitViewport_t const &view, int32_t const x, int32_t const y, int32_t const tile, int32_t const scalePercent, int32_t const pal)
{
    if (tile < 0 || tilesiz[tile].x == 0 || tilesiz[tile].y == 0)
        return;

    rotatesprite_(RedSplit_HudDrawXFrom320(view, x) << 16, RedSplit_HudDrawYFrom100(view, y) << 16,
        scale(65536, RedSplit_HudDrawScalePercent(view, scalePercent), 100), 0, tile, 0, pal,
        RedSplit_HudIconRotateFlags(view), 0, 0, view.x1, view.y1, view.x2, view.y2);
}

static int32_t RedSplit_HudTileVisualWidth(int32_t const tile)
{
    if ((unsigned)tile < MAXTILES)
    {
        int32_t const rtTile = rt_tilemap[tile];
        if ((unsigned)rtTile < RT_TILENUM && rt_tileinfo[rtTile].dimx > 0)
            return rt_tileinfo[rtTile].dimx;

        if (tilesiz[tile].x > 0)
            return tilesiz[tile].x;
    }

    return 0;
}

static int32_t RedSplit_HudTileVisualHeight(int32_t const tile)
{
    if ((unsigned)tile < MAXTILES)
    {
        int32_t const rtTile = rt_tilemap[tile];
        if ((unsigned)rtTile < RT_TILENUM && rt_tileinfo[rtTile].dimy > 0)
            return rt_tileinfo[rtTile].dimy;

        if (tilesiz[tile].y > 0)
            return tilesiz[tile].y;
    }

    return 0;
}

static void RedSplit_DrawMinimalHudTileBottomRight(RedSplitViewport_t const &view, int32_t const rightX, int32_t const bottomY,
                                                   int32_t const tile, int32_t const scalePercent, int32_t const pal = 0)
{
    if (tile < 0 || tilesiz[tile].x == 0 || tilesiz[tile].y == 0)
        return;

    int32_t const drawScale = RedSplit_HudDrawScalePercent(view, scalePercent);
    int32_t const drawW = scale(RedSplit_HudTileVisualWidth(tile), drawScale, 100);
    int32_t const drawH = scale(RedSplit_HudTileVisualHeight(tile), drawScale, 100);
    int32_t const centerX = rightX - drawW / 2;
    int32_t const centerY = bottomY - drawH / 2;

    RedSplit_DrawMinimalHudTile(view, centerX, centerY, tile, scalePercent, pal);
}

static void RedSplit_DrawMinimalHudTileBottomCenter(RedSplitViewport_t const &view, int32_t const centerX, int32_t const bottomY,
                                                    int32_t const tile, int32_t const scalePercent, int32_t const pal = 0)
{
    if (tile < 0 || tilesiz[tile].x == 0 || tilesiz[tile].y == 0)
        return;

    int32_t const drawScale = RedSplit_HudDrawScalePercent(view, scalePercent);
    int32_t const tileH = RedSplit_IsQuarterViewport(view) ? RedSplit_HudTileVisualHeight(tile) : tilesiz[tile].y;
    int32_t const drawH = scale(tileH, drawScale, 100);
    int32_t const centerY = bottomY - (RedSplit_IsQuarterViewport(view) ? drawH / 2 : drawH);

    RedSplit_DrawMinimalHudTile(view, centerX, centerY, tile, scalePercent, pal);
}

struct RedSplitMinimalHudLayout_t
{
    int32_t healthIconX, healthIconY, healthIconScale;
    int32_t healthTextX, healthTextY, healthTextScale;
    int32_t armorIconX, armorIconY, armorIconScale;
    int32_t armorTextX, armorTextY, armorTextScale;
    int32_t ammoIconX, ammoIconY, ammoIconScale;
    int32_t ammoTextX, ammoTextY, ammoTextScale;
    int32_t accessIconX, accessIconY, accessIconScale;
    int32_t inventoryIconX, inventoryIconY, inventoryIconScale;
    int32_t inventoryTextX, inventoryTextY, inventoryTextScale;
    int32_t inventoryStateX, inventoryStateY, inventoryStateScale;
};

static void RedSplit_ApplyMinimalHudGlobal(int32_t &x, int32_t &y, int32_t &scalePercent, int32_t const globalX, int32_t const globalY, int32_t const globalScale)
{
    x = 160 + ::scale(x - 160, globalScale, 100) + globalX;
    y = 100 + ::scale(y - 100, globalScale, 100) + globalY;
    scalePercent = ::scale(scalePercent, globalScale, 100);
}

static int32_t RedSplit_HudAspectAutoFitScale(RedSplitViewport_t const &view)
{
    if (RedSplit_ViewHeight(view) <= 0)
        return 100;

    int32_t const logicalWidth = RedSplit_IsQuarterViewport(view)
        ? scale(RedSplit_ViewWidth(view), 200, RedSplit_ViewHeight(view)) - 24
        : scale(RedSplit_ViewWidth(view), 100, RedSplit_ViewHeight(view)) - 24;

    if (logicalWidth >= 320)
        return 100;

    return clamp<int32_t>(scale(logicalWidth, 100, 320), 60, 100);
}

static RedSplitMinimalHudLayout_t RedSplit_MinimalHudLayout(RedSplitViewport_t const &view)
{
    int32_t globalX = g_redSplitHudGlobalX;
    int32_t globalY = g_redSplitHudGlobalY;
    int32_t globalScale = g_redSplitHudGlobalScale;
    RedSplitMinimalHudLayout_t layout = {
        g_redSplitHudHealthIconX, g_redSplitHudHealthIconY, g_redSplitHudHealthIconScale,
        g_redSplitHudHealthTextX, g_redSplitHudHealthTextY, g_redSplitHudHealthTextScale,
        g_redSplitHudArmorIconX, g_redSplitHudArmorIconY, g_redSplitHudArmorIconScale,
        g_redSplitHudArmorTextX, g_redSplitHudArmorTextY, g_redSplitHudArmorTextScale,
        g_redSplitHudAmmoIconX, g_redSplitHudAmmoIconY, g_redSplitHudAmmoIconScale,
        g_redSplitHudAmmoTextX, g_redSplitHudAmmoTextY, g_redSplitHudAmmoTextScale,
        g_redSplitHudAccessIconX, g_redSplitHudAccessIconY, g_redSplitHudAccessIconScale,
        g_redSplitHudInventoryIconX, g_redSplitHudInventoryIconY, g_redSplitHudInventoryIconScale,
        g_redSplitHudInventoryTextX, g_redSplitHudInventoryTextY, g_redSplitHudInventoryTextScale,
        g_redSplitHudInventoryStateX, g_redSplitHudInventoryStateY, g_redSplitHudInventoryStateScale,
    };

    if (RedSplit_IsQuarterViewport(view))
    {
        globalX = g_redSplitHudQuarterGlobalX;
        globalY = g_redSplitHudQuarterGlobalY;
        globalScale = g_redSplitHudQuarterGlobalScale;

        layout.healthIconX = g_redSplitHudQuarterHealthIconX;
        layout.healthIconY = g_redSplitHudQuarterHealthIconY;
        layout.healthIconScale = g_redSplitHudQuarterHealthIconScale;
        layout.healthTextX = g_redSplitHudQuarterHealthTextX;
        layout.healthTextY = g_redSplitHudQuarterHealthTextY;
        layout.healthTextScale = g_redSplitHudQuarterHealthTextScale;

        layout.armorIconX = g_redSplitHudQuarterArmorIconX;
        layout.armorIconY = g_redSplitHudQuarterArmorIconY;
        layout.armorIconScale = g_redSplitHudQuarterArmorIconScale;
        layout.armorTextX = g_redSplitHudQuarterArmorTextX;
        layout.armorTextY = g_redSplitHudQuarterArmorTextY;
        layout.armorTextScale = g_redSplitHudQuarterArmorTextScale;

        layout.ammoIconX = g_redSplitHudQuarterAmmoIconX;
        layout.ammoIconY = g_redSplitHudQuarterAmmoIconY;
        layout.ammoIconScale = g_redSplitHudQuarterAmmoIconScale;
        layout.ammoTextX = g_redSplitHudQuarterAmmoTextX;
        layout.ammoTextY = g_redSplitHudQuarterAmmoTextY;
        layout.ammoTextScale = g_redSplitHudQuarterAmmoTextScale;

        layout.accessIconX = g_redSplitHudQuarterAccessIconX;
        layout.accessIconY = g_redSplitHudQuarterAccessIconY;
        layout.accessIconScale = g_redSplitHudQuarterAccessIconScale;

        layout.inventoryIconX = g_redSplitHudQuarterInventoryIconX;
        layout.inventoryIconY = g_redSplitHudQuarterInventoryIconY;
        layout.inventoryIconScale = g_redSplitHudQuarterInventoryIconScale;
        layout.inventoryTextX = g_redSplitHudQuarterInventoryTextX;
        layout.inventoryTextY = g_redSplitHudQuarterInventoryTextY;
        layout.inventoryTextScale = g_redSplitHudQuarterInventoryTextScale;
        layout.inventoryStateX = g_redSplitHudQuarterInventoryStateX;
        layout.inventoryStateY = g_redSplitHudQuarterInventoryStateY;
        layout.inventoryStateScale = g_redSplitHudQuarterInventoryStateScale;
    }

    globalScale = clamp<int32_t>(globalScale, 50, 200);
    globalScale = scale(globalScale, RedSplit_HudAspectAutoFitScale(view), 100);
    RedSplit_ApplyMinimalHudGlobal(layout.healthIconX, layout.healthIconY, layout.healthIconScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.healthTextX, layout.healthTextY, layout.healthTextScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.armorIconX, layout.armorIconY, layout.armorIconScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.armorTextX, layout.armorTextY, layout.armorTextScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.ammoIconX, layout.ammoIconY, layout.ammoIconScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.ammoTextX, layout.ammoTextY, layout.ammoTextScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.accessIconX, layout.accessIconY, layout.accessIconScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.inventoryIconX, layout.inventoryIconY, layout.inventoryIconScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.inventoryTextX, layout.inventoryTextY, layout.inventoryTextScale, globalX, globalY, globalScale);
    RedSplit_ApplyMinimalHudGlobal(layout.inventoryStateX, layout.inventoryStateY, layout.inventoryStateScale, globalX, globalY, globalScale);

    return layout;
}

static int32_t RedSplit_HudAmmoIconForWeapon(int32_t const weaponNum)
{
    static int32_t const ammoIcon[MAX_WEAPONS] = {
        BOOTS, AMMO, SHOTGUNAMMO, BATTERYAMMO, RPGAMMO, HBOMBAMMO, CRYSTALAMMO, GROWAMMO,
        DEVISTATORAMMO, TRIPBOMBSPRITE, FREEZEAMMO, HBOMBAMMO, 34, 50, 43
    };

    if ((unsigned)weaponNum >= MAX_WEAPONS)
        return AMMO;

    return ammoIcon[weaponNum];
}

static int32_t RedSplit_HudAmmoIconScaleForTile(int32_t const tile, int32_t const baseScale)
{
    int32_t const tileW = RedSplit_HudTileVisualWidth(tile);
    int32_t const tileH = RedSplit_HudTileVisualHeight(tile);
    if (tileW <= 0 || tileH <= 0)
        return baseScale;

    int32_t const targetH = 20;
    int32_t const targetW = 36;
    int32_t normalizedScale = min(scale(baseScale, targetH, tileH), scale(baseScale, targetW, tileW));
    int32_t minScale = scale(baseScale, 70, 100);

    if (tile == AMMO)
    {
        normalizedScale = scale(normalizedScale, 62, 100);
        minScale = scale(baseScale, 40, 100);
    }
    else if (tile == TRIPBOMBSPRITE)
        normalizedScale = scale(normalizedScale, 150, 100);
    else if (tile == RPGAMMO)
        normalizedScale = scale(normalizedScale, 112, 100);

    return clamp<int32_t>(normalizedScale, minScale, scale(baseScale, 320, 100));
}

static int32_t RedSplit_HudAmmoIconScaleForView(RedSplitViewport_t const &view, int32_t const tile, int32_t const baseScale)
{
    int32_t iconScale = RedSplit_HudAmmoIconScaleForTile(tile, baseScale);

    if (!RedSplit_IsQuarterViewport(view) && tile == DEVISTATORAMMO)
        iconScale = scale(iconScale, 95, 100);

    return iconScale;
}

static int32_t RedSplit_HudAmmoIconBottomOffset(RedSplitViewport_t const &view, int32_t const tile)
{
    if (!RedSplit_IsQuarterViewport(view) && tile == DEVISTATORAMMO)
        return -4;

    return 0;
}

// standardTile: the icon of the weapon's standard ammo. Another ammo type (Dum Dums, explosive
// shells, heat-seeking missiles, the expander's crystals) is drawn at its size and place, scaled by
// the two pictures' heights so they match even if their sizes differ.
static void RedSplit_DrawMinimalHudAmmoIcon(RedSplitViewport_t const &view, RedSplitMinimalHudLayout_t const &layout, int32_t const tile,
                                            int32_t const standardTile)
{
    int32_t const referenceScale = RedSplit_HudAmmoIconScaleForTile(AMMO, layout.ammoIconScale);
    int32_t const referenceDrawScale = RedSplit_HudDrawScalePercent(view, referenceScale);
    int32_t const referenceW = scale(RedSplit_HudTileVisualWidth(AMMO), referenceDrawScale, 100);
    int32_t const referenceH = scale(RedSplit_HudTileVisualHeight(AMMO), referenceDrawScale, 100);
    int32_t const rightX = layout.ammoIconX + referenceW / 2;
    int32_t const bottomY = layout.ammoIconY + referenceH / 2 + RedSplit_HudAmmoIconBottomOffset(view, standardTile);
    int32_t iconScale = RedSplit_HudAmmoIconScaleForView(view, standardTile, layout.ammoIconScale);

    if (tile != standardTile && tilesiz[tile].y > 0)
        iconScale = scale(iconScale, tilesiz[standardTile].y, tilesiz[tile].y);

    RedSplit_DrawMinimalHudTileBottomRight(view, rightX, bottomY, tile, iconScale);
}

static int32_t RedSplit_HudHealthIconTile(void)
{
    return g_redSplitHudHealthIconTiles[clamp<int32_t>(g_redSplitHudHealthIconTile, 0, (int32_t)ARRAY_SIZE(g_redSplitHudHealthIconTiles) - 1)];
}

static int32_t RedSplit_HudAccessBits(DukePlayer_t const * const p)
{
    if (p == nullptr)
        return 0;

    int32_t accessBits = p->got_access & 7;

    if (p->keys[1])
        accessBits |= 1;
    if (p->keys[2])
        accessBits |= 2;
    if (p->keys[3])
        accessBits |= 4;

    return accessBits;
}

static int32_t RedSplit_HudAccessTile(int32_t const accessBit)
{
    if (REALITY)
        return accessBit == 1 ? ACCESSCARD : accessBit == 2 ? DN64TILE65 : DN64TILE66;

    return ACCESS_ICON;
}

static int32_t RedSplit_HudAccessPal(int32_t const accessBit)
{
    if (REALITY)
        return 0;

    return accessBit == 1 ? 0 : accessBit == 2 ? 21 : 23;
}

static int32_t RedSplit_HudAccessOffsetX(int32_t const accessBit)
{
    if (!REALITY)
        return 0;

    // Duke 64 uses separate card tiles; their art is not centered the same way.
    return 0;
}

static int32_t RedSplit_HudAccessOffsetY(int32_t const accessBit)
{
    if (!REALITY)
        return -2;

    return accessBit == 4 ? -5 : -2;
}

static void RedSplit_DrawMinimalHudAccessCards(DukePlayer_t const * const p, RedSplitViewport_t const &view, RedSplitMinimalHudLayout_t const &layout)
{
    static int32_t const cardBits[] = { 1, 2, 4 };

    int32_t const accessBits = RedSplit_HudAccessBits(p);

    for (int32_t i = 0; i < (int32_t)ARRAY_SIZE(cardBits); ++i)
    {
        int32_t const accessBit = cardBits[i];
        if ((accessBits & accessBit) == 0)
            continue;

        RedSplit_DrawMinimalHudTile(view, layout.accessIconX + RedSplit_HudAccessOffsetX(accessBit),
                                    layout.accessIconY + RedSplit_HudAccessOffsetY(accessBit),
                                    RedSplit_HudAccessTile(accessBit), layout.accessIconScale, RedSplit_HudAccessPal(accessBit));
    }
}

struct RedSplitHudInventory_t
{
    int32_t tile;
    int32_t amount;
    char const *state;
};

static RedSplitHudInventory_t RedSplit_HudInventory(DukePlayer_t const * const p)
{
    RedSplitHudInventory_t inv = { 0, 0, nullptr };

    if (p == nullptr)
        return inv;

    switch (p->inven_icon)
    {
        case ICON_FIRSTAID:
            inv.tile = FIRSTAID;
            inv.amount = p->inv_amount[GET_FIRSTAID];
            break;
        case ICON_STEROIDS:
            inv.tile = STEROIDS;
            inv.amount = p->vitaminx_spare ? 100 : (p->inv_amount[GET_STEROIDS] + 3) / 4;  // DN64: a full one waiting
            break;
        case ICON_HOLODUKE:
            inv.tile = HOLODUKE;
            inv.amount = (p->inv_amount[GET_HOLODUKE] + 15) / 24;
            inv.state = p->holoduke_on > 0 ? "ON" : "OFF";
            break;
        case ICON_JETPACK:
            inv.tile = JETPACK;
            inv.amount = (p->inv_amount[GET_JETPACK] + 15) / 16;
            inv.state = p->jetpack_on != 0 ? "ON" : "OFF";
            break;
        case ICON_HEATS:
            inv.tile = HEATSENSOR;
            inv.amount = p->inv_amount[GET_HEATS] / 12;
            inv.state = p->heat_on != 0 ? "ON" : "OFF";
            break;
        case ICON_SCUBA:
            inv.tile = AIRTANK;
            inv.amount = (p->inv_amount[GET_SCUBA] + 63) / 64;
            inv.state = "AUTO";
            break;
        case ICON_BOOTS:
            inv.tile = BOOTS;
            inv.amount = p->inv_amount[GET_BOOTS] / 2;
            inv.state = "AUTO";
            break;
        default:
            break;
    }

    return inv;
}

static void RedSplit_DrawMinimalHudInventory(DukePlayer_t const * const p, RedSplitViewport_t const &view, RedSplitMinimalHudLayout_t const &layout)
{
    RedSplitHudInventory_t const inv = RedSplit_HudInventory(p);

    if (inv.tile <= 0 || inv.amount <= 0)
        return;

    char value[16];
    RedSplit_DrawMinimalHudTileBottomCenter(view, layout.inventoryIconX, layout.inventoryIconY, inv.tile, layout.inventoryIconScale);
    Bsprintf(value, "%d%%", inv.amount);
    RedSplit_DrawMinimalHudMiniText(view, layout.inventoryTextX, layout.inventoryTextY, value, TEXT_XRIGHT, layout.inventoryTextScale);

    if (inv.state != nullptr)
        RedSplit_DrawMinimalHudMiniText(view, layout.inventoryStateX, layout.inventoryStateY, inv.state, TEXT_XRIGHT, layout.inventoryStateScale);
}

static void RedSplit_DrawMinimalHudForPlayer(int32_t const playerNum, RedSplitViewport_t const &view)
{
    DukePlayer_t const * const p = g_player[playerNum].ps;

    if (p == nullptr)
        return;

    if ((unsigned)p->i >= MAXSPRITES || sprite[p->i].extra <= 0)
        return;

    int32_t weaponNum = p->dn64_372;
    if (weaponNum == HANDREMOTE_WEAPON)
        weaponNum = HANDBOMB_WEAPON;
    if (weaponNum < 0 || weaponNum >= MAX_WEAPONS)
        weaponNum = p->curr_weapon;

    int32_t const hasAmmoHud = weaponNum != KNEE_WEAPON && weaponNum >= 0 && weaponNum < MAX_WEAPONS;
    int32_t const ammo = hasAmmoHud ? p->ammo_amount[weaponNum] : 0;
    RedSplitMinimalHudLayout_t const layout = RedSplit_MinimalHudLayout(view);
    char value[16];

    RedSplit_DrawMinimalHudTile(view, layout.healthIconX, layout.healthIconY, RedSplit_HudHealthIconTile(), layout.healthIconScale);
    RedSplit_DrawMinimalHudTile(view, layout.armorIconX, layout.armorIconY, SHIELD, layout.armorIconScale);
    if (hasAmmoHud)
    {
        int32_t const ammoIcon = RedSplit_HudAmmoIconForWeapon(weaponNum);
        RedSplit_DrawMinimalHudAmmoIcon(view, layout, ammoIcon, RedSplit_HudAmmoIconForWeapon(RT_StandardAmmoWeapon(weaponNum)));
    }
    RedSplit_DrawMinimalHudAccessCards(p, view, layout);
    RedSplit_DrawMinimalHudInventory(p, view, layout);

    Bsprintf(value, "%d", p->last_extra);
    RedSplit_DrawMinimalHudText(view, layout.healthTextX, layout.healthTextY, value, 0, layout.healthTextScale);

    Bsprintf(value, "%d", p->inv_amount[GET_SHIELD]);
    RedSplit_DrawMinimalHudText(view, layout.armorTextX, layout.armorTextY, value, 0, layout.armorTextScale);

    if (hasAmmoHud)
    {
        Bsprintf(value, "%d", ammo);
        RedSplit_DrawMinimalHudText(view, layout.ammoTextX, layout.ammoTextY, value, TEXT_XRIGHT, layout.ammoTextScale);
    }
}

// DukeMatch line in the top right corner of a player's view: frags and place, time or lives left.
static void RedSplit_DrawDukeMatchHudForPlayer(int32_t const playerNum, RedSplitViewport_t const &view,
                                               RedSplitViewport_t const *const centerView = nullptr)
{
    if (!g_redSplitDukeMatchMode || (unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return;

    if (DukeMatch_ScoreboardVisible())
        return;

    RedSplitMinimalHudLayout_t const layout = RedSplit_MinimalHudLayout(view);
    int32_t const textScale = scale(layout.ammoTextScale, 75, 100);
    int32_t const x = layout.ammoTextX;
    int32_t const lineHeight = RedSplit_IsQuarterViewport(view) ? 9 : 8;
    int32_t y = 5;
    char text[48];

    // The font's own space is about as narrow as the gap between letters: words ran together
    // ("FRAGS0", "9THOF10"). These give a gap of most of a letter; quarter views draw text
    // sprite by sprite with a different scale, so they need a smaller value for the same gap.
    int32_t const space = RedSplit_IsQuarterViewport(view) ? 7 : 11;

    // Score, not kills: a suicide takes a point off.
    int32_t outOf = 0;
    int32_t const rank = DukeMatch_GetRank(playerNum, &outOf);
    Bsnprintf(text, sizeof(text), "SCORE %d", DukeMatch_GetScore(playerNum));
    RedSplit_DrawMinimalHudText(view, x, y, text, TEXT_XRIGHT, textScale, space);
    y += lineHeight;

    Bsnprintf(text, sizeof(text), "PLACE %d OF %d", rank, outOf);
    RedSplit_DrawMinimalHudText(view, x, y, text, TEXT_XRIGHT, textScale, space);
    y += lineHeight;

    int32_t const timeLeft = DukeMatch_TimeLeftSeconds();
    if (timeLeft >= 0)
    {
        Bsnprintf(text, sizeof(text), "TIME %d:%02d", timeLeft / 60, timeLeft % 60);
        RedSplit_DrawMinimalHudText(view, x, y, text, TEXT_XRIGHT, textScale, space);
    }

    int32_t const lives = DukeMatch_LivesLeft(playerNum);
    if (lives >= 0)
    {
        if (DukeMatch_IsEliminated(playerNum))
            RedSplit_DrawMinimalHudText(centerView ? *centerView : view, 160, 44, "ELIMINATED", TEXT_XCENTER, layout.ammoTextScale);
        else
        {
            Bsnprintf(text, sizeof(text), "LIVES %d", lives);
            RedSplit_DrawMinimalHudText(view, x, y, text, TEXT_XRIGHT, textScale, space);
        }
    }
}

void RedSplit_DrawDukeMatchHudFullScreen(void)
{
    if (!g_redSplitDukeMatchMode || (g_player[myconnectindex].ps->gm & MODE_MENU))
        return;

    // The minimal HUD layout is made for split-screen views; laid out for the top half of the
    // screen, the lines get the same size and corner as in a two-player game.
    RedSplitViewport_t const view = { 0, 0, xdim - 1, (ydim >> 1) - 1 };
    RedSplit_DrawDukeMatchHudForPlayer(screenpeek, view);
}

// STARLIGHT MALL (level 34, the new episode's first map) is an alpha. In Duke Match and Survival it
// says so in every view for the first 6 seconds of the level, in amber, above the crosshair: in a
// split view Survival's banners go below it, full screen higher up, and the corner lines stay in
// the top right (in a quarter view they reach in beside it, so there it goes on the left). The
// level's title, which would cross it in the lower views, is left out.
int32_t RedSplit_MallAlpha(void)
{
    return REALITY && rt_levelnum == RT_CUSTOMLEVEL_FIRST && (g_survivalMode || g_redSplitDukeMatchMode);
}

#define REDSPLIT_ALPHA_PAL (MAXPALOOKUPS - RESERVEDPALS - 2)  // (the HUD text's tint in a quarter view)

// view: one whose middle is the crosshair (a split view, a tall view's middle band or a band of the
// top half's size across the middle of the screen). tall: it is a tall view's band (the corner
// lines are higher up, in the band above).
static void RedSplit_DrawMallAlphaBanner(RedSplitViewport_t const &view, int32_t const tall = 0)
{
    DukePlayer_t const * const ps = g_player[myconnectindex].ps;
    if (!RedSplit_MallAlpha() || ps == nullptr || ps->player_par >= 6 * REALGAMETICSPERSEC || (ps->gm & MODE_MENU)
        || DukeMatch_ScoreboardVisible())
        return;

    RedSplitMinimalHudLayout_t const layout = RedSplit_MinimalHudLayout(view);
    int32_t const quarter = RedSplit_IsQuarterViewport(view);
    int32_t const onLeft = quarter && !tall;
    int32_t const x = onLeft ? layout.healthIconX : 160;
    int32_t const align = onLeft ? 0 : TEXT_XCENTER;
    int32_t const y = 24;
    int32_t const lineHeight = quarter ? 9 : 8;
    int32_t const space = quarter ? 7 : 11;

    // A quarter view draws HUD text sprite by sprite, in a tinted palette; a larger one as N64
    // text, in the colour set here.
#ifdef USE_OPENGL
    hicsetpalettetint(REDSPLIT_ALPHA_PAL, 255, 192, 0, 0, 0, 0, HICTINT_USEONART);
#endif
    if (!quarter)
    {
        RT_DisablePolymost(0);
        RT_RotateSpriteSetColor(255, 192, 0, 256);
    }
    RedSplit_DrawMinimalHudText(view, x, y, "STARLIGHT MALL", align | TEXT_N64NOPAL, layout.ammoTextScale, space, REDSPLIT_ALPHA_PAL);
    RedSplit_DrawMinimalHudText(view, x, y + lineHeight + 3, "ALPHA - WORK IN PROGRESS", align | TEXT_N64NOPAL,
                                scale(layout.ammoTextScale, 75, 100), space, REDSPLIT_ALPHA_PAL);
    if (!quarter)
        RT_EnablePolymost();
}

void RedSplit_DrawMallAlphaBannerFullScreen(void)
{
    // A band of the top half's size across the middle of the screen, as Survival's arrows' text.
    RedSplitViewport_t const band = { 0, ydim >> 2, xdim - 1, (ydim >> 2) + (ydim >> 1) - 1 };
    RedSplit_DrawMallAlphaBanner(band);
}

// The HUD text x (in the view's 320 wide space) that lands on screen pixel px. HUD text keeps a
// 4:3 shape, which squeezes horizontal offsets on a wide screen.
static int32_t RedSplit_HudXForScreenX(RedSplitViewport_t const &view, float const px)
{
    float const k = (4 * ydim <= 3 * xdim) ? (ydim * 4.f / 3.f) / (float)xdim : 1.f;
    float const w = (float)RedSplit_ViewWidth(view);
    if (RedSplit_IsQuarterViewport(view))
    {
        float const cx = (view.x1 + view.x2) * 0.5f + 1.f;
        return (int32_t)(160.f + (px - cx) * 320.f / (w * k));
    }
    float const off = (float)xdim * (1.f - k) * 0.5f;
    return (int32_t)(((px - off) / k - view.x1) * 320.f / w);
}

// The screen pixel HUD text x lands on (RedSplit_HudXForScreenX the other way round).
static float RedSplit_ScreenXForHudX(RedSplitViewport_t const &view, float const x)
{
    float const k = (4 * ydim <= 3 * xdim) ? (ydim * 4.f / 3.f) / (float)xdim : 1.f;
    float const w = (float)RedSplit_ViewWidth(view);
    if (RedSplit_IsQuarterViewport(view))
        return (view.x1 + view.x2) * 0.5f + 1.f + (x - 160.f) * w * k / 320.f;
    return (float)xdim * (1.f - k) * 0.5f + k * (view.x1 + x * w / 320.f);
}

// Survival: a world point through a view's camera: clip coordinates x, y and w (w <= 0: behind).
static void RedSplit_ViewClip(RedSplitViewCamera_t const &cam, float const wx, float const wy, float const wz, float *const out)
{
    float const x = wx * 0.25f, y = wy * 0.25f, z = wz * (1.f / 64.f);
    float const *const m = cam.m;
    out[0] = m[0] * x + m[4] * y + m[8] * z + m[12];
    out[1] = m[1] * x + m[5] * y + m[9] * z + m[13];
    out[2] = m[3] * x + m[7] * y + m[11] * z + m[15];
}

// Each player's marks as last drawn: what keeps them steady from frame to frame.
struct RedSplitMarkState_t
{
    int32_t sprite;    // the enemy + 1 (0: free)
    int32_t side;      // straight behind the player: the edge its chevron keeps to (-1 left, 1 right, 0 none yet)
    int32_t onScreen;  // 1: the mark is on the enemy, 0: a chevron at the edge, -1: not drawn yet
};
#define REDSPLIT_MAX_MARKS 8  // the extra life, 3 enemies and 3 team mates
static RedSplitMarkState_t g_redSplitMarkState[MAXPLAYERS][REDSPLIT_MAX_MARKS];

// Team mates out of plain view get a small, soft blue mark (Survival, and the co-op campaign; never
// Duke Match). Plain view as for Survival's enemy marks: within 40 m, on the view and not hidden
// (their head or chest in sight; anywhere within 2 m). Checked 4 times a second: a team mate gets a
// mark after 0.75 s out of plain view and loses it once in plain view at two checks in a row.
#define REDSPLIT_ALLY_METER    358       // build units in a metre
#define REDSPLIT_ALLY_FEET     (40 << 8) // a player's feet below their eyes (as their sprite is drawn)
struct RedSplitAllySight_t
{
    int32_t checkClock;  // totalclock at the last check
    uint8_t valid, marked, plainRun, hiddenRun;
};
static RedSplitAllySight_t g_redSplitAllySight[MAXPLAYERS][MAXPLAYERS];

static int32_t RedSplit_AllyInPlainView(int32_t const viewer, int32_t const ally, vec3_t const &shift)
{
    DukePlayer_t const *const vps = g_player[viewer].ps;
    DukePlayer_t const *const aps = g_player[ally].ps;
    int32_t const dist = FindDistance2D(aps->pos.x + shift.x - vps->pos.x, aps->pos.y + shift.y - vps->pos.y);
    if (dist >= 40 * REDSPLIT_ALLY_METER || (unsigned)vps->cursectnum >= (unsigned)numsectors
        || (unsigned)aps->cursectnum >= (unsigned)numsectors)
        return 0;
    int32_t const chestZ = aps->pos.z + (16 << 8);
    RedSplitViewCamera_t const &cam = g_redSplitViewCamera[viewer];
    if (cam.valid && dist > 2 * REDSPLIT_ALLY_METER)
    {
        // On the view, as the camera draws them.
        float c[3];
        RedSplit_ViewClip(cam, (float)(aps->pos.x + shift.x), (float)(aps->pos.y + shift.y), (float)(chestZ + shift.z), c);
        if (c[2] <= 1.f || fabsf(c[0]) > c[2] || fabsf(c[1]) > c[2])
            return 0;
    }
    return cansee(vps->pos.x, vps->pos.y, vps->pos.z, vps->cursectnum, aps->pos.x, aps->pos.y, aps->pos.z, aps->cursectnum)
           || cansee(vps->pos.x, vps->pos.y, vps->pos.z, vps->cursectnum, aps->pos.x, aps->pos.y, chestZ, aps->cursectnum);
}

static int32_t RedSplit_CoopAllyAlive(DukePlayer_t const *const ps)
{
    spritetype const *const s = &sprite[ps->i];
    return s->extra > 0 && ps->dead_flag == 0 && s->statnum != MAXSTATUS && (s->cstat & 32768) == 0;
}

// This player's marks on their team mates (Survival_AllyMarkSpot says who in Survival).
static int32_t RedSplit_AllyMarkers(int32_t const viewer, SurvivalMarker_t *const markers, int32_t const maxMarkers)
{
    int32_t const playerCount = g_fakeMultiMode > 1 ? min<int32_t>(g_fakeMultiMode, MAXPLAYERS) : 1;
    int32_t const coop = !g_survivalMode && ud.coop == 1;
    if ((unsigned)viewer >= MAXPLAYERS || g_redSplitDukeMatchMode || (!g_survivalMode && !coop) || playerCount < 2 || maxMarkers <= 0
        || g_player[viewer].ps == nullptr)
        return 0;

    DukePlayer_t const *const vps = g_player[viewer].ps;
    int32_t const clock = (int32_t)totalclock;
    int32_t n = 0;
    for (int32_t q = 0; q < playerCount; ++q)
    {
        if (q == viewer)
            continue;
        RedSplitAllySight_t &st = g_redSplitAllySight[viewer][q];
        DukePlayer_t const *const aps = g_player[q].ps;
        vec3_t shift = { 0, 0, 0 };
        int32_t on = aps != nullptr && vps->newowner < 0;
        if (on && g_survivalMode)
            on = Survival_AllyMarkSpot(viewer, q, &shift);
        else if (on)
        {
            // Co-op: both up, on the same side of a water surface (no mark rather than a wrong one).
            int32_t const vs = sprite[vps->i].sectnum, as = sprite[aps->i].sectnum;
            on = RedSplit_CoopAllyAlive(vps) && RedSplit_CoopAllyAlive(aps) && (unsigned)vs < (unsigned)numsectors
                 && (unsigned)as < (unsigned)numsectors && (sector[vs].lotag == ST_2_UNDERWATER) == (sector[as].lotag == ST_2_UNDERWATER);
        }
        if (!on)
        {
            st = {};
            continue;
        }

        if (!st.valid || (uint32_t)(clock - st.checkClock) >= 30u)  // (a new level sets the clock back)
        {
            st.valid = 1;
            st.checkClock = clock;
            if (RedSplit_AllyInPlainView(viewer, q, shift))
                st.plainRun = (uint8_t)min<int32_t>(st.plainRun + 1, 255), st.hiddenRun = 0;
            else
                st.hiddenRun = (uint8_t)min<int32_t>(st.hiddenRun + 1, 255), st.plainRun = 0;
            if (st.marked && st.plainRun >= 2)
                st.marked = 0;
            else if (!st.marked && st.hiddenRun >= 3)
                st.marked = 1;
        }
        if (!st.marked || n >= maxMarkers)
            continue;

        SurvivalMarker_t &m = markers[n++];
        m.x = aps->pos.x;
        m.y = aps->pos.y;
        m.z = aps->pos.z + REDSPLIT_ALLY_FEET;
        m.kind = SURVIVAL_MARKER_ALLY;
        m.dist = FindDistance2D(aps->pos.x + shift.x - vps->pos.x, aps->pos.y + shift.y - vps->pos.y) / REDSPLIT_ALLY_METER;
        m.height = 0;
        m.here = 0;
        m.sprite = aps->i;
        m.halfH = (REDSPLIT_ALLY_FEET + 768) / 2;  // up to the top of their head
        m.gapZ = 1536;
        m.shiftX = shift.x, m.shiftY = shift.y, m.shiftZ = shift.z;
    }
    return n;
}

// Survival: marks on the enemies and the extra life Survival_HudMarkers gives. On the view (walls or
// not): a pulsing pointer over it, down at it, projected from where it is, with the way there in
// metres (and UP or DOWN) over the pointer. Off the view: a double chevron at the view's edge
// pointing at it, the metres beside it. Enemies yellow-orange, the extra life green ("LIFE"): the
// life only while the player sees it (Survival_HudMarkers) and on the view, never a chevron.
// Team mates (RedSplit_AllyMarkers) come last and give way to the rest: a smaller, steady, soft
// blue pointer or single chevron with "P2", left out where it would cover another mark, and its
// label left out where it has no room of its own.
// cornerLeft/cornerBottom: the corner block (wave, enemies, lives) in textView.
// avoid: boxes the labels keep clear of (screen pixels: centre x, y, half width, half height).
static void RedSplit_DrawEnemyMarks(int32_t const playerNum, SurvivalMarker_t const *const markers, int32_t const count,
                                    RedSplitViewport_t const &arrowView, RedSplitViewport_t const &textView, int32_t const cornerLeft,
                                    int32_t const cornerBottom, float const (*const avoid)[4], int32_t const avoidCount)
{
    if ((unsigned)playerNum >= MAXPLAYERS || !g_redSplitViewCamera[playerNum].drawn)
        return;  // (no 3D picture under them this frame: the full map, a black view)

    RedSplitViewCamera_t const &cam = g_redSplitViewCamera[playerNum];
    DukePlayer_t const *const ps = g_player[playerNum].ps;
    float const w = (float)RedSplit_ViewWidth(arrowView), h = (float)RedSplit_ViewHeight(arrowView);
    // A tall arrow view (2P Split Vertical) keeps the marks' size of the other split views.
    int32_t const tallArrowView = RedSplit_IsTallRect(RedSplit_ViewWidth(arrowView), RedSplit_ViewHeight(arrowView));
    float const unit = tallArrowView ? min(min(w, h), (float)(ydim / 2)) : min(w, h);
    float const cx = arrowView.x1 + w * 0.5f, cy = arrowView.y1 + h * 0.5f;
    float const camW = (float)(cam.x2 - cam.x1 + 1), camH = (float)(cam.y2 - cam.y1 + 1);
    float const textW = (float)RedSplit_ViewWidth(textView), textH = (float)RedSplit_ViewHeight(textView);

    // Chevrons keep to a band inside the view's edge, above the health and ammo, and below the
    // corner block (wave, enemies, lives) at the top right.
    float const edgeL = arrowView.x1 + unit * 0.08f, edgeR = arrowView.x2 - unit * 0.08f;
    float const edgeT = arrowView.y1 + unit * 0.08f, edgeB = arrowView.y2 - unit * 0.2f;
    float const blockX = RedSplit_ScreenXForHudX(textView, (float)cornerLeft) - unit * 0.06f;
    float const blockY = textView.y1 + cornerBottom * textH / 100.f + unit * 0.06f;

    // A pulse about 1.6 times a second: the colour swings from yellow to orange-red, the pointer
    // bobs and the chevrons nudge outward.
    float const pulse = 0.5f + 0.5f * sinf((float)((int32_t)totalclock % 75) * (6.2831853f / 75.f));
    float const fill[4] = { 1.f, 0.86f - 0.5f * pulse, 0.12f - 0.08f * pulse, 0.95f };
    float const fillDim[4] = { fill[0], fill[1], fill[2], 0.7f };
    float const lifeFill[4] = { 0.2f + 0.5f * pulse, 1.f, 0.2f + 0.45f * pulse, 0.95f };  // green to pale green
    float const lifeFillDim[4] = { lifeFill[0], lifeFill[1], lifeFill[2], 0.7f };
    float const allyFill[4] = { 0.42f, 0.7f, 1.f, 0.75f };  // soft blue, steady
    float const allyDark[4] = { 0.f, 0.02f, 0.08f, 0.5f };
    // The metres over a pointer: this many HUD pixels above it.
    float const textGap = 4.f * (float)RedSplit_ViewHeight(textView) / 100.f;
    float const dark[4] = { 0.05f, 0.02f, 0.f, 0.8f };
    float const edge = max(unit * 0.005f, 1.5f);

    struct Label
    {
        float x, y;
        char  text[24];
    };
    Label labels[REDSPLIT_MAX_MARKS];
    int32_t labelCount = 0;
    RedSplitMarkState_t next[REDSPLIT_MAX_MARKS] = {};
    int32_t nextCount = 0;
    int32_t const viewAng = fix16_to_int(ps->q16ang) & 2047;

    // The extra life first, then the enemies nearest first, then team mates: where two marks would
    // land on top of each other, the first one's is drawn.
    int32_t order[REDSPLIT_MAX_MARKS], orderCount = 0, lifeCount = 0;
    for (int32_t i = 0; i < count && orderCount < REDSPLIT_MAX_MARKS; ++i)
        if (markers[i].kind == SURVIVAL_MARKER_LIFE)
            order[orderCount++] = i, ++lifeCount;
    for (int32_t i = 0; i < count && orderCount < REDSPLIT_MAX_MARKS; ++i)
    {
        if (markers[i].kind != SURVIVAL_MARKER_ENEMY)
            continue;
        int32_t j = orderCount++;
        for (; j > lifeCount && markers[order[j - 1]].dist > markers[i].dist; --j)
            order[j] = order[j - 1];
        order[j] = i;
    }
    for (int32_t i = 0; i < count && orderCount < REDSPLIT_MAX_MARKS; ++i)
        if (markers[i].kind == SURVIVAL_MARKER_ALLY)
            order[orderCount++] = i;
    float drawnX[REDSPLIT_MAX_MARKS], drawnY[REDSPLIT_MAX_MARKS], drawnR[REDSPLIT_MAX_MARKS];
    int32_t drawnCount = 0;

    // A label goes where it clears the view's edges, the corner block, the boxes given (the centre
    // banner), the marks and labels already placed and (if it can) the gun, low and right of the
    // middle.
    float boxX[4 + REDSPLIT_MAX_MARKS], boxY[4 + REDSPLIT_MAX_MARKS], boxW[4 + REDSPLIT_MAX_MARKS], boxH[4 + REDSPLIT_MAX_MARKS];
    int32_t boxCount = 0;
    for (int32_t i = 0; i < avoidCount && boxCount < 4; ++i)
        boxX[boxCount] = avoid[i][0], boxY[boxCount] = avoid[i][1], boxW[boxCount] = avoid[i][2], boxH[boxCount++] = avoid[i][3];
    float gunX1 = RedSplit_ScreenXForHudX(textView, 150.f), gunX2 = RedSplit_ScreenXForHudX(textView, 290.f);
    float gunY = textView.y1 + 46.f * textH / 100.f;
    if (tallArrowView)
    {
        // Where a tall view draws the gun: N64 x 150..290, from y 116 down, moved in as the view
        // moves a right-hand weapon.
        float unused;
        float const pullIn = RT_RedSplitTallPullIn(arrowView.x1, arrowView.y1, arrowView.x2, arrowView.y2);
        RT_RedSplitTallPoint(arrowView.x1, arrowView.y1, arrowView.x2, arrowView.y2, 150.f - pullIn, 116.f, &gunX1, &gunY);
        RT_RedSplitTallPoint(arrowView.x1, arrowView.y1, arrowView.x2, arrowView.y2, 290.f - pullIn, 116.f, &gunX2, &unused);
    }
    auto clear = [&](float const x, float const y, float const hw, float const hh, int32_t const gun) {
        if (x - hw < arrowView.x1 + 1.f || x + hw > arrowView.x2 - 1.f || y - hh < arrowView.y1 + 1.f || y + hh > arrowView.y2 - 1.f)
            return false;
        if (x + hw > blockX + unit * 0.06f && y - hh < blockY - unit * 0.06f - 0.5f)
            return false;
        if (gun && y + hh > gunY && x + hw > gunX1 && x - hw < gunX2)
            return false;
        for (int32_t b = 0; b < boxCount; ++b)
            if (fabsf(x - boxX[b]) < hw + boxW[b] + 2.f && fabsf(y - boxY[b]) < hh + boxH[b] + 2.f)
                return false;
        for (int32_t d = 0; d + 1 < drawnCount; ++d)  // (the last one drawn is the label's own)
            if (fabsf(x - drawnX[d]) < hw + drawnR[d] && fabsf(y - drawnY[d]) < hh + drawnR[d])
                return false;
        return true;
    };
    // (A team mate's mark also keeps off the centre banner and the labels placed so far.)
    auto overlaps = [&](float const x, float const y, float const r, int32_t const ally = 0) {
        for (int32_t d = 0; d < drawnCount; ++d)
            if (fabsf(x - drawnX[d]) < max(r, drawnR[d]) && fabsf(y - drawnY[d]) < max(r, drawnR[d]))
                return true;
        for (int32_t b = 0; ally && b < boxCount; ++b)
            if (fabsf(x - boxX[b]) < r + boxW[b] && fabsf(y - boxY[b]) < r + boxH[b])
                return true;
        return false;
    };

    if (!RedSplit_ScreenTrisBegin())
        return;

    for (int32_t o = 0; o < orderCount; ++o)
    {
        SurvivalMarker_t const &m = markers[order[o]];
        int32_t const life = m.kind == SURVIVAL_MARKER_LIFE;
        int32_t const ally = m.kind == SURVIVAL_MARKER_ALLY;
        float const *const markFill = ally ? allyFill : life ? lifeFill : fill;
        float const *const markFillDim = ally ? allyFill : life ? lifeFillDim : fillDim;
        float const *const markDark = ally ? allyDark : dark;
        float const markPulse = ally ? 0.f : pulse;  // (a team mate's mark stays still)

        RedSplitMarkState_t st = { m.sprite + 1, 0, -1 };
        for (RedSplitMarkState_t const &old : g_redSplitMarkState[playerNum])
            if (old.sprite == m.sprite + 1)
                st = old;

        // Where it is between game tics, as the game draws it.
        vec3_t pos = { m.x, m.y, m.z };
        if (ally && (unsigned)m.sprite < MAXSPRITES)
        {
            // (A player's sprite is drawn between their last two positions.)
            DukePlayer_t const *const aps = g_player[P_Get(m.sprite)].ps;
            pos.x = aps->opos.x + mulscale16(aps->pos.x - aps->opos.x, cam.smoothRatio);
            pos.y = aps->opos.y + mulscale16(aps->pos.y - aps->opos.y, cam.smoothRatio);
            pos.z = aps->opos.z + mulscale16(aps->pos.z - aps->opos.z, cam.smoothRatio) + REDSPLIT_ALLY_FEET;
        }
        else if ((unsigned)m.sprite < MAXSPRITES)
        {
            vec3_t const &old = actor[m.sprite].bpos;
            pos.x = old.x + mulscale16(m.x - old.x, cam.smoothRatio);
            pos.y = old.y + mulscale16(m.y - old.y, cam.smoothRatio);
            pos.z = old.z + mulscale16(m.z - old.z, cam.smoothRatio);
        }
        pos.x += m.shiftX, pos.y += m.shiftY, pos.z += m.shiftZ;

        float c[3] = { 0.f, 0.f, 0.f };
        float sx = cx, sy = cy;
        int32_t onScreen = 0;
        if (cam.valid)
        {
            RedSplit_ViewClip(cam, (float)pos.x, (float)pos.y, (float)(pos.z - m.halfH), c);
            if (c[2] > 1.f)
            {
                sx = cam.x1 + (c[0] / c[2] + 1.f) * 0.5f * camW;
                sy = cam.y1 + (1.f - c[1] / c[2]) * 0.5f * camH;
                // Near the edge it gets a chevron. (Some give either way, so it does not flip
                // between the two there.)
                float const in = st.onScreen == 1 ? unit * 0.05f : unit * 0.1f;
                onScreen = sx > arrowView.x1 + in && sx < arrowView.x2 - in && sy > arrowView.y1 + in && sy < arrowView.y2 - in;
            }
        }
        st.onScreen = onScreen;
        if (life && !onScreen)
        {
            // (The extra life: a mark only on it, in sight on the view; never a chevron to it.)
            next[nextCount++] = st;
            continue;
        }

        char text[24];
        if (ally)
            Bsnprintf(text, sizeof(text), "P%d", P_Get(m.sprite) + 1);
        else if (life && m.here)
            Bstrncpyz(text, "LIFE HERE", sizeof(text));
        else
            Bsnprintf(text, sizeof(text), "%s%d M", life ? "LIFE " : "", m.dist);  // (the arrow shows up or down)
        float const textUnit = (float)min(RedSplit_ViewWidth(textView), RedSplit_ViewHeight(textView));
        // (A short "P2" has no narrow space in it: a little more room, so it never touches a label beside it.)
        float const halfTextW = ((float)strlen(text) + (ally ? 0.5f : 0.f)) * 0.02f * textUnit, halfTextH = 0.025f * textUnit;
        float lx, ly;
        float slideX = 1.f, slideY = 0.f;  // the way the label slides to clear the rest (see below)
        float besideX = 0.f, besideY = 0.f, besideOff = 0.f;  // a pointer's: beside it, if not over it

        if (onScreen)
        {
            // Where its head and feet are on the view (its own height as drawn).
            float topY = sy - unit * 0.05f, footY = sy + unit * 0.05f;
            float ct[3], cb[3], cg[3];
            RedSplit_ViewClip(cam, (float)pos.x, (float)pos.y, (float)(pos.z - 2 * m.halfH), ct);
            RedSplit_ViewClip(cam, (float)pos.x, (float)pos.y, (float)pos.z, cb);
            if (ct[2] > 1.f && cb[2] > 1.f)
            {
                topY = cam.y1 + (1.f - ct[1] / ct[2]) * 0.5f * camH;
                footY = cam.y1 + (1.f - cb[1] / cb[2]) * 0.5f * camH;
            }
            // The pointer's tip over its head (m.gapZ: half as far as it used to be), at least a little
            // far away, bobbing with the pulse. Never off the view top.
            float tipY = topY - unit * 0.012f;
            RedSplit_ViewClip(cam, (float)pos.x, (float)pos.y, (float)(pos.z - 2 * m.halfH - m.gapZ), cg);
            if (cg[2] > 1.f)
                tipY = min(tipY, cam.y1 + (1.f - cg[1] / cg[2]) * 0.5f * camH);
            float const tri = unit * (ally ? 0.016f : 0.022f);
            tipY = max(tipY - unit * 0.008f * markPulse, arrowView.y1 + 2.f + tri * 1.3f + edge * 2.f);
            float const pointerTop = tipY - tri * 1.3f - edge;
            // (What a team mate's mark must not cover is its pointer; an enemy's, the enemy too.)
            float const r = ally ? tri * 1.6f : max((footY - topY) * 0.5f, unit * 0.04f);
            float const markY = ally ? tipY - tri * 0.65f : sy;
            if (overlaps(sx, markY, r, ally))
            {
                next[nextCount++] = st;
                continue;
            }
            drawnX[drawnCount] = sx, drawnY[drawnCount] = markY, drawnR[drawnCount++] = r;

            // A pointer on top, down at it. (No frame round the enemy: the pointer shows it.)
            for (int32_t pass = 0; pass < 2; ++pass)
            {
                float const e = pass == 0 ? edge : 0.f;
                float const *const col = pass == 0 ? markDark : markFill;
                RedSplit_ScreenTri(sx - tri - e * 1.6f, tipY - tri * 1.3f - e, sx + tri + e * 1.6f, tipY - tri * 1.3f - e, sx,
                                   tipY + e * 1.8f, col);
            }

            // The metres over the pointer, always (never under the enemy); at the view's top, beside
            // the pointer.
            besideX = sx, besideY = (pointerTop + tipY) * 0.5f, besideOff = tri + halfTextW + unit * 0.015f;
            lx = sx;
            ly = pointerTop - textGap - halfTextH;
            if (ly - halfTextH < arrowView.y1 + 2.f)
            {
                ly = arrowView.y1 + 2.f + halfTextH;
                if (ly + halfTextH > pointerTop - 1.f)
                {
                    float const side = sx + tri + 2.f * halfTextW + unit * 0.03f < arrowView.x2 ? 1.f : -1.f;
                    lx = sx + side * (tri + halfTextW + unit * 0.015f);
                }
            }
        }
        else
        {
            // The way to turn: right or left, up or down (behind the player, its side counts most).
            float dx, dy;
            if (cam.valid && (c[0] != 0.f || c[1] != 0.f || c[2] != 0.f))
            {
                dx = c[0] * camW * 0.5f;
                dy = -c[1] * camH * 0.5f;
                if (c[2] <= 1.f)
                {
                    float const back = fabsf(c[2] - 1.f) * camW * 0.5f;
                    if (st.side == 0 || fabsf(dx) > back * 0.3f)
                        st.side = dx >= 0.f ? 1 : -1;
                    dx = st.side * (fabsf(dx) + back);
                }
                else
                    st.side = dx >= 0.f ? 1 : -1;
            }
            else
            {
                float const rel = (float)((getangle(pos.x - ps->pos.x, pos.y - ps->pos.y) - viewAng) & 2047) * (6.2831853f / 2048.f);
                dx = sinf(rel);
                dy = -cosf(rel);
            }
            float const len = sqrtf(dx * dx + dy * dy);
            float const nx = len > 0.f ? dx / len : 0.f, ny = len > 0.f ? dy / len : -1.f;

            // Out from the middle to the band's edge (below the corner block there).
            auto reach = [&](float const top) {
                float t = 1e9f;
                if (nx > 1e-4f)
                    t = min(t, (edgeR - cx) / nx);
                else if (nx < -1e-4f)
                    t = min(t, (edgeL - cx) / nx);
                if (ny > 1e-4f)
                    t = min(t, (edgeB - cy) / ny);
                else if (ny < -1e-4f)
                    t = min(t, (top - cy) / ny);
                return max(t, 0.f);
            };
            float t = reach(edgeT);
            if (cx + nx * t > blockX && cy + ny * t < blockY)
                t = reach(max(edgeT, blockY));
            float const size = unit * (ally ? 0.045f : 0.06f);
            float const px = cx + nx * (t - size * 0.5f + size * 0.25f * markPulse), py = cy + ny * (t - size * 0.5f + size * 0.25f * markPulse);
            float const qx = -ny, qy = nx;
            slideX = qx, slideY = qy;
            if (overlaps(px, py, size * 1.4f, ally))
            {
                next[nextCount++] = st;
                continue;
            }
            drawnX[drawnCount] = px, drawnY[drawnCount] = py, drawnR[drawnCount++] = size * 1.4f;

            // Two chevrons, the outer one first in line (a team mate: one).
            for (int32_t pass = 0; pass < 2; ++pass)
            {
                for (int32_t k = ally ? 0 : 1; k >= 0; --k)
                {
                    float const s = size * (k ? 0.8f : 1.f);
                    float const ox = px - nx * size * 0.75f * k, oy = py - ny * size * 0.75f * k;
                    float const grow = pass == 0 ? 1.f + 3.f * edge / s : 1.f;
                    float const gx = ox - nx * s * 0.15f, gy = oy - ny * s * 0.15f;  // what it grows around
                    auto at = [&](float const along, float const across, float *const outX, float *const outY) {
                        float const x = ox + nx * s * along + qx * s * across, y = oy + ny * s * along + qy * s * across;
                        *outX = gx + (x - gx) * grow;
                        *outY = gy + (y - gy) * grow;
                    };
                    float tx, ty, ax, ay, bx, by, mx, my;
                    at(0.5f, 0.f, &tx, &ty);      // tip
                    at(-0.5f, 0.62f, &ax, &ay);   // wings
                    at(-0.5f, -0.62f, &bx, &by);
                    at(-0.05f, 0.f, &mx, &my);    // notch
                    float const *const col = pass == 0 ? markDark : (k ? markFillDim : markFill);
                    RedSplit_ScreenTri(tx, ty, ax, ay, mx, my, col);
                    RedSplit_ScreenTri(tx, ty, mx, my, bx, by, col);
                }
            }

            // The metres inside the chevrons.
            float const out = size * 1.45f + halfTextW * fabsf(nx) + halfTextH * fabsf(ny);
            lx = px - nx * out;
            ly = py - ny * out;
        }

        // Inside the view, clear of the corner block (a chevron's under it; a pointer's slides aside).
        lx = clamp(lx, arrowView.x1 + halfTextW + 2.f, arrowView.x2 - halfTextW - 2.f);
        ly = clamp(ly, arrowView.y1 + halfTextH + 2.f, arrowView.y2 - halfTextH - 2.f);
        if (!onScreen && lx + halfTextW > blockX + unit * 0.06f && ly - halfTextH < blockY - unit * 0.06f)
            ly = blockY - unit * 0.06f + halfTextH + 1.f;
        // Clear of the rest: slid along the view's edge (a chevron) or sideways (a pointer, so it
        // stays over it), as little as it takes. (The gun only if it can.)
        auto place = [&](int32_t const gun) {
            if (clear(lx, ly, halfTextW, halfTextH, gun))
                return true;
            float const step = (fabsf(slideX) * halfTextW + fabsf(slideY) * halfTextH) * 0.5f;
            for (int32_t k = 1; k <= 12; ++k)
                for (int32_t sgn = 1; sgn >= -1; sgn -= 2)
                {
                    float const x = lx + slideX * step * k * sgn, y = ly + slideY * step * k * sgn;
                    if (clear(x, y, halfTextW, halfTextH, gun))
                        return lx = x, ly = y, true;
                }
            return false;
        };
        int32_t labelled = 1;
        if (!place(1))
        {
            // A pointer's metres with no room over it (the banner's there): beside it, if there's
            // room there; else over it anyway (a team mate's "P2": left out).
            float const overX = lx, overY = ly;
            int32_t placed = 0;
            for (int32_t sgn = 1; besideOff > 0.f && sgn >= -1 && !placed; sgn -= 2)
            {
                lx = besideX + sgn * besideOff, ly = besideY;
                placed = place(1);
            }
            if (!placed && ally)
                labelled = 0;
            else if (!placed)
            {
                lx = overX, ly = overY;
                place(0);
            }
        }
        if (labelled && boxCount < 4 + REDSPLIT_MAX_MARKS)
            boxX[boxCount] = lx, boxY[boxCount] = ly, boxW[boxCount] = halfTextW, boxH[boxCount++] = halfTextH;
        if (labelled && labelCount < REDSPLIT_MAX_MARKS)
        {
            labels[labelCount].x = lx;
            labels[labelCount].y = ly;
            Bstrncpyz(labels[labelCount].text, text, sizeof(labels[labelCount].text));
            ++labelCount;
        }
        next[nextCount++] = st;
    }

    RedSplit_ScreenTrisEnd();
    Bmemcpy(g_redSplitMarkState[playerNum], next, sizeof(next));

    RedSplitMinimalHudLayout_t const layout = RedSplit_MinimalHudLayout(textView);
    int32_t const space = RedSplit_IsQuarterViewport(textView) ? 7 : 11;
    int32_t const lvH = RedSplit_ViewHeight(textView);
    for (int32_t i = 0; i < labelCount; ++i)
    {
        Label const &l = labels[i];
        // Full screen the HUD text's units are a band across the middle: the label gets a band
        // of the same size around it.
        RedSplitViewport_t lv = textView;
        if (lvH + 2 < (int32_t)h)
        {
            lv.y1 = clamp((int32_t)l.y - lvH / 2, arrowView.y1, arrowView.y2 + 1 - lvH);
            lv.y2 = lv.y1 + lvH - 1;
        }
        // (HUD text x runs past 0 and 320 on a wide view: the view's own edges bound it.)
        float const halfTextW = (float)strlen(l.text) * 0.02f * min(textW, textH);
        int32_t const vx = clamp(RedSplit_HudXForScreenX(lv, l.x), RedSplit_HudXForScreenX(lv, arrowView.x1 + halfTextW + 2.f),
                                 RedSplit_HudXForScreenX(lv, arrowView.x2 - halfTextW - 2.f));
        int32_t const vy = clamp(scale((int32_t)l.y - lv.y1, 100, lvH) - 3, 1, 93);
        RedSplit_DrawMinimalHudText(lv, vx, vy, l.text, TEXT_XCENTER, scale(layout.ammoTextScale, 75, 100), space);
    }
}

// Survival: the marks on the extra life and the enemies (RedSplit_DrawEnemyMarks).
// arrowView: the 3D view; textView: where HUD text goes; bannerTop/bannerBottom: the band the
// centre banner takes in textView (INT32_MIN: none; it may be above textView), kept free of the labels.
static void RedSplit_DrawSurvivalMarkers(int32_t const playerNum, RedSplitViewport_t const &arrowView, RedSplitViewport_t const &textView,
                                         int32_t const bannerTop, int32_t const bannerBottom, int32_t const bannerHalfWidth,
                                         int32_t const cornerLeft, int32_t const cornerBottom)
{
    SurvivalMarker_t markers[REDSPLIT_MAX_MARKS];
    int32_t count = Survival_HudMarkers(playerNum, markers, 4);
    count = max<int32_t>(count, 0);
    count += RedSplit_AllyMarkers(playerNum, markers + count, REDSPLIT_MAX_MARKS - count);
    if (count <= 0)
        return;

    // The labels keep clear of the centre banner (its box in screen pixels; 2 more below it, as a
    // label's letters stand a little higher than its box).
    float banner[1][4];
    int32_t bannerCount = 0;
    if (bannerTop != INT32_MIN)
    {
        float const textW = (float)RedSplit_ViewWidth(textView), textH = (float)RedSplit_ViewHeight(textView);
        float const y1 = textView.y1 + bannerTop * textH / 100.f, y2 = textView.y1 + (bannerBottom + 2) * textH / 100.f;
        float const x1 = textView.x1 + (160 - bannerHalfWidth) * textW / 320.f, x2 = textView.x1 + (160 + bannerHalfWidth) * textW / 320.f;
        banner[0][0] = (x1 + x2) * 0.5f, banner[0][1] = (y1 + y2) * 0.5f, banner[0][2] = (x2 - x1) * 0.5f, banner[0][3] = (y2 - y1) * 0.5f;
        bannerCount = 1;
    }

    RedSplit_DrawEnemyMarks(playerNum, markers, count, arrowView, textView, cornerLeft, cornerBottom, banner, bannerCount);
}

// Co-op campaign: the team mates' marks as in Survival (there is no corner block or banner to keep
// clear of). arrowView: the 3D view; textView: where HUD text goes.
static void RedSplit_DrawCoopAllyMarks(int32_t const playerNum, RedSplitViewport_t const &arrowView, RedSplitViewport_t const &textView)
{
    if (g_survivalMode || g_redSplitDukeMatchMode || ud.coop != 1 || (g_player[myconnectindex].ps->gm & MODE_MENU))
        return;
    SurvivalMarker_t markers[REDSPLIT_MAX_MARKS];
    int32_t const count = RedSplit_AllyMarkers(playerNum, markers, REDSPLIT_MAX_MARKS);
    if (count > 0)
        RedSplit_DrawEnemyMarks(playerNum, markers, count, arrowView, textView, 100000, -100000, nullptr, 0);
}

// Survival: wave, enemies left (or seconds to the next wave) and lives in the top right corner;
// wave announcements and a dead player's choice in the middle of the view (in a split view below
// the crosshair, which sits in the middle; full screen, well above it).
// How a Survival HUD is laid out: in a split view; full screen (one player: the corner block in the
// top half, arrows around the whole screen, their text in a band across the middle); or in a tall
// view (2P Split Vertical: the corner block in the top band, arrows around the whole view, the
// banner and the arrows' text in the middle band).
enum
{
    REDSPLIT_SURVIVALHUD_SPLIT,
    REDSPLIT_SURVIVALHUD_FULL,
    REDSPLIT_SURVIVALHUD_TALL,
};

// Survival's kill streak at the top left of a view, from the corner block's first line down: the
// status bar's digits (RT_PrintNumber's), twice as tall as the corner block's letters, tinted the
// way the status bar tints its numbers (RT_RotateSpriteSetColor): white, warming through its
// yellow (255,255,64) to its red (255,64,64) at 12 and over, over a dark shadow that keeps it
// readable on light walls. When it goes up it pops: 70% bigger and flashing white (and so while
// it counts up), back in a third of a second, around its left edge.
static void RedSplit_DrawSurvivalStreak(RedSplitViewport_t const &view, int32_t const number, int32_t const alpha, int32_t const popTics)
{
    int32_t const zeroTile = 3689 + '0';
    if (!REALITY || tilesiz[zeroTile].y <= 0)
        return;

    char text[12];
    Bsnprintf(text, sizeof(text), "%d", number);

    // The pop, 1 to 0: big for most of its third of a second (1 - t^3); the flash, shorter.
    float big = 1.f, flash = 1.f;
    if (popTics >= 0)
    {
        float const t = min(((float)popTics + calc_smoothratio(totalclock, ototalclock) / 65536.f) / (REALGAMETICSPERSEC / 3.f), 1.f);
        big = 1.f - t * t * t;
        flash = (1.f - t) * (1.f - t);
    }
    float const pop = 1.f + 0.7f * big;

    // In pixels: 10 view units tall, 5 in from the top and left at rest (a unit: a hundredth of
    // the view's height); the shadow half a digit texel down and to the right.
    float const unit = (float)RedSplit_ViewHeight(view) / 100.f;
    float const height = 10.f * unit * pop;
    float const x = (float)view.x1 + 5.f * unit;
    float const y = (float)view.y1 + 10.f * unit - height * 0.5f;
    float const texel = height / (float)tilesiz[zeroTile].y;

    int32_t const warm = clamp((number - 2) * 512 / 10, 0, 512);
    int32_t const blue = 255 - (int32_t)((float)(min(warm, 256) * 191 / 256) * (1.f - flash));
    int32_t const green = 255 - (int32_t)((float)(max(warm - 256, 0) * 191 / 256) * (1.f - flash));

    int32_t const savedTextDrawing = g_redSplitQuoteTextDrawing;
    g_redSplitQuoteTextDrawing = 4;  // RT_RotateSpriteText: plain 320 x 200 screen coordinates
    RT_DisablePolymost(0);
    for (int32_t shadow = 1; shadow >= 0; --shadow)
    {
        if (shadow)
            RT_RotateSpriteSetColor(0, 0, 0, alpha * 3 / 4);
        else
            RT_RotateSpriteSetColor(255, green, blue, alpha);
        float const offset = shadow * texel * 0.5f;
        float digitX = x + offset;
        for (char const *ch = text; *ch != '\0'; ++ch)
        {
            RT_RotateSpriteText(digitX * 320.f / xdim, (y + offset) * 200.f / ydim, texel * 32000.f / xdim, texel * 20000.f / ydim, 3689 + *ch, 0, false);
            digitX += 4.f * texel;  // RT_PrintNumber's advance
        }
    }
    RT_EnablePolymost();
    g_redSplitQuoteTextDrawing = savedTextDrawing;
}

static void RedSplit_DrawSurvivalHudForPlayer(int32_t const playerNum, RedSplitViewport_t const &view,
                                              int32_t const mode = REDSPLIT_SURVIVALHUD_SPLIT,
                                              RedSplitViewport_t const *const arrowView = nullptr, RedSplitViewport_t const *const textView = nullptr)
{
    if (!g_survivalMode || (unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return;

    RedSplitMinimalHudLayout_t const layout = RedSplit_MinimalHudLayout(view);
    int32_t const textScale = scale(layout.ammoTextScale, 75, 100);
    int32_t const lineHeight = RedSplit_IsQuarterViewport(view) ? 9 : 8;
    int32_t const space = RedSplit_IsQuarterViewport(view) ? 7 : 11;
    int32_t const fullScreen = mode == REDSPLIT_SURVIVALHUD_FULL;
    int32_t const tall = mode == REDSPLIT_SURVIVALHUD_TALL;

    // Under the pause menu (split views): no banner or markers across its rows.
    int32_t const underMenu = (g_player[myconnectindex].ps->gm & MODE_MENU) != 0;
    char line1[40], line2[40];
    int32_t const banner = Survival_HudBanner(playerNum, line1, line2, (int32_t)sizeof(line1)) && !underMenu;
    // (A down player's camera on a Duke. The cinematic one: at the bottom, off him, like a film's
    // subtitles, the second line on its bar, for as long as the bars are on. The camera behind in a
    // quarter or a wide view: just under the corner block, over his head however near a wall pulls
    // the camera (his eyes stay at the same height in the view, his body grows down from there). A
    // tall view's band clears him.)
    int32_t const downCam = Survival_DownCamera(playerNum);
    int32_t const bannerY = fullScreen ? 34 : tall ? 58 : downCam == 2 ? 80 : downCam ? 48 : 58;
    int32_t const bannerBottom = bannerY + (line2[0] ? 2 * lineHeight + 5 : lineHeight + 2);

    char lines[5][32];
    int32_t const lineCount = Survival_HudLines(playerNum, lines, 5);

    // A player waiting to enter sees only the text; a dead one a team mate's view, dimmed (less from
    // a camera behind him, not from the cinematic one).
    if (Survival_PlayerParked(playerNum))
        RedSplit_DrawBlackRectangle(tall ? *arrowView : view, 0, 0, 320, 100, 100);
    else if (Survival_WatchedPlayer(playerNum) >= 0)
    {
        if (downCam != 2)
            RedSplit_DrawBlackRectangle(tall ? *arrowView : view, 0, 0, 320, 100, downCam ? SV_DOWNCAM_DIM : 55);
    }
    else if (!underMenu)
    {
        // The banner and the corner block, in the units of the view the life's label goes in.
        RedSplitViewport_t const &labelView = textView ? *textView : view;
        int32_t const zoom = scale(65536, RedSplit_HudDrawScalePercent(view, layout.ammoTextScale), 100);
        int32_t const charSpacing = RedSplit_IsQuarterViewport(view) ? g_redSplitHudQuarterTextSpacing : g_redSplitHudTextSpacing;
        int32_t bannerHalf = 0, cornerWidth = 0;
        if (banner)
            bannerHalf = max(RedSplit_HudTextWidth(line1, zoom, charSpacing, space), RedSplit_HudTextWidth(line2, zoom, charSpacing, space)) / 2 + 4;
        int32_t const smallZoom = scale(65536, RedSplit_HudDrawScalePercent(view, textScale), 100);
        for (int32_t i = 0; i < lineCount; ++i)
            cornerWidth = max(cornerWidth, RedSplit_HudTextWidth(lines[i], smallZoom, charSpacing, space));
        int32_t bannerTop = banner ? bannerY - 2 : INT32_MIN, bannerEnd = bannerBottom;  // (full screen: above 0 once shifted)
        int32_t cornerLeft = layout.ammoTextX - cornerWidth - 2, cornerBottom = 5 + lineCount * lineHeight + 2;
        if (fullScreen || tall)
        {
            // view is the top half of the screen, labelView a band across the middle: the
            // same units, half a view lower. (A tall view draws its banner in labelView.)
            int32_t const shift = scale(labelView.y1 - view.y1, 100, RedSplit_ViewHeight(view));
            if (banner && fullScreen)
                bannerTop -= shift, bannerEnd -= shift;
            cornerBottom -= shift;
        }
        RedSplit_DrawSurvivalMarkers(playerNum, arrowView ? *arrowView : view, labelView, bannerTop, bannerEnd, bannerHalf, cornerLeft,
                                     cornerBottom);
    }
    // The cinematic camera: black bars across the top and the bottom of the view (under the text).
    if (downCam == 2)
    {
        RedSplitViewport_t const &barView = tall || fullScreen ? *arrowView : view;
        RedSplit_DrawBlackRectangle(barView, 0, 0, 320, SV_DOWNCAM_BAR, 100);
        RedSplit_DrawBlackRectangle(barView, 0, 100 - SV_DOWNCAM_BAR, 320, SV_DOWNCAM_BAR, 100);
    }
    for (int32_t i = 0; i < lineCount; ++i)
        RedSplit_DrawMinimalHudText(view, layout.ammoTextX, 5 + i * lineHeight, lines[i], TEXT_XRIGHT, textScale, space);

    int32_t streakAlpha = 0, streakPop = 0;
    int32_t const streak = underMenu ? 0 : Survival_HudStreak(playerNum, &streakAlpha, &streakPop);
    if (streak > 0)
        RedSplit_DrawSurvivalStreak(view, streak, streakAlpha, streakPop);

    if (banner)
    {
        RedSplitViewport_t const &bannerView = tall ? *textView : view;
        RedSplit_DrawMinimalHudText(bannerView, 160, bannerY, line1, TEXT_XCENTER, layout.ammoTextScale, space);
        if (line2[0])
            RedSplit_DrawMinimalHudText(bannerView, 160, bannerY + lineHeight + 3, line2, TEXT_XCENTER, textScale, space);
    }
}

void RedSplit_DrawSurvivalHudFullScreen(void)
{
    if (!g_survivalMode || (g_player[myconnectindex].ps->gm & MODE_MENU))
        return;

    // Arrows go around the crosshair of the whole screen; their text in a band of the same size
    // as the top half, centred.
    RedSplitViewport_t const view = { 0, 0, xdim - 1, (ydim >> 1) - 1 };
    RedSplitViewport_t const screen = { 0, 0, xdim - 1, ydim - 1 };
    RedSplitViewport_t const band = { 0, ydim >> 2, xdim - 1, (ydim >> 2) + (ydim >> 1) - 1 };
    RedSplit_DrawSurvivalHudForPlayer(screenpeek, view, REDSPLIT_SURVIVALHUD_FULL, &screen, &band);
}

static void RedSplit_HandleHudTuningInput(void)
{
#ifdef NDEBUG
    return;
#endif

    if (KB_KeyPressed(sc_Period))
    {
        g_redSplitHudTuningOpen = !g_redSplitHudTuningOpen;
        KB_ClearKeyDown(sc_Period);
    }

    if (!g_redSplitHudTuningOpen)
        return;

    g_redSplitDebugScreenType = clamp<int32_t>(g_redSplitDebugScreenType, 0, 1);
    if (g_redSplitDebugScreenType == 0)
    {
        g_redSplitHudDebugHealthIconX = &g_redSplitHudHealthIconX;
        g_redSplitHudDebugHealthIconY = &g_redSplitHudHealthIconY;
        g_redSplitHudDebugHealthIconScale = &g_redSplitHudHealthIconScale;
        g_redSplitHudDebugHealthTextX = &g_redSplitHudHealthTextX;
        g_redSplitHudDebugHealthTextY = &g_redSplitHudHealthTextY;
        g_redSplitHudDebugHealthTextScale = &g_redSplitHudHealthTextScale;
        g_redSplitHudDebugArmorIconX = &g_redSplitHudArmorIconX;
        g_redSplitHudDebugArmorIconY = &g_redSplitHudArmorIconY;
        g_redSplitHudDebugArmorIconScale = &g_redSplitHudArmorIconScale;
        g_redSplitHudDebugArmorTextX = &g_redSplitHudArmorTextX;
        g_redSplitHudDebugArmorTextY = &g_redSplitHudArmorTextY;
        g_redSplitHudDebugArmorTextScale = &g_redSplitHudArmorTextScale;
        g_redSplitHudDebugAmmoIconX = &g_redSplitHudAmmoIconX;
        g_redSplitHudDebugAmmoIconY = &g_redSplitHudAmmoIconY;
        g_redSplitHudDebugAmmoIconScale = &g_redSplitHudAmmoIconScale;
        g_redSplitHudDebugAmmoTextX = &g_redSplitHudAmmoTextX;
        g_redSplitHudDebugAmmoTextY = &g_redSplitHudAmmoTextY;
        g_redSplitHudDebugAmmoTextScale = &g_redSplitHudAmmoTextScale;
        g_redSplitHudDebugAccessIconX = &g_redSplitHudAccessIconX;
        g_redSplitHudDebugAccessIconY = &g_redSplitHudAccessIconY;
        g_redSplitHudDebugAccessIconScale = &g_redSplitHudAccessIconScale;
        g_redSplitHudDebugInventoryIconX = &g_redSplitHudInventoryIconX;
        g_redSplitHudDebugInventoryIconY = &g_redSplitHudInventoryIconY;
        g_redSplitHudDebugInventoryIconScale = &g_redSplitHudInventoryIconScale;
        g_redSplitHudDebugInventoryTextX = &g_redSplitHudInventoryTextX;
        g_redSplitHudDebugInventoryTextY = &g_redSplitHudInventoryTextY;
        g_redSplitHudDebugInventoryTextScale = &g_redSplitHudInventoryTextScale;
        g_redSplitHudDebugInventoryTextSpacing = &g_redSplitHudInventoryTextSpacing;
        g_redSplitHudDebugInventoryStateX = &g_redSplitHudInventoryStateX;
        g_redSplitHudDebugInventoryStateY = &g_redSplitHudInventoryStateY;
        g_redSplitHudDebugInventoryStateScale = &g_redSplitHudInventoryStateScale;
        g_redSplitHudDebugGlobalX = &g_redSplitHudGlobalX;
        g_redSplitHudDebugGlobalY = &g_redSplitHudGlobalY;
        g_redSplitHudDebugGlobalScale = &g_redSplitHudGlobalScale;
        g_redSplitHudDebugTextSpacing = &g_redSplitHudTextSpacing;
    }
    else
    {
        g_redSplitHudDebugHealthIconX = &g_redSplitHudQuarterHealthIconX;
        g_redSplitHudDebugHealthIconY = &g_redSplitHudQuarterHealthIconY;
        g_redSplitHudDebugHealthIconScale = &g_redSplitHudQuarterHealthIconScale;
        g_redSplitHudDebugHealthTextX = &g_redSplitHudQuarterHealthTextX;
        g_redSplitHudDebugHealthTextY = &g_redSplitHudQuarterHealthTextY;
        g_redSplitHudDebugHealthTextScale = &g_redSplitHudQuarterHealthTextScale;
        g_redSplitHudDebugArmorIconX = &g_redSplitHudQuarterArmorIconX;
        g_redSplitHudDebugArmorIconY = &g_redSplitHudQuarterArmorIconY;
        g_redSplitHudDebugArmorIconScale = &g_redSplitHudQuarterArmorIconScale;
        g_redSplitHudDebugArmorTextX = &g_redSplitHudQuarterArmorTextX;
        g_redSplitHudDebugArmorTextY = &g_redSplitHudQuarterArmorTextY;
        g_redSplitHudDebugArmorTextScale = &g_redSplitHudQuarterArmorTextScale;
        g_redSplitHudDebugAmmoIconX = &g_redSplitHudQuarterAmmoIconX;
        g_redSplitHudDebugAmmoIconY = &g_redSplitHudQuarterAmmoIconY;
        g_redSplitHudDebugAmmoIconScale = &g_redSplitHudQuarterAmmoIconScale;
        g_redSplitHudDebugAmmoTextX = &g_redSplitHudQuarterAmmoTextX;
        g_redSplitHudDebugAmmoTextY = &g_redSplitHudQuarterAmmoTextY;
        g_redSplitHudDebugAmmoTextScale = &g_redSplitHudQuarterAmmoTextScale;
        g_redSplitHudDebugAccessIconX = &g_redSplitHudQuarterAccessIconX;
        g_redSplitHudDebugAccessIconY = &g_redSplitHudQuarterAccessIconY;
        g_redSplitHudDebugAccessIconScale = &g_redSplitHudQuarterAccessIconScale;
        g_redSplitHudDebugInventoryIconX = &g_redSplitHudQuarterInventoryIconX;
        g_redSplitHudDebugInventoryIconY = &g_redSplitHudQuarterInventoryIconY;
        g_redSplitHudDebugInventoryIconScale = &g_redSplitHudQuarterInventoryIconScale;
        g_redSplitHudDebugInventoryTextX = &g_redSplitHudQuarterInventoryTextX;
        g_redSplitHudDebugInventoryTextY = &g_redSplitHudQuarterInventoryTextY;
        g_redSplitHudDebugInventoryTextScale = &g_redSplitHudQuarterInventoryTextScale;
        g_redSplitHudDebugInventoryTextSpacing = &g_redSplitHudQuarterInventoryTextSpacing;
        g_redSplitHudDebugInventoryStateX = &g_redSplitHudQuarterInventoryStateX;
        g_redSplitHudDebugInventoryStateY = &g_redSplitHudQuarterInventoryStateY;
        g_redSplitHudDebugInventoryStateScale = &g_redSplitHudQuarterInventoryStateScale;
        g_redSplitHudDebugGlobalX = &g_redSplitHudQuarterGlobalX;
        g_redSplitHudDebugGlobalY = &g_redSplitHudQuarterGlobalY;
        g_redSplitHudDebugGlobalScale = &g_redSplitHudQuarterGlobalScale;
        g_redSplitHudDebugTextSpacing = &g_redSplitHudQuarterTextSpacing;
    }

    g_redSplitHudTuningParams[2].value = g_redSplitHudDebugHealthIconX;
    g_redSplitHudTuningParams[3].value = g_redSplitHudDebugHealthIconY;
    g_redSplitHudTuningParams[4].value = g_redSplitHudDebugHealthIconScale;
    g_redSplitHudTuningParams[5].value = g_redSplitHudDebugHealthTextX;
    g_redSplitHudTuningParams[6].value = g_redSplitHudDebugHealthTextY;
    g_redSplitHudTuningParams[7].value = g_redSplitHudDebugHealthTextScale;
    g_redSplitHudTuningParams[8].value = g_redSplitHudDebugArmorIconX;
    g_redSplitHudTuningParams[9].value = g_redSplitHudDebugArmorIconY;
    g_redSplitHudTuningParams[10].value = g_redSplitHudDebugArmorIconScale;
    g_redSplitHudTuningParams[11].value = g_redSplitHudDebugArmorTextX;
    g_redSplitHudTuningParams[12].value = g_redSplitHudDebugArmorTextY;
    g_redSplitHudTuningParams[13].value = g_redSplitHudDebugArmorTextScale;
    g_redSplitHudTuningParams[14].value = g_redSplitHudDebugAmmoIconX;
    g_redSplitHudTuningParams[15].value = g_redSplitHudDebugAmmoIconY;
    g_redSplitHudTuningParams[16].value = g_redSplitHudDebugAmmoIconScale;
    g_redSplitHudTuningParams[17].value = g_redSplitHudDebugAmmoTextX;
    g_redSplitHudTuningParams[18].value = g_redSplitHudDebugAmmoTextY;
    g_redSplitHudTuningParams[19].value = g_redSplitHudDebugAmmoTextScale;
    g_redSplitHudTuningParams[20].value = g_redSplitHudDebugAccessIconX;
    g_redSplitHudTuningParams[21].value = g_redSplitHudDebugAccessIconY;
    g_redSplitHudTuningParams[22].value = g_redSplitHudDebugAccessIconScale;
    g_redSplitHudTuningParams[23].value = g_redSplitHudDebugInventoryIconX;
    g_redSplitHudTuningParams[24].value = g_redSplitHudDebugInventoryIconY;
    g_redSplitHudTuningParams[25].value = g_redSplitHudDebugInventoryIconScale;
    g_redSplitHudTuningParams[26].value = g_redSplitHudDebugInventoryTextX;
    g_redSplitHudTuningParams[27].value = g_redSplitHudDebugInventoryTextY;
    g_redSplitHudTuningParams[28].value = g_redSplitHudDebugInventoryTextScale;
    g_redSplitHudTuningParams[29].value = g_redSplitHudDebugInventoryTextSpacing;
    g_redSplitHudTuningParams[30].value = g_redSplitHudDebugInventoryStateX;
    g_redSplitHudTuningParams[31].value = g_redSplitHudDebugInventoryStateY;
    g_redSplitHudTuningParams[32].value = g_redSplitHudDebugInventoryStateScale;
    g_redSplitHudTuningParams[33].value = g_redSplitHudDebugGlobalX;
    g_redSplitHudTuningParams[34].value = g_redSplitHudDebugGlobalY;
    g_redSplitHudTuningParams[35].value = g_redSplitHudDebugGlobalScale;
    g_redSplitHudTuningParams[36].value = g_redSplitHudDebugTextSpacing;

    int32_t const paramCount = ARRAY_SIZE(g_redSplitHudTuningParams);

    if (KB_KeyPressed(sc_UpArrow) || KB_KeyPressed(sc_kpad_8))
    {
        g_redSplitHudTuningSelection = (g_redSplitHudTuningSelection + paramCount - 1) % paramCount;
        KB_ClearKeyDown(sc_UpArrow);
        KB_ClearKeyDown(sc_kpad_8);
    }
    else if (KB_KeyPressed(sc_DownArrow) || KB_KeyPressed(sc_kpad_2))
    {
        g_redSplitHudTuningSelection = (g_redSplitHudTuningSelection + 1) % paramCount;
        KB_ClearKeyDown(sc_DownArrow);
        KB_ClearKeyDown(sc_kpad_2);
    }

    int32_t delta = 0;
    if (KB_KeyPressed(sc_LeftArrow) || KB_KeyPressed(sc_kpad_4))
        delta = -1;
    else if (KB_KeyPressed(sc_RightArrow) || KB_KeyPressed(sc_kpad_6))
        delta = 1;

    if (delta != 0)
    {
        if ((KB_KeyPressed(sc_LeftShift) || KB_KeyPressed(sc_RightShift)) && g_redSplitHudTuningSelection != 0)
            delta *= 5;

        RedSplitHudTuningParam_t &param = g_redSplitHudTuningParams[g_redSplitHudTuningSelection];
        *param.value = clamp(*param.value + delta, param.minValue, param.maxValue);
        KB_ClearKeyDown(sc_LeftArrow);
        KB_ClearKeyDown(sc_RightArrow);
        KB_ClearKeyDown(sc_kpad_4);
        KB_ClearKeyDown(sc_kpad_6);
    }
}

static void RedSplit_DrawHudTuningPanel(void)
{
#ifdef NDEBUG
    return;
#endif

    if (!g_redSplitHudTuningOpen)
        return;

    char line[96];
    minitext(8, 8, "HUD TUNE  . closes  arrows adjust  shift=5", 0, 2 | 8 | 16);

    int32_t const paramCount = ARRAY_SIZE(g_redSplitHudTuningParams);
    int32_t const maxVisibleRows = 28;
    int32_t firstParam = g_redSplitHudTuningSelection - maxVisibleRows + 1;
    firstParam = clamp(firstParam, 0, max<int32_t>(paramCount - maxVisibleRows, 0));
    int32_t const lastParam = min<int32_t>(firstParam + maxVisibleRows, paramCount);

    for (int32_t i = firstParam; i < lastParam; ++i)
    {
        RedSplitHudTuningParam_t const &param = g_redSplitHudTuningParams[i];
        Bsprintf(line, "%c %s: %d", i == g_redSplitHudTuningSelection ? '>' : ' ', param.name, *param.value);
        minitext(8, 18 + ((i - firstParam) * 6), line, i == g_redSplitHudTuningSelection ? 10 : 0, 2 | 8 | 16);
    }
}

static void RedSplit_UpdateWeaponTuningPointers(void)
{
    int32_t const maxWeapon = RedSplit_VisibleWeaponDebugMax();
    g_redSplitDebugScreenType = clamp<int32_t>(g_redSplitDebugScreenType, 0, 1);
    g_redSplitWeaponTuningParams[1].maxValue = maxWeapon;
    g_redSplitWeaponDebugWeapon = clamp<int32_t>(g_redSplitWeaponDebugWeapon, 0, maxWeapon);

    int32_t const weaponNum = g_redSplitWeaponDebugWeapon;

    g_redSplitWeaponDebugOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponPerWeaponOffsetX[weaponNum] : &g_redSplitWeaponPerWeaponQuarterOffsetX[weaponNum];
    g_redSplitWeaponDebugOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponPerWeaponOffsetY[weaponNum] : &g_redSplitWeaponPerWeaponQuarterOffsetY[weaponNum];
    g_redSplitWeaponDebugWideOffsetX = &g_redSplitWeaponPerWeaponWideOffsetX[weaponNum];
    g_redSplitWeaponDebugWideScalePercent = &g_redSplitWeaponPerWeaponWideScalePercent[weaponNum];
    g_redSplitWeaponDebugFlashWideOffsetX = &g_redSplitWeaponPerWeaponFlashWideOffsetX[weaponNum];
    g_redSplitWeaponDebugFlashWideOffsetY = &g_redSplitWeaponPerWeaponFlashWideOffsetY[weaponNum];
    g_redSplitWeaponDebugAlienGlowOffsetX = &g_redSplitWeaponAlienGlowOffsetX[weaponNum];
    g_redSplitWeaponDebugMissileRightOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileRightOffsetX : &g_redSplitWeaponMissileQuarterRightOffsetX;
    g_redSplitWeaponDebugMissileRightOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileRightOffsetY : &g_redSplitWeaponMissileQuarterRightOffsetY;
    g_redSplitWeaponDebugMissileRocketOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileRocketOffsetX : &g_redSplitWeaponMissileQuarterRocketOffsetX;
    g_redSplitWeaponDebugMissileRocketOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileRocketOffsetY : &g_redSplitWeaponMissileQuarterRocketOffsetY;
    g_redSplitWeaponDebugMissileFlashOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileFlashOffsetX : &g_redSplitWeaponMissileQuarterFlashOffsetX;
    g_redSplitWeaponDebugMissileFlashOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponMissileFlashOffsetY : &g_redSplitWeaponMissileQuarterFlashOffsetY;
    g_redSplitWeaponDebugTripLeftOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponTripLeftOffsetX : &g_redSplitWeaponTripQuarterLeftOffsetX;
    g_redSplitWeaponDebugTripLeftOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponTripLeftOffsetY : &g_redSplitWeaponTripQuarterLeftOffsetY;
    g_redSplitWeaponDebugTripRightOffsetX = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponTripRightOffsetX : &g_redSplitWeaponTripQuarterRightOffsetX;
    g_redSplitWeaponDebugTripRightOffsetY = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponTripRightOffsetY : &g_redSplitWeaponTripQuarterRightOffsetY;
    g_redSplitWeaponDebugTripMineScalePercent = g_redSplitDebugScreenType == 0 ? &g_redSplitWeaponTripMineScalePercent : &g_redSplitWeaponTripQuarterMineScalePercent;
    g_redSplitWeaponTuningParams[2].value = g_redSplitWeaponDebugOffsetX;
    g_redSplitWeaponTuningParams[3].value = g_redSplitWeaponDebugOffsetY;
    g_redSplitWeaponTuningParams[4].value = g_redSplitWeaponDebugWideOffsetX;
    g_redSplitWeaponTuningParams[6].value = g_redSplitWeaponDebugWideScalePercent;
    g_redSplitWeaponTuningParams[11].value = g_redSplitWeaponDebugFlashWideOffsetX;
    g_redSplitWeaponTuningParams[12].value = g_redSplitWeaponDebugFlashWideOffsetY;
    g_redSplitWeaponTuningParams[23].value = g_redSplitWeaponDebugAlienGlowOffsetX;
    g_redSplitWeaponTuningParams[30].value = g_redSplitWeaponDebugMissileRightOffsetX;
    g_redSplitWeaponTuningParams[31].value = g_redSplitWeaponDebugMissileRightOffsetY;
    g_redSplitWeaponTuningParams[32].value = g_redSplitWeaponDebugMissileRocketOffsetX;
    g_redSplitWeaponTuningParams[33].value = g_redSplitWeaponDebugMissileRocketOffsetY;
    g_redSplitWeaponTuningParams[34].value = g_redSplitWeaponDebugMissileFlashOffsetX;
    g_redSplitWeaponTuningParams[35].value = g_redSplitWeaponDebugMissileFlashOffsetY;
    g_redSplitWeaponTuningParams[36].value = g_redSplitWeaponDebugTripLeftOffsetX;
    g_redSplitWeaponTuningParams[37].value = g_redSplitWeaponDebugTripLeftOffsetY;
    g_redSplitWeaponTuningParams[38].value = g_redSplitWeaponDebugTripRightOffsetX;
    g_redSplitWeaponTuningParams[39].value = g_redSplitWeaponDebugTripRightOffsetY;
    g_redSplitWeaponTuningParams[40].value = g_redSplitWeaponDebugTripMineScalePercent;
}

static void RedSplit_ApplyDebugWeaponToPlayers(void)
{
    int32_t const playerCount = g_fakeMultiMode > 1 ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;
    int32_t const weaponNum = clamp<int32_t>(g_redSplitWeaponDebugWeapon, 0, RedSplit_VisibleWeaponDebugMax());

    for (int32_t i = 0; i < playerCount; ++i)
    {
        int32_t const playerNum = g_fakeMultiMode > 1 ? i : screenpeek;
        if ((unsigned)playerNum >= MAXPLAYERS)
            continue;

        DukePlayer_t * const p = g_player[playerNum].ps;
        if (p == nullptr)
            continue;

        p->gotweapon |= 1 << weaponNum;
        p->curr_weapon = weaponNum;
        p->last_weapon = -1;
        p->dn64_372 = weaponNum;
        p->kickback_pic = 0;
        p->weapon_pos = 0;
        p->holster_weapon = 0;
        p->random_club_frame = 0;
        p->hbomb_hold_delay = 0;

        if (weaponNum != KNEE_WEAPON)
            p->ammo_amount[weaponNum] = max<int16_t>(p->ammo_amount[weaponNum], p->max_ammo_amount[weaponNum] > 0 ? p->max_ammo_amount[weaponNum] : 50);
    }
}

static void RedSplit_HandleWeaponTuningInput(void)
{
#ifdef NDEBUG
    return;
#endif

    if (KB_KeyPressed(sc_Comma))
    {
        g_redSplitWeaponTuningOpen = !g_redSplitWeaponTuningOpen;
        KB_ClearKeyDown(sc_Comma);
    }

    if (!g_redSplitWeaponTuningOpen)
        return;

    RedSplit_UpdateWeaponTuningPointers();

    int32_t const paramCount = ARRAY_SIZE(g_redSplitWeaponTuningParams);

    if (KB_KeyPressed(sc_OpenBracket))
    {
        int32_t const maxWeapon = RedSplit_VisibleWeaponDebugMax();
        g_redSplitWeaponDebugWeapon = (g_redSplitWeaponDebugWeapon + maxWeapon) % (maxWeapon + 1);
        RedSplit_UpdateWeaponTuningPointers();
        RedSplit_ApplyDebugWeaponToPlayers();
        KB_ClearKeyDown(sc_OpenBracket);
    }
    else if (KB_KeyPressed(sc_CloseBracket))
    {
        int32_t const maxWeapon = RedSplit_VisibleWeaponDebugMax();
        g_redSplitWeaponDebugWeapon = (g_redSplitWeaponDebugWeapon + 1) % (maxWeapon + 1);
        RedSplit_UpdateWeaponTuningPointers();
        RedSplit_ApplyDebugWeaponToPlayers();
        KB_ClearKeyDown(sc_CloseBracket);
    }

    if (KB_KeyPressed(sc_UpArrow) || KB_KeyPressed(sc_kpad_8))
    {
        g_redSplitWeaponTuningSelection = (g_redSplitWeaponTuningSelection + paramCount - 1) % paramCount;
        KB_ClearKeyDown(sc_UpArrow);
        KB_ClearKeyDown(sc_kpad_8);
    }
    else if (KB_KeyPressed(sc_DownArrow) || KB_KeyPressed(sc_kpad_2))
    {
        g_redSplitWeaponTuningSelection = (g_redSplitWeaponTuningSelection + 1) % paramCount;
        KB_ClearKeyDown(sc_DownArrow);
        KB_ClearKeyDown(sc_kpad_2);
    }

    int32_t delta = 0;
    if (KB_KeyPressed(sc_LeftArrow) || KB_KeyPressed(sc_kpad_4))
        delta = -1;
    else if (KB_KeyPressed(sc_RightArrow) || KB_KeyPressed(sc_kpad_6))
        delta = 1;

    if (delta != 0)
    {
        if (KB_KeyPressed(sc_LeftShift) || KB_KeyPressed(sc_RightShift))
            delta *= 5;

        RedSplitHudTuningParam_t &param = g_redSplitWeaponTuningParams[g_redSplitWeaponTuningSelection];
        if (g_fakeMultiMode > 1 || param.value == &g_redSplitWeaponDebugWeapon || param.value == &g_redSplitDebugScreenType)
        {
            *param.value = clamp(*param.value + delta, param.minValue, param.maxValue);
        }

        if (param.value == &g_redSplitWeaponDebugWeapon)
            RedSplit_ApplyDebugWeaponToPlayers();

        KB_ClearKeyDown(sc_LeftArrow);
        KB_ClearKeyDown(sc_RightArrow);
        KB_ClearKeyDown(sc_kpad_4);
        KB_ClearKeyDown(sc_kpad_6);
    }
}

static void RedSplit_DrawWeaponTuningPanel(void)
{
#ifdef NDEBUG
    return;
#endif

    if (!g_redSplitWeaponTuningOpen)
        return;

    RedSplit_UpdateWeaponTuningPointers();

    char line[96];
    minitext(8, 8, "WEAPON TUNE  , closes  [] weapon", 0, 2 | 8 | 16);

    int32_t const paramCount = ARRAY_SIZE(g_redSplitWeaponTuningParams);
    int32_t const maxVisibleRows = 28;
    int32_t firstParam = g_redSplitWeaponTuningSelection - maxVisibleRows + 1;
    firstParam = clamp(firstParam, 0, max<int32_t>(paramCount - maxVisibleRows, 0));
    int32_t const lastParam = min<int32_t>(firstParam + maxVisibleRows, paramCount);

    for (int32_t i = firstParam; i < lastParam; ++i)
    {
        RedSplitHudTuningParam_t const &param = g_redSplitWeaponTuningParams[i];
        Bsprintf(line, "%c %s: %d", i == g_redSplitWeaponTuningSelection ? '>' : ' ', param.name, *param.value);
        minitext(8, 18 + ((i - firstParam) * 6), line, i == g_redSplitWeaponTuningSelection ? 10 : 0, 2 | 8 | 16);
    }
}

// The game being played (RedSplit_GetPauseModeLabel), at the top left of the player's view: the same
// size and place on screen as on the general pause menu, whatever the view's size, but 3/4 of it in
// a quarter view, where a second line would touch the menu's title. Draws with the extra menu's
// text mode (g_redSplitQuoteTextDrawing 6) in this view.
static void RedSplit_DrawExtraMenuModeLabel(RedSplitViewport_t const &view)
{
    char lines[2][64];
    RedSplit_GetPauseModeLabel(lines[0], lines[1], sizeof(lines[0]));

    int32_t const width = RedSplit_ViewWidth(view);
    int32_t const height = RedSplit_ViewHeight(view);

    if (width <= 0 || height <= 0)
        return;

    // The general menu's units are 1/240 (x) and 1/200 (y) of the screen's height; this mode's are
    // 1/320 of the view's width (x, and the letters' size) and 1/100 of its height (y), which the
    // renderer stretches by 1.2 as it does the general menu's.
    int32_t const screenHeight = RedSplit_IsQuarterViewport(view) ? scale(ydim, 3, 4) : ydim;
    int32_t const x = scale(REDSPLIT_PAUSE_LABEL_X, screenHeight * 320, 240 * width);
    int32_t const zoom = scale(REDSPLIT_PAUSE_LABEL_ZOOM, screenHeight * 320, 240 * width);
    int32_t const savedQuoteTextDrawing = g_redSplitQuoteTextDrawing;

    g_redSplitHudX1 = view.x1;
    g_redSplitHudY1 = view.y1;
    g_redSplitHudX2 = view.x2;
    g_redSplitHudY2 = view.y2;
    g_redSplitQuoteTextDrawing = 6;

    for (int32_t i = 0; i < 2 && lines[i][0]; ++i)
    {
        int32_t const y = scale(REDSPLIT_PAUSE_LABEL_Y + i * REDSPLIT_PAUSE_LABEL_STEP, screenHeight * 5, 12 * height);
        G_ScreenText(MF_Redfont.tilenum, x, y, zoom, 0, 0, lines[i], 0, 0, RedSplit_HudTextRotateFlags(), 0,
                     MF_Redfont.emptychar.x, MF_Redfont.emptychar.y, MF_Redfont.between.x, MF_Redfont.between.y,
                     MF_Redfont.textflags | TEXT_RRMENUTEXTHACK, view.x1, view.y1, view.x2, view.y2);
    }

    g_redSplitQuoteTextDrawing = savedQuoteTextDrawing;
}

static void RedSplit_DrawExtraMenuForPlayer(int32_t const playerNum, RedSplitViewport_t const &view,
                                            RedSplitViewport_t const *const textView = nullptr)
{
    if (!RedSplit_IsExtraMenuOpenForPlayer(playerNum))
        return;

    // A tall view (2P Split Vertical) shows a quarter view's menu in a band across its middle,
    // over a backdrop on the whole view.
    RedSplitViewport_t const &menuView = textView ? *textView : view;

    int32_t const savedHudDrawingView = g_redSplitHudDrawingView;
    int32_t const savedHudX1 = g_redSplitHudX1;
    int32_t const savedHudY1 = g_redSplitHudY1;
    int32_t const savedHudX2 = g_redSplitHudX2;
    int32_t const savedHudY2 = g_redSplitHudY2;

    g_redSplitHudDrawingView = playerNum;
    g_redSplitHudX1 = menuView.x1;
    g_redSplitHudY1 = menuView.y1;
    g_redSplitHudX2 = menuView.x2;
    g_redSplitHudY2 = menuView.y2;

    RedSplit_DrawBlackRectangle(view, 0, 0, 320, 100);

    char title[32];
    char const *options[5] = {};
    int32_t optionCount = 0;

    Bsprintf(title, "Player %d", playerNum + 1);

    int32_t const page = g_redSplitExtraMenuPages[playerNum];
    int32_t const selection = g_redSplitExtraMenuSelections[playerNum];

    switch (page)
    {
    case REDSPLIT_EXTRA_MENU_PLAYER:
    {
        static char color[32], autorun[32], pickups[32];
        int32_t const colorIndex = RedSplit_CurrentColorIndex(playerNum);
        Bsprintf(color, "Color: %s", RedSplitColorNames[colorIndex]);
        Bsprintf(autorun, "Auto Run: %s", RedSplit_GetAutoRun(playerNum) ? "On" : "Off");
        Bsprintf(pickups, "Equip pickups: %s", (g_player[playerNum].ps != nullptr && (g_player[playerNum].ps->weaponswitch & 1)) ? "If new" : "Never");
        options[optionCount++] = color;
        options[optionCount++] = autorun;
        options[optionCount++] = pickups;
        break;
    }
    case REDSPLIT_EXTRA_MENU_CONTROLLER:
    {
        static char sensX[32], sensY[32], invert[32], centering[32];
        Bsprintf(sensX, "X Sens: %d", g_redSplitLookSensitivityX[playerNum]);
        Bsprintf(sensY, "Y Sens: %d", g_redSplitLookSensitivityY[playerNum]);
        Bsprintf(invert, "Inverted: %s", g_redSplitInvertAim[playerNum] ? "On" : "Off");
        Bsprintf(centering, "View Centering: %s", RedSplitViewCenteringNames[g_redSplitViewCentering[playerNum]]);
        options[optionCount++] = sensX;
        options[optionCount++] = sensY;
        options[optionCount++] = invert;
        options[optionCount++] = centering;
        break;
    }
    default:
        options[optionCount++] = "Pause Menu";
        options[optionCount++] = "Player Setup";
        options[optionCount++] = "Controller";
        options[optionCount++] = "Disconnect Player";
        break;
    }

    int32_t const quarterView = RedSplit_IsQuarterViewport(menuView);
    RedSplit_DrawExtraMenuText(menuView, quarterView ? 12 : 10, title, 1, quarterView ? 252 : 72);

    for (int32_t i = 0; i < optionCount; ++i)
    {
        int32_t const optionY = quarterView ? 29 + (i * 11) : 29 + (i * 13) - min<int32_t>(i, 2);
        RedSplit_DrawExtraMenuText(menuView, optionY, options[i], i == selection, quarterView ? 216 : 62);
    }

    if (REALITY)
        RedSplit_DrawExtraMenuModeLabel(view);

    g_redSplitHudDrawingView = savedHudDrawingView;
    g_redSplitHudX1 = savedHudX1;
    g_redSplitHudY1 = savedHudY1;
    g_redSplitHudX2 = savedHudX2;
    g_redSplitHudY2 = savedHudY2;
}

static void RedSplit_SetOpenGLViewportForView(RedSplitViewport_t const &view)
{
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        int32_t const glY = ydim - (view.y2 + 1);
        int32_t const glW = RedSplit_ViewWidth(view);
        int32_t const glH = RedSplit_ViewHeight(view);

        buildgl_setViewport(view.x1, glY, glW, glH);
        glViewport(view.x1, glY, glW, glH);
        glScissor(view.x1, glY, glW, glH);
        buildgl_setEnabled(GL_SCISSOR_TEST);
    }
#endif
}

static void RedSplit_SetFullOpenGLViewportWithViewScissor(RedSplitViewport_t const &view)
{
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        int32_t const glY = ydim - (view.y2 + 1);
        int32_t const glW = RedSplit_ViewWidth(view);
        int32_t const glH = RedSplit_ViewHeight(view);

        buildgl_setViewport(0, 0, xdim, ydim);
        glViewport(0, 0, xdim, ydim);
        glScissor(view.x1, glY, glW, glH);
        buildgl_setEnabled(GL_SCISSOR_TEST);
    }
#endif
}

static void RedSplit_DrawLevelTitleOnce(void)
{
    if (!(ud.show_level_text && hud_showmapname && g_levelTextTime > 1) || RedSplit_MallAlpha())
        return;

    if (g_mapInfo[(ud.volume_number * MAXLEVELS) + ud.level_number].name == nullptr)
        return;

    int32_t o = 10 | 16;

    if (g_levelTextTime < 3)
        o |= 1 | 32;
    else if (g_levelTextTime < 5)
        o |= 1;

    char const * const fn = currentboardfilename[0] != 0 &&
        ud.volume_number == 0 && ud.level_number == 7
            ? currentboardfilename
            : g_mapInfo[(ud.volume_number * MAXLEVELS) + ud.level_number].name;

    if (REALITY)
    {
        RT_DisablePolymost(0);
        RT_RotateSpriteSetColor(255, 128, 128, clamp(g_levelTextTime * 8, 0, 256));
        menutext_(160 << 16, (90 + 16 + 8) << 16, 0, fn, 0, TEXT_XCENTER | TEXT_N64NOPAL);
        RT_EnablePolymost();
    }
    else
        menutext_(160 << 16, (90 + 16 + 8) << 16, -g_levelTextTime + 22, fn, o, TEXT_XCENTER);
}

static bool G_DrawMvpLocalSplitScreen(int32_t const smoothRatio)
{
    if (g_fakeMultiMode < 2 || ud.multimode < 2)
        return false;

    int32_t const playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4);

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
        if (g_player[playerNum].ps == nullptr)
            return false;

    int32_t const savedScreenPeek = screenpeek;
    vec2_t const  savedWindowXY1  = windowxy1;
    vec2_t const  savedWindowXY2  = windowxy2;

    // The views' rects, the same for both passes.
    RedSplitViewport_t views[4];
    for (int32_t viewIndex = 0; viewIndex < playerCount; ++viewIndex)
        RedSplit_GetViewport(viewIndex, playerCount, &views[viewIndex]);

    for (int32_t viewIndex = 0; viewIndex < playerCount; ++viewIndex)
    {
        int32_t const playerNum = viewIndex;
        RedSplitViewport_t const &view = views[viewIndex];

        screenpeek = playerNum;
        g_redSplitDrawingView = playerNum;
        videoSetViewableArea(view.x1, view.y1, view.x2, view.y2);
        RedSplit_SetOpenGLViewportForView(view);
        P_UpdateScreenPal(g_player[playerNum].ps);
        if (videoGetRenderMode() == REND_CLASSIC)
            videoSetPalette(ud.brightness >> 2, g_player[playerNum].ps->palette, 0);
        // Survival: a player waiting to enter sees a black view (the world is not drawn under
        // it); a dead one watches a team mate.
        int32_t const watched = Survival_WatchedPlayer(playerNum);
        if (watched >= 0)
        {
            screenpeek = watched;
            G_DrawRooms(watched, smoothRatio);
            screenpeek = playerNum;
        }
        else if (!Survival_PlayerParked(playerNum))
            G_DrawRooms(playerNum, smoothRatio);
        else
            g_redSplitViewCamera[playerNum].drawn = 0;  // (a black view: no marks)
        RedSplit_SetFullOpenGLViewportWithViewScissor(view);
        g_redSplitHudDrawingView = playerNum;
        g_redSplitHudX1 = view.x1;
        g_redSplitHudY1 = view.y1;
        g_redSplitHudX2 = view.x2;
        g_redSplitHudY2 = view.y2;
        g_redSplitDeferHud = 1;
        g_redSplitSuppressMenuDraw = 1;
        G_DisplayRest(smoothRatio);
        g_redSplitSuppressMenuDraw = 0;
        g_redSplitDeferHud = 0;
        g_redSplitHudDrawingView = -1;
    }

    for (int32_t viewIndex = 0; viewIndex < playerCount; ++viewIndex)
    {
        int32_t const playerNum = viewIndex;
        RedSplitViewport_t const &view = views[viewIndex];

        screenpeek = playerNum;
        g_redSplitDrawingView = playerNum;
        videoSetViewableArea(view.x1, view.y1, view.x2, view.y2);
        RedSplit_SetFullOpenGLViewportWithViewScissor(view);
        // 2P Split Vertical: a tall view holds a 4-player quarter view's HUD in three bands of a
        // quarter's size: top (DukeMatch or Survival corner block), middle (banner, ELIMINATED,
        // extra menu) and bottom (health, armor, ammo, weapon wheel).
        int32_t const tall = RedSplit_IsTallRect(RedSplit_ViewWidth(view), RedSplit_ViewHeight(view));
        int32_t const bandH = ydim / 2;
        RedSplitViewport_t const bandTop = { view.x1, 0, view.x2, bandH - 1 };
        RedSplitViewport_t const bandMiddle = { view.x1, ydim / 4, view.x2, ydim / 4 + bandH - 1 };
        RedSplitViewport_t const bandBottom = { view.x1, ydim - bandH, view.x2, ydim - 1 };
        RedSplitViewport_t const &hudView = tall ? bandBottom : view;
        // (The weapon wheel takes the whole tall view: it is drawn at single player's size.)
        g_redSplitHudDrawingView = playerNum;
        g_redSplitHudX1 = view.x1;
        g_redSplitHudY1 = view.y1;
        g_redSplitHudX2 = view.x2;
        g_redSplitHudY2 = view.y2;
        RT_DrawWeaponWheelForPlayer(playerNum, false);
        g_redSplitHudDrawingView = -1;
        RedSplit_DrawMinimalHudForPlayer(playerNum, hudView);
        RedSplit_DrawMallAlphaBanner(tall ? bandMiddle : view, tall);
        if (tall)
        {
            RedSplit_DrawDukeMatchHudForPlayer(playerNum, bandTop, &bandMiddle);
            RedSplit_DrawSurvivalHudForPlayer(playerNum, bandTop, REDSPLIT_SURVIVALHUD_TALL, &view, &bandMiddle);
            RedSplit_DrawCoopAllyMarks(playerNum, view, bandMiddle);
            if (!g_redSplitCapturingSaveShot)
                RedSplit_DrawExtraMenuForPlayer(playerNum, view, &bandMiddle);
        }
        else
        {
            RedSplit_DrawDukeMatchHudForPlayer(playerNum, view);
            RedSplit_DrawSurvivalHudForPlayer(playerNum, view);
            RedSplit_DrawCoopAllyMarks(playerNum, view, view);
            if (!g_redSplitCapturingSaveShot)
                RedSplit_DrawExtraMenuForPlayer(playerNum, view);
        }
    }

    g_redSplitDrawingView = -1;
    g_redSplitHudDrawingView = -1;
    screenpeek = savedScreenPeek;
    videoSetViewableArea(savedWindowXY1.x, savedWindowXY1.y, savedWindowXY2.x, savedWindowXY2.y);
    if (videoGetRenderMode() == REND_CLASSIC && (unsigned)savedScreenPeek < MAXPLAYERS && g_player[savedScreenPeek].ps != nullptr)
        videoSetPalette(ud.brightness >> 2, g_player[savedScreenPeek].ps->palette, 0);
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        buildgl_setViewport(0, 0, xdim, ydim);
        glViewport(0, 0, xdim, ydim);
        glScissor(0, 0, xdim, ydim);
        buildgl_setDisabled(GL_SCISSOR_TEST);
    }
#endif
    if (playerCount == 2 && RedSplit_TwoPlayerVertical())
    {
        // 2P Split Vertical: a black divider between the views (drawn here, after the scissor
        // reset, so it is not clipped to the last view), then the text centred on the screen that
        // G_DisplayRest skips in tall views, once over both.
        int32_t const dividerW  = max<int32_t>(2, xdim / 960);
        int32_t const dividerX1 = xdim / 2 - dividerW / 2;
        RedSplit_DrawScreenBlackRectangle(dividerX1, 0, dividerX1 + dividerW, ydim, 100);
        G_DrawRedSplitScreenCenterText();
    }
    RedSplit_DrawLevelTitleOnce();
    if (!g_redSplitCapturingSaveShot)
    {
        DukeMatch_DrawScoreboard();
        M_DisplayMenus();
        RedSplit_DrawHudTuningPanel();
        RedSplit_DrawWeaponTuningPanel();
    }

    return true;
}

void G_CaptureSaveShot(int32_t const smoothRatio)
{
    if ((unsigned)myconnectindex >= MAXPLAYERS || g_player[myconnectindex].ps == nullptr)
        return;

    int32_t const savedScreenPeek = screenpeek;
    vec2_t const savedWindowXY1 = windowxy1;
    vec2_t const savedWindowXY2 = windowxy2;
    int32_t const savedCapturingSaveShot = g_redSplitCapturingSaveShot;
    int32_t savedPlayerGm[MAXPLAYERS] = {};
    auto const savedPauseOn = ud.pause_on;

    for (int i = 0; i < MAXPLAYERS; ++i)
    {
        if (g_player[i].ps == nullptr)
            continue;

        savedPlayerGm[i] = g_player[i].ps->gm;
        g_player[i].ps->gm &= ~(MODE_MENU | MODE_TYPE);
    }
    ud.pause_on = 0;

    g_redSplitCapturingSaveShot = 1;
    bool const splitScreenRendered = G_DrawMvpLocalSplitScreen(smoothRatio);
    if (!splitScreenRendered)
    {
        screenpeek = myconnectindex;
        G_DrawRooms(myconnectindex, smoothRatio);

        if (videoGetRenderMode() >= REND_POLYMOST)
            G_DrawBackground();

        G_DisplayRest(smoothRatio);
    }
    g_redSplitCapturingSaveShot = savedCapturingSaveShot;

    G_ReadFrameIntoSaveShot();

    for (int i = 0; i < MAXPLAYERS; ++i)
        if (g_player[i].ps != nullptr)
            g_player[i].ps->gm = savedPlayerGm[i];
    ud.pause_on = savedPauseOn;

    screenpeek = savedScreenPeek;
    videoSetViewableArea(savedWindowXY1.x, savedWindowXY1.y, savedWindowXY2.x, savedWindowXY2.y);
#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST)
    {
        buildgl_setViewport(0, 0, xdim, ydim);
        glViewport(0, 0, xdim, ydim);
        glScissor(0, 0, xdim, ydim);
        buildgl_setDisabled(GL_SCISSOR_TEST);
    }
#endif
}

static void RedSplit_ApplyDirectStartupDefaults(void)
{
    g_noSetup = 1;
    g_commandSetup = 0;
    ud.setup.forcesetup = 0;
    ud.setup.fullscreen = 1;
    ud.auto_run = 0;

    if (ud.setup.xdim < 640 || ud.setup.ydim < 480)
    {
        ud.setup.xdim = 1280;
        ud.setup.ydim = 720;
    }

    DukeMatch_ApplyStartupOverrides();
}

static void RedSplit_SelectDuke64RomOrExit(void)
{
    if (g_selectedGrp != nullptr && g_selectedGrp->type != nullptr && (g_selectedGrp->type->game & GAMEFLAG_REALITY))
        return;

    for (grpfile_t const *grp = foundgrps; grp != nullptr; grp = grp->next)
    {
        if (grp->type == nullptr || (grp->type->game & GAMEFLAG_REALITY) == 0)
            continue;

        g_selectedGrp = grp;
        initprintf("Using \"%s\" as Duke Nukem 64 ROM.\n", grp->filename);
        return;
    }

#ifdef EDUKE32_UWP
    G_GameExit("Duke Nukem 64 ROM not found.\n\n"
               "Add your own Duke Nukem 64 ROM (USA or Europe; .z64, .v64 or .n64, 8 MB, any name), "
               "then start the game again:\n\n"
               "- On your PC, in the Xbox Device Portal, open File explorer > LocalAppData > "
               "Duke Nukem 64 Split-Screen > LocalState and upload it there.\n\n"
               "- Or copy it to a folder named DN64SplitScreen at the top of a USB drive "
               "(E:\\DN64SplitScreen) and plug the drive into the Xbox.");
#else
    G_GameExit("Duke Nukem 64 ROM not found.\n\n"
               "Extract the release ZIP to a new folder and copy your own Duke Nukem 64 ROM "
               "(USA or Europe; .z64, .v64 or .n64, 8 MB, any name) into that same folder.\n\n"
               "DUKE3D.GRP is not enough for this mod.");
#endif
}

void G_DumpDebugInfo(void)
{
    int32_t j,x;
    //    FILE * fp=fopen("condebug.log","w");

    VM_ScriptInfo(insptr, 64);

    for (x=0; x<MAXSTATUS; x++)
    {
        j = headspritestat[x];
        while (j >= 0)
        {
            buildprint("Sprite ", j, " (", TrackerCast(sprite[j].x), ",", TrackerCast(sprite[j].y), ",", TrackerCast(sprite[j].z),
                ") (picnum: ", TrackerCast(sprite[j].picnum), ")\n");
            buildprint("\n");
            j = nextspritestat[j];
        }
    }
//    fclose(fp);
    saveboard("debug.map", &g_player[myconnectindex].ps->pos, fix16_to_int(g_player[myconnectindex].ps->q16ang),
              g_player[myconnectindex].ps->cursectnum);
}

// if <set_movflag_uncond> is true, set the moveflag unconditionally,
// else only if it equals 0.
static int32_t G_InitActor(int32_t i, int32_t tilenum, int32_t set_movflag_uncond)
{
    if (g_tile[tilenum].execPtr)
    {
        SH(i) = *(g_tile[tilenum].execPtr);
        AC_ACTION_ID(actor[i].t_data) = *(g_tile[tilenum].execPtr+1);
        AC_MOVE_ID(actor[i].t_data) = *(g_tile[tilenum].execPtr+2);

        if (set_movflag_uncond || (*(g_tile[tilenum].execPtr + 3) && SHT(i) == 0))  // AC_MOVFLAGS
            SHT(i) = *(g_tile[tilenum].execPtr+3);

        return 1;
    }

    return 0;
}

static actor_t NullActor;
static spriteext_t NullSprExt;
static spritesmooth_t NullSprSmooth;

int32_t A_InsertSprite(int16_t whatsect,int32_t s_x,int32_t s_y,int32_t s_z,int16_t s_pn,int8_t s_s,
                       uint8_t s_xr,uint8_t s_yr,int16_t s_a,int16_t s_ve,int16_t s_zv,int16_t s_ow,int16_t s_ss)
{
    if (RR && s_ow < 0)
        return 0;

    int32_t i = /*Net_IsRelevantStat(s_ss) ? Net_InsertSprite(whatsect, s_ss) : */insertsprite(whatsect, s_ss);

    if (EDUKE32_PREDICT_FALSE((unsigned)i >= MAXSPRITES))
    {
        G_DumpDebugInfo();
        OSD_Printf("Failed spawning pic %d spr from pic %d spr %d at x:%d,y:%d,z:%d,sect:%d\n",
                          s_pn,s_ow < 0 ? -1 : TrackerCast(sprite[s_ow].picnum),s_ow,s_x,s_y,s_z,whatsect);
        G_GameExit("Too many sprites spawned.");
    }

    uspritetype spr_temp = { s_x, s_y,      s_z,  0,   s_pn, s_s,  0, 0,    0, s_xr, s_yr, 0,
                             0,   whatsect, s_ss, s_a, s_ow, s_ve, 0, s_zv, 0, 0,    0 };

#ifdef DEBUGGINGAIDS
    g_spriteStat.numins++;
#endif

    spritetype *s = &sprite[i];
    *s = *(spritetype *)&spr_temp;
    actor[i] = NullActor;
    actor[i].bpos = *(vec3_t *)s;

    if ((unsigned)s_ow < MAXSPRITES)
    {
        actor[i].picnum = sprite[s_ow].picnum;
        actor[i].floorz = actor[s_ow].floorz;
        actor[i].ceilingz = actor[s_ow].ceilingz;
    }

    actor[i].actorstayput = actor[i].extra = -1;
#ifdef POLYMER
    actor[i].lightId = -1;
#endif
    actor[i].owner = s_ow;

    G_InitActor(i, s_pn, 1);

    spriteext[i] = NullSprExt;
    spritesmooth[i] = NullSprSmooth;

    return i;
}

#ifdef YAX_ENABLE
void Yax_SetBunchZs(int32_t sectnum, int32_t cf, int32_t daz)
{
    int32_t i, bunchnum = yax_getbunch(sectnum, cf);

    if (bunchnum < 0 || bunchnum >= numyaxbunches)
        return;

    for (SECTORS_OF_BUNCH(bunchnum, YAX_CEILING, i))
        SECTORFLD(i,z, YAX_CEILING) = daz;
    for (SECTORS_OF_BUNCH(bunchnum, YAX_FLOOR, i))
        SECTORFLD(i,z, YAX_FLOOR) = daz;
}

static void Yax_SetBunchInterpolation(int32_t sectnum, int32_t cf)
{
    int32_t i, bunchnum = yax_getbunch(sectnum, cf);

    if (bunchnum < 0 || bunchnum >= numyaxbunches)
        return;

    for (SECTORS_OF_BUNCH(bunchnum, YAX_CEILING, i))
        G_SetInterpolation(&sector[i].ceilingz);
    for (SECTORS_OF_BUNCH(bunchnum, YAX_FLOOR, i))
        G_SetInterpolation(&sector[i].floorz);
}
#else
# define Yax_SetBunchInterpolation(sectnum, cf)
#endif

// A_Spawn has two forms with arguments having different meaning:
//
// 1. spriteNum>=0: Spawn from parent sprite <spriteNum> with picnum <tileNum>
// 2. spriteNum<0: Spawn from already *existing* sprite <tileNum>
int A_Spawn(int spriteNum, int tileNum)
{
    int         newSprite;
    spritetype *pSprite;
    actor_t *   pActor;
    int         sectNum;

    if ((unsigned)tileNum >= MAXUSERTILES)
    {
        // RRRA E1L7: spawn invisible sprite
        tileNum = MAXUSERTILES-1;
        while (tileNum > 0)
        {
            if (tilesiz[tileNum].x == 0 && tilesiz[tileNum].y == 0 && g_tile[tileNum].execPtr == 0)
                break;
            tileNum--;
        }
    }

    if (spriteNum >= 0)
    {
        // spawn from parent sprite <j>
        newSprite = A_InsertSprite(sprite[spriteNum].sectnum,sprite[spriteNum].x,sprite[spriteNum].y,sprite[spriteNum].z,
                           tileNum,0,0,0,0,0,0,spriteNum,0);
        actor[newSprite].picnum = sprite[spriteNum].picnum;
    }
    else
    {
        // spawn from already existing sprite <pn>
        newSprite                 = tileNum;
        spritetype *const pSprite = &sprite[newSprite];
        actor_t *const    pActor  = &actor[newSprite];

        Bmemset(&actor[newSprite], 0, sizeof(actor_t));
        Bmemcpy(&pActor->bpos, &sprite[newSprite], sizeof(vec3_t));

        pActor->picnum = pSprite->picnum;

        if (pSprite->picnum == SECTOREFFECTOR && pSprite->lotag == 50)
            pActor->picnum = pSprite->owner;

        pSprite->owner = pActor->owner = newSprite;

        pActor->floorz   = sector[pSprite->sectnum].floorz;
        pActor->ceilingz = sector[pSprite->sectnum].ceilingz;

        pActor->actorstayput = pActor->extra = -1;

#ifdef POLYMER
        pActor->lightId = -1;
#endif

        if ((pSprite->cstat & 48)
            && (RR || (pSprite->picnum != SPEAKER
            && pSprite->picnum != LETTER
            && pSprite->picnum != DUCK
            && pSprite->picnum != TARGET
            && pSprite->picnum != TRIPBOMB
            && pSprite->picnum != VIEWSCREEN
            && pSprite->picnum != VIEWSCREEN2))
            && (!(pSprite->picnum >= CRACK1 && pSprite->picnum <= CRACK4)))
        {
            if (pSprite->shade == 127)
                goto SPAWN_END;

            if (A_CheckSwitchTile(newSprite) && (pSprite->cstat & 16))
            {
                if ((REALITY ? pSprite->pal == 1 : pSprite->pal) && pSprite->picnum != ACCESSSWITCH && pSprite->picnum != ACCESSSWITCH2)
                {
                    if (((!g_netServer && ud.multimode < 2)) || ((g_netServer || ud.multimode > 1) && !GTFLAGS(GAMETYPE_DMSWITCHES)))
                    {
                        pSprite->xrepeat = pSprite->yrepeat = 0;
                        pSprite->lotag = pSprite->hitag = 0;
                        pSprite->cstat = 32768;
                        goto SPAWN_END;
                    }
                }

                pSprite->cstat |= 257;

                if (REALITY && pSprite->pal == 69)
                    pSprite->cstat |= 32768;

                if (pSprite->pal && pSprite->picnum != ACCESSSWITCH && pSprite->picnum != ACCESSSWITCH2)
                    pSprite->pal = 0;

                goto SPAWN_END;
            }

            if (pSprite->hitag)
            {
                changespritestat(newSprite, STAT_FALLER);
                pSprite->cstat |= 257;
                pSprite->extra = g_impactDamage;
                goto SPAWN_END;
            }
        }

        if (REALITY && pSprite->pal == 69)
        {
            pSprite->cstat |= 32768;
            pSprite->pal = 0;
        }

        if (pSprite->cstat & 1)
            pSprite->cstat |= 256;

        if (!G_InitActor(newSprite, pSprite->picnum, 0))
            T2(newSprite) = T5(newSprite) = 0;  // AC_MOVE_ID, AC_ACTION_ID
    }

    pSprite = &sprite[newSprite];
    pActor  = &actor[newSprite];
    sectNum = pSprite->sectnum;

    //some special cases that can't be handled through the dynamictostatic system.

    if (pSprite->picnum >= CAMERA1 && pSprite->picnum <= CAMERA1 + 4)
        pSprite->picnum = CAMERA1;
    else if (pSprite->picnum >= BOLT1 && pSprite->picnum <= BOLT1 + 3)
        pSprite->picnum = BOLT1;
    else if (!RR && pSprite->picnum >= SIDEBOLT1 && pSprite->picnum <= SIDEBOLT1 + 3)
        pSprite->picnum = SIDEBOLT1;
    if (DEER && pSprite->picnum != APLAYER && pSprite->picnum != RRTILE7936)
    {
        goto default_case;
    }
    else if (RRRA && pSprite->picnum == PIG+11)
    {
        pSprite->xrepeat = 16;
        pSprite->yrepeat = 16;
        pSprite->clipdist = 0;
        pSprite->extra = 0;
        pSprite->cstat = 0;
        changespritestat(newSprite, 121);
    }
    else
        switch (DYNAMICTILEMAP(pSprite->picnum))
        {
        default:
default_case:
            if (G_HaveActor(pSprite->picnum))
            {
                if (spriteNum == -1 && pSprite->lotag > ud.player_skill)
                {
                    pSprite->xrepeat = pSprite->yrepeat = 0;
                    changespritestat(newSprite, STAT_MISC);
                    break;
                }

                //  Init the size
                if (pSprite->xrepeat == 0 || pSprite->yrepeat == 0)
                    pSprite->xrepeat = pSprite->yrepeat = 1;

                if (A_CheckSpriteFlags(newSprite, SFLAG_BADGUY))
                {
                    if (ud.monsters_off == 1)
                    {
                        pSprite->xrepeat = pSprite->yrepeat = 0;
                        changespritestat(newSprite, STAT_MISC);
                        break;
                    }

                    A_Fall(newSprite);

                    if (A_CheckSpriteFlags(newSprite, SFLAG_BADGUYSTAYPUT))
                        pActor->actorstayput = pSprite->sectnum;

                    if (!RR || A_CheckSpriteFlags(newSprite, SFLAG_KILLCOUNT))
                        g_player[myconnectindex].ps->max_actors_killed++;
                    pSprite->clipdist = 80;

                    if (spriteNum >= 0)
                    {
                        if (sprite[spriteNum].picnum == RESPAWN)
                            pActor->tempang = sprite[newSprite].pal = sprite[spriteNum].pal;

                        A_PlayAlertSound(newSprite);
                        changespritestat(newSprite, STAT_ACTOR);
                    }
                    else
                        changespritestat(newSprite, STAT_ZOMBIEACTOR);
                }
                else
                {
                    pSprite->clipdist = 40;
                    pSprite->owner    = newSprite;
                    changespritestat(newSprite, STAT_ACTOR);
                }

                pActor->timetosleep = 0;

                if (spriteNum >= 0)
                    pSprite->ang = sprite[spriteNum].ang;
            }
            break;
        case FOF__STATIC:
            if (RR) goto default_case;
            pSprite->xrepeat = pSprite->yrepeat = 0;
            changespritestat(newSprite, STAT_MISC);
            break;
        case RRTILE280__STATICRR:
        case RRTILE281__STATICRR:
        case RRTILE282__STATICRR:
        case RRTILE283__STATICRR:
        case RRTILE2025__STATICRR:
        case RRTILE2026__STATICRR:
        case RRTILE2027__STATICRR:
        case RRTILE2028__STATICRR:
            pSprite->cstat = 0;
            pSprite->cstat |= 32768;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            pSprite->clipdist = 0;
            pSprite->extra = 0;
            changespritestat(newSprite, 105);
            break;
        case RRTILE3410__STATICRR:
            pSprite->extra = 0;
            changespritestat(newSprite, 107);
            break;
        case RRTILE8450__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 64;
            pSprite->yrepeat = 64;
            pSprite->extra = pSprite->lotag;
            pSprite->cstat |= 257;
            changespritestat(newSprite, 116);
            break;
        case RRTILE8487__STATICRR:
        case RRTILE8489__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 32;
            pSprite->yrepeat = 32;
            pSprite->extra = 0;
            pSprite->cstat |= 257;
            pSprite->hitag = 0;
            changespritestat(newSprite, 117);
            break;
        case RRTILE7424__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->extra = 0;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            changespritestat(newSprite, 11);
            break;
        case RRTILE7936__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            G_SetFog(2);
            g_fogType = 2;
            break;
        case RRTILE6144__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            for (bssize_t TRAVERSE_CONNECT(playerNum))
                g_player[playerNum].ps->sea_sick_stat = 1;
            break;
        case RRTILE8448__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->lotag = 1;
            pSprite->clipdist = 0;
            break;
        case RRTILE8099__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->lotag = 5;
            pSprite->clipdist = 0;
            changespritestat(newSprite, 123);
            break;
        case RRTILE8704__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->lotag = 1;
            pSprite->clipdist = 0;
            break;
        case RRTILE8192__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            g_ufoSpawnMinion = 1;
            break;
        case RRTILE8193__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            g_pistonSound = 1;
            break;
        case RRTILE8165__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->lotag = 1;
            pSprite->clipdist = 0;
            pSprite->owner = newSprite;
            pSprite->extra = 0;
            changespritestat(newSprite, 115);
            break;
        case RRTILE8593__STATICRR:
            if (!RRRA) goto default_case;
            pSprite->lotag = 1;
            pSprite->clipdist = 0;
            pSprite->owner = newSprite;
            pSprite->extra = 0;
            changespritestat(newSprite, 122);
            break;
//#endif
        case RRTILE285__STATICRR:
        case RRTILE286__STATICRR:
        case RRTILE287__STATICRR:
        case RRTILE288__STATICRR:
        case RRTILE289__STATICRR:
        case RRTILE290__STATICRR:
        case RRTILE291__STATICRR:
        case RRTILE292__STATICRR:
        case RRTILE293__STATICRR:
            pSprite->cstat = 0;
            pSprite->cstat |= 32768;
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            pSprite->clipdist = 0;
            pSprite->lotag = 0;
            changespritestat(newSprite, 106);
            break;

        case WATERSPLASH2__STATIC:
        case MUD__STATICRR:
            if (spriteNum >= 0)
            {
                setsprite(newSprite, (vec3_t *)&sprite[spriteNum]);
                pSprite->xrepeat = pSprite->yrepeat = 8+(krand2()&7);
            }
            else pSprite->xrepeat = pSprite->yrepeat = 16+(krand2()&15);

            pSprite->shade = -16;
            pSprite->cstat |= 128;

            if (REALITY)
                pSprite->cstat |= 2;

            if (spriteNum >= 0)
            {
                if (sector[sprite[spriteNum].sectnum].lotag == ST_2_UNDERWATER)
                {
                    pSprite->z = getceilzofslope(pSprite->sectnum, pSprite->x, pSprite->y) + (16 << 8);
                    pSprite->cstat |= 8;
                }
                else if (sector[sprite[spriteNum].sectnum].lotag == ST_1_ABOVE_WATER)
                    pSprite->z = getflorzofslope(pSprite->sectnum, pSprite->x, pSprite->y);
            }

            if (sector[sectNum].floorpicnum == FLOORSLIME || sector[sectNum].ceilingpicnum == FLOORSLIME)
                pSprite->pal = REALITY ? 8 : 7;
            fallthrough__;
        case NEON1__STATIC:
        case NEON2__STATIC:
        case NEON3__STATIC:
        case NEON4__STATIC:
        case NEON5__STATIC:
        case NEON6__STATIC:
        case DOMELITE__STATIC:
            if (pSprite->picnum != WATERSPLASH2)
                pSprite->cstat |= 257;
            fallthrough__;
        case NUKEBUTTON__STATIC:
            if (RR && pSprite->picnum == NUKEBUTTON)
                goto default_case;
            // if (REALITY && pSprite->picnum == NUKEBUTTON && ud.multimode > 1 && ud.coop == 0 && dukematch_mode != 1)
            //     pSprite->xrepeat = pSprite->yrepeat = 0;
            if (pSprite->picnum == DOMELITE)
                pSprite->cstat |= 257;
            fallthrough__;
        case JIBS1__STATIC:
        case JIBS2__STATIC:
        case JIBS3__STATIC:
        case JIBS4__STATIC:
        case JIBS5__STATIC:
        case JIBS6__STATIC:
        case DUKETORSO__STATIC:
        case DUKEGUN__STATIC:
        case DUKELEG__STATIC:
            if (RR && pSprite->picnum == JIBS6)
            {
                pSprite->xrepeat >>= 1;
                pSprite->yrepeat >>= 1;
            }
            changespritestat(newSprite, STAT_MISC);
            break;
        case HEADJIB1__STATIC:
        case ARMJIB1__STATIC:
        case LEGJIB1__STATIC:
        case LIZMANHEAD1__STATIC:
        case LIZMANARM1__STATIC:
        case LIZMANLEG1__STATIC:
            if (RR) goto default_case;
            changespritestat(newSprite, STAT_MISC);
            break;
        case RRTILE2460__STATICRR:
        case RRTILE2465__STATICRR:
        case BIKEJIBA__STATICRR:
        case BIKEJIBB__STATICRR:
        case BIKEJIBC__STATICRR:
        case BIKERJIBA__STATICRR:
        case BIKERJIBB__STATICRR:
        case BIKERJIBC__STATICRR:
        case BIKERJIBD__STATICRR:
        case CHEERJIBA__STATICRR:
        case CHEERJIBB__STATICRR:
        case CHEERJIBC__STATICRR:
        case CHEERJIBD__STATICRR:
        case FBOATJIBA__STATICRR:
        case FBOATJIBB__STATICRR:
        case RABBITJIBA__STATICRR:
        case RABBITJIBB__STATICRR:
        case RABBITJIBC__STATICRR:
        case MAMAJIBA__STATICRR:
        case MAMAJIBB__STATICRR:
            if (!RRRA) goto default_case;
            if (pSprite->picnum == RABBITJIBA)
            {
                pSprite->xrepeat = 18;
                pSprite->yrepeat = 18;
            }
            else if (pSprite->picnum == RABBITJIBB)
            {
                pSprite->xrepeat = 36;
                pSprite->yrepeat = 36;
            }
            else if (pSprite->picnum == RABBITJIBC)
            {
                pSprite->xrepeat = 54;
                pSprite->yrepeat = 54;
            }
            fallthrough__;
        case BILLYJIBA__STATICRR:
        case BILLYJIBB__STATICRR:
        case HULKJIBA__STATICRR:
        case HULKJIBB__STATICRR:
        case HULKJIBC__STATICRR:
        case MINJIBA__STATICRR:
        case MINJIBB__STATICRR:
        case MINJIBC__STATICRR:
        case COOTJIBA__STATICRR:
        case COOTJIBB__STATICRR:
        case COOTJIBC__STATICRR:
            changespritestat(newSprite, STAT_MISC);
            break;
        case TONGUE__STATIC:
            if (spriteNum >= 0)
                pSprite->ang = sprite[spriteNum].ang;
            pSprite->z -= 38<<8;
            pSprite->zvel = 256-(krand2()&511);
            pSprite->xvel = 64-(krand2()&127);
            changespritestat(newSprite, STAT_PROJECTILE);
            break;
        case NATURALLIGHTNING__STATIC:
            if (RR) goto default_case;
            pSprite->cstat &= ~257;
            pSprite->cstat |= 32768;
            if (REALITY)
                pSprite->cstat |= 2;
            break;
        case TRANSPORTERSTAR__STATIC:
        case TRANSPORTERBEAM__STATIC:
            if (spriteNum == -1) break;
            if (pSprite->picnum == TRANSPORTERBEAM)
            {
                pSprite->xrepeat = 31;
                pSprite->yrepeat = 1;
                pSprite->z = sector[sprite[spriteNum].sectnum].floorz-PHEIGHT;
            }
            else
            {
                if (sprite[spriteNum].statnum == STAT_PROJECTILE)
                    pSprite->xrepeat = pSprite->yrepeat = 8;
                else
                {
                    pSprite->xrepeat = 48;
                    pSprite->yrepeat = 64;
                    if (sprite[spriteNum].statnum == STAT_PLAYER || A_CheckEnemySprite(&sprite[spriteNum]))
                        pSprite->z -= ZOFFSET5;
                }
            }

            pSprite->shade = -127;
            pSprite->cstat = 128|2;
            pSprite->ang = sprite[spriteNum].ang;

            pSprite->xvel = 128;
            changespritestat(newSprite, STAT_MISC);
            A_SetSprite(newSprite,CLIPMASK0);
            setsprite(newSprite,(vec3_t *)pSprite);
            break;

        case FRAMEEFFECT1__STATIC:
            if (spriteNum >= 0)
            {
                pSprite->xrepeat = sprite[spriteNum].xrepeat;
                pSprite->yrepeat = sprite[spriteNum].yrepeat;
                if (RR && sprite[spriteNum].picnum == APLAYER)
                    T2(newSprite) = SMALLSMOKE;
                else
                    T2(newSprite) = sprite[spriteNum].picnum;
            }
            else pSprite->xrepeat = pSprite->yrepeat = 0;

            changespritestat(newSprite, STAT_MISC);

            break;

        case LASERLINE__STATIC:
            if (RR) goto default_case;
            pSprite->yrepeat = 6;
            pSprite->xrepeat = 32;

            if (g_tripbombLaserMode == 1)
                pSprite->cstat = 16 + 2;
            else if (g_tripbombLaserMode == 0 || g_tripbombLaserMode == 2)
                pSprite->cstat = 16;
            else
            {
                pSprite->xrepeat = 0;
                pSprite->yrepeat = 0;
            }
            if (REALITY)
                pSprite->cstat |= 512 + 2;

            if (spriteNum >= 0) pSprite->ang = actor[spriteNum].t_data[5]+512;
            changespritestat(newSprite, STAT_MISC);
            break;

        case FORCESPHERE__STATIC:
            if (spriteNum == -1)
            {
                pSprite->cstat = 32768;
                changespritestat(newSprite, STAT_ZOMBIEACTOR);
            }
            else
            {
                pSprite->xrepeat = pSprite->yrepeat = 1;
                changespritestat(newSprite, STAT_MISC);
            }
            break;

        case BLOOD__STATIC:
            pSprite->xrepeat = pSprite->yrepeat = RR ? 4 : 16;
            pSprite->z -= (26<<8);
            if (!RR && spriteNum >= 0 && (sprite[spriteNum].pal == 6 || (REALITY && sprite[spriteNum].picnum == NEWBEAST)))
                pSprite->pal = 6;
            changespritestat(newSprite, STAT_MISC);
            break;
        case BLOODPOOL__STATIC:
        case PUKE__STATIC:
        {
            if (RR && pSprite->picnum == PUKE) goto default_case;
            int16_t pukeSect = pSprite->sectnum;

            updatesector(pSprite->x + 108, pSprite->y + 108, &pukeSect);
            if (pukeSect >= 0 && sector[pukeSect].floorz == sector[pSprite->sectnum].floorz)
            {
                updatesector(pSprite->x - 108, pSprite->y - 108, &pukeSect);
                if (pukeSect >= 0 && sector[pukeSect].floorz == sector[pSprite->sectnum].floorz)
                {
                    updatesector(pSprite->x + 108, pSprite->y - 108, &pukeSect);
                    if (pukeSect >= 0 && sector[pukeSect].floorz == sector[pSprite->sectnum].floorz)
                    {
                        updatesector(pSprite->x - 108, pSprite->y + 108, &pukeSect);
                        if (pukeSect >= 0 && sector[pukeSect].floorz != sector[pSprite->sectnum].floorz)
                            goto zero_puke;
                    }
                    else goto zero_puke;
                }
                else goto zero_puke;
            }
            else
            {
            zero_puke:
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            if (sector[sectNum].lotag == ST_1_ABOVE_WATER)
            {
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            if (spriteNum >= 0 && (RR || pSprite->picnum != PUKE))
            {
                if (sprite[spriteNum].pal == 1)
                    pSprite->pal = 1;
                else if (sprite[spriteNum].pal != 6 && sprite[spriteNum].picnum != NUKEBARREL && sprite[spriteNum].picnum != TIRE)
                    pSprite->pal = (!RR && sprite[spriteNum].picnum == FECES) ? 7 : 2;  // Brown or red
                else
                    pSprite->pal = 0;  // green

                if (sprite[spriteNum].picnum == TIRE)
                    pSprite->shade = 127;
            }
            pSprite->cstat |= 32;
            if (REALITY)
                pSprite->cstat |= 16384;
            if (RR) goto rrbloodpool_fallthrough;
            fallthrough__;
        }
        case FECES__STATIC:
            if (RR) goto default_case;
            if (spriteNum >= 0)
                pSprite->xrepeat = pSprite->yrepeat = 1;
            changespritestat(newSprite, STAT_MISC);
            break;

        case BLOODSPLAT1__STATIC:
        case BLOODSPLAT2__STATIC:
        case BLOODSPLAT3__STATIC:
        case BLOODSPLAT4__STATIC:
rrbloodpool_fallthrough:
            pSprite->cstat |= 16;
            if (REALITY)
                pSprite->cstat |= 16384;
            pSprite->xrepeat = 7 + (krand2() & 7);
            pSprite->yrepeat = 7 + (krand2() & 7);
            pSprite->z -= ZOFFSET2;

            if (pSprite->picnum == BLOODPOOL)
                pSprite->cstat |= 32768;

            if (spriteNum >= 0 && (sprite[spriteNum].pal == 6 || (REALITY && sprite[spriteNum].picnum == NEWBEAST)))
                pSprite->pal = 6;

            A_AddToDeleteQueue(newSprite);
            changespritestat(newSprite, STAT_MISC);
            break;

        case TRIPBOMB__STATIC:
            if (RR) goto default_case;
            if (pSprite->lotag > ud.player_skill)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            pSprite->xrepeat = 4;
            pSprite->yrepeat = 5;
            pSprite->hitag   = newSprite;
            pSprite->owner   = pSprite->hitag;
            pSprite->xvel    = 16;

            A_SetSprite(newSprite, CLIPMASK0);

            pActor->t_data[0] = 17;
            pActor->t_data[2] = 0;
            pActor->t_data[5] = pSprite->ang;

            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case SPACEMARINE__STATIC:
            if (RR) goto default_case;
            pSprite->extra = 20;
            pSprite->cstat |= 257;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case PANNEL1__STATIC:
        case PANNEL2__STATIC:
        case OCEANSPRITE1__STATIC:
        case OCEANSPRITE2__STATIC:
        case OCEANSPRITE3__STATIC:
        case OCEANSPRITE5__STATIC:
        case MONK__STATIC:
        case INDY__STATIC:
        case LUKE__STATIC:
        case JURYGUY__STATIC:
        case HANGLIGHT__STATIC:
        case FETUS__STATIC:
        case FETUSBROKE__STATIC:
        case TRIPODCAMERA__STATIC:
            if (RR) goto default_case;
            fallthrough__;
        case HYDRENT__STATIC:
        case SATELITE__STATIC:
        case FUELPOD__STATIC:
        case SOLARPANNEL__STATIC:
        case ANTENNA__STATIC:
        case CHAIR1__STATIC:
        case CHAIR2__STATIC:
        case CHAIR3__STATIC:
        case BOTTLE1__STATIC:
        case BOTTLE2__STATIC:
        case BOTTLE3__STATIC:
        case BOTTLE4__STATIC:
        case BOTTLE5__STATIC:
        case BOTTLE6__STATIC:
        case BOTTLE7__STATIC:
        case BOTTLE8__STATIC:
        case BOTTLE10__STATIC:
        case BOTTLE11__STATIC:
        case BOTTLE12__STATIC:
        case BOTTLE13__STATIC:
        case BOTTLE14__STATIC:
        case BOTTLE15__STATIC:
        case BOTTLE16__STATIC:
        case BOTTLE17__STATIC:
        case BOTTLE18__STATIC:
        case BOTTLE19__STATIC:
        case SCALE__STATIC:
        case VACUUM__STATIC:
        case CACTUS__STATIC:
        case CACTUSBROKE__STATIC:
        case CAMERALIGHT__STATIC:
        case MOVIECAMERA__STATIC:
        case IVUNIT__STATIC:
        case POT1__STATIC:
        case POT2__STATIC:
        case POT3__STATIC:
        case SUSHIPLATE1__STATIC:
        case SUSHIPLATE2__STATIC:
        case SUSHIPLATE3__STATIC:
        case SUSHIPLATE4__STATIC:
        case SUSHIPLATE5__STATIC:
        case WAITTOBESEATED__STATIC:
        case VASE__STATIC:
        case PIPE1__STATIC:
        case PIPE2__STATIC:
        case PIPE3__STATIC:
        case PIPE4__STATIC:
        case PIPE5__STATIC:
        case PIPE6__STATIC:
        case GRATE1__STATIC:
        case FANSPRITE__STATIC:
            pSprite->clipdist = 32;
            pSprite->cstat |= 257;
            fallthrough__;
        case OCEANSPRITE4__STATIC:
            if (RR && pSprite->picnum == OCEANSPRITE4) goto default_case;
            changespritestat(newSprite, STAT_DEFAULT);
            break;
        case FEMMAG1__STATIC:
        case FEMMAG2__STATIC:
            pSprite->cstat &= ~257;
            changespritestat(newSprite, STAT_DEFAULT);
            break;
        case DUKETAG__STATIC:
        case SIGN1__STATIC:
        case SIGN2__STATIC:
            if (RR) goto default_case;
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
            }
            else pSprite->pal = 0;
            break;

        case MASKWALL1__STATIC:
        case MASKWALL2__STATIC:
        case MASKWALL3__STATIC:
        case MASKWALL4__STATIC:
        case MASKWALL5__STATIC:
        case MASKWALL6__STATIC:
        case MASKWALL8__STATIC:
        case MASKWALL9__STATIC:
        case MASKWALL10__STATIC:
        case MASKWALL11__STATIC:
        case MASKWALL12__STATIC:
        case MASKWALL13__STATIC:
        case MASKWALL14__STATIC:
        case MASKWALL15__STATIC:
            if (RR) goto default_case;
            fallthrough__;
        case MASKWALL7__STATIC:
        {
            int const j    = pSprite->cstat & SPAWN_PROTECT_CSTAT_MASK;
            pSprite->cstat = j | CSTAT_SPRITE_BLOCK;
            changespritestat(newSprite, STAT_DEFAULT);
            break;
        }
        case FOOTPRINTS__STATIC:
        case FOOTPRINTS2__STATIC:
        case FOOTPRINTS3__STATIC:
        case FOOTPRINTS4__STATIC:
            if (spriteNum >= 0)
            {
                int16_t footSect = pSprite->sectnum;

                updatesector(pSprite->x + 84, pSprite->y + 84, &footSect);
                if (footSect >= 0 && sector[footSect].floorz == sector[pSprite->sectnum].floorz)
                {
                    updatesector(pSprite->x - 84, pSprite->y - 84, &footSect);
                    if (footSect >= 0 && sector[footSect].floorz == sector[pSprite->sectnum].floorz)
                    {
                        updatesector(pSprite->x + 84, pSprite->y - 84, &footSect);
                        if (footSect >= 0 && sector[footSect].floorz == sector[pSprite->sectnum].floorz)
                        {
                            updatesector(pSprite->x - 84, pSprite->y + 84, &footSect);
                            if (footSect >= 0 && sector[footSect].floorz != sector[pSprite->sectnum].floorz)
                            {
                                pSprite->xrepeat = pSprite->yrepeat = 0;
                                changespritestat(newSprite, STAT_MISC);
                                break;
                            }
                        }
                        else goto zero_footprint;
                    }
                    else goto zero_footprint;
                }
                else
                {
                zero_footprint:
                    pSprite->xrepeat = pSprite->yrepeat = 0;
                    break;
                }

                pSprite->cstat = 32 + ((g_player[P_Get(spriteNum)].ps->footprintcount & 1) << 2);
                if (REALITY)
                    pSprite->cstat |= 16384;
                pSprite->ang   = sprite[spriteNum].ang;
            }

            pSprite->z = sector[sectNum].floorz;

            if (sector[sectNum].lotag != ST_1_ABOVE_WATER && sector[sectNum].lotag != ST_2_UNDERWATER)
                pSprite->xrepeat = pSprite->yrepeat = 32;

            A_AddToDeleteQueue(newSprite);
            changespritestat(newSprite, STAT_MISC);
            break;

        case PODFEM1__STATIC:
            if (RR) goto default_case;
            if (!REALITY)
                pSprite->extra <<= 1;
            fallthrough__;
        case FEM5__STATIC:
        case FEM6__STATIC:
        case DN64TILE3821__STATIC:
        case DN64TILE3805__STATIC:
        case DN64TILE3797__STATIC:
            if (REALITY)
            {
                if (pSprite->picnum == PODFEM1)
                    pSprite->picnum = DN64TILE3821;
                else if (pSprite->picnum == FEM5)
                    pSprite->picnum = DN64TILE3805;
                else if (pSprite->picnum == FEM6)
                    pSprite->picnum = DN64TILE3797;
                if (ud.multimode > 1 && ud.coop == 0 && g_fakeMultiMode <= 1)
                {
                    pSprite->xrepeat = pSprite->yrepeat = 0;
                    changespritestat(newSprite, STAT_MISC);
                    break;
                }
                g_player[myconnectindex].ps->dn64_36d++;
            }
            fallthrough__;
        case FEM1__STATIC:
        case FEM2__STATIC:
        case FEM3__STATIC:
        case FEM4__STATIC:
        case FEM7__STATIC:
        case FEM8__STATIC:
        case FEM9__STATIC:
            if (RR) goto default_case;
            fallthrough__;
        case FEM10__STATIC:
        case NAKED1__STATIC:
        case STATUE__STATIC:
        case TOUGHGAL__STATIC:
            pSprite->yvel  = pSprite->hitag;
            pSprite->hitag = -1;
            fallthrough__;
        case BLOODYPOLE__STATIC:
            if (RR && pSprite->picnum == BLOODYPOLE) goto default_case;
            pSprite->cstat   |= 257;
            pSprite->clipdist = 32;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case QUEBALL__STATIC:
        case STRIPEBALL__STATIC:
            pSprite->cstat    = 256;
            pSprite->clipdist = 8;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;
        case BOWLINGBALL__STATICRR:
            pSprite->cstat = 256;
            pSprite->clipdist = 64;
            pSprite->xrepeat = 11;
            pSprite->yrepeat = 9;
            changespritestat(newSprite, 2);
            break;
        case HENSTAND__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 48;
            pSprite->xrepeat = 21;
            pSprite->yrepeat = 15;
            changespritestat(newSprite, 2);
            break;
        case RRTILE295__STATICRR:
            pSprite->cstat |= 32768;
            changespritestat(newSprite, 107);
            break;
        case RRTILE296__STATICRR:
        case RRTILE297__STATICRR:
            pSprite->xrepeat = 64;
            pSprite->yrepeat = 64;
            pSprite->clipdist = 64;
            changespritestat(newSprite, 108);
            break;
        case RRTILE3190__STATICRR:
        case RRTILE3191__STATICRR:
        case RRTILE3192__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 8;
            pSprite->xrepeat = 32;
            pSprite->yrepeat = 26;
            pSprite->xvel = 32;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3120__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 8;
            pSprite->xrepeat = 12;
            pSprite->yrepeat = 10;
            pSprite->xvel = 32;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3122__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 2;
            pSprite->xrepeat = 8;
            pSprite->yrepeat = 6;
            pSprite->xvel = 16;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3123__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 8;
            pSprite->xrepeat = 13;
            pSprite->yrepeat = 13;
            pSprite->xvel = 16;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3124__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 8;
            pSprite->xrepeat = 17;
            pSprite->yrepeat = 12;
            pSprite->xvel = 32;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3132__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 8;
            pSprite->xrepeat = 13;
            pSprite->yrepeat = 10;
            pSprite->xvel = 0;
            changespritestat(newSprite, 1);
            break;
        case RRTILE3440__STATICRR:
            pSprite->cstat = 257;
            pSprite->clipdist = 48;
            pSprite->xrepeat = 23;
            pSprite->yrepeat = 23;
            changespritestat(newSprite, 2);
            break;

        case DUKELYINGDEAD__STATIC:
            if (spriteNum >= 0 && sprite[spriteNum].picnum == APLAYER)
            {
                pSprite->xrepeat = sprite[spriteNum].xrepeat;
                pSprite->yrepeat = sprite[spriteNum].yrepeat;
                pSprite->shade   = sprite[spriteNum].shade;
                pSprite->pal     = g_player[P_Get(spriteNum)].ps->palookup;
            }
            fallthrough__;
        case DUKECAR__STATIC:
        case HELECOPT__STATIC:
            //                if(sp->picnum == HELECOPT || sp->picnum == DUKECAR) sp->xvel = 1024;
            if (RR && (pSprite->picnum == DUKECAR || pSprite->picnum == HELECOPT)) goto default_case;
            pSprite->cstat = 0;
            if (REALITY)
                pSprite->cstat |= 128;
            pSprite->extra = 1;
            if (REALITY)
            {
                if (pSprite->picnum == DUKECAR)
                {
                    pSprite->xvel  = 275;
                    pSprite->zvel  = 600;
                }
                else
                {
                    pSprite->xvel  = 360;
                    pSprite->zvel  = 300;
                }
            }
            else
            {
                pSprite->xvel  = 292;
                pSprite->zvel  = 360;
            }
            fallthrough__;
        case BLIMP__STATIC:
            if (RR && pSprite->picnum == BLIMP) goto default_case;
            pSprite->cstat   |= 257;
            pSprite->clipdist = 128;
            changespritestat(newSprite, STAT_ACTOR);
            break;

        case RESPAWNMARKERRED__STATIC:
            pSprite->xrepeat = pSprite->yrepeat = RR ? 8 : 24;
            if (spriteNum >= 0)
                pSprite->z = actor[spriteNum].floorz;  // -(1<<4);
            changespritestat(newSprite, STAT_ACTOR);
            break;

        case MIKE__STATIC:
            pSprite->yvel  = pSprite->hitag;
            pSprite->hitag = 0;
            changespritestat(newSprite, STAT_ACTOR);
            break;
        case WEATHERWARN__STATIC:
            if (RR) goto default_case;
            changespritestat(newSprite, STAT_ACTOR);
            break;

        case SPOTLITE__STATIC:
            T1(newSprite) = pSprite->x;
            T2(newSprite) = pSprite->y;
            break;
        case BULLETHOLE__STATIC:
            pSprite->xrepeat = 3;
            pSprite->yrepeat = 3;
            pSprite->cstat   = 16 + (krand2() & 12);
            if (REALITY)
                pSprite->cstat |= 16384;

            A_AddToDeleteQueue(newSprite);
            changespritestat(newSprite, STAT_MISC);
            break;

        case MONEY__STATIC:
        case MAIL__STATIC:
        case PAPER__STATIC:
            if (RR && (pSprite->picnum == MAIL || pSprite->picnum == PAPER)) goto default_case;
            pActor->t_data[0] = krand2() & 2047;

            pSprite->cstat   = krand2() & 12;
            pSprite->xrepeat = 8;
            pSprite->yrepeat = 8;
            pSprite->ang     = krand2() & 2047;

            changespritestat(newSprite, STAT_MISC);
            break;

        case VIEWSCREEN__STATIC:
        case VIEWSCREEN2__STATIC:
            if (RR) goto default_case;
            pSprite->owner = newSprite;
            pSprite->lotag = pSprite->extra = 1;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case SHELL__STATIC: //From the player
        case SHOTGUNSHELL__STATIC:
            if (spriteNum >= 0)
            {
                int shellAng;

                if (sprite[spriteNum].picnum == APLAYER)
                {
                    int const                 playerNum = P_Get(spriteNum);
                    const DukePlayer_t *const pPlayer   = g_player[playerNum].ps;

                    shellAng = fix16_to_int(pPlayer->q16ang) - (krand2() & 63) + 8;  // Fine tune

                    T1(newSprite) = krand2() & 1;

                    pSprite->z = (3 << 8) + pPlayer->pyoff + pPlayer->pos.z - (fix16_to_int((pPlayer->q16horizoff + pPlayer->q16horiz - F16(100))) << 4);

                    if (pSprite->picnum == SHOTGUNSHELL)
                        pSprite->z += (3 << 8);

                    pSprite->zvel = -(krand2() & 255);
                }
                else
                {
                    shellAng          = pSprite->ang;
                    pSprite->z = sprite[spriteNum].z - PHEIGHT + (RR ? (7 << 8) : (3 << 8));
                }

                if (REALITY)
                {
                    pSprite->x     = sprite[spriteNum].x + (sintable[(shellAng + 80 + 512) & 2047] >> 7);
                    pSprite->y     = sprite[spriteNum].y + (sintable[(shellAng + 80) & 2047] >> 7);
                }
                else
                {
                    pSprite->x     = sprite[spriteNum].x + (sintable[(shellAng + 512) & 2047] >> 7);
                    pSprite->y     = sprite[spriteNum].y + (sintable[shellAng & 2047] >> 7);
                }
                pSprite->shade = -8;

                if (NAM_WW2GI)
                {
                    pSprite->ang  = shellAng + 512;
                    pSprite->xvel = 30;
                }
                else
                {
                    pSprite->ang  = shellAng - 512;
                    pSprite->xvel = 20;
                }

                if (REALITY || (RR && pSprite->picnum == SHELL))
                    pSprite->xrepeat = pSprite->yrepeat = 2;
                else
                    pSprite->xrepeat = pSprite->yrepeat = 4;

                changespritestat(newSprite, STAT_MISC);

                if (REALITY)
                    DukeMatch_OnShellSpawned(newSprite);
            }
            break;
        case RESPAWN__STATIC:
            pSprite->extra = 66-13;
            fallthrough__;
        case MUSICANDSFX__STATIC:
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal == 1)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            pSprite->cstat = 32768;
            changespritestat(newSprite, STAT_FX);
            break;
        case SOUNDFX__STATICRR:
            pSprite->cstat |= 32768;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case EXPLOSION2__STATIC:
        case EXPLOSION3__STATICRR:
            if (REALITY)
            {
                switch (DYNAMICTILEMAP(sprite[spriteNum].picnum))
                {
                case HEAVYHBOMB__STATIC:
                case DN64TILE3634__STATIC:
                    RT_AddExplosion(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 2);
                    RT_AddSmoke(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 0);
                    break;
                case TRIPBOMB__STATIC:
                    RT_AddSmoke(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 1);
                    break;
                case DN64TILE2599__STATIC:
                    RT_AddSmoke(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 1);
                    break;
                case RPG__STATIC:
                    RT_AddExplosion(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 3);
                    RT_AddSmoke(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 0);
                    break;
                case HELECOPT__STATIC:
                case RECON__STATIC:
                case DUKECAR__STATIC:
                    break;
                default:
                    RT_AddExplosion(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 0);
                    RT_AddSmoke(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 0);
                    break;
                }
            }
#ifdef POLYMER
            if (pSprite->yrepeat > 32)
            {
                G_AddGameLight(0, newSprite, ((pSprite->yrepeat*tilesiz[pSprite->picnum].y)<<1), 32768, 255+(95<<8),PR_LIGHT_PRIO_MAX_GAME);
                pActor->lightcount = 2;
            }
            fallthrough__;
#endif
        case SHRINKEREXPLOSION__STATIC:
            if (REALITY && pSprite->picnum == SHRINKEREXPLOSION)
            {
                RT_AddExplosion(pSprite->x>>1, pSprite->y>>1, pSprite->z>>5, 5);
            }
            fallthrough__;
        case EXPLOSION2BOT__STATIC:
            if (REALITY && pSprite->picnum == EXPLOSION2BOT) goto default_case;
            fallthrough__;
        case BURNING__STATIC:
        case BURNING2__STATIC:
        case SMALLSMOKE__STATIC:
        case COOLEXPLOSION1__STATIC:
        case DN64TILE3953__STATIC:
            if (RR && (pSprite->picnum == EXPLOSION2BOT || pSprite->picnum == BURNING2
                || pSprite->picnum == SHRINKEREXPLOSION || pSprite->picnum == COOLEXPLOSION1)) goto default_case;
            if (!REALITY && pSprite->picnum == DN64TILE3953)
                goto default_case;
            if (spriteNum >= 0)
            {
                pSprite->ang = sprite[spriteNum].ang;
                pSprite->shade = -64;
                pSprite->cstat = 128|(krand2()&4);
                if (REALITY)
                    pSprite->cstat |= 2;
            }

            if (pSprite->picnum == EXPLOSION2 || (!RR && pSprite->picnum == EXPLOSION2BOT))
            {
                pSprite->xrepeat = pSprite->yrepeat = 48;
                pSprite->shade = -127;
                pSprite->cstat |= 128;
            }
            else if (RR && pSprite->picnum == EXPLOSION3)
            {
                pSprite->xrepeat = pSprite->yrepeat = 128;
                pSprite->shade = -127;
                pSprite->cstat |= 128;
            }
            else if (!RR && pSprite->picnum == SHRINKEREXPLOSION)
                pSprite->xrepeat = pSprite->yrepeat = 32;
            else if (pSprite->picnum == SMALLSMOKE)
            {
                // 64 "money"
                pSprite->xrepeat = pSprite->yrepeat = RR ? 12 : 24;
                if (REALITY)
                {
                    if ((krand2() % 256) < 128)
                        pSprite->cstat |= 4;
                    if ((krand2() % 256) < 128)
                        pSprite->cstat |= 8;
                }
            }
            else if (pSprite->picnum == BURNING || (!RR && pSprite->picnum == BURNING2))
                pSprite->xrepeat = pSprite->yrepeat = 4;
            else if (REALITY && pSprite->picnum == DN64TILE3953)
            {
                pSprite->xrepeat = 64;
                pSprite->yrepeat = 64;
                pSprite->z -= (30<<8);
                if ((krand2() % 256) < 128)
                    pSprite->cstat |= 4;
                if ((krand2() % 256) < 128)
                    pSprite->cstat |= 8;
            }

            pSprite->cstat |= 8192;

            if (spriteNum >= 0)
            {
                int const floorZ = getflorzofslope(pSprite->sectnum, pSprite->x, pSprite->y);

                if (pSprite->z > floorZ-ZOFFSET4)
                    pSprite->z = floorZ-ZOFFSET4;
            }

            changespritestat(newSprite, STAT_MISC);

            break;

        case PLAYERONWATER__STATIC:
            if (spriteNum >= 0)
            {
                pSprite->xrepeat = sprite[spriteNum].xrepeat;
                pSprite->yrepeat = sprite[spriteNum].yrepeat;
                pSprite->zvel = 128;
                if (sector[pSprite->sectnum].lotag != ST_2_UNDERWATER)
                    pSprite->cstat |= 32768;
            }
            changespritestat(newSprite, STAT_DUMMYPLAYER);
            break;

        case APLAYER__STATIC:
            pSprite->xrepeat = 0;
            pSprite->yrepeat = 0;
            pSprite->cstat   = 32768;

            changespritestat(newSprite, ((!g_netServer && ud.multimode < 2)
                                         || ((g_gametypeFlags[ud.coop] & GAMETYPE_COOPSPAWN) / GAMETYPE_COOPSPAWN) != pSprite->lotag)
                                        ? STAT_MISC
                                        : STAT_PLAYER);
            break;

        case WATERBUBBLE__STATIC:
            if (spriteNum >= 0)
            {
                if (sprite[spriteNum].picnum == APLAYER)
                    pSprite->z -= (16 << 8);

                pSprite->ang = sprite[spriteNum].ang;
            }

            if (REALITY)
                pSprite->cstat |= 2;

            pSprite->xrepeat = pSprite->yrepeat = RR ? (1+(krand2()&7)) : 4;
            changespritestat(newSprite, STAT_MISC);
            break;

        case CRANE__STATIC:

            pSprite->cstat |= 64|257;

            pSprite->picnum += 2;
            pSprite->z = sector[sectNum].ceilingz+(48<<8);
            T5(newSprite) = tempwallptr;

            g_origins[tempwallptr] = *(vec2_t *) pSprite;
            g_origins[tempwallptr+2].x = pSprite->z;


            if (headspritestat[STAT_DEFAULT] != -1)
            {
                int findSprite = headspritestat[STAT_DEFAULT];

                do
                {
                    if (sprite[findSprite].picnum == CRANEPOLE && pSprite->hitag == (sprite[findSprite].hitag))
                    {
                        g_origins[tempwallptr + 2].y = findSprite;

                        T2(newSprite) = sprite[findSprite].sectnum;

                        sprite[findSprite].xrepeat = 48;
                        sprite[findSprite].yrepeat = 128;

                        g_origins[tempwallptr + 1]     = *(vec2_t *) &sprite[findSprite];
                        *(vec3_t *) &sprite[findSprite] = *(vec3_t *) pSprite;
                        sprite[findSprite].shade       = pSprite->shade;

                        setsprite(findSprite, (vec3_t *) &sprite[findSprite]);
                        break;
                    }
                    findSprite = nextspritestat[findSprite];
                } while (findSprite >= 0);
            }

            tempwallptr += 3;
            pSprite->owner = -1;
            pSprite->extra = 8;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case TRASH__STATIC:
            pSprite->ang = krand2()&2047;
            pSprite->xrepeat = pSprite->yrepeat = 24;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case WATERDRIP__STATIC:
            if (spriteNum >= 0 && (sprite[spriteNum].statnum == STAT_PLAYER || sprite[spriteNum].statnum == STAT_ACTOR))
            {
                if (sprite[spriteNum].pal != 1)
                {
                    pSprite->pal = 2;
                    pSprite->z -= (18<<8);
                }
                else pSprite->z -= (13<<8);

                pSprite->shade = 32;
                pSprite->ang   = getangle(g_player[0].ps->pos.x - pSprite->x, g_player[0].ps->pos.y - pSprite->y);
                pSprite->xvel  = 48 - (krand2() & 31);

                A_SetSprite(newSprite, CLIPMASK0);
            }
            else if (spriteNum == -1)
            {
                pSprite->z += ZOFFSET6;
                T1(newSprite) = pSprite->z;
                if (!RR)
                    T2(newSprite) = krand2()&127;
            }
            if (REALITY)
                pSprite->cstat |= 2;
            fallthrough__;
        case WATERDRIPSPLASH__STATIC:
            if (RR && pSprite->picnum == WATERDRIPSPLASH) goto default_case;
            pSprite->xrepeat = pSprite->yrepeat = 24;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case PLUG__STATIC:
            pSprite->lotag = 9999;
            changespritestat(newSprite, STAT_STANDABLE);
            break;
        case TOUCHPLATE__STATIC:
            T3(newSprite) = sector[sectNum].floorz;

            if (sector[sectNum].lotag != ST_1_ABOVE_WATER && sector[sectNum].lotag != ST_2_UNDERWATER)
                sector[sectNum].floorz = pSprite->z;

            if (pSprite->pal && (g_netServer || ud.multimode > 1))
            {
                pSprite->xrepeat=pSprite->yrepeat=0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            fallthrough__;
        case WATERBUBBLEMAKER__STATIC:
            if (EDUKE32_PREDICT_FALSE(pSprite->hitag && pSprite->picnum == WATERBUBBLEMAKER))
            {
                // JBF 20030913: Pisses off X_Move(), eg. in bobsp2
                OSD_Printf(OSD_ERROR "WARNING: WATERBUBBLEMAKER %d @ %d,%d with hitag!=0. Applying fixup.\n",
                           newSprite,TrackerCast(pSprite->x),TrackerCast(pSprite->y));
                pSprite->hitag = 0;
            }
            pSprite->cstat |= 32768;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case BOLT1__STATIC:
        case SIDEBOLT1__STATIC:
            if (RR && pSprite->picnum >= SIDEBOLT1 && pSprite->picnum <= SIDEBOLT1+3) goto default_case;
            T1(newSprite) = pSprite->xrepeat;
            T2(newSprite) = pSprite->yrepeat;
            pSprite->yvel = 0;

            if (REALITY)
                pSprite->cstat |= 2;

            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case MASTERSWITCH__STATIC:
            if (pSprite->picnum == MASTERSWITCH)
                pSprite->cstat |= 32768;
            pSprite->yvel = 0;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case TARGET__STATIC:
        case DUCK__STATIC:
        case LETTER__STATIC:
            if (RR) goto default_case;
            pSprite->extra = 1;
            pSprite->cstat |= 257;
            changespritestat(newSprite, STAT_ACTOR);
            break;
            
        case NEWBEASTSTAYPUT__STATIC:
        case OCTABRAINSTAYPUT__STATIC:
        case LIZTROOPSTAYPUT__STATIC:
        case PIGCOPSTAYPUT__STATIC:
        case LIZMANSTAYPUT__STATIC:
        case BOSS1STAYPUT__STATIC:
        case PIGCOPDIVE__STATIC:
        case COMMANDERSTAYPUT__STATIC:
        case BOSS4STAYPUT__STATIC:
            if (!REALITY && pSprite->picnum == NEWBEASTSTAYPUT) goto default_case;
            if (REALITY && pSprite->picnum == BOSS4STAYPUT) goto default_case;
            if (RR) goto default_case;
            pActor->actorstayput = pSprite->sectnum;
            fallthrough__;
        case BOSS1__STATIC:
        case BOSS2__STATIC:
        case BOSS3__STATIC:
        case BOSS4__STATIC:
        case ROTATEGUN__STATIC:
        case GREENSLIME__STATIC:
            if (REALITY && pSprite->picnum == BOSS4) goto default_case;
            if (RR) goto default_case;
            if (pSprite->picnum == GREENSLIME)
                pSprite->extra = 1;
            fallthrough__;
        case DRONE__STATIC:
        case LIZTROOPONTOILET__STATIC:
        case LIZTROOPJUSTSIT__STATIC:
        case LIZTROOPSHOOT__STATIC:
        case LIZTROOPJETPACK__STATIC:
        case LIZTROOPDUCKING__STATIC:
        case LIZTROOPRUNNING__STATIC:
        case LIZTROOP__STATIC:
        case OCTABRAIN__STATIC:
        case COMMANDER__STATIC:
        case PIGCOP__STATIC:
        case LIZMAN__STATIC:
        case LIZMANSPITTING__STATIC:
        case LIZMANFEEDING__STATIC:
        case LIZMANJUMP__STATIC:
        case ORGANTIC__STATIC:
        case RAT__STATIC:
        case SHARK__STATIC:
        case NEWBEAST__STATIC:
        case NEWBEASTHANG__STATIC://
        case NEWBEASTHANGDEAD__STATIC://
        case DN64TILE4690__STATIC://
            if (REALITY && pSprite->picnum == ORGANTIC) goto default_case;
            if (RR)
            {
                if (pSprite->picnum == RAT || pSprite->picnum == SHARK || pSprite->picnum == DRONE)
                    goto rr_badguy;
                goto default_case;
            }

            if (!REALITY && (pSprite->picnum == NEWBEAST || pSprite->picnum == NEWBEASTHANG || pSprite->picnum == NEWBEASTHANGDEAD || pSprite->picnum == DN64TILE4690))
                goto default_case;

            if (pSprite->pal == 0)
            {
                switch (DYNAMICTILEMAP(pSprite->picnum))
                {
                case LIZTROOPONTOILET__STATIC:
                case LIZTROOPSHOOT__STATIC:
                case LIZTROOPJETPACK__STATIC:
                case LIZTROOPDUCKING__STATIC:
                case LIZTROOPRUNNING__STATIC:
                case LIZTROOPSTAYPUT__STATIC:
                case LIZTROOPJUSTSIT__STATIC:
                case LIZTROOP__STATIC: pSprite->pal = 22; break;
                }
            }
            else
            {
                if (!PLUTOPAK)
                    pSprite->extra <<= 1;
            }

            if ((!REALITY && pSprite->picnum == BOSS4STAYPUT) || pSprite->picnum == BOSS1 || pSprite->picnum == BOSS2 ||
                pSprite->picnum == BOSS1STAYPUT || pSprite->picnum == BOSS3 || (!REALITY && pSprite->picnum == BOSS4))
            {
                if (spriteNum >= 0 && sprite[spriteNum].picnum == RESPAWN)
                    pSprite->pal = sprite[spriteNum].pal;

                if (pSprite->pal)
                {
                    pSprite->clipdist = 80;
                    pSprite->xrepeat  = pSprite->yrepeat = 40;
                }
                else
                {
                    pSprite->xrepeat  = pSprite->yrepeat = 80;
                    pSprite->clipdist = 164;
                }

                if (REALITY && pSprite->picnum == BOSS2)
                {
                    pSprite->xrepeat = pSprite->yrepeat = 120;
                    pSprite->clipdist = 246;
                }
            }
            else
            {
                if (pSprite->picnum != SHARK)
                {
                    pSprite->xrepeat  = pSprite->yrepeat = 40;
                    pSprite->clipdist = 80;
                }
                else
                {
                    pSprite->xrepeat  = pSprite->yrepeat = 60;
                    pSprite->clipdist = 40;
                }
            }

            // If spawned from parent sprite (as opposed to 'from premap'),
            // ignore skill.
            if (spriteNum >= 0)
                pSprite->lotag = 0;

            if ((pSprite->lotag > ud.player_skill) || ud.monsters_off == 1)
            {
                pSprite->xrepeat=pSprite->yrepeat=0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            else
            {
                A_Fall(newSprite);

                if (pSprite->picnum == RAT)
                {
                    pSprite->ang = krand2()&2047;
                    pSprite->xrepeat = pSprite->yrepeat = 48;
                    pSprite->cstat = 0;
                }
                else
                {
                    pSprite->cstat |= 257;

                    if (REALITY || pSprite->picnum != SHARK)
                        g_player[myconnectindex].ps->max_actors_killed++;
                }

                if (!REALITY && pSprite->picnum == ORGANTIC) pSprite->cstat |= 128;

                if (spriteNum >= 0)
                {
                    pActor->timetosleep = 0;
                    A_PlayAlertSound(newSprite);
                    changespritestat(newSprite, STAT_ACTOR);
                }
                else changespritestat(newSprite, STAT_ZOMBIEACTOR);
            }

            if (pSprite->picnum == ROTATEGUN)
                pSprite->zvel = 0;

            break;
        case BIKERB__STATICRR:
        case BIKERBV2__STATICRR:
        case BIKER__STATICRR:
        case MAKEOUT__STATICRR:
        case CHEERB__STATICRR:
        case CHEER__STATICRR:
        case COOTPLAY__STATICRR:
        case BILLYPLAY__STATICRR:
        case MINIONBOAT__STATICRR:
        case HULKBOAT__STATICRR:
        case CHEERBOAT__STATICRR:
        case RABBIT__STATICRR:
        case ROCK__STATICRR:
        case ROCK2__STATICRR:
        case MAMACLOUD__STATICRR:
        case MAMA__STATICRR:
            if (!RRRA) goto default_case;
            goto rr_badguy;
        case BILLYRAYSTAYPUT__STATICRR:
        case BRAYSNIPER__STATICRR:
        case BUBBASTAND__STATICRR:
        case HULKSTAYPUT__STATICRR:
        case HENSTAYPUT__STATICRR:
        case PIGSTAYPUT__STATICRR:
        case MINIONSTAYPUT__STATICRR:
        case COOTSTAYPUT__STATICRR:
        case SBSWIPE__STATICRR:
        case CHEERSTAYPUT__STATICRR:
        case SBMOVE__STATICRR:
            if ((RRRA && pSprite->picnum == SBMOVE) || (!RRRA && (pSprite->picnum == SBSWIPE || pSprite->picnum == CHEERSTAYPUT))) goto default_case;
            pActor->actorstayput = pSprite->sectnum;
            fallthrough__;
        case BOULDER__STATICRR:
        case BOULDER1__STATICRR:
        //case RAT__STATIC:
        case TORNADO__STATICRR:
        case BILLYCOCK__STATICRR:
        case BILLYRAY__STATICRR:
        case DOGRUN__STATICRR:
        case LTH__STATICRR:
        case HULK__STATICRR:
        case HEN__STATICRR:
        //case DRONE__STATIC:
        case PIG__STATICRR:
        case MINION__STATICRR:
        case UFO1__STATICRR:
        case UFO2__STATICRR:
        case UFO3__STATICRR:
        case UFO4__STATICRR:
        case UFO5__STATICRR:
        case COW__STATICRR:
        case COOT__STATICRR:
        //case SHARK__STATIC:
        case VIXEN__STATICRR:
rr_badguy:
            pSprite->xrepeat = 40;
            pSprite->yrepeat = 40;
            switch (DYNAMICTILEMAP(pSprite->picnum))
            {
            case VIXEN__STATICRR:
                if (pSprite->pal == 34)
                {
                    pSprite->xrepeat = 22;
                    pSprite->yrepeat = 21;
                }
                else
                {
                    pSprite->xrepeat = 22;
                    pSprite->yrepeat = 20;
                }
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case HULKHANG__STATICRR:
            case HULKHANGDEAD__STATICRR:
            case HULKJUMP__STATICRR:
            case HULK__STATICRR:
            case HULKSTAYPUT__STATICRR:
                pSprite->xrepeat = 32;
                pSprite->yrepeat = 32;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case COOTPLAY__STATICRR:
                if (!RRRA) break;
                fallthrough__;
            case COOT__STATICRR:
            case COOTSTAYPUT__STATICRR:
                pSprite->xrepeat = 24;
                pSprite->yrepeat = 18;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                pSprite->clipdist <<= 2;
                break;
            case DRONE__STATIC:
                pSprite->xrepeat = 14;
                pSprite->yrepeat = 7;
                pSprite->clipdist = 128;
                break;
            case SBSWIPE__STATICRR:
            case BILLYPLAY__STATICRR:
                if (!RRRA) break;
                fallthrough__;
            case BILLYCOCK__STATICRR:
            case BILLYRAY__STATICRR:
            case BILLYRAYSTAYPUT__STATICRR:
            case BRAYSNIPER__STATICRR:
            case BUBBASTAND__STATICRR:
                pSprite->xrepeat = 25;
                pSprite->yrepeat = 21;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case COW__STATICRR:
                pSprite->xrepeat = 32;
                pSprite->yrepeat = 32;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case HEN__STATICRR:
            case HENSTAYPUT__STATICRR:
            case HENSTAND__STATICRR:
                if (pSprite->pal == 35)
                {
                    pSprite->xrepeat = 42;
                    pSprite->yrepeat = 30;
                    pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                }
                else
                {
                    pSprite->xrepeat = 21;
                    pSprite->yrepeat = 15;
                    pSprite->clipdist = 64;
                }
                break;
            case MINION__STATICRR:
            case MINIONSTAYPUT__STATICRR:
                pSprite->xrepeat = 16;
                pSprite->yrepeat = 16;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                if (RRRA && g_ufoSpawnMinion)
                    pSprite->pal = 8;
                break;
            case DOGRUN__STATICRR:
            case PIG__STATICRR:
                pSprite->xrepeat = 16;
                pSprite->yrepeat = 16;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case RABBIT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 18;
                pSprite->yrepeat = 18;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case MAMACLOUD__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 64;
                pSprite->yrepeat = 64;
                pSprite->cstat = 2;
                pSprite->cstat |= 512;
                pSprite->x += (krand2() & 2047) - 1024;
                pSprite->y += (krand2() & 2047) - 1024;
                pSprite->z += (krand2() & 2047) - 1024;
                break;
            case MAMA__STATICRR:
                if (!RRRA) break;
                if (pSprite->pal == 30)
                {
                    pSprite->xrepeat = 26;
                    pSprite->yrepeat = 26;
                    pSprite->clipdist = 75;
                }
                else if (pSprite->pal == 31)
                {
                    pSprite->xrepeat = 36;
                    pSprite->yrepeat = 36;
                    pSprite->clipdist = 100;
                }
                else if (pSprite->pal == 32)
                {
                    pSprite->xrepeat = 50;
                    pSprite->yrepeat = 50;
                    pSprite->clipdist = 100;
                }
                else
                {
                    pSprite->xrepeat = 50;
                    pSprite->yrepeat = 50;
                    pSprite->clipdist = 100;
                }
                break;
            case BIKERB__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 28;
                pSprite->yrepeat = 22;
                pSprite->clipdist = 72;
                break;
            case BIKERBV2__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 28;
                pSprite->yrepeat = 22;
                pSprite->clipdist = 72;
                break;
            case BIKER__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 28;
                pSprite->yrepeat = 22;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case CHEERB__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 28;
                pSprite->yrepeat = 22;
                pSprite->clipdist = 72;
                break;
            case CHEER__STATICRR:
            case CHEERSTAYPUT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 20;
                pSprite->yrepeat = 20;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case MAKEOUT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 26;
                pSprite->yrepeat = 26;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case MINIONBOAT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 16;
                pSprite->yrepeat = 16;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case HULKBOAT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 48;
                pSprite->yrepeat = 48;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case CHEERBOAT__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 32;
                pSprite->yrepeat = 32;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case TORNADO__STATICRR:
                pSprite->xrepeat = 64;
                pSprite->yrepeat = 128;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                pSprite->clipdist >>= 2;
                pSprite->cstat = 2;
                break;
            case LTH__STATICRR:
                pSprite->xrepeat = 24;
                pSprite->yrepeat = 22;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case ROCK__STATICRR:
            case ROCK2__STATICRR:
                if (!RRRA) break;
                pSprite->xrepeat = 64;
                pSprite->yrepeat = 64;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            case UFO1__STATICRR:
            case UFO2__STATICRR:
            case UFO3__STATICRR:
            case UFO4__STATICRR:
            case UFO5__STATICRR:
                pSprite->xrepeat = 32;
                pSprite->yrepeat = 32;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                pSprite->extra = 50;
                break;
            case SBMOVE__STATICRR:
                if (RRRA) break;
                pSprite->xrepeat = 48;
                pSprite->yrepeat = 48;
                pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
                break;
            }

            if (spriteNum >= 0) pSprite->lotag = 0;

            if ((pSprite->lotag > ud.player_skill) || ud.monsters_off == 1)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            else
            {
                A_Fall(newSprite);

                if (pSprite->picnum == RAT)
                {
                    pSprite->ang = krand2() & 2047;
                    pSprite->xrepeat = pSprite->yrepeat = 48;
                    pSprite->cstat = 0;
                }
                else
                {
                    pSprite->cstat |= 257;

                    if (pSprite->picnum != SHARK)
                        if (!RR || A_CheckSpriteFlags(newSprite, SFLAG_KILLCOUNT))
                            g_player[myconnectindex].ps->max_actors_killed++;
                }

                if (spriteNum >= 0)
                {
                    pActor->timetosleep = 0;
                    A_PlayAlertSound(newSprite);
                    changespritestat(newSprite, STAT_ACTOR);
                }
                else changespritestat(newSprite, STAT_ZOMBIEACTOR);

                if (RR && spriteNum >= 0)
                    pSprite->shade = sprite[spriteNum].shade;
            }

            break;
        case LOCATORS__STATIC:
            pSprite->cstat |= 32768;
            changespritestat(newSprite, STAT_LOCATOR);
            break;

        case ACTIVATORLOCKED__STATIC:
        case ACTIVATOR__STATIC:
            if (RR)
            {
                pSprite->cstat |= 32768;
                if (pSprite->picnum == ACTIVATORLOCKED)
                    sector[pSprite->sectnum].lotag ^= 16384;
            }
            else
            {
                pSprite->cstat = 32768;
                if (pSprite->picnum == ACTIVATORLOCKED)
                    sector[pSprite->sectnum].lotag |= 16384;
            }
            changespritestat(newSprite, STAT_ACTIVATOR);
            break;

        case DOORSHOCK__STATIC:
            pSprite->cstat |= 1+256;
            pSprite->shade = -12;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case OOZ__STATIC:
        case OOZ2__STATIC:
        {
            if (RR && pSprite->picnum == OOZ2) goto default_case;
            pSprite->shade = -12;

            if (spriteNum >= 0)
            {
                if (sprite[spriteNum].picnum == NUKEBARREL)
                    pSprite->pal = 8;
                if (!RR)
                    A_AddToDeleteQueue(newSprite);
            }

            changespritestat(newSprite, STAT_ACTOR);

            A_GetZLimits(newSprite);

            int const oozSize = (pActor->floorz-pActor->ceilingz)>>9;

            pSprite->yrepeat = oozSize;
            pSprite->xrepeat = 25 - (oozSize >> 1);
            pSprite->cstat |= (krand2() & 4);

            break;
        }

        case REACTOR2__STATIC:
        case REACTOR__STATIC:
            pSprite->extra = g_impactDamage;
            pSprite->cstat |= 257;
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            pSprite->pal   = 0;
            pSprite->shade = -17;

            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case HEAVYHBOMB__STATIC:
            if (!RR && spriteNum >= 0)
                pSprite->owner = spriteNum;
            else pSprite->owner = newSprite;

            pSprite->xrepeat = pSprite->yrepeat = 9;
            pSprite->yvel = 4;
            pSprite->cstat |= 257;

            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            pSprite->pal   = 0;
            pSprite->shade = -17;

            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;

        case RECON__STATIC:
            if (pSprite->lotag > ud.player_skill)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                goto SPAWN_END;
            }
            if (!RR || A_CheckSpriteFlags(newSprite, SFLAG_KILLCOUNT))
                g_player[myconnectindex].ps->max_actors_killed++;
            pActor->t_data[5] = 0;
            if (ud.monsters_off == 1)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            pSprite->extra = 130;
            pSprite->cstat |= 257; // Make it hitable

            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            pSprite->pal   = 0;
            pSprite->shade = -17;

            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;
        case DN64TILE34__STATIC:
        case DN64TILE43__STATIC:
        case DN64TILE50__STATIC:
            if (!REALITY)
                goto default_case;

        case ATOMICHEALTH__STATIC:
        case STEROIDS__STATIC:
        case HEATSENSOR__STATIC:
        case SHIELD__STATIC:
        case AIRTANK__STATIC:
        case TRIPBOMBSPRITE__STATIC:
        case JETPACK__STATIC:
        case HOLODUKE__STATIC:

        case FIRSTGUNSPRITE__STATIC:
        case CHAINGUNSPRITE__STATIC:
        case SHOTGUNSPRITE__STATIC:
        case RPGSPRITE__STATIC:
        case SHRINKERSPRITE__STATIC:
        case FREEZESPRITE__STATIC:
        case DEVISTATORSPRITE__STATIC:

        case SHOTGUNAMMO__STATIC:
        case FREEZEAMMO__STATIC:
        case HBOMBAMMO__STATIC:
        case CRYSTALAMMO__STATIC:
        case GROWAMMO__STATIC:
        case BATTERYAMMO__STATIC:
        case DEVISTATORAMMO__STATIC:
        case RPGAMMO__STATIC:
        case BOOTS__STATIC:
        case AMMO__STATIC:
        case AMMOLOTS__STATIC:
        case COLA__STATIC:
        case FIRSTAID__STATIC:
        case SIXPAK__STATIC:
        case RRTILE43__STATICRR:
        case BOWLINGBALLSPRITE__STATICRR:
        case RPG2SPRITE__STATICRR:
        case MOTOAMMO__STATICRR:
        case BOATAMMO__STATICRR:

            if (RR && !RRRA && (pSprite->picnum == RPG2SPRITE || pSprite->picnum == MOTOAMMO || pSprite->picnum == BOATAMMO)) goto default_case;

            if (spriteNum >= 0)
            {
                pSprite->lotag = 0;
                if (RR && pSprite->picnum == BOWLINGBALLSPRITE)
                    pSprite->zvel = 0;
                else
                {
                    pSprite->z -= ZOFFSET5;
                    pSprite->zvel = -1024;
                }
                A_SetSprite(newSprite, CLIPMASK0);
                pSprite->cstat = krand2()&4;
            }
            else
            {
                pSprite->owner = newSprite;
                pSprite->cstat = 0;
            }

            if (((!g_netServer && ud.multimode < 2) && pSprite->pal != 0) || (pSprite->lotag > ud.player_skill))
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            pSprite->pal = 0;

            if (pSprite->picnum == ATOMICHEALTH)
                pSprite->cstat |= 128;

            fallthrough__;
        case ACCESSCARD__STATIC:
            if ((g_netServer || (ud.multimode > 1 && g_fakeMultiMode < 2)) && !GTFLAGS(GAMETYPE_ACCESSCARDSPRITES) && pSprite->picnum == ACCESSCARD)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }
            else
            {
                if (pSprite->picnum == AMMO || (REALITY && pSprite->picnum == DN64TILE34))
                    pSprite->xrepeat = pSprite->yrepeat = 16;
                else pSprite->xrepeat = pSprite->yrepeat = 32;
            }

            pSprite->shade = -17;

            if (spriteNum >= 0)
            {
                changespritestat(newSprite, STAT_ACTOR);
            }
            else
            {
                changespritestat(newSprite, STAT_ZOMBIEACTOR);
                A_Fall(newSprite);
            }
            if (RR)
            {
                switch (DYNAMICTILEMAP(pSprite->picnum))
                {
                case FIRSTGUNSPRITE__STATIC:
                    pSprite->xrepeat = 16;
                    pSprite->yrepeat = 16;
                    break;
                case SHOTGUNAMMO__STATIC:
                    pSprite->xrepeat = 18;
                    pSprite->yrepeat = 17;
                    if (RRRA)
                        pSprite->cstat = 256;
                    break;
                case SIXPAK__STATIC:
                    pSprite->xrepeat = 13;
                    pSprite->yrepeat = 9;
                    if (RRRA)
                        pSprite->cstat = 256;
                    break;
                case FIRSTAID__STATIC:
                    pSprite->xrepeat = 8;
                    pSprite->yrepeat = 8;
                    break;
                case COLA__STATIC:
                    pSprite->xrepeat = 5;
                    pSprite->yrepeat = 4;
                    break;
                case AMMO__STATIC:
                    pSprite->xrepeat = 9;
                    pSprite->yrepeat = 9;
                    break;
                case MOTOAMMO__STATICRR:
                    if (!RRRA) break;
                    pSprite->xrepeat = 23;
                    pSprite->yrepeat = 23;
                    break;
                case BOATAMMO__STATICRR:
                    if (!RRRA) break;
                    pSprite->xrepeat = 16;
                    pSprite->yrepeat = 16;
                    break;
                case JETPACK__STATIC:
                    pSprite->xrepeat = 8;
                    pSprite->yrepeat = 6;
                    break;
                case STEROIDS__STATIC:
                    pSprite->xrepeat = 13;
                    pSprite->yrepeat = 9;
                    break;
                case ACCESSCARD__STATIC:
                    pSprite->xrepeat = 11;
                    pSprite->yrepeat = 12;
                    break;
                case HEATSENSOR__STATIC:
                    pSprite->xrepeat = 6;
                    pSprite->yrepeat = 4;
                    break;
                case AIRTANK__STATIC:
                    pSprite->xrepeat = 19;
                    pSprite->yrepeat = 16;
                    break;
                case BATTERYAMMO__STATIC:
                    pSprite->xrepeat = 15;
                    pSprite->yrepeat = 15;
                    break;
                case BOWLINGBALLSPRITE__STATICRR:
                    pSprite->xrepeat = 11;
                    pSprite->yrepeat = 11;
                    break;
                case TRIPBOMBSPRITE__STATIC:
                    pSprite->xrepeat = 11;
                    pSprite->yrepeat = 11;
                    pSprite->yvel = 4;
                    pSprite->xvel = 32;
                    break;
                case RPGSPRITE__STATIC:
                    pSprite->xrepeat = 16;
                    pSprite->yrepeat = 14;
                    break;
                case RPG2SPRITE__STATICRR:
                    if (!RRRA) break;
                    pSprite->xrepeat = 20;
                    pSprite->yrepeat = 20;
                    break;
                case SHRINKERSPRITE__STATIC:
                    pSprite->xrepeat = 22;
                    pSprite->yrepeat = 13;
                    break;
                case DEVISTATORSPRITE__STATIC:
                    pSprite->xrepeat = 18;
                    pSprite->yrepeat = 17;
                    break;
                case RRTILE43__STATICRR:
                    pSprite->xrepeat = 12;
                    pSprite->yrepeat = 7;
                    break;
                case GROWSPRITEICON__STATIC:
                    pSprite->xrepeat = 10;
                    pSprite->yrepeat = 9;
                    break;
                case DEVISTATORAMMO__STATIC:
                    pSprite->xrepeat = 10;
                    pSprite->yrepeat = 9;
                    break;
                case ATOMICHEALTH__STATIC:
                    pSprite->xrepeat = 8;
                    pSprite->yrepeat = 8;
                    break;
                case FREEZESPRITE__STATIC:
                    pSprite->xrepeat = 17;
                    pSprite->yrepeat = 16;
                    break;
                }
                pSprite->shade = sector[pSprite->sectnum].floorshade;
            }
            break;

        case WATERFOUNTAIN__STATIC:
            SLT(newSprite) = 1;
            fallthrough__;
        case TREE1__STATIC:
        case TREE2__STATIC:
        case TIRE__STATIC:
        case CONE__STATIC:
        case BOX__STATIC:
            if (RR && (pSprite->picnum == CONE || pSprite->picnum == BOX)) goto default_case;
            pSprite->cstat = 257; // Make it hitable
            sprite[newSprite].extra = 1;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case FLOORFLAME__STATIC:
            if (RR) goto default_case;
            pSprite->shade = -127;
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case BOUNCEMINE__STATIC:
            if (RR) goto default_case;
            pSprite->owner = newSprite;
            pSprite->cstat |= 1+256; //Make it hitable
            pSprite->xrepeat = pSprite->yrepeat = 24;
            pSprite->shade = -127;
            pSprite->extra = g_impactDamage<<2;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;
        case CAMERA1__STATIC:
            pSprite->extra = 1;
            pSprite->cstat &= 32768;

            if (g_damageCameras)
                pSprite->cstat |= 257;

            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
            }
            else
            {
                pSprite->pal = 0;
                changespritestat(newSprite, STAT_ACTOR);
            }
            break;
        case CAMERAPOLE__STATIC:
            pSprite->extra = 1;
            pSprite->cstat &= 32768;

            if (g_damageCameras)
                pSprite->cstat |= 257;
            fallthrough__;
        case GENERICPOLE__STATIC:
            if (RR && pSprite->picnum == GENERICPOLE) goto default_case;
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
            }
            else
                pSprite->pal = 0;
            break;

        case STEAM__STATIC:
            if (spriteNum >= 0)
            {
                pSprite->ang = sprite[spriteNum].ang;
                pSprite->cstat = 16+128+2;
                pSprite->xrepeat=pSprite->yrepeat=1;
                pSprite->xvel = -8;
                A_SetSprite(newSprite, CLIPMASK0);
            }
            fallthrough__;
        case CEILINGSTEAM__STATIC:
            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case SECTOREFFECTOR__STATIC:
            pSprite->cstat |= 32768;
            pSprite->xrepeat = pSprite->yrepeat = 0;

            switch (pSprite->lotag)
            {
#ifdef LEGACY_ROR
            case 40:
            case 41:
                if (RR) break;
                pSprite->cstat = 32;
                pSprite->xrepeat = pSprite->yrepeat = 64;
                changespritestat(newSprite, STAT_EFFECTOR);
                for (spriteNum=0; spriteNum < MAXSPRITES; spriteNum++)
                    if (sprite[spriteNum].picnum == SECTOREFFECTOR && (sprite[spriteNum].lotag == 40 || sprite[spriteNum].lotag == 41) &&
                            sprite[spriteNum].hitag == pSprite->hitag && newSprite != spriteNum)
                    {
//                        initprintf("found ror match\n");
                        pSprite->yvel = spriteNum;
                        break;
                    }
                goto SPAWN_END;
                break;
            case 46:
                if (RR) break;
                ror_protectedsectors[pSprite->sectnum] = 1;
                /* XXX: fall-through intended? */
                fallthrough__;
#endif
            case SE_49_POINT_LIGHT:
            case SE_50_SPOT_LIGHT:
            {
                int32_t j, nextj;

                for (TRAVERSE_SPRITE_SECT(headspritesect[pSprite->sectnum], j, nextj))
                    if (sprite[j].picnum == ACTIVATOR || sprite[j].picnum == ACTIVATORLOCKED)
                        pActor->flags |= SFLAG_USEACTIVATOR;
            }
            changespritestat(newSprite, pSprite->lotag==46 ? STAT_EFFECTOR : STAT_LIGHT);
            goto SPAWN_END;
            break;
            }

            pSprite->yvel = sector[sectNum].extra;

            switch (pSprite->lotag)
            {
            case SE_28_LIGHTNING:
                if (!RR)
                    T6(newSprite) = 65;// Delay for lightning
                break;
            case SE_7_TELEPORT: // Transporters!!!!
            case SE_23_ONE_WAY_TELEPORT:// XPTR END
                if (pSprite->lotag != SE_23_ONE_WAY_TELEPORT)
                {
                    for (spriteNum=0; spriteNum<MAXSPRITES; spriteNum++)
                        if (sprite[spriteNum].statnum < MAXSTATUS && sprite[spriteNum].picnum == SECTOREFFECTOR &&
                                (sprite[spriteNum].lotag == SE_7_TELEPORT || sprite[spriteNum].lotag == SE_23_ONE_WAY_TELEPORT) && newSprite != spriteNum && sprite[spriteNum].hitag == SHT(newSprite))
                        {
                            OW(newSprite) = spriteNum;
                            break;
                        }
                }
                else OW(newSprite) = newSprite;

                T5(newSprite) = (sector[sectNum].floorz == SZ(newSprite));  // ONFLOORZ
                pSprite->cstat = 0;
                changespritestat(newSprite, STAT_TRANSPORT);
                goto SPAWN_END;
            case SE_1_PIVOT:
                pSprite->owner = -1;
                T1(newSprite) = 1;
                break;
            case SE_18_INCREMENTAL_SECTOR_RISE_FALL:

                if (pSprite->ang == 512)
                {
                    T2(newSprite) = sector[sectNum].ceilingz;
                    if (pSprite->pal)
                        sector[sectNum].ceilingz = pSprite->z;
                }
                else
                {
                    T2(newSprite) = sector[sectNum].floorz;
                    if (pSprite->pal)
                        sector[sectNum].floorz = pSprite->z;
                }

                pSprite->hitag <<= 2;
                break;

            case SE_19_EXPLOSION_LOWERS_CEILING:
                pSprite->owner = -1;
                break;
            case SE_25_PISTON: // Pistons
                if (RR)
                    T5(newSprite) = sector[sectNum].ceilingz;
                else
                {
                    T4(newSprite) = sector[sectNum].ceilingz;
                    T5(newSprite) = 1;
                }
                sector[sectNum].ceilingz = pSprite->z;
                G_SetInterpolation(&sector[sectNum].ceilingz);
                break;
            case SE_35:
                sector[sectNum].ceilingz = pSprite->z;
                break;
            case SE_27_DEMO_CAM:
                if (ud.recstat == 1)
                {
                    pSprite->xrepeat=pSprite->yrepeat=64;
                    pSprite->cstat &= 32768;
                }
                break;
            case 47:
            case 48:
                if (!RRRA) break;
                fallthrough__;
            case SE_12_LIGHT_SWITCH:

                T2(newSprite) = sector[sectNum].floorshade;
                T3(newSprite) = sector[sectNum].ceilingshade;
                break;

            case SE_13_EXPLOSIVE:

                T1(newSprite) = sector[sectNum].ceilingz;
                T2(newSprite) = sector[sectNum].floorz;

                if (klabs(T1(newSprite)-pSprite->z) < klabs(T2(newSprite)-pSprite->z))
                    pSprite->owner = 1;
                else pSprite->owner = 0;

                if (pSprite->ang == 512)
                {
                    if (pSprite->owner)
                        sector[sectNum].ceilingz = pSprite->z;
                    else
                        sector[sectNum].floorz = pSprite->z;
#ifdef YAX_ENABLE
                    {
                        int16_t cf=!pSprite->owner, bn=yax_getbunch(sectNum, cf);
                        int32_t jj, daz=SECTORFLD(sectNum,z, cf);

                        if (bn >= 0)
                        {
                            for (SECTORS_OF_BUNCH(bn, cf, jj))
                            {
                                SECTORFLD(jj,z, cf) = daz;
                                SECTORFLD(jj,stat, cf) &= ~256;
                                SECTORFLD(jj,stat, cf) |= 128 + 512+2048;
                            }
                            for (SECTORS_OF_BUNCH(bn, !cf, jj))
                            {
                                SECTORFLD(jj,z, !cf) = daz;
                                SECTORFLD(jj,stat, !cf) &= ~256;
                                SECTORFLD(jj,stat, !cf) |= 128 + 512+2048;
                            }
                        }
                    }
#endif
                }
                else
                    sector[sectNum].ceilingz = sector[sectNum].floorz = pSprite->z;

                if (sector[sectNum].ceilingstat&1)
                {
                    sector[sectNum].ceilingstat ^= 1;
                    T4(newSprite) = 1;

                    if (!pSprite->owner && pSprite->ang==512)
                    {
                        sector[sectNum].ceilingstat ^= 1;
                        T4(newSprite) = 0;
                    }

                    sector[sectNum].ceilingshade =
                        sector[sectNum].floorshade;

                    if (pSprite->ang==512)
                    {
                        int const startwall = sector[sectNum].wallptr;
                        int const endwall   = startwall + sector[sectNum].wallnum;
                        for (bssize_t j = startwall; j < endwall; j++)
                        {
                            int const nextSect = wall[j].nextsector;

                            if (nextSect >= 0)
                            {
                                if (!(sector[nextSect].ceilingstat & 1))
                                {
                                    sector[sectNum].ceilingpicnum = sector[nextSect].ceilingpicnum;
                                    sector[sectNum].ceilingshade  = sector[nextSect].ceilingshade;
                                    break;  // Leave earily
                                }
                            }
                        }
                    }
                }

                break;

            case SE_17_WARP_ELEVATOR:
            {
                T3(newSprite) = sector[sectNum].floorz;  // Stopping loc

                int nextSectNum = nextsectorneighborz(sectNum, sector[sectNum].floorz, -1, -1);

                if (EDUKE32_PREDICT_TRUE(nextSectNum >= 0))
                    T4(newSprite) = sector[nextSectNum].ceilingz;
                else
                {
                    // use elevator sector's ceiling as heuristic
                    T4(newSprite) = sector[sectNum].ceilingz;

                    OSD_Printf(OSD_ERROR "WARNING: SE17 sprite %d using own sector's ceilingz to "
                                         "determine when to warp. Sector %d adjacent to a door?\n",
                               newSprite, sectNum);
                }

                nextSectNum = nextsectorneighborz(sectNum, sector[sectNum].ceilingz, 1, 1);

                if (EDUKE32_PREDICT_TRUE(nextSectNum >= 0))
                    T5(newSprite) = sector[nextSectNum].floorz;
                else
                {
                    // heuristic
                    T5(newSprite) = sector[sectNum].floorz;

                    OSD_Printf(OSD_ERROR "WARNING: SE17 sprite %d using own sector %d's floorz.\n",
                               newSprite, sectNum);
                }

                if (numplayers < 2 && !g_netServer)
                {
                    G_SetInterpolation(&sector[sectNum].floorz);
                    G_SetInterpolation(&sector[sectNum].ceilingz);
                }
            }
            break;

            case SE_24_CONVEYOR:
                pSprite->yvel <<= 1;
            case SE_36_PROJ_SHOOTER:
                break;

            case SE_20_STRETCH_BRIDGE:
            {
                int       closestDist = INT32_MAX;
                int       closestWall = 0;
                int const startWall   = sector[sectNum].wallptr;
                int const endWall     = startWall + sector[sectNum].wallnum;

                for (bssize_t findWall=startWall; findWall<endWall; findWall++)
                {
                    int const x = wall[findWall].x;
                    int const y = wall[findWall].y;
                    int const d = FindDistance2D(pSprite->x - x, pSprite->y - y);

                    if (d < closestDist)
                    {
                        closestDist = d;
                        closestWall = findWall;
                    }
                }

                T2(newSprite) = closestWall;

                closestDist = INT32_MAX;

                for (bssize_t findWall=startWall; findWall<endWall; findWall++)
                {
                    int const x = wall[findWall].x;
                    int const y = wall[findWall].y;
                    int const d = FindDistance2D(pSprite->x - x, pSprite->y - y);

                    if (d < closestDist && findWall != T2(newSprite))
                    {
                        closestDist = d;
                        closestWall = findWall;
                    }
                }

                T3(newSprite) = closestWall;
            }

            break;

            case SE_3_RANDOM_LIGHTS_AFTER_SHOT_OUT:
            {

                T4(newSprite)=sector[sectNum].floorshade;

                sector[sectNum].floorshade   = pSprite->shade;
                sector[sectNum].ceilingshade = pSprite->shade;

                pSprite->owner = sector[sectNum].ceilingpal << 8;
                pSprite->owner |= sector[sectNum].floorpal;

                //fix all the walls;

                int const startWall = sector[sectNum].wallptr;
                int const endWall = startWall+sector[sectNum].wallnum;

                for (bssize_t w=startWall; w<endWall; ++w)
                {
                    if (!(wall[w].hitag & 1))
                        wall[w].shade = pSprite->shade;

                    if ((wall[w].cstat & 2) && wall[w].nextwall >= 0)
                        wall[wall[w].nextwall].shade = pSprite->shade;
                }
                break;
            }

            case SE_31_FLOOR_RISE_FALL:
            {
                T2(newSprite) = sector[sectNum].floorz;

                if (pSprite->ang != 1536)
                {
                    sector[sectNum].floorz = pSprite->z;
                    Yax_SetBunchZs(sectNum, YAX_FLOOR, pSprite->z);
                }

                int const startWall = sector[sectNum].wallptr;
                int const endWall   = startWall + sector[sectNum].wallnum;

                for (bssize_t w = startWall; w < endWall; ++w)
                    if (wall[w].hitag == 0)
                        wall[w].hitag = 9999;

                G_SetInterpolation(&sector[sectNum].floorz);
                Yax_SetBunchInterpolation(sectNum, YAX_FLOOR);
            }
            break;

            case SE_32_CEILING_RISE_FALL:
            {
                T2(newSprite) = sector[sectNum].ceilingz;
                T3(newSprite) = pSprite->hitag;

                if (pSprite->ang != 1536)
                {
                    sector[sectNum].ceilingz = pSprite->z;
                    Yax_SetBunchZs(sectNum, YAX_CEILING, pSprite->z);
                }

                int const startWall = sector[sectNum].wallptr;
                int const endWall   = startWall + sector[sectNum].wallnum;

                for (bssize_t w = startWall; w < endWall; ++w)
                    if (wall[w].hitag == 0)
                        wall[w].hitag = 9999;

                G_SetInterpolation(&sector[sectNum].ceilingz);
                Yax_SetBunchInterpolation(sectNum, YAX_CEILING);
            }
            break;

            case SE_4_RANDOM_LIGHTS: //Flashing lights
            {
                T3(newSprite) = sector[sectNum].floorshade;

                int const startWall = sector[sectNum].wallptr;
                int const endWall   = startWall + sector[sectNum].wallnum;

                pSprite->owner = sector[sectNum].ceilingpal << 8;
                pSprite->owner |= sector[sectNum].floorpal;

                for (bssize_t w = startWall; w < endWall; ++w)
                    if (wall[w].shade > T4(newSprite))
                        T4(newSprite) = wall[w].shade;
            }
            break;

            case SE_9_DOWN_OPEN_DOOR_LIGHTS:
                if (sector[sectNum].lotag &&
                        labs(sector[sectNum].ceilingz-pSprite->z) > 1024)
                    sector[sectNum].lotag |= 32768u; //If its open
                fallthrough__;
            case SE_8_UP_OPEN_DOOR_LIGHTS:
                //First, get the ceiling-floor shade
                {
                    T1(newSprite) = sector[sectNum].floorshade;
                    T2(newSprite) = sector[sectNum].ceilingshade;

                    int const startWall = sector[sectNum].wallptr;
                    int const endWall   = startWall + sector[sectNum].wallnum;

                    for (bssize_t w = startWall; w < endWall; ++w)
                        if (wall[w].shade > T3(newSprite))
                            T3(newSprite) = wall[w].shade;

                    T4(newSprite) = 1;  // Take Out;
                }
                break;
            case 88:
                //First, get the ceiling-floor shade
                {
                    if (!RRRA) break;
                    T1(newSprite) = sector[sectNum].floorshade;
                    T2(newSprite) = sector[sectNum].ceilingshade;

                    int const startWall = sector[sectNum].wallptr;
                    int const endWall   = startWall + sector[sectNum].wallnum;

                    for (bssize_t w = startWall; w < endWall; ++w)
                        if (wall[w].shade > T3(newSprite))
                            T3(newSprite) = wall[w].shade;

                    T4(newSprite) = 1;  // Take Out;
                }
                break;

            case SE_11_SWINGING_DOOR:  // Pivitor rotater
                T4(newSprite) = (pSprite->ang > 1024) ? 2 : -2;
                fallthrough__;
            case SE_0_ROTATING_SECTOR:
            case SE_2_EARTHQUAKE:      // Earthquakemakers
            case SE_5:                 // Boss Creature
            case SE_6_SUBWAY:          // Subway
            case SE_14_SUBWAY_CAR:     // Caboos
            case SE_15_SLIDING_DOOR:   // Subwaytype sliding door
            case SE_16_REACTOR:        // That rotating blocker reactor thing
            case SE_26:                // ESCELATOR
            case SE_30_TWO_WAY_TRAIN:  // No rotational subways
                if (pSprite->lotag == SE_0_ROTATING_SECTOR)
                {
                    if (sector[sectNum].lotag == ST_30_ROTATE_RISE_BRIDGE)
                    {
                        sprite[newSprite].clipdist = (pSprite->pal) ? 1 : 0;
                        T4(newSprite) = sector[sectNum].floorz;
                        sector[sectNum].hitag = newSprite;
                    }

                    for (spriteNum = MAXSPRITES-1; spriteNum>=0; spriteNum--)
                    {
                        if (sprite[spriteNum].statnum < MAXSTATUS)
                            if (sprite[spriteNum].picnum == SECTOREFFECTOR &&
                                    sprite[spriteNum].lotag == SE_1_PIVOT &&
                                    sprite[spriteNum].hitag == pSprite->hitag)
                            {
                                if (pSprite->ang == 512)
                                {
                                    pSprite->x = sprite[spriteNum].x;
                                    pSprite->y = sprite[spriteNum].y;
                                }
                                break;
                            }
                    }
                    if (EDUKE32_PREDICT_FALSE(spriteNum == -1))
                    {
                        OSD_Printf(OSD_ERROR "Found lonely Sector Effector (lotag 0) at (%d,%d)\n",
                            TrackerCast(pSprite->x),TrackerCast(pSprite->y));
                        changespritestat(newSprite, STAT_ACTOR);
                        goto SPAWN_END;
                    }
                    pSprite->owner = spriteNum;
                }

                if (REALITY)
                    RT_MS_Add(sectNum, pSprite->x, pSprite->y);

                {
                    int const startWall = sector[sectNum].wallptr;
                    int const endWall = startWall+sector[sectNum].wallnum;

                    T2(newSprite) = tempwallptr;
                    for (bssize_t w = startWall; w < endWall; ++w)
                    {
                        g_origins[tempwallptr].x = wall[w].x - pSprite->x;
                        g_origins[tempwallptr].y = wall[w].y - pSprite->y;

                        tempwallptr++;
                        if (EDUKE32_PREDICT_FALSE(tempwallptr >= MAXANIMPOINTS))
                        {
                            Bsprintf(tempbuf, "Too many moving sectors at (%d,%d).\n",
                                TrackerCast(wall[w].x), TrackerCast(wall[w].y));
                            G_GameExit(tempbuf);
                        }
                    }
                }

                if (pSprite->lotag == SE_5 || pSprite->lotag == SE_30_TWO_WAY_TRAIN ||
                        pSprite->lotag == SE_6_SUBWAY || pSprite->lotag == SE_14_SUBWAY_CAR)
                {
#ifdef YAX_ENABLE
                    int outerWall = -1;
#endif
                    int const startWall = sector[sectNum].wallptr;
                    int const endWall   = startWall + sector[sectNum].wallnum;

                    pSprite->extra = ((uint16_t)sector[sectNum].hitag != UINT16_MAX);

                    // TRAIN_SECTOR_TO_SE_INDEX
                    sector[sectNum].hitag = newSprite;

                    spriteNum = 0;

                    int foundWall = startWall;

                    for (; foundWall<endWall; foundWall++)
                    {
                        if (wall[ foundWall ].nextsector >= 0 &&
                                sector[ wall[ foundWall ].nextsector].hitag == 0 &&
                                ((int16_t)sector[ wall[ foundWall ].nextsector].lotag < 3 || (RRRA && (int16_t)sector[wall[foundWall].nextsector].lotag == 160)))
                        {
#ifdef YAX_ENABLE
                            outerWall = wall[foundWall].nextwall;
#endif
                            foundWall = wall[foundWall].nextsector;
                            spriteNum = 1;
                            break;
                        }
                    }

#ifdef YAX_ENABLE
                    pActor->t_data[9] = -1;

                    if (outerWall >= 0)
                    {
                        int upperSect = yax_vnextsec(outerWall, YAX_CEILING);

                        if (upperSect >= 0)
                        {
                            int foundEffector = headspritesect[upperSect];

                            for (; foundEffector >= 0; foundEffector = nextspritesect[foundEffector])
                                if (sprite[foundEffector].picnum == SECTOREFFECTOR && sprite[foundEffector].lotag == pSprite->lotag)
                                    break;

                            if (foundEffector < 0)
                            {
                                Sect_SetInterpolation(upperSect);
                                pActor->t_data[9] = upperSect;
                            }
                        }
                    }
#endif
                    if (spriteNum == 0)
                    {
                        Bsprintf(tempbuf,"Subway found no zero'd sectors with locators\nat (%d,%d).\n",
                            TrackerCast(pSprite->x),TrackerCast(pSprite->y));
                        G_GameExit(tempbuf);
                    }

                    pSprite->owner = -1;
                    T1(newSprite) = foundWall;

                    if (pSprite->lotag != SE_30_TWO_WAY_TRAIN)
                        T4(newSprite) = pSprite->hitag;
                }
                else if (pSprite->lotag == SE_16_REACTOR)
                    T4(newSprite) = sector[sectNum].ceilingz;
                else if (pSprite->lotag == SE_26)
                {
                    T4(newSprite)  = pSprite->x;
                    T5(newSprite)  = pSprite->y;
                    pSprite->zvel  = (pSprite->shade == sector[sectNum].floorshade) ? -256 : 256;  // UP
                    pSprite->shade = 0;
                }
                else if (pSprite->lotag == SE_2_EARTHQUAKE)
                {
                    T6(newSprite) = sector[pSprite->sectnum].floorheinum;
                    sector[pSprite->sectnum].floorheinum = 0;
                }
            }

            switch (pSprite->lotag)
            {
                case SE_6_SUBWAY:
                case SE_14_SUBWAY_CAR:
                case SE_30_TWO_WAY_TRAIN:
                    if (pSprite->lotag != SE_30_TWO_WAY_TRAIN || (REALITY && pSprite->pal))
                    {
                        S_FindMusicSFX(sectNum, &spriteNum);
                        // XXX: uh.. what?
                        if (spriteNum == -1)
                        {
                            if (RR && sector[pSprite->sectnum].floorpal == 7)
                                spriteNum = 456;
                            else
                                spriteNum = REALITY ? 50 : SUBWAY;
                        }
                        pActor->lastv.x = spriteNum;
                    }
                    if (g_netServer || numplayers > 1)
                        break;
                    fallthrough__;
                case SE_0_ROTATING_SECTOR:
                case SE_1_PIVOT:
                case SE_5:
                case SE_11_SWINGING_DOOR:
                case SE_15_SLIDING_DOOR:
                case SE_16_REACTOR:
                case SE_26:
                    Sect_SetInterpolation(sprite[newSprite].sectnum);
                    if (REALITY)
                        RT_MS_SetInterpolation(sprite[newSprite].sectnum);
                    break;
            }

            if (RRRA && sprite[newSprite].lotag >= 150 && sprite[newSprite].lotag <= 155)
                changespritestat(newSprite, STAT_RAROR);
            else
                changespritestat(newSprite, STAT_EFFECTOR);
            break;

        case SEENINE__STATIC:
        case OOZFILTER__STATIC:
            pSprite->shade = -16;
            if (pSprite->xrepeat <= 8)
            {
                pSprite->cstat   = 32768;
                pSprite->xrepeat = 0;
                pSprite->yrepeat = 0;
            }
            else pSprite->cstat = 1+256;

            pSprite->extra = g_impactDamage << 2;
            pSprite->owner = newSprite;

            changespritestat(newSprite, STAT_STANDABLE);
            break;

        case CRACK1__STATIC:
        case CRACK2__STATIC:
        case CRACK3__STATIC:
        case CRACK4__STATIC:
        case FIREEXT__STATIC:
            if (RR && pSprite->picnum == FIREEXT) goto default_case;
            if (!RR && pSprite->picnum == FIREEXT)
            {
                pSprite->cstat = 257;
                pSprite->extra = g_impactDamage<<2;
            }
            else
            {
                pSprite->cstat |= (pSprite->cstat & 48) ? 1 : 17;
                pSprite->extra = 1;
            }

            if ((!g_netServer && ud.multimode < 2) && pSprite->pal != 0)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
                break;
            }

            pSprite->pal   = 0;
            pSprite->owner = newSprite;
            pSprite->xvel  = 8;

            changespritestat(newSprite, STAT_STANDABLE);
            A_SetSprite(newSprite,CLIPMASK0);
            break;

        case EMPTYBIKE__STATICRR:
            if (!RRRA) goto default_case;
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal == 1)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                break;
            }
            pSprite->pal = 0;
            pSprite->xrepeat = 18;
            pSprite->yrepeat = 18;
            pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
            pSprite->owner = 100;
            pSprite->cstat |= 257;
            pSprite->lotag = 1;
            changespritestat(newSprite, 1);
            break;
        case EMPTYBOAT__STATICRR:
            if (!RRRA) goto default_case;
            if ((!g_netServer && ud.multimode < 2) && pSprite->pal == 1)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                break;
            }
            pSprite->pal = 0;
            pSprite->xrepeat = 32;
            pSprite->yrepeat = 32;
            pSprite->clipdist = mulscale7(pSprite->xrepeat, tilesiz[pSprite->picnum].x);
            pSprite->owner = 20;
            pSprite->cstat |= 257;
            pSprite->lotag = 1;
            changespritestat(newSprite, 1);
            break;

        case TOILET__STATIC:
        case STALL__STATIC:
        case RRTILE2121__STATICRR:
        case RRTILE2122__STATICRR:
            pSprite->lotag = 1;
            pSprite->cstat |= 257;
            pSprite->clipdist = 8;
            pSprite->owner = newSprite;
            break;

        case CANWITHSOMETHING2__STATIC:
        case CANWITHSOMETHING3__STATIC:
        case CANWITHSOMETHING4__STATIC:
            if (RR) goto default_case;
            fallthrough__;
        case CANWITHSOMETHING__STATIC:
        case RUBBERCAN__STATIC:
            pSprite->extra = 0;
            fallthrough__;
        case EXPLODINGBARREL__STATIC:
        case HORSEONSIDE__STATIC:
        case FIREBARREL__STATIC:
        case NUKEBARREL__STATIC:
        case FIREVASE__STATIC:
        case NUKEBARRELDENTED__STATIC:
        case NUKEBARRELLEAKED__STATIC:
        case WOODENHORSE__STATIC:
            if (spriteNum >= 0)
                pSprite->xrepeat = pSprite->yrepeat = 32;
            pSprite->clipdist = 72;
            A_Fall(newSprite);
            if (spriteNum >= 0)
                pSprite->owner = spriteNum;
            else pSprite->owner = newSprite;
            fallthrough__;
        case EGG__STATIC:
            if (ud.monsters_off == 1 && pSprite->picnum == EGG)
            {
                pSprite->xrepeat = pSprite->yrepeat = 0;
                changespritestat(newSprite, STAT_MISC);
            }
            else
            {
                if (pSprite->picnum == EGG)
                    pSprite->clipdist = 24;
                pSprite->cstat = 257|(krand2()&4);
                changespritestat(newSprite, STAT_ZOMBIEACTOR);
            }
            break;

        case TOILETWATER__STATIC:
            pSprite->shade = -16;
            if (REALITY)
                pSprite->cstat |= 2;
            changespritestat(newSprite, STAT_STANDABLE);
            break;
        case RRTILE63__STATICRR:
            pSprite->cstat |= 32768;
            pSprite->xrepeat = 1;
            pSprite->yrepeat = 1;
            pSprite->clipdist = 1;
            changespritestat(newSprite, 100);
            break;
        case DN64TILE3809__STATIC://
        case DN64TILE3804__STATIC://
            if (!REALITY) goto default_case;
            pSprite->cstat |= 257;
            pSprite->clipdist = 32;
            changespritestat(newSprite, STAT_ZOMBIEACTOR);
            break;
        }

SPAWN_END:
    return newSprite;
}

static int G_MaybeTakeOnFloorPal(tspritetype *pSprite, int sectNum)
{
    int const floorPal = sector[sectNum].floorpal;

    if (floorPal && !g_noFloorPal[floorPal] && !A_CheckSpriteFlags(pSprite->owner, SFLAG_NOPAL))
    {
        pSprite->pal = floorPal;
        return 1;
    }

    return 0;
}

template <int rotations>
static int getofs_viewtype(int angDiff)
{
    return ((((angDiff + 3072) & 2047) * rotations + 1024) >> 11) % rotations;
}

template <int rotations>
static int viewtype_mirror(uint16_t & cstat, int frameOffset)
{
    if (frameOffset > rotations / 2)
    {
        cstat |= 4;
        return rotations - frameOffset;
    }

    cstat &= ~4;
    return frameOffset;
}

template <int mirrored_rotations>
static int getofs_viewtype_mirrored(uint16_t & cstat, int angDiff)
{
    return viewtype_mirror<mirrored_rotations*2-2>(cstat, getofs_viewtype<mirrored_rotations*2-2>(angDiff));
}

// XXX: this fucking sucks and needs to be replaced with a SFLAG
static int G_CheckAdultTile(int tileNum)
{
    UNREFERENCED_PARAMETER(tileNum);
    switch (tileNum)
    {
        case FEM1__STATIC:
        case FEM2__STATIC:
        case FEM3__STATIC:
        case FEM4__STATIC:
        case FEM5__STATIC:
        case FEM6__STATIC:
        case FEM7__STATIC:
        case FEM8__STATIC:
        case FEM9__STATIC:
        case MAN__STATIC:
        case MAN2__STATIC:
        case WOMAN__STATIC:
        case PODFEM1__STATIC:
        case FEMPIC1__STATIC:
        case FEMPIC2__STATIC:
        case FEMPIC3__STATIC:
        case FEMPIC4__STATIC:
        case FEMPIC5__STATIC:
        case FEMPIC6__STATIC:
        case FEMPIC7__STATIC:
        case BLOODYPOLE__STATIC:
        case FEM6PAD__STATIC:
        case TAMPON__STATIC:
        case XXXSTACY__STATIC:
        case 4946:
        case 4947:
        case 4560:
        case 4561:
        case 4562:
        case 4498:
        case 4957:
            if (REALITY) return 0;
            fallthrough__;
        case OOZ2__STATIC:
        case WALLBLOOD7__STATIC:
        case WALLBLOOD8__STATIC:
        case FETUS__STATIC:
        case FETUSJIB__STATIC:
        case FETUSBROKE__STATIC:
        case HOTMEAT__STATIC:
        case FOODOBJECT16__STATIC:
        case 693:
        case 2254:
            if (RR) return 0;
            return 1;
        case FEM10__STATIC:
        case NAKED1__STATIC:
        case FEMMAG1__STATIC:
        case FEMMAG2__STATIC:
        case STATUE__STATIC:
        case STATUEFLASH__STATIC:
        case DOLPHIN1__STATIC:
        case DOLPHIN2__STATIC:
        case TOUGHGAL__STATIC:
            if (REALITY) return 0;
            fallthrough__;
        case OOZ__STATIC:
        case WALLBLOOD1__STATIC:
        case WALLBLOOD2__STATIC:
        case WALLBLOOD3__STATIC:
        case WALLBLOOD4__STATIC:
        case WALLBLOOD5__STATIC:
        case SUSHIPLATE1__STATIC:
        case SUSHIPLATE2__STATIC:
        case SUSHIPLATE3__STATIC:
        case SUSHIPLATE4__STATIC:
            return 1;
    }
    return 0;
}

void G_DoSpriteAnimations(int32_t ourx, int32_t oury, int32_t ourz, int32_t oura, int32_t smoothratio)
{
    UNREFERENCED_PARAMETER(ourz);
    int32_t j, frameOffset, playerNum;
    intptr_t l;

    if (spritesortcnt == 0)
    {
#ifdef DEBUGGINGAIDS
        g_spriteStat.numonscreen = 0;
#endif
        return;
    }
#ifdef LEGACY_ROR
    ror_sprite = -1;
#endif
    for (j=spritesortcnt-1; j>=0; j--)
    {
        auto const t = &tsprite[j];
        const int32_t i = t->owner;
        auto const s = &sprite[i];

        switch (DYNAMICTILEMAP(s->picnum))
        {
        case SECTOREFFECTOR__STATIC:
            if (!RR && (s->lotag == 40 || s->lotag == 41))
            {
                t->cstat = 32768;
#ifdef LEGACY_ROR
                if (ror_sprite == -1)
                    ror_sprite = i;
#endif
            }

            if (t->lotag == SE_27_DEMO_CAM && ud.recstat == 1)
            {
                t->picnum = 11+(((int) totalclock>>3)&1);
                t->cstat |= 128;
            }
            else
                t->xrepeat = t->yrepeat = 0;
            break;
        }
    }

    for (j=spritesortcnt-1; j>=0; j--)
    {
        auto const t = &tsprite[j];
        const int32_t i = t->owner;
        spritetype *const s = &sprite[i];

        if (t->picnum < GREENSLIME || t->picnum > GREENSLIME+7)
            switch (DYNAMICTILEMAP(t->picnum))
            {
            case PIG__STATICRR:
            case DOGRUN__STATICRR:
            case VIXEN__STATICRR:
            case CHEER__STATICRR:
                if (DEER)
                {
                    if ((t->cstat & 32768) == 0 && (t->cstat & 257) != 0)
                    {
                        if (klabs(ourx - t->x) + klabs(oury - t->y) < 46080)
                        {
                            if (klabs(oura - (getangle(t->x - ourx, t->y - oury) & 2047)) < 128)
                                sub_5A250(32);
                            else
                                sub_5A250(64);
                        }
                    }
                }
                goto default_case1;
            case PUKE__STATIC:
                if (RR) goto default_case1;
                fallthrough__;
            case BLOODPOOL__STATIC:
            case FOOTPRINTS__STATIC:
            case FOOTPRINTS2__STATIC:
            case FOOTPRINTS3__STATIC:
            case FOOTPRINTS4__STATIC:
                if (t->shade == 127) continue;
                break;
            case RESPAWNMARKERRED__STATIC:
            case RESPAWNMARKERYELLOW__STATIC:
            case RESPAWNMARKERGREEN__STATIC:
                if (RR) goto default_case1;
                if (ud.marker == 0 && !Survival_LifeSymbolTSprite(t, i, oura))  // Survival's extra life always shows
                    t->xrepeat = t->yrepeat = 0;
                continue;
            case CHAIR3__STATIC:
#ifdef USE_OPENGL
                if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum,t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
                {
                    t->cstat &= ~4;
                    break;
                }
#endif
                frameOffset = getofs_viewtype_mirrored<5>(t->cstat, t->ang - oura);
                t->picnum = s->picnum+frameOffset;
                break;
            case BLOODSPLAT1__STATIC:
            case BLOODSPLAT2__STATIC:
            case BLOODSPLAT3__STATIC:
            case BLOODSPLAT4__STATIC:
                if (ud.lockout) t->xrepeat = t->yrepeat = 0;
                else if (t->pal == 6)
                {
                    t->shade = -127;
                    continue;
                }
                fallthrough__;
            case BULLETHOLE__STATIC:
            case CRACK1__STATIC:
            case CRACK2__STATIC:
            case CRACK3__STATIC:
            case CRACK4__STATIC:
                t->shade = 16;
                continue;
            case NEON1__STATIC:
            case NEON2__STATIC:
            case NEON3__STATIC:
            case NEON4__STATIC:
            case NEON5__STATIC:
            case NEON6__STATIC:
                continue;
            case RRTILE1947__STATICRR:
            case RRTILE2859__STATICRR:
            case RRTILE3774__STATICRR:
            case RRTILE5088__STATICRR:
            case RRTILE8094__STATICRR:
            case RRTILE8096__STATICRR:
                if (!RRRA) goto default_case1;
                continue;
            default:
default_case1:
                // NOTE: wall-aligned sprites will never take on ceiling/floor shade...
                if ((t->cstat&16) || (A_CheckEnemySprite(t) &&
                    (unsigned)t->owner < MAXSPRITES && sprite[t->owner].extra > 0) || t->statnum == STAT_PLAYER)
                {
                    if (RR && g_shadedSector[s->sectnum] == 1)
                    {
                        s->shade = 16;
                        t->shade = 16;
                    }
                    continue;
                }
            }

        // ... since this is not reached:
        if (t->cstat&CSTAT_SPRITE_NOSHADE)
            l = sprite[t->owner].shade;
        else
        {
            if (sector[t->sectnum].ceilingstat&1)
            {
                if (RR)
                    l = s->shade;
                else
                    l = sector[t->sectnum].ceilingshade;
            }
            else
                l = sector[t->sectnum].floorshade;

            if (l < -127)
                l = -127;
        }

        t->shade = l;
    }

    for (j=spritesortcnt-1; j>=0; j--) //Between drawrooms() and drawmasks()
    {
        int32_t switchpic;
        int32_t curframe;
        int32_t scrofs_action;
        //is the perfect time to animate sprites
        auto const t = &tsprite[j];
        const int32_t i = t->owner;
        // XXX: what's up with the (i < 0) check?
        // NOTE: not const spritetype because set at SET_SPRITE_NOT_TSPRITE (see below).
        EDUKE32_STATIC_ASSERT(sizeof(uspritetype) == sizeof(tspritetype)); // see TSPRITE_SIZE
        uspritetype *const pSprite = (i < 0) ? (uspritetype *)&tsprite[j] : (uspritetype *)&sprite[i];

        if (ud.lockout && G_CheckAdultTile(DYNAMICTILEMAP(pSprite->picnum)))
        {
            t->xrepeat = t->yrepeat = 0;
            continue;
        }

        if (!RR && pSprite->picnum == NATURALLIGHTNING)
        {
            t->shade = -127;
            t->clipdist |= TSPR_FLAGS_NO_SHADOW;
        }

        if (t->statnum == TSPR_TEMP)
            continue;

        Bassert(i >= 0);

        const DukePlayer_t *const ps = (pSprite->statnum != STAT_ACTOR && pSprite->picnum == APLAYER && pSprite->owner >= 0) ? g_player[P_GetP(pSprite)].ps : NULL;
        if (ps && ps->newowner == -1)
        {
            t->x -= mulscale16(65536-smoothratio,ps->pos.x-ps->opos.x);
            t->y -= mulscale16(65536-smoothratio,ps->pos.y-ps->opos.y);
            t->z = ps->opos.z + mulscale16(smoothratio,ps->pos.z-ps->opos.z) + (40<<8);

            if (RR)
            {
                pSprite->xrepeat = 24;
                pSprite->yrepeat = 17;
            }
        }
        else if ((pSprite->statnum == STAT_DEFAULT && pSprite->picnum != CRANEPOLE) || pSprite->statnum == STAT_PLAYER ||
                 pSprite->statnum == STAT_STANDABLE || pSprite->statnum == STAT_PROJECTILE || pSprite->statnum == STAT_MISC || pSprite->statnum == STAT_ACTOR)
        {
            t->x -= mulscale16(65536-smoothratio,pSprite->x-actor[i].bpos.x);
            t->y -= mulscale16(65536-smoothratio,pSprite->y-actor[i].bpos.y);
            t->z -= mulscale16(65536-smoothratio,pSprite->z-actor[i].bpos.z);
        }

        if (Survival_LifeSymbolTSprite(t, i, oura))  // the extra life's "+1": placed for this view
            continue;

        const int32_t sect = pSprite->sectnum;

        curframe = AC_CURFRAME(actor[i].t_data);
        scrofs_action = AC_ACTION_ID(actor[i].t_data);
        switchpic = pSprite->picnum;
        // Some special cases because dynamictostatic system can't handle
        // addition to constants.
        if ((pSprite->picnum >= SCRAP6) && (pSprite->picnum<=SCRAP6+7))
            switchpic = SCRAP5;
        else if ((pSprite->picnum==MONEY+1) || (pSprite->picnum==MAIL+1) || (pSprite->picnum==PAPER+1))
            switchpic--;
        else if (REALITY && ((pSprite->picnum==ACCESSSWITCH+1) || (pSprite->picnum==ACCESSSWITCH2+1)))
            switchpic--;

        switch (DYNAMICTILEMAP(switchpic))
        {
        case RESPAWNMARKERRED__STATICRR:
        case RESPAWNMARKERYELLOW__STATICRR:
        case RESPAWNMARKERGREEN__STATICRR:
            if (!RR) goto default_case2;
            t->picnum = 861 + (((int32_t) totalclock >> 4) & 13);
            if (pSprite->picnum == RESPAWNMARKERRED)
                t->pal = 0;
            else if (pSprite->picnum == RESPAWNMARKERYELLOW)
                t->pal = 1;
            else
                t->pal = 2;
            if (ud.marker == 0)
                t->xrepeat = t->yrepeat = 0;
            break;
        case DUKELYINGDEAD__STATIC:
            if (RR)
            {
                pSprite->x = 24;
                pSprite->y = 17;
                if (pSprite->extra > 0)
                    t->z += (6<<8);
            }
            else
                t->z += (24<<8);
            break;
        case BLOODPOOL__STATIC:
        case FOOTPRINTS__STATIC:
        case FOOTPRINTS2__STATIC:
        case FOOTPRINTS3__STATIC:
        case FOOTPRINTS4__STATIC:
            if (t->pal == 6)
                t->shade = -127;
            fallthrough__;
        case PUKE__STATIC:
        case MONEY__STATIC:
            //case MONEY+1__STATIC:
        case MAIL__STATIC:
            //case MAIL+1__STATIC:
        case PAPER__STATIC:
            //case PAPER+1__STATIC:
            if (RR && (switchpic == PUKE || switchpic == MAIL || switchpic == PAPER)) goto default_case2;
            if (ud.lockout && pSprite->pal == 2)
            {
                t->xrepeat = t->yrepeat = 0;
                continue;
            }
            break;
        case TRIPBOMB__STATIC:
            if (RR) goto default_case2;
            continue;
        case TRIPBOMBSPRITE__STATIC:
            if (!RR) goto default_case2;
            continue;
        case FORCESPHERE__STATIC:
            if (t->statnum == STAT_MISC)
            {
                int16_t const sqa = getangle(sprite[pSprite->owner].x - g_player[screenpeek].ps->pos.x,
                                       sprite[pSprite->owner].y - g_player[screenpeek].ps->pos.y);
                int16_t const sqb = getangle(sprite[pSprite->owner].x - t->x, sprite[pSprite->owner].y - t->y);

                if (klabs(G_GetAngleDelta(sqa,sqb)) > 512)
                    if (ldist(&sprite[pSprite->owner],(const spritetype *)t) < ldist(&sprite[g_player[screenpeek].ps->i],&sprite[pSprite->owner]))
                        t->xrepeat = t->yrepeat = 0;
            }
            continue;
        case BURNING2__STATIC:
            if (RR) goto default_case2;
            fallthrough__;
        case BURNING__STATIC:
            if (sprite[pSprite->owner].statnum == STAT_PLAYER)
            {
                int const playerNum = P_Get(pSprite->owner);

                if (display_mirror == 0 && playerNum == screenpeek && g_player[playerNum].ps->over_shoulder_on == 0)
                    t->xrepeat = 0;
                else
                {
                    t->ang = getangle(ourx - t->x, oury - t->y);
                    t->x   = sprite[pSprite->owner].x + (sintable[(t->ang + 512) & 2047] >> 10);
                    t->y   = sprite[pSprite->owner].y + (sintable[t->ang & 2047] >> 10);
                }
            }
            break;

        case ATOMICHEALTH__STATIC:
            t->z -= ZOFFSET6;
            break;
        case GROWAMMO__STATIC:
            if (!REALITY) goto default_case2;
            fallthrough__;
        case CRYSTALAMMO__STATIC:
            t->shade = (sintable[((int32_t) totalclock<<4)&2047]>>10);
            if (RR) break;
            continue;
        case VIEWSCREEN__STATIC:
        case VIEWSCREEN2__STATIC:
        {
            if (RR) goto default_case2;
            int const viewscrShift = G_GetViewscreenSizeShift(t);
            int const viewscrTile = TILE_VIEWSCR-viewscrShift;

            if (g_curViewscreen >= 0 && actor[OW(i)].t_data[0] == 1)
            {
                t->picnum = STATIC;
                t->cstat |= (wrand()&12);
                t->xrepeat += 10;
                t->yrepeat += 9;
            }
            else if (g_curViewscreen == i && display_mirror != 3 && waloff[viewscrTile] && walock[viewscrTile] > 200)
            {
                // this exposes a sprite sorting issue which needs to be debugged further...
#if 0
                if (spritesortcnt < maxspritesonscreen)
                {
                    auto const newt = &tsprite[spritesortcnt++];

                    *newt = *t;

                    newt->cstat |= 2|512;
                    newt->x += (sintable[(newt->ang+512)&2047]>>12);
                    newt->y += (sintable[newt->ang&2047]>>12);
                    updatesector(newt->x, newt->y, &newt->sectnum);
                }
#endif
                t->picnum = viewscrTile;
#if VIEWSCREENFACTOR > 0
                t->xrepeat >>= viewscrShift;
                t->yrepeat >>= viewscrShift;
#endif
            }

            break;
        }
        case SHRINKSPARK__STATIC:
            if (RR)
            {
                if (RRRA && (sprite[pSprite->owner].picnum == CHEER || sprite[pSprite->owner].picnum == CHEERSTAYPUT))
                {
                    t->picnum = CHEERBLADE + (((int32_t) totalclock >> 4) & 3);
                    t->shade = -127;
                }
                else
                    t->picnum = SHRINKSPARK + (((int32_t) totalclock >> 4) & 7);
            }
            else
                t->picnum = SHRINKSPARK+(((int32_t) totalclock>>4)&3);
            break;
        case CHEERBOMB__STATICRR:
            if (!RRRA) goto default_case2;
            t->picnum = CHEERBOMB+( ((int32_t) totalclock>>4)&3 );
            break;
        case GROWSPARK__STATIC:
            if (RR) goto default_case2;
            t->picnum = GROWSPARK+(((int32_t) totalclock>>4)&3);
            break;
        case SPIT__STATIC:
            if (!RR) goto default_case2;
            t->picnum = SPIT + (((int32_t) totalclock >> 4) & 3);
            if (RRRA)
            {
                if (sprite[pSprite->owner].picnum == MINION && sprite[pSprite->owner].pal == 8)
                    t->picnum = RRTILE3500 + (((int32_t) totalclock >> 4) % 6);
                else if (sprite[pSprite->owner].picnum == MINION && sprite[pSprite->owner].pal == 19)
                {
                    t->picnum = RRTILE5090 + (((int32_t) totalclock >> 4) & 3);
                    t->shade = -127;
                }
                else if (sprite[pSprite->owner].picnum == MAMA)
                {
#ifdef USE_OPENGL
                    if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum, t->pal) >= 0 &&
                        !(spriteext[i].flags & SPREXT_NOTMD))
                    {
                        int32_t v = getangle(t->xvel, t->zvel >> 4);

                        spriteext[i].mdpitch = (v > 1023 ? v - 2048 : v);
                        t->cstat &= ~4;
                        t->picnum = RRTILE7274;
                        break;
                    }
#endif
                    frameOffset = getofs_viewtype_mirrored<5>(t->cstat, pSprite->ang - getangle(pSprite->x-ourx, pSprite->y-oury));
                    t->picnum = RRTILE7274 + frameOffset;
                }
            }
            break;
        case EMPTYBIKE__STATICRR:
            if (!RRRA) goto default_case2;
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum, t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - getangle(pSprite->x - ourx, pSprite->y - oury));
            t->picnum = EMPTYBIKE + frameOffset;
            break;
        case EMPTYBOAT__STATICRR:
            if (!RRRA) goto default_case2;
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum, t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - getangle(pSprite->x - ourx, pSprite->y - oury));
            t->picnum = EMPTYBOAT + frameOffset;
            break;
        case RPG__STATIC:
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum,t->pal) >= 0 &&
                    !(spriteext[i].flags & SPREXT_NOTMD))
            {
                int32_t v = getangle(t->xvel, t->zvel>>4);

                spriteext[i].mdpitch = (v > 1023 ? v-2048 : v);
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - getangle(pSprite->x-ourx, pSprite->y-oury));
            t->picnum = RPG+frameOffset;
            break;
        case RPG2__STATICRR:
            if (!RRRA) goto default_case2;
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum,t->pal) >= 0 &&
                    !(spriteext[i].flags & SPREXT_NOTMD))
            {
                int32_t v = getangle(t->xvel, t->zvel>>4);

                spriteext[i].mdpitch = (v > 1023 ? v-2048 : v);
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - getangle(pSprite->x-ourx, pSprite->y-oury));
            t->picnum = RPG2+frameOffset;
            break;

        case RECON__STATIC:
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(t->picnum,t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - getangle(pSprite->x-ourx, pSprite->y-oury));

            // RECON_T4
            if (klabs(curframe) > 64)
                frameOffset += 7;  // tilted recon car

            t->picnum = RECON+frameOffset;

            break;
        case APLAYER__STATIC:
            playerNum = P_GetP(pSprite);
        {
            if (!REALITY && t->pal == 1) t->z -= (18<<8);

            if (g_player[playerNum].ps->over_shoulder_on > 0 && g_player[playerNum].ps->newowner < 0)
            {
                t->ang = fix16_to_int(
                g_player[playerNum].ps->q16ang
                + mulscale16((((g_player[playerNum].ps->q16ang + 1024 - g_player[playerNum].ps->oq16ang) & 2047) - 1024), smoothratio));
#ifdef USE_OPENGL
                if (bpp > 8 && usemodels && md_tilehasmodel(t->picnum, t->pal) >= 0)
                {
                    static int32_t targetang = 0;

                    if (g_player[playerNum].inputBits->extbits&(1<<1))
                    {
                        if (g_player[playerNum].inputBits->extbits&(1<<2))targetang += 16;
                        else if (g_player[playerNum].inputBits->extbits&(1<<3)) targetang -= 16;
                        else if (targetang > 0) targetang -= targetang>>2;
                        else if (targetang < 0) targetang += (-targetang)>>2;
                    }
                    else
                    {
                        if (g_player[playerNum].inputBits->extbits&(1<<2))targetang -= 16;
                        else if (g_player[playerNum].inputBits->extbits&(1<<3)) targetang += 16;
                        else if (targetang > 0) targetang -= targetang>>2;
                        else if (targetang < 0) targetang += (-targetang)>>2;
                    }

                    targetang = clamp(targetang, -128, 128);
                    t->ang += targetang;
                }
                else
#endif
                if (s_downCamDrawing <= 0)  // (Survival's down camera: solid; near him, half see-through)
                    t->cstat |= s_downCamDrawing ? 2 | 512 : 2;
                if (screenpeek == myconnectindex && numplayers >= 2)
                {
                    t->x = omypos.x+mulscale16(mypos.x-omypos.x,smoothratio);
                    t->y = omypos.y+mulscale16(mypos.y-omypos.y,smoothratio);
                    t->z = omypos.z+mulscale16(mypos.z-omypos.z,smoothratio)+(40<<8);
                    t->ang = fix16_to_int(omyang+mulscale16((fix16_to_int(myang+F16(1024)-omyang)&2047)-1024,smoothratio));
                    t->sectnum = mycursectnum;
                }

            }

            if (!REALITY && (g_netServer || ud.multimode > 1) && (display_mirror || screenpeek != playerNum || pSprite->owner == -1))
            {
                if (ud.showweapons && sprite[g_player[playerNum].ps->i].extra > 0 && g_player[playerNum].ps->curr_weapon > 0
                        && spritesortcnt < maxspritesonscreen)
                {
                    tspritetype *const newTspr       = &tsprite[spritesortcnt];
                    int const          currentWeapon = g_player[playerNum].ps->curr_weapon;

                    *newTspr         = *t;
                    newTspr->statnum = TSPR_TEMP;
                    newTspr->cstat   = 0;
                    newTspr->pal     = 0;
                    newTspr->picnum  = (currentWeapon == GROW_WEAPON ? GROWSPRITEICON : WeaponPickupSprites[currentWeapon]);
                    if (RR)
                    {
                        newTspr->picnum = 0;
                        switch(DYNAMICWEAPONMAP(g_player[playerNum].ps->curr_weapon))
                        {
                            case PISTOL_WEAPON__STATIC:      newTspr->picnum = FIRSTGUNSPRITE;       break;
                            case SHOTGUN_WEAPON__STATIC:     newTspr->picnum = SHOTGUNSPRITE;        break;
                            case CHAINGUN_WEAPON__STATIC:    newTspr->picnum = CHAINGUNSPRITE;       break;
                            case RPG_WEAPON__STATIC:         newTspr->picnum = RPGSPRITE;            break;
                            case CHICKEN_WEAPON__STATIC:     newTspr->picnum = RPGSPRITE;            break;
                            case HANDREMOTE_WEAPON__STATIC:
                            case HANDBOMB_WEAPON__STATIC:    newTspr->picnum = HEAVYHBOMB;           break;
                            case TRIPBOMB_WEAPON__STATIC:    newTspr->picnum = TRIPBOMBSPRITE;       break;
                            case BOWLINGBALL_WEAPON__STATIC: newTspr->picnum = BOWLINGBALLSPRITE;    break;
                            case SHRINKER_WEAPON__STATIC:    newTspr->picnum = SHRINKSPARK;          break;
                            case GROW_WEAPON__STATIC:        newTspr->picnum = SHRINKSPARK;          break;
                            case FREEZE_WEAPON__STATIC:      newTspr->picnum = DEVISTATORSPRITE;     break;
                            case DEVISTATOR_WEAPON__STATIC:  newTspr->picnum = FREEZESPRITE;         break;
                        }
                    }
                    newTspr->z       = (pSprite->owner >= 0) ? g_player[playerNum].ps->pos.z - ZOFFSET4 : pSprite->z - (51 << 8);
                    newTspr->xrepeat = (newTspr->picnum == HEAVYHBOMB) ? 10 : 16;
                    if (RRRA && (g_player[playerNum].ps->on_motorcycle || g_player[playerNum].ps->on_boat))
                        newTspr->xrepeat = 0;
                    newTspr->yrepeat = newTspr->xrepeat;

                    spritesortcnt++;
                }

                if (g_player[playerNum].inputBits->extbits & (1 << 7) && !ud.pause_on && spritesortcnt < maxspritesonscreen)
                {
                    tspritetype *const playerTyping = t;

                    playerTyping->statnum = TSPR_TEMP;
                    playerTyping->cstat   = 0;
                    playerTyping->picnum  = RESPAWNMARKERGREEN;
                    playerTyping->z       = (pSprite->owner >= 0) ? (g_player[playerNum].ps->pos.z - (20 << 8)) : (pSprite->z - (96 << 8));
                    playerTyping->xrepeat = 32;
                    playerTyping->yrepeat = 32;
                    playerTyping->pal     = 20;

                    spritesortcnt++;
                }
            }

            if (pSprite->owner == -1)
            {
#ifdef USE_OPENGL
                if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum,t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
                {
                    frameOffset = 0;
                    t->cstat &= ~4;
                }
                else
#endif
                    frameOffset = getofs_viewtype_mirrored<5>(t->cstat, pSprite->ang - oura);

                if (sector[pSprite->sectnum].lotag == ST_2_UNDERWATER) frameOffset += 1795-1405;
                else if ((actor[i].floorz-pSprite->z) > (64<<8)) frameOffset += 60;

                t->picnum += frameOffset;
                t->pal = g_player[playerNum].ps->palookup;

                goto PALONLY;
            }

            if (g_player[playerNum].ps->on_crane == -1 && (sector[pSprite->sectnum].lotag&0x7ff) != 1)  // ST_1_ABOVE_WATER ?
            {
                l = pSprite->z-actor[g_player[playerNum].ps->i].floorz+(3<<8);
                // SET_SPRITE_NOT_TSPRITE
                if (l > 1024 && pSprite->yrepeat > 32 && pSprite->extra > 0)
                    pSprite->yoffset = (int8_t)tabledivide32_noinline(l, pSprite->yrepeat<<2);
                else pSprite->yoffset=0;
            }

            if (g_player[playerNum].ps->newowner > -1)
            {
                // Display APLAYER sprites with action PSTAND when viewed through
                // a camera.  Not implemented for Lunatic.
                const intptr_t *aplayer_scr = g_tile[APLAYER].execPtr;
                // [0]=strength, [1]=actionofs, [2]=moveofs

                scrofs_action = aplayer_scr[1];
                curframe = 0;
            }

            if (ud.camerasprite == -1 && g_player[playerNum].ps->newowner == -1)
            {
                if (pSprite->owner >= 0 && display_mirror == 0 && g_player[playerNum].ps->over_shoulder_on == 0)
                {
                    if ((!g_netServer && ud.multimode < 2) || ((g_netServer || ud.multimode > 1) && playerNum == screenpeek))
                    {
                        if (videoGetRenderMode() == REND_POLYMER)
                            t->clipdist |= TSPR_FLAGS_INVISIBLE_WITH_SHADOW;
                        else
                        {
                            t->owner = -1;
                            t->xrepeat = t->yrepeat = 0;
                            continue;
                        }

#ifdef USE_OPENGL
                        if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum, t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
                        {
                            frameOffset = 0;
                            t->cstat &= ~4;
                        }
                        else
#endif
                            frameOffset = getofs_viewtype_mirrored<5>(t->cstat, pSprite->ang - oura);

                        if (sector[t->sectnum].lotag == ST_2_UNDERWATER) frameOffset += 1795-1405;
                        else if ((actor[i].floorz-pSprite->z) > (64<<8)) frameOffset += 60;

                        t->picnum += frameOffset;
                        t->pal = g_player[playerNum].ps->palookup;
                    }
                }
            }
PALONLY:
            G_MaybeTakeOnFloorPal(t, sect);

            if (pSprite->owner == -1) continue;

            if (t->z > actor[i].floorz && t->xrepeat < 32)
                t->z = actor[i].floorz;

            if (RRRA)
            {
                if (g_player[playerNum].ps->on_motorcycle && playerNum == screenpeek)
                {
                    t->picnum = RRTILE7219;
                    t->xrepeat = 18;
                    t->yrepeat = 18;
                    scrofs_action = 0;
                    curframe = 0;
                }
                else if (g_player[playerNum].ps->on_motorcycle)
                {
                    t->xrepeat = 18;
                    t->yrepeat = 18;
                    scrofs_action = 0;
                    curframe = 0;
#ifdef USE_OPENGL
                    if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum, t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
                    {
                        frameOffset = 0;
                        t->cstat &= ~4;
                        t->picnum = RRTILE7213;
                    }
                    else
#endif
                        frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - oura);

                    t->picnum = RRTILE7213 + frameOffset;
                }
                else if (g_player[playerNum].ps->on_boat && playerNum == screenpeek)
                {
                    t->picnum = RRTILE7190;
                    t->xrepeat = 32;
                    t->yrepeat = 32;
                    scrofs_action = 0;
                    curframe = 0;
                }
                else if (g_player[playerNum].ps->on_boat)
                {
                    t->xrepeat = 32;
                    t->yrepeat = 32;
                    scrofs_action = 0;
                    curframe = 0;
#ifdef USE_OPENGL
                    if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum, t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
                    {
                        frameOffset = 0;
                        t->cstat &= ~4;
                        t->picnum = RRTILE7213;
                    }
                    else
#endif
                        frameOffset = getofs_viewtype_mirrored<7>(t->cstat, pSprite->ang - oura);

                    t->picnum = RRTILE7184 + frameOffset;
                }
            }

            break;
        }
        case RRTILE2460__STATICRR:
        case RRTILE2465__STATICRR:
        case BIKEJIBA__STATICRR:
        case BIKEJIBB__STATICRR:
        case BIKEJIBC__STATICRR:
        case BIKERJIBA__STATICRR:
        case BIKERJIBB__STATICRR:
        case BIKERJIBC__STATICRR:
        case BIKERJIBD__STATICRR:
        case CHEERJIBA__STATICRR:
        case CHEERJIBB__STATICRR:
        case CHEERJIBC__STATICRR:
        case CHEERJIBD__STATICRR:
        case FBOATJIBA__STATICRR:
        case FBOATJIBB__STATICRR:
        case RABBITJIBA__STATICRR:
        case RABBITJIBB__STATICRR:
        case RABBITJIBC__STATICRR:
        case MAMAJIBA__STATICRR:
        case MAMAJIBB__STATICRR:
            if (!RRRA) goto default_case2;
            fallthrough__;
        case MINJIBA__STATICRR:
        case MINJIBB__STATICRR:
        case MINJIBC__STATICRR:
        case JIBS1__STATIC:
        case JIBS2__STATIC:
        case JIBS3__STATIC:
        case JIBS4__STATIC:
        case JIBS5__STATIC:
        case JIBS6__STATIC:
        case HEADJIB1__STATIC:
        case LEGJIB1__STATIC:
        case ARMJIB1__STATIC:
        case LIZMANHEAD1__STATIC:
        case LIZMANARM1__STATIC:
        case LIZMANLEG1__STATIC:
        case DUKELEG__STATIC:
        case DUKEGUN__STATIC:
        case DUKETORSO__STATIC:
        case BILLYJIBA__STATICRR:
        case BILLYJIBB__STATICRR:
        case HULKJIBA__STATICRR:
        case HULKJIBB__STATICRR:
        case HULKJIBC__STATICRR:
        case COOTJIBA__STATICRR:
        case COOTJIBB__STATICRR:
        case COOTJIBC__STATICRR:
            if (RR)
            {
                if (switchpic == HEADJIB1 || switchpic == LEGJIB1 || switchpic == ARMJIB1
                    || switchpic == LIZMANHEAD1 || switchpic == LIZMANARM1 || switchpic == LIZMANLEG1)
                    goto default_case2;
            }
            if (RRRA && t->pal == 19 && (switchpic == MINJIBA || switchpic == MINJIBB || switchpic == MINJIBC))
                t->shade = -127;
            if (ud.lockout)
            {
                t->xrepeat = t->yrepeat = 0;
                continue;
            }
            if (t->pal == 6)
                t->shade = -120;
            if (RR && g_shadedSector[pSprite->sectnum] == 1)
                t->shade = 16;
            fallthrough__;
        case SCRAP1__STATIC:
        case SCRAP2__STATIC:
        case SCRAP3__STATIC:
        case SCRAP4__STATIC:
        case SCRAP5__STATIC:
            if ((RR || actor[i].picnum == BLIMP) && t->picnum == SCRAP1 && pSprite->yvel >= 0)
                t->picnum = pSprite->yvel < MAXUSERTILES ? pSprite->yvel : 0;
            else t->picnum += T1(i);
            if (!RR)
                t->shade = -128+6 < t->shade ? t->shade-6 : -128; // effectively max(t->shade-6, -128) while avoiding (signed!) underflow

            G_MaybeTakeOnFloorPal(t, sect);
            break;
        case WATERBUBBLE__STATIC:
            if (sector[t->sectnum].floorpicnum == FLOORSLIME)
            {
                t->pal = 7;
                break;
            }
            fallthrough__;
        case ACCESSCARD__STATIC:
            if (!REALITY)
                goto default_case2;
            if (t->pal == 21)
                t->picnum = DN64TILE65;
            else if (t->pal == 23)
                t->picnum = DN64TILE66;
            break;
        case ACCESSSWITCH__STATIC:
            if (!REALITY)
                goto default_case2;
            if (t->pal == 21)
                t->picnum += DN64TILE172 - ACCESSSWITCH;
            else if (t->pal == 23)
                t->picnum += DN64TILE174 - ACCESSSWITCH;
            break;
        case ACCESSSWITCH2__STATIC:
            if (!REALITY)
                goto default_case2;
            if (t->pal == 21)
                t->picnum += DN64TILE176 - ACCESSSWITCH2;
            else if (t->pal == 23)
                t->picnum += DN64TILE178 - ACCESSSWITCH2;
            break;
        case LASERLINE__STATIC:
            if (!REALITY)
                goto default_case2;
            t->picnum = DN64TILE3922 + ((int32_t)totalclock/4) % 3;
            break;
        case DN64TILE3634__STATIC:
        {
            if (!REALITY)
                goto default_case2;
            int offset;
            if (t->xvel == 0)
                offset = 0;
            else
                offset = ((int)totalclock>>5) % 5;
            if (t->zvel == 0)
            {
                if (offset > 2)
                {
                    offset = 5 - offset;
                    t->cstat |= 4;
                }
                t->picnum = DN64TILE3831+offset;
            }
            else
            {
                if (offset > 2)
                {
                    offset = 5 - offset;
                    t->cstat |= 8;
                }
                t->picnum = DN64TILE3634+offset;
            }
            break;
        }
        case DN64TILE3841__STATIC:
            if (!REALITY)
                goto default_case2;
            t->xrepeat = t->yrepeat = (t->yvel + 100) / 4;
            break;
        default:
default_case2:
            G_MaybeTakeOnFloorPal(t, sect);
            break;
        }

        if (G_HaveActor(pSprite->picnum) && scrofs_action != 0 && (!RR || (t->cstat & 48) != 48))
        {
            if ((unsigned)scrofs_action + ACTION_VIEWTYPE >= (unsigned)g_scriptSize)
                goto skip;

            l = apScript[scrofs_action + ACTION_VIEWTYPE];
            uint16_t const action_flags = apScript[scrofs_action + ACTION_FLAGS];

            int const invertp = l < 0;
            l = klabs(l);

#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum,t->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                frameOffset = 0;
                t->cstat &= ~4;
            }
            else
#endif
            {
                int const viewAng = ((l > 4 && l != 8) || action_flags & AF_VIEWPOINT) ? getangle(pSprite->x-ourx, pSprite->y-oury) : oura;
                int const angDiff = invertp ? viewAng - pSprite->ang : pSprite->ang - viewAng;

                switch (l)
                {
                case 2:
                    frameOffset = getofs_viewtype<8>(angDiff) & 1;
                    break;

                case 3:
                case 4:
                    frameOffset = viewtype_mirror<7>(t->cstat, getofs_viewtype<16>(angDiff) & 7);
                    break;

                case 5:
                    frameOffset = getofs_viewtype_mirrored<5>(t->cstat, angDiff);
                    break;
                case 7:
                    frameOffset = getofs_viewtype_mirrored<7>(t->cstat, angDiff);
                    break;
                case 8:
                    frameOffset = getofs_viewtype<8>(angDiff);
                    t->cstat &= ~4;
                    break;
                /*case 9:
                    frameOffset = getofs_viewtype_mirrored<9>(t->cstat, angDiff);
                    break;
                case 12:
                    frameOffset = getofs_viewtype<12>(angDiff);
                    t->cstat &= ~4;
                    break;
                case 16:
                    frameOffset = getofs_viewtype<16>(angDiff);
                    t->cstat &= ~4;
                    break;*/
                default:
                    if (RR)
                    {
                        if (A_CheckEnemySprite(pSprite) && pSprite->statnum == STAT_ZOMBIEACTOR && pSprite->extra > 0)
                        {
                            int const angDiff = pSprite->ang-getangle(pSprite->x-ourx, pSprite->y-oury);
                            frameOffset = getofs_viewtype_mirrored<5>(t->cstat, angDiff);
                            break;
                        }
                    }
                    frameOffset = 0;
                    break;
                }
            }

            t->picnum += frameOffset + apScript[scrofs_action + ACTION_STARTFRAME] + l*curframe;
            // XXX: t->picnum can be out-of-bounds by bad user code.

            if (l > 0)
                while (tilesiz[t->picnum].x == 0 && t->picnum > 0)
                    t->picnum -= l;       //Hack, for actors

            if (actor[i].dispicnum >= 0)
                actor[i].dispicnum = t->picnum;
        }
//        else if (display_mirror == 1)
//            t->cstat |= 4;
        /* completemirror() already reverses the drawn frame, so the above isn't necessary.
         * Even Polymost's and Polymer's mirror seems to function correctly this way. */

skip:
        // Night vision goggles tsprite tinting.
        // XXX: Currently, for the splitscreen mod, sprites will be pal6-colored iff the first
        // player has nightvision on.  We should pass stuff like "from which player is this view
        // supposed to be" as parameters ("drawing context") instead of relying on globals.
        if (!RR && g_player[screenpeek].ps->inv_amount[GET_HEATS] > 0 && g_player[screenpeek].ps->heat_on &&
                (A_CheckEnemySprite(pSprite) || A_CheckSpriteFlags(t->owner,SFLAG_NVG) || pSprite->picnum == APLAYER || pSprite->statnum == STAT_DUMMYPLAYER))
        {
            if (REALITY)
                t->shade = -127;
            else
            {
                t->pal = 6;
                t->shade = 0;
            }
        }

        if (RR && !RRRA && pSprite->picnum == SBMOVE)
            t->shade = -127;

        // Fake floor shadow, implemented by inserting a new tsprite.
        if (pSprite->statnum == STAT_DUMMYPLAYER || A_CheckEnemySprite(pSprite) || A_CheckSpriteFlags(t->owner,SFLAG_SHADOW) || (pSprite->picnum == APLAYER && pSprite->owner >= 0))
            if ((!RR || (pSprite->cstat&48) == 0) && t->statnum != TSPR_TEMP && pSprite->picnum != EXPLOSION2 && (RR || pSprite->picnum != HANGLIGHT) && pSprite->picnum != DOMELITE && (RR || pSprite->picnum != HOTMEAT)
                && (!RR || pSprite->picnum != TORNADO) && (!RR || pSprite->picnum != EXPLOSION3) && (!RR || RRRA || pSprite->picnum != SBMOVE))
            {
                if (actor[i].dispicnum < 0)
                {
#ifdef DEBUGGINGAIDS
                    // A negative actor[i].dispicnum used to mean 'no floor shadow please', but
                    // that was a bad hack since the value could propagate to sprite[].picnum.
                    OSD_Printf(OSD_ERROR "actor[%d].dispicnum = %d\n", i, actor[i].dispicnum);
#endif
                    actor[i].dispicnum=0;
                    continue;
                }

                if ((actor[i].flags & SFLAG_NOFLOORSHADOW) || REALITY)
                    continue;

                if (ud.shadows && spritesortcnt < (maxspritesonscreen-2)
#ifdef POLYMER
                    && !(videoGetRenderMode() == REND_POLYMER && pr_lighting != 0)
#endif
                    )
                {
                    if (DEER && klabs(sector[sect].ceilingheinum - sector[sect].floorheinum) > 576) continue;
                    if (RRRA && (sector[sect].lotag & 0xff) == 160) continue;
                    int const shadowZ = (DEER || (sector[sect].lotag & 0xff) > 2 || pSprite->statnum == STAT_PROJECTILE ||
                                   pSprite->statnum == STAT_MISC || pSprite->picnum == DRONE || (!RR && pSprite->picnum == COMMANDER))
                                  ? sector[sect].floorz
                                  : actor[i].floorz;

                    if ((pSprite->z-shadowZ) < ZOFFSET3 && g_player[screenpeek].ps->pos.z < shadowZ)
                    {
                        tspritetype *const tsprShadow = &tsprite[spritesortcnt];

                        *tsprShadow         = *t;
                        tsprShadow->statnum = TSPR_TEMP;
                        tsprShadow->yrepeat = (t->yrepeat >> 3);

                        if (t->yrepeat < 4)
                            t->yrepeat = 4;

                        tsprShadow->shade   = 127;
                        tsprShadow->cstat  |= 2;
                        tsprShadow->z       = shadowZ;
                        tsprShadow->pal     = ud.shadow_pal;


#ifdef USE_OPENGL
                        if (videoGetRenderMode() >= REND_POLYMOST)
                        {
                            if (usemodels && md_tilehasmodel(t->picnum,t->pal) >= 0)
                            {
                                tsprShadow->yrepeat = 0;
                                // 512:trans reverse
                                //1024:tell MD2SPRITE.C to use Z-buffer hacks to hide overdraw issues
                                tsprShadow->clipdist |= TSPR_FLAGS_MDHACK;
                                tsprShadow->cstat |= 512;
                            }
                            else
                            {
                                int const ii
                                = getangle(tsprShadow->x - g_player[screenpeek].ps->pos.x, tsprShadow->y - g_player[screenpeek].ps->pos.y);

                                tsprShadow->x += sintable[(ii+2560)&2047]>>9;
                                tsprShadow->y += sintable[(ii+2048)&2047]>>9;
                            }
                        }
#endif
                        spritesortcnt++;
                    }
                }
            }
        
        if (DEER)
        {
            if (pSprite->picnum == 806)
                t->picnum = 1023;
        }
        else switch (DYNAMICTILEMAP(pSprite->picnum))
        {
        case LASERLINE__STATIC:
            if (RR) break;
            if (sector[t->sectnum].lotag == ST_2_UNDERWATER) t->pal = 8;
            t->z = sprite[pSprite->owner].z-(3<<8);
            if (g_tripbombLaserMode == 2 && g_player[screenpeek].ps->heat_on == 0)
                t->yrepeat = 0;
            fallthrough__;
        case EXPLOSION2BOT__STATIC:
            if (REALITY && pSprite->picnum == EXPLOSION2BOT)
                break;
            fallthrough__;
        case GROWSPARK__STATIC:
        case SHRINKEREXPLOSION__STATIC:
        case FLOORFLAME__STATIC:
            if (RR) break;
            fallthrough__;
        case FREEZEBLAST__STATIC:
            if (REALITY && pSprite->picnum == FREEZEBLAST)
                break;
            fallthrough__;
        case ATOMICHEALTH__STATIC:
        case FIRELASER__STATIC:
        case SHRINKSPARK__STATIC:
        case CHAINGUN__STATIC:
        case RPG__STATIC:
        case EXPLOSION2__STATIC:
        case EXPLOSION3__STATICRR:
        case OWHIP__STATICRR:
        case UWHIP__STATICRR:
        case RPG2__STATICRR:
        case RRTILE1790__STATICRR:
rrcoolexplosion1:
            if (RR && !RRRA && (pSprite->picnum == RPG2 || pSprite->picnum == RRTILE1790)) break;
            if (t->picnum == EXPLOSION2)
            {
                g_player[screenpeek].ps->visibility = -127;
                //g_restorePalette = 1;   // JBF 20040101: why?
                if (RR)
                    t->pal = 0;
            }
            else if (RR && t->picnum == FIRELASER)
                t->picnum = FIRELASER+(((int32_t) totalclock>>2)&5);
            t->shade = -127;
            t->clipdist |= TSPR_FLAGS_DRAW_LAST | TSPR_FLAGS_NO_SHADOW;
            break;
        case UFOBEAM__STATICRR:
        case RRTILE3586__STATICRR:
        case RRTILE3587__STATICRR:
            t->cstat |= 32768;
            pSprite->cstat |= 32768;
            break;
        case DESTRUCTO__STATICRR:
            t->cstat |= 32768;
            break;
        case FIRE__STATIC:
        case FIRE2__STATIC:
            if (RR && pSprite->picnum == FIRE2) break;
            t->cstat |= 128;
            fallthrough__;
        case BURNING__STATIC:
        case BURNING2__STATIC:
            if (RR && pSprite->picnum == BURNING2) break;
            if (sprite[pSprite->owner].picnum != TREE1 && sprite[pSprite->owner].picnum != TREE2)
                t->z = sector[t->sectnum].floorz;
            t->shade = -127;
            fallthrough__;
        case SMALLSMOKE__STATIC:
            if (RR) break;
            t->clipdist |= TSPR_FLAGS_DRAW_LAST | TSPR_FLAGS_NO_SHADOW;
            break;
        case COOLEXPLOSION1__STATIC:
            if (RR) goto rrcoolexplosion1;
            t->shade = -127;
            t->clipdist |= TSPR_FLAGS_DRAW_LAST | TSPR_FLAGS_NO_SHADOW;
            t->picnum += (pSprite->shade>>1);
            break;
        case WALLLIGHT3__STATIC:
        case WALLLIGHT1__STATIC:
            if (!RR) break;
            fallthrough__;
        case RRTILE3668__STATICRR:
        case RRTILE3795__STATICRR:
        case RRTILE5035__STATICRR:
        case RRTILE7505__STATICRR:
        case RRTILE7506__STATICRR:
        case RRTILE7533__STATICRR:
        case RRTILE8216__STATICRR:
        case RRTILE8218__STATICRR:
        case RRTILE8220__STATICRR:
            if (!RRRA) break;
            fallthrough__;
        case RRTILE1878__STATICRR:
        case RRTILE1952__STATICRR:
        case RRTILE1953__STATICRR:
        case RRTILE1990__STATICRR:
        case RRTILE2050__STATICRR:
        case RRTILE2056__STATICRR:
        case RRTILE2072__STATICRR:
        case RRTILE2075__STATICRR:
        case RRTILE2083__STATICRR:
        case RRTILE2097__STATICRR:
        case RRTILE2156__STATICRR:
        case RRTILE2157__STATICRR:
        case RRTILE2158__STATICRR:
        case RRTILE2159__STATICRR:
        case RRTILE2160__STATICRR:
        case RRTILE2161__STATICRR:
        case RRTILE2175__STATICRR:
        case RRTILE2176__STATICRR:
        case RRTILE2357__STATICRR:
        case RRTILE2564__STATICRR:
        case RRTILE2573__STATICRR:
        case RRTILE2574__STATICRR:
        case RRTILE2583__STATICRR:
        case RRTILE2604__STATICRR:
        case RRTILE2689__STATICRR:
        case RRTILE2893__STATICRR:
        case RRTILE2894__STATICRR:
        case RRTILE2915__STATICRR:
        case RRTILE2945__STATICRR:
        case RRTILE2946__STATICRR:
        case RRTILE2947__STATICRR:
        case RRTILE2948__STATICRR:
        case RRTILE2949__STATICRR:
        case RRTILE2977__STATICRR:
        case RRTILE2978__STATICRR:
        case RRTILE3116__STATICRR:
        case RRTILE3171__STATICRR:
        case RRTILE3216__STATICRR:
        case RRTILE3720__STATICRR:
            t->shade = -127;
            break;
        case CHEER__STATICRR:
            if (!RRRA) break;
            if (t->picnum >= CHEER + 102 && t->picnum <= CHEER + 151)
                t->shade = -127;
            break;
        case MINION__STATICRR:
            if (!RRRA) break;
            if (t->pal == 19)
                t->shade = -127;
            break;
        case BIKER__STATICRR:
            if (!RRRA) break;
            if (t->picnum >= BIKER + 54 && t->picnum <= BIKER + 58)
                t->shade = -127;
            else if (t->picnum >= BIKER + 84 && t->picnum <= BIKER + 88)
                t->shade = -127;
            break;
        case BILLYRAY__STATICRR:
        case BILLYRAYSTAYPUT__STATICRR:
            if (!RRRA) break;
            if (t->picnum >= BILLYRAY + 5 && t->picnum <= BILLYRAY + 9)
                t->shade = -127;
            break;
        case RRTILE2034__STATICRR:
            t->picnum = RRTILE2034 + ((int32_t) totalclock & 1);
            break;
        case RRTILE2944__STATICRR:
            t->shade = -127;
            t->picnum = RRTILE2944 + (((int32_t) totalclock >> 2) & 4);
            break;
        case PLAYERONWATER__STATIC:
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum,pSprite->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                frameOffset = 0;
                t->cstat &= ~4;
            }
            else
#endif
                frameOffset = getofs_viewtype_mirrored<5>(t->cstat, t->ang - oura);

            t->picnum = pSprite->picnum+frameOffset+((T1(i)<4)*5);
            t->shade = sprite[pSprite->owner].shade;

            break;

        case MUD__STATICRR:
            t->picnum = MUD+T2(i);
            break;
        case WATERSPLASH2__STATIC:
            // WATERSPLASH_T2
            t->picnum = WATERSPLASH2+T2(i);
            break;
        case SHELL__STATIC:
            t->picnum = pSprite->picnum+(T1(i)&1);
            fallthrough__;
        case SHOTGUNSHELL__STATIC:
            t->cstat |= 12;
            if (T1(i) > 2) t->cstat &= ~12;
            else if (T1(i) > 1) t->cstat &= ~4;
            break;
        case FRAMEEFFECT1__STATIC:
            if (pSprite->owner >= 0 && sprite[pSprite->owner].statnum < MAXSTATUS)
            {
                if (sprite[pSprite->owner].picnum == APLAYER)
                    if (ud.camerasprite == -1)
                        if (screenpeek == P_Get(pSprite->owner) && display_mirror == 0)
                        {
                            t->owner = -1;
                            break;
                        }
                if ((sprite[pSprite->owner].cstat&32768) == 0)
                {
                    if (!actor[pSprite->owner].dispicnum)
                        t->picnum = actor[i].t_data[1];
                    else t->picnum = actor[pSprite->owner].dispicnum;

                    if (RR && sprite[pSprite->owner].picnum == APLAYER)
                        t->picnum = SMALLSMOKE;

                    if (!G_MaybeTakeOnFloorPal(t, sect))
                        t->pal = sprite[pSprite->owner].pal;

                    t->shade = sprite[pSprite->owner].shade;
                    t->ang = sprite[pSprite->owner].ang;
                    t->cstat = 2|sprite[pSprite->owner].cstat;
                }
            }
            break;

        case CAMERA1__STATIC:
        case RAT__STATIC:
#ifdef USE_OPENGL
            if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(pSprite->picnum,pSprite->pal) >= 0 && !(spriteext[i].flags&SPREXT_NOTMD))
            {
                t->cstat &= ~4;
                break;
            }
#endif
            frameOffset = getofs_viewtype_mirrored<5>(t->cstat, t->ang - oura);
            t->picnum = pSprite->picnum+frameOffset;
            break;
        case DN64TILE3841__STATIC:
            t->shade = -127;
            t->clipdist |= TSPR_FLAGS_DRAW_LAST | TSPR_FLAGS_NO_SHADOW;
            break;
        }

        actor[i].dispicnum = t->picnum;
#if 0
        // why?
        if (sector[t->sectnum].floorpicnum == MIRROR)
            t->xrepeat = t->yrepeat = 0;
#endif
    }

#ifdef DEBUGGINGAIDS
    g_spriteStat.numonscreen = spritesortcnt;
#endif
}

void G_SetViewportShrink(int32_t dir)
{
    if (dir!=0)
    {
        if (dir > 0) // shrinking
        {
            if (ud.screen_size < 4 && (!(ud.statusbarflags & STATUSBAR_NOMINI) || !(ud.statusbarflags & STATUSBAR_NOMODERN)))
                ud.screen_size = 4;
            else if (ud.screen_size == 4 && ud.althud == 1 && !(ud.statusbarflags & STATUSBAR_NOMINI))
                ud.althud = 0;
            else if (ud.screen_size == 4 && ud.statusbarcustom < ud.statusbarrange && !(ud.statusbarflags & STATUSBAR_NOMINI))
                ud.statusbarcustom += 1;
            else if (ud.screen_size < 8 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY)))
                ud.screen_size = 8;
            else if (ud.screen_size == 8 && ud.statusbarmode == 1 && !(ud.statusbarflags & STATUSBAR_NOFULL))
                ud.statusbarmode = 0;
            else if (RR && ud.screen_size == 8)
                ud.screen_size = 12;
            else if (ud.screen_size < 64 && !(ud.statusbarflags & STATUSBAR_NOSHRINK))
                ud.screen_size += dir;
        }
        else // enlarging
        {
            if (ud.screen_size > (RR ? 16 : 12))
               ud.screen_size += dir;
            else if (RR && ud.screen_size > 12 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY)))
                ud.screen_size = 12;
            else if (ud.screen_size > 8 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY)))
                ud.screen_size = 8;
            else if (ud.screen_size == 8 && ud.statusbarmode == 0 && !(ud.statusbarflags & STATUSBAR_NOOVERLAY))
                ud.statusbarmode = 1;
            else if (ud.screen_size > 4 && (!(ud.statusbarflags & STATUSBAR_NOMINI) || !(ud.statusbarflags & STATUSBAR_NOMODERN)))
                ud.screen_size = 4;
            else if (ud.screen_size == 4 && ud.statusbarcustom > 0)
                ud.statusbarcustom -= 1;
            else if (ud.screen_size == 4 && ud.althud == 0 && !(ud.statusbarflags & STATUSBAR_NOMODERN))
                ud.althud = 1;
            else if (ud.screen_size > 0 && !(ud.statusbarflags & STATUSBAR_NONONE))
                ud.screen_size = 0;
        }
    }
    G_UpdateScreenArea();
}

void G_InitTimer(int32_t ticspersec)
{
    if (g_timerTicsPerSecond != ticspersec)
    {
        timerUninit();
        timerInit(ticspersec);
        g_timerTicsPerSecond = ticspersec;
    }
}


static int32_t g_RTSPlaying;

// Returns: started playing?
extern int G_StartRTS(int lumpNum, int localPlayer)
{
    if (!ud.lockout && ud.config.SoundToggle &&
        RTS_IsInitialized() && g_RTSPlaying == 0 && (ud.config.VoiceToggle & (localPlayer ? 1 : 4)))
    {
        char *const pData = (char *)RTS_GetSound(lumpNum - 1);

        if (pData != NULL)
        {
            FX_Play3D(pData, RTS_SoundLength(lumpNum - 1), FX_ONESHOT, 0, 0, 1, 255, 1.f, -lumpNum);
            g_RTSPlaying = 7;
            return 1;
        }
    }

    return 0;
}

void G_PrintCurrentMusic(void)
{
    Bsnprintf(apStrings[QUOTE_MUSIC], MAXQUOTELEN, "Playing %s", g_mapInfo[g_musicIndex].musicfn);
    P_DoQuote(QUOTE_MUSIC, g_player[myconnectindex].ps);
}

void G_HandleLocalKeys(void)
{
//    CONTROL_ProcessBinds();

    if (DEER)
    {
        sub_53304();
        return;
    }

    if (ud.recstat == 2)
    {
        ControlInfo noshareinfo;
        CONTROL_GetInput(&noshareinfo);
    }

    if (g_player[myconnectindex].gotvote == 0 && voting != -1 && voting != myconnectindex)
    {
        if (KB_UnBoundKeyPressed(sc_F1) || KB_UnBoundKeyPressed(sc_F2) || ud.autovote)
        {
            G_AddUserQuote("Vote Cast");
            Net_SendMapVote(KB_UnBoundKeyPressed(sc_F1) || ud.autovote ? ud.autovote-1 : 0);
            KB_ClearKeyDown(sc_F1);
            KB_ClearKeyDown(sc_F2);
        }
    }

    if (!ALT_IS_PRESSED && ud.overhead_on == 0 && (g_player[myconnectindex].ps->gm & MODE_TYPE) == 0)
    {
        if (BUTTON(gamefunc_Enlarge_Screen))
        {
            CONTROL_ClearButton(gamefunc_Enlarge_Screen);

            if (!SHIFTS_IS_PRESSED)
            {
                // conditions copied from G_SetViewportShrink
                if ((ud.screen_size > (RR ? 16 : 12)) ||
                    (RR && ud.screen_size > 12 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY))) ||
                    (ud.screen_size > 8 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY))) ||
                    (ud.screen_size == 8 && ud.statusbarmode == 0 && !(ud.statusbarflags & STATUSBAR_NOOVERLAY)) ||
                    (ud.screen_size > 4 && (!(ud.statusbarflags & STATUSBAR_NOMINI) || !(ud.statusbarflags & STATUSBAR_NOMODERN))) ||
                    (ud.screen_size == 4 && ud.statusbarcustom > 0) ||
                    (ud.screen_size == 4 && ud.althud == 0 && !(ud.statusbarflags & STATUSBAR_NOMODERN)) ||
                    (ud.screen_size > 0 && !(ud.statusbarflags & STATUSBAR_NONONE)))
                {
                    S_PlaySound(RR ? 341 : (REALITY ? 124 : THUD));
                    G_SetViewportShrink(-4);
                }
            }
            else
            {
                G_SetStatusBarScale(ud.statusbarscale+4);
            }

            G_UpdateScreenArea();
        }

        if (BUTTON(gamefunc_Shrink_Screen))
        {
            CONTROL_ClearButton(gamefunc_Shrink_Screen);

            if (!SHIFTS_IS_PRESSED)
            {
                // conditions copied from G_SetViewportShrink
                if ((ud.screen_size < 4 && (!(ud.statusbarflags & STATUSBAR_NOMINI) || !(ud.statusbarflags & STATUSBAR_NOMODERN))) ||
                    (ud.screen_size == 4 && ud.althud == 1 && !(ud.statusbarflags & STATUSBAR_NOMINI)) ||
                    (ud.screen_size == 4 && ud.statusbarcustom < ud.statusbarrange && !(ud.statusbarflags & STATUSBAR_NOMINI)) ||
                    (ud.screen_size < 8 && (!(ud.statusbarflags & STATUSBAR_NOFULL) || !(ud.statusbarflags & STATUSBAR_NOOVERLAY))) ||
                    (ud.screen_size == 8 && ud.statusbarmode == 1 && !(ud.statusbarflags & STATUSBAR_NOFULL)) ||
                    (RR && ud.screen_size == 8) ||
                    (ud.screen_size < 64 && !(ud.statusbarflags & STATUSBAR_NOSHRINK)))
                {
                    S_PlaySound(RR ? 341 : (REALITY ? 124 : THUD));
                    G_SetViewportShrink(+4);
                }
            }
            else
            {
                G_SetStatusBarScale(ud.statusbarscale-4);
            }

            G_UpdateScreenArea();
        }
    }

    if (g_player[myconnectindex].ps->cheat_phase == 1 || (g_player[myconnectindex].ps->gm&(MODE_MENU|MODE_TYPE)))
        return;

    if (BUTTON(gamefunc_See_Coop_View) && (GTFLAGS(GAMETYPE_COOPVIEW) || ud.recstat == 2))
    {
        CONTROL_ClearButton(gamefunc_See_Coop_View);
        screenpeek = connectpoint2[screenpeek];
        if (screenpeek == -1) screenpeek = 0;
        g_restorePalette = -1;
    }

    if ((g_netServer || ud.multimode > 1) && BUTTON(gamefunc_Show_Opponents_Weapon))
    {
        CONTROL_ClearButton(gamefunc_Show_Opponents_Weapon);
        ud.config.ShowOpponentWeapons = ud.showweapons = 1-ud.showweapons;
        P_DoQuote(QUOTE_WEAPON_MODE_OFF-ud.showweapons,g_player[screenpeek].ps);
    }

    if (BUTTON(gamefunc_Toggle_Crosshair))
    {
        CONTROL_ClearButton(gamefunc_Toggle_Crosshair);
        ud.crosshair = !ud.crosshair;
        P_DoQuote(QUOTE_CROSSHAIR_OFF-ud.crosshair,g_player[screenpeek].ps);
    }

    if (ud.overhead_on && BUTTON(gamefunc_Map_Follow_Mode))
    {
        CONTROL_ClearButton(gamefunc_Map_Follow_Mode);
        ud.scrollmode = 1-ud.scrollmode;
        if (ud.scrollmode)
        {
            ud.folx = g_player[screenpeek].ps->opos.x;
            ud.foly = g_player[screenpeek].ps->opos.y;
            ud.fola = fix16_to_int(g_player[screenpeek].ps->oq16ang);
        }
        P_DoQuote(QUOTE_MAP_FOLLOW_OFF+ud.scrollmode,g_player[myconnectindex].ps);
    }

    if (KB_UnBoundKeyPressed(sc_ScrollLock))
    {
        KB_ClearKeyDown(sc_ScrollLock);

        switch (ud.recstat)
        {
        case 0:
            if (SHIFTS_IS_PRESSED)
                G_OpenDemoWrite();
            break;
        case 1:
            G_CloseDemoWrite();
            break;
        }
    }

    if (ud.recstat == 2)
    {
        if (KB_KeyPressed(sc_Space))
        {
            KB_ClearKeyDown(sc_Space);

            g_demo_paused = !g_demo_paused;
            g_demo_rewind = 0;

            if (g_demo_paused)
                FX_StopAllSounds();
        }

        if (KB_KeyPressed(sc_Tab))
        {
            KB_ClearKeyDown(sc_Tab);
            g_demo_showStats = !g_demo_showStats;
        }

#if 0
        if (KB_KeyPressed(sc_kpad_Plus))
        {
            G_InitTimer(240);
        }
        else if (KB_KeyPressed(sc_kpad_Minus))
        {
            G_InitTimer(60);
        }
        else if (g_timerTicsPerSecond != 120)
        {
            G_InitTimer(120);
        }
#endif

        if (KB_KeyPressed(sc_kpad_6))
        {
            KB_ClearKeyDown(sc_kpad_6);

            int const fwdTics = (15 << (int)ALT_IS_PRESSED) << (2 * (int)SHIFTS_IS_PRESSED);
            g_demo_goalCnt    = g_demo_paused ? g_demo_cnt + 1 : g_demo_cnt + REALGAMETICSPERSEC * fwdTics;
            g_demo_rewind     = 0;

            if (g_demo_goalCnt > g_demo_totalCnt)
                g_demo_goalCnt = 0;
            else
                Demo_PrepareWarp();
        }
        else if (KB_KeyPressed(sc_kpad_4))
        {
            KB_ClearKeyDown(sc_kpad_4);

            int const rewindTics = (15 << (int)ALT_IS_PRESSED) << (2 * (int)SHIFTS_IS_PRESSED);
            g_demo_goalCnt       = g_demo_paused ? g_demo_cnt - 1 : g_demo_cnt - REALGAMETICSPERSEC * rewindTics;
            g_demo_rewind        = 1;

            if (g_demo_goalCnt <= 0)
                g_demo_goalCnt = 1;

            Demo_PrepareWarp();
        }

#if 0
        // Enter a game from within a demo.
        if (KB_KeyPressed(sc_Return) && ud.multimode==1)
        {
            KB_ClearKeyDown(sc_Return);
            g_demo_cnt = g_demo_goalCnt = ud.reccnt = ud.pause_on = ud.recstat = ud.m_recstat = 0;
            // XXX: probably redundant; this stuff needs an API anyway:
            kclose(g_demo_recFilePtr); g_demo_recFilePtr = -1;
            g_player[myconnectindex].ps->gm = MODE_GAME;
            ready2send=1;  // TODO: research this weird variable
            screenpeek=myconnectindex;
//            g_demo_paused=0;
        }
#endif
    }

    if (SHIFTS_IS_PRESSED || ALT_IS_PRESSED || WIN_IS_PRESSED)
    {
        int ridiculeNum = 0;

        // NOTE: sc_F1 .. sc_F10 are contiguous. sc_F11 is not sc_F10+1.
        for (bssize_t j=sc_F1; j<=sc_F10; j++)
            if (KB_UnBoundKeyPressed(j))
            {
                KB_ClearKeyDown(j);
                ridiculeNum = j - sc_F1 + 1;
                break;
            }

        if (ridiculeNum)
        {
            if (SHIFTS_IS_PRESSED)
            {
                if (ridiculeNum == 5 && g_player[myconnectindex].ps->fta > 0 && g_player[myconnectindex].ps->ftq == QUOTE_MUSIC)
                {
                    const unsigned int maxi = VOLUMEALL ? MUS_FIRST_SPECIAL : 6;

                    unsigned int MyMusicIndex = g_musicIndex;
                    do
                    {
                        ++MyMusicIndex;
                        if (MyMusicIndex >= maxi)
                            MyMusicIndex = 0;
                    }
                    while (S_TryPlayLevelMusic(MyMusicIndex));

                    G_PrintCurrentMusic();

                    return;
                }

                G_AddUserQuote(ud.ridecule[ridiculeNum-1]);

#ifndef NETCODE_DISABLE
                tempbuf[0] = PACKET_MESSAGE;
                tempbuf[1] = 255;
                tempbuf[2] = 0;
                Bstrcat(tempbuf+2,ud.ridecule[ridiculeNum-1]);

                ridiculeNum = 2+strlen(ud.ridecule[ridiculeNum-1]);

                tempbuf[ridiculeNum++] = myconnectindex;

                if (g_netClient)
                    enet_peer_send(g_netClientPeer, CHAN_CHAT, enet_packet_create(tempbuf, ridiculeNum, 0));
                else if (g_netServer)
                    enet_host_broadcast(g_netServer, CHAN_CHAT, enet_packet_create(tempbuf, ridiculeNum, 0));
#endif
                pus = NUMPAGES;
                pub = NUMPAGES;

                return;
            }

            // Not SHIFT -- that is, either some ALT or WIN.
            if (G_StartRTS(ridiculeNum, 1))
            {
#ifndef NETCODE_DISABLE
                if ((g_netServer || ud.multimode > 1))
                {
                    tempbuf[0] = PACKET_RTS;
                    tempbuf[1] = ridiculeNum;
                    tempbuf[2] = myconnectindex;

                    if (g_netClient)
                        enet_peer_send(g_netClientPeer, CHAN_CHAT, enet_packet_create(tempbuf, 3, 0));
                    else if (g_netServer)
                        enet_host_broadcast(g_netServer, CHAN_CHAT, enet_packet_create(tempbuf, 3, 0));
                }
#endif
                pus = NUMPAGES;
                pub = NUMPAGES;

                return;
            }
        }
    }

    if (!ALT_IS_PRESSED && !SHIFTS_IS_PRESSED && !WIN_IS_PRESSED)
    {
        if ((g_netServer || (ud.multimode > 1 && g_fakeMultiMode <= 1)) && BUTTON(gamefunc_SendMessage))
        {
            KB_FlushKeyboardQueue();
            CONTROL_ClearButton(gamefunc_SendMessage);
            g_player[myconnectindex].ps->gm |= MODE_TYPE;
            typebuf[0] = 0;
        }

        if (!REALITY && KB_UnBoundKeyPressed(sc_F1)/* || (ud.show_help && I_AdvanceTrigger())*/)
        {
            KB_ClearKeyDown(sc_F1);

            Menu_Change(MENU_STORY);
            S_PauseSounds(true);
            Menu_Open(myconnectindex);

            if ((!g_netServer && ud.multimode < 2))
            {
                ready2send = 0;
                totalclock = ototalclock;
                screenpeek = myconnectindex;
            }
        }

        //        if((!net_server && ud.multimode < 2))
        {
            if (ud.recstat != 2 && (!RRRA || ud.player_skill != 4) && (!RR || RRRA || ud.player_skill != 5) && KB_UnBoundKeyPressed(sc_F2))
            {
                KB_ClearKeyDown(sc_F2);

FAKE_F2:
                if (g_survivalMode || DukeMatch_SaveBlocked())
                {
                    Bstrcpy(apStrings[QUOTE_RESERVED4], g_survivalMode ? "Can't Save In Survival" : "Can't Save With Duke Bots");
                    P_DoQuote(QUOTE_RESERVED4, g_player[myconnectindex].ps);
                    return;
                }

                if (sprite[g_player[myconnectindex].ps->i].extra <= 0)
                {
                    P_DoQuote(QUOTE_SAVE_DEAD,g_player[myconnectindex].ps);
                    return;
                }

                Menu_Change(MENU_SAVE);

                S_PauseSounds(true);
                Menu_Open(myconnectindex);

                if ((!g_netServer && ud.multimode < 2))
                {
                    ready2send = 0;
                    totalclock = ototalclock;
                    screenpeek = myconnectindex;
                }
            }

            if ((!RRRA || ud.player_skill != 4) && (!RR || RRRA || ud.player_skill != 5) && KB_UnBoundKeyPressed(sc_F3))
            {
                KB_ClearKeyDown(sc_F3);

FAKE_F3:
                Menu_Change(MENU_LOAD);
                S_PauseSounds(true);
                Menu_Open(myconnectindex);

                if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
                {
                    ready2send = 0;
                    totalclock = ototalclock;
                }

                screenpeek = myconnectindex;
            }
        }

        if (KB_UnBoundKeyPressed(sc_F4))
        {
            KB_ClearKeyDown(sc_F4);

            S_PauseSounds(true);
            Menu_Open(myconnectindex);

            if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
            {
                ready2send = 0;
                totalclock = ototalclock;
            }

            Menu_Change(MENU_SOUND_INGAME);
        }

        if (KB_UnBoundKeyPressed(sc_F5) && ud.config.MusicToggle)
        {
            map_t *const pMapInfo    = &g_mapInfo[g_musicIndex];
            char *const  musicString = apStrings[QUOTE_MUSIC];

            KB_ClearKeyDown(sc_F5);

            if (pMapInfo->musicfn != NULL)
                Bsnprintf(musicString, MAXQUOTELEN, "%s.  Use SHIFT-F5 to change.", pMapInfo->musicfn);
            else
                musicString[0] = '\0';

            P_DoQuote(QUOTE_MUSIC, g_player[myconnectindex].ps);
        }

        if ((BUTTON(gamefunc_Quick_Save) || g_doQuickSave == 1) && (!RRRA || ud.player_skill != 4) && (!RR || RRRA || ud.player_skill != 5) && (g_player[myconnectindex].ps->gm&MODE_GAME))
        {
            CONTROL_ClearButton(gamefunc_Quick_Save);

            g_doQuickSave = 0;

            if (!g_lastusersave.isValid())
                goto FAKE_F2;

            KB_FlushKeyboardQueue();

            if (sprite[g_player[myconnectindex].ps->i].extra <= 0)
            {
                P_DoQuote(QUOTE_SAVE_DEAD,g_player[myconnectindex].ps);
                return;
            }

            G_CaptureSaveShot(65536);

            if (g_lastusersave.isValid())
            {
                savebrief_t & sv = g_lastusersave;

                // dirty hack... char 127 in last position indicates an auto-filled name
                if (sv.name[MAXSAVEGAMENAME] == 127)
                {
                    strncpy(sv.name, g_mapInfo[ud.volume_number * MAXLEVELS + ud.level_number].name, MAXSAVEGAMENAME);
                    sv.name[MAXSAVEGAMENAME] = 127;
                }

                g_quickload = &sv;
                G_SavePlayerMaybeMulti(sv);
            }
        }
        
        if (BUTTON(gamefunc_Third_Person_View))
        {
            CONTROL_ClearButton(gamefunc_Third_Person_View);

            if (!RRRA || (!g_player[myconnectindex].ps->on_motorcycle && !g_player[myconnectindex].ps->on_boat))
            {
                g_player[myconnectindex].ps->over_shoulder_on = !g_player[myconnectindex].ps->over_shoulder_on;

                CAMERADIST  = 0;
                CAMERACLOCK = (int32_t) totalclock;

                P_DoQuote(QUOTE_VIEW_MODE_OFF + g_player[myconnectindex].ps->over_shoulder_on, g_player[myconnectindex].ps);
            }
        }

        if (KB_UnBoundKeyPressed(sc_F8))
        {
            KB_ClearKeyDown(sc_F8);

            int const fta = !ud.fta_on;
            ud.fta_on     = 1;
            P_DoQuote(fta ? QUOTE_MESSAGES_ON : QUOTE_MESSAGES_OFF, g_player[myconnectindex].ps);
            ud.fta_on     = fta;
        }

        if ((BUTTON(gamefunc_Quick_Load) || g_doQuickSave == 2) && (!RRRA || ud.player_skill != 4) && (!RR || RRRA || ud.player_skill != 5) && (g_player[myconnectindex].ps->gm&MODE_GAME))
        {
            CONTROL_ClearButton(gamefunc_Quick_Load);

            g_doQuickSave = 0;

            if (g_quickload == nullptr || !g_quickload->isValid())
                goto FAKE_F3;
            else if (g_quickload->isValid())
            {
                KB_FlushKeyboardQueue();
                KB_ClearKeysDown();
                S_PauseSounds(true);
                if (G_LoadPlayerMaybeMulti(*g_quickload) != 0)
                    g_quickload->reset();
            }
        }

        if (KB_UnBoundKeyPressed(sc_F10))
        {
            KB_ClearKeyDown(sc_F10);

            Menu_Change(MENU_QUIT_INGAME);
            S_PauseSounds(true);
            Menu_Open(myconnectindex);

            if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
            {
                ready2send = 0;
                totalclock = ototalclock;
            }
        }

        if (KB_UnBoundKeyPressed(sc_F11))
        {
            KB_ClearKeyDown(sc_F11);

            Menu_Change(MENU_COLCORR_INGAME);
            S_PauseSounds(true);
            Menu_Open(myconnectindex);

            if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
            {
                ready2send = 0;
                totalclock = ototalclock;
            }
        }

        if (ud.overhead_on != 0)
        {
            int const timerOffset = ((int) totalclock - nonsharedtimer);
            nonsharedtimer += timerOffset;

            if (BUTTON(gamefunc_Enlarge_Screen))
                g_player[myconnectindex].ps->zoom += mulscale6(timerOffset, max<int>(g_player[myconnectindex].ps->zoom, 256));

            if (BUTTON(gamefunc_Shrink_Screen))
                g_player[myconnectindex].ps->zoom -= mulscale6(timerOffset, max<int>(g_player[myconnectindex].ps->zoom, 256));

            g_player[myconnectindex].ps->zoom = clamp(g_player[myconnectindex].ps->zoom, 48, 2048);
        }
    }

    if (I_EscapeTrigger() && ud.overhead_on && g_player[myconnectindex].ps->newowner == -1)
    {
        I_EscapeTriggerClear();
        ud.last_overhead = ud.overhead_on;
        ud.overhead_on   = 0;
        ud.scrollmode    = 0;
        G_UpdateScreenArea();
    }

    if (BUTTON(gamefunc_AutoRun) && (!RRRA || (!g_player[myconnectindex].ps->on_motorcycle && !g_player[myconnectindex].ps->on_boat)))
    {
        CONTROL_ClearButton(gamefunc_AutoRun);
        ud.auto_run = 1-ud.auto_run;
        CONFIG_WriteKeyboardAutoRun();

        // The key belongs to the keyboard/mouse player, who may not be player 1 in split-screen.
        int32_t quotePlayer = myconnectindex;
        if (g_fakeMultiMode >= 2)
            for (int32_t p = 0; p < ud.multimode && p < MAXPLAYERS; ++p)
                if (g_redSplitPlayerInput[p] == RN_SPLIT_INPUT_KBM && g_player[p].ps != nullptr)
                {
                    quotePlayer = p;
                    break;
                }
        P_DoQuote(QUOTE_RUN_MODE_OFF+ud.auto_run,g_player[quotePlayer].ps);
    }

    if (BUTTON(gamefunc_Map))
    {
        CONTROL_ClearButton(gamefunc_Map);
        if (ud.last_overhead != ud.overhead_on && ud.last_overhead)
        {
            ud.overhead_on = ud.last_overhead;
            ud.last_overhead = 0;
        }
        else
        {
            ud.overhead_on++;
            if (ud.overhead_on == 3) ud.overhead_on = 0;
            ud.last_overhead = ud.overhead_on;
        }

#ifdef __ANDROID__
        if (ud.overhead_on == 1)
            ud.scrollmode = 0;
        else if (ud.overhead_on == 2)
        {
            ud.scrollmode = 1;
            ud.folx = g_player[screenpeek].ps->opos.x;
            ud.foly = g_player[screenpeek].ps->opos.y;
            ud.fola = g_player[screenpeek].ps->oang;
        }
#endif
        g_restorePalette = 1;
        G_UpdateScreenArea();
    }
}

static int32_t S_DefineAudioIfSupported(char **fn, const char *name)
{
#if !defined HAVE_FLAC || !defined HAVE_VORBIS
    const char *extension = Bstrrchr(name, '.');
# if !defined HAVE_FLAC
    if (extension && !Bstrcasecmp(extension, ".flac"))
        return -2;
# endif
# if !defined HAVE_VORBIS
    if (extension && !Bstrcasecmp(extension, ".ogg"))
        return -2;
# endif
#endif
    realloc_copy(fn, name);
    return 0;
}

static int32_t S_DefineSound(int sndidx, const char *name, int minpitch, int maxpitch, int priority, int type, int distance, float volume)
{
    if ((unsigned)sndidx >= MAXSOUNDS || S_DefineAudioIfSupported(&g_sounds[sndidx].filename, name))
        return -1;

    auto &snd = g_sounds[sndidx];

    snd.ps     = clamp(minpitch, INT16_MIN, INT16_MAX);
    snd.pe     = clamp(maxpitch, INT16_MIN, INT16_MAX);
    snd.pr     = priority & 255;
    snd.m      = type & ~SF_ONEINST_INTERNAL;
    snd.vo     = clamp(distance, INT16_MIN, INT16_MAX);
    snd.volume = volume * fix16_one;

    if (snd.m & SF_LOOP)
        snd.m |= SF_ONEINST_INTERNAL;

    return 0;
}

// Returns:
//   0: all OK
//  -1: ID declaration was invalid:
static int32_t S_DefineMusic(const char *ID, const char *name)
{
    int32_t sel = MUS_FIRST_SPECIAL;

    Bassert(ID != NULL);

    if (!Bstrcmp(ID,"intro"))
    {
        // nothing
    }
    else if (!Bstrcmp(ID,"briefing"))
    {
        sel++;
    }
    else if (!Bstrcmp(ID,"loading"))
    {
        sel += 2;
    }
    else
    {
        sel = G_GetMusicIdx(ID);
        if (sel < 0)
            return -1;
    }

    return S_DefineAudioIfSupported(&g_mapInfo[sel].musicfn, name);
}

static int parsedefinitions_game(scriptfile *, int);

static void parsedefinitions_game_include(const char *fileName, scriptfile *pScript, const char *cmdtokptr, int const firstPass)
{
    scriptfile *included = scriptfile_fromfile(fileName);

    if (!included)
    {
        if (!Bstrcasecmp(cmdtokptr,"null") || pScript == NULL) // this is a bit overboard to prevent unused parameter warnings
            {
           // initprintf("Warning: Failed including %s as module\n", fn);
            }
/*
        else
            {
            initprintf("Warning: Failed including %s on line %s:%d\n",
                       fn, script->filename,scriptfile_getlinum(script,cmdtokptr));
            }
*/
    }
    else
    {
        parsedefinitions_game(included, firstPass);
        scriptfile_close(included);
    }
}

static void parsedefinitions_game_animsounds(scriptfile *pScript, const char * blockEnd, char const * fileName, dukeanim_t * animPtr)
{
    Xfree(animPtr->sounds);

    size_t numPairs = 0, allocSize = 4;

    animPtr->sounds = (animsound_t *)Xmalloc(allocSize * sizeof(animsound_t));
    animPtr->numsounds = 0;

    int defError = 1;
    uint16_t lastFrameNum = 1;

    while (pScript->textptr < blockEnd)
    {
        int32_t frameNum;
        int32_t soundNum;

        // HACK: we've reached the end of the list
        //  (hack because it relies on knowledge of
        //   how scriptfile_* preprocesses the text)
        if (blockEnd - pScript->textptr == 1)
            break;

        // would produce error when it encounters the closing '}'
        // without the above hack
        if (scriptfile_getnumber(pScript, &frameNum))
            break;

        defError = 1;

        if (scriptfile_getsymbol(pScript, &soundNum))
            break;

        // frame numbers start at 1 for us
        if (frameNum <= 0)
        {
            initprintf("Error: frame number must be greater zero on line %s:%d\n", pScript->filename,
                       scriptfile_getlinum(pScript, pScript->ltextptr));
            break;
        }

        if (frameNum < lastFrameNum)
        {
            initprintf("Error: frame numbers must be in (not necessarily strictly)"
                       " ascending order (line %s:%d)\n",
                       pScript->filename, scriptfile_getlinum(pScript, pScript->ltextptr));
            break;
        }

        lastFrameNum = frameNum;

        if ((unsigned)soundNum >= MAXSOUNDS && soundNum != -1)
        {
            initprintf("Error: sound number #%d invalid on line %s:%d\n", soundNum, pScript->filename,
                       scriptfile_getlinum(pScript, pScript->ltextptr));
            break;
        }

        if (numPairs >= allocSize)
        {
            allocSize *= 2;
            animPtr->sounds = (animsound_t *)Xrealloc(animPtr->sounds, allocSize * sizeof(animsound_t));
        }

        defError = 0;

        animsound_t & sound = animPtr->sounds[numPairs];
        sound.frame = frameNum;
        sound.sound = soundNum;

        ++numPairs;
    }

    if (!defError)
    {
        animPtr->numsounds = numPairs;
        // initprintf("Defined sound sequence for hi-anim \"%s\" with %d frame/sound pairs\n",
        //           hardcoded_anim_tokens[animnum].text, numpairs);
    }
    else
    {
        DO_FREE_AND_NULL(animPtr->sounds);
        initprintf("Failed defining sound sequence for anim \"%s\".\n", fileName);
    }
}

static int parsedefinitions_game(scriptfile *pScript, int firstPass)
{
    int   token;
    char *pToken;

    static const tokenlist tokens[] =
    {
        { "include",         T_INCLUDE          },
        { "#include",        T_INCLUDE          },
        { "includedefault",  T_INCLUDEDEFAULT   },
        { "#includedefault", T_INCLUDEDEFAULT   },
        { "loadgrp",         T_LOADGRP          },
        { "cachesize",       T_CACHESIZE        },
        { "noautoload",      T_NOAUTOLOAD       },
        { "music",           T_MUSIC            },
        { "sound",           T_SOUND            },
        { "cutscene",        T_CUTSCENE         },
        { "animsounds",      T_ANIMSOUNDS       },
        { "renamefile",      T_RENAMEFILE       },
        { "globalgameflags", T_GLOBALGAMEFLAGS  },
    };

    static const tokenlist soundTokens[] =
    {
        { "id",       T_ID },
        { "file",     T_FILE },
        { "minpitch", T_MINPITCH },
        { "maxpitch", T_MAXPITCH },
        { "priority", T_PRIORITY },
        { "type",     T_TYPE },
        { "distance", T_DISTANCE },
        { "volume",   T_VOLUME },
    };

    static const tokenlist animTokens [] =
    {
        { "delay",         T_DELAY },
        { "aspect",        T_ASPECT },
        { "sounds",        T_SOUND },
        { "forcefilter",   T_FORCEFILTER },
        { "forcenofilter", T_FORCENOFILTER },
        { "texturefilter", T_TEXTUREFILTER },
    };

    do
    {
        token  = getatoken(pScript, tokens, ARRAY_SIZE(tokens));
        pToken = pScript->ltextptr;

        switch (token)
        {
        case T_LOADGRP:
        {
            char *fileName;

            pathsearchmode = 1;
            if (!scriptfile_getstring(pScript,&fileName) && firstPass)
            {
                if (initgroupfile(fileName) == -1)
                    initprintf("Could not find file \"%s\".\n", fileName);
                else
                {
                    initprintf("Using file \"%s\" as game data.\n", fileName);
                    if (!g_noAutoLoad && !ud.setup.noautoload)
                        G_DoAutoload(fileName);
                }
            }

            pathsearchmode = 0;
        }
        break;
        case T_CACHESIZE:
        {
            int32_t cacheSize;

            if (scriptfile_getnumber(pScript, &cacheSize) || !firstPass)
                break;

            if (cacheSize > 0)
                MAXCACHE1DSIZE = cacheSize << 10;
        }
        break;
        case T_INCLUDE:
        {
            char *fileName;

            if (!scriptfile_getstring(pScript, &fileName))
                parsedefinitions_game_include(fileName, pScript, pToken, firstPass);

            break;
        }
        case T_INCLUDEDEFAULT:
        {
            parsedefinitions_game_include(G_DefaultDefFile(), pScript, pToken, firstPass);
            break;
        }
        case T_NOAUTOLOAD:
            if (firstPass)
                g_noAutoLoad = 1;
            break;
        case T_MUSIC:
        {
            char *tokenPtr = pScript->ltextptr;
            char *musicID  = NULL;
            char *fileName = NULL;
            char *musicEnd;

            if (scriptfile_getbraces(pScript, &musicEnd))
                break;

            while (pScript->textptr < musicEnd)
            {
                switch (getatoken(pScript, soundTokens, ARRAY_SIZE(soundTokens)))
                {
                    case T_ID: scriptfile_getstring(pScript, &musicID); break;
                    case T_FILE: scriptfile_getstring(pScript, &fileName); break;
                }
            }

            if (!firstPass)
            {
                if (musicID==NULL)
                {
                    initprintf("Error: missing ID for music definition near line %s:%d\n",
                               pScript->filename, scriptfile_getlinum(pScript,tokenPtr));
                    break;
                }

                if (fileName == NULL || check_file_exist(fileName))
                    break;

                if (S_DefineMusic(musicID, fileName) == -1)
                    initprintf("Error: invalid music ID on line %s:%d\n", pScript->filename, scriptfile_getlinum(pScript, tokenPtr));
            }
        }
        break;

        case T_CUTSCENE:
        {
            char *fileName = NULL;

            scriptfile_getstring(pScript, &fileName);

            char *animEnd;

            if (scriptfile_getbraces(pScript, &animEnd))
                break;

            if (!firstPass)
            {
                dukeanim_t *animPtr = Anim_Find(fileName);

                if (!animPtr)
                {
                    animPtr = Anim_Create(fileName);
                    animPtr->framedelay = 10;
                    animPtr->frameflags = 0;
                }

                int32_t temp;

                while (pScript->textptr < animEnd)
                {
                    switch (getatoken(pScript, animTokens, ARRAY_SIZE(animTokens)))
                    {
                        case T_DELAY:
                            scriptfile_getnumber(pScript, &temp);
                            animPtr->framedelay = temp;
                            break;
                        case T_ASPECT:
                        {
                            double dtemp, dtemp2;
                            scriptfile_getdouble(pScript, &dtemp);
                            scriptfile_getdouble(pScript, &dtemp2);
                            animPtr->frameaspect1 = dtemp;
                            animPtr->frameaspect2 = dtemp2;
                            break;
                        }
                        case T_SOUND:
                        {
                            char *animSoundsEnd = NULL;
                            if (scriptfile_getbraces(pScript, &animSoundsEnd))
                                break;
                            parsedefinitions_game_animsounds(pScript, animSoundsEnd, fileName, animPtr);
                            break;
                        }
                        case T_FORCEFILTER:
                            animPtr->frameflags |= CUTSCENE_FORCEFILTER;
                            break;
                        case T_FORCENOFILTER:
                            animPtr->frameflags |= CUTSCENE_FORCENOFILTER;
                            break;
                        case T_TEXTUREFILTER:
                            animPtr->frameflags |= CUTSCENE_TEXTUREFILTER;
                            break;
                    }
                }
            }
            else
                pScript->textptr = animEnd;
        }
        break;
        case T_ANIMSOUNDS:
        {
            char *tokenPtr     = pScript->ltextptr;
            char *fileName     = NULL;

            scriptfile_getstring(pScript, &fileName);
            if (!fileName)
                break;

            char *animSoundsEnd = NULL;

            if (scriptfile_getbraces(pScript, &animSoundsEnd))
                break;

            if (firstPass)
            {
                pScript->textptr = animSoundsEnd;
                break;
            }

            dukeanim_t *animPtr = Anim_Find(fileName);

            if (!animPtr)
            {
                initprintf("Error: expected animation filename on line %s:%d\n",
                    pScript->filename, scriptfile_getlinum(pScript, tokenPtr));
                break;
            }

            parsedefinitions_game_animsounds(pScript, animSoundsEnd, fileName, animPtr);
        }
        break;

        case T_SOUND:
        {
            char *tokenPtr = pScript->ltextptr;
            char *fileName = NULL;
            char *musicEnd;

            double volume = 1.0;

            int32_t soundNum = -1;
            int32_t maxpitch = 0;
            int32_t minpitch = 0;
            int32_t priority = 0;
            int32_t type     = 0;
            int32_t distance = 0;

            if (scriptfile_getbraces(pScript, &musicEnd))
                break;

            while (pScript->textptr < musicEnd)
            {
                switch (getatoken(pScript, soundTokens, ARRAY_SIZE(soundTokens)))
                {
                    case T_ID:       scriptfile_getsymbol(pScript, &soundNum); break;
                    case T_FILE:     scriptfile_getstring(pScript, &fileName); break;
                    case T_MINPITCH: scriptfile_getsymbol(pScript, &minpitch); break;
                    case T_MAXPITCH: scriptfile_getsymbol(pScript, &maxpitch); break;
                    case T_PRIORITY: scriptfile_getsymbol(pScript, &priority); break;
                    case T_TYPE:     scriptfile_getsymbol(pScript, &type);     break;
                    case T_DISTANCE: scriptfile_getsymbol(pScript, &distance); break;
                    case T_VOLUME:   scriptfile_getdouble(pScript, &volume);   break;
                }
            }

            if (!firstPass)
            {
                if (soundNum==-1)
                {
                    initprintf("Error: missing ID for sound definition near line %s:%d\n", pScript->filename, scriptfile_getlinum(pScript,tokenPtr));
                    break;
                }

                if (fileName == NULL || check_file_exist(fileName))
                    break;

                // maybe I should have just packed this into a sound_t and passed a reference...
                if (S_DefineSound(soundNum, fileName, minpitch, maxpitch, priority, type, distance, volume) == -1)
                    initprintf("Error: invalid sound ID on line %s:%d\n", pScript->filename, scriptfile_getlinum(pScript,tokenPtr));
            }
        }
        break;
        case T_GLOBALGAMEFLAGS: scriptfile_getnumber(pScript, &duke3d_globalflags); break;
        case T_EOF: return 0;
        default: break;
        }
    }
    while (1);

    return 0;
}

int loaddefinitions_game(const char *fileName, int32_t firstPass)
{
    scriptfile *pScript = scriptfile_fromfile(fileName);

    if (pScript)
        parsedefinitions_game(pScript, firstPass);

    for (char const * m : g_defModules)
        parsedefinitions_game_include(m, NULL, "null", firstPass);

    if (pScript)
        scriptfile_close(pScript);

    scriptfile_clearsymbols();

    return 0;
}



void G_UpdateAppTitle(void)
{
    if (g_gameNamePtr)
    {
        Bsprintf(tempbuf, "%s - " APPNAME, g_gameNamePtr);
        wm_setapptitle(tempbuf);
    }
    else
    {
        wm_setapptitle(APPNAME);
    }
}

static void G_FreeHashAnim(const char * /*string*/, intptr_t key)
{
    Xfree((void *)key);
}

static void G_Cleanup(void)
{
    ReadSaveGameHeaders(); // for culling

    int32_t i;

    for (i=(MAXLEVELS*(MAXVOLUMES+1))-1; i>=0; i--) // +1 volume for "intro", "briefing" music
    {
        Xfree(g_mapInfo[i].name);
        Xfree(g_mapInfo[i].filename);
        Xfree(g_mapInfo[i].musicfn);

        G_FreeMapState(i);
    }

    for (i=MAXQUOTES-1; i>=0; i--)
    {
        Xfree(apStrings[i]);
        Xfree(apXStrings[i]);
    }

    for (i=MAXPLAYERS-1; i>=0; i--)
    {
        Xfree(g_player[i].ps);
        Xfree(g_player[i].inputBits);
    }

    for (i=MAXSOUNDS-1; i>=0; i--)
    {
        Xfree(g_sounds[i].filename);
    }
    if (label != (char *)&sprite[0]) Xfree(label);
    if (labelcode != (int32_t *)&sector[0]) Xfree(labelcode);
    Xfree(apScript);
    Xfree(bitptr);

//    Xfree(MusicPtr);

    Gv_Clear();

    hash_free(&h_gamevars);
    hash_free(&h_labels);
    hash_free(&h_gamefuncs);

    hash_loop(&h_dukeanim, G_FreeHashAnim);
    hash_free(&h_dukeanim);

    Duke_CommonCleanup();
}

/*
===================
=
= ShutDown
=
===================
*/

void G_Shutdown(void)
{
    CONFIG_WriteSetup(0);
    S_SoundShutdown();
    S_MusicShutdown();
    CONTROL_Shutdown();
    KB_Shutdown();
    G_SetFog(0);
    engineUnInit();
    G_Cleanup();
    FreeGroups();
    OSD_Cleanup();
    uninitgroupfile();
    Bfflush(NULL);
}

/*
===================
=
= G_Startup
=
===================
*/

static void G_CompileScripts(void)
{
    int32_t psm = pathsearchmode;

    label     = (char *)&sprite[0];     // V8: 16384*44/64 = 11264  V7: 4096*44/64 = 2816
    labelcode = (int32_t *)&sector[0]; // V8: 4096*40/4 = 40960    V7: 1024*40/4 = 10240
    labeltype = (int32_t *)&wall[0];   // V8: 16384*32/4 = 131072  V7: 8192*32/4 = 65536

    if (g_scriptNamePtr != NULL)
        Bcorrectfilename(g_scriptNamePtr,0);

    // if we compile for a V7 engine wall[] should be used for label names since it's bigger
    pathsearchmode = 1;

    C_Compile(G_ConFile());

    if (g_loadFromGroupOnly) // g_loadFromGroupOnly is true only when compiling fails and internal defaults are utilized
        C_Compile(G_ConFile());

    if ((uint32_t)g_labelCnt > MAXSPRITES*sizeof(spritetype)/64)   // see the arithmetic above for why
        G_GameExit("Error: too many labels defined!");

    {
        char *newlabel;
        int32_t *newlabelcode;
        int32_t *newlabeltype;

        newlabel     = (char *)Xmalloc(g_labelCnt << 6);
        newlabelcode = (int32_t *)Xmalloc(g_labelCnt * sizeof(int32_t));
        newlabeltype = (int32_t *)Xmalloc(g_labelCnt * sizeof(int32_t));

        Bmemcpy(newlabel, label, g_labelCnt*64);
        Bmemcpy(newlabelcode, labelcode, g_labelCnt*sizeof(int32_t));
        Bmemcpy(newlabeltype, labeltype, g_labelCnt*sizeof(int32_t));

        label = newlabel;
        labelcode = newlabelcode;
        labeltype = newlabeltype;
    }

    Bmemset(sprite, 0, MAXSPRITES*sizeof(spritetype));
    Bmemset(sector, 0, MAXSECTORS*sizeof(sectortype));
    Bmemset(wall, 0, MAXWALLS*sizeof(walltype));

    VM_OnEvent(EVENT_INIT);
    pathsearchmode = psm;
}

static inline void G_CheckGametype(void)
{
    ud.m_coop = clamp(ud.m_coop, 0, g_gametypeCnt-1);
    initprintf("%s\n",g_gametypeNames[ud.m_coop]);
    if (g_gametypeFlags[ud.m_coop] & GAMETYPE_ITEMRESPAWN)
        ud.m_respawn_items = ud.m_respawn_inventory = 1;
}

static void G_PostLoadPalette(void)
{
    if (!(duke3d_globalflags & DUKE3D_NO_PALETTE_CHANGES))
    {
        // Make color index 255 of default/water/slime palette black.
        if (basepaltable[BASEPAL] != NULL)
            Bmemset(&basepaltable[BASEPAL][255*3], 0, 3);
        if (basepaltable[WATERPAL] != NULL)
            Bmemset(&basepaltable[WATERPAL][255*3], 0, 3);
        if (basepaltable[SLIMEPAL] != NULL)
            Bmemset(&basepaltable[SLIMEPAL][255*3], 0, 3);
    }

    //if (!(duke3d_globalflags & DUKE3D_NO_HARDCODED_FOGPALS))
    //    paletteSetupDefaultFog();

    if (!(duke3d_globalflags & DUKE3D_NO_PALETTE_CHANGES))
        paletteFixTranslucencyMask();

    palettePostLoadLookups();
}

#define SETFLAG(Tilenum, Flag) g_tile[Tilenum].flags |= Flag

// Has to be after setting the dynamic names (e.g. SHARK).
static void A_InitEnemyFlags(void)
{
    if (DEER)
    {
        int DukeEnemies[] = {
            DOGRUN, PIG, VIXEN, CHEER };

        for (bssize_t i = ARRAY_SIZE(DukeEnemies) - 1; i >= 0; i--)
            SETFLAG(DukeEnemies[i], SFLAG_HARDCODED_BADGUY|SFLAG_BADGUY_TILE|SFLAG_KILLCOUNT);
    }
    else if (RRRA)
    {
        int DukeEnemies[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT, HEN,
            DRONE, PIG, RECON, MINION, MINIONSTAYPUT, UFO1, COOT, COOTSTAYPUT, SHARK,
            VIXEN, SBSWIPE, BIKERB, BIKERBV2, BIKER, MAKEOUT, CHEERB, CHEER, CHEERSTAYPUT,
            COOTPLAY, BILLYPLAY, MINIONBOAT, HULKBOAT, CHEERBOAT, RABBIT, MAMA };

        int DukeEnemiesTile[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT,
            DRONE, PIG, RECON, MINION, MINIONSTAYPUT, UFO1, COOT, COOTSTAYPUT, SHARK,
            VIXEN, SBSWIPE, BIKERB, BIKERBV2, BIKER, MAKEOUT, CHEERB, CHEER, CHEERSTAYPUT,
            COOTPLAY, BILLYPLAY, MINIONBOAT, HULKBOAT, CHEERBOAT, RABBIT, MAMA };

        int KillCountEnemies[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT,
            DRONE, PIG, RECON, MINION, MINIONSTAYPUT, UFO1, COOT, COOTSTAYPUT, SHARK,
            VIXEN, SBSWIPE, BIKERB, BIKERBV2, BIKER, MAKEOUT, CHEERB, CHEER, CHEERSTAYPUT,
            COOTPLAY, BILLYPLAY, MINIONBOAT, HULKBOAT, CHEERBOAT, RABBIT, MAMA,
            ROCK, ROCK2 };

        int SolidEnemies[] = { HULK, MAMA, BILLYPLAY, COOTPLAY, MAMACLOUD };
        int NoWaterDipEnemies[] = { DRONE };
        int NoCanSeeCheck[] = {
            COOT, COOTSTAYPUT, VIXEN, BIKERB, BIKERBV2, CHEER, CHEERB,
            CHEERSTAYPUT, MINIONBOAT, HULKBOAT, CHEERBOAT, RABBIT, COOTPLAY,
            BILLYPLAY, MAKEOUT, MAMA };

        for (bssize_t i = ARRAY_SIZE(DukeEnemies) - 1; i >= 0; i--)
            SETFLAG(DukeEnemies[i], SFLAG_HARDCODED_BADGUY);

        for (bssize_t i = ARRAY_SIZE(DukeEnemiesTile) - 1; i >= 0; i--)
            SETFLAG(DukeEnemiesTile[i], SFLAG_BADGUY_TILE);

        for (bssize_t i = ARRAY_SIZE(KillCountEnemies) - 1; i >= 0; i--)
            SETFLAG(KillCountEnemies[i], SFLAG_KILLCOUNT);

        for (bssize_t i = ARRAY_SIZE(SolidEnemies) - 1; i >= 0; i--)
            SETFLAG(SolidEnemies[i], SFLAG_NODAMAGEPUSH);

        for (bssize_t i = ARRAY_SIZE(NoWaterDipEnemies) - 1; i >= 0; i--)
            SETFLAG(NoWaterDipEnemies[i], SFLAG_NOWATERDIP);

        for (bssize_t i = ARRAY_SIZE(NoCanSeeCheck) - 1; i >= 0; i--)
            SETFLAG(NoCanSeeCheck[i], SFLAG_NOCANSEECHECK);
    }
    else if (RR)
    {
        int DukeEnemies[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT, HEN,
            DRONE, PIG, RECON, SBMOVE, MINION, MINIONSTAYPUT, UFO1, UFO2, UFO3, UFO4, UFO5,
            COOT, COOTSTAYPUT, SHARK, VIXEN };

        int DukeEnemiesTile[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT,
            DRONE, PIG, RECON, SBMOVE, MINION, MINIONSTAYPUT, UFO1, UFO2, UFO3, UFO4, UFO5,
            COOT, COOTSTAYPUT, SHARK, VIXEN };

        int KillCountEnemies[] = {
            BOULDER, BOULDER1, EGG, RAT, TORNADO, BILLYCOCK, BILLYRAY, BILLYRAYSTAYPUT,
            BRAYSNIPER, DOGRUN, LTH, HULKJUMP, BUBBASTAND, HULK, HULKSTAYPUT,
            DRONE, PIG, RECON, SBMOVE, MINION, MINIONSTAYPUT, UFO1, UFO2, UFO3, UFO4, UFO5,
            COOT, COOTSTAYPUT, SHARK, VIXEN };

        int SolidEnemies[] = { HULK, SBMOVE };
        int NoWaterDipEnemies[] = { DRONE };
        int NoCanSeeCheck[] = { VIXEN };

        for (bssize_t i = ARRAY_SIZE(DukeEnemies) - 1; i >= 0; i--)
            SETFLAG(DukeEnemies[i], SFLAG_HARDCODED_BADGUY);

        for (bssize_t i = ARRAY_SIZE(DukeEnemiesTile) - 1; i >= 0; i--)
            SETFLAG(DukeEnemiesTile[i], SFLAG_BADGUY_TILE);

        for (bssize_t i = ARRAY_SIZE(KillCountEnemies) - 1; i >= 0; i--)
            SETFLAG(KillCountEnemies[i], SFLAG_KILLCOUNT);

        for (bssize_t i = ARRAY_SIZE(SolidEnemies) - 1; i >= 0; i--)
            SETFLAG(SolidEnemies[i], SFLAG_NODAMAGEPUSH);

        for (bssize_t i = ARRAY_SIZE(NoWaterDipEnemies) - 1; i >= 0; i--)
            SETFLAG(NoWaterDipEnemies[i], SFLAG_NOWATERDIP);

        for (bssize_t i = ARRAY_SIZE(NoCanSeeCheck) - 1; i >= 0; i--)
            SETFLAG(NoCanSeeCheck[i], SFLAG_NOCANSEECHECK);
    }
    else if (REALITY)
    {
        int DukeEnemies[] = {
            SHARK, RECON, DRONE,
            LIZTROOPONTOILET, LIZTROOPJUSTSIT, LIZTROOPSTAYPUT, LIZTROOPSHOOT,
            LIZTROOPJETPACK, LIZTROOPDUCKING, LIZTROOPRUNNING, LIZTROOP,
            OCTABRAIN, COMMANDER, COMMANDERSTAYPUT, PIGCOP, EGG, PIGCOPSTAYPUT, PIGCOPDIVE,
            LIZMAN, LIZMANSPITTING, LIZMANFEEDING, LIZMANJUMP,
            BOSS1, BOSS2, BOSS3, RAT, ROTATEGUN,
            NEWBEAST, NEWBEASTSTAYPUT, NEWBEASTHANG, NEWBEASTHANGDEAD, DN64TILE4690 };

        int SolidEnemies[] = { BOSS1, BOSS2, BOSS3, RECON, ROTATEGUN };
        int NoWaterDipEnemies[] = { OCTABRAIN, COMMANDER, DRONE };
        int GreenSlimeFoodEnemies[] = { LIZTROOP, LIZMAN, PIGCOP, NEWBEAST };
        int CorpseSprites[] = { LIZTROOPDSPRITE, 1957, PIGCOPDEADSPRITE, LIZMANDEADSPRITE, 2685, 2809, 4689 };

        for (bssize_t i=GREENSLIME; i<=GREENSLIME+7; i++)
            SETFLAG(i, SFLAG_HARDCODED_BADGUY|SFLAG_BADGUY_TILE);

        for (bssize_t i=ARRAY_SIZE(DukeEnemies)-1; i>=0; i--)
            SETFLAG(DukeEnemies[i], SFLAG_HARDCODED_BADGUY|SFLAG_BADGUY_TILE);

        for (bssize_t i=ARRAY_SIZE(SolidEnemies)-1; i>=0; i--)
            SETFLAG(SolidEnemies[i], SFLAG_NODAMAGEPUSH);

        for (bssize_t i=ARRAY_SIZE(NoWaterDipEnemies)-1; i>=0; i--)
            SETFLAG(NoWaterDipEnemies[i], SFLAG_NOWATERDIP);

        for (bssize_t i=ARRAY_SIZE(GreenSlimeFoodEnemies)-1; i>=0; i--)
            SETFLAG(GreenSlimeFoodEnemies[i], SFLAG_GREENSLIMEFOOD);

        for (bssize_t i=ARRAY_SIZE(CorpseSprites)-1; i>=0; i--)
            SETFLAG(CorpseSprites[i], SFLAG_CORPSE);
    }
    else
    {
        int DukeEnemies[] = {
            SHARK, RECON, DRONE,
            LIZTROOPONTOILET, LIZTROOPJUSTSIT, LIZTROOPSTAYPUT, LIZTROOPSHOOT,
            LIZTROOPJETPACK, LIZTROOPDUCKING, LIZTROOPRUNNING, LIZTROOP,
            OCTABRAIN, COMMANDER, COMMANDERSTAYPUT, PIGCOP, EGG, PIGCOPSTAYPUT, PIGCOPDIVE,
            LIZMAN, LIZMANSPITTING, LIZMANFEEDING, LIZMANJUMP, ORGANTIC,
            BOSS1, BOSS2, BOSS3, BOSS4, RAT, ROTATEGUN };

        int SolidEnemies[] = { TANK, BOSS1, BOSS2, BOSS3, BOSS4, RECON, ROTATEGUN };
        int NoWaterDipEnemies[] = { OCTABRAIN, COMMANDER, DRONE };
        int GreenSlimeFoodEnemies[] = { LIZTROOP, LIZMAN, PIGCOP, NEWBEAST };

        for (bssize_t i=GREENSLIME; i<=GREENSLIME+7; i++)
            SETFLAG(i, SFLAG_HARDCODED_BADGUY|SFLAG_BADGUY_TILE);

        for (bssize_t i=ARRAY_SIZE(DukeEnemies)-1; i>=0; i--)
            SETFLAG(DukeEnemies[i], SFLAG_HARDCODED_BADGUY|SFLAG_BADGUY_TILE);

        for (bssize_t i=ARRAY_SIZE(SolidEnemies)-1; i>=0; i--)
            SETFLAG(SolidEnemies[i], SFLAG_NODAMAGEPUSH);

        for (bssize_t i=ARRAY_SIZE(NoWaterDipEnemies)-1; i>=0; i--)
            SETFLAG(NoWaterDipEnemies[i], SFLAG_NOWATERDIP);

        for (bssize_t i=ARRAY_SIZE(GreenSlimeFoodEnemies)-1; i>=0; i--)
            SETFLAG(GreenSlimeFoodEnemies[i], SFLAG_GREENSLIMEFOOD);
    }
}
#undef SETFLAG

static void G_SetupGameButtons(void);

// Throw in everything here that needs to be called after a Lua game state
// recreation (or on initial startup in a non-Lunatic build.)
void G_PostCreateGameState(void)
{
    Net_SendClientInfo();
    A_InitEnemyFlags();
}

static void G_HandleMemErr(int32_t bytes, int32_t lineNum, const char *fileName, const char *funcName)
{
#ifdef DEBUGGINGAIDS
    debug_break();
    Bsprintf(tempbuf, "Out of memory: failed allocating %d bytes at %s:%d (%s)!", bytes, fileName, lineNum, funcName);
#else
    UNREFERENCED_PARAMETER(lineNum);
    UNREFERENCED_PARAMETER(fileName);
    UNREFERENCED_PARAMETER(funcName);
    Bsprintf(tempbuf, "Out of memory: failed allocating %d bytes!", bytes);
#endif
    fatal_exit(tempbuf);
}

static void G_FatalEngineError(void)
{
    wm_msgbox("Build Engine Initialization Error",
              "There was a problem initializing the Build engine: %s", engineerrstr);
    G_Cleanup();
    LOG_F(ERROR, "G_Startup: There was a problem initializing the Build engine: %s", engineerrstr);
    app_exit(6);
}

static void G_Startup(void)
{
    int32_t i;

    set_memerr_handler(&G_HandleMemErr);

    timerInit(TICRATE);
    timerSetCallback(gameTimerHandler);

    initcrc32table();

#ifdef USE_OPENGL
    if (REALITY)
        RT_Init();
#endif

    G_CompileScripts();

    enginecompatibilitymode = ENGINE_19961112;

    if (engineInit())
        G_FatalEngineError();

    G_InitDynamicTiles();
    G_InitDynamicSounds();

    // These depend on having the dynamic tile and/or sound mappings set up:
    G_InitMultiPsky(CLOUDYOCEAN, MOONSKY1, BIGORBIT1, LA);
    G_PostCreateGameState();
    if (g_netServer || ud.multimode > 1) G_CheckGametype();

    if (g_noSound) ud.config.SoundToggle = 0;
    if (g_noMusic) ud.config.MusicToggle = 0;

    if (CommandName)
    {
        //        Bstrncpy(szPlayerName, CommandName, 9);
        //        szPlayerName[10] = '\0';
        Bstrcpy(tempbuf,CommandName);

        while (Bstrlen(OSD_StripColors(tempbuf,tempbuf)) > 10)
            tempbuf[Bstrlen(tempbuf)-1] = '\0';

        Bstrncpyz(szPlayerName, tempbuf, sizeof(szPlayerName));
    }

    if (CommandMap)
    {
        if (VOLUMEONE)
        {
            initprintf("The -map option is available in the registered version only!\n");
            boardfilename[0] = 0;
        }
        else
        {
            char *dot, *slash;

            boardfilename[0] = '/';
            boardfilename[1] = 0;
            Bstrcat(boardfilename, CommandMap);

            dot = Bstrrchr(boardfilename,'.');
            slash = Bstrrchr(boardfilename,'/');
            if (!slash) slash = Bstrrchr(boardfilename,'\\');

            if ((!slash && !dot) || (slash && dot < slash))
                Bstrcat(boardfilename,".map");

            Bcorrectfilename(boardfilename,0);

            i = kopen4loadfrommod(boardfilename,0);
            if (i!=-1)
            {
                initprintf("Using level: \"%s\".\n",boardfilename);
                kclose(i);
            }
            else
            {
                initprintf("Level \"%s\" not found.\n",boardfilename);
                boardfilename[0] = 0;
            }
        }
    }

    if (VOLUMEONE)
    {
        initprintf("*** You have run Duke Nukem 3D %d times. ***\n\n",ud.executions);

#if 0//def _WIN32
        if (ud.executions >= 50 && !DUKEBETA)
        {
            initprintf("IT IS NOW TIME TO UPGRADE TO THE COMPLETE VERSION!\n");

            Bsprintf(tempbuf, "You have run Duke Nukem 3D shareware %d times.  It is now time to upgrade to the complete version!\n\n"
                     "Upgrade Duke Nukem 3D now?\n", ud.executions);

            if (wm_ynbox("Upgrade to the full version of Duke Nukem 3D","%s",tempbuf))
            {
                SHELLEXECUTEINFOA sinfo;
                char const *p = "http://store.steampowered.com/app/225140";

                Bmemset(&sinfo, 0, sizeof(sinfo));
                sinfo.cbSize = sizeof(sinfo);
                sinfo.fMask = SEE_MASK_CLASSNAME;
                sinfo.lpVerb = "open";
                sinfo.lpFile = p;
                sinfo.nShow = SW_SHOWNORMAL;
                sinfo.lpClass = "http";

                if (!ShellExecuteExA(&sinfo))
                    G_GameExit("Error launching default system browser!");

                quitevent = 1;
            }
        }
#endif
    }

    for (i=0; i<MAXPLAYERS; i++)
        g_player[i].playerreadyflag = 0;

    if (quitevent)
    {
        G_Shutdown();
        return;
    }

    Net_GetPackets();

    if (numplayers > 1)
        initprintf("Multiplayer initialized.\n");

    {
        char *cwd;

        if (g_modDir[0] != '/' && (cwd = getcwd(NULL, 0)))
        {
            Bchdir(g_modDir);
            if (artLoadFiles("tiles%03i.art",MAXCACHE1DSIZE) < 0)
            {
                Bchdir(cwd);
                if (artLoadFiles("tiles%03i.art",MAXCACHE1DSIZE) < 0)
                    G_GameExit("Failed loading art.");
            }
            Bchdir(cwd);
#ifndef __ANDROID__ //This crashes on *some* Android devices. Small onetime memory leak. TODO fix above function
            Xfree(cwd);
#endif

        }
        else if (artLoadFiles("tiles%03i.art",MAXCACHE1DSIZE) < 0)
            G_GameExit("Failed loading art.");
    }

    if (REALITY)
        RT_LoadTiles();

    // Make the fullscreen nuke logo background non-fullbright.  Has to be
    // after dynamic tile remapping (from C_Compile) and loading tiles.
    picanm[LOADSCREEN].sf |= PICANM_NOFULLBRIGHT_BIT;

//    initprintf("Loading palette/lookups...\n");
    G_LoadLookups();

    if (DEER)
        sub_54DE0();

    screenpeek = myconnectindex;

    Bfflush(NULL);
}

static void P_SetupMiscInputSettings(void)
{
    int32_t const playerCount = g_fakeMultiMode > 1 ? clamp<int32_t>(g_fakeMultiMode, 2, MAXPLAYERS) : 1;

    for (int32_t i = 0; i < playerCount; ++i)
    {
        int32_t const playerNum = g_fakeMultiMode > 1 ? i : myconnectindex;
        DukePlayer_t *ps = g_player[playerNum].ps;

        if (ps == nullptr)
            continue;

        ps->aim_mode = ud.mouseaiming;
        ps->auto_aim = ud.config.AutoAim;

        // Players 2-4 keep the Equip pickups value they chose in their own menus.
        if (playerNum == 0 || !g_redSplitWeaponSwitchSet[playerNum])
            ps->weaponswitch = ud.weaponswitch;
    }
}

void G_UpdatePlayerFromMenu(void)
{
    if (ud.recstat != 0)
        return;

    if (numplayers > 1)
    {
        Net_SendClientInfo();
        if (sprite[g_player[myconnectindex].ps->i].picnum == APLAYER && sprite[g_player[myconnectindex].ps->i].pal != 1)
            sprite[g_player[myconnectindex].ps->i].pal = g_player[myconnectindex].pcolor;
    }
    else
    {
        /*int32_t j = g_player[myconnectindex].ps->team;*/

        P_SetupMiscInputSettings();
        g_player[myconnectindex].ps->palookup = g_player[myconnectindex].pcolor = ud.color;

        g_player[myconnectindex].pteam = ud.team;

        if (sprite[g_player[myconnectindex].ps->i].picnum == APLAYER && sprite[g_player[myconnectindex].ps->i].pal != 1)
            sprite[g_player[myconnectindex].ps->i].pal = g_player[myconnectindex].pcolor;
    }
}

void G_BackToMenu(void)
{
    boardfilename[0] = 0;
    Arena_Reset();
    if (ud.recstat == 1) G_CloseDemoWrite();
    ud.warp_on = 0;
    g_player[myconnectindex].ps->gm = 0;
    Menu_Open(myconnectindex);
    Menu_Change(MENU_MAIN);
    KB_FlushKeyboardQueue();
    G_UpdateAppTitle();
}

static int G_EndOfLevel(void)
{
    P_SetGamePalette(g_player[myconnectindex].ps, BASEPAL, 0);
    P_UpdateScreenPal(g_player[myconnectindex].ps);

    if (g_player[myconnectindex].ps->gm&MODE_EOL)
    {
        G_CloseDemoWrite();

        ready2send = 0;

        if (g_player[myconnectindex].ps->player_par > 0 && (g_player[myconnectindex].ps->player_par < ud.playerbest || ud.playerbest < 0) &&
            ud.display_bonus_screen == 1)
            CONFIG_SetMapBestTime(g_loadedMapHack.md4, g_player[myconnectindex].ps->player_par);

        if (ud.display_bonus_screen == 1)
        {
            int32_t i = ud.screen_size;
            ud.screen_size = 0;
            G_UpdateScreenArea();
            ud.screen_size = i;

            if (!RRRA || (g_mostConcurrentPlayers > 1 && numplayers > 1))
                G_BonusScreen(0);
            else
                G_BonusScreenRRRA(0);
        }

        // Survival: after its results screen, back to the main menu (and from there to Survival
        // Options, or after PLAY AGAIN to the same game: MAIN_LOOP_RESTART).
        if (Survival_LevelEnded())
        {
            RedSplit_ResetCampaignOptions();
            artClearMapArt();
            ud.display_bonus_screen = 1;
            G_BackToMenu();
            return 2;
        }

        M_RecordReplayCurrentLevelCompleted();

        // The end of DN64's new episode or of a user map: back to the menu, also in split-screen.
        int32_t endToMenu = 0;
        if (REALITY)
        {
            ud.eog = RT_IsLastLevel();
            endToMenu = ud.eog && RT_IsCustomLevel(rt_levelnum) && !g_redSplitDukeMatchMode;
            rt_levelnum = RT_NextLevel();
            ud.secretlevel = 0;
        }

        // Clear potentially loaded per-map ART only after the bonus screens.
        artClearMapArt();

        if (ud.eog)
        {
            ud.eog = 0;
            if ((!g_netServer && ud.multimode < 2) || endToMenu)
            {
                if (!VOLUMEALL)
                    G_DoOrderScreen();
                g_player[myconnectindex].ps->gm = 0;
                Menu_Open(myconnectindex);
                Menu_Change(MENU_MAIN);
                return 2;
            }
            else
            {
                ud.m_level_number = 0;
                ud.level_number = 0;
            }
        }
    }

    ud.display_bonus_screen = 1;
    ready2send = 0;

    if (numplayers > 1)
        g_player[myconnectindex].ps->gm = MODE_GAME;

    if (G_EnterLevel(g_player[myconnectindex].ps->gm))
    {
        G_BackToMenu();
        return 2;
    }

    Net_WaitForEverybody();
    return 1;
}

void app_crashhandler(void)
{
    G_CloseDemoWrite();
    G_GameQuit();
}

#if defined(_WIN32) && defined(DEBUGGINGAIDS)
// See FILENAME_CASE_CHECK in cache1d.c
static int32_t check_filename_casing(void)
{
    return !(g_player[myconnectindex].ps->gm&MODE_GAME);
}
#endif

void G_MaybeAllocPlayer(int32_t pnum)
{
    if (g_player[pnum].ps == NULL)
        g_player[pnum].ps = (DukePlayer_t *)Xcalloc(1, sizeof(DukePlayer_t));
    if (g_player[pnum].inputBits == NULL)
        g_player[pnum].inputBits = (input_t *)Xcalloc(1, sizeof(input_t));
}


// TODO: reorder (net)actor_t to eliminate slop and update assertion
EDUKE32_STATIC_ASSERT(sizeof(actor_t)%4 == 0);
EDUKE32_STATIC_ASSERT(sizeof(DukePlayer_t)%4 == 0);

int app_main(int argc, char const * const * argv)
{
#if defined _WIN32 && !defined EDUKE32_UWP
    if (Menu_RunRednukemUpdaterMode(argc, argv))
        return 0;
#endif

#ifndef NETCODE_DISABLE
    if (enet_initialize() != 0)
        initprintf("An error occurred while initializing ENet.\n");
#endif

#ifdef _WIN32
#ifndef DEBUGGINGAIDS
    if (!G_CheckCmdSwitch(argc, argv, "-noinstancechecking") && !windowsCheckAlreadyRunning())
    {
#ifdef EDUKE32_STANDALONE
        if (!wm_ynbox(APPNAME, "It looks like " APPNAME " is already running.\n\n"
#else
        if (!wm_ynbox(APPNAME, "It looks like the game is already running.\n\n"
#endif
                      "Are you sure you want to start another copy?"))
            app_exit(3);
    }
#endif

#ifndef USE_PHYSFS
#ifdef DEBUGGINGAIDS
    extern int32_t (*check_filename_casing_fn)(void);
    check_filename_casing_fn = check_filename_casing;
#endif
#endif
#endif

    G_ExtPreInit(argc, argv);

#if defined EDUKE32_UWP
    {
        // The current directory is still the read-only install folder at this point
        // (G_ExtInit() moves to LocalState later): log straight into LocalState.
        static char uwpLogPath[BMAX_PATH];
        char const *const localFolder = uwp_get_local_folder();
        if (localFolder)
            Bsnprintf(uwpLogPath, sizeof(uwpLogPath), "%s/" APPBASENAME ".log", localFolder);
        else
            Bstrcpy(uwpLogPath, APPBASENAME ".log");
        OSD_SetLogFile(uwpLogPath);
        uwp_install_crash_logging();
    }
#else
#ifdef __APPLE__
    if (!g_useCwd)
    {
        char cwd[BMAX_PATH];
        char *homedir = Bgethomedir();
        if (homedir)
            Bsnprintf(cwd, sizeof(cwd), "%s/Library/Logs/" APPBASENAME ".log", homedir);
        else
            Bstrcpy(cwd, APPBASENAME ".log");
        OSD_SetLogFile(cwd);
        Xfree(homedir);
    }
    else
#endif
    OSD_SetLogFile(APPBASENAME ".log");
#endif // EDUKE32_UWP

    OSD_SetFunctions(GAME_drawosdchar,
                     GAME_drawosdstr,
                     GAME_drawosdcursor,
                     GAME_getcolumnwidth,
                     GAME_getrowheight,
                     GAME_clearbackground,
                     BGetTime,
                     GAME_onshowosd);

    wm_setapptitle(APPNAME);

    initprintf(HEAD2 " %s\n", s_buildRev);
    PrintBuildInfo();

    if (!g_useCwd)
        G_AddSearchPaths();

    g_skillCnt = 4;
    ud.multimode = 1;

    g_movesPerPacket = 1;
    bufferjitter = 1;
    initsynccrc();

    // This needs to happen before G_CheckCommandLine() because G_GameExit()
    // accesses g_player[0].
    G_MaybeAllocPlayer(0);

    G_CheckCommandLine(argc,argv);

    // This needs to happen afterwards, as G_CheckCommandLine() is where we set
    // up the command-line-provided search paths (duh).
    G_ExtInit();

#if defined(RENDERTYPEWIN) && defined(USE_OPENGL)
    if (forcegl) initprintf("GL driver blacklist disabled.\n");
#endif

    // used with binds for fast function lookup
    hash_init(&h_gamefuncs);
    for (bssize_t i=NUMGAMEFUNCTIONS-1; i>=0; i--)
    {
        if (gamefunctions[i][0] == '\0')
            continue;

        char *str = Bstrtolower(Xstrdup(gamefunctions[i]));
        hash_add(&h_gamefuncs,gamefunctions[i],i,0);
        hash_add(&h_gamefuncs,str,i,0);
        Xfree(str);
    }

#ifdef STARTUP_SETUP_WINDOW
    int const readSetup =
#endif
    CONFIG_ReadSetup();
    RedSplit_ApplyDirectStartupDefaults();

//#if defined(_WIN32)
#if 0

//    initprintf("build %d\n",(uint8_t)Batoi(BUILDDATE));

    if (ud.config.CheckForUpdates == 1)
    {
        if (time(NULL) - ud.config.LastUpdateCheck > UPDATEINTERVAL)
        {
            initprintf("Checking for updates...\n");

            ud.config.LastUpdateCheck = time(NULL);

            if (G_GetVersionFromWebsite(tempbuf))
            {
                initprintf("Current version is %d",Batoi(tempbuf));

                if (Batoi(tempbuf) > atoi(s_buildDate))
                {
                    if (wm_ynbox("EDuke32","A new version of EDuke32 is available. "
                                 "Browse to http://www.eduke32.com now?"))
                    {
                        SHELLEXECUTEINFOA sinfo;
                        char const *      p = "http://www.eduke32.com";

                        Bmemset(&sinfo, 0, sizeof(sinfo));
                        sinfo.cbSize  = sizeof(sinfo);
                        sinfo.fMask   = SEE_MASK_CLASSNAME;
                        sinfo.lpVerb  = "open";
                        sinfo.lpFile  = p;
                        sinfo.nShow   = SW_SHOWNORMAL;
                        sinfo.lpClass = "http";

                        if (!ShellExecuteExA(&sinfo))
                            initprintf("update: error launching browser!\n");
                    }
                }
                else initprintf("... no updates available\n");
            }
            else initprintf("update: failed to check for updates\n");
        }
    }
#endif

    if (enginePreInit())
    {
        wm_msgbox("Build Engine Initialization Error",
                  "There was a problem initializing the Build engine: %s", engineerrstr);
        LOG_F(ERROR, "app_main: There was a problem initializing the Build engine: %s", engineerrstr);
        app_exit(2);
    }

    if (Bstrcmp(g_setupFileName, SETUPFILENAME))
        initprintf("Using config file \"%s\".\n",g_setupFileName);

    G_ScanGroups();
    RedSplit_SelectDuke64RomOrExit();

#ifdef STARTUP_SETUP_WINDOW
    if (!g_noSetup && (readSetup < 0 || ud.configversion != BYTEVERSION_EDUKE32 || ud.setup.forcesetup || g_commandSetup))
    {
        if (quitevent || !startwin_run())
        {
            engineUnInit();
            app_exit(EXIT_SUCCESS);
        }
    }
#endif

    G_LoadGroups(!g_noAutoLoad && !ud.setup.noautoload);
//    flushlogwindow = 1;

    if (!g_useCwd)
        G_CleanupSearchPaths();

    if (RR)
    {
        osdscale2 *= 0.5f;
        osdrscale2 = 1.f / osdscale2;
        g_cdTrack = -1;
    }

    G_SetupCheats();

    if (SHAREWARE)
        g_Shareware = 1;
    else
    {
        int const kFile = kopen4load("DUKESW.BIN",1); // JBF 20030810

        if (kFile != -1)
        {
            g_Shareware = 1;
            kclose(kFile);
        }
    }

    // gotta set the proper title after we compile the CONs if this is the full version

    G_UpdateAppTitle();

    if (g_scriptDebug)
        initprintf("CON debugging activated (level %d).\n",g_scriptDebug);

#ifndef NETCODE_DISABLE
    if (g_networkMode == NET_SERVER/* || g_networkMode == NET_DEDICATED_SERVER*/)
    {
        ENetAddress address = { ENET_HOST_ANY, g_netPort };
        g_netServer = enet_host_create(&address, MAXPLAYERS, CHAN_MAX, 0, 0);

        if (g_netServer == NULL)
            initprintf("An error occurred while trying to create an ENet server host.\n");
        else initprintf("Multiplayer server initialized\n");
    }
#endif
    numplayers = 1;
    g_mostConcurrentPlayers = ud.multimode;  // Lunatic needs this (player[] bound)

    if (!g_fakeMultiMode)
    {
        connectpoint2[0] = -1;
    }
    else
    {
        for (bssize_t i=0; i<ud.multimode-1; i++)
            connectpoint2[i] = i+1;
        connectpoint2[ud.multimode-1] = -1;

        for (bssize_t i=1; i<ud.multimode; i++)
            g_player[i].playerquitflag = 1;
    }

    Net_GetPackets();

    // NOTE: Allocating the DukePlayer_t structs has to be before compiling scripts,
    // because in Lunatic, the {pipe,trip}bomb* members are initialized.
    for (bssize_t i=0; i<MAXPLAYERS; i++)
        G_MaybeAllocPlayer(i);

    G_Startup(); // a bunch of stuff including compiling cons

    g_player[0].playerquitflag = 1;

    g_player[myconnectindex].ps->palette = BASEPAL;

    for (int i=1, j=numplayers; j<ud.multimode; j++)
    {
        Bsprintf(g_player[j].user_name,"Player %d",j+1);
        g_player[j].ps->team = g_player[j].pteam = i;
        g_player[j].ps->weaponswitch = 3;
        g_player[j].ps->auto_aim = g_fakeMultiMode > 1 ? ud.config.AutoAim : 0;
        i = 1-i;
    }

    if (quitevent) app_exit(4);

    Anim_Init();

    const char *defsfile = G_DefFile();
    uint32_t stime = timerGetTicks();
    if (!loaddefinitionsfile(defsfile))
    {
        uint32_t etime = timerGetTicks();
        initprintf("Definitions file \"%s\" loaded in %d ms.\n", defsfile, etime-stime);
    }
    loaddefinitions_game(defsfile, FALSE);

    for (char * m : g_defModules)
        Xfree(m);
    g_defModules.clear();

    if (enginePostInit())
        G_FatalEngineError();

    G_PostLoadPalette();

    tileDelete(MIRROR);
    if (RR)
        tileDelete(0);
    if (RRRA)
        tileDelete(13);

    if (numplayers == 1 && boardfilename[0] != 0)
    {
        ud.m_level_number  = 7;
        ud.m_volume_number = 0;
        ud.warp_on         = 1;
    }

    // getnames();

    if (g_netServer || ud.multimode > 1)
    {
        if (ud.warp_on == 0)
        {
            ud.m_monsters_off = 1;
            ud.m_player_skill = 0;
        }
    }

    g_mostConcurrentPlayers = ud.multimode;  // XXX: redundant?

    ++ud.executions;
    CONFIG_WriteSetup(1);
    CONFIG_ReadSetup();
    RedSplit_ApplyDirectStartupDefaults();

    char const * rtsname = g_rtsNamePtr ? g_rtsNamePtr : ud.rtsname;
    RTS_Init(rtsname);

    ud.last_level = -1;

    initprintf("Initializing OSD...\n");

    Bsprintf(tempbuf, HEAD2 " %s", s_buildRev);
    OSD_SetVersion(tempbuf, 10,0);
    OSD_SetParameters(0, 0, 0, 12, 2, 12, OSD_ERROR, OSDTEXT_RED, OSDTEXT_DARKRED, gamefunctions[gamefunc_Show_Console][0] == '\0' ? OSD_PROTECTED : 0);
    registerosdcommands();

    //if (g_networkMode != NET_DEDICATED_SERVER)
    {
        if (CONTROL_Startup(controltype_keyboardandmouse, &BGetTime, TICRATE))
        {
            LOG_F(ERROR, "There was an error initializing the CONTROL system.");
            engineUnInit();
            app_exit(5);
        }

        G_SetupGameButtons();
        CONFIG_SetupMouse();
        CONFIG_SetupJoystick();

        CONTROL_JoystickEnabled = (ud.setup.usejoystick && CONTROL_JoyPresent);
        CONTROL_MouseEnabled    = (ud.setup.usemouse && CONTROL_MousePresent);

        // JBF 20040215: evil and nasty place to do this, but joysticks are evil and nasty too
        for (bssize_t i=0; i<joystick.numAxes; i++)
            JOYSTICK_SetDeadZone(i,ud.config.JoystickAnalogueDead[i],ud.config.JoystickAnalogueSaturate[i]);
    }

#ifdef HAVE_CLIPSHAPE_FEATURE
    int const clipMapError = engineLoadClipMaps();
    if (clipMapError > 0)
        initprintf("There was an error loading the sprite clipping map (status %d).\n", clipMapError);

    for (char * m : g_clipMapFiles)
        Xfree(m);
    g_clipMapFiles.clear();
#endif

    char *const setupFileName = Xstrdup(g_setupFileName);
    char *const p             = strtok(setupFileName, ".");

    if (!p || !Bstrcmp(g_setupFileName, SETUPFILENAME))
        Bsprintf(tempbuf, "settings.cfg");
    else
        Bsprintf(tempbuf, "%s_settings.cfg", p);

    Xfree(setupFileName);

    OSD_Exec(tempbuf);
    OSD_Exec("autoexec.cfg");

    CONFIG_SetDefaultKeys(keydefaults, true);

    system_getcvars();

    if (REALITY)
    {
        // force gl mode
        ud.setup.bpp = 32;
#ifdef POLYMER
        if (glrendmode == REND_POLYMER)  // polymer is unsupported for duke nukem 64
            glrendmode = REND_POLYMOST;
#endif
    }

    //if (g_networkMode != NET_DEDICATED_SERVER)
    {
        if (videoSetGameMode(ud.setup.fullscreen, ud.setup.xdim, ud.setup.ydim, ud.setup.bpp, ud.detail) < 0)
        {
            initprintf("Failure setting video mode %dx%dx%d %s! Trying next mode...\n", ud.setup.xdim, ud.setup.ydim,
                       ud.setup.bpp, ud.setup.fullscreen ? "fullscreen" : "windowed");

            int resIdx = 0;

            for (int i=0; i < validmodecnt; i++)
            {
                if (validmode[i].xdim == ud.setup.xdim && validmode[i].ydim == ud.setup.ydim)
                {
                    resIdx = i;
                    break;
                }
            }

            int const savedIdx = resIdx;
            int bpp = ud.setup.bpp;

            while (videoSetGameMode(0, validmode[resIdx].xdim, validmode[resIdx].ydim, bpp, ud.detail) < 0)
            {
                initprintf("Failure setting video mode %dx%dx%d windowed! Trying next mode...\n",
                           validmode[resIdx].xdim, validmode[resIdx].ydim, bpp);

                if (++resIdx == validmodecnt)
                {
                    if (bpp == 8)
                        G_GameExit("Fatal error: unable to set any video mode!");

                    resIdx = savedIdx;
                    bpp = 8;
                }
            }

            ud.setup.xdim = validmode[resIdx].xdim;
            ud.setup.ydim = validmode[resIdx].ydim;
            ud.setup.bpp  = bpp;
        }

        if (REALITY && ud.setup.bpp != 32)
            G_GameExit("Duke Nukem 64 requires GL mode");

        g_frameDelay = calcFrameDelay(r_maxfps);
        videoSetPalette(ud.brightness>>2, g_player[myconnectindex].ps->palette, 0);
        S_MusicStartup();
        S_SoundStartup();
    }

    // check if the minifont will support lowercase letters (3136-3161)
    // there is room for them in tiles012.art between "[\]^_." and "{|}~"
    minitext_lowercase = 1;

    for (bssize_t i = MINIFONT + ('a'-'!'); minitext_lowercase && i < MINIFONT + ('z'-'!') + 1; ++i)
        minitext_lowercase &= (int)tileLoad(i);

    if (RRRA)
        playmve("REDINT.MVE");

    //if (g_networkMode != NET_DEDICATED_SERVER)
    {
        Menu_Init();
    }

    ReadSaveGameHeaders();

#if 0
    // previously, passing -0 through -9 on the command line would load the save in that slot #
    // this code should be reusable for a new parameter that takes a filename, if desired
    if (/* havesavename */ && (!g_netServer && ud.multimode < 2))
    {
        clearview(0L);
        //g_player[myconnectindex].ps->palette = palette;
        //G_FadePalette(0,0,0,0);
        P_SetGamePalette(g_player[myconnectindex].ps, BASEPAL, 0);    // JBF 20040308
        rotatesprite_fs(160<<16,100<<16,65536L,0,LOADSCREEN,0,0,2+8+64+BGSTRETCH);
        menutext_center(105,"Loading saved game...");
        nextpage();

        if (G_LoadPlayer(/* savefile */))
            /* havesavename = false; */
    }
#endif

    FX_StopAllSounds();
    S_ClearSoundLocks();

    if (DEER)
        ghtrophy_loadbestscores();

    // DN64 starts with each player's saved options (config.cpp), and without keyboard/mouse auto run
    // unless one is saved (the cl_autorun of settings.cfg is not used). After settings.cfg, as the saved
    // player 1 options replace its values. Done once here, not at every MAIN_LOOP_RESTART, so a value
    // chosen in Player Setup on the title screen survives starting a game.
    if (REALITY)
    {
        ud.auto_run = 0;
        CONFIG_ApplyRedSplitPlayerOptions();
    }

    //    getpackets();

MAIN_LOOP_RESTART:
    totalclock = 0;
    ototalclock = 0;
    lockclock = 0;

    g_player[myconnectindex].ps->fta = 0;
    for (int & q : user_quote_time)
        q = 0;

    Menu_Change(MENU_MAIN);

    //if (g_networkMode != NET_DEDICATED_SERVER)
    {
        G_GetCrosshairColor();
        G_SetCrosshairColor(CrosshairColors.r, CrosshairColors.g, CrosshairColors.b);
    }

    int32_t const dukeMatchStarted = DukeMatch_ConsumeCommandLineStart() || Survival_ConsumeCommandLineStart() || Menu_SurvivalPlayAgain();

    if (!dukeMatchStarted && ud.warp_on == 1)
    {
        G_NewGame_EnterLevel();
        // may change ud.warp_on in an error condition
    }

    if (!dukeMatchStarted && ud.warp_on == 0)
    {
        if ((g_netServer || ud.multimode > 1) && boardfilename[0] != 0)
        {
            ud.m_level_number = 7;
            ud.m_volume_number = 0;

            if (ud.m_player_skill == 4)
                ud.m_respawn_monsters = 1;
            else ud.m_respawn_monsters = 0;

            for (bssize_t TRAVERSE_CONNECT(i))
            {
                P_ResetWeapons(i);
                P_ResetInventory(i);
            }

            G_NewGame_EnterLevel();

            Net_WaitForEverybody();
        }
        else// if (g_networkMode != NET_DEDICATED_SERVER)
            G_DisplayLogo();

        // After a Survival game: its own menu again (Survival Options), not the main menu.
        Menu_OpenSurvivalSetupAfterGame();

        //if (g_networkMode != NET_DEDICATED_SERVER)
        {
            if (G_PlaybackDemo())
            {
                FX_StopAllSounds();
                g_noLogoAnim = 1;
                goto MAIN_LOOP_RESTART;
            }
        }
    }
    else G_UpdateScreenArea();

//    G_GameExit(" "); ///

//    ud.auto_run = ud.config.RunMode;
    ud.showweapons = ud.config.ShowOpponentWeapons;
    P_SetupMiscInputSettings();
    g_player[myconnectindex].pteam = ud.team;

    if (g_gametypeFlags[ud.coop] & GAMETYPE_TDM)
        g_player[myconnectindex].ps->palookup = g_player[myconnectindex].pcolor = G_GetTeamPalette(g_player[myconnectindex].pteam);
    else
    {
        if (ud.color) g_player[myconnectindex].ps->palookup = g_player[myconnectindex].pcolor = ud.color;
        else g_player[myconnectindex].ps->palookup = g_player[myconnectindex].pcolor;
    }

    ud.warp_on = 0;
    KB_KeyDown[sc_Pause] = 0;   // JBF: I hate the pause key

    do //main loop
    {
        handleevents();
        if (quitevent)
        {
            app_exit(EXIT_SUCCESS);
        }

        if (!g_netClient && !g_netServer && !DukeMatch_RunInBackground() && !Survival_RunInBackground() && RedSplit_HandleInactiveResumeAudio())
        {
            idle();
            continue;
        }

        Net_GetPackets();

        // only allow binds to function if the player is actually in a game (not in a menu, typing, et cetera) or demo
        CONTROL_BindsEnabled = !!(g_player[myconnectindex].ps->gm & (MODE_GAME|MODE_DEMO));

#if 0
//#ifndef _WIN32
        // stdin -> OSD input for dedicated server
        if (g_networkMode == NET_DEDICATED_SERVER)
        {
            int32_t nb;
            char ch;
            static uint32_t bufpos = 0;
            static char buf[128];
#ifndef GEKKO
            int32_t flag = 1;
            ioctl(0, FIONBIO, &flag);
#endif
            if ((nb = read(0, &ch, 1)) > 0 && bufpos < sizeof(buf))
            {
                if (ch != '\n')
                    buf[bufpos++] = ch;

                if (ch == '\n' || bufpos >= sizeof(buf)-1)
                {
                    buf[bufpos] = 0;
                    OSD_Dispatch(buf);
                    bufpos = 0;
                }
            }
        }
        else
#endif
        {
            MUSIC_Update();
            G_HandleLocalKeys();
        }

        OSD_DispatchQueued();
#ifdef REDNUKEM_DEVFEEDBACK
        DevFeedback_Poll();
#endif

        static bool frameJustDrawn;
        char gameUpdate = false;
        double const gameUpdateStartTime = timerGetFractionalTicks();

        if (!g_netClient && !g_netServer && ud.recstat != 2)
        {
            int32_t const clockDelta = (int32_t)(totalclock - ototalclock);
            if (ud.pause_on || (g_player[myconnectindex].ps->gm & MODE_MENU))
                ototalclock = totalclock;
            else if (clockDelta > TICRATE * 2)
                ototalclock = totalclock - TICSPERFRAME;
        }

        if (((g_netClient || g_netServer) || !(g_player[myconnectindex].ps->gm & (MODE_MENU|MODE_DEMO))) && totalclock >= ototalclock+TICSPERFRAME
#ifdef REDNUKEM_DEVFEEDBACK
            && !DevFeedback_HoldGame()
#endif
            )
        {
            do
            {
                if (!frameJustDrawn)
                    break;

                frameJustDrawn = false;

#ifdef NETCODE_DISABLE
                if (RRRA && g_player[myconnectindex].ps->on_motorcycle)
                    P_GetInputMotorcycle(myconnectindex);
                else if (RRRA && g_player[myconnectindex].ps->on_boat)
                    P_GetInputBoat(myconnectindex);
                else
                    P_GetInput(myconnectindex);

                inputfifo[g_player[myconnectindex].movefifoend&(MOVEFIFOSIZ-1)][myconnectindex] = localInput;
                g_player[myconnectindex].movefifoend++;
#endif

                do
                {
                    if (ready2send == 0) break;
                    Net_GetInput();

                    ototalclock += TICSPERFRAME;

                    int const moveClock = (int) totalclock;

                    if (((ud.show_help == 0 && (g_player[myconnectindex].ps->gm&MODE_MENU) != MODE_MENU) || ud.recstat == 2 || (g_netServer || ud.multimode > 1)) &&
                            (g_player[myconnectindex].ps->gm&MODE_GAME))
                    {
                        G_MoveLoop();
                        S_Update();
#ifdef __ANDROID__
                        inputfifo[0][myconnectindex].fvel = 0;
                        inputfifo[0][myconnectindex].svel = 0;
                        inputfifo[0][myconnectindex].avel = 0;
                        inputfifo[0][myconnectindex].horz = 0;
#endif
                    }

                    if (totalclock - moveClock >= TICSPERFRAME)
                    {
                        // computing a tic takes longer than a tic, so we're slowing
                        // the game down. rather than tightly spinning here, go draw
                        // a frame since we're fucked anyway
                        break;
                    }
                }
                while (((g_netClient || g_netServer) || !(g_player[myconnectindex].ps->gm & (MODE_MENU|MODE_DEMO))) && totalclock >= ototalclock+TICSPERFRAME);

                gameUpdate = true;
                g_gameUpdateTime = timerGetFractionalTicks()-gameUpdateStartTime;
                if (g_gameUpdateAvgTime < 0.f)
                    g_gameUpdateAvgTime = g_gameUpdateTime;
                g_gameUpdateAvgTime = ((GAMEUPDATEAVGTIMENUMSAMPLES-1.f)*g_gameUpdateAvgTime+g_gameUpdateTime)/((float) GAMEUPDATEAVGTIMENUMSAMPLES);
            } while(0);
        }

        G_DoCheats();
        DukeMatch_MainLoopUpdate();
        Survival_MainLoopUpdate();

        if (g_player[myconnectindex].ps->gm & (MODE_EOL|MODE_RESTART))
        {
            switch (G_EndOfLevel())
            {
                case 1: continue;
                case 2: goto MAIN_LOOP_RESTART;
            }
        }

        /*if (g_networkMode == NET_DEDICATED_SERVER)
        {
            idle();
        }
        else */if (engineFPSLimit() || g_saveRequested)
        {
            int const smoothRatio = calc_smoothratio(totalclock, ototalclock);

            RedSplit_HandleHudTuningInput();
            RedSplit_HandleWeaponTuningInput();

            bool const splitScreenRendered = G_DrawMvpLocalSplitScreen(smoothRatio);
            if (!splitScreenRendered)
            {
                G_DrawRooms(screenpeek, smoothRatio);
                if (videoGetRenderMode() >= REND_POLYMOST)
                    G_DrawBackground();
                G_DisplayRest(smoothRatio);
                RedSplit_DrawHudTuningPanel();
                RedSplit_DrawWeaponTuningPanel();
            }
#ifdef REDNUKEM_DEVFEEDBACK
            DevFeedback_BeforeNextPage();
#endif
            videoNextPage();
#ifdef REDNUKEM_DEVFEEDBACK
            DevFeedback_AfterNextPage();
#endif

            if (gameUpdate)
            {
                g_gameUpdateAndDrawTime = timerGetFractionalTicks()-gameUpdateStartTime;
            }

            frameJustDrawn = true;

            if (DEER)
                sub_5A02C();
        }

        // handle CON_SAVE and CON_SAVENN
        if (g_saveRequested)
        {
            KB_FlushKeyboardQueue();
            videoNextPage();

            G_CaptureSaveShot(65536);

            G_SavePlayerMaybeMulti(g_lastautosave, true);
            g_quickload = &g_lastautosave;

            OSD_Printf("Saved: %s\n", g_lastautosave.path);

            g_saveRequested = false;
        }

        if (g_player[myconnectindex].ps->gm&MODE_DEMO)
            goto MAIN_LOOP_RESTART;
    }
    while (1);

    app_exit(EXIT_SUCCESS);  // not reached (duh)
}

GAME_STATIC GAME_INLINE int32_t G_MoveLoop()
{
    int i;

    if (numplayers > 1)
        while (predictfifoplc < g_player[myconnectindex].movefifoend) Net_DoPrediction();

    Net_GetPackets();

    if (numplayers < 2) bufferjitter = 0;
    while (g_player[myconnectindex].movefifoend-movefifoplc > bufferjitter)
    {
        for(TRAVERSE_CONNECT(i))
        {
            if (movefifoplc == g_player[i].movefifoend) break;
        }
        if (i >= 0) break;
        uint64_t const ticStart = g_survivalMode ? timerGetPerformanceCounter() : 0;
        if (G_DoMoveThings()) return 1;
        if (g_survivalMode)
            Survival_TicTimed(timerGetPerformanceCounter() - ticStart);

        // -svspeed (Survival soak tests): more game tics with the same input, a faster game.
        for (int32_t extraTic = 1; g_survivalMode && extraTic < g_survivalSpeed; ++extraTic)
        {
            --movefifoplc;
            uint64_t const extraStart = timerGetPerformanceCounter();
            if (G_DoMoveThings()) return 1;
            Survival_TicTimed(timerGetPerformanceCounter() - extraStart);
        }
    }


    return 0;
}

int G_DoMoveThings(void)
{
    if (DEER)
        sub_579A0();
    ud.camerasprite = -1;
    lockclock += TICSPERFRAME;

    // Moved lower so it is restored correctly by demo diffs:
    //if (g_earthquakeTime > 0) g_earthquakeTime--;

    if (g_RTSPlaying > 0)
        g_RTSPlaying--;

    for (int & i : user_quote_time)
    {
        if (i)
        {
            if (--i > ud.msgdisptime)
                i = ud.msgdisptime;
            if (!i) pub = NUMPAGES;
        }
    }

    // Name display when aiming at opponents
    if (ud.idplayers && (g_netServer || ud.multimode > 1)
#ifdef SPLITSCREEN_MOD_HACKS
        && !g_fakeMultiMode
#endif
        )
    {
        hitdata_t hitData;
        DukePlayer_t *const pPlayer = g_player[screenpeek].ps;

        for (bssize_t TRAVERSE_CONNECT(i))
            if (g_player[i].ps->holoduke_on != -1)
                sprite[g_player[i].ps->holoduke_on].cstat ^= 256;

        hitscan((vec3_t *)pPlayer, pPlayer->cursectnum, sintable[(fix16_to_int(pPlayer->q16ang) + 512) & 2047],
                sintable[fix16_to_int(pPlayer->q16ang) & 2047], fix16_to_int(F16(100) - pPlayer->q16horiz - pPlayer->q16horizoff) << 11, &hitData,
                0xffff0030);

        for (bssize_t TRAVERSE_CONNECT(i))
            if (g_player[i].ps->holoduke_on != -1)
                sprite[g_player[i].ps->holoduke_on].cstat ^= 256;

        if ((hitData.sprite >= 0) && !(g_player[myconnectindex].ps->gm & MODE_MENU) &&
                sprite[hitData.sprite].picnum == APLAYER)
        {
            int const playerNum = P_Get(hitData.sprite);

            if (playerNum != screenpeek && g_player[playerNum].ps->dead_flag == 0)
            {
                if (pPlayer->fta == 0 || pPlayer->ftq == QUOTE_RESERVED3)
                {
                    if (ldist(&sprite[pPlayer->i], &sprite[hitData.sprite]) < 9216)
                    {
                        Bsprintf(apStrings[QUOTE_RESERVED3], "%s", &g_player[playerNum].user_name[0]);
                        pPlayer->fta = 12, pPlayer->ftq = QUOTE_RESERVED3;
                    }
                }
                else if (pPlayer->fta > 2) pPlayer->fta -= 3;
            }
        }
    }

    if (g_showShareware > 0)
    {
        g_showShareware--;
        if (g_showShareware == 0)
        {
            pus = NUMPAGES;
            pub = NUMPAGES;
        }
    }

    // Moved lower so it is restored correctly by diffs:
//    everyothertime++;

    //if (g_netClient) // [75] The server should not overwrite its own randomseed
    //    randomseed = ticrandomseed;

    for (bssize_t TRAVERSE_CONNECT(i))
        Bmemcpy(g_player[i].inputBits, &inputfifo[movefifoplc&(MOVEFIFOSIZ-1)][i], sizeof(input_t));

    movefifoplc++;

    DukeMatch_Tick();
    Survival_Tick();
    Arena_Tick();

    G_UpdateInterpolations();

    /*
        j = -1;
        for (TRAVERSE_CONNECT(i))
        {
            if (g_player[i].playerquitflag == 0 || TEST_SYNC_KEY(g_player[i].sync->bits,SK_GAMEQUIT) == 0)
            {
                j = i;
                continue;
            }

            G_CloseDemoWrite();

            g_player[i].playerquitflag = 0;
        }
    */

    Net_GetSyncStat();

    g_moveThingsCount++;

    if (ud.recstat == 1) G_DemoRecord();

    everyothertime++;
    if (g_earthquakeTime > 0) g_earthquakeTime--;
    if (g_fakeMultiMode >= 2)
    {
        for (int32_t playerNum = 0, playerCount = clamp<int32_t>(g_fakeMultiMode, 2, 4); playerNum < playerCount; ++playerNum)
            if (g_redSplitPlayerQuakeTime[playerNum] > 0)
                g_redSplitPlayerQuakeTime[playerNum]--;
    }

    if (ud.pause_on == 0)
    {
        g_globalRandom = krand2();
        if (!REALITY)
            A_MoveDummyPlayers();//ST 13
    }

    if (ud.pause_on == 0)
    {
        RedSplit_UpdateSpawnPlayerClipGrace();
    }

    for (bssize_t TRAVERSE_CONNECT(i))
    {
        if (g_player[i].inputBits->extbits&(1<<6))
        {
            g_player[i].ps->team = g_player[i].pteam;
            if (g_gametypeFlags[ud.coop] & GAMETYPE_TDM)
            {
                actor[g_player[i].ps->i].picnum = APLAYERTOP;
                P_QuickKill(g_player[i].ps);
            }
        }
        if (g_gametypeFlags[ud.coop] & GAMETYPE_TDM)
            g_player[i].ps->palookup = g_player[i].pcolor = G_GetTeamPalette(g_player[i].ps->team);

        if (sprite[g_player[i].ps->i].pal != 1)
            sprite[g_player[i].ps->i].pal = g_player[i].pcolor;

        if (!DEER)
            P_HandleSharedKeys(i);

        if (ud.pause_on == 0)
        {
            P_ProcessInput(i);
            if (!DEER)
                P_CheckSectors(i);
        }
    }

    if (ud.pause_on == 0)
    {
        G_MoveWorld();
    }

    Net_CorrectPrediction();

    //if (g_netServer)
    //    Net_SendServerUpdates();

    if ((everyothertime&1) == 0)
    {
        if (DEER)
        {
            ghsound_ambientlooppoll();
        }
        else
        {
            G_AnimateWalls();
            A_MoveCyclers();
        }

        //if (g_netServer && (everyothertime % 10) == 0)
        //{
        //    Net_SendMapUpdate();
        //}
    }

    //if (g_netClient)   //Slave
    //    Net_SendClientUpdate();

    if (RR && ud.recstat == 0 && ud.multimode < 2 && g_torchCnt)
        G_DoTorch();

    if (REALITY && ud.pause_on == 0)
        RT_AnimateModels();

    return 0;
}

void A_SpawnWallGlass(int spriteNum, int wallNum, int glassCnt)
{
    if (wallNum < 0)
    {
        for (bssize_t j = glassCnt - 1; j >= 0; --j)
        {
            int const a = SA(spriteNum) - 256 + (krand2() & 511) + 1024;
            int32_t r1 = krand2(), r2 = krand2();
            if (REALITY)
                swap(&r1, &r2);
            A_InsertSprite(SECT(spriteNum), SX(spriteNum), SY(spriteNum), SZ(spriteNum), GLASSPIECES + (j % 3), -32, 36, 36, a,
                           32 + (r2 & 63), 1024 - (r1 & 1023), spriteNum, 5);
        }
        return;
    }

    vec2_t v1 = { wall[wallNum].x, wall[wallNum].y };
    vec2_t v  = { wall[wall[wallNum].point2].x - v1.x, wall[wall[wallNum].point2].y - v1.y };

    v1.x -= ksgn(v.y);
    v1.y += ksgn(v.x);

    v.x = tabledivide32_noinline(v.x, glassCnt+1);
    v.y = tabledivide32_noinline(v.y, glassCnt+1);

    int16_t sect = -1;

    for (bsize_t j = glassCnt; j > 0; --j)
    {
        v1.x += v.x;
        v1.y += v.y;

        updatesector(v1.x,v1.y,&sect);
        if (sect >= 0)
        {
            int z = sector[sect].floorz - (krand2() & (klabs(sector[sect].ceilingz - sector[sect].floorz)));

            if (z < -ZOFFSET5 || z > ZOFFSET5)
                z = SZ(spriteNum) - ZOFFSET5 + (krand2() & ((64 << 8) - 1));

            int32_t r1 = krand2(), r2 = krand2();
            if (REALITY)
                swap(&r1, &r2);
            A_InsertSprite(SECT(spriteNum), v1.x, v1.y, z, GLASSPIECES + (j % 3), -32, 36, 36, SA(spriteNum) - 1024, 32 + (r2 & 63),
                           -(r1 & 1023), spriteNum, 5);
        }
    }
}

void A_SpawnWallPopcorn(int spriteNum, int wallNum, int glassCnt)
{
    if (wallNum < 0)
    {
        for (bssize_t j = glassCnt - 1; j >= 0; --j)
        {
            int const a = SA(spriteNum) - 256 + (krand2() & 511) + 1024;
            int32_t const r1 = krand2(), r2 = krand2();
            A_InsertSprite(SECT(spriteNum), SX(spriteNum), SY(spriteNum), SZ(spriteNum), POPCORN, -32, 36, 36, a,
                           32 + (r2 & 63), 1024 - (r1 & 1023), spriteNum, 5);
        }
        return;
    }

    vec2_t v1 = { wall[wallNum].x, wall[wallNum].y };
    vec2_t v  = { wall[wall[wallNum].point2].x - v1.x, wall[wall[wallNum].point2].y - v1.y };

    v1.x -= ksgn(v.y);
    v1.y += ksgn(v.x);

    v.x = tabledivide32_noinline(v.x, glassCnt+1);
    v.y = tabledivide32_noinline(v.y, glassCnt+1);

    int16_t sect = -1;

    for (bsize_t j = glassCnt; j > 0; --j)
    {
        v1.x += v.x;
        v1.y += v.y;

        updatesector(v1.x,v1.y,&sect);
        if (sect >= 0)
        {
            int z = sector[sect].floorz - (krand2() & (klabs(sector[sect].ceilingz - sector[sect].floorz)));

            if (z < -ZOFFSET5 || z > ZOFFSET5)
                z = SZ(spriteNum) - ZOFFSET5 + (krand2() & ((64 << 8) - 1));

            int32_t const r1 = krand2(), r2 = krand2();
            A_InsertSprite(SECT(spriteNum), v1.x, v1.y, z, POPCORN, -32, 36, 36, SA(spriteNum) - 1024, 32 + (r2 & 63),
                           -(r1 & 1023), spriteNum, 5);
        }
    }
}

void A_SpawnGlass(int spriteNum, int glassCnt)
{
    for (; glassCnt>0; glassCnt--)
    {
        int const a = krand2()&2047;
        int const z = SZ(spriteNum)-((krand2()&16)<<8);
        int32_t r1 = krand2(), r2 = krand2(), r3 = krand2();
        if (REALITY)
            swap(&r1, &r3);
        int const k
        = A_InsertSprite(SECT(spriteNum), SX(spriteNum), SY(spriteNum), z, GLASSPIECES + (glassCnt % 3),
                         r3 & 15, 36, 36, a, 32 + (r2 & 63), -512 - (r1 & 2047), spriteNum, 5);
        sprite[k].pal = sprite[spriteNum].pal;
    }
}

void A_SpawnCeilingGlass(int spriteNum, int sectNum, int glassCnt)
{
    int const startWall = sector[sectNum].wallptr;
    int const endWall = startWall+sector[sectNum].wallnum;

    for (bssize_t wallNum = startWall; wallNum < (endWall - 1); wallNum++)
    {
        vec2_t v1 = { wall[wallNum].x, wall[wallNum].y };
        vec2_t v  = { tabledivide32_noinline(wall[wallNum + 1].x - v1.x, glassCnt + 1),
                     tabledivide32_noinline(wall[wallNum + 1].y - v1.y, glassCnt + 1) };

        for (bsize_t j = glassCnt; j > 0; j--)
        {
            v1.x += v.x;
            v1.y += v.y;
            int const a = krand2()&2047;
            int const z = sector[sectNum].ceilingz+((krand2()&15)<<8);
            A_InsertSprite(sectNum, v1.x, v1.y, z, GLASSPIECES + (j % 3), -32, 36, 36,
                           a, (krand2() & 31), 0, spriteNum, 5);
        }
    }
}

void A_SpawnRandomGlass(int spriteNum, int wallNum, int glassCnt)
{
    if (wallNum < 0)
    {
        for (bssize_t j = glassCnt - 1; j >= 0; j--)
        {
            int const a = krand2() & 2047;
            int32_t r1 = krand2(), r2 = krand2(), r3 = krand2();
            if (REALITY)
                swap(&r1, &r3);
            int const k
            = A_InsertSprite(SECT(spriteNum), SX(spriteNum), SY(spriteNum), SZ(spriteNum) - (r3 & (63 << 8)), GLASSPIECES + (j % 3),
                             -32, 36, 36, a, 32 + (r2 & 63), 1024 - (r1 & 2047), spriteNum, 5);
            sprite[k].pal = krand2() & 15;
        }
        return;
    }

    vec2_t v1 = { wall[wallNum].x, wall[wallNum].y };
    vec2_t v  = { tabledivide32_noinline(wall[wall[wallNum].point2].x - wall[wallNum].x, glassCnt + 1),
                 tabledivide32_noinline(wall[wall[wallNum].point2].y - wall[wallNum].y, glassCnt + 1) };
    int16_t sectNum = sprite[spriteNum].sectnum;

    for (bsize_t j = glassCnt; j > 0; j--)
    {
        v1.x += v.x;
        v1.y += v.y;

        updatesector(v1.x, v1.y, &sectNum);

        int z = sector[sectNum].floorz - (krand2() & (klabs(sector[sectNum].ceilingz - sector[sectNum].floorz)));

        if (z < -ZOFFSET5 || z > ZOFFSET5)
            z       = SZ(spriteNum) - ZOFFSET5 + (krand2() & ((64 << 8) - 1));

        int32_t r1 = krand2(), r2 = krand2();
        if (REALITY)
            swap(&r1, &r2);
        int const k = A_InsertSprite(SECT(spriteNum), v1.x, v1.y, z, GLASSPIECES + (j % 3), -32, 36, 36, SA(spriteNum) - 1024,
                                     32 + (r2 & 63), -(r1 & 2047), spriteNum, 5);
        sprite[k].pal = krand2() & 7;
    }
}

static void G_SetupGameButtons(void)
{
    CONTROL_DefineFlag(gamefunc_Move_Forward,FALSE);
    CONTROL_DefineFlag(gamefunc_Move_Backward,FALSE);
    CONTROL_DefineFlag(gamefunc_Turn_Left,FALSE);
    CONTROL_DefineFlag(gamefunc_Turn_Right,FALSE);
    CONTROL_DefineFlag(gamefunc_Strafe,FALSE);
    CONTROL_DefineFlag(gamefunc_Fire,FALSE);
    CONTROL_DefineFlag(gamefunc_Open,FALSE);
    CONTROL_DefineFlag(gamefunc_Run,FALSE);
    CONTROL_DefineFlag(gamefunc_AutoRun,FALSE);
    CONTROL_DefineFlag(gamefunc_Jump,FALSE);
    CONTROL_DefineFlag(gamefunc_Crouch,FALSE);
    CONTROL_DefineFlag(gamefunc_Look_Up,FALSE);
    CONTROL_DefineFlag(gamefunc_Look_Down,FALSE);
    CONTROL_DefineFlag(gamefunc_Look_Left,FALSE);
    CONTROL_DefineFlag(gamefunc_Look_Right,FALSE);
    CONTROL_DefineFlag(gamefunc_Strafe_Left,FALSE);
    CONTROL_DefineFlag(gamefunc_Strafe_Right,FALSE);
    CONTROL_DefineFlag(gamefunc_Aim_Up,FALSE);
    CONTROL_DefineFlag(gamefunc_Aim_Down,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_1,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_2,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_3,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_4,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_5,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_6,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_7,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_8,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_9,FALSE);
    CONTROL_DefineFlag(gamefunc_Weapon_10,FALSE);
    CONTROL_DefineFlag(gamefunc_Inventory,FALSE);
    CONTROL_DefineFlag(gamefunc_Inventory_Left,FALSE);
    CONTROL_DefineFlag(gamefunc_Inventory_Right,FALSE);
    CONTROL_DefineFlag(gamefunc_Holo_Duke,FALSE);
    CONTROL_DefineFlag(gamefunc_Jetpack,FALSE);
    CONTROL_DefineFlag(gamefunc_NightVision,FALSE);
    CONTROL_DefineFlag(gamefunc_MedKit,FALSE);
    CONTROL_DefineFlag(gamefunc_TurnAround,FALSE);
    CONTROL_DefineFlag(gamefunc_SendMessage,FALSE);
    CONTROL_DefineFlag(gamefunc_Map,FALSE);
    CONTROL_DefineFlag(gamefunc_Shrink_Screen,FALSE);
    CONTROL_DefineFlag(gamefunc_Enlarge_Screen,FALSE);
    CONTROL_DefineFlag(gamefunc_Center_View,FALSE);
    CONTROL_DefineFlag(gamefunc_Holster_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Show_Opponents_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Map_Follow_Mode,FALSE);
    CONTROL_DefineFlag(gamefunc_See_Coop_View,FALSE);
    CONTROL_DefineFlag(gamefunc_Mouse_Aiming,FALSE);
    CONTROL_DefineFlag(gamefunc_Toggle_Crosshair,FALSE);
    CONTROL_DefineFlag(gamefunc_Steroids,FALSE);
    CONTROL_DefineFlag(gamefunc_Quick_Kick,FALSE);
    CONTROL_DefineFlag(gamefunc_Next_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Previous_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Alt_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Last_Weapon,FALSE);
    CONTROL_DefineFlag(gamefunc_Quick_Save, FALSE);
    CONTROL_DefineFlag(gamefunc_Quick_Load, FALSE);
    CONTROL_DefineFlag(gamefunc_Alt_Fire,FALSE);
    CONTROL_DefineFlag(gamefunc_Third_Person_View, FALSE);
    CONTROL_DefineFlag(gamefunc_Toggle_Crouch, FALSE);
}
