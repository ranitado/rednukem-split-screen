// Copyright 2020 Nuke.YKT, EDuke32 developers
// Polymost code: Copyright Ken Silverman, Copyright (c) 2018, Alex Dawson
#include "build.h"
#include "colmatch.h"
#include "texcache.h"
#include "mdsprite.h"
#include "reality.h"
#include "../duke3d.h"
#include "../cmdline.h"

tileinfo_t rt_tileinfo[RT_TILENUM];
int32_t rt_tilemap[MAXTILES];
intptr_t rt_waloff[RT_TILENUM];
char rt_walock[RT_TILENUM];

float rt_viewhorizang;

static int rt_globalpicnum = -1;
static vec2f_t rt_uvscale;
static int rt_flashweaponid = -1;

static tspritetype rt_tsprite, *rt_tspriteptr;

static int rt_tspritetileid, rt_tspritepicnum;
static int rt_fxcolor;
static int rt_curfxcolor, rt_lastpicnum, rt_spritezbufferhack;
static float viewangsin, viewangcos;
static int rt_spritedimtotal;
static int rt_boss2, rt_boss2_sprite, rt_boss2_x, rt_boss2_y, rt_boss2_ang;
static float rt_boss2_sin, rt_boss2_cos;

static int rt_renderactive = 0;

static inline float RT_RedSplitHudY(float y, bool projectionCorrected)
{
    if (g_fakeMultiMode < 2 || g_redSplitHudDrawingView < 0)
        return y;

    float const viewH = (float)(g_redSplitHudY2 - g_redSplitHudY1 + 1);
    float mappedY = (float)g_redSplitHudY1 + (y / (float)ydim) * viewH;

    // RT_ProjectionCorrect() scales N64 2D coordinates after our mapping.
    // Compensate here so split HUD coordinates land in the intended half.
    if (projectionCorrected)
        mappedY *= (240.f - 32.f) / 240.f;

    return mappedY;
}

static inline bool RT_RedSplitHudViewport(float *x1, float *y1, float *x2, float *y2)
{
    if (g_fakeMultiMode < 2 || g_redSplitHudDrawingView < 0)
        return false;

    *x1 = (float)g_redSplitHudX1;
    *y1 = (float)g_redSplitHudY1;
    *x2 = (float)g_redSplitHudX2;
    *y2 = (float)g_redSplitHudY2;
    return *x2 > *x1 && *y2 > *y1;
}

static inline float RT_RedSplitWeaponAnchorX(float scaledX, float viewX1, float viewX2, float centerX)
{
    switch (g_redSplitWeaponAnchor)
    {
    case 0:
        return viewX1 + centerX;
    case 2:
        return viewX2 - ((float)xdim - centerX);
    default:
        return scaledX;
    }
}

// 2P Split Vertical: the HUD rect being drawn is a tall view.
static inline bool RT_RedSplitHudTall(void)
{
    return g_fakeMultiMode >= 2 && g_redSplitHudDrawingView >= 0
        && RedSplit_IsTallRect(g_redSplitHudX2 - g_redSplitHudX1 + 1, g_redSplitHudY2 - g_redSplitHudY1 + 1);
}

// The first-person layer of a tall view uses one uniform map: the N64 picture pinned to the view's
// bottom, at 7/8 of single player's size (N64 y 16..224 over the view's height): 3/4 looked too
// small, single player's too big. A view narrower than half of a 16:9 screen (16:10, 4:3) is drawn
// smaller, so every tall view shows the same width of it (211 N64 units across, less than the N64's
// 4:3 picture). Each weapon starts where single player draws it against the crosshair, then
// RT_P_DisplayWeapon moves it toward the middle of the view by its own amount; the view's edges cut
// a little of the widest ones, as single player at 4:3 cuts them at the picture's edge. Sprites pinned to a side (256/512:
// the missile launcher, whose sprite ends short of the gun's end) stay pinned to the view's edge, as
// single player and a 4-player view keep them. A tall view wider than the N64's 4:3 picture (half
// of a 32:9 screen) pins them the same way. (Being smaller, a weapon sits a little lower under the
// crosshair than in single player; it can't be raised, as the sprites end at the picture's bottom.)
static constexpr float REDSPLIT_TALL_N64_WIDTH     = 208.f * 4.f / 3.f;  // the N64's 4:3 picture
static constexpr float REDSPLIT_TALL_MIN_N64_WIDTH = 208.f * 8.f / 9.f;  // half of a 16:9 screen
static constexpr float REDSPLIT_TALL_WEAPON_SIZE   = 0.875f;             // of single player's

static inline float RT_RedSplitTallScale(float const viewW, float const viewH)
{
    return min(viewH / 208.f, viewW / REDSPLIT_TALL_MIN_N64_WIDTH) * REDSPLIT_TALL_WEAPON_SIZE
        * ((float)g_redSplitTwoPlayerWeaponScale / 100.f);
}

// The tripbomb, held with both hands across the whole picture (+-131 N64 units), is drawn smaller
// in a view narrower than that, just enough to fit.
static constexpr float REDSPLIT_TALL_TRIPBOMB_HALF_WIDTH = 131.f;

static bool RT_RedSplitTallTripbomb(void)
{
    return rt_flashweaponid < 0 && guniqhudid > 0 && guniqhudid < 200
        && (unsigned)RedSplit_WeaponTuningID(hudweap.cur) < MAX_WEAPONS
        && DYNAMICWEAPONMAP(RedSplit_WeaponTuningID(hudweap.cur)) == TRIPBOMB_WEAPON__STATIC;
}

// How far a tall view moves a right-hand weapon left at most (N64 units; 0 when the view shows
// the whole N64 picture): a sprite pinned to the right side.
float RT_RedSplitTallPullIn(int32_t const viewX1, int32_t const viewY1, int32_t const viewX2, int32_t const viewY2)
{
    float const viewW = (float)(viewX2 - viewX1 + 1);
    float const viewH = (float)(viewY2 - viewY1 + 1);
    return max(0.f, (REDSPLIT_TALL_N64_WIDTH - viewW / RT_RedSplitTallScale(viewW, viewH)) * 0.5f);
}

// An N64 HUD point in screen pixels, for a tall view rect.
void RT_RedSplitTallPoint(int32_t const viewX1, int32_t const viewY1, int32_t const viewX2, int32_t const viewY2,
                          float const n64x, float const n64y, float * const screenX, float * const screenY)
{
    float const viewW = (float)(viewX2 - viewX1 + 1);
    float const viewH = (float)(viewY2 - viewY1 + 1);
    float const k = RT_RedSplitTallScale(viewW, viewH);

    *screenX = (float)viewX1 + viewW * 0.5f + (n64x - 160.f) * k;
    *screenY = (float)(viewY2 + 1) - (224.f - n64y) * k + (float)g_redSplitTwoPlayerWeaponY * k;
}

// The weapon wheel of a tall view: single player's size against the view's height, smaller only
// where a narrow view would cut its icons. They reach this far from the middle (N64 units, status
// bar scale 100): the front icons' centres at 53.6, plus half of the widest (the shotgun, 64).
static constexpr float REDSPLIT_TALL_WHEEL_HALF_WIDTH = 86.f;
static bool rt_redSplitTallWheel;

void RT_RedSplitTallWheel(bool const on)
{
    rt_redSplitTallWheel = on;
}

// A sprite's screen rect in the tall HUD rect: (x, y) is its N64 centre, sizx/sizy its N64 half
// size. fillHeight (the scuba mask) stretches N64 y 16..224 over the whole view height.
static void RT_RedSplitTallRect(float x, float y, float sizx, float sizy, int const pinFlags, int const tilenum,
                                bool const fillHeight, float * const vx1, float * const vy1, float * const vx2, float * const vy2)
{
    float const viewW = (float)(g_redSplitHudX2 - g_redSplitHudX1 + 1);
    float const viewH = (float)(g_redSplitHudY2 - g_redSplitHudY1 + 1);

    if (rt_redSplitTallWheel)
    {
        float const kw = min(viewH / 208.f, viewW / (2.f * REDSPLIT_TALL_WHEEL_HALF_WIDTH * max(ud.statusbarscale, 1) / 100.f));
        float const wx = (float)g_redSplitHudX1 + viewW * 0.5f + (x - 160.f) * kw;
        float const wy = (float)(g_redSplitHudY2 + 1) - (224.f - y) * kw;
        *vx1 = wx - sizx * kw;
        *vx2 = wx + sizx * kw;
        *vy1 = wy - sizy * kw;
        *vy2 = wy + sizy * kw;
        return;
    }

    // (The scuba mask keeps the N64 picture's width across the view, as before.)
    float const k = fillHeight ? min(viewH / 208.f, viewW / REDSPLIT_TALL_N64_WIDTH) * ((float)g_redSplitTwoPlayerWeaponScale / 100.f)
                               : RT_RedSplitTallScale(viewW, viewH);
    float const half = viewW / k * 0.5f;
    // Room past the N64 picture's edge on each side (negative: the view is narrower).
    float const margin = half - REDSPLIT_TALL_N64_WIDTH * 0.5f;

    if (margin >= 0.f || !fillHeight)
    {
        if (pinFlags & 256)
            x -= margin;
        else if (pinFlags & 512)
            x += margin;
    }

    if (!fillHeight && half < REDSPLIT_TALL_TRIPBOMB_HALF_WIDTH && RT_RedSplitTallTripbomb())
    {
        float const t = half / REDSPLIT_TALL_TRIPBOMB_HALF_WIDTH;
        x = 160.f + (x - 160.f) * t;
        y = 224.f - (224.f - y) * t;
        sizx *= t;
        sizy *= t;
    }

    float const ky = fillHeight ? viewH / 208.f : k;
    float const cx = (float)g_redSplitHudX1 + viewW * 0.5f + (x - 160.f) * k;
    float const cy = (float)(g_redSplitHudY2 + 1) - (224.f - y) * ky + (fillHeight ? 0.f : (float)g_redSplitTwoPlayerWeaponY * k);

    *vx1 = cx - sizx * k;
    *vx2 = cx + sizx * k;
    *vy1 = cy - sizy * ky;
    *vy2 = cy + sizy * ky;
}

static inline int RT_RedSplitQuarterWeaponOffsetID(int weaponID)
{
    if (weaponID == CHAINGUN_WEAPON || weaponID == (CHAINGUN_WEAPON << 1))
        return CHAINGUN_WEAPON;
    if (weaponID == RPG_WEAPON || weaponID == (RPG_WEAPON << 1) || weaponID == (RPG_WEAPON << 2) || weaponID == (RPG_WEAPON << 3))
        return RPG_WEAPON;
    if (weaponID == BOAT_WEAPON || weaponID == (BOAT_WEAPON << 1) || weaponID == (BOAT_WEAPON << 2) || weaponID == (BOAT_WEAPON << 3))
        return BOAT_WEAPON;

    return weaponID;
}

static bool  rt_redSplitWeaponGroupActive;
static float rt_redSplitWeaponGroupX;
static float rt_redSplitWeaponGroupY;
static int   rt_redSplitWeaponGroupID = -1;
static constexpr int REDSPLIT_HUDID_FIST_BUTTON = 202;

void RT_RedSplitWeaponGroupBegin(float const x, float const y, int const weaponID)
{
    rt_redSplitWeaponGroupActive = true;
    rt_redSplitWeaponGroupX = x;
    rt_redSplitWeaponGroupY = y;
    rt_redSplitWeaponGroupID = weaponID;
}

void RT_RedSplitWeaponGroupEnd(void)
{
    rt_redSplitWeaponGroupActive = false;
    rt_redSplitWeaponGroupID = -1;
}

struct maskdraw_t {
    int dist;
    uint16_t index;
    int16_t sectnum;
};

struct explosionvtx_t {
    float x, y, z;
    int16_t u, v;
};

static explosionvtx_t explosionvtx[12] = {
    { 0.695685f, -0.81192f, -0.195662f, 2048, 544 },
    { -0.005248f, -0.412966f, -1.005438f, 704, 0 },
    { 0.856927f, 0.234403f, -0.626263f, 1632, 544 },
    { 0.964815f, 0.056042f, 0.49746f, 1824, 1472 },
    { 0.169318f, -0.701561f, 0.812784f, 192, 1472 },
    { -0.430214f, -0.991424f, -0.116058f, 384, 544 },
    { -0.964815f, -0.056042f, -0.49746f, 800, 544 },
    { -0.169318f, 0.701561f, -0.812784f, 1216, 544 },
    { 0.430214f, 0.991424f, 0.116058f, 1408, 1472 },
    { -0.695685f, 0.81192f, 0.195662f, 1024, 1472 },
    { 0.005248f, 0.412966f, 1.005438f, 1472, 2048 },
    { -0.856927f, -0.234403f, 0.626263f, 608, 1472 },
};

static short explosiontris[20][3] = {
    { 1, 2, 0 },
    { 2, 3, 0 },
    { 3, 4, 0 },
    { 4, 5, 0 },
    { 5, 1, 0 },
    { 5, 6, 1 },
    { 6, 7, 1 },
    { 7, 2, 1 },
    { 2, 8, 3 },
    { 2, 7, 8 },
    { 6, 9, 7 },
    { 9, 8, 7 },
    { 8, 10, 3 },
    { 8, 9, 10 },
    { 6, 11, 9 },
    { 11, 10, 9 },
    { 10, 4, 3 },
    { 10, 11, 4 },
    { 6, 5, 11 },
    { 5, 4, 11 },
};

struct explosioninfo_t {
    uint8_t enable;
    int16_t time, startsize, step, stepdec;
    uint8_t color1[3], color2[3];
};

static explosioninfo_t explosioninfo[9][2] = {
    {
        { 1, 30, 30, 45, 0, 255, 190, 70, 255, 30, 0 },
        { 1, 30, 30, 25, 0, 255, 215, 8, 255, 96, 30 }
    },
    {
        { 1, 25, 1, 22, 0, 9, 9, 9, 2, 2, 2 },
        { 0, 17, 44, 65, 0, 255, 235, 178, 255, 190, 90 }
    },
    {
        { 1, 36, 14, 65, 3, 165, 165, 165, 105, 105, 105 },
        { 1, 17, 10, 60, 0, 255, 255, 248, 255, 246, 246 },
    },
    {
        { 1, 27, 44, 55, 2, 255, 255, 128, 255, 0, 0 },
        { 1, 27, 44, 75, 0, 255, 255, 148, 255, 190, 200 }
    },
    {
        { 1, 73, 64, 75, 0, 15, 255, 255, 115, 0, 170 },
        { 1, 73, 134, 255, -2, 65, 255, 255, 165, 0, 170 },
    },
    {
        { 1, 23, -1516, 65, 0, 19, 219, 5, 9, 0, 250 },
        { 0, 37, 244, 76, 5, 0, 171, 0, 0, 130, 164 },
    },
    {
        { 1, 26, 20, 15, 0, 15, 255, 255, 5, 0, 170 },
        { 1, 25, 24, 25, 0, 5, 195, 255, 16, 80, 255 },
    },
    {
        { 1, 50, 24, 0, 5, 255, 255, 128, 255, 0, 0 },
        { 1, 53, 34, 75, 15, 255, 255, 128, 255, 0, 0 },
    },
    {
        { 1, 30, 44, 25, 0, 135, 0, 20, 139, 0, 12 },
        { 0, 20, 34, 135, 0, 255, 9, 255, 255, 9, 255 },
    }
};

explosioninstance_t explosions[MAXEXPLOSIONS];
smokeinstance_t smoke[MAXEXPLOSIONS];

maskdraw_t maskdrawlist[10240];
static int sortspritescnt = 0;

static int globalposx, globalposy, globalposz, rt_smoothRatio;
static fix16_t globalang;

static int rt_globalpal, rt_globalshade;

#define MOVESECTNUM 40
#define MOVESECTVTXNUM 1024

int ms_x, ms_y, ms_angle;
int ms_list[MOVESECTNUM], ms_listvtxptr[MOVESECTNUM];
int ms_list_cnt, ms_vtx_cnt;
int ms_dx[MOVESECTVTXNUM], ms_dy[MOVESECTVTXNUM];
int ms_vx[MOVESECTVTXNUM], ms_vy[MOVESECTVTXNUM];
static boss2vtx_t *boss2vtx;
static boss2vtx_t boss2vtx_current[BOSS2_VTXNUM];
static boss2tris_t boss2tris[BOSS2_TRIS];
static char rt_boss2mdllock;

static int8_t boss2seqtable[7][9] = {
    { 0, 1, 2, 3, 4, 5, 6, 7, -1 },
    { 5, 6, 7, -1 },
    { 6, 7, -1 },
    { 8, 9, -2 },
    { 11, 11, 10, 10, 10, -3 },
    { 11, 12, 13, 14, -5 },
    { 14, -5 }
};

int boss2seq, boss2seqframe;
int boss2mdlstate, boss2mdlstate2;
int boss2timer_step;
int boss2_frame, boss2_frame2;
int boss2timer;
float boss2_interp;

GLuint rt_shaderprogram;
GLuint rt_stexsamplerloc = -1;
GLuint rt_stexcombloc = -1;
GLuint rt_stexcomb = 0;
GLuint rt_scolor1loc = 0;
GLfloat rt_scolor1[4] = {
    0.f, 0.f, 0.f, 0.f
};
GLuint rt_scolor2loc = 0;
GLfloat rt_scolor2[4] = {
    0.f, 0.f, 0.f, 0.f
};
GLint rt_texclamploc = -1;
vec2f_t rt_texclamp = { 0.f, 0.f };

static float x_vs = 160.f;
static float y_vs = 120.f;
static float x_vt = 160.f;
static float y_vt = 120.f;
static float vp_scale = 1.f;
static float rt_globaldepth;
static int rt_fxtile = 0;

vec3f_t rt_sky_color[2];

// New-episode looks (RT_MapLook): colour fog, the sky picture, voxel models, sloped sprites.
static GLint rt_sfogcolorloc = -1, rt_sfogeyeloc = -1, rt_sfograngeloc = -1, rt_stintloc = -1;
static int rt_fogactive;                                // the world of a map with colour fog is being drawn
static GLfloat rt_fogcolor[4];                          // u_fogcolor: rgb, a = 1 when what is drawn now is fogged
static GLfloat rt_fogeye[4] = { 0.f, 0.f, 0.f, -1.f };  // u_fogeye: the eye; w = a fixed fog amount, or -1
static GLfloat rt_fogrange[2];                          // u_fogrange: start, 1 / (end - start), in view units
static float rt_fogstart, rt_foginvlen;                 // the same in Build units
static GLfloat rt_tint[4] = { 1.f, 1.f, 1.f, 1.f };     // u_tint: times the vertex colour (voxel models)

// Dynamic lights (r_dynlights, off by default): gunfire, projectiles in flight and explosions light
// what is around them for a moment. Rendering only: nothing here changes the game. Each view gets
// the RT_DLMAX lights nearest its eye; the world shader adds them per pixel (a second program built
// from the same source with RT_DYNLIGHTS defined, so the option off draws exactly as before). A
// sprite drawn in screen space (RT_DrawSpriteFace) gets one amount: the light at its middle.
int32_t r_dynlights = 0;
#define RT_DLMAX 8      // lights per view (the shader's arrays)
#define RT_DLTIMED 32   // short-lived lights: shots and explosions
#define RT_DLCANDS 96   // lights to choose from per view
#define RT_DLFAR 16384  // lights farther than this from the eye (Build units, past their radius) are left out
static GLuint rt_dlshaderprogram;  // the world shader with the lights; 0 when it could not be built
static GLint rt_sdlposloc = -1, rt_sdlcolloc = -1, rt_sdleyeloc = -1, rt_sdlfixloc = -1;
static int rt_dlprogram;           // the program in use is rt_dlshaderprogram
static int rt_dlactive;            // the world is being drawn with lights
static GLfloat rt_dlpos[RT_DLMAX * 4];  // u_dlpos: xyz in view units (Build x / 4, y / 4, z / 64), w = 1 / radius
static GLfloat rt_dlcol[RT_DLMAX * 4];  // u_dlcol: rgb = colour times strength
static GLfloat rt_dleye[4];             // u_dleye: xyz the eye, w the number of lights
static GLfloat rt_dlfix[4];             // u_dlfix: rgb the light of a screen-space sprite, w = 1 while one is drawn

struct rt_dltimed_t
{
    int32_t x, y, z;      // Build units
    int32_t radius;       // Build units
    float   r, g, b;
    int32_t start, life;  // game time (lockclock: 120 a second, stops with the game)
    int16_t owner;        // the sprite that fired (one light per shot); -1 none
};
static rt_dltimed_t rt_dltimed[RT_DLTIMED];

struct rt_dlcand_t
{
    float x, y, z, radius;  // view units
    float r, g, b;
    float score;            // distance from the eye to the light's sphere: the smallest come first
};
static rt_dlcand_t rt_dlcands[RT_DLCANDS];
static int rt_dlcandcount;

// A voxel model's mesh for the DN64 renderer, made once (RT_GetVoxMesh).
struct rt_voxvert_t
{
    GLfloat x, y, z, u, v;
    uint8_t color[4];  // brightness of the face (direction)
};
struct rt_voxmesh_t
{
    voxmodel_t *model;  // made from this model (made again if voxmodels[] changes)
    GLuint vbo, ibo, tex;
    int32_t indexcount;
};
static rt_voxmesh_t rt_voxmesh[MAXVOXELS];

static float rt_globalhoriz;
static float rt_globalposx, rt_globalposy, rt_globalposz;
static float rt_globalang;
static float rt_worldspritefactor;
// RT_SetupMatrix: the view is a tall split view (2P Split Vertical), and its vertical FOV.
static bool  rt_tallView;
static float rt_lastFovy;

int globalcolorred, globalcolorgreen, globalcolorblue;

static GLfloat rt_projmatrix[16];
static vec3f_t rt_look[2];

static rt_vertex_t wallvtx[12];

static int rt_wallcalcres, rt_haswhitewall, rt_hastopwall, rt_hasbottomwall, rt_hasoneway;
static int rt_wallpolycount;

static vec2f_t globaltilescale, globaltilesiz, globaltiledim;

static float globalxrepeat, globalyrepeat, globalxpanning, globalypanning;
static float globalwallvoffset, globalwallu1, globalwallu2, globalwallv1, globalwallv2, globalwallv3, globalwallv4;

static vec3_t colortable[14][2] = {
    { 0, 0, 0, 0, 0, 0 },
    { 255, 255, 0, 255, 0, 0 },
    { 255, 255, 255, 255, 255, 0 },
    { 128, 128, 255, 64, 64, 128 },
    { 15, 255, 255, 115, 0, 170 },
    { 128, 128, 128, 64, 64, 64 },
    { 0, 0, 255, 64, 64, 128 },
    { 255, 192, 192, 64, 64, 64 },
    { 0, 0, 0, 0, 0, 0 },
    { 255, 0, 0, 255, 0, 0 },
    { 0, 255, 0, 0, 255, 255 },
    { 255, 0, 0, 255, 127, 0 },
    { 255, 255, 255, 64, 64, 64 },
    { 255, 255, 255, 0, 127, 127 }
};

static int rt_tspritesect;
static uint8_t rt_globalalpha;

uint8_t viswalltbit[(MAXWALLS+7)>>3];
uint8_t wallbitcheck[(MAXWALLS+7)>>3];
uint8_t floorbitcheck[(MAXSECTORS+7)>>3];
uint8_t ceilingbitcheck[(MAXSECTORS+7)>>3];
uint8_t vissectbit1[(MAXSECTORS+7)>>3];

int viswallcnt;
int drawallcnt;
int drawceilcnt;
int drawfloorcnt;
int visiblesectornum;

float viswallr1[MAXWALLS], viswallr2[MAXWALLS];
int viswall[MAXWALLS];
// viswall[] entries of each wall as a chain (newest first), valid while viswallgen[w] == viswallcurgen.
static int viswallnext[MAXWALLS];
static int viswallhead[MAXWALLS];
static uint32_t viswallgen[MAXWALLS];
static uint32_t viswallcurgen = 1;  // never equal to the zeroed stamps before the first scan

int drawalllist[MAXWALLS];
int drawfloorlist[MAXSECTORS];
int drawceilinglist[MAXSECTORS];
int visiblesectors[MAXSECTORS];

static uint8_t rt_explosionuv;

int rt_explosionalpha_c, rt_explosionalpha_r;

struct vtx_t {
    int16_t x, y, z;
    int16_t u, v;
    uint8_t color[4];
};

static vtx_t rt_c_vtx[12];
static vtx_t rt_r_vtx[4];

#ifdef USE_OPENGL
extern void (*gloadtile_n64)(int32_t dapic, int32_t dapal, int32_t tintpalnum, int32_t dashade, int32_t dameth, pthtyp* pth, int32_t doalloc);
#endif

static bool RT_TileLoad(int16_t tilenum);
#ifdef USE_OPENGL
static void rt_gloadtile_n64(int32_t dapic, int32_t dapal, int32_t tintpalnum, int32_t dashade, int32_t dameth, pthtyp* pth, int32_t doalloc);
#endif

void RT_LoadTiles(void)
{
    const int tileinfoOffset = RT_ROMGetOffset(GO_TILEINFOOFFSET);
    RT_ROMSeek(tileinfoOffset);
    if (RT_ROMRead(rt_tileinfo, sizeof(rt_tileinfo)) != sizeof(rt_tileinfo))
    {
        initprintf("RT_LoadTiles: file read error");
        return;
    }

    Bmemset(rt_tilemap, -1, sizeof(rt_tilemap));
    Bmemset(rt_waloff, 0, sizeof(rt_waloff));
    Bmemset(rt_walock, 0, sizeof(rt_walock));

    for (int i = 0; i < RT_TILENUM; i++)
    {
        auto &t = rt_tileinfo[i];
        t.fileoff = B_BIG32(t.fileoff);
        t.waloff = B_BIG32(t.waloff);
        t.picanm = B_BIG32(t.picanm);
        t.sizx = B_BIG16(t.sizx);
        t.sizy = B_BIG16(t.sizy);
        t.filesiz = B_BIG16(t.filesiz);
        t.dimx = B_BIG16(t.dimx);
        t.dimy = B_BIG16(t.dimy);
        t.flags = B_BIG16(t.flags);
        t.tile = B_BIG16(t.tile);

        rt_tilemap[t.tile] = i;
        tilesiz[t.tile].x = t.sizx;
        tilesiz[t.tile].y = t.sizy;
        tileConvertAnimFormat(t.tile, t.picanm);
        tileUpdatePicSiz(t.tile);
    }

    rt_tileload_callback = RT_TileLoad;
#ifdef USE_OPENGL
    gloadtile_n64 = rt_gloadtile_n64;
#endif
#if 0
    for (auto& t : rt_tileinfo)
    {
        char *data = (char*)tileCreate(t.tile, t.sizx, t.sizy);
        int bufsize = 0;
        if (t.flags & RT_TILE8BIT)
        {
            bufsize = t.dimx * t.dimy;
        }
        else
        {
            bufsize = (t.dimx * t.dimy) / 2 + 32;
        }
        tileConvertAnimFormat(t.tile, t.picanm);
        char *inbuf = (char*)Xmalloc(t.filesiz);
        char *outbuf = (char*)Xmalloc(bufsize);
        RT_ROMSeek(dataOffset+t.fileoff, SEEK_SET);
        RT_ROMRead(inbuf, t.filesiz);
        if (RNCDecompress(inbuf, outbuf) == -1)
        {
            Bmemcpy(outbuf, inbuf, bufsize);
        }
        Xfree(inbuf);
        if (t.flags & RT_TILE8BIT)
        {
            for (int i = 0; i < t.sizx; i++)
            {
                for (int j = 0; j < t.sizy; j++)
                {
                    int ii = t.dimx - 1 - ((t.sizx - i - 1) * t.dimx) / t.sizx;
                    int jj = t.dimy - 1 - ((t.sizy - j - 1) * t.dimy) / t.sizy;
                    data[i*t.sizy+j] = outbuf[j*t.dimx+i];
                }
            }
        }
        else
        {
            int palremap[16];
            char *pix = outbuf+32;
            for (int i = 0; i < 16; i++)
            {
                int t = (outbuf[i*2+1] << 8) + outbuf[i*2];
                int r = (t >> 11) & 31;
                int g = (t >> 6) & 31;
                int b = (t >> 1) & 31;
                int a = (t >> 0) & 1;
                r = (r << 3) + (r >> 2);
                g = (g << 3) + (g >> 2);
                b = (b << 3) + (b >> 2);
                if (a == 0)
                    palremap[i] = 255;
                else
                {
                    palremap[i] = paletteGetClosestColor(r, g, b);
                }
            }
            for (int i = 0; i < t.sizx; i++)
            {
                for (int j = 0; j < t.sizy; j++)
                {
                    int ii = t.dimx - 1 - ((t.sizx - i - 1) * t.dimx) / t.sizx;
                    int jj = t.dimy - 1 - ((t.sizy - j - 1) * t.dimy) / t.sizy;
                    int ix = jj * t.dimx + ii;
                    char b = pix[ix>>1];
                    if (ix&1)
                        b &= 15;
                    else
                        b = (b >> 4) & 15;
                    data[i*t.sizy+j] = palremap[b];
                }
            }
        }
        Xfree(outbuf);
    }
#endif
}

