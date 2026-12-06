//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// In-game feedback, for development builds only. The whole file is empty unless the build
// defines REDNUKEM_DEVFEEDBACK (MSBuild: -p:RednukemDevFeedback=true); release builds never do.
//
// In a game, N (keyboard) or L3+R3 (both sticks pressed, any pad) asks for a report:
//   - the frame being drawn is captured before it is shown, so the picture has no overlay;
//   - the game then waits inside the editor (no game tics, sounds paused), showing the captured
//     frame with a text box; the mouse (or a stick-driven cursor, A held) draws red marks on it;
//   - Enter (pad: Menu) saves, Esc (pad: B) cancels; the game then goes on from the same tic, with
//     the clock put back where it was.
// A report is a folder named by the local time in feedback/ (UWP: LocalState\feedback), or in the
// folder given by -feedbackdir <path> or the feedback_dir cvar:
//   shot.png    the clean frame
//   marked.png  the frame with the marks (only when there are marks)
//   report.txt  UTF-8: the message, build, map, mode, every player's position, a dn64cam line
// The folder is written as "<name>.partial" and renamed once complete, so a watcher of the folder
// never sees half a report.
// Console (test aids, also dev builds only): feedback (opens the editor), feedback_save "text" (a
// report with no editor), feedback_mark (marks for the next report), feedback_test (the editor,
// saved by itself), feedback_type "keys" (typed into the next editor through SDL's event queue),
// feedback_testsave <ms> (every editor saves itself), feedback_dir <path>.

#include "devfeedback.h"

#ifdef REDNUKEM_DEVFEEDBACK

#include "duke3d.h"
#include "osd.h"
#include "renderlayer.h"
#include "pngwrite.h"
#include "palette.h"
#include "sounds.h"
#include "survival.h"
#include "dukematch.h"

#ifdef USE_OPENGL
# include "glbuild.h"
#endif

#include <time.h>
#include <stdarg.h>

#ifdef EDUKE32_UWP
// platform/UWP/uwp_main.cpp (C++/CX): the system's text input and on-screen keyboard.
extern "C" int         uwp_feedback_text_begin(void);
extern "C" void        uwp_feedback_text_end(void);
extern "C" void        uwp_feedback_text_show(void);
extern "C" int         uwp_feedback_text_poll(char *buf, int size);
extern "C" void        uwp_feedback_text_set(char const *utf8);
extern "C" int         uwp_feedback_keyboard_visible(void);
extern "C" char const *uwp_get_package_version(void);
#endif

extern char textfont[2048];  // the engine's 8x8 code page 437 font (textfont.cpp)

#define FB_MAXTEXT     4000
#define FB_MAXSTROKES  256
#define FB_MAXPOINTS   16384
#define FB_MAXMARKS    32    // feedback_mark strokes waiting for the next report
#define FB_MAXMARKPTS  64

// SDL game controller button bits (gamepadstate_t::buttons)
enum
{
    FB_PAD_A = 0, FB_PAD_B = 1, FB_PAD_X = 2, FB_PAD_Y = 3, FB_PAD_BACK = 4, FB_PAD_START = 6,
    FB_PAD_L3 = 7, FB_PAD_R3 = 8, FB_PAD_LB = 9,
};
#define FB_MAXPADS 8

enum { FB_IDLE, FB_WANT_CAPTURE, FB_EDIT_PENDING };
enum { FB_PHASE_EDIT, FB_PHASE_DONE, FB_PHASE_CLOSING };

struct FbPoint { int16_t x, y; };

static int32_t s_state = FB_IDLE;
static int32_t s_autoSave;           // feedback_save: no editor, saved at the capture
static int32_t s_testMs;             // feedback_test (or feedback_testsave): the editor saves itself
static int32_t s_openPlayer;         // 0-based player who asked
static int32_t s_openPad = -1;       // the pad that asked, -1: keyboard or console
static char    s_message[FB_MAXTEXT];

static uint8_t *s_shot;              // the captured frame, RGB, top row first
static int32_t  s_shotW, s_shotH;

static FbPoint s_points[FB_MAXPOINTS];
static int32_t s_strokeStart[FB_MAXSTROKES];
static int32_t s_strokeCount, s_pointCount;

// feedback_mark: strokes in thousandths of the screen, used by the next report
static int16_t s_markPts[FB_MAXMARKS][FB_MAXMARKPTS][2];
static int32_t s_markLen[FB_MAXMARKS];
static int32_t s_markCount;

static char    s_dir[BMAX_PATH];     // -feedbackdir / feedback_dir; empty: the default
static int32_t s_testSaveMs;         // feedback_testsave: every editor saves itself after this (test aid)

// N and the cheat prefix key (Duke's cheats start with D then N)
static int32_t  s_keyNDown, s_prefixDown;
static uint32_t s_prefixMs;
static int32_t  s_padComboHeld[FB_MAXPADS];

//////////////////////////////////////////////////////////////////////////////
// Small helpers
//////////////////////////////////////////////////////////////////////////////

static uint32_t Fb_Now(void) { return (uint32_t)timerGetTicks(); }

static int32_t Fb_Utf8Len(uint8_t const c)
{
    return c < 0x80 ? 1 : (c >> 5) == 6 ? 2 : (c >> 4) == 14 ? 3 : (c >> 3) == 30 ? 4 : 1;
}

static uint32_t Fb_Utf8Decode(char const *s, int32_t *len)
{
    uint8_t const *p = (uint8_t const *)s;
    int32_t n = Fb_Utf8Len(p[0]);
    uint32_t cp = n == 1 ? p[0] : n == 2 ? (p[0] & 0x1f) : n == 3 ? (p[0] & 0x0f) : (p[0] & 0x07);
    for (int32_t i = 1; i < n; ++i)
    {
        if ((p[i] & 0xc0) != 0x80)
        {
            *len = 1;
            return '?';
        }
        cp = (cp << 6) | (p[i] & 0x3f);
    }
    *len = n;
    return cp;
}

static int32_t Fb_Utf8Count(char const *s, int32_t bytes)
{
    int32_t n = 0;
    for (int32_t i = 0; i < bytes; ++n)
        i += Fb_Utf8Len((uint8_t)s[i]);
    return n;
}

// Unicode to the engine font (code page 437). Capital vowels with an acute accent are not in it.
static uint8_t Fb_Glyph(uint32_t const cp)
{
    if (cp >= 32 && cp < 127)
        return (uint8_t)cp;
    switch (cp)
    {
        case 0xC7: return 0x80; case 0xFC: return 0x81; case 0xE9: return 0x82; case 0xE2: return 0x83;
        case 0xE4: return 0x84; case 0xE0: return 0x85; case 0xE5: return 0x86; case 0xE7: return 0x87;
        case 0xEA: return 0x88; case 0xEB: return 0x89; case 0xE8: return 0x8A; case 0xEF: return 0x8B;
        case 0xEE: return 0x8C; case 0xEC: return 0x8D; case 0xC4: return 0x8E; case 0xC5: return 0x8F;
        case 0xC9: return 0x90; case 0xF4: return 0x93; case 0xF6: return 0x94; case 0xF2: return 0x95;
        case 0xFB: return 0x96; case 0xF9: return 0x97; case 0xFF: return 0x98; case 0xD6: return 0x99;
        case 0xDC: return 0x9A; case 0xE1: return 0xA0; case 0xED: return 0xA1; case 0xF3: return 0xA2;
        case 0xFA: return 0xA3; case 0xF1: return 0xA4; case 0xD1: return 0xA5; case 0xAA: return 0xA6;
        case 0xBA: return 0xA7; case 0xBF: return 0xA8; case 0xA1: return 0xAD; case 0xAB: return 0xAE;
        case 0xBB: return 0xAF; case 0xB0: return 0xF8; case 0xB7: return 0xFA;
        case 0xC1: case 0xC0: case 0xC2: return 'A';
        case 0xCD: case 0xCC: case 0xCE: return 'I';
        case 0xD3: case 0xD2: case 0xD4: return 'O';
        case 0xDA: case 0xD9: case 0xDB: return 'U';
        case 0xC8: case 0xCA: return 'E';
        case 0x20AC: return 'E';
        case 0x2018: case 0x2019: return '\'';
        case 0x201C: case 0x201D: return '"';
        case 0x2013: case 0x2014: return '-';
    }
    return '?';
}

// Removes the last character (UTF-8) of the message.
static void Fb_Backspace(void)
{
    int32_t n = Bstrlen(s_message);
    if (n <= 0)
        return;
    --n;
    while (n > 0 && ((uint8_t)s_message[n] & 0xc0) == 0x80)
        --n;
    s_message[n] = 0;
}

static void Fb_AppendBytes(char const *text, int32_t bytes)
{
    int32_t n = Bstrlen(s_message);
    for (int32_t i = 0; i < bytes && text[i]; ++i)
    {
        char c = text[i];
        if (c == '\r')
            c = '\n';
        if ((uint8_t)c < 32 && c != '\n')
            continue;
        if (n >= FB_MAXTEXT - 5)  // room for a whole UTF-8 character and the terminator
            break;
        s_message[n++] = c;
    }
    s_message[n] = 0;
}

static void Fb_MakeDirs(char const *path)
{
    char buf[BMAX_PATH];
    Bstrncpyz(buf, path, sizeof(buf));
    for (char *p = buf; *p; ++p)
    {
        if ((*p == '/' || *p == '\\') && p > buf && p[-1] != ':')
        {
            char const c = *p;
            *p = 0;
            Bmkdir(buf, S_IRWXU);
            *p = c;
        }
    }
    Bmkdir(buf, S_IRWXU);
}

static int32_t Fb_DirExists(char const *path)
{
    struct Bstat st;
    return !Bstat(path, &st) && (st.st_mode & S_IFMT) == S_IFDIR;
}

static void Fb_BaseDir(char *buf, int32_t size)
{
    if (s_dir[0])
    {
        Bstrncpyz(buf, s_dir, size);
        int32_t n = Bstrlen(buf);
        while (n > 1 && (buf[n - 1] == '/' || buf[n - 1] == '\\') && buf[n - 2] != ':')
            buf[--n] = 0;
        return;
    }
#ifdef EDUKE32_UWP
    if (char const *const local = uwp_get_local_folder())
    {
        Bsnprintf(buf, size, "%s/feedback", local);
        return;
    }
#endif
    Bstrncpyz(buf, "feedback", size);
}

