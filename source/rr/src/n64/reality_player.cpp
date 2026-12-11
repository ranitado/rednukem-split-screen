// Copyright: 2020 Nuke.YKT, EDuke32 developers
// License: GPLv2
#include "compat.h"
#include "build.h"
#include "../duke3d.h"
#include "../cmdline.h"

// int rt_pfade;

//////////////////// HUD WEAPON / MISC. DISPLAY CODE ////////////////////

static constexpr int REDSPLIT_HUDID_FIST_BUTTON = 202;

int RT_P_GetHudPal(const DukePlayer_t *p)
{
    if (p->cursectnum >= 0)
    {
        if (sector[p->cursectnum].lotag == ST_2_UNDERWATER)
            return 1;
        int const hudPal = sector[p->cursectnum].floorpal;
        if (!g_noFloorPal[hudPal])
            return hudPal;
    }

    return 0;
}

static void RT_P_DisplaySpit(void)
{
    DukePlayer_t *const pPlayer     = g_player[screenpeek].ps;
    int const           loogCounter = pPlayer->loogcnt;

    if (loogCounter == 0)
        return;

    int const rotY = loogCounter<<2;

    for (bssize_t i=0; i < pPlayer->numloogs; i++)
    {
        int const rotAng = klabs(sintable[((loogCounter + i) << 5) & 2047]) >> 5;
        int const rotZoom  = (4096 + ((loogCounter + i) << 9) - (i<<8))*100/65536;
        int const rotX     = (-fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 1) + (sintable[((loogCounter + i) << 6) & 2047] >> 10);
        // P_HandleBeingSpitOn picks the spots in screen pixels (xdim, ydim); this draws in the
        // 320x200 HUD (at 1080p every glob was below the screen).
        int const loogX = pPlayer->loogiex[i] * 320 / max(xdim, 1);
        int const loogY = pPlayer->loogiey[i] * 200 / max(ydim, 1);

        RT_RotateSprite(loogX + rotX, 200 + loogY - rotY, rotZoom, rotZoom, LOOGIE, 0);
    }
}

static int RT_P_DisplayFist(int const fistShade)
{
    DukePlayer_t const *const pPlayer = g_player[screenpeek].ps;
    int fistInc = pPlayer->fist_incs;

    if (fistInc > 32)
        fistInc = 32;

    if (fistInc <= 0)
        return 0;

    int const fistY       = klabs(pPlayer->look_ang) / 9;
    int       fistZoom    = min(65536 - (sintable[(512 + (fistInc << 6)) & 2047] << 2), 90612);
    if (fistZoom < 40920) fistZoom = 40290;
    int const fistYOffset = 214 + (sintable[((6 + fistInc) << 7) & 2047] >> 9);

#ifdef SPLITSCREEN_MOD_HACKS
    // XXX: this is outdated, doesn't handle above/below split.
    if (g_fakeMultiMode==2)
        wx[(g_snum==0)] = (wx[0]+wx[1])/2+1;
#endif

    int const savedUniqueHudId = guniqhudid;
    guniqhudid = REDSPLIT_HUDID_FIST_BUTTON;
    RT_RotateSprite(-fistInc + 222 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 3), fistY + fistYOffset,
                 (fistZoom*100)/65536, (fistZoom*100)/65536, FIST, 0);
    guniqhudid = savedUniqueHudId;

    return 1;
}

#define DRAWEAP_CENTER 262144
#define weapsc(sc) scale(sc, ud.weaponscale, 100)

// static int32_t g_dts_yadd;

// A part of an N64 unit (about 4 pixels at 1080p) added to every weapon tile drawn: lets one
// weapon sit between whole units in a view that needs it. 0 for everything else.
static float rt_weaponNudgeX, rt_weaponNudgeY;

static void RT_DrawTileScaled(int drawX, int drawY, int tileNum, int drawShade, int drawBits, int drawPal,
    int drawScale = 65536, int angleOffset = 0)
{
    if (drawPal == 255)
        RT_RotateSpriteSetColor(255, 255, 255, 666);
    else
        RT_RotateSpriteSetShadePal(screenpeek, drawShade, drawPal);

    float const drawScalePercent = (drawScale * 100.f) / 65536.f;

    RT_RotateSprite(drawX + rt_weaponNudgeX, drawY + rt_weaponNudgeY, drawScalePercent, drawScalePercent, tileNum, drawBits);
#if 0
    int32_t wx[2] = { windowxy1.x, windowxy2.x };
    int32_t wy[2] = { windowxy1.y, windowxy2.y };

    int drawYOffset = 0;
    int drawXOffset = 192<<16;

    switch (DYNAMICWEAPONMAP(hudweap.cur))
    {
        case DEVISTATOR_WEAPON__STATIC:
        case TRIPBOMB_WEAPON__STATIC:
            drawXOffset = 160<<16;
            break;
        default:
            if (drawBits & DRAWEAP_CENTER)
            {
                drawXOffset = 160<<16;
                drawBits &= ~DRAWEAP_CENTER;
            }
            break;
    }

    // bit 4 means "flip x" for G_DrawTileScaled
    int const drawAng = ((drawBits & 4) ? 1024 : 0) + angleOffset;

#ifdef SPLITSCREEN_MOD_HACKS
    if (g_fakeMultiMode==2)
    {
        int const sideBySide = (ud.screen_size!=0);

        // splitscreen HACK
        drawBits &= ~(1024|512|256);
        if (sideBySide)
        {
            drawBits &= ~8;
            wx[(g_snum==0)] = (wx[0]+wx[1])/2 + 2;
        }
        else
        {
            drawBits |= 8;
            if (g_snum==0)
                drawYOffset = -(100<<16);
            wy[(g_snum==0)] = (wy[0]+wy[1])/2 + 2;
        }
    }
#endif

#ifdef USE_OPENGL
    if (videoGetRenderMode() >= REND_POLYMOST && usemodels && md_tilehasmodel(tileNum,drawPal) >= 0)
        drawYOffset += (224<<16)-weapsc(224<<16);
#endif
    drawY -= 24;
    rotatesprite(weapsc(drawX<<16) + (drawXOffset-weapsc(drawXOffset)),
                 weapsc((drawY<<16) + g_dts_yadd) + ((200<<16)-weapsc(200<<16)) + drawYOffset,
                 weapsc(drawScale),drawAng,tileNum,drawShade,drawPal,(2|drawBits),
                 wx[0],wy[0], wx[1],wy[1]);
#endif
}

static inline void RT_DrawWeaponTileWithID(int uniqueID, int weaponX, int weaponY, int weaponTile, int weaponShade,
                                          int weaponBits, int p, int weaponScale = 65536)
{
    int lastUniqueID = guniqhudid;
    guniqhudid       = uniqueID;

    RT_DrawTileScaled(weaponX, weaponY, weaponTile, weaponShade, weaponBits, p, weaponScale);

    guniqhudid       = lastUniqueID;
}

// A muzzle flash follows its gun's nudge, to the nearest unit.
static inline void RT_DrawWeaponFlash(int x, int y, int picnum, float sx, float sy, int orientation, int color, int weaponID)
{
    RT_DrawTileFlash(x + Blrintf(rt_weaponNudgeX), y + Blrintf(rt_weaponNudgeY), picnum, sx, sy, orientation, color, weaponID);
}

static inline void RT_DrawWeaponTileWithIDGrouped(int uniqueID, int weaponX, int weaponY, int weaponTile, int weaponShade,
                                                  int weaponBits, int p, int groupX, int groupY, int groupWeaponID = -1,
                                                  int weaponScale = 65536)
{
    RT_RedSplitWeaponGroupBegin(groupX, groupY, groupWeaponID >= 0 ? groupWeaponID : uniqueID);
    RT_DrawWeaponTileWithID(uniqueID, weaponX, weaponY, weaponTile, weaponShade, weaponBits, p, weaponScale);
    RT_RedSplitWeaponGroupEnd();
}

static inline int RT_RedSplitWeaponTweaksActive(void)
{
    // A tall view (2P Split Vertical) maps the weapon uniformly (RT_RedSplitTallRect): no tweaks.
    return g_fakeMultiMode > 1 && g_redSplitHudDrawingView >= 0 && !RedSplit_HudIsTall();
}

static inline int RT_RedSplitQuarterWeaponTweaksActive(void)
{
    return RT_RedSplitWeaponTweaksActive() && (g_fakeMultiMode >= 4 || (g_fakeMultiMode == 3 && g_redSplitHudDrawingView > 0));
}

static inline int RT_RedSplitWideWeaponTweaksActive(void)
{
    return RT_RedSplitWeaponTweaksActive() && !RT_RedSplitQuarterWeaponTweaksActive();
}

static inline int RT_RedSplitTwoPlayerWeaponTweaksActive(void)
{
    return RT_RedSplitWeaponTweaksActive() && g_fakeMultiMode == 2;
}