bool RT_TileLoad(int16_t tilenum)
{
    const int dataOffset = RT_ROMGetOffset(GO_TILEDATAOFFSET);
    int32_t const tileid = rt_tilemap[tilenum];
    if (tileid < 0)
        return false;
    auto &t = rt_tileinfo[tileid];
    int bufsize = 0;
    if (t.flags & RT_TILE8BIT)
    {
        bufsize = t.dimx * t.dimy;
    }
    else
    {
        bufsize = (t.dimx * t.dimy) / 2 + 32;
    }
    if (rt_waloff[tileid] == 0)
    {
        rt_walock[tileid] = CACHE1D_UNLOCKED;
        g_cache.allocateBlock(&rt_waloff[tileid], bufsize, &rt_walock[tileid]);
    }
    if (!rt_waloff[tileid])
        return false;
    char *inbuf = (char*)Xmalloc(t.filesiz);
    RT_ROMSeek(dataOffset+t.fileoff);
    RT_ROMRead(inbuf, t.filesiz);
    if (RNCDecompress(inbuf, (char*)rt_waloff[tileid]) == -1)
    {
        Bmemcpy((char*)rt_waloff[tileid], inbuf, bufsize);
    }
    Xfree(inbuf);

    if (waloff[tilenum])
    {
        char *data = (char*)waloff[tilenum];
        char *src = (char*)rt_waloff[tileid];
        if (t.flags & RT_TILE8BIT)
        {
            for (int i = 0; i < t.sizx; i++)
            {
                for (int j = 0; j < t.sizy; j++)
                {
                    int ii = t.dimx - 1 - ((t.sizx - i - 1) * t.dimx) / t.sizx;
                    int jj = t.dimy - 1 - ((t.sizy - j - 1) * t.dimy) / t.sizy;
                    data[i*t.sizy+j] = src[j*t.dimx+i];
                }
            }
        }
        else
        {
            int palremap[16];
            char *pix = src+32;
            for (int i = 0; i < 16; i++)
            {
                int t = (src[i*2+1] << 8) + src[i*2];
                int r = (t >> 11) & 31;
                int g = (t >> 6) & 31;
                int b = (t >> 1) & 31;
                int a = (t >> 0) & 1;
                r = (r << 3) + (r >> 2);
                g = (g << 3) + (g >> 2);
                b = (b << 3) + (b >> 2);
                if (a == 0)
                    palremap[i] = 255;
                else
                {
                    palremap[i] = paletteGetClosestColor(r, g, b);
                }
            }
            for (int i = 0; i < t.sizx; i++)
            {
                for (int j = 0; j < t.sizy; j++)
                {
                    int ii = t.dimx - 1 - ((t.sizx - i - 1) * t.dimx) / t.sizx;
                    int jj = t.dimy - 1 - ((t.sizy - j - 1) * t.dimy) / t.sizy;
                    int ix = jj * t.dimx + ii;
                    char b = pix[ix>>1];
                    if (ix&1)
                        b &= 15;
                    else
                        b = (b >> 4) & 15;
                    data[i*t.sizy+j] = palremap[b];
                }
            }
        }
    }

    return true;
}

// Player colors (Player Setup > Color). As in Duke Nukem 3D, a player's color only changes the
// color of Duke's trousers. The Duke 3D palette numbers used for player colors can't do that here:
// sprites are drawn with the 16 colors stored in each of their tiles. So a colored player's
// sprite gets textures of its own, in which the blue denim colors of the tile are replaced with
// the player's color, keeping their brightness. Everything else in the sprite is left alone.
struct rt_playercolor_t
{
    uint8_t pal, r, g, b;  // r, g, b: the color of a mid-tone denim pixel
};

static rt_playercolor_t const rt_playercolors[] = {
    { 9,   70, 100, 220 }, // Blue
    { 10, 190,  40,  40 }, // Red
    { 11,  50, 170,  50 }, // Green
    { 12, 150, 150, 150 }, // Gray
    { 13,  70,  70,  70 }, // Dark gray
    { 14,  30, 105,  30 }, // Dark green
    { 15, 135,  85,  45 }, // Brown
    { 16,  35,  45, 125 }, // Dark blue
    { 21, 240,  50,  50 }, // Bright red
    { 23, 225, 200,  40 }, // Yellow
};

// Player sprite textures are cached under these palette numbers, one per color, so they can't
// mix with the real palette numbers some N64 tiles are drawn with (1 to 9).
#define RT_PLAYERCOLOR_TEXPAL 240

static rt_playercolor_t const *RT_PlayerColorForTexPal(int const texPal)
{
    unsigned const index = texPal - RT_PLAYERCOLOR_TEXPAL;
    return index < ARRAY_SIZE(rt_playercolors) ? &rt_playercolors[index] : nullptr;
}

// The texture palette number for a sprite about to be drawn: its player color's, or 0.
static int RT_SpriteTexPal(tspritetype const *tspr)
{
    int const spriteNum = tspr->owner;
    if ((unsigned)spriteNum >= MAXSPRITES || sprite[spriteNum].picnum != APLAYER)
        return 0;

    for (unsigned i = 0; i < ARRAY_SIZE(rt_playercolors); i++)
        if (rt_playercolors[i].pal == tspr->pal)
            return RT_PLAYERCOLOR_TEXPAL + i;

    return 0;
}

// Recolors one texel of a player sprite if it is one of the denim blues of Duke's trousers.
static void RT_RemapPlayerColor(coltype *texel, rt_playercolor_t const *color)
{
    int const r = texel->r, g = texel->g, b = texel->b;
    if (texel->a == 0 || b < 28 || b < max(r, g) + 14)
        return;

    // 93 is the average of r, g and b in a mid-tone denim pixel.
    int const level = r + g + b;
    texel->r = min(color->r * level / (93 * 3), 255);
    texel->g = min(color->g * level / (93 * 3), 255);
    texel->b = min(color->b * level / (93 * 3), 255);
}

#ifdef USE_OPENGL
void rt_gloadtile_n64(int32_t dapic, int32_t dapal, int32_t tintpalnum, int32_t dashade, int32_t dameth, pthtyp *pth, int32_t doalloc)
{
    // Player sprites are fetched with their color's texture palette number (see RT_SpriteTexPal).
    rt_playercolor_t const *const playerColor = RT_PlayerColorForTexPal(dapal);
    if ((unsigned)dapal >= RT_PALNUM)
        dapal = 0;

    int tileid = rt_tilemap[dapic];
    static int32_t fullbrightloadingpass = 0;
    vec2_16_t const & tsizart = tilesiz[dapic];
    vec2_t siz = { 0, 0 }, tsiz = { 0, 0 }, tsiz2 = { 0, 0 };
    char hasalpha = 0;
    tileinfo_t *tinfo = nullptr;

    if (tileid >= 0)
    {
        tinfo = &rt_tileinfo[tileid];
        if (dameth & DAMETH_N64_SCALED)
        {
            tsiz.x = tinfo->sizx;
            tsiz.y = tinfo->sizy;
        }
        else
        {
            tsiz.x = tinfo->dimx;
            tsiz.y = tinfo->dimy;
        }
        tsiz2.x = tinfo->dimx;
        tsiz2.y = tinfo->dimy;
    }

    if (!glinfo.texnpot)
    {
        for (siz.x = 1; siz.x < tsiz.x; siz.x += siz.x) { }
        for (siz.y = 1; siz.y < tsiz.y; siz.y += siz.y) { }
    }
    else
    {
        if ((tsiz.x|tsiz.y) == 0)
            siz.x = siz.y = 1;
        else
            siz = tsiz;
    }

    coltype *pic = (coltype *)Xmalloc(siz.x*siz.y*sizeof(coltype));

    if (tileid < 0 || !rt_waloff[tileid])
    {
        //Force invalid textures to draw something - an almost purely transparency texture
        //This allows the Z-buffer to be updated for mirrors (which are invalidated textures)
        pic[0].r = pic[0].g = pic[0].b = 0; pic[0].a = 1;
        tsiz.x = tsiz.y = 1; hasalpha = 1;
    }
    else
    {
        int is8bit = (tinfo->flags & RT_TILE8BIT) != 0;
        for (bssize_t y = 0; y < siz.y; y++)
        {
            coltype *wpptr = &pic[y * siz.x];
            int32_t ty = y;
            if (dameth & DAMETH_N64_SCALED)
                ty = tsiz2.y - 1 - ((tsiz.y - y - 1) * tsiz2.y) / tsiz.y;
            int32_t y2 = (ty < tsiz2.y) ? ty : ty - tsiz2.y;

            for (bssize_t x = 0; x < siz.x; x++, wpptr++)
            {
                int32_t dacol;
                int32_t tx = x;
                if (dameth & DAMETH_N64_SCALED)
                    tx = tsiz2.x - 1 - ((tsiz.x - x - 1) * tsiz2.x) / tsiz.x;
                int32_t x2 = (tx < tsiz2.x) ? tx : tx-tsiz2.x;

                if ((dameth & DAMETH_CLAMPED) && (tx >= tsiz2.x || ty >= tsiz2.y)) //Clamp texture
                {
                    wpptr->r = wpptr->g = wpptr->b = wpptr->a = 0;
                    continue;
                }

                if (is8bit)
                {
                    dacol = *(char *)(rt_waloff[tileid]+y2*tsiz2.x+x2);
                    dacol = rt_palette[dapal][dacol];
                }
                else
                {
                    int o = y2 * tsiz2.x + x2;
                    dacol = *(char *)(rt_waloff[tileid]+32+o/2);
                    if (o&1)
                        dacol &= 15;
                    else
                        dacol >>= 4;
                    if (!(dameth & DAMETH_N64_INTENSIVITY))
                    {
                        dacol = *(uint16_t*)(rt_waloff[tileid]+2*dacol);
                        dacol = B_LITTLE16(dacol);
                    }
                }

                if (dameth & DAMETH_N64_INTENSIVITY)
                {
                    int32_t i = (dacol << 4) | dacol;
                    wpptr->r = wpptr->g = wpptr->b = wpptr->a = i;
                    hasalpha = 1;
                }
                else
                {
                    int32_t r = (dacol >> 11) & 31;
                    int32_t g = (dacol >> 6) & 31;
                    int32_t b = (dacol >> 1) & 31;
                    int32_t a = (dacol >> 0) & 1;

                    wpptr->r = (r << 3) + (r >> 2);
                    wpptr->g = (g << 3) + (g >> 2);
                    wpptr->b = (b << 3) + (b >> 2);

                    if (a == 0)
                    {
                        wpptr->a = 0;
                        hasalpha = 1;
                    }
                    else
                        wpptr->a = 255;

                    if (playerColor != nullptr)
                        RT_RemapPlayerColor(wpptr, playerColor);
                }

#if 0
                bricolor((palette_t *)wpptr, dacol);

                if (tintpalnum >= 0)
                {
                    polytint_t const & tint = hictinting[tintpalnum];
                    polytintflags_t const effect = tint.f;
                    uint8_t const r = tint.r;
                    uint8_t const g = tint.g;
                    uint8_t const b = tint.b;

                    if (effect & HICTINT_GRAYSCALE)
                    {
                        wpptr->g = wpptr->r = wpptr->b = (uint8_t) ((wpptr->r * GRAYSCALE_COEFF_RED) +
                                                                (wpptr->g * GRAYSCALE_COEFF_GREEN) +
                                                                (wpptr->b * GRAYSCALE_COEFF_BLUE));
                    }

                    if (effect & HICTINT_INVERT)
                    {
                        wpptr->b = 255 - wpptr->b;
                        wpptr->g = 255 - wpptr->g;
                        wpptr->r = 255 - wpptr->r;
                    }

                    if (effect & HICTINT_COLORIZE)
                    {
                        wpptr->b = min((int32_t)((wpptr->b) * b) >> 6, 255);
                        wpptr->g = min((int32_t)((wpptr->g) * g) >> 6, 255);
                        wpptr->r = min((int32_t)((wpptr->r) * r) >> 6, 255);
                    }

                    switch (effect & HICTINT_BLENDMASK)
                    {
                        case HICTINT_BLEND_SCREEN:
                            wpptr->b = 255 - (((255 - wpptr->b) * (255 - b)) >> 8);
                            wpptr->g = 255 - (((255 - wpptr->g) * (255 - g)) >> 8);
                            wpptr->r = 255 - (((255 - wpptr->r) * (255 - r)) >> 8);
                            break;
                        case HICTINT_BLEND_OVERLAY:
                            wpptr->b = wpptr->b < 128 ? (wpptr->b * b) >> 7 : 255 - (((255 - wpptr->b) * (255 - b)) >> 7);
                            wpptr->g = wpptr->g < 128 ? (wpptr->g * g) >> 7 : 255 - (((255 - wpptr->g) * (255 - g)) >> 7);
                            wpptr->r = wpptr->r < 128 ? (wpptr->r * r) >> 7 : 255 - (((255 - wpptr->r) * (255 - r)) >> 7);
                            break;
                        case HICTINT_BLEND_HARDLIGHT:
                            wpptr->b = b < 128 ? (wpptr->b * b) >> 7 : 255 - (((255 - wpptr->b) * (255 - b)) >> 7);
                            wpptr->g = g < 128 ? (wpptr->g * g) >> 7 : 255 - (((255 - wpptr->g) * (255 - g)) >> 7);
                            wpptr->r = r < 128 ? (wpptr->r * r) >> 7 : 255 - (((255 - wpptr->r) * (255 - r)) >> 7);
                            break;
                    }
                }
#endif

                //swap r & b so that we deal with the data as BGRA
                uint8_t tmpR = wpptr->r;
                wpptr->r = wpptr->b;
                wpptr->b = tmpR;
            }
        }
    }

    if (doalloc) glGenTextures(1,(GLuint *)&pth->glpic); //# of textures (make OpenGL allocate structure)
    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);

    // fixtransparency(pic,tsiz,siz,dameth);

#if 0
    if (polymost_want_npotytex(dameth, siz.y) && tsiz.x == siz.x && tsiz.y == siz.y)  // XXX
    {
        const int32_t nextpoty = 1 << ((picsiz[dapic] >> 4) + 1);
        const int32_t ydif = nextpoty - siz.y;
        coltype *paddedpic;

        Bassert(ydif < siz.y);

        paddedpic = (coltype *)Xrealloc(pic, siz.x * nextpoty * sizeof(coltype));

        pic = paddedpic;
        Bmemcpy(&pic[siz.x * siz.y], pic, siz.x * ydif * sizeof(coltype));
        siz.y = tsiz.y = nextpoty;

        npoty = 1;
    }
#endif

    if (!doalloc)
    {
        vec2_t pthSiz2 = pth->siz;
        if (!glinfo.texnpot)
        {
            for (pthSiz2.x = 1; pthSiz2.x < pth->siz.x; pthSiz2.x += pthSiz2.x) { }
            for (pthSiz2.y = 1; pthSiz2.y < pth->siz.y; pthSiz2.y += pthSiz2.y) { }
        }
        else
        {
            if ((pthSiz2.x|pthSiz2.y) == 0)
                pthSiz2.x = pthSiz2.y = 1;
            else
                pthSiz2 = pth->siz;
        }
        if (siz.x > pthSiz2.x ||
            siz.y > pthSiz2.y)
        {
            //POGO: grow our texture to hold the tile data
            doalloc = true;
        }
    }
    uploadtexture(doalloc, siz, GL_BGRA, pic, tsiz,
                    dameth | DAMETH_ARTIMMUNITY |
                    (dapic >= MAXUSERTILES ? (DAMETH_NOTEXCOMPRESS|DAMETH_NODOWNSIZE) : 0) | /* never process these short-lived tiles */
                    (hasalpha ? (DAMETH_HASALPHA|DAMETH_ONEBITALPHA) : 0));

    Xfree(pic);

    polymost_setuptexture(dameth, -1);

    pth->picnum = dapic;
    pth->palnum = dapal;
    pth->shade = dashade;
    pth->effects = 0;
    pth->flags = PTH_N64 | TO_PTH_CLAMPED(dameth) | TO_PTH_NOTRANSFIX(dameth) | (hasalpha*(PTH_HASALPHA|PTH_ONEBITALPHA)) | TO_PTH_N64_INTENSIVITY(dameth) | TO_PTH_N64_SCALED(dameth);
    pth->hicr = NULL;
    pth->siz = tsiz;
}
#endif

void RT_SetShader(void)
{
#ifdef USE_OPENGL
    // r_dynlights: the same shader with the lights (none until RT_DynLightsBegin)
    rt_dlprogram = r_dynlights && rt_dlshaderprogram;
    GLuint const program = rt_dlprogram ? rt_dlshaderprogram : rt_shaderprogram;
    buildgl_useShaderProgram(program);
    rt_stexsamplerloc = glGetUniformLocation(program, "s_texture");
    rt_stexcombloc = glGetUniformLocation(program, "u_texcomb");
    rt_scolor1loc = glGetUniformLocation(program, "u_color1");
    rt_scolor2loc = glGetUniformLocation(program, "u_color2");
    rt_texclamploc = glGetUniformLocation(program, "u_clamp");
    glUniform1i(rt_stexsamplerloc, 0);
    glUniform1f(rt_stexcombloc, rt_stexcomb);
    glUniform4fv(rt_scolor1loc, 1, rt_scolor1);
    glUniform4fv(rt_scolor2loc, 1, rt_scolor2);
    glUniform2f(rt_texclamploc, rt_texclamp.x, rt_texclamp.y);
    rt_sfogcolorloc = glGetUniformLocation(program, "u_fogcolor");
    rt_sfogeyeloc = glGetUniformLocation(program, "u_fogeye");
    rt_sfograngeloc = glGetUniformLocation(program, "u_fogrange");
    rt_stintloc = glGetUniformLocation(program, "u_tint");
    glUniform4fv(rt_sfogcolorloc, 1, rt_fogcolor);
    glUniform4fv(rt_sfogeyeloc, 1, rt_fogeye);
    glUniform2fv(rt_sfograngeloc, 1, rt_fogrange);
    glUniform4fv(rt_stintloc, 1, rt_tint);
    if (rt_dlprogram)
    {
        rt_sdlposloc = glGetUniformLocation(program, "u_dlpos");
        rt_sdlcolloc = glGetUniformLocation(program, "u_dlcol");
        rt_sdleyeloc = glGetUniformLocation(program, "u_dleye");
        rt_sdlfixloc = glGetUniformLocation(program, "u_dlfix");
        rt_dlactive = 0;
        rt_dleye[3] = 0.f;
        rt_dlfix[3] = 0.f;
        glUniform4fv(rt_sdleyeloc, 1, rt_dleye);
        glUniform4fv(rt_sdlfixloc, 1, rt_dlfix);
    }
#endif
}

void RT_SetColor1(int r, int g, int b, int a)
{
#ifdef USE_OPENGL
    rt_scolor1[0] = r / 255.f;
    rt_scolor1[1] = g / 255.f;
    rt_scolor1[2] = b / 255.f;
    rt_scolor1[3] = a / 255.f;
    if (rt_renderactive == 3)
        glUniform4fv(rt_scolor1loc, 1, rt_scolor1);
#endif
}

void RT_SetColor2(int r, int g, int b, int a)
{
#ifdef USE_OPENGL
    rt_scolor2[0] = r / 255.f;
    rt_scolor2[1] = g / 255.f;
    rt_scolor2[2] = b / 255.f;
    rt_scolor2[3] = a / 255.f;
    if (rt_renderactive == 3)
        glUniform4fv(rt_scolor2loc, 1, rt_scolor2);
#endif
}

void RT_SetTexComb(int comb)
{
#ifdef USE_OPENGL
    if (rt_stexcomb != comb)
    {
        rt_stexcomb = comb;
        if (rt_renderactive == 3)
            glUniform1f(rt_stexcombloc, rt_stexcomb);
    }
#endif
}

void RT_SetTexClamp(char clamp)
{
#ifdef USE_OPENGL
    char clampx = clamp & 1;
    char clampy = clamp >> 1;
    if (clampx != rt_texclamp.x || clampy != rt_texclamp.y)
    {
        rt_texclamp = { (float)clampx, (float)clampy };
        if (rt_renderactive == 3)
            glUniform2f(rt_texclamploc, rt_texclamp.x, rt_texclamp.y);
    }
#endif
}

// Colour fog (RT_MapLook()->fog): the world of a new-episode map fades toward a colour with the
// distance (in the shader, per pixel) instead of to black. Full-bright surfaces (shade -1 or less) are
// not fogged, as they are not faded. Only between RT_FogBegin and RT_FogEnd (the world, not the sky or
// the HUD).
static void RT_FogUniforms(void)
{
#ifdef USE_OPENGL
    if (rt_renderactive == 3)
    {
        glUniform4fv(rt_sfogcolorloc, 1, rt_fogcolor);
        glUniform4fv(rt_sfogeyeloc, 1, rt_fogeye);
    }
#endif
}

static void RT_FogBegin(void)
{
#ifdef USE_OPENGL
    rt_maplook_t const *const look = RT_MapLook();
    rt_fogactive = look->fog && rt_renderactive == 3;
    if (!rt_fogactive)
        return;
    rt_fogstart = (float)look->fogStart;
    rt_foginvlen = 1.f / (float)(look->fogEnd - look->fogStart);
    // the view's units: Build x and y / 4, z / 64 (RT_SetupMatrix)
    rt_fogrange[0] = rt_fogstart * 0.25f;
    rt_fogrange[1] = rt_foginvlen * 4.f;
    glUniform2fv(rt_sfograngeloc, 1, rt_fogrange);
    for (int i = 0; i < 3; i++)
        rt_fogcolor[i] = look->fogColor[i] * (1.f / 255.f);
    rt_fogcolor[3] = 1.f;
    rt_fogeye[0] = rt_globalposx * 0.5f;
    rt_fogeye[1] = rt_globalposy * 0.5f;
    rt_fogeye[2] = rt_globalposz * 0.5f;
    rt_fogeye[3] = -1.f;
    RT_FogUniforms();
#endif
}

static void RT_FogEnd(void)
{
#ifdef USE_OPENGL
    if (!rt_fogactive)
        return;
    rt_fogactive = 0;
    rt_fogcolor[3] = 0.f;
    rt_fogeye[3] = -1.f;
    RT_FogUniforms();
#endif
}

// Before drawing something of this shade: fogged unless full bright (as RT_CalculateShade).
static void RT_FogShade(int shade)
{
#ifdef USE_OPENGL
    if (!rt_fogactive)
        return;
    GLfloat const weight = (shade < 0 || shade > 126) ? 0.f : 1.f;
    if (weight != rt_fogcolor[3])
    {
        rt_fogcolor[3] = weight;
        RT_FogUniforms();
    }
#endif
}

// The fog amount at a point (Build coordinates), for what is drawn in screen space (face sprites).
static float RT_FogAt(int x, int y, int z)
{
    float const dx = float(x - globalposx), dy = float(y - globalposy), dz = float(z - globalposz) * (1.f / 16.f);
    return clamp((sqrtf(dx * dx + dy * dy + dz * dz) - rt_fogstart) * rt_foginvlen, 0.f, 1.f);
}

// r_dynlights: a short-lived light (Build units; life in game time, 120 a second), brightest at
// first. A shooter (owner) has one light per shot: the shotgun's pellets in one tic make one flash.
void RT_DynLightAdd(int x, int y, int z, int radius, float r, float g, float b, int life, int owner)
{
    if (!r_dynlights)
        return;
    int32_t const now = (int32_t)lockclock;
    int slot = -1;
    if (owner >= 0)
    {
        for (int i = 0; i < RT_DLTIMED; i++)
            if (rt_dltimed[i].life > 0 && rt_dltimed[i].owner == owner && rt_dltimed[i].start == now)
            {
                slot = i;
                break;
            }
    }
    if (slot < 0)
    {
        // a free one, or the one nearest its end
        int32_t bestLeft = INT32_MAX;
        for (int i = 0; i < RT_DLTIMED; i++)
        {
            rt_dltimed_t const &l = rt_dltimed[i];
            int32_t const left = l.life > 0 ? l.start + l.life - now : 0;
            if (left < bestLeft)
            {
                bestLeft = left;
                slot = i;
            }
        }
    }
    rt_dltimed_t &l = rt_dltimed[slot];
    l.x = x;
    l.y = y;
    l.z = z;
    l.radius = radius;
    l.r = r;
    l.g = g;
    l.b = b;
    l.start = now;
    l.life = max(life, 1);
    l.owner = owner;
}

// r_dynlights: the muzzle flash of a shot (A_Shoot), a little in front of the gun. Its colour and size
// go by what is fired.
void RT_DynLightShot(int spriteNum, int projecTile, int x, int y, int z, int ang)
{
    if (!r_dynlights)
        return;
    float r = 1.f, g = 0.72f, b = 0.35f;  // bullets: warm yellow
    int radius = 2048, life = 10;
    if (projecTile == SHOTSPARK1 || projecTile == SHOTGUN || projecTile == CHAINGUN || projecTile == DN64TILE2596
        || projecTile == DN64TILE2597 || projecTile == DN64TILE2598 || projecTile == DN64TILE2599)
    {
    }
    else if (projecTile == RPG || projecTile == DN64TILE2606 || projecTile == MORTER || projecTile == DN64TILE3634)
    {
        g = 0.6f, b = 0.25f;  // rockets and grenades: orange
        life = 14;
    }
    else if (projecTile == FIRELASER)
    {
        g = 0.4f, b = 0.15f;  // the troopers' lasers: red-orange
        radius = 1280, life = 8;
    }
    else if (projecTile == SHRINKER || projecTile == SHRINKSPARK)
        r = 0.45f, g = 1.f, b = 0.35f, radius = 1536;  // green
    else if (projecTile == GROWSPARK)
        r = 1.f, g = 0.3f, b = 0.25f, radius = 1536;  // red
    else if (projecTile == FREEZEBLAST || projecTile == DN64TILE3841)
        r = 0.35f, g = 0.6f, b = 1.f, radius = 1536;  // plasma and freeze: blue
    else if (projecTile == COOLEXPLOSION1)
        r = 0.6f, g = 0.3f, b = 1.f, radius = 1280;  // the Octabrain's blast: violet
    else
        return;
    x += sintable[(ang + 512) & 2047] >> 6;  // 256 units ahead
    y += sintable[ang & 2047] >> 6;
    RT_DynLightAdd(x, y, z, radius, r, g, b, life, spriteNum);
}

int RT_DynLightsAvailable(void)
{
    return rt_dlshaderprogram != 0;
}

// r_dynlights: an explosion. type: the 3D explosion's (RT_AddExplosion); -1 a big one without it (a
// tripbomb's), -2 a small one (an explosive shell's).
void RT_DynLightExplosion(int x, int y, int z, int type)
{
    if (!r_dynlights)
        return;
    float r = 1.6f, g = 1.f, b = 0.45f;  // fire: orange, a bright flash
    int radius = 5120, life = 100;
    switch (type)
    {
    case -2:
        radius = 2048, life = 45;
        break;
    case 4:
    case 6:
        r = 0.45f, g = 1.1f, b = 1.3f, radius = 3072;  // cyan
        break;
    case 5:
        r = 0.5f, g = 1.3f, b = 0.45f, radius = 2560, life = 60;  // the shrinker's: green
        break;
    }
    RT_DynLightAdd(x, y, z - (8 << 8), radius, r, g, b, life, -1);
}