static int32_t Fb_PlayerForPad(int32_t const pad)
{
    for (int32_t i = 0; i < ud.multimode && i < MAXPLAYERS; ++i)
        if (g_redSplitPlayerInput[i] == RN_SPLIT_INPUT_PAD1 + pad)
            return i;
    return myconnectindex;
}

static int32_t Fb_KeyboardPlayer(void)
{
    for (int32_t i = 0; i < ud.multimode && i < MAXPLAYERS; ++i)
        if (g_redSplitPlayerInput[i] == RN_SPLIT_INPUT_KBM)
            return i;
    return myconnectindex;
}

//////////////////////////////////////////////////////////////////////////////
// Marks
//////////////////////////////////////////////////////////////////////////////

static int32_t Fb_StrokeEnd(int32_t const i)
{
    return i + 1 < s_strokeCount ? s_strokeStart[i + 1] : s_pointCount;
}

static void Fb_BeginStroke(int32_t const x, int32_t const y)
{
    if (s_strokeCount >= FB_MAXSTROKES || s_pointCount >= FB_MAXPOINTS)
        return;
    s_strokeStart[s_strokeCount++] = s_pointCount;
    s_points[s_pointCount++] = { (int16_t)x, (int16_t)y };
}

static void Fb_AddPoint(int32_t const x, int32_t const y)
{
    if (s_strokeCount <= 0 || s_pointCount >= FB_MAXPOINTS)
        return;
    FbPoint const &last = s_points[s_pointCount - 1];
    if (klabs(last.x - x) + klabs(last.y - y) < 2)
        return;
    s_points[s_pointCount++] = { (int16_t)x, (int16_t)y };
}

static void Fb_UndoStroke(void)
{
    if (s_strokeCount > 0)
        s_pointCount = s_strokeStart[--s_strokeCount];
}

static void Fb_ClearStrokes(void)
{
    s_strokeCount = s_pointCount = 0;
}

static int32_t Fb_StrokeRadius(void)
{
    return max<int32_t>(2, s_shotH / 270);
}

// feedback_mark strokes, made from the screen size of the capture
static void Fb_TakePendingMarks(void)
{
    for (int32_t m = 0; m < s_markCount; ++m)
    {
        for (int32_t k = 0; k < s_markLen[m]; ++k)
        {
            int32_t const x = clamp<int32_t>(s_markPts[m][k][0] * s_shotW / 1000, 0, s_shotW - 1);
            int32_t const y = clamp<int32_t>(s_markPts[m][k][1] * s_shotH / 1000, 0, s_shotH - 1);
            if (k == 0)
                Fb_BeginStroke(x, y);
            else if (s_pointCount < FB_MAXPOINTS)
                s_points[s_pointCount++] = { (int16_t)x, (int16_t)y };
        }
    }
    s_markCount = 0;
}

// The marks drawn into a copy of the capture (antialiased edges).
static uint8_t *Fb_MakeMarkedImage(void)
{
    int32_t const w = s_shotW, h = s_shotH;
    uint8_t *const out = (uint8_t *)Xmalloc(w * h * 3);
    uint8_t *const cover = (uint8_t *)Xcalloc(1, w * h);
    Bmemcpy(out, s_shot, w * h * 3);

    float const r = (float)Fb_StrokeRadius();
    for (int32_t i = 0; i < s_strokeCount; ++i)
    {
        int32_t const first = s_strokeStart[i], last = Fb_StrokeEnd(i) - 1;
        for (int32_t k = first; k <= last; ++k)
        {
            FbPoint const a = s_points[k], b = s_points[k < last ? k + 1 : k];
            int32_t const x1 = max<int32_t>(0, (int32_t)(min(a.x, b.x) - r - 1)), x2 = min<int32_t>(w - 1, (int32_t)(max(a.x, b.x) + r + 1));
            int32_t const y1 = max<int32_t>(0, (int32_t)(min(a.y, b.y) - r - 1)), y2 = min<int32_t>(h - 1, (int32_t)(max(a.y, b.y) + r + 1));
            float const dx = (float)(b.x - a.x), dy = (float)(b.y - a.y);
            float const len2 = dx * dx + dy * dy;
            for (int32_t y = y1; y <= y2; ++y)
                for (int32_t x = x1; x <= x2; ++x)
                {
                    float t = len2 > 0.f ? ((x - a.x) * dx + (y - a.y) * dy) / len2 : 0.f;
                    t = t < 0.f ? 0.f : t > 1.f ? 1.f : t;
                    float const ex = x - (a.x + t * dx), ey = y - (a.y + t * dy);
                    float const d = sqrtf(ex * ex + ey * ey);
                    float const c = r + 0.5f - d;
                    if (c <= 0.f)
                        continue;
                    uint8_t const cv = c >= 1.f ? 255 : (uint8_t)(c * 255.f);
                    if (cv > cover[y * w + x])
                        cover[y * w + x] = cv;
                }
        }
    }

    for (int32_t i = 0; i < w * h; ++i)
    {
        int32_t const a = cover[i];
        if (!a)
            continue;
        uint8_t *const p = out + i * 3;
        p[0] = (uint8_t)((p[0] * (255 - a) + 255 * a) / 255);
        p[1] = (uint8_t)((p[1] * (255 - a) + 24 * a) / 255);
        p[2] = (uint8_t)((p[2] * (255 - a) + 24 * a) / 255);
    }

    Xfree(cover);
    return out;
}

//////////////////////////////////////////////////////////////////////////////
// Capture
//////////////////////////////////////////////////////////////////////////////

static int32_t Fb_HiColor(void)
{
#ifdef USE_OPENGL
    return videoGetRenderMode() >= REND_POLYMOST && in3dmode();
#else
    return 0;
#endif
}

// The back buffer (or the 8-bit frame) as RGB, top row first.
static uint8_t *Fb_ReadFrame(int32_t *pw, int32_t *ph)
{
    int32_t const w = xdim, h = ydim;
    if (w <= 0 || h <= 0)
        return nullptr;
    uint8_t *const buf = (uint8_t *)Xmalloc(w * h * 3);

#ifdef USE_OPENGL
    if (Fb_HiColor())
    {
        GLint packAlign = 4, packRow = 0;
        glGetIntegerv(GL_PACK_ALIGNMENT, &packAlign);
        glGetIntegerv(GL_PACK_ROW_LENGTH, &packRow);
        glPixelStorei(GL_PACK_ALIGNMENT, 1);
        glPixelStorei(GL_PACK_ROW_LENGTH, 0);
        glReadPixels(0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, buf);
        glPixelStorei(GL_PACK_ALIGNMENT, packAlign);
        glPixelStorei(GL_PACK_ROW_LENGTH, packRow);

        int32_t const line = w * 3;
        uint8_t *const row = (uint8_t *)Xmalloc(line);
        for (int32_t i = 0; i < h / 2; ++i)
        {
            Bmemcpy(row, buf + i * line, line);
            Bmemcpy(buf + i * line, buf + (h - 1 - i) * line, line);
            Bmemcpy(buf + (h - 1 - i) * line, row, line);
        }
        Xfree(row);
    }
    else
#endif
    {
        videoBeginDrawing();
        for (int32_t y = 0; y < h; ++y)
        {
            uint8_t const *const src = (uint8_t const *)frameplace + ylookup[y];
            uint8_t *const dst = buf + y * w * 3;
            for (int32_t x = 0; x < w; ++x)
            {
                palette_t const &c = curpalettefaded[src[x]];
                dst[x * 3 + 0] = c.r;
                dst[x * 3 + 1] = c.g;
                dst[x * 3 + 2] = c.b;
            }
        }
        videoEndDrawing();
    }

    *pw = w;
    *ph = h;
    return buf;
}

//////////////////////////////////////////////////////////////////////////////
// Report
//////////////////////////////////////////////////////////////////////////////

static char    s_report[16384];
static int32_t s_reportLen;

static void Fb_Report(char const *fmt, ...) ATTRIBUTE((format(printf, 1, 2)));
static void Fb_Report(char const *fmt, ...)
{
    if (s_reportLen >= (int32_t)sizeof(s_report) - 1)
        return;
    va_list va;
    va_start(va, fmt);
    int const n = Bvsnprintf(s_report + s_reportLen, sizeof(s_report) - s_reportLen, fmt, va);
    va_end(va);
    if (n > 0)
        s_reportLen = min<int32_t>(s_reportLen + n, sizeof(s_report) - 1);
}

static char const *Fb_InputName(int32_t const playerNum, char *buf, int32_t size)
{
    if (DukeMatch_IsBot(playerNum))
        return "bot";
    int32_t const source = g_redSplitPlayerInput[playerNum];
    if (source == RN_SPLIT_INPUT_KBM)
        return "keyboard/mouse";
    if (source >= RN_SPLIT_INPUT_PAD1 && source <= RN_SPLIT_INPUT_PAD5)
    {
        Bsnprintf(buf, size, "pad %d", source - RN_SPLIT_INPUT_PAD1 + 1);
        return buf;
    }
    return "no input";
}