static int RT_P_DisplayKnee(int kneeShade)
{
    static int8_t const       knee_y[] = { 0, -8, -16, -32, -64, -84, -108, -108, -108, -72, -32, -8 };
    const DukePlayer_t *const ps = g_player[screenpeek].ps;

    if (ps->knee_incs == 0)
        return 0;

    if (ps->knee_incs >= ARRAY_SIZE(knee_y) || sprite[ps->i].extra <= 0)
        return 0;

    int const kneeY   = knee_y[ps->knee_incs] + (klabs(ps->look_ang) / 9) - (ps->hard_landing << 3);
    int const kneePal = RT_P_GetHudPal(ps);

    RT_DrawTileScaled(105+(fix16_to_int(g_player[screenpeek].inputBits->q16avel)>>5)-(ps->look_ang>>1)+(knee_y[ps->knee_incs]>>2),
                     kneeY+331-(fix16_to_int(ps->q16horiz-ps->q16horizoff)>>4),KNEE,kneeShade,4+DRAWEAP_CENTER,kneePal);

    return 1;
}

static int RT_P_DisplayKnuckles(int knuckleShade)
{
    const DukePlayer_t *const pPlayer = g_player[screenpeek].ps;

    if (pPlayer->knuckle_incs == 0)
        return 0;

    static int8_t const knuckleFrames[] = { 0, 1, 2, 2, 3, 3, 3, 2, 2, 1, 0 };

    if ((unsigned) (pPlayer->knuckle_incs>>1) >= ARRAY_SIZE(knuckleFrames) || sprite[pPlayer->i].extra <= 0)
        return 0;

    int const knuckleY   = (klabs(pPlayer->look_ang) / 9) - (pPlayer->hard_landing << 3);
    int const knuckleOffsetY = RT_RedSplitQuarterWeaponTweaksActive() ? 20 : 0;
    int const knucklePal = RT_P_GetHudPal(pPlayer);

    RT_DrawTileScaled(160 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 5) - (pPlayer->look_ang >> 1),
                     knuckleY + 180 + knuckleOffsetY - (fix16_to_int(pPlayer->q16horiz - pPlayer->q16horizoff) >> 4),
                     CRACKKNUCKLES + knuckleFrames[pPlayer->knuckle_incs >> 1], knuckleShade, 4 + DRAWEAP_CENTER,
                     knucklePal);

    return 1;
}

void RT_P_DisplayScuba(void)
{
    if (g_player[screenpeek].ps->scuba_on)
    {
        const DukePlayer_t *const pPlayer = g_player[screenpeek].ps;

        int const scubaPal = RT_P_GetHudPal(pPlayer);

#ifdef SPLITSCREEN_MOD_HACKS
        g_snum = screenpeek;
#endif
        RT_DisablePolymost(0);

        RT_DrawTileScaled(103, 208, SCUBAMASK, 0, 0, scubaPal);
        RT_DrawTileScaled(217, 208, SCUBAMASK, 0, 4, scubaPal);

        RT_EnablePolymost();
    }
}

static int8_t const access_tip_y [] = {
    0, -8, -16, -32, -64, -84, -108, -108, -108, -108, -108, -108, -108, -108, -108, -108, -96, -72, -64, -32, -16
};

static int RT_P_DisplayTip(int tipShade)
{
    const DukePlayer_t *const pPlayer = g_player[screenpeek].ps;

    if (pPlayer->tipincs == 0)
        return 0;

    // Report that the tipping hand has been drawn so that the otherwise
    // selected weapon is not drawn.
    if ((unsigned)pPlayer->tipincs >= ARRAY_SIZE(access_tip_y))
        return 1;

    int const tipY       = (klabs(pPlayer->look_ang) / 9) - (pPlayer->hard_landing << 3);
    int const tipPal     = RT_P_GetHudPal(pPlayer);
    int const tipYOffset = access_tip_y[pPlayer->tipincs] >> 1;

    guniqhudid = 201;

    RT_DrawTileScaled(170 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 5) - (pPlayer->look_ang >> 1),
                     tipYOffset + tipY + 240 - (fix16_to_int(pPlayer->q16horiz - pPlayer->q16horizoff) >> 4),
                     TIP + ((26 - pPlayer->tipincs) >> 4), tipShade, DRAWEAP_CENTER, tipPal);

    guniqhudid = 0;

    return 1;
}

static int RT_P_DisplayAccess(int accessShade)
{
    const DukePlayer_t *const pSprite = g_player[screenpeek].ps;

    if (pSprite->access_incs == 0)
        return 0;

    if ((unsigned)pSprite->access_incs >= ARRAY_SIZE(access_tip_y) || sprite[pSprite->i].extra <= 0)
        return 1;

    int const accessX   = access_tip_y[pSprite->access_incs] >> 2;
    int const accessY   = access_tip_y[pSprite->access_incs] + (klabs(pSprite->look_ang) / 9) - (pSprite->hard_landing << 3);
    int const accessPal = RT_P_GetHudPal(pSprite);

    guniqhudid = 200;

    if ((pSprite->access_incs - 3) > 0 && (pSprite->access_incs - 3) >> 3)
    {
        RT_DrawTileScaled(170 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 5) - (pSprite->look_ang >> 1) + accessX,
                         accessY + 266 - (fix16_to_int(pSprite->q16horiz - pSprite->q16horizoff) >> 4),
                         HANDHOLDINGLASER + (pSprite->access_incs >> 3), accessShade, DRAWEAP_CENTER, accessPal);
    }
    else
    {
        int accessPal = 0;
        if (pSprite->access_spritenum >= 0)
            accessPal = sprite[pSprite->access_spritenum].pal;
        int accessTile = 0;
        if (accessPal == 0)
            accessTile = DN64TILE3715;
        else if (accessPal == 21)
            accessTile = DN64TILE3713;
        else if (accessPal == 23)
            accessTile = DN64TILE3714;
        RT_DrawTileScaled(170 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 5) - (pSprite->look_ang >> 1) + accessX,
                         accessY + 279 - (fix16_to_int(pSprite->q16horiz - pSprite->q16horizoff) >> 4), DN64TILE3716, accessShade,
                         4 + DRAWEAP_CENTER, accessPal);
        RT_DrawTileScaled(170 + (fix16_to_int(g_player[screenpeek].inputBits->q16avel) >> 5) - (pSprite->look_ang >> 1) + accessX,
                         accessY + 279 - (fix16_to_int(pSprite->q16horiz - pSprite->q16horizoff) >> 4), accessTile, accessShade,
                         4 + DRAWEAP_CENTER, accessPal);
    }

    guniqhudid = 0;

    return 1;
}

/*

KNEE= 0,
PISTOL = 1
SHOTGUN = 2
CHAINGUN = 3
GRENADE = 4
HANDBOMB = 5
SHRINKER = 6
GROW = 7
RPG = 8
TRIPBOMB = 9
FREEZE = 10
HANDREMOTE = 11
PISTOL2 = 12
SHOTGUN2 = 13
RPG2 = 14

*/