// A light the view may use (Build units), with how near the eye it is.
static void RT_DynLightCandidate(float x, float y, float z, float radius, float r, float g, float b)
{
    if (rt_dlcandcount >= RT_DLCANDS)
        return;
    float const dx = x - globalposx, dy = y - globalposy, dz = (z - globalposz) * (1.f / 16.f);
    float const score = sqrtf(dx * dx + dy * dy + dz * dz) - radius;
    if (score > RT_DLFAR)
        return;
    rt_dlcand_t &c = rt_dlcands[rt_dlcandcount++];
    c.x = x * 0.25f;
    c.y = y * 0.25f;
    c.z = z * (1.f / 64.f);
    c.radius = radius * 0.25f;
    c.r = r;
    c.g = g;
    c.b = b;
    c.score = score;
}

// What glows as it flies (and the sparks where bullets hit), where it is drawn now.
static void RT_DynLightProjectiles(void)
{
    for (int i = headspritestat[STAT_PROJECTILE]; i >= 0; i = nextspritestat[i])
    {
        spritetype const *const s = &sprite[i];
        int const pic = s->picnum;
        float r, g, b;
        int radius;
        if (pic == RPG || pic == DN64TILE2606)
            r = 1.2f, g = 0.72f, b = 0.3f, radius = 2560;
        else if (pic == FIRELASER)
            r = 1.f, g = 0.4f, b = 0.15f, radius = 1024;
        else if (pic == SHRINKSPARK)
            r = 0.45f, g = 1.f, b = 0.35f, radius = 1280;
        else if (pic == FREEZEBLAST || pic == DN64TILE3841)
            r = 0.35f, g = 0.6f, b = 1.f, radius = 1536;
        else if (pic == COOLEXPLOSION1)
            r = 0.6f, g = 0.3f, b = 1.f, radius = 1280;
        else if (pic == SHOTSPARK1 || pic == DN64TILE2596 || pic == DN64TILE2597 || pic == DN64TILE2598 || pic == DN64TILE2599)
            r = 0.7f, g = 0.5f, b = 0.25f, radius = 384;
        else
            continue;
        vec3_t const &old = actor[i].bpos;
        RT_DynLightCandidate(old.x + mulscale16(s->x - old.x, rt_smoothRatio), old.y + mulscale16(s->y - old.y, rt_smoothRatio),
                             old.z + mulscale16(s->z - old.z, rt_smoothRatio), radius, r, g, b);
    }
}

// Before the world of a view: its lights, the RT_DLMAX nearest the eye.
static void RT_DynLightsBegin(void)
{
#ifdef USE_OPENGL
    rt_dlactive = 0;
    if (!rt_dlprogram || rt_renderactive != 3)
        return;
    rt_dlcandcount = 0;
    float const now = (int32_t)lockclock + rt_smoothRatio * (TICSPERFRAME / 65536.f);  // drawn between tics
    for (rt_dltimed_t &l : rt_dltimed)
    {
        if (l.life <= 0)
            continue;
        float const age = now - l.start;
        if (age < 0.f || age >= l.life)  // over (or from before a new game)
        {
            l.life = 0;
            continue;
        }
        float const s = 1.f - age / (float)l.life;
        RT_DynLightCandidate(l.x, l.y, l.z, l.radius, l.r * s, l.g * s, l.b * s);
    }
    RT_DynLightProjectiles();
    int n = 0;
    for (; n < RT_DLMAX && n < rt_dlcandcount; n++)
    {
        int best = n;
        for (int j = n + 1; j < rt_dlcandcount; j++)
            if (rt_dlcands[j].score < rt_dlcands[best].score)
                best = j;
        swap(&rt_dlcands[n], &rt_dlcands[best]);
        rt_dlcand_t const &c = rt_dlcands[n];
        rt_dlpos[n * 4 + 0] = c.x;
        rt_dlpos[n * 4 + 1] = c.y;
        rt_dlpos[n * 4 + 2] = c.z;
        rt_dlpos[n * 4 + 3] = 1.f / c.radius;
        rt_dlcol[n * 4 + 0] = c.r;
        rt_dlcol[n * 4 + 1] = c.g;
        rt_dlcol[n * 4 + 2] = c.b;
        rt_dlcol[n * 4 + 3] = 0.f;
    }
    rt_dleye[0] = rt_globalposx * 0.5f;
    rt_dleye[1] = rt_globalposy * 0.5f;
    rt_dleye[2] = rt_globalposz * 0.5f;
    rt_dleye[3] = (float)n;
    if (n > 0)
    {
        glUniform4fv(rt_sdlposloc, n, rt_dlpos);
        glUniform4fv(rt_sdlcolloc, n, rt_dlcol);
    }
    glUniform4fv(rt_sdleyeloc, 1, rt_dleye);
    rt_dlactive = n > 0;
#endif
}

// After the world of a view: no lights on what comes next (explosions, smoke, the HUD).
static void RT_DynLightsEnd(void)
{
#ifdef USE_OPENGL
    if (!rt_dlactive)
        return;
    rt_dlactive = 0;
    rt_dleye[3] = 0.f;
    glUniform4fv(rt_sdleyeloc, 1, rt_dleye);
#endif
}

// A sprite drawn in screen space has no place in the world for the shader: it gets the light at its
// middle (view units), without facing. RT_DynLightFixEnd after it.
static void RT_DynLightFix(float x, float y, float z)
{
#ifdef USE_OPENGL
    if (!rt_dlactive)
        return;
    rt_dlfix[0] = rt_dlfix[1] = rt_dlfix[2] = 0.f;
    // A rocket, a grenade or a spark is itself the light: it keeps its own colours.
    int const n = rt_tspriteptr->statnum == STAT_PROJECTILE ? 0 : (int)rt_dleye[3];
    for (int i = 0; i < n; i++)
    {
        GLfloat const *const p = &rt_dlpos[i * 4];
        float const dx = p[0] - x, dy = p[1] - y, dz = p[2] - z;
        float att = 1.f - sqrtf(dx * dx + dy * dy + dz * dz) * p[3];
        if (att <= 0.f)
            continue;
        att *= att * 0.65f;
        rt_dlfix[0] += rt_dlcol[i * 4 + 0] * att;
        rt_dlfix[1] += rt_dlcol[i * 4 + 1] * att;
        rt_dlfix[2] += rt_dlcol[i * 4 + 2] * att;
    }
    rt_dlfix[3] = 1.f;
    glUniform4fv(rt_sdlfixloc, 1, rt_dlfix);
#endif
}

static void RT_DynLightFixEnd(void)
{
#ifdef USE_OPENGL
    if (!rt_dlactive)
        return;
    rt_dlfix[3] = 0.f;
    glUniform4fv(rt_sdlfixloc, 1, rt_dlfix);
#endif
}

void RT_GLInit(void)
{
#ifdef USE_OPENGL
    if (videoGetRenderMode() == REND_CLASSIC)
        return;
    const char* const RT_VERTEX_SHADER =
        "#version 110\n\
         \n\
         uniform vec4 u_tint;\n\
         \n\
         varying vec4 v_color;\n\
         varying float v_distance;\n\
         varying vec3 v_pos;\n\
         \n\
         const float c_zero = 0.0;\n\
         const float c_one  = 1.0;\n\
         \n\
         void main()\n\
         {\n\
            vec4 eyeCoordPosition = gl_ModelViewMatrix * gl_Vertex;\n\
            gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;\n\
            \n\
            eyeCoordPosition.xyz /= eyeCoordPosition.w;\n\
            gl_TexCoord[0] = gl_MultiTexCoord0;\n\
            \n\
            gl_FogFragCoord = abs(eyeCoordPosition.z);\n\
            //gl_FogFragCoord = clamp((gl_Fog.end-abs(eyeCoordPosition.z))*gl_Fog.scale, c_zero, c_one);\n\
            v_pos = eyeCoordPosition.xyz;\n\
            \n\
            v_color = gl_Color * u_tint;\n\
         }\n\
         ";
    const char* const RT_FRAGMENT_SHADER =
        "#version 110\n\
         #extension GL_ARB_shader_texture_lod : enable\n\
         \n\
         uniform sampler2D s_texture;\n\
         uniform vec4 u_color1;\n\
         uniform vec4 u_color2;\n\
         uniform float u_texcomb;\n\
         uniform vec2 u_clamp;\n\
         uniform vec4 u_fogcolor;\n\
         uniform vec4 u_fogeye;\n\
         uniform vec2 u_fogrange;\n\
         #ifdef RT_DYNLIGHTS\n\
         uniform vec4 u_dlpos[8];\n\
         uniform vec4 u_dlcol[8];\n\
         uniform vec4 u_dleye;\n\
         uniform vec4 u_dlfix;\n\
         #endif\n\
         \n\
         varying vec4 v_color;\n\
         varying float v_distance;\n\
         varying vec3 v_pos;\n\
         \n\
         const float c_zero = 0.0;\n\
         const float c_onem = 0.999;\n\
         const float c_one  = 1.0;\n\
         const float c_two  = 2.0;\n\
         \n\
         void main()\n\
         {\n\
         #ifdef GL_ARB_shader_texture_lod\n\
            vec2 texCoord = mix(gl_TexCoord[0].xy, clamp(gl_TexCoord[0].xy, c_zero, c_onem), u_clamp);\n\
            vec4 color = texture2DGradARB(s_texture, texCoord, dFdx(texCoord), dFdy(texCoord));\n\
         #else\n\
            vec2 transitionBlend = fwidth(floor(gl_TexCoord[0].xy));\n\
            transitionBlend = fwidth(transitionBlend)+transitionBlend;\n\
            vec2 texCoord = mix(mix(gl_TexCoord[0].xy, abs(c_one-mod(gl_TexCoord[0].xy+c_one, c_two)), transitionBlend), clamp(gl_TexCoord[0].xy, c_zero, c_onem), u_clamp);\n\
            vec4 color = texture2D(s_texture, texCoord);\n\
         #endif\n\
            \n\
            vec4 colorcomb;\n\
            colorcomb.rgb = mix(u_color1.rgb, u_color2.rgb, color.r);\n\
            colorcomb.a = color.a * v_color.a;\n\
         #ifdef RT_DYNLIGHTS\n\
            vec3 light = v_color.rgb;\n\
            if (u_dlfix.w > c_zero)\n\
                light += u_dlfix.rgb;\n\
            else if (u_dleye.w > c_zero)\n\
            {\n\
                vec3 n = cross(dFdx(v_pos), dFdy(v_pos));\n\
                n *= inversesqrt(max(dot(n, n), 1e-30));\n\
                if (dot(n, u_dleye.xyz - v_pos) < c_zero)\n\
                    n = -n;\n\
                for (int i = 0; i < 8; i++)\n\
                {\n\
                    if (float(i) >= u_dleye.w)\n\
                        break;\n\
                    vec3 d = u_dlpos[i].xyz - v_pos;\n\
                    float dist = length(d);\n\
                    float att = max(c_one - dist * u_dlpos[i].w, c_zero);\n\
                    float facing = dot(n, d) / max(dist, c_one);\n\
                    if (facing >= c_zero)\n\
                        light += u_dlcol[i].rgb * (att * att * (0.35 + 0.65 * facing));\n\
                }\n\
            }\n\
            color.rgb = min(light, vec3(1.5)) * color.rgb;\n\
         #else\n\
            color.rgb = v_color.rgb * color.rgb;\n\
         #endif\n\
            \n\
            color.a *= v_color.a;\n\
            \n\
            color = mix(color, colorcomb, u_texcomb);\n\
            \n\
            if (u_fogcolor.a > c_zero)\n\
            {\n\
                float fogf = u_fogeye.w >= c_zero ? u_fogeye.w : clamp((length(v_pos - u_fogeye.xyz) - u_fogrange.x) * u_fogrange.y, c_zero, c_one);\n\
                color.rgb = mix(color.rgb, u_fogcolor.rgb, fogf * u_fogcolor.a);\n\
            }\n\
            \n\
            gl_FragData[0] = color;\n\
         }\n\
         ";

    rt_shaderprogram = glCreateProgram();
    GLuint vertexshaderid = polymost2_compileShader(GL_VERTEX_SHADER, RT_VERTEX_SHADER);
    GLuint fragmentshaderid = polymost2_compileShader(GL_FRAGMENT_SHADER, RT_FRAGMENT_SHADER);
    glAttachShader(rt_shaderprogram, vertexshaderid);
    glAttachShader(rt_shaderprogram, fragmentshaderid);
    glLinkProgram(rt_shaderprogram);

    // r_dynlights: the same shader with RT_DYNLIGHTS defined (after the #version line)
    {
        static char const head[] = "#version 110\n#define RT_DYNLIGHTS\n";
        char const *const body = Bstrchr(RT_FRAGMENT_SHADER, '\n') + 1;
        char *const source = (char *)Xmalloc(sizeof(head) + Bstrlen(body));
        Bstrcpy(source, head);
        Bstrcat(source, body);
        rt_dlshaderprogram = glCreateProgram();
        GLuint const dlfragmentshaderid = polymost2_compileShader(GL_FRAGMENT_SHADER, source);
        Xfree(source);
        glAttachShader(rt_dlshaderprogram, vertexshaderid);
        glAttachShader(rt_dlshaderprogram, dlfragmentshaderid);
        glLinkProgram(rt_dlshaderprogram);
        GLint linked = GL_FALSE;
        glGetProgramiv(rt_dlshaderprogram, GL_LINK_STATUS, &linked);
        if (linked != GL_TRUE)
        {
            glDeleteProgram(rt_dlshaderprogram);
            rt_dlshaderprogram = 0;
            OSD_Printf("r_dynlights: the shader with dynamic lights could not be built; the lights stay off\n");
        }
    }

    // a new GL context: the voxel meshes of the old one are gone
    Bmemset(rt_voxmesh, 0, sizeof(rt_voxmesh));
#endif
}

void RT_ProjectionCorrect(void)
{
#ifdef USE_OPENGL
    float factor = 240.f / (240.f - 32.f);
    glScalef(factor, factor, 1.f);
#endif
}

