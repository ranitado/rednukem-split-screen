// Copyright: 2020 Nuke.YKT, EDuke32 developers
// License: GPLv2

#pragma once

#include "vfs.h"
#include "reality_defs.h"
#include "reality_player.h"
#include "reality_render.h"
#include "reality_sbar.h"
#include "reality_screens.h"
#include "reality_sound.h"
#include "reality_music.h"
#include "reality_util.h"

enum {
    GO_SCRIPTOFFSET = 0,
    GO_ACTOROFFSET,
    GO_BOARDOFFSET,
    GO_QUOTEOFFSET,
    GO_QUOTEDELTA,
    GO_PALETTEOFFSET,
    GO_MUSICCTLOFFSET,
    GO_MUSICTBLOFFSET,
    GO_MUSICSEQOFFSET,
    GO_SOUNDCTLOFFSET,
    GO_SOUNDTBLOFFSET,
    GO_SOUNDVOOFFSET,
    GO_SOUNDPEOFFSET,
    GO_SOUNDPSFFSET,
    GO_SOUNDMOFFSET,
    GO_SOUNDRATEOFFSET,
    GO_TILEINFOOFFSET,
    GO_TILEDATAOFFSET,
    GO_BOSSMDLOFFSET,
    GO_BOSSTRISOFFSET,
    GO_MAXOFFSETS
};

extern buildvfs_kfd rt_group;
// extern int rt_gamestate, rt_gamestatus;
extern uint16_t rt_palette[RT_PALNUM][256];
extern int rt_vtxnum;
extern rt_vertex_t *rt_sectvtx;
extern rt_walltype *rt_wall;
extern rt_sectortype *rt_sector;
extern int rt_boardnum;
extern int rt_levelnum;
extern int rt_captainCloak[2];
extern int rt_octaGrowHit[2];
extern int rt_bigCorpse[2];
extern int rt_pigGetUp;
extern const char* rt_level_names[];

buildvfs_kfd RT_InitGRP(const char *filename);
void RT_Init(void);
void RT_ROMSeek(int offset);
int RT_ROMRead(void *ptr, int count);
int RT_ROMGetOffset(int offset);
int RT_PrepareScript(void);
void RT_LoadBoard(int boardnum);
void RT_Execute(int spriteNum, int playerNum, int playerDist);
int RT_NextLevel(void);

// Levels from .map files (reality_usermap.cpp). Volume 0's levels 0-33 are the ROM boards; the new
// episode's levels come after them, and the last level slot is for a map started with -map or the
// "map" console command.
#define RT_CUSTOMLEVEL_FIRST RT_BOARDNUM                        // 34
#define RT_CUSTOMLEVEL_MAX 8                                    // levels 34-41
#define RT_USERMAP_LEVEL 63                                     // MAXLEVELS - 1
#define RT_MAPINFO_TILE 21999  // "map info" sprites: removed at load time (sky, fog, map kit rules...)
#define RT_NEWEPISODE_GRP "dn64newepisode.pk3"
#define RT_NEWEPISODE_DEF "dn64newepisode.def"
#define RT_NEWEPISODE_INFO "dn64newepisode.txt"

extern char rt_newEpisodeName[64];
extern int rt_newEpisodeLevelCount;  // levels listed for the new episode (34 onwards)

static inline bool RT_IsCustomLevel(int levelNum) { return levelNum >= RT_CUSTOMLEVEL_FIRST && levelNum <= RT_USERMAP_LEVEL; }
bool RT_CustomLevelExists(int levelNum);       // has a .map file that can be opened
int RT_NewEpisodeFirstLevel(void);             // first new-episode level with a map, or -1
int RT_NextCustomLevel(int levelNum);          // the next one with a map, or levelNum when it was the last
bool RT_IsLastLevel(void);                     // the game ends after rt_levelnum
const char *RT_LevelName(int levelNum);        // never null
int RT_SetUserMapLevel(const char *filename);  // puts a map in the user map slot, returns its level number
void RT_SetupCustomLevels(void);               // names, files and music of the custom levels
int RT_LoadMapFile(const char *filename);      // RT_LoadBoard for a .map: 0, or < 0 on error
void RT_DebugCamera(int viewer, vec3_t *pos, fix16_t *ang, fix16_t *horiz, int16_t *sectnum);
void RT_RegisterMapCommands(void);
bool RT_MapKitRules(void);                     // the level's map follows the map kit rules (tools/dn64maps)
bool RT_KitWalkLink(int seSprite, int playerNum);  // silent SE 7 as a walk-through link (map kit rules)

// What a new-episode map asks the DN64 renderer for: map info sprites lotag 4-6 (reality_usermap.cpp).
// Outside the new episode's levels everything is off, so the ROM boards are drawn as they always were.
struct rt_maplook_t
{
    int32_t skyTile;            // sky picture (a true-colour texture), -1: the N64 two-colour sky
    int16_t skyAng;             // Build angle the picture's left edge faces
    int16_t skyRepeat;          // times the picture goes round the horizon
    int16_t skyTop, skyBottom;  // degrees above the horizon of the picture's top and bottom edges
    int16_t fog;                // fade toward fogColor (instead of black) from fogStart to fogEnd
    uint8_t fogColor[3];
    int32_t fogStart, fogEnd;   // Build units
    int16_t voxels;             // sprites whose tile has a def voxel are drawn as that 3D model
    int16_t slopedSprites;      // sloped sprites (cstat 48) are drawn
};
rt_maplook_t const *RT_MapLook(void);          // never null
void RT_ReloadMapInfo(void);                   // after loading a saved game: the map's settings again
void RT_FpsMeasure(int seconds);               // dn64fps (reality_render.cpp)
