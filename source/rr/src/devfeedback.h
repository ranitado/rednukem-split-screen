//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// In-game feedback for development builds only (REDNUKEM_DEVFEEDBACK; see devfeedback.cpp).
// Release builds never define the macro: nothing here exists in them.

#ifndef devfeedback_h_
#define devfeedback_h_

#ifdef REDNUKEM_DEVFEEDBACK

#include "compat.h"

void    DevFeedback_RegisterOsdCommands(void);
int32_t DevFeedback_ParseCommandLineArg(char const *arg, int32_t argc, char const *const *argv, int32_t *index);
void    DevFeedback_Poll(void);            // main loop, after the input: N or L3+R3 asks for a report
int32_t DevFeedback_HoldGame(void);        // a report waits for the next frame: no game tics until then
void    DevFeedback_BeforeNextPage(void);  // the frame is drawn but not shown: capture it now if asked
void    DevFeedback_AfterNextPage(void);   // the editor (the game paused) if a capture is waiting for it

// menus.cpp: the version line of a report ("v0.12 build 14").
void    DevFeedback_GetGameVersion(char *buf, int32_t size);

#endif

#endif