void RT_DisplayTileWorld(float x, float y, float sx, float sy, int16_t picnum, int flags, int aspectCorrection = true)
{
#ifdef USE_OPENGL
    int xflip = (flags & 4) != 0;
    int yflip = (flags & 8) != 0;

    sx *= vp_scale;
    sy *= vp_scale;

    float xoff = picanm[picnum].xofs * sx / 6.f;
    if (xflip)
        xoff = -xoff;

    x -= xoff * 2.f;

    float sizx = tilesiz[picnum].x * sx / 6.f;
    float sizy = tilesiz[picnum].y * sy / 6.f;

    if (sizx < 1.f && sizy < 1.f)
        return;

    bool const splitWorldSprite = g_redSplitDrawingView >= 0 && g_redSplitHudDrawingView < 0 && !aspectCorrection;
    float const viewW = splitWorldSprite ? (float)(windowxy2.x - windowxy1.x + 1) : (float)xdim;
    float const viewH = splitWorldSprite ? (float)(windowxy2.y - windowxy1.y + 1) : (float)ydim;
    float xdim43 = viewH * (4.f / 3.f);
    float scly = viewH / 240.f;
    float sclx = scly;
    float xo = (viewW - xdim43) * 0.5f;
    if (!aspectCorrection)
    {
        xo = 0;
        x *= (viewW / viewH) * (240.f / 320.f);
    }

    float x1 = x - sizx;
    float x2 = x + sizx;
    float y1 = y - sizy;
    float y2 = y + sizy;

    float u1, u2, v1, v2;
    if (!xflip)
    {
        u1 = 0.f;
        u2 = 1.f;
    }
    else
    {
        u1 = 1.f;
        u2 = 0.f;
    }

    if (!yflip)
    {
        v1 = 0.f;
        v2 = 1.f;
    }
    else
    {
        v1 = 1.f;
        v2 = 0.f;
    }

    if (!waloff[picnum])
        tileLoad(picnum);
    
    int method = DAMETH_CLAMPED | DAMETH_N64 | (rt_fxtile ? DAMETH_N64_INTENSIVITY : 0);
    if (faketile[picnum>>3]&pow2char[picnum&7])
        method = DAMETH_CLAMPED;
    pthtyp *pth = texcache_fetch(picnum, 0, 0, method);

    if (!pth)
        return;

    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
    {
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    }
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    // 2P Split Vertical: weapon tiles and flashes in a tall view use their own map, without the
    // projection correction.
    bool const tallHud = (guniqhudid != 0 || rt_fxtile) && RT_RedSplitHudTall();
    if (aspectCorrection && !tallHud)
        RT_ProjectionCorrect();
    RT_SetTexClamp(1+2);
    glOrtho(0, viewW, viewH, 0, -1.f, 1.f);
    float vx1, vx2, vy1, vy2;
    float viewX1, viewY1, viewX2, viewY2;
    if (tallHud)
        RT_RedSplitTallRect(x, y, sizx, sizy, 0, picnum, false, &vx1, &vy1, &vx2, &vy2);
    else if (RT_RedSplitHudViewport(&viewX1, &viewY1, &viewX2, &viewY2) && (guniqhudid != 0 || rt_fxtile))
    {
        float const viewW = viewX2 - viewX1 + 1.f;
        float const viewH = viewY2 - viewY1 + 1.f;
        float const centerX = x * sclx + xo;
        float const centerY = y * scly;
        bool const wideHalfView = viewW >= ((float)xdim * 0.90f) && viewH < ((float)ydim * 0.75f);
        bool const quarterView = viewW < ((float)xdim * 0.75f) && viewH < ((float)ydim * 0.75f);
        float const projectionFactor = 240.f / (240.f - 32.f);
        float const splitOriginX = (quarterView && aspectCorrection) ? viewX1 / projectionFactor : viewX1;
        float const splitOriginY = (quarterView && aspectCorrection) ? viewY1 / projectionFactor : viewY1;
        int const scaleWeaponID = RedSplit_WeaponTuningID(rt_redSplitWeaponGroupActive ? rt_redSplitWeaponGroupID : guniqhudid);
        int const wideScalePercent = ((unsigned)scaleWeaponID < MAX_WEAPONS && g_redSplitWeaponPerWeaponWideScalePercent[scaleWeaponID] > 0)
            ? g_redSplitWeaponPerWeaponWideScalePercent[scaleWeaponID]
            : g_redSplitWeaponWideScalePercent;
        int const wideOffsetX = ((unsigned)scaleWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponWideOffsetX[scaleWeaponID] : g_redSplitWeaponWideOffsetX;
        bool const splitFistButton = scaleWeaponID == REDSPLIT_HUDID_FIST_BUTTON && picnum == FIST;
        float splitScale = (quarterView ? g_redSplitWeaponQuarterScalePercent : wideScalePercent) / 100.f;
        if (quarterView && splitFistButton)
            splitScale = max<float>(splitScale, 0.68f);
        float const halfW = sizx * sclx * splitScale;
        float const halfH = sizy * scly * splitScale;
        float mappedCenterX = RT_RedSplitWeaponAnchorX(splitOriginX + (centerX / (float)xdim) * viewW, splitOriginX, splitOriginX + viewW - 1.f, centerX);
        float mappedCenterY = splitOriginY + (centerY / (float)ydim) * viewH;

        if (rt_redSplitWeaponGroupActive)
        {
            float const groupCenterX = rt_redSplitWeaponGroupX * sclx + xo;
            float const groupCenterY = rt_redSplitWeaponGroupY * scly;
            float const mappedGroupX = RT_RedSplitWeaponAnchorX(splitOriginX + (groupCenterX / (float)xdim) * viewW,
                                                                splitOriginX, splitOriginX + viewW - 1.f, groupCenterX);
            float const mappedGroupY = splitOriginY + (groupCenterY / (float)ydim) * viewH;

            mappedCenterX = mappedGroupX + ((mappedCenterX - mappedGroupX) * splitScale);
            mappedCenterY = mappedGroupY + ((mappedCenterY - mappedGroupY) * splitScale);
        }

        if (wideHalfView)
        {
            mappedCenterX += wideOffsetX * sclx;
            mappedCenterY += 30.f;

            if (g_redSplitHudDrawingView == 0)
                mappedCenterY += g_redSplitWeaponWideTopOffsetY * scly;

            if (rt_fxtile)
            {
                int const flashWideOffsetX = ((unsigned)rt_flashweaponid < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponFlashWideOffsetX[rt_flashweaponid] : g_redSplitWeaponFlashWideOffsetX;
                int const flashWideOffsetY = ((unsigned)rt_flashweaponid < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponFlashWideOffsetY[rt_flashweaponid] : g_redSplitWeaponFlashWideOffsetY;

                mappedCenterX += flashWideOffsetX * sclx;
                if (picnum == 0xf4f)
                {
                    if (rt_flashweaponid == CHAINGUN_WEAPON)
                        mappedCenterX += (centerX < ((float)xdim * 0.5f) ? g_redSplitWeaponFlashDualLeftOffsetX : g_redSplitWeaponFlashDualRightOffsetX) * sclx;
                    else if (rt_flashweaponid == PISTOL_WEAPON || rt_flashweaponid == BOWLINGBALL_WEAPON)
                    {
                        mappedCenterX += g_redSplitWeaponFlashPistolOffsetX * sclx;
                        mappedCenterY += g_redSplitWeaponFlashPistolOffsetY * scly;
                    }
                    if (g_redSplitHudDrawingView == 0)
                    {
                        mappedCenterX += g_redSplitWeaponFlashWideTopOffsetX * sclx;
                        mappedCenterY += g_redSplitWeaponFlashWideTopOffsetY * scly;
                    }
                    else
                    {
                        mappedCenterX += g_redSplitWeaponFlashWideBottomOffsetX * sclx;
                        mappedCenterY += g_redSplitWeaponFlashWideBottomOffsetY * scly;
                    }
                }
                mappedCenterY += flashWideOffsetY * scly;
            }
        }

        if (quarterView && guniqhudid != 0)
        {
            bool const pipebombTile = guniqhudid == HANDBOMB_WEAPON ||
                (picnum >= HANDTHROW && picnum <= HANDTHROW + 2);
            int const quarterWeaponID = rt_redSplitWeaponGroupActive ? scaleWeaponID : RT_RedSplitQuarterWeaponOffsetID(scaleWeaponID);
            int const quarterWeaponOffsetX = ((unsigned)quarterWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetX[quarterWeaponID] : 0;
            int const quarterWeaponOffsetY = ((unsigned)quarterWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetY[quarterWeaponID] : 0;
            if (!pipebombTile)
            {
                mappedCenterX += (viewX1 < (float)xdim * 0.25f ? g_redSplitWeaponQuarterLeftOffsetX : g_redSplitWeaponQuarterRightOffsetX) * sclx;
                mappedCenterY += g_redSplitWeaponQuarterOffsetY * scly;
            }
            mappedCenterX += quarterWeaponOffsetX * sclx;
            mappedCenterY += quarterWeaponOffsetY * scly;
            if (splitFistButton)
                mappedCenterY += 10.f * scly;
        }

        if (quarterView && rt_fxtile)
        {
            int const quarterFlashWeaponID = RT_RedSplitQuarterWeaponOffsetID(rt_flashweaponid);
            int const quarterFlashWeaponOffsetX = ((unsigned)quarterFlashWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetX[quarterFlashWeaponID] : 0;
            int const quarterFlashWeaponOffsetY = ((unsigned)quarterFlashWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetY[quarterFlashWeaponID] : 0;
            mappedCenterX += (viewX1 < (float)xdim * 0.25f ? g_redSplitWeaponFlashQuarterLeftOffsetX : g_redSplitWeaponFlashQuarterRightOffsetX) * sclx;
            mappedCenterY += g_redSplitWeaponQuarterOffsetY * scly;
            mappedCenterX += quarterFlashWeaponOffsetX * sclx;
            mappedCenterY += quarterFlashWeaponOffsetY * scly;
        }

        vx1 = mappedCenterX - halfW;
        vx2 = mappedCenterX + halfW;
        vy1 = mappedCenterY - halfH;
        vy2 = mappedCenterY + halfH;
    }
    else
    {
        vx1 = x1 * sclx + xo;
        vx2 = x2 * sclx + xo;
        vy1 = y1 * scly;
        vy2 = y2 * scly;
    }

    glBegin(GL_QUADS);
    glTexCoord2f(u1, v1); glVertex3f(vx1, vy1, -rt_globaldepth);
    glTexCoord2f(u2, v1); glVertex3f(vx2, vy1, -rt_globaldepth);
    glTexCoord2f(u2, v2); glVertex3f(vx2, vy2, -rt_globaldepth);
    glTexCoord2f(u1, v2); glVertex3f(vx1, vy2, -rt_globaldepth);
    glEnd();
    glPopMatrix();
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
#endif
}

void setfxcolor(int a1, int a2, int a3, int a4, int a5, int a6)
{
#ifdef USE_OPENGL
    rt_fxtile = 1;
    buildgl_setEnabled(GL_BLEND);
    buildgl_setDisabled(GL_ALPHA_TEST);
    glColor4f(1.f, 1.f, 1.f, 1.f);
    RT_SetColor1(a4, a5, a6, 255);
    RT_SetColor2(a1, a2, a3, 255);
    RT_SetTexComb(1);
#endif
}

void unsetfxcolor(void)
{
#ifdef USE_OPENGL
    rt_fxtile = 0;
    buildgl_setDisabled(GL_BLEND);
    buildgl_setEnabled(GL_ALPHA_TEST);
    RT_SetTexComb(0);
#endif
}

// The map's sky picture (RT_MapLook()->skyTile): a 360-degree panorama on a sphere round the eye, so it
// turns with the view's yaw and pitch. Equirectangular by default (top edge straight up, bottom edge
// straight down); a picture covering less is clamped at its edges. False: no picture (or it can't be
// loaded), the N64 sky then.
static bool RT_DisplaySkyPicture(void)
{
#ifdef USE_OPENGL
    rt_maplook_t const *const look = RT_MapLook();
    int const tile = look->skyTile;
    if (tile < 0 || tile >= MAXTILES || tilesiz[tile].x <= 0 || tilesiz[tile].y <= 0)
        return false;
    if (!waloff[tile])
        tileLoad(tile);
    int const method = (faketile[tile>>3]&pow2char[tile&7]) ? 0 : DAMETH_N64;
    pthtyp *const pth = texcache_fetch(tile, 0, 0, method);
    if (!pth)
        return false;

    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    rt_globalpicnum = -1;

    buildgl_setDisabled(GL_BLEND);
    buildgl_setDisabled(GL_ALPHA_TEST);
    buildgl_setDisabled(GL_CULL_FACE);
    RT_SetTexComb(0);
    RT_SetTexClamp(2);
    glColor4f(1.f, 1.f, 1.f, 1.f);

    int const slices = 32, stacks = 16;
    float const radius = 8192.f;  // view units * 2 (the view matrix halves): well inside the far plane
    float const repeat = look->skyRepeat;
    float const u0 = look->skyAng * (1.f / 2048.f) * repeat;
    float const vscale = 1.f / float(look->skyTop - look->skyBottom);
    for (int j = 0; j < stacks; j++)
    {
        float const p1 = 90.f - 180.f * j / stacks, p2 = 90.f - 180.f * (j + 1) / stacks;  // pitch, degrees
        float const v1 = (look->skyTop - p1) * vscale, v2 = (look->skyTop - p2) * vscale;
        float const c1 = cosf(p1 * (fPI / 180.f)), s1 = sinf(p1 * (fPI / 180.f));
        float const c2 = cosf(p2 * (fPI / 180.f)), s2 = sinf(p2 * (fPI / 180.f));
        glBegin(GL_QUAD_STRIP);
        for (int i = 0; i <= slices; i++)
        {
            float const a = 2.f * fPI * i / slices;  // Build angle: x east, y south, z down
            float const ca = cosf(a), sa = sinf(a);
            float const u = repeat * i / slices - u0;
            glTexCoord2f(u, v1);
            glVertex3f(rt_globalposx + radius * c1 * ca, rt_globalposy + radius * c1 * sa, rt_globalposz - radius * s1);
            glTexCoord2f(u, v2);
            glVertex3f(rt_globalposx + radius * c2 * ca, rt_globalposy + radius * c2 * sa, rt_globalposz - radius * s2);
        }
        glEnd();
    }
    return true;
#else
    return false;
#endif
}

void RT_DisplaySky(void)
{
#ifdef USE_OPENGL
    buildgl_setDisabled(GL_DEPTH_TEST);
    glDepthMask(GL_FALSE);
    rt_globaldepth = 0.f;
    bool const picture = RT_DisplaySkyPicture();
    setfxcolor(rt_sky_color[1].x, rt_sky_color[1].y, rt_sky_color[1].z, rt_sky_color[0].x, rt_sky_color[0].y, rt_sky_color[0].z);
    buildgl_setDisabled(GL_BLEND);
    if (!picture)
        RT_DisplayTileWorld(x_vt, y_vt + rt_globalhoriz - 100.f, 52.f * ((float)xdim / float(ydim)) * (240.f/320.f), 103.f, 3976, 0);
    glDepthMask(GL_TRUE);
    buildgl_setEnabled(GL_DEPTH_TEST);
#endif
}

void RT_DisablePolymost(int useShader)
{
#ifdef USE_OPENGL
    if (rt_renderactive)
        return;
    rt_renderactive = 1 | (useShader << 1);
    if (useShader)
        RT_SetShader();
    else
    {
        vec4f_t texturePosSize = { 0.f, 0.f, 1.f, 1.f };
        vec2f_t halfTexelSize = { 0.f, 0.f };
        polymost_setTexturePosSize(texturePosSize);
        polymost_setHalfTexelSize(halfTexelSize);
        polymost_setClamp(1+2);
        polymost_setFogEnabled(false);
        polymost_usePaletteIndexing(false);
    }
    RT_SetTexComb(0);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
#endif
}

void RT_EnablePolymost()
{
#ifdef USE_OPENGL
    if (!rt_renderactive)
        return;
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    buildgl_setDisabled(GL_CULL_FACE);
    if (rt_renderactive & 2)
    {
        polymost_resetVertexPointers();
        polymost_resetProgram();
    }
    polymost_setClamp(0);
    polymost_setFogEnabled(true);
    polymost_usePaletteIndexing(true);
    polymost2d = 0;
    rt_renderactive = 0;
#endif
}

void RT_LookVectorCalc(float dx, float dy, float dz)
{
#ifdef USE_OPENGL
    GLfloat tempmat[16];
    vec3f_t v_eye = {rt_globalposx * 0.5f, rt_globalposy * 0.5f, rt_globalposz * 0.5f};
    vec3f_t v_center = {rt_globalposx * 0.5f + dx, rt_globalposy * 0.5f + dy, rt_globalposz * 0.5f + dz};
    vec3f_t v_up = {0.f, 0.f, -1.f};
    // TODO: replace
    glPushMatrix();
    glLoadIdentity();
    buildgl_uLookAt(v_eye, v_center, v_up);
    glGetFloatv(GL_PROJECTION_MATRIX, tempmat);
    rt_look[0].x = tempmat[0];
    rt_look[0].y = tempmat[4];
    rt_look[0].z = tempmat[8];
    rt_look[1].x = tempmat[0+1];
    rt_look[1].y = tempmat[4+1];
    rt_look[1].z = tempmat[8+1];
    glPopMatrix();
#endif
}

void RT_SetSpecularCoords(float nx, float ny, float nz)
{
#ifdef USE_OPENGL
    float tx = nx * rt_boss2_cos - ny * rt_boss2_sin;
    float ty = nx * rt_boss2_sin + ny * rt_boss2_cos;
    float u = tx * rt_look[0].x + ty * rt_look[0].y + nz * rt_look[0].z;
    float v = tx * rt_look[1].x + ty * rt_look[1].y + nz * rt_look[1].z;
    glTexCoord2f((1.f + u) * 1008.f * rt_uvscale.x, (1.f + v) * 1008.f  * rt_uvscale.y);
#endif
}

void RT_SetupMatrix(void)
{
#ifdef USE_OPENGL
    float dx = 512.f * cosf(rt_globalang / (1024.f / fPI));
    float dy = 512.f * sinf(rt_globalang / (1024.f / fPI));
    float dz = -(rt_globalhoriz - 100.f) * 4.f;
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glScalef(0.5f, 0.5f, 0.5f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    int32_t viewWidth = windowxy2.x - windowxy1.x + 1;
    int32_t viewHeight = windowxy2.y - windowxy1.y + 1;
    if (viewWidth <= 0)
        viewWidth = xdim;
    if (viewHeight <= 0)
        viewHeight = ydim;
    // 2P Split Vertical: a tall view narrower than 4:3 keeps ud.fov as its horizontal FOV and shows
    // more vertically, up to single player's vertical FOV at fov 120 (rule B). r_split2p_fovrule
    // picks another rule for tests: 0 as the other views, 2 B uncapped, 3 between both (C).
    rt_tallView = g_fakeMultiMode >= 2 && g_redSplitDrawingView >= 0 && RedSplit_IsTallRect(viewWidth, viewHeight);
    float fovy;
    if (rt_tallView && viewWidth * 3 < viewHeight * 4 && g_redSplitTwoPlayerFovRule != 0)
    {
        float const aspect = (float)viewWidth / (float)viewHeight;
        float const t = tanf((float)ud.fov * (fPI / 180.f) / 2.f);
        float tv = g_redSplitTwoPlayerFovRule == 3 ? sqrtf(0.75f * t * t / aspect) : t / aspect;
        if (g_redSplitTwoPlayerFovRule == 1)
            tv = min(tv, 1.2990381f);
        fovy = atanf(tv) * 2.f * (180.f/fPI);
    }
    else
        fovy = atanf(tanf((float)ud.fov * (fPI / 180.f) / 2.f) * (3.f / 4.f)) * 2.f * (180.f/fPI);
    rt_lastFovy = fovy;
    rt_worldspritefactor = tanf(60.f * (fPI / 180.f) / 2.f) / tanf(fovy * (fPI / 180.f) / 2.f);
    buildgl_setPerspective(fovy, (float)viewWidth/(float)viewHeight, 5.f, 16384.f);

    vec3f_t v_eye = {rt_globalposx * 0.5f, rt_globalposy * 0.5f, rt_globalposz * 0.5f};
    vec3f_t v_center = {rt_globalposx * 0.5f + dx, rt_globalposy * 0.5f + dy, rt_globalposz * 0.5f + dz};
    vec3f_t v_up = {0.f, 0.f, -1.f};
    buildgl_uLookAt(v_eye, v_center, v_up);

    glGetFloatv(GL_PROJECTION_MATRIX, rt_projmatrix);
    RT_LookVectorCalc(dx, dy, dz);
#endif
}

static inline int RT_PicSizLog(int siz)
{
    int lg = 0;
    while (siz > (1 << lg))
        lg++;
    return lg;
}

void RT_SetTexture(int tilenum, int explosion = 0)
{
#ifdef USE_OPENGL
    if (rt_globalpicnum == tilenum)
        return;
    
    rt_globalpicnum = tilenum;

    tilenum += animateoffs(tilenum, 0);

    if (!waloff[tilenum])
        tileLoad(tilenum);

    int tileid = rt_tilemap[tilenum];

    int method = DAMETH_N64 | (explosion ? DAMETH_N64_INTENSIVITY : 0);
    if (faketile[tilenum>>3]&pow2char[tilenum&7])
        method = 0;
    pthtyp *pth = texcache_fetch(tilenum, 0, 0, method);
    if (pth)
    {
        buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
        if (!buildgl_samplerObjectsEnabled())
        {
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
        }
        else
        {
            buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
        }
    }

    int clamp = 0;

    if (tileid >= 0)
    {
        auto& tinfo = rt_tileinfo[tileid];
        int logx = RT_PicSizLog(tinfo.dimx);
        int logy = RT_PicSizLog(tinfo.dimy);
        if ((1<<logx) != tinfo.dimx)
            clamp |= 1;
        if ((1<<logy) != tinfo.dimy)
            clamp |= 2;
        rt_uvscale.x = 1.f/float(32 * tinfo.dimx);
        rt_uvscale.y = 1.f/float(32 * tinfo.dimy);
    }
    else
    {
        int logx = RT_PicSizLog(tilesiz[tilenum].x);
        int logy = RT_PicSizLog(tilesiz[tilenum].y);
        if ((1<<logx) != tilesiz[tilenum].x)
            clamp |= 1;
        if ((1<<logy) != tilesiz[tilenum].y)
            clamp |= 2;
        rt_uvscale.x = 1.f/float(32 * tilesiz[tilenum].x);
        rt_uvscale.y = 1.f/float(32 * tilesiz[tilenum].y);
    }

    RT_SetTexClamp(clamp);
#endif
}

void RT_CalculateShade(int x, int y, int z, int shade);

// Palette number to fetch the texture of the sprite being drawn with (see RT_SpriteTexPal).
static int rt_spritetexpal;

// Sets rt_globalpal, the shade and rt_spritetexpal for a sprite about to be drawn. A player's
// color palette number is not used for shading: the color is in the texture instead.
static void RT_SetSpriteShade(tspritetype const *tspr)
{
    rt_spritetexpal = RT_SpriteTexPal(tspr);
    rt_globalpal = rt_spritetexpal ? 0 : tspr->pal;
    RT_CalculateShade(tspr->x/2, tspr->y/2, tspr->z/2, tspr->shade);
}

void RT_CalculateShade(int x, int y, int z, int shade)
{
    if (shade > 126)
        shade = -127;
    shade = (28 - shade) * 9;
    if (shade > 256)
        shade = 256;
    if (shade < 0)
        shade = 0;

    int dx = abs(globalposx/2 - x);
    int dy = abs(globalposy/2 - y);
    globalcolorblue = 256 - ((min(dx, dy) >> 3) + max(dx, dy) + (min(dx, dy) >> 2)) / 60;
    if (shade == 256 || rt_fogactive)
        globalcolorblue = 256;

    int sectnum;
    if (g_player[screenpeek].ps->newowner >= 0)
        sectnum = sprite[g_player[screenpeek].ps->newowner].sectnum;
    else
        sectnum = g_player[screenpeek].ps->cursectnum;

    if (sectnum >= 0 && sector[sectnum].lotag == ST_2_UNDERWATER)
        rt_globalpal = 1;

    globalcolorred = globalcolorblue;
    globalcolorgreen = globalcolorblue;
    switch (rt_globalpal)
    {
    case 1:
        globalcolorred /= 2;
        globalcolorgreen /= 2;
        break;
    case 2:
        globalcolorgreen /= 2;
        globalcolorblue /= 2;
        break;
    case 4:
        globalcolorred = 0;
        globalcolorgreen = 0;
        globalcolorblue = 0;
        break;
    case 6:
    case 8:
    case 14:
        globalcolorred /= 2;
        globalcolorblue /= 2;
        break;
    }

    if (g_player[screenpeek].ps->heat_on)
    {
        globalcolorgreen = (globalcolorgreen * 0x180) >> 8;
        globalcolorred = (globalcolorred * 0xab) >> 8;
        globalcolorblue = (globalcolorblue * 0xab) >> 8;
        shade = (shade + 512) / 3;
    }
    globalcolorred = (globalcolorred * shade) / 256;
    globalcolorgreen = (globalcolorgreen * shade) / 256;
    globalcolorblue = (globalcolorblue * shade) / 256;
    if (globalcolorred < 0)
        globalcolorred = 0;
    if (globalcolorred > 255)
        globalcolorred = 255;
    if (globalcolorgreen < 0)
        globalcolorgreen = 0;
    if (globalcolorgreen > 255)
        globalcolorgreen = 255;
    if (globalcolorblue < 0)
        globalcolorblue = 0;
    if (globalcolorblue > 255)
        globalcolorblue = 255;
}

void RT_DrawCeiling(int sectnum)
{
#ifdef USE_OPENGL
    auto rt_sect = &rt_sector[sectnum];
    auto sect = &sector[sectnum];
    RT_SetTexComb(0);
    RT_SetTexture(sector[sectnum].ceilingpicnum);
    rt_globalpal = sect->ceilingpal;
    rt_globalshade = sect->ceilingshade;
    RT_FogShade(rt_globalshade);
    glBegin(GL_TRIANGLES);
    for (int i = 0; i < rt_sect->ceilingvertexnum * 3; i++)
    {
        auto vtx = rt_sectvtx[rt_sect->ceilingvertexptr+i];
        float x = vtx.x;
        float y = vtx.y;
        float z = getceilzofslope(sectnum, vtx.x * 2, vtx.y * 2) >> 5;
        glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y); 
        RT_CalculateShade(vtx.x, vtx.y, vtx.z, rt_globalshade);
        glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), 1.f);
        glVertex3f(x, y, z);
    }
    glEnd();
#endif
}

void RT_DrawFloor(int sectnum)
{
#ifdef USE_OPENGL
    auto rt_sect = &rt_sector[sectnum];
    auto sect = &sector[sectnum];
    RT_SetTexComb(0);
    int method = DAMETH_N64;
    RT_SetTexture(sector[sectnum].floorpicnum);
    rt_globalpal = sect->floorpal;
    rt_globalshade = sect->floorshade;
    RT_FogShade(rt_globalshade);
    glBegin(GL_TRIANGLES);
    for (int i = 0; i < rt_sect->floorvertexnum * 3; i++)
    {
        auto vtx = rt_sectvtx[rt_sect->floorvertexptr+i];
        float x = vtx.x;
        float y = vtx.y;
        float z = getflorzofslope(sectnum, vtx.x * 2, vtx.y * 2) >> 5;
        glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y); 
        RT_CalculateShade(vtx.x, vtx.y, vtx.z, rt_globalshade);
        glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), 1.f);
        glVertex3f(x, y, z);
    }
    glEnd();
#endif
}

void RT_SetTileGlobals(int tilenum)
{
    int tileid = rt_tilemap[tilenum];
    if (tileid < 0)
    {
        globaltilescale = { 1.f, 1.f };

        globaltiledim = globaltilesiz = { float(tilesiz[tilenum].x), float(tilesiz[tilenum].y) };
        return;
    }
    globaltilescale = { float(rt_tileinfo[tileid].sizx) / float(rt_tileinfo[tileid].dimx),
                        float(rt_tileinfo[tileid].sizy) / float(rt_tileinfo[tileid].dimy) };

    globaltilesiz = { float(rt_tileinfo[tileid].sizx), float(rt_tileinfo[tileid].sizy) };
    globaltiledim = { float(rt_tileinfo[tileid].dimx), float(rt_tileinfo[tileid].dimy) };
}

void RT_SetWallGlobals(int wallnum, int cstat)
{
    globalxrepeat = wall[wallnum].xrepeat / globaltilescale.x;
    globalxpanning = wall[wallnum].xpanning / globaltilescale.x;
    globalyrepeat = wall[wallnum].yrepeat / (4.f * globaltilescale.y);
    if (!(cstat & 256))
    {
        globalyrepeat = -globalyrepeat;
        globalypanning = (globaltiledim.y / 256.f) * wall[wallnum].ypanning;
    }
    else
        globalypanning = (globaltiledim.y / 256.f) * (255 - wall[wallnum].ypanning);

    globalwallvoffset = globalypanning * 32.f;
    if (cstat & 4)
        globalwallvoffset += globaltiledim.y * 32.f;

    globalwallu1 = globalxpanning * 32.f;
    globalwallu2 = globalwallu1 + (globalxrepeat * 8.f) * 32.f;
}

void RT_SetWallGlobals2(int wallnum, int cstat)
{
    int nextwall = wall[wallnum].nextwall;
    globalxrepeat = wall[wallnum].xrepeat / globaltilescale.x;
    globalxpanning = wall[nextwall].xpanning / globaltilescale.x;
    globalyrepeat = wall[wallnum].yrepeat / (4.f * globaltilescale.y);
    if (!(cstat & 256))
    {
        globalyrepeat = -globalyrepeat;
        globalypanning = (globaltiledim.y / 256.f) * wall[nextwall].ypanning;
    }
    else
        globalypanning = (globaltiledim.y / 256.f) * (255 - wall[nextwall].ypanning);

    globalwallvoffset = globalypanning * 32.f;
    if (cstat & 4)
        globalwallvoffset += globaltiledim.y * 32.f;

    globalwallu1 = globalxpanning * 32.f;
    globalwallu2 = globalwallu1 + (globalxrepeat * 8.f) * 32.f;
}

void RT_HandleWallCstat(int cstat)
{
    if (cstat & 8)
    {
        float t = globalwallu2;
        globalwallu2 = globalwallu1;
        globalwallu1 = t;
    }
    float v3 = min(globalwallv1, globalwallv2);
    if (v3 < -32760.f)
    {
        float adjust = ((int(fabs(v3) - 32760.f) + 4095) & ~4095);
        globalwallv1 += adjust;
        globalwallv2 += adjust;
        globalwallv3 += adjust;
        globalwallv4 += adjust;
    }
    v3 = max(globalwallv1, globalwallv2);
    if (v3 > 32760.f)
    {
        float adjust = ((int(v3 - 32760.f) + 4095) & ~4095);
        globalwallv1 -= adjust;
        globalwallv2 -= adjust;
        globalwallv3 -= adjust;
        globalwallv4 -= adjust;
    }

}

void RT_HandleWallCstatSlope(int cstat)
{
    if (cstat & 8)
    {
        float t = globalwallu2;
        globalwallu2 = globalwallu1;
        globalwallu1 = t;
    }
    float v3 = min({ globalwallv1, globalwallv2, globalwallv3, globalwallv4 });
    if (v3 < -32760.f)
    {
        float adjust = ((int(v3 - -32760.f) + 4095) & ~4095);
        globalwallv1 += adjust;
        globalwallv2 += adjust;
        globalwallv3 += adjust;
        globalwallv4 += adjust;
    }
    v3 = max({ globalwallv1, globalwallv2, globalwallv3, globalwallv4 });
    if (v3 > 32760.f)
    {
        float adjust = ((int(v3 - 32760.f) + 4095) & ~4095);
        globalwallv1 -= adjust;
        globalwallv2 -= adjust;
        globalwallv3 -= adjust;
        globalwallv4 -= adjust;
    }

}

int RT_WallCalc_NoSlope(int sectnum, int wallnum)
{
    auto &w = wall[wallnum];
    int nextsectnum = w.nextsector;

    int ret = 0;
    rt_wallpolycount = 0;
    if (nextsectnum == -1)
    {
        int z1 = sector[sectnum].ceilingz;
        int z2 = sector[sectnum].floorz;
        int z1s = z1 >> 4;
        int z2s = z2 >> 4;
        if (z1s == z2s)
            return ret;

        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int v10 = z1s;
        if (w.cstat & 4)
            v10 = z2s;

        RT_SetTileGlobals(w.picnum);
        RT_SetWallGlobals(wallnum, w.cstat);
        globalwallv1 = (v10 - z1s) * globalyrepeat + globalwallvoffset;
        globalwallv2 = (v10 - z2s) * globalyrepeat + globalwallvoffset;
        RT_HandleWallCstat(w.cstat);
        wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
        wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+2].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+2].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+3].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+3].v = globalwallv1;
        rt_wallpolycount++;
        ret |= 8;
        return ret;
    }
    if ((sector[sectnum].ceilingstat&1) == 0 || (sector[nextsectnum].ceilingstat&1) == 0)
    {
        int z1 = sector[sectnum].ceilingz;
        int z2 = sector[nextsectnum].ceilingz;
        int z1s = z1 >> 4;
        int z2s = z2 >> 4;
        if (z1s < z2s)
        {
            int wx1 = w.x;
            int wy1 = w.y;
            int wx2 = wall[w.point2].x;
            int wy2 = wall[w.point2].y;
            int v10;
            int cstat = w.cstat;
            if ((cstat & 4) == 0)
            {
                cstat |= 4;
                v10 = z2s;
            }
            else
            {
                cstat &= ~4;
                v10 = z1s;
            }
            RT_SetTileGlobals(w.picnum);
            RT_SetWallGlobals(wallnum, cstat);
            globalwallv1 = (v10 - z1s) * globalyrepeat + globalwallvoffset;
            globalwallv2 = (v10 - z2s) * globalyrepeat + globalwallvoffset;
            RT_HandleWallCstat(cstat);
            wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
            wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
            wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
            wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+2].z = z2 >> 5;
            wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+2].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+3].z = z1 >> 5;
            wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+3].v = globalwallv1;
            rt_wallpolycount++;
            ret |= 1;
        }
    }
    if ((sector[sectnum].floorstat&1) == 0 || (sector[nextsectnum].floorstat&1) == 0)
    {
        int z1 = sector[nextsectnum].floorz;
        int z2 = sector[sectnum].floorz;
        int z1s = z1 >> 4;
        int z2s = z2 >> 4;
        if (z1s < z2s)
        {
            int wx1 = w.x;
            int wy1 = w.y;
            int wx2 = wall[w.point2].x;
            int wy2 = wall[w.point2].y;
            int v10;
            int cstat = w.cstat;
            if ((cstat & 2) == 0)
            {
                if (cstat&4)
                    v10 = sector[sectnum].ceilingz>>4;
                else
                    v10 = z1s;
                cstat &= ~4;
                RT_SetTileGlobals(w.picnum);
                RT_SetWallGlobals(wallnum, cstat);
            }
            else
            {
                RT_SetTileGlobals(wall[w.nextwall].picnum);
                if (wall[w.nextwall].cstat & 4)
                    v10 = sector[sectnum].ceilingz>>4;
                else
                    v10 = z1s;
                RT_SetWallGlobals2(wallnum, wall[w.nextwall].cstat & ~4);
            }
            globalwallv1 = (v10 - z1s) * globalyrepeat + globalwallvoffset;
            globalwallv2 = (v10 - z2s) * globalyrepeat + globalwallvoffset;
            RT_HandleWallCstat(cstat);
            wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
            wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
            wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
            wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+2].z = z2 >> 5;
            wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+2].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+3].z = z1 >> 5;
            wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+3].v = globalwallv1;
            rt_wallpolycount++;
            ret |= 2;
        }
    }
    if ((w.cstat & 32) == 0)
    {
        if (w.cstat & 16)
        {
            int wx = abs(globalposx - (w.x + wall[w.point2].x) / 2);
            int wy = abs(globalposy - (w.y + wall[w.point2].y) / 2);
            maskdrawlist[sortspritescnt].dist = (min(wx, wy) >> 3) + max(wx, wy) + (min(wx, wy) >> 2);
            maskdrawlist[sortspritescnt].index = wallnum | 32768;
            sortspritescnt++;
        }
    }
    else
    {
        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int z1 = getceilzofslope(nextsectnum, wx1, wy1);
        int z2 = getflorzofslope(nextsectnum, wx1, wy1);
        int v9;
        if (w.cstat & 4)
            v9 = sector[sectnum].ceilingz;
        else
            v9 = sector[nextsectnum].floorz;
        RT_SetTileGlobals(w.overpicnum);
        RT_SetWallGlobals(wallnum, w.cstat & ~4);
        globalwallv1 = ((v9>>4) - (z1>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv2 = ((v9>>4) - (z2>>4)) * globalyrepeat + globalwallvoffset;
        wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
        wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+2].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+2].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+3].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+3].v = globalwallv1;
        rt_wallpolycount++;
        ret |= 4;
    }
    return ret;
}

int RT_WallCalc_Slope(int sectnum, int wallnum)
{
    auto &w = wall[wallnum];
    int nextsectnum = w.nextsector;

    int ret = 0;
    rt_wallpolycount = 0;
    if (nextsectnum == -1)
    {
        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int z1 = getceilzofslope(sectnum, wx1, wy1);
        int z2 = getflorzofslope(sectnum, wx1, wy1);
        int z3 = getflorzofslope(sectnum, wx2, wy2);
        int z4 = getceilzofslope(sectnum, wx2, wy2);
        if ((z1 >> 4) == (z2 >> 4) && (z3 >> 4) == (z4 >> 4))
            return ret;

        int v2;
        if (w.cstat & 4)
            v2 = sector[sectnum].floorz;
        else
            v2 = sector[sectnum].ceilingz;
        RT_SetTileGlobals(w.picnum);
        RT_SetWallGlobals(wallnum, w.cstat);

        globalwallv1 = ((v2>>4) - (z1>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv2 = ((v2>>4) - (z2>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv3 = ((v2>>4) - (z3>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv4 = ((v2>>4) - (z4>>4)) * globalyrepeat + globalwallvoffset;
        RT_HandleWallCstatSlope(w.cstat);
        wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
        wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+2].z = z3 >> 5;
        wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+2].v = globalwallv3;
        wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+3].z = z4 >> 5;
        wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+3].v = globalwallv4;
        rt_wallpolycount++;
        ret |= 8;
        return ret;
    }
    if ((sector[sectnum].ceilingstat&1) == 0 || (sector[nextsectnum].ceilingstat&1) == 0)
    {
        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int z1 = getceilzofslope(sectnum, wx1, wy1);
        int z2 = getceilzofslope(nextsectnum, wx1, wy1);
        int z3 = getceilzofslope(nextsectnum, wx2, wy2);
        int z4 = getceilzofslope(sectnum, wx2, wy2);
        if (((z2>>4) >= (z1>>4) || (z3>>4) >= (z4>>4))
          && (z2>>4) != (z1>>4) || (z3>>4) != (z4>>4))
        {
            int v14 = min(z1>>4, z2>>4);
            int vz4 = min(z3>>4, z4>>4);
            int vz;
            int cstat = w.cstat;
            if (w.cstat & 4)
            {
                cstat &= ~4;
                vz = sector[sectnum].ceilingz;
            }
            else
            {
                cstat |= 4;
                vz = sector[nextsectnum].ceilingz;
            }
            RT_SetTileGlobals(w.picnum);
            RT_SetWallGlobals(wallnum, cstat);
            globalwallv1 = ((vz>>4) - v14) * globalyrepeat + globalwallvoffset;
            globalwallv2 = ((vz>>4) - (z2>>4)) * globalyrepeat + globalwallvoffset;
            globalwallv3 = ((vz>>4) - (z3>>4)) * globalyrepeat + globalwallvoffset;
            globalwallv4 = ((vz>>4) - vz4) * globalyrepeat + globalwallvoffset;
            RT_HandleWallCstatSlope(cstat);
            wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+0].z = v14 >> 1;
            wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
            wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
            wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+2].z = z3 >> 5;
            wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+2].v = globalwallv3;
            wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+3].z = vz4 >> 1;
            wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+3].v = globalwallv4;
            rt_wallpolycount++;
            ret |= 1;
        }
    }
    if ((sector[sectnum].floorstat&1) == 0 || (sector[nextsectnum].floorstat&1) == 0)
    {
        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int z1 = getflorzofslope(nextsectnum, wx1, wy1);
        int z2 = getflorzofslope(sectnum, wx1, wy1);
        int z3 = getflorzofslope(sectnum, wx2, wy2);
        int z4 = getflorzofslope(nextsectnum, wx2, wy2);
        if (((z2>>4) >= (z1>>4) || (z3>>4) >= (z4>>4))
          && (z2>>4) != (z1>>4) || (z3>>4) != (z4>>4))
        {
            int v14 = max(z1>>4, z2>>4);
            int vz4 = max(z3>>4, z4>>4);
            int vz;
            int cstat;
            if (w.cstat & 2)
            {
                RT_SetTileGlobals(wall[w.nextwall].picnum);
                if (wall[w.nextwall].cstat & 4)
                {
                    cstat = w.cstat;
                    vz = sector[sectnum].ceilingz;
                    RT_SetWallGlobals2(wallnum, wall[w.nextwall].cstat & ~4);
                }
                else
                {
                    cstat = w.cstat;
                    vz = sector[nextsectnum].floorz;
                    RT_SetWallGlobals2(wallnum, wall[w.nextwall].cstat & ~4);
                }
            }
            else
            {
                if (w.cstat & 4)
                    vz = sector[sectnum].ceilingz;
                else
                    vz = sector[nextsectnum].floorz;
                cstat = w.cstat & ~4;
                RT_SetTileGlobals(w.picnum);
                RT_SetWallGlobals(wallnum, cstat);
            }
            globalwallv1 = ((vz>>4) - (z1>>4)) * globalyrepeat + globalwallvoffset;
            globalwallv2 = ((vz>>4) - v14) * globalyrepeat + globalwallvoffset;
            globalwallv3 = ((vz>>4) - vz4) * globalyrepeat + globalwallvoffset;
            globalwallv4 = ((vz>>4) - (z4>>4)) * globalyrepeat + globalwallvoffset;
            RT_HandleWallCstatSlope(cstat);
            wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
            wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
            wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
            wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
            wallvtx[rt_wallpolycount*4+1].z = v14 >> 1;
            wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
            wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
            wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+2].z = vz4 >> 1;
            wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+2].v = globalwallv3;
            wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
            wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
            wallvtx[rt_wallpolycount*4+3].z = z4 >> 5;
            wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
            wallvtx[rt_wallpolycount*4+3].v = globalwallv4;
            rt_wallpolycount++;
            ret |= 2;
        }
    }
    if ((w.cstat & 32) == 0)
    {
        if (w.cstat & 16)
        {
            int wx = abs(globalposx - (w.x + wall[w.point2].x) / 2);
            int wy = abs(globalposy - (w.y + wall[w.point2].y) / 2);
            maskdrawlist[sortspritescnt].dist = (min(wx, wy) >> 3) + max(wx, wy) + (min(wx, wy) >> 2);
            maskdrawlist[sortspritescnt].index = wallnum | 32768;
            sortspritescnt++;
        }
    }
    else
    {
        int wx1 = w.x;
        int wy1 = w.y;
        int wx2 = wall[w.point2].x;
        int wy2 = wall[w.point2].y;
        int z1 = getceilzofslope(nextsectnum, wx1, wy1);
        int z2 = getflorzofslope(nextsectnum, wx1, wy1);
        int z3 = getflorzofslope(nextsectnum, wx2, wy2);
        int z4 = getceilzofslope(nextsectnum, wx2, wy2);
        int v2;
        if (w.cstat & 4)
            v2 = sector[sectnum].ceilingz;
        else
            v2 = sector[nextsectnum].floorz;
        int cstat = w.cstat & ~4;
        RT_SetTileGlobals(w.overpicnum);
        RT_SetWallGlobals(wallnum, cstat);

        globalwallv1 = ((v2>>4) - (z1>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv2 = ((v2>>4) - (z2>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv3 = ((v2>>4) - (z3>>4)) * globalyrepeat + globalwallvoffset;
        globalwallv4 = ((v2>>4) - (z4>>4)) * globalyrepeat + globalwallvoffset;
        RT_HandleWallCstatSlope(cstat);
        wallvtx[rt_wallpolycount*4+0].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+0].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+0].z = z1 >> 5;
        wallvtx[rt_wallpolycount*4+0].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+0].v = globalwallv1;
        wallvtx[rt_wallpolycount*4+1].x = wx1 >> 1;
        wallvtx[rt_wallpolycount*4+1].y = wy1 >> 1;
        wallvtx[rt_wallpolycount*4+1].z = z2 >> 5;
        wallvtx[rt_wallpolycount*4+1].u = globalwallu1;
        wallvtx[rt_wallpolycount*4+1].v = globalwallv2;
        wallvtx[rt_wallpolycount*4+2].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+2].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+2].z = z3 >> 5;
        wallvtx[rt_wallpolycount*4+2].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+2].v = globalwallv3;
        wallvtx[rt_wallpolycount*4+3].x = wx2 >> 1;
        wallvtx[rt_wallpolycount*4+3].y = wy2 >> 1;
        wallvtx[rt_wallpolycount*4+3].z = z4 >> 5;
        wallvtx[rt_wallpolycount*4+3].u = globalwallu2;
        wallvtx[rt_wallpolycount*4+3].v = globalwallv4;
        rt_wallpolycount++;
        ret |= 4;
    }
    return ret;
}