static void Fb_BuildReport(char const *folderName, int32_t const haveMarked, int32_t const haveUi)
{
    s_reportLen = 0;

    // Message first: what the tester wrote, as typed (newlines kept).
    Fb_Report("Message:\r\n");
    if (s_message[0])
    {
        for (char const *p = s_message; *p; ++p)
        {
            if (*p == '\n')
                Fb_Report("\r\n");
            else
                Fb_Report("%c", *p);
        }
        Fb_Report("\r\n");
    }
    else
        Fb_Report("(none)\r\n");
    Fb_Report("\r\n");

    char version[64];
    DevFeedback_GetGameVersion(version, sizeof(version));
#if defined EDUKE32_UWP
    char platform[96];
    Bsnprintf(platform, sizeof(platform), "UWP/Xbox package %s", uwp_get_package_version());
#elif defined _WIN64
    char const *const platform = "Windows x64";
#elif defined _WIN32
    char const *const platform = "Windows x86";
#else
    char const *const platform = "other";
#endif
    char rev[48] = "";
    if (s_buildRev[0] && !Bstrchr(s_buildRev, '?'))
        Bsnprintf(rev, sizeof(rev), ", rev %s", s_buildRev);
    Fb_Report("Build: Duke Nukem 64 split-screen (" APPNAME ") %s, dev feedback build, %s%s, compiled %s\r\n", version, platform, rev,
              s_buildTimestamp);

    int32_t const mapIndex = ud.volume_number * MAXLEVELS + ud.level_number;
    char const *const levelName = (unsigned)mapIndex < ARRAY_SIZE(g_mapInfo) && g_mapInfo[mapIndex].name ? g_mapInfo[mapIndex].name : "";
    char const *const mapFile = (unsigned)mapIndex < ARRAY_SIZE(g_mapInfo) && g_mapInfo[mapIndex].filename ? g_mapInfo[mapIndex].filename : "";
    Fb_Report("Map: file \"%s\"%s%s%s, level \"%s\", episode %d, level %d (E%dL%d), skill %d\r\n",
              currentboardfilename[0] ? currentboardfilename : mapFile[0] ? mapFile : "(from the ROM)",
              currentboardfilename[0] && mapFile[0] ? " (level table: \"" : "", currentboardfilename[0] && mapFile[0] ? mapFile : "",
              currentboardfilename[0] && mapFile[0] ? "\")" : "", levelName, ud.volume_number + 1, ud.level_number + 1,
              ud.volume_number + 1, ud.level_number + 1, ud.player_skill);

    if (g_survivalMode)
        Fb_Report("Mode: Survival\r\n");
    else if (g_redSplitDukeMatchMode)
        Fb_Report("Mode: Duke Match (type %d, %d human(s), %d bot(s))\r\n", g_redSplitDukeMatchType, g_redSplitDukeMatchHumanPlayers,
                  g_redSplitDukeMatchBots);
    else if (ud.multimode > 1)
        Fb_Report("Mode: co-op (campaign, ud.coop %d)\r\n", ud.coop);
    else
        Fb_Report("Mode: campaign\r\n");

    char inputName[16];
    Fb_Report("Players: %d, opened by player %d (%s)\r\n", ud.multimode, s_openPlayer + 1,
              s_openPad >= 0 ? (Bsnprintf(inputName, sizeof(inputName), "pad %d", s_openPad + 1), inputName)
              : s_testMs ? "console test" : s_autoSave ? "console" : "keyboard");

    for (int32_t i = 0; i < ud.multimode && i < MAXPLAYERS; ++i)
    {
        DukePlayer_t const *const ps = g_player[i].ps;
        if (!ps)
            continue;
        int32_t const health = ps->i >= 0 ? sprite[ps->i].extra : 0;
        Fb_Report("Player %d: x %d y %d z %d ang %d horiz %d sector %d (horizoff %d, health %d, %s)\r\n", i + 1, ps->pos.x, ps->pos.y,
                  ps->pos.z, fix16_to_int(ps->q16ang) & 2047, fix16_to_int(ps->q16horiz), ps->cursectnum,
                  fix16_to_int(ps->q16horizoff), health, Fb_InputName(i, inputName, sizeof(inputName)));
    }

    // dn64cam x y z ang horiz player (newep-mall branch): the view of the player who asked.
    if (DukePlayer_t const *const ps = g_player[s_openPlayer].ps)
        Fb_Report("Repro: dn64cam %d %d %d %d %d %d\r\n", ps->pos.x, ps->pos.y, ps->pos.z, fix16_to_int(ps->q16ang) & 2047,
                  fix16_to_int(ps->q16horiz + ps->q16horizoff), s_openPlayer + 1);

    int32_t const par = g_player[s_openPlayer].ps ? g_player[s_openPlayer].ps->player_par : 0;
    Fb_Report("Game clock: level time %d:%02d.%02d (%d tics of 1/%d s), lockclock %d, totalclock %d\r\n", par / (REALGAMETICSPERSEC * 60),
              (par / REALGAMETICSPERSEC) % 60, (par % REALGAMETICSPERSEC) * 100 / REALGAMETICSPERSEC, par, REALGAMETICSPERSEC,
              (int32_t)lockclock, (int32_t)totalclock);

    time_t const now = time(nullptr);
    struct tm const *const lt = localtime(&now);
    if (lt)
        Fb_Report("Local time: %04d-%02d-%02d %02d:%02d:%02d\r\n", lt->tm_year + 1900, lt->tm_mon + 1, lt->tm_mday, lt->tm_hour, lt->tm_min,
                  lt->tm_sec);

    Fb_Report("Screen: %dx%d, renderer %d; files: shot.png%s%s; marks %d; report %s\r\n", s_shotW, s_shotH, videoGetRenderMode(),
              haveMarked ? ", marked.png" : "", haveUi ? ", ui.png" : "", s_strokeCount, folderName);
}

static int32_t Fb_WritePng(char const *path, uint8_t const *rgb, int32_t w, int32_t h)
{
    buildvfs_FILE fp = buildvfs_fopen_write(path);
    if (fp == nullptr)
        return -1;
    png_write(fp, w, h, PNG_TRUECOLOR, rgb);
    buildvfs_fclose(fp);
    return 0;
}

// Writes the report folder. Returns 0 and the folder's path, or -1 with the reason in path.
static int32_t Fb_SaveReport(char *path, int32_t const size, uint8_t const *uiShot)
{
    char base[BMAX_PATH];
    Fb_BaseDir(base, sizeof(base));
    if (!Fb_DirExists(base))
        Fb_MakeDirs(base);
    if (!Fb_DirExists(base))
    {
        Bsnprintf(path, size, "cannot create %s", base);
        return -1;
    }

    char name[64] = "report";
    time_t const now = time(nullptr);
    if (struct tm const *const lt = localtime(&now))
        Bsnprintf(name, sizeof(name), "%04d-%02d-%02d_%02d-%02d-%02d", lt->tm_year + 1900, lt->tm_mon + 1, lt->tm_mday, lt->tm_hour,
                  lt->tm_min, lt->tm_sec);

    char finalDir[BMAX_PATH], partialDir[BMAX_PATH];
    for (int32_t n = 1;; ++n)
    {
        if (n == 1)
            Bsnprintf(finalDir, sizeof(finalDir), "%s/%s", base, name);
        else
            Bsnprintf(finalDir, sizeof(finalDir), "%s/%s_%d", base, name, n);
        Bsnprintf(partialDir, sizeof(partialDir), "%s.partial", finalDir);
        if (!Fb_DirExists(finalDir) && !Fb_DirExists(partialDir))
            break;
        if (n > 99)
        {
            Bsnprintf(path, size, "too many reports named %s", name);
            return -1;
        }
    }

    Bmkdir(partialDir, S_IRWXU);
    if (!Fb_DirExists(partialDir))
    {
        Bsnprintf(path, size, "cannot create %s", partialDir);
        return -1;
    }

    char file[BMAX_PATH];
    Bsnprintf(file, sizeof(file), "%s/shot.png", partialDir);
    if (Fb_WritePng(file, s_shot, s_shotW, s_shotH))
    {
        Bsnprintf(path, size, "cannot write %s", file);
        return -1;
    }

    int32_t const haveMarked = s_strokeCount > 0;
    if (haveMarked)
    {
        uint8_t *const marked = Fb_MakeMarkedImage();
        Bsnprintf(file, sizeof(file), "%s/marked.png", partialDir);
        int32_t const err = Fb_WritePng(file, marked, s_shotW, s_shotH);
        Xfree(marked);
        if (err)
        {
            Bsnprintf(path, size, "cannot write %s", file);
            return -1;
        }
    }

    if (uiShot)
    {
        Bsnprintf(file, sizeof(file), "%s/ui.png", partialDir);
        Fb_WritePng(file, uiShot, s_shotW, s_shotH);
    }

    char const *slash = Bstrrchr(finalDir, '/');
    Fb_BuildReport(slash ? slash + 1 : finalDir, haveMarked, uiShot != nullptr);
    Bsnprintf(file, sizeof(file), "%s/report.txt", partialDir);
    buildvfs_FILE fp = buildvfs_fopen_write(file);
    if (fp == nullptr)
    {
        Bsnprintf(path, size, "cannot write %s", file);
        return -1;
    }
    buildvfs_fwrite(s_report, 1, s_reportLen, fp);
    buildvfs_fclose(fp);

    if (rename(partialDir, finalDir) != 0)
    {
        // Complete but not renamed: still a report, under its .partial name.
        Bstrncpyz(path, partialDir, size);
        return 0;
    }

    Bstrncpyz(path, finalDir, size);
    return 0;
}

//////////////////////////////////////////////////////////////////////////////
// Editor drawing (legacy OpenGL, every state put back afterwards)
//////////////////////////////////////////////////////////////////////////////

#ifdef USE_OPENGL

static GLuint s_shotTex, s_fontTex;

struct FbGLSaved
{
    GLint program, activeTex, tex0, sampler0;
};

static void Fb_GLBegin(FbGLSaved &sv)
{
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glPushClientAttrib(GL_CLIENT_ALL_ATTRIB_BITS);

    sv.program = 0;
    sv.activeTex = GL_TEXTURE0;
    sv.tex0 = 0;
    sv.sampler0 = 0;
    glGetIntegerv(GL_CURRENT_PROGRAM, &sv.program);
    glGetIntegerv(GL_ACTIVE_TEXTURE, &sv.activeTex);

    for (int32_t unit = 1; unit < 4; ++unit)
    {
        glActiveTexture(GL_TEXTURE0 + unit);
        glDisable(GL_TEXTURE_1D);
        glDisable(GL_TEXTURE_2D);
        glDisable(GL_TEXTURE_3D);
        glDisable(GL_TEXTURE_CUBE_MAP);
    }
    glActiveTexture(GL_TEXTURE0);
    glGetIntegerv(GL_TEXTURE_BINDING_2D, &sv.tex0);
    if (glBindSampler)
    {
        glGetIntegerv(GL_SAMPLER_BINDING, &sv.sampler0);
        glBindSampler(0, 0);
    }
    glUseProgram(0);

    glMatrixMode(GL_TEXTURE);
    glPushMatrix();
    glLoadIdentity();
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0, xdim, ydim, 0, -1, 1);
    glViewport(0, 0, xdim, ydim);

    glDisable(GL_SCISSOR_TEST);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_STENCIL_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_LOGIC_OP);
    glDisable(GL_TEXTURE_1D);
    glDisable(GL_TEXTURE_3D);
    glDisable(GL_TEXTURE_CUBE_MAP);
    glDisable(GL_TEXTURE_GEN_S);
    glDisable(GL_TEXTURE_GEN_T);
    glDisable(GL_TEXTURE_GEN_R);
    glDisable(GL_TEXTURE_GEN_Q);
    glDepthMask(GL_FALSE);
    glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
    glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS, 0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS, 0);
}