void RT_P_DisplayWeapon(void)
{
    DukePlayer_t *const  pPlayer     = g_player[screenpeek].ps;

    if (pPlayer == nullptr)
        return;

    const int16_t *const weaponFrame = &pPlayer->kickback_pic;

    int currentWeapon, quickKickFrame;
    int kickWeaponX = 0, kickWeaponY = 0, kickWeaponYOffset = 0;
    int v2;

#ifdef SPLITSCREEN_MOD_HACKS
    g_snum = screenpeek;
#endif

    if (pPlayer->newowner >= 0 || ud.camerasprite >= 0 || pPlayer->over_shoulder_on > 0
        || (unsigned)pPlayer->i >= MAXSPRITES
        || (sprite[pPlayer->i].pal != 1 && sprite[pPlayer->i].extra <= 0))
        return;

    RT_DisablePolymost(1);

    int weaponX       = (160) - 90;
    int weaponY       = klabs(pPlayer->look_ang) / 9;
    int weaponYOffset = 60 - (pPlayer->weapon_pos * pPlayer->weapon_pos);
    int weaponShade   = sprite[pPlayer->i].shade <= 24 ? sprite[pPlayer->i].shade : 24;
    int weaponPal     = RT_P_GetHudPal(pPlayer);

    int32_t weaponBits = 0;
    UNREFERENCED_PARAMETER(weaponBits);

    if (RT_P_DisplayFist(weaponShade) || RT_P_DisplayKnuckles(weaponShade) || RT_P_DisplayTip(weaponShade) || RT_P_DisplayAccess(weaponShade))
        goto enddisplayweapon;

    RT_P_DisplayKnee(weaponShade);

    if (ud.weaponsway)
    {
        weaponX -= (sintable[((pPlayer->weapon_sway>>1)+512)&2047]/(1024+512));
        weaponYOffset -= (sprite[pPlayer->i].xrepeat < 32) ? klabs(sintable[(pPlayer->weapon_sway << 2) & 2047] >> 9)
                                                           : klabs(sintable[(pPlayer->weapon_sway >> 1) & 2047] >> 11);
    }
    else weaponYOffset -= 16;

    weaponX -= 58 + pPlayer->weapon_ang;
    weaponYOffset -= (pPlayer->hard_landing << 3);

    currentWeapon   = (pPlayer->last_weapon >= 0) ? pPlayer->last_weapon : pPlayer->curr_weapon;
    kickWeaponX       = weaponX;
    kickWeaponY       = weaponY;
    kickWeaponYOffset = weaponYOffset;

    if (RT_RedSplitWideWeaponTweaksActive() && (unsigned)currentWeapon < MAX_WEAPONS)
    {
        weaponX += g_redSplitWeaponPerWeaponOffsetX[RedSplit_WeaponTuningID(currentWeapon)];
        weaponY += g_redSplitWeaponPerWeaponOffsetY[RedSplit_WeaponTuningID(currentWeapon)];
    }
    hudweap.gunposy     = weaponYOffset;
    hudweap.lookhoriz   = weaponY;
    hudweap.cur         = currentWeapon;
    hudweap.gunposx     = weaponX;
    hudweap.shade       = weaponShade;
    hudweap.count       = *weaponFrame;
    hudweap.lookhalfang = pPlayer->look_ang >> 1;

    weaponX += currentWeapon != TRIPBOMB_WEAPON ? (pPlayer->weapon_pos * pPlayer->weapon_pos) / 2 : 0;

    quickKickFrame = 14 - pPlayer->quick_kick;

    if (quickKickFrame != 14 && ud.drawweapon == 1)
    {
        int const kickOffsetX = (RT_RedSplitTwoPlayerWeaponTweaksActive() && currentWeapon != KNEE_WEAPON) ? g_redSplitWeaponKickArmedOffsetX : 0;
        int const kickOffsetY = RT_RedSplitQuarterWeaponTweaksActive() ? 15 : 0;
        guniqhudid = 100;

        if (quickKickFrame < 5 || quickKickFrame > 9)
            RT_DrawTileScaled(kickWeaponX + 35 + kickOffsetX - (pPlayer->look_ang >> 1), kickWeaponY + 321 + kickOffsetY - kickWeaponYOffset, KNEE, weaponShade,
                                weaponBits | 4 | DRAWEAP_CENTER, weaponPal);
        else
            RT_DrawTileScaled(kickWeaponX + 115 - 16 + kickOffsetX - (pPlayer->look_ang >> 1), kickWeaponY + 285 + kickOffsetY - kickWeaponYOffset, KNEE + 1,
                                weaponShade, weaponBits | 4 | DRAWEAP_CENTER, weaponPal);
        guniqhudid = 0;
    }

    if (sprite[pPlayer->i].xrepeat < 40)
    {
        static int32_t fistPos;

        if (pPlayer->jetpack_on == 0)
        {
            int const playerXvel = sprite[pPlayer->i].xvel;
            weaponY += 32 - (playerXvel >> 3);
            fistPos += playerXvel >> 3;
        }

        currentWeapon = weaponX;
        weaponX += sintable[(fistPos)&2047] >> 10;
        RT_DrawTileScaled(weaponX + 250 - (pPlayer->look_ang >> 1), weaponY + 258 - (klabs(sintable[(fistPos)&2047] >> 8)),
            FIST, weaponShade, weaponBits, weaponPal);
        weaponX = currentWeapon - (sintable[(fistPos)&2047] >> 10);
        RT_DrawTileScaled(weaponX + 40 - (pPlayer->look_ang >> 1), weaponY + 200 + (klabs(sintable[(fistPos)&2047] >> 8)), FIST,
            weaponShade, weaponBits | 4, weaponPal);
    }
    else
    {
        switch (ud.drawweapon)
        {
            case 1: break;
            case 2:
                if ((unsigned)hudweap.cur < MAX_WEAPONS && hudweap.cur != KNEE_WEAPON)
                    rotatesprite_win(160 << 16, (180 + (pPlayer->weapon_pos * pPlayer->weapon_pos)) << 16, divscale16(ud.statusbarscale, 100), 0,
                                        (hudweap.cur == GROW_WEAPON) ? GROWSPRITEICON : WeaponPickupSprites[hudweap.cur], 0,
                                        0, 2);
            default: goto enddisplayweapon;
        }

        if (currentWeapon == KNEE_WEAPON && *weaponFrame == 0)
            goto enddisplayweapon;

        int const doAnim      = !(sprite[pPlayer->i].pal == 1 || ud.pause_on || g_player[myconnectindex].ps->gm & MODE_MENU);
        int const halfLookAng = pPlayer->look_ang >> 1;

        // 2P Split Vertical: weapons sit closer to the middle of the view, at 1080p: 55 pixels for the
        // pistol and the shotgun, 50 for each of the chainguns, 40 for the grenade launcher and the
        // shrinker, 20 for the pipebomb and the detonator; the rocket launcher instead goes 35 pixels
        // right. A unit is about 4.5 pixels at 1080p in this view. The alternate ammos (Dum Dum
        // pistol, explosive shells, heat-seekers) go with their weapon; the expander has its own case.
        if (RedSplit_HudIsTall())
        {
            float const px = 1.f / 4.54f;

            switch (DYNAMICWEAPONMAP(RedSplit_WeaponTuningID(currentWeapon)))
            {
            case PISTOL_WEAPON__STATIC:
            case SHOTGUN_WEAPON__STATIC:    rt_weaponNudgeX = -55.f * px; break;
            case CHAINGUN_WEAPON__STATIC:   rt_weaponNudgeX = -50.f * px; break;
            case DEVISTATOR_WEAPON__STATIC:
            case GROW_WEAPON__STATIC:
            case SHRINKER_WEAPON__STATIC:   rt_weaponNudgeX = -40.f * px; break;
            case HANDBOMB_WEAPON__STATIC:   rt_weaponNudgeX = -20.f * px; break;
            case HANDREMOTE_WEAPON__STATIC: rt_weaponNudgeX = 20.f * px; break;
            case RPG_WEAPON__STATIC:        rt_weaponNudgeX = 35.f * px; break;
            }
        }

        switch (DYNAMICWEAPONMAP(currentWeapon))
        {
        case KNEE_WEAPON__STATIC:
        {
            int const kickOffsetX = RT_RedSplitTwoPlayerWeaponTweaksActive() ? g_redSplitWeaponKickUnarmedOffsetX : 0;
            int const kickOffsetY = RT_RedSplitQuarterWeaponTweaksActive() ? 15 : 0;
            guniqhudid = currentWeapon;
            if (*weaponFrame < 5 || *weaponFrame > 9)
                RT_DrawTileScaled(weaponX + 260 + kickOffsetX - halfLookAng, weaponY + 321 + kickOffsetY - weaponYOffset, KNEE,
                                    weaponShade, weaponBits, weaponPal);
            else
                RT_DrawTileScaled(weaponX + 200 + kickOffsetX - halfLookAng, weaponY + 285 + kickOffsetY - weaponYOffset, KNEE + 1,
                                    weaponShade, weaponBits, weaponPal);
            guniqhudid = 0;
            break;
        }

        case TRIPBOMB_WEAPON__STATIC:
        {
            weaponX += 8;
            weaponYOffset -= 10;

            if ((*weaponFrame) > 6)
                weaponY += ((*weaponFrame) << 3);
            int const tripTweaks = RT_RedSplitWeaponTweaksActive();
            int const tripQuarterTweaks = RT_RedSplitQuarterWeaponTweaksActive();
            int const tripLeftOffsetX = tripTweaks ? (tripQuarterTweaks ? g_redSplitWeaponTripQuarterLeftOffsetX : g_redSplitWeaponTripLeftOffsetX) : 0;
            int const tripLeftOffsetY = tripTweaks ? (tripQuarterTweaks ? g_redSplitWeaponTripQuarterLeftOffsetY : g_redSplitWeaponTripLeftOffsetY) : 0;
            int const tripRightOffsetX = tripTweaks ? (tripQuarterTweaks ? g_redSplitWeaponTripQuarterRightOffsetX : g_redSplitWeaponTripRightOffsetX) : 0;
            int const tripRightOffsetY = tripTweaks ? (tripQuarterTweaks ? g_redSplitWeaponTripQuarterRightOffsetY : g_redSplitWeaponTripRightOffsetY) : 0;
            int const tripMineScalePercent = tripTweaks ? clamp<int32_t>(tripQuarterTweaks ? g_redSplitWeaponTripQuarterMineScalePercent : g_redSplitWeaponTripMineScalePercent, 20, 180) : 100;
            int const tripMineScale = scale(65536, tripMineScalePercent, 100);
            int const tripGroupX = weaponX + 142 - halfLookAng;
            int const tripGroupY = weaponY + 249 - weaponYOffset;

            if ((*weaponFrame) < 4)
                RT_DrawWeaponTileWithIDGrouped(currentWeapon << 2, weaponX + 142 - halfLookAng,
                                               weaponY + 237 - weaponYOffset, HANDHOLDINGLASER + 3, weaponShade, weaponBits,
                                               weaponPal, tripGroupX, tripGroupY, currentWeapon, tripMineScale);

            RT_DrawWeaponTileWithIDGrouped(currentWeapon, weaponX + 130 + tripLeftOffsetX - halfLookAng,
                                           weaponY + 249 + tripLeftOffsetY - weaponYOffset,
                                           HANDHOLDINGLASER + ((*weaponFrame) >> 2), weaponShade, weaponBits, weaponPal,
                                           tripGroupX, tripGroupY, currentWeapon);

            RT_DrawWeaponTileWithIDGrouped(currentWeapon << 1, weaponX + 152 + tripRightOffsetX - halfLookAng,
                                           weaponY + 249 + tripRightOffsetY - weaponYOffset,
                                           HANDHOLDINGLASER + ((*weaponFrame) >> 2), weaponShade, weaponBits | 4,
                                           weaponPal, tripGroupX, tripGroupY, currentWeapon);
            break;
        }

        case RPG_WEAPON__STATIC:
        case BOAT_WEAPON__STATIC:
        {
            if (*weaponFrame < 8)
            {
                weaponX -= sintable[(1024 + ((*weaponFrame) << 7)) & 2047] >> 10;
                weaponYOffset += sintable[(1024 + ((*weaponFrame) << 7)) & 2047] >> 11;
            }

            if (!(duke3d_globalflags & DUKE3D_NO_WIDESCREEN_PINNING))
                weaponBits |= 512;

            // 2P Split Vertical: the view's right edge pulls the launcher in close to the
            // crosshair; it sits further right (about 165 pixels at 1080p), past the edge, and a
            // little higher (about 9 pixels), in line with the crosshair (36.25 and 2 units).
            if (RedSplit_HudIsTall())
            {
                weaponX += 36;
                weaponYOffset += 2;
                rt_weaponNudgeX += 0.25f;
            }

            int const rpgGroupX = weaponX + 249;
            int const rpgGroupY = (weaponY << 1) + 189 - weaponYOffset;
            int const missileTweaks = RT_RedSplitWeaponTweaksActive();
            int const missileRightOffsetX = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterRightOffsetX : g_redSplitWeaponMissileRightOffsetX) : 0;
            int const missileRightOffsetY = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterRightOffsetY : g_redSplitWeaponMissileRightOffsetY) : 0;
            int const missileRocketOffsetX = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterRocketOffsetX : g_redSplitWeaponMissileRocketOffsetX) : 0;
            int const missileRocketOffsetY = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterRocketOffsetY : g_redSplitWeaponMissileRocketOffsetY) : 0;
            int const missileFlashOffsetX = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterFlashOffsetX : g_redSplitWeaponMissileFlashOffsetX) : 0;
            int const missileFlashOffsetY = missileTweaks ? (RT_RedSplitQuarterWeaponTweaksActive() ? g_redSplitWeaponMissileQuarterFlashOffsetY : g_redSplitWeaponMissileFlashOffsetY) : 0;

            RT_DrawWeaponTileWithIDGrouped(currentWeapon << 2, weaponX + 249 + missileRightOffsetX,
                                           (weaponY << 1) + 190 + missileRightOffsetY - weaponYOffset, RPGGUN+1, weaponShade,
                                           weaponBits, weaponPal, rpgGroupX, rpgGroupY, currentWeapon);

            if (*weaponFrame > 0)
            {
                RT_DrawWeaponTileWithIDGrouped(currentWeapon << 1, weaponX + 249 + missileRocketOffsetX + max(79 - ((*weaponFrame) << 1), 47),
                                               (weaponY << 1) + 189 + missileRocketOffsetY - weaponYOffset + max(0, *weaponFrame * 3 - 60),
                                               (currentWeapon == RPG_WEAPON) ? 3792 : 3789, weaponShade, weaponBits, weaponPal,
                                               rpgGroupX, rpgGroupY, currentWeapon);
            }

            RT_DrawWeaponTileWithIDGrouped(currentWeapon, weaponX + 249, (weaponY << 1) + 189 - weaponYOffset, RPGGUN, weaponShade,
                                           weaponBits, weaponPal, rpgGroupX, rpgGroupY, currentWeapon);

            if (*weaponFrame == 0)
            {
                if (currentWeapon == RPG_WEAPON)
                    RT_DrawWeaponTileWithIDGrouped(currentWeapon << 3, weaponX + 246 + missileFlashOffsetX,
                                                   (weaponY << 1) + 226 + missileFlashOffsetY - weaponYOffset,
                                                   3790, -32, weaponBits, weaponPal, rpgGroupX, rpgGroupY, currentWeapon);
                else
                    RT_DrawWeaponTileWithIDGrouped(currentWeapon << 3, weaponX + 255 + missileFlashOffsetX,
                                                   (weaponY << 1) + 230 + missileFlashOffsetY - weaponYOffset,
                                                   3791, -32, weaponBits, weaponPal, rpgGroupX, rpgGroupY, currentWeapon);
            }
            break;
        }

        case SHOTGUN_WEAPON__STATIC:
        case MOTORCYCLE_WEAPON__STATIC:
            weaponX -= 8;
            if (RT_RedSplitWideWeaponTweaksActive() && RedSplit_WeaponTuningID(currentWeapon) == SHOTGUN_WEAPON)
                weaponYOffset += 15;

            // 2P Split Vertical: about 11 pixels higher (2.5 units), so less of it is cut off below.
            if (RedSplit_HudIsTall() && RedSplit_WeaponTuningID(currentWeapon) == SHOTGUN_WEAPON)
            {
                weaponYOffset += 3;
                rt_weaponNudgeY += 0.5f;
            }

            if (*weaponFrame > 3 && *weaponFrame < 8)
            {
                weaponYOffset -= 15;
                weaponX += 7;
            }

            switch (*weaponFrame)
            {
                case 0:
                case 1:
                case 2:
                case 3:
                case 4:
                case 5:
                case 6:
                case 7:
                case 8:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN, weaponShade, weaponBits, weaponPal);
                    break;
                case 9:
                case 10:
                case 11:
                case 12:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN + 3, weaponShade, weaponBits, weaponPal);
                    break;
                case 13:
                case 14:
                case 15:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN + 4, weaponShade, weaponBits, weaponPal);
                    break;
                case 16:
                case 17:
                case 18:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN + 5, weaponShade, weaponBits, weaponPal);
                    break;
                case 19:
                case 20:
                case 21:
                case 22:
                case 23:
                case 24:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN + 6, weaponShade, weaponBits, weaponPal);
                    break;
                case 25:
                case 26:
                case 27:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                                            SHOTGUN + 5, weaponShade, weaponBits, weaponPal);
                    break;
                case 28:
                case 29:
                case 30:
                    RT_DrawWeaponTileWithID(currentWeapon, weaponX + 305 - halfLookAng, weaponY + 285 - weaponYOffset,
                        SHOTGUN + 4, weaponShade, weaponBits, weaponPal);
                    break;
            }
            break;

        case CHAINGUN_WEAPON__STATIC:
        {
            int const sharedWeaponOffsetX = RT_RedSplitWideWeaponTweaksActive() ? g_redSplitWeaponPerWeaponOffsetX[currentWeapon] : 0;
            int const leftWeaponOffsetX = RT_RedSplitWideWeaponTweaksActive() ? g_redSplitWeaponDualLeftWeaponOffsetX : 0;
            weaponX -= sharedWeaponOffsetX;

            int oWeaponY = weaponYOffset;
            if (*weaponFrame > 0 && (RT_FakeKRand() & 255) < 127)
            {
                weaponYOffset -= klabs(sintable[(*weaponFrame)<<7]>>12);

                if (doAnim)
                    weaponX += (RT_FakeKRand()&3);

                float siz = ((RT_FakeKRand() & 255) * (1.f/256.f) + 0.7);

                RT_DrawWeaponFlash(weaponX + sharedWeaponOffsetX + 215 - halfLookAng, weaponY + 205 - weaponYOffset, 0xf4f, siz, siz, 0, 12, currentWeapon);
            }

            RT_DrawWeaponTileWithID(currentWeapon, weaponX + sharedWeaponOffsetX + 235 - (pPlayer->look_ang >> 1), weaponY + 265 - weaponYOffset,
                                    CHAINGUN, weaponShade, weaponBits, weaponPal);

            weaponYOffset = oWeaponY;
            rt_weaponNudgeX = -rt_weaponNudgeX;  // the left gun goes the other way

            if (*weaponFrame > 0 && (RT_FakeKRand() & 255) < 127)
            {
                weaponYOffset -= klabs(sintable[(((*weaponFrame)<<7)+512)&2047]>>12);

                if (doAnim)
                    weaponX -= (RT_FakeKRand()&3);

                float siz = ((RT_FakeKRand() & 255) * (1.f/256.f) + 0.7);

                RT_DrawWeaponFlash(-weaponX + sharedWeaponOffsetX + leftWeaponOffsetX + 105 - halfLookAng, weaponY + 205 - weaponYOffset, 0xf4f, siz, siz, 4, 12, currentWeapon);
            }
            RT_DrawWeaponTileWithID(currentWeapon<<1, -weaponX + sharedWeaponOffsetX + leftWeaponOffsetX + 85 - (pPlayer->look_ang >> 1), weaponY + 265 - weaponYOffset,
                                    CHAINGUN, weaponShade, weaponBits|4, weaponPal);
            break;
        }

        case PISTOL_WEAPON__STATIC:
        case BOWLINGBALL_WEAPON__STATIC:
            if ((*weaponFrame) < 5)
            {
                static uint8_t pistolFrames[] = { 0, 1, 1 };
                int pistolOffset = 165+weaponX;

                if ((*weaponFrame) == 2)
                    pistolOffset += 6;
                
                if (pistolFrames[*weaponFrame > 2 ? 0 : *weaponFrame])
                {
                    float siz = ((RT_FakeKRand() & 127) * (1.f/256.f) + 0.75);

                    RT_DrawWeaponFlash(pistolOffset + 30 - halfLookAng, weaponY + 205 - weaponYOffset, 0xf4f, siz, siz, 0, 1, currentWeapon);
                }

                RT_DrawWeaponTileWithID(currentWeapon, (pistolOffset - (pPlayer->look_ang >> 1))+115, (weaponY + 285 - weaponYOffset),
                                        FIRSTGUN + pistolFrames[*weaponFrame > 2 ? 0 : *weaponFrame], weaponShade, 0,
                                        weaponPal);

                break;
            }

            //if (!(duke3d_globalflags & DUKE3D_NO_WIDESCREEN_PINNING) && DUKE)
            //    weaponBits |= 512;

            if ((*weaponFrame) < 10)
                RT_DrawWeaponTileWithID(currentWeapon, 309 - (pPlayer->look_ang >> 1), weaponY + 291 - weaponYOffset, FIRSTGUN + 4,
                                        weaponShade, weaponBits, weaponPal);
            else if ((*weaponFrame) < 15)
            {
                RT_DrawWeaponTileWithID(currentWeapon << 1, 284 - ((*weaponFrame) << 3) - (pPlayer->look_ang >> 1),
                                        weaponY + 100 - weaponYOffset + ((*weaponFrame) << 4), FIRSTGUN + 6, weaponShade,
                                        weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon, 298 - (pPlayer->look_ang >> 1), weaponY + 284 - weaponYOffset, FIRSTGUN + 5,
                                        weaponShade, weaponBits, weaponPal);
            }
            else if ((*weaponFrame) < 20)
            {
                RT_DrawWeaponTileWithID(currentWeapon << 2, 154 + ((*weaponFrame) << 1) - (pPlayer->look_ang >> 1),
                                        weaponY + 420 - weaponYOffset - ((*weaponFrame) << 3), FIRSTGUN + 8, weaponShade,
                                        weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon << 1, 174 + ((*weaponFrame) << 1) - (pPlayer->look_ang >> 1),
                                        weaponY + 400 - weaponYOffset - ((*weaponFrame) << 3), FIRSTGUN + 6, weaponShade,
                                        weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon, 298 - (pPlayer->look_ang >> 1), weaponY + 284 - weaponYOffset, FIRSTGUN + 5,
                                        weaponShade, weaponBits, weaponPal);
            }

            else if ((*weaponFrame) < 23)
            {
                RT_DrawWeaponTileWithID(currentWeapon << 2, 184 - (pPlayer->look_ang >> 1), weaponY + 245 - weaponYOffset,
                                        FIRSTGUN + 8, weaponShade, weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon, 298 - (pPlayer->look_ang >> 1), weaponY + 284 - weaponYOffset, FIRSTGUN + 5,
                                        weaponShade, weaponBits, weaponPal);
            }
            else if ((*weaponFrame) < 25)
            {
                RT_DrawWeaponTileWithID(currentWeapon << 2, 204 - (pPlayer->look_ang >> 1), weaponY + 245 - weaponYOffset,
                                        FIRSTGUN + 8, weaponShade, weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon, 298 - (pPlayer->look_ang >> 1), weaponY + 284 - weaponYOffset, FIRSTGUN + 5,
                                        weaponShade, weaponBits, weaponPal);
            }
            else if ((*weaponFrame) < 27)
            {
                RT_DrawWeaponTileWithID(currentWeapon << 2, 204 - (pPlayer->look_ang >> 1), weaponY + 265 - weaponYOffset,
                                        FIRSTGUN + 8, weaponShade, weaponBits, weaponPal);
                RT_DrawWeaponTileWithID(currentWeapon, 308 - (pPlayer->look_ang >> 1), weaponY + 299 - weaponYOffset, FIRSTGUN + 5,
                                        weaponShade, weaponBits, weaponPal);
            }

            break;

        case HANDBOMB_WEAPON__STATIC:
            {
                static uint8_t pipebombFrames [] = { 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2 };

                if (*weaponFrame >= ARRAY_SIZE(pipebombFrames))
                    break;

                if (*weaponFrame)
                {
                    if (*weaponFrame < 7)       weaponYOffset -= 10 * (*weaponFrame);  // D
                    else if (*weaponFrame < 12) weaponYOffset += 20 * ((*weaponFrame) - 10);  // U
                    else if (*weaponFrame < 20) weaponYOffset -= 9  * ((*weaponFrame) - 14);  // D

                    weaponYOffset -= 10;
                    weaponYOffset -= *weaponFrame << 1;
                }

                RT_DrawWeaponTileWithID(currentWeapon, weaponX + 190 - halfLookAng, weaponY + 240 - weaponYOffset,
                                        HANDTHROW + pipebombFrames[(*weaponFrame)], weaponShade, weaponBits, weaponPal);
            }
            break;

        case HANDREMOTE_WEAPON__STATIC:
            {
                static uint8_t remoteFrames[] = { 0, 0, 2, 2, 2, 2, 2, 2, 0, 0, 0 };

                if (*weaponFrame >= ARRAY_SIZE(remoteFrames))
                    break;

                weaponX = -48;
                RT_DrawWeaponTileWithID(currentWeapon, weaponX + 150 - halfLookAng, weaponY + 258 - weaponYOffset,
                                        HANDREMOTE + remoteFrames[(*weaponFrame)], weaponShade, weaponBits, weaponPal);
            }
            break;

        case DEVISTATOR_WEAPON__STATIC:
            
            if (*weaponFrame > 3 && *weaponFrame < 8)
            {
                weaponX -= sintable[(1024 + ((*weaponFrame) << 7)) & 2047] >> 10;
                weaponYOffset += sintable[(1024 + ((*weaponFrame) << 7)) & 2047] >> 10;
            }
            if (*weaponFrame > 3 && *weaponFrame < 12)
                RT_DrawWeaponTileWithID(currentWeapon, weaponX + 310 - halfLookAng, weaponY + 278 - weaponYOffset,
                                        3638+((*weaponFrame)-2)/2, weaponShade, weaponBits, weaponPal);
            else
                RT_DrawWeaponTileWithID(currentWeapon, weaponX + 310 - halfLookAng, weaponY + 273 - weaponYOffset,
                                        3638, weaponShade, weaponBits, weaponPal);
            break;

        case FREEZE_WEAPON__STATIC:
            //if (!(duke3d_globalflags & DUKE3D_NO_WIDESCREEN_PINNING) && DUKE)
            //    weaponBits |= 512;

            // 2P Split Vertical: the plasma cannon about 5 pixels higher (1 unit), so less of it is cut
            // off below.
            if (RedSplit_HudIsTall())
                weaponYOffset += 1;

            if ((*weaponFrame) > 0)
            {
                if (doAnim)
                {
                    weaponX += RT_FakeKRand() & 3;
                    weaponY += RT_FakeKRand() & 3;
                }

                float siz = min(pPlayer->hbomb_hold_delay / 33.f, 1.f);
                float sizx = ((RT_FakeKRand() & 255) * (1.f/256.f) + 1.5f) * siz;
                float sizy = ((RT_FakeKRand() & 255) * (1.f/256.f) + 1.5f) * siz;

                RT_DrawWeaponFlash(weaponX + 175 - halfLookAng, weaponY + 215 - weaponYOffset, 0xf01, sizx, sizy, RT_FakeKRand()&255, 4, currentWeapon);
            }
            RT_DrawWeaponTileWithID(currentWeapon, weaponX + 155 - (pPlayer->look_ang >> 1), weaponY + 290 - weaponYOffset,
                                    FREEZE, weaponShade, weaponBits, weaponPal);
            break;

        case GROW_WEAPON__STATIC:
        case SHRINKER_WEAPON__STATIC:
        {
            weaponX += 28;
            weaponY += 18;

            if ((*weaponFrame) > 0 && doAnim)
            {
                weaponX += RT_FakeKRand() & 3;
                weaponYOffset += (RT_FakeKRand() & 3);
            }
            int const alienGroupX = weaponX + 206 - halfLookAng;
            int const alienGroupY = weaponY + 227 - weaponYOffset;
            int const alienGlowTweaks = RT_RedSplitWideWeaponTweaksActive();
            int const alienGlowOffsetX = (alienGlowTweaks && (unsigned)currentWeapon < MAX_WEAPONS) ? g_redSplitWeaponAlienGlowOffsetX[currentWeapon] : 0;
            int const alienGlowOffsetY = alienGlowTweaks ? g_redSplitWeaponAlienGlowOffsetY : 0;
            int const alienGlowSmall1OffsetX = alienGlowTweaks ? g_redSplitWeaponAlienGlowSmall1OffsetX : 0;
            int const alienGlowSmall1OffsetY = alienGlowTweaks ? g_redSplitWeaponAlienGlowSmall1OffsetY : 0;
            int const alienGlowSmall2OffsetX = alienGlowTweaks ? g_redSplitWeaponAlienGlowSmall2OffsetX : 0;
            int const alienGlowSmall2OffsetY = alienGlowTweaks ? g_redSplitWeaponAlienGlowSmall2OffsetY : 0;
            int const alienGlowSpreadPercent = alienGlowTweaks ? clamp<int32_t>(g_redSplitWeaponAlienGlowSpreadPercent, 25, 250) : 100;
            int const alienGlowBigBaseX = 171;
            int const alienGlowBigBaseY = 203;
            int const alienGlowSmall1BaseX = alienGlowBigBaseX + scale(149 - alienGlowBigBaseX, alienGlowSpreadPercent, 100);
            int const alienGlowSmall1BaseY = alienGlowBigBaseY + scale(214 - alienGlowBigBaseY, alienGlowSpreadPercent, 100);
            int const alienGlowSmall2BaseX = alienGlowBigBaseX + scale(155 - alienGlowBigBaseX, alienGlowSpreadPercent, 100);
            int const alienGlowSmall2BaseY = alienGlowBigBaseY + scale(221 - alienGlowBigBaseY, alienGlowSpreadPercent, 100);

            RT_DrawWeaponTileWithIDGrouped(currentWeapon, alienGroupX, alienGroupY,
                                           SHRINKER, weaponShade, weaponBits, weaponPal, alienGroupX, alienGroupY, currentWeapon);
            RT_DrawWeaponTileWithIDGrouped(currentWeapon << 2,
                                           weaponX + alienGlowSmall1BaseX + alienGlowOffsetX + alienGlowSmall1OffsetX - halfLookAng,
                                           weaponY + alienGlowSmall1BaseY + alienGlowOffsetY + alienGlowSmall1OffsetY - weaponYOffset,
                                           3884, pPlayer->ammo_amount[GROW_WEAPON] > 0 ? -32 : weaponShade + 12, weaponBits, 2,
                                           alienGroupX, alienGroupY, currentWeapon);
            RT_DrawWeaponTileWithIDGrouped(currentWeapon << 3,
                                           weaponX + alienGlowSmall2BaseX + alienGlowOffsetX + alienGlowSmall2OffsetX - halfLookAng,
                                           weaponY + alienGlowSmall2BaseY + alienGlowOffsetY + alienGlowSmall2OffsetY - weaponYOffset,
                                           3886, pPlayer->ammo_amount[SHRINKER_WEAPON] > 0 ? -32 : weaponShade + 12, weaponBits, 6,
                                           alienGroupX, alienGroupY, currentWeapon);
            RT_DrawWeaponTileWithIDGrouped(currentWeapon << 1,
                                           weaponX + alienGlowBigBaseX + alienGlowOffsetX - halfLookAng,
                                           weaponY + alienGlowBigBaseY + alienGlowOffsetY - weaponYOffset,
                                           3885, (*weaponFrame) > 0 ? -32 : -(sintable[pPlayer->random_club_frame & 2047] >> 10), weaponBits,
                                           currentWeapon == GROW_WEAPON ? 2 : 6, alienGroupX, alienGroupY, currentWeapon);
            break;
        }
        }
    }