int RT_WallCalc(int sectnum, int wallnum)
{
    int cstat = sector[sectnum].floorstat | sector[sectnum].ceilingstat;
    int nextsectnum = wall[wallnum].nextsector;
    if (nextsectnum != -1)
        cstat |= sector[nextsectnum].floorstat | sector[nextsectnum].ceilingstat;
    if (cstat & 2)
        return RT_WallCalc_Slope(sectnum, wallnum);
    return RT_WallCalc_NoSlope(sectnum, wallnum);
}

void RT_SetupDrawMask(void)
{
#ifdef USE_OPENGL
    rt_lastpicnum = 0;
    rt_boss2 = 0;
    rt_spritezbufferhack = 0;
    rt_fxtile = 0;
    rt_curfxcolor = 0;
    viewangcos = cosf(rt_globalang * BANG2RAD);
    viewangsin = sinf(rt_globalang * BANG2RAD);
    RT_SetTexComb(0);

    buildgl_setEnabled(GL_BLEND);
    buildgl_setEnabled(GL_ALPHA_TEST);
    buildgl_setDisabled(GL_CULL_FACE);
    glDepthMask(GL_FALSE);
#endif
}

void RT_DrawSpriteFace(float x, float y, float z, int pn)
{
#ifdef USE_OPENGL
    if (rt_tspriteptr->xrepeat == 0 || rt_tspriteptr->yrepeat == 0)
        return;

    float sw = rt_projmatrix[15] + rt_projmatrix[3] * x + rt_projmatrix[7] * y + rt_projmatrix[11] * z;
    if (sw == 0.f)
        return;
    float sx = (rt_projmatrix[12] + rt_projmatrix[0] * x + rt_projmatrix[4] * y + rt_projmatrix[8] * z) / sw;
    float sy = (rt_projmatrix[13] + rt_projmatrix[1] * x + rt_projmatrix[5] * y + rt_projmatrix[9] * z) / sw;
    float sz = (rt_projmatrix[14] + rt_projmatrix[2] * x + rt_projmatrix[6] * y + rt_projmatrix[10] * z) / sw;
    if (sx < -2 || sx > 2.f || sy < -2.f || sy > 2.f || sz < 0.f || sz > 1.f)
        return;
    
    rt_globaldepth = sz;

    float tt = (1.f - sz) * rt_worldspritefactor;

    glColor4f(globalcolorred * (1.f / 255.f), globalcolorgreen * (1.f / 255.f), globalcolorblue * (1.f / 255.f), rt_globalalpha * (1.f / 255.f));
    if (rt_fogactive)
    {
        RT_FogShade(rt_tspriteptr->shade);
        rt_fogeye[3] = RT_FogAt(rt_tspriteptr->x, rt_tspriteptr->y, rt_tspriteptr->z);
        RT_FogUniforms();
    }
    RT_DynLightFix(x, y, z);
    RT_DisplayTileWorld(sx * x_vs + x_vt, -sy * y_vs + y_vt, rt_tspriteptr->xrepeat * tt * 4.f, rt_tspriteptr->yrepeat * tt * 4.f,
        rt_tspritepicnum, rt_tspriteptr->cstat, 0);
    RT_DynLightFixEnd();
    if (rt_fogactive)
    {
        rt_fogeye[3] = -1.f;
        RT_FogUniforms();
    }
    //RT_DisplayTileWorld(sx * x_vs + x_vt, -sy * y_vs + y_vt, 4.f, 4.f,
    //    rt_tspriteptr->picnum, rt_tspriteptr->cstat);
#endif
}

void RT_DrawSpriteFlat(int spritenum, int sectnum, int distance)
{
#ifdef USE_OPENGL
    rt_lastpicnum = 0;
    RT_SetSpriteShade(rt_tspriteptr);
    int xoff = picanm[rt_tspritepicnum].xofs;
    int yoff = picanm[rt_tspritepicnum].yofs;
    int v20 = (tilesiz[rt_tspritepicnum].x * rt_tspriteptr->xrepeat) / 16;
    int v11 = (tilesiz[rt_tspritepicnum].y * rt_tspriteptr->yrepeat) / 8;
    int v6 = ((xoff + rt_tspriteptr->xoffset) * rt_tspriteptr->xrepeat) / 8;
    if (rt_tspriteptr->cstat&128)
        rt_tspriteptr->z += (v11 >> 1) * 32;
    if (rt_tspriteptr->cstat&8) {
    }

    rt_tspriteptr->z += (yoff + rt_tspriteptr->yoffset) * rt_tspriteptr->yrepeat * -4;

    int sz = (rt_tspriteptr->z >> 5) - v11;
    float v1, v2;
    if (rt_tspriteptr->cstat&4)
    {
        v1 = 0.f;
        v2 = 1.f;
    }
    else
    {
        v1 = 1.f;
        v2 = 0.f;
    }

    rt_globalalpha = 255;
    if (rt_tspriteptr->cstat&2)
        rt_globalalpha = 192;
    if (rt_tspriteptr->cstat&512)
        rt_globalalpha = 128;

    int16_t v40 = (rt_tspriteptr->x / 2.f);
    int16_t v48 = (rt_tspriteptr->y / 2.f);
    int16_t v46 = v48;
    int16_t v3e = v40;

    if((rt_tspriteptr->cstat&48)==0)
    {
        switch(sprite[spritenum].picnum)
        {
        case 0xa0:
        case 0x21a:
        case 0x220:
        case 0x23d:
        case 0x244:
        case 0x245:
        case 0x246:
        case 0x247:
        case 0x25f:
        case 0x260:
        case 0x267:
        case 0x268:
        case 0x269:
        case 0x26a:
        case 0x26b:
        case 0x279:
        case 0x27a:
        case 0x27b:
        case 0x27c:
        case 0x27d:
        case 700:
        case 0x38c:
        case 0x38d:
        case 0x38e:
        case 0x398:
        case 0x399:
        case 0x3ac:
        case 0x3b6:
        case 0x3ce:
        case 0x3cf:
        case 0x3d1:
        case 0x3df:
        case 0x3e1:
        case 0x3e2:
        case 0x3e3:
        case 0x3e4:
        case 0x3e5:
        case 0x3ed:
        case 0x444:
        case 0x4c5:
        case 0x4c9:
        case 0x4ec:
        case 0x8df:
        case 0x8fc:
        case 0x905:
        case 0x907:
        case 0xd65:
        case 0x1119:
        case 0x11c6:
        case 0x11e7:
        case 0x11ea:
        case 0x11eb:
        case 0x131a:
            break;
        default:
            RT_DrawSpriteFace(v40/2, v48/2, (sz + (v11>>1))/2, rt_tspritepicnum);
            return;
        }
        float ds = viewangsin * v20;
        float dc = viewangcos * v20;
        v40 += ds;
        v3e -= ds;
        v46 += dc;
        v48 -= dc;
    }
    else if((rt_tspriteptr->cstat&48)==16)
    {
        float ang = rt_tspriteptr->ang / (1024.f/180.f);
        if (rt_spritezbufferhack)
        {
            int zoff = distance / 120;
            if (zoff < 4)
                zoff = 4;
            float zs = sin((ang+90.f)/(180.f/fPI));
            float zc = cos((ang+90.f)/(180.f/fPI));
            v3e += zs * zoff;
            v46 -= zc * zoff;
        }
        int o1 = v3e, o2 = v46;
        float fs = sin((ang-180.f)/(180.f/fPI));
        float fc = cos((ang-180.f)/(180.f/fPI));
        v40 = o1 + fs * v20 + fs * v6;
        v3e = o1 - fs * v20 + fs * v6;
        v46 = o2 + fc * v20;
        v48 = o2 - fc * v20;
    }

    int sz2;
    if (rt_tspriteptr->cstat & 8)
    {
        sz2 = sz;
        sz += v11;
    }
    else
    {
        sz2 = sz + v11;
    }

    if (!waloff[rt_tspritepicnum])
        tileLoad(rt_tspritepicnum);
    
    int method = DAMETH_CLAMPED | DAMETH_N64 | (rt_fxtile ? DAMETH_N64_INTENSIVITY : 0);
    if (faketile[rt_tspritepicnum>>3]&pow2char[rt_tspritepicnum&7])
        method = DAMETH_CLAMPED;
    pthtyp *pth = texcache_fetch(rt_tspritepicnum, (method & DAMETH_N64) ? rt_spritetexpal : 0, 0, method);

    if (!pth)
        return;
    
    RT_SetTexClamp(1+2);
    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
    {
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    }
    //rt_globalalpha = 128;
    RT_FogShade(rt_tspriteptr->shade);
    glColor4f(globalcolorred * (1.f / 255.f), globalcolorgreen * (1.f / 255.f), globalcolorblue * (1.f / 255.f), rt_globalalpha * (1.f / 255.f));
    glBegin(GL_QUADS);
    glTexCoord2f(v1, 0.f); glVertex3f(v3e, v46, sz);
    glTexCoord2f(v2, 0.f); glVertex3f(v40, v48, sz);
    glTexCoord2f(v2, 1.f); glVertex3f(v40, v48, sz2);
    glTexCoord2f(v1, 1.f); glVertex3f(v3e, v46, sz2);
    glEnd();
#endif
}

void RT_DrawSpriteFloor(void)
{
#ifdef USE_OPENGL
    float u1, v1, u2, v2;
    if ((rt_tspriteptr->cstat&8) == 0)
    {
        v1 = 1.f;
        v2 = 0.f;
    }
    else
    {
        v1 = 0.f;
        v2 = 1.f;
    }
    if ((rt_tspriteptr->cstat&4) == 0)
    {
        u1 = 1.f;
        u2 = 0.f;
    }
    else
    {
        u1 = 0.f;
        u2 = 1.f;
    }

    uint8_t alpha;
    if ((rt_tspriteptr->cstat & 2) == 0)
        alpha = 255;
    else
    {
        if (rt_tspriteptr->cstat & 512)
            alpha = 128;
        else
            alpha = 192;
    }

    RT_SetSpriteShade(rt_tspriteptr);

    int sx = (tilesiz[rt_tspritepicnum].x * rt_tspriteptr->xrepeat) / 16;
    int sy = (tilesiz[rt_tspritepicnum].y * rt_tspriteptr->yrepeat) / 16;

    float ang = (rt_tspriteptr->ang / (1024.f/180.f) + 90.f) / (180.f/fPI);
    float ds = sin(ang);
    float dc = cos(ang);

    float x = rt_tspriteptr->x / 2;
    float y = rt_tspriteptr->y / 2;
    float z;
    if (rt_spritezbufferhack)
    {
        int dz = abs(globalposz - rt_tspriteptr->z);
        z = (-rt_tspriteptr->z)>>5;
        if (rt_tspriteptr->z == sector[rt_tspritesect].ceilingz)
            z -= (dz + 16) / 1024;
        if (rt_tspriteptr->z == sector[rt_tspritesect].floorz)
            z += (dz + 16) / 1024;

    }
    else
        z = (-rt_tspriteptr->z)>>5;

    if (!waloff[rt_tspritepicnum])
        tileLoad(rt_tspritepicnum);
    
    int method = DAMETH_CLAMPED | DAMETH_N64 | (rt_fxtile ? DAMETH_N64_INTENSIVITY : 0);
    if (faketile[rt_tspritepicnum>>3]&pow2char[rt_tspritepicnum&7])
        method = DAMETH_CLAMPED;
    pthtyp *pth = texcache_fetch(rt_tspritepicnum, (method & DAMETH_N64) ? rt_spritetexpal : 0, 0, method);

    if (!pth)
        return;
    
    RT_SetTexClamp(1+2);
    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
    {
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    }

    glColor4f(globalcolorred * (1.f / 255.f), globalcolorgreen * (1.f / 255.f), globalcolorblue * (1.f / 255.f), alpha * (1.f / 255.f));
    RT_FogShade(rt_tspriteptr->shade);

    if ((rt_tspriteptr->cstat & 48) == 48)
    {
        // sloped sprite (RT_MapLook()->slopedSprites): the same corners, each at the slope's height there
        float const cx[4] = { x + sx * dc + sy * ds, x - sx * dc + sy * ds, x - sx * dc - sy * ds, x + sx * dc - sy * ds };
        float const cy[4] = { y - sy * dc + sx * ds, y - sy * dc - sx * ds, y + sy * dc - sx * ds, y + sy * dc + sx * ds };
        float const cu[4] = { u1, u2, u2, u1 };
        float const cv[4] = { v2, v2, v1, v1 };
        glBegin(GL_QUADS);
        for (int i = 0; i < 4; i++)
        {
            glTexCoord2f(cu[i], cv[i]);
            glVertex3f(cx[i], cy[i], tspriteGetZOfSlopeFloat(rt_tspriteptr, cx[i] * 2.f, cy[i] * 2.f) * (1.f / 32.f));
        }
        glEnd();
        return;
    }

    glBegin(GL_QUADS);
    glTexCoord2f(u1, v2); glVertex3f(x + sx * dc + sy * ds, y - sy * dc + sx * ds, -z);
    glTexCoord2f(u2, v2); glVertex3f(x - sx * dc + sy * ds, y - sy * dc - sx * ds, -z);
    glTexCoord2f(u2, v1); glVertex3f(x - sx * dc - sy * ds, y + sy * dc - sx * ds, -z);
    glTexCoord2f(u1, v1); glVertex3f(x + sx * dc - sy * ds, y + sy * dc + sx * ds, -z);
    glEnd();
#endif
}

// The DN64 renderer's mesh of voxel model voxid, made the first time it is needed: the engine's voxel
// quads (voxmodel_t, made from the def's voxel at start-up) with a brightness per face direction, and
// the model's own colours (the KVX palette, true colour). Null: no such model.
static rt_voxmesh_t *RT_GetVoxMesh(int const voxid)
{
#ifdef USE_OPENGL
    voxmodel_t *const m = voxmodels[voxid];
    if (!m || !m->vertex || !m->index || m->qcnt <= 0 || !m->mytex || m->mytexx <= 0 || m->mytexy <= 0)
        return nullptr;
    rt_voxmesh_t &mesh = rt_voxmesh[voxid];
    if (mesh.model == m && mesh.vbo)
        return &mesh;

    int32_t const vertexcount = m->qcnt * 4;
    rt_voxvert_t *const verts = (rt_voxvert_t *)Xmalloc(vertexcount * sizeof(rt_voxvert_t));
    for (int32_t q = 0; q < m->qcnt; q++)
    {
        GLfloat const *const p = &m->vertex[q * 4 * 5];
        float const ax = p[5] - p[0], ay = p[6] - p[1], az = p[7] - p[2];
        float const bx = p[10] - p[0], by = p[11] - p[1], bz = p[12] - p[2];
        float const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
        // voxel z grows downwards: tops brightest, undersides darkest, the four sides in between
        uint8_t bright;
        if (fabsf(nz) >= fabsf(nx) && fabsf(nz) >= fabsf(ny))
            bright = nz > 0.f ? 255 : 150;
        else if (fabsf(nx) >= fabsf(ny))
            bright = nx > 0.f ? 225 : 200;
        else
            bright = ny > 0.f ? 185 : 238;
        for (int k = 0; k < 4; k++)
        {
            rt_voxvert_t &v = verts[q * 4 + k];
            v.x = p[k * 5 + 0], v.y = p[k * 5 + 1], v.z = p[k * 5 + 2], v.u = p[k * 5 + 3], v.v = p[k * 5 + 4];
            v.color[0] = v.color[1] = v.color[2] = bright;
            v.color[3] = 255;
        }
    }

    // the model's colours: blue, green, red (6-bit levels * 4) and the palette index in each int32
    int32_t const texels = m->mytexx * m->mytexy;
    uint8_t *const pic = (uint8_t *)Xmalloc(texels * 4);
    for (int32_t i = 0; i < texels; i++)
    {
        uint32_t const c = (uint32_t)m->mytex[i];
        pic[i * 4 + 0] = (c >> 16) & 255;
        pic[i * 4 + 1] = (c >> 8) & 255;
        pic[i * 4 + 2] = c & 255;
        pic[i * 4 + 3] = 255;
    }

    if (mesh.vbo)  // a new model in the same slot (same GL context)
    {
        glDeleteBuffers(1, &mesh.vbo);
        glDeleteBuffers(1, &mesh.ibo);
        glDeleteTextures(1, &mesh.tex);
    }
    glGenBuffers(1, &mesh.vbo);
    glGenBuffers(1, &mesh.ibo);
    buildgl_bindBuffer(GL_ARRAY_BUFFER, mesh.vbo);
    glBufferData(GL_ARRAY_BUFFER, vertexcount * sizeof(rt_voxvert_t), verts, GL_STATIC_DRAW);
    buildgl_bindBuffer(GL_ARRAY_BUFFER, 0);
    buildgl_bindBuffer(GL_ELEMENT_ARRAY_BUFFER, mesh.ibo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, m->qcnt * 6 * sizeof(GLuint), m->index, GL_STATIC_DRAW);
    buildgl_bindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0);
    glGenTextures(1, &mesh.tex);
    buildgl_bindTexture(GL_TEXTURE_2D, mesh.tex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_BASE_LEVEL, 0);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 0);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, m->mytexx, m->mytexy, 0, GL_RGBA, GL_UNSIGNED_BYTE, pic);
    rt_globalpicnum = -1;
    Xfree(pic);
    Xfree(verts);

    mesh.model = m;
    mesh.indexcount = m->qcnt * 6;
    return &mesh;
#else
    return nullptr;
#endif
}

// A face or wall sprite whose tile has a def voxel, in a map that asks for voxel models
// (RT_MapLook()->voxels): drawn as that 3D model. Placed as Build places voxels: the model's pivot at
// the sprite, its bottom on the sprite's z (its pivot with cstat 128), turned to the sprite's angle; one
// voxel is repeat / 4 Build units every way (times the def's scale). Lit as the sprite would be (shade,
// tint, colour fog), with a brightness per face direction. False: not a voxel sprite.
static bool RT_DrawVoxelSprite(void)
{
#ifdef USE_OPENGL
    tspritetype *const tspr = rt_tspriteptr;
    if (!RT_MapLook()->voxels || !usevoxels || (tspr->cstat & 32) || rt_fxcolor != 0)
        return false;
    int const voxid = tiletovox[rt_tspritepicnum];
    if ((unsigned)voxid >= MAXVOXELS)
        return false;
    rt_voxmesh_t *const mesh = RT_GetVoxMesh(voxid);
    if (!mesh)
        return false;
    voxmodel_t const *const m = voxmodels[voxid];

    RT_SetSpriteShade(tspr);
    RT_FogShade(tspr->shade);
    float alpha = 1.f;
    if (tspr->cstat & 2)
        alpha = (tspr->cstat & 512) ? 0.5f : 0.75f;

    float const sxy = tspr->xrepeat * 0.125f * m->scale;  // view units (Build / 2) per voxel
    float const sz = tspr->yrepeat * 0.125f * m->scale;
    float const zoff = (tspr->cstat & 128) ? m->piv.z : m->siz.z * 0.5f + m->piv.z;
    int32_t const z = tspr->z - ((tspr->yoffset * tspr->yrepeat) << 2);
    bool const yflip = (tspr->cstat & 8) != 0;

    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glTranslatef(tspr->x * 0.5f, tspr->y * 0.5f, z * (1.f / 32.f));
    glRotatef(tspr->ang * (360.f / 2048.f), 0.f, 0.f, 1.f);
    glScalef((tspr->cstat & 4) ? -sxy : sxy, sxy, yflip ? -sz : sz);
    glTranslatef(-m->piv.x, -m->piv.y, yflip ? -(m->siz.z - zoff) : -zoff);

    glDepthMask(GL_TRUE);
    if (alpha >= 1.f)
        buildgl_setDisabled(GL_BLEND);
    RT_SetTexComb(0);
    RT_SetTexClamp(0);
    buildgl_bindTexture(GL_TEXTURE_2D, mesh->tex);
    buildgl_bindSamplerObject(0, PTH_CLAMPED);
    rt_globalpicnum = -1;
    rt_tint[0] = globalcolorred * (1.f / 255.f);
    rt_tint[1] = globalcolorgreen * (1.f / 255.f);
    rt_tint[2] = globalcolorblue * (1.f / 255.f);
    rt_tint[3] = alpha;
    if (rt_renderactive == 3)
        glUniform4fv(rt_stintloc, 1, rt_tint);

    buildgl_bindBuffer(GL_ARRAY_BUFFER, mesh->vbo);
    buildgl_bindBuffer(GL_ELEMENT_ARRAY_BUFFER, mesh->ibo);
    glEnableClientState(GL_VERTEX_ARRAY);
    glClientActiveTexture(GL_TEXTURE0);
    glEnableClientState(GL_TEXTURE_COORD_ARRAY);
    glEnableClientState(GL_COLOR_ARRAY);
    glVertexPointer(3, GL_FLOAT, sizeof(rt_voxvert_t), (GLvoid *)0);
    glTexCoordPointer(2, GL_FLOAT, sizeof(rt_voxvert_t), (GLvoid *)(3 * sizeof(GLfloat)));
    glColorPointer(4, GL_UNSIGNED_BYTE, sizeof(rt_voxvert_t), (GLvoid *)(5 * sizeof(GLfloat)));
    glDrawElements(GL_TRIANGLES, mesh->indexcount, GL_UNSIGNED_INT, 0);
    glDisableClientState(GL_COLOR_ARRAY);
    buildgl_bindBuffer(GL_ARRAY_BUFFER, 0);
    buildgl_bindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0);

    rt_tint[0] = rt_tint[1] = rt_tint[2] = rt_tint[3] = 1.f;
    if (rt_renderactive == 3)
        glUniform4fv(rt_stintloc, 1, rt_tint);
    glColor4f(1.f, 1.f, 1.f, 1.f);
    glPopMatrix();
    glDepthMask(GL_FALSE);
    buildgl_setEnabled(GL_BLEND);
    return true;
#else
    return false;
#endif
}

void RT_DrawSprite(int spritenum, int sectnum, int distance)
{
#ifdef USE_OPENGL
    int pn;
    if (sprite[spritenum].cstat & 32768)
        return;
    if (sprite[spritenum].picnum < 11)
        return;
    if (sprite[spritenum].xrepeat == 0)
        return;

    spritesortcnt = 0;
    rt_tspriteptr = renderAddTSpriteFromSprite(spritenum);
    G_DoSpriteAnimations(globalposx, globalposy, globalposz, fix16_to_int(globalang), rt_smoothRatio);

    if (rt_tspriteptr->xrepeat == 0)
        return;

    rt_tspritepicnum = rt_tspriteptr->picnum;
    rt_tspritetileid = rt_tilemap[rt_tspritepicnum];
    // if (rt_tspritetileid == 1)
    //     return;
    if (picanm[rt_tspritepicnum].sf & 192)
    {
        int anim = animateoffs(rt_tspritepicnum, 0);
        if (rt_tspritetileid >= 0)
            rt_tspritetileid += anim;
        rt_tspritepicnum += anim;
    }

    pn = sprite[spritenum].picnum;

    if (pn == BOSS2)
    {
        rt_boss2 = 1;
        rt_boss2_sprite = spritenum;
        rt_boss2_x = rt_tspriteptr->x;
        rt_boss2_y = rt_tspriteptr->y;
        rt_boss2_ang = rt_tspriteptr->ang;
        return;
    }

    rt_fxcolor = 0;
    if (pn == 1360 || pn == 1671)
    {
        rt_tspriteptr->cstat |= 512;
    }
    switch (pn)
    {
    case 1261:
        rt_fxcolor = 4;
        break;
    case 0x659:
        rt_fxcolor = 2;
        break;
    case 0x65e:
        rt_fxcolor = 7;
        break;
    case 0x66e:
        rt_fxcolor = 10;
        break;
    case 0x678:
        rt_fxcolor = 10;
        break;
    case 0x687:
        rt_fxcolor = 4;
        break;
    case 0x762:
        rt_fxcolor = 1;
        break;
    case 0x8de:
        rt_fxcolor = 1;
        break;
    case 0x8df:
        rt_fxcolor = 1;
        break;
    case 0x906:
        rt_fxcolor = 1;
        break;
    case 0x907:
        rt_fxcolor = 1;
        break;
    case 0x919:
        rt_fxcolor = 5;
        break;
    case 0x990:
        rt_fxcolor = 11;
        break;
    case 0xa07:
        rt_fxcolor = 9;
        break;
    case 0xa23:
        rt_fxcolor = 2;
        break;
    case 0xa24:
        rt_fxcolor = 2;
        break;
    case 0xa25:
        rt_fxcolor = 2;
        break;
    case 0xa26:
        rt_fxcolor = 2;
        break;
    case 0xa27:
        rt_fxcolor = 2;
        break;
    case 0xe8c:
        rt_fxcolor = 2;
        break;
    case 0xf01:
        rt_fxcolor = 4;
        break;
    case 0xf05:
        rt_fxcolor = 2;
        break;
    case 0xf71:
        rt_fxcolor = 13;
        break;
    }
    if (rt_fxcolor == 0)
    {
        if (rt_fxtile)
        {
            RT_SetTexComb(0);
            buildgl_setEnabled(GL_ALPHA_TEST);
            rt_fxtile = 0;
            glColor4f(1.f, 1.f, 1.f, 1.f);
        }
    }
    else
    {
        if (!rt_fxtile)
        {
            buildgl_setDisabled(GL_ALPHA_TEST);
            RT_SetTexComb(1);
            rt_fxtile = 1;
        }
        RT_SetColor1(colortable[rt_fxcolor][1].x, colortable[rt_fxcolor][1].y, colortable[rt_fxcolor][1].z, 255);
        RT_SetColor2(colortable[rt_fxcolor][0].x, colortable[rt_fxcolor][0].y, colortable[rt_fxcolor][0].z, 255);
    }
    rt_spritezbufferhack = (rt_tspriteptr->cstat & 16384) != 0;
    rt_tspritesect = sectnum;
    if (RT_DrawVoxelSprite())
        return;
    if ((rt_tspriteptr->cstat & 48) == 48 && RT_MapLook()->slopedSprites)
    {
        if (rt_tspriteptr->cstat & 64)  // one-sided: seen from above only (from below with cstat 8)
        {
            bool const above = globalposz < tspriteGetZOfSlope(rt_tspriteptr, globalposx, globalposy);
            if (above == ((rt_tspriteptr->cstat & 8) != 0))
                return;
        }
        RT_DrawSpriteFloor();
        return;
    }
    if ((rt_tspriteptr->cstat & 48) == 16 && (rt_tspriteptr->cstat&64))
    {
        int ang = getangle(rt_tspriteptr->x - globalposx, rt_tspriteptr->y - globalposy) - rt_tspriteptr->ang;
        if (ang > 1024)
            ang -= 2048;
        if (ang < -1024)
            ang += 2048;
        if (klabs(ang) < 512)
            return;
    }
    if ((rt_tspriteptr->cstat&48) == 32)
    {
        if (rt_tspriteptr->cstat & 64)
        {
            if ((rt_tspriteptr->cstat & 8) == 0)
            {
                if (rt_tspriteptr->z < globalposz)
                    return;
            }
            else
            {
                if (rt_tspriteptr->z > globalposz)
                    return;
            }
        }
        RT_DrawSpriteFloor();
        return;
    }
    RT_DrawSpriteFlat(spritenum, rt_tspritesect, distance);
#endif
}