static void Fb_GLEnd(FbGLSaved const &sv)
{
    glActiveTexture(GL_TEXTURE0);
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glMatrixMode(GL_MODELVIEW);
    glPopMatrix();
    glMatrixMode(GL_TEXTURE);
    glPopMatrix();

    glBindTexture(GL_TEXTURE_2D, sv.tex0);
    if (glBindSampler)
        glBindSampler(0, sv.sampler0);
    glUseProgram(sv.program);

    glPopClientAttrib();
    glPopAttrib();
    glActiveTexture(sv.activeTex);

    static int32_t reported;
    GLenum const err = glGetError();
    while (glGetError() != GL_NO_ERROR) {}
    if (err != GL_NO_ERROR && !reported)
    {
        reported = 1;
        OSD_Printf("feedback: OpenGL error 0x%x in the editor drawing\n", err);
    }
}

static void Fb_CreateTextures(void)
{
    FbGLSaved sv;
    Fb_GLBegin(sv);

    glGenTextures(1, &s_shotTex);
    glBindTexture(GL_TEXTURE_2D, s_shotTex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB8, s_shotW, s_shotH, 0, GL_RGB, GL_UNSIGNED_BYTE, s_shot);

    // 16x16 glyphs of 8x8, white with the glyph in the alpha
    uint8_t *const font = (uint8_t *)Xcalloc(1, 128 * 128 * 4);
    for (int32_t g = 0; g < 256; ++g)
        for (int32_t row = 0; row < 8; ++row)
        {
            uint8_t const bits = (uint8_t)textfont[g * 8 + row];
            for (int32_t col = 0; col < 8; ++col)
            {
                uint8_t *const p = font + (((g >> 4) * 8 + row) * 128 + (g & 15) * 8 + col) * 4;
                p[0] = p[1] = p[2] = 255;
                p[3] = (bits & (0x80 >> col)) ? 255 : 0;
            }
        }
    glGenTextures(1, &s_fontTex);
    glBindTexture(GL_TEXTURE_2D, s_fontTex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 128, 128, 0, GL_RGBA, GL_UNSIGNED_BYTE, font);
    Xfree(font);

    Fb_GLEnd(sv);
}

static void Fb_DeleteTextures(void)
{
    if (s_shotTex)
        glDeleteTextures(1, &s_shotTex);
    if (s_fontTex)
        glDeleteTextures(1, &s_fontTex);
    s_shotTex = s_fontTex = 0;
}

static void Fb_Color(uint32_t const rgba)
{
    glColor4ub(rgba >> 24, (rgba >> 16) & 255, (rgba >> 8) & 255, rgba & 255);
}

static void Fb_Rect(float x1, float y1, float x2, float y2, uint32_t const rgba)
{
    glDisable(GL_TEXTURE_2D);
    Fb_Color(rgba);
    glBegin(GL_QUADS);
    glVertex2f(x1, y1);
    glVertex2f(x2, y1);
    glVertex2f(x2, y2);
    glVertex2f(x1, y2);
    glEnd();
}

static void Fb_Frame(float x1, float y1, float x2, float y2, float t, uint32_t const rgba)
{
    Fb_Rect(x1, y1, x2, y1 + t, rgba);
    Fb_Rect(x1, y2 - t, x2, y2, rgba);
    Fb_Rect(x1, y1, x1 + t, y2, rgba);
    Fb_Rect(x2 - t, y1, x2, y2, rgba);
}

// UTF-8 text, 8x8 glyphs times scale
static void Fb_Text(int32_t x, int32_t const y, int32_t const scale, char const *text, int32_t bytes, uint32_t const rgba)
{
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D, s_fontTex);
    Fb_Color(rgba);
    glBegin(GL_QUADS);
    int32_t const size = 8 * scale;
    for (int32_t i = 0; i < bytes && text[i];)
    {
        int32_t len;
        uint32_t const cp = Fb_Utf8Decode(text + i, &len);
        i += len;
        uint8_t const g = Fb_Glyph(cp);
        if (g != ' ')
        {
            float const u0 = (g & 15) / 16.f, v0 = (g >> 4) / 16.f, u1 = u0 + 1 / 16.f, v1 = v0 + 1 / 16.f;
            glTexCoord2f(u0, v0); glVertex2i(x, y);
            glTexCoord2f(u1, v0); glVertex2i(x + size, y);
            glTexCoord2f(u1, v1); glVertex2i(x + size, y + size);
            glTexCoord2f(u0, v1); glVertex2i(x, y + size);
        }
        x += size;
    }
    glEnd();
}

static void Fb_Disc(float const x, float const y, float const r, uint32_t const rgba)
{
    glDisable(GL_TEXTURE_2D);
    Fb_Color(rgba);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2f(x, y);
    for (int32_t i = 0; i <= 12; ++i)
    {
        float const a = i * (2.f * 3.14159265f / 12.f);
        glVertex2f(x + cosf(a) * r, y + sinf(a) * r);
    }
    glEnd();
}

static void Fb_Segment(float x1, float y1, float x2, float y2, float const r, uint32_t const rgba)
{
    float dx = x2 - x1, dy = y2 - y1;
    float const len = sqrtf(dx * dx + dy * dy);
    if (len < 0.01f)
        return;
    dx = dx / len * r;
    dy = dy / len * r;
    glDisable(GL_TEXTURE_2D);
    Fb_Color(rgba);
    glBegin(GL_QUADS);
    glVertex2f(x1 - dy, y1 + dx);
    glVertex2f(x2 - dy, y2 + dx);
    glVertex2f(x2 + dy, y2 - dx);
    glVertex2f(x1 + dy, y1 - dx);
    glEnd();
}

#endif  // USE_OPENGL

//////////////////////////////////////////////////////////////////////////////
// Text layout
//////////////////////////////////////////////////////////////////////////////

struct FbLine { int32_t start, end; };

static FbLine s_lines[FB_MAXTEXT + 1];

// Word-wrapped lines of at most cols characters; the last line is always there (maybe empty).
static int32_t Fb_WrapText(char const *const text, int32_t const cols, FbLine *const lines, int32_t const maxLines)
{
    int32_t n = 0, i = 0, lineStart = 0, col = 0, lastSpace = -1;
    int32_t const len = Bstrlen(text);

    while (n < maxLines)
    {
        if (i >= len)
        {
            lines[n++] = { lineStart, len };
            break;
        }
        uint8_t const c = (uint8_t)text[i];
        if (c == '\n')
        {
            lines[n++] = { lineStart, i };
            lineStart = ++i;
            col = 0;
            lastSpace = -1;
            continue;
        }
        if (col >= cols)
        {
            if (c == ' ')
            {
                lines[n++] = { lineStart, i };
                lineStart = ++i;
                col = 0;
            }
            else if (lastSpace > lineStart)
            {
                lines[n++] = { lineStart, lastSpace };
                lineStart = lastSpace + 1;
                col = Fb_Utf8Count(text + lineStart, i - lineStart);
            }
            else
            {
                lines[n++] = { lineStart, i };
                lineStart = i;
                col = 0;
            }
            lastSpace = -1;
            continue;
        }
        if (c == ' ')
            lastSpace = i;
        ++col;
        i += Fb_Utf8Len(c);
    }
    return n;
}

//////////////////////////////////////////////////////////////////////////////
// Editor
//////////////////////////////////////////////////////////////////////////////

#define FB_UTF8_N_TILDE "\xC3\xB1"
#define FB_UTF8_A_ACUTE "\xC3\xA1"
#define FB_UTF8_I_ACUTE "\xC3\xAD"
#define FB_UTF8_U_ACUTE "\xC3\xBA"
#define FB_UTF8_DOT     " \xC2\xB7 "

static char const s_hintKeys[] =
    "Enter guardar" FB_UTF8_DOT "May" FB_UTF8_U_ACUTE "s+Enter l" FB_UTF8_I_ACUTE "nea" FB_UTF8_DOT "Esc cancelar" FB_UTF8_DOT
    "Rat" "\xC3\xB3" "n marca (der. deshace)" FB_UTF8_DOT "Ctrl+Z deshacer" FB_UTF8_DOT "Ctrl+X borrar marcas" FB_UTF8_DOT "Tab mover caja";
static char const s_hintPad[] =
    "A marcar" FB_UTF8_DOT "X deshacer" FB_UTF8_DOT "LB borrar marcas" FB_UTF8_DOT
#ifdef EDUKE32_UWP
    "Y teclado" FB_UTF8_DOT
#endif
    "Vista mover caja" FB_UTF8_DOT "Men" FB_UTF8_U_ACUTE " guardar" FB_UTF8_DOT "B cancelar"
#ifndef EDUKE32_UWP
    FB_UTF8_DOT "texto con el teclado"
#endif
    ;

struct FbEditor
{
    int32_t phase;
    int32_t boxTop;              // the text box at the top of the screen (Tab / View)
    int32_t drawingMouse, drawingPad;
    int32_t cursorX, cursorY;    // screen
    float   padX, padY;          // the stick-driven cursor, screen
    int32_t padCursor;           // the pad moved the cursor last: draw ours
    int32_t lastMouseX, lastMouseY;
    uint32_t padHeld;            // buttons held on the previous frame (any pad)
    uint32_t padLatched;         // buttons held when the editor opened or the keyboard closed
    int32_t prevMouseBits;
    uint32_t lastMs, doneUntilMs, closingSinceMs, openedMs;
    int32_t uwpText;             // the UWP system text input is up
    uint32_t keyboardSeenMs;     // the on-screen keyboard was last seen up then
    int32_t saved;               // 1 saved, -1 failed
    char    result[BMAX_PATH];
    uint8_t *uiShot;             // feedback_test / feedback_type: the editor as shown
    int32_t uiShotTaken;
};

static FbEditor s_ed;

