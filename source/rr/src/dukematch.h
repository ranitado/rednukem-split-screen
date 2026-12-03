//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// Local DukeMatch: match rules, Duke Bots and the debug/test harness.
//
// Player slots in a local DukeMatch are always laid out the same way:
//   0 .. humans-1            split-screen humans (g_fakeMultiMode, or one human)
//   humans .. humans+bots-1  Duke Bots
// ud.multimode is the total and the connect chain links all of them.

#ifndef dukematch_h_
#define dukematch_h_

#ifdef __cplusplus
extern "C" {
#endif

enum DukeMatchType_t
{
    DM_TYPE_NORMAL    = 0,
    DM_TYPE_TIMELIMIT = 1,
    DM_TYPE_FRAGLIMIT = 2,
    DM_TYPE_SURVIVOR  = 3,
};

// The DukeMatch menu offers 0-10 bots; the command line and dm_start are capped the same way.
#define DUKEMATCH_MAX_BOTS 10

extern int32_t g_redSplitDukeMatchLimit;     // minutes (time limit), frags (kill count) or lives (survivor)
extern int32_t g_redSplitDukeMatchBotSkill;  // 0..3
extern int32_t g_redSplitDukeMatchLevel;     // rt_levelnum of the current DukeMatch map

// Console variables.
extern int32_t g_dukeMatchLog;
extern int32_t g_dukeMatchBotPlay;
extern int32_t g_dukeMatchStatusSeconds;

int32_t DukeMatch_HumanCount(void);
int32_t DukeMatch_IsBot(int32_t playerNum);
int32_t DukeMatch_BotsActive(void);
int32_t DukeMatch_BotControlsPlayer(int32_t playerNum);

// True for any local game with more than one player: split-screen humans, Duke Bots or both.
// Use it for gameplay rules; screen layout code keeps using g_fakeMultiMode (the human count).
int32_t RedSplit_LocalMatch(void);

int32_t DukeMatch_LimitDefault(int32_t type);
void DukeMatch_StartMatch(int32_t humans, int32_t bots, int32_t skill, int32_t type, int32_t limit, int32_t level);
void DukeMatch_OnLevelEntered(void);
void DukeMatch_Tick(void);
void DukeMatch_OnFrag(int32_t killer, int32_t victim);
void DukeMatch_OnStomp(int32_t stomper, int32_t victim);
void DukeMatch_OnShellSpawned(int32_t spriteNum);
void DukeMatch_OnHitscanShot(int32_t shooterSprite, int32_t hitSprite);
char const *DukeMatch_QuoteText(int32_t q, char const *text);
int32_t DukeMatch_CanRespawn(int32_t playerNum);
int32_t DukeMatch_IsEliminated(int32_t playerNum);
int32_t DukeMatch_MatchOver(void);
int32_t DukeMatch_PickSpawnPoint(int32_t playerNum);
int32_t DukeMatch_ShouldPlaySoundGlobally(int32_t playerNum);
int32_t DukeMatch_ShowDeadQuote(DukePlayer_t const *ps);

// Human join/leave in the middle of a match: bots are moved so they always follow the humans.
void DukeMatch_NoteHumanCount(int32_t humans);
void DukeMatch_BeforeHumanCountChange(int32_t oldHumans, int32_t newHumans);
void DukeMatch_AfterHumanCountChange(int32_t newHumans);

// Saved games have no Duke Bots in them: saving is refused while bots play, and loading a save
// ends the match (the bots leave) before the save's players are set up.
int32_t DukeMatch_SaveBlocked(void);
void DukeMatch_EndForLoad(void);

void DukeBot_GetInput(int32_t playerNum, input_t *out);
void DukeBot_ResetAll(void);

// HUD/scoreboard data.
int32_t DukeMatch_GetScore(int32_t playerNum);
int32_t DukeMatch_GetDeaths(int32_t playerNum);
int32_t DukeMatch_GetRank(int32_t playerNum, int32_t *outOf);
int32_t DukeMatch_TimeLeftSeconds(void);
int32_t DukeMatch_LivesLeft(int32_t playerNum);
int32_t DukeMatch_ScoreboardVisible(void);
void DukeMatch_DrawScoreboard(void);
void RedSplit_DrawDukeMatchHudFullScreen(void);  // game.cpp
void DukeMatch_SetScoreboardHeld(int32_t playerNum, int32_t held);

// Command line, console and test harness.
int32_t DukeMatch_ParseCommandLineArg(char const *arg, int32_t argc, char const * const *argv, int32_t *index);
void DukeMatch_ApplyStartupOverrides(void);
int32_t DukeMatch_ConsumeCommandLineStart(void);
void DukeMatch_RegisterOsdCommands(void);
void DukeMatch_MainLoopUpdate(void);
void DukeMatch_RealTimeHarness(void);  // the "@" test entries: also in menus and at the title
int32_t DukeMatch_RunInBackground(void);  // automated test runs (-dmquit) keep going without focus

#ifdef __cplusplus
}
#endif

#endif