void RT_DrawWall(int wallnum)
{
#ifdef USE_OPENGL
    rt_wallcalcres = RT_WallCalc(rt_wall[wallnum].sectnum, wallnum);
    rt_globalpal = wall[wallnum].pal;
    rt_globalshade = wall[wallnum].shade;
    rt_haswhitewall = (rt_wallcalcres & 8) != 0;
    rt_hastopwall = (rt_wallcalcres & 1) != 0;
    rt_hasbottomwall = (rt_wallcalcres & 2) != 0;
    rt_hasoneway = (rt_wallcalcres & 4) != 0;
    int j = 0;
    RT_SetTexture(wall[wallnum].picnum);
    RT_FogShade(rt_globalshade);
    glBegin(GL_QUADS);
    for (int i = 0; i < (rt_haswhitewall + rt_hastopwall) * 4; i++)
    {
        auto vtx = wallvtx[j++];
        glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y);
        RT_CalculateShade(vtx.x, vtx.y, vtx.z, rt_globalshade);
        glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), 1.f);
        glVertex3f(vtx.x, vtx.y, vtx.z);
    }
    glEnd();
    if (wall[wallnum].cstat & 2)
        RT_SetTexture(wall[wall[wallnum].nextwall].picnum);
    glBegin(GL_QUADS);
    for (int i = 0; i < rt_hasbottomwall * 4; i++)
    {
        auto vtx = wallvtx[j++];
        glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y);
        RT_CalculateShade(vtx.x, vtx.y, vtx.z, rt_globalshade);
        glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), 1.f);
        glVertex3f(vtx.x, vtx.y, vtx.z);
    }
    glEnd();
    if (rt_hasoneway)
    {
        RT_SetTexture(wall[wallnum].overpicnum);
        glBegin(GL_QUADS);
        for (int i = 0; i < 4; i++)
        {
            auto vtx = wallvtx[j++];
            glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y);
            RT_CalculateShade(vtx.x, vtx.y, vtx.z, rt_globalshade);
            glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), 1.f);
            glVertex3f(vtx.x, vtx.y, vtx.z);
        }
        glEnd();
    }
#endif
}

float getanglef2(float x1, float y1, float x2, float y2)
{
    return 270.f - RT_GetAngle(y2 - y1, x2 - x1) * (180.f / fPI);
}

float getangledelta(float a1, float a2)
{
    float delta;
    if (a1 > a2)
    {
        delta = a1 - a2;
        if (delta > 180.f)
            delta -= 360.f;
        return -delta;
    }
    delta = a2 - a1;
    if (delta > 180.f)
        delta -= 360.f;
    return delta;
}

int viswallcheck(int w, float f1, float f2)
{
    if (viswallgen[w] != viswallcurgen)
        return 1;
    for (int i = viswallhead[w]; i >= 0; i = viswallnext[i])
    {
        if (getangledelta(f1, viswallr1[i]) <= 0.f && getangledelta(f2, viswallr2[i]) >= 0.f)
            return 0;
    }
    return 1;
}

void RT_ScanSector(float lx, float rx, int sectnum, bool firstscan = false)
{
    if (sector[sectnum].floorheinum == 0)
    {
        if (globalposz < sector[sectnum].floorz)
            floorbitcheck[sectnum>>3] |= pow2char[sectnum&7];
    }
    else
        floorbitcheck[sectnum>>3] |= pow2char[sectnum&7];
    if (sector[sectnum].ceilingheinum == 0)
    {
        if (globalposz> sector[sectnum].ceilingz)
            ceilingbitcheck[sectnum>>3] |= pow2char[sectnum&7];
    }
    else
        ceilingbitcheck[sectnum>>3] |= pow2char[sectnum&7];

    vissectbit1[sectnum>>3] |= pow2char[sectnum&7];

    float x1 = globalposx + sin(lx * (fPI/180.f)) * 5000.f;
    float y1 = globalposy + cos(lx * (fPI/180.f)) * 5000.f;
    float x2 = globalposx + sin(rx * (fPI/180.f)) * 5000.f;
    float y2 = globalposy + cos(rx * (fPI/180.f)) * 5000.f;
    int oviswalcnt = viswallcnt;
    int startwall = sector[sectnum].wallptr;
    int endwall = startwall + sector[sectnum].wallnum;
    for (int w = startwall; w < endwall; w++)
    {
        if (wallbitcheck[w>>3]&pow2char[w&7])
            continue;

        float wx1 = wall[w].x;
        float wy1 = wall[w].y;
        float wx2 = wall[wall[w].point2].x;
        float wy2 = wall[wall[w].point2].y;
        // Side check
        if ((wx1 - globalposx) * (wy2 - globalposy) < (wx2 - globalposx) * (wy1 - globalposy))
        {
            wallbitcheck[w>>3] |= pow2char[w&7];
            continue;
        }
        //// Visibility check
        if (!firstscan &&
            ((globalposx - wx1) * (y2 - wy1) < (globalposy - wy1) * (x2 - wx1)
         || (globalposy - wy1) * (x1 - wx1) <= (globalposx - wx1) * (y1 - wy1)))
        {
            if ((globalposx - wx2) * (y2 - wy2) < (globalposy - wy2) * (x2 - wx2)
             || (globalposy - wy2) * (x1 - wx2) <= (globalposx - wx2) * (y1 - wy2))
            {
                if ((globalposx - wx1) * (y2 - wy1) >= (globalposy - wy1) * (x2 - wx1)
                    || (globalposy - wy1) * (x1 - wx1) <= (globalposx - wx1) * (y1 - wy1)
                    || (globalposx - wx2) * (y2 - wy2) < (globalposy - wy2) * (x2 - wx2)
                    || (globalposy - wy2) * (x1 - wx2) > (globalposx - wx2) * (y1 - wy2))
                    continue;
            }
        }
        viswalltbit[w>>3] |= pow2char[w&7];
        int nextsectnum = wall[w].nextsector;
        if (nextsectnum == -1)
        {
            wallbitcheck[w>>3] |= pow2char[w&7];
            continue;
        }
        if (sector[nextsectnum].floorz == sector[nextsectnum].ceilingz
            && sector[nextsectnum].ceilingheinum == sector[nextsectnum].floorheinum)
        {
            wallbitcheck[w>>3] |= pow2char[w&7];
            continue;
        }
        float a2, a1;
        float wa2 = getanglef2(wx2, wy2, globalposx, globalposy);
        float wa1 = getanglef2(wx1, wy1, globalposx, globalposy);
        if (firstscan)
        {
            a2 = wa2;
            a1 = wa1;
            wallbitcheck[w>>3] |= pow2char[w&7];
        }
        else
        {
            a2 = lx;
            float d2 = getangledelta(lx, wa2);
            if (d2 >= 0.f)
                a2 = wa2;
            a1 = rx;
            float d1 = getangledelta(rx, wa1);
            if (d1 <= 0.f)
                a1 = wa1;
            if (d1 <= 0 && d2 >= 0)
            {
                wallbitcheck[w>>3] |= pow2char[w&7];
            }
        }
        if (viswallcheck(w, a2, a1) && viswallcnt < MAXWALLS)
        {
            viswall[viswallcnt] = w;
            viswallr1[viswallcnt] = a2;
            viswallr2[viswallcnt] = a1;
            if (viswallgen[w] != viswallcurgen)
            {
                viswallgen[w] = viswallcurgen;
                viswallhead[w] = -1;
            }
            viswallnext[viswallcnt] = viswallhead[w];
            viswallhead[w] = viswallcnt;
            viswallcnt++;
            // if (viswallcnt > 511)
            //     return;
        }
    }
    // Only the entries this call appended: the ones its children append are scanned by those children.
    // Re-scanning them here repeated a scan that can add nothing new.
    int const nviswallcnt = viswallcnt;
    for (int i = oviswalcnt; i < nviswallcnt; i++)
    {
        RT_ScanSector(viswallr1[i], viswallr2[i], wall[viswall[i]].nextsector);
    }
}

void RT_ScanSectors(int sectnum)
{
    float viewhorizang = RT_GetAngle(rt_globalhoriz - 100.f, 128.f) * (-180.f / fPI);
    float viewrange = 88.f/*fabs(viewhorizang) * (29.f / 46.f) + 35.f*/;
    float viewangle = RT_AngleMod(-rt_globalang / (1024.f/180.f) + 90.f);
    float viewangler1 = viewangle + viewrange;
    float viewangler2 = viewangle - viewrange;
    
    drawallcnt = 0;
    drawceilcnt = 0;
    drawfloorcnt = 0;
    viswallcnt = 0;
    if (++viswallcurgen == 0)
    {
        memset(viswallgen, 0, sizeof(viswallgen));
        viswallcurgen = 1;
    }
    visiblesectornum = 0;
    memset(viswalltbit, 0, sizeof(viswalltbit));
    memset(wallbitcheck, 0, sizeof(wallbitcheck));
    memset(floorbitcheck, 0, sizeof(floorbitcheck));
    memset(ceilingbitcheck, 0, sizeof(ceilingbitcheck));
    memset(vissectbit1, 0, sizeof(vissectbit1));

    // A tall view relaxes the start sector's wall test as single player does at the same vertical
    // FOV (fov above 100, a vertical FOV above 83.58 degrees).
    RT_ScanSector(viewangler2, viewangler1, sectnum, ud.fov > 100 || (rt_tallView && rt_lastFovy > 83.58f));
    for (int i = 0; i < ((MAXWALLS+7)>>3); i++)
    {
        for (int j = 0; j < 8; j++)
        {
            if (viswalltbit[i] & pow2char[j])
            {
                drawalllist[drawallcnt++] = i * 8 + j;
            }
        }
    }
    for (int i = 0; i < ((MAXSECTORS+7)>>3); i++)
    {
        for (int j = 0; j < 8; j++)
        {
            if (floorbitcheck[i] & pow2char[j])
            {
                drawfloorlist[drawfloorcnt++] = i * 8 + j;
            }
        }
    }
    for (int i = 0; i < ((MAXSECTORS+7)>>3); i++)
    {
        for (int j = 0; j < 8; j++)
        {
            if (ceilingbitcheck[i] & pow2char[j])
            {
                drawceilinglist[drawceilcnt++] = i * 8 + j;
            }
        }
    }
    for (int i = 0; i < ((MAXSECTORS+7)>>3); i++)
    {
        for (int j = 0; j < 8; j++)
        {
            if (vissectbit1[i] & pow2char[j])
            {
                visiblesectors[visiblesectornum++] = i * 8 + j;
            }
        }
    }
    visiblesectors[visiblesectornum] = -1;
    drawceilinglist[drawceilcnt] = -1;
    drawfloorlist[drawfloorcnt] = -1;
    drawalllist[drawallcnt] = -1;
}

void RT_DrawMaskWall(int wallnum)
{
#ifdef USE_OPENGL
    walltype &w = wall[wallnum];
    int tileid = rt_tilemap[wall[wallnum].overpicnum];
    // if (tileid == -1)
    //     return;
    
    if (rt_fxtile)
    {
        RT_SetTexComb(0);
        buildgl_setEnabled(GL_ALPHA_TEST);
        rt_fxtile = 0;
        glColor4f(1.f, 1.f, 1.f, 1.f);
    }

    if (rt_spritezbufferhack)
        rt_spritezbufferhack = 0;

    int wx1 = w.x;
    int wy1 = w.y;
    int wx2 = wall[w.point2].x;
    int wy2 = wall[w.point2].y;

    int z1 = getceilzofslope(rt_wall[wallnum].sectnum, wx1, wy1);
    int z2 = getceilzofslope(rt_wall[wallnum].sectnum, wx2, wy2);
    int z3 = getceilzofslope(w.nextsector, wx1, wy1);
    int z4 = getceilzofslope(w.nextsector, wx2, wy2);

    int l20;
    int l14;
    if ((z1 >> 4) > (z3 >> 4))
    {
        l14 = z1 >> 4;
        l20 = z2 >> 4;
    }
    else
    {
        l14 = z3 >> 4;
        l20 = z4 >> 4;
    }


    int z5 = getflorzofslope(rt_wall[wallnum].sectnum, wx1, wy1);
    int z6 = getflorzofslope(rt_wall[wallnum].sectnum, wx2, wy2);
    int z7 = getflorzofslope(w.nextsector, wx1, wy1);
    int z8 = getflorzofslope(w.nextsector, wx2, wy2);

    int l18, l1c;
    if ((z5 >> 4) < (z7 >> 4))
    {
        l18 = z5 >> 4;
        l1c = z6 >> 4;
    }
    else
    {
        l18 = z7 >> 4;
        l1c = z8 >> 4;
    }

    int v4;

    if (w.cstat & 4)
    {
        int t1 = sector[w.nextsector].floorz >> 4;
        int t2 = sector[rt_wall[wallnum].sectnum].floorz >> 4;
        if (t2 < t1)
            v4 = t2;
        else
            v4 = t1;
    }
    else
    {
        int t1 = sector[rt_wall[wallnum].sectnum].ceilingz >> 4;
        int t2 = sector[w.nextsector].ceilingz >> 4;
        if (t2 > t1)
            v4 = t2;
        else
            v4 = t1;
    }

    RT_SetTileGlobals(w.overpicnum);
    RT_SetWallGlobals(wallnum, w.cstat & ~4);
    globalwallv1 = (v4 - l14) * globalyrepeat + globalwallvoffset;
    globalwallv2 = (v4 - l18) * globalyrepeat + globalwallvoffset;
    globalwallv3 = (v4 - l1c) * globalyrepeat + globalwallvoffset;
    globalwallv4 = (v4 - l20) * globalyrepeat + globalwallvoffset;
    RT_HandleWallCstatSlope(w.cstat & ~4);
    wallvtx[0].x = wx1 >> 1;
    wallvtx[0].y = wy1 >> 1;
    wallvtx[0].z = l14 >> 1;
    wallvtx[0].u = globalwallu1;
    wallvtx[0].v = globalwallv1;
    wallvtx[1].x = wx1 >> 1;
    wallvtx[1].y = wy1 >> 1;
    wallvtx[1].z = l18 >> 1;
    wallvtx[1].u = globalwallu1;
    wallvtx[1].v = globalwallv2;
    wallvtx[2].x = wx2 >> 1;
    wallvtx[2].y = wy2 >> 1;
    wallvtx[2].z = l1c >> 1;
    wallvtx[2].u = globalwallu2;
    wallvtx[2].v = globalwallv3;
    wallvtx[3].x = wx2 >> 1;
    wallvtx[3].y = wy2 >> 1;
    wallvtx[3].z = l20 >> 1;
    wallvtx[3].u = globalwallu2;
    wallvtx[3].v = globalwallv4;

    int alpha;

    if ((w.cstat & 128) == 0)
        alpha = 255;
    else
    {
        if (w.cstat & 512)
            alpha = 64;
        else
            alpha = 128;
    }

    rt_globalpal = w.pal;

    int pn = w.overpicnum;

    if (picanm[pn].sf & 192)
    {
        int anim = animateoffs(w.overpicnum, 0);
        if (tileid >= 0)
            tileid += anim;
        pn += anim;
    }

    if (!waloff[pn])
        tileLoad(pn);

    int method = DAMETH_N64;
    if (faketile[pn>>3]&pow2char[pn&7])
        method = 0;
    pthtyp* pth = texcache_fetch(pn, 0, 0, method);
    if (pth)
    {
        buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
        if (!buildgl_samplerObjectsEnabled())
        {
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
        }
        else
        {
            buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
        }
    }

    int clamp = 0;

    if (tileid >= 0)
    {
        auto& tinfo = rt_tileinfo[tileid];
        int logx = RT_PicSizLog(tinfo.dimx);
        int logy = RT_PicSizLog(tinfo.dimy);
        if ((1<<logx) != tinfo.dimx)
            clamp |= 1;
        if ((1<<logy) != tinfo.dimy)
            clamp |= 2;
        rt_uvscale.x = 1.f/float(32 * tinfo.dimx);
        rt_uvscale.y = 1.f/float(32 * tinfo.dimy);
    }
    else
    {
        int logx = RT_PicSizLog(tilesiz[pn].x);
        int logy = RT_PicSizLog(tilesiz[pn].y);
        if ((1<<logx) != tilesiz[pn].x)
            clamp |= 1;
        if ((1<<logy) != tilesiz[pn].y)
            clamp |= 2;
        rt_uvscale.x = 1.f/float(32 * tilesiz[pn].x);
        rt_uvscale.y = 1.f/float(32 * tilesiz[pn].y);
    }

    RT_SetTexClamp(clamp);

    RT_FogShade(w.shade);
    glBegin(GL_QUADS);
    for (int i = 0; i < 4; i++)
    {
        auto vtx = wallvtx[i];
        glTexCoord2f(vtx.u * rt_uvscale.x, vtx.v * rt_uvscale.y);
        RT_CalculateShade(vtx.x, vtx.y, vtx.z, w.shade);
        glColor4f(globalcolorred*(1.f/255.f), globalcolorgreen*(1.f/255.f), globalcolorblue*(1.f/255.f), alpha*(1.f/255.f));
        glVertex3f(vtx.x, vtx.y, vtx.z);
    }
    glEnd();
#endif
}

void RT_DrawMasks(void)
{
#ifdef USE_OPENGL
    RT_SetupDrawMask();

    for (int i = 0; i < visiblesectornum; i++)
    {
        int sect = visiblesectors[i];
        for (int j = headspritesect[sect]; j >= 0; j = nextspritesect[j])
        {
            if (sprite[j].cstat & 32768)
                continue;
            if (sprite[j].picnum < 11)
                continue;
            if (sprite[j].xrepeat == 0)
                continue;
            int wx = abs(globalposx - sprite[j].x);
            int wy = abs(globalposy - sprite[j].y);
            int dist = (min(wx, wy) >> 3) + max(wx, wy) + (min(wx, wy) >> 2);

            if (sortspritescnt == 10240)
                continue;

            maskdrawlist[sortspritescnt].dist = dist;
            maskdrawlist[sortspritescnt].index = j;
            maskdrawlist[sortspritescnt].sectnum = sect;
            sortspritescnt++;
        }
    }

    for (int gap = sortspritescnt >> 1; gap; gap >>= 1)
        for (int i = 0; i < sortspritescnt - gap; i++)
            for (int j = i; j >= 0; j -= gap)
            {
                if (maskdrawlist[j].dist < maskdrawlist[j+gap].dist)
                {
                    int t = maskdrawlist[j].dist;
                    maskdrawlist[j].dist = maskdrawlist[j+gap].dist;
                    maskdrawlist[j+gap].dist = t;
                    t = maskdrawlist[j].index;
                    maskdrawlist[j].index = maskdrawlist[j+gap].index;
                    maskdrawlist[j+gap].index = t;
                    t = maskdrawlist[j].sectnum;
                    maskdrawlist[j].sectnum = maskdrawlist[j+gap].sectnum;
                    maskdrawlist[j+gap].sectnum = t;
                }
            }

    for (int i = 0; i < sortspritescnt; i++)
    {
        auto &ms = maskdrawlist[i];
        if (ms.index & 32768)
        {
            RT_DrawMaskWall(ms.index & ~32768);
        }
        else
        {
            RT_DrawSprite(ms.index, ms.sectnum, ms.dist);
        }
    }

    glDepthMask(GL_TRUE);
#endif
}

void RT_AddExplosion(int16_t x, int16_t y, int16_t z, uint8_t type)
{
    RT_DynLightExplosion(x * 2, y * 2, z * 32, type);
    if (numplayers != 1)
        return;
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        if (explosions[i].status == 0)
        {
            explosions[i].status = 1;
            explosions[i].type = type;
            explosions[i].x = x;
            explosions[i].y = y;
            explosions[i].z = z;
            explosions[i].c_size = explosioninfo[type][0].startsize;
            explosions[i].r_size = explosioninfo[type][1].startsize;
            explosions[i].c_time = explosioninfo[type][0].time;
            explosions[i].r_time = explosioninfo[type][1].time;
            explosions[i].c_step = explosioninfo[type][0].step;
            explosions[i].r_step = explosioninfo[type][1].step;
            explosions[i].c_enable = explosioninfo[type][0].enable;
            explosions[i].r_enable = explosioninfo[type][1].enable;
            return;
        }
    }
}

static void RT_AnimateExplosions(void)
{
    rt_explosionuv++;
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        auto &e = explosions[i];
        if (e.status)
        {
            e.c_size += e.c_step;
            e.r_size += e.r_step;
            e.c_step -= explosioninfo[e.type][0].stepdec;
            e.r_step -= explosioninfo[e.type][1].stepdec;
            if (--e.c_time == 0)
                e.c_enable = 0;
            if (--e.r_time == 0)
                e.r_enable = 0;
            if (!e.c_enable && !e.r_enable)
                e.status = 0;
        }
    }
}

static void RT_AnimateSmoke(void)
{
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        auto &s = smoke[i];
        if (s.status)
        {
            s.scale += s.phase;
            s.phase -= s.phase_step;
            s.z -= s.phase;
            if (s.phase <= 0.f)
                s.status = 0;
        }
    }
}

void RT_PrepareExplosion(int index, int bottom)
{
    auto &e = explosions[index];
    for (int i = 0; i < 12; i++)
    {
        auto &v = rt_c_vtx[i];
        if (!bottom)
        {
            v.x = int16_t(e.x + explosionvtx[i].x * e.c_size);
            v.y = int16_t(e.y + explosionvtx[i].y * e.c_size);
            v.z = int16_t(e.z + explosionvtx[i].z * e.c_size);
            v.v = explosionvtx[i].v + 64 * rt_explosionuv;
            v.u = explosionvtx[i].u + 64 * rt_explosionuv;
        }
        else
        {
            v.x = int16_t(e.x + explosionvtx[i].x * e.c_size);
            v.y = int16_t(e.y + explosionvtx[i].y * e.c_size);
            v.z = int16_t(e.z - explosionvtx[i].z * e.c_size);
            v.u = explosionvtx[i].u - 64 * rt_explosionuv;
            v.v = explosionvtx[i].v - 64 * rt_explosionuv;
        }
        v.color[0] = 255;
        v.color[1] = 255;
        v.color[2] = 255;
        v.color[3] = rt_explosionalpha_c;
    }
    rt_r_vtx[0].x = e.x - e.r_size;
    rt_r_vtx[0].y = e.y - e.r_size;
    rt_r_vtx[0].z = e.z;
    rt_r_vtx[0].u = 0;
    rt_r_vtx[0].v = 0;
    rt_r_vtx[0].color[0] = 255;
    rt_r_vtx[0].color[1] = 255;
    rt_r_vtx[0].color[2] = 255;
    rt_r_vtx[0].color[3] = rt_explosionalpha_r;

    rt_r_vtx[1].x = e.x - e.r_size;
    rt_r_vtx[1].y = e.y + e.r_size;
    rt_r_vtx[1].z = e.z;
    rt_r_vtx[1].u = 0;
    rt_r_vtx[1].v = 2048;
    rt_r_vtx[1].color[0] = 255;
    rt_r_vtx[1].color[1] = 255;
    rt_r_vtx[1].color[2] = 255;
    rt_r_vtx[1].color[3] = rt_explosionalpha_r;

    rt_r_vtx[2].x = e.x + e.r_size;
    rt_r_vtx[2].y = e.y + e.r_size;
    rt_r_vtx[2].z = e.z;
    rt_r_vtx[2].u = 2048;
    rt_r_vtx[2].v = 2048;
    rt_r_vtx[2].color[0] = 255;
    rt_r_vtx[2].color[1] = 255;
    rt_r_vtx[2].color[2] = 255;
    rt_r_vtx[2].color[3] = rt_explosionalpha_r;

    rt_r_vtx[3].x = e.x + e.r_size;
    rt_r_vtx[3].y = e.y - e.r_size;
    rt_r_vtx[3].z = e.z;
    rt_r_vtx[3].u = 2048;
    rt_r_vtx[3].v = 0;
    rt_r_vtx[3].color[0] = 255;
    rt_r_vtx[3].color[1] = 255;
    rt_r_vtx[3].color[2] = 255;
    rt_r_vtx[3].color[3] = rt_explosionalpha_r;
}

void RT_DisplayExplosion(int index, int bottom)
{
#ifdef USE_OPENGL
    auto &e = explosions[index];
    if (e.c_enable)
    {
        RT_SetTexture(0xf51, 1);
        RT_SetColor2(explosioninfo[e.type][0].color1[0], explosioninfo[e.type][0].color1[1],
            explosioninfo[e.type][0].color1[2], 255);
        RT_SetColor1(explosioninfo[e.type][0].color2[0], explosioninfo[e.type][0].color2[1],
            explosioninfo[e.type][0].color2[2], 255);
        glBegin(GL_TRIANGLES);
        for (int i = 0; i < 20; i++)
        {
            for (int j = 0; j < 3; j++)
            {
                int tr = explosiontris[i][j];
                auto &v = rt_c_vtx[tr];
                glTexCoord2f(v.u * rt_uvscale.x, v.v * rt_uvscale.y);
                glColor4f(v.color[0] * (1.f/255.f), v.color[1] * (1.f/255.f), v.color[2] * (1.f/255.f), v.color[3] * (1.f/255.f));
                glVertex3f(v.x, v.y, v.z);
            }
        }
        glEnd();
    }
    if (e.r_enable && !bottom)
    {
        RT_SetTexture(0xe5a, 1);
        RT_SetColor2(explosioninfo[e.type][1].color1[0], explosioninfo[e.type][1].color1[1],
            explosioninfo[e.type][1].color1[2], 255);
        RT_SetColor1(explosioninfo[e.type][1].color2[0], explosioninfo[e.type][1].color2[1],
            explosioninfo[e.type][1].color2[2], 255);
        glBegin(GL_QUADS);
        for (int i = 0; i < 4; i++)
        {
            auto &v = rt_r_vtx[i];
            glTexCoord2f(v.u * rt_uvscale.x, v.v * rt_uvscale.y);
            glColor4f(v.color[0] * (1.f/255.f), v.color[1] * (1.f/255.f), v.color[2] * (1.f/255.f), v.color[3] * (1.f/255.f));
            glVertex3f(v.x, v.y, v.z);
        }
        glEnd();
    }
#endif
}