// feedback_type (test aid): keys and mouse events for the next editor, pushed into SDL's queue one
// per pass of the editor loop, so they take the same path as real typing and drawing.
enum { FB_TYPE_TEXT, FB_TYPE_KEY, FB_TYPE_MOTION, FB_TYPE_BUTTON };

struct FbTypeEv
{
    uint8_t kind, down, uiShot;
    uint16_t mod;
    int32_t code;      // scan code (key) or button
    int16_t x, y;      // thousandths of the window (mouse)
    char    text[8];   // one UTF-8 character
};

#define FB_MAXTYPE 2048
static FbTypeEv s_type[FB_MAXTYPE];
static int32_t  s_typeCount, s_typeHead;

static void Fb_PushTypeEvent(FbTypeEv const &t)
{
    SDL_Event ev;
    Bmemset(&ev, 0, sizeof(ev));
    int32_t const x = t.x * max<int32_t>(1, xres) / 1000, y = t.y * max<int32_t>(1, yres) / 1000;
    switch (t.kind)
    {
        case FB_TYPE_TEXT:
            ev.type = SDL_TEXTINPUT;
            Bstrncpyz(ev.text.text, t.text, sizeof(ev.text.text));
            break;
        case FB_TYPE_KEY:
            ev.type = t.down ? SDL_KEYDOWN : SDL_KEYUP;
            ev.key.state = t.down ? SDL_PRESSED : SDL_RELEASED;
            ev.key.keysym.scancode = (SDL_Scancode)t.code;
            ev.key.keysym.sym = SDL_GetKeyFromScancode((SDL_Scancode)t.code);
            ev.key.keysym.mod = t.mod;
            break;
        case FB_TYPE_MOTION:
            ev.type = SDL_MOUSEMOTION;
            ev.motion.x = x;
            ev.motion.y = y;
            break;
        case FB_TYPE_BUTTON:
            ev.type = t.down ? SDL_MOUSEBUTTONDOWN : SDL_MOUSEBUTTONUP;
            ev.button.button = (uint8_t)t.code;
            ev.button.state = t.down ? SDL_PRESSED : SDL_RELEASED;
            ev.button.clicks = 1;
            ev.button.x = x;
            ev.button.y = y;
            break;
    }
    SDL_PushEvent(&ev);
}

static FbTypeEv *Fb_AddType(uint8_t const kind)
{
    if (s_typeCount >= FB_MAXTYPE)
        return nullptr;
    FbTypeEv *const t = &s_type[s_typeCount++];
    Bmemset(t, 0, sizeof(*t));
    t->kind = kind;
    return t;
}

static void Fb_AddKey(int32_t const scan, uint16_t const mod, int32_t const down)
{
    if (FbTypeEv *const t = Fb_AddType(FB_TYPE_KEY))
        t->code = scan, t->mod = mod, t->down = (uint8_t)down;
}

static void Fb_AddTap(int32_t const scan, uint16_t const mod)
{
    Fb_AddKey(scan, mod, 1);
    Fb_AddKey(scan, mod, 0);
}

static void Fb_AddMouse(uint8_t const kind, int32_t const button, int32_t const down, int32_t const x, int32_t const y)
{
    if (FbTypeEv *const t = Fb_AddType(kind))
        t->code = button, t->down = (uint8_t)down, t->x = (int16_t)x, t->y = (int16_t)y;
}

// The script: text is typed as it is, except
//   ~ Backspace   \n Shift+Enter (a new line)   | Enter (save; ui.png is taken just before)   ^ Esc
//   { Ctrl+Z      } Ctrl+X       > Tab           < right click (takes the last mark back)
//   [x1 y1 x2 y2 ...] a left-button drag through these points, in thousandths of the window
static void Fb_ParseTypeScript(char const *s)
{
    s_typeCount = s_typeHead = 0;
    while (*s)
    {
        char const c = *s;
        if (c == '[')
        {
            int32_t pts[64], n = 0;
            ++s;
            while (*s && *s != ']')
            {
                while (*s == ' ')
                    ++s;
                if (*s == ']' || !*s)
                    break;
                if (n < 64)
                    pts[n++] = clamp<int32_t>(Batol(s), 0, 1000);
                while (*s && *s != ' ' && *s != ']')
                    ++s;
            }
            if (*s == ']')
                ++s;
            n &= ~1;
            for (int32_t k = 0; k + 1 < n; k += 2)
            {
                if (k == 0)
                {
                    Fb_AddMouse(FB_TYPE_MOTION, 0, 0, pts[0], pts[1]);
                    Fb_AddMouse(FB_TYPE_BUTTON, SDL_BUTTON_LEFT, 1, pts[0], pts[1]);
                    continue;
                }
                for (int32_t step = 1; step <= 8; ++step)  // a few motion events on the way
                    Fb_AddMouse(FB_TYPE_MOTION, 0, 0, pts[k - 2] + (pts[k] - pts[k - 2]) * step / 8,
                                pts[k - 1] + (pts[k + 1] - pts[k - 1]) * step / 8);
            }
            if (n >= 2)
                Fb_AddMouse(FB_TYPE_BUTTON, SDL_BUTTON_LEFT, 0, pts[n - 2], pts[n - 1]);
            continue;
        }
        switch (c)
        {
            case '~': Fb_AddTap(SDL_SCANCODE_BACKSPACE, 0); break;
            case '\n':
                Fb_AddKey(SDL_SCANCODE_LSHIFT, KMOD_LSHIFT, 1);
                Fb_AddTap(SDL_SCANCODE_RETURN, KMOD_LSHIFT);
                Fb_AddKey(SDL_SCANCODE_LSHIFT, 0, 0);
                break;
            case '|':
                Fb_AddTap(SDL_SCANCODE_RETURN, 0);
                if (s_typeCount >= 2)
                    s_type[s_typeCount - 2].uiShot = 1;
                break;
            case '^': Fb_AddTap(SDL_SCANCODE_ESCAPE, 0); break;
            case '{': Fb_AddTap(SDL_SCANCODE_Z, KMOD_LCTRL); break;
            case '}': Fb_AddTap(SDL_SCANCODE_X, KMOD_LCTRL); break;
            case '>': Fb_AddTap(SDL_SCANCODE_TAB, 0); break;
            case '<':
                Fb_AddMouse(FB_TYPE_BUTTON, SDL_BUTTON_RIGHT, 1, 500, 500);
                Fb_AddMouse(FB_TYPE_BUTTON, SDL_BUTTON_RIGHT, 0, 500, 500);
                break;
            default:
            {
                int32_t const len = Fb_Utf8Len((uint8_t)c);
                if (FbTypeEv *const t = Fb_AddType(FB_TYPE_TEXT))
                    for (int32_t i = 0; i < len && s[i]; ++i)
                        t->text[i] = s[i];
                s += len;
                continue;
            }
        }
        ++s;
    }
}

static int32_t Fb_ImageX(int32_t const sx) { return clamp<int32_t>(sx * s_shotW / max<int32_t>(1, xdim), 0, s_shotW - 1); }
static int32_t Fb_ImageY(int32_t const sy) { return clamp<int32_t>(sy * s_shotH / max<int32_t>(1, ydim), 0, s_shotH - 1); }

