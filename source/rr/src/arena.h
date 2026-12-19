//-------------------------------------------------------------------------
/*
Copyright (C) 2026 Duke Nukem 64 split-screen mod contributors

This file is part of the Duke Nukem 64 split-screen mod for Rednukem.

This program is free software; you can redistribute it and/or
modify it under the terms of the GNU General Public License version 2
as published by the Free Software Foundation.
*/
//-------------------------------------------------------------------------

// Arenas: Hollywood Holocaust and Gun Crazy (Red Light District) cut down to their main area
// for DukeMatch and Survival. The patch edits the board right after it is loaded and before
// prelevel spawns anything; the campaign never sees it. Survival also closes parts of another
// map (Castle Dukenstein's green-brick wing and flooded tunnel) the same way.

#ifndef arena_h_
#define arena_h_

#ifdef __cplusplus
extern "C" {
#endif

void    Arena_ApplyBoardPatch(void);          // G_EnterLevel: after RT_LoadBoard, before prelevel
void    Arena_Reset(void);                    // no arena: loading a save, back to the title
void    Arena_RestoreAfterLoad(void);         // G_LoadPlayer: a Duke Match save of an arena map
int32_t Arena_Active(void);                   // a patch was applied to the current board
int32_t Arena_SectorAllowed(int32_t sectNum); // inside the arena (without a patch: 1 but in a room Survival closed)
int32_t Arena_GroundSpawn(int32_t sectNum);   // ground enemies may spawn here (the same without a patch)
int32_t Arena_SurvivalClosed(int32_t sectNum); // in a room Survival closed on a map without a patch (no link leads in)
int32_t Arena_KeepDoorOpen(int32_t sectNum);  // G_OperateSectors: a door the patch holds open
int32_t Arena_SpriteSolid(int32_t spriteNum); // A_DamageObject: a breakable panel the patch keeps whole
void    Arena_Tick(void);                     // once per game tic: leak log and test input
void    Arena_OverrideInput(int32_t playerNum, input_t *in);  // test aid: arena_input
void    Arena_RegisterOsdCommands(void);

#ifdef __cplusplus
}
#endif

#endif