void RT_AddSmoke(int16_t x, int16_t y, int16_t z, uint8_t type)
{
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        auto &s = smoke[i];
        if (!s.status)
        {
            s.status = 1;
            s.type = type;
            s.x = x;
            s.y = y;
            s.z = z;
            s.scale = 40.f;
            s.phase = 10.f;
            s.phase_step = 0.1f;
            s.orientation = krand2();
            return;
        }
    }
}

void RT_DisplayExplosions(void)
{
#ifdef USE_OPENGL
    RT_SetTexComb(1);
    buildgl_setEnabled(GL_DEPTH_TEST);
    glDepthMask(GL_FALSE);
    buildgl_setDisabled(GL_CULL_FACE);
    buildgl_setDisabled(GL_ALPHA_TEST);
    buildgl_setEnabled(GL_BLEND);
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        auto& e = explosions[i];
        if (e.status)
        {
            rt_explosionalpha_c = (e.c_time * 255) / explosioninfo[e.type][0].time + 1;
            rt_explosionalpha_r = (e.r_time * 255) / explosioninfo[e.type][1].time + 1;
            RT_PrepareExplosion(i, 0);
            RT_DisplayExplosion(i, 0);
            RT_PrepareExplosion(i, 1);
            RT_DisplayExplosion(i, 1);
        }
    }
    setfxcolor(255, 255, 255, 0, 0, 0);
    for (int i = 0; i < MAXEXPLOSIONS; i++)
    {
        auto& s = smoke[i];
        if (s.status)
        {
            int x = s.x / 2;
            int y = s.y / 2;
            int z = s.z / 2;
            float sw = rt_projmatrix[15] + rt_projmatrix[3] * x + rt_projmatrix[7] * y + rt_projmatrix[11] * z;
            if (sw == 0.f)
                continue;
            float sy = (rt_projmatrix[13] + rt_projmatrix[1] * x + rt_projmatrix[5] * y + rt_projmatrix[9] * z) / sw;
            float sx = (rt_projmatrix[12] + rt_projmatrix[0] * x + rt_projmatrix[4] * y + rt_projmatrix[8] * z) / sw;
            float sz = (rt_projmatrix[14] + rt_projmatrix[2] * x + rt_projmatrix[6] * y + rt_projmatrix[10] * z) / sw;
            if (sx < -2 || sx > 2.f || sy < -2.f || sy > 2.f || sz < 0.f || sz > 1.f)
                continue;

            rt_globaldepth = sz;

            float tt = (1.f - sz) * rt_worldspritefactor;

            int alpha = int(s.phase * 25.f);

            if (!s.type)
            {
                RT_SetColor2(200, 200, 200, 255);
                RT_SetColor1(0, 0, 0, 255);
            }
            else
            {
                RT_SetColor2(0, 0, 0, 255);
                RT_SetColor1(0, 0, 0, 255);
            }
            glColor4f(1.f, 1.f, 1.f, alpha * (1.f/255.f));
            RT_DisplayTileWorld(sx * x_vs + x_vt, -sy * y_vs + y_vt, s.scale * tt * 4.f, s.scale * tt * 4.f,
                0xe4a, s.orientation, 0);
        }
    }
#endif
}

void RT_LoadBOSS2MDL(void)
{
    static int loaded = 0;
    if (!loaded)
    {
        static int rt_mdloffset = RT_ROMGetOffset(GO_BOSSMDLOFFSET);
        static int rt_mdlsize = 0xb3f8;
        static int rt_trisoffset = RT_ROMGetOffset(GO_BOSSTRISOFFSET);
        rt_boss2mdllock = CACHE1D_PERMANENT;
        g_cache.allocateBlock((intptr_t*)&boss2vtx, sizeof(boss2vtx_t)*BOSS2_VTXNUM*BOSS2_FRAMES, &rt_boss2mdllock);
        char *tbuff = (char*)Xmalloc(rt_mdlsize);
        if (!tbuff)
            return;
        RT_ROMSeek(rt_mdloffset);
        if (RT_ROMRead(tbuff, rt_mdlsize) != rt_mdlsize)
            return;
        RNCDecompress(tbuff, (char*)boss2vtx);
        for (int i = 0; i < BOSS2_VTXNUM*BOSS2_FRAMES; i++)
        {
            boss2vtx[i].x = B_BIG16(boss2vtx[i].x);
            boss2vtx[i].y = B_BIG16(boss2vtx[i].y);
            boss2vtx[i].z = B_BIG16(boss2vtx[i].z);
            boss2vtx[i].u = B_BIG16(boss2vtx[i].u);
            boss2vtx[i].v = B_BIG16(boss2vtx[i].v);
            boss2vtx[i].color[0] = B_BIG16(boss2vtx[i].color[0]);
            boss2vtx[i].color[1] = B_BIG16(boss2vtx[i].color[1]);
            boss2vtx[i].color[2] = B_BIG16(boss2vtx[i].color[2]);
        }
        RT_ROMSeek(rt_trisoffset);
        if (RT_ROMRead(boss2tris, sizeof(boss2tris)) != sizeof(boss2tris))
            return;

        for (auto& v : boss2tris)
        {
            v.vtx[0] = B_BIG16(v.vtx[0]);
            v.vtx[1] = B_BIG16(v.vtx[1]);
            v.vtx[2] = B_BIG16(v.vtx[2]);
            v.tile = B_BIG16(v.tile);
        }
        Xfree(tbuff);

        loaded = 1;
    }

    boss2seq = 0;
    boss2seqframe = 0;
    boss2mdlstate = boss2mdlstate2 = 1;
    boss2timer_step = 20;
    boss2_frame = 0;
    boss2_frame2 = 0;
    boss2timer = 0;
    boss2_interp = 0;
}

// The Cycloid Emperor's sprite on this map, or -1. Looked up each time: the sprite seen last can
// be gone (and its slot reused), or never seen yet.
static int RT_FindBOSS2(void)
{
    static int const stats[] = { STAT_ACTOR, STAT_ZOMBIEACTOR };
    for (int const stat : stats)
        for (int i = headspritestat[stat]; i >= 0; i = nextspritestat[i])
            if (sprite[i].picnum == BOSS2)
                return i;
    return -1;
}

void RT_AnimateBOSS2(void)
{
    if (rt_boardnum != 27 && !g_survivalMode)
        return;

    int const boss = RT_FindBOSS2();
    if (boss < 0)
        return;
    rt_boss2_sprite = boss;

    boss2mdlstate = sprite[rt_boss2_sprite].pal;
    if (boss2mdlstate == 0)
    {
        boss2mdlstate = sprite[rt_boss2_sprite].pal = 5;
    }
    boss2timer += boss2timer_step;
    if (boss2timer > 100.0)
    {
        boss2timer -= 100.0;
        boss2seqframe++;
        boss2_frame2 = boss2_frame;
        do
        {
            boss2_frame = boss2seqtable[boss2seq][boss2seqframe];
            switch (boss2_frame)
            {
            case -1:
                boss2seq = 0;
                boss2seqframe = 0;
                break;
            case -2:
                boss2seq = 3;
                boss2seqframe = 0;
                break;
            case -3:
                boss2seq = 4;
                boss2seqframe = 0;
                break;
            case -5:
                boss2seq = 6;
                boss2seqframe = 0;
                break;
            case 6:
                if (boss2mdlstate != 2)
                    goto _end;
                boss2seq = 3;
                boss2seqframe = 0;
                boss2timer_step = 20;
                boss2mdlstate2 = boss2mdlstate;
                break;
            case 7:
                if (boss2mdlstate == 3)
                {
                    boss2seq = 4;
                    boss2seqframe = 0;
                    boss2timer_step = 16;
                    boss2mdlstate2 = boss2mdlstate;
                }
                else
                {
                    if (boss2mdlstate != 4)
                        goto _end;
                    boss2seq = 5;
                    boss2seqframe = 0;
                    boss2timer_step = 10;
                    boss2mdlstate2 = boss2mdlstate;
                }
                break;
            case 9:
                if (boss2mdlstate != 1)
                    goto _end;
                boss2seq = 1;
                boss2seqframe = 0;
                boss2timer_step = 20;
                boss2mdlstate2 = boss2mdlstate;
                break;
            case 10:
                if (boss2mdlstate != 1)
                    goto _end;
                boss2seq = 2;
                boss2seqframe = 0;
                boss2timer_step = 20;
                boss2mdlstate2 = boss2mdlstate;
                break;
            default:
                goto _end;
            }
        } while (1);
    }
_end:
    boss2_interp = boss2timer / 100.f;
    if (boss2mdlstate2 == boss2mdlstate)
        sprite[rt_boss2_sprite].pal = boss2mdlstate + 4;
}

void RT_AnimateModels(void)
{
    RT_AnimateBOSS2();
    RT_AnimateExplosions();
    RT_AnimateSmoke();
}

void RT_BOSS2CalcVTX(void)
{
    if (!boss2vtx)
        return;
    boss2vtx_t *frame1 = &boss2vtx[BOSS2_VTXNUM * boss2_frame];
    boss2vtx_t *frame2 = &boss2vtx[BOSS2_VTXNUM * boss2_frame2];
    for (int i = 0; i < BOSS2_VTXNUM; i++)
    {
        auto &f = boss2vtx_current[i];
        f.x = frame2[i].x + (frame1[i].x - frame2[i].x) * boss2_interp;
        f.y = frame2[i].y + (frame1[i].y - frame2[i].y) * boss2_interp;
        f.z = -frame2[i].z + (-frame1[i].z - -frame2[i].z) * boss2_interp;
        f.u = frame2[i].u;
        f.v = frame2[i].v;
        f.color[0] = frame2[i].color[0] + (frame1[i].color[0] - frame2[i].color[0]) * boss2_interp;
        f.color[1] = frame2[i].color[1] + (frame1[i].color[1] - frame2[i].color[1]) * boss2_interp;
        f.color[2] = frame2[i].color[2] + (frame1[i].color[2] - frame2[i].color[2]) * boss2_interp;
    }
}