#ifdef USE_OPENGL
static void Fb_DrawEditor(void)
{
    FbGLSaved sv;
    Fb_GLBegin(sv);

    // the captured frame
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D, s_shotTex);
    glColor4ub(255, 255, 255, 255);
    glBegin(GL_QUADS);
    glTexCoord2f(0.f, 0.f); glVertex2i(0, 0);
    glTexCoord2f(1.f, 0.f); glVertex2i(xdim, 0);
    glTexCoord2f(1.f, 1.f); glVertex2i(xdim, ydim);
    glTexCoord2f(0.f, 1.f); glVertex2i(0, ydim);
    glEnd();

    // the marks
    float const sx = (float)xdim / s_shotW, sy = (float)ydim / s_shotH;
    float const r = Fb_StrokeRadius() * sx;
    uint32_t const red = 0xff1818ffu;
    for (int32_t i = 0; i < s_strokeCount; ++i)
    {
        int32_t const first = s_strokeStart[i], end = Fb_StrokeEnd(i);
        for (int32_t k = first; k < end; ++k)
        {
            Fb_Disc(s_points[k].x * sx, s_points[k].y * sy, r, red);
            if (k + 1 < end)
                Fb_Segment(s_points[k].x * sx, s_points[k].y * sy, s_points[k + 1].x * sx, s_points[k + 1].y * sy, r, red);
        }
    }

    int32_t const s = max<int32_t>(1, (ydim + 180) / 360);
    int32_t const cell = 8 * s, lineH = cell + 2 * s;
    int32_t const margin = max<int32_t>(8, cell), pad = max<int32_t>(4, cell / 2);
    int32_t const boxW = xdim - 2 * margin, innerW = boxW - 2 * pad;

    if (s_ed.phase == FB_PHASE_EDIT)
    {
        int32_t const cols = max<int32_t>(10, innerW / cell - 1);

        char const *const hint = s_openPad >= 0 ? s_hintPad : s_hintKeys;
        int32_t const hintChars = Fb_Utf8Count(hint, Bstrlen(hint));
        // one line at the text's size if it fits, else wrapped a size smaller (still readable)
        int32_t const hs = hintChars * 8 * s <= innerW ? s : max<int32_t>(1, s - 1);
        static FbLine hintLines[8];
        int32_t const hintCount = Fb_WrapText(hint, max<int32_t>(10, innerW / (8 * hs)), hintLines, 8);
        int32_t const hintLineH = 8 * hs + 2 * hs;

        int32_t const textRows = 4;
        int32_t const boxH = pad + lineH + 2 * s + textRows * lineH + 2 * s + hintCount * hintLineH + pad;
        int32_t const boxX = margin, boxY = s_ed.boxTop ? margin : ydim - margin - boxH;

        Fb_Rect((float)boxX, (float)boxY, (float)(boxX + boxW), (float)(boxY + boxH), 0x000000c0u);
        Fb_Frame((float)boxX, (float)boxY, (float)(boxX + boxW), (float)(boxY + boxH), (float)max<int32_t>(1, s), 0xd02828ffu);

        // header
        char header[256];
        int32_t const mapIndex = ud.volume_number * MAXLEVELS + ud.level_number;
        char const *const levelName = (unsigned)mapIndex < ARRAY_SIZE(g_mapInfo) && g_mapInfo[mapIndex].name ? g_mapInfo[mapIndex].name : "";
        Bsnprintf(header, sizeof(header), "FEEDBACK" FB_UTF8_DOT "P%d" FB_UTF8_DOT "E%dL%d %s" FB_UTF8_DOT "%d marca%s", s_openPlayer + 1,
                  ud.volume_number + 1, ud.level_number + 1, levelName, s_strokeCount, s_strokeCount == 1 ? "" : "s");
        int32_t const headerBytes = Bstrlen(header);
        int32_t headerCut = headerBytes;
        if (Fb_Utf8Count(header, headerBytes) > cols)
        {
            headerCut = 0;
            for (int32_t c = 0; c < cols && headerCut < headerBytes; ++c)
                headerCut += Fb_Utf8Len((uint8_t)header[headerCut]);
        }
        int32_t y = boxY + pad;
        Fb_Text(boxX + pad, y, s, header, headerCut, 0xffd850ffu);
        y += lineH + 2 * s;

        // message: the last lines
        int32_t const lineCount = Fb_WrapText(s_message, cols, s_lines, ARRAY_SIZE(s_lines));
        int32_t const firstLine = max<int32_t>(0, lineCount - textRows);
        for (int32_t l = firstLine; l < lineCount; ++l)
        {
            Fb_Text(boxX + pad, y + (l - firstLine) * lineH, s, s_message + s_lines[l].start, s_lines[l].end - s_lines[l].start, 0xffffffffu);
        }
        if (!s_message[0])
            Fb_Text(boxX + pad + cell, y, s, "(escribe aqu" FB_UTF8_I_ACUTE ")", 64, 0x808080ffu);
        if ((Fb_Now() / 450) & 1)
        {
            FbLine const &last = s_lines[lineCount - 1];
            int32_t const col = Fb_Utf8Count(s_message + last.start, last.end - last.start);
            Fb_Rect((float)(boxX + pad + col * cell), (float)(y + (lineCount - 1 - firstLine) * lineH + cell - s),
                    (float)(boxX + pad + (col + 1) * cell), (float)(y + (lineCount - 1 - firstLine) * lineH + cell + s), 0xffffffffu);
        }
        y += textRows * lineH + 2 * s;

        for (int32_t l = 0; l < hintCount; ++l)
            Fb_Text(boxX + pad, y + l * hintLineH, hs, hint + hintLines[l].start, hintLines[l].end - hintLines[l].start, 0xb4b4b4ffu);

        // the stick-driven cursor
        if (s_ed.padCursor)
        {
            float const cx = s_ed.padX, cy = s_ed.padY, len = (float)(3 * cell / 2), t = (float)max<int32_t>(1, s);
            Fb_Rect(cx - len, cy - t, cx + len, cy + t, 0x000000c0u);
            Fb_Rect(cx - t, cy - len, cx + t, cy + len, 0x000000c0u);
            Fb_Rect(cx - len + t, cy - t / 2, cx + len - t, cy + t / 2, 0xffffffffu);
            Fb_Rect(cx - t / 2, cy - len + t, cx + t / 2, cy + len - t, 0xffffffffu);
            Fb_Disc(cx, cy, r, s_ed.drawingPad ? red : 0xffffff80u);
        }
    }
    else
    {
        // saved (or not): a line in the middle of the screen
        char line1[64], line2[BMAX_PATH + 16];
        if (s_ed.saved > 0)
        {
            Bstrcpy(line1, "Feedback guardado");
            Bsnprintf(line2, sizeof(line2), "%s", s_ed.result);
        }
        else
        {
            Bstrcpy(line1, "No se pudo guardar el feedback");
            Bsnprintf(line2, sizeof(line2), "%s", s_ed.result);
        }
        int32_t const w2s = max<int32_t>(1, s - 1);
        int32_t const len1 = Fb_Utf8Count(line1, Bstrlen(line1)) * cell;
        int32_t len2 = Fb_Utf8Count(line2, Bstrlen(line2)) * 8 * w2s;
        int32_t const w = min<int32_t>(xdim - 2 * margin, max(len1, len2) + 2 * pad);
        int32_t const h = pad + lineH + 8 * w2s + 2 * w2s + pad;
        int32_t const x = (xdim - w) / 2, y = (ydim - h) / 2;
        Fb_Rect((float)x, (float)y, (float)(x + w), (float)(y + h), 0x000000d8u);
        Fb_Frame((float)x, (float)y, (float)(x + w), (float)(y + h), (float)max<int32_t>(1, s), s_ed.saved > 0 ? 0x30c030ffu : 0xd02828ffu);
        Fb_Text(x + (w - len1) / 2, y + pad, s, line1, 64, s_ed.saved > 0 ? 0x70ff70ffu : 0xff7070ffu);
        len2 = min(len2, w - 2 * pad);
        Fb_Text(x + (w - len2) / 2, y + pad + lineH, w2s, line2, (int32_t)sizeof(line2), 0xd0d0d0ffu);
    }

    Fb_GLEnd(sv);
}
#endif

static void Fb_Save(void)
{
    s_ed.saved = Fb_SaveReport(s_ed.result, sizeof(s_ed.result), s_ed.uiShot) == 0 ? 1 : -1;
    if (s_ed.saved > 0)
        OSD_Printf("feedback: saved %s\n", s_ed.result);
    else
        OSD_Printf("feedback: NOT saved: %s\n", s_ed.result);
    s_ed.phase = FB_PHASE_DONE;
    s_ed.doneUntilMs = Fb_Now() + (s_ed.saved > 0 ? 900 : 2500);
}

static void Fb_Cancel(void)
{
    OSD_Printf("feedback: cancelled\n");
    s_ed.phase = FB_PHASE_CLOSING;
    s_ed.closingSinceMs = Fb_Now();
}

static uint32_t Fb_PadButtons(int32_t *stickX, int32_t *stickY, int32_t *fineX, int32_t *fineY)
{
    uint32_t buttons = 0;
    *stickX = *stickY = *fineX = *fineY = 0;
    int32_t const pads = min<int32_t>(joyGetConnectedGamepadCount(), FB_MAXPADS);
    for (int32_t p = 0; p < pads; ++p)
    {
        gamepadstate_t st;
        if (joyGetGamepadState(p, &st) < 0)
            continue;
        buttons |= st.buttons;
        if (klabs(st.axes[GAMEPAD_AXIS_LEFTX]) + klabs(st.axes[GAMEPAD_AXIS_LEFTY]) > klabs(*stickX) + klabs(*stickY))
            *stickX = st.axes[GAMEPAD_AXIS_LEFTX], *stickY = st.axes[GAMEPAD_AXIS_LEFTY];
        if (klabs(st.axes[GAMEPAD_AXIS_RIGHTX]) + klabs(st.axes[GAMEPAD_AXIS_RIGHTY]) > klabs(*fineX) + klabs(*fineY))
            *fineX = st.axes[GAMEPAD_AXIS_RIGHTX], *fineY = st.axes[GAMEPAD_AXIS_RIGHTY];
    }
    return buttons;
}

static float Fb_Stick(int32_t const v)
{
    int32_t const dead = 7000;
    if (klabs(v) <= dead)
        return 0.f;
    float const f = (klabs(v) - dead) / (float)(32767 - dead);
    return (v < 0 ? -f : f) * f;  // squared: slow near the centre
}

static void Fb_SyncUwpText(void)
{
#ifdef EDUKE32_UWP
    if (s_ed.uwpText)
        uwp_feedback_text_set(s_message);
#endif
}

