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

#include "al_midi.h"
#include "compat.h"
#include "duke3d.h"
#include "osdcmds.h"
#include "savegame.h"
#include "demo.h"
#include "xxhash.h"
#include "input.h"
#include "menus.h"
#include "cheats.h"
#include "cmdline.h"
#include "premap.h"
#include "devfeedback.h"
#include "kplib.h"

#include "in_android.h"
#ifndef __ANDROID__
droidinput_t droidinput;
#endif

// common positions
#define MENU_MARGIN_REGULAR 40
#define MENU_MARGIN_WIDE    32
#define MENU_MARGIN_CENTER  160
#define MENU_HEIGHT_CENTER  100

#define REDNUKEM_SPLITSCREEN_VERSION "v0.12"
// Raise by one for every published Windows build, also when only the files of an existing
// release are replaced, and put the same number in the GitHub release title as "(build N)".
// The update check offers a release of the same version when its build number is higher.
#define REDNUKEM_SPLITSCREEN_BUILD 17

int32_t g_skillSoundVoice = -1;

// Desktop Windows only: online updater, relaunching, DWM-based vsync.
// Not available in the UWP/Xbox build.
#if defined _WIN32 && !defined EDUKE32_UWP
# define REDNUKEM_DESKTOP_WIN32
#endif

#ifdef REDNUKEM_DESKTOP_WIN32
# include <cstdio>
#endif

#define USERMAPENTRYLENGTH 25

void RedSplit_SetPlayerCount(int32_t const playerCount);
void RedSplit_AssignInputsForPlayerCount(int32_t playerCount);
extern void app_exit(int returnCode);

static void RedSplit_RebuildConnectChain(int32_t const playerCount);

static int32_t g_redSplitPendingNewGamePlayerCount = 1;
static int32_t g_redSplitPendingNewGameMode = 0;
static int32_t g_redSplitPendingDukeMatchHumanPlayers = 0;  // index: 0 = 1 player
static int32_t g_redSplitPendingDukeMatchBots = 3;
static int32_t g_redSplitPendingDukeMatchBotSkill = 1;
static int32_t g_redSplitPendingDukeMatchType = 0;
static int32_t g_redSplitPendingDukeMatchLevel = 27;  // Stadium, the first map offered
static int32_t g_redSplitPendingDukeMatchTimeLimit = 10;
static int32_t g_redSplitPendingDukeMatchFragLimit = 20;
static int32_t g_redSplitPendingDukeMatchLives = 3;
static int32_t g_survivalPendingPlayers = 0;  // index: 0 = 1 player
static int32_t g_survivalPendingLevel = 27;  // Stadium, the first map offered
static int32_t g_survivalPendingDifficulty = 1;
// A Survival game ended (results screen or END GAME): Survival Options open again once the game
// is back in its menus, START on the cursor, which a held button must not press at once.
static int32_t g_survivalBackToSetup = 0;
static int32_t g_survivalPlayAgain = 0;  // ... or, after PLAY AGAIN, the same game starts again at once
static int32_t g_survivalSetupGuardUntil = 0;
static int32_t g_redSplitPauseMenuInputSuppressUntil = 0;
// Player Input: the row the cursor moved to after a join or a disconnect, which a second press
// of the same button must not change (until this time).
static MenuEntry_t const *g_redSplitPlayerInputGuardRow = nullptr;
static int32_t g_redSplitPlayerInputGuardUntil = 0;

// The game clock starts again at 0 on every new level and loaded game, so a deadline further away
// than its own length was set before that and has expired.
static int32_t RedSplit_MenuClockDeadlinePending(int32_t const deadline, int32_t const length)
{
    int32_t const remaining = deadline - (int32_t)totalclock;
    return remaining > 0 && remaining <= length;
}

#define RED_SPLIT_PLAYER_INPUT_GUARD_TICS (TICRATE * 3 / 2)

static void Menu_PopulateReplayLevelMenu(void);
static void Menu_DrawReplayLevelDetails(vec2_t const origin);
static int32_t Menu_MoveReplayLevelSelection(int32_t direction);
static int32_t Menu_CanUseReplayLevels(void);
static int32_t Menu_IsReplayLevelCurrent(int32_t entryIndex);
static void Menu_UpdateCurrentReplayLevelProgress(void);
static int32_t Menu_GetReplayCampaignSecretTotal(void);
static void Menu_StartReplayLevel(void);
static void Menu_PlaceLevelSetupRows(MenuMenu_t *menu, MenuEntry_t *mapEntry, MenuEntry_t *startEntry);
static void Menu_DrawLevelSetup(vec2_t origin, int32_t levelNum);
static void Menu_DrawSurvivalStars(vec2_t origin, int32_t levelNum);
static void Menu_LevelSetupInput(void);
static int32_t Menu_SyncEntryOptionCurrentOption(MenuEntry_t *entry, MenuOption_t *object);
static int32_t Menu_RunInput_EntryOption_Modify(MenuEntry_t *entry, MenuOption_t *object, int32_t newValueIndex);

struct ReplayLevelArrowButtons_t
{
    int32_t leftX;
    int32_t rightX;
    int32_t leftY;
    int32_t rightY;
    int32_t canMoveLeft;
    int32_t canMoveRight;
};

static ReplayLevelArrowButtons_t Menu_GetReplayLevelArrowButtons(vec2_t origin, int32_t entryIndex);
static int32_t Menu_ReplayLevelArrowMouse(int32_t centerX, int32_t centerY);
extern int32_t m_mousecaught;

void M_ResetReplayCampaignProgress(void);
void M_RecordReplayCurrentLevelCompleted(void);
void M_RecordReplayCurrentLevelProgress(void);
void M_RecordReplayCurrentLevelBabeSaved(int32_t count);

#ifdef REDNUKEM_DESKTOP_WIN32
enum RednukemUpdateInstallMode_t
{
    RED_UPDATE_INSTALL_NONE,
    RED_UPDATE_INSTALL_NEW_VERSION,
    RED_UPDATE_INSTALL_REINSTALL_LATEST,
};

static char g_redUpdateStatus[128] = "";
static char g_redUpdateLatestVersion[64] = "";
static int32_t g_redUpdateLatestBuild = 0;
static char g_redUpdateDownloadUrl[1024] = "";
static char g_redUpdateInstallLabel[128] = "";
static HANDLE g_redUpdateCheckThread = nullptr;
static LONG g_redUpdateCheckResult = 0;
static int32_t g_redUpdateInstallAvailable = RED_UPDATE_INSTALL_NONE;
static HANDLE g_redUpdateDownloadThread = nullptr;
static LONG g_redUpdateDownloadResult = 0;
static char g_redUpdateDownloadZipPath[BMAX_PATH] = "";

static char const *Menu_RednukemDisplayVersion(char const * const version)
{
    return (version[0] == 'v' || version[0] == 'V') ? version + 1 : version;
}

// "v0.10 build 9", or just the tag when the release title has no build number.
static char const *Menu_RednukemLatestReleaseName(void)
{
    static char name[96];

    if (g_redUpdateLatestBuild > 0)
        Bsnprintf(name, sizeof(name), "%s build %d", g_redUpdateLatestVersion, g_redUpdateLatestBuild);
    else
        Bstrncpyz(name, g_redUpdateLatestVersion, sizeof(name));

    return name;
}

static char const *Menu_RednukemInstallUpdateLabel(void)
{
    // The status line under the entry names the build, so the entry only adds a different version.
    char const * const version = (g_redUpdateLatestVersion[0] != '\0' && Bstrcmp(g_redUpdateLatestVersion, REDNUKEM_SPLITSCREEN_VERSION) != 0)
        ? Menu_RednukemDisplayVersion(g_redUpdateLatestVersion) : nullptr;

    if (g_redUpdateDownloadThread != nullptr)
    {
        if (version != nullptr)
            Bsnprintf(g_redUpdateInstallLabel, sizeof(g_redUpdateInstallLabel), "Downloading %s...", version);
        else
            Bstrncpyz(g_redUpdateInstallLabel, "Downloading...", sizeof(g_redUpdateInstallLabel));
    }
    else if (g_redUpdateInstallAvailable == RED_UPDATE_INSTALL_REINSTALL_LATEST)
    {
        if (version != nullptr)
            Bsnprintf(g_redUpdateInstallLabel, sizeof(g_redUpdateInstallLabel), "Reinstall Latest %s", version);
        else
            Bstrncpyz(g_redUpdateInstallLabel, "Reinstall Latest", sizeof(g_redUpdateInstallLabel));
    }
    else
    {
        if (version != nullptr)
            Bsnprintf(g_redUpdateInstallLabel, sizeof(g_redUpdateInstallLabel), "Install Update %s", version);
        else
            Bstrncpyz(g_redUpdateInstallLabel, "Install Update", sizeof(g_redUpdateInstallLabel));
    }

    return g_redUpdateInstallLabel;
}

static void Menu_StartRednukemUpdateCheck(void);
static void Menu_InstallRednukemUpdate(void);
static void Menu_UpdateRednukemUpdateCheck(void);
#endif

static FORCE_INLINE void Menu_StartTextInput()
{
    KB_FlushKeyboardQueue();
    KB_ClearKeysDown();
#if defined EDUKE32_TOUCH_DEVICES && defined SDL_MAJOR_VERSION && SDL_MAJOR_VERSION > 1
# if defined __ANDROID__
    AndroidShowKeyboard(1);
# else
    SDL_StartTextInput();
# endif
#endif
}

static FORCE_INLINE void Menu_StopTextInput()
{
#if defined EDUKE32_TOUCH_DEVICES && defined SDL_MAJOR_VERSION && SDL_MAJOR_VERSION > 1
# if defined __ANDROID__
    AndroidShowKeyboard(0);
# else
    SDL_StopTextInput();
# endif
#endif
}

// Options a Survival game sets (no map enemies, items that come back, no markers) that a
// campaign game must not keep.
void RedSplit_ResetCampaignOptions(void)
{
    ud.m_monsters_off = ud.monsters_off = 0;
    ud.m_respawn_monsters = 0;
    ud.m_respawn_items = 0;
    ud.m_respawn_inventory = 0;
    ud.m_noexits = 0;
    ud.m_marker = 1;
}

static void Menu_EndGameToTitle(void)
{
    // END GAME in a Survival game: Survival over, back to Survival Options with the same players
    // (Menu_OpenSurvivalSetupAfterGame); any other game goes back to the title with one player.
    int32_t const survival = Survival_LevelEnded();
    if (survival)
        RedSplit_ResetCampaignOptions();
    Arena_Reset();  // no Duke Match or Survival arena behind the title or Survival Options

    g_player[myconnectindex].ps->gm = MODE_DEMO;
    if (ud.recstat == 1)
        G_CloseDemoWrite();
    artClearMapArt();

    if (REALITY && !survival)
        RedSplit_SetPlayerCount(1);
}

static FORCE_INLINE void rotatesprite_ybounds(int32_t sx, int32_t sy, int32_t z, int16_t a, int16_t picnum, int8_t dashade, char dapalnum, int32_t dastat, int32_t ydim_upper, int32_t ydim_lower)
{
    rotatesprite_(sx, sy, z, a, picnum, dashade, dapalnum, dastat, 0, 0, 0, ydim_upper, xdim-1, ydim_lower);
}

static void mgametext(int32_t x, int32_t y, char const * t)
{
    G_ScreenText(MF_Bluefont.tilenum, x, y, MF_Bluefont.zoom, 0, 0, t, 0, MF_Bluefont.pal, 2|8|16|ROTATESPRITE_FULL16, 0, MF_Bluefont.emptychar.x, MF_Bluefont.emptychar.y, MF_Bluefont.between.x, MF_Bluefont.between.y, MF_Bluefont.textflags, 0, 0, xdim-1, ydim-1);
}

static vec2_t mgametextcenter(int32_t x, int32_t y, char const * t, int32_t f = 0)
{
    return G_ScreenText(MF_Bluefont.tilenum, (MENU_MARGIN_CENTER<<16) + x, y, MF_Bluefont.zoom, 0, 0, t, 0, MF_Bluefont.pal, 2|8|16|ROTATESPRITE_FULL16, 0, MF_Bluefont.emptychar.x, MF_Bluefont.emptychar.y, MF_Bluefont.between.x, MF_Bluefont.between.y, MF_Bluefont.textflags|f|TEXT_XCENTER, 0, 0, xdim-1, ydim-1);
}

#define mminitext(x,y,t,p) minitext_(x, y, t, 0, p, 2|8|16|ROTATESPRITE_FULL16)
#define mmenutext menutext

static void shadowminitext(int32_t x, int32_t y, const char *t, int32_t p)
{
    int32_t f = 0;

    if (!minitext_lowercase)
        f |= TEXT_UPPERCASE;

    G_ScreenTextShadow(1, 1, MINIFONT, x, y, RR ? 32768 : 65536, 0, 0, t, 0, p, 2|8|16|ROTATESPRITE_FULL16, 0, 4<<16, 8<<16, 1<<16, 0, f, 0, 0, xdim-1, ydim-1);
}

static void creditsminitext(int32_t x, int32_t y, const char *t, int32_t p)
{
    int32_t f = TEXT_XCENTER;

    if (!minitext_lowercase)
        f |= TEXT_UPPERCASE;

    G_ScreenTextShadow(1, 1, MINIFONT, x, y, RR ? 32768 : 65536, 0, 0, t, 0, p, 2|8|16|ROTATESPRITE_FULL16, 0, 4<<16, 8<<16, 1<<16, 0, f, 0, 0, xdim-1, ydim-1);
}

#pragma pack(push,1)
static savehead_t savehead;
#pragma pack(pop)

static char const *Menu_SaveInfoLevelName(int32_t const volumeNum, int32_t const levelNum)
{
    if ((unsigned)volumeNum >= MAXVOLUMES || (unsigned)levelNum >= MAXLEVELS)
        return "^10unnamed^0";

    char const * const name = g_mapInfo[(volumeNum * MAXLEVELS) + levelNum].name;
    return name ? name : "^10unnamed^0";
}

static char const *Menu_SaveInfoSkillName(int32_t const skill)
{
    int32_t const skillIndex = skill - 1;
    if ((unsigned)skillIndex < MAXSKILLS && g_skillNames[skillIndex][0])
        return g_skillNames[skillIndex];

    return "^10unknown^0";
}

static void Menu_DrawSaveInfoLine(vec2_t const origin, int32_t const line, char const * const text)
{
    mgametext(origin.x + (4 << 16), origin.y + ((150 + line * 10) << 16), text);
}

static int32_t Menu_ReadReplayGameModePath(char const * const fn)
{
    if (fn == nullptr || fn[0] == '\0')
        return -1;

    char progressMeta[BMAX_PATH + 16];
    Bsnprintf(progressMeta, sizeof(progressMeta), "%s.progress", fn);

    BFILE * const fp = Bfopen(progressMeta, "rb");
    if (fp == nullptr)
        return -1;

    int32_t gameMode = -1;
    char line[160] = {};

    while (Bfgets(line, sizeof(line), fp) != nullptr)
    {
        int32_t mode = 0;
        if (Bsscanf(line, "mode %d", &mode) == 1)
        {
            gameMode = mode != 0 ? 1 : 0;
            break;
        }
    }

    Bfclose(fp);
    return gameMode;
}

static int32_t Menu_ReadReplayGameMode(char const * const fn)
{
    int32_t mode = Menu_ReadReplayGameModePath(fn);
    if (mode >= 0)
        return mode;

    char modPath[BMAX_PATH];
    if (G_ModDirSnprintf(modPath, sizeof(modPath), "%s", fn) == 0)
        mode = Menu_ReadReplayGameModePath(modPath);

    return mode;
}

static int32_t Menu_ReadReplayProgressSecretTotalPath(char const * const fn)
{
    if (fn == nullptr || fn[0] == '\0')
        return -1;

    char progressMeta[BMAX_PATH + 16];
    Bsnprintf(progressMeta, sizeof(progressMeta), "%s.progress", fn);

    BFILE * const fp = Bfopen(progressMeta, "rb");
    if (fp == nullptr)
        return -1;

    int32_t totalSecrets = 0;
    int32_t fileAddon = INT32_MIN;
    char line[160] = {};

    while (Bfgets(line, sizeof(line), fp) != nullptr)
    {
        int32_t addon = 0;
        if (Bsscanf(line, "addon %d", &addon) == 1)
        {
            fileAddon = addon;
            continue;
        }

        int32_t volumeIndex = 0, levelIndex = 0, played = 0, completed = 0, secrets = 0, maxSecrets = 0, bestTime = 0;
        int32_t fieldCount = Bsscanf(line, "level %d %d %d %d %d %d %d",
                                     &volumeIndex, &levelIndex, &played, &completed, &secrets, &maxSecrets, &bestTime);

        if (fieldCount == 6)
            bestTime = 0;
        else if (fieldCount == 5)
        {
            completed = 0;
            bestTime = 0;
            fieldCount = Bsscanf(line, "level %d %d %d %d %d",
                                 &volumeIndex, &levelIndex, &played, &secrets, &maxSecrets);
        }

        if ((fieldCount == 7 || fieldCount == 6 || fieldCount == 5) && played &&
            (unsigned)volumeIndex < MAXVOLUMES && (unsigned)levelIndex < MAXLEVELS)
        {
            int32_t clampedSecrets = max<int32_t>(secrets, 0);
            int32_t const clampedMaxSecrets = max<int32_t>(maxSecrets, 0);
            if (clampedMaxSecrets > 0)
                clampedSecrets = min<int32_t>(clampedSecrets, clampedMaxSecrets);

            totalSecrets += clampedSecrets;
        }
    }

    Bfclose(fp);

    if (fileAddon != INT32_MIN && fileAddon != g_addonNum)
        return -1;

    return totalSecrets;
}

static int32_t Menu_ReadReplayProgressSecretTotal(char const * const fn)
{
    int32_t total = Menu_ReadReplayProgressSecretTotalPath(fn);
    if (total >= 0)
        return total;

    char modPath[BMAX_PATH];
    if (G_ModDirSnprintf(modPath, sizeof(modPath), "%s", fn) == 0)
        total = Menu_ReadReplayProgressSecretTotalPath(modPath);

    return total;
}

static void Menu_DrawSaveInfo(vec2_t const origin, int32_t const players, int32_t const volumeNum,
                              int32_t const levelNum, int32_t const skill, char const * const boardFilename,
                              char const * const savePath)
{
    char buf[128];
    int32_t line = 0;

    if (players > 1)
    {
        Bsnprintf(buf, sizeof(buf), "Players: %d", players);
        Menu_DrawSaveInfoLine(origin, line++, buf);
    }

    int32_t const gameMode = savePath != nullptr && savePath[0] != '\0'
        ? Menu_ReadReplayGameMode(savePath)
        : g_redSplitDukeMatchMode;
    Bsnprintf(buf, sizeof(buf), "Mode: %s", gameMode > 0 ? "Dukematch" : "Campaign");
    Menu_DrawSaveInfoLine(origin, line++, buf);

    Bsnprintf(buf, sizeof(buf), "Level: %s", Menu_SaveInfoLevelName(volumeNum, levelNum));
    Menu_DrawSaveInfoLine(origin, line++, buf);

    Bsnprintf(buf, sizeof(buf), "Difficulty: %s", Menu_SaveInfoSkillName(skill));
    Menu_DrawSaveInfoLine(origin, line++, buf);

    int32_t const totalSecrets = savePath != nullptr && savePath[0] != '\0'
        ? Menu_ReadReplayProgressSecretTotal(savePath)
        : Menu_GetReplayCampaignSecretTotal();
    if (totalSecrets >= 0)
    {
        Bsnprintf(buf, sizeof(buf), "Secrets: %d", totalSecrets);
        Menu_DrawSaveInfoLine(origin, line++, buf);
    }

    if (volumeNum == 0 && levelNum == 7 && boardFilename != nullptr && boardFilename[0] != '\0')
    {
        Bsnprintf(buf, sizeof(buf), "Map: %s", boardFilename);
        Menu_DrawSaveInfoLine(origin, line, buf);
    }
}

static void Menu_DrawBackground(const vec2_t origin)
{
    if (REALITY)
    {
        float ox = origin.x * (1.f/65536.f) * (240.f - 32.f) / (240.f);
        float oy = origin.y * (1.f/65536.f) * (240.f - 32.f) / (240.f) * 1.2f;
        RT_DisablePolymost(0);
        RT_RotateSpriteSetColor(255, 255, 255, 256);
        RT_RotateSprite(160 + ox, 120 + oy, 100, 100, 3670, RTRS_SCALED);
        RT_EnablePolymost();
        return;
    }
    rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (100<<16), 65536L,0,MENUSCREEN,16,0,10+64);
}

static void Menu_DrawTopBar(const vec2_t origin)
{
    if (REALITY)
        return;
    rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (19<<16), MF_Redfont.cursorScale3, 0,MENUBAR,16,0,10);
}

static void Menu_DrawTopBarCaption(const char *caption, const vec2_t origin)
{
    static char t[64];
    size_t const srclen = strlen(caption);
    size_t const dstlen = min(srclen, ARRAY_SIZE(t)-1);
    memcpy(t, caption, dstlen);
    t[dstlen] = '\0';
    char *p = &t[dstlen-1];
    if (*p == ':')
        *p = '\0';
    captionmenutext(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (24<<16) + (15<<15), t);
}

static FORCE_INLINE int32_t Menu_CursorShade(void)
{
    return 4-(sintable[((int32_t) totalclock<<4)&2047]>>11);
}
static void Menu_DrawCursorCommon(int32_t x, int32_t y, int32_t z, int32_t picnum, int32_t ydim_upper = 0, int32_t ydim_lower = ydim-1)
{
    if (REALITY)
    {
        RT_DisablePolymost(0);
        RT_RotateSpriteSetColor(255, 255, 255, 256);
        RT_RotateSprite(x * (1.f/65536.f), y * (1.f/65536.f) * 1.2f, z * (100.f/65536.f), z * (100.f/65536.f), 3200, 0, false);
        RT_EnablePolymost();
        return;
    }
    rotatesprite_(x, y, z, 0, picnum, Menu_CursorShade(), 0, 2|8, 0, 0, 0, ydim_upper, xdim-1, ydim_lower);
}
static void Menu_DrawCursorLeft(int32_t x, int32_t y, int32_t z)
{
    const int frames = RR ? 16 : 7;
    Menu_DrawCursorCommon(x, y, z, SPINNINGNUKEICON+(((int32_t) totalclock>>3)%frames));
}
static void Menu_DrawCursorRight(int32_t x, int32_t y, int32_t z)
{
    const int frames = RR ? 16 : 7;
    Menu_DrawCursorCommon(x, y, z, SPINNINGNUKEICON+frames-1-((frames-1+((int32_t) totalclock>>3))%frames));
}
static void Menu_DrawCursorTextTile(int32_t x, int32_t y, int32_t h, int32_t picnum, vec2_16_t const & siz, int32_t ydim_upper = 0, int32_t ydim_lower = ydim-1)
{
    vec2_t const adjsiz = { siz.x<<15, siz.y<<16 };
    Menu_DrawCursorCommon(x + scale(adjsiz.x, h, adjsiz.y), y, divscale16(h, adjsiz.y), picnum, ydim_upper, ydim_lower);
}
static void Menu_DrawCursorText(int32_t x, int32_t y, int32_t h, int32_t ydim_upper = 0, int32_t ydim_lower = ydim-1)
{
    vec2_16_t const & siz = tilesiz[SPINNINGNUKEICON];
    const int frames = RR ? 16 : 7;

    if (siz.x == 0)
    {
        Menu_DrawCursorTextTile(x, y, h, SMALLFNTCURSOR, tilesiz[SMALLFNTCURSOR], ydim_upper, ydim_lower);
        return;
    }

    int32_t const cursorH = REALITY ? min<int32_t>(h, 8<<16) : h;
    Menu_DrawCursorTextTile(x, y, cursorH, SPINNINGNUKEICON+(((int32_t) totalclock>>3)%frames), siz, ydim_upper, ydim_lower);
}

int dword_A99A0, dword_A99A4, dword_A99A8, dword_A99AC;
short word_A99B0, word_A99B2;
int dword_A99B4, dword_A99B8, dword_A99BC, dword_A99C0, dword_A99C4, dword_A99C8;

void Menu_DHLeaonardHeadReset(void)
{
    dword_A99A0 = 0;
    dword_A99A4 = 0;
    dword_A99A8 = 0;
    dword_A99AC = 0;
    word_A99B2 = 0;
    dword_A99B4 = 0;
    word_A99B0 = 0;
}

void Menu_DHLeaonardHeadDisplay(vec2_t pos)
{
    if (sub_51B68() && !dword_A99C0)
    {
        dword_A99C0 = (int)totalclock;
    }
    if (dword_A99C0 && (int)totalclock - dword_A99C0 > 40)
    {
        dword_A99C0 = 0;
        dword_A99C4 = 1;
    }
    switch (dword_A99A0)
    {
    case 0:
        if ((int)totalclock - dword_A99B8 >= 240 && dword_A99C4 && (rrdh_random()&63) < 32)
        {
            dword_A99A0 = 1;
            dword_A99A4 = 160 - ((rrdh_random() & 255) - 128);
            word_A99B0 = ((rrdh_random() & 127) + 1984) & 2047;
            dword_A99AC = (rrdh_random() & 4095) - 4090;
            word_A99B2 = SPINNINGNUKEICON + (rrdh_random() & 15);
        }
        break;
    case 1:
        if (dword_A99A8 < 54)
        {
            if ((int)totalclock - dword_A99B4 > 2)
            {
                dword_A99B4 = (int)totalclock;
                dword_A99A8 += 2;
            }
        }
        else
        {
            dword_A99A0 = 2;
            dword_A99BC = (int)totalclock;
        }
        pos.x += dword_A99A4 << 16;
        pos.y += (240 - dword_A99A8) << 16;
        rotatesprite(pos.x, pos.y, 32768 - dword_A99AC, word_A99B0, word_A99B2, 0, 0, 10, 0, 0, xdim-1, ydim-1);
        break;
    case 2:
        if (dword_A99C4 == 1)
        {
            if ((rrdh_random()&63) > 32)
                word_A99B2--;
            else
                word_A99B2++;
        }
        else
        {
            if ((rrdh_random() & 127) == 48)
            {
                if ((int)totalclock - dword_A99BC > 240)
                    dword_A99A0 = 3;
            }
        }
        if (word_A99B2 < SPINNINGNUKEICON)
            word_A99B2 = SPINNINGNUKEICON + 15;
        if (word_A99B2 > SPINNINGNUKEICON + 15)
            word_A99B2 = SPINNINGNUKEICON;
        pos.x += dword_A99A4 << 16;
        pos.y += (240 - dword_A99A8) << 16;
        rotatesprite(pos.x, pos.y, 32768 - dword_A99AC, word_A99B0, word_A99B2, 0, 0, 10, 0, 0, xdim-1, ydim-1);
        if ((int)totalclock - dword_A99BC > 960)
            dword_A99A0 = 3;
        break;
    case 3:
        if (dword_A99A8 > 0)
        {
            if ((int)totalclock - dword_A99B4 > 2)
            {
                dword_A99B4 = (int)totalclock;
                dword_A99A8 -= 2;
            }
            pos.x += dword_A99A4 << 16;
            pos.y += (240 - dword_A99A8) << 16;
            rotatesprite(pos.x, pos.y, 32768 - dword_A99AC, word_A99B0, word_A99B2, 0, 0, 10, 0, 0, xdim-1, ydim-1);
        }
        else
        {
            dword_A99B8 = (int)totalclock;
            dword_A99A0 = 0;
        }
        break;
    }
    dword_A99C4 = 0;
}


static uint16_t g_oldSaveCnt;




/*
All MAKE_* macros are generally for the purpose of keeping state initialization
separate from actual data. Alternatively, they can serve to factor out repetitive
stuff and keep the important bits from getting lost to our eyes.

They serve as a stand-in for C++ default value constructors, since we're using C89.

Note that I prefer to include a space on the inside of the macro parentheses, since
they effectively stand in for curly braces as struct initializers.
*/


// common font types
// tilenums are set after namesdyn runs

//                                      emptychar x,y       between x,y         zoom                cursorLeft          cursorCenter        cursorScale          textflags
//                                      tilenum             shade_deselected    shade_disabled      pal                 pal_selected        pal_deselected       pal_disabled
MenuFont_t MF_Redfont =               { { 5<<16, 15<<16 },  { 0, 0 },           65536,              20<<16,             110<<16,            65536, 65536, 65536, TEXT_BIGALPHANUM | TEXT_UPPERCASE,
                                        -1,                 10,                 0,                  0,                  0,                  0,                   1,
                                        0,                  0,                  1 };
MenuFont_t MF_Bluefont =              { { 5<<16, 7<<16 },   { 0, 0 },           65536,              10<<16,             110<<16,            32768, 32768, 32768, 0,
                                        -1,                 10,                 0,                  0,                  10,                 10,                  16,
                                        0,                  0,                  16 };
MenuFont_t MF_Minifont =              { { 4<<16, 5<<16 },   { 1<<16, 1<<16 },   65536,              10<<16,             110<<16,            32768, 32768, 32768, 0,
                                        -1,                 10,                 0,                  0,                  2,                  2,                   0,
                                        0,                  0,                  16 };
static MenuFont_t MF_LoadSavefont =   { { 5<<16, 7<<16 },   { 0, 0 },           65536,              10<<16,             110<<16,            32768, 32768, 32768, 0,
                                        -1,                 10,                 0,                  0,                  10,                 10,                  16,
                                        0,                  0,                  16 };
static MenuFont_t MF_ReplayRedfont;
static MenuFont_t MF_ReplayBluefont;
// The option rows of DukeMatch and Survival Options, with a cursor that shows on their left. On DN64
// they use the white menu font (the small font's letters are blue there), at 5/8 size: "Friendly
// Fire Off" still fits beside the map's picture; elsewhere the Levels screen's text, a little
// smaller.
static MenuFont_t MF_LevelSetupRow;

static void Menu_UpdateReplayLevelFonts(void)
{
    if (REALITY)
    {
        MF_LevelSetupRow = MF_Redfont;
        MF_LevelSetupRow.zoom = 40960;
        MF_LevelSetupRow.pal = MF_LevelSetupRow.pal_selected = MF_LevelSetupRow.pal_deselected = 0;
        MF_LevelSetupRow.pal_selected_right = MF_LevelSetupRow.pal_deselected_right = 0;
    }
    else
    {
        MF_LevelSetupRow = MF_Bluefont;
        MF_LevelSetupRow.zoom = 58982;
    }
    MF_LevelSetupRow.cursorLeftPosition = 12<<16;
    MF_LevelSetupRow.cursorScale2 = 49152;

    MF_ReplayRedfont = MF_Redfont;
    MF_ReplayBluefont = MF_Redfont;

    MF_ReplayRedfont.pal = MF_ReplayRedfont.pal_selected = MF_ReplayRedfont.pal_deselected = 0;
    MF_ReplayRedfont.pal_selected_right = MF_ReplayRedfont.pal_deselected_right = 0;

    MF_ReplayBluefont.pal = MF_ReplayBluefont.pal_selected = MF_ReplayBluefont.pal_deselected = MF_Bluefont.pal;
    MF_ReplayBluefont.pal_selected_right = MF_ReplayBluefont.pal_deselected_right = MF_Bluefont.pal;
}


static MenuMenuFormat_t MMF_Top_Main =             { {  MENU_MARGIN_CENTER<<16, 55<<16, }, -(170<<16) };
static MenuMenuFormat_t MMF_Top_MainInGame =       { {  MENU_MARGIN_CENTER<<16, 48<<16, }, -(170<<16) };
static MenuMenuFormat_t MMF_Top_Episode =          { {  MENU_MARGIN_CENTER<<16, 48<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_NewGameMode =          { {  MENU_MARGIN_CENTER<<16, 71<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_Top_Skill =            { {  MENU_MARGIN_CENTER<<16, 58<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_Top_LevelReplay =      { {  MENU_MARGIN_CENTER<<16, 163<<16, }, 178<<16 };
static MenuMenuFormat_t MMF_Top_Options =          { {  MENU_MARGIN_CENTER<<16, 38<<16, }, -(190<<16) };
// DN64: Cooperative Players, Select Skill and Options centred on the nuke behind them, like Select Mode
// (MMF_NewGameMode, 4 rows from y 71: the list's middle at 111.5). Their rows are 22 apart like
// its (the menu font, 7 below each but the last), so 3 rows start at 82, 4 at 71 and 5 at 60.
static MenuMenuFormat_t MMF_CoopPlayersRT =        { {  MENU_MARGIN_CENTER<<16, 82<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_Top_SkillRT =          { {  MENU_MARGIN_CENTER<<16, 71<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_Top_OptionsRT =        { {  MENU_MARGIN_CENTER<<16, 60<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_LevelSetup =           { {  MENU_MARGIN_CENTER<<16, 40<<16, },    200<<16 };
static MenuMenuFormat_t MMF_Top_Joystick_Network = { {  MENU_MARGIN_CENTER<<16, 70<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_BigOptions =           { {    MENU_MARGIN_WIDE<<16, 38<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_SmallOptions =         { {    MENU_MARGIN_WIDE<<16, 37<<16, },    170<<16 };
static MenuMenuFormat_t MMF_Macros =               { {                  26<<16, 40<<16, },    160<<16 };
static MenuMenuFormat_t MMF_SmallOptionsNarrow  =  { { MENU_MARGIN_REGULAR<<16, 38<<16, }, -(190<<16) };
static MenuMenuFormat_t MMF_KeyboardSetupFuncs =   { {                  50<<16, 34<<16, },    151<<16 };
static MenuMenuFormat_t MMF_MouseJoySetupBtns =    { {                  76<<16, 34<<16, },    143<<16 };
static MenuMenuFormat_t MMF_FuncList =             { {                 100<<16, 51<<16, },    152<<16 };
static MenuMenuFormat_t MMF_ColorCorrect =         { { MENU_MARGIN_REGULAR<<16, 86<<16, },    190<<16 };
static MenuMenuFormat_t MMF_BigSliders =           { {    MENU_MARGIN_WIDE<<16, 37<<16, },    190<<16 };
static MenuMenuFormat_t MMF_LoadSave =             { {                 163<<16, 49<<16, },    145<<16 };
static MenuMenuFormat_t MMF_NetSetup =             { {                  36<<16, 38<<16, },    190<<16 };
static MenuMenuFormat_t MMF_FileSelectLeft =       { {                  40<<16, 45<<16, },    162<<16 };
static MenuMenuFormat_t MMF_FileSelectRight =      { {                 164<<16, 45<<16, },    162<<16 };
static MenuMenuFormat_t MMF_Top_MainDH =           { {  MENU_MARGIN_CENTER<<16, 72<<16, }, -(180<<16) };
static MenuMenuFormat_t MMF_Top_MainRT =           { {  MENU_MARGIN_CENTER<<16, 110<<16, }, -(180<<16) };

static MenuEntryFormat_t MEF_Null =             {     0,      0,          0 };
static MenuEntryFormat_t MEF_MainMenu =         { 4<<16,      0,          0 };
static MenuEntryFormat_t MEF_OptionsMenu =      { 7<<16,      0,          0 };
static MenuEntryFormat_t MEF_CenterMenu =       { 7<<16,      0,          0 };
static MenuEntryFormat_t MEF_LevelReplay =      { 4<<16,      0,          0 };
// DukeMatch and Survival Options: the map row, the rows beside the map's picture (the value only,
// its cursor to the left) and Start. Menu_PlaceLevelSetupRows sets the margins, the rows' indent and
// the menu's y.
static MenuEntryFormat_t MEF_LevelSetupMap =    {     0,      0,          0 };
static MenuEntryFormat_t MEF_LevelSetupRow =    {     0,      0,     30<<16 };
static MenuEntryFormat_t MEF_LevelSetupLastRow = {    0,      0,     30<<16 };
static MenuEntryFormat_t MEF_BigOptions_Apply = { 4<<16, 16<<16, -(260<<16) };
static MenuEntryFormat_t MEF_BigOptionsRt =     { 4<<16,      0, -(260<<16) };
static MenuEntryFormat_t MEF_BigOptionsRtSections = { 3<<16,      0, -(260<<16) };
#if defined USE_OPENGL || !defined EDUKE32_ANDROID_MENU
static MenuEntryFormat_t MEF_SmallOptions =     { 1<<16,      0, -(260<<16) };
#endif
static MenuEntryFormat_t MEF_BigCheats =        { 3<<16,      0, -(260<<16) };
static MenuEntryFormat_t MEF_Cheats =           { 2<<16,      0, -(260<<16) };
static MenuEntryFormat_t MEF_PlayerNarrow =     { 1<<16,      0,     90<<16 };
static MenuEntryFormat_t MEF_PlayerNarrowWide = { 1<<16,      0,    116<<16 };
static MenuEntryFormat_t MEF_Macros =           { 2<<16,     -1,    268<<16 };
static MenuEntryFormat_t MEF_VideoSetup =       { 4<<16,      0,    168<<16 };
static MenuEntryFormat_t MEF_VideoSetup_Apply = { 4<<16, 16<<16,    168<<16 };
static MenuEntryFormat_t MEF_KBFuncList =       { 3<<16,      0, -(225<<16) };
static MenuEntryFormat_t MEF_FuncList =         { 3<<16,      0, -(170<<16) };
static MenuEntryFormat_t MEF_ColorCorrect =     { 2<<16,      0, -(240<<16) };
static MenuEntryFormat_t MEF_BigSliders =       { 2<<16,      0, -(260<<16) };
static MenuEntryFormat_t MEF_LoadSave =         { 2<<16,     -1,    157<<16 };
static MenuEntryFormat_t MEF_NetSetup =         { 4<<16,      0,    112<<16 };
static MenuEntryFormat_t MEF_NetSetup_Confirm = { 4<<16, 16<<16,    112<<16 };

// common menu option sets
#define MAKE_MENUOPTIONSET(optionNames, optionValues, features) { optionNames, optionValues, &MMF_FuncList, &MEF_FuncList, &MF_Minifont, ARRAY_SIZE(optionNames), -1, 0, features }
#define MAKE_MENUOPTIONSETDYN(optionNames, optionValues, numOptions, features) { optionNames, optionValues, &MMF_FuncList, &MEF_FuncList, &MF_Minifont, numOptions, -1, 0, features }
#define MAKE_MENUOPTIONSETNULL { NULL, NULL, &MMF_FuncList, &MEF_FuncList, &MF_Minifont, 0, -1, 0, 0 }

static char const *MEOSN_OffOn[] = { "Off", "On", };
static MenuOptionSet_t MEOS_OffOn = MAKE_MENUOPTIONSET( MEOSN_OffOn, NULL, 0x3 );
static char const *MEOSN_OnOff[] = { "On", "Off", };
static MenuOptionSet_t MEOS_OnOff = MAKE_MENUOPTIONSET( MEOSN_OnOff, NULL, 0x3 );
static char const *MEOSN_NoYes[] = { "No", "Yes", };
static MenuOptionSet_t MEOS_NoYes = MAKE_MENUOPTIONSET( MEOSN_NoYes, NULL, 0x3 );
static char const *MEOSN_YesNo[] = { "Yes", "No", };
static MenuOptionSet_t MEOS_YesNo = MAKE_MENUOPTIONSET( MEOSN_YesNo, NULL, 0x3 );


static char MenuGameFuncs[NUMGAMEFUNCTIONS][MAXGAMEFUNCLEN];
static char const *MenuGameFuncNone = "  -None-";
static char const *MEOSN_Gamefuncs[NUMGAMEFUNCTIONS+1];
static int32_t MEOSV_Gamefuncs[NUMGAMEFUNCTIONS+1];
static MenuOptionSet_t MEOS_Gamefuncs = MAKE_MENUOPTIONSET( MEOSN_Gamefuncs, MEOSV_Gamefuncs, 0x1 );

static int g_lookAxis;
static int g_turnAxis;

/*
MenuEntry_t is passed in arrays of pointers so that the callback function
that is called when an entry is modified or activated can test equality of the current
entry pointer directly against the known ones, instead of relying on an ID number.

That way, individual menu entries can be ifdef'd out painlessly.
*/

static MenuLink_t MEO_NULL = { MENU_NULL, MA_None, };
static const char* MenuCustom = "Custom";

#define MAKE_MENUSTRING(...) { NULL, __VA_ARGS__, }
#define MAKE_MENUOPTION(...) { __VA_ARGS__, -1, }
#define MAKE_MENURANGE(...) { __VA_ARGS__, }
#define MAKE_MENUENTRY(...) { __VA_ARGS__, 0, 0, 0, }


#define MAKE_SPACER( EntryName, Height ) \
static MenuSpacer_t MEO_ ## EntryName = { Height };

MAKE_SPACER( Space2, 2<<16 ); // bigoptions
MAKE_SPACER( Space4, 4<<16 ); // usermap, smalloptions, anything else non-top
MAKE_SPACER( Space6, 6<<16 ); // videosetup
MAKE_SPACER( Space8, 8<<16 ); // colcorr, redslide

static MenuEntry_t ME_Space2_Redfont = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_Space2, Spacer );
static MenuEntry_t ME_Space4_Bluefont = MAKE_MENUENTRY( NULL, &MF_Bluefont, &MEF_Null, &MEO_Space4, Spacer );
#ifndef EDUKE32_SIMPLE_MENU
static MenuEntry_t ME_Space4_Redfont = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_Space4, Spacer );
static MenuEntry_t ME_Space8_Bluefont = MAKE_MENUENTRY( NULL, &MF_Bluefont, &MEF_Null, &MEO_Space8, Spacer );
#endif
static MenuEntry_t ME_Space6_Redfont = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_Space6, Spacer );
static MenuEntry_t ME_Space8_Redfont = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_Space8, Spacer );

#define MAKE_MENU_TOP_ENTRYLINK( Title, Format, EntryName, LinkID ) \
static MenuLink_t MEO_ ## EntryName = { LinkID, MA_Advance, };\
static MenuEntry_t ME_ ## EntryName = MAKE_MENUENTRY( Title, &MF_Redfont, &Format, &MEO_ ## EntryName, Link )

static char const s_NewGame[] = "New Game";
static char const s_SaveGame[] = "Save Game";
static char const s_LoadGame[] = "Load Game";
static char const s_Continue[] = "Continue";
static char const s_Options[] = "Options";
static char const s_Credits[] = "Credits";

MAKE_MENU_TOP_ENTRYLINK( s_NewGame, MEF_MainMenu, MAIN_NEWGAME, MENU_NEWGAMEMODE );
//#ifdef EDUKE32_SIMPLE_MENU
MAKE_MENU_TOP_ENTRYLINK( "Resume Game", MEF_MainMenu, MAIN_RESUMEGAME, MENU_CLOSE );
//#endif
MAKE_MENU_TOP_ENTRYLINK( s_NewGame, MEF_MainMenu, MAIN_NEWGAME_INGAME, MENU_NEWGAMEMODE );
static MenuLink_t MEO_MAIN_NEWGAME_NETWORK = { MENU_NETWORK, MA_Advance, };
MAKE_MENU_TOP_ENTRYLINK( s_SaveGame, MEF_MainMenu, MAIN_SAVEGAME, MENU_SAVE );
MAKE_MENU_TOP_ENTRYLINK( s_LoadGame, MEF_MainMenu, MAIN_LOADGAME, MENU_LOAD );
MAKE_MENU_TOP_ENTRYLINK( "Levels", MEF_MainMenu, MAIN_LEVELS, MENU_LEVELREPLAY );
MAKE_MENU_TOP_ENTRYLINK( s_Options, MEF_MainMenu, MAIN_OPTIONS, MENU_OPTIONS );
MAKE_MENU_TOP_ENTRYLINK("Help", MEF_MainMenu, MAIN_HELP, MENU_STORY);
#ifndef EDUKE32_SIMPLE_MENU
MAKE_MENU_TOP_ENTRYLINK( s_Credits, MEF_MainMenu, MAIN_CREDITS, MENU_CREDITS );
#endif
MAKE_MENU_TOP_ENTRYLINK( "End Game", MEF_MainMenu, MAIN_QUITTOTITLE, MENU_QUITTOTITLE );
MAKE_MENU_TOP_ENTRYLINK( "Quit", MEF_MainMenu, MAIN_QUIT, MENU_QUIT );
#ifndef EDUKE32_SIMPLE_MENU
MAKE_MENU_TOP_ENTRYLINK( "Quit Game", MEF_MainMenu, MAIN_QUITGAME, MENU_QUIT );
#endif

MAKE_MENU_TOP_ENTRYLINK( "Go Huntin'!", MEF_MainMenu, MAIN_DHHUNTING, MENU_DHHUNTING );
MAKE_MENU_TOP_ENTRYLINK( "Target Range", MEF_MainMenu, MAIN_DHTARGET, MENU_DHTARGET );
MAKE_MENU_TOP_ENTRYLINK( "Trophies", MEF_MainMenu, MAIN_DHTROPHIES, MENU_DHTROPHIES );

static MenuEntry_t *MEL_MAIN[] = {
    &ME_MAIN_NEWGAME,
    &ME_MAIN_LOADGAME,
    &ME_MAIN_OPTIONS,
    &ME_MAIN_HELP,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_MAIN_CREDITS,
#endif
    &ME_MAIN_QUIT,
};

static MenuEntry_t *MEL_MAIN_INGAME[] = {
    &ME_MAIN_LEVELS,
#ifdef EDUKE32_SIMPLE_MENU
    &ME_MAIN_RESUMEGAME,
#else
    &ME_MAIN_NEWGAME_INGAME,
#endif
    &ME_MAIN_SAVEGAME,
    &ME_MAIN_LOADGAME,
    &ME_MAIN_OPTIONS,
    &ME_MAIN_HELP,
    &ME_MAIN_QUITTOTITLE,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_MAIN_QUITGAME,
#endif
};

// Episode and Skill will be dynamically generated after CONs are parsed
static MenuLink_t MEO_NEWGAMEMODE_SINGLE = { MENU_SKILL, MA_Advance, };
static MenuEntry_t ME_NEWGAMEMODE_SINGLE = MAKE_MENUENTRY( "Single Player", &MF_Redfont, &MEF_CenterMenu, &MEO_NEWGAMEMODE_SINGLE, Link );
static MenuLink_t MEO_NEWGAMEMODE_DUKEMATCH = { MENU_DUKEMATCHSETUP, MA_Advance, };
static MenuEntry_t ME_NEWGAMEMODE_DUKEMATCH = MAKE_MENUENTRY( "Duke Match", &MF_Redfont, &MEF_CenterMenu, &MEO_NEWGAMEMODE_DUKEMATCH, Link );
static MenuLink_t MEO_NEWGAMEMODE_COOP = { MENU_COOPPLAYERS, MA_Advance, };
static MenuEntry_t ME_NEWGAMEMODE_COOP = MAKE_MENUENTRY( "Cooperative", &MF_Redfont, &MEF_CenterMenu, &MEO_NEWGAMEMODE_COOP, Link );
static MenuLink_t MEO_NEWGAMEMODE_SURVIVAL = { MENU_SURVIVALSETUP, MA_Advance, };
static MenuEntry_t ME_NEWGAMEMODE_SURVIVAL = MAKE_MENUENTRY( "Survival", &MF_Redfont, &MEF_CenterMenu, &MEO_NEWGAMEMODE_SURVIVAL, Link );
static MenuEntry_t *MEL_NEWGAMEMODE[] = {
    &ME_NEWGAMEMODE_SINGLE,
    &ME_NEWGAMEMODE_COOP,
    &ME_NEWGAMEMODE_DUKEMATCH,
    &ME_NEWGAMEMODE_SURVIVAL,
};

static MenuLink_t MEO_COOPPLAYERS = { MENU_SKILL, MA_Advance, };
static MenuEntry_t ME_COOPPLAYERS_2 = MAKE_MENUENTRY( "2 Players", &MF_Redfont, &MEF_CenterMenu, &MEO_COOPPLAYERS, Link );
static MenuEntry_t ME_COOPPLAYERS_3 = MAKE_MENUENTRY( "3 Players", &MF_Redfont, &MEF_CenterMenu, &MEO_COOPPLAYERS, Link );
static MenuEntry_t ME_COOPPLAYERS_4 = MAKE_MENUENTRY( "4 Players", &MF_Redfont, &MEF_CenterMenu, &MEO_COOPPLAYERS, Link );
static MenuEntry_t *MEL_COOPPLAYERS[] = {
    &ME_COOPPLAYERS_2,
    &ME_COOPPLAYERS_3,
    &ME_COOPPLAYERS_4,
};

static char const *MEOSN_DUKEMATCH_PLAYERS[] = { "1 Player", "2 Players", "3 Players", "4 Players" };
static char const *MEOSN_DUKEMATCH_BOTS[] = { "No Duke Bots", "1 Duke Bot", "2 Duke Bots", "3 Duke Bots", "4 Duke Bots", "5 Duke Bots", "6 Duke Bots", "7 Duke Bots", "8 Duke Bots", "9 Duke Bots", "10 Duke Bots" };
static char const *MEOSN_DUKEMATCH_TIMELIMIT[] = { "5 Minutes", "10 Minutes", "15 Minutes", "20 Minutes", "30 Minutes" };
static int32_t MEOSV_DUKEMATCH_TIMELIMIT[] = { 5, 10, 15, 20, 30 };
static char const *MEOSN_DUKEMATCH_FRAGLIMIT[] = { "10 Frags", "20 Frags", "30 Frags", "50 Frags", "100 Frags" };
static int32_t MEOSV_DUKEMATCH_FRAGLIMIT[] = { 10, 20, 30, 50, 100 };
static char const *MEOSN_DUKEMATCH_LIVES[] = { "1 Life", "3 Lives", "5 Lives", "10 Lives" };
static int32_t MEOSV_DUKEMATCH_LIVES[] = { 1, 3, 5, 10 };
static char const *MEOSN_DUKEMATCH_BOTSKILL[] = { "Piece Of Cake", "Let's Rock", "Come Get Some", "Damn I'm Good" };
static char const *MEOSN_DUKEMATCH_TYPE[] = { "Normal", "Time Limit", "Kill Count", "Survivor" };
// The last one, STARLIGHT MALL (level 34, the new episode's first map, from dn64newepisode.pk3), is an
// alpha: offered only when its map is there (Menu_Init), never picked by the rotation (dukematch.cpp).
static char const *MEOSN_DUKEMATCH_LEVELS[] = { "Stadium", "Castle Dukenstein", "Piracy", "Shaft", "Noctis Labyrinthus", "Hollywood Holocaust", "Gun Crazy", "Starlight Mall" };
static int32_t MEOSV_DUKEMATCH_LEVELS[] = { 27, 30, 31, 32, 33, 0, 1, 34 };
// Survival's maps: Duke Match's without Piracy, too awkward to move about in against waves of
// enemies, and without Shaft. (survival.cpp's s_survivalLevels is the same list.) The last one,
// STARLIGHT MALL, is offered only when its map is there (Menu_Init), as in Duke Match.
static char const *MEOSN_SURVIVAL_LEVELS[] = { "Stadium", "Castle Dukenstein", "Noctis Labyrinthus", "Hollywood Holocaust", "Gun Crazy", "Starlight Mall" };
static int32_t MEOSV_SURVIVAL_LEVELS[] = { 27, 30, 33, 0, 1, 34 };
static MenuOptionSet_t MEOS_DUKEMATCH_PLAYERS = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_PLAYERS, NULL, 0x2 );
static MenuOption_t MEO_DUKEMATCH_PLAYERS = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_PLAYERS, &g_redSplitPendingDukeMatchHumanPlayers );
static MenuEntry_t ME_DUKEMATCH_PLAYERS = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_PLAYERS, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_BOTS = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_BOTS, NULL, 0x2 );
static MenuOption_t MEO_DUKEMATCH_BOTS = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_BOTS, &g_redSplitPendingDukeMatchBots );
static MenuEntry_t ME_DUKEMATCH_BOTS = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_BOTS, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_BOTSKILL = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_BOTSKILL, NULL, 0x2 );
static MenuOption_t MEO_DUKEMATCH_BOTSKILL = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_BOTSKILL, &g_redSplitPendingDukeMatchBotSkill );
static MenuEntry_t ME_DUKEMATCH_BOTSKILL = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_BOTSKILL, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_TYPE = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_TYPE, NULL, 0x2 );
static MenuOption_t MEO_DUKEMATCH_TYPE = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_TYPE, &g_redSplitPendingDukeMatchType );
static MenuEntry_t ME_DUKEMATCH_TYPE = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_TYPE, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_TIMELIMIT = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_TIMELIMIT, MEOSV_DUKEMATCH_TIMELIMIT, 0x2 );
static MenuOption_t MEO_DUKEMATCH_TIMELIMIT = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_TIMELIMIT, &g_redSplitPendingDukeMatchTimeLimit );
static MenuEntry_t ME_DUKEMATCH_TIMELIMIT = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_TIMELIMIT, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_FRAGLIMIT = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_FRAGLIMIT, MEOSV_DUKEMATCH_FRAGLIMIT, 0x2 );
static MenuOption_t MEO_DUKEMATCH_FRAGLIMIT = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_FRAGLIMIT, &g_redSplitPendingDukeMatchFragLimit );
static MenuEntry_t ME_DUKEMATCH_FRAGLIMIT = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_FRAGLIMIT, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_LIVES = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_LIVES, MEOSV_DUKEMATCH_LIVES, 0x2 );
static MenuOption_t MEO_DUKEMATCH_LIVES = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_DUKEMATCH_LIVES, &g_redSplitPendingDukeMatchLives );
static MenuEntry_t ME_DUKEMATCH_LIVES = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_DUKEMATCH_LIVES, Option );
static MenuOptionSet_t MEOS_DUKEMATCH_LEVEL = MAKE_MENUOPTIONSETDYN( MEOSN_DUKEMATCH_LEVELS, MEOSV_DUKEMATCH_LEVELS, ARRAY_SIZE(MEOSV_DUKEMATCH_LEVELS) - 1, 0x2 );
static MenuOption_t MEO_DUKEMATCH_LEVEL = MAKE_MENUOPTION( &MF_ReplayBluefont, &MEOS_DUKEMATCH_LEVEL, &g_redSplitPendingDukeMatchLevel );
static MenuEntry_t ME_DUKEMATCH_LEVEL = MAKE_MENUENTRY( "", &MF_ReplayBluefont, &MEF_LevelSetupMap, &MEO_DUKEMATCH_LEVEL, Option );
static MenuEntry_t ME_DUKEMATCH_START = MAKE_MENUENTRY( "Start Match", &MF_ReplayBluefont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuOptionSet_t MEOS_SURVIVAL_PLAYERS = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_PLAYERS, NULL, 0x2 );
static MenuOption_t MEO_SURVIVAL_PLAYERS = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_SURVIVAL_PLAYERS, &g_survivalPendingPlayers );
static MenuEntry_t ME_SURVIVAL_PLAYERS = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_SURVIVAL_PLAYERS, Option );
static MenuOptionSet_t MEOS_SURVIVAL_LEVEL = MAKE_MENUOPTIONSETDYN( MEOSN_SURVIVAL_LEVELS, MEOSV_SURVIVAL_LEVELS, ARRAY_SIZE(MEOSV_SURVIVAL_LEVELS) - 1, 0x2 );
static MenuOption_t MEO_SURVIVAL_LEVEL = MAKE_MENUOPTION( &MF_ReplayBluefont, &MEOS_SURVIVAL_LEVEL, &g_survivalPendingLevel );
static MenuEntry_t ME_SURVIVAL_LEVEL = MAKE_MENUENTRY( "", &MF_ReplayBluefont, &MEF_LevelSetupMap, &MEO_SURVIVAL_LEVEL, Option );
static MenuOptionSet_t MEOS_SURVIVAL_DIFFICULTY = MAKE_MENUOPTIONSET( MEOSN_DUKEMATCH_BOTSKILL, NULL, 0x2 );
static MenuOption_t MEO_SURVIVAL_DIFFICULTY = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_SURVIVAL_DIFFICULTY, &g_survivalPendingDifficulty );
static MenuEntry_t ME_SURVIVAL_DIFFICULTY = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_SURVIVAL_DIFFICULTY, Option );
// Off unless the players turn it on here: team mates' shots do not hurt each other. Not saved in
// the config, and the co-op setting (ud.m_ffire) stays as it is.
static char const *MEOSN_SURVIVAL_FRIENDLYFIRE[] = { "Friendly Fire Off", "Friendly Fire On" };
static MenuOptionSet_t MEOS_SURVIVAL_FRIENDLYFIRE = MAKE_MENUOPTIONSET( MEOSN_SURVIVAL_FRIENDLYFIRE, NULL, 0x2 );
static MenuOption_t MEO_SURVIVAL_FRIENDLYFIRE = MAKE_MENUOPTION( &MF_LevelSetupRow, &MEOS_SURVIVAL_FRIENDLYFIRE, &g_survivalFriendlyFire );
static MenuEntry_t ME_SURVIVAL_FRIENDLYFIRE = MAKE_MENUENTRY( "", &MF_LevelSetupRow, &MEF_LevelSetupRow, &MEO_SURVIVAL_FRIENDLYFIRE, Option );
static MenuEntry_t ME_SURVIVAL_START = MAKE_MENUENTRY( "Start Survival", &MF_ReplayBluefont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t *MEL_SURVIVALSETUP[] = {
    &ME_SURVIVAL_LEVEL,
    &ME_SURVIVAL_PLAYERS,
    &ME_SURVIVAL_DIFFICULTY,
    &ME_SURVIVAL_FRIENDLYFIRE,
    &ME_SURVIVAL_START,
};

static MenuEntry_t *MEL_DUKEMATCHSETUP[] = {
    &ME_DUKEMATCH_LEVEL,
    &ME_DUKEMATCH_PLAYERS,
    &ME_DUKEMATCH_BOTS,
    &ME_DUKEMATCH_BOTSKILL,
    &ME_DUKEMATCH_TYPE,
    &ME_DUKEMATCH_TIMELIMIT,
    &ME_DUKEMATCH_FRAGLIMIT,
    &ME_DUKEMATCH_LIVES,
    &ME_DUKEMATCH_START,
};

static MenuLink_t MEO_EPISODE = { MENU_SKILL, MA_Advance, };
static MenuLink_t MEO_EPISODE_SHAREWARE = { MENU_BUYDUKE, MA_Advance, };
static MenuEntry_t ME_EPISODE_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_CenterMenu, &MEO_EPISODE, Link );
static MenuEntry_t ME_EPISODE[MAXVOLUMES];
static MenuLink_t MEO_EPISODE_USERMAP = { MENU_USERMAP, MA_Advance, };
static MenuEntry_t ME_EPISODE_USERMAP = MAKE_MENUENTRY( "User Map", &MF_Redfont, &MEF_CenterMenu, &MEO_EPISODE_USERMAP, Link );
static MenuEntry_t *MEL_EPISODE[MAXVOLUMES+2]; // +2 for spacer and User Map

static MenuEntry_t ME_SKILL_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t ME_SKILL[MAXSKILLS];
static MenuEntry_t *MEL_SKILL[MAXSKILLS];

static MenuLink_t MEO_REPLAY_LEVEL_GOTO = { MENU_LEVELREPLAYVERIFY, MA_Advance, };
static MenuEntry_t ME_REPLAY_LEVEL_GOTO = MAKE_MENUENTRY( "Go To Level", &MF_Redfont, &MEF_LevelReplay, &MEO_REPLAY_LEVEL_GOTO, Link );
static MenuEntry_t *MEL_REPLAY_LEVEL[] = {
    &ME_REPLAY_LEVEL_GOTO,
};

static char g_replayLevelNames[MAXVOLUMES * MAXLEVELS][96];
static int32_t g_replayLevelVolumes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelIndices[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelSecrets[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelMaxSecrets[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelBabes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelMaxBabes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelBestTimes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelNumbers[MAXVOLUMES * MAXLEVELS];  // "Level N" (the new episode's own count)
static int32_t g_replayLevelCount = 0;
static int32_t g_replayLevelSelectedIndex = 0;
static int32_t g_replayLevelSecretTotalCache[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelReached[MAXVOLUMES];
// DN64's new episode (levels 34-41, all in volume 0 like the ROM's) keeps its own furthest level:
// the campaign's Levels list (episodes 1-3) must not grow to level 34, and the new episode's list
// shows only its own levels.
static int32_t g_replayNewEpisodeReached = -1;

static int32_t Menu_IsNewEpisodeLevel(int32_t const volumeIndex, int32_t const levelIndex)
{
    return REALITY && volumeIndex == 0 && levelIndex >= RT_CUSTOMLEVEL_FIRST
           && levelIndex < RT_CUSTOMLEVEL_FIRST + RT_CUSTOMLEVEL_MAX;
}

static void Menu_NoteReplayLevelReached(int32_t const volumeIndex, int32_t const levelIndex)
{
    if (Menu_IsNewEpisodeLevel(volumeIndex, levelIndex))
        g_replayNewEpisodeReached = max<int32_t>(g_replayNewEpisodeReached, levelIndex);
    else
        g_replayLevelReached[volumeIndex] = max<int32_t>(g_replayLevelReached[volumeIndex], levelIndex);
}
static int32_t g_replayLevelPlayed[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCompleted[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCampaignSecrets[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCampaignMaxSecrets[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCampaignBabes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCampaignMaxBabes[MAXVOLUMES * MAXLEVELS];
static int32_t g_replayLevelCampaignBestTimes[MAXVOLUMES * MAXLEVELS];

#ifdef EDUKE32_SIMPLE_MENU
static MenuLink_t MEO_GAMESETUP_SAVESETUP = { MENU_SAVESETUP, MA_Advance, };
static MenuEntry_t ME_GAMESETUP_SAVESETUP = MAKE_MENUENTRY( "Save setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_SAVESETUP, Link );
#endif

#if defined STARTUP_SETUP_WINDOW && !defined EDUKE32_SIMPLE_MENU
static MenuOption_t MEO_GAMESETUP_STARTWIN = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.setup.forcesetup );
static MenuEntry_t ME_GAMESETUP_STARTWIN = MAKE_MENUENTRY( "Startup window:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_STARTWIN, Option );
#endif

static char const *MEOSN_GAMESETUP_AIM_AUTO[] = { "Never", "Always", "Hitscan only",
#ifdef EDUKE32_ANDROID_MENU
"Extra wide"
#endif
};
static int32_t MEOSV_GAMESETUP_AIM_AUTO[] = { 0, 1, 2,
#ifdef EDUKE32_ANDROID_MENU
3,
#endif
};

static MenuOption_t MEO_GAMESETUP_FRIENDLYFIRE = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.m_ffire );
static MenuEntry_t ME_GAMESETUP_FRIENDLYFIRE = MAKE_MENUENTRY( "Friendly fire:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_FRIENDLYFIRE, Option );

static MenuOptionSet_t MEOS_GAMESETUP_AIM_AUTO = MAKE_MENUOPTIONSET( MEOSN_GAMESETUP_AIM_AUTO, MEOSV_GAMESETUP_AIM_AUTO, 0x2 );
static MenuOption_t MEO_GAMESETUP_AIM_AUTO = MAKE_MENUOPTION( &MF_Redfont, &MEOS_GAMESETUP_AIM_AUTO, &ud.config.AutoAim );
static MenuEntry_t ME_GAMESETUP_AIM_AUTO = MAKE_MENUENTRY( "Auto aim:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_AIM_AUTO, Option );

static char const *MEOSN_GAMESETUP_AIM_AUTO_DN64[] = { "Never", "Always", "Hitscan only", "Max" };
static int32_t MEOSV_GAMESETUP_AIM_AUTO_DN64[] = { 0, 1, 2, 4 };

static MenuOptionSet_t MEOS_GAMESETUP_AIM_AUTO_DN64 = MAKE_MENUOPTIONSET( MEOSN_GAMESETUP_AIM_AUTO_DN64, MEOSV_GAMESETUP_AIM_AUTO_DN64, 0x2 );
static MenuOption_t MEO_GAMESETUP_AIM_AUTO_DN64 = MAKE_MENUOPTION( &MF_Redfont, &MEOS_GAMESETUP_AIM_AUTO_DN64, &ud.config.AutoAim );
static MenuEntry_t ME_GAMESETUP_AIM_AUTO_DN64 = MAKE_MENUENTRY( "Auto aim:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_AIM_AUTO_DN64, Option );

static char const *MEOSN_GAMESETUP_WEAPSWITCH_PICKUP[] = { "Never", "If new", "By rating", };
static MenuOptionSet_t MEOS_GAMESETUP_WEAPSWITCH_PICKUP = MAKE_MENUOPTIONSET( MEOSN_GAMESETUP_WEAPSWITCH_PICKUP, NULL, 0x2 );
static MenuOption_t MEO_GAMESETUP_WEAPSWITCH_PICKUP = MAKE_MENUOPTION( &MF_Redfont, &MEOS_GAMESETUP_WEAPSWITCH_PICKUP, NULL );
static MenuEntry_t ME_GAMESETUP_WEAPSWITCH_PICKUP = MAKE_MENUENTRY( "Equip pickups:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_WEAPSWITCH_PICKUP, Option );
static char const *MEOSN_PLAYER_WEAPSWITCH_PICKUP[] = { "Never", "If new" };
static MenuOptionSet_t MEOS_PLAYER_WEAPSWITCH_PICKUP = MAKE_MENUOPTIONSET( MEOSN_PLAYER_WEAPSWITCH_PICKUP, NULL, 0x2 );
static MenuOption_t MEO_PLAYER_WEAPSWITCH_PICKUP = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_PLAYER_WEAPSWITCH_PICKUP, NULL );
static MenuEntry_t ME_PLAYER_WEAPSWITCH_PICKUP = MAKE_MENUENTRY( "Equip pickups", &MF_Bluefont, &MEF_PlayerNarrowWide, &MEO_PLAYER_WEAPSWITCH_PICKUP, Option );
static MenuOption_t MEO_PLAYER_AUTORUN = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_OffOn, NULL );
static MenuEntry_t ME_PLAYER_AUTORUN = MAKE_MENUENTRY( "Auto run", &MF_Bluefont, &MEF_PlayerNarrowWide, &MEO_PLAYER_AUTORUN, Option );

static char const *MEOSN_DemoRec[] = { "Off", "Running", };
static MenuOptionSet_t MEOS_DemoRec = MAKE_MENUOPTIONSET( MEOSN_DemoRec, NULL, 0x3 );
static MenuOption_t MEO_GAMESETUP_DEMOREC = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.m_recstat );
static MenuEntry_t ME_GAMESETUP_DEMOREC = MAKE_MENUENTRY( "Record demo:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_DEMOREC, Option );

#ifdef REDNUKEM_DESKTOP_WIN32
static MenuOption_t MEO_GAMESETUP_UPDATES = MAKE_MENUOPTION( &MF_Redfont, &MEOS_NoYes, &ud.config.CheckForUpdates );
static MenuEntry_t ME_GAMESETUP_UPDATES = MAKE_MENUENTRY( "Online updates:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_UPDATES, Option );
static MenuLink_t MEO_GAMESETUP_CHECKUPDATES = { MENU_UPDATECHECK, MA_None, };
static MenuEntry_t ME_GAMESETUP_CHECKUPDATES = MAKE_MENUENTRY( "Check updates", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_CHECKUPDATES, Link );
static MenuSpacer_t MEO_GAMESETUP_UPDATESTATUSSPACE = { 8 };
static MenuEntry_t ME_GAMESETUP_UPDATESTATUSSPACE = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_GAMESETUP_UPDATESTATUSSPACE, Spacer );
static MenuLink_t MEO_GAMESETUP_INSTALLUPDATE = { MENU_UPDATECHECK, MA_None, };
static MenuEntry_t ME_GAMESETUP_INSTALLUPDATE = MAKE_MENUENTRY( "Install update", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_INSTALLUPDATE, Link );
#endif

static MenuOption_t MEO_ADULTMODE = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &ud.lockout);
static MenuEntry_t ME_ADULTMODE = MAKE_MENUENTRY( "Parental lock:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_ADULTMODE, Option );
// static MenuLink_t MEO_ADULTMODE_PASSWORD = { MENU_ADULTPASSWORD, MA_None, };
// static MenuEntry_t ME_ADULTMODE_PASSWORD = MAKE_MENUENTRY( "Enter Password", &MF_Redfont, &, &MEO_ADULTMODE_PASSWORD, Link );

#ifdef EDUKE32_ANDROID_MENU
static MenuOption_t MEO_GAMESETUP_CROUCHLOCK = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &droidinput.toggleCrouch);
static MenuEntry_t ME_GAMESETUP_CROUCHLOCK = MAKE_MENUENTRY("Crouch lock:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_CROUCHLOCK, Option);

static MenuOption_t MEO_GAMESETUP_QUICKSWITCH = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &droidinput.quickSelectWeapon);
static MenuEntry_t ME_GAMESETUP_QUICKSWITCH = MAKE_MENUENTRY("Quick weapon switch:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_QUICKSWITCH, Option);
#endif

#if defined(EDUKE32_ANDROID_MENU) || !defined(EDUKE32_SIMPLE_MENU)
static MenuLink_t MEO_GAMESETUP_CHEATS = { MENU_CHEATS, MA_Advance, };
static MenuEntry_t ME_GAMESETUP_CHEATS = MAKE_MENUENTRY( "Cheats", &MF_Redfont, &MEF_BigOptionsRt, &MEO_GAMESETUP_CHEATS, Link );

static MenuEntry_t *MEL_GAMESETUP[] = {
    &ME_GAMESETUP_FRIENDLYFIRE,
#if defined STARTUP_SETUP_WINDOW && !defined EDUKE32_SIMPLE_MENU
    &ME_GAMESETUP_STARTWIN,
#endif
    &ME_GAMESETUP_AIM_AUTO,
    //&ME_GAMESETUP_WEAPSWITCH_PICKUP,
#ifdef EDUKE32_ANDROID_MENU
    &ME_GAMESETUP_QUICKSWITCH,
    &ME_GAMESETUP_CROUCHLOCK,
#ifdef REDNUKEM_DESKTOP_WIN32
    //&ME_GAMESETUP_UPDATES,
#endif
#endif
    &ME_GAMESETUP_CHEATS,
#ifdef REDNUKEM_DESKTOP_WIN32
    &ME_Space8_Redfont,
    &ME_GAMESETUP_CHECKUPDATES,
    &ME_GAMESETUP_UPDATESTATUSSPACE,
    &ME_GAMESETUP_INSTALLUPDATE,
#endif
};
#endif

#ifndef EDUKE32_SIMPLE_MENU
MAKE_MENU_TOP_ENTRYLINK( "Game Setup", MEF_OptionsMenu, OPTIONS_GAMESETUP, MENU_GAMESETUP );
#endif
MAKE_MENU_TOP_ENTRYLINK( "Sound Setup", MEF_OptionsMenu, OPTIONS_SOUNDSETUP, MENU_SOUND );
MAKE_MENU_TOP_ENTRYLINK( "Display Setup", MEF_OptionsMenu, OPTIONS_DISPLAYSETUP, MENU_DISPLAYSETUP );
MAKE_MENU_TOP_ENTRYLINK( "Player Setup", MEF_OptionsMenu, OPTIONS_PLAYERSETUP, MENU_PLAYER );
#ifndef EDUKE32_ANDROID_MENU
MAKE_MENU_TOP_ENTRYLINK( "Control Setup", MEF_OptionsMenu, OPTIONS_CONTROLS, MENU_CONTROLS );

MAKE_MENU_TOP_ENTRYLINK( "Mouse / Keyboard", MEF_BigOptionsRtSections, OPTIONS_KEYBOARDSETUP, MENU_KEYBOARDSETUP );
MAKE_MENU_TOP_ENTRYLINK( "Mouse Setup", MEF_BigOptionsRtSections, OPTIONS_MOUSESETUP, MENU_MOUSESETUP );
#endif
MAKE_MENU_TOP_ENTRYLINK( "Controller Setup", MEF_BigOptionsRtSections, OPTIONS_JOYSTICKSETUP, MENU_JOYSTICKSETUP );
MAKE_MENU_TOP_ENTRYLINK( "Player Input", MEF_BigOptionsRtSections, OPTIONS_PLAYERINPUT, MENU_PLAYERINPUT );
#ifdef EDUKE32_ANDROID_MENU
MAKE_MENU_TOP_ENTRYLINK( "Touch Setup", MEF_BigOptionsRtSections, OPTIONS_TOUCHSETUP, MENU_TOUCHSETUP );
#endif
#ifdef EDUKE32_SIMPLE_MENU
MAKE_MENU_TOP_ENTRYLINK("Cheats", MEF_OptionsMenu, OPTIONS_CHEATS, MENU_CHEATS);
#endif

static int32_t newresolution, newrendermode, newfullscreen, newvsync, newborderless;

enum resflags_t {
    RES_FS  = 0x1,
    RES_WIN = 0x2,
};

#define MAXRESOLUTIONSTRINGLENGTH 19

typedef struct resolution_t {
    int32_t xdim, ydim;
    int32_t flags;
    int32_t bppmax;
    char name[MAXRESOLUTIONSTRINGLENGTH];
} resolution_t;

resolution_t resolution[MAXVALIDMODES];

static char const *MEOSN_VIDEOSETUP_RESOLUTION[MAXVALIDMODES];
static MenuOptionSet_t MEOS_VIDEOSETUP_RESOLUTION = MAKE_MENUOPTIONSETDYN( MEOSN_VIDEOSETUP_RESOLUTION, NULL, 0, 0x0 );
static MenuOption_t MEO_VIDEOSETUP_RESOLUTION = MAKE_MENUOPTION( &MF_Redfont, &MEOS_VIDEOSETUP_RESOLUTION, &newresolution );
static MenuEntry_t ME_VIDEOSETUP_RESOLUTION = MAKE_MENUENTRY( "Resolution:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_RESOLUTION, Option );

#ifdef USE_OPENGL
#ifdef POLYMER
static char const *MEOSN_VIDEOSETUP_RENDERER[] = { "Classic", "Polymost", "Polymer", };
static int32_t MEOSV_VIDEOSETUP_RENDERER[] = { REND_CLASSIC, REND_POLYMOST, REND_POLYMER, };
#else
static char const *MEOSN_VIDEOSETUP_RENDERER[] = { "Classic", "OpenGL", };
static int32_t MEOSV_VIDEOSETUP_RENDERER[] = { REND_CLASSIC, REND_POLYMOST, };
#endif

static MenuOptionSet_t MEOS_VIDEOSETUP_RENDERER = MAKE_MENUOPTIONSET( MEOSN_VIDEOSETUP_RENDERER, MEOSV_VIDEOSETUP_RENDERER, 0x2 );

static MenuOption_t MEO_VIDEOSETUP_RENDERER = MAKE_MENUOPTION( &MF_Redfont, &MEOS_VIDEOSETUP_RENDERER, &newrendermode );
static MenuEntry_t ME_VIDEOSETUP_RENDERER = MAKE_MENUENTRY( "Renderer:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_RENDERER, Option );
#endif

static MenuOption_t MEO_VIDEOSETUP_FULLSCREEN = MAKE_MENUOPTION( &MF_Redfont, &MEOS_YesNo, &newfullscreen );
static MenuEntry_t ME_VIDEOSETUP_FULLSCREEN = MAKE_MENUENTRY( "Windowed:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_FULLSCREEN, Option );

static char const *MEOSN_VIDEOSETUP_BORDERLESS [] = { "No", "Yes", "Auto", };
static int32_t MEOSV_VIDEOSETUP_BORDERLESS [] = { 0, 1, 2, };
static MenuOptionSet_t MEOS_VIDEOSETUP_BORDERLESS = MAKE_MENUOPTIONSET(MEOSN_VIDEOSETUP_BORDERLESS, MEOSV_VIDEOSETUP_BORDERLESS, 0x2);
static MenuOption_t MEO_VIDEOSETUP_BORDERLESS = MAKE_MENUOPTION(&MF_Redfont, &MEOS_VIDEOSETUP_BORDERLESS, &newborderless);
static MenuEntry_t ME_VIDEOSETUP_BORDERLESS = MAKE_MENUENTRY("Borderless:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_BORDERLESS, Option);

static char const *MEOSN_VIDEOSETUP_VSYNC[] = { "Adaptive", "Off", "On",
#if defined REDNUKEM_DESKTOP_WIN32 && SDL_MAJOR_VERSION == 2
                                                "KMT",
#endif
};

static int32_t MEOSV_VIDEOSETUP_VSYNC[] = { -1, 0, 1,
#if defined REDNUKEM_DESKTOP_WIN32 && SDL_MAJOR_VERSION == 2
                                             2,
#endif
};

static MenuOptionSet_t MEOS_VIDEOSETUP_VSYNC = MAKE_MENUOPTIONSET(MEOSN_VIDEOSETUP_VSYNC, MEOSV_VIDEOSETUP_VSYNC, 0x2);
static MenuOption_t MEO_VIDEOSETUP_VSYNC = MAKE_MENUOPTION(&MF_Redfont, &MEOS_VIDEOSETUP_VSYNC, &newvsync);
static MenuEntry_t ME_VIDEOSETUP_VSYNC = MAKE_MENUENTRY("VSync:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_VSYNC, Option);



static char const *MEOSN_VIDEOSETUP_FRAMELIMIT [] = { "Auto", "None", "30 fps", "60 fps", "75 fps", "100 fps", "120 fps", "144 fps", "165 fps", "240 fps" };
static int32_t MEOSV_VIDEOSETUP_FRAMELIMIT [] = { -1, 0, 30, 60, 75, 100, 120, 144, 165, 240 };
static MenuOptionSet_t MEOS_VIDEOSETUP_FRAMELIMIT = MAKE_MENUOPTIONSET(MEOSN_VIDEOSETUP_FRAMELIMIT, MEOSV_VIDEOSETUP_FRAMELIMIT, 0x0);
static MenuOption_t MEO_VIDEOSETUP_FRAMELIMIT= MAKE_MENUOPTION(&MF_Redfont, &MEOS_VIDEOSETUP_FRAMELIMIT, &r_maxfps);
static MenuEntry_t ME_VIDEOSETUP_FRAMELIMIT = MAKE_MENUENTRY("Framerate limit:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_FRAMELIMIT, Option);

// static MenuRangeInt32_t MEO_VIDEOSETUP_FRAMELIMITOFFSET = MAKE_MENURANGE( &r_maxfpsoffset, &MF_Redfont, -10, 10, 0, 21, 1 );
// static MenuEntry_t ME_VIDEOSETUP_FRAMELIMITOFFSET = MAKE_MENUENTRY( "FPS offset:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_VIDEOSETUP_FRAMELIMITOFFSET, RangeInt32 );

static MenuEntry_t ME_VIDEOSETUP_APPLY = MAKE_MENUENTRY( "Apply Changes", &MF_Redfont, &MEF_BigOptions_Apply, &MEO_NULL, Link );


static MenuLink_t MEO_DISPLAYSETUP_COLORCORR = { MENU_COLCORR, MA_Advance, };
static MenuEntry_t ME_DISPLAYSETUP_COLORCORR = MAKE_MENUENTRY( "Color Correction", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_COLORCORR, Link );


static char const *MEOSN_DISPLAYSETUP_UPSCALING[] = { "None", "2x", "4x" };
static int32_t MEOSV_DISPLAYSETUP_UPSCALING[] = { 1, 2, 4  };
static MenuOptionSet_t MEOS_DISPLAYSETUP_UPSCALING = MAKE_MENUOPTIONSET( MEOSN_DISPLAYSETUP_UPSCALING, MEOSV_DISPLAYSETUP_UPSCALING, 0x0 );
static MenuOption_t MEO_DISPLAYSETUP_UPSCALING = MAKE_MENUOPTION( &MF_Redfont, &MEOS_DISPLAYSETUP_UPSCALING, &ud.detail );
static MenuEntry_t ME_DISPLAYSETUP_UPSCALING = MAKE_MENUENTRY( "Upscaling:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_UPSCALING, Option );


#ifndef EDUKE32_ANDROID_MENU
static MenuOption_t MEO_DISPLAYSETUP_ASPECTRATIO = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &r_usenewaspect);
static MenuEntry_t ME_DISPLAYSETUP_ASPECTRATIO = MAKE_MENUENTRY( "Widescreen:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_ASPECTRATIO, Option );
#endif


static MenuRangeInt32_t MEO_DISPLAYSETUP_FOV = MAKE_MENURANGE( &ud.fov, &MF_Redfont, 70, 120, 0, 11, 1 );
static MenuEntry_t ME_DISPLAYSETUP_FOV = MAKE_MENUENTRY( "FOV:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_FOV, RangeInt32 );

// 2-player split: one view above the other, or side by side.
static char const *MEOSN_SPLIT2P[] = { "Horizontal", "Vertical", };
static MenuOptionSet_t MEOS_SPLIT2P = MAKE_MENUOPTIONSET( MEOSN_SPLIT2P, NULL, 0x3 );
static MenuOption_t MEO_DISPLAYSETUP_SPLIT2P = MAKE_MENUOPTION( &MF_Redfont, &MEOS_SPLIT2P, &g_redSplitTwoPlayerLayout );
static MenuEntry_t ME_DISPLAYSETUP_SPLIT2P = MAKE_MENUENTRY( "2P Split:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_SPLIT2P, Option );


#ifdef USE_OPENGL
# if !(defined EDUKE32_STANDALONE) || defined POLYMER
//POGOTODO: allow filtering again in standalone once indexed colour textures support filtering
static char const *MEOSN_DISPLAYSETUP_TEXFILTER[] = { "Classic", "Filtered" };
static int32_t MEOSV_DISPLAYSETUP_TEXFILTER[] = { TEXFILTER_OFF, TEXFILTER_ON };
static MenuOptionSet_t MEOS_DISPLAYSETUP_TEXFILTER = MAKE_MENUOPTIONSET( MEOSN_DISPLAYSETUP_TEXFILTER, MEOSV_DISPLAYSETUP_TEXFILTER, 0x2 );
static MenuOption_t MEO_DISPLAYSETUP_TEXFILTER = MAKE_MENUOPTION( &MF_Redfont, &MEOS_DISPLAYSETUP_TEXFILTER, &gltexfiltermode );
static MenuEntry_t ME_DISPLAYSETUP_TEXFILTER = MAKE_MENUENTRY( "Texture Mode:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_TEXFILTER, Option );

static char const *MEOSN_DISPLAYSETUP_ANISOTROPY[] = { "Max", "None", "2x", "4x", "8x", "16x", };
static int32_t MEOSV_DISPLAYSETUP_ANISOTROPY[] = { 0, 1, 2, 4, 8, 16, };
static MenuOptionSet_t MEOS_DISPLAYSETUP_ANISOTROPY = MAKE_MENUOPTIONSET( MEOSN_DISPLAYSETUP_ANISOTROPY, MEOSV_DISPLAYSETUP_ANISOTROPY, 0x0 );
static MenuOption_t MEO_DISPLAYSETUP_ANISOTROPY = MAKE_MENUOPTION(&MF_Redfont, &MEOS_DISPLAYSETUP_ANISOTROPY, &glanisotropy);
static MenuEntry_t ME_DISPLAYSETUP_ANISOTROPY = MAKE_MENUENTRY( "Anisotropy:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_ANISOTROPY, Option );
# endif

# ifdef EDUKE32_ANDROID_MENU
static MenuOption_t MEO_DISPLAYSETUP_HIDEDPAD = MAKE_MENUOPTION(&MF_Redfont, &MEOS_NoYes, &droidinput.hideStick);
static MenuEntry_t ME_DISPLAYSETUP_HIDEDPAD = MAKE_MENUENTRY("Hide touch D-pad:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_HIDEDPAD, Option);

static MenuRangeFloat_t MEO_DISPLAYSETUP_TOUCHALPHA = MAKE_MENURANGE(&droidinput.gameControlsAlpha, &MF_Redfont, 0, 1, 0, 16, 2);
static MenuEntry_t ME_DISPLAYSETUP_TOUCHALPHA = MAKE_MENUENTRY("UI opacity:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_TOUCHALPHA, RangeFloat);
# endif

#endif

static char const s_Scale[] = "Scale:";

static MenuOption_t MEO_SCREENSETUP_CROSSHAIR = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &ud.crosshair);
static MenuEntry_t ME_SCREENSETUP_CROSSHAIR = MAKE_MENUENTRY( "Crosshair:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SCREENSETUP_CROSSHAIR, Option );
static MenuRangeInt32_t MEO_SCREENSETUP_CROSSHAIRSIZE = MAKE_MENURANGE( &ud.crosshairscale, &MF_Redfont, 25, 100, 0, 16, 2 );
static MenuEntry_t ME_SCREENSETUP_CROSSHAIRSIZE = MAKE_MENUENTRY( s_Scale, &MF_Redfont, &MEF_BigOptions_Apply, &MEO_SCREENSETUP_CROSSHAIRSIZE, RangeInt32 );

static int32_t vpsize;
static MenuRangeInt32_t MEO_SCREENSETUP_SCREENSIZE = MAKE_MENURANGE( &vpsize, &MF_Redfont, 0, 0, 0, 1, EnforceIntervals );
static MenuEntry_t ME_SCREENSETUP_SCREENSIZE = MAKE_MENUENTRY( "Status bar:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SCREENSETUP_SCREENSIZE, RangeInt32 );
static MenuRangeInt32_t MEO_SCREENSETUP_TEXTSIZE = MAKE_MENURANGE( &ud.textscale, &MF_Redfont, 100, 400, 0, 16, 2 );
static MenuEntry_t ME_SCREENSETUP_TEXTSIZE = MAKE_MENUENTRY( s_Scale, &MF_Redfont, &MEF_BigOptions_Apply, &MEO_SCREENSETUP_TEXTSIZE, RangeInt32 );
static MenuOption_t MEO_SCREENSETUP_LEVELSTATS = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &ud.levelstats);
static MenuEntry_t ME_SCREENSETUP_LEVELSTATS = MAKE_MENUENTRY( "Level stats:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SCREENSETUP_LEVELSTATS, Option );


static MenuOption_t MEO_SCREENSETUP_SHOWPICKUPMESSAGES = MAKE_MENUOPTION(&MF_Redfont, &MEOS_OffOn, &ud.fta_on);
static MenuEntry_t ME_SCREENSETUP_SHOWPICKUPMESSAGES = MAKE_MENUENTRY( "Game messages:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SCREENSETUP_SHOWPICKUPMESSAGES, Option );



#ifdef EDUKE32_ANDROID_MENU
static char const *MEOSN_SCREENSETUP_STATUSBARONTOP[] = { "Bottom", "Top" };
static int32_t MEOSV_SCREENSETUP_STATUSBARONTOP[] = { 0, 1 };
static MenuOptionSet_t MEOS_SCREENSETUP_STATUSBARONTOP = MAKE_MENUOPTIONSET( MEOSN_SCREENSETUP_STATUSBARONTOP, MEOSV_SCREENSETUP_STATUSBARONTOP, 0x2 );
static MenuOption_t MEO_SCREENSETUP_STATUSBARONTOP = MAKE_MENUOPTION(&MF_Redfont, &MEOS_SCREENSETUP_STATUSBARONTOP, &ud.hudontop);
static MenuEntry_t ME_SCREENSETUP_STATUSBARONTOP = MAKE_MENUENTRY( "Status bar:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SCREENSETUP_STATUSBARONTOP, Option );
#endif

static MenuRangeInt32_t MEO_SCREENSETUP_SBARSIZE = MAKE_MENURANGE( &ud.statusbarscale, &MF_Redfont, 36, 100, 0, 17, 2 );
static MenuEntry_t ME_SCREENSETUP_SBARSIZE = MAKE_MENUENTRY( s_Scale, &MF_Redfont, &MEF_BigOptions_Apply, &MEO_SCREENSETUP_SBARSIZE, RangeInt32 );


static MenuLink_t MEO_DISPLAYSETUP_SCREENSETUP = { MENU_SCREENSETUP, MA_Advance, };
static MenuEntry_t ME_DISPLAYSETUP_SCREENSETUP = MAKE_MENUENTRY( "HUD setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_SCREENSETUP, Link );


#ifndef EDUKE32_SIMPLE_MENU
#ifdef USE_OPENGL
static MenuLink_t MEO_DISPLAYSETUP_ADVANCED_GL_POLYMOST = { MENU_POLYMOST, MA_Advance, };
static MenuEntry_t ME_DISPLAYSETUP_ADVANCED_GL_POLYMOST = MAKE_MENUENTRY( "Polymost setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_ADVANCED_GL_POLYMOST, Link );

#ifdef POLYMER
static MenuLink_t MEO_DISPLAYSETUP_ADVANCED_GL_POLYMER = { MENU_POLYMER, MA_Advance, };
static MenuEntry_t ME_DISPLAYSETUP_ADVANCED_GL_POLYMER = MAKE_MENUENTRY("Polymer setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_ADVANCED_GL_POLYMER, Link);
#endif
#endif
#endif

#ifndef EDUKE32_ANDROID_MENU
static MenuLink_t MEO_DISPLAYSETUP_VIDEOSETUP = { MENU_VIDEOSETUP, MA_Advance, };
static MenuEntry_t ME_DISPLAYSETUP_VIDEOSETUP = MAKE_MENUENTRY( "Video mode", &MF_Redfont, &MEF_BigOptionsRt, &MEO_DISPLAYSETUP_VIDEOSETUP, Link );
#endif


static MenuLink_t MEO_ENTERCHEAT = { MENU_CHEATENTRY, MA_None, };
static MenuEntry_t ME_ENTERCHEAT = MAKE_MENUENTRY( "Enter Cheat Code", &MF_Redfont, &MEF_BigCheats, &MEO_ENTERCHEAT, Link );

static MenuLink_t MEO_CHEAT_WARP = { MENU_CHEAT_WARP, MA_None, };
static MenuLink_t MEO_CHEAT_SKILL = { MENU_CHEAT_SKILL, MA_None, };
// KEEPINSYNC game.h: enum CheatCodeFunctions
// KEEPINSYNC game.c: uint8_t CheatFunctionIDs[]
#define MAKE_MENUCHEAT( Name ) MAKE_MENUENTRY( Name, &MF_Bluefont, &MEF_Cheats, &MEO_NULL, Link )
static MenuEntry_t ME_CheatCodes[] = {
    MAKE_MENUCHEAT( "Toggle Cashman" ),
    MAKE_MENUCHEAT( "Toggle God Mode" ),
    MAKE_MENUCHEAT( "Give Everything" ),
    MAKE_MENUCHEAT( "Give Weapons" ),
    MAKE_MENUCHEAT( "Give All Items" ),
    MAKE_MENUCHEAT( "Give Inventory" ),
    MAKE_MENUCHEAT( "Give Keys" ),
    MAKE_MENUCHEAT( "Toggle Hyper" ),
    MAKE_MENUCHEAT( "Toggle 3rd-Person View" ),
    MAKE_MENUCHEAT( "Toggle Show All Map" ),
    MAKE_MENUCHEAT( "Toggle All Locks" ),
    MAKE_MENUCHEAT( "Toggle Clipping" ),
    MAKE_MENUENTRY( "Level Warp", &MF_Bluefont, &MEF_Cheats, &MEO_CHEAT_WARP, Link ),
    MAKE_MENUENTRY( "Change Skill", &MF_Bluefont, &MEF_Cheats, &MEO_CHEAT_SKILL, Link ),
    MAKE_MENUCHEAT( "Toggle Monsters" ),
    MAKE_MENUCHEAT( "Toggle Framerate Display" ),
    MAKE_MENUCHEAT( NULL ),
    MAKE_MENUCHEAT( NULL ),
    MAKE_MENUCHEAT( NULL ),
    MAKE_MENUCHEAT( "Toggle Coordinate Display" ),
    MAKE_MENUCHEAT( "Toggle Debug Data Dump" ),
};

static MenuEntry_t *MEL_OPTIONS[] = {
#ifndef EDUKE32_SIMPLE_MENU
    &ME_OPTIONS_GAMESETUP,
#endif
    &ME_OPTIONS_DISPLAYSETUP,
    &ME_OPTIONS_SOUNDSETUP,
#ifndef EDUKE32_ANDROID_MENU
#ifndef EDUKE32_SIMPLE_MENU
    &ME_OPTIONS_PLAYERSETUP,
#endif
    &ME_OPTIONS_CONTROLS,
#else
    &ME_OPTIONS_TOUCHSETUP,
#endif
#ifdef EDUKE32_SIMPLE_MENU
    &ME_GAMESETUP_SAVESETUP,
    &ME_OPTIONS_CHEATS
#endif
};

static MenuEntry_t *MEL_CONTROLS[] = {
#ifndef EDUKE32_ANDROID_MENU
    &ME_OPTIONS_PLAYERINPUT,
    &ME_OPTIONS_KEYBOARDSETUP,
    &ME_OPTIONS_JOYSTICKSETUP,
#else
    &ME_OPTIONS_TOUCHSETUP
#endif
};

static char const *MEOSN_PLAYERINPUT_SOURCE[] = { "None", "KB/Mouse", "Pad 1", "Pad 2", "Pad 3", "Pad 4", "Pad 5" };
static int32_t MEOSV_PLAYERINPUT_SOURCE[] = { RN_SPLIT_INPUT_NONE, RN_SPLIT_INPUT_KBM, RN_SPLIT_INPUT_PAD1, RN_SPLIT_INPUT_PAD2, RN_SPLIT_INPUT_PAD3, RN_SPLIT_INPUT_PAD4, RN_SPLIT_INPUT_PAD5 };
static MenuOptionSet_t MEOS_PLAYERINPUT_SOURCE = MAKE_MENUOPTIONSET(MEOSN_PLAYERINPUT_SOURCE, MEOSV_PLAYERINPUT_SOURCE, 0x2);
static MenuOption_t MEO_PLAYERINPUT_P1 = MAKE_MENUOPTION(&MF_Redfont, &MEOS_PLAYERINPUT_SOURCE, &g_redSplitSavedPlayerInput[0]);
static MenuOption_t MEO_PLAYERINPUT_P2 = MAKE_MENUOPTION(&MF_Redfont, &MEOS_PLAYERINPUT_SOURCE, &g_redSplitSavedPlayerInput[1]);
static MenuOption_t MEO_PLAYERINPUT_P3 = MAKE_MENUOPTION(&MF_Redfont, &MEOS_PLAYERINPUT_SOURCE, &g_redSplitSavedPlayerInput[2]);
static MenuOption_t MEO_PLAYERINPUT_P4 = MAKE_MENUOPTION(&MF_Redfont, &MEOS_PLAYERINPUT_SOURCE, &g_redSplitSavedPlayerInput[3]);
static MenuEntry_t ME_PLAYERINPUT_P1 = MAKE_MENUENTRY("Player 1:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_PLAYERINPUT_P1, Option);
static MenuEntry_t ME_PLAYERINPUT_P2 = MAKE_MENUENTRY("Player 2:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_PLAYERINPUT_P2, Option);
static MenuEntry_t ME_PLAYERINPUT_P3 = MAKE_MENUENTRY("Player 3:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_PLAYERINPUT_P3, Option);
static MenuEntry_t ME_PLAYERINPUT_P4 = MAKE_MENUENTRY("Player 4:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_PLAYERINPUT_P4, Option);
static MenuEntry_t ME_PLAYERINPUT_JOIN2 = MAKE_MENUENTRY("Join Player 2", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_JOIN3 = MAKE_MENUENTRY("Join Player 3", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_JOIN4 = MAKE_MENUENTRY("Join Player 4", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_DISCONNECT1 = MAKE_MENUENTRY("Disconnect Player 1", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_DISCONNECT2 = MAKE_MENUENTRY("Disconnect Player 2", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_DISCONNECT3 = MAKE_MENUENTRY("Disconnect Player 3", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t ME_PLAYERINPUT_DISCONNECT4 = MAKE_MENUENTRY("Disconnect Player 4", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link);
static MenuEntry_t *MEL_PLAYERINPUT[] = {
    &ME_PLAYERINPUT_P1,
    &ME_PLAYERINPUT_P2,
    &ME_PLAYERINPUT_P3,
    &ME_PLAYERINPUT_P4,
    &ME_Space6_Redfont,
    &ME_PLAYERINPUT_JOIN2,
    &ME_PLAYERINPUT_JOIN3,
    &ME_PLAYERINPUT_JOIN4,
    &ME_PLAYERINPUT_DISCONNECT1,
    &ME_PLAYERINPUT_DISCONNECT2,
    &ME_PLAYERINPUT_DISCONNECT3,
    &ME_PLAYERINPUT_DISCONNECT4,
};

static MenuEntry_t *RedSplit_PlayerInputRow(int32_t const playerNum)
{
    static MenuEntry_t * const rows[] = { &ME_PLAYERINPUT_P1, &ME_PLAYERINPUT_P2, &ME_PLAYERINPUT_P3, &ME_PLAYERINPUT_P4 };
    return rows[clamp<int32_t>(playerNum, 0, (int32_t)ARRAY_SIZE(rows) - 1)];
}

static int32_t RedSplit_IsPlayerInputDisconnectRow(MenuEntry_t const * const entry)
{
    return entry == &ME_PLAYERINPUT_DISCONNECT1 || entry == &ME_PLAYERINPUT_DISCONNECT2 || entry == &ME_PLAYERINPUT_DISCONNECT3
           || entry == &ME_PLAYERINPUT_DISCONNECT4;
}

static int32_t RedSplit_PlayerInputEntryToPlayer(MenuEntry_t const * const entry)
{
    if (entry == &ME_PLAYERINPUT_P1)
        return 0;
    if (entry == &ME_PLAYERINPUT_P2)
        return 1;
    if (entry == &ME_PLAYERINPUT_P3)
        return 2;
    if (entry == &ME_PLAYERINPUT_P4)
        return 3;

    return -1;
}

static MenuEntry_t *MEL_CHEATS[ARRAY_SIZE(ME_CheatCodes)+1] = {
    &ME_ENTERCHEAT,
};

static MenuEntry_t *MEL_VIDEOSETUP[] = {
    &ME_VIDEOSETUP_RESOLUTION,
#ifdef USE_OPENGL
    &ME_VIDEOSETUP_RENDERER,
#endif
    &ME_VIDEOSETUP_FULLSCREEN,
    &ME_VIDEOSETUP_VSYNC,
    &ME_VIDEOSETUP_FRAMELIMIT,
    &ME_Space6_Redfont,
    &ME_VIDEOSETUP_APPLY,
};
static MenuEntry_t *MEL_DISPLAYSETUP[] = {
    &ME_DISPLAYSETUP_SCREENSETUP,
    &ME_DISPLAYSETUP_COLORCORR,
#ifndef EDUKE32_ANDROID_MENU
    &ME_DISPLAYSETUP_VIDEOSETUP,
    &ME_DISPLAYSETUP_ASPECTRATIO,
    &ME_DISPLAYSETUP_FOV,
#endif
    &ME_DISPLAYSETUP_UPSCALING,
};

#ifdef USE_OPENGL
static MenuEntry_t *MEL_DISPLAYSETUP_GL[] = {
    &ME_DISPLAYSETUP_SCREENSETUP,
    &ME_DISPLAYSETUP_COLORCORR,
#ifndef EDUKE32_ANDROID_MENU
    &ME_DISPLAYSETUP_VIDEOSETUP,
    &ME_DISPLAYSETUP_ASPECTRATIO,
    &ME_DISPLAYSETUP_FOV,
#endif
#ifdef TEXFILTER_MENU_OPTIONS
    &ME_DISPLAYSETUP_TEXFILTER,
#endif
#ifdef EDUKE32_ANDROID_MENU
    &ME_DISPLAYSETUP_HIDEDPAD,
    &ME_DISPLAYSETUP_TOUCHALPHA,
#else
#ifdef TEXFILTER_MENU_OPTIONS
    &ME_DISPLAYSETUP_ANISOTROPY,
#endif
# ifdef EDUKE32_SIMPLE_MENU
    &ME_DISPLAYSETUP_PALETTEEMULATION,
# else
    &ME_DISPLAYSETUP_ADVANCED_GL_POLYMOST,
# endif
#endif
};

static MenuEntry_t *MEL_DISPLAYSETUP_RT[] = {
    &ME_DISPLAYSETUP_SCREENSETUP,
    &ME_DISPLAYSETUP_COLORCORR,
    &ME_DISPLAYSETUP_VIDEOSETUP,
    &ME_DISPLAYSETUP_ASPECTRATIO,
    &ME_DISPLAYSETUP_FOV,
    &ME_DISPLAYSETUP_TEXFILTER,
    &ME_DISPLAYSETUP_ANISOTROPY,
    &ME_DISPLAYSETUP_SPLIT2P,
};

#ifdef POLYMER
static MenuEntry_t *MEL_DISPLAYSETUP_GL_POLYMER[] = {
    &ME_DISPLAYSETUP_SCREENSETUP,
    &ME_DISPLAYSETUP_COLORCORR,
#ifndef EDUKE32_ANDROID_MENU
    &ME_DISPLAYSETUP_VIDEOSETUP,
    &ME_DISPLAYSETUP_FOV,
#endif
#ifdef TEXFILTER_MENU_OPTIONS
    &ME_DISPLAYSETUP_TEXFILTER,
    &ME_DISPLAYSETUP_ANISOTROPY,
#endif
#ifndef EDUKE32_SIMPLE_MENU
    &ME_DISPLAYSETUP_ADVANCED_GL_POLYMER,
#endif
};

#endif
#endif



static char const *MenuKeyNone = "  -";
static char const *MEOSN_Keys[NUMKEYS];

static MenuCustom2Col_t MEO_KEYBOARDSETUPFUNCS_TEMPLATE = { { NULL, NULL, }, MEOSN_Keys, &MF_Minifont, NUMKEYS, 54<<16, 0 };
static MenuCustom2Col_t MEO_KEYBOARDSETUPFUNCS[NUMGAMEFUNCTIONS];
static MenuEntry_t ME_KEYBOARDSETUPFUNCS_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Minifont, &MEF_KBFuncList, &MEO_KEYBOARDSETUPFUNCS_TEMPLATE, Custom2Col );
static MenuEntry_t ME_KEYBOARDSETUPFUNCS[NUMGAMEFUNCTIONS];
static MenuEntry_t *MEL_KEYBOARDSETUPFUNCS[NUMGAMEFUNCTIONS];

static MenuLink_t MEO_KEYBOARDSETUP_KEYS = { MENU_KEYBOARDKEYS, MA_Advance, };
static MenuEntry_t ME_KEYBOARDSETUP_KEYS = MAKE_MENUENTRY( "Keyboard Setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_KEYBOARDSETUP_KEYS, Link );
static MenuLink_t MEO_KEYBOARDSETUP_MOUSE = { MENU_MOUSESETUP, MA_Advance, };
static MenuEntry_t ME_KEYBOARDSETUP_MOUSE = MAKE_MENUENTRY( "Mouse Setup", &MF_Redfont, &MEF_BigOptionsRt, &MEO_KEYBOARDSETUP_MOUSE, Link );
static MenuEntry_t ME_KEYBOARDSETUP_RESET = MAKE_MENUENTRY( "Reset To Defaults", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link );
static MenuEntry_t ME_KEYBOARDSETUP_RESETCLASSIC = MAKE_MENUENTRY( "Reset To Classic", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );


// There is no better way to do this than manually.

#define MENUMOUSEFUNCTIONS 12

static char const *MenuMouseNames[MENUMOUSEFUNCTIONS] = {
    "Button 1",
    "Double Button 1",
    "Button 2",
    "Double Button 2",
    "Button 3",
    "Double Button 3",

    "Wheel Up",
    "Wheel Down",

    "Button 4",
    "Double Button 4",
    "Button 5",
    "Double Button 5",
};
static int32_t MenuMouseDataIndex[MENUMOUSEFUNCTIONS][2] = {
    { 0, 0, },
    { 0, 1, },
    { 1, 0, },
    { 1, 1, },
    { 2, 0, },
    { 2, 1, },

    // note the mouse wheel
    { 4, 0, },
    { 5, 0, },

    { 3, 0, },
    { 3, 1, },
    { 6, 0, },
    { 6, 1, },
};

static MenuOption_t MEO_MOUSEJOYSETUPBTNS_TEMPLATE = MAKE_MENUOPTION( &MF_Minifont, &MEOS_Gamefuncs, NULL );
static MenuOption_t MEO_MOUSESETUPBTNS[MENUMOUSEFUNCTIONS];
static MenuEntry_t ME_MOUSEJOYSETUPBTNS_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Minifont, &MEF_FuncList, NULL, Option );
static MenuEntry_t ME_MOUSESETUPBTNS[MENUMOUSEFUNCTIONS];
static MenuEntry_t *MEL_MOUSESETUPBTNS[MENUMOUSEFUNCTIONS];

static MenuLink_t MEO_MOUSESETUP_BTNS = { MENU_MOUSEBTNS, MA_Advance, };
static MenuEntry_t ME_MOUSESETUP_BTNS = MAKE_MENUENTRY( "Button assignment", &MF_Redfont, &MEF_BigOptionsRt, &MEO_MOUSESETUP_BTNS, Link );
static MenuRangeFloat_t MEO_MOUSESETUP_SENSITIVITY = MAKE_MENURANGE( &CONTROL_MouseSensitivity, &MF_Redfont, .1f, 50.f, 50.f, 100, 1 );
static MenuEntry_t ME_MOUSESETUP_SENSITIVITY = MAKE_MENUENTRY( "Sens.:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_MOUSESETUP_SENSITIVITY, RangeFloat );

#ifndef EDUKE32_SIMPLE_MENU
static char const *MEOSN_MOUSESETUP_AIM_TYPE [] = { "Toggle", "Hold" };
static MenuOptionSet_t MEOS_MOUSESETUP_AIM_TYPE = MAKE_MENUOPTIONSET(MEOSN_MOUSESETUP_AIM_TYPE, NULL, 0x2);
static MenuOption_t MEO_MOUSESETUP_MOUSEAIMINGTYPE = MAKE_MENUOPTION(&MF_Redfont, &MEOS_MOUSESETUP_AIM_TYPE, &ud.mouseaiming);
static MenuEntry_t ME_MOUSESETUP_MOUSEAIMINGTYPE = MAKE_MENUENTRY("Aiming type:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_MOUSESETUP_MOUSEAIMINGTYPE, Option);
static MenuOption_t MEO_MOUSESETUP_MOUSEAIMING = MAKE_MENUOPTION( &MF_Redfont, &MEOS_NoYes, &g_myAimMode );
static MenuEntry_t ME_MOUSESETUP_MOUSEAIMING = MAKE_MENUENTRY( "Vertical aiming:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_MOUSESETUP_MOUSEAIMING, Option );
#endif
static MenuOption_t MEO_MOUSESETUP_INVERT = MAKE_MENUOPTION( &MF_Redfont, &MEOS_YesNo, &ud.mouseflip );
static MenuEntry_t ME_MOUSESETUP_INVERT = MAKE_MENUENTRY( "Invert aiming:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_MOUSESETUP_INVERT, Option );

static MenuRangeFloat_t MEO_MOUSESETUP_XSENSITIVITY = MAKE_MENURANGE( &CONTROL_MouseAxesSensitivity[0], &MF_Redfont, 0.f, 50.f, 50.f, 101, DisplayTypeInteger|EnforceIntervals );
static MenuEntry_t ME_MOUSESETUP_HORIZONTALSENSITIVITY = MAKE_MENUENTRY( "X sens.:", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_MOUSESETUP_XSENSITIVITY, RangeFloat );

static MenuRangeFloat_t MEO_MOUSESETUP_YSENSITIVITY = MAKE_MENURANGE( &CONTROL_MouseAxesSensitivity[1], &MF_Redfont, 0.f, 50.f, 50.f, 101, DisplayTypeInteger|EnforceIntervals );
static MenuEntry_t ME_MOUSESETUP_VERTICALSENSITIVITY = MAKE_MENUENTRY( "Y sens.:", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_MOUSESETUP_YSENSITIVITY, RangeFloat );

static MenuEntry_t *MEL_MOUSESETUP[] = {
    &ME_MOUSESETUP_BTNS,
    &ME_MOUSESETUP_SENSITIVITY,
    &ME_MOUSESETUP_HORIZONTALSENSITIVITY,
    &ME_MOUSESETUP_VERTICALSENSITIVITY,
    &ME_Space2_Redfont,
#ifdef EDUKE32_SIMPLE_MENU
    &ME_GAMESETUP_AIM_AUTO,
#endif
    &ME_MOUSESETUP_INVERT,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_MOUSESETUP_MOUSEAIMINGTYPE,
    &ME_MOUSESETUP_MOUSEAIMING,
#endif
};

#ifdef EDUKE32_ANDROID_MENU
static MenuRangeFloat_t MEO_TOUCHSETUP_SENSITIVITY_MOVE = MAKE_MENURANGE(&droidinput.forward_sens, &MF_Redfont, 1.f, 9.f, 0.f, 17, 1 + EnforceIntervals);
static MenuEntry_t ME_TOUCHSETUP_SENSITIVITY_MOVE = MAKE_MENUENTRY("Running:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_TOUCHSETUP_SENSITIVITY_MOVE, RangeFloat);

static MenuRangeFloat_t MEO_TOUCHSETUP_SENSITIVITY_STRAFE = MAKE_MENURANGE(&droidinput.strafe_sens, &MF_Redfont, 1.f, 9.f, 0.f, 17, 1 + EnforceIntervals);
static MenuEntry_t ME_TOUCHSETUP_SENSITIVITY_STRAFE = MAKE_MENUENTRY("Strafing:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_TOUCHSETUP_SENSITIVITY_STRAFE, RangeFloat);

static MenuRangeFloat_t MEO_TOUCHSETUP_SENSITIVITY_LOOK = MAKE_MENURANGE(&droidinput.pitch_sens, &MF_Redfont, 1.f, 9.f, 0.f, 17, 1 + EnforceIntervals);
static MenuEntry_t ME_TOUCHSETUP_SENSITIVITY_LOOK = MAKE_MENUENTRY("Looking:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_TOUCHSETUP_SENSITIVITY_LOOK, RangeFloat);

static MenuRangeFloat_t MEO_TOUCHSETUP_SENSITIVITY_TURN = MAKE_MENURANGE(&droidinput.yaw_sens, &MF_Redfont, 1.f, 9.f, 0.f, 17, 1 + EnforceIntervals);
static MenuEntry_t ME_TOUCHSETUP_SENSITIVITY_TURN = MAKE_MENUENTRY("Turning:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_TOUCHSETUP_SENSITIVITY_TURN, RangeFloat);

static MenuOption_t MEO_TOUCHSETUP_INVERT = MAKE_MENUOPTION(&MF_Redfont, &MEOS_NoYes, &droidinput.invertLook);
static MenuEntry_t ME_TOUCHSETUP_INVERT = MAKE_MENUENTRY("Invert look:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_TOUCHSETUP_INVERT, Option);

MAKE_MENU_TOP_ENTRYLINK("Sensitivity", MEF_CenterMenu, TOUCHSENS, MENU_TOUCHSENS);
MAKE_MENU_TOP_ENTRYLINK("Button Setup", MEF_CenterMenu, TOUCHBUTTONS, MENU_TOUCHBUTTONS);

static MenuEntry_t *MEL_TOUCHSETUP [] = {
    &ME_TOUCHSENS,
    &ME_TOUCHBUTTONS,
};

static MenuEntry_t *MEL_TOUCHSENS [] = {
    &ME_TOUCHSETUP_SENSITIVITY_MOVE,
    &ME_TOUCHSETUP_SENSITIVITY_STRAFE,
    &ME_TOUCHSETUP_SENSITIVITY_LOOK,
    &ME_TOUCHSETUP_SENSITIVITY_TURN,
    &ME_Space2_Redfont,
    &ME_TOUCHSETUP_INVERT,
};
#endif

static MenuOption_t MEO_JOYSTICK_ENABLE = MAKE_MENUOPTION( &MF_Redfont, &MEOS_NoYes, &ud.setup.usejoystick );
static MenuEntry_t ME_JOYSTICK_ENABLE = MAKE_MENUENTRY( "Use Controller:", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_JOYSTICK_ENABLE, Option );

MAKE_MENU_TOP_ENTRYLINK( "Button Assignment", MEF_BigOptionsRtSections, JOYSTICK_EDITBUTTONS, MENU_JOYSTICKBTNS );
MAKE_MENU_TOP_ENTRYLINK( "Advanced", MEF_BigOptionsRtSections, JOYSTICK_ADV, MENU_JOYSTICKADV );

static int32_t g_redSplitControllerSetupPlayer = 0;
static char const *MEOSN_CONTROLLER_PLAYER_SELECTOR[] = { "Player 1", "Player 2", "Player 3", "Player 4" };
static MenuOptionSet_t MEOS_CONTROLLER_PLAYER_SELECTOR = MAKE_MENUOPTIONSET( MEOSN_CONTROLLER_PLAYER_SELECTOR, NULL, 0x2 );
static MenuOption_t MEO_CONTROLLER_PLAYER_SELECTOR = MAKE_MENUOPTION( &MF_Redfont, &MEOS_CONTROLLER_PLAYER_SELECTOR, &g_redSplitControllerSetupPlayer );
static MenuEntry_t ME_CONTROLLER_PLAYER_SELECTOR = MAKE_MENUENTRY( "Player:", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_CONTROLLER_PLAYER_SELECTOR, Option );

static MenuRangeInt32_t MEO_JOYSTICK_LOOKXSCALE = MAKE_MENURANGE( NULL, &MF_Redfont, 0, 131072, 131072, 101, 2 | EnforceIntervals );
static MenuEntry_t ME_JOYSTICK_LOOKXSCALE = MAKE_MENUENTRY( "X axis sens.:", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICK_LOOKXSCALE, RangeInt32 );

static MenuRangeInt32_t MEO_JOYSTICK_LOOKYSCALE = MAKE_MENURANGE( NULL, &MF_Redfont, 0, 131072, 131072, 101, 2 | EnforceIntervals );
static MenuEntry_t ME_JOYSTICK_LOOKYSCALE = MAKE_MENUENTRY( "Y axis sens.:", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICK_LOOKYSCALE, RangeInt32 );

static MenuOption_t MEO_JOYSTICK_LOOKINVERT = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, NULL );
static MenuEntry_t ME_JOYSTICK_LOOKINVERT = MAKE_MENUENTRY( "Invert aiming:", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICK_LOOKINVERT, Option );

static MenuLink_t MEO_JOYSTICK_DEFAULTS = { MENU_JOYDEFAULTVERIFY, MA_None, };
static MenuEntry_t ME_JOYSTICK_DEFAULTS = MAKE_MENUENTRY( "Reset To Defaults", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_JOYSTICK_DEFAULTS, Link );

static MenuEntry_t *MEL_JOYSTICKSETUP[] = {
    &ME_CONTROLLER_PLAYER_SELECTOR,
    &ME_JOYSTICK_LOOKXSCALE,
    &ME_JOYSTICK_LOOKYSCALE,
    &ME_JOYSTICK_LOOKINVERT,
    &ME_JOYSTICK_EDITBUTTONS,
    &ME_Space6_Redfont,
    &ME_JOYSTICK_ADV,
    &ME_Space6_Redfont,
    &ME_JOYSTICK_DEFAULTS,
};

MAKE_MENU_TOP_ENTRYLINK( "Edit Axes and Triggers", MEF_BigOptionsRtSections, JOYSTICK_EDITAXES, MENU_JOYSTICKAXES );

static MenuRangeInt32_t MEO_JOYSTICK_WEIGHTED_AIMING = MAKE_MENURANGE(&ud.config.JoystickAimWeight , &MF_Bluefont, 0, 8, 0, 9, 0 );
static MenuEntry_t ME_JOYSTICK_WEIGHTED_AIMING = MAKE_MENUENTRY( "Weighted aiming:", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICK_WEIGHTED_AIMING, RangeInt32 );

static MenuRangeInt32_t MEO_JOYSTICK_VIEW_CENTERING = MAKE_MENURANGE(&ud.config.JoystickViewCentering , &MF_Bluefont, 0, 8, 0, 5, 0 );
static MenuEntry_t ME_JOYSTICK_VIEW_CENTERING = MAKE_MENUENTRY( "View centering:", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICK_VIEW_CENTERING, RangeInt32 );

static MenuOption_t MEO_JOYSTICK_AIM_ASSIST = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.config.JoystickAimAssist );
static MenuEntry_t ME_JOYSTICK_AIM_ASSIST = MAKE_MENUENTRY( "Aim assist:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_JOYSTICK_AIM_ASSIST, Option );

static MenuEntry_t *MEL_JOYSTICKADV[] = {
    &ME_CONTROLLER_PLAYER_SELECTOR,
    &ME_JOYSTICK_WEIGHTED_AIMING,
    &ME_JOYSTICK_VIEW_CENTERING,
    &ME_JOYSTICK_AIM_ASSIST,
    &ME_JOYSTICK_EDITAXES,
};
#define MAXJOYBUTTONSTRINGLENGTH 32

static char MenuJoystickNames[MAXJOYBUTTONSANDHATS][MAXJOYBUTTONSTRINGLENGTH];

static MenuOption_t MEO_JOYSTICKBTNS[MAXJOYBUTTONSANDHATS];
static MenuEntry_t ME_JOYSTICKBTNS[MAXJOYBUTTONSANDHATS];
static MenuEntry_t *MEL_JOYSTICKBTNS[MAXJOYBUTTONSANDHATS];

static MenuLink_t MEO_JOYSTICKAXES = { MENU_JOYSTICKAXIS, MA_Advance, };
static MenuEntry_t ME_JOYSTICKAXES_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXES, Link );
static MenuEntry_t ME_JOYSTICKAXES[MAXJOYAXES];
static char MenuJoystickAxes[MAXJOYAXES][MAXJOYBUTTONSTRINGLENGTH];

static MenuEntry_t *MEL_JOYSTICKAXES[MAXJOYAXES];

static const char *MenuJoystickHatDirections[] = { "Up", "Right", "Down", "Left", };

static char const *MEOSN_JOYSTICKAXIS_ANALOG[] = { MenuGameFuncNone, "Turning Left/Right", "Strafing", "Looking Up/Down", "Moving Forward/Back", };
static int32_t MEOSV_JOYSTICKAXIS_ANALOG[] = { -1, analog_turning, analog_strafing, analog_lookingupanddown, analog_moving, };
static MenuOptionSet_t MEOS_JOYSTICKAXIS_ANALOG = MAKE_MENUOPTIONSET( MEOSN_JOYSTICKAXIS_ANALOG, MEOSV_JOYSTICKAXIS_ANALOG, 0x0 );
static MenuOption_t MEO_JOYSTICKAXIS_ANALOG = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_JOYSTICKAXIS_ANALOG, NULL );
static MenuEntry_t ME_JOYSTICKAXIS_ANALOG = MAKE_MENUENTRY( "Input", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_ANALOG, Option );
static MenuRangeInt32_t MEO_JOYSTICKAXIS_SCALE = MAKE_MENURANGE( NULL, &MF_Bluefont, 0, 131072, 131072, 101, 2 | EnforceIntervals );
static MenuEntry_t ME_JOYSTICKAXIS_SCALE = MAKE_MENUENTRY( "Sensitivity", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_SCALE, RangeInt32 );
static MenuOption_t MEO_JOYSTICKAXIS_INVERT = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, NULL );
static MenuEntry_t ME_JOYSTICKAXIS_INVERT = MAKE_MENUENTRY( "Invert", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_INVERT, Option );
static MenuRangeInt32_t MEO_JOYSTICKAXIS_DEAD = MAKE_MENURANGE( NULL, &MF_Bluefont, 0, 4000, 0, 21, EnforceIntervals );
static MenuEntry_t ME_JOYSTICKAXIS_DEAD = MAKE_MENUENTRY( "Dead Zone", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_DEAD, RangeInt32 );
static MenuRangeInt32_t MEO_JOYSTICKAXIS_SATU = MAKE_MENURANGE( NULL, &MF_Bluefont, 6000, 10000, 0, 21, EnforceIntervals );
static MenuEntry_t ME_JOYSTICKAXIS_SATU = MAKE_MENUENTRY( "Saturation", &MF_Redfont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_SATU, RangeInt32 );

static MenuOption_t MEO_JOYSTICKAXIS_DIGITALNEGATIVE = MAKE_MENUOPTION( &MF_Minifont, &MEOS_Gamefuncs, NULL );
static MenuEntry_t ME_JOYSTICKAXIS_DIGITALNEGATIVE = MAKE_MENUENTRY( "Digital -", &MF_Bluefont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_DIGITALNEGATIVE, Option );
static MenuOption_t MEO_JOYSTICKAXIS_DIGITALPOSITIVE = MAKE_MENUOPTION( &MF_Minifont, &MEOS_Gamefuncs, NULL );
static MenuEntry_t ME_JOYSTICKAXIS_DIGITALPOSITIVE = MAKE_MENUENTRY( "Digital +", &MF_Bluefont, &MEF_BigSliders, &MEO_JOYSTICKAXIS_DIGITALPOSITIVE, Option );

static MenuEntry_t *MEL_JOYSTICKAXIS[] = {
    &ME_JOYSTICKAXIS_ANALOG,
    &ME_JOYSTICKAXIS_SCALE,
    &ME_JOYSTICKAXIS_INVERT,
    &ME_JOYSTICKAXIS_DEAD,
    &ME_JOYSTICKAXIS_SATU,
    &ME_Space8_Redfont,
    &ME_JOYSTICKAXIS_DIGITALNEGATIVE,
    &ME_JOYSTICKAXIS_DIGITALPOSITIVE,
};

static MenuEntry_t *MEL_INTERNAL_JOYSTICKAXIS_DIGITAL[] = {
    &ME_JOYSTICKAXIS_DIGITALNEGATIVE,
    &ME_JOYSTICKAXIS_DIGITALPOSITIVE,
};

#ifdef USE_OPENGL
static MenuOption_t MEO_RENDERERSETUP_HIGHTILE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NoYes, &usehightile );
static MenuEntry_t ME_RENDERERSETUP_HIGHTILE = MAKE_MENUENTRY( "True color textures:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_HIGHTILE, Option );

static char const *MEOSN_RENDERERSETUP_TEXQUALITY [] = { "Full", "Half", "Barf", };
static MenuOptionSet_t MEOS_RENDERERSETUP_TEXQUALITY = MAKE_MENUOPTIONSET(MEOSN_RENDERERSETUP_TEXQUALITY, NULL, 0x2);
static MenuOption_t MEO_RENDERERSETUP_TEXQUALITY = MAKE_MENUOPTION(&MF_Bluefont, &MEOS_RENDERERSETUP_TEXQUALITY, &r_downsize);
static MenuEntry_t ME_RENDERERSETUP_TEXQUALITY = MAKE_MENUENTRY("GL texture quality:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_TEXQUALITY, Option);


static MenuOption_t MEO_RENDERERSETUP_PRECACHE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_OffOn, &ud.config.useprecache );
static MenuEntry_t ME_RENDERERSETUP_PRECACHE = MAKE_MENUENTRY( "Pre-load map textures:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_PRECACHE, Option );
# ifndef EDUKE32_GLES
static char const *MEOSN_RENDERERSETUP_TEXCACHE[] = { "Off", "On", "Compr.", };
static MenuOptionSet_t MEOS_RENDERERSETUP_TEXCACHE = MAKE_MENUOPTIONSET( MEOSN_RENDERERSETUP_TEXCACHE, NULL, 0x2 );
static MenuOption_t MEO_RENDERERSETUP_TEXCACHE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_RENDERERSETUP_TEXCACHE, &glusetexcache );
static MenuEntry_t ME_RENDERERSETUP_TEXCACHE = MAKE_MENUENTRY( "On-disk texture cache:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_TEXCACHE, Option );
# endif
# ifdef USE_GLEXT
static MenuOption_t MEO_RENDERERSETUP_DETAILTEX = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NoYes, &r_detailmapping );
static MenuEntry_t ME_RENDERERSETUP_DETAILTEX = MAKE_MENUENTRY( "Detail textures:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_DETAILTEX, Option );
static MenuOption_t MEO_RENDERERSETUP_GLOWTEX = MAKE_MENUOPTION(&MF_Bluefont, &MEOS_NoYes, &r_glowmapping);
static MenuEntry_t ME_RENDERERSETUP_GLOWTEX = MAKE_MENUENTRY("Glow textures:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_GLOWTEX, Option);
# endif
static MenuOption_t MEO_RENDERERSETUP_MODELS = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NoYes, &usemodels );
static MenuEntry_t ME_RENDERERSETUP_MODELS = MAKE_MENUENTRY( "3D models:", &MF_Bluefont, &MEF_SmallOptions, &MEO_RENDERERSETUP_MODELS, Option );
#endif

#ifdef POLYMER
static char const *MEOSN_POLYMER_LIGHTS [] = { "Off", "Full", "Map only", };
static MenuOptionSet_t MEOS_POLYMER_LIGHTS = MAKE_MENUOPTIONSET(MEOSN_POLYMER_LIGHTS, NULL, 0x2);
static MenuOption_t MEO_POLYMER_LIGHTS = MAKE_MENUOPTION(&MF_Bluefont, &MEOS_POLYMER_LIGHTS, &pr_lighting);
static MenuEntry_t ME_POLYMER_LIGHTS = MAKE_MENUENTRY("Dynamic lights:", &MF_Bluefont, &MEF_SmallOptions, &MEO_POLYMER_LIGHTS, Option);

static MenuRangeInt32_t MEO_POLYMER_LIGHTPASSES = MAKE_MENURANGE(&r_pr_maxlightpasses, &MF_Bluefont, 1, 10, 1, 10, 1);
static MenuEntry_t ME_POLYMER_LIGHTPASSES = MAKE_MENUENTRY("Lights per surface:", &MF_Bluefont, &MEF_SmallOptions, &MEO_POLYMER_LIGHTPASSES, RangeInt32);

static MenuOption_t MEO_POLYMER_SHADOWS = MAKE_MENUOPTION(&MF_Bluefont, &MEOS_OffOn, &pr_shadows);
static MenuEntry_t ME_POLYMER_SHADOWS = MAKE_MENUENTRY("Dynamic shadows:", &MF_Bluefont, &MEF_SmallOptions, &MEO_POLYMER_SHADOWS, Option);

static MenuRangeInt32_t MEO_POLYMER_SHADOWCOUNT = MAKE_MENURANGE(&pr_shadowcount, &MF_Bluefont, 1, 10, 1, 10, 1);
static MenuEntry_t ME_POLYMER_SHADOWCOUNT = MAKE_MENUENTRY("Shadows per surface:", &MF_Bluefont, &MEF_SmallOptions, &MEO_POLYMER_SHADOWCOUNT, RangeInt32);

static MenuOption_t MEO_POLYMER_PALETTEEMULATION = MAKE_MENUOPTION(&MF_Bluefont, &MEOS_NoYes, &pr_artmapping);
static MenuEntry_t ME_POLYMER_PALETTEEMULATION = MAKE_MENUENTRY("Palette emulation:", &MF_Bluefont, &MEF_SmallOptions, &MEO_POLYMER_PALETTEEMULATION, Option);

#endif

#ifdef USE_OPENGL
static MenuEntry_t *MEL_RENDERERSETUP_POLYMOST[] = {
    &ME_RENDERERSETUP_HIGHTILE,
    &ME_RENDERERSETUP_TEXQUALITY,
    &ME_RENDERERSETUP_PRECACHE,
# ifndef EDUKE32_GLES
    &ME_RENDERERSETUP_TEXCACHE,
# endif
# ifdef USE_GLEXT
    &ME_RENDERERSETUP_DETAILTEX,
    &ME_RENDERERSETUP_GLOWTEX,
# endif
    &ME_Space4_Bluefont,
    &ME_RENDERERSETUP_MODELS,
};

#ifdef POLYMER
static MenuEntry_t *MEL_RENDERERSETUP_POLYMER [] = {
    &ME_RENDERERSETUP_HIGHTILE,
    &ME_RENDERERSETUP_TEXQUALITY,
    &ME_RENDERERSETUP_PRECACHE,
# ifndef EDUKE32_GLES
    &ME_RENDERERSETUP_TEXCACHE,
# endif
# ifdef USE_GLEXT
    &ME_RENDERERSETUP_DETAILTEX,
    &ME_RENDERERSETUP_GLOWTEX,
    &ME_POLYMER_PALETTEEMULATION,
# endif
    &ME_Space4_Bluefont,
    &ME_RENDERERSETUP_MODELS,
    &ME_Space4_Bluefont,
    &ME_POLYMER_LIGHTS,
    &ME_POLYMER_LIGHTPASSES,
    &ME_POLYMER_SHADOWS,
    &ME_POLYMER_SHADOWCOUNT,
};
#endif
#endif

#ifdef EDUKE32_ANDROID_MENU
static MenuRangeFloat_t MEO_COLCORR_GAMMA = MAKE_MENURANGE( &g_videoGamma, &MF_Bluefont, 1.f, MAX_GAMMA, 0.f, 39, DisplayTypeInteger );
#else
static MenuRangeFloat_t MEO_COLCORR_GAMMA = MAKE_MENURANGE( &g_videoGamma, &MF_Bluefont, MIN_GAMMA, MAX_GAMMA, 0.f, 51, DisplayTypePercent );
#endif
static MenuEntry_t ME_COLCORR_GAMMA = MAKE_MENUENTRY( "Brightness:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_COLCORR_GAMMA, RangeFloat );

static MenuRangeFloat_t MEO_COLCORR_CONTRAST = MAKE_MENURANGE( &g_videoContrast, &MF_Bluefont, MIN_CONTRAST, MAX_CONTRAST, 0.f, 51, DisplayTypePercent );
static MenuEntry_t ME_COLCORR_CONTRAST = MAKE_MENUENTRY( "Contrast:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_COLCORR_CONTRAST, RangeFloat );

static MenuRangeFloat_t MEO_COLCORR_SATURATION = MAKE_MENURANGE( &g_videoSaturation, &MF_Bluefont, MIN_SATURATION, MAX_SATURATION, 0.f, 51, DisplayTypePercent );
static MenuEntry_t ME_COLCORR_SATURATION = MAKE_MENUENTRY( "Saturation:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_COLCORR_SATURATION, RangeFloat );

static MenuLink_t MEO_COLCORR_RESET = { MENU_COLCORRRESETVERIFY, MA_None, };
static MenuEntry_t ME_COLCORR_RESET = MAKE_MENUENTRY( "Reset To Defaults", &MF_Redfont, &MEF_BigOptionsRt, &MEO_COLCORR_RESET, Link );
#ifdef EDUKE32_ANDROID_MENU
#define MIN_VISIBILITY 1.f
#else
#define MIN_VISIBILITY 0.02f
#endif
#define MAX_VISIBILITY 2.f
#ifndef EDUKE32_SIMPLE_MENU
static MenuRangeFloat_t MEO_COLCORR_AMBIENT = MAKE_MENURANGE( &r_ambientlight, &MF_Bluefont, MIN_VISIBILITY, MAX_VISIBILITY, 0.f, 98, DisplayTypePercent);
static MenuEntry_t ME_COLCORR_AMBIENT = MAKE_MENUENTRY( "Visibility:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_COLCORR_AMBIENT, RangeFloat );
#endif
static MenuEntry_t *MEL_COLCORR[] = {
    &ME_COLCORR_GAMMA,
#ifndef EDUKE32_ANDROID_MENU
    &ME_COLCORR_CONTRAST,
    &ME_COLCORR_SATURATION,
#endif
#ifndef EDUKE32_SIMPLE_MENU
    &ME_COLCORR_AMBIENT,
#endif
    &ME_Space8_Redfont,
    &ME_COLCORR_RESET,
};

static MenuEntry_t *MEL_SCREENSETUP[] = {
#ifdef EDUKE32_ANDROID_MENU
    &ME_SCREENSETUP_STATUSBARONTOP,
#endif
    &ME_SCREENSETUP_SCREENSIZE,
    &ME_SCREENSETUP_SBARSIZE,

    &ME_SCREENSETUP_CROSSHAIR,
    &ME_SCREENSETUP_CROSSHAIRSIZE,

    &ME_SCREENSETUP_LEVELSTATS,
    &ME_SCREENSETUP_TEXTSIZE,

    &ME_SCREENSETUP_SHOWPICKUPMESSAGES,
};

// Save and load will be filled in before every viewing of the save/load screen.
static MenuLink_t MEO_LOAD = { MENU_LOADVERIFY, MA_None, };
static MenuEntry_t ME_LOAD_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_LoadSavefont, &MEF_LoadSave, &MEO_LOAD, Link );
static MenuEntry_t ME_LOAD_EMPTY = MAKE_MENUENTRY( NULL, &MF_LoadSavefont, &MEF_LoadSave, nullptr, Dummy );
static MenuEntry_t *ME_LOAD;
static MenuEntry_t **MEL_LOAD;

static char const s_NewSaveGame[] = "(New Save Game)";
static MenuString_t MEO_SAVE_TEMPLATE = MAKE_MENUSTRING( NULL, &MF_LoadSavefont, MAXSAVEGAMENAME, 0 );
static MenuLink_t MEO_SAVE_NEW = { MENU_SAVEVERIFY, MA_None, };
static MenuString_t *MEO_SAVE;
static MenuEntry_t ME_SAVE_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_LoadSavefont, &MEF_LoadSave, &MEO_SAVE_TEMPLATE, String );
static MenuEntry_t ME_SAVE_NEW = MAKE_MENUENTRY( s_NewSaveGame, &MF_Bluefont, &MEF_LoadSave, &MEO_SAVE_NEW, Link );
static MenuEntry_t *ME_SAVE;
static MenuEntry_t **MEL_SAVE;

static int32_t soundrate, soundvoices, musicdevice, opl3stereo;
static char sf2bankfile[BMAX_PATH];
static MenuOption_t MEO_SOUND = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.config.SoundToggle );
static MenuEntry_t ME_SOUND = MAKE_MENUENTRY( "Sound:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND, Option );

static MenuOption_t MEO_SOUND_MUSIC = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.config.MusicToggle );
static MenuEntry_t ME_SOUND_MUSIC = MAKE_MENUENTRY( "Music:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_MUSIC, Option );

static MenuLink_t MEO_SOUND_CDPLAYER = { MENU_CDPLAYER, MA_Advance, };
static MenuEntry_t ME_SOUND_CDPLAYER = MAKE_MENUENTRY( "8 Track Player", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_CDPLAYER, Link );

static MenuRangeInt32_t MEO_SOUND_VOLUME_FX = MAKE_MENURANGE( &ud.config.FXVolume, &MF_Redfont, 0, 255, 0, 33, 2 );
static MenuEntry_t ME_SOUND_VOLUME_FX = MAKE_MENUENTRY( "Volume:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_VOLUME_FX, RangeInt32 );

static MenuRangeInt32_t MEO_SOUND_VOLUME_MUSIC = MAKE_MENURANGE( &ud.config.MusicVolume, &MF_Redfont, 0, 255, 0, 33, 2 );
static MenuEntry_t ME_SOUND_VOLUME_MUSIC = MAKE_MENUENTRY( "Music:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_VOLUME_MUSIC, RangeInt32 );

static MenuOption_t MEO_SOUND_DUKETALK = MAKE_MENUOPTION(&MF_Redfont, &MEOS_NoYes, NULL);
static MenuEntry_t ME_SOUND_DUKETALK = MAKE_MENUENTRY( "Duke talk:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_DUKETALK, Option );

static char const *MEOSN_SOUND_SAMPLINGRATE[] = { "22050Hz", "44100Hz", "48000Hz", };
static int32_t MEOSV_SOUND_SAMPLINGRATE[] = { 22050, 44100, 48000, };
static MenuOptionSet_t MEOS_SOUND_SAMPLINGRATE = MAKE_MENUOPTIONSET( MEOSN_SOUND_SAMPLINGRATE, MEOSV_SOUND_SAMPLINGRATE, 0x3 );
static MenuOption_t MEO_SOUND_SAMPLINGRATE = MAKE_MENUOPTION( &MF_Redfont, &MEOS_SOUND_SAMPLINGRATE, &soundrate );
static MenuEntry_t ME_SOUND_SAMPLINGRATE = MAKE_MENUENTRY( "Sample rate:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_SAMPLINGRATE, Option );

#ifndef EDUKE32_SIMPLE_MENU
static MenuOption_t MEO_SOUND_OPL3STEREO = MAKE_MENUOPTION(&MF_Redfont, &MEOS_NoYes, &opl3stereo);
static MenuEntry_t ME_SOUND_OPL3STEREO = MAKE_MENUENTRY( "OPL3 stereo mode:", &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_SOUND_OPL3STEREO, Option );

static MenuRangeInt32_t MEO_SOUND_NUMVOICES = MAKE_MENURANGE( &soundvoices, &MF_Redfont, 16, 256, 0, 16, 1 );
static MenuEntry_t ME_SOUND_NUMVOICES = MAKE_MENUENTRY( "Voices:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_NUMVOICES, RangeInt32 );
#endif

static char const *MEOSN_SOUND_MIDIDRIVER[] = {
    "OPL3 emu.",
#ifdef REDNUKEM_DESKTOP_WIN32
    "Windows MME",
#endif
    ".sf2 synth",
};
static int32_t MEOSV_SOUND_MIDIDRIVER[] = {
    ASS_OPL3,
#ifdef REDNUKEM_DESKTOP_WIN32
    ASS_WinMM,
#endif
    ASS_SF2,
};

static MenuOptionSet_t MEOS_SOUND_MIDIDRIVER = MAKE_MENUOPTIONSET( MEOSN_SOUND_MIDIDRIVER, MEOSV_SOUND_MIDIDRIVER, 0x2 );
static MenuOption_t MEO_SOUND_MIDIDRIVER = MAKE_MENUOPTION( &MF_Redfont, &MEOS_SOUND_MIDIDRIVER, &musicdevice );
static MenuEntry_t ME_SOUND_MIDIDRIVER = MAKE_MENUENTRY( "MIDI driver:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_MIDIDRIVER, Option );

static MenuEntry_t ME_SOUND_RESTART = MAKE_MENUENTRY( "Apply Changes", &MF_Redfont, &MEF_BigOptions_Apply, &MEO_NULL, Link );

#ifndef EDUKE32_SIMPLE_MENU
static MenuLink_t MEO_SOUND_DEVSETUP = { MENU_SOUND_DEVSETUP, MA_Advance, };
static MenuEntry_t ME_SOUND_DEVSETUP = MAKE_MENUENTRY( "Device configuration", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SOUND_DEVSETUP, Link );

static MenuLink_t MEO_SOUND_SF2 = { MENU_SOUND_SF2, MA_Advance, };
static MenuEntry_t ME_SOUND_SF2 = MAKE_MENUENTRY( sf2bankfile, &MF_Redfont, &MEF_BigOptionsRtSections, &MEO_SOUND_SF2, Link );
#endif

static MenuEntry_t *MEL_SOUND[] = {
    &ME_SOUND,
    &ME_SOUND_MUSIC,
    &ME_SOUND_VOLUME_FX,
    &ME_SOUND_VOLUME_MUSIC,
    &ME_SOUND_DUKETALK,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_SOUND_DEVSETUP,
#endif
};

static MenuEntry_t *MEL_SOUND_DEVSETUP[] = {
    &ME_SOUND_SAMPLINGRATE,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_SOUND_NUMVOICES,
    &ME_SOUND_MIDIDRIVER,
    &ME_SOUND_OPL3STEREO,
    &ME_SOUND_SF2,
#endif
    &ME_Space2_Redfont,
    &ME_SOUND_RESTART,
};

static MenuEntry_t ME_CDPLAYER_TRACK = MAKE_MENUENTRY( NULL, &MF_Redfont, &MEF_Null, &MEO_NULL, Dummy);

static MenuEntry_t *MEL_CDPLAYER[] = {
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK,
    &ME_CDPLAYER_TRACK
};


static MenuOption_t MEO_SAVESETUP_AUTOSAVE = MAKE_MENUOPTION( &MF_Redfont, &MEOS_OffOn, &ud.autosave );
static MenuEntry_t ME_SAVESETUP_AUTOSAVE = MAKE_MENUENTRY( "Autosaves:", &MF_Redfont, &MEF_BigOptionsRt, &MEO_SAVESETUP_AUTOSAVE, Option );

static MenuOption_t MEO_SAVESETUP_AUTOSAVEDELETION = MAKE_MENUOPTION( &MF_Redfont, &MEOS_NoYes, &ud.autosavedeletion );
static MenuEntry_t ME_SAVESETUP_AUTOSAVEDELETION = MAKE_MENUENTRY( "Auto-Delete:", &MF_Redfont, &MEF_BigOptions_Apply, &MEO_SAVESETUP_AUTOSAVEDELETION, Option );
static MenuRangeInt32_t MEO_SAVESETUP_MAXAUTOSAVES = MAKE_MENURANGE( &ud.maxautosaves, &MF_Redfont, 1, 10, 0, 10, 1 );
static MenuEntry_t ME_SAVESETUP_MAXAUTOSAVES = MAKE_MENUENTRY( "Limit:", &MF_Redfont, &MEF_BigOptions_Apply, &MEO_SAVESETUP_MAXAUTOSAVES, RangeInt32 );

static MenuEntry_t ME_SAVESETUP_CLEANUP = MAKE_MENUENTRY( "Clean Up Saves", &MF_Redfont, &MEF_BigOptionsRt, &MEO_NULL, Link );

static MenuEntry_t *MEL_SAVESETUP[] = {
    &ME_SAVESETUP_AUTOSAVE,
    &ME_SAVESETUP_AUTOSAVEDELETION,
    &ME_SAVESETUP_MAXAUTOSAVES,
    &ME_SAVESETUP_CLEANUP,
};


MAKE_MENU_TOP_ENTRYLINK( "Player Setup", MEF_CenterMenu, NETWORK_PLAYERSETUP, MENU_PLAYER );
MAKE_MENU_TOP_ENTRYLINK( "Join Game", MEF_CenterMenu, NETWORK_JOINGAME, MENU_NETJOIN );
MAKE_MENU_TOP_ENTRYLINK( "Host Game", MEF_CenterMenu, NETWORK_HOSTGAME, MENU_NETHOST );

static MenuEntry_t *MEL_NETWORK[] = {
    &ME_NETWORK_PLAYERSETUP,
    &ME_NETWORK_JOINGAME,
    &ME_NETWORK_HOSTGAME,
};

static MenuEntry_t *MEL_KEYBOARDSETUP[] = {
    &ME_KEYBOARDSETUP_KEYS,
    &ME_KEYBOARDSETUP_MOUSE,
    &ME_KEYBOARDSETUP_RESET,
};

static int32_t g_redSplitPlayerSetupPlayer = 0;
static char const *MEOSN_PLAYER_SELECTOR[] = { "Player 1", "Player 2", "Player 3", "Player 4" };
static MenuOptionSet_t MEOS_PLAYER_SELECTOR = MAKE_MENUOPTIONSET( MEOSN_PLAYER_SELECTOR, NULL, 0x2 );
static MenuOption_t MEO_PLAYER_SELECTOR = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_PLAYER_SELECTOR, &g_redSplitPlayerSetupPlayer );
static MenuEntry_t ME_PLAYER_SELECTOR = MAKE_MENUENTRY( "Player", &MF_Bluefont, &MEF_PlayerNarrow, &MEO_PLAYER_SELECTOR, Option );
static MenuString_t MEO_PLAYER_NAME = MAKE_MENUSTRING( szPlayerName, &MF_Bluefont, MAXPLAYERNAME, 0 );
static MenuEntry_t ME_PLAYER_NAME = MAKE_MENUENTRY( "Name", &MF_Bluefont, &MEF_PlayerNarrow, &MEO_PLAYER_NAME, String );
static char const *MEOSN_PLAYER_COLOR[] = { "Auto", "Blue", "Red", "Green", "Gray", "Dark gray", "Dark green", "Brown", "Dark blue", "Bright red", "Yellow", };
static int32_t MEOSV_PLAYER_COLOR[] = { 0, 9, 10, 11, 12, 13, 14, 15, 16, 21, 23, };
static MenuOptionSet_t MEOS_PLAYER_COLOR = MAKE_MENUOPTIONSET( MEOSN_PLAYER_COLOR, MEOSV_PLAYER_COLOR, 0x2 );
static MenuOption_t MEO_PLAYER_COLOR = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_PLAYER_COLOR, &ud.color );
static MenuEntry_t ME_PLAYER_COLOR = MAKE_MENUENTRY( "Color", &MF_Bluefont, &MEF_PlayerNarrow, &MEO_PLAYER_COLOR, Option );
static char const *MEOSN_PLAYER_TEAM[] = { "Blue", "Red", "Green", "Gray", };
static MenuOptionSet_t MEOS_PLAYER_TEAM = MAKE_MENUOPTIONSET( MEOSN_PLAYER_TEAM, NULL, 0x2 );
static MenuOption_t MEO_PLAYER_TEAM = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_PLAYER_TEAM, &ud.team );
static MenuEntry_t ME_PLAYER_TEAM = MAKE_MENUENTRY( "Team", &MF_Bluefont, &MEF_PlayerNarrow, &MEO_PLAYER_TEAM, Option );
#ifndef EDUKE32_SIMPLE_MENU
static MenuLink_t MEO_PLAYER_MACROS = { MENU_MACROS, MA_Advance, };
static MenuEntry_t ME_PLAYER_MACROS = MAKE_MENUENTRY( "Multiplayer macros", &MF_Bluefont, &MEF_SmallOptions, &MEO_PLAYER_MACROS, Link );
#endif

static MenuEntry_t *MEL_PLAYER[] = {
    &ME_PLAYER_SELECTOR,
    &ME_Space8_Bluefont,
    &ME_PLAYER_NAME,
    &ME_Space4_Bluefont,
    &ME_PLAYER_COLOR,
    &ME_Space4_Bluefont,
    &ME_PLAYER_TEAM,
    &ME_Space4_Bluefont,
    &ME_PLAYER_WEAPSWITCH_PICKUP,
    &ME_Space4_Bluefont,
    &ME_PLAYER_AUTORUN,
#ifndef EDUKE32_SIMPLE_MENU
    &ME_Space8_Bluefont,
    &ME_PLAYER_MACROS,
#endif
};

static MenuString_t MEO_MACROS_TEMPLATE = MAKE_MENUSTRING( NULL, &MF_Bluefont, MAXRIDECULELENGTH, 0 );
static MenuString_t MEO_MACROS[10];
static MenuEntry_t ME_MACROS_TEMPLATE = MAKE_MENUENTRY( NULL, &MF_Bluefont, &MEF_Macros, &MEO_MACROS_TEMPLATE, String );
static MenuEntry_t ME_MACROS[MAXRIDECULE];
static MenuEntry_t *MEL_MACROS[MAXRIDECULE];

#ifndef EDUKE32_SIMPLE_MENU
static char const *MenuUserMap = "User Map";
#endif
static char const *MenuSkillNone = "None";

static char const *MEOSN_NetGametypes[MAXGAMETYPES];
static char const *MEOSN_NetEpisodes[MAXVOLUMES+1];
static int32_t MEOSV_NetEpisodes[MAXVOLUMES+1];
static char const *MEOSN_NetLevels[MAXVOLUMES][MAXLEVELS];
static char const *MEOSN_NetSkills[MAXSKILLS+1];

static MenuLink_t MEO_NETHOST_OPTIONS = { MENU_NETOPTIONS, MA_Advance, };
static MenuEntry_t ME_NETHOST_OPTIONS = MAKE_MENUENTRY( "Game Options", &MF_Redfont, &MEF_VideoSetup, &MEO_NETHOST_OPTIONS, Link );
static MenuEntry_t ME_NETHOST_LAUNCH = MAKE_MENUENTRY( "Launch Game", &MF_Redfont, &MEF_VideoSetup, &MEO_NULL, Link );

static MenuEntry_t *MEL_NETHOST[] = {
    &ME_NETHOST_OPTIONS,
    &ME_NETHOST_LAUNCH,
};

static MenuOptionSet_t MEOS_NETOPTIONS_GAMETYPE = MAKE_MENUOPTIONSET( MEOSN_NetGametypes, NULL, 0x0 );
static MenuOption_t MEO_NETOPTIONS_GAMETYPE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NETOPTIONS_GAMETYPE, &ud.m_coop );
static MenuEntry_t ME_NETOPTIONS_GAMETYPE = MAKE_MENUENTRY( "Game Type", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_GAMETYPE, Option );
static MenuOptionSet_t MEOS_NETOPTIONS_EPISODE = MAKE_MENUOPTIONSET( MEOSN_NetEpisodes, MEOSV_NetEpisodes, 0x0 );
static int32_t NetEpisode;
static MenuOption_t MEO_NETOPTIONS_EPISODE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NETOPTIONS_EPISODE, &NetEpisode );
static MenuEntry_t ME_NETOPTIONS_EPISODE = MAKE_MENUENTRY( "Episode", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_EPISODE, Option );
static MenuOptionSet_t MEOS_NETOPTIONS_LEVEL_TEMPLATE = MAKE_MENUOPTIONSETNULL;
static MenuOptionSet_t MEOS_NETOPTIONS_LEVEL[MAXVOLUMES];
static MenuOption_t MEO_NETOPTIONS_LEVEL = MAKE_MENUOPTION( &MF_Bluefont, NULL, &ud.m_level_number );
static MenuEntry_t ME_NETOPTIONS_LEVEL = MAKE_MENUENTRY( "Level", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_LEVEL, Option );
static MenuLink_t MEO_NETOPTIONS_USERMAP = { MENU_NETUSERMAP, MA_Advance, };
static MenuEntry_t ME_NETOPTIONS_USERMAP = MAKE_MENUENTRY( "User Map", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_USERMAP, Link );
static MenuOptionSet_t MEOS_NETOPTIONS_MONSTERS = MAKE_MENUOPTIONSET( MEOSN_NetSkills, NULL, 0x0 );
static MenuOption_t MEO_NETOPTIONS_MONSTERS = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_NETOPTIONS_MONSTERS, NULL );
static MenuEntry_t ME_NETOPTIONS_MONSTERS = MAKE_MENUENTRY( "Monsters", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_MONSTERS, Option );
static MenuOption_t MEO_NETOPTIONS_MARKERS = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_OffOn, &ud.m_marker );
static MenuEntry_t ME_NETOPTIONS_MARKERS = MAKE_MENUENTRY( "Markers", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_MARKERS, Option );
static MenuOption_t MEO_NETOPTIONS_MAPEXITS = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_OnOff, &ud.m_noexits );
static MenuEntry_t ME_NETOPTIONS_MAPEXITS = MAKE_MENUENTRY( "Map Exits", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_MAPEXITS, Option );
static MenuOption_t MEO_NETOPTIONS_FRFIRE = MAKE_MENUOPTION( &MF_Bluefont, &MEOS_OffOn, &ud.m_ffire );
static MenuEntry_t ME_NETOPTIONS_FRFIRE = MAKE_MENUENTRY( "Fr. Fire", &MF_Redfont, &MEF_NetSetup, &MEO_NETOPTIONS_FRFIRE, Option );
static MenuEntry_t ME_NETOPTIONS_ACCEPT = MAKE_MENUENTRY( "Accept", &MF_Redfont, &MEF_NetSetup_Confirm, &MEO_NETWORK_HOSTGAME, Link );

static MenuEntry_t *MEL_NETOPTIONS[] = {
    &ME_NETOPTIONS_GAMETYPE,
    &ME_NETOPTIONS_EPISODE,
    &ME_NETOPTIONS_LEVEL,
    &ME_NETOPTIONS_MONSTERS,
    &ME_NETOPTIONS_MARKERS,
    &ME_NETOPTIONS_MAPEXITS,
    &ME_NETOPTIONS_ACCEPT,
};

static char MenuServer[BMAX_PATH] = "localhost";
static MenuString_t MEO_NETJOIN_SERVER = MAKE_MENUSTRING( MenuServer, &MF_Bluefont, BMAX_PATH, 0 );
static MenuEntry_t ME_NETJOIN_SERVER = MAKE_MENUENTRY( "Server", &MF_Redfont, &MEF_VideoSetup, &MEO_NETJOIN_SERVER, String );
#define MAXPORTSTRINGLENGTH 6 // unsigned 16-bit integer
static char MenuPort[MAXPORTSTRINGLENGTH] = "19014";
static MenuString_t MEO_NETJOIN_PORT = MAKE_MENUSTRING( MenuPort, &MF_Bluefont, MAXPORTSTRINGLENGTH, INPUT_NUMERIC );
static MenuEntry_t ME_NETJOIN_PORT = MAKE_MENUENTRY( "Port", &MF_Redfont, &MEF_VideoSetup, &MEO_NETJOIN_PORT, String );
static MenuEntry_t ME_NETJOIN_CONNECT = MAKE_MENUENTRY( "Connect", &MF_Redfont, &MEF_VideoSetup_Apply, &MEO_NULL, Link );

static MenuEntry_t *MEL_NETJOIN[] = {
    &ME_NETJOIN_SERVER,
    &ME_NETJOIN_PORT,
    &ME_NETJOIN_CONNECT,
};

static MenuLink_t MEO_DHHUNTING = { MENU_DHWEAPON, MA_Advance, };
static MenuEntry_t ME_DHHUNTING_L1 = MAKE_MENUENTRY( "LAKE SWAMPY", &MF_Redfont, &MEF_CenterMenu, &MEO_DHHUNTING, Link );
static MenuEntry_t ME_DHHUNTING_L2 = MAKE_MENUENTRY( "SAGEBRUSH FLATS", &MF_Redfont, &MEF_CenterMenu, &MEO_DHHUNTING, Link );
static MenuEntry_t ME_DHHUNTING_L3 = MAKE_MENUENTRY( "OZARK FOREST", &MF_Redfont, &MEF_CenterMenu, &MEO_DHHUNTING, Link );
static MenuEntry_t ME_DHHUNTING_L4 = MAKE_MENUENTRY( "SNOWBUSH RIDGE", &MF_Redfont, &MEF_CenterMenu, &MEO_DHHUNTING, Link );

static MenuEntry_t *MEL_DHHUNTING[] = {
    &ME_DHHUNTING_L1,
    &ME_DHHUNTING_L2,
    &ME_DHHUNTING_L3,
    &ME_DHHUNTING_L4,
};

static MenuLink_t MEO_DHTARGET = { MENU_DHWEAPON, MA_Advance, };
static MenuEntry_t ME_DHTARGET_L1 = MAKE_MENUENTRY( "NORTH RANGE", &MF_Redfont, &MEF_CenterMenu, &MEO_DHTARGET, Link );
static MenuEntry_t ME_DHTARGET_L2 = MAKE_MENUENTRY( "SOUTH RANGE", &MF_Redfont, &MEF_CenterMenu, &MEO_DHTARGET, Link );

static MenuEntry_t *MEL_DHTARGET[] = {
    &ME_DHTARGET_L1,
    &ME_DHTARGET_L2,
};

static MenuEntry_t ME_DHWEAPON_PISTOL = MAKE_MENUENTRY( "Pistol", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t ME_DHWEAPON_RIFLE = MAKE_MENUENTRY( "Rifle", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t ME_DHWEAPON_RIFLES = MAKE_MENUENTRY( "Rifle With Scope", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t ME_DHWEAPON_SHOTGUN = MAKE_MENUENTRY( "Shotgun", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );
static MenuEntry_t ME_DHWEAPON_CROSSBOW = MAKE_MENUENTRY( "Crossbow", &MF_Redfont, &MEF_CenterMenu, &MEO_NULL, Link );

static MenuEntry_t *MEL_DHWEAPON[] = {
    &ME_DHWEAPON_PISTOL,
    &ME_DHWEAPON_RIFLE,
    &ME_DHWEAPON_RIFLES,
    &ME_DHWEAPON_SHOTGUN,
    &ME_DHWEAPON_CROSSBOW,
};

#define NoTitle NULL

#define MAKE_MENUMENU(Title, Format, Entries) { Title, Format, Entries, ARRAY_SIZE(Entries), 0, 0, 0 }
#define MAKE_MENUMENU_CUSTOMSIZE(Title, Format, Entries) { Title, Format, Entries, 0, 0, 0, 0 }

static MenuMenu_t M_MAIN = MAKE_MENUMENU( NoTitle, &MMF_Top_Main, MEL_MAIN );
static MenuMenu_t M_MAIN_INGAME = MAKE_MENUMENU( NoTitle, &MMF_Top_MainInGame, MEL_MAIN_INGAME );
static MenuMenu_t M_NEWGAMEMODE = MAKE_MENUMENU( "Select Mode", &MMF_NewGameMode, MEL_NEWGAMEMODE );
static MenuMenu_t M_COOPPLAYERS = MAKE_MENUMENU( "Cooperative Players", &MMF_Top_Episode, MEL_COOPPLAYERS );
static MenuMenu_t M_DUKEMATCHSETUP = MAKE_MENUMENU( "Dukematch Options", &MMF_LevelSetup, MEL_DUKEMATCHSETUP );
static MenuMenu_t M_SURVIVALSETUP = MAKE_MENUMENU( "Survival Options", &MMF_LevelSetup, MEL_SURVIVALSETUP );
static MenuMenu_t M_EPISODE = MAKE_MENUMENU( "Select An Episode", &MMF_Top_Episode, MEL_EPISODE );
static MenuMenu_t M_SKILL = MAKE_MENUMENU( "Select Skill", &MMF_Top_Skill, MEL_SKILL );
static MenuMenu_t M_LEVELREPLAY = MAKE_MENUMENU( "Levels", &MMF_Top_LevelReplay, MEL_REPLAY_LEVEL );
#ifndef EDUKE32_SIMPLE_MENU
static MenuMenu_t M_GAMESETUP = MAKE_MENUMENU( "Game Setup", &MMF_BigOptions, MEL_GAMESETUP );
#endif
static MenuMenu_t M_OPTIONS = MAKE_MENUMENU( s_Options, &MMF_Top_Options, MEL_OPTIONS );
static MenuMenu_t M_VIDEOSETUP = MAKE_MENUMENU( "Video Mode", &MMF_BigOptions, MEL_VIDEOSETUP );
static MenuMenu_t M_KEYBOARDSETUP = MAKE_MENUMENU( "Mouse / Keyboard", &MMF_BigOptions, MEL_KEYBOARDSETUP );
static MenuMenu_t M_CONTROLS = MAKE_MENUMENU( "Control Setup", &MMF_BigOptions, MEL_CONTROLS );
static MenuMenu_t M_PLAYERINPUT = MAKE_MENUMENU( "Player Input", &MMF_BigOptions, MEL_PLAYERINPUT );
static MenuMenu_t M_CHEATS = MAKE_MENUMENU( "Cheats", &MMF_SmallOptions, MEL_CHEATS );
static MenuMenu_t M_MOUSESETUP = MAKE_MENUMENU( "Mouse Setup", &MMF_BigOptions, MEL_MOUSESETUP );
#ifdef EDUKE32_ANDROID_MENU
static MenuMenu_t M_TOUCHSETUP = MAKE_MENUMENU( "Touch Setup", &MMF_Top_Options, MEL_TOUCHSETUP );
static MenuMenu_t M_TOUCHSENS = MAKE_MENUMENU( "Sensitivity", &MMF_BigOptions, MEL_TOUCHSENS);
static MenuPanel_t M_TOUCHBUTTONS = { "Button Setup", MENU_TOUCHSETUP, MA_Return, MENU_TOUCHSETUP, MA_Advance, };
#endif
static MenuMenu_t M_JOYSTICKSETUP = MAKE_MENUMENU( "Controller Setup", &MMF_BigOptions, MEL_JOYSTICKSETUP );
static MenuMenu_t M_JOYSTICKADV  = MAKE_MENUMENU( "Controller Setup", &MMF_BigOptions, MEL_JOYSTICKADV );
static MenuMenu_t M_JOYSTICKBTNS = MAKE_MENUMENU( "Controller Buttons", &MMF_MouseJoySetupBtns, MEL_JOYSTICKBTNS );
static MenuMenu_t M_JOYSTICKAXES = MAKE_MENUMENU( "Axes and Triggers", &MMF_BigSliders, MEL_JOYSTICKAXES );
static MenuMenu_t M_KEYBOARDKEYS = MAKE_MENUMENU( "Keyboard Setup", &MMF_KeyboardSetupFuncs, MEL_KEYBOARDSETUPFUNCS );
static MenuMenu_t M_MOUSEBTNS = MAKE_MENUMENU( "Mouse Buttons", &MMF_MouseJoySetupBtns, MEL_MOUSESETUPBTNS );
static MenuMenu_t M_JOYSTICKAXIS = MAKE_MENUMENU( NULL, &MMF_BigSliders, MEL_JOYSTICKAXIS );
#ifdef USE_OPENGL
static MenuMenu_t M_RENDERERSETUP_POLYMOST = MAKE_MENUMENU( "Polymost Setup", &MMF_SmallOptions, MEL_RENDERERSETUP_POLYMOST );
# ifdef POLYMER
static MenuMenu_t M_RENDERERSETUP_POLYMER = MAKE_MENUMENU("Polymer Setup", &MMF_SmallOptions, MEL_RENDERERSETUP_POLYMER );
# endif
#endif
static MenuMenu_t M_COLCORR = MAKE_MENUMENU( "Color Correction", &MMF_ColorCorrect, MEL_COLCORR );
static MenuMenu_t M_SCREENSETUP = MAKE_MENUMENU( "HUD Setup", &MMF_BigOptions, MEL_SCREENSETUP );
static MenuMenu_t M_DISPLAYSETUP = MAKE_MENUMENU( "Display Setup", &MMF_BigOptions, MEL_DISPLAYSETUP );
static MenuMenu_t M_LOAD = MAKE_MENUMENU_CUSTOMSIZE( s_LoadGame, &MMF_LoadSave, MEL_LOAD );
static MenuMenu_t M_SAVE = MAKE_MENUMENU_CUSTOMSIZE( s_SaveGame, &MMF_LoadSave, MEL_SAVE );
static MenuMenu_t M_SOUND = MAKE_MENUMENU( "Sound Setup", &MMF_BigOptions, MEL_SOUND );
static MenuMenu_t M_SOUND_DEVSETUP = MAKE_MENUMENU( "Device Configuration", &MMF_BigOptions, MEL_SOUND_DEVSETUP);
static MenuMenu_t M_CDPLAYER = MAKE_MENUMENU( "8 Track Player", &MMF_BigOptions, MEL_CDPLAYER );
static MenuMenu_t M_SAVESETUP = MAKE_MENUMENU( "Save Setup", &MMF_BigOptions, MEL_SAVESETUP );
static MenuMenu_t M_NETWORK = MAKE_MENUMENU( "Network Game", &MMF_Top_Joystick_Network, MEL_NETWORK );
static MenuMenu_t M_PLAYER = MAKE_MENUMENU( "Player Setup", &MMF_SmallOptions, MEL_PLAYER );
static MenuMenu_t M_MACROS = MAKE_MENUMENU( "Multiplayer Macros", &MMF_Macros, MEL_MACROS );
static MenuMenu_t M_NETHOST = MAKE_MENUMENU( "Host Network Game", &MMF_SmallOptionsNarrow, MEL_NETHOST );
static MenuMenu_t M_NETOPTIONS = MAKE_MENUMENU( "Net Game Options", &MMF_NetSetup, MEL_NETOPTIONS );
static MenuMenu_t M_NETJOIN = MAKE_MENUMENU( "Join Network Game", &MMF_SmallOptionsNarrow, MEL_NETJOIN );
static MenuMenu_t M_DHHUNTING = MAKE_MENUMENU( NoTitle, &MMF_Top_Episode, MEL_DHHUNTING );
static MenuMenu_t M_DHTARGET = MAKE_MENUMENU( NoTitle, &MMF_Top_Episode, MEL_DHTARGET );
static MenuMenu_t M_DHWEAPON = MAKE_MENUMENU( NoTitle, &MMF_Top_Skill, MEL_DHWEAPON );
static MenuPanel_t M_DHTROPHIES = { NoTitle, MENU_NULL, MA_Return, MENU_NULL, MA_Advance, };

#ifdef EDUKE32_SIMPLE_MENU
static MenuPanel_t M_STORY = { NoTitle, MENU_STORY, MA_Return, MENU_STORY, MA_Advance, };
#else
static MenuPanel_t M_STORY = { NoTitle, MENU_F1HELP, MA_Return, MENU_F1HELP, MA_Advance, };
#endif

static MenuPanel_t M_F1HELP = { NoTitle, MENU_STORY, MA_Return, MENU_STORY, MA_Advance, };
static MenuPanel_t M_F1HELP2 = { NoTitle, MENU_F1HELP, MA_Return, MENU_STORY, MA_Advance, };
static MenuPanel_t M_CREDITS = { NoTitle, MENU_CREDITS33, MA_Return, MENU_CREDITS2, MA_Advance, };
static MenuPanel_t M_CREDITS2 = { NoTitle, MENU_CREDITS, MA_Return, MENU_CREDITS3, MA_Advance, };
static MenuPanel_t M_CREDITS3 = { NoTitle, MENU_CREDITS2, MA_Return, MENU_CREDITS31, MA_Advance, };
static MenuPanel_t M_CREDITS4 = { s_Credits, MENU_CREDITS3, MA_Return, MENU_CREDITS5, MA_Advance, };
static MenuPanel_t M_CREDITS5 = { s_Credits, MENU_CREDITS4, MA_Return, MENU_CREDITS6, MA_Advance, };
static MenuPanel_t M_CREDITS6 = { s_Credits, MENU_CREDITS5, MA_Return, MENU_CREDITS7, MA_Advance, };
static MenuPanel_t M_CREDITS7 = { s_Credits, MENU_CREDITS6, MA_Return, MENU_CREDITS8, MA_Advance, };
static MenuPanel_t M_CREDITS8 = { s_Credits, MENU_CREDITS7, MA_Return, MENU_CREDITS9, MA_Advance, };
static MenuPanel_t M_CREDITS9 = { s_Credits, MENU_CREDITS8, MA_Return, MENU_CREDITS10, MA_Advance, };
static MenuPanel_t M_CREDITS10 = { s_Credits, MENU_CREDITS9, MA_Return, MENU_CREDITS11, MA_Advance, };
static MenuPanel_t M_CREDITS11 = { s_Credits, MENU_CREDITS10, MA_Return, MENU_CREDITS12, MA_Advance, };
static MenuPanel_t M_CREDITS12 = { s_Credits, MENU_CREDITS11, MA_Return, MENU_CREDITS13, MA_Advance, };
static MenuPanel_t M_CREDITS13 = { s_Credits, MENU_CREDITS12, MA_Return, MENU_CREDITS14, MA_Advance, };
static MenuPanel_t M_CREDITS14 = { s_Credits, MENU_CREDITS13, MA_Return, MENU_CREDITS15, MA_Advance, };
static MenuPanel_t M_CREDITS15 = { s_Credits, MENU_CREDITS14, MA_Return, MENU_CREDITS16, MA_Advance, };
static MenuPanel_t M_CREDITS16 = { s_Credits, MENU_CREDITS15, MA_Return, MENU_CREDITS17, MA_Advance, };
static MenuPanel_t M_CREDITS17 = { s_Credits, MENU_CREDITS16, MA_Return, MENU_CREDITS18, MA_Advance, };
static MenuPanel_t M_CREDITS18 = { s_Credits, MENU_CREDITS17, MA_Return, MENU_CREDITS19, MA_Advance, };
static MenuPanel_t M_CREDITS19 = { s_Credits, MENU_CREDITS18, MA_Return, MENU_CREDITS20, MA_Advance, };
static MenuPanel_t M_CREDITS20 = { s_Credits, MENU_CREDITS19, MA_Return, MENU_CREDITS21, MA_Advance, };
static MenuPanel_t M_CREDITS21 = { s_Credits, MENU_CREDITS20, MA_Return, MENU_CREDITS22, MA_Advance, };
static MenuPanel_t M_CREDITS22 = { s_Credits, MENU_CREDITS21, MA_Return, MENU_CREDITS23, MA_Advance, };
static MenuPanel_t M_CREDITS23 = { s_Credits, MENU_CREDITS22, MA_Return, MENU_CREDITS24, MA_Advance, };
static MenuPanel_t M_CREDITS24 = { s_Credits, MENU_CREDITS23, MA_Return, MENU_CREDITS25, MA_Advance, };
static MenuPanel_t M_CREDITS25 = { s_Credits, MENU_CREDITS24, MA_Return, MENU_CREDITS26, MA_Advance, };
static MenuPanel_t M_CREDITS26 = { s_Credits, MENU_CREDITS25, MA_Return, MENU_CREDITS27, MA_Advance, };
static MenuPanel_t M_CREDITS27 = { s_Credits, MENU_CREDITS26, MA_Return, MENU_CREDITS28, MA_Advance, };
static MenuPanel_t M_CREDITS28 = { s_Credits, MENU_CREDITS27, MA_Return, MENU_CREDITS29, MA_Advance, };
static MenuPanel_t M_CREDITS29 = { s_Credits, MENU_CREDITS28, MA_Return, MENU_CREDITS30, MA_Advance, };
static MenuPanel_t M_CREDITS30 = { s_Credits, MENU_CREDITS29, MA_Return, MENU_CREDITS31, MA_Advance, };
static MenuPanel_t M_CREDITS31 = { "About EDuke32", MENU_CREDITS3, MA_Return, MENU_CREDITS32, MA_Advance, };
static MenuPanel_t M_CREDITS32 = { "About " APPNAME, MENU_CREDITS31, MA_Return, MENU_CREDITS33, MA_Advance, };
static MenuPanel_t M_CREDITS33 = { "About EDuke32", MENU_CREDITS32, MA_Return, MENU_CREDITS, MA_Advance, };

#define CURSOR_CENTER_2LINE { MENU_MARGIN_CENTER<<16, 120<<16, }
#define CURSOR_CENTER_3LINE { MENU_MARGIN_CENTER<<16, 129<<16, }
#define CURSOR_BOTTOMRIGHT { 304<<16, 186<<16, }

static MenuVerify_t M_SAVECLEANVERIFY = { CURSOR_CENTER_3LINE, MENU_SAVESETUP, MA_None, };
static MenuVerify_t M_QUIT = { CURSOR_CENTER_2LINE, MENU_CLOSE, MA_None, };
static MenuVerify_t M_QUITTOTITLE = { CURSOR_CENTER_2LINE, MENU_CLOSE, MA_None, };
static MenuVerify_t M_LOADVERIFY = { CURSOR_CENTER_3LINE, MENU_CLOSE, MA_None, };
static MenuVerify_t M_LOADDELVERIFY = { CURSOR_CENTER_3LINE, MENU_LOAD, MA_None, };
static MenuVerify_t M_NEWVERIFY = { CURSOR_CENTER_2LINE, MENU_NEWGAMEMODE, MA_Advance, };
static MenuVerify_t M_SAVEVERIFY = { CURSOR_CENTER_2LINE, MENU_SAVE, MA_None, };
static MenuVerify_t M_SAVEDELVERIFY = { CURSOR_CENTER_3LINE, MENU_SAVE, MA_None, };
static MenuVerify_t M_RESETPLAYER = { CURSOR_CENTER_3LINE, MENU_CLOSE, MA_None, };
// Verify prompts draw the previous menu recursively, so leaving this prompt
// animated can make the prompt recurse into itself after Back/confirm.
static MenuVerify_t M_LEVELREPLAYVERIFY = { CURSOR_CENTER_3LINE, MENU_CLOSE, MA_None, };

static MenuVerify_t M_COLCORRRESETVERIFY = { CURSOR_CENTER_2LINE, MENU_COLCORR, MA_None, };
static MenuVerify_t M_JOYSTANDARDVERIFY = { CURSOR_CENTER_2LINE, MENU_JOYSTICKSETUP, MA_None, };
static MenuMessage_t M_NETWAITMASTER = { CURSOR_BOTTOMRIGHT, MENU_NULL, MA_None, };
static MenuMessage_t M_NETWAITVOTES = { CURSOR_BOTTOMRIGHT, MENU_NULL, MA_None, };
static MenuMessage_t M_BUYDUKE = { CURSOR_BOTTOMRIGHT, MENU_EPISODE, MA_Return, };

static MenuTextForm_t M_ADULTPASSWORD = { NULL, "Enter Password:", MAXPWLOCKOUT, MTF_Password };
static MenuTextForm_t M_CHEATENTRY = { NULL, "Enter Cheat Code:", MAXCHEATLEN, 0 };
static MenuTextForm_t M_CHEAT_WARP = { NULL, "Enter Warp #:", 3, 0 };
static MenuTextForm_t M_CHEAT_SKILL = { NULL, "Enter Skill #:", 1, 0 };

#define MAKE_MENUFILESELECT(a, dir, b, c) { a, { &MMF_FileSelectLeft, &MMF_FileSelectRight }, { &MF_Minifont, &MF_Minifont }, dir, b, c, { NULL, NULL }, { 0, 0 }, { 3<<16, 3<<16 }, FNLIST_INITIALIZER, 0 }

static MenuFileSelect_t M_USERMAP = MAKE_MENUFILESELECT( "Select A User Map", "./usermaps/", "*.map", boardfilename );

static MenuFileSelect_t M_SOUND_SF2 = MAKE_MENUFILESELECT( "Select Sound Bank", "./", "*.sf2", sf2bankfile);

// MUST be in ascending order of MenuID enum values due to binary search
static Menu_t Menus[] = {
    { &M_MAIN, MENU_MAIN, MENU_CLOSE, MA_None, Menu },
    { &M_MAIN_INGAME, MENU_MAIN_INGAME, MENU_CLOSE, MA_None, Menu },
    { &M_NEWGAMEMODE, MENU_NEWGAMEMODE, MENU_MAIN, MA_Return, Menu },
    { &M_COOPPLAYERS, MENU_COOPPLAYERS, MENU_NEWGAMEMODE, MA_Return, Menu },
    { &M_DUKEMATCHSETUP, MENU_DUKEMATCHSETUP, MENU_NEWGAMEMODE, MA_Return, Menu },
    { &M_SURVIVALSETUP, MENU_SURVIVALSETUP, MENU_NEWGAMEMODE, MA_Return, Menu },
    { &M_EPISODE, MENU_EPISODE, MENU_NEWGAMEMODE, MA_Return, Menu },
    { &M_USERMAP, MENU_USERMAP, MENU_EPISODE, MA_Return, FileSelect },
    { &M_SKILL, MENU_SKILL, MENU_PREVIOUS, MA_Return, Menu },
#ifndef EDUKE32_SIMPLE_MENU
    { &M_GAMESETUP, MENU_GAMESETUP, MENU_OPTIONS, MA_Return, Menu },
#endif
    { &M_OPTIONS, MENU_OPTIONS, MENU_MAIN, MA_Return, Menu },
    { &M_VIDEOSETUP, MENU_VIDEOSETUP, MENU_DISPLAYSETUP, MA_Return, Menu },
    { &M_KEYBOARDSETUP, MENU_KEYBOARDSETUP, MENU_CONTROLS, MA_Return, Menu },
    { &M_MOUSESETUP, MENU_MOUSESETUP, MENU_KEYBOARDSETUP, MA_Return, Menu },
    { &M_JOYSTICKSETUP, MENU_JOYSTICKSETUP, MENU_CONTROLS, MA_Return, Menu },
    { &M_JOYSTICKBTNS, MENU_JOYSTICKBTNS, MENU_JOYSTICKSETUP, MA_Return, Menu },
    { &M_JOYSTICKAXES, MENU_JOYSTICKAXES, MENU_JOYSTICKADV, MA_Return, Menu },
    { &M_KEYBOARDKEYS, MENU_KEYBOARDKEYS, MENU_KEYBOARDSETUP, MA_Return, Menu },
    { &M_MOUSEBTNS, MENU_MOUSEBTNS, MENU_MOUSESETUP, MA_Return, Menu },
    { &M_JOYSTICKADV, MENU_JOYSTICKADV, MENU_JOYSTICKSETUP, MA_Return, Menu },
    { &M_JOYSTICKAXIS, MENU_JOYSTICKAXIS, MENU_JOYSTICKAXES, MA_Return, Menu },
#ifdef EDUKE32_ANDROID_MENU
    { &M_TOUCHSETUP, MENU_TOUCHSETUP, MENU_OPTIONS, MA_Return, Menu },
    { &M_TOUCHSENS, MENU_TOUCHSENS, MENU_TOUCHSETUP, MA_Return, Menu },
    { &M_TOUCHBUTTONS, MENU_TOUCHBUTTONS, MENU_TOUCHSETUP, MA_Return, Panel },
#endif
    { &M_PLAYERINPUT, MENU_PLAYERINPUT, MENU_CONTROLS, MA_Return, Menu },
    { &M_CONTROLS, MENU_CONTROLS, MENU_OPTIONS, MA_Return, Menu },
#ifdef USE_OPENGL
    { &M_RENDERERSETUP_POLYMOST, MENU_POLYMOST, MENU_DISPLAYSETUP, MA_Return, Menu },
#endif
    { &M_COLCORR, MENU_COLCORR, MENU_DISPLAYSETUP, MA_Return, Menu },
    { &M_COLCORR, MENU_COLCORR_INGAME, MENU_CLOSE, MA_Return, Menu },
    { &M_SCREENSETUP, MENU_SCREENSETUP, MENU_DISPLAYSETUP, MA_Return, Menu },
    { &M_DISPLAYSETUP, MENU_DISPLAYSETUP, MENU_OPTIONS, MA_Return, Menu },
#ifdef POLYMER
    { &M_RENDERERSETUP_POLYMER, MENU_POLYMER, MENU_DISPLAYSETUP, MA_Return, Menu },
#endif
    { &M_LOAD, MENU_LOAD, MENU_MAIN, MA_Return, Menu },
    { &M_SAVE, MENU_SAVE, MENU_MAIN, MA_Return, Menu },
    { &M_STORY, MENU_STORY, MENU_MAIN, MA_Return, Panel },
    { &M_F1HELP, MENU_F1HELP, MENU_MAIN, MA_Return, Panel },
    { &M_F1HELP2, MENU_F1HELP2, MENU_MAIN, MA_Return, Panel },
    { &M_QUIT, MENU_QUIT, MENU_PREVIOUS, MA_Return, Verify },
    { &M_QUITTOTITLE, MENU_QUITTOTITLE, MENU_PREVIOUS, MA_Return, Verify },
    { &M_QUIT, MENU_QUIT_INGAME, MENU_CLOSE, MA_None, Verify },
    { &M_NETHOST, MENU_NETSETUP, MENU_MAIN, MA_Return, Menu },
    { &M_NETWAITMASTER, MENU_NETWAITMASTER, MENU_MAIN, MA_Return, Message },
    { &M_NETWAITVOTES, MENU_NETWAITVOTES, MENU_MAIN, MA_Return, Message },
    { &M_SOUND, MENU_SOUND, MENU_OPTIONS, MA_Return, Menu },
    { &M_SOUND, MENU_SOUND_INGAME, MENU_CLOSE, MA_Return, Menu },
    { &M_SOUND_DEVSETUP, MENU_SOUND_DEVSETUP, MENU_SOUND, MA_Return, Menu },
    { &M_SOUND_SF2, MENU_SOUND_SF2, MENU_SOUND_DEVSETUP, MA_Return, FileSelect },
    { &M_CDPLAYER, MENU_CDPLAYER, MENU_SOUND, MA_Return, CdPlayer },
    { &M_SAVESETUP, MENU_SAVESETUP, MENU_OPTIONS, MA_Return, Menu },
    { &M_SAVECLEANVERIFY, MENU_SAVECLEANVERIFY, MENU_SAVESETUP, MA_None, Verify },
#ifdef EDUKE32_SIMPLE_MENU
    { &M_CHEATS, MENU_CHEATS, MENU_OPTIONS, MA_Return, Menu },
#else
    { &M_CHEATS, MENU_CHEATS, MENU_GAMESETUP, MA_Return, Menu },
#endif
    { &M_CHEATENTRY, MENU_CHEATENTRY, MENU_CHEATS, MA_None, TextForm },
    { &M_CHEAT_WARP, MENU_CHEAT_WARP, MENU_CHEATS, MA_None, TextForm },
    { &M_CHEAT_SKILL, MENU_CHEAT_SKILL, MENU_CHEATS, MA_None, TextForm },
    { &M_CREDITS, MENU_CREDITS, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS2, MENU_CREDITS2, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS3, MENU_CREDITS3, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS4, MENU_CREDITS4, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS5, MENU_CREDITS5, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS6, MENU_CREDITS6, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS7, MENU_CREDITS7, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS8, MENU_CREDITS8, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS9, MENU_CREDITS9, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS10, MENU_CREDITS10, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS11, MENU_CREDITS11, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS12, MENU_CREDITS12, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS13, MENU_CREDITS13, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS14, MENU_CREDITS14, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS15, MENU_CREDITS15, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS16, MENU_CREDITS16, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS17, MENU_CREDITS17, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS18, MENU_CREDITS18, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS19, MENU_CREDITS19, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS20, MENU_CREDITS20, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS21, MENU_CREDITS21, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS22, MENU_CREDITS22, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS23, MENU_CREDITS23, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS24, MENU_CREDITS24, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS25, MENU_CREDITS25, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS26, MENU_CREDITS26, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS27, MENU_CREDITS27, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS28, MENU_CREDITS28, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS29, MENU_CREDITS29, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS30, MENU_CREDITS30, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS31, MENU_CREDITS31, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS32, MENU_CREDITS32, MENU_MAIN, MA_Return, Panel },
    { &M_CREDITS33, MENU_CREDITS33, MENU_MAIN, MA_Return, Panel },
    { &M_LOADVERIFY, MENU_LOADVERIFY, MENU_LOAD, MA_None, Verify },
    { &M_LOADDELVERIFY, MENU_LOADDELVERIFY, MENU_LOAD, MA_None, Verify },
    { &M_NEWVERIFY, MENU_NEWVERIFY, MENU_PREVIOUS, MA_Return, Verify },
    { &M_SAVEVERIFY, MENU_SAVEVERIFY, MENU_SAVE, MA_None, Verify },
    { &M_SAVEDELVERIFY, MENU_SAVEDELVERIFY, MENU_SAVE, MA_None, Verify },
    { &M_COLCORRRESETVERIFY, MENU_COLCORRRESETVERIFY, MENU_COLCORR, MA_None, Verify },
    { &M_JOYSTANDARDVERIFY, MENU_JOYDEFAULTVERIFY, MENU_JOYSTICKSETUP, MA_None, Verify },
    { &M_ADULTPASSWORD, MENU_ADULTPASSWORD, MENU_GAMESETUP, MA_None, TextForm },
    { &M_RESETPLAYER, MENU_RESETPLAYER, MENU_CLOSE, MA_None, Verify },
    { &M_LEVELREPLAY, MENU_LEVELREPLAY, MENU_MAIN_INGAME, MA_Return, Menu },
    { &M_LEVELREPLAYVERIFY, MENU_LEVELREPLAYVERIFY, MENU_LEVELREPLAY, MA_None, Verify },
    { &M_BUYDUKE, MENU_BUYDUKE, MENU_EPISODE, MA_Return, Message },
    { &M_NETWORK, MENU_NETWORK, MENU_MAIN, MA_Return, Menu },
    { &M_PLAYER, MENU_PLAYER, MENU_OPTIONS, MA_Return, Menu },
    { &M_MACROS, MENU_MACROS, MENU_PLAYER, MA_Return, Menu },
    { &M_NETHOST, MENU_NETHOST, MENU_NETWORK, MA_Return, Menu },
    { &M_NETOPTIONS, MENU_NETOPTIONS, MENU_NETWORK, MA_Return, Menu },
    { &M_USERMAP, MENU_NETUSERMAP, MENU_NETOPTIONS, MA_Return, FileSelect },
    { &M_NETJOIN, MENU_NETJOIN, MENU_NETWORK, MA_Return, Menu },
    { &M_DHHUNTING, MENU_DHHUNTING, MENU_MAIN, MA_Return, Menu },
    { &M_DHTARGET, MENU_DHTARGET, MENU_MAIN, MA_Return, Menu },
    { &M_DHWEAPON, MENU_DHWEAPON, MENU_PREVIOUS, MA_Return, Menu },
    { &M_DHTROPHIES, MENU_DHTROPHIES, MENU_MAIN, MA_Return, Panel },
};

static CONSTEXPR const uint16_t numMenus = ARRAY_SIZE(Menus);

Menu_t *m_currentMenu = &Menus[0];
static Menu_t *m_previousMenu = &Menus[0];
static Menu_t * m_parentMenu;

MenuID_t g_currentMenu;
static MenuID_t g_previousMenu;

#define MenuMenu_ChangeEntryList(m, el)\
    do {\
        m.entrylist = el;\
        m.numEntries = ARRAY_SIZE(el);\
    } while (0)

static void MenuEntry_DisableOnCondition(MenuEntry_t * const entry, const int32_t condition)
{
    if (condition)
        entry->flags |= MEF_Disabled;
    else
        entry->flags &= ~MEF_Disabled;
}
static void MenuEntry_LookDisabledOnCondition(MenuEntry_t * const entry, const int32_t condition)
{
    if (condition)
        entry->flags |= MEF_LookDisabled;
    else
        entry->flags &= ~MEF_LookDisabled;
}
static void MenuEntry_HideOnCondition(MenuEntry_t * const entry, const int32_t condition)
{
    if (condition)
        entry->flags |= MEF_Hidden;
    else
        entry->flags &= ~MEF_Hidden;
}

static int32_t M_RunMenu_Menu(Menu_t *cm, MenuMenu_t *menu, MenuEntry_t *currentry, int32_t state, vec2_t origin, bool actually_draw = true);
static void Menu_EntryFocus(/*MenuEntry_t *entry*/);
static void Menu_UpdateSavePreviewForCurrentEntry(void);

static MenuEntry_t *Menu_AdjustForCurrentEntryAssignment(MenuMenu_t *menu)
{
    MenuEntry_t *currentry = menu->entrylist[menu->currentEntry];

    Menu_EntryFocus(/*currentry*/);

    if (currentry->ybottom - menu->scrollPos > klabs(menu->format->bottomcutoff))
        menu->scrollPos = currentry->ybottom - klabs(menu->format->bottomcutoff);
    else if (currentry->ytop - menu->scrollPos < menu->format->pos.y)
        menu->scrollPos = currentry->ytop - menu->format->pos.y;

    return currentry;
}

static MenuEntry_t *Menu_AdjustForCurrentEntryAssignmentBlind(MenuMenu_t *menu)
{
    M_RunMenu_Menu(nullptr, menu, nullptr, 0, { 0, 0 }, false);
    return Menu_AdjustForCurrentEntryAssignment(menu);
}

static int32_t SELECTDIR_z = 65536;

static ClockTicks m_menustarttics;
static int m_logosoundcnt = 0; // DN64 logo

#define RED_SPLIT_REALITY_LOGO_TICS 125
#define RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS 4

static int32_t Menu_RealityStartupLogoActive(void)
{
    return REALITY
        && g_currentMenu == MENU_MAIN
        && !(g_player[myconnectindex].ps->gm & MODE_GAME)
        && (int32_t)(totalclock - m_menustarttics) < RED_SPLIT_REALITY_LOGO_TICS;
}

static void Menu_SkipRealityStartupLogo(void);


static void Menu_PopulateJoystick(void)
{
    for (int i = 0; i < joystick.numButtons + 4*joystick.numHats + 2*joystick.isGameController; ++i)
    {
        if (i < joystick.numButtons)
        {
            if (i == CONTROLLER_BUTTON_START || !joyHasButton(i))
            {
                ME_JOYSTICKBTNS[i] ={};
                ME_JOYSTICKBTNS[i].flags = MEF_Hidden;
                continue;
            }

            auto const name = joyGetName(1, i);
            Bassert(name != nullptr);

            Bstrncpy(MenuJoystickNames[i], name, MAXJOYBUTTONSTRINGLENGTH);
        }
        else
        {
            if (joystick.numHats && i < joystick.numButtons + 4*joystick.numHats)
            {
                Bsnprintf(MenuJoystickNames[i], MAXJOYBUTTONSTRINGLENGTH, "Hat %d %s", ((i - joystick.numButtons) >> 2),
                          MenuJoystickHatDirections[((i - joystick.numButtons)) % 4]);
            }
            else if (joystick.isGameController)
            {
                auto const name = joyGetName(0, i - joystick.numButtons + 4);
                Bassert(name != nullptr);
                Bstrncpy(MenuJoystickNames[i], name, MAXJOYBUTTONSTRINGLENGTH);
            }
        }

        MEL_JOYSTICKBTNS[i] = &ME_JOYSTICKBTNS[i];
        ME_JOYSTICKBTNS[i] = ME_MOUSEJOYSETUPBTNS_TEMPLATE;
        ME_JOYSTICKBTNS[i].name = MenuJoystickNames[i];
        ME_JOYSTICKBTNS[i].entry = &MEO_JOYSTICKBTNS[i];
        MEO_JOYSTICKBTNS[i] = MEO_MOUSEJOYSETUPBTNS_TEMPLATE;

        if (i < joystick.numButtons + 4*joystick.numHats)
            MEO_JOYSTICKBTNS[i].data = &ud.config.JoystickFunctions[i][0];
        else if (joystick.isGameController)
            MEO_JOYSTICKBTNS[i].data = &ud.config.JoystickDigitalFunctions[i - joystick.numButtons - 4*joystick.numHats + 4][1];
    }

    M_JOYSTICKBTNS.numEntries = joystick.numButtons + 4*joystick.numHats + 2*joystick.isGameController;

    for (int i = 0; i < joystick.numAxes; ++i)
    {
        auto const name = joyGetName(0, i);
        Bassert(name != nullptr);
        ME_JOYSTICKAXES[i] = ME_JOYSTICKAXES_TEMPLATE;
        Bstrncpy(MenuJoystickAxes[i], name, MAXJOYBUTTONSTRINGLENGTH);
        ME_JOYSTICKAXES[i].name = MenuJoystickAxes[i];
        MEL_JOYSTICKAXES[i] = &ME_JOYSTICKAXES[i];
    }
    M_JOYSTICKAXES.numEntries = joystick.numAxes;
}

static void Menu_UpdateLoadSaveFont(void)
{
    MF_LoadSavefont = MF_Bluefont;

    constexpr int32_t loadSaveScale = 88;
    MF_LoadSavefont.zoom = scale(MF_Bluefont.zoom, loadSaveScale, 100);
    MF_LoadSavefont.cursorLeftPosition = scale(MF_Bluefont.cursorLeftPosition, loadSaveScale, 100);
    MF_LoadSavefont.cursorCenterPosition = scale(MF_Bluefont.cursorCenterPosition, loadSaveScale, 100);
    MF_LoadSavefont.cursorScale = scale(MF_Bluefont.cursorScale, loadSaveScale, 100);
    MF_LoadSavefont.cursorScale2 = scale(MF_Bluefont.cursorScale2, loadSaveScale, 100);
    MF_LoadSavefont.cursorScale3 = scale(MF_Bluefont.cursorScale3, loadSaveScale, 100);
}

/*
This function prepares data after ART and CON have been processed.
It also initializes some data in loops rather than statically at compile time.
*/
void Menu_Init(void)
{
    int32_t i, j, k;

    // prepare menu fonts
    // check if tilenum is -1 in case it was set in EVENT_SETDEFAULTS
    if ((unsigned)MF_Redfont.tilenum >= MAXTILES) MF_Redfont.tilenum = BIGALPHANUM;
    if ((unsigned)MF_Bluefont.tilenum >= MAXTILES) MF_Bluefont.tilenum = STARTALPHANUM;
    if ((unsigned)MF_Minifont.tilenum >= MAXTILES) MF_Minifont.tilenum = MINIFONT;
    MF_Redfont.emptychar.y = tilesiz[MF_Redfont.tilenum].y<<16;
    MF_Bluefont.emptychar.y = tilesiz[MF_Bluefont.tilenum].y<<16;
    MF_Minifont.emptychar.y = tilesiz[MF_Minifont.tilenum].y<<16;
    if (!minitext_lowercase)
        MF_Minifont.textflags |= TEXT_UPPERCASE;

    M_ResetReplayCampaignProgress();

    // prepare gamefuncs and keys
    MEOSN_Gamefuncs[0] = MenuGameFuncNone;
    MEOSV_Gamefuncs[0] = -1;
    k = 1;
    for (i = 0; i < NUMGAMEFUNCTIONS; ++i)
    {
        Bstrcpy(MenuGameFuncs[i], gamefunctions[i]);

        for (j = 0; j < MAXGAMEFUNCLEN; ++j)
            if (MenuGameFuncs[i][j] == '_')
                MenuGameFuncs[i][j] = ' ';

        if (gamefunctions[i][0] != '\0')
        {
            MEOSN_Gamefuncs[k] = MenuGameFuncs[i];
            MEOSV_Gamefuncs[k] = i;
            ++k;
        }
    }
    if (RR)
    {
        Bstrcpy(MenuGameFuncs[gamefunc_Holo_Duke], "Beer");
        Bstrcpy(MenuGameFuncs[gamefunc_Jetpack], "CowPie");
        Bstrcpy(MenuGameFuncs[gamefunc_NightVision], "Yeehaa");
        Bstrcpy(MenuGameFuncs[gamefunc_MedKit], "Whiskey");
        Bstrcpy(MenuGameFuncs[gamefunc_Steroids], "Moonshine");
        Bstrcpy(MenuGameFuncs[gamefunc_Quick_Kick], "Pee");
    }
    MEOS_Gamefuncs.numOptions = k;

    for (i = 0; i < NUMKEYS; ++i)
        MEOSN_Keys[i] = g_keyNameTable[i];
    MEOSN_Keys[NUMKEYS-1] = MenuKeyNone;


    // prepare episodes
    k = 0;
    for (i = 0; i < g_volumeCnt; ++i)
    {
        if (g_volumeNames[i][0])
        {
            if (!(g_volumeFlags[i] & EF_HIDEFROMSP))
            {
                MEL_EPISODE[i] = &ME_EPISODE[i];
                ME_EPISODE[i] = ME_EPISODE_TEMPLATE;
                ME_EPISODE[i].name = g_volumeNames[i];
            }

            // if (!(EpisodeFlags[i] & EF_HIDEFROMMP))
            {
                MEOSN_NetEpisodes[k] = g_volumeNames[i];
                MEOSV_NetEpisodes[k] = i;

                k++;
            }
        }

        // prepare levels
        MEOS_NETOPTIONS_LEVEL[i] = MEOS_NETOPTIONS_LEVEL_TEMPLATE;
        for (j = 0; j < MAXLEVELS; ++j)
        {
            MEOSN_NetLevels[i][j] = g_mapInfo[MAXLEVELS*i+j].name;
            if (g_mapInfo[i*MAXLEVELS+j].filename != NULL)
                MEOS_NETOPTIONS_LEVEL[i].numOptions = j+1;
        }
        MEOS_NETOPTIONS_LEVEL[i].optionNames = MEOSN_NetLevels[i];
    }
    if (REALITY)
    {
        M_EPISODE.numEntries = 3;
        for (j = 0; j < (int32_t)ARRAY_SIZE(MEOSV_DUKEMATCH_LEVELS); ++j)
        {
            int32_t const levelNum = MEOSV_DUKEMATCH_LEVELS[j];
            char const * const levelName = g_mapInfo[levelNum].name;
            if (levelName != nullptr && levelName[0] != '\0')
                MEOSN_DUKEMATCH_LEVELS[j] = levelName;
        }
        // STARLIGHT MALL, the last map: offered only when dn64newepisode.pk3 has its map. Its name is
        // the one dn64newepisode.txt gives (g_mapInfo above, as RT_LevelName returns it).
        int32_t const mallLevel = MEOSV_DUKEMATCH_LEVELS[ARRAY_SIZE(MEOSV_DUKEMATCH_LEVELS) - 1];
        MEOS_DUKEMATCH_LEVEL.numOptions = (int32_t)ARRAY_SIZE(MEOSV_DUKEMATCH_LEVELS) - !RT_CustomLevelExists(mallLevel);
        for (j = 0; j < (int32_t)ARRAY_SIZE(MEOSV_SURVIVAL_LEVELS); ++j)
        {
            int32_t const levelNum = MEOSV_SURVIVAL_LEVELS[j];
            char const * const levelName = g_mapInfo[levelNum].name;
            if (levelName != nullptr && levelName[0] != '\0')
                MEOSN_SURVIVAL_LEVELS[j] = levelName;
        }
        MEOS_SURVIVAL_LEVEL.numOptions = (int32_t)ARRAY_SIZE(MEOSV_SURVIVAL_LEVELS) - !RT_CustomLevelExists(mallLevel);
    }
    else
    {
        M_EPISODE.numEntries = g_volumeCnt+2;
        MEL_EPISODE[g_volumeCnt] = &ME_Space4_Redfont;
        MEL_EPISODE[g_volumeCnt+1] = &ME_EPISODE_USERMAP;
    }
    MEOSN_NetEpisodes[k] = MenuUserMap;
    MEOSV_NetEpisodes[k] = MAXVOLUMES;
    MEOS_NETOPTIONS_EPISODE.numOptions = k + 1;
    NetEpisode = MEOSV_NetEpisodes[0];
    MMF_Top_Episode.pos.y = (58 + (3-k)*6)<<16;
    if (g_skillCnt == 0)
        MEO_EPISODE.linkID = MENU_NULL;
    M_EPISODE.currentEntry = ud.default_volume;

    // prepare skills
    k = -1;
    for (i = 0; i < g_skillCnt && g_skillNames[i][0]; ++i)
    {
        MEL_SKILL[i] = &ME_SKILL[i];
        ME_SKILL[i] = ME_SKILL_TEMPLATE;
        ME_SKILL[i].name = g_skillNames[i];

        MEOSN_NetSkills[i] = g_skillNames[i];

        k = i;
    }
    ++k;
    M_SKILL.numEntries = g_skillCnt; // k;
    MEOS_NETOPTIONS_MONSTERS.numOptions = g_skillCnt + 1; // k+1;
    MEOSN_NetSkills[g_skillCnt] = MenuSkillNone;
    MMF_Top_Skill.pos.y = (58 + (4-g_skillCnt)*6)<<16;
    M_SKILL.currentEntry = ud.default_skill;
    Menu_AdjustForCurrentEntryAssignmentBlind(&M_SKILL);

    // prepare multiplayer gametypes
    k = -1;
    for (i = 0; i < MAXGAMETYPES; ++i)
        if (g_gametypeNames[i][0])
        {
            MEOSN_NetGametypes[i] = g_gametypeNames[i];
            k = i;
        }
    ++k;
    MEOS_NETOPTIONS_GAMETYPE.numOptions = k;

    // prepare cheats
    for (i = 0; i < NUMCHEATFUNCS; ++i)
        MEL_CHEATS[i+1] = &ME_CheatCodes[i];

    // prepare text chat macros
    for (i = 0; i < MAXRIDECULE; ++i)
    {
        MEL_MACROS[i] = &ME_MACROS[i];
        ME_MACROS[i] = ME_MACROS_TEMPLATE;
        ME_MACROS[i].entry = &MEO_MACROS[i];
        MEO_MACROS[i] = MEO_MACROS_TEMPLATE;

        MEO_MACROS[i].variable = ud.ridecule[i];
    }

    // prepare input
    for (i = 0; i < NUMGAMEFUNCTIONS; ++i)
    {
        if (MenuGameFuncs[i][0] == '\0')
        {
            MEL_KEYBOARDSETUPFUNCS[i] = NULL;
            continue;
        }

        MEL_KEYBOARDSETUPFUNCS[i] = &ME_KEYBOARDSETUPFUNCS[i];
        ME_KEYBOARDSETUPFUNCS[i] = ME_KEYBOARDSETUPFUNCS_TEMPLATE;
        ME_KEYBOARDSETUPFUNCS[i].name = MenuGameFuncs[i];
        ME_KEYBOARDSETUPFUNCS[i].entry = &MEO_KEYBOARDSETUPFUNCS[i];
        MEO_KEYBOARDSETUPFUNCS[i] = MEO_KEYBOARDSETUPFUNCS_TEMPLATE;
        MEO_KEYBOARDSETUPFUNCS[i].column[0] = &ud.config.KeyboardKeys[i][0];
        MEO_KEYBOARDSETUPFUNCS[i].column[1] = &ud.config.KeyboardKeys[i][1];
    }
    M_KEYBOARDKEYS.numEntries = NUMGAMEFUNCTIONS;
    for (i = 0; i < MENUMOUSEFUNCTIONS; ++i)
    {
        MEL_MOUSESETUPBTNS[i] = &ME_MOUSESETUPBTNS[i];
        ME_MOUSESETUPBTNS[i] = ME_MOUSEJOYSETUPBTNS_TEMPLATE;
        ME_MOUSESETUPBTNS[i].name = MenuMouseNames[i];
        ME_MOUSESETUPBTNS[i].entry = &MEO_MOUSESETUPBTNS[i];
        MEO_MOUSESETUPBTNS[i] = MEO_MOUSEJOYSETUPBTNS_TEMPLATE;
        MEO_MOUSESETUPBTNS[i].data = &ud.config.MouseFunctions[MenuMouseDataIndex[i][0]][MenuMouseDataIndex[i][1]];
    }

    Menu_PopulateJoystick();

    // prepare video setup
    for (i = 0; i < validmodecnt; ++i)
    {
        for (j = 0; j < MEOS_VIDEOSETUP_RESOLUTION.numOptions; ++j)
        {
            if (validmode[i].xdim == resolution[j].xdim && validmode[i].ydim == resolution[j].ydim)
            {
                resolution[j].flags |= validmode[i].fs ? RES_FS : RES_WIN;
                Bsnprintf(resolution[j].name, MAXRESOLUTIONSTRINGLENGTH, "%d x %d%s", resolution[j].xdim, resolution[j].ydim, (resolution[j].flags & RES_FS) ? "" : "Win");
                MEOSN_VIDEOSETUP_RESOLUTION[j] = resolution[j].name;
                if (validmode[i].bpp > resolution[j].bppmax)
                    resolution[j].bppmax = validmode[i].bpp;
                break;
            }
        }

        if (j == MEOS_VIDEOSETUP_RESOLUTION.numOptions) // no match found
        {
            resolution[j].xdim = validmode[i].xdim;
            resolution[j].ydim = validmode[i].ydim;
            resolution[j].bppmax = validmode[i].bpp;
            resolution[j].flags = validmode[i].fs ? RES_FS : RES_WIN;
            Bsnprintf(resolution[j].name, MAXRESOLUTIONSTRINGLENGTH, "%d x %d%s", resolution[j].xdim, resolution[j].ydim, (resolution[j].flags & RES_FS) ? "" : "Win");
            MEOSN_VIDEOSETUP_RESOLUTION[j] = resolution[j].name;
            ++MEOS_VIDEOSETUP_RESOLUTION.numOptions;
        }
    }

    // prepare sound setup
    if (WW2GI)
        ME_SOUND_DUKETALK.name = "GI talk:";
    else if (NAM)
        ME_SOUND_DUKETALK.name = "Grunt talk:";

#if 0
    if (FURY)
    {
        MF_Redfont.between.x = 2<<16;
        MF_Redfont.cursorScale = 32768;
        MF_Redfont.zoom = 16384;
        MF_Bluefont.zoom = 16384;

        // hack; should swap out pointers
        MF_Minifont = MF_Bluefont;

        MMF_Top_Main.pos.x = 40<<16;
        MMF_Top_Main.pos.y = 130<<16;
        MMF_Top_Main.bottomcutoff = 190<<16;
        M_OPTIONS.format = &MMF_Top_Main;

        MEF_MainMenu.width = MEF_OptionsMenu.width = -(160<<16);
        MEF_MainMenu.marginBottom = 7<<16;

        M_OPTIONS.title = NoTitle;

        SELECTDIR_z = 16384;
    }
#endif

    if (RR)
    {
        MF_Redfont.zoom = 32768;
        MF_Redfont.emptychar.x <<= 1;
        MF_Redfont.cursorScale = 13107;
        MF_Redfont.cursorScale2 = 6553;
        //MF_Redfont.emptychar.y <<= 1;
        MF_Bluefont.zoom = 32768;
        MF_Bluefont.emptychar.x <<= 1;
        MF_Bluefont.cursorScale = 6553;
        MF_Bluefont.cursorScale2 = 6553;
        //MF_Bluefont.emptychar.y <<= 1;
        MF_Minifont.zoom = 32768;
        MF_Minifont.emptychar.x <<= 1;
        MF_Minifont.cursorScale = 6553;
        MF_Minifont.cursorScale2 = 6553;
        //MF_Minifont.emptychar.y <<= 1;
        ME_SOUND_DUKETALK.name = "Leonard Talk:";
    }
    else if (NAPALM)
    {
        ME_SOUND_DUKETALK.name = "NAPALM Talk:";
    }
    else if (NAM)
    {
        ME_SOUND_DUKETALK.name = "NAM Talk:";
    }

    // prepare shareware
    if (VOLUMEONE)
    {
        // blue out episodes beyond the first
        for (i = 1; i < g_volumeCnt; ++i)
        {
            if (MEL_EPISODE[i])
            {
                ME_EPISODE[i].entry = &MEO_EPISODE_SHAREWARE;
                ME_EPISODE[i].flags |= MEF_LookDisabled;
            }
        }
        M_EPISODE.numEntries = g_volumeCnt; // remove User Map (and spacer)
        MEOS_NETOPTIONS_EPISODE.numOptions = 1;
        MenuEntry_DisableOnCondition(&ME_NETOPTIONS_EPISODE, 1);
    }

    if (RR)
    {
        MEL_SOUND[0] = &ME_SOUND_CDPLAYER;
        MEL_SOUND[1] = &ME_SOUND;
        M_CREDITS.title = M_CREDITS2.title = M_CREDITS3.title = s_Credits;
        M_CREDITS3.nextID = MENU_CREDITS4;
        M_STORY.previousID = M_STORY.nextID = MENU_F1HELP;
        if (RRRA)
        {
            M_CREDITS31.previousID = MENU_CREDITS30;
            M_STORY.previousID = MENU_F1HELP2;
            M_F1HELP.nextID = MENU_F1HELP2;
        }
        else
        {
            M_CREDITS31.previousID = MENU_CREDITS23;
            M_CREDITS23.nextID = MENU_CREDITS31;
        }
    }
    // prepare pre-Atomic
    else if (!VOLUMEALL || !PLUTOPAK)
    {
        // prepare credits
        M_CREDITS.title = M_CREDITS2.title = M_CREDITS3.title = s_Credits;
    }

    if (DEER)
    {
        MEL_MAIN[0] = &ME_MAIN_DHHUNTING;
        MEL_MAIN[1] = &ME_MAIN_DHTARGET;
        MEL_MAIN[2] = &ME_MAIN_DHTROPHIES;
        MEL_MAIN[3] = &ME_MAIN_OPTIONS;
        MEL_MAIN[4] = &ME_MAIN_HELP;
        M_MAIN.format = &MMF_Top_MainDH;

        MEL_MAIN_INGAME[0] = &ME_MAIN_RESUMEGAME;
        MEL_MAIN_INGAME[1] = &ME_MAIN_DHTROPHIES;
        MEL_MAIN_INGAME[2] = &ME_MAIN_OPTIONS;
        MEL_MAIN_INGAME[3] = &ME_MAIN_HELP;
        MEL_MAIN_INGAME[4] = &ME_MAIN_QUITTOTITLE;
        MEL_MAIN_INGAME[5] = &ME_MAIN_QUITGAME;
        M_MAIN_INGAME.numEntries = 6;

        ME_MAIN_RESUMEGAME.name = "Keep Huntin'";

        MMF_Top_Episode.pos.y = 102 << 16;
        MMF_Top_Episode.bottomcutoff = -(180 << 16);
        MMF_Top_Skill.pos.y = 102 << 16;
        MMF_Top_Skill.bottomcutoff = -(200 << 16);
    }

    if (REALITY)
    {
        MEL_MAIN[0] = &ME_MAIN_NEWGAME;
        MEL_MAIN[1] = &ME_MAIN_LOADGAME;
        MEL_MAIN[2] = &ME_MAIN_OPTIONS;
        MEL_MAIN[3] = &ME_MAIN_QUIT;
        MEL_MAIN[4] = &ME_MAIN_HELP;
        M_MAIN.numEntries = 4;
        M_MAIN.format = &MMF_Top_MainRT;
        M_COOPPLAYERS.format = &MMF_CoopPlayersRT;
        M_SKILL.format = &MMF_Top_SkillRT;
        M_OPTIONS.format = &MMF_Top_OptionsRT;

        MEL_MAIN_INGAME[0] = &ME_MAIN_LEVELS;
        MEL_MAIN_INGAME[1] = &ME_MAIN_NEWGAME_INGAME;
        MEL_MAIN_INGAME[2] = &ME_MAIN_SAVEGAME;
        MEL_MAIN_INGAME[3] = &ME_MAIN_LOADGAME;
        MEL_MAIN_INGAME[4] = &ME_MAIN_OPTIONS;
        MEL_MAIN_INGAME[5] = &ME_MAIN_QUITTOTITLE;
        MEL_MAIN_INGAME[6] = &ME_MAIN_QUITGAME;
        M_MAIN_INGAME.numEntries = 7;

        MF_Redfont.pal_selected = 6;
        MF_Redfont.pal_deselected = 0;
        MF_Redfont.pal_disabled = 0;

        MF_Redfont.pal_selected_right = 6;
        MF_Redfont.pal_deselected_right = 0;
        MF_Redfont.pal_disabled_right = 0;

        MF_Redfont.shade_deselected = 0;
        MF_Redfont.shade_disabled = 17;
        
        ud.menutitle_pal = 2;
        ud.menu_slidebarz = 49152;
        ud.menu_slidebarmargin = 0;
        ud.menu_slidecursorz = 49152;

        MF_Minifont = MF_Bluefont;

        MF_Minifont.zoom = 32768;

        for (int i = 0; i < M_GAMESETUP.numEntries; i++)
        {
            if (MEL_GAMESETUP[i] == &ME_GAMESETUP_AIM_AUTO)
                MEL_GAMESETUP[i] = &ME_GAMESETUP_AIM_AUTO_DN64;
        }
    }

    Menu_UpdateReplayLevelFonts();
    Menu_UpdateLoadSaveFont();
}

static void Menu_Run(Menu_t *cm, vec2_t origin);


static void Menu_BlackRectangle(int32_t x, int32_t y, int32_t width, int32_t height, int32_t orientation);

static int32_t RedSplit_PlayerSetupPlayer(void)
{
    return clamp<int32_t>(g_redSplitPlayerSetupPlayer, 0, MAXPLAYERS - 1);
}

static void RedSplit_DefaultPlayerName(int32_t const playerNum, char * const buf, size_t const bufSize)
{
    Bsnprintf(buf, bufSize, "Player %d", playerNum + 1);
}

static void RedSplit_SyncPlayerSetupMenuData(void)
{
    int32_t const playerNum = RedSplit_PlayerSetupPlayer();
    DukePlayer_t * const ps = g_player[playerNum].ps;

    if (g_player[playerNum].user_name[0] == '\0')
    {
        if (playerNum == myconnectindex && szPlayerName[0] != '\0')
            Bstrncpyz(g_player[playerNum].user_name, szPlayerName, sizeof(g_player[playerNum].user_name));
        else
            RedSplit_DefaultPlayerName(playerNum, g_player[playerNum].user_name, sizeof(g_player[playerNum].user_name));
    }

    if (MEO_PLAYER_NAME.editfield == nullptr)
        Bstrncpyz(szPlayerName, g_player[playerNum].user_name, sizeof(szPlayerName));

    ud.color = g_player[playerNum].pcolor;
    ud.team = g_player[playerNum].pteam;

    if (ps != nullptr)
    {
        // Players 2-4 who have not chosen Equip pickups get player 1's when a game starts: show that.
        if (playerNum > 0 && !g_redSplitWeaponSwitchSet[playerNum] && g_player[0].ps != nullptr)
            ps->weaponswitch = (ps->weaponswitch & ~(1 | 4)) | (g_player[0].ps->weaponswitch & 1);
        ud.weaponswitch = (ud.weaponswitch & ~(1 | 4)) | (ps->weaponswitch & 1);
    }
}

static void RedSplit_ApplyPlayerSetupMenuData(void)
{
    int32_t const playerNum = RedSplit_PlayerSetupPlayer();
    DukePlayer_t * const ps = g_player[playerNum].ps;

    if (szPlayerName[0] == '\0')
        RedSplit_DefaultPlayerName(playerNum, szPlayerName, sizeof(szPlayerName));

    Bstrncpyz(g_player[playerNum].user_name, szPlayerName, sizeof(g_player[playerNum].user_name));

    g_player[playerNum].pcolor = ud.color;
    g_player[playerNum].pteam = ud.team;

    if (ps != nullptr)
    {
        ps->palookup = g_player[playerNum].pcolor;
        ps->team = g_player[playerNum].pteam;

        // Only when Equip pickups itself was changed, not the color, team or name.
        if ((ps->weaponswitch & 1) != (ud.weaponswitch & 1))
        {
            ps->weaponswitch = (ps->weaponswitch & ~(1 | 4)) | (ud.weaponswitch & 1);
            if (playerNum > 0)
                g_redSplitWeaponSwitchSet[playerNum] = 1;
        }

        if ((unsigned)ps->i < MAXSPRITES && sprite[ps->i].picnum == APLAYER && sprite[ps->i].pal != 1)
            sprite[ps->i].pal = g_player[playerNum].pcolor;
    }
}

// Player Setup edits players 2-4 through player 1's own settings (ud.color, ud.team,
// szPlayerName, ud.weaponswitch). When it is left, select player 1 again so those hold
// player 1's values before anything saves or applies them.
static void RedSplit_LeavePlayerSetup(void)
{
    if (g_currentMenu != MENU_PLAYER)
        return;

    g_redSplitPlayerSetupPlayer = 0;
    RedSplit_SyncPlayerSetupMenuData();
}

// A setting changed in the menus is written (rednukem.cfg and settings.cfg, as the exit save does)
// once the menu is closed, or a second after the last change while it stays open: the Xbox app is
// suspended and then terminated, it hardly ever gets to the exit save (G_Shutdown).
static int32_t  m_settingsChanged;
static uint32_t m_settingsChangedTime;

static void Menu_SettingsChanged(void)
{
    m_settingsChanged = 1;
    m_settingsChangedTime = timerGetTicks();
}

// Every frame, from M_DisplayMenus.
static void Menu_SaveChangedSettings(void)
{
    // Not while Player Setup shows player 2-4 through player 1's settings.
    if (!m_settingsChanged || g_redSplitPlayerSetupPlayer != 0)
        return;

    if ((g_player[myconnectindex].ps->gm & MODE_MENU) && timerGetTicks() - m_settingsChangedTime < 1000)
        return;

    m_settingsChanged = 0;
    CONFIG_WriteSetup(2);  // 2: the config stays loaded, the game goes on
}

static int32_t RedSplit_ControllerSetupPlayer(void)
{
    g_redSplitControllerSetupPlayer = clamp<int32_t>(g_redSplitControllerSetupPlayer, 0, 3);
    return g_redSplitControllerSetupPlayer;
}

static void RedSplit_SyncControllerSetupMenuData(void)
{
    int32_t const playerNum = RedSplit_ControllerSetupPlayer();

    if (REALITY)
    {
        MEO_JOYSTICK_LOOKXSCALE.variable = &g_redSplitLookSensitivityX[playerNum];
        MEO_JOYSTICK_LOOKXSCALE.min = 1;
        MEO_JOYSTICK_LOOKXSCALE.max = 10;
        MEO_JOYSTICK_LOOKXSCALE.onehundredpercent = 5;
        MEO_JOYSTICK_LOOKXSCALE.steps = 10;
        MEO_JOYSTICK_LOOKXSCALE.flags = DisplayTypeInteger | EnforceIntervals;

        MEO_JOYSTICK_LOOKYSCALE.variable = &g_redSplitLookSensitivityY[playerNum];
        MEO_JOYSTICK_LOOKYSCALE.min = 1;
        MEO_JOYSTICK_LOOKYSCALE.max = 10;
        MEO_JOYSTICK_LOOKYSCALE.onehundredpercent = 3;
        MEO_JOYSTICK_LOOKYSCALE.steps = 10;
        MEO_JOYSTICK_LOOKYSCALE.flags = DisplayTypeInteger | EnforceIntervals;

        MEO_JOYSTICK_LOOKINVERT.data = &g_redSplitInvertAim[playerNum];

        MEO_JOYSTICK_VIEW_CENTERING.variable = &g_redSplitViewCentering[playerNum];
        MEO_JOYSTICK_VIEW_CENTERING.min = 0;
        MEO_JOYSTICK_VIEW_CENTERING.max = 3;
        MEO_JOYSTICK_VIEW_CENTERING.onehundredpercent = 0;
        MEO_JOYSTICK_VIEW_CENTERING.steps = 4;
        MEO_JOYSTICK_VIEW_CENTERING.flags = DisplayTypeInteger | EnforceIntervals;
        return;
    }

    MEO_JOYSTICK_LOOKXSCALE.min = 0;
    MEO_JOYSTICK_LOOKXSCALE.max = 131072;
    MEO_JOYSTICK_LOOKXSCALE.onehundredpercent = 131072;
    MEO_JOYSTICK_LOOKXSCALE.steps = 101;
    MEO_JOYSTICK_LOOKXSCALE.flags = DisplayTypePercent | EnforceIntervals;

    MEO_JOYSTICK_LOOKYSCALE.min = 0;
    MEO_JOYSTICK_LOOKYSCALE.max = 131072;
    MEO_JOYSTICK_LOOKYSCALE.onehundredpercent = 131072;
    MEO_JOYSTICK_LOOKYSCALE.steps = 101;
    MEO_JOYSTICK_LOOKYSCALE.flags = DisplayTypePercent | EnforceIntervals;

    MEO_JOYSTICK_VIEW_CENTERING.variable = &ud.config.JoystickViewCentering;
    MEO_JOYSTICK_VIEW_CENTERING.min = 0;
    MEO_JOYSTICK_VIEW_CENTERING.max = 8;
    MEO_JOYSTICK_VIEW_CENTERING.onehundredpercent = 0;
    MEO_JOYSTICK_VIEW_CENTERING.steps = 5;
    MEO_JOYSTICK_VIEW_CENTERING.flags = 0;

    for (int i=0;i<MAXJOYAXES;i++)
    {
        if (ud.config.JoystickAnalogueAxes[i] == analog_turning)
        {
            MEO_JOYSTICK_LOOKXSCALE.variable = &ud.config.JoystickAnalogueScale[i];
            g_turnAxis = i;
            break;
        }
    }

    for (int i=0;i<MAXJOYAXES;i++)
    {
        if (ud.config.JoystickAnalogueAxes[i] == analog_lookingupanddown)
        {
            MEO_JOYSTICK_LOOKYSCALE.variable = &ud.config.JoystickAnalogueScale[i];
            MEO_JOYSTICK_LOOKINVERT.data     = &ud.config.JoystickAnalogueInvert[i];
            g_lookAxis = i;
            break;
        }
    }
}

/*
At present, no true difference is planned between Menu_Pre() and Menu_PreDraw().
They are separate for purposes of organization.
*/

static void Menu_Pre(MenuID_t cm)
{
    int32_t i;
    DukePlayer_t *ps = g_player[myconnectindex].ps;

    switch (cm)
    {
    case MENU_PLAYER:
        RedSplit_SyncPlayerSetupMenuData();
        break;

    case MENU_DUKEMATCHSETUP:
        // One limit row, matching the match type.
        MenuEntry_HideOnCondition(&ME_DUKEMATCH_TIMELIMIT, g_redSplitPendingDukeMatchType != DM_TYPE_TIMELIMIT);
        MenuEntry_HideOnCondition(&ME_DUKEMATCH_FRAGLIMIT, g_redSplitPendingDukeMatchType != DM_TYPE_FRAGLIMIT);
        MenuEntry_HideOnCondition(&ME_DUKEMATCH_LIVES, g_redSplitPendingDukeMatchType != DM_TYPE_SURVIVOR);
        Menu_PlaceLevelSetupRows(&M_DUKEMATCHSETUP, &ME_DUKEMATCH_LEVEL, &ME_DUKEMATCH_START);
        break;

    case MENU_SURVIVALSETUP:
        Menu_PlaceLevelSetupRows(&M_SURVIVALSETUP, &ME_SURVIVAL_LEVEL, &ME_SURVIVAL_START);
        break;

    case MENU_MAIN_INGAME:
        MenuEntry_DisableOnCondition(&ME_MAIN_LOADGAME, (RRRA && ud.player_skill == 4) || (RR && !RRRA && ud.player_skill == 5));
        MenuEntry_DisableOnCondition(&ME_MAIN_SAVEGAME, ud.recstat == 2 || (RRRA && ud.player_skill == 4) || (RR && !RRRA && ud.player_skill == 5) || g_survivalMode);
        // Greyed out (not hidden) in Survival and in a Duke Match: hiding the first entry of the
        // pause list used to leave the cursor on nothing.
        MenuEntry_HideOnCondition(&ME_MAIN_LEVELS, !Menu_CanUseReplayLevels() && !g_survivalMode && !g_redSplitDukeMatchMode);
        MenuEntry_DisableOnCondition(&ME_MAIN_LEVELS, g_survivalMode || g_redSplitDukeMatchMode);
        MenuEntry_DisableOnCondition(&ME_MAIN_QUITTOTITLE, g_netServer || numplayers > 1);
        fallthrough__;
    case MENU_MAIN:
        if (REALITY)
        {
            ME_MAIN_NEWGAME.entry = &MEO_MAIN_NEWGAME;
            ME_MAIN_NEWGAME_INGAME.entry = &MEO_MAIN_NEWGAME_INGAME;
        }
        else if ((g_netServer || ud.multimode > 1) && ud.recstat != 2)
        {
            ME_MAIN_NEWGAME.entry = &MEO_MAIN_NEWGAME_NETWORK;
            ME_MAIN_NEWGAME_INGAME.entry = &MEO_MAIN_NEWGAME_NETWORK;
        }
        else
        {
            ME_MAIN_NEWGAME.entry = &MEO_MAIN_NEWGAME;
            ME_MAIN_NEWGAME_INGAME.entry = &MEO_MAIN_NEWGAME_INGAME;
        }
        break;

    case MENU_GAMESETUP:
        // The co-op setting: a Survival game has its own (Survival Options), so the row is hidden
        // while one runs (it read ON with Survival's friendly fire off).
        MenuEntry_HideOnCondition(&ME_GAMESETUP_FRIENDLYFIRE, g_survivalMode);
#ifdef REDNUKEM_DESKTOP_WIN32
        Menu_UpdateRednukemUpdateCheck();
        ME_GAMESETUP_INSTALLUPDATE.name = Menu_RednukemInstallUpdateLabel();
        MenuEntry_HideOnCondition(&ME_GAMESETUP_INSTALLUPDATE, g_redUpdateInstallAvailable == RED_UPDATE_INSTALL_NONE);
        MenuEntry_DisableOnCondition(&ME_GAMESETUP_INSTALLUPDATE, g_redUpdateDownloadThread != nullptr);
#endif
        break;

#ifdef USE_OPENGL
    case MENU_DISPLAYSETUP:
        if (REALITY)
            MenuMenu_ChangeEntryList(M_DISPLAYSETUP, MEL_DISPLAYSETUP_RT);
        else if (videoGetRenderMode() == REND_CLASSIC)
            MenuMenu_ChangeEntryList(M_DISPLAYSETUP, MEL_DISPLAYSETUP);
#ifdef POLYMER
        else if (videoGetRenderMode() == REND_POLYMER)
            MenuMenu_ChangeEntryList(M_DISPLAYSETUP, MEL_DISPLAYSETUP_GL_POLYMER);
#endif
        else
            MenuMenu_ChangeEntryList(M_DISPLAYSETUP, MEL_DISPLAYSETUP_GL);

        MEO_SCREENSETUP_SCREENSIZE.steps = !(ud.statusbarflags & STATUSBAR_NONONE) +
                                           !(ud.statusbarflags & STATUSBAR_NOMODERN) +
                                           !(ud.statusbarflags & STATUSBAR_NOMINI) * (ud.statusbarrange + 1) +
                                           !(ud.statusbarflags & STATUSBAR_NOOVERLAY) +
                                           !(ud.statusbarflags & STATUSBAR_NOFULL) +
                                           !(ud.statusbarflags & STATUSBAR_NOSHRINK) * 14;
        MEO_SCREENSETUP_SCREENSIZE.max = MEO_SCREENSETUP_SCREENSIZE.steps - 1;
        MenuEntry_DisableOnCondition(&ME_SCREENSETUP_SCREENSIZE, (MEO_SCREENSETUP_SCREENSIZE.steps < 2));

        vpsize = !(ud.statusbarflags & STATUSBAR_NONONE) +
                 (ud.screen_size >= 4 && !(ud.statusbarflags & STATUSBAR_NOMODERN)) +
                 (ud.screen_size >= 4 && ud.althud == 0 && !(ud.statusbarflags & STATUSBAR_NOMINI)) * (ud.statusbarcustom + 1) +
                 (ud.screen_size >= 8 && !(ud.statusbarflags & STATUSBAR_NOOVERLAY)) +
                 (ud.screen_size >= 8 && ud.statusbarmode == 0 && !(ud.statusbarflags & STATUSBAR_NOFULL)) +
                 (ud.screen_size > 8 && !(ud.statusbarflags & STATUSBAR_NOSHRINK)) * ((ud.screen_size - 8) >> 2)
                 -1;
        if (REALITY)
        {
            for (i = (int32_t) ARRAY_SIZE(MEOSV_DISPLAYSETUP_ANISOTROPY) - 1; i >= 0; --i)
            {
                if (MEOSV_DISPLAYSETUP_ANISOTROPY[i] <= glinfo.maxanisotropy)
                {
                    MEOS_DISPLAYSETUP_ANISOTROPY.numOptions = i + 1;
                    break;
                }
            }
        }
#ifdef TEXFILTER_MENU_OPTIONS
        else if (videoGetRenderMode() != REND_CLASSIC)
        {
            //POGOTODO: allow setting anisotropy again while r_useindexedcolortextures is set when support is added down the line
            // don't allow setting anisotropy or changing palette emulation while in POLYMOST and r_useindexedcolortextures is enabled
            MenuEntry_DisableOnCondition(&ME_DISPLAYSETUP_ANISOTROPY, videoGetRenderMode() == REND_POLYMOST && r_useindexedcolortextures);
#ifdef EDUKE32_SIMPLE_MENU
            MenuEntry_DisableOnCondition(&ME_DISPLAYSETUP_PALETTEEMULATION, videoGetRenderMode() == REND_POLYMOST && r_useindexedcolortextures);
#endif

            for (i = (int32_t) ARRAY_SIZE(MEOSV_DISPLAYSETUP_ANISOTROPY) - 1; i >= 0; --i)
            {
                if (MEOSV_DISPLAYSETUP_ANISOTROPY[i] <= glinfo.maxanisotropy)
                {
                    MEOS_DISPLAYSETUP_ANISOTROPY.numOptions = i + 1;
                    break;
                }
            }
        }
#endif
        break;

    case MENU_POLYMER:
    case MENU_POLYMOST:
        MenuEntry_DisableOnCondition(&ME_RENDERERSETUP_TEXQUALITY, !usehightile);
        MenuEntry_DisableOnCondition(&ME_RENDERERSETUP_PRECACHE, !usehightile);
# ifndef EDUKE32_GLES
        MenuEntry_DisableOnCondition(&ME_RENDERERSETUP_TEXCACHE, !(glusetexcompr && usehightile));
# endif
# ifdef USE_GLEXT
        MenuEntry_DisableOnCondition(&ME_RENDERERSETUP_DETAILTEX, !usehightile);
        MenuEntry_DisableOnCondition(&ME_RENDERERSETUP_GLOWTEX, !usehightile);
# endif
        break;
#endif

    case MENU_VIDEOSETUP:
    {
        Bmemset(resolution, 0, sizeof(resolution));
        MEOS_VIDEOSETUP_RESOLUTION.numOptions = 0;

        // prepare video setup
        for (int i = 0; i < validmodecnt; ++i)
        {
            int j;

            for (j = 0; j < MEOS_VIDEOSETUP_RESOLUTION.numOptions; ++j)
            {
                if (validmode[i].xdim == resolution[j].xdim && validmode[i].ydim == resolution[j].ydim)
                {
                    resolution[j].flags |= validmode[i].fs ? RES_FS : RES_WIN;
                    Bsnprintf(resolution[j].name, MAXRESOLUTIONSTRINGLENGTH, "%d x %d%s", resolution[j].xdim, resolution[j].ydim, (resolution[j].flags & RES_FS) ? "" : "Win");
                    MEOSN_VIDEOSETUP_RESOLUTION[j] = resolution[j].name;
                    if (validmode[i].bpp > resolution[j].bppmax)
                        resolution[j].bppmax = validmode[i].bpp;
                    break;
                }
            }

            if (j == MEOS_VIDEOSETUP_RESOLUTION.numOptions) // no match found
            {
                resolution[j].xdim = validmode[i].xdim;
                resolution[j].ydim = validmode[i].ydim;
                resolution[j].bppmax = validmode[i].bpp;
                resolution[j].flags = validmode[i].fs ? RES_FS : RES_WIN;
                Bsnprintf(resolution[j].name, MAXRESOLUTIONSTRINGLENGTH, "%d x %d%s", resolution[j].xdim, resolution[j].ydim, (resolution[j].flags & RES_FS) ? "" : "Win");
                MEOSN_VIDEOSETUP_RESOLUTION[j] = resolution[j].name;
                ++MEOS_VIDEOSETUP_RESOLUTION.numOptions;
            }
        }

        if (newresolution == -1)
        {
            newresolution = 0;

            for (int i = 0; i < MAXVALIDMODES; ++i)
            {
                if (resolution[i].xdim == xres && resolution[i].ydim == yres)
                {
                    newresolution = i;
                    break;
                }
            }
        }

        const int32_t nr = newresolution;

        // don't allow setting fullscreen mode if it's not supported by the resolution
        MenuEntry_DisableOnCondition(&ME_VIDEOSETUP_FULLSCREEN, !(resolution[nr].flags & RES_FS));

        MenuEntry_DisableOnCondition(&ME_VIDEOSETUP_APPLY,
             (xres == resolution[nr].xdim && yres == resolution[nr].ydim &&
              videoGetRenderMode() == newrendermode && fullscreen == newfullscreen
              && vsync == newvsync && r_borderless == newborderless
             )
             || (newrendermode != REND_CLASSIC && resolution[nr].bppmax <= 8));
        MenuEntry_DisableOnCondition(&ME_VIDEOSETUP_BORDERLESS, newfullscreen);
        // MenuEntry_DisableOnCondition(&ME_VIDEOSETUP_FRAMELIMITOFFSET, r_maxfps <= 0);
#ifdef USE_OPENGL
        MenuEntry_HideOnCondition(&ME_VIDEOSETUP_RENDERER, REALITY);
#endif
        break;
    }

    case MENU_SOUND:
    case MENU_SOUND_INGAME:
    case MENU_SOUND_DEVSETUP:
        MenuEntry_DisableOnCondition(&ME_SOUND_VOLUME_FX, !ud.config.SoundToggle);
        MenuEntry_DisableOnCondition(&ME_SOUND_VOLUME_MUSIC, !ud.config.MusicToggle);
        MenuEntry_DisableOnCondition(&ME_SOUND_DUKETALK, !ud.config.SoundToggle);
        MenuEntry_DisableOnCondition(&ME_SOUND_SAMPLINGRATE, !ud.config.SoundToggle && !ud.config.MusicToggle);
#ifndef EDUKE32_SIMPLE_MENU
        MenuEntry_DisableOnCondition(&ME_SOUND_NUMVOICES, !ud.config.SoundToggle);
        MenuEntry_HideOnCondition(&ME_SOUND_OPL3STEREO, musicdevice != ASS_OPL3);
        MenuEntry_HideOnCondition(&ME_SOUND_SF2, musicdevice != ASS_SF2);
#endif
        MenuEntry_DisableOnCondition(&ME_SOUND_RESTART, soundrate == ud.config.MixRate &&
                                                        soundvoices == ud.config.NumVoices &&
                                                        musicdevice == ud.config.MusicDevice &&
                                                        opl3stereo == AL_Stereo &&
                                                        !Bstrcmp(sf2bankfile, SF2_BankFile));
        break;

    case MENU_SAVESETUP:
        MenuEntry_DisableOnCondition(&ME_SAVESETUP_MAXAUTOSAVES, !ud.autosavedeletion);
        break;

    case MENU_JOYSTICKSETUP:
        RedSplit_SyncControllerSetupMenuData();
        MenuEntry_HideOnCondition(&ME_CONTROLLER_PLAYER_SELECTOR, !REALITY);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_LOOKXSCALE, !REALITY && !CONTROL_JoyPresent);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_LOOKYSCALE, !REALITY && !CONTROL_JoyPresent);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_LOOKINVERT, !REALITY && !CONTROL_JoyPresent);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_EDITBUTTONS, !CONTROL_JoyPresent || (joystick.numButtons == 0 && joystick.numHats == 0));
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_ADV, !REALITY && !CONTROL_JoyPresent);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_DEFAULTS, !REALITY && !joystick.isGameController);
        break;

    case MENU_JOYSTICKADV:
        RedSplit_SyncControllerSetupMenuData();
        MenuEntry_HideOnCondition(&ME_CONTROLLER_PLAYER_SELECTOR, !REALITY);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_EDITAXES, !CONTROL_JoyPresent || joystick.numAxes == 0);
        MenuEntry_DisableOnCondition(&ME_JOYSTICK_AIM_ASSIST, REALITY ? !g_redSplitViewCentering[RedSplit_ControllerSetupPlayer()] : !ud.config.JoystickViewCentering);
        break;

    case MENU_PLAYERINPUT:
    {
        int32_t const inGame = g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME);
        int32_t const playerCount = g_fakeMultiMode > 1 ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_JOIN2, playerCount != 1);
        MenuEntry_DisableOnCondition(&ME_PLAYERINPUT_JOIN2, !inGame);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_JOIN3, playerCount != 2);
        MenuEntry_DisableOnCondition(&ME_PLAYERINPUT_JOIN3, !inGame);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_JOIN4, playerCount != 3);
        MenuEntry_DisableOnCondition(&ME_PLAYERINPUT_JOIN4, !inGame);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_DISCONNECT1, playerCount < 2);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_DISCONNECT2, playerCount < 2);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_DISCONNECT3, playerCount < 3);
        MenuEntry_HideOnCondition(&ME_PLAYERINPUT_DISCONNECT4, playerCount < 4);
        break;
    }

#ifndef EDUKE32_SIMPLE_MENU
    case MENU_MOUSESETUP:
        MenuEntry_DisableOnCondition(&ME_MOUSESETUP_MOUSEAIMING, ud.mouseaiming);
        break;
#endif
    case MENU_NETOPTIONS:
        if (MEOSV_NetEpisodes[MEO_NETOPTIONS_EPISODE.currentOption] == MAXVOLUMES)
            MEL_NETOPTIONS[2] = &ME_NETOPTIONS_USERMAP;
        else
        {
            MEL_NETOPTIONS[2] = &ME_NETOPTIONS_LEVEL;
            MEO_NETOPTIONS_LEVEL.options = &MEOS_NETOPTIONS_LEVEL[MEOSV_NetEpisodes[MEO_NETOPTIONS_EPISODE.currentOption]];
        }
        if (!(g_gametypeFlags[ud.m_coop] & GAMETYPE_MARKEROPTION))
        {
            ME_NETOPTIONS_MARKERS.type = Dummy;
            ME_NETOPTIONS_MARKERS.flags |= MEF_Disabled;
        }
        else
        {
            ME_NETOPTIONS_MARKERS.type = Option;
            ME_NETOPTIONS_MARKERS.flags &= ~MEF_Disabled;
        }
        MEL_NETOPTIONS[5] = (g_gametypeFlags[ud.m_coop] & (GAMETYPE_PLAYERSFRIENDLY|GAMETYPE_TDM)) ? &ME_NETOPTIONS_FRFIRE : &ME_NETOPTIONS_MAPEXITS;
        break;

    case MENU_OPTIONS:
        MenuEntry_DisableOnCondition(&ME_OPTIONS_PLAYERSETUP, ud.recstat == 1);
        break;

    case MENU_COLCORR:
    case MENU_COLCORR_INGAME:
        MenuEntry_HideOnCondition(&ME_COLCORR_CONTRAST, !gammabrightness || nogl);
        MenuEntry_HideOnCondition(&ME_COLCORR_SATURATION, !gammabrightness || nogl);
        break;

    case MENU_CHEATS:
    case MENU_CHEATENTRY:
    case MENU_CHEAT_WARP:
    case MENU_CHEAT_SKILL:
    {
        const int32_t menucheatsdisabled = numplayers != 1 || !(g_player[myconnectindex].ps->gm & MODE_GAME);

        // refresh display names of quote cheats
            ME_CheatCodes[CHEATFUNC_QUOTEBETA].name = apStrings[QUOTE_CHEAT_BETA];
            ME_CheatCodes[CHEATFUNC_QUOTETODD].name = apStrings[QUOTE_CHEAT_TODD];
            ME_CheatCodes[CHEATFUNC_QUOTEALLEN].name = apStrings[QUOTE_CHEAT_ALLEN];

        for (i = 0; i < NUMCHEATFUNCS; i++)
        {
            uint32_t cheatmask = cl_cheatmask & (1<<i);

#if 0
            // KEEPINSYNC: NAM_WW2GI_CHEATS
            if (NAM_WW2GI)
            {
                switch (i)
                {
                case CHEATFUNC_CASHMAN:
                case CHEATFUNC_GIVEALLITEMS:
                case CHEATFUNC_QUOTEBETA:
                case CHEATFUNC_MONSTERS:
                case CHEATFUNC_QUOTEALLEN:
                case CHEATFUNC_GIVEKEYS:
                    cheatmask = 0;
                    break;
                }
            }
            if (WW2GI)
            {
                switch (i)
                {
                case CHEATFUNC_HYPER:
                    cheatmask = 0;
                    break;
                }
            }
#endif

            MenuEntry_t & entry = ME_CheatCodes[i];

            // only show cheats that have been typed in before and are not undefined
            MenuEntry_HideOnCondition(&entry, !cheatmask || CheatStrings[CheatFunctionIDs[i]][0] == '\0');

            // disable outside of a single-player game
            MenuEntry_DisableOnCondition(&entry, menucheatsdisabled);
        }

        MenuEntry_DisableOnCondition(&ME_ENTERCHEAT, (cl_cheatmask == UINT32_MAX));

        break;
    }

    default:
        break;
    }
}


static void Menu_PreDrawBackground(MenuID_t cm, const vec2_t origin)
{
    switch (cm)
    {
    case MENU_MAIN:
        if (DEER)
            Menu_DHLeaonardHeadDisplay(origin);
        break;
    case MENU_CREDITS:
    case MENU_CREDITS2:
    case MENU_CREDITS3:
        if (!VOLUMEALL || !PLUTOPAK || RR)
            Menu_DrawBackground(origin);
        else
            rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (100<<16), 65536L,0,2504+cm-MENU_CREDITS,0,0,10+64);
        break;

    case MENU_LOAD:
    case MENU_SAVE:
    case MENU_LEVELREPLAY:
    case MENU_DUKEMATCHSETUP:
    case MENU_SURVIVALSETUP:
    case MENU_CREDITS4:
    case MENU_CREDITS5:
    case MENU_CREDITS6:
    case MENU_CREDITS7:
    case MENU_CREDITS8:
    case MENU_CREDITS9:
    case MENU_CREDITS10:
    case MENU_CREDITS11:
    case MENU_CREDITS12:
    case MENU_CREDITS13:
    case MENU_CREDITS14:
    case MENU_CREDITS15:
    case MENU_CREDITS16:
    case MENU_CREDITS17:
    case MENU_CREDITS18:
    case MENU_CREDITS19:
    case MENU_CREDITS20:
    case MENU_CREDITS21:
    case MENU_CREDITS22:
    case MENU_CREDITS23:
    case MENU_CREDITS24:
    case MENU_CREDITS25:
    case MENU_CREDITS26:
    case MENU_CREDITS27:
    case MENU_CREDITS28:
    case MENU_CREDITS29:
    case MENU_CREDITS30:
    case MENU_CREDITS31:
    case MENU_CREDITS32:
    case MENU_CREDITS33:
        Menu_DrawBackground(origin);
        break;

    case MENU_STORY:
        rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (100<<16), 65536L,0,TEXTSTORY,0,0,10+64);
        break;

    case MENU_F1HELP:
        rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (100<<16), 65536L,0,F1HELP,0,0,10+64);
        break;

    case MENU_F1HELP2:
        rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + (100<<16), 65536L,0,RRTILE1636,0,0,10+64);
        break;
    }
}


static int32_t Menu_UseGamepadVerifyPrompt(void)
{
    if (CONTROL_LastSeenInput == LastSeenInput::Joystick)
        return 1;

    if (REALITY && g_fakeMultiMode > 1)
    {
        int32_t const playerNum = g_redSplitExtraMenuPlayer >= 0 ? g_redSplitExtraMenuPlayer : myconnectindex;
        if ((unsigned)playerNum < MAXPLAYERS)
        {
            int32_t const inputSource = g_redSplitPlayerInput[playerNum];
            if (inputSource >= RN_SPLIT_INPUT_PAD1 && inputSource <= RN_SPLIT_INPUT_PAD5)
                return 1;
        }
    }

    return 0;
}

static void Menu_DrawVerifyPrompt(int32_t x, int32_t y, const char * text, int numlines = 1)
{
    mgametextcenter(x, y + (90<<16), text);
#ifndef EDUKE32_ANDROID_MENU
    char const * inputs = Menu_UseGamepadVerifyPrompt()
        ? "(A/B)"
        : "(Y/N)";
    mgametextcenter(x, y + (90<<16) + MF_Bluefont.get_yline() * numlines, inputs);
#endif
}

void RedSplit_GetPauseModeLabel(char *const line1, char *const line2, int32_t const size)
{
    line1[0] = line2[0] = '\0';

    // The names the New Game, DukeMatch Options and Survival Options menus use.
    if (Survival_Active())
        Bsnprintf(line1, size, "Survival - %s", Survival_ResultDifficulty());
    else if (g_redSplitDukeMatchMode)
    {
        int32_t const type = clamp<int32_t>(g_redSplitDukeMatchType, 0, ARRAY_SIZE(MEOSN_DUKEMATCH_TYPE) - 1);
        Bsnprintf(line1, size, "Duke Match - %s", MEOSN_DUKEMATCH_TYPE[type]);

        if (DukeMatch_BotsActive())
        {
            int32_t const skill = clamp<int32_t>(g_redSplitDukeMatchBotSkill, 0, ARRAY_SIZE(MEOSN_DUKEMATCH_BOTSKILL) - 1);
            Bsnprintf(line2, size, "Bot Skill - %s", MEOSN_DUKEMATCH_BOTSKILL[skill]);
        }
    }
    else if (ud.multimode > 1 && ud.coop != 1 && ud.respawn_items)
    {
        // Several players with Duke Match item respawn but no match mode: -q#, or a match save with
        // no .progress file to say which match it was, so no match type. A campaign never respawns
        // items, and the flag is saved with the game.
        Bsnprintf(line1, size, "Duke Match");
    }
    else
    {
        // A campaign with several players is co-op, also when it started as single player and the
        // others joined later (ud.coop is still 0 then; see the friendly-fire check in actors.cpp).
        char const * const mode = (ud.multimode > 1) ? "Cooperative" : "Single Player";
        int32_t const skill = ud.player_skill - 1;

        if ((unsigned)skill < MAXSKILLS && g_skillNames[skill][0])
            Bsnprintf(line1, size, "%s - %s", mode, g_skillNames[skill]);
        else
            Bsnprintf(line1, size, "%s", mode);
    }

    line1[size - 1] = line2[size - 1] = '\0';
}

// The general pause menu's label: the menu font, small, at the screen's top left.
static void Menu_DrawPauseModeLabel(void)
{
    char lines[2][64];
    RedSplit_GetPauseModeLabel(lines[0], lines[1], sizeof(lines[0]));

    for (int32_t i = 0; i < 2 && lines[i][0]; ++i)
        G_ScreenText(MF_Redfont.tilenum, REDSPLIT_PAUSE_LABEL_X, REDSPLIT_PAUSE_LABEL_Y + i * REDSPLIT_PAUSE_LABEL_STEP,
                     REDSPLIT_PAUSE_LABEL_ZOOM, 0, 0, lines[i], 0, 0, 2|8|16|256|ROTATESPRITE_FULL16, 0,
                     MF_Redfont.emptychar.x, MF_Redfont.emptychar.y, MF_Redfont.between.x, MF_Redfont.between.y,
                     MF_Redfont.textflags | TEXT_RRMENUTEXTHACK, 0, 0, xdim-1, ydim-1);
}

static void Menu_PreDraw(MenuID_t cm, MenuEntry_t *entry, const vec2_t origin)
{
    int32_t i, l = 0;

    switch (cm)
    {
    case MENU_MAIN_INGAME:
        if (DEER)
            break;
        l += 4;
        fallthrough__;
    case MENU_MAIN:
        if (RR)
        {
            if (DEER)
                rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + ((32+l)<<16), 20480L,0,DUKENUKEM,0,0,10);
            else if (RRRA)
                rotatesprite_fs(origin.x + ((MENU_MARGIN_CENTER-5)<<16), origin.y + ((57+l)<<16), 16592L,0,THREEDEE,0,0,10);
            else
                rotatesprite_fs(origin.x + ((MENU_MARGIN_CENTER+5)<<16), origin.y + ((24+l)<<16), 23592L,0,INGAMEDUKETHREEDEE,0,0,10);
        }
        else if (REALITY)
        {
            if (cm != MENU_MAIN)
            {
                Menu_DrawPauseModeLabel();
                break;
            }
            int logotics = (int)(totalclock - m_menustarttics);
            int logozoom1, logozoom2;
            logozoom2 = 0;
            logozoom1 = (logotics * 6) / 4 + 10;
            if (logozoom1 > 100)
            {
                int const l1tics = (100 - 10) * 4 / 6;
                logozoom1 = 100;
                logozoom2 = clamp(205 - (logotics - l1tics) * 7 / 4, 100, 205);
            }
            RT_DisablePolymost(0);
            RT_RotateSpriteSetColor(255, 255, 255, 256);
            float ox = (float)(origin.x) * (1.f/65536.f) * (240.f - 32.f) / (240.f);
            RT_RotateSprite(ox+160, 55, logozoom1, logozoom1, 0xe68, RTRS_SCALED);
            if (logozoom2)
                RT_RotateSprite(ox+160, 105, logozoom2, logozoom2, 0xe69, RTRS_SCALED);
            RT_EnablePolymost();
            if (m_logosoundcnt == 0)
            {
                S_PlaySound(195);
                m_logosoundcnt++;
            }
            else if (m_logosoundcnt == 1 && logozoom2 > 0 && logozoom2 <= 107)
            {
                S_PlaySound(12);
                m_logosoundcnt++;
            }
        }
        else
        {
            rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y + ((28+l)<<16), 65536L,0,INGAMEDUKETHREEDEE,0,0,10);
            if (PLUTOPAK)   // JBF 20030804
                rotatesprite_fs(origin.x + ((MENU_MARGIN_CENTER+100)<<16), origin.y + (36<<16), 65536L,0,PLUTOPAKSPRITE+2,(sintable[((int32_t) totalclock<<4)&2047]>>11),0,2+8);
        }
        break;

    case MENU_CDPLAYER:
        rotatesprite_fs(origin.x + (MENU_MARGIN_CENTER<<16), origin.y+(100<<16),32768L,0,CDPLAYER,16,0,10);
        break;

    case MENU_PLAYER:
        if (REALITY)
        {
            // Duke Nukem 64 has no palette tables for the player colors: the preview Duke is drawn with
            // the color on his trousers the way the game draws the players (RT_PlayerColorTexPal).
            int32_t const pal = entry == &ME_PLAYER_TEAM ? G_GetTeamPalette(ud.team) : ud.color;
            RT_DisablePolymost(0);
            RT_RotateSpriteSetColor(255, 255, 255, 256);
            RT_RotateSprite((origin.x + (260<<16)) * (1.f/65536.f), (origin.y + ((24+(tilesiz[APLAYER].y>>1))<<16)) * (1.f/65536.f) * 1.2f,
                            75.f, 75.f, 1441-((((4-((int32_t) totalclock>>4)))&3)*5), 0, false, RT_PlayerColorTexPal(pal));
            RT_EnablePolymost();
        }
        else if (RR)
            rotatesprite_fs(origin.x + (260<<16), origin.y + ((24+(tilesiz[APLAYER].y>>2))<<16), 24576L,0,3845+36-((((8-((int32_t) totalclock>>4)))&7)*5),0,entry == &ME_PLAYER_TEAM ? G_GetTeamPalette(ud.team) : ud.color,10);
        else
            rotatesprite_fs(origin.x + (260<<16), origin.y + ((24+(tilesiz[APLAYER].y>>1))<<16), 49152L,0,1441-((((4-((int32_t) totalclock>>4)))&3)*5),0,entry == &ME_PLAYER_TEAM ? G_GetTeamPalette(ud.team) : ud.color,10);
        break;

    case MENU_MACROS:
        mgametextcenter(origin.x, origin.y + (144<<16), "Activate in-game with Shift-F#");
        break;

    case MENU_COLCORR:
    case MENU_COLCORR_INGAME:
        if (REALITY)
            break;
        // center panel
        if (!RR)
            rotatesprite_fs(origin.x + (120<<16), origin.y + (32<<16), 16384, 0, 3290, 0, 0, 2|8|16);
        rotatesprite_fs(origin.x + (160<<16) - (tilesiz[BOTTOMSTATUSBAR].x<<(RR ? 12 : 13)), origin.y + (82<<16) - (tilesiz[BOTTOMSTATUSBAR].y<<14), RR ? 8192 : 16384, 0, BOTTOMSTATUSBAR, 0, 0, 2|8|16);

        // left panel
        rotatesprite_fs(origin.x + (40<<16), origin.y + (32<<16), 16384, 0, RR ? RRTILE403 : BONUSSCREEN, 0, 0, 2|8|16);

        // right panel
        rotatesprite_fs(origin.x + (200<<16), origin.y + (32<<16), 16384, 0, LOADSCREEN, 0, 0, 2|8|16);
        break;

    case MENU_NETSETUP:
    case MENU_NETHOST:
        mminitext(origin.x + (90<<16), origin.y + (90<<16), "Game Type", MF_Minifont.pal_deselected);
        mminitext(origin.x + (90<<16), origin.y + ((90+8)<<16), "Episode", MF_Minifont.pal_deselected);
        mminitext(origin.x + (90<<16), origin.y + ((90+8+8)<<16), "Level", MF_Minifont.pal_deselected);
        mminitext(origin.x + (90<<16), origin.y + ((90+8+8+8)<<16), ME_NETOPTIONS_MONSTERS.name, MF_Minifont.pal_deselected);
        if (ud.m_coop == 0)
            mminitext(origin.x + (90<<16), origin.y + ((90+8+8+8+8)<<16), "Markers", MF_Minifont.pal_deselected);
        else if (ud.m_coop == 1)
            mminitext(origin.x + (90<<16), origin.y + ((90+8+8+8+8)<<16), "Friendly Fire", MF_Minifont.pal_deselected);
        mminitext(origin.x + (90<<16), origin.y + ((90+8+8+8+8+8)<<16), "User Map", MF_Minifont.pal_deselected);

        mminitext(origin.x + ((90+60)<<16), origin.y + (90<<16), g_gametypeNames[ud.m_coop], MF_Minifont.pal_deselected_right);

        mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8)<<16), g_volumeNames[ud.m_volume_number], MF_Minifont.pal_deselected_right);
        mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8)<<16), g_mapInfo[MAXLEVELS*ud.m_volume_number+ud.m_level_number].name, MF_Minifont.pal_deselected_right);
        if (ud.m_monsters_off == 0 || ud.m_player_skill > 0)
            mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8)<<16), g_skillNames[ud.m_player_skill], MF_Minifont.pal_deselected_right);
        else mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8)<<16), "None", MF_Minifont.pal_deselected_right);
        if (ud.m_coop == 0)
        {
            if (ud.m_marker) mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8+8)<<16), "On", MF_Minifont.pal_deselected_right);
            else mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8+8)<<16), "Off", MF_Minifont.pal_deselected_right);
        }
        else if (ud.m_coop == 1)
        {
            if (ud.m_ffire) mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8+8)<<16), "On", MF_Minifont.pal_deselected_right);
            else mminitext(origin.x + ((90+60)<<16), origin.y + ((90+8+8+8+8)<<16), "Off", MF_Minifont.pal_deselected_right);
        }
        break;

    case MENU_LEVELREPLAY:
    {
        vec2_t detailOrigin = origin;
        detailOrigin.y -= 5<<16;
        Menu_DrawReplayLevelDetails(detailOrigin);
        break;
    }

    case MENU_DUKEMATCHSETUP:
        Menu_DrawLevelSetup(origin, g_redSplitPendingDukeMatchLevel);
        break;

    case MENU_SURVIVALSETUP:
        Menu_DrawLevelSetup(origin, g_survivalPendingLevel);
        Menu_DrawSurvivalStars(origin, g_survivalPendingLevel);
        break;

    case MENU_RESETPLAYER:
        videoFadeToBlack(1);
        Bsprintf(tempbuf, "Load last game:\n\"%s\"", g_quickload->name);
        Menu_DrawVerifyPrompt(origin.x, origin.y, tempbuf, 2);
        break;

    case MENU_LOAD:
    {
#if 0
        for (i = 0; i <= 108; i += 12)
            rotatesprite_fs(origin.x + ((160+64+91-64)<<16), origin.y + ((i+56)<<16), 65536L,0,TEXTBOX,24,0,10);
#endif
        Menu_BlackRectangle(origin.x + (160<<16), origin.y + (47<<16), 160<<16, 100<<16, 1|32);

        rotatesprite_fs(origin.x + (1<<16), origin.y + (97<<16), 65536L,0,WINDOWBORDER2,24,0,10);
        rotatesprite_fs(origin.x + (159<<16), origin.y + (97<<16), 65536L,1024,WINDOWBORDER2,24,0,10);
        rotatesprite_fs(origin.x + (78<<16), origin.y + (50<<16), 65536L,512,WINDOWBORDER1,24,0,10);
        rotatesprite_fs(origin.x + (82<<16), origin.y + (144<<16), 65536L,1024+512,WINDOWBORDER1,24,0,10);

        if (M_LOAD.currentEntry >= (int32_t)g_nummenusaves)
        {
            menutext_centeralign(origin.x + (80<<16), origin.y + (97<<16), "Empty");
            break;
        }

        menusave_t & msv = g_menusaves[M_LOAD.currentEntry];

        if (msv.brief.isValid())
        {
            rotatesprite_fs(origin.x + (80<<16), origin.y + (97<<16), 65536>>1,512,TILE_LOADSHOT,-32,0,4+10+64);

            if (msv.isOldVer)
            {
                menutext_centeralign(origin.x + (80<<16), origin.y + (97<<16), "Previous\nVersion");

#ifndef EDUKE32_SIMPLE_MENU
                Bsprintf(tempbuf,"Saved: %d.%d.%d.%u %d-bit", savehead.majorver, savehead.minorver,
                         savehead.bytever, savehead.userbytever, 8*savehead.getPtrSize());
                mgametext(origin.x + (10<<16), origin.y + (104<<16), tempbuf);
                Bsprintf(tempbuf,"Our: %d.%d.%d.%u %d-bit", SV_MAJOR_VER, SV_MINOR_VER, BYTEVERSION,
                         ud.userbytever, (int32_t)(8*sizeof(intptr_t)));
                mgametext(origin.x + (26<<16), origin.y + (114<<16), tempbuf);
#endif

                break;
            }

            Menu_DrawSaveInfo(origin, savehead.numplayers, savehead.volnum, savehead.levnum, savehead.skill, savehead.boardfn, msv.brief.path);
        }
        break;
    }

    case MENU_SAVE:
    {
#if 0
        for (i = 0; i <= 108; i += 12)
            rotatesprite_fs(origin.x + ((160+64+91-64)<<16), origin.y + ((i+56)<<16), 65536L,0,TEXTBOX,24,0,10);
#endif
        Menu_BlackRectangle(origin.x + (160<<16), origin.y + (47<<16), 160<<16, 100<<16, 1|32);

        if (!REALITY)
        {
            rotatesprite_fs(origin.x + (1<<16), origin.y + (97<<16), 65536L,0,WINDOWBORDER2,24,0,10);
            rotatesprite_fs(origin.x + (159<<16), origin.y + (97<<16), 65536L,1024,WINDOWBORDER2,24,0,10);
            rotatesprite_fs(origin.x + (78<<16), origin.y + (50<<16), 65536L,512,WINDOWBORDER1,24,0,10);
            rotatesprite_fs(origin.x + (82<<16), origin.y + (144<<16), 65536L,1024+512,WINDOWBORDER1,24,0,10);
        }

        if (0 < M_SAVE.currentEntry && M_SAVE.currentEntry <= (int32_t)g_nummenusaves)
        {
            Menu_UpdateSavePreviewForCurrentEntry();

            if (g_menusaves[M_SAVE.currentEntry-1].brief.isValid())
            {
                rotatesprite_fs(origin.x + (80<<16), origin.y + (97<<16), 65536L>>1,512,TILE_LOADSHOT,-32,0,4+10+64);

                if (g_menusaves[M_SAVE.currentEntry-1].isOldVer)
                {
                    menutext_centeralign(origin.x + (80<<16), origin.y + (97<<16), "Previous\nVersion");

#ifndef EDUKE32_SIMPLE_MENU
                    Bsprintf(tempbuf,"Saved: %d.%d.%d.%u %d-bit", savehead.majorver, savehead.minorver,
                             savehead.bytever, savehead.userbytever, 8*savehead.getPtrSize());
                    mgametext(origin.x + (10<<16), origin.y + (104<<16), tempbuf);
                    Bsprintf(tempbuf,"Our: %d.%d.%d.%u %d-bit", SV_MAJOR_VER, SV_MINOR_VER, BYTEVERSION,
                             ud.userbytever, (int32_t)(8*sizeof(intptr_t)));
                    mgametext(origin.x + (26<<16), origin.y + (114<<16), tempbuf);
#endif

                    break;
                }

                Menu_DrawSaveInfo(origin, savehead.numplayers, savehead.volnum, savehead.levnum, savehead.skill, savehead.boardfn,
                                  g_menusaves[M_SAVE.currentEntry-1].brief.path);
            }
        }
        else
        {
            // New Slot previews the game currently being saved. Existing slots preview their own stored shot.
            rotatesprite_fs(origin.x + (80<<16), origin.y + (97<<16), 65536L>>1,512,TILE_SAVESHOT,-32,0,4+10+64);
            Menu_DrawSaveInfo(origin, ud.multimode, ud.volume_number, ud.level_number, ud.player_skill, currentboardfilename, nullptr);
        }

        break;
    }

#ifdef EDUKE32_ANDROID_MENU
    case MENU_SKILL:
    {
        static const char *s[] = { "EASY - Few enemies, and lots of stuff.", "MEDIUM - Normal difficulty.", "HARD - For experienced players.", "EXPERTS - Lots of enemies, plus they respawn!" };
        if (M_SKILL.currentEntry < ARRAY_SSIZE(s))
            mgametextcenter(origin.x, origin.y + (168<<16), s[M_SKILL.currentEntry]);
    }
        break;
#endif

    case MENU_SAVECLEANVERIFY:
        videoFadeToBlack(1);

        if (g_oldSaveCnt)
        {
            Bsprintf(tempbuf, "Delete %d obsolete saves?\nThis action cannot be undone.", g_oldSaveCnt);
            Menu_DrawVerifyPrompt(origin.x, origin.y, tempbuf, 2);
        }
        else
            mgametextcenter(origin.x, origin.y + (90<<16), "No obsolete saves found!");
        break;

    case MENU_LOADVERIFY:
    {
        videoFadeToBlack(1);
        menusave_t & msv = g_menusaves[M_LOAD.currentEntry];
        if (msv.isOldVer)
        {
            Bsprintf(tempbuf, "Start new game:\n%s / %s"
            , g_mapInfo[(ud.volume_number*MAXLEVELS) + ud.level_number].name, g_skillNames[ud.player_skill-1]);
            Menu_DrawVerifyPrompt(origin.x, origin.y, tempbuf, 2);
        }
        else
        {
            Bsprintf(tempbuf, "Load game:\n\"%s\"", msv.brief.name);
            Menu_DrawVerifyPrompt(origin.x, origin.y, tempbuf, 2);
        }
        break;
    }

    case MENU_SAVEVERIFY:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, M_SAVE.currentEntry == 0 ? "Save current game as new file?" : "Overwrite previous saved game?");
        break;

    case MENU_LEVELREPLAYVERIFY:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, "Start selected level?\nCurrent progress will be lost.", 2);
        break;

    case MENU_LOADDELVERIFY:
    case MENU_SAVEDELVERIFY:
    {
        videoFadeToBlack(1);
        menusave_t & msv = cm == MENU_LOADDELVERIFY ? g_menusaves[M_LOAD.currentEntry] : g_menusaves[M_SAVE.currentEntry-1];
        Bsprintf(tempbuf, "Delete saved game:\n\"%s\"?", msv.brief.name);
        Menu_DrawVerifyPrompt(origin.x, origin.y, tempbuf, 2);
        break;
    }

    case MENU_NEWVERIFY:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, "Abort this game?");
        break;
    case MENU_COLCORRRESETVERIFY:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, "Reset color correction to defaults?");
        break;
    case MENU_JOYDEFAULTVERIFY:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, "Reset controller settings to default?");
        break;

    case MENU_QUIT:
    case MENU_QUIT_INGAME:
        videoFadeToBlack(1);
        Menu_DrawVerifyPrompt(origin.x, origin.y, "Are you sure you want to quit?");
        break;

    case MENU_QUITTOTITLE:
        videoFadeToBlack(1);
        // (A Survival game goes back to its own menu, Survival Options.)
        Menu_DrawVerifyPrompt(origin.x, origin.y, REALITY && g_survivalMode ? "End game and return to Survival options?"
                                                                            : "End game and return to title screen?");
        break;

    case MENU_NETWAITMASTER:
        G_DrawFrags();
        mgametextcenter(origin.x, origin.y + (50<<16), "Waiting for master\n"
                                                       "to select level");
        break;

    case MENU_NETWAITVOTES:
        G_DrawFrags();
        mgametextcenter(origin.x, origin.y + (90<<16), "Waiting for votes");
        break;

    case MENU_BUYDUKE:
        mgametextcenter(origin.x, origin.y + (33<<16), "You are playing the shareware\n"
                                                       "version of Duke Nukem 3D.  While\n"
                                                       "this version is really cool, you\n"
                                                       "are missing over 75% of the total\n"
                                                       "game, along with other great extras\n"
                                                       "which you'll get when you order\n"
                                                       "the complete version and get\n"
                                                       "the final three episodes.");

        mgametextcenter(origin.x, origin.y + ((148+16)<<16), "Press any key or button...");
        break;

    case MENU_CREDITS:
    case MENU_CREDITS2:
    case MENU_CREDITS3:
    case MENU_CREDITS4:
    case MENU_CREDITS5:
    case MENU_CREDITS6:
    case MENU_CREDITS7:
    case MENU_CREDITS8:
    case MENU_CREDITS9:
    case MENU_CREDITS10:
    case MENU_CREDITS11:
    case MENU_CREDITS12:
    case MENU_CREDITS13:
    case MENU_CREDITS14:
    case MENU_CREDITS15:
    case MENU_CREDITS16:
    case MENU_CREDITS17:
    case MENU_CREDITS18:
    case MENU_CREDITS19:
    case MENU_CREDITS20:
    case MENU_CREDITS21:
    case MENU_CREDITS22:
    case MENU_CREDITS23:
    case MENU_CREDITS24:
    case MENU_CREDITS25:
    case MENU_CREDITS26:
    case MENU_CREDITS27:
    case MENU_CREDITS28:
    case MENU_CREDITS29:
    case MENU_CREDITS30:
        if (RR)
        {
            if (RRRA)
            {
                switch (cm)
                {
                case MENU_CREDITS:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ORIGINAL CONCEPT, DESIGN AND DIRECTION\n\n"
                                                                   "DREW MARKHAM");
                    break;
            
                case MENU_CREDITS2:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ART DIRECTION AND ADDITIONAL DESIGN\n\n"
                                                                   "CORKY LEHMKUHL");
                    break;
            
                case MENU_CREDITS3:
                    mgametextcenter(origin.x, origin.y + (80<<16), "PRODUCED BY\n\n"
                                                                   "GREG GOODRICH");
                    break;
            
                case MENU_CREDITS4:
                    mgametextcenter(origin.x, origin.y + (80<<16), "GAME PROGRAMMING\n\n"
                                                                   "JOSEPH AURILI");
                    break;
            
                case MENU_CREDITS5:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ORIGINAL GAME PROGRAMMING\n\n"
                                                                   "RAFAEL PAIZ");
                    break;
            
                case MENU_CREDITS6:
                    mgametextcenter(origin.x, origin.y + (80<<16), "LEVEL DESIGN\n\n"
                                                                   "RHETT BALDWIN & AARON BARBER");
                    break;
            
                case MENU_CREDITS7:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ORIGINAL ART DIRECTION AND SUPPORT\n\n"
                                                                   "MAXX KAUFMAN & CLAIRE PRADERIE-MARKHAM");
                    break;
            
                case MENU_CREDITS8:
                    mgametextcenter(origin.x, origin.y + (80<<16), "COMPUTER GRAPHICS SUPERVISOR &\n"
                                                                   "CHARACTER ANIMATION DIRECTION\n\n"
                                                                   "BARRY DEMPSEY");
                    break;
            
                case MENU_CREDITS9:
                    mgametextcenter(origin.x, origin.y + (80<<16), "SENIOR ANIMATOR & MODELER\n\n"
                                                                   "JASON HOOVER");
                    break;
            
                case MENU_CREDITS10:
                    mgametextcenter(origin.x, origin.y + (80<<16), "CHARACTER ANIMATION &\n"
                                                                   "MOTION CAPTURE SPECIALIST\n\n"
                                                                   "AMIT DORON");
                    break;
            
                case MENU_CREDITS11:
                    mgametextcenter(origin.x, origin.y + (80<<16), "SOUND DESIGN &\n"
                                                                   "MUSIC PRODUCTION COORDINATION\n\n"
                                                                   "GARY BRADFIELD");
                    break;
            
                case MENU_CREDITS12:
                    mgametextcenter(origin.x, origin.y + (80<<16), "INTRODUCTION ANIMATION\n\n"
                                                                   "DOMINIQUE DROZDZ");
                    break;
            
                case MENU_CREDITS13:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ARTIST\n\n"
                                                                   "MATTHIAS BEEGUER");
                    break;
            
                case MENU_CREDITS14:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ADDITIONAL ART\n\n"
                                                                   "VIKTOR ANTONOV");
                    break;
            
                case MENU_CREDITS15:
                    mgametextcenter(origin.x, origin.y + (80<<16), "PRODUCTION COORDINATOR\n\n"
                                                                   "VICTORIA SYLVESTER");
                    break;
            
                case MENU_CREDITS16:
                    mgametextcenter(origin.x, origin.y + (40<<16), "CHARACTER VOICES\n\n"
                                                                   "LEONARD\n"
                                                                   "BURTON GILLIAM\n\n"
                                                                   "DAISY MAE\n"
                                                                   "TARA CHARENDOFF\n\n"
                                                                   "BUBBA, BILLY RAY JETER, SKINNY OL' COOT,\n"
                                                                   "FRANK THE BIKER, THE TURD MINION\n"
                                                                   "& ALL OTHER VARIOUS RAMBLINGS...\n"
                                                                   "DREW MARKHAM");
                    break;
            
                case MENU_CREDITS17:
                    mgametextcenter(origin.x, origin.y + (70<<16), "SPECIAL APPEARENCE BY\n\n"
                                                                   "SHERIFF LESTER T. HOBBES\n"
                                                                   "MOJO NIXON\n\n"
                                                                   "ALIEN VIXEN\n"
                                                                   "PEGGY JO JACOBS");
                    break;
            
                case MENU_CREDITS18:
                    mgametextcenter(origin.x, origin.y + (70<<16), "REDNECK RAMPAGE TITLE TRACK & CYBERSEX\n"
                                                                   "WRITTEN & PERFORMED BY\n"
                                                                   "MOJO NIXON\n\n"
                                                                   "(c) MUFFIN'STUFFIN' MUSIC (BMI)\n"
                                                                   "ADMINISTERED BY BUG.");
                    break;
            
                case MENU_CREDITS19:
                    mgametextcenter(origin.x, origin.y + (60<<16), "MUSIC\n\n"
                                                                   "DISGRACELAND\n"
                                                                   "TINY D & THE SOFA KINGS\n\n"
                                                                   "BANJO AND GUITAR PICKIN'\n"
                                                                   "JOHN SCHLOCKER\n"
                                                                   "HOWARD YEARWOOD");
                    break;
            
                case MENU_CREDITS20:
                    mgametextcenter(origin.x, origin.y + (80<<16), "RECORDING ENGINEER\n"
                                                                   "DAVE AHLERT\n\n"
                                                                   "RECORDING ASSISTANCE\n"
                                                                   "JEFF GILBERT");
                    break;
            
                case MENU_CREDITS21:
                    mgametextcenter(origin.x, origin.y + (80<<16), "MOTION CAPTURE ACTOR\n"
                                                                   "J.P. MANOUX\n\n"
                                                                   "MOTION CAPTURE ACTRESS\n"
                                                                   "SHAWN WOLFE");
                    break;
            
                case MENU_CREDITS22:
                    mgametextcenter(origin.x, origin.y + (50<<16), "THIS GAME COULD NOT HAVE BEEN MADE WITHOUT\n"
                                                                   "ALEX MAYBERRY\n"
                                                                   "MAL BLACKWELL\n\n"
                                                                   "NUTS AND BOLTS\n"
                                                                   "STEVE GOLDBERG\n\n"
                                                                   "BEAN COUNTING\n"
                                                                   "MAX YOSHIKAWA\n\n"
                                                                   "ADMINISTRATIVE ASSISTANCE\n"
                                                                   "MINERVA MAYBERRY");
                    break;
            
                case MENU_CREDITS23:
                    mgametextcenter(origin.x, origin.y + (60<<16), "FOR INTERPLAY\n\n"
                                                                   "PRODUCER\n"
                                                                   "BILL DUGAN\n\n"
                                                                   "LINE PRODUCER\n"
                                                                   "CHRIS BENSON\n\n"
                                                                   "LEAD TESTER\n"
                                                                   "DARRELL JONES");
                    break;
            
                case MENU_CREDITS24:
                    mgametextcenter(origin.x, origin.y + (70<<16), "TESTERS\n\n"
                                                                   "TIM ANDERSON\n"
                                                                   "PRIMO PULANCO\n"
                                                                   "MARK MCCARTY\n"
                                                                   "BRIAN AXLINE");
                    break;
            
                case MENU_CREDITS25:
                    mgametextcenter(origin.x, origin.y + (80<<16), "PRODUCTION BABY\n\n"
                                                                   "PAULINE MARIE MARKHAM");
                    break;
            
                case MENU_CREDITS26:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ORIGINAL PRODUCTION BABY\n\n"
                                                                   "ALYSON KAUFMAN");
                    break;
            
                case MENU_CREDITS27:
                    mgametextcenter(origin.x, origin.y + (80<<16), "3D BUILD ENGINE LICENSED FROM\n"
                                                                   "3D REALMS ENTERTAINMENT\n\n"
                                                                   "BUILD ENGINE AND RELATED TOOLS\n"
                                                                   "CREATED BY KEN SILVERMAN");
                    break;
            
                case MENU_CREDITS28:
                    mgametextcenter(origin.x, origin.y + (80<<16), "SPECIAL THANKS\n\n"
                                                                   "SCOTT MILLER\n"
                                                                   "GEORGE BROUSSARD");
                    break;
            
                case MENU_CREDITS29:
                    mgametextcenter(origin.x, origin.y + (80<<16), "EXTRA SPECIAL THANKS\n\n"
                                                                   "BRIAN FARGO");
                    break;
            
                case MENU_CREDITS30:
                    mgametextcenter(origin.x, origin.y + (70<<16), "REDNECK RAMPAGE RIDES AGAIN\n"
                                                                   "(c) 1998 XATRIX ENTERTAINMENT, INC.\n\n"
                                                                   "REDNECK RAMPAGE RIDES AGAIN\n"
                                                                   "IS A TRADEMARK OF\n"
                                                                   "INTERPLAY PRODUCTIONS");
                    break;
                }
            }
            else
            {
                switch (cm)
                {
                case MENU_CREDITS:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ORIGINAL CONCEPT, DESIGN AND DIRECTION\n\n"
                                                                   "DREW MARKHAM");
                    break;
            
                case MENU_CREDITS2:
                    mgametextcenter(origin.x, origin.y + (80<<16), "PRODUCED BY\n\n"
                                                                   "GREG GOODRICH");
                    break;
            
                case MENU_CREDITS3:
                    mgametextcenter(origin.x, origin.y + (80<<16), "GAME PROGRAMMING\n\n"
                                                                   "RAFAEL PAIZ");
                    break;
            
                case MENU_CREDITS4:
                    mgametextcenter(origin.x, origin.y + (80<<16), "ART DIRECTORS\n\n"
                                                                   "CLAIRE PRADERIE     MAXX KAUFMAN ");
                    break;
            
                case MENU_CREDITS5:
                    mgametextcenter(origin.x, origin.y + (80<<16), "LEAD LEVEL DESIGNER\n"
                                                                   "ALEX MAYBERRY\n\n"
                                                                   "LEVEL DESIGN\n"
                                                                   "MAL BLACKWELL\n"
                                                                   "SVERRE KVERNMO");
                    break;
            
                case MENU_CREDITS6:
                    mgametextcenter(origin.x, origin.y + (80<<16), "SENIOR ANIMATOR AND ARTIST\n\n"
                                                                   "JASON HOOVER");
                    break;
            
                case MENU_CREDITS7:
                    mgametextcenter(origin.x, origin.y + (80<<16), "TECHNICAL DIRECTOR\n\n"
                                                                   "BARRY DEMPSEY");
                    break;
            
                case MENU_CREDITS8:
                    mgametextcenter(origin.x, origin.y + (60<<16), "MOTION CAPTURE SPECIALIST AND\n"
                                                                   "CHARACTER ANIMATION\n"
                                                                   "AMIT DORON\n\n"
                                                                   "A.I. PROGRAMMING\n"
                                                                   "ARTHUR DONAVAN\n\n"
                                                                   "ADDITIONAL ANIMATION\n"
                                                                   "GEORGE KARL");
                    break;
            
                case MENU_CREDITS9:
                    mgametextcenter(origin.x, origin.y + (50<<16), "CHARACTER DESIGN\n"
                                                                   "CORKY LEHMKUHL\n\n"
                                                                   "MAP PAINTERS\n"
                                                                   "VIKTOR ANTONOV\n"
                                                                   "MATTHIAS BEEGUER\n"
                                                                   "STEPHAN BURLE\n\n"
                                                                   "SCULPTORS\n"
                                                                   "GEORGE ENGEL\n"
                                                                   "JAKE GARBER\n"
                                                                   "JEFF HIMMEL");
                    break;
            
                case MENU_CREDITS10:
                    mgametextcenter(origin.x, origin.y + (40<<16), "CHARACTER VOICES\n\n"
                                                                   "LEONARD\n"
                                                                   "BURTON GILLIAM\n\n"
                                                                   "BUBBA, BILLY RAY, SKINNY OL' COOT\n"
                                                                   "AND THE TURD MINION\n"
                                                                   "DREW MARKHAM\n\n"
                                                                   "SHERIFF LESTER T. HOBBES\n"
                                                                   "MOJO NIXON\n\n"
                                                                   "ALIEN VIXEN\n"
                                                                   "PEGGY JO JACOBS");
                    break;
            
                case MENU_CREDITS11:
                    mgametextcenter(origin.x, origin.y + (50<<16), "SOUND DESIGN\n"
                                                                   "GARY BRADFIELD\n\n"
                                                                   "MUSIC\n"
                                                                   "MOJO NIXON\n"
                                                                   "THE BEAT FARMERS\n"
                                                                   "THE REVEREND HORTON HEAT\n"
                                                                   "CEMENT POND\n\n"
                                                                   "ADDITIONAL SOUND EFFECTS\n"
                                                                   "JIM SPURGIN");
                    break;
            
                case MENU_CREDITS12:
                    mgametextcenter(origin.x, origin.y + (80<<16), "MOTION CAPTURE ACTOR\n"
                                                                   "J.P. MANOUX\n\n"
                                                                   "MOTION CAPTURE VIXEN\n"
                                                                   "SHAWN WOLFE");
                    break;
            
                case MENU_CREDITS13:
                    mgametextcenter(origin.x, origin.y + (50<<16), "PRODUCTION ASSISTANCE\n"
                                                                   "MINERVA MAYBERRY\n\n"
                                                                   "NUTS AND BOLTS\n"
                                                                   "STEVE GOLDBERG\n"
                                                                   "MARCUS HUTCHINSON\n\n"
                                                                   "BEAN COUNTING\n"
                                                                   "MAX YOSHIKAWA\n\n"
                                                                   "ADMINISTRATIVE ASSISTANCE\n"
                                                                   "SERAFIN LEWIS");
                    break;
            
                case MENU_CREDITS14:
                    mgametextcenter(origin.x, origin.y + (70<<16), "LOCATION MANAGER, LOUISIANA\n"
                                                                   "RICK SKINNER\n\n"
                                                                   "LOCATION SCOUT, LOUISIANA\n"
                                                                   "BRIAN BENOS\n\n"
                                                                   "PHOTOGRAPHER\n"
                                                                   "CARLOS SERRAO");
                    break;
            
                case MENU_CREDITS15:
                    mgametextcenter(origin.x, origin.y + (50<<16), "ADDITIONAL 3D MODELING BY\n"
                                                                   "3 NAME 3D\n"
                                                                   "VIEWPOINT DATALABS INTERNATIONAL\n\n"
                                                                   "AUDIO RECORDED AT\n"
                                                                   "PACIFIC OCEAN POST, SANTA MONICA, C.A.\n\n"
                                                                   "CEMENT POND TRACKS RECORDED AT\n"
                                                                   "DREAMSTATE RECORDING, BURBANK, C.A.\n\n"
                                                                   "RECORDING ENGINEER\n"
                                                                   "DAVE AHLERT");
                    break;
            
                case MENU_CREDITS16:
                    mgametextcenter(origin.x, origin.y + (80<<16), "3D BUILD ENGINE LICENSED FROM\n"
                                                                   "3D REALMS ENTERTAINMENT\n\n"
                                                                   "BUILD ENGINE AND RELATED TOOLS\n"
                                                                   "CREATED BY KEN SILVERMAN");
                    break;
            
                case MENU_CREDITS17:
                    mgametextcenter(origin.x, origin.y + (60<<16), "FOR INTERPLAY\n\n"
                                                                   "LEAD TESTER\n"
                                                                   "DARRELL JONES\n\n"
                                                                   "TESTERS\n"
                                                                   "TIM ANDERSON\n"
                                                                   "ERICK LUJAN\n"
                                                                   "TIEN TRAN");
                    break;
            
                case MENU_CREDITS18:
                    mgametextcenter(origin.x, origin.y + (60<<16), "IS TECHS\n"
                                                                   "BILL DELK\n"
                                                                   "AARON MEYERS\n\n"
                                                                   "COMPATIBILITY TECHS\n"
                                                                   "MARC DURAN\n"
                                                                   "DAN FORSYTH\n"
                                                                   "DEREK GIBBS\n"
                                                                   "AARON OLAIZ\n"
                                                                   "JACK PARKER");
                    break;
            
                case MENU_CREDITS19:
                    mgametextcenter(origin.x, origin.y + (70<<16), "DIRECTOR OF COMPATIBILITY\n"
                                                                   "PHUONG NGUYEN\n\n"
                                                                   "ASSISTANT QA DIRECTOR\n"
                                                                   "COLIN TOTMAN\n\n"
                                                                   "QA DIRECTOR\n"
                                                                   "CHAD ALLISON");
                    break;
            
                case MENU_CREDITS20:
                    mgametextcenter(origin.x, origin.y + (50<<16), "INTERPLAY PRODUCER\n"
                                                                   "BILL DUGAN\n\n"
                                                                   "INTERPLAY LINE PRODUCER\n"
                                                                   "CHRIS BENSON\n\n"
                                                                   "PRODUCT MANAGER\n"
                                                                   "JIM VEEVAERT\n\n"
                                                                   "PUBLIC RELATIONS\n"
                                                                   "ERIKA PRICE");
                    break;
            
                case MENU_CREDITS21:
                    mgametextcenter(origin.x, origin.y + (60<<16), "SPECIAL THANKS\n\n"
                                                                   "JIM GAUER\n"
                                                                   "PAUL VAIS\n"
                                                                   "SCOTT MILLER\n"
                                                                   "TODD REPLOGLE\n"
                                                                   "CHUCK BUECHE\n"
                                                                   "CARTER LIPSCOMB\n"
                                                                   "JOHN CONLEY\n"
                                                                   "DON MAGGI");
                    break;
            
                case MENU_CREDITS22:
                    mgametextcenter(origin.x, origin.y + (80<<16), "EXTRA SPECIAL THANKS\n\n"
                                                                   "BRIAN FARGO");
                    break;
            
                case MENU_CREDITS23:
                    mgametextcenter(origin.x, origin.y + (60<<16), "REDNECK RAMPAGE\n"
                                                                   "(c) 1997 XATRIX ENTERTAINMENT, INC.\n\n"
                                                                   "REDNECK RAMPAGE IS A TRADEMARK OF\n"
                                                                   "INTERPLAY PRODUCTIONS");
                    break;
                }
            }
        }
        else if (!VOLUMEALL || !PLUTOPAK)
        {
            int32_t m;
            switch (cm)
            {
            case MENU_CREDITS:
                m = origin.x + (20<<16);
                l = origin.y + (33<<16);

                shadowminitext(m, l, "Original Concept", 12); l += 7<<16;
                shadowminitext(m, l, "Todd Replogle and Allen H. Blum III", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Produced & Directed By", 12); l += 7<<16;
                shadowminitext(m, l, "Greg Malone", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Executive Producer", 12); l += 7<<16;
                shadowminitext(m, l, "George Broussard", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "BUILD Engine", 12); l += 7<<16;
                shadowminitext(m, l, "Ken Silverman", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Game Programming", 12); l += 7<<16;
                shadowminitext(m, l, "Todd Replogle", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "3D Engine/Tools/Net", 12); l += 7<<16;
                shadowminitext(m, l, "Ken Silverman", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Network Layer/Setup Program", 12); l += 7<<16;
                shadowminitext(m, l, "Mark Dochtermann", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Map Design", 12); l += 7<<16;
                shadowminitext(m, l, "Allen H. Blum III", 12); l += 7<<16;
                shadowminitext(m, l, "Richard Gray", 12); l += 7<<16;

                m = origin.x + (180<<16);
                l = origin.y + (33<<16);

                shadowminitext(m, l, "3D Modeling", 12); l += 7<<16;
                shadowminitext(m, l, "Chuck Jones", 12); l += 7<<16;
                shadowminitext(m, l, "Sapphire Corporation", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Artwork", 12); l += 7<<16;
                shadowminitext(m, l, "Dirk Jones, Stephen Hornback", 12); l += 7<<16;
                shadowminitext(m, l, "James Storey, David Demaret", 12); l += 7<<16;
                shadowminitext(m, l, "Douglas R. Wood", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Sound Engine", 12); l += 7<<16;
                shadowminitext(m, l, "Jim Dose", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Sound & Music Development", 12); l += 7<<16;
                shadowminitext(m, l, "Robert Prince", 12); l += 7<<16;
                shadowminitext(m, l, "Lee Jackson", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Voice Talent", 12); l += 7<<16;
                shadowminitext(m, l, "Lani Minella - Voice Producer", 12); l += 7<<16;
                shadowminitext(m, l, "Jon St. John as \"Duke Nukem\"", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Graphic Design", 12); l += 7<<16;
                shadowminitext(m, l, "Packaging, Manual, Ads", 12); l += 7<<16;
                shadowminitext(m, l, "Robert M. Atkins", 12); l += 7<<16;
                shadowminitext(m, l, "Michael Hadwin", 12); l += 7<<16;
                break;

            case MENU_CREDITS2:
                m = origin.x + (20<<16);
                l = origin.y + (33<<16);

                shadowminitext(m, l, "Special Thanks To", 12); l += 7<<16;
                shadowminitext(m, l, "Steven Blackburn, Tom Hall", 12); l += 7<<16;
                shadowminitext(m, l, "Scott Miller, Joe Siegler", 12); l += 7<<16;
                shadowminitext(m, l, "Terry Nagy, Colleen Compton", 12); l += 7<<16;
                shadowminitext(m, l, "HASH, Inc., FormGen, Inc.", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "The 3D Realms Beta Testers", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Nathan Anderson, Wayne Benner", 12); l += 7<<16;
                shadowminitext(m, l, "Glenn Brensinger, Rob Brown", 12); l += 7<<16;
                shadowminitext(m, l, "Erik Harris, Ken Heckbert", 12); l += 7<<16;
                shadowminitext(m, l, "Terry Herrin, Greg Hively", 12); l += 7<<16;
                shadowminitext(m, l, "Hank Leukart, Eric Baker", 12); l += 7<<16;
                shadowminitext(m, l, "Jeff Rausch, Kelly Rogers", 12); l += 7<<16;
                shadowminitext(m, l, "Mike Duncan, Doug Howell", 12); l += 7<<16;
                shadowminitext(m, l, "Bill Blair", 12); l += 7<<16;

                m = origin.x + (160<<16);
                l = origin.y + (33<<16);

                shadowminitext(m, l, "Company Product Support", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "The following companies were cool", 12); l += 7<<16;
                shadowminitext(m, l, "enough to give us lots of stuff", 12); l += 7<<16;
                shadowminitext(m, l, "during the making of Duke Nukem 3D.", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Altec Lansing Multimedia", 12); l += 7<<16;
                shadowminitext(m, l, "for tons of speakers and the", 12); l += 7<<16;
                shadowminitext(m, l, "THX-licensed sound system.", 12); l += 7<<16;
                shadowminitext(m, l, "For info call 1-800-548-0620", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Creative Labs, Inc.", 12); l += 7<<16;
                l += 3<<16;
                shadowminitext(m, l, "Thanks for the hardware, guys.", 12); l += 7<<16;
                break;

            case MENU_CREDITS3:
                mgametextcenter(origin.x, origin.y + (50<<16), "Duke Nukem 3D is a trademark of\n"
                                                               "3D Realms Entertainment"
                                                               "\n"
                                                               "Duke Nukem 3D\n"
                                                               "(C) 1996 3D Realms Entertainment");

                if (VOLUMEONE)
                {
                    mgametextcenter(origin.x, origin.y + (106<<16), "Please read LICENSE.DOC for shareware\n"
                                                                    "distribution grants and restrictions.");
                }
                mgametextcenter(origin.x, origin.y + ((VOLUMEONE?134:115)<<16), "Made in Dallas, Texas USA");
                break;
            }
        }
        break;

    case MENU_CREDITS31:   // JBF 20031220
    {
#define MENU_YOFFSET 40
#define MENU_INCREMENT(x) (oy += ((x) << 16))  // maybe this should have been MENU_EXCREMENT instead

        int32_t oy = origin.y;

        mgametextcenter(origin.x, MENU_INCREMENT(MENU_YOFFSET), "Developers");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Richard \"TerminX\" Gobeille", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Evan \"Hendricks266\" Ramos", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Alexey \"Nuke.YKT\" Skrybykin", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Dino \"Doom64hunter\" Bollinger", 8);

        mgametextcenter(origin.x, MENU_INCREMENT(11), "Retired developers");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Pierre-Loup \"Plagman\" Griffais", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Philipp \"Helixhorned\" Kutin", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Alex \"pogokeen\" Dawson", 8);

        mgametextcenter(origin.x, MENU_INCREMENT(11), "Special thanks to");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Jonathon \"JonoF\" Fowler", 8);

        mgametextcenter(origin.x, MENU_INCREMENT(11), "Uses BUILD Engine technology by");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Ken \"Awesoken\" Silverman", 8);

#undef MENU_INCREMENT
#undef MENU_YOFFSET
    }
        break;

    case MENU_CREDITS32:
    {
#define MENU_YOFFSET 40
#define MENU_INCREMENT(x) (oy += ((x) << 16))  // maybe this should have been MENU_EXCREMENT instead

        int32_t oy = origin.y;

        mgametextcenter(origin.x, MENU_INCREMENT(MENU_YOFFSET), "Developer");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Alexey \"Nuke.YKT\" Skrybykin", 8);

        mgametextcenter(origin.x, MENU_INCREMENT(11), "Special thanks to");
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(11), "Evan \"Hendricks266\" Ramos", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Richard \"TerminX\" Gobeille", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Sergey \"Maxi Clouds\" Skrybykin", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Yoav \"NY00123\" N.", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Corentin \"MetHy\" Dallay", 8);
        creditsminitext(origin.x + (160 << 16), MENU_INCREMENT(7), "Barry \"sirlemonhead\" Duncan", 8);

#undef MENU_INCREMENT
#undef MENU_YOFFSET
    }
        break;

    case MENU_CREDITS33:
        l = 7;

        mgametextcenter(origin.x, origin.y + ((38-l)<<16), "License and Other Contributors");
        {
            static const char *header[] =
            {
                "This program is distributed under the terms of the",
                "GNU General Public License version 2 as published by the",
                "Free Software Foundation. See gpl-2.0.txt for details.",
                "BUILD engine technology available under license. See buildlic.txt.",
                nullptr,
                "The EDuke32 team thanks the following people for their contributions:",
                nullptr,
            };
            static const char *body[] =
            {
                "Alexey Lysiuk",     // "_mental_" - bugfixes, shader build step in Xcode project
                "Barry Duncan",      // "sirlemonhead" - engine version compatibility
                "Bioman",            // GTK work, APT repository and package upkeep
                "Brandon Bergren",   // "Bdragon" - tiles.cfg
                "Charlie Honig",     // "CONAN" - showview command
                "CL102",             // "CommonLoon102" - mdposoff
                "Dan Gaskill",       // "Danukem" - testing
                "David Koenig",      // "Bargle" - Merged a couple of things from duke3d_w32
                "Ed Coolidge",       // Mapster32 improvements
                "Emile Belanger",    // "Beloko" - original Android work
                "Fox Martins",       // "Fox666" - various patches, Polymost shading and aspect fixes
                "Hunter_rus",        // tons of stuff
                "James Bentler",     // Mapster32 improvements
                "Jasper Foreman",    // netcode contributions
                "Javier Martinez",   // "Malone3D" - EDuke 2.1.1 components
                "Jeff Hart",         // website graphics
                "Jonathan Strander", // "Mblackwell" - testing and feature speccing
                "Jordon Moss",       // "Striker" - various patches, NetDuke32 work
                "Jose del Castillo", // "Renegado" - EDuke 2.1.1 components
                "Lachlan McDonald",  // official EDuke32 icon
                "LeoD",              // bugfixes
                "LSDNinja",          // OS X help and testing
                "Marcus Herbert",    // "rhoenie" - OS X compatibility work
                "Martijn van Antwerpen", // "LittleTijn" - patches, NetDuke32 fixes
                "Matthew Palmer",    // "Usurper" - testing and eduke32.com domain
                "Matt Saettler",     // "Matteus" - NAM, WWII GI, DOS EDuke 2.0 enhancements
                "Mitchell Richters", // "mjr4077au" - audiolib ALSA improvements
                "Ozkan Sezer",       // SDL/GTK version checking improvements
                "Peter Green",       // "Plugwash" - dynamic remapping, custom gametypes
                "Peter Veenstra",    // "Qbix" - port to 64-bit
                "Robin Green",       // CON array support
                "Ryan Gordon",       // "icculus" - icculus.org Duke3D port sound code
                "Stephen Anthony",   // early 64-bit porting work
                "tmyqlfpir",         // patches
                "tueidj",            // Wii port
                "Yoav N.",           // "NY00123" - Linux / SDL patches, engine version compatibility
            };
            EDUKE32_STATIC_ASSERT(ARRAY_SIZE(body) % 3 == 0);
            static const char *footer[] =
            {
                nullptr,
                "Visit eduke32.com for news and updates",
            };

            static constexpr int header_numlines = ARRAY_SIZE(header);
            static constexpr int body_numlines   = ARRAY_SIZE(body);
            static constexpr int footer_numlines = ARRAY_SIZE(footer);

            static constexpr int CCOLUMNS = 3;
            static constexpr int CCOLXBUF = 20;

            int c;
            i = 0;
            for (c = 0; c < header_numlines; c++)
                if (header[c])
                    creditsminitext(origin.x + (160<<16), origin.y + ((17+10+10+8+4+(c*7)-l)<<16), header[c], 8);
            i += c;
            for (c = 0; c < body_numlines; c++)
                if (body[c])
                    creditsminitext(origin.x + ((CCOLXBUF+((320-CCOLXBUF*2)/(CCOLUMNS*2)) +((320-CCOLXBUF*2)/CCOLUMNS)*(c/(body_numlines/CCOLUMNS)))<<16), origin.y + ((17+10+10+8+4+((c%(body_numlines/CCOLUMNS))*7)+(i*7)-l)<<16), body[c], 8);
            i += c/CCOLUMNS;
            for (c = 0; c < footer_numlines; c++)
                if (footer[c])
                    creditsminitext(origin.x + (160<<16), origin.y + ((17+10+10+8+4+(c*7)+(i*7)-l)<<16), footer[c], 8);
        }

        break;

    case MENU_DHHUNTING:
    {
        int t1, t2;
        short ang;
        switch (M_DHHUNTING.currentEntry)
        {
        case 0:
        default:
            t1 = 7098;
            t2 = 7041;
            ang = 16;
            break;
        case 1:
            t1 = 7099;
            t2 = 7042;
            ang = 2032;
            break;
        case 2:
            t1 = 7100;
            t2 = 7043;
            ang = 16;
            break;
        case 3:
            t1 = 7101;
            t2 = 7044;
            ang = 2032;
            break;
        }
        rotatesprite_fs(origin.x+(240<<16), origin.y+(56<<16), 24576L, ang, t1, 2, 0, 64+10);
        rotatesprite_fs(origin.x+(240<<16), origin.y+(42<<16), 24576L, ang, 7104, 2, 0, 10);
        rotatesprite_fs(origin.x+(20<<16), origin.y+(10<<16), 32768L, 0, t2, -64, 0, 128+16+10);
    }
        break;

    case MENU_DHTARGET:
    {
        int t1, t2;
        short ang;
        switch (M_DHTARGET.currentEntry)
        {
        case 0:
        default:
            t1 = 7102;
            t2 = 7045;
            ang = 16;
            break;
        case 1:
            t1 = 7103;
            t2 = 7046;
            ang = 2032;
            break;
            break;
        }
        rotatesprite_fs(origin.x+(240<<16), origin.y+(56<<16), 24576L, ang, t1, 2, 0, 64+10);
        rotatesprite_fs(origin.x+(240<<16), origin.y+(42<<16), 24576L, ang, 7104, 2, 0, 10);
        rotatesprite_fs(origin.x+(20<<16), origin.y+(10<<16), 32768L, 0, t2, -64, 0, 128+16+10);
    }
        break;

    case MENU_DHWEAPON:
    {
        int t1, t2;
        switch (M_DHWEAPON.currentEntry)
        {
        case 0:
        default:
            t1 = 7124;
            t2 = 7066;
            break;
        case 1:
            t1 = 7125;
            t2 = 7067;
            break;
        case 2:
            t1 = 7126;
            t2 = 7068;
            break;
        case 3:
            t1 = 7127;
            t2 = 7069;
            break;
        case 4:
            t1 = 7128;
            t2 = 7070;
            break;
        }
        rotatesprite_fs(origin.x+(240<<16), origin.y+(56<<16), 32768L, 0, t1, 2, 0, 64+10);
        rotatesprite_fs(origin.x+(8<<16), origin.y+(4<<16), 32768L, 0, t2, -64, 0, 128+16+10);
    }
        break;

    case MENU_DHTROPHIES:
        if (g_player[myconnectindex].ps->gm & MODE_GAME)
        {
            if (ud.level_number < 4)
            {
                rotatesprite_fs(origin.x+(160<<16), origin.y+(100<<16), 65536, 0, 1730, 0, 0, 10);
                sub_5469C(origin, 0);
            }
            else
                sub_5469C(origin, 2);
        }
        else
        {
            rotatesprite_fs(origin.x+(160<<16), origin.y+(100<<16),65536, 0, 1730, 0, 0, 10);
            sub_5469C(origin, 1);
        }
        break;
        break;

    default:
        break;
    }
}


static void Menu_ReadSaveGameHeaders();

static void Menu_LoadReadHeaders()
{
    Menu_ReadSaveGameHeaders();

    for (int i = 0; i < g_nummenusaves; ++i)
        MenuEntry_DisableOnCondition(&ME_LOAD[i], g_menusaves[i].isOldVer);
}

static void Menu_SaveReadHeaders()
{
    Menu_ReadSaveGameHeaders();

    for (int i = 0; i < g_nummenusaves; ++i)
        MenuEntry_LookDisabledOnCondition(&ME_SAVE[i], g_menusaves[i].isOldVer);
}

static void Menu_PreInput(MenuEntry_t *entry)
{
    switch (g_currentMenu)
    {

    case MENU_KEYBOARDKEYS:
        if (KB_KeyPressed(sc_Delete))
        {
            auto *column = (MenuCustom2Col_t*)entry->entry;
            char key[2];
            key[0] = ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][0];
            key[1] = ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][1];
            *column->column[M_KEYBOARDKEYS.currentColumn] = 0xff;
            CONFIG_MapKey(M_KEYBOARDKEYS.currentEntry, ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][0], key[0], ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][1], key[1]);
            Menu_SettingsChanged();
            S_PlaySound(RR ? 335 : KICK_HIT);
            KB_ClearKeyDown(sc_Delete);
        }
        break;

    case MENU_LOAD:
        if (KB_KeyPressed(sc_Delete))
        {
            KB_ClearKeyDown(sc_Delete);
            if (M_LOAD.currentEntry < g_nummenusaves)
                Menu_Change(MENU_LOADDELVERIFY);
        }
        break;
    case MENU_SAVE:
        if (KB_KeyPressed(sc_Delete))
        {
            KB_ClearKeyDown(sc_Delete);
            if (0 < M_SAVE.currentEntry && M_SAVE.currentEntry <= (int32_t)g_nummenusaves)
                Menu_Change(MENU_SAVEDELVERIFY);
        }
        break;

    case MENU_LEVELREPLAY:
        if (!m_mousecaught && MOUSEACTIVECONDITIONAL(g_mouseClickState == MOUSE_RELEASED) && g_replayLevelCount > 1)
        {
            int32_t const entryIndex = clamp<int32_t>(g_replayLevelSelectedIndex, 0, g_replayLevelCount - 1);
            vec2_t const replayOrigin = { 0, -(5<<16) };
            ReplayLevelArrowButtons_t const buttons = Menu_GetReplayLevelArrowButtons(replayOrigin, entryIndex);
            int32_t direction = 0;

            if (buttons.canMoveLeft && Menu_ReplayLevelArrowMouse(buttons.leftX, buttons.leftY))
                direction = -1;
            else if (buttons.canMoveRight && Menu_ReplayLevelArrowMouse(buttons.rightX, buttons.rightY))
                direction = 1;

            if (direction != 0)
            {
                m_mousecaught = 1;
                if (Menu_MoveReplayLevelSelection(direction))
                    S_PlaySound(KICK_HIT);
            }
        }
        else if (I_MenuLeft())
        {
            I_MenuLeftClear();
            if (Menu_MoveReplayLevelSelection(-1))
                S_PlaySound(KICK_HIT);
        }
        else if (I_MenuRight())
        {
            I_MenuRightClear();
            if (Menu_MoveReplayLevelSelection(1))
                S_PlaySound(KICK_HIT);
        }
        break;

    case MENU_DUKEMATCHSETUP:
    case MENU_SURVIVALSETUP:
        Menu_LevelSetupInput();
        break;

    default:
        break;
    }
}

static void Menu_PreOptionListDraw(MenuEntry_t *entry, const vec2_t origin)
{
    switch (g_currentMenu)
    {
    case MENU_MOUSEBTNS:
    case MENU_JOYSTICKBTNS:
    case MENU_JOYSTICKAXIS:
        mgametextcenter(origin.x, origin.y + (31<<16), "Select a function to assign");

        Bsprintf(tempbuf, "to %s", g_currentMenu == MENU_JOYSTICKAXIS ? M_JOYSTICKAXIS.title : entry->name);

        mgametextcenter(origin.x, origin.y + ((31+9)<<16), tempbuf);

        mgametextcenter(origin.x, origin.y + (161<<16), "Press \"Escape\" To Cancel");
        break;
    }
}

static int32_t Menu_PreCustom2ColScreen(MenuEntry_t *entry)
{
    if (g_currentMenu == MENU_KEYBOARDKEYS)
    {
        auto *column = (MenuCustom2Col_t*)entry->entry;

        int32_t sc = KB_GetLastScanCode();
        if (sc != sc_None)
        {
            char key[2];
            key[0] = ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][0];
            key[1] = ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][1];

            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

            *column->column[M_KEYBOARDKEYS.currentColumn] = KB_GetLastScanCode();

            CONFIG_MapKey(M_KEYBOARDKEYS.currentEntry, ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][0], key[0], ud.config.KeyboardKeys[M_KEYBOARDKEYS.currentEntry][1], key[1]);
            Menu_SettingsChanged();

            KB_ClearKeyDown(sc);

            return -1;
        }
    }

    return 0;
}

static void Menu_PreCustom2ColScreenDraw(MenuEntry_t *entry, const vec2_t origin)
{
    if (g_currentMenu == MENU_KEYBOARDKEYS)
    {
        Bsprintf(tempbuf, "Press the key to assign as\n"
                          "%s for \"%s\"\n"
                          "\n"
                          "Press \"Escape\" To Cancel"
                          , M_KEYBOARDKEYS.currentColumn?"secondary":"primary", entry->name);
        mgametextcenter(origin.x, origin.y + (90<<16), tempbuf);
    }
}

static void Menu_EntryFocus(/*MenuEntry_t *entry*/)
{
    switch (g_currentMenu)
    {
    case MENU_LOAD:
        if (M_LOAD.currentEntry < (int32_t)g_nummenusaves)
        {
            savebrief_t & sv = g_menusaves[M_LOAD.currentEntry].brief;
            if (sv.isValid())
                G_LoadSaveHeaderNew(sv.path, &savehead);
        }
        break;

    case MENU_SAVE:
        if (0 < M_SAVE.currentEntry && M_SAVE.currentEntry <= (int32_t)g_nummenusaves)
        {
            savebrief_t & sv = g_menusaves[M_SAVE.currentEntry-1].brief;
            if (sv.isValid())
                G_LoadSaveHeaderNew(sv.path, &savehead);
        }
        break;

    default:
        break;
    }
}

#ifdef REDNUKEM_DESKTOP_WIN32
static void Menu_WindowsCommandLineQuote(char * const out, size_t const outSize, char const * const in)
{
    size_t pos = 0;
    if (outSize == 0)
        return;

    out[pos++] = '"';
    for (char const *p = in; *p != '\0' && pos + 2 < outSize; ++p)
    {
        if (*p == '"' || *p == '\\')
            out[pos++] = '\\';
        out[pos++] = *p;
    }
    if (pos + 1 < outSize)
        out[pos++] = '"';
    out[pos] = '\0';
}

static int32_t Menu_ParseVersionNumbers(char const *version, int32_t out[3])
{
    out[0] = out[1] = out[2] = 0;

    int32_t count = 0;
    for (char const *p = version; *p != '\0' && count < 3; )
    {
        while (*p != '\0' && (*p < '0' || *p > '9'))
            ++p;
        if (*p == '\0')
            break;

        out[count++] = Batol(p);

        while (*p >= '0' && *p <= '9')
            ++p;
    }

    return count > 0;
}

static int32_t Menu_IsVersionNewer(char const * const latest, char const * const current)
{
    int32_t latestParts[3], currentParts[3];
    if (!Menu_ParseVersionNumbers(latest, latestParts) || !Menu_ParseVersionNumbers(current, currentParts))
        return Bstrcmp(latest, current) != 0;

    for (int32_t i = 0; i < 3; ++i)
    {
        if (latestParts[i] > currentParts[i])
            return 1;
        if (latestParts[i] < currentParts[i])
            return 0;
    }

    return 0;
}

static int32_t Menu_DownloadTextWinInet(char const * const url, char * const out, size_t const outSize)
{
    if (outSize == 0)
        return 0;

    out[0] = '\0';

    HMODULE const wininet = LoadLibraryA("wininet.dll");
    if (wininet == nullptr)
        return 0;

    typedef void * HINTERNET_LOCAL;
    typedef HINTERNET_LOCAL (WINAPI *InternetOpenAFunc)(LPCSTR, DWORD, LPCSTR, LPCSTR, DWORD);
    typedef HINTERNET_LOCAL (WINAPI *InternetOpenUrlAFunc)(HINTERNET_LOCAL, LPCSTR, LPCSTR, DWORD, DWORD, DWORD_PTR);
    typedef BOOL (WINAPI *InternetReadFileFunc)(HINTERNET_LOCAL, LPVOID, DWORD, LPDWORD);
    typedef BOOL (WINAPI *InternetCloseHandleFunc)(HINTERNET_LOCAL);

    auto const internetOpen = (InternetOpenAFunc)GetProcAddress(wininet, "InternetOpenA");
    auto const internetOpenUrl = (InternetOpenUrlAFunc)GetProcAddress(wininet, "InternetOpenUrlA");
    auto const internetReadFile = (InternetReadFileFunc)GetProcAddress(wininet, "InternetReadFile");
    auto const internetCloseHandle = (InternetCloseHandleFunc)GetProcAddress(wininet, "InternetCloseHandle");

    if (internetOpen == nullptr || internetOpenUrl == nullptr || internetReadFile == nullptr || internetCloseHandle == nullptr)
    {
        FreeLibrary(wininet);
        return 0;
    }

    DWORD constexpr INTERNET_OPEN_TYPE_PRECONFIG_LOCAL = 0;
    DWORD constexpr INTERNET_FLAG_RELOAD_LOCAL = 0x80000000u;
    DWORD constexpr INTERNET_FLAG_NO_CACHE_WRITE_LOCAL = 0x04000000u;
    DWORD constexpr INTERNET_FLAG_SECURE_LOCAL = 0x00800000u;

    HINTERNET_LOCAL const session = internetOpen("RednukemSplitScreen", INTERNET_OPEN_TYPE_PRECONFIG_LOCAL, nullptr, nullptr, 0);
    if (session == nullptr)
    {
        FreeLibrary(wininet);
        return 0;
    }

    char const headers[] = "Accept: application/vnd.github+json\r\nUser-Agent: RednukemSplitScreen\r\n";
    HINTERNET_LOCAL const request = internetOpenUrl(session, url, headers, ARRAY_SIZE(headers) - 1,
                                                    INTERNET_FLAG_RELOAD_LOCAL | INTERNET_FLAG_NO_CACHE_WRITE_LOCAL | INTERNET_FLAG_SECURE_LOCAL, 0);
    if (request == nullptr)
    {
        internetCloseHandle(session);
        FreeLibrary(wininet);
        return 0;
    }

    size_t pos = 0;
    BOOL ok = TRUE;
    while (pos + 1 < outSize)
    {
        DWORD bytesRead = 0;
        DWORD const toRead = (DWORD)min<size_t>(4096, outSize - pos - 1);
        ok = internetReadFile(request, out + pos, toRead, &bytesRead);
        if (!ok || bytesRead == 0)
            break;
        pos += bytesRead;
    }

    out[pos] = '\0';

    internetCloseHandle(request);
    internetCloseHandle(session);
    FreeLibrary(wininet);

    return ok && pos > 0;
}

static int32_t Menu_DownloadFileUrlMon(char const * const url, char const * const destination)
{
    HMODULE const urlmon = LoadLibraryA("urlmon.dll");
    if (urlmon == nullptr)
        return 0;

    typedef HRESULT (WINAPI *URLDownloadToFileAFunc)(void *, LPCSTR, LPCSTR, DWORD, void *);
    auto const download = (URLDownloadToFileAFunc)GetProcAddress(urlmon, "URLDownloadToFileA");
    if (download == nullptr)
    {
        FreeLibrary(urlmon);
        return 0;
    }

    HRESULT const result = download(nullptr, url, destination, 0, nullptr);
    FreeLibrary(urlmon);
    return SUCCEEDED(result);
}

static int32_t Menu_DownloadFileWinInet(char const * const url, char const * const destination)
{
    HMODULE const wininet = LoadLibraryA("wininet.dll");
    if (wininet == nullptr)
        return 0;

    typedef void * HINTERNET_LOCAL;
    typedef HINTERNET_LOCAL (WINAPI *InternetOpenAFunc)(LPCSTR, DWORD, LPCSTR, LPCSTR, DWORD);
    typedef HINTERNET_LOCAL (WINAPI *InternetOpenUrlAFunc)(HINTERNET_LOCAL, LPCSTR, LPCSTR, DWORD, DWORD, DWORD_PTR);
    typedef BOOL (WINAPI *InternetReadFileFunc)(HINTERNET_LOCAL, LPVOID, DWORD, LPDWORD);
    typedef BOOL (WINAPI *InternetCloseHandleFunc)(HINTERNET_LOCAL);

    auto const internetOpen = (InternetOpenAFunc)GetProcAddress(wininet, "InternetOpenA");
    auto const internetOpenUrl = (InternetOpenUrlAFunc)GetProcAddress(wininet, "InternetOpenUrlA");
    auto const internetReadFile = (InternetReadFileFunc)GetProcAddress(wininet, "InternetReadFile");
    auto const internetCloseHandle = (InternetCloseHandleFunc)GetProcAddress(wininet, "InternetCloseHandle");

    if (internetOpen == nullptr || internetOpenUrl == nullptr || internetReadFile == nullptr || internetCloseHandle == nullptr)
    {
        FreeLibrary(wininet);
        return 0;
    }

    FILE * const fp = fopen(destination, "wb");
    if (fp == nullptr)
    {
        FreeLibrary(wininet);
        return 0;
    }

    DWORD constexpr INTERNET_OPEN_TYPE_PRECONFIG_LOCAL = 0;
    DWORD constexpr INTERNET_FLAG_RELOAD_LOCAL = 0x80000000u;
    DWORD constexpr INTERNET_FLAG_NO_CACHE_WRITE_LOCAL = 0x04000000u;
    DWORD constexpr INTERNET_FLAG_SECURE_LOCAL = 0x00800000u;

    HINTERNET_LOCAL const session = internetOpen("RednukemSplitScreen", INTERNET_OPEN_TYPE_PRECONFIG_LOCAL, nullptr, nullptr, 0);
    if (session == nullptr)
    {
        fclose(fp);
        FreeLibrary(wininet);
        return 0;
    }

    char const headers[] = "User-Agent: RednukemSplitScreen\r\n";
    HINTERNET_LOCAL const request = internetOpenUrl(session, url, headers, ARRAY_SIZE(headers) - 1,
                                                    INTERNET_FLAG_RELOAD_LOCAL | INTERNET_FLAG_NO_CACHE_WRITE_LOCAL | INTERNET_FLAG_SECURE_LOCAL, 0);
    if (request == nullptr)
    {
        internetCloseHandle(session);
        fclose(fp);
        FreeLibrary(wininet);
        return 0;
    }

    char buffer[32768];
    BOOL ok = TRUE;

    for (;;)
    {
        DWORD bytesRead = 0;
        ok = internetReadFile(request, buffer, ARRAY_SIZE(buffer), &bytesRead);
        if (!ok || bytesRead == 0)
            break;

        if (fwrite(buffer, 1, bytesRead, fp) != bytesRead)
        {
            ok = FALSE;
            break;
        }
    }

    internetCloseHandle(request);
    internetCloseHandle(session);
    fclose(fp);
    FreeLibrary(wininet);

    return ok;
}

static int32_t Menu_DownloadRednukemUpdatePackage(char const * const url, char const * const destination)
{
    remove(destination);
    return Menu_DownloadFileWinInet(url, destination) || Menu_DownloadFileUrlMon(url, destination);
}

struct rednukemUpdateDownloadParams_t
{
    char url[1024];
    char destination[BMAX_PATH];
};

static DWORD WINAPI Menu_DownloadRednukemUpdateThread(void * const data)
{
    rednukemUpdateDownloadParams_t * const params = (rednukemUpdateDownloadParams_t *)data;
    int32_t const ok = params != nullptr && Menu_DownloadRednukemUpdatePackage(params->url, params->destination);
    delete params;
    InterlockedExchange(&g_redUpdateDownloadResult, ok ? 1 : -1);
    return 0;
}

static void Menu_CreateParentDirectories(char const * const filename)
{
    char path[BMAX_PATH];
    Bstrncpyz(path, filename, ARRAY_SIZE(path));

    for (char *p = path; *p != '\0'; ++p)
    {
        if (*p != '/' && *p != '\\')
            continue;

        char const saved = *p;
        *p = '\0';

        if (path[0] != '\0' && !(path[1] == ':' && path[2] == '\0'))
            CreateDirectoryA(path, nullptr);

        *p = saved;
    }
}

static int32_t Menu_UpdatePathHasSuffix(char const * const path, char const * const suffix)
{
    size_t const pathLen = Bstrlen(path);
    size_t const suffixLen = Bstrlen(suffix);

    return pathLen >= suffixLen && Bstrcasecmp(path + pathLen - suffixLen, suffix) == 0;
}

static int32_t Menu_ShouldSkipRednukemUpdateEntry(char const * const rel)
{
    if (rel[0] == '\0' || rel[0] == '/' || rel[0] == '\\' || Bstrchr(rel, ':') != nullptr)
        return 1;

    if (Bstrstr(rel, "../") != nullptr || Bstrstr(rel, "/../") != nullptr || Bstrstr(rel, "..\\") != nullptr || Bstrstr(rel, "\\..\\") != nullptr)
        return 1;

    if (Bstrncasecmp(rel, "saves/", 6) == 0 || Bstrncasecmp(rel, "save/", 5) == 0 ||
        Bstrncasecmp(rel, "screenshots/", 12) == 0 || Bstrncasecmp(rel, "texturecache/", 13) == 0)
        return 1;

    return Menu_UpdatePathHasSuffix(rel, ".grp") || Menu_UpdatePathHasSuffix(rel, ".cfg") ||
           Menu_UpdatePathHasSuffix(rel, ".log") || Menu_UpdatePathHasSuffix(rel, ".dmp") ||
           Menu_UpdatePathHasSuffix(rel, ".sav") || Menu_UpdatePathHasSuffix(rel, ".z64") ||
           Menu_UpdatePathHasSuffix(rel, ".n64") || Menu_UpdatePathHasSuffix(rel, ".v64") ||
           Menu_UpdatePathHasSuffix(rel, ".rom");
}

static char const *Menu_StripRednukemUpdatePackageRoot(char const * const rel)
{
    char const * const slash = Bstrchr(rel, '/');
    if (slash == nullptr)
        return rel;

    size_t const firstPartLen = slash - rel;
    char firstPart[BMAX_PATH];
    if (firstPartLen >= ARRAY_SIZE(firstPart))
        return rel;

    Bmemcpy(firstPart, rel, firstPartLen);
    firstPart[firstPartLen] = '\0';

    if (Bstrncasecmp(firstPart, "rednukem-split-screen-", 23) == 0)
        return slash + 1;

    return rel;
}

static int32_t Menu_NormalizeRednukemUpdateEntryName(char * const out, size_t const outSize, char const * raw)
{
    if (outSize == 0)
        return 0;

    if (raw[0] == '|')
        ++raw;

    size_t pos = 0;
    for (; *raw != '\0' && pos + 1 < outSize; ++raw)
        out[pos++] = (*raw == '\\') ? '/' : *raw;

    out[pos] = '\0';

    char const * const stripped = Menu_StripRednukemUpdatePackageRoot(out);
    if (stripped != out)
        Bmemmove(out, stripped, Bstrlen(stripped) + 1);

    return !Menu_ShouldSkipRednukemUpdateEntry(out);
}

static int32_t Menu_ExtractRednukemUpdateZip(char const * const zipPath, char const * const rootPath)
{
    if (kzaddstack(zipPath) < 0)
        return 0;

    char found[BMAX_PATH];
    char rel[BMAX_PATH];
    char dest[BMAX_PATH];
    char buffer[32768];
    int32_t extracted = 0;

    Bstrcpy(found, "*");
    kzfindfilestart(found);

    while (kzfindfile(found))
    {
        if (found[0] != '|')
            continue;

        if (!Menu_NormalizeRednukemUpdateEntryName(rel, ARRAY_SIZE(rel), found))
            continue;

        size_t const relLen = Bstrlen(rel);
        if (relLen == 0 || rel[relLen - 1] == '/')
            continue;

        if (!kzopen(found))
            continue;

        Bsnprintf(dest, ARRAY_SIZE(dest), "%s/%s", rootPath, rel);
        Bcorrectfilename(dest, 0);
        Menu_CreateParentDirectories(dest);

        FILE * const fp = fopen(dest, "wb");
        if (fp == nullptr)
        {
            kzclose();
            kzuninit();
            return 0;
        }

        int32_t remaining = kzfilelength();
        while (remaining > 0)
        {
            int32_t const chunk = min<int32_t>(remaining, ARRAY_SIZE(buffer));
            if (kzread(buffer, chunk) != chunk || fwrite(buffer, 1, chunk, fp) != (size_t)chunk)
            {
                fclose(fp);
                kzclose();
                kzuninit();
                return 0;
            }

            remaining -= chunk;
        }

        fclose(fp);
        kzclose();
        ++extracted;
    }

    kzuninit();
    return extracted > 0;
}

static void Menu_AttachRednukemUpdaterConsole(void)
{
    AllocConsole();
    FILE *dummy;
    freopen_s(&dummy, "CONOUT$", "w", stdout);
    freopen_s(&dummy, "CONOUT$", "w", stderr);
    freopen_s(&dummy, "CONIN$", "r", stdin);
    setvbuf(stdout, nullptr, _IONBF, 0);
    setvbuf(stderr, nullptr, _IONBF, 0);
    SetConsoleTitleA("Rednukem Split-Screen Updater");
}

static int32_t Menu_StartUpdatedRednukemGame(char const * const exePath, char const * const rootPath)
{
    char exeQuoted[BMAX_PATH * 2];
    Menu_WindowsCommandLineQuote(exeQuoted, sizeof(exeQuoted), exePath);

    char commandLine[BMAX_PATH * 2 + 64];
    Bsnprintf(commandLine, sizeof(commandLine), "%s -noinstancechecking", exeQuoted);

    STARTUPINFOA startupInfo {};
    PROCESS_INFORMATION processInfo {};
    startupInfo.cb = sizeof(startupInfo);

    if (!CreateProcessA(nullptr, commandLine, nullptr, nullptr, FALSE, 0, nullptr, rootPath, &startupInfo, &processInfo))
        return 0;

    CloseHandle(processInfo.hThread);
    CloseHandle(processInfo.hProcess);
    return 1;
}

int32_t Menu_RunRednukemUpdaterMode(int argc, char const* const* argv)
{
    if (argc < 7 || Bstrcmp(argv[1], "-rednukem-split-screen-updater") != 0)
        return 0;

    DWORD const pidToWait = (DWORD)Bstrtoul(argv[2], nullptr, 10);
    char const * const rootPath = argv[3];
    char const * const exePath = argv[4];
    char const * const zipPath = argv[5];
    char const * const version = argv[6];

    Menu_AttachRednukemUpdaterConsole();

    printf("\nRednukem Split-Screen updater\n");
    printf("Updating Rednukem Split-Screen to %s\n\n", version);
    printf("Please wait. Do not close this window.\n\n");

    printf("[1/4] Waiting for the game to close...\n");
    HANDLE const process = OpenProcess(SYNCHRONIZE, FALSE, pidToWait);
    if (process != nullptr)
    {
        WaitForSingleObject(process, 30000);
        CloseHandle(process);
    }
    Sleep(500);

    printf("[2/4] Checking downloaded package...\n");
    FILE * const zipFile = fopen(zipPath, "rb");
    if (zipFile == nullptr)
        goto fail;
    fclose(zipFile);

    printf("[3/4] Installing files...\n");
    if (!Menu_ExtractRednukemUpdateZip(zipPath, rootPath))
        goto fail;

    printf("[4/4] Restarting Rednukem Split-Screen...\n");
    remove(zipPath);

    if (!Menu_StartUpdatedRednukemGame(exePath, rootPath))
        goto fail;

    printf("\nUpdate installed.\n");
    Sleep(1000);
    return 1;

fail:
    printf("\nUpdate failed.\n");
    printf("The game folder was left untouched where possible.\n");
    printf("Press Enter to close this window.\n");
    getchar();
    return 1;
}

static int32_t Menu_ExtractJsonStringValue(char const * const json, char const * const key, char * const out, size_t const outSize)
{
    if (outSize == 0)
        return 0;

    out[0] = '\0';

    char keyPattern[128];
    Bsnprintf(keyPattern, sizeof(keyPattern), "\"%s\"", key);

    char const *keyPos = Bstrstr(json, keyPattern);
    if (keyPos == nullptr)
        return 0;

    char const *value = Bstrchr(keyPos + Bstrlen(keyPattern), ':');
    if (value == nullptr)
        return 0;

    ++value;
    while (*value == ' ' || *value == '\t' || *value == '\r' || *value == '\n')
        ++value;

    if (*value != '"')
        return 0;

    ++value;

    size_t pos = 0;
    while (*value != '\0' && *value != '"' && pos + 1 < outSize)
    {
        if (*value == '\\' && value[1] != '\0')
            ++value;
        out[pos++] = *value++;
    }

    out[pos] = '\0';
    return out[0] != '\0';
}

// Like Menu_ExtractJsonStringValue, but only matches a key of the outermost object, so a
// "name" inside "author" or "assets" is never taken for the release's own "name".
static int32_t Menu_ExtractJsonTopLevelString(char const * const json, char const * const key, char * const out, size_t const outSize)
{
    size_t const keyLength = Bstrlen(key);
    int32_t depth = 0;

    for (char const *p = json; *p != '\0'; ++p)
    {
        if (*p == '{' || *p == '[')
            ++depth;
        else if (*p == '}' || *p == ']')
            --depth;
        else if (*p == '"')
        {
            char const * const start = p + 1;

            for (++p; *p != '\0' && *p != '"'; ++p)
                if (*p == '\\' && p[1] != '\0')
                    ++p;

            if (*p == '\0')
                return 0;

            if (depth != 1 || (size_t)(p - start) != keyLength || Bstrncmp(start, key, keyLength) != 0)
                continue;

            char const *after = p + 1;
            while (*after == ' ' || *after == '\t' || *after == '\r' || *after == '\n')
                ++after;

            if (*after == ':')
                return Menu_ExtractJsonStringValue(start - 1, key, out, outSize);
        }
    }

    return 0;
}

// The N of "build N" in a release title such as "Rednukem Split-Screen v0.10 (build 9)"; 0 if none.
static int32_t Menu_ParseReleaseBuild(char const * const title)
{
    for (char const *p = title; *p != '\0'; ++p)
    {
        if (Bstrncasecmp(p, "build", 5) != 0)
            continue;

        char const *number = p + 5;
        while (*number == ' ' || *number == '#')
            ++number;

        if (*number >= '0' && *number <= '9')
            return Batol(number);
    }

    return 0;
}

// A higher version is newer. The same version is newer only when its build number is higher;
// a release whose title has no build number (0) never counts as newer than the same version.
static int32_t Menu_IsUpdateNewer(char const * const latestVersion, int32_t const latestBuild, char const * const currentVersion, int32_t const currentBuild)
{
    if (Menu_IsVersionNewer(latestVersion, currentVersion))
        return 1;

    if (Menu_IsVersionNewer(currentVersion, latestVersion))
        return 0;

    return latestBuild > currentBuild;
}

static int32_t Menu_ExtractReleaseZipUrl(char const * const json, char * const out, size_t const outSize)
{
    char const *search = json;
    char fallback[1024] = "";

    while ((search = Bstrstr(search, "\"browser_download_url\"")) != nullptr)
    {
        char url[1024];
        if (Menu_ExtractJsonStringValue(search, "browser_download_url", url, sizeof(url)) && Bstrstr(url, ".zip") != nullptr)
        {
            if (Bstrstr(url, "windows") != nullptr && Bstrstr(url, "x64") != nullptr)
            {
                Bstrncpyz(out, url, outSize);
                return 1;
            }

            if (fallback[0] == '\0')
                Bstrncpyz(fallback, url, sizeof(fallback));
        }

        search += 22;
    }

    if (fallback[0] == '\0')
        return 0;

    Bstrncpyz(out, fallback, outSize);
    return 1;
}

static DWORD WINAPI Menu_CheckRednukemUpdateThread(void *)
{
    char json[65536];
    char latestVersion[64];
    char downloadUrl[1024];
    char const apiUrl[] = "https://api.github.com/repos/ranitado/rednukem-split-screen/releases/latest";

    int32_t const ok = Menu_DownloadTextWinInet(apiUrl, json, sizeof(json))
        && Menu_ExtractJsonStringValue(json, "tag_name", latestVersion, sizeof(latestVersion))
        && Menu_ExtractReleaseZipUrl(json, downloadUrl, sizeof(downloadUrl));

    if (ok)
    {
        char releaseTitle[256];
        Bstrncpyz(g_redUpdateLatestVersion, latestVersion, sizeof(g_redUpdateLatestVersion));
        Bstrncpyz(g_redUpdateDownloadUrl, downloadUrl, sizeof(g_redUpdateDownloadUrl));
        g_redUpdateLatestBuild = Menu_ExtractJsonTopLevelString(json, "name", releaseTitle, sizeof(releaseTitle))
            ? Menu_ParseReleaseBuild(releaseTitle) : 0;
    }

    InterlockedExchange(&g_redUpdateCheckResult, ok ? 1 : -1);
    return 0;
}

static int32_t Menu_LaunchRednukemUpdater(char const * const zipPath)
{
    char exePath[BMAX_PATH];
    if (GetModuleFileNameA(nullptr, exePath, ARRAY_SIZE(exePath)) == 0)
        return 0;

    char rootPath[BMAX_PATH];
    Bstrncpyz(rootPath, exePath, sizeof(rootPath));
    char * const slash = Bstrrchr(rootPath, '\\');
    if (slash == nullptr)
        return 0;
    *slash = '\0';

    char tempPath[BMAX_PATH];
    if (!GetTempPathA(ARRAY_SIZE(tempPath), tempPath))
        return 0;

    char updaterPath[BMAX_PATH];
    Bsnprintf(updaterPath, sizeof(updaterPath), "%srednukem-split-screen-updater-%lu.exe", tempPath, (unsigned long)GetCurrentProcessId());

    if (!CopyFileA(exePath, updaterPath, FALSE))
        return 0;

    char updaterQuoted[BMAX_PATH * 2], rootQuoted[BMAX_PATH * 2], exeQuoted[BMAX_PATH * 2], zipQuoted[BMAX_PATH * 2], versionQuoted[256];
    Menu_WindowsCommandLineQuote(updaterQuoted, sizeof(updaterQuoted), updaterPath);
    Menu_WindowsCommandLineQuote(rootQuoted, sizeof(rootQuoted), rootPath);
    Menu_WindowsCommandLineQuote(exeQuoted, sizeof(exeQuoted), exePath);
    Menu_WindowsCommandLineQuote(zipQuoted, sizeof(zipQuoted), zipPath);
    Menu_WindowsCommandLineQuote(versionQuoted, sizeof(versionQuoted), g_redUpdateLatestVersion[0] != '\0' ? Menu_RednukemLatestReleaseName() : "latest version");

    char commandLine[BMAX_PATH * 6];
    Bsnprintf(commandLine, sizeof(commandLine), "%s -rednukem-split-screen-updater %lu %s %s %s %s",
              updaterQuoted, (unsigned long)GetCurrentProcessId(), rootQuoted, exeQuoted, zipQuoted, versionQuoted);

    STARTUPINFOA startupInfo {};
    PROCESS_INFORMATION processInfo {};
    startupInfo.cb = sizeof(startupInfo);

    if (!CreateProcessA(updaterPath, commandLine, nullptr, nullptr, FALSE, 0, nullptr, rootPath, &startupInfo, &processInfo))
    {
        DeleteFileA(updaterPath);
        return 0;
    }

    CloseHandle(processInfo.hThread);
    CloseHandle(processInfo.hProcess);
    return 1;
}

static void Menu_UpdateRednukemUpdateCheck(void)
{
    if (g_redUpdateDownloadThread != nullptr)
    {
        DWORD exitCode = 0;
        if (GetExitCodeThread(g_redUpdateDownloadThread, &exitCode) && exitCode == STILL_ACTIVE)
            return;

        CloseHandle(g_redUpdateDownloadThread);
        g_redUpdateDownloadThread = nullptr;

        if (InterlockedCompareExchange(&g_redUpdateDownloadResult, 0, 0) != 1)
        {
            remove(g_redUpdateDownloadZipPath);
            g_redUpdateDownloadZipPath[0] = '\0';
            Bstrncpyz(g_redUpdateStatus, "Download failed", sizeof(g_redUpdateStatus));
            return;
        }

        Bsnprintf(g_redUpdateStatus, sizeof(g_redUpdateStatus), "Installing %s...", Menu_RednukemLatestReleaseName());
        if (!Menu_LaunchRednukemUpdater(g_redUpdateDownloadZipPath))
        {
            remove(g_redUpdateDownloadZipPath);
            g_redUpdateDownloadZipPath[0] = '\0';
            Bstrncpyz(g_redUpdateStatus, "Could not start updater", sizeof(g_redUpdateStatus));
            return;
        }

        CONFIG_WriteSetup(0);
        app_exit(EXIT_SUCCESS);
    }

    if (g_redUpdateCheckThread == nullptr)
        return;

    DWORD exitCode = 0;
    if (GetExitCodeThread(g_redUpdateCheckThread, &exitCode) && exitCode == STILL_ACTIVE)
        return;

    CloseHandle(g_redUpdateCheckThread);
    g_redUpdateCheckThread = nullptr;

    if (InterlockedCompareExchange(&g_redUpdateCheckResult, 0, 0) != 1)
    {
        g_redUpdateInstallAvailable = RED_UPDATE_INSTALL_NONE;
        Bstrncpyz(g_redUpdateStatus, "Update check failed", sizeof(g_redUpdateStatus));
        return;
    }

    if (!Menu_IsUpdateNewer(g_redUpdateLatestVersion, g_redUpdateLatestBuild, REDNUKEM_SPLITSCREEN_VERSION, REDNUKEM_SPLITSCREEN_BUILD))
    {
        Bsnprintf(g_redUpdateStatus, sizeof(g_redUpdateStatus), "No new updates  Latest: %s", Menu_RednukemLatestReleaseName());
        g_redUpdateInstallAvailable = RED_UPDATE_INSTALL_REINSTALL_LATEST;
        return;
    }

    Bsnprintf(g_redUpdateStatus, sizeof(g_redUpdateStatus), "Update found: %s", Menu_RednukemLatestReleaseName());
    g_redUpdateInstallAvailable = RED_UPDATE_INSTALL_NEW_VERSION;
}

static void Menu_StartRednukemUpdateCheck(void)
{
    if (g_redUpdateCheckThread != nullptr)
    {
        Bstrncpyz(g_redUpdateStatus, "Searching...", sizeof(g_redUpdateStatus));
        return;
    }

    g_redUpdateInstallAvailable = RED_UPDATE_INSTALL_NONE;
    g_redUpdateLatestVersion[0] = '\0';
    g_redUpdateLatestBuild = 0;
    g_redUpdateDownloadUrl[0] = '\0';
    InterlockedExchange(&g_redUpdateCheckResult, 0);
    Bstrncpyz(g_redUpdateStatus, "Searching...", sizeof(g_redUpdateStatus));

    g_redUpdateCheckThread = CreateThread(nullptr, 0, Menu_CheckRednukemUpdateThread, nullptr, 0, nullptr);
    if (g_redUpdateCheckThread == nullptr)
        Bstrncpyz(g_redUpdateStatus, "Update check failed", sizeof(g_redUpdateStatus));
}

static void Menu_InstallRednukemUpdate(void)
{
    if (g_redUpdateDownloadThread != nullptr)
    {
        Bsnprintf(g_redUpdateStatus, sizeof(g_redUpdateStatus), "Downloading %s...", Menu_RednukemLatestReleaseName());
        return;
    }

    if (g_redUpdateInstallAvailable == RED_UPDATE_INSTALL_NONE || g_redUpdateDownloadUrl[0] == '\0')
    {
        Bstrncpyz(g_redUpdateStatus, "No update ready", sizeof(g_redUpdateStatus));
        return;
    }

    char tempPath[BMAX_PATH];
    if (!GetTempPathA(ARRAY_SIZE(tempPath), tempPath))
    {
        Bstrncpyz(g_redUpdateStatus, "Could not prepare update", sizeof(g_redUpdateStatus));
        return;
    }

    Bsnprintf(g_redUpdateDownloadZipPath, sizeof(g_redUpdateDownloadZipPath), "%srednukem-split-screen-update-%lu.zip",
              tempPath, (unsigned long)GetCurrentProcessId());
    remove(g_redUpdateDownloadZipPath);

    rednukemUpdateDownloadParams_t * const params = new rednukemUpdateDownloadParams_t;
    Bstrncpyz(params->url, g_redUpdateDownloadUrl, sizeof(params->url));
    Bstrncpyz(params->destination, g_redUpdateDownloadZipPath, sizeof(params->destination));

    InterlockedExchange(&g_redUpdateDownloadResult, 0);
    g_redUpdateDownloadThread = CreateThread(nullptr, 0, Menu_DownloadRednukemUpdateThread, params, 0, nullptr);
    if (g_redUpdateDownloadThread == nullptr)
    {
        delete params;
        g_redUpdateDownloadZipPath[0] = '\0';
        Bstrncpyz(g_redUpdateStatus, "Could not start download", sizeof(g_redUpdateStatus));
        return;
    }

    Bsnprintf(g_redUpdateStatus, sizeof(g_redUpdateStatus), "Downloading %s...", Menu_RednukemLatestReleaseName());
}
#endif

static void Menu_StartGameWithoutSkill(void)
{
    // A new game from inside a Survival game: Survival ends first (its players are not joining it).
    Survival_EndForMenu("a new game");
    RedSplit_ResetCampaignOptions();

    ud.m_player_skill = M_SKILL.currentEntry+1;

    g_skillSoundVoice = S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

    ud.m_respawn_monsters = 0;

    ud.m_monsters_off = ud.monsters_off = 0;

    ud.m_respawn_items = 0;
    ud.m_respawn_inventory = 0;
    ud.m_coop = g_redSplitPendingNewGamePlayerCount > 1 ? 1 : 0;
    ud.playerai = 0;
    g_redSplitDukeMatchMode = 0;
    g_redSplitDukeMatchHumanPlayers = g_redSplitPendingNewGamePlayerCount;
    g_redSplitDukeMatchBots = 0;
    g_redSplitDukeMatchType = 0;

    // Players 1-4 start a new game with their saved options, also from the pause menu (in a game).
    CONFIG_ApplyRedSplitPlayerOptions();
    RedSplit_AssignInputsForPlayerCount(g_redSplitPendingNewGamePlayerCount);
    RedSplit_SetPlayerCount(g_redSplitPendingNewGamePlayerCount);
    M_ResetReplayCampaignProgress();

    G_NewGame_EnterLevel();
}

static int32_t Menu_ValidateDukeMatchLevel(int32_t const levelNum)
{
    for (int32_t i = 0; i < MEOS_DUKEMATCH_LEVEL.numOptions; ++i)  // the maps offered
    {
        if (MEOSV_DUKEMATCH_LEVELS[i] == levelNum)
            return levelNum;
    }

    return MEOSV_DUKEMATCH_LEVELS[0];
}

// A Survival map, or Stadium (Survival's first choice) for one it does not offer, such as Piracy
// or Shaft, which it no longer does.
static int32_t Menu_ValidateSurvivalLevel(int32_t const levelNum)
{
    for (int32_t i = 0; i < MEOS_SURVIVAL_LEVEL.numOptions; ++i)  // the maps offered
        if (MEOSV_SURVIVAL_LEVELS[i] == levelNum)
            return levelNum;

    return MEOSV_SURVIVAL_LEVELS[0];
}

// START in Survival Options (and PLAY AGAIN on the results screen).
static void Menu_StartSurvivalGame(void)
{
    // Players 1-4 start a new game with their saved options, also from the pause menu (in a game).
    CONFIG_ApplyRedSplitPlayerOptions();
    Survival_StartGame(g_survivalPendingPlayers + 1, Menu_ValidateSurvivalLevel(g_survivalPendingLevel),
                       g_survivalPendingDifficulty, 1);
}

static void Menu_StartDukeMatchGame(void)
{
    int32_t const type = clamp<int32_t>(g_redSplitPendingDukeMatchType, 0, 3);
    int32_t limit = 0;

    if (type == DM_TYPE_TIMELIMIT)
        limit = g_redSplitPendingDukeMatchTimeLimit;
    else if (type == DM_TYPE_FRAGLIMIT)
        limit = g_redSplitPendingDukeMatchFragLimit;
    else if (type == DM_TYPE_SURVIVOR)
        limit = g_redSplitPendingDukeMatchLives;

    // Players 1-4 start a new game with their saved options, also from the pause menu (in a game).
    CONFIG_ApplyRedSplitPlayerOptions();
    DukeMatch_StartMatch(g_redSplitPendingDukeMatchHumanPlayers + 1, g_redSplitPendingDukeMatchBots,
                         g_redSplitPendingDukeMatchBotSkill, type, limit,
                         Menu_ValidateDukeMatchLevel(g_redSplitPendingDukeMatchLevel));
}

static void Menu_PrepareNewGameFirstLevel(void)
{
    ud.m_volume_number = 0;
    ud.m_level_number = 0;
}

static inline int32_t RedSplit_MenuCurrentPlayerCount(void)
{
    return g_fakeMultiMode > 1 ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;
}

static uint32_t s_redSplitGlobalMenuPadButtons[RN_SPLIT_INPUT_PAD5 - RN_SPLIT_INPUT_PAD1 + 1] = {};
static int32_t s_redSplitLastMenuPad = -1;
static int32_t s_redSplitLastMenuPadClock = 0;
static int32_t s_redSplitLastMenuPadInGame = 0;  // that press was in the pause menu of a running game
static int32_t s_redSplitLastMenuKbmClock = -1;  // the same for the keyboard and mouse
static int32_t s_redSplitLastMenuKbmInGame = 0;
static uint32_t s_redSplitMenuShoulderPressed = 0;  // L or R pressed on a pad this frame (CONTROLLER_BUTTON_ bits)

static inline int32_t RedSplit_MenuInGame(void)
{
    return g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME);
}

static inline int32_t RedSplit_MenuInputSourceToPad(int32_t const inputSource)
{
    return (inputSource >= RN_SPLIT_INPUT_PAD1 && inputSource <= RN_SPLIT_INPUT_PAD5) ? inputSource - RN_SPLIT_INPUT_PAD1 : -1;
}

static inline int32_t RedSplit_MenuPadToInputSource(int32_t const padIndex)
{
    return RN_SPLIT_INPUT_PAD1 + padIndex;
}

static int32_t RedSplit_MenuInputSourceConnected(int32_t const inputSource)
{
    if (inputSource == RN_SPLIT_INPUT_KBM)
        return 1;

    int32_t const padIndex = RedSplit_MenuInputSourceToPad(inputSource);
    if (padIndex < 0 || padIndex >= joyGetConnectedGamepadCount())
        return 0;

    gamepadstate_t state;
    return joyGetGamepadState(padIndex, &state) >= 0 && state.connected;
}

static int32_t RedSplit_MenuInputUsedByEarlierPlayer(int32_t const inputSource, int32_t const playerNum)
{
    if (inputSource == RN_SPLIT_INPUT_NONE)
        return 0;

    for (int32_t i = 0; i < playerNum; ++i)
        if (g_redSplitPlayerInput[i] == inputSource)
            return g_redSplitPlayerInputManual[playerNum] ? 0 : 1;

    return 0;
}

static int32_t RedSplit_MenuInputUsedByEarlierPlayerStrict(int32_t const inputSource, int32_t const playerNum)
{
    if (inputSource == RN_SPLIT_INPUT_NONE)
        return 0;

    for (int32_t i = 0; i < playerNum; ++i)
        if (g_redSplitPlayerInput[i] == inputSource)
            return 1;

    return 0;
}

static int32_t RedSplit_MenuInputUsedByAnyActivePlayer(int32_t const inputSource, int32_t const playerCount)
{
    if (inputSource == RN_SPLIT_INPUT_NONE)
        return 0;

    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);
    for (int32_t playerNum = 0; playerNum < clampedPlayerCount; ++playerNum)
        if (g_redSplitPlayerInput[playerNum] == inputSource)
            return 1;

    return 0;
}

static int32_t RedSplit_MenuSavedInputUsedByAnyActivePlayer(int32_t const inputSource, int32_t const playerCount)
{
    if (inputSource == RN_SPLIT_INPUT_NONE)
        return 0;

    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);
    for (int32_t playerNum = 0; playerNum < clampedPlayerCount; ++playerNum)
        if (g_redSplitSavedPlayerInput[playerNum] == inputSource)
            return 1;

    return 0;
}

// A new key or mouse button press since the last call. (KB_KeyWaiting() is no use here: nothing
// in the menus empties the key queue, so it stayed true after one Enter and every later pad press
// counted as the keyboard.)
static int32_t RedSplit_MenuKeyboardMousePressed(void)
{
    static uint8_t keysDown[MAXKEYBOARDSCAN];
    static int32_t mouseButtons;
    int32_t pressed = 0;

    for (int32_t sc = 0; sc < MAXKEYBOARDSCAN; ++sc)
    {
        uint8_t const down = KB_KeyPressed(sc) != 0;
        pressed |= down && !keysDown[sc];
        keysDown[sc] = down;
    }

    int32_t const buttons = MOUSE_GetButtons();
    pressed |= (buttons & ~mouseButtons) != 0;
    mouseButtons = buttons;
    return pressed;
}

// A press in the menus less than 4 s ago (a negative age means the game clock was reset since).
static inline int32_t RedSplit_MenuPressRecent(int32_t const pressClock)
{
    int32_t const age = (int32_t)totalclock - pressClock;
    return pressClock >= 0 && age >= 0 && age <= TICRATE * 4;
}

static void RedSplit_PollGlobalMenuPads(void)
{
    int32_t const padCount = min<int32_t>(joyGetConnectedGamepadCount(), (int32_t)ARRAY_SIZE(s_redSplitGlobalMenuPadButtons));
    uint32_t const shoulders = (1u << CONTROLLER_BUTTON_LEFTSHOULDER) | (1u << CONTROLLER_BUTTON_RIGHTSHOULDER);

    s_redSplitMenuShoulderPressed = 0;

    for (int32_t padIndex = 0; padIndex < padCount; ++padIndex)
    {
        gamepadstate_t state;
        if (joyGetGamepadState(padIndex, &state) < 0)
        {
            s_redSplitGlobalMenuPadButtons[padIndex] = 0;
            continue;
        }

        uint32_t const pressed = state.buttons & ~s_redSplitGlobalMenuPadButtons[padIndex];
        s_redSplitGlobalMenuPadButtons[padIndex] = state.buttons;

        // Like the D-pad, any pad works the menus, except in the second after a player pauses.
        if (!CONTROL_UserInputFilterActive())
            s_redSplitMenuShoulderPressed |= pressed & shoulders;

        if (pressed & ((1u << CONTROLLER_BUTTON_A) | (1u << CONTROLLER_BUTTON_START)))
        {
            s_redSplitLastMenuPad = padIndex;
            s_redSplitLastMenuPadClock = (int32_t)totalclock;
            s_redSplitLastMenuPadInGame = RedSplit_MenuInGame();
            CONTROL_LastSeenInput = LastSeenInput::Joystick;
            Menu_SuppressMouseHoverFromGamepad();
        }
    }

    for (int32_t padIndex = padCount; padIndex < (int32_t)ARRAY_SIZE(s_redSplitGlobalMenuPadButtons); ++padIndex)
        s_redSplitGlobalMenuPadButtons[padIndex] = 0;

    if (RedSplit_MenuKeyboardMousePressed())
    {
        s_redSplitLastMenuKbmClock = (int32_t)totalclock;
        s_redSplitLastMenuKbmInGame = RedSplit_MenuInGame();
    }
}

// A menu opens: the pad buttons held now are not presses in it. The table above is only kept while
// a menu runs, so a button held when one opens straight after play (Survival Options after the
// results screen, the pause menu) used to look newly pressed in its first frame: a held R changed
// the map on Survival Options.
static void RedSplit_LatchGlobalMenuPads(void)
{
    int32_t const padCount = min<int32_t>(joyGetConnectedGamepadCount(), (int32_t)ARRAY_SIZE(s_redSplitGlobalMenuPadButtons));

    for (int32_t padIndex = 0; padIndex < (int32_t)ARRAY_SIZE(s_redSplitGlobalMenuPadButtons); ++padIndex)
    {
        gamepadstate_t state;
        s_redSplitGlobalMenuPadButtons[padIndex] = (padIndex < padCount && joyGetGamepadState(padIndex, &state) >= 0) ? state.buttons : 0;
    }

    s_redSplitMenuShoulderPressed = 0;
}

// The keyboard or mouse was pressed in the menus after the last pad A/START (or with no recent one).
// A key event that comes with the pad press itself (as a console may send for pad buttons) does not
// count: the keyboard has to be pressed at least 1/10 s after the pad.
static int32_t RedSplit_MenuKbmPressedLast(void)
{
    if (!RedSplit_MenuPressRecent(s_redSplitLastMenuKbmClock))
        return 0;
    return s_redSplitLastMenuPad < 0 || !RedSplit_MenuPressRecent(s_redSplitLastMenuPadClock)
        || s_redSplitLastMenuKbmClock > s_redSplitLastMenuPadClock + TICRATE / 10;
}

static int32_t RedSplit_LastMenuPadInputSource(void)
{
    if (joyGetConnectedGamepadCount() == 0 || CONTROL_LastSeenInput != LastSeenInput::Joystick || RedSplit_MenuKbmPressedLast())
        return RN_SPLIT_INPUT_KBM;

    if (s_redSplitLastMenuPad < 0)
        return RN_SPLIT_INPUT_NONE;

    // A negative age means the game clock was reset since that press (new level or loaded game).
    int32_t const lastMenuPadAge = (int32_t)totalclock - s_redSplitLastMenuPadClock;
    if (lastMenuPadAge < 0 || lastMenuPadAge > TICRATE * 4)
        return RN_SPLIT_INPUT_NONE;

    int32_t const inputSource = RedSplit_MenuPadToInputSource(s_redSplitLastMenuPad);
    return RedSplit_MenuInputSourceConnected(inputSource) ? inputSource : RN_SPLIT_INPUT_NONE;
}

static void RedSplit_SetSavedPlayerInput(int32_t const playerNum, int32_t const inputSource, int32_t const manual)
{
    g_redSplitSavedPlayerInput[playerNum] = g_redSplitPlayerInput[playerNum] = inputSource;
    g_redSplitSavedPlayerInputManual[playerNum] = g_redSplitPlayerInputManual[playerNum] = inputSource != RN_SPLIT_INPUT_NONE && manual;
}

// The pad whose A or START started or loaded a game from the menus (not from the pause menu) becomes
// player 1: with pad 1 kept as player 1, a player who started with pad 2 could not move. Player 1's
// old input goes to the player in this game who had that pad (they swap), else to the first player
// in it without a connected input, else it is dropped (a dropped pad can still join with START). Both
// are saved as chosen inputs, so they stay after a restart. The other players keep their inputs.
// Per-player settings (sensitivity, view centering, aim assist) stay with the player slot, not with
// the pad. On PC, in a 1-player game, a keyboard start uses the same rule when player 1 has another
// connected input (see RedSplit_AssignLastMenuPadForPlayerCount).
static void RedSplit_MakeMenuInputPlayerOne(int32_t const newInput, int32_t const playerCount)
{
    int32_t const oldInput = g_redSplitSavedPlayerInput[0];

    if (oldInput == newInput)
        return;

    int32_t target = -1;
    for (int32_t playerNum = 1; playerNum < playerCount && target < 0; ++playerNum)
        if (g_redSplitSavedPlayerInput[playerNum] == newInput)
            target = playerNum;
    for (int32_t playerNum = 1; playerNum < playerCount && target < 0 && RedSplit_MenuInputSourceConnected(oldInput); ++playerNum)
        if (g_redSplitSavedPlayerInput[playerNum] == RN_SPLIT_INPUT_NONE || !RedSplit_MenuInputSourceConnected(g_redSplitSavedPlayerInput[playerNum]))
            target = playerNum;

    for (int32_t playerNum = 1; playerNum < MAXPLAYERS; ++playerNum)
        if (g_redSplitSavedPlayerInput[playerNum] == newInput)
            RedSplit_SetSavedPlayerInput(playerNum, RN_SPLIT_INPUT_NONE, 0);

    RedSplit_SetSavedPlayerInput(0, newInput, 1);
    if (target > 0)
        RedSplit_SetSavedPlayerInput(target, oldInput, 1);

    OSD_Printf("RedSplit: input %d started the game and is now player 1 (old input %d %s %d)\n", newInput, oldInput,
               target > 0 ? "moved to player" : "dropped", target + 1);
    CONFIG_WriteRedSplitPlayerInput();
}

static void RedSplit_AssignLastMenuPadForPlayerCount(int32_t const playerCount)
{
    int32_t const inputSource = RedSplit_LastMenuPadInputSource();
    int32_t const kbmStartedFromMenus = RedSplit_MenuPressRecent(s_redSplitLastMenuKbmClock) && !s_redSplitLastMenuKbmInGame;

    // A press starts one game only: the clock restarts with every level, so an old press could look
    // recent again at a DukeMatch map change or a quick load.
    s_redSplitLastMenuPad = -1;
    s_redSplitLastMenuKbmClock = -1;

    if (inputSource == RN_SPLIT_INPUT_NONE)
        return;

    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);

    if (inputSource >= RN_SPLIT_INPUT_PAD1 && inputSource <= RN_SPLIT_INPUT_PAD4 && !s_redSplitLastMenuPadInGame)
    {
        RedSplit_MakeMenuInputPlayerOne(inputSource, clampedPlayerCount);
        return;
    }

    if (RedSplit_MenuSavedInputUsedByAnyActivePlayer(inputSource, clampedPlayerCount))
        return;

    int32_t targetPlayer = -1;
    for (int32_t playerNum = 0; playerNum < clampedPlayerCount; ++playerNum)
    {
        int32_t const savedInput = g_redSplitSavedPlayerInput[playerNum];
        if (savedInput == RN_SPLIT_INPUT_NONE || !RedSplit_MenuInputSourceConnected(savedInput))
        {
            targetPlayer = playerNum;
            break;
        }
    }

    if (targetPlayer < 0)
    {
#ifndef EDUKE32_UWP
        // PC, 1 player whose input is another connected one, as after a pad start made that pad
        // player 1: a keyboard start from the menus makes the keyboard player 1 again, instead of
        // leaving the one who started with no player. With more players the keyboard user may only
        // be setting up a game for pads, as before. (Not on a console, where the keyboard is no
        // default input.)
        if (inputSource == RN_SPLIT_INPUT_KBM && clampedPlayerCount == 1 && kbmStartedFromMenus)
            RedSplit_MakeMenuInputPlayerOne(RN_SPLIT_INPUT_KBM, clampedPlayerCount);
#else
        (void)kbmStartedFromMenus;
#endif
        return;
    }

    for (int32_t playerNum = 0; playerNum < MAXPLAYERS; ++playerNum)
        if (playerNum != targetPlayer && g_redSplitSavedPlayerInput[playerNum] == inputSource)
        {
            g_redSplitSavedPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
            g_redSplitSavedPlayerInputManual[playerNum] = 0;
            g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
            g_redSplitPlayerInputManual[playerNum] = 0;
        }

    g_redSplitSavedPlayerInput[targetPlayer] = inputSource;
    g_redSplitSavedPlayerInputManual[targetPlayer] = 1;
    g_redSplitPlayerInput[targetPlayer] = inputSource;
    g_redSplitPlayerInputManual[targetPlayer] = 1;
    CONFIG_WriteRedSplitPlayerInput();
}

static void RedSplit_ClearUnavailableInputsForCurrentGame(int32_t const playerCount)
{
    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);
    for (int32_t playerNum = 0; playerNum < clampedPlayerCount; ++playerNum)
    {
        if (g_redSplitPlayerInputManual[playerNum])
            continue;

        int32_t const padIndex = RedSplit_MenuInputSourceToPad(g_redSplitPlayerInput[playerNum]);
        if (padIndex < 0)
            continue;

        if (RedSplit_MenuInputSourceConnected(g_redSplitPlayerInput[playerNum]))
            continue;

        g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
        g_redSplitPlayerInputManual[playerNum] = 0;
    }
}

static void RedSplit_PruneDuplicateInputsForCurrentGame(int32_t const playerCount)
{
    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);

    for (int32_t playerNum = 0; playerNum < clampedPlayerCount; ++playerNum)
    {
        int32_t const inputSource = g_redSplitPlayerInput[playerNum];
        if (inputSource == RN_SPLIT_INPUT_NONE)
            continue;

        for (int32_t otherPlayer = playerNum + 1; otherPlayer < clampedPlayerCount; ++otherPlayer)
        {
            if (g_redSplitPlayerInput[otherPlayer] != inputSource)
                continue;

            if (!g_redSplitPlayerInputManual[playerNum] && g_redSplitPlayerInputManual[otherPlayer])
            {
                g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
                g_redSplitPlayerInputManual[playerNum] = 0;
                break;
            }

            if (!g_redSplitPlayerInputManual[otherPlayer])
            {
                g_redSplitPlayerInput[otherPlayer] = RN_SPLIT_INPUT_NONE;
                g_redSplitPlayerInputManual[otherPlayer] = 0;
            }
        }
    }
}

static int32_t RedSplit_MenuFindAvailableInput(int32_t const playerNum, int32_t const playerCount)
{
    if (playerNum == 0 && !RedSplit_MenuInputUsedByAnyActivePlayer(RN_SPLIT_INPUT_KBM, playerCount))
        return RN_SPLIT_INPUT_KBM;

    return RN_SPLIT_INPUT_NONE;
}

static void RedSplit_ResetRuntimeInputsFromSaved(void)
{
    Bmemcpy(g_redSplitPlayerInput, g_redSplitSavedPlayerInput, sizeof(g_redSplitPlayerInput));
    Bmemcpy(g_redSplitPlayerInputManual, g_redSplitSavedPlayerInputManual, sizeof(g_redSplitPlayerInputManual));
}

void RedSplit_AssignInputsForPlayerCount(int32_t playerCount)
{
    playerCount = clamp<int32_t>(playerCount, 1, 4);

    RedSplit_ResetRuntimeInputsFromSaved();
    RedSplit_AssignLastMenuPadForPlayerCount(playerCount);
    RedSplit_ClearUnavailableInputsForCurrentGame(playerCount);
    RedSplit_PruneDuplicateInputsForCurrentGame(playerCount);

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        int32_t const inputSource = g_redSplitPlayerInput[playerNum];

        if (inputSource != RN_SPLIT_INPUT_NONE && !RedSplit_MenuInputUsedByEarlierPlayer(inputSource, playerNum))
            continue;

        g_redSplitPlayerInput[playerNum] = RedSplit_MenuFindAvailableInput(playerNum, playerCount);
        g_redSplitPlayerInputManual[playerNum] = 0;
    }

    RedSplit_ResetInputLatches();
    RedSplit_ResetInputQueues();
}

static void RedSplit_RebuildConnectChain(int32_t const playerCount)
{
    connecthead = 0;

    for (int32_t playerNum = 0; playerNum < MAXPLAYERS; ++playerNum)
        connectpoint2[playerNum] = -1;

    for (int32_t playerNum = 0; playerNum < playerCount - 1; ++playerNum)
        connectpoint2[playerNum] = playerNum + 1;
}

static int32_t RedSplit_RuntimeInputHasSavedOwner(int32_t const inputSource, int32_t const playerNum, int32_t const playerCount)
{
    if (inputSource == RN_SPLIT_INPUT_NONE || playerNum < 0 || playerNum >= playerCount)
        return 0;

    return g_redSplitSavedPlayerInputManual[playerNum] && g_redSplitSavedPlayerInput[playerNum] == inputSource;
}

static int32_t RedSplit_RuntimeInputSavedOwnerCount(int32_t const inputSource, int32_t const playerCount)
{
    if (inputSource == RN_SPLIT_INPUT_NONE)
        return 0;

    int32_t ownerCount = 0;
    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
        if (RedSplit_RuntimeInputHasSavedOwner(inputSource, playerNum, playerCount))
            ++ownerCount;

    return ownerCount;
}

static void RedSplit_ReconcileRuntimeInputsWithSaved(int32_t playerCount)
{
    playerCount = clamp<int32_t>(playerCount, 1, MAXPLAYERS);

    for (int32_t playerNum = playerCount; playerNum < MAXPLAYERS; ++playerNum)
    {
        g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
        g_redSplitPlayerInputManual[playerNum] = 0;
    }

    for (int32_t inputSource = RN_SPLIT_INPUT_KBM; inputSource <= RN_SPLIT_INPUT_PAD5; ++inputSource)
    {
        int32_t const savedOwnerCount = RedSplit_RuntimeInputSavedOwnerCount(inputSource, playerCount);

        if (savedOwnerCount > 0)
        {
            for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
            {
                if (RedSplit_RuntimeInputHasSavedOwner(inputSource, playerNum, playerCount))
                {
                    g_redSplitPlayerInput[playerNum] = inputSource;
                    g_redSplitPlayerInputManual[playerNum] = 1;
                }
                else if (g_redSplitPlayerInput[playerNum] == inputSource)
                {
                    g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
                    g_redSplitPlayerInputManual[playerNum] = 0;
                }
            }
        }
        else
        {
            int32_t firstPlayer = -1;
            for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
            {
                if (g_redSplitPlayerInput[playerNum] != inputSource)
                    continue;

                if (firstPlayer < 0)
                {
                    firstPlayer = playerNum;
                    continue;
                }

                g_redSplitPlayerInput[playerNum] = RN_SPLIT_INPUT_NONE;
                g_redSplitPlayerInputManual[playerNum] = 0;
            }
        }
    }
}

static void RedSplit_HidePlayerSprite(int32_t const playerNum)
{
    if ((unsigned)playerNum >= MAXPLAYERS || g_player[playerNum].ps == nullptr)
        return;

    int32_t const spriteNum = g_player[playerNum].ps->i;
    if ((unsigned)spriteNum >= MAXSPRITES)
        return;

    sprite[spriteNum].cstat |= 32768;
    sprite[spriteNum].xrepeat = 0;
    sprite[spriteNum].yrepeat = 0;
}

static int32_t RedSplit_IsReservedPlayerSprite(int32_t const spriteNum, int32_t const ignorePlayer)
{
    for (int32_t playerNum = 0; playerNum < MAXPLAYERS; ++playerNum)
    {
        if (playerNum == ignorePlayer || g_player[playerNum].ps == nullptr)
            continue;

        if (g_player[playerNum].ps->i == spriteNum || g_player[playerNum].ps->holoduke_on == spriteNum)
            return 1;
    }

    return 0;
}

static int32_t RedSplit_IsReusableJoinPlayerSprite(int32_t const spriteNum, int32_t const playerNum)
{
    if ((unsigned)spriteNum >= MAXSPRITES || sprite[spriteNum].statnum == MAXSTATUS || sprite[spriteNum].picnum != APLAYER)
        return 0;

    if (RedSplit_IsReservedPlayerSprite(spriteNum, playerNum))
        return 0;

    return sprite[spriteNum].statnum == STAT_PLAYER || sprite[spriteNum].statnum == STAT_MISC;
}

static int32_t RedSplit_FindReusableJoinPlayerSprite(int32_t const playerNum)
{
    for (int32_t pass = 0; pass < 3; ++pass)
    {
        for (int32_t spriteNum = 0; spriteNum < MAXSPRITES; ++spriteNum)
        {
            if (!RedSplit_IsReusableJoinPlayerSprite(spriteNum, playerNum))
                continue;

            if (pass == 0 && (sprite[spriteNum].owner != spriteNum || (sprite[spriteNum].cstat & CSTAT_SPRITE_INVISIBLE) == 0))
                continue;
            if (pass == 1 && sprite[spriteNum].owner != spriteNum)
                continue;

            return spriteNum;
        }
    }

    return -1;
}

static int32_t RedSplit_CreateJoinPlayerSprite(void)
{
    DukePlayer_t const * const host = g_player[myconnectindex].ps != nullptr ? g_player[myconnectindex].ps : g_player[0].ps;
    if (host == nullptr)
        return -1;

    int32_t const hostSprite = host->i;
    if ((unsigned)hostSprite >= MAXSPRITES)
        return -1;

    int16_t sectNum = host->cursectnum;
    if ((unsigned)sectNum >= (unsigned)numsectors)
        sectNum = sprite[hostSprite].sectnum;
    if ((unsigned)sectNum >= (unsigned)numsectors)
        return -1;

    int32_t const spriteNum = A_InsertSprite(sectNum, host->pos.x, host->pos.y, host->pos.z, APLAYER, 0, 0, 0,
                                             fix16_to_int(host->q16ang), 0, 0, hostSprite, STAT_PLAYER);
    if ((unsigned)spriteNum >= MAXSPRITES)
        return -1;

    changespritestat(spriteNum, STAT_PLAYER);
    return spriteNum;
}

static int32_t RedSplit_DefaultPlayerColor(int32_t const playerNum)
{
    static int32_t const colors[] = { 9, 10, 11, 12 };
    return colors[clamp<int32_t>(playerNum, 0, (int32_t)ARRAY_SIZE(colors) - 1)];
}

static void RedSplit_ClearPlayerAccessState(DukePlayer_t * const ps)
{
    if (ps == nullptr)
        return;

    ps->got_access = 0;
    for (int32_t keyNum = 1; keyNum <= 3; ++keyNum)
        ps->keys[keyNum] = 0;

    ps->access_incs = 0;
    ps->access_spritenum = -1;
    ps->access_wallnum = -1;
}

static void RedSplit_InitJoinedPlayerInGame(int32_t const playerNum)
{
    if (playerNum <= 0 || playerNum >= MAXPLAYERS || g_player[0].ps == nullptr || g_player[playerNum].ps == nullptr)
        return;

    DukePlayer_t const * const host = g_player[0].ps;
    DukePlayer_t * const       ps   = g_player[playerNum].ps;

    int32_t spriteNum = RedSplit_FindReusableJoinPlayerSprite(playerNum);
    if ((unsigned)spriteNum >= MAXSPRITES)
        spriteNum = RedSplit_CreateJoinPlayerSprite();
    if ((unsigned)spriteNum >= MAXSPRITES)
        return;

    int32_t playerColor = g_player[playerNum].pcolor;
    int32_t playerTeam  = g_player[playerNum].pteam;
    uint8_t aimMode     = ps->aim_mode;
    uint8_t weaponSwitch = ps->weaponswitch;

    if (playerColor == 0)
        playerColor = g_player[playerNum].pcolor = RedSplit_DefaultPlayerColor(playerNum);
    // A saved team 0 or a chosen Equip pickups Never stays.
    if (playerNum > 0 && playerTeam == 0 && CONFIG_GetSavedRedSplitPlayerOption(playerNum, RN_PLAYER_OPTION_TEAM) < 0)
        playerTeam = g_player[playerNum].pteam = playerNum & 1;
    if (weaponSwitch == 0 && !g_redSplitWeaponSwitchSet[playerNum])
        weaponSwitch = host->weaponswitch != 0 ? host->weaponswitch : 3;

    Bmemcpy(ps, host, sizeof(DukePlayer_t));

    ps->i              = spriteNum;
    ps->frag_ps        = playerNum;
    ps->gm             = MODE_GAME;
    ps->palookup       = playerColor;
    ps->team           = playerTeam;
    ps->aim_mode       = aimMode;
    ps->auto_aim       = ud.config.AutoAim;
    ps->weaponswitch   = weaponSwitch;
    ps->newowner       = -1;
    ps->holoduke_on    = -1;
    ps->on_crane       = -1;
    ps->dummyplayersprite = -1;
    ps->wackedbyactor  = -1;
    ps->somethingonplayer = -1;

    if (g_player[playerNum].user_name[0] == '\0')
        RedSplit_DefaultPlayerName(playerNum, g_player[playerNum].user_name, sizeof(g_player[playerNum].user_name));

    spritetype * const pSprite = &sprite[spriteNum];
    pSprite->picnum = APLAYER;
    pSprite->yvel   = playerNum;
    pSprite->owner  = spriteNum;
    pSprite->pal    = playerColor;
    if (pSprite->statnum != STAT_PLAYER)
        changespritestat(spriteNum, STAT_PLAYER);

    P_ResetPlayer(playerNum);
    RedSplit_ClearPlayerAccessState(ps);

    sprite[ps->i].picnum = APLAYER;
    sprite[ps->i].yvel   = playerNum;
    sprite[ps->i].owner  = ps->i;
    sprite[ps->i].pal    = playerColor;
    actor[ps->i].owner   = ps->i;

    pub = NUMPAGES;
    pus = NUMPAGES;
    G_UpdateScreenArea();
}

void RedSplit_SetPlayerCount(int32_t const playerCount)
{
    int32_t const oldPlayerCount = RedSplit_MenuCurrentPlayerCount();
    int32_t const clampedPlayerCount = clamp<int32_t>(playerCount, 1, 4);
    int32_t const inGame = RedSplit_MenuInGame();

    DukeMatch_NoteHumanCount(oldPlayerCount);
    DukeMatch_BeforeHumanCountChange(oldPlayerCount, clampedPlayerCount);

    g_fakeMultiMode = clampedPlayerCount > 1 ? clampedPlayerCount : 0;
    ud.multimode = clampedPlayerCount;
    g_mostConcurrentPlayers = clampedPlayerCount;

    for (int32_t playerNum = 1; playerNum < MAXPLAYERS; ++playerNum)
        g_player[playerNum].playerquitflag = 0;

    G_MaybeAllocPlayer(0);
    g_player[0].playerquitflag = 1;

    for (int32_t playerNum = 1; playerNum < clampedPlayerCount; ++playerNum)
    {
        G_MaybeAllocPlayer(playerNum);
        g_player[playerNum].playerquitflag = 1;
        // A player joining a game in progress gets their own saved options, not what the slot held
        // (a Duke Match moves its Duke Bots up a slot first, leaving the next slot's player in it).
        if (inGame && playerNum >= oldPlayerCount)
            CONFIG_ApplyRedSplitPlayerOptionsFor(playerNum);
        // Extra players take their saved Equip pickups, else equip new weapons, unless they chose
        // otherwise in this game.
        DukePlayer_t *const ps = g_player[playerNum].ps;
        if (ps != nullptr && !g_redSplitWeaponSwitchSet[playerNum])
        {
            int32_t const savedEquipPickups = CONFIG_GetSavedRedSplitPlayerOption(playerNum, RN_PLAYER_OPTION_EQUIP_PICKUPS);
            if (savedEquipPickups >= 0)
            {
                ps->weaponswitch = (ps->weaponswitch & ~(1 | 4)) | savedEquipPickups;
                g_redSplitWeaponSwitchSet[playerNum] = 1;
            }
            else
                ps->weaponswitch |= 1;
        }
    }

    // A slot that is no longer used forgets its player's own Equip pickups choice (back to the saved one).
    for (int32_t playerNum = clampedPlayerCount; playerNum < MAXPLAYERS; ++playerNum)
        g_redSplitWeaponSwitchSet[playerNum] = 0;

    // From the menus (a new game, a loaded one from the title, back to the title), players 1-4 get their
    // saved options back: a Disconnect swap or Duke Bots in their slots last one game only.
    if (!inGame)
    {
        CONFIG_ApplyRedSplitPlayerOptions();
        if (g_currentMenu == MENU_PLAYER)
            RedSplit_SyncPlayerSetupMenuData();
    }

    RedSplit_RebuildConnectChain(clampedPlayerCount);
    RedSplit_ReconcileRuntimeInputsWithSaved(clampedPlayerCount);
    RedSplit_ResetInputQueues();

    if (inGame)
    {
        for (int32_t playerNum = oldPlayerCount; playerNum < clampedPlayerCount; ++playerNum)
            RedSplit_InitJoinedPlayerInGame(playerNum);

        for (int32_t playerNum = clampedPlayerCount; playerNum < oldPlayerCount; ++playerNum)
            RedSplit_HidePlayerSprite(playerNum);

        if (oldPlayerCount < 2 && clampedPlayerCount > 1 && g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_MENU))
        {
            ready2send = 1;
            totalclock = ototalclock;
            CAMERACLOCK = (int32_t)totalclock;
            CAMERADIST = 65536;

            if (!ud.pause_on)
                S_PauseSounds(false);
        }
    }

    RedSplit_ResetInputLatches();
    RedSplit_ResetInputQueues();
    DukeMatch_AfterHumanCountChange(clampedPlayerCount);
    Survival_AfterHumanCountChange(oldPlayerCount, clampedPlayerCount, inGame);
}

static void RedSplit_TransferDisconnectedPlayerAccess(int32_t const playerNum)
{
    if (playerNum <= 0 || playerNum >= MAXPLAYERS || g_player[0].ps == nullptr || g_player[playerNum].ps == nullptr)
        return;

    DukePlayer_t * const target = g_player[0].ps;
    DukePlayer_t * const source = g_player[playerNum].ps;

    target->got_access |= source->got_access;
    for (int32_t keyNum = 1; keyNum <= 3; ++keyNum)
        target->keys[keyNum] |= source->keys[keyNum];

    RedSplit_ClearPlayerAccessState(source);
}

void RedSplit_DisconnectPlayer(int32_t const playerNum)
{
    int32_t const playerCount = RedSplit_MenuCurrentPlayerCount();
    if (playerNum < 0 || playerNum >= playerCount || (playerNum == 0 && playerCount < 2))
        return;

    DukeMatch_NoteHumanCount(playerCount);

    int32_t savedPlayerInput[MAXPLAYERS];
    Bmemcpy(savedPlayerInput, g_redSplitPlayerInput, sizeof(savedPlayerInput));
    int32_t savedPlayerInputManual[MAXPLAYERS];
    Bmemcpy(savedPlayerInputManual, g_redSplitPlayerInputManual, sizeof(savedPlayerInputManual));

    int32_t const lastPlayer = playerCount - 1;
    int32_t spriteToHide = g_player[playerNum].ps != nullptr ? g_player[playerNum].ps->i : -1;

    RedSplit_CloseExtraMenu();
    RedSplit_TransferDisconnectedPlayerAccess(playerNum);
    Survival_BeforePlayerDisconnect(playerNum, lastPlayer);

    if (playerNum != lastPlayer && g_player[playerNum].ps != nullptr && g_player[lastPlayer].ps != nullptr)
    {
        DukePlayer_t * const target = g_player[playerNum].ps;
        DukePlayer_t * const source = g_player[lastPlayer].ps;
        int32_t const recycledSprite = target->i;
        int32_t const savedTargetGm = target->gm;

        Bmemcpy(target, source, sizeof(DukePlayer_t));
        target->frag_ps = playerNum;
        target->i = source->i;
        if (playerNum == 0)
            target->gm = (target->gm & ~MODE_MENU) | (savedTargetGm & MODE_MENU);

        g_player[playerNum].pcolor = g_player[lastPlayer].pcolor;
        g_player[playerNum].pteam = g_player[lastPlayer].pteam;
        g_player[playerNum].playerquitflag = 1;

        if ((unsigned)target->i < MAXSPRITES)
            sprite[target->i].yvel = playerNum;

        source->i = recycledSprite;
        if ((unsigned)recycledSprite < MAXSPRITES)
            sprite[recycledSprite].yvel = lastPlayer;

        spriteToHide = recycledSprite;
    }

    g_player[lastPlayer].playerquitflag = 0;

    if ((unsigned)spriteToHide < MAXSPRITES)
    {
        sprite[spriteToHide].cstat |= 32768;
        sprite[spriteToHide].xrepeat = 0;
        sprite[spriteToHide].yrepeat = 0;
    }

    int32_t const newPlayerCount = playerCount - 1;
    g_fakeMultiMode = newPlayerCount > 1 ? newPlayerCount : 0;
    ud.multimode = newPlayerCount;
    RedSplit_RebuildConnectChain(newPlayerCount);
    Bmemcpy(g_redSplitPlayerInput, savedPlayerInput, sizeof(savedPlayerInput));
    Bmemcpy(g_redSplitPlayerInputManual, savedPlayerInputManual, sizeof(savedPlayerInputManual));
    if (playerNum != lastPlayer)
    {
        g_redSplitPlayerInput[playerNum] = savedPlayerInput[lastPlayer];
        g_redSplitPlayerInputManual[playerNum] = savedPlayerInputManual[lastPlayer];

        // The last player now plays in the freed slot with their own input, so the configured
        // inputs of the two slots are swapped too. Otherwise the reconcile below gives the slot
        // back to the input of the player who just left, and the moved player loses control.
        int32_t const configuredInput = g_redSplitSavedPlayerInput[playerNum];
        int32_t const configuredManual = g_redSplitSavedPlayerInputManual[playerNum];
        g_redSplitSavedPlayerInput[playerNum] = g_redSplitSavedPlayerInput[lastPlayer];
        g_redSplitSavedPlayerInputManual[playerNum] = g_redSplitSavedPlayerInputManual[lastPlayer];
        g_redSplitSavedPlayerInput[lastPlayer] = configuredInput;
        g_redSplitSavedPlayerInputManual[lastPlayer] = configuredManual;

        // Settings kept per slot move with the player too.
        swap(&g_redSplitAutoRun[playerNum], &g_redSplitAutoRun[lastPlayer]);
        swap(&g_redSplitWeaponSwitchSet[playerNum], &g_redSplitWeaponSwitchSet[lastPlayer]);
        swap(&g_redSplitLookSensitivityX[playerNum], &g_redSplitLookSensitivityX[lastPlayer]);
        swap(&g_redSplitLookSensitivityY[playerNum], &g_redSplitLookSensitivityY[lastPlayer]);
        swap(&g_redSplitInvertAim[playerNum], &g_redSplitInvertAim[lastPlayer]);
        swap(&g_redSplitViewCentering[playerNum], &g_redSplitViewCentering[lastPlayer]);
    }
    RedSplit_ReconcileRuntimeInputsWithSaved(newPlayerCount);
    RedSplit_ResetInputLatches();
    RedSplit_ResetInputQueues();
    DukeMatch_AfterHumanCountChange(newPlayerCount);
}

static void Menu_DoCheat(int32_t cheatID)
{
    if (numplayers != 1 || !(g_player[myconnectindex].ps->gm & MODE_GAME))
        return;

    osdcmd_cheatsinfo_stat.cheatnum = cheatID;
}

static int32_t Menu_Cheat_Warp(char const * const numbers)
{
    if (numplayers != 1 || !(g_player[myconnectindex].ps->gm & MODE_GAME))
        return 0;

    if (numbers == NULL || !numbers[0] || !numbers[1] || (VOLUMEALL && !numbers[2]))
        return 1;

    if (VOLUMEALL)
    {
        osdcmd_cheatsinfo_stat.volume = numbers[0] - '0';
        osdcmd_cheatsinfo_stat.level = (numbers[1] - '0')*10+(numbers[2]-'0');
    }
    else
    {
        osdcmd_cheatsinfo_stat.volume =  numbers[0] - '0';
        osdcmd_cheatsinfo_stat.level =  numbers[1] - '0';
    }

    osdcmd_cheatsinfo_stat.volume--;
    osdcmd_cheatsinfo_stat.level--;

    if ((VOLUMEONE && osdcmd_cheatsinfo_stat.volume > 0) || osdcmd_cheatsinfo_stat.volume > g_volumeCnt-1 ||
            osdcmd_cheatsinfo_stat.level >= MAXLEVELS || g_mapInfo[osdcmd_cheatsinfo_stat.volume *MAXLEVELS+osdcmd_cheatsinfo_stat.level].filename == NULL)
        return 1;

    osdcmd_cheatsinfo_stat.cheatnum = CHEAT_SCOTTY;

    return 0;
}

static int32_t Menu_Cheat_Skill(char const * const number)
{
    if (numplayers != 1 || !(g_player[myconnectindex].ps->gm & MODE_GAME))
        return 0;

    if (number == NULL || !number[0])
        return 1;

    osdcmd_cheatsinfo_stat.volume = number[0] - '1';

    osdcmd_cheatsinfo_stat.cheatnum = CHEAT_SKILL;

    return 0;
}

static void Menu_RefreshSoundProperties()
{
    ud.config.MixRate     = FX_MixRate;
    ud.config.MusicDevice = MIDI_GetDevice();

    soundrate   = ud.config.MixRate;
    soundvoices = ud.config.NumVoices;
    musicdevice = ud.config.MusicDevice;
    opl3stereo  = AL_Stereo;
}

/*
Functions where a "newValue" or similar is passed are run *before* the linked variable is actually changed.
That way you can compare the new and old values and potentially block the change.
*/
static void Menu_EntryLinkActivate(MenuEntry_t *entry)
{
    switch (g_currentMenu)
    {
    case MENU_MAIN_INGAME:
        if (entry == &ME_MAIN_QUITGAME)
            G_GameQuit();
        break;

    case MENU_NEWGAMEMODE:
        if (entry == &ME_NEWGAMEMODE_SINGLE)
        {
            g_redSplitPendingNewGameMode = 0;
            g_redSplitPendingNewGamePlayerCount = 1;
            Menu_PrepareNewGameFirstLevel();
            if (g_skillCnt == 0)
                Menu_StartGameWithoutSkill();
        }
        else if (entry == &ME_NEWGAMEMODE_DUKEMATCH)
        {
            g_redSplitPendingNewGameMode = 2;
        }
        else if (entry == &ME_NEWGAMEMODE_COOP)
        {
            g_redSplitPendingNewGameMode = 1;
        }
        break;

    case MENU_COOPPLAYERS:
        g_redSplitPendingNewGameMode = 1;
        if (entry == &ME_COOPPLAYERS_2)
            g_redSplitPendingNewGamePlayerCount = 2;
        else if (entry == &ME_COOPPLAYERS_3)
            g_redSplitPendingNewGamePlayerCount = 3;
        else if (entry == &ME_COOPPLAYERS_4)
            g_redSplitPendingNewGamePlayerCount = 4;

        Menu_PrepareNewGameFirstLevel();
        if (g_skillCnt == 0)
            Menu_StartGameWithoutSkill();
        break;

    case MENU_DUKEMATCHSETUP:
        if (entry == &ME_DUKEMATCH_START)
            Menu_StartDukeMatchGame();
        break;

    case MENU_SURVIVALSETUP:
        if (entry == &ME_SURVIVAL_START && !RedSplit_MenuClockDeadlinePending(g_survivalSetupGuardUntil, TICRATE))
            Menu_StartSurvivalGame();
        break;

    case MENU_PLAYERINPUT:
    {
        int32_t const playersBefore = RedSplit_MenuCurrentPlayerCount();

        if (entry == &ME_PLAYERINPUT_JOIN2 && g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME))
            RedSplit_SetPlayerCount(2);
        else if (entry == &ME_PLAYERINPUT_JOIN3 && g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME))
            RedSplit_SetPlayerCount(3);
        else if (entry == &ME_PLAYERINPUT_JOIN4 && g_player[myconnectindex].ps != nullptr && (g_player[myconnectindex].ps->gm & MODE_GAME))
            RedSplit_SetPlayerCount(4);
        else if (entry == &ME_PLAYERINPUT_DISCONNECT1)
            RedSplit_DisconnectPlayer(0);
        else if (entry == &ME_PLAYERINPUT_DISCONNECT2)
            RedSplit_DisconnectPlayer(1);
        else if (entry == &ME_PLAYERINPUT_DISCONNECT3)
            RedSplit_DisconnectPlayer(2);
        else if (entry == &ME_PLAYERINPUT_DISCONNECT4)
            RedSplit_DisconnectPlayer(3);

        // The row that was pressed is gone now. After a join the cursor goes to the new player's
        // row, after a disconnect to the first row: pressing again must not join another player
        // or disconnect one.
        int32_t const playersAfter = RedSplit_MenuCurrentPlayerCount();
        if (playersAfter != playersBefore)
        {
            MenuEntry_t const * const target = playersAfter > playersBefore ? RedSplit_PlayerInputRow(playersAfter - 1) : RedSplit_PlayerInputRow(0);
            for (int32_t i = 0; i < M_PLAYERINPUT.numEntries; ++i)
            {
                if (M_PLAYERINPUT.entrylist[i] == target)
                    M_PLAYERINPUT.currentEntry = i;
            }

            // A quick second press lands on that row: it does not change that player's input.
            g_redSplitPlayerInputGuardRow = target;
            g_redSplitPlayerInputGuardUntil = (int32_t)totalclock + RED_SPLIT_PLAYER_INPUT_GUARD_TICS;
        }
        break;
    }

    case MENU_EPISODE:
        if (entry != &ME_EPISODE_USERMAP)
        {
            if (REALITY)
            {
                switch (M_EPISODE.currentEntry)
                {
                default:
                    ud.m_level_number = 0;
                    break;
                case 1:
                    ud.m_level_number = 8;
                    break;
                case 2:
                    ud.m_level_number = 19;
                    break;
                }
            }
            else
            {
                ud.m_volume_number = M_EPISODE.currentEntry;
                ud.m_level_number = 0;
            }

            if (g_skillCnt == 0)
                Menu_StartGameWithoutSkill();
        }
        break;

    case MENU_SKILL:
    {
        // A new game from inside a Survival game: Survival ends first (its players are not joining it).
        Survival_EndForMenu("a new game");
        RedSplit_ResetCampaignOptions();

        int32_t skillsound = RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT);

        if (RR)
            switch (M_SKILL.currentEntry)
            {
            case 0:
                skillsound = 427;
                break;
            case 1:
                skillsound = 428;
                break;
            case 2:
                skillsound = 196;
                break;
            case 3:
                skillsound = 195;
                break;
            case 4:
                skillsound = 197;
                break;
            }
        else if (REALITY)
            switch (M_SKILL.currentEntry)
            {
            case 0:
                skillsound = 0xb6;
                break;
            case 1:
                skillsound = 0x99;
                break;
            case 2:
                skillsound = 0x4e;
                break;
            case 3:
                skillsound = 0xb5;
                break;
            }
        else
            switch (M_SKILL.currentEntry)
            {
            case 0:
                skillsound = JIBBED_ACTOR6;
                break;
            case 1:
                skillsound = BONUS_SPEECH1;
                break;
            case 2:
                skillsound = DUKE_GETWEAPON2;
                break;
            case 3:
                skillsound = JIBBED_ACTOR5;
                break;
            }

        ud.m_player_skill = M_SKILL.currentEntry+(RRRA ? 0 : 1);

        g_skillSoundVoice = S_PlaySound(skillsound);

        if (M_SKILL.currentEntry == 3) ud.m_respawn_monsters = 1;
        else ud.m_respawn_monsters = 0;

        ud.m_monsters_off = ud.monsters_off = 0;

        ud.m_respawn_items = 0;
        ud.m_respawn_inventory = 0;
        ud.m_coop = g_redSplitPendingNewGamePlayerCount > 1 ? 1 : 0;
        ud.playerai = 0;
        g_redSplitDukeMatchMode = 0;
        g_redSplitDukeMatchHumanPlayers = g_redSplitPendingNewGamePlayerCount;
        g_redSplitDukeMatchBots = 0;
        g_redSplitDukeMatchType = 0;

        // Players 1-4 start a new game with their saved options, also from the pause menu (in a game).
        CONFIG_ApplyRedSplitPlayerOptions();
        RedSplit_AssignInputsForPlayerCount(g_redSplitPendingNewGamePlayerCount);
        RedSplit_SetPlayerCount(g_redSplitPendingNewGamePlayerCount);
        M_ResetReplayCampaignProgress();

        G_NewGame_EnterLevel();
        break;
    }

    case MENU_JOYSTICKAXES:
        M_JOYSTICKAXIS.title = joyGetName(0, M_JOYSTICKAXES.currentEntry);
        MEO_JOYSTICKAXIS_ANALOG.data = &ud.config.JoystickAnalogueAxes[M_JOYSTICKAXES.currentEntry];
        MEO_JOYSTICKAXIS_SCALE.variable = &ud.config.JoystickAnalogueScale[M_JOYSTICKAXES.currentEntry];
        MEO_JOYSTICKAXIS_INVERT.data = &ud.config.JoystickAnalogueInvert[M_JOYSTICKAXES.currentEntry];
        MEO_JOYSTICKAXIS_DEAD.variable = &ud.config.JoystickAnalogueDead[M_JOYSTICKAXES.currentEntry];
        MEO_JOYSTICKAXIS_SATU.variable = &ud.config.JoystickAnalogueSaturate[M_JOYSTICKAXES.currentEntry];
        MEO_JOYSTICKAXIS_DIGITALNEGATIVE.data = &ud.config.JoystickDigitalFunctions[M_JOYSTICKAXES.currentEntry][0];
        MEO_JOYSTICKAXIS_DIGITALPOSITIVE.data = &ud.config.JoystickDigitalFunctions[M_JOYSTICKAXES.currentEntry][1];
        break;

    case MENU_CHEATS:
    {
        const int32_t cheatFuncID = M_CHEATS.currentEntry - 1;
        switch (cheatFuncID)
        {
            case -1:
            case CHEATFUNC_WARP:
            case CHEATFUNC_SKILL:
                break;
            default:
                Menu_DoCheat(CheatFunctionIDs[cheatFuncID]);
                break;
        }
        break;
    }

    case MENU_DHHUNTING:
        ud.m_volume_number = 0;
        ud.m_level_number = M_DHHUNTING.currentEntry;
        break;

    case MENU_DHTARGET:
        ud.m_volume_number = 0;
        ud.m_level_number = M_DHTARGET.currentEntry + 4;
        break;

    case MENU_DHWEAPON:
        ud.m_player_skill = 1;

        g_skillSoundVoice = -1;

        ud.m_respawn_monsters = 0;

        ud.m_monsters_off = ud.monsters_off = 0;

        ud.m_respawn_items = 0;
        ud.m_respawn_inventory = 0;

        ud.multimode = 1;

        g_player[myconnectindex].ps->dhat61f = M_DHWEAPON.currentEntry;

        G_NewGame_EnterLevel();
        break;

    default:
        break;
    }

    if (entry == &ME_VIDEOSETUP_APPLY || entry == &ME_SOUND_RESTART || entry == &ME_COLCORR_RESET
        || entry == &ME_KEYBOARDSETUP_RESET || entry == &ME_KEYBOARDSETUP_RESETCLASSIC)
        Menu_SettingsChanged();

    if (entry == &ME_VIDEOSETUP_APPLY)
    {
        resolution_t p = { xres, yres, fullscreen, bpp, 0 };
        int32_t prend = videoGetRenderMode();
        int32_t pvsync = vsync;
        int pborderless = r_borderless;

        resolution_t n = { resolution[newresolution].xdim, resolution[newresolution].ydim,
                           (resolution[newresolution].flags & RES_FS) ? newfullscreen : 0,
                           (newrendermode == REND_CLASSIC) ? 8 : resolution[newresolution].bppmax, 0 };

        if (r_borderless != newborderless)
            videoResetMode();

        r_borderless = newborderless;

        if (videoSetGameMode(n.flags, n.xdim, n.ydim, n.bppmax, upscalefactor) < 0)
        {
            r_borderless = pborderless;

            if (videoSetGameMode(p.flags, p.xdim, p.ydim, p.bppmax, upscalefactor) < 0)
            {
                videoSetRenderMode(prend);
                G_GameExit("Failed restoring old video mode.");
            }
            else
            {
                onvideomodechange(p.bppmax > 8);
                vsync = videoSetVsync(pvsync);
            }
        }
        else
        {
            videoSetRenderMode(newrendermode);
            vsync = videoSetVsync(newvsync);
            onvideomodechange(n.bppmax > 8);
        }

        g_restorePalette = -1;
        G_UpdateScreenArea();
        ud.setup.fullscreen = fullscreen;
        ud.setup.xdim = xres;
        ud.setup.ydim = yres;
        ud.setup.bpp = bpp;
    }
    else if (entry == &ME_SOUND_RESTART)
    {
        if (ud.config.MixRate != soundrate || ud.config.NumVoices != soundvoices)
        {
            S_MusicShutdown();
            S_SoundShutdown();

            ud.config.MixRate = soundrate;
            ud.config.NumVoices = soundvoices;

            S_SoundStartup();
            S_MusicStartup();

            S_ClearSoundLocks();
        }

        if (ud.config.MusicToggle)
        {
            int const needsReInit = (ud.config.MusicDevice != musicdevice || (musicdevice == ASS_SF2 && Bstrcmp(SF2_BankFile, sf2bankfile)));

            AL_Stereo = opl3stereo;
            Bstrcpy(SF2_BankFile, sf2bankfile);

            if (needsReInit)
            {
                S_MusicShutdown();
                ud.config.MusicDevice = musicdevice;
                S_MusicStartup();
            }

            S_RestartMusic();
        }

        Menu_RefreshSoundProperties();
    }
    else if (entry == &ME_SAVESETUP_CLEANUP)
    {
        g_oldSaveCnt = G_CountOldSaves();
        Menu_Change(MENU_SAVECLEANVERIFY);
    }
    else if (entry == &ME_COLCORR_RESET)
    {
        g_videoGamma = DEFAULT_GAMMA;
        g_videoContrast = DEFAULT_CONTRAST;
        g_videoSaturation = DEFAULT_SATURATION;
        ud.brightness = 0;
        r_ambientlight = r_ambientlightrecip = 1.f;
        videoSetPalette(ud.brightness>>2,g_player[myconnectindex].ps->palette,0);
    }
    else if (entry == &ME_KEYBOARDSETUP_RESET)
    {
        CONFIG_SetDefaultKeys(keydefaults);
        CONFIG_SetDefaultMouse();
    }
    else if (entry == &ME_KEYBOARDSETUP_RESETCLASSIC)
        CONFIG_SetDefaultKeys(oldkeydefaults);
    else if (entry == &ME_NETHOST_LAUNCH)
    {
        // master does whatever it wants
        if (g_netServer)
        {
            Net_FillNewGame(&pendingnewgame, 1);
            Net_SendNewGame(1, NULL);
            Net_StartNewGame();
        }
        else if (voting == -1)
        {
            Net_SendMapVoteInitiate();
            Menu_Change(MENU_NETWAITVOTES);
        }
    }
}

static int32_t Menu_EntryOptionModify(MenuEntry_t *entry, int32_t newOption)
{
    int32_t x;
    DukePlayer_t *ps = g_player[myconnectindex].ps;

    // Pressing JOIN or DISCONNECT twice: the second press is ignored (see Menu_EntryLinkActivate).
    if (entry == g_redSplitPlayerInputGuardRow
        && RedSplit_MenuClockDeadlinePending(g_redSplitPlayerInputGuardUntil, RED_SPLIT_PLAYER_INPUT_GUARD_TICS))
        return -1;

    if (entry == &ME_GAMESETUP_DEMOREC)
    {
        if ((ps->gm&MODE_GAME))
            G_CloseDemoWrite();
    }
#ifdef REDNUKEM_DESKTOP_WIN32
    else if (entry == &ME_GAMESETUP_UPDATES)
        ud.config.LastUpdateCheck = 0;
#endif
    else if (entry == &ME_GAMESETUP_FRIENDLYFIRE)
    {
        // The co-op setting. A Survival game keeps the one from Survival Options; this one
        // applies again when Survival ends.
        if (!g_survivalMode)
            ud.ffire = newOption;
    }
    else if (entry == &ME_PLAYER_AUTORUN)
        RedSplit_SetAutoRun(RedSplit_PlayerSetupPlayer(), newOption);
    else if (entry == &ME_GAMESETUP_WEAPSWITCH_PICKUP || entry == &ME_PLAYER_WEAPSWITCH_PICKUP)
    {
        ud.weaponswitch &= ~(1|4);
        switch (newOption)
        {
        case 2:
            ud.weaponswitch |= 4;
            fallthrough__;
        case 1:
            ud.weaponswitch |= 1;
            break;
        default:
            break;
        }
    }
    else if (entry == &ME_SOUND)
    {
        if (newOption == 0)
        {
            FX_StopAllSounds();
            S_ClearSoundLocks();
        }
    }
    else if (entry == &ME_SOUND_MUSIC || entry == &ME_CDPLAYER_TRACK)
    {
        ud.config.MusicToggle = newOption;

        if (newOption == 0)
            S_PauseMusic(true);
        else
        {
            S_RestartMusic();
            S_PauseMusic(false);
        }
    }
    else if (entry == &ME_SOUND_DUKETALK)
        ud.config.VoiceToggle = (ud.config.VoiceToggle&~1) | newOption;
    else if (entry == &ME_JOYSTICK_ENABLE)
        CONTROL_JoystickEnabled = (newOption && CONTROL_JoyPresent);
    else if (entry == &ME_JOYSTICKAXIS_ANALOG)
        CONTROL_MapAnalogAxis(M_JOYSTICKAXES.currentEntry, newOption);
    else if (entry == &ME_JOYSTICKAXIS_INVERT)
        CONTROL_SetAnalogAxisInvert(M_JOYSTICKAXES.currentEntry, newOption);
    else if (entry == &ME_JOYSTICK_LOOKINVERT && !REALITY)
        CONTROL_SetAnalogAxisInvert(g_lookAxis, newOption);
    else if (entry == &ME_NETOPTIONS_EPISODE)
    {
        if (newOption < g_volumeCnt)
            ud.m_volume_number = newOption;
    }
    else if (entry == &ME_NETOPTIONS_MONSTERS)
    {
        ud.m_monsters_off = (newOption == g_skillCnt);
        if (newOption < g_skillCnt)
            ud.m_player_skill = newOption;
    }
    else if (entry == &ME_ADULTMODE)
    {
        if (newOption)
        {
            for (x=0; x<g_animWallCnt; x++)
                switch (DYNAMICTILEMAP(wall[animwall[x].wallnum].picnum))
                {
                case FEMPIC1__STATIC:
                    wall[animwall[x].wallnum].picnum = BLANKSCREEN;
                    break;
                case FEMPIC2__STATIC:
                case FEMPIC3__STATIC:
                    wall[animwall[x].wallnum].picnum = SCREENBREAK6;
                    break;
                }

            ud.pwlockout[0] = 0;
            Menu_Change(MENU_ADULTPASSWORD);
//            return -1;
        }
        else
        {
            if (ud.pwlockout[0] == 0)
            {
                ud.lockout = 0;
#if 0
                for (x=0; x<g_numAnimWalls; x++)
                    if (wall[animwall[x].wallnum].picnum != W_SCREENBREAK &&
                            wall[animwall[x].wallnum].picnum != W_SCREENBREAK+1 &&
                            wall[animwall[x].wallnum].picnum != W_SCREENBREAK+2)
                        if (wall[animwall[x].wallnum].extra >= 0)
                            wall[animwall[x].wallnum].picnum = wall[animwall[x].wallnum].extra;
#endif
            }
            else
            {
                Menu_Change(MENU_ADULTPASSWORD);
                return -1;
            }
        }
    }

    switch (g_currentMenu)
    {
    case MENU_MOUSEBTNS:
        CONTROL_MapButton(newOption, MenuMouseDataIndex[M_MOUSEBTNS.currentEntry][0], MenuMouseDataIndex[M_MOUSEBTNS.currentEntry][1], controldevice_mouse);
        CONTROL_FreeMouseBind(MenuMouseDataIndex[M_MOUSEBTNS.currentEntry][0]);
        break;
    case MENU_JOYSTICKBTNS:
        if (M_JOYSTICKBTNS.currentEntry < joystick.numButtons + 4*joystick.numHats)
            CONTROL_MapButton(newOption, M_JOYSTICKBTNS.currentEntry, 0, controldevice_joystick);
        else if (joystick.isGameController)
            CONTROL_MapDigitalAxis(M_JOYSTICKBTNS.currentEntry - joystick.numButtons - 4*joystick.numHats + 4, newOption, 1);
        break;
    case MENU_JOYSTICKAXIS:
    {
        for (int i = 0; i < ARRAY_SSIZE(MEL_INTERNAL_JOYSTICKAXIS_DIGITAL); i++)
            if (entry == MEL_INTERNAL_JOYSTICKAXIS_DIGITAL[i])
                CONTROL_MapDigitalAxis(M_JOYSTICKAXES.currentEntry, newOption, i&1);
    }
        break;
    }

    return 0;
}

static void Menu_EntryOptionDidModify(MenuEntry_t *entry)
{
#ifdef USE_OPENGL
    int domodechange = 0;
#endif

    if (entry == &ME_DISPLAYSETUP_SPLIT2P)
    {
        // A choice in the menu ends a test override, and is saved right away.
        g_redSplitTwoPlayerLayoutOverride = -1;
        CONFIG_WriteTwoPlayerLayout();
    }
    else if (entry == &ME_CONTROLLER_PLAYER_SELECTOR)
        RedSplit_SyncControllerSetupMenuData();
    else if (entry == &ME_PLAYER_SELECTOR)
        RedSplit_SyncPlayerSetupMenuData();
    else if (entry == &ME_PLAYERINPUT_P1 ||
             entry == &ME_PLAYERINPUT_P2 ||
             entry == &ME_PLAYERINPUT_P3 ||
             entry == &ME_PLAYERINPUT_P4)
    {
        int32_t const playerNum = RedSplit_PlayerInputEntryToPlayer(entry);
        if ((unsigned)playerNum < MAXPLAYERS)
        {
            g_redSplitSavedPlayerInputManual[playerNum] = g_redSplitSavedPlayerInput[playerNum] != RN_SPLIT_INPUT_NONE;
            RedSplit_ResetRuntimeInputsFromSaved();
        }
        CONFIG_WriteRedSplitPlayerInput();
    }
    else if (entry == &ME_PLAYER_WEAPSWITCH_PICKUP ||
             entry == &ME_PLAYER_COLOR ||
             entry == &ME_PLAYER_TEAM)
    {
        RedSplit_ApplyPlayerSetupMenuData();
        // Saved right away as the selected player's default (CONFIG_WriteRedSplitPlayerOptions).
        int32_t const option = entry == &ME_PLAYER_COLOR ? RN_PLAYER_OPTION_COLOR
                             : entry == &ME_PLAYER_TEAM  ? RN_PLAYER_OPTION_TEAM
                                                         : RN_PLAYER_OPTION_EQUIP_PICKUPS;
        CONFIG_WriteRedSplitPlayerOptions(RedSplit_PlayerSetupPlayer(), RN_PLAYER_OPTION_BIT(option));
    }
    else if (entry == &ME_PLAYER_AUTORUN)
        CONFIG_WriteRedSplitPlayerOptions(RedSplit_PlayerSetupPlayer(), RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_AUTO_RUN));
    else if (entry == &ME_JOYSTICK_LOOKINVERT && REALITY)
        CONFIG_WriteRedSplitPlayerOptions(RedSplit_ControllerSetupPlayer(), RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_INVERT_AIM));
    else if (entry == &ME_GAMESETUP_AIM_AUTO ||
        entry == &ME_GAMESETUP_AIM_AUTO_DN64 ||
        entry == &ME_GAMESETUP_WEAPSWITCH_PICKUP ||
        entry == &ME_PLAYER_NAME)
        G_UpdatePlayerFromMenu();
    else if (entry == &ME_DISPLAYSETUP_UPSCALING)
    {
        if (in3dmode())
        {
            videoSetGameMode(fullscreen, xres, yres, bpp, ud.detail);
        }
    }
#ifdef USE_OPENGL
    else if (entry == &ME_DISPLAYSETUP_ANISOTROPY || entry == &ME_DISPLAYSETUP_TEXFILTER)
        gltexapplyprops();
    else if (entry == &ME_RENDERERSETUP_TEXQUALITY)
    {
        texcache_invalidate();
        r_downsizevar = r_downsize;
        domodechange = 1;
    }
#ifdef POLYMER
    else if (entry == &ME_POLYMER_LIGHTS ||
             entry == &ME_POLYMER_LIGHTPASSES ||
             entry == &ME_POLYMER_SHADOWCOUNT)
        domodechange = 1;
#endif

    if (domodechange)
    {
        videoResetMode();
        if (videoSetGameMode(fullscreen, xres, yres, bpp, upscalefactor))
            OSD_Printf("restartvid: Reset failed...\n");
        onvideomodechange(ud.setup.bpp>8);
        G_RefreshLights();
    }
#endif
}

static void Menu_Custom2ColScreen(/*MenuEntry_t *entry*/)
{
    if (g_currentMenu == MENU_KEYBOARDKEYS)
    {
        KB_FlushKeyboardQueue();
        KB_ClearLastScanCode();
    }
}

static int32_t Menu_EntryRangeInt32Modify(MenuEntry_t *entry, int32_t newValue)
{
    if (entry == &ME_SCREENSETUP_SCREENSIZE)
        G_SetViewportShrink((newValue - vpsize) * 4);
    else if (entry == &ME_SCREENSETUP_SBARSIZE)
        G_SetStatusBarScale(newValue);
    else if (entry == &ME_SOUND_VOLUME_FX)
        FX_SetVolume(newValue);
    else if (entry == &ME_SOUND_VOLUME_MUSIC)
        S_MusicVolume(newValue);
    else if (entry == &ME_JOYSTICKAXIS_SCALE)
        CONTROL_SetAnalogAxisScale(M_JOYSTICKAXES.currentEntry, newValue, controldevice_joystick);
    else if (entry == &ME_JOYSTICK_LOOKXSCALE && !REALITY)
        CONTROL_SetAnalogAxisScale(g_turnAxis, newValue, controldevice_joystick);
    else if (entry == &ME_JOYSTICK_LOOKYSCALE && !REALITY)
        CONTROL_SetAnalogAxisScale(g_lookAxis, newValue, controldevice_joystick);
    else if (entry == &ME_JOYSTICKAXIS_DEAD)
        JOYSTICK_SetDeadZone(M_JOYSTICKAXES.currentEntry, newValue, *MEO_JOYSTICKAXIS_SATU.variable);
    else if (entry == &ME_JOYSTICKAXIS_SATU)
        JOYSTICK_SetDeadZone(M_JOYSTICKAXES.currentEntry, *MEO_JOYSTICKAXIS_DEAD.variable, newValue);

    return 0;
}

static int32_t Menu_EntryRangeFloatModify(MenuEntry_t *entry, float newValue)
{
#ifndef EDUKE32_SIMPLE_MENU
    if (entry == &ME_COLCORR_AMBIENT)
        r_ambientlightrecip = 1.f/newValue;
#else
    UNREFERENCED_PARAMETER(entry);
    UNREFERENCED_PARAMETER(newValue);
#endif

    return 0;
}

static int32_t Menu_EntryRangeFloatDidModify(MenuEntry_t *entry)
{
    if (entry == &ME_COLCORR_GAMMA)
    {
        ud.brightness = GAMMA_CALC<<2;
        videoSetPalette(ud.brightness>>2, g_player[myconnectindex].ps->palette, 0);
    }
    else if (entry == &ME_COLCORR_CONTRAST || entry == &ME_COLCORR_SATURATION)
    {
        videoSetPalette(ud.brightness>>2, g_player[myconnectindex].ps->palette, 0);
    }

    return 0;
}

#ifdef MENU_ENABLE_RANGEDOUBLE
static int32_t Menu_EntryRangeDoubleModify(void /*MenuEntry_t *entry, double newValue*/)
{

    return 0;
}
#endif

static uint32_t save_xxh = 0;
static bool g_saveMenuNeedsRefresh;
static bool g_saveMenuActivatedDirectly;
static int32_t g_savePreviewEntry = -2;
static char g_savePreviewPath[BMAX_PATH];

static MenuString_t *Menu_GetCurrentSaveStringEntry(void)
{
    if (M_SAVE.currentEntry < 0 || M_SAVE.currentEntry >= M_SAVE.numEntries)
        return nullptr;

    MenuEntry_t * const entry = M_SAVE.entrylist[M_SAVE.currentEntry];
    if (entry == nullptr || entry->type != String)
        return nullptr;

    return (MenuString_t *)entry->entry;
}

static void Menu_SelectLastUserSave(void)
{
    if (!g_lastusersave.isValid())
        return;

    for (int i = 0; i < g_nummenusaves; ++i)
    {
        if (strcmp(g_menusaves[i].brief.path, g_lastusersave.path) == 0)
        {
            M_SAVE.currentEntry = i + 1;
            Menu_AdjustForCurrentEntryAssignmentBlind(&M_SAVE);
            return;
        }
    }
}

static void Menu_UpdateSavePreviewForCurrentEntry(void)
{
    if (M_SAVE.currentEntry <= 0 || M_SAVE.currentEntry > (int32_t)g_nummenusaves)
    {
        g_savePreviewEntry = M_SAVE.currentEntry;
        g_savePreviewPath[0] = '\0';
        return;
    }

    savebrief_t & sv = g_menusaves[M_SAVE.currentEntry - 1].brief;
    if (!sv.isValid())
    {
        g_savePreviewEntry = M_SAVE.currentEntry;
        g_savePreviewPath[0] = '\0';
        return;
    }

    if (g_savePreviewEntry == M_SAVE.currentEntry && strcmp(g_savePreviewPath, sv.path) == 0)
        return;

    if (G_LoadSaveHeaderNew(sv.path, &savehead) == 0)
    {
        g_savePreviewEntry = M_SAVE.currentEntry;
        Bstrncpyz(g_savePreviewPath, sv.path, sizeof(g_savePreviewPath));
    }
}

static void Menu_RefreshSaveMenuAfterSave(void)
{
    Menu_SaveReadHeaders();
    Menu_SelectLastUserSave();
    g_savePreviewEntry = -2;
    g_savePreviewPath[0] = '\0';
    Menu_UpdateSavePreviewForCurrentEntry();
}

static void Menu_BuildAutoSaveName(char * const name, size_t const nameSize)
{
    if (name == nullptr || nameSize == 0)
        return;

    char const * const levelName = g_mapInfo[ud.volume_number * MAXLEVELS + ud.level_number].name;
    Bsnprintf(name, nameSize, "%.*s", MAXSAVEGAMENAME, levelName ? levelName : "Unknown");
}

static void Menu_RemoveSavePlayerCountSuffix(char * const name)
{
    if (name == nullptr)
        return;

    int32_t len = 0;
    while (len < MAXSAVEGAMENAME && name[len] != '\0' && name[len] != 127)
        ++len;

    if (len >= 3 && name[len - 3] == ' ' && name[len - 2] >= '1' && name[len - 2] <= '4' && Btoupper(name[len - 1]) == 'P')
        name[len - 3] = '\0';
}

static int32_t Menu_SaveCurrentEntry(char const *input)
{
    int32_t returnvar = 0;
    char const * const saveName = input ? input : "";
    bool const overwriteExistingSave = M_SAVE.currentEntry > 0 && M_SAVE.currentEntry <= (int32_t)g_nummenusaves;
    savebrief_t & sv = g_lastusersave = overwriteExistingSave ? g_menusaves[M_SAVE.currentEntry - 1].brief : savebrief_t{ saveName };

    // dirty hack... char 127 in last position indicates an auto-filled name
#ifdef __ANDROID__
    if (1)
#else
    if (overwriteExistingSave || saveName[0] == 0 || (sv.name[MAXSAVEGAMENAME] == 127 &&
        strncmp(sv.name, saveName, MAXSAVEGAMENAME) == 0 &&
        save_xxh == XXH32((uint8_t *)sv.name, MAXSAVEGAMENAME, 0xDEADBEEF)))
#endif
    {
        Menu_BuildAutoSaveName(sv.name, MAXSAVEGAMENAMESTRUCT);
        sv.name[MAXSAVEGAMENAME] = 127;
        returnvar = -1;
    }
    else
    {
        strncpy(sv.name, saveName, MAXSAVEGAMENAME);
        sv.name[MAXSAVEGAMENAME] = 0;
    }

    int32_t const saveStatus = G_SavePlayerMaybeMulti(sv);
    if (saveStatus != 0)
    {
        save_xxh = 0;
        return 1;
    }

    g_quickload = &g_lastusersave;
    save_xxh = 0;

    return returnvar;
}

static void Menu_GetCurrentCampaignSecrets(int32_t * const secrets, int32_t * const maxSecrets)
{
    int32_t found = 0;
    int32_t maxFound = 0;
    int32_t const playerCount = (REALITY && g_fakeMultiMode > 1) ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        DukePlayer_t const * const pPlayer = g_player[playerNum].ps;
        if (pPlayer == nullptr)
            continue;

        found += pPlayer->secret_rooms;
        maxFound = max<int32_t>(maxFound, pPlayer->max_secret_rooms);
    }

    if (maxFound > 0)
        found = min<int32_t>(found, maxFound);

    if (secrets != nullptr)
        *secrets = found;
    if (maxSecrets != nullptr)
        *maxSecrets = maxFound;
}

static void Menu_GetCurrentCampaignBabes(int32_t * const babes, int32_t * const maxBabes)
{
    int32_t saved = 0;
    int32_t maxSaved = 0;
    int32_t const playerCount = (REALITY && g_fakeMultiMode > 1) ? clamp<int32_t>(g_fakeMultiMode, 2, 4) : 1;

    for (int32_t playerNum = 0; playerNum < playerCount; ++playerNum)
    {
        DukePlayer_t const * const pPlayer = g_player[playerNum].ps;
        if (pPlayer == nullptr)
            continue;

        saved += pPlayer->dn64_36e;
        maxSaved = max<int32_t>(maxSaved, pPlayer->dn64_36d);
    }

    if (maxSaved > 0)
        saved = min<int32_t>(saved, maxSaved);

    if (Menu_CanUseReplayLevels())
    {
        int32_t const progressIndex = ud.volume_number * MAXLEVELS + ud.level_number;
        if ((unsigned)progressIndex < (unsigned)(MAXVOLUMES * MAXLEVELS))
        {
            saved = max<int32_t>(saved, g_replayLevelCampaignBabes[progressIndex]);
            maxSaved = max<int32_t>(maxSaved, g_replayLevelCampaignMaxBabes[progressIndex]);
        }
    }

    if (maxSaved < saved)
        maxSaved = saved;

    if (babes != nullptr)
        *babes = saved;
    if (maxBabes != nullptr)
        *maxBabes = maxSaved;
}

static int32_t Menu_ReadReplayProgressMetadataPath(char const * const fn, int32_t * const gameMode)
{
    if (fn == nullptr || fn[0] == '\0')
        return -1;

    char progressMeta[BMAX_PATH + 16];
    Bsnprintf(progressMeta, sizeof(progressMeta), "%s.progress", fn);

    BFILE * const fp = Bfopen(progressMeta, "rb");
    if (fp == nullptr)
        return -1;

    int32_t fileAddon = INT32_MIN;
    char line[160] = {};

    while (Bfgets(line, sizeof(line), fp) != nullptr)
    {
        int32_t mode = 0;
        if (Bsscanf(line, "mode %d", &mode) == 1)
        {
            if (gameMode != nullptr)
                *gameMode = mode != 0 ? 1 : 0;
            continue;
        }

        int32_t addon = 0;
        if (Bsscanf(line, "addon %d", &addon) == 1)
        {
            fileAddon = addon;
            continue;
        }

        int32_t volumeIndex = 0, levelIndex = 0, played = 0, completed = 0, secrets = 0, maxSecrets = 0, bestTime = 0, babes = 0, maxBabes = 0;
        int32_t fieldCount = Bsscanf(line, "level %d %d %d %d %d %d %d %d %d",
                                     &volumeIndex, &levelIndex, &played, &completed, &secrets, &maxSecrets, &bestTime, &babes, &maxBabes);

        if (fieldCount == 7)
        {
            babes = 0;
            maxBabes = 0;
        }
        else if (fieldCount == 6)
        {
            bestTime = 0;
            babes = 0;
            maxBabes = 0;
        }
        else if (fieldCount == 5)
        {
            completed = 0;
            bestTime = 0;
            babes = 0;
            maxBabes = 0;
            fieldCount = Bsscanf(line, "level %d %d %d %d %d",
                                 &volumeIndex, &levelIndex, &played, &secrets, &maxSecrets);
        }

        if ((fieldCount == 9 || fieldCount == 7 || fieldCount == 6 || fieldCount == 5) && played &&
            (unsigned)volumeIndex < MAXVOLUMES && (unsigned)levelIndex < MAXLEVELS)
        {
            int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
            int32_t const clampedMaxSecrets = max<int32_t>(maxSecrets, 0);
            int32_t clampedSecrets = max<int32_t>(secrets, 0);
            if (clampedMaxSecrets > 0)
                clampedSecrets = min<int32_t>(clampedSecrets, clampedMaxSecrets);
            int32_t const clampedMaxBabes = max<int32_t>(maxBabes, 0);
            int32_t clampedBabes = max<int32_t>(babes, 0);
            if (clampedMaxBabes > 0)
                clampedBabes = min<int32_t>(clampedBabes, clampedMaxBabes);

            g_replayLevelPlayed[progressIndex] = 1;
            g_replayLevelCompleted[progressIndex] = completed != 0;
            g_replayLevelCampaignSecrets[progressIndex] = clampedSecrets;
            g_replayLevelCampaignMaxSecrets[progressIndex] = clampedMaxSecrets;
            g_replayLevelCampaignBabes[progressIndex] = clampedBabes;
            g_replayLevelCampaignMaxBabes[progressIndex] = clampedMaxBabes;
            g_replayLevelCampaignBestTimes[progressIndex] = max<int32_t>(bestTime, 0);
            Menu_NoteReplayLevelReached(volumeIndex, levelIndex);
        }
    }

    Bfclose(fp);

    if (fileAddon != INT32_MIN && fileAddon != g_addonNum)
    {
        M_ResetReplayCampaignProgress();
        return -1;
    }

    return 0;
}

void M_LoadReplayProgressMetadata(char const *fn)
{
    M_ResetReplayCampaignProgress();
    int32_t gameMode = 0;

    if (Menu_ReadReplayProgressMetadataPath(fn, &gameMode) == 0)
    {
        g_redSplitDukeMatchMode = gameMode;
        return;
    }

    char modPath[BMAX_PATH];
    if (G_ModDirSnprintf(modPath, sizeof(modPath), "%s", fn) == 0)
        Menu_ReadReplayProgressMetadataPath(modPath, &gameMode);
    g_redSplitDukeMatchMode = gameMode;
}

void M_WriteReplayProgressMetadata(char const *fn)
{
    if (fn == nullptr || fn[0] == '\0')
        return;

    M_RecordReplayCurrentLevelProgress();

    char progressMeta[BMAX_PATH + 16];
    Bsnprintf(progressMeta, sizeof(progressMeta), "%s.progress", fn);

    BFILE * const fp = Bfopen(progressMeta, "wb");
    if (fp == nullptr)
        return;

    Bfprintf(fp, "addon %d\n", g_addonNum);
    Bfprintf(fp, "mode %d\n", g_redSplitDukeMatchMode ? 1 : 0);

    for (int32_t volumeIndex = 0; volumeIndex < MAXVOLUMES; ++volumeIndex)
    {
        for (int32_t levelIndex = 0; levelIndex < MAXLEVELS; ++levelIndex)
        {
            int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
            if (!g_replayLevelPlayed[progressIndex])
                continue;

            int32_t writeMaxSecrets = max<int32_t>(g_replayLevelCampaignMaxSecrets[progressIndex], 0);
            int32_t writeSecrets = max<int32_t>(g_replayLevelCampaignSecrets[progressIndex], 0);
            if (writeMaxSecrets > 0)
                writeSecrets = min<int32_t>(writeSecrets, writeMaxSecrets);
            int32_t writeMaxBabes = max<int32_t>(g_replayLevelCampaignMaxBabes[progressIndex], 0);
            int32_t writeBabes = max<int32_t>(g_replayLevelCampaignBabes[progressIndex], 0);
            if (writeMaxBabes > 0)
                writeBabes = min<int32_t>(writeBabes, writeMaxBabes);

            Bfprintf(fp, "level %d %d %d %d %d %d %d %d %d\n",
                     volumeIndex, levelIndex, 1, g_replayLevelCompleted[progressIndex] != 0,
                     writeSecrets, writeMaxSecrets, max<int32_t>(g_replayLevelCampaignBestTimes[progressIndex], 0),
                     writeBabes, writeMaxBabes);
        }
    }

    Bfclose(fp);
}

void M_ResetReplayCampaignProgress(void)
{
    for (auto &level : g_replayLevelReached)
        level = -1;
    g_replayNewEpisodeReached = -1;
    for (auto &played : g_replayLevelPlayed)
        played = 0;
    for (auto &completed : g_replayLevelCompleted)
        completed = 0;
    for (auto &secrets : g_replayLevelCampaignSecrets)
        secrets = 0;
    for (auto &maxSecrets : g_replayLevelCampaignMaxSecrets)
        maxSecrets = 0;
    for (auto &babes : g_replayLevelCampaignBabes)
        babes = 0;
    for (auto &maxBabes : g_replayLevelCampaignMaxBabes)
        maxBabes = 0;
    for (auto &bestTime : g_replayLevelCampaignBestTimes)
        bestTime = 0;
    for (auto &total : g_replayLevelSecretTotalCache)
        total = -2;
}

static void Menu_RecordReplayLevelReached(int32_t const volumeIndex, int32_t const levelIndex)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return;

    Menu_NoteReplayLevelReached(volumeIndex, levelIndex);
}

static int32_t Menu_GetReplayLevelReached(int32_t const volumeIndex)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES)
        return -1;

    return g_replayLevelReached[volumeIndex];
}

static void Menu_RecordReplayLevelProgress(int32_t const volumeIndex, int32_t const levelIndex,
                                           int32_t const secrets, int32_t const maxSecrets,
                                           int32_t const babes, int32_t const maxBabes)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return;

    int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
    int32_t clampedMaxSecrets = max<int32_t>(maxSecrets, 0);
    int32_t clampedSecrets = max<int32_t>(secrets, 0);
    if (clampedMaxSecrets > 0)
        clampedSecrets = min<int32_t>(clampedSecrets, clampedMaxSecrets);
    int32_t const clampedMaxBabes = max<int32_t>(maxBabes, 0);
    int32_t clampedBabes = max<int32_t>(babes, 0);
    if (clampedMaxBabes > 0)
        clampedBabes = min<int32_t>(clampedBabes, clampedMaxBabes);

    g_replayLevelPlayed[progressIndex] = 1;
    g_replayLevelCampaignSecrets[progressIndex] = max<int32_t>(g_replayLevelCampaignSecrets[progressIndex], clampedSecrets);
    g_replayLevelCampaignMaxSecrets[progressIndex] = max<int32_t>(g_replayLevelCampaignMaxSecrets[progressIndex], clampedMaxSecrets);
    g_replayLevelCampaignBabes[progressIndex] = max<int32_t>(g_replayLevelCampaignBabes[progressIndex], clampedBabes);
    g_replayLevelCampaignMaxBabes[progressIndex] = max<int32_t>(g_replayLevelCampaignMaxBabes[progressIndex], clampedMaxBabes);

    Menu_RecordReplayLevelReached(volumeIndex, levelIndex);
}

static void Menu_RecordReplayLevelCompleted(int32_t const volumeIndex, int32_t const levelIndex, int32_t const bestTime)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return;

    int32_t secrets = 0, maxSecrets = 0, babes = 0, maxBabes = 0;
    Menu_GetCurrentCampaignSecrets(&secrets, &maxSecrets);
    Menu_GetCurrentCampaignBabes(&babes, &maxBabes);
    Menu_RecordReplayLevelProgress(volumeIndex, levelIndex, secrets, maxSecrets, babes, maxBabes);

    int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
    g_replayLevelCompleted[progressIndex] = 1;

    if (bestTime > 0 && (g_replayLevelCampaignBestTimes[progressIndex] <= 0 || bestTime < g_replayLevelCampaignBestTimes[progressIndex]))
        g_replayLevelCampaignBestTimes[progressIndex] = bestTime;
}

static int32_t Menu_GetReplayLevelProgress(int32_t const volumeIndex, int32_t const levelIndex,
                                           int32_t * const secrets, int32_t * const maxSecrets,
                                           int32_t * const babes, int32_t * const maxBabes,
                                           int32_t * const bestTime)
{
    if (secrets != nullptr)
        *secrets = 0;
    if (maxSecrets != nullptr)
        *maxSecrets = 0;
    if (babes != nullptr)
        *babes = 0;
    if (maxBabes != nullptr)
        *maxBabes = 0;
    if (bestTime != nullptr)
        *bestTime = 0;

    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return 0;

    int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
    int32_t storedSecrets = g_replayLevelCampaignSecrets[progressIndex];
    int32_t storedMaxSecrets = g_replayLevelCampaignMaxSecrets[progressIndex];
    if (storedMaxSecrets > 0)
        storedSecrets = min<int32_t>(storedSecrets, storedMaxSecrets);
    int32_t storedBabes = g_replayLevelCampaignBabes[progressIndex];
    int32_t storedMaxBabes = g_replayLevelCampaignMaxBabes[progressIndex];
    if (storedMaxBabes > 0)
        storedBabes = min<int32_t>(storedBabes, storedMaxBabes);

    if (secrets != nullptr)
        *secrets = storedSecrets;
    if (maxSecrets != nullptr)
        *maxSecrets = storedMaxSecrets;
    if (babes != nullptr)
        *babes = storedBabes;
    if (maxBabes != nullptr)
        *maxBabes = storedMaxBabes;
    if (bestTime != nullptr)
        *bestTime = g_replayLevelCampaignBestTimes[progressIndex];

    return g_replayLevelPlayed[progressIndex];
}

static int32_t Menu_CountMapSecretSectors(char const * const filename)
{
    if (filename == nullptr || filename[0] == '\0')
        return -1;

    buildvfs_kfd fil = kopen4loadfrommod(filename, 0);
    if (fil == buildvfs_kfd_invalid)
        return -1;

    int32_t secretCount = -1;
    int32_t mapVersion = 0;

    do
    {
        if (kread_and_test(fil, &mapVersion, 4))
            break;

        mapVersion = B_LITTLE32(mapVersion);
        if (mapVersion != 7)
            break;

        if (klseek_and_test(fil, 4 + 4 + 4 + 2 + 2, SEEK_CUR))
            break;

        int16_t numMapSectors = 0;
        if (kread_and_test(fil, &numMapSectors, sizeof(numMapSectors)))
            break;

        numMapSectors = B_LITTLE16(numMapSectors);
        if ((unsigned)numMapSectors >= MAXSECTORS + 1)
            break;

        secretCount = 0;
        for (int32_t sectorIndex = 0; sectorIndex < numMapSectors; ++sectorIndex)
        {
            sectortypev7 mapSector;
            if (kread_and_test(fil, &mapSector, sizeof(mapSector)))
            {
                secretCount = -1;
                break;
            }

            if (B_LITTLE16(mapSector.lotag) == 32767)
                ++secretCount;
        }
    } while (0);

    kclose(fil);
    return secretCount;
}

static int32_t Menu_GetReplayLevelMapSecretTotal(int32_t const volumeIndex, int32_t const levelIndex)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return -1;

    int32_t const cacheIndex = volumeIndex * MAXLEVELS + levelIndex;
    if (g_replayLevelSecretTotalCache[cacheIndex] != -2)
        return g_replayLevelSecretTotalCache[cacheIndex];

    auto const &mapInfo = g_mapInfo[cacheIndex];
    g_replayLevelSecretTotalCache[cacheIndex] = Menu_CountMapSecretSectors(mapInfo.filename);
    return g_replayLevelSecretTotalCache[cacheIndex];
}

static int32_t Menu_CanUseReplayLevels(void)
{
    DukePlayer_t const * const ps = g_player[myconnectindex].ps;
    return ps != nullptr && (ps->gm & MODE_GAME) && !G_HaveUserMap() && !g_netServer && !g_netClient && !g_survivalMode
           && !g_redSplitDukeMatchMode && !(REALITY && ud.level_number == RT_USERMAP_LEVEL);
}

static void Menu_UpdateCurrentReplayLevelProgress(void)
{
    if (!Menu_CanUseReplayLevels())
        return;

    int32_t secrets = 0, maxSecrets = 0, babes = 0, maxBabes = 0;
    Menu_GetCurrentCampaignSecrets(&secrets, &maxSecrets);
    Menu_GetCurrentCampaignBabes(&babes, &maxBabes);
    Menu_RecordReplayLevelProgress(ud.volume_number, ud.level_number, secrets, maxSecrets, babes, maxBabes);
}

static int32_t Menu_GetReplayCampaignSecretTotal(void)
{
    Menu_UpdateCurrentReplayLevelProgress();

    int32_t total = 0;
    for (int32_t volumeIndex = 0; volumeIndex < MAXVOLUMES; ++volumeIndex)
    {
        for (int32_t levelIndex = 0; levelIndex < MAXLEVELS; ++levelIndex)
        {
            int32_t const progressIndex = volumeIndex * MAXLEVELS + levelIndex;
            if (!g_replayLevelPlayed[progressIndex])
                continue;

            int32_t clampedSecrets = max<int32_t>(g_replayLevelCampaignSecrets[progressIndex], 0);
            int32_t const clampedMaxSecrets = max<int32_t>(g_replayLevelCampaignMaxSecrets[progressIndex], 0);
            if (clampedMaxSecrets > 0)
                clampedSecrets = min<int32_t>(clampedSecrets, clampedMaxSecrets);

            total += clampedSecrets;
        }
    }

    return total;
}

void M_RecordReplayCurrentLevelProgress(void)
{
    Menu_UpdateCurrentReplayLevelProgress();
}

void M_RecordReplayCurrentLevelBabeSaved(int32_t const count)
{
    if (!Menu_CanUseReplayLevels() || count <= 0)
        return;

    int32_t const progressIndex = ud.volume_number * MAXLEVELS + ud.level_number;
    if ((unsigned)progressIndex >= (unsigned)(MAXVOLUMES * MAXLEVELS))
        return;

    int32_t currentBabes = 0, currentMaxBabes = 0;
    Menu_GetCurrentCampaignBabes(&currentBabes, &currentMaxBabes);

    int32_t const saved = max<int32_t>(currentBabes, g_replayLevelCampaignBabes[progressIndex] + count);
    int32_t const maxBabes = max<int32_t>(currentMaxBabes, saved);

    Menu_RecordReplayLevelProgress(ud.volume_number, ud.level_number, 0, 0, saved, maxBabes);
}

void M_RecordReplayCurrentLevelCompleted(void)
{
    // Called at the end of the level, when MODE_EOL has replaced MODE_GAME, so it can't
    // use Menu_CanUseReplayLevels(): that made every finished level keep the secrets,
    // babes and time of the last time the menu was opened there (0 of 0 if never).
    DukePlayer_t const * const ps = g_player[myconnectindex].ps;
    if (ps == nullptr || !(ps->gm & (MODE_GAME | MODE_EOL)) || G_HaveUserMap() || g_netServer || g_netClient)
        return;

    int32_t const completedLevel = ud.last_level > 0 ? ud.last_level - 1 : ud.level_number;
    if (REALITY && completedLevel == RT_USERMAP_LEVEL)
        return;
    int32_t const bestTime = g_player[myconnectindex].ps != nullptr ? g_player[myconnectindex].ps->player_par : 0;
    Menu_RecordReplayLevelCompleted(ud.volume_number, completedLevel, bestTime);
}

static int32_t Menu_IsReplayLevelCurrent(int32_t const entryIndex)
{
    return (unsigned)entryIndex < (unsigned)g_replayLevelCount
        && g_replayLevelVolumes[entryIndex] == ud.volume_number
        && g_replayLevelIndices[entryIndex] == ud.level_number;
}

static void Menu_UpdateReplayLevelActionEntry(void)
{
    if (g_replayLevelCount <= 0)
    {
        ME_REPLAY_LEVEL_GOTO.name = "Go To Level";
        ME_REPLAY_LEVEL_GOTO.font = &MF_Redfont;
        ME_REPLAY_LEVEL_GOTO.flags &= ~(MEF_Disabled | MEF_LookDisabled);
        return;
    }

    int32_t const entryIndex = clamp<int32_t>(g_replayLevelSelectedIndex, 0, g_replayLevelCount - 1);
    int32_t const isCurrentLevel = Menu_IsReplayLevelCurrent(entryIndex);

    ME_REPLAY_LEVEL_GOTO.name = isCurrentLevel ? "Current Level" : "Go To Level";
    ME_REPLAY_LEVEL_GOTO.font = isCurrentLevel ? &MF_ReplayBluefont : &MF_ReplayRedfont;
    ME_REPLAY_LEVEL_GOTO.flags &= ~(MEF_Disabled | MEF_LookDisabled);
}

static int32_t Menu_ReplayLevelHasValidInfo(int32_t const volumeIndex, int32_t const levelIndex)
{
    if ((unsigned)volumeIndex >= MAXVOLUMES || (unsigned)levelIndex >= MAXLEVELS)
        return 0;

    auto const &mapInfo = g_mapInfo[volumeIndex * MAXLEVELS + levelIndex];
    if (Menu_IsNewEpisodeLevel(volumeIndex, levelIndex) && !RT_CustomLevelExists(levelIndex))
        return 0;  // left out of the new episode (its map is missing)
    return mapInfo.name != nullptr && mapInfo.name[0] != '\0';
}

static void Menu_PopulateReplayLevelMenu(void)
{
    Menu_UpdateCurrentReplayLevelProgress();

    int32_t entryCount = 0;
    int32_t selectedEntry = 0;
    int32_t const inNewEpisode = Menu_IsNewEpisodeLevel(ud.volume_number, ud.level_number);

    for (int32_t volumeIndex = 0; volumeIndex < g_volumeCnt && entryCount < ARRAY_SSIZE(g_replayLevelNames); ++volumeIndex)
    {
        int32_t firstLevel = 0;
        int32_t maxReachedLevel = Menu_GetReplayLevelReached(volumeIndex);
        if (inNewEpisode)
        {
            if (volumeIndex != ud.volume_number)
                continue;
            firstLevel = RT_CUSTOMLEVEL_FIRST;
            maxReachedLevel = g_replayNewEpisodeReached;
        }
        if (volumeIndex == ud.volume_number)
            maxReachedLevel = max<int32_t>(maxReachedLevel, ud.level_number);

        if (maxReachedLevel < 0)
            continue;

        for (int32_t levelIndex = firstLevel; levelIndex <= maxReachedLevel && levelIndex < MAXLEVELS && entryCount < ARRAY_SSIZE(g_replayLevelNames); ++levelIndex)
        {
            if (!Menu_ReplayLevelHasValidInfo(volumeIndex, levelIndex))
                continue;

            int32_t secrets = 0, maxSecrets = 0, babes = 0, maxBabes = 0, bestTime = 0;
            Menu_GetReplayLevelProgress(volumeIndex, levelIndex, &secrets, &maxSecrets, &babes, &maxBabes, &bestTime);

            if (maxSecrets <= 0)
            {
                int32_t const mapSecretTotal = Menu_GetReplayLevelMapSecretTotal(volumeIndex, levelIndex);
                if (mapSecretTotal >= 0)
                    maxSecrets = mapSecretTotal;
            }

            if (volumeIndex == ud.volume_number && levelIndex == ud.level_number)
            {
                int32_t currentSecrets = 0, currentMaxSecrets = 0, currentBabes = 0, currentMaxBabes = 0;
                Menu_GetCurrentCampaignSecrets(&currentSecrets, &currentMaxSecrets);
                Menu_GetCurrentCampaignBabes(&currentBabes, &currentMaxBabes);

                secrets = max<int32_t>(secrets, currentSecrets);
                maxSecrets = max<int32_t>(maxSecrets, currentMaxSecrets);
                if (maxSecrets > 0)
                    secrets = min<int32_t>(secrets, maxSecrets);
                babes = max<int32_t>(babes, currentBabes);
                maxBabes = max<int32_t>(maxBabes, currentMaxBabes);
                if (maxBabes > 0)
                    babes = min<int32_t>(babes, maxBabes);
            }

            auto const &mapInfo = g_mapInfo[volumeIndex * MAXLEVELS + levelIndex];
            Bsnprintf(g_replayLevelNames[entryCount], sizeof(g_replayLevelNames[entryCount]), "%s", mapInfo.name);

            g_replayLevelVolumes[entryCount] = volumeIndex;
            g_replayLevelIndices[entryCount] = levelIndex;
            g_replayLevelSecrets[entryCount] = secrets;
            g_replayLevelMaxSecrets[entryCount] = maxSecrets;
            g_replayLevelBabes[entryCount] = babes;
            g_replayLevelMaxBabes[entryCount] = maxBabes;
            g_replayLevelBestTimes[entryCount] = bestTime;
            // the new episode counts only its levels that are there (its list holds nothing else)
            g_replayLevelNumbers[entryCount] = inNewEpisode ? entryCount + 1 : levelIndex + 1;

            if (volumeIndex == ud.volume_number && levelIndex == ud.level_number)
                selectedEntry = entryCount;

            ++entryCount;
        }
    }

    if (entryCount <= 0)
    {
        int32_t const currentVolume = clamp<int32_t>(ud.volume_number, 0, max<int32_t>(g_volumeCnt - 1, 0));
        int32_t const currentLevel = clamp<int32_t>(ud.level_number, 0, MAXLEVELS - 1);
        auto const &mapInfo = g_mapInfo[currentVolume * MAXLEVELS + currentLevel];
        int32_t secrets = 0, maxSecrets = 0, babes = 0, maxBabes = 0;

        Menu_GetCurrentCampaignSecrets(&secrets, &maxSecrets);
        Menu_GetCurrentCampaignBabes(&babes, &maxBabes);

        if (mapInfo.name != nullptr && mapInfo.name[0] != '\0')
            Bsnprintf(g_replayLevelNames[0], sizeof(g_replayLevelNames[0]), "%s", mapInfo.name);
        else
            Bsnprintf(g_replayLevelNames[0], sizeof(g_replayLevelNames[0]), "Current Level");

        g_replayLevelVolumes[0] = currentVolume;
        g_replayLevelIndices[0] = currentLevel;
        g_replayLevelSecrets[0] = secrets;
        g_replayLevelMaxSecrets[0] = maxSecrets;
        g_replayLevelBabes[0] = babes;
        g_replayLevelMaxBabes[0] = maxBabes;
        g_replayLevelBestTimes[0] = 0;
        g_replayLevelNumbers[0] = inNewEpisode ? 1 : currentLevel + 1;
        entryCount = 1;
        selectedEntry = 0;
    }

    g_replayLevelCount = entryCount;
    g_replayLevelSelectedIndex = clamp<int32_t>(selectedEntry, 0, entryCount - 1);
    Menu_UpdateReplayLevelActionEntry();
    M_LEVELREPLAY.numEntries = ARRAY_SSIZE(MEL_REPLAY_LEVEL);
    M_LEVELREPLAY.currentEntry = 0;
    Menu_AdjustForCurrentEntryAssignmentBlind(&M_LEVELREPLAY);
}

static int32_t Menu_MoveReplayLevelSelection(int32_t const direction)
{
    if (g_replayLevelCount <= 1 || direction == 0)
        return 0;

    int32_t const previousIndex = g_replayLevelSelectedIndex;
    g_replayLevelSelectedIndex = clamp<int32_t>(g_replayLevelSelectedIndex + direction, 0, g_replayLevelCount - 1);

    if (g_replayLevelSelectedIndex == previousIndex)
        return 0;

    Menu_UpdateReplayLevelActionEntry();
    return 1;
}

static int32_t Menu_GetRealityLevelThumbnailTile(int32_t const levelIndex)
{
    if (levelIndex <= 6)
        return 20000 + levelIndex;
    if (levelIndex >= 8 && levelIndex <= 18)
        return 20016 + (levelIndex - 8);
    if (levelIndex >= 19 && levelIndex <= 29)
        return 20032 + (levelIndex - 19);
    if (levelIndex >= 30 && levelIndex <= 33)
        return 20048 + (levelIndex - 30);
    return -1;
}

// A map's own in-game DN64 picture (splitscreen_levelthumbs.def: tile 20300 + its level number), or
// -1 if that map has none.
static int32_t Menu_GetDN64LevelThumbnailTile(int32_t const levelIndex)
{
    int32_t const tile = 20300 + levelIndex;
    if ((unsigned)levelIndex >= MAXLEVELS || (unsigned)tile >= MAXTILES || tilesiz[tile].x <= 0 || tilesiz[tile].y <= 0)
        return -1;
    return tile;
}

static int32_t Menu_GetReplayLevelThumbnailTile(int32_t const entryIndex)
{
    if ((unsigned)entryIndex >= (unsigned)g_replayLevelCount)
        return -1;

    int32_t const levelIndex = g_replayLevelIndices[entryIndex];

    if (REALITY)
    {
        // The map's own DN64 picture, where it has one, shows it better than the older one.
        int32_t const dn64Tile = Menu_GetDN64LevelThumbnailTile(levelIndex);
        return dn64Tile >= 0 ? dn64Tile : Menu_GetRealityLevelThumbnailTile(levelIndex);
    }

    return 20000 + (g_replayLevelVolumes[entryIndex] * 16) + levelIndex;
}

static int32_t Menu_GetRealityEpisodeForLevel(int32_t const levelIndex)
{
    if (levelIndex >= 19)
        return 2;
    if (levelIndex >= 8)
        return 1;
    return 0;
}

static char const *Menu_GetReplayEpisodeName(int32_t const entryIndex)
{
    if (Menu_IsNewEpisodeLevel(g_replayLevelVolumes[entryIndex], g_replayLevelIndices[entryIndex]))
        return rt_newEpisodeName;

    int32_t episode = g_replayLevelVolumes[entryIndex];

    if (REALITY)
        episode = Menu_GetRealityEpisodeForLevel(g_replayLevelIndices[entryIndex]);

    episode = clamp<int32_t>(episode, 0, MAXVOLUMES - 1);
    return g_volumeNames[episode][0] != '\0' ? g_volumeNames[episode] : "Unknown";
}

static void Menu_FormatReplayBestTime(char * const buffer, size_t const bufferSize, int32_t const bestTime)
{
    if (bestTime <= 0)
    {
        Bsnprintf(buffer, bufferSize, "Best time: --:--");
        return;
    }

    Bsnprintf(buffer, bufferSize, "Best time: %d:%02d.%02d",
              bestTime / (REALGAMETICSPERSEC * 60),
              (bestTime / REALGAMETICSPERSEC) % 60,
              ((bestTime % REALGAMETICSPERSEC) * 33) / 10);
}

static void Menu_DrawReplayLevelPanelBackground(vec2_t const origin)
{
    Menu_BlackRectangle(origin.x, origin.y + (74<<16), 320<<16, 88<<16, 1|32);
}

static int32_t xdim_from_320_16(int32_t x);
static int32_t ydim_from_200_16(int32_t y);
static int32_t Menu_MouseOutsideBounds(vec2_t const *pos, int32_t x, int32_t y, int32_t width, int32_t height);

static ReplayLevelArrowButtons_t Menu_GetReplayLevelArrowButtons(vec2_t const origin, int32_t const entryIndex)
{
    ReplayLevelArrowButtons_t buttons = {};

    if (g_replayLevelCount <= 1)
        return buttons;

    buttons.leftX = origin.x + (29<<16);
    buttons.rightX = origin.x + (291<<16);
    buttons.leftY = origin.y + (51<<16);
    buttons.rightY = buttons.leftY + (14<<16);
    buttons.canMoveLeft = entryIndex > 0;
    buttons.canMoveRight = entryIndex < g_replayLevelCount - 1;

    return buttons;
}

enum { REDSPLIT_LEVEL_ARROW_TILE = 20200 };

static void Menu_DrawReplayLevelArrow(int32_t const x, int32_t const y, int32_t const direction)
{
    int32_t const z = 56525;
    int32_t const drawY = y - (6<<16);
    int32_t arrowTile = -1;

    if ((unsigned)REDSPLIT_LEVEL_ARROW_TILE < MAXTILES && tilesiz[REDSPLIT_LEVEL_ARROW_TILE].x > 0 && tilesiz[REDSPLIT_LEVEL_ARROW_TILE].y > 0)
        arrowTile = REDSPLIT_LEVEL_ARROW_TILE;
    else if ((unsigned)SELECTDIR < MAXTILES && tilesiz[SELECTDIR].x > 0 && tilesiz[SELECTDIR].y > 0)
        arrowTile = SELECTDIR;

    if (arrowTile >= 0)
    {
        int32_t const posx = tilesiz[arrowTile].y * z;
        int32_t const clipWidth = max<int32_t>((posx>>17)<<16, 14<<16);
        int32_t const clipLeft = x - (clipWidth>>1);
        int32_t const x1 = xdim_from_320_16(clipLeft);
        int32_t const y1 = ydim_from_200_16(drawY - (16<<16));
        int32_t const x2 = xdim_from_320_16(clipLeft + clipWidth);
        int32_t const y2 = ydim_from_200_16(drawY + (16<<16));
        int32_t const angle = direction < 0 ? 512 : 1536;
        int32_t const spriteX = direction < 0 ? clipLeft + posx : clipLeft + clipWidth - posx;

        rotatesprite_(spriteX, drawY, z, angle, arrowTile, Menu_CursorShade(), 0, 2|8|16, 0, 0, x1, y1, x2, y2);
        return;
    }

    G_ScreenText(MF_Redfont.tilenum, x, drawY - (3<<16), MF_Redfont.zoom, 0, 0,
                 direction < 0 ? "<" : ">", 0, MF_ReplayRedfont.pal, 2|8|16|ROTATESPRITE_FULL16, 0,
                 MF_Redfont.emptychar.x, MF_Redfont.emptychar.y, MF_Redfont.between.x, MF_Redfont.between.y,
                 MF_Redfont.textflags | TEXT_XCENTER, 0, 0, xdim-1, ydim-1);
}

static void Menu_DrawReplayLevelDetails(vec2_t const origin)
{
    if (g_replayLevelCount <= 0)
        return;

    int32_t const entryIndex = clamp<int32_t>(g_replayLevelSelectedIndex, 0, g_replayLevelCount - 1);
    int32_t const thumbX = 24;
    int32_t const thumbY = 78;
    int32_t const thumbW = 128;
    int32_t const thumbH = 72;
    int32_t const infoX = 166;
    int32_t const infoY = 80;

    Menu_DrawReplayLevelPanelBackground(origin);

    int32_t const titleX = origin.x + (160<<16);
    int32_t const titleY = origin.y + (45<<16);
    G_ScreenText(MF_Redfont.tilenum, titleX, titleY, MF_Redfont.zoom, 0, 0,
                 g_replayLevelNames[entryIndex], 0, MF_ReplayRedfont.pal, 2|8|16|ROTATESPRITE_FULL16, 0,
                 MF_Redfont.emptychar.x, MF_Redfont.emptychar.y, MF_Redfont.between.x, MF_Redfont.between.y,
                 MF_Redfont.textflags | TEXT_XCENTER, 0, 0, xdim-1, ydim-1);

    if (g_replayLevelCount > 1)
    {
        ReplayLevelArrowButtons_t const buttons = Menu_GetReplayLevelArrowButtons(origin, entryIndex);

        if (buttons.canMoveLeft)
            Menu_DrawReplayLevelArrow(buttons.leftX, buttons.leftY, -1);
        if (buttons.canMoveRight)
            Menu_DrawReplayLevelArrow(buttons.rightX, buttons.rightY, 1);
    }

    int32_t const thumbnailTile = Menu_GetReplayLevelThumbnailTile(entryIndex);
    if (thumbnailTile >= 0 && tilesiz[thumbnailTile].x > 0 && tilesiz[thumbnailTile].y > 0)
    {
        rotatesprite_fs(origin.x + ((thumbX + (thumbW>>1))<<16), origin.y + ((thumbY + (thumbH>>1))<<16),
                        divscale16(thumbW, tilesiz[thumbnailTile].x), 0, thumbnailTile, 0, 0, 2|8);
    }
    else
    {
        creditsminitext(origin.x + ((thumbX + (thumbW>>1))<<16), origin.y + ((thumbY + 27)<<16), "LEVEL", 8);
        creditsminitext(origin.x + ((thumbX + (thumbW>>1))<<16), origin.y + ((thumbY + 38)<<16), "THUMBNAIL", 8);
    }

    char tempbuf[128];
    mgametext(origin.x + (infoX<<16), origin.y + (infoY<<16), Menu_GetReplayEpisodeName(entryIndex));

    Bsnprintf(tempbuf, sizeof(tempbuf), "Level %d", g_replayLevelNumbers[entryIndex]);
    mgametext(origin.x + (infoX<<16), origin.y + ((infoY + 13)<<16), tempbuf);

    Bsnprintf(tempbuf, sizeof(tempbuf), "Secrets: %d/%d", g_replayLevelSecrets[entryIndex], g_replayLevelMaxSecrets[entryIndex]);
    mgametext(origin.x + (infoX<<16), origin.y + ((infoY + 26)<<16), tempbuf);

    Bsnprintf(tempbuf, sizeof(tempbuf), "Babes: %d/%d", g_replayLevelBabes[entryIndex], g_replayLevelMaxBabes[entryIndex]);
    mgametext(origin.x + (infoX<<16), origin.y + ((infoY + 39)<<16), tempbuf);

    Menu_FormatReplayBestTime(tempbuf, sizeof(tempbuf), g_replayLevelBestTimes[entryIndex]);
    mgametext(origin.x + (infoX<<16), origin.y + ((infoY + 52)<<16), tempbuf);

    if (!Menu_IsReplayLevelCurrent(entryIndex))
    {
        mminitext(origin.x + (infoX<<16), origin.y + ((infoY + 65)<<16), "Starting this level", 8);
        mminitext(origin.x + (infoX<<16), origin.y + ((infoY + 74)<<16), "loses current progress", 8);
    }
}

// DukeMatch and Survival Options, in the 320x200 menu space, like the campaign's Levels screen: the
// map row (the first) at the top with the Levels arrows, a dark band with the map's picture on the
// left and the other rows on its right, and Start below the band.
enum
{
    LEVELSETUP_MAP_Y = 48,      // centre of the map row
    LEVELSETUP_BAND_Y = 60,
    LEVELSETUP_BAND_H = 104,
    LEVELSETUP_PIC_X = 12,      // the picture, 16:9, centred in the band
    LEVELSETUP_PIC_W = 160,
    LEVELSETUP_ROWS_X = 196,    // left edge of the other rows, the value only (the cursor between them and the picture)
    LEVELSETUP_ROW_STEP = 17,   // from one option row to the next; the rows are centred in the band
    LEVELSETUP_START_Y = 176,   // centre of Start
};

// Puts the rows where the layout above wants them. The rows beside the picture change with the
// match type, so this runs before each frame.
static void Menu_PlaceLevelSetupRows(MenuMenu_t * const menu, MenuEntry_t * const mapEntry, MenuEntry_t * const startEntry)
{
    MenuEntry_t *lastRow = nullptr;
    int32_t rowCount = 0, rowHeight = 0;

    for (int32_t i = 0; i < menu->numEntries; ++i)
    {
        MenuEntry_t * const entry = menu->entrylist[i];
        if (entry == nullptr || entry == mapEntry || entry == startEntry || (entry->flags & MEF_Hidden))
            continue;

        entry->format = &MEF_LevelSetupRow;
        rowHeight = entry->getHeight();
        lastRow = entry;
        ++rowCount;
    }

    int32_t const step = LEVELSETUP_ROW_STEP<<16;
    int32_t const rowsHeight = rowCount > 0 ? (rowCount - 1) * step + rowHeight : 0;
    int32_t const rowsTop = ((LEVELSETUP_BAND_Y + (LEVELSETUP_BAND_H>>1))<<16) - (rowsHeight>>1);
    int32_t const mapTop = (LEVELSETUP_MAP_Y<<16) - (mapEntry->getHeight()>>1);
    int32_t const mapBottom = mapTop + mapEntry->getHeight();
    int32_t const startTop = (LEVELSETUP_START_Y<<16) - (startEntry->getHeight()>>1);

    // An entry's indent and margin are scaled by its font's zoom; the value's place (the format's
    // width) is not, and neither is the menu's x.
    int32_t const rowZoom = MF_LevelSetupRow.zoom;

    MMF_LevelSetup.pos.y = mapTop;
    MEF_LevelSetupRow.marginBottom = divscale16(step - rowHeight, rowZoom);
    MEF_LevelSetupRow.indent = MEF_LevelSetupLastRow.indent = divscale16((LEVELSETUP_ROWS_X - MENU_MARGIN_CENTER)<<16, rowZoom);
    MEF_LevelSetupRow.width = MEF_LevelSetupLastRow.width = (LEVELSETUP_ROWS_X - MENU_MARGIN_CENTER)<<16;

    if (lastRow == nullptr)
    {
        MEF_LevelSetupMap.marginBottom = startTop - mapBottom;
        return;
    }

    lastRow->format = &MEF_LevelSetupLastRow;
    MEF_LevelSetupMap.marginBottom = divscale16(rowsTop - mapBottom, mapEntry->font->zoom);
    MEF_LevelSetupLastRow.marginBottom = divscale16(startTop - (rowsTop + rowsHeight), rowZoom);
}

static int32_t Menu_LevelSetupTileExists(int32_t const tile)
{
    return (unsigned)tile < MAXTILES && tilesiz[tile].x > 0 && tilesiz[tile].y > 0;
}

// The map's own DN64 picture or, for a campaign map, the Levels screen's; -1 if none is loaded.
static int32_t Menu_GetLevelSetupThumbnailTile(int32_t const levelNum)
{
    if ((unsigned)levelNum >= MAXLEVELS)
        return -1;

    int32_t const dn64Tile = Menu_GetDN64LevelThumbnailTile(levelNum);
    if (dn64Tile >= 0)
        return dn64Tile;

    // The Levels tiles for 30-33 (DukeMatch maps, not in the campaign) show other maps.
    int32_t const tile = levelNum < 30 ? Menu_GetRealityLevelThumbnailTile(levelNum) : -1;
    return Menu_LevelSetupTileExists(tile) ? tile : -1;
}

static void Menu_DrawLevelSetup(vec2_t const origin, int32_t const levelNum)
{
    Menu_BlackRectangle(origin.x, origin.y + (LEVELSETUP_BAND_Y<<16), 320<<16, LEVELSETUP_BAND_H<<16, 1|32);

    int32_t const picW = LEVELSETUP_PIC_W<<16;
    int32_t const picH = picW / 16 * 9;
    int32_t const picX = origin.x + (LEVELSETUP_PIC_X<<16);
    int32_t const picY = origin.y + ((LEVELSETUP_BAND_Y<<16) + (LEVELSETUP_BAND_H<<15)) - (picH>>1);
    int32_t const tile = Menu_GetLevelSetupThumbnailTile(levelNum);

    if (tile >= 0)
        rotatesprite_fs(picX + (picW>>1), picY + (picH>>1), divscale16(LEVELSETUP_PIC_W, tilesiz[tile].x), 0, tile, 0, 0, 2|8);
    else
        Menu_BlackRectangle(picX, picY, picW, picH, 1|32);

    // STARLIGHT MALL, the new episode's first map, is an alpha: a tag across the bottom of its
    // picture, in amber with a black shadow.
    if (REALITY && levelNum == RT_CUSTOMLEVEL_FIRST)
    {
        int32_t const zoom = 36864;
        RT_DisablePolymost(0);
        for (int32_t shadow = 1; shadow >= 0; --shadow)
        {
            RT_RotateSpriteSetColor(shadow ? 0 : 255, shadow ? 0 : 192, 0, 256);
            G_ScreenText(MF_Redfont.tilenum, picX + (picW>>1) + (shadow<<16), picY + picH - (12<<16) + (shadow<<16), zoom, 0, 0,
                         "ALPHA - WORK IN PROGRESS", 0, 0, 2|8|16|ROTATESPRITE_FULL16, 0, MF_Redfont.emptychar.x,  // full-size spaces: the scaled ones run the words together
                         mulscale16(MF_Redfont.emptychar.y, zoom), mulscale16(MF_Redfont.between.x, zoom), mulscale16(MF_Redfont.between.y, zoom),
                         MF_Redfont.textflags | TEXT_XCENTER | TEXT_N64NOPAL, 0, 0, xdim-1, ydim-1);
        }
        RT_EnablePolymost();
    }

    // The Levels arrows, always on the map row so it is clear the map can be changed. They work
    // from anywhere on the menu: the mouse clicks them, and L and R on a pad do the same.
    Menu_DrawReplayLevelArrow(origin.x + (29<<16), origin.y + ((LEVELSETUP_MAP_Y - 2)<<16), -1);
    Menu_DrawReplayLevelArrow(origin.x + (291<<16), origin.y + ((LEVELSETUP_MAP_Y + 12)<<16), 1);
}

// Survival Options: four stars above the rows beside the map's picture, one per difficulty from
// Piece Of Cake to Damn I'm Good, lit up to the hardest one the map was won on (by any number of
// players). The star is DN64's sparkle tile, in the amber of the ALPHA tag when lit, dark when not.
// The tile is 17x17: at 105% a star is about 18 across, the step from one star to the next; the
// first one's glow starts in line with the rows' text (its faint thin arms reach a little past
// it) and the stars sit midway between the band's top and the first row.
static void Menu_DrawSurvivalStars(vec2_t const origin, int32_t const levelNum)
{
    int32_t const starTile = 3763, starScale = 105, starStep = 18;
    if (!REALITY || !Menu_LevelSetupTileExists(starTile))
        return;

    int32_t const beaten = CONFIG_GetSurvivalStars(levelNum);
    int32_t lit = 0;
    while (beaten >> lit)
        ++lit;

    RT_DisablePolymost(0);
    for (int32_t i = 0; i < 4; ++i)
    {
        if (i < lit)
            RT_RotateSpriteSetColor(255, 192, 0, 256);
        else
            RT_RotateSpriteSetColor(96, 96, 96, 256);
        RT_RotateSprite(origin.x * (1.f/65536.f) + LEVELSETUP_ROWS_X + 6 + i * starStep,
                        (origin.y * (1.f/65536.f) + LEVELSETUP_BAND_Y + 15) * 1.2f, starScale, starScale, starTile, 0, false);
    }
    RT_EnablePolymost();
}

// The previous (-1) or next (1) map, round the list like Left and Right on the map row.
static void Menu_LevelSetupChangeMap(int32_t const direction)
{
    MenuEntry_t * const mapEntry = g_currentMenu == MENU_DUKEMATCHSETUP ? &ME_DUKEMATCH_LEVEL : &ME_SURVIVAL_LEVEL;
    auto * const object = (MenuOption_t *)mapEntry->entry;
    int32_t const count = object->options->numOptions;
    if (count <= 0)
        return;

    int32_t const current = max<int32_t>(Menu_SyncEntryOptionCurrentOption(mapEntry, object), 0);
    Menu_RunInput_EntryOption_Modify(mapEntry, object, (current + direction + count) % count);
    S_PlaySound(KICK_HIT);
}

static void Menu_LevelSetupInput(void)
{
    if (s_redSplitMenuShoulderPressed & (1u << CONTROLLER_BUTTON_LEFTSHOULDER))
        Menu_LevelSetupChangeMap(-1);
    else if (s_redSplitMenuShoulderPressed & (1u << CONTROLLER_BUTTON_RIGHTSHOULDER))
        Menu_LevelSetupChangeMap(1);
    s_redSplitMenuShoulderPressed = 0;

    if (m_mousecaught || !MOUSEACTIVECONDITIONAL(g_mouseClickState == MOUSE_RELEASED))
        return;

    int32_t direction;
    if (Menu_ReplayLevelArrowMouse(29<<16, (LEVELSETUP_MAP_Y - 2)<<16))
        direction = -1;
    else if (Menu_ReplayLevelArrowMouse(291<<16, (LEVELSETUP_MAP_Y + 12)<<16))
        direction = 1;
    else
        return;

    m_mousecaught = 1;
    Menu_LevelSetupChangeMap(direction);
}

static void Menu_StartReplayLevel(void)
{
    if (g_replayLevelCount <= 0)
        return;

    if (g_survivalMode)
    {
        Survival_EndForMenu("a level replay");
        RedSplit_ResetCampaignOptions();
    }

    int32_t const entryIndex = clamp<int32_t>(g_replayLevelSelectedIndex, 0, g_replayLevelCount - 1);
    if (Menu_IsReplayLevelCurrent(entryIndex))
        return;

    int32_t const playerCount = RedSplit_MenuCurrentPlayerCount();
    ud.m_volume_number = ud.volume_number = g_replayLevelVolumes[entryIndex];
    ud.m_level_number = ud.level_number = g_replayLevelIndices[entryIndex];
    ud.m_player_skill = max<int32_t>(ud.player_skill, 1);
    ud.m_coop = ud.coop;
    ud.m_ffire = ud.ffire;

    RedSplit_AssignInputsForPlayerCount(playerCount);
    RedSplit_SetPlayerCount(playerCount);
    Menu_Change(MENU_CLOSE);
    G_NewGame_EnterLevel();
}

static void Menu_EntryStringActivate(/*MenuEntry_t *entry*/)
{
    switch (g_currentMenu)
    {
    case MENU_SAVE:
        if (M_SAVE.currentEntry > 0)
        {
            savebrief_t & sv = g_menusaves[M_SAVE.currentEntry-1].brief;
            if (!save_xxh)
                save_xxh = XXH32((uint8_t *)sv.name, MAXSAVEGAMENAME, 0xDEADBEEF);
            if (sv.isValid())
                Menu_Change(MENU_SAVEVERIFY);
        }
        else
        {
            save_xxh = 0;
            Menu_Change(MENU_SAVEVERIFY);
            g_saveMenuActivatedDirectly = true;
        }
        break;

    default:
        break;
    }
}

static int32_t Menu_EntryStringSubmit(/*MenuEntry_t *entry, */char *input)
{
    int32_t returnvar = 0;

    switch (g_currentMenu)
    {
    case MENU_SAVE:
    {
        returnvar = Menu_SaveCurrentEntry(input);
        g_saveMenuNeedsRefresh = returnvar <= 0;
        break;
    }

    default:
        break;
    }

    return returnvar;
}

static void Menu_EntryStringCancel(/*MenuEntry_t *entry*/)
{
    switch (g_currentMenu)
    {
    case MENU_SAVE:
        save_xxh = 0;
        ME_SAVE_NEW.name = s_NewSaveGame;
        break;

    default:
        break;
    }
}

/*
This is polled when the menu code is populating the screen but for some reason doesn't have the data.
*/
static int32_t Menu_FindOptionBinarySearch(MenuOption_t *object, int32_t query, uint16_t searchstart, uint16_t searchend);

static int32_t Menu_EntryOptionSource(MenuEntry_t *entry, int32_t currentValue)
{
    if (entry == &ME_PLAYER_AUTORUN)
        return RedSplit_GetAutoRun(RedSplit_PlayerSetupPlayer());
    else if (entry == &ME_GAMESETUP_WEAPSWITCH_PICKUP)
        return (ud.weaponswitch & 1) ? ((ud.weaponswitch & 4) ? 2 : 1) : 0;
    else if (entry == &ME_PLAYER_WEAPSWITCH_PICKUP)
    {
        int32_t const playerNum = RedSplit_PlayerSetupPlayer();
        DukePlayer_t const * const ps = g_player[playerNum].ps;
        int32_t const weaponswitch = ps != nullptr ? ps->weaponswitch : ud.weaponswitch;
        return (weaponswitch & 1) ? 1 : 0;
    }
    else if (entry == &ME_SOUND_DUKETALK)
        return ud.config.VoiceToggle & 1;
    else if (entry == &ME_NETOPTIONS_MONSTERS)
        return (ud.m_monsters_off ? g_skillCnt : ud.m_player_skill);

    return currentValue;
}

static int32_t Menu_SyncEntryOptionCurrentOption(MenuEntry_t *entry, MenuOption_t *object)
{
    if (object == nullptr || object->options == nullptr || object->options->numOptions <= 0)
        return -1;

    int32_t const source = object->data == nullptr
        ? Menu_EntryOptionSource(entry, object->currentOption)
        : *((int32_t *)object->data);

    int32_t currentOption = Menu_FindOptionBinarySearch(object, source, 0, object->options->numOptions - 1);
    // An unsorted list (DukeMatch/Survival levels: the campaign maps come after Noctis) is looked through.
    if (currentOption < 0 && object->options->optionValues != NULL)
    {
        for (int32_t i = 0; i < object->options->numOptions; ++i)
        {
            if (object->options->optionValues[i] == source)
            {
                currentOption = i;
                break;
            }
        }
    }
    if (currentOption >= 0)
        object->currentOption = currentOption;

    return currentOption;
}

static void Menu_Verify(int32_t input)
{
    switch (g_currentMenu)
    {
    case MENU_SAVECLEANVERIFY:
        if (input)
        {
            G_DeleteOldSaves();
        }
        break;

    case MENU_RESETPLAYER:
        switch (input)
        {
        default:
            KB_FlushKeyboardQueue();
            KB_ClearKeysDown();
            FX_StopAllSounds();

            if (G_LoadPlayerMaybeMulti(*g_quickload) == 0)
                break;

            // error state, consider as a no instead of yes
            g_quickload->reset();

            fallthrough__;
        case 0:
            if (sprite[g_player[myconnectindex].ps->i].extra <= 0)
            {
                if (G_EnterLevel(MODE_GAME)) G_BackToMenu();
                return;
            }

            Menu_Change(MENU_CLOSE);
            break;
        }
        break;

    case MENU_LOADVERIFY:
        if (input)
        {
            savebrief_t & sv = g_menusaves[M_LOAD.currentEntry].brief;

            if (strcmp(sv.path, g_lastusersave.path) != 0)
            {
                g_freshload = sv;
                g_lastusersave.reset();
                g_lastautosave.reset();
                g_quickload = &g_freshload;
            }
            else
            {
                g_quickload = &g_lastusersave;
            }

            KB_FlushKeyboardQueue();
            KB_ClearKeysDown();

            Menu_Change(MENU_CLOSE);

            G_LoadPlayerMaybeMulti(sv);
        }
        break;

    case MENU_SAVEVERIFY:
        if (input)
        {
            MenuString_t * const object = Menu_GetCurrentSaveStringEntry();
            char saveName[MAXSAVEGAMENAMESTRUCT] = {};

            if (object != nullptr)
            {
                char const * const currentName = object->editfield ? object->editfield : (object->variable ? object->variable : "");
                Bstrncpyz(saveName, currentName, sizeof(saveName));
                object->editfield = nullptr;
            }

            Menu_StopTextInput();
            if (Menu_SaveCurrentEntry(saveName) <= 0)
                Menu_RefreshSaveMenuAfterSave();
        }
        else
        {
            save_xxh = 0;

            if (MenuString_t * const object = Menu_GetCurrentSaveStringEntry())
                object->editfield = nullptr;

            Menu_StopTextInput();
        }
        break;

    case MENU_LOADDELVERIFY:
        if (input)
        {
            G_DeleteSave(g_menusaves[M_LOAD.currentEntry].brief);
            Menu_LoadReadHeaders();
            M_LOAD.currentEntry = clamp(M_LOAD.currentEntry, 0, (int32_t)g_nummenusaves-1);
        }
        break;
    case MENU_SAVEDELVERIFY:
        if (input)
        {
            G_DeleteSave(g_menusaves[M_SAVE.currentEntry-1].brief);
            Menu_SaveReadHeaders();
            M_SAVE.currentEntry = clamp(M_SAVE.currentEntry, 0, (int32_t)g_nummenusaves);
        }
        break;

    case MENU_LEVELREPLAYVERIFY:
        if (input)
            Menu_StartReplayLevel();
        break;

    case MENU_COLCORRRESETVERIFY:
        if (input)
        {
            g_videoGamma = DEFAULT_GAMMA;
            g_videoContrast = DEFAULT_CONTRAST;
            g_videoSaturation = DEFAULT_SATURATION;
            ud.brightness = 0;
            r_ambientlight = r_ambientlightrecip = 1.f;
            videoSetPalette(ud.brightness>>2,g_player[myconnectindex].ps->palette,0);
            Menu_SettingsChanged();
        }
        break;

    case MENU_JOYDEFAULTVERIFY:
        if (input)
        {
            Menu_SettingsChanged();
            if (REALITY)
            {
                int32_t const playerNum = RedSplit_ControllerSetupPlayer();
                g_redSplitLookSensitivityX[playerNum] = 5;
                g_redSplitLookSensitivityY[playerNum] = 3;
                g_redSplitInvertAim[playerNum] = 0;
                g_redSplitViewCentering[playerNum] = 0;
                RedSplit_SyncControllerSetupMenuData();
                CONFIG_WriteRedSplitPlayerOptions(playerNum, RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_X)
                    | RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_Y) | RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_INVERT_AIM)
                    | RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_VIEW_CENTERING));
            }
            else
                CONFIG_SetGameControllerDefaults();
        }
        break;

    case MENU_QUIT:
    case MENU_QUIT_INGAME:
        if (input)
            G_GameQuit();
        else
            g_quitDeadline = 0;
        break;

    case MENU_QUITTOTITLE:
        if (input)
        {
            if (REALITY)
            {
                // The same as END GAME without the question: Survival ends and its options
                // (no map enemies, items that come back) are dropped, back to Survival Options
                // with the same players (any other game: the title, one player).
                Menu_EndGameToTitle();
                break;
            }

            g_player[myconnectindex].ps->gm = MODE_DEMO;
            if (ud.recstat == 1)
                G_CloseDemoWrite();
            artClearMapArt();
            if (Survival_LevelEnded())  // End Game also ends Survival
                RedSplit_ResetCampaignOptions();
        }
        break;

    case MENU_NETWAITVOTES:
        if (!input)
            Net_SendMapVoteCancel(0);
        break;

    default:
        break;
    }
}

static int Menu_CheatStringMatch(char const * input, char const * cheat)
{
    while (*cheat || *input)
    {
        if (*cheat != *input)
        {
            if (!(*cheat == '#' && Bisdigit(*input)))
                return 0;
        }

        ++cheat;
        ++input;
    }

    return 1;
}

static void Menu_TextFormSubmit(char *input)
{
    switch (g_currentMenu)
    {
    case MENU_ADULTPASSWORD:
        if (Bstrlen(input) && (ud.pwlockout[0] == 0 || ud.lockout == 0))
            Bstrcpy(&ud.pwlockout[0], input);
        else if (Bstrcmp(input, &ud.pwlockout[0]) == 0)
        {
            for (int x=0; x<g_animWallCnt; x++)
                if ((unsigned) animwall[x].wallnum < (unsigned)numwalls && wall[animwall[x].wallnum].picnum != W_SCREENBREAK &&
                        wall[animwall[x].wallnum].picnum != W_SCREENBREAK+1 &&
                        wall[animwall[x].wallnum].picnum != W_SCREENBREAK+2)
                    if (wall[animwall[x].wallnum].extra >= 0)
                        wall[animwall[x].wallnum].picnum = wall[animwall[x].wallnum].extra;
            ud.lockout = 0;
        }

        Menu_SettingsChanged();
        S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
        Menu_Change(MENU_GAMESETUP);
        break;

    case MENU_CHEATENTRY:
    {
        const size_t inputlength = Bstrlen(input);
        Bstrcpy(tempbuf, input);
        for (size_t i = 0; i < inputlength; i++)
            tempbuf[i] = Btolower(tempbuf[i]);

        int8_t cheatID = -1;

        if (inputlength > 2 && tempbuf[0] == g_keyAsciiTable[CheatKeys[0]] && tempbuf[1] == g_keyAsciiTable[CheatKeys[1]])
        {
            for (int i = 0; i < NUMCHEATS; i++)
                if (Menu_CheatStringMatch(tempbuf+2, CheatStrings[i]))
                {
                    cheatID = i;
                    break;
                }
        }

        switch (cheatID)
        {
            case -1:
                S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                break;
            case CHEAT_SCOTTY:
            {
                char const * const numberpos = Bstrchr(CheatStrings[CHEAT_SCOTTY], '#');
                if (numberpos == NULL)
                {
                    S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                    break;
                }

                Menu_Cheat_Warp(input + (numberpos - CheatStrings[CHEAT_SCOTTY]) + 2);
                if (g_player[myconnectindex].ps->gm&MODE_MENU)
                    S_PlaySound(DUKE_GET);
                break;
            }
            case CHEAT_SKILL:
            {
                char const * const numberpos = Bstrchr(CheatStrings[CHEAT_SKILL], '#');
                if (numberpos == NULL)
                {
                    S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                    break;
                }

                Menu_Cheat_Skill(input + (numberpos - CheatStrings[CHEAT_SKILL]) + 2);
                if (g_player[myconnectindex].ps->gm&MODE_MENU)
                    S_PlaySound(DUKE_GET);
                break;
            }
            default:
                Menu_DoCheat(cheatID);
                S_PlaySound(DUKE_GET);
                break;
        }

        if (cheatID >= 0)
            cl_cheatmask |= CheatFunctionFlags[cheatID];

        if (((cl_cheatmask & (1<<CHEATFUNC_QUOTEBETA)) && (cl_cheatmask & (1<<CHEATFUNC_QUOTETODD)) && (cl_cheatmask & (1<<CHEATFUNC_QUOTEALLEN))))
        {
            S_PlaySound(DUKE_GETWEAPON6);
            cl_cheatmask = ~0;
        }

        Menu_Change(MENU_CHEATS);
        break;
    }

    case MENU_CHEAT_WARP:
        if (Menu_Cheat_Warp(input))
            S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
        Menu_Change(MENU_CHEATS);
        break;

    case MENU_CHEAT_SKILL:
        if (Menu_Cheat_Skill(input))
            S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
        Menu_Change(MENU_CHEATS);
        break;

    default:
        break;
    }
}

void klistbookends(BUILDVFS_FIND_REC *start)
{
    auto end = start;

    if (!start)
        return;

    while (start->prev)
        start = start->prev;

    while (end->next)
        end = end->next;

    int i = 0;

    for (auto n = start; n; n = n->next)
    {
        n->type = i; // overload this...
        n->usera = start;
        n->userb = end;
        i++;
    }
}

static void Menu_FileSelectInit(MenuFileSelect_t *object)
{
    fnlist_clearnames(&object->fnlist);

    if (object->destination[0] == 0)
    {
        BDIR * usermaps = Bopendir(object->startdir);
        if (usermaps)
        {
            Bclosedir(usermaps);
            Bstrcpy(object->destination, object->startdir);
        }
        else
            Bstrcpy(object->destination, "./");
    }
    Bcorrectfilename(object->destination, 1);

    fnlist_getnames(&object->fnlist, object->destination, object->pattern, 0, 0);
    object->findhigh[0] = object->fnlist.finddirs;
    object->findhigh[1] = object->fnlist.findfiles;

    for (int i = 0; i < 2; ++i)
    {
        object->scrollPos[i] = 0;
        klistbookends(object->findhigh[i]);
    }

    object->currentList = 0;
    if (object->findhigh[1])
        object->currentList = 1;

    KB_FlushKeyboardQueue();
}

static void Menu_FileSelect(int32_t input)
{
    switch (g_currentMenu)
    {
    case MENU_NETUSERMAP:
        if ((g_netServer || ud.multimode > 1))
            Net_SendUserMapName();
        fallthrough__;
    case MENU_USERMAP:
        if (input)
        {
            ud.m_volume_number = 0;
            ud.m_level_number = 7;

            if (g_skillCnt > 0)
                Menu_AnimateChange(MENU_SKILL, MA_Advance);
            else
                Menu_StartGameWithoutSkill();
        }
        break;
    case MENU_SOUND_SF2:
        Menu_AnimateChange(MENU_SOUND_DEVSETUP, MA_Advance);
        break;
    default:
        break;
    }
}





static Menu_t* Menu_BinarySearch(MenuID_t query, uint16_t searchstart, uint16_t searchend)
{
    const uint16_t thissearch = (searchstart + searchend) / 2;
    const MenuID_t difference = query - Menus[thissearch].menuID;

    if (difference == 0)
        return &Menus[thissearch];
    else if (searchstart == searchend)
        return NULL;
    else if (difference > 0)
    {
        if (thissearch == searchend)
            return NULL;
        searchstart = thissearch + 1;
    }
    else if (difference < 0)
    {
        if (thissearch == searchstart)
            return NULL;
        searchend = thissearch - 1;
    }

    return Menu_BinarySearch(query, searchstart, searchend);
}

static Menu_t* Menu_Find(MenuID_t query)
{
    if ((unsigned) query > (unsigned) Menus[numMenus-1].menuID)
        return NULL;

    return Menu_BinarySearch(query, 0, numMenus-1);
}

static Menu_t* Menu_FindFiltered(MenuID_t query)
{
    if ((g_player[myconnectindex].ps->gm&MODE_GAME) && query == MENU_MAIN)
        query = MENU_MAIN_INGAME;

    return Menu_Find(query);
}

MenuAnimation_t m_animation;
#if !defined EDUKE32_TOUCH_DEVICES
static int32_t m_redSplitMouseHoverRefreshTicks;
static int32_t m_redSplitMouseHasRealActivity;
static int32_t m_redSplitMouseStartupIgnoreUntil;
static int32_t m_redSplitMouseConsumeLogoClick;
static int32_t m_redSplitMouseConsumeLogoClickFrames;
static int32_t m_redSplitMouseInputThisFrame;
#endif

void Menu_SuppressMouseHoverFromGamepad(void)
{
#if !defined EDUKE32_TOUCH_DEVICES
    m_mouselastactivity = -M_MOUSETIMEOUT;
    m_mousewake_watchpoint = 0;
    m_menuchange_watchpoint = 0;
    m_redSplitMouseHoverRefreshTicks = 0;
    m_redSplitMouseHasRealActivity = 0;
    m_redSplitMouseStartupIgnoreUntil = (int32_t)totalclock + RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS;
#endif
}

void Menu_SuppressPauseMenuInputBriefly(int32_t const inputSource)
{
    if (!REALITY)
        return;

    g_redSplitPauseMenuInputSuppressUntil = (int32_t)totalclock + TICRATE;

    if (inputSource >= RN_SPLIT_INPUT_PAD1 && inputSource <= RN_SPLIT_INPUT_PAD5)
        CONTROL_SetUserInputFilter(inputSource - RN_SPLIT_INPUT_PAD1, false);
    else
        CONTROL_SetUserInputFilter(-1, true);

    I_ClearAllInput();
    Menu_SuppressMouseHoverFromGamepad();
}

int32_t Menu_Anim_SinOutRight(MenuAnimation_t *animdata)
{
    return sintable[divscale10((int32_t) totalclock - animdata->start, animdata->length) + 512] - 16384;
}
int32_t Menu_Anim_SinInRight(MenuAnimation_t *animdata)
{
    return sintable[divscale10((int32_t) totalclock - animdata->start, animdata->length) + 512] + 16384;
}
int32_t Menu_Anim_SinOutLeft(MenuAnimation_t *animdata)
{
    return -sintable[divscale10((int32_t) totalclock - animdata->start, animdata->length) + 512] + 16384;
}
int32_t Menu_Anim_SinInLeft(MenuAnimation_t *animdata)
{
    return -sintable[divscale10((int32_t) totalclock - animdata->start, animdata->length) + 512] - 16384;
}

void Menu_AnimateChange(int32_t cm, MenuAnimationType_t animtype)
{
    switch (animtype)
    {
        case MA_Advance:
        {
            Menu_t * const previousMenu = m_currentMenu;

            if (!Menu_Change(cm))
            {
                m_animation.out    = Menu_Anim_SinOutRight;
                m_animation.in     = Menu_Anim_SinInRight;
                m_animation.start  = (int32_t) totalclock;
                m_animation.length = 30;

                m_animation.previous = previousMenu;
                m_animation.current  = m_currentMenu;
            }

            break;
        }
        case MA_Return:
        {
            Menu_t * const previousMenu = m_currentMenu;

            if (!Menu_Change(cm))
            {
                m_animation.out    = Menu_Anim_SinOutLeft;
                m_animation.in     = Menu_Anim_SinInLeft;
                m_animation.start  = (int32_t) totalclock;
                m_animation.length = 30;

                m_animation.previous = previousMenu;
                m_animation.current  = m_currentMenu;
            }

            break;
        }
        default:
            m_animation.start  = 0;
            m_animation.length = 0;
            Menu_Change(cm);
            break;
    }
}

static void Menu_MaybeSetSelectionToChild(Menu_t * m, MenuID_t id)
{
    if (m->type == Menu)
    {
        auto * menu = (MenuMenu_t *)m->object;

        if (menu->currentEntry < menu->numEntries)
        {
            MenuEntry_t const * currentEntry = menu->entrylist[menu->currentEntry];
            if (currentEntry != NULL && currentEntry->type == Link)
            {
                auto const * link = (MenuLink_t const *)currentEntry->entry;
                if (link->linkID == id)
                     return; // already good to go
            }
        }

        for (int i = 0, i_end = menu->numEntries; i < i_end; ++i)
        {
            MenuEntry_t const * entry = menu->entrylist[i];
            if (entry != NULL && entry->type == Link && !(entry->flags & MEF_Hidden))
            {
                auto const * link = (MenuLink_t const *)entry->entry;
                if (link->linkID == id)
                {
                    menu->currentEntry = i;
                    Menu_AdjustForCurrentEntryAssignmentBlind(menu);
                    break;
                }
            }
        }
    }
}

static void Menu_ReadSaveGameHeaders()
{
    ReadSaveGameHeaders();

    for (int i = 0; i < g_nummenusaves; ++i)
        Menu_RemoveSavePlayerCountSuffix(g_menusaves[i].brief.name);

    int const numloaditems = max<int>(g_nummenusaves, 1), numsaveitems = g_nummenusaves+1;
    ME_LOAD = (MenuEntry_t *)Xrealloc(ME_LOAD, g_nummenusaves * sizeof(MenuEntry_t));
    MEL_LOAD = (MenuEntry_t **)Xrealloc(MEL_LOAD, numloaditems * sizeof(MenuEntry_t *));
    MEO_SAVE = (MenuString_t *)Xrealloc(MEO_SAVE, g_nummenusaves * sizeof(MenuString_t));
    ME_SAVE = (MenuEntry_t *)Xrealloc(ME_SAVE, g_nummenusaves * sizeof(MenuEntry_t));
    MEL_SAVE = (MenuEntry_t **)Xrealloc(MEL_SAVE, numsaveitems * sizeof(MenuEntry_t *));

    MEL_SAVE[0] = &ME_SAVE_NEW;
    ME_SAVE_NEW.name = s_NewSaveGame;
    for (int i = 0; i < g_nummenusaves; ++i)
    {
        MEL_LOAD[i] = &ME_LOAD[i];
        MEL_SAVE[i+1] = &ME_SAVE[i];
        ME_LOAD[i] = ME_LOAD_TEMPLATE;
        ME_SAVE[i] = ME_SAVE_TEMPLATE;
        ME_SAVE[i].entry = &MEO_SAVE[i];
        MEO_SAVE[i] = MEO_SAVE_TEMPLATE;

        ME_LOAD[i].name = g_menusaves[i].brief.name;
        MEO_SAVE[i].variable = g_menusaves[i].brief.name;
    }

    if (g_nummenusaves == 0)
        MEL_LOAD[0] = &ME_LOAD_EMPTY;

    M_LOAD.entrylist = MEL_LOAD;
    M_LOAD.numEntries = numloaditems;
    M_SAVE.entrylist = MEL_SAVE;
    M_SAVE.numEntries = numsaveitems;

    // lexicographical sorting?
}

static void Menu_ResetUnsafePauseSelection(MenuMenu_t * const menu);

static void Menu_CheckHiddenSelection(Menu_t* m)
{
    auto const menu = (MenuMenu_t *)m->object;
    if (menu->numEntries <= 0)
        G_GameExit("Menu_CheckHiddenSelection: menu has no entries!");
    if (menu->currentEntry < 0 || menu->currentEntry >= menu->numEntries)
        menu->currentEntry = 0;
    auto const orig = menu->currentEntry;
    int32_t moved = 0;

    // When the selected entry gets hidden, the pause menu looks for the next entry down (from a
    // hidden LEVELS that is NEW GAME, never QUIT); every other menu looks up, as it always did.
    // It never stops on a DISCONNECT row: pressing again must not disconnect a player.
    int32_t const step = m->menuID == MENU_MAIN_INGAME ? 1 : -1;

    while (!menu->entrylist[menu->currentEntry] ||
        (((MenuEntry_t*) menu->entrylist[menu->currentEntry])->flags & MEF_Hidden) ||
        ((MenuEntry_t*) menu->entrylist[menu->currentEntry])->type == Spacer ||
        (moved && RedSplit_IsPlayerInputDisconnectRow(menu->entrylist[menu->currentEntry])))
    {
        menu->currentEntry += step;
        if (menu->currentEntry >= menu->numEntries)
            menu->currentEntry = 0;
        else if (menu->currentEntry < 0)
            menu->currentEntry = menu->numEntries - 1;
        moved = 1;
        if (menu->currentEntry == orig)
            G_GameExit("Menu_CheckHiddenSelection: menu has no entries!");
    }

    // A pause menu never opens on QUIT (or on a greyed out entry) because of a hidden entry.
    if (moved && REALITY && m->menuID == MENU_MAIN_INGAME)
        Menu_ResetUnsafePauseSelection(menu);
}

static int32_t Menu_IsUnsafeInitialPauseEntry(MenuEntry_t const * const entry)
{
    return entry == &ME_MAIN_QUITTOTITLE || entry == &ME_MAIN_QUITGAME || entry == &ME_MAIN_QUIT;
}

static void Menu_ResetUnsafePauseSelection(MenuMenu_t * const menu)
{
    if (menu == nullptr || menu->currentEntry < 0 || menu->currentEntry >= menu->numEntries)
        return;

    MenuEntry_t const * const current = menu->entrylist[menu->currentEntry];
    if (current != nullptr && !Menu_IsUnsafeInitialPauseEntry(current) && !(current->flags & (MEF_Hidden | MEF_Disabled)))
        return;

    for (int32_t i = 0; i < menu->numEntries; ++i)
    {
        MenuEntry_t * const entry = menu->entrylist[i];
        if (entry == nullptr || (entry->flags & (MEF_Hidden | MEF_Disabled)) || entry->type == Spacer || Menu_IsUnsafeInitialPauseEntry(entry))
            continue;

        menu->currentEntry = i;
        Menu_AdjustForCurrentEntryAssignmentBlind(menu);
        return;
    }
}

static void Menu_AboutToStartDisplaying(Menu_t * m)
{
    switch (m->menuID)
    {
    case MENU_SURVIVALSETUP:
        // Opened from a running game (New Game in the pause menu): the players playing now.
        if (REALITY && (g_player[myconnectindex].ps->gm & MODE_GAME))
            g_survivalPendingPlayers = RedSplit_MenuCurrentPlayerCount() - 1;
        g_survivalPendingLevel = Menu_ValidateSurvivalLevel(g_survivalPendingLevel);
        break;

    case MENU_MAIN:
        if (DEER)
            Menu_DHLeaonardHeadReset();
        break;

    case MENU_MAIN_INGAME:
        if (REALITY && m->type == Menu)
        {
            Menu_Pre(MENU_MAIN_INGAME);
            auto const menu = (MenuMenu_t *)m->object;
            if (menu->currentEntry < 0 || menu->currentEntry >= menu->numEntries)
                menu->currentEntry = 0;
            Menu_ResetUnsafePauseSelection(menu);
        }

        if (DEER)
        {
            if (ud.level_number < 4)
                ME_MAIN_QUITTOTITLE.name = "Leave Area";
            else
                ME_MAIN_QUITTOTITLE.name = "Leave Range";
        }
        break;

    case MENU_LOAD:
        Menu_LoadReadHeaders();

        if (g_quickload && g_quickload->isValid())
        {
            for (int i = 0; i < g_nummenusaves; ++i)
            {
                if (strcmp(g_menusaves[i].brief.path, g_quickload->path) == 0)
                {
                    M_LOAD.currentEntry = i;
                    Menu_AdjustForCurrentEntryAssignmentBlind(&M_LOAD);
                    break;
                }
            }
        }
        break;

    case MENU_SAVE:
        if (g_previousMenu == MENU_SAVEVERIFY || g_previousMenu == MENU_SAVEDELVERIFY)
            break;

        Menu_SaveReadHeaders();
        g_savePreviewEntry = -2;
        g_savePreviewPath[0] = '\0';

        if (g_lastusersave.isValid())
        {
            for (int i = 0; i < g_nummenusaves; ++i)
            {
                if (strcmp(g_menusaves[i].brief.path, g_lastusersave.path) == 0)
                {
                    M_SAVE.currentEntry = i+1;
                    Menu_AdjustForCurrentEntryAssignmentBlind(&M_SAVE);
                    break;
                }
            }
        }

        if (g_player[myconnectindex].ps->gm&MODE_GAME)
        {
            G_CaptureSaveShot(65536);
        }
        break;

    case MENU_LEVELREPLAY:
        Menu_PopulateReplayLevelMenu();
        break;

    case MENU_JOYSTICKSETUP:
        RedSplit_SyncControllerSetupMenuData();
        break;

    case MENU_JOYSTICKAXES:
    case MENU_JOYSTICKBTNS:
        Menu_PopulateJoystick();
        break;
    case MENU_VIDEOSETUP:
        newresolution = -1;
        newrendermode = videoGetRenderMode();
        newfullscreen = fullscreen;
        newvsync = vsync;
        newborderless = r_borderless;
        break;

    case MENU_SOUND:
    case MENU_SOUND_SF2:
        Bstrcpy(sf2bankfile, SF2_BankFile);
        break;

    case MENU_SOUND_DEVSETUP:
        // enter in file selector = MENU_SOUND_SF2, esc in file selector = MENU_SOUND_DEVSETUP
        if (m_previousMenu->menuID == MENU_SOUND_DEVSETUP && !sf2bankfile[0])
            Bstrcpy(sf2bankfile, SF2_BankFile);
        ME_SOUND_SF2.name = (!sf2bankfile[0]) ? "Select sound bank..." : sf2bankfile;
        if (m_previousMenu->menuID == MENU_SOUND_SF2 && sf2bankfile[0])
        {
            // vomit copied from CONFIG_GetMapEntryName()
            char *p = Bstrrchr(sf2bankfile, '/');
            if (!p) p = Bstrrchr(sf2bankfile,  '\\');
            if (p == sf2bankfile) { Bmemmove(sf2bankfile, p+1, Bstrlen(p)); }
        }
        else if (m_previousMenu->menuID == MENU_SOUND)
            Menu_RefreshSoundProperties();
        break;

    default:
        break;
    }

    switch (m->type)
    {
    case TextForm:
        typebuf[0] = 0;
        ((MenuTextForm_t*)m->object)->input = typebuf;
        break;
    case FileSelect:
        Menu_FileSelectInit((MenuFileSelect_t*)m->object);
        break;
    case CdPlayer:
    {
        auto *menu = (MenuMenu_t*)m->object;
        menu->currentEntry = g_cdTrack-2;
        // MenuEntry_t* currentry = menu->entrylist[menu->currentEntry];

        if (menu->currentEntry < 0 || menu->currentEntry >= menu->numEntries)
            menu->currentEntry = 0;

        Menu_EntryFocus(/*currentry*/);
        break;
    }
    case Menu:
    {
        auto *menu = (MenuMenu_t*)m->object;
        // MenuEntry_t* currentry = menu->entrylist[menu->currentEntry];

        // need this for MENU_SKILL
        if (menu->currentEntry >= menu->numEntries)
            menu->currentEntry = 0;

        Menu_CheckHiddenSelection(m);

        Menu_EntryFocus(/*currentry*/);
        break;
    }
    default:
        break;
    }
}

static void Menu_ChangingTo(Menu_t * m)
{
#ifdef __ANDROID__
    if (m->menuID == MENU_TOUCHBUTTONS)
        AndroidToggleButtonEditor();
#endif

    switch (m->type)
    {
    case TextForm:
        Menu_StartTextInput();
        break;
    default:
        break;
    }
}

int Menu_Change(MenuID_t cm)
{
    Menu_t * beginMenu = m_currentMenu;

    if (cm != MENU_PLAYER && cm != MENU_MACROS)
        RedSplit_LeavePlayerSetup();

    if (cm == MENU_PREVIOUS)
    {
        m_currentMenu = m_previousMenu;
        g_currentMenu = g_previousMenu;
    }
    else if (cm == MENU_CLOSE)
        Menu_Close(myconnectindex);
    else if (cm >= 0)
    {
        Menu_t * search = Menu_FindFiltered(cm);

        if (search == NULL)
            return 0; // intentional, so that users don't use any random value as "don't change"

        // security
        if (search->type == Verify &&
            search->parentID != MENU_PREVIOUS &&
            search->parentID != MENU_CLOSE &&
            search->parentID != g_currentMenu)
            return 1;

        m_previousMenu = m_currentMenu;
        g_previousMenu = g_currentMenu;
        m_currentMenu = search;
        g_currentMenu = search->menuID;
    }
    else
        return 1;

    Menu_MaybeSetSelectionToChild(m_currentMenu, beginMenu->menuID);
    Menu_AboutToStartDisplaying(m_currentMenu);
    Menu_ChangingTo(m_currentMenu);

#if !defined EDUKE32_TOUCH_DEVICES
    int32_t const mouseWasActive = (MOUSEACTIVECONDITION && m_redSplitMouseHasRealActivity) || m_redSplitMouseInputThisFrame;
    m_menuchange_watchpoint = 2;
    if (mouseWasActive)
    {
        m_mouselastactivity = (int32_t)totalclock;
        m_redSplitMouseHasRealActivity = 1;
        m_redSplitMouseHoverRefreshTicks = 35;
    }
    else
    {
        m_mouselastactivity = -M_MOUSETIMEOUT;
        m_redSplitMouseHoverRefreshTicks = 0;
        m_redSplitMouseHasRealActivity = 0;
        m_redSplitMouseStartupIgnoreUntil = (int32_t)totalclock + RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS;
    }
#endif

    return 0;
}










// A Survival game ended (its results screen, or END GAME): Survival Options come back, set as
// for that game, with the players it ended with. PLAY AGAIN on the results screen: that game
// starts again from there (Menu_SurvivalPlayAgain).
void Menu_SurvivalEnded(int32_t const level, int32_t const difficulty, int32_t const playAgain)
{
    if (!REALITY)
        return;
    g_survivalPendingPlayers = RedSplit_MenuCurrentPlayerCount() - 1;
    g_survivalPendingLevel = level;
    g_survivalPendingDifficulty = difficulty;
    g_survivalBackToSetup = 1;
    g_survivalPlayAgain = playAgain;
}

// MAIN_LOOP_RESTART after PLAY AGAIN: the same game starts as START in Survival Options would
// start it, without the menus in between.
int32_t Menu_SurvivalPlayAgain(void)
{
    if (!g_survivalBackToSetup || !g_survivalPlayAgain)
        return 0;
    g_survivalBackToSetup = g_survivalPlayAgain = 0;
    Menu_StartSurvivalGame();
    return 1;
}

int32_t Menu_SurvivalSetupPending(void)
{
    return g_survivalBackToSetup;
}

// MAIN_LOOP_RESTART, once the game is back in its menus: Survival Options (Back: New Game, then
// the main menu), the cursor on START.
void Menu_OpenSurvivalSetupAfterGame(void)
{
    if (!g_survivalBackToSetup)
        return;
    g_survivalBackToSetup = 0;

    for (int32_t i = 0; i < M_NEWGAMEMODE.numEntries; ++i)
        if (M_NEWGAMEMODE.entrylist[i] == &ME_NEWGAMEMODE_SURVIVAL)
            M_NEWGAMEMODE.currentEntry = i;
    Menu_Change(MENU_SURVIVALSETUP);
    for (int32_t i = 0; i < M_SURVIVALSETUP.numEntries; ++i)
        if (M_SURVIVALSETUP.entrylist[i] == &ME_SURVIVAL_START)
            M_SURVIVALSETUP.currentEntry = i;
    g_survivalSetupGuardUntil = (int32_t)totalclock + TICRATE;

    OSD_Printf("SV: Survival Options: %d player(s), level %d, difficulty %d\n", g_survivalPendingPlayers + 1,
               g_survivalPendingLevel, g_survivalPendingDifficulty);
}

int G_CheckPlayerColor(int color)
{
    for (int i : MEOSV_PLAYER_COLOR)
        if (i == color)
            return color;

    return -1;
}


int32_t Menu_DetermineSpecialState(MenuEntry_t *entry)
{
    if (entry == NULL)
        return 0;

    if (entry->type == String)
    {
        if (((MenuString_t*)entry->entry)->editfield)
            return 1;
    }
    else if (entry->type == Option)
    {
        if (((MenuOption_t*)entry->entry)->options->currentEntry >= 0)
            return 2;
    }
    else if (entry->type == Custom2Col)
    {
        if (((MenuCustom2Col_t*)entry->entry)->screenOpen)
            return 2;
    }

    return 0;
}

int32_t Menu_IsTextInput(Menu_t *cm)
{
    switch (m_currentMenu->type)
    {
        case Verify:
        case TextForm:
        case FileSelect:
        case Message:
            return 1;
            break;
        case Panel:
        case CdPlayer:
            return 0;
            break;
        case Menu:
        {
            auto *menu  = (MenuMenu_t *)cm->object;
            auto *entry = menu->entrylist[menu->currentEntry];
            return Menu_DetermineSpecialState(entry);
        }
            break;
    }

    return 0;
}

static inline int32_t Menu_BlackTranslucentBackgroundOK(MenuID_t cm)
{
    switch (cm)
    {
        case MENU_COLCORR:
        case MENU_COLCORR_INGAME:
            return 0;
            break;
        default:
            return 1;
            break;
    }

    return 1;
}

static inline int32_t Menu_UpdateScreenOK(MenuID_t cm)
{
    switch (cm)
    {
        case MENU_LOAD:
        case MENU_SAVE:
        case MENU_LOADVERIFY:
        case MENU_LOADDELVERIFY:
        case MENU_SAVEVERIFY:
        case MENU_SAVEDELVERIFY:
            return 0;
            break;
        default:
            return 1;
            break;
    }

    return 1;
}


/*
    Code below this point is entirely general,
    so if you want to change or add a menu,
    chances are you should scroll up.
*/

int32_t m_mouselastactivity = -M_MOUSETIMEOUT;
#if !defined EDUKE32_TOUCH_DEVICES
int32_t m_mousewake_watchpoint, m_menuchange_watchpoint;
#endif
int32_t m_mousecaught;
static vec2_t m_prevmousepos, m_mousepos, m_mousedownpos;
static int32_t m_mousepos_initialized;

static int32_t Menu_ReplayLevelArrowMouse(int32_t const centerX, int32_t const centerY)
{
    int32_t const buttonW = 36<<16;
    int32_t const buttonH = 40<<16;
    int32_t const buttonX = centerX - (buttonW >> 1);
    int32_t const buttonY = centerY - (26<<16);

    return !Menu_MouseOutsideBounds(&m_mousepos, buttonX, buttonY, buttonW, buttonH);
}

static void Menu_SkipRealityStartupLogo(void)
{
    m_menustarttics = totalclock - RED_SPLIT_REALITY_LOGO_TICS;
    m_logosoundcnt = 2;
    m_mousecaught = 1;
    I_GeneralTriggerClear();
    I_ReturnTriggerClear();
    RedSplit_SuppressGameplayFireBriefly();

#if !defined EDUKE32_TOUCH_DEVICES
    m_mouselastactivity = -M_MOUSETIMEOUT;
    m_mousewake_watchpoint = 0;
    m_menuchange_watchpoint = 0;
    m_redSplitMouseHoverRefreshTicks = 0;
    m_redSplitMouseHasRealActivity = 0;
    m_redSplitMouseStartupIgnoreUntil = (int32_t)totalclock + RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS;
    m_redSplitMouseConsumeLogoClick = 1;
    m_redSplitMouseConsumeLogoClickFrames = 3;
#endif
}

void Menu_Open(uint8_t playerID)
{
    g_player[playerID].ps->gm |= MODE_MENU;

    if (REALITY)
        RedSplit_LatchGlobalMenuPads();

    if (mouseReadAbs(&m_prevmousepos, &g_mouseAbs))
    {
        m_mousepos = m_prevmousepos;
        m_mousedownpos = m_prevmousepos;
        m_mousepos_initialized = 1;
    }
    else
        m_mousepos_initialized = 0;
    m_mouselastactivity = -M_MOUSETIMEOUT;

#if !defined EDUKE32_TOUCH_DEVICES
    m_mousewake_watchpoint = 0;
    m_menuchange_watchpoint = 0;
    m_redSplitMouseHoverRefreshTicks = 0;
    m_redSplitMouseHasRealActivity = 0;
    m_redSplitMouseStartupIgnoreUntil = (int32_t)totalclock + RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS;
#endif

    m_menustarttics = totalclock;
    m_logosoundcnt = 0;

    if (REALITY && g_redSplitSkipNextMenuLogo && !(g_player[playerID].ps->gm & MODE_GAME))
    {
        g_redSplitSkipNextMenuLogo = 0;
        Menu_SkipRealityStartupLogo();
    }

    mouseLockToWindow(0);
}

void Menu_Close(uint8_t playerID)
{
    RedSplit_LeavePlayerSetup();

    if (REALITY)
    {
        g_redSplitPauseMenuInputSuppressUntil = 0;
        CONTROL_ClearUserInputFilter();
        RedSplit_SuppressGameplayFireBriefly();
    }

    if (g_player[playerID].ps->gm & (MODE_GAME|MODE_DEMO))
    {
        // The following lines are here so that you cannot close the menu when no game is running.
        g_player[playerID].ps->gm &= ~MODE_MENU;
        mouseLockToWindow(1);

        if ((!g_netServer && ud.multimode < 2) && ud.recstat != 2)
        {
            ready2send = 1;
            totalclock = ototalclock;
            CAMERACLOCK = (int32_t) totalclock;
            CAMERADIST = 65536;
            m_animation.start = 0;
            m_animation.length = 0;

            // Reset next-viewscreen-redraw counter.
            // XXX: are there any other cases like that in need of handling?
            if (g_curViewscreen >= 0)
                actor[g_curViewscreen].t_data[0] = (int32_t) totalclock;
        }

        walock[TILE_SAVESHOT] = 199;
        G_UpdateScreenArea();

        if (!ud.pause_on)
            S_PauseSounds(false);
    }
}

static int32_t x_widescreen_left(void)
{
    return (320<<15) - scale(240<<15, xdim, ydim);
}

static int32_t xdim_from_320_16(int32_t x)
{
    const int32_t screenwidth = scale(240<<16, xdim, ydim);
    return scale(x + (screenwidth>>1) - (160<<16), xdim, screenwidth);
}
static int32_t ydim_from_200_16(int32_t y)
{
    return scale(y, ydim, 200<<16);
}

static void Menu_BlackRectangle(int32_t x, int32_t y, int32_t width, int32_t height, int32_t orientation)
{
    const int32_t xscale = divscale16(width, tilesiz[0].x<<16), yscale = divscale16(height, tilesiz[0].y<<16);

    rotatesprite_(x, y, max(xscale, yscale), 0, 0, 127, ud.shadow_pal, (orientation&(1|32))|2|8|16, 0, 0, xdim_from_320_16(x), ydim_from_200_16(y), xdim_from_320_16(x + width), ydim_from_200_16(y + height));
}

enum MenuTextFlags_t
{
    MT_Selected = 1<<0,
    MT_Disabled = 1<<1,
    MT_XCenter  = 1<<2,
    MT_XRight   = 1<<3,
    MT_YCenter  = 1<<4,
    MT_Literal  = 1<<5,
    MT_RightSide = 1<<6,
};

static void Menu_GetFmt(const MenuFont_t *font, uint8_t const status, int32_t *s)
{
    if (status & MT_Selected)
        *s = sintable[((int32_t) totalclock<<5)&2047]>>12;
    else
        *s = font->shade_deselected;
    // sum shade values
    if (status & MT_Disabled)
        *s += font->shade_disabled;
}

static vec2_t Menu_Text(int32_t x, int32_t y, const MenuFont_t *font, const char *t, uint8_t status, int32_t ydim_upper, int32_t ydim_lower)
{
    int32_t s, p, ybetween = font->between.y;
    int32_t f = font->textflags | TEXT_RRMENUTEXTHACK;
    if (status & MT_XCenter)
        f |= TEXT_XCENTER;
    if (status & MT_XRight)
        f |= TEXT_XRIGHT;
    if (status & MT_YCenter)
    {
        f |= TEXT_YCENTER | TEXT_YOFFSETZERO;
        ybetween = font->emptychar.y; // <^ the battle against 'Q'
    }
    if (status & MT_Literal)
        f |= TEXT_LITERALESCAPE;

    int32_t z = font->zoom;

    if (status & MT_Disabled)
        p = (status & MT_RightSide) ? font->pal_disabled_right : font->pal_disabled;
    else if (status & MT_Selected)
        p = (status & MT_RightSide) ? font->pal_selected_right : font->pal_selected;
    else
        p = (status & MT_RightSide) ? font->pal_deselected_right : font->pal_deselected;

    Menu_GetFmt(font, status, &s);

    return G_ScreenText(font->tilenum, x, y, z, 0, 0, t, s, p, 2|8|16|ROTATESPRITE_FULL16, 0, font->emptychar.x, font->emptychar.y, font->between.x, ybetween, f, 0, ydim_upper, xdim-1, ydim_lower);
}

#if 0
static vec2_t Menu_TextSize(int32_t x, int32_t y, const MenuFont_t *font, const char *t, uint8_t status)
{
    int32_t f = font->textflags;
    if (status & MT_Literal)
        f |= TEXT_LITERALESCAPE;

    return G_ScreenTextSize(font->tilenum, x, y, font->zoom, 0, t, 2|8|16|ROTATESPRITE_FULL16, font->emptychar.x, font->emptychar.y, font->between.x, font->between.y, f, 0, 0, xdim-1, ydim-1);
}
#endif

static int32_t Menu_FindOptionBinarySearch(MenuOption_t *object, const int32_t query, uint16_t searchstart, uint16_t searchend)
{
    const uint16_t thissearch    = (searchstart + searchend) / 2;
    const bool     isIdentityMap = object->options->optionValues == NULL;
    const int32_t  destination   = isIdentityMap ? (int32_t)thissearch : object->options->optionValues[thissearch];
    const int32_t  difference    = query - destination;

    Bassert(!isIdentityMap || query >= 0);

    if (difference == 0)
        return thissearch;
    else if (searchstart == searchend)
        return -1;
    else if (difference > 0)
    {
        if (thissearch == searchend)
            return -1;
        searchstart = thissearch + 1;
    }
    else if (difference < 0)
    {
        if (thissearch == searchstart)
            return -1;
        searchend = thissearch - 1;
    }

    return Menu_FindOptionBinarySearch(object, query, searchstart, searchend);
}

static int32_t Menu_MouseOutsideBounds(vec2_t const * const pos, const int32_t x, const int32_t y, const int32_t width, const int32_t height)
{
    return pos->x < x || pos->x >= x + width || pos->y < y || pos->y >= y + height;
}

static void Menu_RunScrollbar(Menu_t *cm, MenuMenuFormat_t const * const format, const int32_t totalextent, int32_t * const scrollPos, const int32_t rightedge, const vec2_t origin)
{
    if (totalextent > klabs(format->bottomcutoff))
    {
        int32_t scrollTile = (ud.menu_scrollbartilenum >= 0) ? ud.menu_scrollbartilenum : -1;
        int32_t scrollTileTop = (ud.menu_scrollbartilenum >= 0) ? ud.menu_scrollbartilenum + 1 : -1;
        int32_t scrollTileBottom = (ud.menu_scrollbartilenum >= 0) ? ud.menu_scrollbartilenum + 2 : -1;
        int32_t scrollTileCursor = (ud.menu_scrollbartilenum >= 0) ? ud.menu_scrollbartilenum + 3 : SELECTDIR;

        const int32_t scrollwidth = (scrollTile >= 0) ? tilesiz[scrollTile].x*ud.menu_scrollbarz : tilesiz[scrollTileCursor].x*ud.menu_scrollcursorz;
        const int32_t scrollx = origin.x + rightedge - scrollwidth, scrolly = origin.y + format->pos.y;
        const int32_t scrollheight = klabs(format->bottomcutoff) - format->pos.y;
        int32_t scrollregionstart = scrolly;
        int32_t scrollregionend = scrolly + scrollheight;
        if (ud.menu_scrollbartilenum >= 0)
        {
            scrollregionstart += tilesiz[scrollTileTop].y*ud.menu_scrollbarz;
            scrollregionend -= tilesiz[scrollTileBottom].y*ud.menu_scrollbarz;
        }
        const int32_t scrollregionheight = scrollregionend - scrollregionstart - (tilesiz[scrollTileCursor].y*ud.menu_scrollcursorz);
        const int32_t scrollPosMax = totalextent - klabs(format->bottomcutoff);

        if (scrollTile >= 0)
        {
            // draw the scrollbar (minus the top tile) twice to fill the gaps between tiles
            if (tilesiz[scrollTile].y > 0)
            {
                for (int32_t y = scrollregionstart + ((tilesiz[scrollTileTop].y == 0)*tilesiz[scrollTile].y*ud.menu_scrollbarz); y < scrollregionend; y += tilesiz[scrollTile].y*ud.menu_scrollbarz)
                    rotatesprite(scrollx, y - (ud.menu_scrollbarz>>1), ud.menu_scrollbarz, 0, scrollTile, 0, 0, 26, 0, 0, xdim-1, mulscale16(scrollregionend, ydim*200)-1);
            }
            rotatesprite_fs(scrollx, scrollregionend - (ud.menu_scrollbarz>>1), ud.menu_scrollbarz, 0, scrollTileBottom, 0, 0, 26);

            if (tilesiz[scrollTile].y > 0)
            {
                for (int32_t y = scrollregionstart; y < scrollregionend; y += tilesiz[scrollTile].y*ud.menu_scrollbarz)
                    rotatesprite(scrollx, y, ud.menu_scrollbarz, 0, scrollTile, 0, 0, 26, 0, 0, xdim-1, mulscale16(scrollregionend, ydim*200)-1);
            }
            rotatesprite_fs(scrollx, scrolly, ud.menu_scrollbarz, 0, scrollTileTop, 0, 0, 26);
            rotatesprite_fs(scrollx, scrollregionend, ud.menu_scrollbarz, 0, scrollTileBottom, 0, 0, 26);
        }
        else
            Menu_BlackRectangle(scrollx, scrolly, scrollwidth, scrollheight, 1|32);

        rotatesprite_fs(scrollx + (scrollwidth>>1) - ((tilesiz[scrollTileCursor].x*ud.menu_scrollcursorz)>>1), scrollregionstart + scale(scrollregionheight, *scrollPos, scrollPosMax), ud.menu_scrollcursorz, 0, scrollTileCursor, 0, 0, 26);

        if (cm == m_currentMenu && !m_mousecaught && MOUSEACTIVECONDITIONAL(g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD))
        {
            const int32_t scrolltilehalfheight = (tilesiz[scrollTileCursor].y*ud.menu_scrollcursorz)>>1;
            const int32_t scrollregiony = scrollregionstart + scrolltilehalfheight;

            // region between the y-midline of the arrow at the extremes scrolls proportionally
            if (!Menu_MouseOutsideBounds(&m_mousepos, scrollx, scrollregiony, scrollwidth, scrollregionheight))
            {
                *scrollPos = scale(m_mousepos.y - scrollregiony, scrollPosMax, scrollregionheight);

                m_mousecaught = 1;
            }
            // region outside the y-midlines clamps to the extremes
            else if (!Menu_MouseOutsideBounds(&m_mousepos, scrollx, scrolly, scrollwidth, scrollheight))
            {
                if (m_mousepos.y > scrolly + scrollheight/2)
                    *scrollPos = scrollPosMax;
                else
                    *scrollPos = 0;

                m_mousecaught = 1;
            }
        }
    }
}

#ifdef REDNUKEM_DESKTOP_WIN32
static void Menu_PostDraw(MenuID_t cm, const vec2_t origin)
{
    if (cm != MENU_GAMESETUP)
        return;

    Menu_UpdateRednukemUpdateCheck();

    char text[128];
    char const *statusText = g_redUpdateStatus;

    if (statusText[0] == '\0')
    {
        Bsnprintf(text, sizeof(text), "Version %s build %d", Menu_RednukemDisplayVersion(REDNUKEM_SPLITSCREEN_VERSION), REDNUKEM_SPLITSCREEN_BUILD);
        statusText = text;
    }

    int32_t const y = origin.y + ME_GAMESETUP_CHECKUPDATES.ybottom + (4 << 16) - M_GAMESETUP.scrollPos;
    creditsminitext(origin.x + (160 << 16), y, statusText, MF_Minifont.pal_selected);
}
#else
static FORCE_INLINE void Menu_PostDraw(MenuID_t, const vec2_t) {}
#endif

#ifdef REDNUKEM_DEVFEEDBACK
// devfeedback.cpp: the version line of a feedback report.
void DevFeedback_GetGameVersion(char *buf, int32_t size)
{
    Bsnprintf(buf, size, "%s build %d", REDNUKEM_SPLITSCREEN_VERSION, REDNUKEM_SPLITSCREEN_BUILD);
}
#endif

typedef enum MenuMovement_t
{
    MM_Up = 1,
    MM_End = 3,
    MM_Down = 4,
    MM_Home = 12,
    MM_Left = 16,
    MM_AllTheWayLeft = 48,
    MM_Right = 64,
    MM_AllTheWayRight = 192,
    MM_Swap = 80,
} MenuMovement_t;

static MenuEntry_t *Menu_RunInput_Menu_MovementVerify(MenuMenu_t *menu);
static MenuEntry_t *Menu_RunInput_Menu_Movement(MenuMenu_t *menu, MenuMovement_t direction);
static void Menu_RunInput_EntryLink_Activate(MenuEntry_t *entry);
static void Menu_RunInput_EntryOptionList_MovementVerify(MenuOption_t *object);
static void Menu_RunInput_EntryOptionList_Movement(MenuOption_t *object, MenuMovement_t direction);
static int32_t Menu_RunInput_EntryOption_Modify(MenuEntry_t *entry, MenuOption_t *object, int32_t newValueIndex);
static int32_t Menu_RunInput_EntryOption_Movement(MenuEntry_t *entry, MenuOption_t *object, MenuMovement_t direction);
static int32_t Menu_RunInput_EntryOption_Activate(MenuEntry_t *entry, MenuOption_t *object);
static int32_t Menu_RunInput_EntryOptionList_Activate(MenuEntry_t *entry, MenuOption_t *object);
static void Menu_RunInput_EntryCustom2Col_Activate(MenuEntry_t *entry);
static void Menu_RunInput_EntryRangeInt32_MovementVerify(MenuEntry_t *entry, MenuRangeInt32_t *object, int32_t newValue);
static void Menu_RunInput_EntryRangeInt32_MovementArbitrary(MenuEntry_t *entry, MenuRangeInt32_t *object, int32_t newValue);
static void Menu_RunInput_EntryRangeInt32_Movement(MenuEntry_t *entry, MenuRangeInt32_t *object, MenuMovement_t direction);
static void Menu_RunInput_EntryRangeFloat_MovementVerify(MenuEntry_t *entry, MenuRangeFloat_t *object, float newValue);
static void Menu_RunInput_EntryRangeFloat_MovementArbitrary(MenuEntry_t *entry, MenuRangeFloat_t *object, float newValue);
static void Menu_RunInput_EntryRangeFloat_Movement(MenuEntry_t *entry, MenuRangeFloat_t *object, MenuMovement_t direction);
#ifdef MENU_ENABLE_RANGEDOUBLE
static void Menu_RunInput_EntryRangeDouble_MovementVerify(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, double newValue);
static void Menu_RunInput_EntryRangeDouble_MovementArbitrary(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, double newValue);
static void Menu_RunInput_EntryRangeDouble_Movement(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, MenuMovement_t direction);
#endif
static void Menu_RunInput_EntryString_Activate(MenuEntry_t *entry);
static void Menu_RunInput_EntryString_Submit(/*MenuEntry_t *entry, */MenuString_t *object);
static void Menu_RunInput_EntryString_Cancel(/*MenuEntry_t *entry, */MenuString_t *object);
static void Menu_RunInput_FileSelect_MovementVerify(MenuFileSelect_t *object);
static void Menu_RunInput_FileSelect_Movement(MenuFileSelect_t *object, MenuMovement_t direction);
static void Menu_RunInput_FileSelect_Select(MenuFileSelect_t *object);

static int32_t M_RunMenu_Menu(Menu_t *cm, MenuMenu_t *menu, MenuEntry_t *currentry, int32_t state, const vec2_t origin, bool actually_draw)
{
    int32_t totalHeight = 0;

    // RIP MenuGroup_t b. 2014-03-?? d. 2014-11-29
    {
        int32_t e;
        const int32_t y_upper = menu->format->pos.y;
        const int32_t y_lower = klabs(menu->format->bottomcutoff);
        int32_t y = 0;
        int32_t calculatedentryspacing = 0;

        if (menu->format->bottomcutoff < 0)
        {
            int32_t totalheight = 0, numvalidentries = 0;

            for (e = 0; e < menu->numEntries; ++e)
            {
                MenuEntry_t *entry = menu->entrylist[e];

                if (entry == NULL || (entry->flags & MEF_Hidden))
                    continue;

                ++numvalidentries;

                // assumes height == font->get_yline()!
                totalheight += entry->getHeight();
            }

            calculatedentryspacing = (klabs(menu->format->bottomcutoff) - menu->format->pos.y - totalheight) / (numvalidentries > 1 ? numvalidentries - 1 : 1);
        }

        // totalHeight calculating pass
        for (e = 0; e < menu->numEntries; ++e)
        {
            MenuEntry_t *entry = menu->entrylist[e];

            if (entry == NULL || (entry->flags & MEF_Hidden))
                continue;

            int32_t const height = entry->getHeight();

            y += height;
            totalHeight = y;
            y += (!calculatedentryspacing || calculatedentryspacing > entry->getMarginBottom()) ? entry->getMarginBottom() : calculatedentryspacing;
        }
        y = 0;

        int32_t ydim_upper, ydim_lower;
        if (y_upper + totalHeight > y_lower)
        {
            ydim_upper = ydim_from_200_16(origin.y + y_upper);
            ydim_lower = ydim_from_200_16(origin.y + y_lower);
        }
        else
        {
            ydim_upper = 0;
            ydim_lower = ydim-1;
        }

        for (e = 0; e < menu->numEntries; ++e)
        {
            MenuEntry_t *entry = menu->entrylist[e];

            if (entry == NULL || (entry->flags & MEF_Hidden))
                continue;

            int32_t const indent = entry->getIndent();
            int32_t x = menu->format->pos.x;

            uint8_t status = 0;
            if (e == menu->currentEntry)
                status |= MT_Selected;
            if (entry->flags & (MEF_Disabled|MEF_LookDisabled))
                status |= MT_Disabled;
            if (entry->format->width == 0)
                status |= MT_XCenter;

            bool const dodraw = entry->type != Spacer && actually_draw &&
                                0 <= y - menu->scrollPos + entry->font->get_yline() &&
                                y - menu->scrollPos <= klabs(menu->format->bottomcutoff) - menu->format->pos.y;

            int32_t const height = entry->getHeight(); // max(textsize.y, entry->font->get_yline()); // bluefont Q ruins this
            status |= MT_YCenter;
            int32_t const y_internal = origin.y + y_upper + y + (height>>1) - menu->scrollPos;

            vec2_t textsize;
            if (dodraw)
                textsize = Menu_Text(origin.x + x + indent, y_internal, entry->font, entry->name, status, ydim_upper, ydim_lower);

            if (entry->format->width < 0)
                status |= MT_XRight;

            if (dodraw && (status & MT_Selected) && state != 1 && cm->menuID != MENU_LEVELREPLAY
                && entry != &ME_DUKEMATCH_LEVEL && entry != &ME_SURVIVAL_LEVEL)
            {
                if (status & MT_XCenter)
                {
                    Menu_DrawCursorLeft(origin.x + (MENU_MARGIN_CENTER<<16) + entry->font->cursorCenterPosition, y_internal, entry->font->cursorScale);
                    Menu_DrawCursorRight(origin.x + (MENU_MARGIN_CENTER<<16) - entry->font->cursorCenterPosition, y_internal, entry->font->cursorScale);
                }
                else
                    Menu_DrawCursorLeft(origin.x + x + indent - entry->font->cursorLeftPosition, y_internal, entry->font->cursorScale2);
            }

            if (entry->name != nullptr && entry->name[0] != '\0')
                status |= MT_RightSide;

            // need this up here to avoid race conditions
            entry->ybottom = (entry->ytop = y_upper + y) + height;

            if (dodraw)
            {
                const int32_t mousex = origin.x + indent + entry->format->width == 0 ? x - textsize.x/2 : x;
                const int32_t mousey = origin.y + y_upper + y - menu->scrollPos;
                int32_t mousewidth = entry->format->width == 0 ? textsize.x : klabs(entry->format->width);

                if (entry->name)
                    x += klabs(entry->format->width);

                switch (entry->type)
                {
                    case Spacer:
                        break;
                    case Dummy:
                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }
                        }
                        break;
                    case Link:
                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, mousex, mousey, mousewidth, entry->font->get_yline()))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);

                                if (entry->flags & MEF_Disabled)
                                    break;

                                Menu_RunInput_EntryLink_Activate(entry);

                                if (g_player[myconnectindex].ps->gm&MODE_MENU) // for skill selection
                                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                m_mousecaught = 1;
                            }
                        }
                        break;
                    case Option:
                    {
                        auto *object = (MenuOption_t*)entry->entry;
                        int32_t const currentOption = Menu_SyncEntryOptionCurrentOption(entry, object);

                        int32_t optiontextx = origin.x + x;
                        const int32_t optiontexty = origin.y + y_upper + y - menu->scrollPos;

                        const vec2_t optiontextsize = Menu_Text(optiontextx, optiontexty + (height>>1), object->font,
                            currentOption < 0 ? MenuCustom : currentOption < object->options->numOptions ? object->options->optionNames[currentOption] : NULL,
                            status, ydim_upper, ydim_lower);

                        int32_t optionmousex = mousex;
                        int32_t optionmousewidth = mousewidth;

                        if (entry->format->width == 0 && entry->name != nullptr && entry->name[0] == '\0')
                        {
                            optionmousex = optiontextx - (optiontextsize.x>>1);
                            optionmousewidth = optiontextsize.x;
                        }
                        else if (entry->format->width > 0)
                            optionmousewidth += optiontextsize.x;
                        else
                            optiontextx -= optiontextsize.x;

                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, optionmousex, mousey, optionmousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, optionmousex, mousey, optionmousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, optionmousex, mousey, optionmousewidth, entry->font->get_yline()))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);

                                if (entry->flags & MEF_Disabled)
                                    break;

                                Menu_RunInput_EntryOption_Activate(entry, object);

                                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                m_mousecaught = 1;
                            }
                        }

                        break;
                    }
                    case Custom2Col:
                    {
                        auto *object = (MenuCustom2Col_t*)entry->entry;
                        int32_t columnx[2] = { origin.x + x - ((status & MT_XRight) ? object->columnWidth : 0), origin.x + x + ((status & MT_XRight) ? 0 : object->columnWidth) };
                        const int32_t columny = origin.y + y_upper + y - menu->scrollPos;

                        const vec2_t column0textsize = Menu_Text(columnx[0], columny + (height>>1), object->font, object->key[*object->column[0]], menu->currentColumn == 0 ? status : (status & ~MT_Selected), ydim_upper, ydim_lower);
                        const vec2_t column1textsize = Menu_Text(columnx[1], columny + (height>>1), object->font, object->key[*object->column[1]], menu->currentColumn == 1 ? status : (status & ~MT_Selected), ydim_upper, ydim_lower);

                        if (entry->format->width > 0)
                            mousewidth += object->columnWidth + column1textsize.x;
                        else
                        {
                            columnx[0] -= column0textsize.x;
                            columnx[1] -= column0textsize.x;
                        }

                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!Menu_MouseOutsideBounds(&m_mousepos, columnx[1], mousey, column1textsize.x, object->font->get_yline()))
                            {
                                if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, columnx[1], mousey, column1textsize.x, object->font->get_yline())))
                                {
                                    menu->currentColumn = 1;
                                }

                                if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, columnx[1], mousey, column1textsize.x, object->font->get_yline()))
                                {
                                    menu->currentEntry = e;
                                    Menu_RunInput_Menu_MovementVerify(menu);
                                    menu->currentColumn = 1;

                                    if (entry->flags & MEF_Disabled)
                                        break;

                                    Menu_RunInput_EntryCustom2Col_Activate(entry);

                                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                    m_mousecaught = 1;
                                }
                            }
                            else if (!Menu_MouseOutsideBounds(&m_mousepos, columnx[0], mousey, column0textsize.x, object->font->get_yline()))
                            {
                                if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, columnx[0], mousey, column0textsize.x, object->font->get_yline())))
                                {
                                    menu->currentColumn = 0;
                                }

                                if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, columnx[0], mousey, column0textsize.x, object->font->get_yline()))
                                {
                                    menu->currentEntry = e;
                                    Menu_RunInput_Menu_MovementVerify(menu);
                                    menu->currentColumn = 0;

                                    if (entry->flags & MEF_Disabled)
                                        break;

                                    Menu_RunInput_EntryCustom2Col_Activate(entry);

                                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                    m_mousecaught = 1;
                                }
                            }
                        }
                        break;
                    }
                    case RangeInt32:
                    {
                        auto *object = (MenuRangeInt32_t*)entry->entry;

                        int32_t s, p;
                        int32_t z = entry->font->cursorScale3;
                        Menu_GetFmt(object->font, status|MT_RightSide, &s);

                        if (status & MT_Disabled)
                            p = ud.slidebar_paldisabled;
                        else if (status & MT_Selected)
                            p = ud.slidebar_palselected;
                        else
                            p = 0;
                        
                        const int32_t slidebarTile = REALITY ? 3686 : SLIDEBAR;
                        const int32_t slidebarwidth = mulscale16(tilesiz[slidebarTile].x * ud.menu_slidebarz, z);
                        const int32_t slidebarheight = mulscale16(tilesiz[slidebarTile].y * ud.menu_slidebarz, z);

                        if (status & MT_XRight)
                            x -= slidebarwidth;
                        else
                            mousewidth += slidebarwidth;

                        const int32_t slidebarx = origin.x + x;
                        const int32_t slidebary = origin.y + y_upper + y + ((height - slidebarheight)>>1) - menu->scrollPos;

                        rotatesprite_ybounds(slidebarx, slidebary, mulscale16(ud.menu_slidebarz, z), 0, slidebarTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);

                        const int32_t cursorTile = RR ? BIGALPHANUM-9 : slidebarTile+1;
                        const int32_t slideregionwidth = mulscale16((tilesiz[slidebarTile].x * ud.menu_slidebarz) - (ud.menu_slidebarmargin<<1) - (tilesiz[cursorTile].x * ud.menu_slidecursorz), z);
                        const int32_t slidepointx = slidebarx + mulscale16(ud.menu_slidebarmargin, z) + scale(slideregionwidth, *object->variable - object->min, object->max - object->min);
                        const int32_t slidepointy = slidebary + mulscale16(((tilesiz[slidebarTile].y * ud.menu_slidebarz) - (tilesiz[cursorTile].y * ud.menu_slidecursorz))>>1, z);

                        rotatesprite_ybounds(slidepointx, slidepointy, mulscale16(ud.menu_slidecursorz, z), 0, cursorTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);

                        if (object->flags & DisplayTypeMask)
                        {
                            status |= MT_XRight;

                            int32_t onehundredpercent = object->onehundredpercent;
                            if (onehundredpercent == 0)
                                onehundredpercent = object->max;

                            switch (object->flags & DisplayTypeMask)
                            {
                                case DisplayTypeInteger:
                                    Bsprintf(tempbuf, "%d", *object->variable);
                                    break;
                                case DisplayTypePercent:
                                    Bsprintf(tempbuf, "%d%%", roundscale(*object->variable, 100, onehundredpercent));
                                    break;
                                case DisplayTypeNormalizedDecimal:
                                    Bsprintf(tempbuf, "%.2f", (double) *object->variable / (double) onehundredpercent);
                                    break;
                            }

                            Menu_Text(origin.x + x - (4<<16), origin.y + y_upper + y + (height>>1) - menu->scrollPos, object->font, tempbuf, status, ydim_upper, ydim_lower);
                        }

                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!m_mousecaught && (g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD))
                            {
                                const int32_t slidepointhalfwidth = mulscale16((((tilesiz[cursorTile].x)*ud.menu_slidecursorz)>>2) + ud.menu_slidebarmargin, z);
                                const int32_t slideregionx = slidebarx + slidepointhalfwidth;

                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);

                                if (entry->flags & MEF_Disabled)
                                    break;

                                // region between the x-midline of the slidepoint at the extremes slides proportionally
                                if (!Menu_MouseOutsideBounds(&m_mousepos, slideregionx, mousey, slideregionwidth, height))
                                {
                                    Menu_RunInput_EntryRangeInt32_MovementArbitrary(entry, object, roundscale(object->max - object->min, m_mousepos.x - slideregionx, slideregionwidth) + object->min);

                                    m_mousecaught = 1;
                                }
                                // region outside the x-midlines clamps to the extremes
                                else if (!Menu_MouseOutsideBounds(&m_mousepos, slidebarx, mousey, slidebarwidth, height))
                                {
                                    if (m_mousepos.x > slideregionx + slideregionwidth/2)
                                        Menu_RunInput_EntryRangeInt32_MovementVerify(entry, object, object->max);
                                    else
                                        Menu_RunInput_EntryRangeInt32_MovementVerify(entry, object, object->min);

                                    m_mousecaught = 1;
                                }
                            }
                        }

                        break;
                    }
                    case RangeFloat:
                    {
                        auto *object = (MenuRangeFloat_t*)entry->entry;

                        int32_t s, p;
                        int32_t z = entry->font->cursorScale3;
                        Menu_GetFmt(object->font, status|MT_RightSide, &s);

                        if (status & MT_Disabled)
                            p = ud.slidebar_paldisabled;
                        else if (status & MT_Selected)
                            p = ud.slidebar_palselected;
                        else
                            p = 0;
                        
                        const int32_t slidebarTile = REALITY ? 3686 : SLIDEBAR;
                        const int32_t slidebarwidth = mulscale16(tilesiz[slidebarTile].x * ud.menu_slidebarz, z);
                        const int32_t slidebarheight = mulscale16(tilesiz[slidebarTile].y * ud.menu_slidebarz, z);

                        if (status & MT_XRight)
                            x -= slidebarwidth;
                        else
                            mousewidth += slidebarwidth;

                        const int32_t slidebarx = origin.x + x;
                        const int32_t slidebary = origin.y + y_upper + y + ((height - slidebarheight)>>1) - menu->scrollPos;

                        rotatesprite_ybounds(slidebarx, slidebary, mulscale16(ud.menu_slidebarz, z), 0, slidebarTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);
                        
                        const int32_t cursorTile = RR ? BIGALPHANUM-9 : slidebarTile+1;
                        const int32_t slideregionwidth = mulscale16((tilesiz[slidebarTile].x * ud.menu_slidebarz) - (ud.menu_slidebarmargin<<1) - (tilesiz[cursorTile].x * ud.menu_slidecursorz), z);
                        const int32_t slidepointx = slidebarx + mulscale16(ud.menu_slidebarmargin, z) + Blrintf((float) slideregionwidth * (*object->variable - object->min) / (object->max - object->min));
                        const int32_t slidepointy = slidebary + mulscale16(((tilesiz[slidebarTile].y * ud.menu_slidebarz) - (tilesiz[cursorTile].y * ud.menu_slidecursorz))>>1, z);

                        rotatesprite_ybounds(slidepointx, slidepointy, mulscale16(ud.menu_slidecursorz, z), 0, cursorTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);

                        if (object->flags & DisplayTypeMask)
                        {
                            status |= MT_XRight;

                            float onehundredpercent = object->onehundredpercent;
                            if (onehundredpercent == 0.f)
                                onehundredpercent = 1.f;

                            switch (object->flags & DisplayTypeMask)
                            {
                                case DisplayTypeInteger:
                                    Bsprintf(tempbuf, "%.2f", *object->variable);
                                    break;
                                case DisplayTypePercent:
                                    Bsprintf(tempbuf, "%ld%%", lrintf(*object->variable * 100.f / onehundredpercent));
                                    break;
                                case DisplayTypeNormalizedDecimal:
                                    Bsprintf(tempbuf, "%.2f", *object->variable / onehundredpercent);
                                    break;
                            }

                            Menu_Text(origin.x + x - (4<<16), origin.y + y_upper + y + (height>>1) - menu->scrollPos, object->font, tempbuf, status, ydim_upper, ydim_lower);
                        }

                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!m_mousecaught && (g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD))
                            {
                                const int32_t slidepointhalfwidth = mulscale16((2+tilesiz[cursorTile].x)<<15, z);
                                const int32_t slideregionx = slidebarx + slidepointhalfwidth;

                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);

                                if (entry->flags & MEF_Disabled)
                                    break;

                                // region between the x-midline of the slidepoint at the extremes slides proportionally
                                if (!Menu_MouseOutsideBounds(&m_mousepos, slideregionx, mousey, slideregionwidth, height))
                                {
                                    Menu_RunInput_EntryRangeFloat_MovementArbitrary(entry, object, (object->max - object->min) * (m_mousepos.x - slideregionx) / slideregionwidth + object->min);

                                    m_mousecaught = 1;
                                }
                                // region outside the x-midlines clamps to the extremes
                                else if (!Menu_MouseOutsideBounds(&m_mousepos, slidebarx, mousey, slidebarwidth, height))
                                {
                                    if (m_mousepos.x > slideregionx + slideregionwidth/2)
                                        Menu_RunInput_EntryRangeFloat_MovementVerify(entry, object, object->max);
                                    else
                                        Menu_RunInput_EntryRangeFloat_MovementVerify(entry, object, object->min);

                                    m_mousecaught = 1;
                                }
                            }
                        }

                        break;
                    }
#ifdef MENU_ENABLE_RANGEDOUBLE
                    case RangeDouble:
                    {
                        MenuRangeDouble_t *object = (MenuRangeDouble_t*)entry->entry;

                        int32_t s, p;
                        int32_t z = entry->font->cursorScale3;
                        Menu_GetFmt(object->font, status|MT_RightSide, &s);

                        if (status & MT_Disabled)
                            p = ud.slidebar_paldisabled;
                        else if (status & MT_Selected)
                            p = ud.slidebar_palselected;
                        else
                            p = 0;
                        
                        const int32_t slidebarTile = REALITY ? 3686 : SLIDEBAR;
                        const int32_t slidebarwidth = mulscale16(tilesiz[slidebarTile].x * ud.menu_slidebarz, z);
                        const int32_t slidebarheight = mulscale16(tilesiz[slidebarTile].y * ud.menu_slidebarz, z);

                        if (status & MT_XRight)
                            x -= slidebarwidth;
                        else
                            mousewidth += slidebarwidth;

                        const int32_t slidebarx = origin.x + x;
                        const int32_t slidebary = origin.y + y_upper + y + ((height - slidebarheight)>>1) - menu->scrollPos;

                        rotatesprite_ybounds(slidebarx, slidebary, mulscale16(ud.menu_slidebarz, z), 0, slidebarTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);

                        const int32_t cursorTile = RR ? BIGALPHANUM-9 : slidebarTile+1;
                        const int32_t slideregionwidth = mulscale16((tilesiz[slidebarTile].x * ud.menu_slidebarz) - (ud.menu_slidebarmargin<<1) - (tilesiz[cursorTile].x * ud.menu_slidecursorz), z);
                        const int32_t slidepointx = slidebarx + mulscale16(ud.menu_slidebarmargin, z) + lrint((double) slideregionwidth * (*object->variable - object->min) / (object->max - object->min));
                        const int32_t slidepointy = slidebary + mulscale16(((tilesiz[slidebarTile].y * ud.menu_slidebarz) - (tilesiz[cursorTile].y * ud.menu_slidecursorz))>>1, z);

                        rotatesprite_ybounds(slidepointx, slidepointy, mulscale16(ud.menu_slidecursorz, z), 0, cursorTile, s, p, 2|8|16|ROTATESPRITE_FULL16, ydim_upper, ydim_lower);

                        if (object->flags & DisplayTypeMask)
                        {
                            status |= MT_XRight;

                            double onehundredpercent = object->onehundredpercent;
                            if (onehundredpercent == 0.)
                                onehundredpercent = 1.;

                            switch (object->flags & DisplayTypeMask)
                            {
                                case DisplayTypeInteger:
                                    Bsprintf(tempbuf, "%.2f", *object->variable);
                                    break;
                                case DisplayTypePercent:
                                    Bsprintf(tempbuf, "%ld%%", lrint(*object->variable * 100. / onehundredpercent));
                                    break;
                                case DisplayTypeNormalizedDecimal:
                                    Bsprintf(tempbuf, "%.2f", *object->variable / onehundredpercent);
                                    break;
                            }

                            Menu_Text(origin.x + x - (4<<16), origin.y + y_upper + y + (height>>1) - menu->scrollPos, object->font, tempbuf, status, ydim_upper, ydim_lower);
                        }

                        if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                        {
                            if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

                            if (!m_mousecaught && (g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD))
                            {
                                const int32_t slidepointhalfwidth = mulscale16((2+tilesiz[cursorTile].x)<<15, z);
                                const int32_t slideregionx = slidebarx + slidepointhalfwidth;

                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);

                                if (entry->flags & MEF_Disabled)
                                    break;

                                // region between the x-midline of the slidepoint at the extremes slides proportionally
                                if (!Menu_MouseOutsideBounds(&m_mousepos, slideregionx, mousey, slideregionwidth, height))
                                {
                                    Menu_RunInput_EntryRangeDouble_MovementArbitrary(/*entry, */object, (object->max - object->min) * (m_mousepos.x - slideregionx) / slideregionwidth + object->min);

                                    m_mousecaught = 1;
                                }
                                // region outside the x-midlines clamps to the extremes
                                else if (!Menu_MouseOutsideBounds(&m_mousepos, slidebarx, mousey, slidebarwidth, height))
                                {
                                    if (m_mousepos.x > slideregionx + slideregionwidth/2)
                                        Menu_RunInput_EntryRangeDouble_MovementVerify(/*entry, */object, object->max);
                                    else
                                        Menu_RunInput_EntryRangeDouble_MovementVerify(/*entry, */object, object->min);

                                    m_mousecaught = 1;
                                }
                            }
                        }

                        break;
                    }
#endif
                    case String:
                    {
                        auto *object = (MenuString_t*)entry->entry;

                        vec2_t dim;
                        int32_t stringx = x;
                        const int32_t stringy = origin.y + y_upper + y + (height>>1) - menu->scrollPos;
                        int32_t h;

                        if (entry == currentry && object->editfield != NULL)
                        {
                            dim = Menu_Text(origin.x + stringx, stringy, object->font, object->editfield, (status & ~MT_Disabled) | MT_Literal, ydim_upper, ydim_lower);
                            h = max(dim.y, entry->font->get_yline());

                            Menu_DrawCursorText(origin.x + x + dim.x + (1<<16), stringy, h, ydim_upper, ydim_lower);
                        }
                        else
                        {
                            dim = Menu_Text(origin.x + stringx, stringy, object->font, object->variable, status, ydim_upper, ydim_lower);
                            h = max(dim.y, entry->font->get_yline());
                        }

                        if (entry->format->width > 0)
                        {
                            if (entry->name)
                                mousewidth += dim.x;
                        }
                        else
                            stringx -= dim.x;

                        if (MOUSEACTIVECONDITIONAL(cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, h)))
                        {
                            if (state != 1 && Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, h))
                            {
                                menu->currentEntry = e;
                                Menu_RunInput_Menu_MovementVerify(menu);
                            }

    #ifndef EDUKE32_TOUCH_DEVICES
                            if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, h) && !Menu_MouseOutsideBounds(&m_mousedownpos, mousex, mousey, mousewidth, h))
    #endif
                            {
                                if (entry == currentry && object->editfield != NULL)
                                {
                                    Menu_RunInput_EntryString_Submit(/*entry, */object);

                                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                    m_mousecaught = 1;
                                }
                                else if (state != 1)
                                {
                                    menu->currentEntry = e;
                                    Menu_RunInput_Menu_MovementVerify(menu);

                                    if (entry->flags & MEF_Disabled)
                                        break;

                                    Menu_RunInput_EntryString_Activate(entry);

                                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                                    m_mousecaught = 1;
                                }
                            }
                        }

                        break;
                    }
                }
            }

            // prepare for the next line
            y += height;
            y += (!calculatedentryspacing || calculatedentryspacing > entry->getMarginBottom()) ? entry->getMarginBottom() : calculatedentryspacing;
        }

        // draw indicators if applicable
        if (actually_draw)
            Menu_RunScrollbar(cm, menu->format, y_upper + totalHeight, &menu->scrollPos, 320<<16, origin);
    }

    return totalHeight;
}

static void M_RunMenu_CdPlayer(Menu_t *cm, MenuMenu_t *menu, const vec2_t origin)
{
    static const vec2_t entryPos[8] = {
        { 22, 15 }, { 64, 15 }, { 104, 15 }, { 142, 15 },
        { 22, 25 }, { 64, 25 }, { 104, 25 }, { 142, 25 },
    };

    // RIP MenuGroup_t b. 2014-03-?? d. 2014-11-29
    {
        int32_t e;

        for (e = 0; e < menu->numEntries; ++e)
        {
            const int32_t x = entryPos[e].x-154+(MENU_MARGIN_CENTER<<1);
            const int32_t y = entryPos[e].y+65;

            const int32_t mousex = origin.x+(x<<15)-(4<<16);
            const int32_t mousey = origin.y+(y<<16)-(4<<16);

            if (e == menu->currentEntry && ud.config.MusicToggle)
                rotatesprite_fs(origin.x+(x<<15), origin.y+(y<<16), 32768, 0, CDPLAYER+1, 16, 0, 10);

            
            if (MOUSEACTIVECONDITIONAL(cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, 8<<16, 8<<16)))
            {
                if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED)
                {
                    menu->currentEntry = e;

                    S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                    if (ud.config.MusicToggle)
                    {
                        S_StopMusic();
                        S_PlayRRMusic(2+menu->currentEntry);
                    }

                    m_mousecaught = 1;
                }
            }
            //switch (entry->type)
            //{
            //    case Spacer:
            //        break;
            //    case Dummy:
                    //if (MOUSEACTIVECONDITIONAL(state != 1 && cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, height)))
                    //{
                    //    if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, height)))
                    //    {
                    //        menu->currentEntry = e;
                    //        Menu_RunInput_Menu_MovementVerify(menu);
                    //    }
                    //}
                    //break;
            //}
        }
    }

    const int32_t mousex = origin.x+((MENU_MARGIN_CENTER-60)<<16)-(8<<16);
    const int32_t mousey = origin.y+(113<<16)-(8<<16);
    if (MOUSEACTIVECONDITIONAL(cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, 16<<16, 16<<16)))
    {
        if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED)
        {
            ud.config.MusicToggle = !ud.config.MusicToggle;

            if (ud.config.MusicToggle == 0)
                S_PauseMusic(true);
            else
            {
                S_PlayRRMusic(2+menu->currentEntry);
                S_PauseMusic(false);
            }

            m_mousecaught = 1;
        }
    }

    if (ud.config.MusicToggle)
        rotatesprite_fs(origin.x+((MENU_MARGIN_CENTER-60)<<16), origin.y+(113<<16), 32768, 0, CDPLAYER+3, 16, 0, 10);
    else
        rotatesprite_fs(origin.x+((MENU_MARGIN_CENTER-60)<<16), origin.y+(113<<16), 32768, 0, CDPLAYER+2, 16, 0, 10);

    return;
}

static void Menu_RunOptionList(Menu_t *cm, MenuEntry_t *entry, MenuOption_t *object, const vec2_t origin)
{
    int32_t e, y = 0;
    const int32_t y_upper = object->options->menuFormat->pos.y;
    const int32_t y_lower = object->options->menuFormat->bottomcutoff;
    int32_t calculatedentryspacing = object->options->getMarginBottom();

    // assumes height == font->get_yline()!
    if (calculatedentryspacing < 0)
        calculatedentryspacing = (-calculatedentryspacing - object->options->font->get_yline()) / (object->options->numOptions - 1) - object->options->font->get_yline();

    int32_t totalHeight = 0;
    for (e = 0; e < object->options->numOptions; ++e)
    {
        int32_t const height = object->options->font->get_yline();

        y += height;
        totalHeight = y;
        y += calculatedentryspacing;
    }
    y = 0;

    int32_t ydim_upper, ydim_lower;
    if (y_upper + totalHeight > y_lower)
    {
        ydim_upper = ydim_from_200_16(origin.y + y_upper);
        ydim_lower = ydim_from_200_16(origin.y + y_lower);
    }
    else
    {
        ydim_upper = 0;
        ydim_lower = ydim-1;
    }

    for (e = 0; e < object->options->numOptions; ++e)
    {
        int32_t const x = object->options->menuFormat->pos.x;

        uint8_t status = 0;
        if (e == object->options->currentEntry)
            status |= MT_Selected;
        if (object->options->entryFormat->width == 0)
            status |= MT_XCenter;

        bool const dodraw = 0 <= y - object->options->scrollPos + object->options->font->get_yline() &&
                            y - object->options->scrollPos <= object->options->menuFormat->bottomcutoff - object->options->menuFormat->pos.y;

        int32_t const height = object->options->font->get_yline(); // max(textsize.y, object->options->font->get_yline());
        status |= MT_YCenter;
        int32_t const y_internal = origin.y + y_upper + y + (height>>1) - object->options->scrollPos;

        vec2_t textsize;
        if (dodraw)
            textsize = Menu_Text(origin.x + x, y_internal, object->options->font, object->options->optionNames[e], status, ydim_upper, ydim_lower);

        if (object->options->entryFormat->width < 0)
            status |= MT_XRight;

        if (dodraw && (status & MT_Selected))
        {
            if (status & MT_XCenter)
            {
                Menu_DrawCursorLeft(origin.x + (MENU_MARGIN_CENTER<<16) + object->options->font->cursorCenterPosition, y_internal, object->options->font->cursorScale);
                Menu_DrawCursorRight(origin.x + (MENU_MARGIN_CENTER<<16) - object->options->font->cursorCenterPosition, y_internal, object->options->font->cursorScale);
            }
            else
                Menu_DrawCursorLeft(origin.x + x - object->options->font->cursorLeftPosition, y_internal, object->options->font->cursorScale2);
        }

        if (dodraw)
        {
            const int32_t mousex = origin.x + object->options->entryFormat->width == 0 ? x - textsize.x/2 : x;
            const int32_t mousey = origin.y + y_upper + y - object->options->scrollPos;
            const int32_t mousewidth = object->options->entryFormat->width == 0 ? textsize.x : klabs(object->options->entryFormat->width);

            if (MOUSEACTIVECONDITIONAL(cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, mousewidth, object->options->font->get_yline())))
            {
                if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, mousewidth, object->options->font->get_yline())))
                {
                    object->options->currentEntry = e;
                }

                if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, mousex, mousey, mousewidth, object->options->font->get_yline()))
                {
                    object->options->currentEntry = e;

                    if (!Menu_RunInput_EntryOptionList_Activate(entry, object))
                        S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                    m_mousecaught = 1;
                }
            }
        }

        // prepare for the next line
        y += height;
        y += calculatedentryspacing;
    }

    // draw indicators if applicable
    Menu_RunScrollbar(cm, object->options->menuFormat, y_upper + totalHeight, &object->options->scrollPos, 320<<16, origin);
}

static int32_t Menu_RunInput_MouseAdvance(void)
{
    return MOUSEACTIVECONDITIONAL(!m_mousecaught && g_mouseClickState == MOUSE_RELEASED);
}

static int32_t Menu_RunInput_MouseReturn_status;

#if !defined EDUKE32_TOUCH_DEVICES
static void Menu_Run_MouseReturn(Menu_t *cm, const vec2_t origin)
{
    if (!MOUSEACTIVECONDITION)
        return;

    if (cm->menuID == MENU_MAIN)
        return;

    uint32_t const posx = tilesiz[SELECTDIR].y * SELECTDIR_z;

    rotatesprite_(origin.x + posx, 0, SELECTDIR_z, 512, SELECTDIR,
                  Menu_RunInput_MouseReturn_status ? 4 - (sintable[((int32_t) totalclock << 4) & 2047] >> 11) : 6, 0,
                  2 | 8 | 16 | RS_ALIGN_L, MOUSEALPHA, 0, xdim_from_320_16(origin.x + x_widescreen_left()), 0,
                  xdim_from_320_16(origin.x + x_widescreen_left() + (posx>>1)), ydim - 1);
}
#endif

static int32_t Menu_RunInput_MouseReturn(void)
{
#if !defined EDUKE32_TOUCH_DEVICES
    if (!MOUSEACTIVECONDITION)
    {
        Menu_RunInput_MouseReturn_status = 0;
        return 0;
    }
#endif

    if (g_currentMenu == MENU_MAIN)
        return 0;

    const int32_t MouseReturnRegionX = x_widescreen_left();

    vec2_t backbuttonbound = { (tilesiz[SELECTDIR].y * SELECTDIR_z)>>1, tilesiz[SELECTDIR].x * SELECTDIR_z };

    if (!Menu_MouseOutsideBounds(&m_mousepos, MouseReturnRegionX, 0, backbuttonbound.x, backbuttonbound.y))
    {
#if !defined EDUKE32_TOUCH_DEVICES
        Menu_RunInput_MouseReturn_status = 1;
#else
        Menu_RunInput_MouseReturn_status = (g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD);
#endif

        return !m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, MouseReturnRegionX, 0, backbuttonbound.x, backbuttonbound.y);
    }

    Menu_RunInput_MouseReturn_status = 0;

    return 0;
}

static void Menu_Run_AbbreviateNameIntoBuffer(const char* name, int32_t entrylength)
{
    int32_t len = Bstrlen(name);
    Bstrncpy(tempbuf, name, ARRAY_SIZE(tempbuf));
    if (len > entrylength)
    {
        len = entrylength-3;
        tempbuf[len] = 0;
        while (len < entrylength)
            tempbuf[len++] = '.';
    }
    tempbuf[len] = 0;
}

static void Menu_Recurse(MenuID_t cm, const vec2_t origin)
{
    switch (cm)
    {
    case MENU_SAVECLEANVERIFY:
    case MENU_LOADVERIFY:
    case MENU_LOADDELVERIFY:
    case MENU_SAVEVERIFY:
    case MENU_SAVEDELVERIFY:
    case MENU_LEVELREPLAYVERIFY:
    case MENU_COLCORRRESETVERIFY:
    case MENU_JOYDEFAULTVERIFY:
    case MENU_ADULTPASSWORD:
    case MENU_CHEATENTRY:
    case MENU_CHEAT_WARP:
    case MENU_CHEAT_SKILL:
        Menu_Run(m_previousMenu, origin);
        break;
    default:
        break;
    }
}

static void Menu_Run(Menu_t *cm, const vec2_t origin)
{
    Menu_Recurse(cm->menuID, origin);

    switch (cm->type)
    {
        case Verify:
        {
            auto *object = (MenuVerify_t*)cm->object;

            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            Menu_PreDraw(cm->menuID, NULL, origin);

            Menu_DrawCursorLeft(origin.x + object->cursorpos.x, origin.y + object->cursorpos.y, RR ? 3276 : 65536);

            break;
        }

        case Message:
        {
            auto *object = (MenuMessage_t*)cm->object;

            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            Menu_PreDraw(cm->menuID, NULL, origin);

            Menu_DrawCursorLeft(origin.x + object->cursorpos.x, origin.y + object->cursorpos.y, RR ? 3276 : 65536);

            break;
        }

        case TextForm:
        {
            auto *object = (MenuTextForm_t*)cm->object;

            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            Menu_BlackRectangle(origin.x + (60<<16), origin.y + (86<<16), 200<<16, 28<<16, 0);

            mgametextcenter(origin.x, origin.y + (98<<16), object->instructions, TEXT_YBOTTOM);

            const char *displaytext = object->input;

            if (object->flags & MTF_Password)
            {
                size_t x;
                for (x = 0; x < Bstrlen(object->input); ++x)
                    tempbuf[x] = '*';
                tempbuf[x] = 0;

                displaytext = tempbuf;
            }

            const vec2_t textreturn = mgametextcenter(origin.x, origin.y + (102<<16), displaytext);

            Menu_PreDraw(cm->menuID, NULL, origin);

            int32_t const h = MF_Bluefont.get_yline();

            Menu_DrawCursorText(origin.x + (MENU_MARGIN_CENTER<<16) + (textreturn.x>>1) + (1<<16), origin.y + (102<<16) + (h>>1), h);

            break;
        }

        case FileSelect:
        {
            auto *object = (MenuFileSelect_t*)cm->object;
            const int32_t MenuFileSelect_scrollbar_rightedge[2] = { 160<<16, 284<<16 };
            int32_t i, selected = 0;

            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            if (object->title != NoTitle)
                Menu_DrawTopBar(origin);


            // black translucent background underneath file lists
            Menu_BlackRectangle(origin.x + (36<<16), origin.y + (42<<16), 248<<16, 123<<16, 1|32);

            // path
            Bsnprintf(tempbuf, sizeof(tempbuf), "Path: %s", object->destination);
            mgametext(origin.x + object->format[0]->pos.x, origin.y + (32<<16), tempbuf);

            uint8_t column_status[2] = { 0, MT_RightSide };

            for (i = 0; i < 2; ++i)
            {
                if (object->findhigh[i])
                {
                    BUILDVFS_FIND_REC *dir;
                    int32_t y = 0;
                    const int32_t y_upper = object->format[i]->pos.y;
                    const int32_t y_lower = klabs(object->format[i]->bottomcutoff);

                    int32_t totalHeight = 0;
                    for (dir = object->findhigh[i]->usera; dir; dir = dir->next)
                    {
                        y += object->font[i]->get_yline();
                        totalHeight = y;
                        y += object->getMarginBottom(i);
                    }
                    y = 0;

                    int32_t ydim_upper, ydim_lower;
                    if (y_upper + totalHeight > y_lower)
                    {
                        ydim_upper = ydim_from_200_16(origin.y + y_upper);
                        ydim_lower = ydim_from_200_16(origin.y + y_lower);
                    }
                    else
                    {
                        ydim_upper = 0;
                        ydim_lower = ydim-1;
                    }

                    for (dir = object->findhigh[i]->usera; dir; dir = dir->next)
                    {
                        uint8_t status = column_status[i];
                        if (dir == object->findhigh[i] && object->currentList == i)
                            status |= MT_Selected;

                        // pal = dir->source==CACHE1D_SOURCE_ZIP ? 8 : 2

                        Menu_Run_AbbreviateNameIntoBuffer(dir->name, USERMAPENTRYLENGTH);

                        const int32_t thisx = object->format[i]->pos.x;
                        const int32_t thisy = y - object->scrollPos[i];

                        int32_t const height = object->font[i]->get_yline();

                        if (0 <= thisy + height && thisy <= klabs(object->format[i]->bottomcutoff) - object->format[i]->pos.y)
                        {
                            status |= MT_YCenter;

                            const int32_t mousex = origin.x + thisx;
                            const int32_t mousey = origin.y + y_upper + thisy + (height>>1);

                            vec2_t textdim = Menu_Text(mousex, mousey, object->font[i], tempbuf, status, ydim_upper, ydim_lower);

                            if (MOUSEACTIVECONDITIONAL(cm == m_currentMenu && !Menu_MouseOutsideBounds(&m_mousepos, mousex, mousey, textdim.x, object->font[i]->get_yline())))
                            {
                                if (MOUSEWATCHPOINTCONDITIONAL(Menu_MouseOutsideBounds(&m_prevmousepos, mousex, mousey, textdim.x, object->font[i]->get_yline())))
                                {
                                    object->findhigh[i] = dir;
                                    object->currentList = i;

                                    Menu_RunInput_FileSelect_MovementVerify(object);
                                }

                                if (!m_mousecaught && g_mouseClickState == MOUSE_RELEASED && !Menu_MouseOutsideBounds(&m_mousedownpos, mousex, mousey, textdim.x, object->font[i]->get_yline()))
                                {
                                    object->findhigh[i] = dir;
                                    object->currentList = i;

                                    Menu_RunInput_FileSelect_MovementVerify(object);

                                    m_mousecaught = 1;
                                    selected = 1;
                                }
                            }
                        }

                        y += object->font[i]->get_yline() + object->getMarginBottom(i);
                    }

                    Menu_RunScrollbar(cm, object->format[i], y_upper + totalHeight, &object->scrollPos[i], MenuFileSelect_scrollbar_rightedge[i], origin);
                }
            }

            Menu_PreDraw(cm->menuID, NULL, origin);

            if (object->title != NoTitle)
                Menu_DrawTopBarCaption(object->title, origin);

            if (selected)
            {
                Menu_RunInput_FileSelect_Select(object);

                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));

                m_mousecaught = 1;
            }

            break;
        }

        case Panel:
        {
            auto *object = (MenuPanel_t*)cm->object;

            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            if (object->title != NoTitle)
                Menu_DrawTopBar(origin);

            Menu_PreDraw(cm->menuID, NULL, origin);

            if (object->title != NoTitle)
                Menu_DrawTopBarCaption(object->title, origin);

            break;
        }

        case CdPlayer:
        {
            auto *menu = (MenuMenu_t*)cm->object;
            Menu_Pre(cm->menuID);

            Menu_PreDrawBackground(cm->menuID, origin);

            if (menu->title != NoTitle)
                Menu_DrawTopBar(origin);

            Menu_PreDraw(cm->menuID, NULL, origin);

            M_RunMenu_CdPlayer(cm, menu, origin);

            if (menu->title != NoTitle)
                Menu_DrawTopBarCaption(menu->title, origin);

            break;
        }

        case Menu:
        {
            Menu_CheckHiddenSelection(cm);

            int32_t state;

            auto *menu = (MenuMenu_t*)cm->object;
            MenuEntry_t *currentry = menu->entrylist[menu->currentEntry];

            state = Menu_DetermineSpecialState(currentry);

            if (state != 2)
            {
                Menu_Pre(cm->menuID);

                Menu_PreDrawBackground(cm->menuID, origin);

                if (menu->title != NoTitle)
                    Menu_DrawTopBar(origin);

                Menu_PreDraw(cm->menuID, currentry, origin);

                M_RunMenu_Menu(cm, menu, currentry, state, origin);
            }
            else
            {
                Menu_PreDrawBackground(cm->menuID, origin);

                if (menu->title != NoTitle)
                    Menu_DrawTopBar(origin);

                if (currentry->type == Option)
                {
                    if (currentry->name)
                        Menu_DrawTopBarCaption(currentry->name, origin);

                    Menu_PreOptionListDraw(currentry, origin);

                    Menu_RunOptionList(cm, currentry, (MenuOption_t*)currentry->entry, origin);
                }
                else if (currentry->type == Custom2Col)
                {
                    Menu_PreCustom2ColScreenDraw(currentry, origin);
                }
            }

            if ((currentry->type != Option || state != 2) && menu->title != NoTitle)
                Menu_DrawTopBarCaption(menu->title, origin);

            if (state != 2)
                Menu_PostDraw(cm->menuID, origin);

            break;
        }
    }

#if !defined EDUKE32_TOUCH_DEVICES
    Menu_Run_MouseReturn(cm, origin);
#endif
}

/*
Note: When menus are exposed to scripting, care will need to be taken so that
a user cannot define an empty MenuEntryList, or one containing only spacers,
or else this function will recurse infinitely.
*/
static MenuEntry_t *Menu_RunInput_Menu_MovementVerify(MenuMenu_t *menu)
{
    return Menu_AdjustForCurrentEntryAssignment(menu);
}

// The cursor skips hidden entries and spacers. In the pause menu it also skips greyed out entries
// (LEVELS and SAVE in Survival, LEVELS in a Duke Match): they do nothing when pressed. NEW GAME
// and OPTIONS are never greyed out, so there is always somewhere to stop.
static int32_t Menu_MovementSkipsEntry(MenuMenu_t const * const menu, MenuEntry_t const * const entry)
{
    return !entry || (entry->flags & MEF_Hidden) || entry->type == Spacer
           || (REALITY && menu == &M_MAIN_INGAME && (entry->flags & MEF_Disabled));
}

static MenuEntry_t *Menu_RunInput_Menu_Movement(MenuMenu_t *menu, MenuMovement_t direction)
{
    if (menu->numEntries == 1)
        return menu->entrylist[menu->currentEntry];

    switch (direction)
    {
        case MM_End:
            menu->currentEntry = menu->numEntries;
            fallthrough__;
        case MM_Up:
                do
                {
                    --menu->currentEntry;
                    if (menu->currentEntry < 0)
                        return Menu_RunInput_Menu_Movement(menu, MM_End);
                }
                while (Menu_MovementSkipsEntry(menu, menu->entrylist[menu->currentEntry]));
            break;

        case MM_Home:
            menu->currentEntry = -1;
            fallthrough__;
        case MM_Down:
                do
                {
                    ++menu->currentEntry;
                    if (menu->currentEntry >= menu->numEntries)
                        return Menu_RunInput_Menu_Movement(menu, MM_Home);
                }
                while (Menu_MovementSkipsEntry(menu, menu->entrylist[menu->currentEntry]));
            break;

        case MM_Swap:
            menu->currentColumn = !menu->currentColumn;
            break;

        default:
            break;
    }

    return Menu_RunInput_Menu_MovementVerify(menu);
}

static void Menu_RunInput_EntryLink_Activate(MenuEntry_t *entry)
{
    auto *link = (MenuLink_t*)entry->entry;

    // In Survival, QUIT GAME and END GAME ask first: one press must not throw away a run.
    if (REALITY && g_survivalMode && g_currentMenu == MENU_MAIN_INGAME && entry == &ME_MAIN_QUITGAME)
    {
        Menu_AnimateChange(MENU_QUIT_INGAME, MA_Advance);
        return;
    }

    // Quit on the title screen asks first too ("Are you sure you want to quit?"): one press of A
    // or START must not close the game, which on the Xbox closes the app.
    if (REALITY && entry == &ME_MAIN_QUIT)
    {
        Menu_AnimateChange(MENU_QUIT, MA_Advance);
        return;
    }

    if (entry == &ME_MAIN_QUIT || entry == &ME_MAIN_QUITGAME)
    {
        G_GameQuit();
        return;
    }

    if (REALITY && g_currentMenu == MENU_MAIN_INGAME && entry == &ME_MAIN_QUITTOTITLE && !g_survivalMode)
    {
        Menu_EndGameToTitle();
        Menu_AnimateChange(MENU_CLOSE, MA_None);
        S_PlaySound(REALITY ? 0x33 : PISTOL_BODYHIT);
        return;
    }

    if (entry == &ME_REPLAY_LEVEL_GOTO && Menu_IsReplayLevelCurrent(g_replayLevelSelectedIndex))
        return;

#ifdef REDNUKEM_DESKTOP_WIN32
    if (entry == &ME_GAMESETUP_CHECKUPDATES)
    {
        Menu_StartRednukemUpdateCheck();
        return;
    }

    if (entry == &ME_GAMESETUP_INSTALLUPDATE)
    {
        Menu_InstallRednukemUpdate();
        return;
    }
#endif

    Menu_EntryLinkActivate(entry);

    Menu_AnimateChange(link->linkID, link->animation);
}

static void Menu_RunInput_EntryOptionList_MovementVerify(MenuOption_t *object)
{
    const int32_t listytop = object->options->menuFormat->pos.y;
    // assumes height == font->get_yline()!
    const int32_t unitheight = object->options->getMarginBottom() < 0 ? (-object->options->getMarginBottom() - object->options->font->get_yline()) / object->options->numOptions : (object->options->font->get_yline() + object->options->getMarginBottom());
    const int32_t ytop = listytop + object->options->currentEntry * unitheight;
    const int32_t ybottom = ytop + object->options->font->get_yline();

    if (ybottom - object->options->scrollPos > object->options->menuFormat->bottomcutoff)
        object->options->scrollPos = ybottom - object->options->menuFormat->bottomcutoff;
    else if (ytop - object->options->scrollPos < listytop)
        object->options->scrollPos = ytop - listytop;
}

static void Menu_RunInput_EntryOptionList_Movement(MenuOption_t *object, MenuMovement_t direction)
{
    switch (direction)
    {
        case MM_Up:
            --object->options->currentEntry;
            if (object->options->currentEntry >= 0)
                break;
            fallthrough__;
        case MM_End:
            object->options->currentEntry = object->options->numOptions-1;
            break;

        case MM_Down:
            ++object->options->currentEntry;
            if (object->options->currentEntry < object->options->numOptions)
                break;
            fallthrough__;
        case MM_Home:
            object->options->currentEntry = 0;
            break;

        default:
            break;
    }

    Menu_RunInput_EntryOptionList_MovementVerify(object);
}

static int32_t Menu_RunInput_EntryOption_Modify(MenuEntry_t *entry, MenuOption_t *object, int32_t newValueIndex)
{
    int32_t newValue = (object->options->optionValues == NULL) ? newValueIndex : object->options->optionValues[newValueIndex];
    if (!Menu_EntryOptionModify(entry, newValue))
    {
        object->currentOption = newValueIndex;

        if ((int32_t*)object->data != NULL) // NULL implies the functions will handle it
            *((int32_t*)object->data) = newValue;

        Menu_EntryOptionDidModify(entry);
        Menu_SettingsChanged();

        return 0;
    }

    return -1;
}

static int32_t Menu_RunInput_EntryOption_Movement(MenuEntry_t *entry, MenuOption_t *object, MenuMovement_t direction)
{
    Menu_SyncEntryOptionCurrentOption(entry, object);
    int32_t newValueIndex = object->currentOption;

    switch (direction)
    {
        case MM_Left:
            --newValueIndex;
            if (newValueIndex >= 0)
                break;
            fallthrough__;
        case MM_AllTheWayRight:
            newValueIndex = object->options->numOptions-1;
            break;

        case MM_Right:
            ++newValueIndex;
            if (newValueIndex < object->options->numOptions)
                break;
            fallthrough__;
       case MM_AllTheWayLeft:
            newValueIndex = 0;
            break;

        default:
            break;
    }

    return Menu_RunInput_EntryOption_Modify(entry, object, newValueIndex);
}

static int32_t Menu_RunInput_EntryOption_Activate(MenuEntry_t *entry, MenuOption_t *object)
{
    // Survival, Player Input: A/Enter on a player's row does nothing, Left/Right change the input.
    // A pad player who taps A a few more times after joining no longer hands the slot to
    // another pad.
    if (REALITY && g_survivalMode && RedSplit_PlayerInputEntryToPlayer(entry) >= 0)
        return -1;

    Menu_SyncEntryOptionCurrentOption(entry, object);

    if (object->options->features & 2)
        return Menu_RunInput_EntryOption_Movement(entry, object, MM_Right);
    else
    {
        object->options->currentEntry = object->currentOption >= 0 ? object->currentOption : 0;
        Menu_RunInput_EntryOptionList_MovementVerify(object);

        return 0;
    }
}

static int32_t Menu_RunInput_EntryOptionList_Activate(MenuEntry_t *entry, MenuOption_t *object)
{
    if (!Menu_RunInput_EntryOption_Modify(entry, object, object->options->currentEntry))
    {
        object->options->currentEntry = -1;

        return 0;
    }

    return -1;
}

static void Menu_RunInput_EntryCustom2Col_Activate(MenuEntry_t *entry)
{
    auto *object = (MenuCustom2Col_t*)entry->entry;

    Menu_Custom2ColScreen(/*entry*/);

    object->screenOpen = 1;
}

static void Menu_EntryRangeInt32DidModify(MenuEntry_t *entry)
{
    if (!REALITY)
        return;

    uint32_t option = 0;
    if (entry == &ME_JOYSTICK_LOOKXSCALE)
        option = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_X);
    else if (entry == &ME_JOYSTICK_LOOKYSCALE)
        option = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_LOOK_SENS_Y);
    else if (entry == &ME_JOYSTICK_VIEW_CENTERING)
        option = RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_VIEW_CENTERING);

    CONFIG_WriteRedSplitPlayerOptions(RedSplit_ControllerSetupPlayer(), option);
}

static void Menu_RunInput_EntryRangeInt32_MovementVerify(MenuEntry_t *entry, MenuRangeInt32_t *object, int32_t newValue)
{
    if (!Menu_EntryRangeInt32Modify(entry, newValue))
    {
        // A mouse drag repeats the same value every frame: save only real changes.
        int32_t const oldValue = *object->variable;
        *object->variable = newValue;
        if (newValue != oldValue)
        {
            Menu_EntryRangeInt32DidModify(entry);
            Menu_SettingsChanged();
        }
    }
}

static void Menu_RunInput_EntryRangeInt32_MovementArbitrary(MenuEntry_t *entry, MenuRangeInt32_t *object, int32_t newValue)
{
    if (object->flags & EnforceIntervals)
    {
        int32_t const range = object->max - object->min;
        int32_t const maxInterval = object->steps - 1;
        int32_t const newValueIndex = roundscale(newValue - object->min, maxInterval, range);
        newValue = newValueIndex * range / maxInterval + object->min;
    }

    Menu_RunInput_EntryRangeInt32_MovementVerify(entry, object, newValue);
}

static void Menu_RunInput_EntryRangeInt32_Movement(MenuEntry_t *entry, MenuRangeInt32_t *object, MenuMovement_t direction)
{
    int32_t const oldValue = *object->variable;
    int32_t const range = object->max - object->min;
    int32_t const maxInterval = object->steps - 1;
    int32_t const oldValueIndex = roundscale(oldValue - object->min, maxInterval, range);
    int32_t const oldValueQuantized = oldValueIndex * range / maxInterval + object->min;
    int32_t newValueIndex = oldValueIndex;

    switch (direction)
    {
        case MM_Left:
            if (oldValueQuantized >= oldValue)
                --newValueIndex;
            if (newValueIndex >= 0)
                break;
            fallthrough__;
        case MM_AllTheWayLeft:
            newValueIndex = 0;
            break;

        case MM_Right:
            if (oldValueQuantized <= oldValue)
                ++newValueIndex;
            if (newValueIndex <= maxInterval)
                break;
            fallthrough__;
        case MM_AllTheWayRight:
            newValueIndex = maxInterval;
            break;

        default:
            break;
    }

    int32_t const newValue = newValueIndex * range / maxInterval + object->min;
    Menu_RunInput_EntryRangeInt32_MovementVerify(entry, object, newValue);
}

static void Menu_RunInput_EntryRangeFloat_MovementVerify(MenuEntry_t *entry, MenuRangeFloat_t *object, float newValue)
{
    if (!Menu_EntryRangeFloatModify(entry, newValue))
    {
        if (*object->variable != newValue)
            Menu_SettingsChanged();
        *object->variable = newValue;
        Menu_EntryRangeFloatDidModify(entry);
    }
}

static void Menu_RunInput_EntryRangeFloat_MovementArbitrary(MenuEntry_t *entry, MenuRangeFloat_t *object, float newValue)
{
    if (object->flags & EnforceIntervals)
    {
        float const range = object->max - object->min;
        float const maxInterval = (float)(object->steps - 1);
        float const newValueIndex = rintf((newValue - object->min) * maxInterval / range);
        newValue = newValueIndex * range / maxInterval + object->min;
    }

    Menu_RunInput_EntryRangeFloat_MovementVerify(entry, object, newValue);
}

static void Menu_RunInput_EntryRangeFloat_Movement(MenuEntry_t *entry, MenuRangeFloat_t *object, MenuMovement_t direction)
{
    float const oldValue = *object->variable;
    float const range = object->max - object->min;
    float const maxInterval = (float)(object->steps - 1);
    float const oldValueIndexUnrounded = (oldValue - object->min) * maxInterval / range;
    float const oldValueIndex = rintf(oldValueIndexUnrounded);
    float const oldValueQuantized = oldValueIndex * range / maxInterval + object->min;
    float newValueIndex = oldValueIndex;

    switch (direction)
    {
        case MM_Left:
            if (oldValueQuantized >= oldValue)
                newValueIndex -= 1.f;
            if (newValueIndex >= 0.f)
                break;
            fallthrough__;
        case MM_AllTheWayLeft:
            newValueIndex = 0.f;
            break;

        case MM_Right:
            if (oldValueQuantized <= oldValue)
                newValueIndex += 1.f;
            if (newValueIndex <= maxInterval)
                break;
            fallthrough__;
        case MM_AllTheWayRight:
            newValueIndex = maxInterval;
            break;

        default:
            break;
    }

    float const newValue = newValueIndex * range / maxInterval + object->min;
    Menu_RunInput_EntryRangeFloat_MovementVerify(entry, object, newValue);
}

#ifdef MENU_ENABLE_RANGEDOUBLE
static void Menu_RunInput_EntryRangeDouble_MovementVerify(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, double newValue)
{
    if (!Menu_EntryRangeDoubleModify(/*entry, newValue*/))
        *object->variable = newValue;
}

static void Menu_RunInput_EntryRangeDouble_MovementArbitrary(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, double newValue)
{
    if (object->flags & EnforceIntervals)
    {
        double const range = object->max - object->min;
        double const maxInterval = object->steps - 1;
        double const newValueIndex = rint((newValue - object->min) * maxInterval / range);
        newValue = newValueIndex * range / maxInterval + object->min;
    }

    Menu_RunInput_EntryRangeDouble_MovementVerify(/*entry, */object, newValue);
}

static void Menu_RunInput_EntryRangeDouble_Movement(/*MenuEntry_t *entry, */MenuRangeDouble_t *object, MenuMovement_t direction)
{
    double const oldValue = *object->variable;
    double const range = object->max - object->min;
    double const maxInterval = object->steps - 1;
    double const oldValueIndex = rint((oldValue - object->min) * maxInterval / range);
    double const oldValueQuantized = oldValueIndex * range / maxInterval + object->min;
    double newValueIndex = oldValueIndex;

    switch (direction)
    {
        case MM_Left:
            if (oldValueQuantized >= oldValue)
                newValueIndex -= 1.;
            if (newValueIndex >= 0.)
                break;
            fallthrough__;
        case MM_AllTheWayLeft:
            newValueIndex = 0.;
            break;

        case MM_Right:
            if (oldValueQuantized <= oldValue)
                newValueIndex += 1.;
            if (newValueIndex <= maxInterval)
                break;
            fallthrough__;
        case MM_AllTheWayRight:
            newValueIndex = maxInterval;
            break;

        default:
            break;
    }

    double const newValue = newValueIndex * range / maxInterval + object->min;
    Menu_RunInput_EntryRangeDouble_MovementVerify(/*entry, */object, newValue);
}
#endif

static void Menu_RunInput_EntryString_Activate(MenuEntry_t *entry)
{
    auto *object = (MenuString_t*)entry->entry;

    g_saveMenuActivatedDirectly = false;

    if (object->variable)
        strncpy(typebuf, object->variable, TYPEBUFSIZE);
    else
        typebuf[0] = '\0';
    object->editfield = typebuf;

    // this limitation is an arbitrary implementation detail
    if (object->bufsize > TYPEBUFSIZE)
        object->bufsize = TYPEBUFSIZE;

    Menu_EntryStringActivate(/*entry*/);

    if (g_saveMenuActivatedDirectly)
    {
        g_saveMenuActivatedDirectly = false;
        object->editfield = nullptr;
        return;
    }

    Menu_StartTextInput();
}

static void Menu_RunInput_EntryString_Submit(/*MenuEntry_t *entry, */MenuString_t *object)
{
    g_saveMenuNeedsRefresh = false;

    if (!Menu_EntryStringSubmit(/*entry, */object->editfield))
    {
        if (object->variable)
            strncpy(object->variable, object->editfield, object->bufsize);
        if (g_currentMenu != MENU_SAVE)  // (saving a game writes the config itself)
            Menu_SettingsChanged();
    }

    if (object == &MEO_PLAYER_NAME)
    {
        RedSplit_ApplyPlayerSetupMenuData();
        CONFIG_WriteRedSplitPlayerOptions(RedSplit_PlayerSetupPlayer(), RN_PLAYER_OPTION_BIT(RN_PLAYER_OPTION_NAME));
    }

    object->editfield = NULL;
    Menu_StopTextInput();

    if (g_saveMenuNeedsRefresh)
    {
        g_saveMenuNeedsRefresh = false;
        Menu_RefreshSaveMenuAfterSave();
    }
}

static void Menu_RunInput_EntryString_Cancel(/*MenuEntry_t *entry, */MenuString_t *object)
{
    Menu_EntryStringCancel(/*entry*/);

    object->editfield = NULL;
    Menu_StopTextInput();
}

static void Menu_RunInput_FileSelect_MovementVerify(MenuFileSelect_t *object)
{
    const int32_t listytop = object->format[object->currentList]->pos.y;
    const int32_t listybottom = klabs(object->format[object->currentList]->bottomcutoff);
    const int32_t ytop = listytop + object->findhigh[object->currentList]->type * (object->font[object->currentList]->get_yline() + object->getMarginBottom(object->currentList));
    const int32_t ybottom = ytop + object->font[object->currentList]->get_yline();

    if (ybottom - object->scrollPos[object->currentList] > listybottom)
        object->scrollPos[object->currentList] = ybottom - listybottom;
    else if (ytop - object->scrollPos[object->currentList] < listytop)
        object->scrollPos[object->currentList] = ytop - listytop;
}

static void Menu_RunInput_FileSelect_Movement(MenuFileSelect_t *object, MenuMovement_t direction)
{
    switch (direction)
    {
        case MM_Up:
            if (!object->findhigh[object->currentList])
                break;
            if (object->findhigh[object->currentList]->prev)
            {
                object->findhigh[object->currentList] = object->findhigh[object->currentList]->prev;
                break;
            }
            fallthrough__;
        case MM_End:
            object->findhigh[object->currentList] = object->findhigh[object->currentList]->userb;
            break;

        case MM_Down:
            if (!object->findhigh[object->currentList])
                break;
            if (object->findhigh[object->currentList]->next)
            {
                object->findhigh[object->currentList] = object->findhigh[object->currentList]->next;
                break;
            }
            fallthrough__;
        case MM_Home:
            object->findhigh[object->currentList] = object->findhigh[object->currentList]->usera;
            break;

        case MM_Swap:
            object->currentList = !object->currentList;
            break;

        default:
            break;
    }

    Menu_RunInput_FileSelect_MovementVerify(object);
}

static void Menu_RunInput_FileSelect_Select(MenuFileSelect_t *object)
{
    if (!object->findhigh[object->currentList])
        return;

    Bstrcat(object->destination, object->findhigh[object->currentList]->name);

    if (object->currentList == 0)
    {
        Bstrcat(object->destination, "/");
        Bcorrectfilename(object->destination, 1);

        Menu_FileSelectInit(object);
    }
    else
    {
        Menu_FileSelect(1);
    }
}

static void Menu_RunInputFiltered(Menu_t *cm)
{
    int32_t const escapeTrigger = I_EscapeTrigger();

    // The main menu on the DN64 title screen. The Escape key quits at once, as before. START on a
    // pad works like A: it opens the highlighted item, so Quit asks first. (START used to quit at
    // once too, which on the Xbox closed the app with one press.)
    if (REALITY && cm->menuID == MENU_MAIN && cm->type == Menu && !(g_player[myconnectindex].ps->gm & MODE_GAME) && escapeTrigger)
    {
        int32_t const escapeKey = CONTROL_UserInputFilterAllowsKeyboard() && KB_KeyPressed(sc_Escape);

        I_EscapeTriggerClear();

        if (escapeKey)
            G_GameQuit();

        auto * const menu = (MenuMenu_t *)cm->object;
        MenuEntry_t * const currentry = menu->entrylist[menu->currentEntry];

        if (currentry != nullptr && currentry->type == Link && !(currentry->flags & MEF_Disabled)
            && Menu_DetermineSpecialState(currentry) == 0)
        {
            Menu_RunInput_EntryLink_Activate(currentry);

            if (g_player[myconnectindex].ps->gm & MODE_MENU)
                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
        }

        return;
    }

    if (!escapeTrigger && (I_AdvanceTrigger() || I_ReturnTrigger()
        || I_MenuUp() || I_MenuDown() || I_MenuLeft() || I_MenuRight()
        || I_PanelUp() || I_PanelDown()))
    {
        if (!m_redSplitMouseInputThisFrame)
            Menu_SuppressMouseHoverFromGamepad();
    }

    switch (cm->type)
    {
        case Panel:
        {
            auto *panel = (MenuPanel_t*)cm->object;

            if (I_ReturnTrigger() || Menu_RunInput_MouseReturn())
            {
                I_ReturnTriggerClear();
                m_mousecaught = 1;

                S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                Menu_AnimateChange(cm->parentID, cm->parentAnimation);
            }
            else if (I_PanelUp())
            {
                I_PanelUpClear();

                S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                Menu_AnimateChange(panel->previousID, panel->previousAnimation);
            }
            else if (I_PanelDown() || Menu_RunInput_MouseAdvance())
            {
                I_PanelDownClear();
                m_mousecaught = 1;

                S_PlaySound(RR ? 335 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                Menu_AnimateChange(panel->nextID, panel->nextAnimation);
            }
            break;
        }

        case TextForm:
        {
            auto *object = (MenuTextForm_t*)cm->object;
            int32_t hitstate = I_EnterText(object->input, object->bufsize-1, 0);

            if (hitstate == -1 || Menu_RunInput_MouseReturn())
            {
                m_mousecaught = 1;

                S_PlaySound(EXITMENUSOUND);

                object->input = NULL;

                Menu_AnimateChange(cm->parentID, cm->parentAnimation);
                Menu_StopTextInput();
            }
            else if (hitstate == 1 || Menu_RunInput_MouseAdvance())
            {
                m_mousecaught = 1;

                Menu_TextFormSubmit(object->input);

                object->input = NULL;
                Menu_StopTextInput();
            }
            break;
        }

        case FileSelect:
        {
            auto *object = (MenuFileSelect_t*)cm->object;

            if (I_ReturnTrigger() || Menu_RunInput_MouseReturn())
            {
                I_ReturnTriggerClear();
                m_mousecaught = 1;

                S_PlaySound(REALITY ? 0x33: EXITMENUSOUND);

                object->destination[0] = 0;

                Menu_FileSelect(0);

                Menu_AnimateChange(cm->parentID, MA_Return);
            }
            else if (I_AdvanceTrigger())
            {
                I_AdvanceTriggerClear();

                Menu_RunInput_FileSelect_Select(object);

                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
            }
            else if (KB_KeyPressed(sc_Home))
            {
                KB_ClearKeyDown(sc_Home);

                Menu_RunInput_FileSelect_Movement(object, MM_Home);

                S_PlaySound(RR ? 335 : KICK_HIT);
            }
            else if (KB_KeyPressed(sc_End))
            {
                KB_ClearKeyDown(sc_End);

                Menu_RunInput_FileSelect_Movement(object, MM_End);

                S_PlaySound(RR ? 335 : KICK_HIT);
            }
            else if (KB_KeyPressed(sc_PgUp))
            {
                int32_t i;

                BUILDVFS_FIND_REC *seeker = object->findhigh[object->currentList];

                KB_ClearKeyDown(sc_PgUp);

                for (i = 0; i < 6; ++i)
                {
                    if (seeker && seeker->prev)
                        seeker = seeker->prev;
                }

                if (seeker)
                {
                    object->findhigh[object->currentList] = seeker;

                    Menu_RunInput_FileSelect_MovementVerify(object);

                    S_PlaySound(RR ? 335 : KICK_HIT);
                }
            }
            else if (KB_KeyPressed(sc_PgDn))
            {
                int32_t i;

                BUILDVFS_FIND_REC *seeker = object->findhigh[object->currentList];

                KB_ClearKeyDown(sc_PgDn);

                for (i = 0; i < 6; ++i)
                {
                    if (seeker && seeker->next)
                        seeker = seeker->next;
                }

                if (seeker)
                {
                    object->findhigh[object->currentList] = seeker;

                    Menu_RunInput_FileSelect_MovementVerify(object);

                    S_PlaySound(RR ? 335 : KICK_HIT);
                }
            }
            else if (I_MenuLeft() || I_MenuRight())
            {
                I_MenuLeftClear();
                I_MenuRightClear();

                if ((object->currentList ? object->fnlist.numdirs : object->fnlist.numfiles) > 0)
                {
                    Menu_RunInput_FileSelect_Movement(object, MM_Swap);

                    S_PlaySound(RR ? 335 : KICK_HIT);
                }
            }
            else if (I_MenuUp())
            {
                I_MenuUpClear();

                Menu_RunInput_FileSelect_Movement(object, MM_Up);

                S_PlaySound(RR ? 335 : KICK_HIT);
            }
            else if (I_MenuDown())
            {
                I_MenuDownClear();

                Menu_RunInput_FileSelect_Movement(object, MM_Down);

                S_PlaySound(RR ? 335 : KICK_HIT);
            }
            else
            {
                // JBF 20040208: seek to first name matching pressed character
                char ch2, ch;
                ch = KB_GetCh();
                if (ch > 0 && ((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9')))
                {
                    BUILDVFS_FIND_REC *seeker = object->findhigh[object->currentList]->usera;
                    if (ch >= 'a')
                        ch -= ('a'-'A');
                    while (seeker)
                    {
                        ch2 = seeker->name[0];
                        if (ch2 >= 'a' && ch2 <= 'z')
                            ch2 -= ('a'-'A');
                        if (ch2 == ch)
                            break;
                        seeker = seeker->next;
                    }
                    if (seeker)
                    {
                        object->findhigh[object->currentList] = seeker;

                        Menu_RunInput_FileSelect_MovementVerify(object);

                        S_PlaySound(RR ? 335 : KICK_HIT);
                    }
                }
            }

            Menu_PreInput(NULL);
            break;
        }

        case Message:
            if (I_ReturnTrigger() || Menu_RunInput_MouseReturn())
            {
                I_ReturnTriggerClear();
                m_mousecaught = 1;

                S_PlaySound(REALITY ? 0x33: EXITMENUSOUND);

                Menu_AnimateChange(cm->parentID, cm->parentAnimation);
            }

            if (I_CheckAllInput())
            {
                auto *message = (MenuMessage_t*)cm->object;

                I_ClearAllInput();

                S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                Menu_AnimateChange(message->linkID, message->animation);
            }

            Menu_PreInput(NULL);
            break;

        case Verify:
        {
            int32_t const mouseReturn = Menu_RunInput_MouseReturn();
            int32_t const confirm = I_AdvanceTrigger() || KB_KeyPressed(sc_Y) || (!mouseReturn && Menu_RunInput_MouseAdvance());
            int32_t const cancel = I_ReturnTrigger() || KB_KeyPressed(sc_N) || mouseReturn;

            if (confirm)
            {
                auto *verify = (MenuVerify_t*)cm->object;

                I_AdvanceTriggerClear();
                KB_FlushKeyboardQueue();
                KB_ClearKeyDown(sc_Y);
                m_mousecaught = 1;

                Menu_Verify(1);

                Menu_AnimateChange(verify->linkID, verify->animation);

                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
            }
            else if (cancel)
            {
                I_ReturnTriggerClear();
                KB_ClearKeyDown(sc_N);
                m_mousecaught = 1;

                Menu_Verify(0);

                Menu_AnimateChange(cm->parentID, cm->parentAnimation);

                S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);
            }

            Menu_PreInput(NULL);
            break;
        }

        case CdPlayer:
        {
            auto *menu = (MenuMenu_t*)cm->object;
            MenuEntry_t *currentry = menu->entrylist[menu->currentEntry];

            if (I_AdvanceTrigger())
            {
                I_AdvanceTriggerClear();

                ud.config.MusicToggle = !ud.config.MusicToggle;

                if (ud.config.MusicToggle == 0)
                    S_PauseMusic(true);
                else
                {
                    S_PlayRRMusic(2+menu->currentEntry);
                    S_PauseMusic(false);
                }

                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
            }

            if (I_ReturnTrigger() || I_EscapeTrigger() || Menu_RunInput_MouseReturn())
            {
                I_ReturnTriggerClear();
                I_EscapeTriggerClear();
                m_mousecaught = 1;

                if (cm->parentID != MENU_CLOSE || (g_player[myconnectindex].ps->gm & MODE_GAME))
                    S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                Menu_AnimateChange(cm->parentID, cm->parentAnimation);
            }
            else if (I_MenuUp() || I_MenuLeft())
            {
                I_MenuUpClear();
                I_MenuLeftClear();

                S_PlaySound(RR ? 335 : KICK_HIT);

                currentry = Menu_RunInput_Menu_Movement(menu, MM_Up);

                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (I_MenuDown() || I_MenuRight())
            {
                I_MenuDownClear();
                I_MenuRightClear();

                S_PlaySound(RR ? 335 : KICK_HIT);

                currentry = Menu_RunInput_Menu_Movement(menu, MM_Down);

                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_1))
            {
                KB_ClearKeyDown(sc_1);
                menu->currentEntry = 0;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_2))
            {
                KB_ClearKeyDown(sc_2);
                menu->currentEntry = 1;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_3))
            {
                KB_ClearKeyDown(sc_3);
                menu->currentEntry = 2;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_4))
            {
                KB_ClearKeyDown(sc_4);
                menu->currentEntry = 3;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_5))
            {
                KB_ClearKeyDown(sc_5);
                menu->currentEntry = 4;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_6))
            {
                KB_ClearKeyDown(sc_6);
                menu->currentEntry = 5;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_7))
            {
                KB_ClearKeyDown(sc_7);
                menu->currentEntry = 6;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }
            else if (KB_KeyPressed(sc_8))
            {
                KB_ClearKeyDown(sc_8);
                menu->currentEntry = 7;

                S_PlaySound(RR ? 335 : KICK_HIT);
                if (ud.config.MusicToggle)
                {
                    S_StopMusic();
                    S_PlayRRMusic(2+menu->currentEntry);
                }
            }

            if (currentry != NULL)
                Menu_PreInput(currentry);

            break;
        }

        case Menu:
        {
            int32_t state;

            auto *menu = (MenuMenu_t*)cm->object;
            MenuEntry_t *currentry = menu->entrylist[menu->currentEntry];

            state = Menu_DetermineSpecialState(currentry);

            if (state == 0)
            {
                if (currentry != NULL)
                switch (currentry->type)
                {
                    case Dummy:
                    case Spacer:
                        break;
                    case Link:
                        if (currentry->flags & MEF_Disabled)
                            break;
                        if (I_AdvanceTrigger())
                        {
                            I_AdvanceTriggerClear();

                            Menu_RunInput_EntryLink_Activate(currentry);

                            if (g_player[myconnectindex].ps->gm&MODE_MENU) // for skill selection
                                S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }
                        break;
                    case Option:
                    {
                        auto *object = (MenuOption_t*)currentry->entry;

                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_AdvanceTrigger())
                        {
                            I_AdvanceTriggerClear();

                            Menu_RunInput_EntryOption_Activate(currentry, object);

                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }
                        else if (I_MenuRight())
                        {
                            I_MenuRightClear();

                            Menu_RunInput_EntryOption_Movement(currentry, object, MM_Right);

                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }
                        else if (I_MenuLeft())
                        {
                            I_MenuLeftClear();

                            Menu_RunInput_EntryOption_Movement(currentry, object, MM_Left);

                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }
                    }
                        break;
                    case Custom2Col:
                        if (I_MenuLeft() || I_MenuRight())
                        {
                            I_MenuLeftClear();
                            I_MenuRightClear();

                            Menu_RunInput_Menu_Movement(menu, MM_Swap);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }

                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_AdvanceTrigger())
                        {
                            I_AdvanceTriggerClear();

                            Menu_RunInput_EntryCustom2Col_Activate(currentry);

                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }
                        break;
                    case RangeInt32:
                    {
                        auto *object = (MenuRangeInt32_t*)currentry->entry;

                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_SliderLeft())
                        {
                            I_SliderLeftClear();

                            Menu_RunInput_EntryRangeInt32_Movement(currentry, object, MM_Left);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        else if (I_SliderRight())
                        {
                            I_SliderRightClear();

                            Menu_RunInput_EntryRangeInt32_Movement(currentry, object, MM_Right);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        break;
                    }
                    case RangeFloat:
                    {
                        auto *object = (MenuRangeFloat_t*)currentry->entry;

                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_SliderLeft())
                        {
                            I_SliderLeftClear();

                            Menu_RunInput_EntryRangeFloat_Movement(currentry, object, MM_Left);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        else if (I_SliderRight())
                        {
                            I_SliderRightClear();

                            Menu_RunInput_EntryRangeFloat_Movement(currentry, object, MM_Right);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        break;
                    }
#ifdef MENU_ENABLE_RANGEDOUBLE
                    case RangeDouble:
                    {
                        MenuRangeDouble_t *object = (MenuRangeDouble_t*)currentry->entry;

                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_SliderLeft())
                        {
                            I_SliderLeftClear();

                            Menu_RunInput_EntryRangeDouble_Movement(/*currentry, */object, MM_Left);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        else if (I_SliderRight())
                        {
                            I_SliderRightClear();

                            Menu_RunInput_EntryRangeDouble_Movement(/*currentry, */object, MM_Right);

                            S_PlaySound(RR ? 335 : KICK_HIT);
                        }
                        break;
                    }
#endif

                    case String:
                    {
                        if (currentry->flags & MEF_Disabled)
                            break;

                        if (I_AdvanceTrigger())
                        {
                            I_AdvanceTriggerClear();

                            Menu_RunInput_EntryString_Activate(currentry);

                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                        }

                        break;
                    }
                }

                // The main menu on the DN64 title screen has nothing to go back to: B (or a right
                // click) does nothing there. It used to close the menu, leaving an empty title
                // screen until START was pressed. (Escape and START are handled above.)
                if (REALITY && cm->menuID == MENU_MAIN && !(g_player[myconnectindex].ps->gm & MODE_GAME)
                    && !I_EscapeTrigger() && I_ReturnTrigger())
                {
                    I_ReturnTriggerClear();
                }
                else if (I_ReturnTrigger() || I_EscapeTrigger() || Menu_RunInput_MouseReturn())
                {
                    I_ReturnTriggerClear();
                    I_EscapeTriggerClear();
                    m_mousecaught = 1;

                    if (cm->parentID != MENU_CLOSE || (g_player[myconnectindex].ps->gm & MODE_GAME))
                        S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                    Menu_AnimateChange(cm->parentID, cm->parentAnimation);
                }
                else if (KB_KeyPressed(sc_Home))
                {
                    KB_ClearKeyDown(sc_Home);

                    S_PlaySound(RR ? 335 : KICK_HIT);

                    currentry = Menu_RunInput_Menu_Movement(menu, MM_Home);
                }
                else if (KB_KeyPressed(sc_End))
                {
                    KB_ClearKeyDown(sc_End);

                    S_PlaySound(RR ? 335 : KICK_HIT);

                    currentry = Menu_RunInput_Menu_Movement(menu, MM_End);
                }
                else if (I_MenuUp())
                {
                    I_MenuUpClear();

                    S_PlaySound(RR ? 335 : KICK_HIT);

                    currentry = Menu_RunInput_Menu_Movement(menu, MM_Up);
                }
                else if (I_MenuDown())
                {
                    I_MenuDownClear();

                    S_PlaySound(RR ? 335 : KICK_HIT);

                    currentry = Menu_RunInput_Menu_Movement(menu, MM_Down);
                }

                if (currentry != NULL)
                    Menu_PreInput(currentry);
            }
            else if (state == 1)
            {
                if (currentry->type == String)
                {
                    auto *object = (MenuString_t*)currentry->entry;

                    int32_t hitstate = I_EnterText(object->editfield, object->bufsize-1, object->flags);

                    if (hitstate == -1 || Menu_RunInput_MouseReturn())
                    {
                        m_mousecaught = 1;

                        Menu_RunInput_EntryString_Cancel(/*currentry, */object);

                        S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);
                    }
                    else if (hitstate == 1)
                    {
                        Menu_RunInput_EntryString_Submit(/*currentry, */object);

                        S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                    }
                }
            }
            else if (state == 2)
            {
                if (currentry->type == Option)
                {
                    auto *object = (MenuOption_t*)currentry->entry;

                    if (I_ReturnTrigger() || Menu_RunInput_MouseReturn())
                    {
                        I_ReturnTriggerClear();
                        m_mousecaught = 1;

                        S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                        object->options->currentEntry = -1;
                    }
                    else if (I_AdvanceTrigger())
                    {
                        I_AdvanceTriggerClear();

                        if (!Menu_RunInput_EntryOptionList_Activate(currentry, object))
                            S_PlaySound(RR ? 341 : (REALITY ? 0x33 : PISTOL_BODYHIT));
                    }
                    else if (KB_KeyPressed(sc_Home))
                    {
                        KB_ClearKeyDown(sc_Home);

                        S_PlaySound(RR ? 335 : KICK_HIT);

                        Menu_RunInput_EntryOptionList_Movement(object, MM_Home);
                    }
                    else if (KB_KeyPressed(sc_End))
                    {
                        KB_ClearKeyDown(sc_End);

                        S_PlaySound(RR ? 335 : KICK_HIT);

                        Menu_RunInput_EntryOptionList_Movement(object, MM_End);
                    }
                    else if (I_MenuUp())
                    {
                        I_MenuUpClear();

                        S_PlaySound(RR ? 335 : KICK_HIT);

                        Menu_RunInput_EntryOptionList_Movement(object, MM_Up);
                    }
                    else if (I_MenuDown())
                    {
                        I_MenuDownClear();

                        S_PlaySound(RR ? 335 : KICK_HIT);

                        Menu_RunInput_EntryOptionList_Movement(object, MM_Down);
                    }
                }
                else if (currentry->type == Custom2Col)
                {
                    if (I_EscapeTrigger() || Menu_RunInput_MouseReturn())
                    {
                        I_EscapeTriggerClear();
                        m_mousecaught = 1;

                        S_PlaySound(REALITY ? 0x33 : EXITMENUSOUND);

                        ((MenuCustom2Col_t*)currentry->entry)->screenOpen = 0;
                    }
                    else if (Menu_PreCustom2ColScreen(currentry))
                        ((MenuCustom2Col_t*)currentry->entry)->screenOpen = 0;
                }
            }

            break;
        }
    }
}

// For a second after a player opens the pause menu, only that player's pad (or the keyboard)
// works it. A key pressed in the frame that second ends still counts (it used to be dropped):
// that frame is read with the filter still on, and what the others pressed meanwhile is cleared
// after it.
static void Menu_RunInput(Menu_t *cm)
{
    if (REALITY)
        RedSplit_PollGlobalMenuPads();

    int32_t const suppressUntil = g_redSplitPauseMenuInputSuppressUntil;
    int32_t const suppressEnds = REALITY && suppressUntil > 0 && !RedSplit_MenuClockDeadlinePending(suppressUntil, TICRATE);

    Menu_RunInputFiltered(cm);

    // Unless that input closed the menu or a player opened it again.
    if (suppressEnds && g_redSplitPauseMenuInputSuppressUntil == suppressUntil)
    {
        g_redSplitPauseMenuInputSuppressUntil = 0;
        CONTROL_ClearUserInputFilter();
        I_ClearAllInput();
    }
}

// This function MUST NOT RECURSE. That is why Menu_Run is separate.
void M_DisplayMenus(void)
{
    vec2_t origin = { 0, 0 }, previousOrigin = { 0, 0 };

    Net_GetPackets();
    Menu_SaveChangedSettings();

    if ((g_player[myconnectindex].ps->gm&MODE_MENU) == 0)
    {
        walock[TILE_LOADSHOT] = 1;
        return;
    }

    if (!(g_player[myconnectindex].ps->gm&MODE_GAME))
        totalclocklock = totalclock;

    if (!Menu_IsTextInput(m_currentMenu) && KB_KeyPressed(sc_Q))
        Menu_AnimateChange(MENU_QUIT, MA_Advance);

    int32_t mousestatus = mouseReadAbs(&m_mousepos, &g_mouseAbs);
#if !defined EDUKE32_TOUCH_DEVICES
    int32_t const mouseStartupIgnore = mousestatus
        && RedSplit_MenuClockDeadlinePending(m_redSplitMouseStartupIgnoreUntil, RED_SPLIT_MOUSE_STARTUP_IGNORE_TICS);

    if (mouseStartupIgnore)
    {
        m_prevmousepos = m_mousepos;
        m_mousedownpos = m_mousepos;
        m_mousepos_initialized = 1;
    }
#else
    int32_t const mouseStartupIgnore = 0;
#endif
    int32_t const mouseMoved = mousestatus && !mouseStartupIgnore && m_mousepos_initialized
        && (m_mousepos.x != m_prevmousepos.x || m_mousepos.y != m_prevmousepos.y);
    int32_t const mouseClicked = mousestatus
        && (g_mouseClickState == MOUSE_PRESSED || g_mouseClickState == MOUSE_HELD || g_mouseClickState == MOUSE_RELEASED || MOUSE_GetButtons() != 0);
    int32_t suppressMenuInput = 0;
    m_redSplitMouseInputThisFrame = mouseMoved || mouseClicked;

    if (mousestatus && !m_mousepos_initialized)
    {
        m_prevmousepos = m_mousepos;
        m_mousedownpos = m_mousepos;
        m_mousepos_initialized = 1;
    }

    if (mousestatus && g_mouseClickState == MOUSE_PRESSED)
        m_mousedownpos = m_mousepos;

#if !defined EDUKE32_TOUCH_DEVICES
    if (Menu_RealityStartupLogoActive() && (mouseClicked || I_GeneralTrigger()))
    {
        Menu_SkipRealityStartupLogo();
        suppressMenuInput = 1;
    }

    if (m_redSplitMouseConsumeLogoClick)
    {
        suppressMenuInput = 1;
        m_mousecaught = 1;
        I_GeneralTriggerClear();
        I_ReturnTriggerClear();

        if (g_mouseClickState == MOUSE_RELEASED)
        {
            g_mouseClickState = MOUSE_IDLE;
            m_redSplitMouseConsumeLogoClickFrames = max<int32_t>(m_redSplitMouseConsumeLogoClickFrames, 2);
        }
        else if (g_mouseClickState == MOUSE_IDLE && MOUSE_GetButtons() == 0 && m_redSplitMouseConsumeLogoClickFrames > 0)
            --m_redSplitMouseConsumeLogoClickFrames;

        if (g_mouseClickState == MOUSE_IDLE && MOUSE_GetButtons() == 0 && m_redSplitMouseConsumeLogoClickFrames <= 0)
        {
            m_redSplitMouseConsumeLogoClick = 0;
            suppressMenuInput = 0;
        }
    }

    if (!suppressMenuInput && (mouseMoved || mouseClicked))
    {
        m_redSplitMouseHasRealActivity = 1;
        m_mouselastactivity = (int32_t)totalclock;
    }

    if (mousestatus && m_redSplitMouseHoverRefreshTicks > 0)
    {
        m_mousewake_watchpoint = 1;
        m_mouselastactivity = (int32_t)totalclock;
        --m_redSplitMouseHoverRefreshTicks;
    }
#endif

    if (!suppressMenuInput)
        Menu_RunInput(m_currentMenu);

    g_player[myconnectindex].ps->gm &= (0xff-MODE_TYPE);
    // g_player[myconnectindex].ps->fta = 0;

    int32_t const backgroundOK = ud.menubackground && Menu_BlackTranslucentBackgroundOK(g_currentMenu);

    // need EVENT_DISPLAYMENUBACKGROUND here

    if (((g_player[myconnectindex].ps->gm&MODE_GAME) || ud.recstat==2) && backgroundOK)
        videoFadeToBlack(1);

    if (Menu_UpdateScreenOK(g_currentMenu))
        G_UpdateScreenArea();

#if !defined EDUKE32_TOUCH_DEVICES
    if (m_menuchange_watchpoint > 0)
        m_menuchange_watchpoint++;
#endif

    if (totalclock < m_animation.start)
    {
        m_animation.start = 0;
        m_animation.length = 0;
    }

    // Determine animation values.
    if (totalclock < m_animation.start + m_animation.length)
    {
        const int32_t screenwidth = scale(240<<16, xdim, ydim);

        origin.x = mulscale15(screenwidth, m_animation.in(&m_animation));
        previousOrigin.x = mulscale15(screenwidth, m_animation.out(&m_animation));
    }

    if (m_parentMenu && backgroundOK)
    {
        Menu_Run(m_parentMenu, origin);
    }

    // Display the menu, with a transition animation if applicable.
    if (totalclock < m_animation.start + m_animation.length)
    {
        Menu_Run(m_animation.previous, previousOrigin);
        Menu_Run(m_animation.current, origin);
    }
    else
        Menu_Run(m_currentMenu, origin);

#if !defined EDUKE32_TOUCH_DEVICES
    if (m_menuchange_watchpoint >= 3)
        m_menuchange_watchpoint = 0;
#endif

#if !defined EDUKE32_TOUCH_DEVICES
    if (tilesiz[CROSSHAIR].x > 0 && mousestatus)
#else
    if (mousestatus)
#endif
    {
#if !defined EDUKE32_TOUCH_DEVICES
        if (!MOUSEACTIVECONDITION)
            m_mousewake_watchpoint = 1;
#endif

        if (MOUSEACTIVECONDITIONAL(mouseAdvanceClickState()) || mouseMoved || mouseClicked)
        {
            m_prevmousepos = m_mousepos;
            m_mouselastactivity = (int32_t) totalclock;
        }
#if !defined EDUKE32_TOUCH_DEVICES
        else
            m_mousewake_watchpoint = 0;
#endif

        m_mousecaught = 0;
    }
    else
    {
        m_mouselastactivity = -M_MOUSETIMEOUT;

#if !defined EDUKE32_TOUCH_DEVICES
        m_mousewake_watchpoint = 0;
#endif
    }

#ifndef EDUKE32_TOUCH_DEVICES
    // Display the mouse cursor, except on touch devices.
    if (m_redSplitMouseHasRealActivity && MOUSEACTIVECONDITION)
    {
        int32_t a = CROSSHAIR;

        if ((unsigned) a < MAXTILES)
        {
            vec2_t cursorpos = m_mousepos;
            int32_t z = RR ? 32768 : 65536;
            uint8_t p = CROSSHAIR_PAL;
            uint32_t o = 2;

            int32_t alpha = CURSORALPHA;

            rotatesprite_fs_alpha(cursorpos.x, cursorpos.y, z, 0, a, 0, p, o, alpha);
        }
    }
    else
        g_mouseClickState = MOUSE_IDLE;
#endif

    if ((g_player[myconnectindex].ps->gm&MODE_MENU) != MODE_MENU)
    {
        G_UpdateScreenArea();
        CAMERACLOCK = (int32_t) totalclock;
        CAMERADIST = 65536;
    }
}