void RT_BOSS2Draw(int x, int y, int z, int ang)
{
#ifdef USE_OPENGL
    buildgl_setEnabled(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    buildgl_setDisabled(GL_BLEND);
    buildgl_setEnabled(GL_ALPHA_TEST);
    glMatrixMode(GL_MODELVIEW);
    buildgl_setDisabled(GL_CULL_FACE);
    glPushMatrix();
    glLoadIdentity();
    glTranslatef(x / 4, y / 4, (z - 0x6800) / 32);
    ang = 90.f + ang * (180.f / 1024.f);
    glRotatef(ang, 0.f, 0.f, 1.f);
    rt_boss2_cos = cos(ang * (fPI / 180.f));
    rt_boss2_sin = sin(ang * (fPI / 180.f));
    RT_SetTexComb(0);
    int lasttex = -1;
    glBegin(GL_TRIANGLES);
    for (int i = 0; i < BOSS2_TRIS; i++)
    {
        if (boss2tris[i].tile == 0 || boss2tris[i].tile == 3668)
        {
            if (lasttex != 3668)
            {
                glEnd();
                RT_SetTexture(3668);
                glBegin(GL_TRIANGLES);
                lasttex = 3668;
            }
            for (int j = 0; j < 3; j++)
            {
                auto &v = boss2vtx_current[boss2tris[i].vtx[j]];
                glColor4f(1.f, 1.f, 1.f, 1.f);
                RT_SetSpecularCoords(int8_t(v.color[0])*(1.f/128.f), int8_t(v.color[1])*(1.f/128.f), int8_t(v.color[2])*(1.f/128.f));
                glVertex3f(v.x, v.y, v.z);
            }
        }
        else
        {
            if (lasttex != boss2tris[i].tile)
            {
                glEnd();
                RT_SetTexture(boss2tris[i].tile);
                glBegin(GL_TRIANGLES);
                lasttex = boss2tris[i].tile;
            }
            for (int j = 0; j < 3; j++)
            {
                auto &v = boss2vtx_current[boss2tris[i].vtx[j]];
                glColor4f(v.color[0] * (1.f/255.f), v.color[1] * (1.f/255.f), v.color[2] * (1.f/255.f), 1.f);
                glTexCoord2f(v.u * rt_uvscale.x, v.v * rt_uvscale.y);
                glVertex3f(v.x, v.y, v.z);
            }
        }
    }
    glEnd();

    glPopMatrix();
#endif
}

// dn64fps (test aid): frames drawn over some seconds (counted at the first view of each frame).
static int rt_fpsSeconds, rt_fpsFrames;
static double rt_fpsStart, rt_fpsLast, rt_fpsMinMs, rt_fpsMaxMs;

void RT_FpsMeasure(int seconds)
{
    rt_fpsSeconds = max(seconds, 1);
    rt_fpsFrames = -1;
}

static void RT_FpsFrame(void)
{
    if (rt_fpsSeconds <= 0)
        return;
    double const now = timerGetFractionalTicks();
    if (rt_fpsFrames < 0)
    {
        rt_fpsStart = rt_fpsLast = now;
        rt_fpsFrames = 0;
        rt_fpsMinMs = 1e9;
        rt_fpsMaxMs = 0.0;
        return;
    }
    double const frameMs = now - rt_fpsLast;
    rt_fpsLast = now;
    rt_fpsFrames++;
    rt_fpsMinMs = min(rt_fpsMinMs, frameMs);
    rt_fpsMaxMs = max(rt_fpsMaxMs, frameMs);
    if (now - rt_fpsStart >= rt_fpsSeconds * 1000.0)
    {
        double const total = now - rt_fpsStart;
        OSD_Printf("dn64fps: %d frames in %.0f ms: %.1f fps (frames %.2f to %.2f ms)\n", rt_fpsFrames, total,
                   rt_fpsFrames * 1000.0 / total, rt_fpsMinMs, rt_fpsMaxMs);
        rt_fpsSeconds = 0;
    }
}

// The view RT_DrawRooms last set up: world (x/4, y/4, z/64) to clip coordinates (16 floats).
void RT_GetViewProjection(float *m)
{
#ifdef USE_OPENGL
    Bmemcpy(m, rt_projmatrix, sizeof(rt_projmatrix));
#else
    Bmemset(m, 0, 16 * sizeof(float));
#endif
}

void RT_DrawRooms(int x, int y, int z, fix16_t ang, fix16_t horiz, int16_t sectnum, int smoothRatio)
{
#ifdef USE_OPENGL
    int16_t newsectnum = sectnum;
    updatesector(x, y, &newsectnum);
    if (newsectnum >= 0)
        sectnum = newsectnum;
    if (sectnum < 0)
        return;

    if (rt_boardnum == 27 || g_survivalMode)
        RT_BOSS2CalcVTX();

    RT_DisablePolymost(1);

    for (int i = 0; i < ms_list_cnt; i++)
    {
        int s = ms_list[i];
        int vc = 0;
        rt_vertex_t *vptr;
        if (sector[s].ceilingstat&64)
        {
            vc += rt_sector[s].ceilingvertexnum * 3;
            vptr = &rt_sectvtx[rt_sector[s].ceilingvertexptr];
        }
        if (sector[s].floorstat&64)
        {
            vc += rt_sector[s].floorvertexnum * 3;
            vptr = &rt_sectvtx[rt_sector[s].floorvertexptr];
        }
        for (int j = 0; j < vc; j++)
        {
            vptr[j].x = ms_vx[ms_listvtxptr[i]+j];
            vptr[j].y = ms_vy[ms_listvtxptr[i]+j];
        }
    }
    
    buildgl_setDisabled(GL_ALPHA_TEST);
    glDepthMask(GL_TRUE);
    glClear(GL_DEPTH_BUFFER_BIT);
    buildgl_setEnabled(GL_DEPTH_TEST);
    buildgl_setDepthFunc(GL_LEQUAL);

    globalposx = x;
    globalposy = y;
    globalposz = z;
    globalang = ang;
    rt_smoothRatio = smoothRatio;

    rt_globalpicnum = -1;
    rt_globalposx = x * 0.5f;
    rt_globalposy = y * 0.5f;
    rt_globalposz = z * (1.f/32.f);
    rt_globalhoriz = fix16_to_float(horiz);
    rt_globalang = fix16_to_float(ang);
    RT_SetupMatrix();
    RT_DisplaySky();
    RT_FogBegin();
    RT_DynLightsBegin();
    rt_fxcolor = 0;
    sortspritescnt = 0;
    if (g_redSplitDrawingView <= 0)
        RT_FpsFrame();

    glColor4f(1.f, 1.f, 1.f, 1.f);
    buildgl_setEnabled(GL_TEXTURE_2D);
    buildgl_setEnabled(GL_DEPTH_TEST);
    buildgl_setEnabled(GL_CULL_FACE);
    glFrontFace(GL_CCW);

    RT_ScanSectors(sectnum);

    for (int i = 0; i < drawceilcnt; i++)
    {
        RT_DrawCeiling(drawceilinglist[i]);
    }

    for (int i = 0; i < drawfloorcnt; i++)
    {
        RT_DrawFloor(drawfloorlist[i]);
    }

    for (int i = 0; i < drawallcnt; i++)
    {
        //if (rt_wall[i].sectnum != sectnum)
        //    continue;
        RT_DrawWall(drawalllist[i]);
    }

    //for (int i = 0; i < numsectors; i++)
    //{
    //    RT_DrawCeiling(i);
    //    RT_DrawFloor(i);
    //}
    //
    //for (int i = 0; i < numwalls; i++)
    //{
    //    //if (rt_wall[i].sectnum != sectnum)
    //    //    continue;
    //    RT_DrawWall(i);
    //}

    if (g_survivalMode)
    {
        // Survival: the map's own Emperor is not there (no map enemies); the wave's one is drawn
        // where it is now, in every view, while it exists, on any map: as high above the floor it
        // stands on as on Stadium's field (floor 7936, the model at 8192; a unit here is half a
        // world one: RT_BOSS2Draw divides by 32, the world's z by 64).
        int const boss = RT_FindBOSS2();
        if (boss >= 0 && boss2vtx)
        {
            spritetype const *const pBoss = &sprite[boss];
            vec3_t const &old = actor[boss].bpos;
            int const z = rt_boardnum == 27 ? 8192 : 8192 + (pBoss->z - 7936) / 2;
            RT_BOSS2Draw(old.x + mulscale16(pBoss->x - old.x, smoothRatio), old.y + mulscale16(pBoss->y - old.y, smoothRatio), z, pBoss->ang);
        }
    }
    else if (rt_boardnum == 27 && ud.monsters_off == 0)
        RT_BOSS2Draw(rt_boss2_x, rt_boss2_y, 8192, rt_boss2_ang);

    RT_DrawMasks();
    RT_FogEnd();
    RT_DynLightsEnd();

    //for (int i = 0; i < MAXSPRITES; i++)
    //{
    //    if (sprite[i].statnum != MAXSTATUS)
    //    {
    //        int wx = abs(globalposx - sprite[i].x);
    //        int wy = abs(globalposy - sprite[i].y);
    //        RT_DrawSprite(i, sprite[i].sectnum, (min(wx, wy) >> 3) + max(wx, wy) + (min(wx, wy) >> 2));
    //    }
    //}

    RT_DisplayExplosions();

    RT_EnablePolymost();

    auto pal = &g_player[screenpeek].ps->pals;

    fullscreen_tint_gl(clamp(pal->r * 4, 0, 255), clamp(pal->g * 4, 0, 255),
                       clamp(pal->b * 4, 0, 255), clamp(pal->f * 4, 0, 255));

    glColor4f(1.f, 1.f, 1.f, 1.f);
#endif
}

void RT_MS_Reset(void)
{
    ms_list_cnt = 0;
    ms_vtx_cnt = 0;
    memset(ms_list, -1, sizeof(ms_list));
    memset(ms_listvtxptr, -1, sizeof(ms_listvtxptr));
    memset(ms_dx, -1, sizeof(ms_dx));
    memset(ms_dy, -1, sizeof(ms_dy));
    memset(ms_vx, -1, sizeof(ms_vx));
    memset(ms_vy, -1, sizeof(ms_vy));
}

static void RT_MS_Add_(int sectnum)
{
    for (int i = 0; i < MOVESECTNUM; i++)
    {
        if (ms_list[i] == sectnum)
            return;
    }
    int vc = 0;
    rt_vertex_t *vptr;
    if (sector[sectnum].ceilingstat&64)
    {
        vc += rt_sector[sectnum].ceilingvertexnum * 3;
        vptr = &rt_sectvtx[rt_sector[sectnum].ceilingvertexptr];
    }
    if (sector[sectnum].floorstat&64)
    {
        vc += rt_sector[sectnum].floorvertexnum * 3;
        vptr = &rt_sectvtx[rt_sector[sectnum].floorvertexptr];
    }
    if (ms_list_cnt >= MOVESECTNUM)
        return;
    // A sector whose vertices don't all fit isn't moved at all (RT_MS_Update_ and the drawing go
    // through all of a listed sector's vertices). The ROM boards never get there; a .map can.
    if (ms_vtx_cnt + vc > MOVESECTVTXNUM)
    {
        OSD_Printf("Moving sector %d: too many floor/ceiling vertices (%d, %d already in use of %d); it stays still.\n",
                   sectnum, vc, ms_vtx_cnt, MOVESECTVTXNUM);
        return;
    }
    ms_list[ms_list_cnt] = sectnum;
    ms_listvtxptr[ms_list_cnt] = ms_vtx_cnt;
    ms_list_cnt++;

    for (int i = 0; i < vc; i++)
    {
        if (ms_vtx_cnt >= MOVESECTVTXNUM)
            return;
        ms_dx[ms_vtx_cnt] = vptr[i].x - ms_x;
        ms_dy[ms_vtx_cnt] = vptr[i].y - ms_y;
        ms_vx[ms_vtx_cnt] = vptr[i].x;
        ms_vy[ms_vtx_cnt] = vptr[i].y;
        ms_vtx_cnt++;
    }
}

void RT_MS_Add(int sectnum, int x, int y)
{
    ms_x = x/2;
    ms_y = y/2;

    RT_MS_Add_(sectnum);

    int lotag = sector[sectnum].lotag;
    if (lotag)
    {
        int startwall = sector[sectnum].wallptr;
        int endwall = startwall+sector[sectnum].wallnum;
        for (int i = startwall; i < endwall; i++)
        {
            int nextsectnum = wall[i].nextsector;
            if (nextsectnum != -1 && sector[nextsectnum].lotag == lotag)
            {
                RT_MS_Add_(nextsectnum);
            }
        }
    }
}

static void RT_MS_Update_(int sectnum)
{
    int vc = 0;
    rt_vertex_t *vptr;
    if (sector[sectnum].ceilingstat&64)
    {
        vc += rt_sector[sectnum].ceilingvertexnum * 3;
        vptr = &rt_sectvtx[rt_sector[sectnum].ceilingvertexptr];
    }
    if (sector[sectnum].floorstat&64)
    {
        vc += rt_sector[sectnum].floorvertexnum * 3;
        vptr = &rt_sectvtx[rt_sector[sectnum].floorvertexptr];
    }
    for (int i = 0; i < MOVESECTNUM; i++)
    {
        if (ms_list[i] == sectnum)
        {
            for (int j = 0; j < vc; j++)
            {
                vec2_t pivot = { 0, 0 };
                vec2_t p = { ms_dx[ms_listvtxptr[i]+j]<<1, ms_dy[ms_listvtxptr[i]+j]<<1 };
                vec2_t po;
                rotatepoint(pivot, p, ms_angle & 2047, &po);

                ms_vx[ms_listvtxptr[i]+j] = (ms_x + po.x) / 2;
                ms_vy[ms_listvtxptr[i]+j] = (ms_y + po.y) / 2;
            }
            return;
        }
    }
}

void RT_MS_Update(int sectnum, int ang, int x, int y)
{
    ms_x = x;
    ms_y = y;
    ms_angle = ang;

    RT_MS_Update_(sectnum);

    int lotag = sector[sectnum].lotag;
    if (lotag)
    {
        int startwall = sector[sectnum].wallptr;
        int endwall = startwall+sector[sectnum].wallnum;
        for (int i = startwall; i < endwall; i++)
        {
            int nextsectnum = wall[i].nextsector;
            if (nextsectnum != -1 && sector[nextsectnum].lotag == lotag)
            {
                RT_MS_Update_(nextsectnum);
            }
        }
    }
}

static void RT_MS_SetInterpolation_(int sectnum)
{
    for (int i = 0; i < MOVESECTNUM; i++)
    {
        if (ms_list[i] == sectnum)
        {
            int vc = 0;
            if (sector[sectnum].ceilingstat & 64)
            {
                vc += rt_sector[sectnum].ceilingvertexnum * 3;
            }
            if (sector[sectnum].floorstat & 64)
            {
                vc += rt_sector[sectnum].floorvertexnum * 3;
            }
            for (int j = 0; j < vc; j++)
            {
                G_SetInterpolation(&ms_vx[ms_listvtxptr[i]+j]);
                G_SetInterpolation(&ms_vy[ms_listvtxptr[i]+j]);
            }
        }
    }
}

void RT_MS_SetInterpolation(int sectnum)
{
    RT_MS_SetInterpolation_(sectnum);

    int lotag = sector[sectnum].lotag;
    if (lotag)
    {
        int startwall = sector[sectnum].wallptr;
        int endwall = startwall+sector[sectnum].wallnum;
        for (int i = startwall; i < endwall; i++)
        {
            int nextsectnum = wall[i].nextsector;
            if (nextsectnum != -1 && sector[nextsectnum].lotag == lotag)
            {
                RT_MS_SetInterpolation_(nextsectnum);
            }
        }
    }
}

void RT_AdjustCeilingPanning(int sectnum, int x, int y)
{
    int u[3], v[3];
    int vc = rt_sector[sectnum].ceilingvertexnum;
    rt_vertex_t *vptr = &rt_sectvtx[rt_sector[sectnum].ceilingvertexptr];
    for (int i = 0; i < vc; i++)
    {
        for (int j = 0; j < 3; j++)
        {
            u[j] = vptr[3*i+j].u + (x<<3);
            v[j] = vptr[3*i+j].v + (y<<3);
        }
        while (u[0] < 32760 || u[1] < 32760 || u[2] < 32760)
        {
            u[0] += 4096;
            u[1] += 4096;
            u[2] += 4096;
        }
        while (u[0] > 32760 || u[1] > 32760 || u[2] > 32760)
        {
            u[0] -= 4096;
            u[1] -= 4096;
            u[2] -= 4096;
        }
        while (v[0] < 32760 || v[1] < 32760 || v[2] < 32760)
        {
            v[0] += 4096;
            v[1] += 4096;
            v[2] += 4096;
        }
        while (v[0] > 32760 || v[1] > 32760 || v[2] > 32760)
        {
            v[0] -= 4096;
            v[1] -= 4096;
            v[2] -= 4096;
        }
        for (int j = 0; j < 3; j++)
        {
            vptr[3*i+j].u = u[j];
            vptr[3*i+j].v = v[j];
        }
    }
}

void RT_AdjustFloorPanning(int sectnum, int x, int y)
{
    int u[3], v[3];
    int vc = rt_sector[sectnum].floorvertexnum;
    rt_vertex_t *vptr = &rt_sectvtx[rt_sector[sectnum].floorvertexptr];
    for (int i = 0; i < vc; i++)
    {
        for (int j = 0; j < 3; j++)
        {
            u[j] = vptr[3*i+j].u + (x<<3);
            v[j] = vptr[3*i+j].v + (y<<3);
        }
        while (u[0] < 32760 || u[1] < 32760 || u[2] < 32760)
        {
            u[0] += 4096;
            u[1] += 4096;
            u[2] += 4096;
        }
        while (u[0] > 32760 || u[1] > 32760 || u[2] > 32760)
        {
            u[0] -= 4096;
            u[1] -= 4096;
            u[2] -= 4096;
        }
        while (v[0] < 32760 || v[1] < 32760 || v[2] < 32760)
        {
            v[0] += 4096;
            v[1] += 4096;
            v[2] += 4096;
        }
        while (v[0] > 32760 || v[1] > 32760 || v[2] > 32760)
        {
            v[0] -= 4096;
            v[1] -= 4096;
            v[2] -= 4096;
        }
        for (int j = 0; j < 3; j++)
        {
            vptr[3*i+j].u = u[j];
            vptr[3*i+j].v = v[j];
        }
    }
}

void RT_RotateSpriteSetColor(int a1, int a2, int a3, int a4)
{
#ifdef USE_OPENGL
    if (a1 < 0)
        a1 = 0;
    if (a1 > 255)
        a1 = 255;
    if (a2 < 0)
        a2 = 0;
    if (a2 > 255)
        a2 = 255;
    if (a3 < 0)
        a3 = 0;
    if (a3 > 255)
        a3 = 255;
    /*if (a4 > 255)
    {
        // TODO: TEX_EDGE mode (a4 == 666)
        RT_SetTexComb(1);
        RT_SetColor1(a1, a2, a3, 255);
        RT_SetColor2(a1, a2, a3, 255);
    }
    else*/
    {
        a4 = clamp(a4, 0, 255);
        RT_SetTexComb(0);
        buildgl_setEnabled(GL_ALPHA_TEST);
        glColor4f(a1 * (1.f / 255.f), a2 * (1.f / 255.f), a3 * (1.f / 255.f), a4 * (1.f / 255.f));
    }
#endif
}

void RT_RotateSpriteSetShadePal(int ss, int shade, int pal)
{
#ifdef USE_OPENGL
    shade = (28 - shade) * 9;
    if (shade > 256)
        shade = 256;
    else if (shade < 0)
        shade = 0;

    globalcolorred = shade;
    globalcolorblue = shade;
    globalcolorgreen = shade;

    if (pal == 1)
    {
        globalcolorred = shade / 2;
        globalcolorblue = shade;
        globalcolorgreen = shade / 2;
    }
    else if (pal == 2)
    {
        globalcolorred = shade;
        globalcolorblue = shade / 2;
        globalcolorgreen = shade / 2;
    }
    else if (pal == 6 || pal == 8)
    {
        globalcolorred = shade / 2;
        globalcolorblue = shade / 2;
        globalcolorgreen = shade;
    }

    if (g_player[ss].ps->heat_on && g_player[ss].ps->newowner == -1)
    {
        globalcolorgreen = (globalcolorgreen * 384) >> 8;
        globalcolorred = (globalcolorred * 171) >> 8;
        globalcolorblue = (globalcolorblue * 171) >> 8;
        shade = (shade + 512) / 3;
    }
    globalcolorred = (shade * globalcolorred) / 256;
    globalcolorgreen = (shade * globalcolorgreen) / 256;
    globalcolorblue = (shade * globalcolorblue) / 256;
    if (g_player[ss].ps->pals.f > 0 && g_player[ss].ps->loogcnt == 0 && (g_player[ss].ps->gm & MODE_GAME) != 0)
    {
        globalcolorred += ((g_player[ss].ps->pals.r * 4 - globalcolorred) * g_player[ss].ps->pals.f) / 64;
        globalcolorgreen += ((g_player[ss].ps->pals.g * 4 - globalcolorgreen) * g_player[ss].ps->pals.f) / 64;
        globalcolorblue += ((g_player[ss].ps->pals.b * 4 - globalcolorblue) * g_player[ss].ps->pals.f) / 64;
    }
    if (globalcolorred < 0)
        globalcolorred = 0;
    if (globalcolorred > 255)
        globalcolorred = 255;
    if (globalcolorgreen < 0)
        globalcolorgreen = 0;
    if (globalcolorgreen > 255)
        globalcolorgreen = 255;
    if (globalcolorblue < 0)
        globalcolorblue = 0;
    if (globalcolorblue > 255)
        globalcolorblue = 255;
    RT_SetTexComb(0);
    glColor4f(globalcolorred * (1.f / 255.f), globalcolorgreen * (1.f / 255.f), globalcolorblue * (1.f / 255.f), 1.f);
#endif
}

void RT_RotateSpriteSetShadePalAlpha(int shade, int pal, int alpha)
{
#ifdef USE_OPENGL
    shade = (28 - shade) * 9;
    if (shade > 256)
        shade = 256;
    else if (shade < 0)
        shade = 0;

    globalcolorred = shade;
    globalcolorblue = shade;
    globalcolorgreen = shade;

    if (pal == 1)
    {
        globalcolorred = shade / 2;
        globalcolorblue = shade;
        globalcolorgreen = shade / 2;
    }
    else if (pal == 2)
    {
        globalcolorred = shade;
        globalcolorblue = shade / 2;
        globalcolorgreen = shade / 2;
    }
    else if (pal == 6 || pal == 8)
    {
        globalcolorred = shade / 2;
        globalcolorblue = shade / 2;
        globalcolorgreen = shade;
    }
    globalcolorred = (shade * globalcolorred) / 256;
    globalcolorgreen = (shade * globalcolorgreen) / 256;
    globalcolorblue = (shade * globalcolorblue) / 256;
    if (globalcolorred < 0)
        globalcolorred = 0;
    if (globalcolorred > 255)
        globalcolorred = 255;
    if (globalcolorgreen < 0)
        globalcolorgreen = 0;
    if (globalcolorgreen > 255)
        globalcolorgreen = 255;
    if (globalcolorblue < 0)
        globalcolorblue = 0;
    if (globalcolorblue > 255)
        globalcolorblue = 255;
    RT_SetTexComb(0);
    glColor4f(globalcolorred * (1.f / 255.f), globalcolorgreen * (1.f / 255.f), globalcolorblue * (1.f / 255.f), alpha * (1.f / 255.f));
#endif
}

void RT_RotateSprite(float x, float y, float sx, float sy, int tilenum, int orientation, bool screenCorrection /* = true */)
{
#ifdef USE_OPENGL
    int otilenum = tilenum;
    int xflip = (orientation & 4) != 0;
    int yflip = (orientation & 8) != 0;
    int tileid = rt_tilemap[tilenum];
    // if (tileid == -1)
    //     return;

    if (picanm[tilenum].sf&192)
    {
        int anim = animateoffs(tilenum, 0);
        tilenum += anim;
        if (tileid >= 0)
            tileid += anim;
    }
    if (tileid == 1)
        return;

    sx *= vp_scale;
    sy *= vp_scale;

    float xoff = picanm[tilenum].xofs;
    float yoff = picanm[tilenum].yofs;

    if (tilesiz[tilenum].y & 1)
        yoff -= 1.f;

    xoff = (xoff * sx) / 100.f;
    yoff = (yoff * sy) / 100.f;
    if (xflip)
        xoff = -xoff;
    if (yflip)
        yoff = -yoff;

    x -= xoff;
    y -= yoff;

    float sizx = tilesiz[tilenum].x * sx / 200.f;
    float sizy = tilesiz[tilenum].y * sy / 200.f;

    if (sizx < 1.f && sizy < 1.f)
        return;

    float x1 = x - sizx;
    float x2 = x + sizx;
    float y1 = y - sizy;
    float y2 = y + sizy;

    float u1, u2, v1, v2;
    if (!xflip)
    {
        u1 = 0.f;
        u2 = 1.f;
    }
    else
    {
        u1 = 1.f;
        u2 = 0.f;
    }

    if (!yflip)
    {
        v1 = 0.f;
        v2 = 1.f;
    }
    else
    {
        v1 = 1.f;
        v2 = 0.f;
    }

    int pal = 0;
    switch (otilenum)
    {
    case 0xe09:
        pal = 1;
        break;
    case 0xe5d:
        pal = 10;
        break;
    case 0xe68:
    case 0xe69:
        pal = 11;
        break;
    case 0xe6b:
        pal = 2;
        break;
    case 0xe6c:
        pal = 3;
        break;
    case 0xe6d:
        pal = 4;
        break;
    case 0xe6e:
        pal = 5;
        break;
    case 0xe6f:
        pal = 6;
        break;
    case 0xe70:
        pal = 7;
        break;
    case 0xe71:
        pal = 8;
        break;
    case 0xe72:
        pal = 9;
        break;
    }

    if (!waloff[tilenum])
        tileLoad(tilenum);
    
    int method = DAMETH_CLAMPED | DAMETH_N64 | ((orientation & RTRS_SCALED) != 0 ? DAMETH_N64_SCALED : 0);
    if (faketile[tilenum>>3]&pow2char[tilenum&7])
        method = DAMETH_CLAMPED;
    pthtyp *pth = texcache_fetch(tilenum, pal, 0, method);

    if (!pth)
        return;

    buildgl_setEnabled(GL_ALPHA_TEST);
    buildgl_setEnabled(GL_BLEND);
    buildgl_setDisabled(GL_DEPTH_TEST);
    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
    {
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    }
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();

    RT_SetTexClamp(1+2);

    // 2P Split Vertical: the sprites of a tall view's HUD stage (the weapon, fist, loogies and
    // scuba mask) use their own map, without the projection correction.
    bool const tallHud = RT_RedSplitHudTall();
    if (screenCorrection && !tallHud)
        RT_ProjectionCorrect();
    float xdim43 = ydim * (4.f / 3.f);
    float scl = ydim / 240.f;
    float xo = (xdim - xdim43) * 0.5f;
    if (orientation & 256)
    {
        if (screenCorrection)
            xo -= xo * (240.f - 32.f) / 240.f;
        else
            xo = 0;
    }
    else if (orientation & 512)
    {
        if (screenCorrection)
            xo += xo * (240.f - 32.f) / 240.f;
        else
            xo *= 2.f;
    }
    glOrtho(0, xdim, ydim, 0, -1.f, 1.f);

    float vx1, vx2, vy1, vy2;
    float viewX1, viewY1, viewX2, viewY2;
    if (tallHud)
    {
        // Only the first-person layer is expected here: the weapon, its flash, the fist, loogies,
        // the scuba mask, the knuckle cracking at a level's start, the r_drawweapon 2 icon and the
        // weapon wheel. Say so in the log if anything else ever takes this map (a few times, not
        // every frame).
        static int32_t s_tallOtherTileLogs;
        if (guniqhudid == 0 && !rt_redSplitTallWheel && otilenum != FIST && otilenum != LOOGIE && otilenum != SCUBAMASK && otilenum != 0xf4f
            && otilenum != KNEE && otilenum != KNEE + 1
            && (otilenum < CRACKKNUCKLES || otilenum > CRACKKNUCKLES + 3) && ud.drawweapon != 2 && s_tallOtherTileLogs < 8)
        {
            ++s_tallOtherTileLogs;
            OSD_Printf("RT: 2P Split Vertical: tile %d drawn with the weapon map\n", otilenum);
        }
        RT_RedSplitTallRect(x, y, sizx, sizy, orientation, otilenum, otilenum == SCUBAMASK, &vx1, &vy1, &vx2, &vy2);
    }
    else if (RT_RedSplitHudViewport(&viewX1, &viewY1, &viewX2, &viewY2))
    {
        float const viewW = viewX2 - viewX1 + 1.f;
        float const viewH = viewY2 - viewY1 + 1.f;
        float const centerX = x * scl + xo;
        float const centerY = y * scl;
        bool const wideHalfView = viewW >= ((float)xdim * 0.90f) && viewH < ((float)ydim * 0.75f);
        bool const quarterView = viewW < ((float)xdim * 0.75f) && viewH < ((float)ydim * 0.75f);
        bool const weaponTile = guniqhudid != 0;
        bool const pipebombTile = guniqhudid == HANDBOMB_WEAPON ||
            (otilenum >= HANDTHROW && otilenum <= HANDTHROW + 2);
        bool const weaponFlash = otilenum == 0xf4f;
        float const projectionFactor = 240.f / (240.f - 32.f);
        float const splitOriginX = (quarterView && screenCorrection) ? viewX1 / projectionFactor : viewX1;
        float const splitOriginY = (quarterView && screenCorrection) ? viewY1 / projectionFactor : viewY1;
        int const scaleWeaponID = RedSplit_WeaponTuningID(rt_redSplitWeaponGroupActive ? rt_redSplitWeaponGroupID : guniqhudid);
        int const wideScalePercent = ((unsigned)scaleWeaponID < MAX_WEAPONS && g_redSplitWeaponPerWeaponWideScalePercent[scaleWeaponID] > 0)
            ? g_redSplitWeaponPerWeaponWideScalePercent[scaleWeaponID]
            : g_redSplitWeaponWideScalePercent;
        int const wideOffsetX = ((unsigned)scaleWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponWideOffsetX[scaleWeaponID] : g_redSplitWeaponWideOffsetX;
        bool const splitFistButton = scaleWeaponID == REDSPLIT_HUDID_FIST_BUTTON && otilenum == FIST;
        float splitScale = (quarterView ? g_redSplitWeaponQuarterScalePercent : wideScalePercent) / 100.f;
        if (quarterView && splitFistButton)
            splitScale = max<float>(splitScale, 0.68f);
        float const halfW = sizx * scl * splitScale;
        float const halfH = sizy * scl * splitScale;
        float mappedCenterX = RT_RedSplitWeaponAnchorX(splitOriginX + (centerX / (float)xdim) * viewW, splitOriginX, splitOriginX + viewW - 1.f, centerX);
        float mappedCenterY = splitOriginY + (centerY / (float)ydim) * viewH;

        if (rt_redSplitWeaponGroupActive)
        {
            float const groupCenterX = rt_redSplitWeaponGroupX * scl + xo;
            float const groupCenterY = rt_redSplitWeaponGroupY * scl;
            float const mappedGroupX = RT_RedSplitWeaponAnchorX(splitOriginX + (groupCenterX / (float)xdim) * viewW,
                                                                splitOriginX, splitOriginX + viewW - 1.f, groupCenterX);
            float const mappedGroupY = splitOriginY + (groupCenterY / (float)ydim) * viewH;

            mappedCenterX = mappedGroupX + ((mappedCenterX - mappedGroupX) * splitScale);
            mappedCenterY = mappedGroupY + ((mappedCenterY - mappedGroupY) * splitScale);
        }

        if (wideHalfView && weaponTile && !pipebombTile)
        {
            if (guniqhudid == CHAINGUN_WEAPON)
                mappedCenterX += (wideOffsetX + 10.f) * scl;
            else if (guniqhudid == (CHAINGUN_WEAPON << 1))
                mappedCenterX += (wideOffsetX + 60.f) * scl;
            else
                mappedCenterX += wideOffsetX * scl;
        }

        if (wideHalfView && weaponTile && g_redSplitHudDrawingView == 0)
            mappedCenterY += g_redSplitWeaponWideTopOffsetY * scl;

        if (wideHalfView && weaponFlash)
        {
            int const flashWideOffsetX = ((unsigned)rt_flashweaponid < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponFlashWideOffsetX[rt_flashweaponid] : g_redSplitWeaponFlashWideOffsetX;
            int const flashWideOffsetY = ((unsigned)rt_flashweaponid < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponFlashWideOffsetY[rt_flashweaponid] : g_redSplitWeaponFlashWideOffsetY;

            mappedCenterX += flashWideOffsetX * scl;
            if (rt_flashweaponid == CHAINGUN_WEAPON)
                mappedCenterX += (centerX < ((float)xdim * 0.5f) ? g_redSplitWeaponFlashDualLeftOffsetX : g_redSplitWeaponFlashDualRightOffsetX) * scl;
            else if (rt_flashweaponid == PISTOL_WEAPON || rt_flashweaponid == BOWLINGBALL_WEAPON)
            {
                mappedCenterX += g_redSplitWeaponFlashPistolOffsetX * scl;
                mappedCenterY += g_redSplitWeaponFlashPistolOffsetY * scl;
            }
            if (g_redSplitHudDrawingView == 0)
            {
                mappedCenterX += g_redSplitWeaponFlashWideTopOffsetX * scl;
                mappedCenterY += g_redSplitWeaponFlashWideTopOffsetY * scl;
            }
            else
            {
                mappedCenterX += g_redSplitWeaponFlashWideBottomOffsetX * scl;
                mappedCenterY += g_redSplitWeaponFlashWideBottomOffsetY * scl;
            }
            mappedCenterY += flashWideOffsetY * scl;
        }

        if (quarterView && weaponTile)
        {
            int const quarterWeaponID = rt_redSplitWeaponGroupActive ? scaleWeaponID : RT_RedSplitQuarterWeaponOffsetID(scaleWeaponID);
            int const quarterWeaponOffsetX = ((unsigned)quarterWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetX[quarterWeaponID] : 0;
            int const quarterWeaponOffsetY = ((unsigned)quarterWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetY[quarterWeaponID] : 0;
            if (!pipebombTile)
            {
                mappedCenterX += (viewX1 < (float)xdim * 0.25f ? g_redSplitWeaponQuarterLeftOffsetX : g_redSplitWeaponQuarterRightOffsetX) * scl;
                mappedCenterY += g_redSplitWeaponQuarterOffsetY * scl;
            }
            mappedCenterX += quarterWeaponOffsetX * scl;
            mappedCenterY += quarterWeaponOffsetY * scl;
            if (splitFistButton)
                mappedCenterY += 10.f * scl;
        }

        if (quarterView && weaponFlash)
        {
            int const quarterFlashWeaponID = RT_RedSplitQuarterWeaponOffsetID(rt_flashweaponid);
            int const quarterFlashWeaponOffsetX = ((unsigned)quarterFlashWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetX[quarterFlashWeaponID] : 0;
            int const quarterFlashWeaponOffsetY = ((unsigned)quarterFlashWeaponID < MAX_WEAPONS) ? g_redSplitWeaponPerWeaponQuarterOffsetY[quarterFlashWeaponID] : 0;
            mappedCenterX += (viewX1 < (float)xdim * 0.25f ? g_redSplitWeaponFlashQuarterLeftOffsetX : g_redSplitWeaponFlashQuarterRightOffsetX) * scl;
            mappedCenterY += g_redSplitWeaponQuarterOffsetY * scl;
            mappedCenterX += quarterFlashWeaponOffsetX * scl;
            mappedCenterY += quarterFlashWeaponOffsetY * scl;
            if (rt_flashweaponid == PISTOL_WEAPON || rt_flashweaponid == BOWLINGBALL_WEAPON)
            {
                mappedCenterX += g_redSplitWeaponFlashPistolOffsetX * scl;
                mappedCenterY += g_redSplitWeaponFlashPistolOffsetY * scl;
            }
        }

        vx1 = mappedCenterX - halfW;
        vx2 = mappedCenterX + halfW;
        vy1 = mappedCenterY - halfH;
        vy2 = mappedCenterY + halfH;
    }
    else
    {
        vx1 = x1 * scl + xo;
        vx2 = x2 * scl + xo;
        vy1 = RT_RedSplitHudY(y1 * scl, screenCorrection);
        vy2 = RT_RedSplitHudY(y2 * scl, screenCorrection);
    }

    glBegin(GL_QUADS);
    glTexCoord2f(u1, v1); glVertex2f(vx1, vy1);
    glTexCoord2f(u2, v1); glVertex2f(vx2, vy1);
    glTexCoord2f(u2, v2); glVertex2f(vx2, vy2);
    glTexCoord2f(u1, v2); glVertex2f(vx1, vy2);
    glEnd();
#endif
}

void RT_RotateSpriteText(float x, float y, float sx, float sy, int tilenum, int orientation, bool buildcoords/* = false*/)
{
#ifdef USE_OPENGL
    int otilenum = tilenum;
    int tileid = rt_tilemap[tilenum];
    // if (tileid == -1)
    //     return;

    if (orientation & ROTATESPRITE_FULL16)
    {
        x *= (1.f/65536.f);
        y *= (1.f/65536.f);
    }

    if (picanm[tilenum].sf&192)
    {
        int anim = animateoffs(tilenum, 0);
        tilenum += anim;
        if (tileid >= 0)
            tileid += anim;
    }
    if (tileid == 1)
        return;

    if (buildcoords)
    {
        sy *= 1.2f;
        y *= 1.2f;
    }

    float sizx = tilesiz[tilenum].x * sx / 100.f;
    float sizy = tilesiz[tilenum].y * sy / 100.f;

    if (sizx < 1.f && sizy < 1.f)
        return;

    float x1 = x;
    float x2 = x + sizx;
    float y1 = y;
    float y2 = y + sizy;

    float u1, u2, v1, v2;
    u1 = 0.f;
    u2 = 1.f;
    v1 = 0.f;
    v2 = 1.f;

    if (!waloff[tilenum])
        tileLoad(tilenum);
    
    int method = DAMETH_CLAMPED | DAMETH_N64 | DAMETH_N64_SCALED;
    if (faketile[tilenum>>3]&pow2char[tilenum&7])
        method = DAMETH_CLAMPED;
    pthtyp *pth = texcache_fetch(tilenum, 0, 0, method);

    if (!pth)
        return;

    buildgl_setEnabled(GL_ALPHA_TEST);
    buildgl_setEnabled(GL_BLEND);
    buildgl_setDisabled(GL_DEPTH_TEST);
    buildgl_bindTexture(GL_TEXTURE_2D, pth->glpic);
    if (!buildgl_samplerObjectsEnabled())
    {
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    }
    else
    {
        buildgl_bindSamplerObject(0, pth->flags | PTH_HIGHTILE);
    }
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();

    RT_SetTexClamp(1+2);

    if (!buildcoords && g_redSplitQuoteTextDrawing != 4)
        RT_ProjectionCorrect();
    float xdim43 = ydim * (4.f / 3.f);
    float scl = ydim / 240.f;
    float xo = (xdim - xdim43) * 0.5f;
    if (orientation & 256)
    {
        if (!buildcoords)
            xo -= xo * (240.f - 32.f) / 240.f;
        else
            xo = 0;
    }
    else if (orientation & 512)
    {
        if (!buildcoords)
            xo += xo * (240.f - 32.f) / 240.f;
        else
            xo *= 2.f;
    }
    glOrtho(0, xdim, ydim, 0, -1.f, 1.f);
    float vx1, vx2;
    if (g_redSplitQuoteTextDrawing == 4)  // plain 320 x 200 coordinates over the whole screen, any view
    {
        float const textScaleX = (float)xdim / 320.f;
        vx1 = x1 * textScaleX;
        vx2 = x2 * textScaleX;
    }
    else if (g_redSplitQuoteTextDrawing == 5 && g_redSplitHudDrawingView >= 0)
    {
        float const quoteScale = scl * 0.70f;
        vx1 = (float)g_redSplitHudX1 + x1 * quoteScale;
        vx2 = (float)g_redSplitHudX1 + x2 * quoteScale;
    }
    else if (g_redSplitQuoteTextDrawing == 6 && g_redSplitHudDrawingView >= 0)
    {
        float const menuScaleX = ((float)g_redSplitHudX2 - (float)g_redSplitHudX1 + 1.f) / 320.f;
        vx1 = (float)g_redSplitHudX1 + x1 * menuScaleX;
        vx2 = (float)g_redSplitHudX1 + x2 * menuScaleX;
    }
    else if (g_redSplitQuoteTextDrawing == 3 && g_redSplitHudDrawingView >= 0)
    {
        float const quoteScale = scl * 0.70f;
        float const centerX = ((float)g_redSplitHudX1 + (float)g_redSplitHudX2 + 1.f) * 0.5f;
        vx1 = centerX + (x1 - 160.f) * quoteScale;
        vx2 = centerX + (x2 - 160.f) * quoteScale;
    }
    else if (g_redSplitQuoteTextDrawing == 2 && g_redSplitHudDrawingView >= 0)
    {
        vx1 = (float)g_redSplitHudX1 + x1 * scl;
        vx2 = (float)g_redSplitHudX1 + x2 * scl;
    }
    else
    {
        vx1 = x1 * scl + xo;
        vx2 = x2 * scl + xo;
    }
    float vy1, vy2;
    if (g_redSplitQuoteTextDrawing == 4)
    {
        float const textScaleY = (float)ydim / 200.f;
        vy1 = y1 * textScaleY;
        vy2 = y2 * textScaleY;
    }
    else if (g_redSplitQuoteTextDrawing == 5 && g_redSplitHudDrawingView >= 0)
    {
        float const quoteScale = scl * 0.70f;
        vy1 = (float)g_redSplitHudY1 + y1 * quoteScale;
        vy2 = (float)g_redSplitHudY1 + y2 * quoteScale;
    }
    else if (g_redSplitQuoteTextDrawing == 6 && g_redSplitHudDrawingView >= 0)
    {
        float const menuScaleY = ((float)g_redSplitHudY2 - (float)g_redSplitHudY1 + 1.f) / 100.f;
        float const menuGlyphScale = ((float)g_redSplitHudX2 - (float)g_redSplitHudX1 + 1.f) / 320.f;
        vy1 = (float)g_redSplitHudY1 + y1 * menuScaleY;
        vy2 = vy1 + (y2 - y1) * menuGlyphScale;
    }
    else if (g_redSplitQuoteTextDrawing == 3 && g_redSplitHudDrawingView >= 0)
    {
        float const quoteScale = scl * 0.70f;
        vy1 = (float)g_redSplitHudY1 + y1 * quoteScale;
        vy2 = (float)g_redSplitHudY1 + y2 * quoteScale;
    }
    else if (g_redSplitQuoteTextDrawing && g_redSplitHudDrawingView >= 0)
    {
        vy1 = (float)g_redSplitHudY1 + y1 * scl;
        vy2 = (float)g_redSplitHudY1 + y2 * scl;
    }
    else
    {
        vy1 = RT_RedSplitHudY(y1 * scl, !buildcoords);
        vy2 = RT_RedSplitHudY(y2 * scl, !buildcoords);
    }

    glBegin(GL_QUADS);
    glTexCoord2f(u1, v1); glVertex2f(vx1, vy1);
    glTexCoord2f(u2, v1); glVertex2f(vx2, vy1);
    glTexCoord2f(u2, v2); glVertex2f(vx2, vy2);
    glTexCoord2f(u1, v2); glVertex2f(vx1, vy2);
    glEnd();
#endif
}

void RT_DrawTileFlash(int x, int y, int picnum, float sx, float sy, int orientation, int color, int weaponID)
{
#ifdef USE_OPENGL
    sx *= 3.f;
    sy *= 3.f;
    if (picnum == 0xf01)
        setfxcolor(15, 255, (g_player[screenpeek].ps->hbomb_hold_delay * 255) / 99, 115, 0, 170);
    else
        setfxcolor(colortable[color][0].x, colortable[color][0].y, colortable[color][0].z,
            colortable[color][1].x, colortable[color][1].y, colortable[color][1].z);
    buildgl_setDisabled(GL_DEPTH_TEST);
    int const lastFlashWeaponID = rt_flashweaponid;
    rt_flashweaponid = RedSplit_WeaponTuningID(weaponID);
    RT_DisplayTileWorld(x, y, sx, sy, picnum, orientation);
    rt_flashweaponid = lastFlashWeaponID;
    unsetfxcolor();
#endif
}

void RT_RotateSpriteClearFxColor(void)
{
#ifdef USE_OPENGL
    rt_fxtile = 0;
#endif
}


void RT_RenderScissor(float x1, float y1, float x2, float y2, bool absolute/* = false */)
{
#ifdef USE_OPENGL
    if (!absolute)
    {
        const float fxdim = (float)xdim;
        const float fydim = (float)ydim;

        x1 -= 160.f;
        x2 -= 160.f;
        y1 -= 120.f;
        y2 -= 120.f;

        float factor = fydim / (240.f - 32.f);

        x1 *= factor;
        x2 *= factor;
        y1 *= factor;
        y2 *= factor;

        x1 += fxdim * (1.f / 2.f);
        x2 += fxdim * (1.f / 2.f);
        y1 += fydim * (1.f / 2.f);
        y2 += fydim * (1.f / 2.f);
    }

    glScissor((int)x1, (int)y1, (int)x2 - (int)x1, (int)y2 - (int)y1);
    buildgl_setEnabled(GL_SCISSOR_TEST);
#endif
}

void RT_RenderUnsetScissor(void)
{
#ifdef USE_OPENGL
    glScissor(0, 0, xdim, ydim);
    buildgl_setDisabled(GL_SCISSOR_TEST);
#endif
}