static void Fb_EditorInput(void)
{
    uint32_t const now = Fb_Now();
    float const dt = clamp<int32_t>((int32_t)(now - s_ed.lastMs), 0, 100) / 1000.f;
    s_ed.lastMs = now;

    // The on-screen keyboard is up, or was a moment ago: its Enter or B (closing it) is not ours.
    int32_t keyboardShown = 0;
#ifdef EDUKE32_UWP
    if (uwp_feedback_keyboard_visible())
        s_ed.keyboardSeenMs = now ? now : 1;
    keyboardShown = s_ed.keyboardSeenMs && now - s_ed.keyboardSeenMs < 600;
#endif

#ifdef EDUKE32_UWP
    if (s_ed.uwpText)
    {
        char buf[FB_MAXTEXT];
        if (uwp_feedback_text_poll(buf, sizeof(buf)))
        {
            s_message[0] = 0;
            Fb_AppendBytes(buf, Bstrlen(buf));
        }
    }
#endif

    // keyboard: the characters typed (UTF-8 bytes from SDL text input) and the editing keys
    char ch;
    while ((ch = keyGetChar()) != 0)
    {
        uint8_t const c = (uint8_t)ch;
        if (c == '\r')
        {
            if (keyboardShown)
                continue;  // the on-screen keyboard's own Enter
            if (KB_KeyPressed(sc_LeftShift) || KB_KeyPressed(sc_RightShift))
            {
                Fb_AppendBytes("\n", 1);
                Fb_SyncUwpText();
            }
            else
            {
                Fb_Save();
                return;
            }
        }
        else if (c == 27)
        {
            if (keyboardShown)
                continue;
            Fb_Cancel();
            return;
        }
        else if (c == '\t')
            s_ed.boxTop ^= 1;
        else if (c == 26)  // Ctrl+Z
            Fb_UndoStroke();
        else if (c == 24)  // Ctrl+X
            Fb_ClearStrokes();
        else if (c == 22)  // Ctrl+V
        {
            if (char *const clip = SDL_GetClipboardText())
            {
                Fb_AppendBytes(clip, Bstrlen(clip));
                SDL_free(clip);
                Fb_SyncUwpText();
            }
        }
        else if (c == '\b')
        {
            Fb_Backspace();  // (the system text input leaves Backspace to the app)
            Fb_SyncUwpText();
        }
        else if (s_ed.uwpText)
            continue;  // the system text input has the typed text already
        else if (c >= 32 && c != 127)
            Fb_AppendBytes(&ch, 1);
    }

    // mouse: left draws, right takes the last mark back
    if (g_mouseAbs.x != s_ed.lastMouseX || g_mouseAbs.y != s_ed.lastMouseY)
    {
        s_ed.lastMouseX = g_mouseAbs.x;
        s_ed.lastMouseY = g_mouseAbs.y;
        s_ed.cursorX = xres > 0 ? g_mouseAbs.x * xdim / xres : g_mouseAbs.x;
        s_ed.cursorY = yres > 0 ? g_mouseAbs.y * ydim / yres : g_mouseAbs.y;
        s_ed.padCursor = 0;
    }
    int32_t const mouseBits = g_mouseBits;
    if ((mouseBits & 1) && !s_ed.drawingPad)
    {
        int32_t const x = Fb_ImageX(s_ed.cursorX), y = Fb_ImageY(s_ed.cursorY);
        if (!s_ed.drawingMouse)
            Fb_BeginStroke(x, y);
        else
            Fb_AddPoint(x, y);
        s_ed.drawingMouse = 1;
    }
    else
        s_ed.drawingMouse = 0;
    if ((mouseBits & 2) && !(s_ed.prevMouseBits & 2))
        Fb_UndoStroke();
    s_ed.prevMouseBits = mouseBits;

    // pads: left stick moves the cursor (right stick slower), A draws
    int32_t lx, ly, rx, ry;
    uint32_t const buttons = Fb_PadButtons(&lx, &ly, &rx, &ry);
    if (keyboardShown)
    {
        // The on-screen keyboard takes the pad: nothing here until it closes and the buttons are let go.
        s_ed.padLatched = buttons;
        s_ed.padHeld = buttons;
        s_ed.drawingPad = 0;
        return;
    }
    s_ed.padLatched &= buttons;
    uint32_t const live = buttons & ~s_ed.padLatched;
    uint32_t const pressed = live & ~s_ed.padHeld;
    s_ed.padHeld = live;

    float const speed = (float)ydim * 0.9f;
    float const mx = Fb_Stick(lx) + Fb_Stick(rx) * 0.25f, my = Fb_Stick(ly) + Fb_Stick(ry) * 0.25f;
    if (mx != 0.f || my != 0.f)
    {
        if (!s_ed.padCursor)
        {
            s_ed.padX = (float)s_ed.cursorX;
            s_ed.padY = (float)s_ed.cursorY;
        }
        s_ed.padCursor = 1;
        s_ed.padX = clamp(s_ed.padX + mx * speed * dt, 0.f, (float)(xdim - 1));
        s_ed.padY = clamp(s_ed.padY + my * speed * dt, 0.f, (float)(ydim - 1));
        s_ed.cursorX = (int32_t)s_ed.padX;
        s_ed.cursorY = (int32_t)s_ed.padY;
    }

    if ((live & BIT(FB_PAD_A)) && !s_ed.drawingMouse)
    {
        if (!s_ed.padCursor)
        {
            s_ed.padX = (float)s_ed.cursorX;
            s_ed.padY = (float)s_ed.cursorY;
            s_ed.padCursor = 1;
        }
        int32_t const x = Fb_ImageX((int32_t)s_ed.padX), y = Fb_ImageY((int32_t)s_ed.padY);
        if (!s_ed.drawingPad)
            Fb_BeginStroke(x, y);
        else
            Fb_AddPoint(x, y);
        s_ed.drawingPad = 1;
    }
    else
        s_ed.drawingPad = 0;

    if (pressed & BIT(FB_PAD_X))
        Fb_UndoStroke();
    if (pressed & BIT(FB_PAD_LB))
        Fb_ClearStrokes();
    if (pressed & BIT(FB_PAD_BACK))
        s_ed.boxTop ^= 1;
    if (pressed & BIT(FB_PAD_Y))
    {
#ifdef EDUKE32_UWP
        if (s_ed.uwpText)
            uwp_feedback_text_show();
        else
#endif
            SDL_StartTextInput();
    }
    if (pressed & BIT(FB_PAD_START))
    {
        Fb_Save();
        return;
    }
    if (pressed & BIT(FB_PAD_B))
        Fb_Cancel();
}

static int32_t Fb_AnythingHeld(void)
{
    int32_t lx, ly, rx, ry;
    uint32_t const buttons = Fb_PadButtons(&lx, &ly, &rx, &ry);
    return buttons != 0 || (g_mouseBits & 3) != 0 || KB_KeyPressed(sc_Enter) || KB_KeyPressed(sc_kpad_Enter) || KB_KeyPressed(sc_Escape);
}

// The editor: its own loop, so the game does not run while it is open.
static void Fb_RunEditor(void)
{
#ifdef USE_OPENGL
    DukePlayer_t *const ps = g_player[myconnectindex].ps;

    ClockTicks const savedTotalClock = totalclock, savedOTotalClock = ototalclock;
    int32_t const pauseSounds = !ud.pause_on;
    if (pauseSounds)
        S_PauseSounds(true);
    char const savedFade = palfadedelta;
    palfadedelta = 0;  // no damage or pickup tint over the editor

    Bmemset(&s_ed, 0, sizeof(s_ed));
    s_ed.phase = FB_PHASE_EDIT;
    s_ed.lastMs = s_ed.openedMs = Fb_Now();
    s_ed.cursorX = xdim / 2;
    s_ed.cursorY = ydim / 2;
    s_ed.padX = (float)s_ed.cursorX;
    s_ed.padY = (float)s_ed.cursorY;
    s_ed.lastMouseX = g_mouseAbs.x;
    s_ed.lastMouseY = g_mouseAbs.y;
    s_ed.prevMouseBits = g_mouseBits;
    int32_t lx, ly, rx, ry;
    s_ed.padLatched = s_ed.padHeld = Fb_PadButtons(&lx, &ly, &rx, &ry);

    mouseLockToWindow(0);
    SDL_ShowCursor(SDL_ENABLE);
    keyFlushChars();
    KB_ClearKeyDown(sc_N);

#ifdef EDUKE32_UWP
    s_ed.uwpText = uwp_feedback_text_begin();
    if (s_ed.uwpText)
    {
        uwp_feedback_text_set(s_message);
        if (s_openPad >= 0 && !s_testMs && !s_testSaveMs)
            uwp_feedback_text_show();  // opened with a pad: the on-screen keyboard straight away
    }
    else
#endif
        SDL_StartTextInput();  // (UWP fallback: SDL asks for the on-screen keyboard itself)

    Fb_CreateTextures();
    OSD_Printf("feedback: editor open (player %d)\n", s_openPlayer + 1);

    int32_t const testMs = s_testMs ? s_testMs : s_testSaveMs;

    while (1)
    {
        // feedback_type: the next key or mouse event, through SDL as if typed (one per pass)
        int32_t takeUiShot = 0, saveAfterUiShot = 0;
        if (s_typeHead < s_typeCount)
        {
            if (s_type[s_typeHead].uiShot && !s_ed.uiShotTaken && s_ed.phase == FB_PHASE_EDIT)
                takeUiShot = 1;  // ui.png: the editor as it is just before the Enter that saves it
            else
                Fb_PushTypeEvent(s_type[s_typeHead++]);
        }

        handleevents();
        if (quitevent)
            break;  // the main loop quits
        MUSIC_Update();

        if (!appactive)
        {
#ifdef EDUKE32_UWP
            s_ed.keyboardSeenMs = Fb_Now() | 1;  // (the on-screen keyboard may have the focus)
#endif
            idle(10);
            continue;
        }

        uint32_t const now = Fb_Now();

        if (s_ed.phase == FB_PHASE_EDIT)
        {
            Fb_EditorInput();
            if (s_ed.phase == FB_PHASE_EDIT && testMs > 0 && now - s_ed.openedMs >= (uint32_t)testMs)
                takeUiShot = saveAfterUiShot = 1;
        }
        else if (s_ed.phase == FB_PHASE_DONE)
        {
            if (now >= s_ed.doneUntilMs)
            {
                s_ed.phase = FB_PHASE_CLOSING;
                s_ed.closingSinceMs = now;
            }
            keyFlushChars();
        }
        else
        {
            // Closing: the buttons and keys that closed the editor are let go first, so the game does
            // not take them (the pad's Menu or B, a held mouse button, Enter).
            keyFlushChars();
            if (!Fb_AnythingHeld() || now - s_ed.closingSinceMs > 3000)
                break;
        }

        if (takeUiShot || engineFPSLimit())
        {
            Fb_DrawEditor();
            if (takeUiShot)
            {
                int32_t w, h;
                DO_FREE_AND_NULL(s_ed.uiShot);
                s_ed.uiShotTaken = 1;
                s_ed.uiShot = Fb_ReadFrame(&w, &h);
                if (s_ed.uiShot && (w != s_shotW || h != s_shotH))
                    DO_FREE_AND_NULL(s_ed.uiShot);
                if (saveAfterUiShot)
                    Fb_Save();
            }
            videoNextPage();
        }
        else
            idle(1);
    }

    // Back to the game, as it was.
    s_typeCount = s_typeHead = 0;
    Fb_DeleteTextures();
    DO_FREE_AND_NULL(s_ed.uiShot);
#ifdef EDUKE32_UWP
    if (s_ed.uwpText)
        uwp_feedback_text_end();
#endif
    SDL_StopTextInput();
    KB_FlushKeyboardQueue();
    KB_ClearKeysDown();
    CONTROL_ClearAllButtons();
    RedSplit_SuppressGameplayFireBriefly();
    if (ps && (ps->gm & MODE_GAME) && !(ps->gm & MODE_MENU))
        mouseLockToWindow(1);
    palfadedelta = savedFade;
    if (pauseSounds && !ud.pause_on)
        S_PauseSounds(false);
    totalclock = savedTotalClock;
    ototalclock = savedOTotalClock;
#endif
}

//////////////////////////////////////////////////////////////////////////////
// Main loop hooks
//////////////////////////////////////////////////////////////////////////////

static uint32_t s_requestMs;

// A report for the next frame drawn. Only in a game: elsewhere no frame may come, and the game's
// tics are held until it does.
static int32_t Fb_Request(int32_t const playerNum, int32_t const pad, int32_t const autoSave, int32_t const testMs)
{
    DukePlayer_t const *const ps = g_player[myconnectindex].ps;
    if (s_state != FB_IDLE || !ps || !(ps->gm & MODE_GAME) || (ps->gm & (MODE_DEMO | MODE_EOL | MODE_RESTART)))
    {
        OSD_Printf("feedback: only during a game\n");
        return 0;
    }
    s_state = FB_WANT_CAPTURE;
    s_requestMs = Fb_Now();
    s_openPlayer = (unsigned)playerNum < MAXPLAYERS && g_player[playerNum].ps ? playerNum : myconnectindex;
    s_openPad = pad;
    s_autoSave = autoSave;
    s_testMs = testMs;
    return 1;
}