enddisplayweapon:
    rt_weaponNudgeX = rt_weaponNudgeY = 0.f;
    RT_P_DisplaySpit();

    RT_EnablePolymost();
}

static int lastvisinc;

// DN64: a weapon or ammo change was asked for during a shot (P_CheckWeapon makes it when the weapon
// is free) or is being picked on the weapon wheel.
static bool RT_WeaponChangePending(DukePlayer_t const *pPlayer)
{
    return (pPlayer->wantweaponfire >= 0 && pPlayer->wantweaponfire != pPlayer->curr_weapon)
        || (pPlayer->dn64_376 > 0 && pPlayer->dn64_372 != pPlayer->curr_weapon);
}

void RT_P_ProcessWeapon(int playerNum)
{
    DukePlayer_t *const pPlayer      = g_player[playerNum].ps;
    int16_t *const      weaponFrame  = &pPlayer->kickback_pic;
    int const           playerShrunk = (sprite[pPlayer->i].yrepeat < 32);
    uint32_t            playerBits   = g_player[playerNum].inputBits->bits;
    int const           sectorLotag  = sector[pPlayer->cursectnum].lotag;

    if (pPlayer->curr_weapon == SHRINKER_WEAPON || pPlayer->curr_weapon == GROW_WEAPON)
        pPlayer->random_club_frame += 64; // Glowing

    // DN64: while a change is pending, fire counts as let go: the shot in progress ends its cycle as on
    // release (a held pipebomb is thrown; a plasma charge is dropped, below) and no new shot starts.
    if (RT_WeaponChangePending(pPlayer))
        playerBits &= ~BIT(SK_FIRE);

    if (pPlayer->rapid_fire_hold == 1)
    {
        if (TEST_SYNC_KEY(playerBits, SK_FIRE))
            return;
        pPlayer->rapid_fire_hold = 0;
    }

    if (playerShrunk || pPlayer->tipincs || pPlayer->access_incs)
        playerBits &= ~BIT(SK_FIRE);
    else if (playerShrunk == 0 && (playerBits & (1 << 2)) && (*weaponFrame) == 0 && pPlayer->fist_incs == 0 &&
             pPlayer->last_weapon == -1 && (pPlayer->weapon_pos == 0 || pPlayer->holster_weapon == 1))
    {
        pPlayer->crack_time = 777 + (RT_KRand2()&255);

        if (pPlayer->holster_weapon == 1)
        {
            if (pPlayer->last_pissed_time <= (GAMETICSPERSEC * 218) && pPlayer->weapon_pos == WEAPON_POS_LOWER)
            {
                pPlayer->holster_weapon = 0;
                pPlayer->weapon_pos     = WEAPON_POS_RAISE;
                P_DoQuote(QUOTE_WEAPON_RAISED, pPlayer);
            }
        }
        else
        {
            switch (DYNAMICWEAPONMAP(pPlayer->curr_weapon))
            {
                case HANDBOMB_WEAPON__STATIC:
                    pPlayer->hbomb_hold_delay = 0;
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0)
                        (*weaponFrame) = 1;
                    break;

                case HANDREMOTE_WEAPON__STATIC:
                    pPlayer->hbomb_hold_delay = 0;
                    (*weaponFrame)            = 1;
                    break;

                case PISTOL_WEAPON__STATIC:
                case BOWLINGBALL_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0)
                    {
                        pPlayer->ammo_amount[pPlayer->curr_weapon]--;
                        (*weaponFrame) = 1;
                    }
                    break;

                case SHOTGUN_WEAPON__STATIC:
                case MOTORCYCLE_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0 && pPlayer->random_club_frame == 0)
                        (*weaponFrame) = 1;
                    break;

                case TRIPBOMB_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0)
                    {
                        hitdata_t hitData;

                        hitscan((const vec3_t *)pPlayer, pPlayer->cursectnum, sintable[(fix16_to_int(pPlayer->q16ang) + 512) & 2047],
                                sintable[fix16_to_int(pPlayer->q16ang) & 2047], fix16_to_int(F16(100) - pPlayer->q16horiz - pPlayer->q16horizoff) * 32, &hitData,
                                CLIPMASK1);

                        if ((hitData.sect < 0 || hitData.sprite >= 0) ||
                            (hitData.wall >= 0 && sector[hitData.sect].lotag > 2))
                            break;

                        if (hitData.wall >= 0 && wall[hitData.wall].overpicnum >= 0)
                            if (wall[hitData.wall].overpicnum == BIGFORCE)
                                break;

                        int spriteNum = headspritesect[hitData.sect];
                        while (spriteNum >= 0)
                        {
                            if (sprite[spriteNum].picnum == TRIPBOMB && klabs(sprite[spriteNum].z - hitData.z) < ZOFFSET4 &&
                                ((sprite[spriteNum].x - hitData.x) * (sprite[spriteNum].x - hitData.x) +
                                    (sprite[spriteNum].y - hitData.y) * (sprite[spriteNum].y - hitData.y)) < (290 * 290))
                                break;
                            spriteNum = nextspritesect[spriteNum];
                        }

                        // ST_2_UNDERWATER
                        if (spriteNum == -1 && hitData.wall >= 0 && (wall[hitData.wall].cstat & 16) == 0)
                            if ((wall[hitData.wall].nextsector >= 0 && sector[wall[hitData.wall].nextsector].lotag <= 2) ||
                                (wall[hitData.wall].nextsector == -1 && sector[hitData.sect].lotag <= 2))
                                if (((hitData.x - pPlayer->pos.x) * (hitData.x - pPlayer->pos.x) +
                                        (hitData.y - pPlayer->pos.y) * (hitData.y - pPlayer->pos.y)) < (290 * 290))
                                {
                                    pPlayer->pos.z = pPlayer->opos.z;
                                    pPlayer->vel.z = 0;
                                    (*weaponFrame) = 1;
                                }
                    }
                    break;

                case SHRINKER_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[SHRINKER_WEAPON] > 0)
                    {
                        (*weaponFrame) = 1;
                        A_PlaySound(9, pPlayer->i);
                    }
                    break;

                case GROW_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[GROW_WEAPON] > 0)
                    {
                        (*weaponFrame) = 1;
                        P_StopWeaponChargeSounds(pPlayer, GROW_WEAPON);
                        A_PlaySound(253, pPlayer->i);
                    }
                    break;

                case FREEZE_WEAPON__STATIC:
                    pPlayer->hbomb_hold_delay = 0;
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0)
                        (*weaponFrame) = 1;
                    break;

                case CHAINGUN_WEAPON__STATIC:
                case DEVISTATOR_WEAPON__STATIC:
                case RPG_WEAPON__STATIC:
                case BOAT_WEAPON__STATIC:
                    if (pPlayer->ammo_amount[pPlayer->curr_weapon] > 0)
                        (*weaponFrame) = 1;
                    break;

                case KNEE_WEAPON__STATIC:
                    if (pPlayer->quick_kick == 0)
                        (*weaponFrame) = 1;
                    break;
            }
        }
    }
    else if (*weaponFrame)
    {
        int spriteNum;
        switch (DYNAMICWEAPONMAP(pPlayer->curr_weapon))
        {
        case HANDBOMB_WEAPON__STATIC:
            if ((*weaponFrame) == 6 && TEST_SYNC_KEY(playerBits, SK_FIRE))
            {
                pPlayer->rapid_fire_hold = 1;
                break;
            }

            if (++(*weaponFrame) == 12)
            {
                pPlayer->ammo_amount[pPlayer->curr_weapon]--;

                //if (numplayers < 2 || g_netServer)
                {
                    int pipeBombFwdVel;

                    if (pPlayer->on_ground && TEST_SYNC_KEY(playerBits, SK_CROUCH))
                        pipeBombFwdVel = 15;
                    else
                        pipeBombFwdVel = 140;

                    pipeBombFwdVel += pPlayer->hbomb_hold_delay << 5;

                    if (pPlayer->cursectnum >= 0 && sector[pPlayer->cursectnum].lotag == ST_2_UNDERWATER)
                        pipeBombFwdVel /= 2;

                    rt_viewhorizang = RT_GetAngle(fix16_to_int(pPlayer->q16horiz + pPlayer->q16horizoff - F16(100)), 128.f) * (-180.f/fPI);

                    float velX = cosf(rt_viewhorizang * fPI / 180.f);
                    float velZ = sinf(rt_viewhorizang * fPI / 180.f);

                    int pipeSpriteNum = A_InsertSprite(pPlayer->cursectnum,
                                        pPlayer->pos.x+(sintable[(fix16_to_int(pPlayer->q16ang)+512)&2047]>>6),
                                        pPlayer->pos.y+(sintable[fix16_to_int(pPlayer->q16ang)&2047]>>6),
                                        pPlayer->pos.z,HEAVYHBOMB,-16,9,9,
                                        fix16_to_int(pPlayer->q16ang),int(pipeBombFwdVel*velX),int(pipeBombFwdVel*velZ)<<4,pPlayer->i,1);

                    if (pPlayer->on_ground && TEST_SYNC_KEY(playerBits, SK_CROUCH))
                    {
                        sprite[pipeSpriteNum].yvel = 3;
                        sprite[pipeSpriteNum].z += ZOFFSET3;
                    }

                    if (A_GetHitscanRange(pPlayer->i) < 512)
                    {
                        sprite[pipeSpriteNum].ang += 1024;
                        sprite[pipeSpriteNum].zvel /= 3;
                        sprite[pipeSpriteNum].xvel /= 3;
                    }
                }

                pPlayer->hbomb_on = 1;
            }
            else if ((*weaponFrame) < 12 && TEST_SYNC_KEY(playerBits, SK_FIRE))
                pPlayer->hbomb_hold_delay++;
            else if ((*weaponFrame) > 19)
            {
                // A change asked for during the throw comes out instead of the detonator.
                bool const changePending = RT_WeaponChangePending(pPlayer);
                (*weaponFrame) = 0;
                pPlayer->weapon_pos = WEAPON_POS_RAISE;
                pPlayer->curr_weapon = HANDREMOTE_WEAPON;
                if (!changePending)
                {
                    pPlayer->wantweaponfire = HANDREMOTE_WEAPON;
                    pPlayer->dn64_372 = HANDREMOTE_WEAPON;
                }
                pPlayer->last_weapon = -1;
            }
            break;

        case HANDREMOTE_WEAPON__STATIC:
            if (++(*weaponFrame) == 2)
            {
                pPlayer->hbomb_on = 0;
            }

            if ((*weaponFrame) == 10)
            {
                (*weaponFrame) = 0;
                if (RT_WeaponChangePending(pPlayer))
                    ;  // P_HandleKeys brings out the weapon asked for, not another pipebomb
                else if (pPlayer->ammo_amount[HANDBOMB_WEAPON] > 0)
                {
                    pPlayer->curr_weapon = HANDBOMB_WEAPON;
                    pPlayer->wantweaponfire = HANDBOMB_WEAPON;
                    pPlayer->dn64_372 = HANDBOMB_WEAPON;
                    pPlayer->last_weapon = -1;
                    pPlayer->weapon_pos = WEAPON_POS_RAISE;
                }
                else
                {
                    P_CheckWeapon(pPlayer);
                }
            }
            break;

        case PISTOL_WEAPON__STATIC:
        case BOWLINGBALL_WEAPON__STATIC:
            if ((*weaponFrame) == 1)
            {
                A_Shoot(pPlayer->i, pPlayer->curr_weapon == BOWLINGBALL_WEAPON ? DN64TILE2598 : SHOTSPARK1);
                A_PlaySound(2, pPlayer->i);
                lastvisinc = (int32_t) totalclock+32;
                pPlayer->visibility = 0;
                pPlayer->dn64_370 = 2;
            }
            else if ((*weaponFrame) == 2 && numplayers == 1)
            {
                A_Spawn(pPlayer->i, SHELL);
            }

            if (++(*weaponFrame) >= 5)
            {
                if (pPlayer->ammo_amount[pPlayer->curr_weapon] <= 0 || (pPlayer->ammo_amount[pPlayer->curr_weapon]%12))
                {
                    (*weaponFrame) = 0;
                    P_CheckWeapon(pPlayer);
                }
                else
                {
                    switch ((*weaponFrame))
                    {
                    case 5:
                        A_PlaySound(3, pPlayer->i);
                        break;
                    case 8:
                        A_PlaySound(4, pPlayer->i);
                        break;
                    }
                }
            }

            if ((*weaponFrame) == 27)
            {
                (*weaponFrame) = 0;
                P_CheckWeapon(pPlayer);
            }
            break;

        case SHOTGUN_WEAPON__STATIC:
        case MOTORCYCLE_WEAPON__STATIC:
            if (++(*weaponFrame) == 4)
            {
                if (pPlayer->curr_weapon == MOTORCYCLE_WEAPON)
                    A_Shoot(pPlayer->i, DN64TILE2599);
                else
                {
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                    A_Shoot(pPlayer->i, DN64TILE2596);
                }
                pPlayer->ammo_amount[pPlayer->curr_weapon]--;
                pPlayer->dn64_370 = 8;

                A_PlaySound(80, pPlayer->i);

                lastvisinc = (int32_t) totalclock + 32;
                pPlayer->visibility = 0;
            }

            switch ((*weaponFrame))
            {
            case 15:
                A_PlaySound(131, pPlayer->i);
                break;
            case 17:
            case 20:
                pPlayer->kickback_pic++;
                break;
            case 24:
                if (numplayers == 1)
                {
                    spriteNum = A_Spawn(pPlayer->i, SHOTGUNSHELL);
                    sprite[spriteNum].zvel -= 64;
                    sprite[spriteNum].ang += 1024;
                    A_SetSprite(spriteNum, CLIPMASK0);
                    sprite[spriteNum].ang += 1024;
                }
                pPlayer->kickback_pic++;
                break;
            case 31:
                (*weaponFrame) = 0;
                P_CheckWeapon(pPlayer);
                return;
            }
            break;

        case CHAINGUN_WEAPON__STATIC:
            if (++(*weaponFrame) <= 12)
            {
                if (((*weaponFrame) % 3) == 0)
                {
                    pPlayer->ammo_amount[CHAINGUN_WEAPON] -= 2;


                    if (numplayers == 1)
                    {
                        int v6 = fix16_to_int(pPlayer->q16horiz + pPlayer->q16horizoff - F16(100));
                        if (v6 > 0)
                            v6 = v6/4;
                        else
                            v6 = -(v6/2);

                        v6 += 140;
                        
                        spriteNum = A_Spawn(pPlayer->i, SHELL);
                        
                        sprite[spriteNum].ang = (sprite[pPlayer->i].ang + v6) & 2047;
                        sprite[spriteNum].x = sprite[pPlayer->i].x + (sintable[(sprite[spriteNum].ang+512)&2047]>>7);
                        sprite[spriteNum].y = sprite[pPlayer->i].y + (sintable[sprite[spriteNum].ang]>>7);
                        sprite[spriteNum].ang = (sprite[pPlayer->i].ang + 512) & 2047;
                        sprite[spriteNum].zvel -= 160;
                        sprite[spriteNum].xvel = 4;
                        sprite[spriteNum].z = pPlayer->pyoff + pPlayer->pos.z + (3 << 8) - fix16_to_int(pPlayer->q16horiz + pPlayer->q16horizoff - F16(100)) * 14;
                        A_SetSprite(spriteNum, CLIPMASK0);
                        
                        spriteNum = A_Spawn(pPlayer->i, SHELL);
                        
                        sprite[spriteNum].ang = (sprite[pPlayer->i].ang - v6) & 2047;
                        sprite[spriteNum].x = sprite[pPlayer->i].x + (sintable[(sprite[spriteNum].ang+512)&2047]>>7);
                        sprite[spriteNum].y = sprite[pPlayer->i].y + (sintable[sprite[spriteNum].ang]>>7);
                        sprite[spriteNum].ang = (sprite[pPlayer->i].ang - 512) & 2047;
                        sprite[spriteNum].zvel -= 160;
                        sprite[spriteNum].xvel = 4;
                        sprite[spriteNum].z = pPlayer->pyoff + pPlayer->pos.z + (3 << 8) - fix16_to_int(pPlayer->q16horiz + pPlayer->q16horizoff - F16(100)) * 14;
                        A_SetSprite(spriteNum, CLIPMASK0);
                    }

                    A_PlaySound(268, pPlayer->i);
                    fix16_t const q16ang = pPlayer->q16ang;
                    pPlayer->q16ang = (q16ang - F16(32)) & 0x7FFFFFF;
                    A_Shoot(pPlayer->i, CHAINGUN);
                    pPlayer->q16ang = (q16ang + F16(32)) & 0x7FFFFFF;
                    A_Shoot(pPlayer->i, CHAINGUN);
                    pPlayer->q16ang = q16ang;
                    pPlayer->dn64_370 = (RT_KRand2()&3);
                    lastvisinc = (int32_t) totalclock + 32;
                    pPlayer->visibility = 0;
                    P_CheckWeapon(pPlayer);

                    if (!TEST_SYNC_KEY(playerBits, SK_FIRE))
                    {
                        (*weaponFrame) = 0;
                        break;
                    }
                }
            }
            else if ((*weaponFrame) > 10)
            {
                if (TEST_SYNC_KEY(playerBits, SK_FIRE))
                {
                    (*weaponFrame) = 1;
                }
                else
                {
                    (*weaponFrame) = 0;
                }
            }

            break;

        case GROW_WEAPON__STATIC:
            if ((*weaponFrame) > 3)
            {
                (*weaponFrame) = 0;
                if (screenpeek == playerNum)
                {
                    pus = 1;
                }

                pPlayer->ammo_amount[GROW_WEAPON]--;

                A_Shoot(pPlayer->i, GROWSPARK);
                // Sound 253 is a one-shot DN64 sample. Stopping it here cuts off the red alien weapon
                // almost immediately; weapon changes still stop it through P_CheckWeapon/P_AddWeapon.

                pPlayer->dn64_370 = (RT_KRand2()&1) * 2 - 1;
                pPlayer->visibility = 0;
                lastvisinc = (int32_t) totalclock + 32;
                P_CheckWeapon(pPlayer);
            }
            else
            {
                (*weaponFrame)++;
            }
            break;

        case SHRINKER_WEAPON__STATIC:
            if ((*weaponFrame) > 10)
            {
                (*weaponFrame) = 0;

                pPlayer->ammo_amount[SHRINKER_WEAPON]--;

                A_Shoot(pPlayer->i, SHRINKER);

                pPlayer->visibility = 0;
                lastvisinc = (int32_t) totalclock + 32;
                P_CheckWeapon(pPlayer);
            }
            else
            {
                (*weaponFrame)++;
                pPlayer->dn64_370 = (RT_KRand2()&1) * 2 - 1;
                if ((RT_KRand2()&31) < 10)
                    sprite[pPlayer->i].shade = -96;
            }
            break;

        case DEVISTATOR_WEAPON__STATIC:
            if ((*weaponFrame) > 0)
            {
                (*weaponFrame)++;
                if ((*weaponFrame) == 4)
                {
                    A_Shoot(pPlayer->i, DN64TILE3634);
                    pPlayer->dn64_370 = 16;
                    pPlayer->ammo_amount[pPlayer->curr_weapon]--;
                    P_CheckWeapon(pPlayer);
                    A_PlaySound(267, pPlayer->i);
                }
                if ((*weaponFrame) == 20)
                {
                    (*weaponFrame) = 0;
                }
            }
            break;

        case FREEZE_WEAPON__STATIC:
            // A weapon change while fire is held takes the charge back: no shot, no ammo spent. A shot
            // already let go still goes off (fire is masked in playerBits by now, so read the input).
            if (RT_WeaponChangePending(pPlayer) && TEST_SYNC_KEY(g_player[playerNum].inputBits->bits, SK_FIRE))
            {
                P_StopWeaponChargeSounds(pPlayer, FREEZE_WEAPON);
                (*weaponFrame) = 0;
                break;
            }
            (*weaponFrame)++;
            if (TEST_SYNC_KEY(playerBits, SK_FIRE))
            {
                int shake = pPlayer->hbomb_hold_delay / 8;
                if (shake)
                    pPlayer->dn64_370 = (RT_KRand2() % shake) - shake / 2;
                else
                    pPlayer->dn64_370 = 0;
                int v6 = pPlayer->ammo_amount[FREEZE_WEAPON] * 3;
                if (v6 > 99)
                    v6 = 99;
                if (pPlayer->hbomb_hold_delay < v6)
                    pPlayer->hbomb_hold_delay++;
                if ((RT_KRand2()&31) < 10)
                    sprite[pPlayer->i].shade = -96;

                // dn_388 only says the charge sound was started; it is stopped by sound and owner,
                // never by a voice handle that may belong to another sound by then. A start that
                // failed is tried again on the next tic.
                if (!pPlayer->dn_388)
                    pPlayer->dn_388 = A_PlaySound(265, pPlayer->i) > FX_Ok;
            }
            else if (*weaponFrame > 3)
            {
                int dmg = pPlayer->hbomb_hold_delay / 3;
                if (dmg < 1)
                    dmg = 1;
                pPlayer->ammo_amount[FREEZE_WEAPON] -= dmg;
                if (pPlayer->ammo_amount[FREEZE_WEAPON] < 0)
                    pPlayer->ammo_amount[FREEZE_WEAPON] = 0;
                pPlayer->visibility = 0;
                lastvisinc = (int32_t) totalclock;
                A_Shoot(pPlayer->i, DN64TILE3841);
                S_StopEnvSound(265, pPlayer->i);
                pPlayer->dn_388 = 0;
                if (pPlayer->hbomb_hold_delay < 66)
                    A_PlaySound(264, pPlayer->i);
                else
                    A_PlaySound(266, pPlayer->i);
                P_CheckWeapon(pPlayer);
                (*weaponFrame) = 0;
            }
            break;

        case TRIPBOMB_WEAPON__STATIC:
            if ((*weaponFrame) < 4)
            {
                pPlayer->pos.z = pPlayer->opos.z;
                pPlayer->vel.z = 0;
                if ((*weaponFrame) == 3)
                {
                    A_Shoot(pPlayer->i, HANDHOLDINGLASER);
                }
            }
            if ((*weaponFrame) == 16)
            {
                (*weaponFrame) = 0;
                P_CheckWeapon(pPlayer);
                pPlayer->weapon_pos = WEAPON_POS_LOWER;
            }
            else
            {
                (*weaponFrame)++;
            }
            break;

        case KNEE_WEAPON__STATIC:
            if (++(*weaponFrame) == 7)
            {
                A_Shoot(pPlayer->i, KNEE);
            }
            else if ((*weaponFrame) == 14)
            {
                if (TEST_SYNC_KEY(playerBits, SK_FIRE))
                {
                    (*weaponFrame) = 1+(RT_KRand2()&3);
                }
                else
                {
                    (*weaponFrame) = 0;
                }
            }

            if (pPlayer->wantweaponfire >= 0)
            {
                P_CheckWeapon(pPlayer);
            }
            break;

        case RPG_WEAPON__STATIC:
        case BOAT_WEAPON__STATIC:
            if (++(*weaponFrame) == 4)
            {
                pPlayer->ammo_amount[pPlayer->curr_weapon]--;
                lastvisinc = (int32_t) totalclock + 32;
                pPlayer->visibility = 0;
                if (pPlayer->curr_weapon == BOAT_WEAPON)
                    A_Shoot(pPlayer->i, DN64TILE2606);
                else
                    A_Shoot(pPlayer->i, RPG);
                pPlayer->dn64_370 = 16;
                P_CheckWeapon(pPlayer);
            }
            else if ((*weaponFrame) == 30)
            {
                (*weaponFrame) = 0;
            }
            break;
        }
    }
}