static void Fb_Reset(void)
{
    DO_FREE_AND_NULL(s_shot);
    s_state = FB_IDLE;
    s_autoSave = s_testMs = 0;
    s_openPad = -1;
    s_message[0] = 0;
    Fb_ClearStrokes();
}

void DevFeedback_Poll(void)
{
    uint32_t const now = Fb_Now();

    // When the cheat prefix key (D) went down: D then N within half a second is a cheat code.
    int32_t const prefixDown = KB_KeyPressed((uint8_t)CheatKeys[0]);
    if (prefixDown && !s_prefixDown)
        s_prefixMs = now;
    s_prefixDown = prefixDown;

    int32_t const keyN = KB_KeyPressed(sc_N);
    int32_t const keyNPressed = keyN && !s_keyNDown;
    s_keyNDown = keyN;

    int32_t padPressed = -1;
    int32_t const pads = min<int32_t>(joyGetConnectedGamepadCount(), FB_MAXPADS);
    for (int32_t p = 0; p < FB_MAXPADS; ++p)
    {
        gamepadstate_t st;
        int32_t const both = p < pads && joyGetGamepadState(p, &st) >= 0 && (st.buttons & BIT(FB_PAD_L3)) && (st.buttons & BIT(FB_PAD_R3));
        if (both && !s_padComboHeld[p] && padPressed < 0)
            padPressed = p;
        s_padComboHeld[p] = both;
    }

    if (s_state == FB_WANT_CAPTURE && now - s_requestMs > 2000)
    {
        OSD_Printf("feedback: no frame to capture, cancelled\n");  // (never held for longer)
        Fb_Reset();
    }

    if (s_state != FB_IDLE || g_netServer || g_netClient)
        return;  // (a network game would wait for this machine while the editor is open)

    DukePlayer_t *const ps = g_player[myconnectindex].ps;
    if (!ps || !(ps->gm & MODE_GAME) || (ps->gm & (MODE_MENU | MODE_TYPE | MODE_DEMO | MODE_EOL | MODE_RESTART)) || ud.recstat == 2)
        return;
    if (osd && (osd->flags & OSD_DRAW))
        return;  // the console is open: N is typed into it

    if (padPressed >= 0)
    {
        Fb_Request(Fb_PlayerForPad(padPressed), padPressed, 0, 0);
        return;
    }

    if (keyNPressed)
    {
        int32_t const cheat = ps->cheat_phase == 1 || (CheatKeys[1] == sc_N && s_prefixMs && now - s_prefixMs < 500);
        if (cheat)
            return;
        KB_ClearKeyDown(sc_N);  // the cheat code (and anything bound to N) does not see this press
        Fb_Request(Fb_KeyboardPlayer(), -1, 0, 0);
    }
}

int32_t DevFeedback_HoldGame(void)
{
    return s_state == FB_WANT_CAPTURE;
}

void DevFeedback_BeforeNextPage(void)
{
    if (s_state != FB_WANT_CAPTURE)
        return;

    DukePlayer_t *const ps = g_player[myconnectindex].ps;
    if (!s_autoSave && (!ps || !(ps->gm & MODE_GAME)))
    {
        Fb_Reset();
        return;
    }

    DO_FREE_AND_NULL(s_shot);
    s_shot = Fb_ReadFrame(&s_shotW, &s_shotH);
    if (!s_shot)
    {
        OSD_Printf("feedback: no frame to capture\n");
        Fb_Reset();
        return;
    }

    Fb_ClearStrokes();
    Fb_TakePendingMarks();

    if (s_autoSave)
    {
        char result[BMAX_PATH];
        if (Fb_SaveReport(result, sizeof(result), nullptr) == 0)
            OSD_Printf("feedback: saved %s\n", result);
        else
            OSD_Printf("feedback: NOT saved: %s\n", result);
        Fb_Reset();
        return;
    }

    if (!Fb_HiColor())
    {
        OSD_Printf("feedback: the editor needs the OpenGL renderer (feedback_save \"text\" works without it)\n");
        Fb_Reset();
        return;
    }

    s_state = FB_EDIT_PENDING;
}

void DevFeedback_AfterNextPage(void)
{
    if (s_state != FB_EDIT_PENDING)
        return;
    Fb_RunEditor();
    Fb_Reset();
}

//////////////////////////////////////////////////////////////////////////////
// Console and command line
//////////////////////////////////////////////////////////////////////////////

// [@player] words...: the player (1-based) and the message
static int32_t Fb_ParseMessage(osdcmdptr_t parm)
{
    int32_t playerNum = Fb_KeyboardPlayer();
    int32_t first = 0;
    if (parm->numparms > 0 && parm->parms[0][0] == '@')
    {
        playerNum = Batol(parm->parms[0] + 1) - 1;
        first = 1;
    }
    s_message[0] = 0;
    for (int32_t i = first; i < parm->numparms; ++i)
    {
        if (i > first)
            Fb_AppendBytes(" ", 1);
        Fb_AppendBytes(parm->parms[i], Bstrlen(parm->parms[i]));
    }
    return playerNum;
}

static int osdcmd_feedback(osdcmdptr_t parm)
{
    UNREFERENCED_CONST_PARAMETER(parm);
    if (s_state != FB_IDLE)
        return OSDCMD_OK;
    Fb_Request(Fb_KeyboardPlayer(), -1, 0, 0);
    return OSDCMD_OK;
}

static int osdcmd_feedback_save(osdcmdptr_t parm)
{
    if (s_state != FB_IDLE)
        return OSDCMD_OK;
    int32_t const playerNum = Fb_ParseMessage(parm);
    if (!Fb_Request(playerNum, -1, 1, 0))
        s_message[0] = 0;
    return OSDCMD_OK;
}

static int osdcmd_feedback_test(osdcmdptr_t parm)
{
    if (s_state != FB_IDLE)
        return OSDCMD_OK;
    int32_t const playerNum = Fb_ParseMessage(parm);
    if (!Fb_Request(playerNum, -1, 0, s_testSaveMs > 0 ? s_testSaveMs : 1500))
        s_message[0] = 0;
    return OSDCMD_OK;
}

static int osdcmd_feedback_type(osdcmdptr_t parm)
{
    if (parm->numparms < 1)
        return OSDCMD_SHOWHELP;
    static char script[4096];
    script[0] = 0;
    for (int32_t i = 0; i < parm->numparms; ++i)
    {
        if (i)
            Bstrncat(script, " ", sizeof(script) - Bstrlen(script) - 1);
        Bstrncat(script, parm->parms[i], sizeof(script) - Bstrlen(script) - 1);
    }
    Fb_ParseTypeScript(script);
    OSD_Printf("feedback_type: %d key and mouse events for the next editor\n", s_typeCount);
    return OSDCMD_OK;
}

static int osdcmd_feedback_mark(osdcmdptr_t parm)
{
    if (parm->numparms == 1 && !Bstrcasecmp(parm->parms[0], "clear"))
    {
        s_markCount = 0;
        return OSDCMD_OK;
    }
    if (parm->numparms < 2 || (parm->numparms & 1) || s_markCount >= FB_MAXMARKS)
        return OSDCMD_SHOWHELP;
    int32_t const n = min<int32_t>(parm->numparms / 2, FB_MAXMARKPTS);
    for (int32_t k = 0; k < n; ++k)
    {
        s_markPts[s_markCount][k][0] = (int16_t)clamp<int32_t>(Batol(parm->parms[k * 2]), 0, 1000);
        s_markPts[s_markCount][k][1] = (int16_t)clamp<int32_t>(Batol(parm->parms[k * 2 + 1]), 0, 1000);
    }
    s_markLen[s_markCount++] = n;
    return OSDCMD_OK;
}

void DevFeedback_RegisterOsdCommands(void)
{
    static osdcvardata_t cvars[] = {
        { "feedback_dir", "feedback_dir <path>: where feedback reports go (empty: feedback in the game folder)", (void *)s_dir,
          CVAR_STRING | CVAR_NOSAVE, 0, BMAX_PATH },
        { "feedback_testsave", "feedback_testsave <ms>: every feedback editor saves itself after this long (test aid; 0: off)",
          (void *)&s_testSaveMs, CVAR_INT | CVAR_NOSAVE, 0, 600000 },
    };
    for (auto &cv : cvars)
        OSD_RegisterCvar(&cv, osdcmd_cvar_set);

    OSD_RegisterFunction("feedback", "feedback: opens the feedback editor, as N does (dev builds)", osdcmd_feedback);
    OSD_RegisterFunction("feedback_save", "feedback_save [@player] \"text\": saves a feedback report of the next frame, no editor (dev builds)",
                         osdcmd_feedback_save);
    OSD_RegisterFunction("feedback_test", "feedback_test [@player] \"text\": the editor with this text and the feedback_mark marks, saved by itself (test aid)",
                         osdcmd_feedback_test);
    OSD_RegisterFunction("feedback_type", "feedback_type \"keys\": typed into the next editor, through SDL (test aid; ~ Backspace, | Enter, ^ Esc, [x1 y1 x2 y2] mouse drag)",
                         osdcmd_feedback_type);
    OSD_RegisterFunction("feedback_mark", "feedback_mark x1 y1 x2 y2 [...] | clear: a mark for the next report, in thousandths of the screen (test aid)",
                         osdcmd_feedback_mark);
    initprintf("Dev feedback build: N (or L3+R3 on a pad) in a game opens the feedback editor.\n");
}

// -feedbackdir <path>
int32_t DevFeedback_ParseCommandLineArg(char const *const arg, int32_t const argc, char const *const *const argv, int32_t *const index)
{
    if (!Bstrcasecmp(arg, "feedbackdir"))
    {
        if (*index + 1 < argc)
            Bstrncpyz(s_dir, argv[++*index], sizeof(s_dir));
        ++*index;
        return 1;
    }
    return 0;
}

#endif  // REDNUKEM_DEVFEEDBACK
