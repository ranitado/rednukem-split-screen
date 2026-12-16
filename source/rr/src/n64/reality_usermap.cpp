// Copyright: 2026 rednukem-split-screen contributors
// License: GPLv2
//
// Loads a standard Build v7/v8 .map in DN64 (REALITY) mode.
//
// The N64 renderer does not draw floors and ceilings from the sector's walls: every board in the ROM
// comes with a list of triangles for each floor and ceiling (rt_sector[].floorvertexptr/num,
// rt_sectvtx), with their texture coordinates already worked out. A .map has none of that, so it is
// built here once the map is loaded:
//
// - each sector's floor and ceiling is triangulated (ear clipping with hole bridging, a port of the
//   mapbox "earcut" algorithm, ISC license), so concave sectors and sectors with holes (pillars) work;
// - u and v are worked out the way the DN64 boards have them. Checked against every floor and ceiling
//   of the 34 ROM boards (98 % within 1/8 of a texel, the rest are rounding of odd coordinates):
//     world aligned:     U = x,  V = -y                         (x, y in world units)
//     relative (stat 64): U = along the sector's first wall from its first point,
//                         V = the other way round, stretched by the slope when the floor is sloped
//     stat 4 swaps U and V, then stat 16 flips U and stat 32 flips V;
//     u = U * k * dimx/sizx + xpanning * dimx / 8,  k = 2, or 4 with stat 8 ("double smooshiness"),
//     v likewise; u and v are in 1/32 of a texel of the tile as stored (dim), like the renderer wants.
// - parallaxed floors and ceilings get no triangles (the N64 sky shows through, as in the ROM boards);
// - u and v are 16 bits: triangles too big for that are split (the edge is split in both triangles
//   that share it, so the floor never cracks);
// - floor triangles wind one way and ceiling triangles the other (the renderer culls back faces).
//
// The map can set the N64 sky's two colours with "map info" sprites (tile RT_MAPINFO_TILE, removed at
// load time): lotag 1 = first colour, lotag 2 = second colour, red/green/blue in xvel/yvel/zvel.
// Lotag 3, xvel bit 1: the map follows the map kit rules (RT_MapKitRules).
// New-episode looks (RT_MapLook, used by the renderer in the new episode's levels only):
// - lotag 4, sky picture: hitag = tile (a true-colour texture, a 360-degree panorama), ang = the Build
//   angle its left edge faces, xvel = times it goes round (default 1), yvel/zvel = degrees above the
//   horizon of its top and bottom edges (both 0: 90 and -90, a full equirectangular picture);
// - lotag 5, colour fog: xvel/yvel/zvel = red/green/blue, extra = distance where it starts and
//   hitag = distance where it is complete, both in Build units / 16; replaces the fade to black;
// - lotag 6, xvel bit 1: sprites whose tile has a def voxel are drawn as 3D models; bit 2: sloped
//   sprites (cstat 48) are drawn.

#include "build.h"
#include "scriptfile.h"
#include "reality.h"
#include "../duke3d.h"

//////////////////////////////////////////////////////////////////////////////////////////////////////
// earcut

struct ECNode
{
    int32_t i;       // index of the point in the input
    double x, y;
    ECNode *prev, *next;
    bool steiner;
};

struct ECState
{
    ECNode *pool;
    int32_t poolSize, poolUsed;
    int32_t *tris;  // output: point indices, 3 per triangle
    int32_t trisSize, trisUsed;
    bool failed;
};

static ECNode *EC_NewNode(ECState &st, int32_t i, double x, double y)
{
    if (st.poolUsed >= st.poolSize)
    {
        st.failed = true;
        return nullptr;
    }
    ECNode *p = &st.pool[st.poolUsed++];
    p->i = i;
    p->x = x;
    p->y = y;
    p->prev = p->next = nullptr;
    p->steiner = false;
    return p;
}

static void EC_AddTri(ECState &st, int32_t a, int32_t b, int32_t c)
{
    if (st.trisUsed + 3 > st.trisSize)
    {
        st.failed = true;
        return;
    }
    st.tris[st.trisUsed++] = a;
    st.tris[st.trisUsed++] = b;
    st.tris[st.trisUsed++] = c;
}

static inline double EC_Area(ECNode const *p, ECNode const *q, ECNode const *r)
{
    return (q->y - p->y) * (r->x - q->x) - (q->x - p->x) * (r->y - q->y);
}

static inline bool EC_Equals(ECNode const *a, ECNode const *b) { return a->x == b->x && a->y == b->y; }
static inline int EC_Sign(double v) { return v > 0 ? 1 : (v < 0 ? -1 : 0); }

static inline bool EC_OnSegment(ECNode const *p, ECNode const *q, ECNode const *r)
{
    return q->x <= max(p->x, r->x) && q->x >= min(p->x, r->x) && q->y <= max(p->y, r->y) && q->y >= min(p->y, r->y);
}

static bool EC_Intersects(ECNode const *p1, ECNode const *q1, ECNode const *p2, ECNode const *q2)
{
    int const o1 = EC_Sign(EC_Area(p1, q1, p2));
    int const o2 = EC_Sign(EC_Area(p1, q1, q2));
    int const o3 = EC_Sign(EC_Area(p2, q2, p1));
    int const o4 = EC_Sign(EC_Area(p2, q2, q1));

    if (o1 != o2 && o3 != o4)
        return true;
    if (o1 == 0 && EC_OnSegment(p1, p2, q1)) return true;
    if (o2 == 0 && EC_OnSegment(p1, q2, q1)) return true;
    if (o3 == 0 && EC_OnSegment(p2, p1, q2)) return true;
    if (o4 == 0 && EC_OnSegment(p2, q1, q2)) return true;
    return false;
}

static inline bool EC_PointInTriangle(double ax, double ay, double bx, double by, double cx, double cy, double px, double py)
{
    return (cx - px) * (ay - py) >= (ax - px) * (cy - py) && (ax - px) * (by - py) >= (bx - px) * (ay - py)
           && (bx - px) * (cy - py) >= (cx - px) * (by - py);
}

static ECNode *EC_InsertNode(ECState &st, int32_t i, double x, double y, ECNode *last)
{
    ECNode *p = EC_NewNode(st, i, x, y);
    if (!p)
        return last;
    if (!last)
    {
        p->prev = p;
        p->next = p;
    }
    else
    {
        p->next = last->next;
        p->prev = last;
        last->next->prev = p;
        last->next = p;
    }
    return p;
}

static void EC_RemoveNode(ECNode *p)
{
    p->next->prev = p->prev;
    p->prev->next = p->next;
}

static double EC_SignedArea(double const *pts, int32_t start, int32_t end)
{
    double sum = 0;
    for (int32_t i = start, j = end - 1; i < end; j = i++)
        sum += (pts[j * 2] - pts[i * 2]) * (pts[i * 2 + 1] + pts[j * 2 + 1]);
    return sum;
}

static ECNode *EC_LinkedList(ECState &st, double const *pts, int32_t start, int32_t end, bool clockwise)
{
    ECNode *last = nullptr;
    if (clockwise == (EC_SignedArea(pts, start, end) > 0))
    {
        for (int32_t i = start; i < end; i++)
            last = EC_InsertNode(st, i, pts[i * 2], pts[i * 2 + 1], last);
    }
    else
    {
        for (int32_t i = end - 1; i >= start; i--)
            last = EC_InsertNode(st, i, pts[i * 2], pts[i * 2 + 1], last);
    }

    if (last && EC_Equals(last, last->next))
    {
        EC_RemoveNode(last);
        last = last->next;
    }
    return last;
}

static ECNode *EC_FilterPoints(ECNode *start, ECNode *end = nullptr)
{
    if (!start)
        return start;
    if (!end)
        end = start;

    ECNode *p = start;
    bool again;
    do
    {
        again = false;
        if (!p->steiner && (EC_Equals(p, p->next) || EC_Area(p->prev, p, p->next) == 0))
        {
            EC_RemoveNode(p);
            p = end = p->prev;
            if (p == p->next)
                break;
            again = true;
        }
        else
            p = p->next;
    } while (again || p != end);

    return end;
}

static bool EC_IsEar(ECNode *ear)
{
    ECNode const *a = ear->prev, *b = ear, *c = ear->next;
    if (EC_Area(a, b, c) >= 0)
        return false;  // reflex

    double const x0 = min(a->x, min(b->x, c->x)), y0 = min(a->y, min(b->y, c->y));
    double const x1 = max(a->x, max(b->x, c->x)), y1 = max(a->y, max(b->y, c->y));

    for (ECNode const *p = c->next; p != a; p = p->next)
    {
        if (p->x >= x0 && p->x <= x1 && p->y >= y0 && p->y <= y1 && EC_PointInTriangle(a->x, a->y, b->x, b->y, c->x, c->y, p->x, p->y)
            && EC_Area(p->prev, p, p->next) >= 0)
            return false;
    }
    return true;
}

static bool EC_LocallyInside(ECNode const *a, ECNode const *b)
{
    return EC_Area(a->prev, a, a->next) < 0 ? EC_Area(a, b, a->next) >= 0 && EC_Area(a, a->prev, b) >= 0
                                            : EC_Area(a, b, a->prev) < 0 || EC_Area(a, a->next, b) < 0;
}

static bool EC_MiddleInside(ECNode const *a, ECNode const *b)
{
    ECNode const *p = a;
    bool inside = false;
    double const px = (a->x + b->x) / 2, py = (a->y + b->y) / 2;
    do
    {
        if (((p->y > py) != (p->next->y > py)) && p->next->y != p->y
            && (px < (p->next->x - p->x) * (py - p->y) / (p->next->y - p->y) + p->x))
            inside = !inside;
        p = p->next;
    } while (p != a);
    return inside;
}

static bool EC_IntersectsPolygon(ECNode const *a, ECNode const *b)
{
    ECNode const *p = a;
    do
    {
        if (p->i != a->i && p->next->i != a->i && p->i != b->i && p->next->i != b->i && EC_Intersects(p, p->next, a, b))
            return true;
        p = p->next;
    } while (p != a);
    return false;
}

static bool EC_IsValidDiagonal(ECNode const *a, ECNode const *b)
{
    return a->next->i != b->i && a->prev->i != b->i && !EC_IntersectsPolygon(a, b)
           && ((EC_LocallyInside(a, b) && EC_LocallyInside(b, a) && EC_MiddleInside(a, b)
                && (EC_Area(a->prev, a, b->prev) != 0 || EC_Area(a, b->prev, b) != 0))
               || (EC_Equals(a, b) && EC_Area(a->prev, a, a->next) > 0 && EC_Area(b->prev, b, b->next) > 0));
}

// Links a to b with a bridge; if a and b are in the same ring, splits it in two. Returns b's copy.
static ECNode *EC_SplitPolygon(ECState &st, ECNode *a, ECNode *b)
{
    ECNode *a2 = EC_NewNode(st, a->i, a->x, a->y);
    ECNode *b2 = EC_NewNode(st, b->i, b->x, b->y);
    if (!a2 || !b2)
        return nullptr;
    ECNode *an = a->next, *bp = b->prev;

    a->next = b;
    b->prev = a;

    a2->next = an;
    an->prev = a2;

    b2->next = a2;
    a2->prev = b2;

    bp->next = b2;
    b2->prev = bp;

    return b2;
}

static void EC_EarcutLinked(ECState &st, ECNode *ear, int pass, int depth);

static ECNode *EC_CureLocalIntersections(ECState &st, ECNode *start)
{
    ECNode *p = start;
    do
    {
        ECNode *a = p->prev, *b = p->next->next;
        if (!EC_Equals(a, b) && EC_Intersects(a, p, p->next, b) && EC_LocallyInside(a, b) && EC_LocallyInside(b, a))
        {
            EC_AddTri(st, a->i, p->i, b->i);
            EC_RemoveNode(p);
            EC_RemoveNode(p->next);
            p = start = b;
        }
        p = p->next;
    } while (p != start);

    return EC_FilterPoints(p);
}

static void EC_SplitEarcut(ECState &st, ECNode *start, int depth)
{
    ECNode *a = start;
    do
    {
        ECNode *b = a->next->next;
        while (b != a->prev)
        {
            if (a->i != b->i && EC_IsValidDiagonal(a, b))
            {
                ECNode *c = EC_SplitPolygon(st, a, b);
                if (!c)
                    return;
                a = EC_FilterPoints(a, a->next);
                c = EC_FilterPoints(c, c->next);
                EC_EarcutLinked(st, a, 0, depth + 1);
                EC_EarcutLinked(st, c, 0, depth + 1);
                return;
            }
            b = b->next;
        }
        a = a->next;
    } while (a != start);
}

static void EC_EarcutLinked(ECState &st, ECNode *ear, int pass, int depth)
{
    if (!ear || st.failed)
        return;
    if (depth > 512)
    {
        st.failed = true;  // part of the surface would be missing: say so
        return;
    }

    ECNode *stop = ear;
    while (ear->prev != ear->next)
    {
        ECNode *prev = ear->prev, *next = ear->next;
        if (EC_IsEar(ear))
        {
            EC_AddTri(st, prev->i, ear->i, next->i);
            EC_RemoveNode(ear);
            ear = next->next;
            stop = next->next;
            continue;
        }

        ear = next;
        if (ear == stop)
        {
            if (pass == 0)
                EC_EarcutLinked(st, EC_FilterPoints(ear), 1, depth + 1);
            else if (pass == 1)
                EC_EarcutLinked(st, EC_CureLocalIntersections(st, EC_FilterPoints(ear)), 2, depth + 1);
            else
                EC_SplitEarcut(st, ear, depth + 1);
            break;
        }
    }
}

static ECNode *EC_GetLeftmost(ECNode *start)
{
    ECNode *p = start, *leftmost = start;
    do
    {
        if (p->x < leftmost->x || (p->x == leftmost->x && p->y < leftmost->y))
            leftmost = p;
        p = p->next;
    } while (p != start);
    return leftmost;
}

static bool EC_SectorContainsSector(ECNode const *m, ECNode const *p)
{
    return EC_Area(m->prev, m, p->prev) < 0 && EC_Area(p->next, m, m->next) < 0;
}

static ECNode *EC_FindHoleBridge(ECNode *hole, ECNode *outerNode)
{
    ECNode *p = outerNode, *m = nullptr;
    double const hx = hole->x, hy = hole->y;
    double qx = -1e300;

    do
    {
        if (hy <= p->y && hy >= p->next->y && p->next->y != p->y)
        {
            double const x = p->x + (hy - p->y) * (p->next->x - p->x) / (p->next->y - p->y);
            if (x <= hx && x > qx)
            {
                qx = x;
                m = p->x < p->next->x ? p : p->next;
                if (x == hx)
                    return m;
            }
        }
        p = p->next;
    } while (p != outerNode);

    if (!m)
        return nullptr;

    ECNode *const stop = m;
    double const mx = m->x, my = m->y;
    double tanMin = 1e300;

    p = m;
    do
    {
        if (hx >= p->x && p->x >= mx && hx != p->x
            && EC_PointInTriangle(hy < my ? hx : qx, hy, mx, my, hy < my ? qx : hx, hy, p->x, p->y))
        {
            double const tan = fabs(hy - p->y) / (hx - p->x);
            if (EC_LocallyInside(p, hole)
                && (tan < tanMin || (tan == tanMin && (p->x > m->x || (p->x == m->x && EC_SectorContainsSector(m, p))))))
            {
                m = p;
                tanMin = tan;
            }
        }
        p = p->next;
    } while (p != stop);

    return m;
}

static ECNode *EC_EliminateHole(ECState &st, ECNode *hole, ECNode *outerNode)
{
    ECNode *bridge = EC_FindHoleBridge(hole, outerNode);
    if (!bridge)
        return outerNode;

    ECNode *bridgeReverse = EC_SplitPolygon(st, bridge, hole);
    if (!bridgeReverse)
        return outerNode;
    EC_FilterPoints(bridgeReverse, bridgeReverse->next);
    return EC_FilterPoints(bridge, bridge->next);
}

// pts: x,y pairs; the outer ring is pts[0..holeStart[0]), then each hole. Appends point indices to st.tris.
static void EC_Earcut(ECState &st, double const *pts, int32_t numPts, int32_t const *holeStart, int32_t numHoles)
{
    int32_t const outerLen = numHoles ? holeStart[0] : numPts;
    ECNode *outerNode = EC_LinkedList(st, pts, 0, outerLen, true);
    if (!outerNode || outerNode->next == outerNode->prev)
        return;

    if (numHoles)
    {
        ECNode **queue = (ECNode **)Xmalloc(sizeof(ECNode *) * numHoles);
        int32_t numQueue = 0;
        for (int32_t h = 0; h < numHoles; h++)
        {
            int32_t const start = holeStart[h];
            int32_t const end = h < numHoles - 1 ? holeStart[h + 1] : numPts;
            ECNode *list = EC_LinkedList(st, pts, start, end, false);
            if (!list)
                continue;
            if (list == list->next)
                list->steiner = true;
            queue[numQueue++] = EC_GetLeftmost(list);
        }
        // by x, left to right (insertion sort: few holes)
        for (int32_t a = 1; a < numQueue; a++)
            for (int32_t b = a; b > 0 && queue[b]->x < queue[b - 1]->x; b--)
            {
                ECNode *const t = queue[b];
                queue[b] = queue[b - 1];
                queue[b - 1] = t;
            }
        for (int32_t h = 0; h < numQueue && !st.failed; h++)
            outerNode = EC_EliminateHole(st, queue[h], outerNode);
        Xfree(queue);
    }

    if (!st.failed)
        EC_EarcutLinked(st, outerNode, 0, 0);
}

//////////////////////////////////////////////////////////////////////////////////////////////////////
// floors and ceilings

#define RT_UVSPAN_MAX 30000.0  // per triangle, in 1/32 texel; leaves room for RT_Adjust*Panning's wrap
#define RT_SURFACE_MAXTRIS 255 // rt_sectortype's floorvertexnum/ceilingvertexnum are 8 bits

struct RTSurfaceUV
{
    int32_t stat;
    double scaleX, scaleY;    // dim / siz
    double offsetU, offsetV;  // from the panning
    double periodU, periodV;  // one repeat of the tile, in u/v units
    double originX, originY, dirX, dirY, slopeStretch;
};

static void RT_GetTileDims(int32_t picnum, int32_t *sizx, int32_t *sizy, int32_t *dimx, int32_t *dimy)
{
    *sizx = *sizy = *dimx = *dimy = 64;
    if ((unsigned)picnum >= MAXTILES)
        return;

    int32_t const tileid = rt_tilemap[picnum];
    if (tileid >= 0)
    {
        tileinfo_t const &t = rt_tileinfo[tileid];
        if (t.sizx > 0 && t.sizy > 0 && t.dimx > 0 && t.dimy > 0)
        {
            *sizx = t.sizx;
            *sizy = t.sizy;
            *dimx = t.dimx;
            *dimy = t.dimy;
        }
        return;
    }

    if (tilesiz[picnum].x > 0 && tilesiz[picnum].y > 0)
    {
        *sizx = *dimx = tilesiz[picnum].x;
        *sizy = *dimy = tilesiz[picnum].y;
    }
}

static void RT_SetupSurfaceUV(RTSurfaceUV *uv, int32_t sectnum, int32_t ceiling)
{
    sectortype const &sec = sector[sectnum];
    int32_t const picnum = ceiling ? sec.ceilingpicnum : sec.floorpicnum;
    int32_t sizx, sizy, dimx, dimy;
    RT_GetTileDims(picnum, &sizx, &sizy, &dimx, &dimy);

    uv->stat = ceiling ? sec.ceilingstat : sec.floorstat;
    uv->scaleX = double(dimx) / double(sizx);
    uv->scaleY = double(dimy) / double(sizy);
    uv->offsetU = (ceiling ? sec.ceilingxpanning : sec.floorxpanning) * dimx / 8.0;
    uv->offsetV = (ceiling ? sec.ceilingypanning : sec.floorypanning) * dimy / 8.0;
    uv->periodU = 32.0 * dimx;
    uv->periodV = 32.0 * dimy;

    walltype const &w0 = wall[sec.wallptr];
    walltype const &w1 = (unsigned)w0.point2 < (unsigned)numwalls ? wall[w0.point2] : w0;
    uv->originX = w0.x;
    uv->originY = w0.y;
    double const dx = w1.x - w0.x, dy = w1.y - w0.y;
    double const len = sqrt(dx * dx + dy * dy);
    uv->dirX = len > 0 ? dx / len : 1.0;
    uv->dirY = len > 0 ? dy / len : 0.0;

    int32_t const heinum = ceiling ? sec.ceilingheinum : sec.floorheinum;
    uv->slopeStretch = ((uv->stat & 2) && heinum) ? sqrt(1.0 + (heinum / 4096.0) * (heinum / 4096.0)) : 1.0;
}

// x, y: world coordinates
static void RT_SurfaceUVAt(RTSurfaceUV const &uv, double x, double y, double *u, double *v)
{
    double lx = x, ly = y;
    if (uv.stat & 64)
    {
        double const px = x - uv.originX, py = y - uv.originY;
        lx = px * uv.dirX + py * uv.dirY;
        ly = (px * uv.dirY - py * uv.dirX) * uv.slopeStretch;
    }

    double U = lx, V = -ly;
    if (uv.stat & 4)
    {
        double const t = U;
        U = V;
        V = t;
    }
    if (uv.stat & 16)
        U = -U;
    if (uv.stat & 32)
        V = -V;

    double const k = (uv.stat & 8) ? 4.0 : 2.0;
    *u = U * k * uv.scaleX + uv.offsetU;
    *v = V * k * uv.scaleY + uv.offsetV;
}

// A floor or ceiling being built: points in N64 units (world / 2), triangles as point indices.
struct RTMesh
{
    vec2_t *pts;
    int32_t numPts, maxPts;
    int32_t *tris;
    int32_t numTris, maxTris;
};

static int32_t RT_MeshAddPoint(RTMesh &m, int32_t x, int32_t y)
{
    if (m.numPts >= m.maxPts)
    {
        m.maxPts = m.maxPts * 2 + 16;
        m.pts = (vec2_t *)Xrealloc(m.pts, sizeof(vec2_t) * m.maxPts);
    }
    m.pts[m.numPts] = { x, y };
    return m.numPts++;
}

static void RT_MeshAddTri(RTMesh &m, int32_t a, int32_t b, int32_t c)
{
    if (m.numTris >= m.maxTris)
    {
        m.maxTris = m.maxTris * 2 + 16;
        m.tris = (int32_t *)Xrealloc(m.tris, sizeof(int32_t) * 3 * m.maxTris);
    }
    m.tris[m.numTris * 3 + 0] = a;
    m.tris[m.numTris * 3 + 1] = b;
    m.tris[m.numTris * 3 + 2] = c;
    m.numTris++;
}

static bool RT_TriSpanTooBig(RTMesh const &m, int32_t t, RTSurfaceUV const &uv)
{
    double umin = 1e300, umax = -1e300, vmin = 1e300, vmax = -1e300;
    for (int32_t k = 0; k < 3; k++)
    {
        vec2_t const &p = m.pts[m.tris[t * 3 + k]];
        double u, v;
        RT_SurfaceUVAt(uv, p.x * 2.0, p.y * 2.0, &u, &v);
        umin = min(umin, u);
        umax = max(umax, u);
        vmin = min(vmin, v);
        vmax = max(vmax, v);
    }
    return umax - umin > RT_UVSPAN_MAX || vmax - vmin > RT_UVSPAN_MAX;
}

// Splits triangles whose u or v span doesn't fit in 16 bits, at the middle of their edge with the
// biggest span, in every triangle that has that edge, so the surface stays in one piece. Walls were
// cut beforehand so their own spans fit (RT_WallPieces): the edge cut here is inside the sector, and
// the neighbouring floors keep the same points along their shared walls.
static void RT_MeshSplitForUV(RTMesh &m, RTSurfaceUV const &uv)
{
    for (int32_t iter = 0; iter < 2048; iter++)
    {
        int32_t t = 0;
        for (; t < m.numTris; t++)
            if (RT_TriSpanTooBig(m, t, uv))
                break;
        if (t == m.numTris)
            return;

        int32_t bestK = 0;
        double bestSpan = -1;
        for (int32_t k = 0; k < 3; k++)
        {
            vec2_t const &a = m.pts[m.tris[t * 3 + k]], &b = m.pts[m.tris[t * 3 + (k + 1) % 3]];
            double ua, va, ub, vb;
            RT_SurfaceUVAt(uv, a.x * 2.0, a.y * 2.0, &ua, &va);
            RT_SurfaceUVAt(uv, b.x * 2.0, b.y * 2.0, &ub, &vb);
            double const span = max(fabs(ub - ua), fabs(vb - va));
            if (span > bestSpan)
                bestSpan = span, bestK = k;
        }

        int32_t const ia = m.tris[t * 3 + bestK], ib = m.tris[t * 3 + (bestK + 1) % 3];
        vec2_t const a = m.pts[ia], b = m.pts[ib];
        int32_t const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
        if ((mx == a.x && my == a.y) || (mx == b.x && my == b.y))
            return;  // can't get any smaller

        int32_t const im = RT_MeshAddPoint(m, mx, my);
        int32_t const numTris = m.numTris;
        for (int32_t s = 0; s < numTris; s++)
        {
            for (int32_t k = 0; k < 3; k++)
            {
                int32_t const p0 = m.tris[s * 3 + k], p1 = m.tris[s * 3 + (k + 1) % 3], p2 = m.tris[s * 3 + (k + 2) % 3];
                if ((p0 == ia && p1 == ib) || (p0 == ib && p1 == ia))
                {
                    // p0 p1 p2 -> p0 m p2, m p1 p2 (same winding)
                    m.tris[s * 3 + 0] = p0;
                    m.tris[s * 3 + 1] = im;
                    m.tris[s * 3 + 2] = p2;
                    RT_MeshAddTri(m, im, p1, p2);
                    break;
                }
            }
        }
    }
}

// 1 if (x, y) is inside the loop (walls loopWalls[begin .. end - 1]), 0 if outside, -1 if on one of its walls.
static int32_t RT_LoopSide(int32_t const *loopWalls, int32_t begin, int32_t end, double x, double y)
{
    bool inside = false;
    for (int32_t i = begin; i < end; i++)
    {
        walltype const &wa = wall[loopWalls[i]], &wb = wall[wa.point2];
        double const cr = double(wb.x - wa.x) * (y - wa.y) - double(wb.y - wa.y) * (x - wa.x);
        if (cr == 0 && x >= min(wa.x, wb.x) && x <= max(wa.x, wb.x) && y >= min(wa.y, wb.y) && y <= max(wa.y, wb.y))
            return -1;
        if ((wa.y > y) != (wb.y > y) && x < double(wb.x - wa.x) * (y - wa.y) / double(wb.y - wa.y) + wa.x)
            inside = !inside;
    }
    return inside;
}

// Whether a hole loop is inside an outer loop. A hole may touch its outer loop, so the first of the
// hole's corners (then of its wall middles) that is not on the outer loop's walls decides.
static bool RT_HoleInsideLoop(int32_t const *loopWalls, int32_t holeBegin, int32_t holeEnd, int32_t outerBegin, int32_t outerEnd)
{
    for (int32_t pass = 0; pass < 2; pass++)
    {
        for (int32_t i = holeBegin; i < holeEnd; i++)
        {
            walltype const &wa = wall[loopWalls[i]], &wb = wall[wa.point2];
            double const x = pass ? (wa.x + wb.x) * 0.5 : wa.x;
            double const y = pass ? (wa.y + wb.y) * 0.5 : wa.y;
            int32_t const side = RT_LoopSide(loopWalls, outerBegin, outerEnd, x, y);
            if (side >= 0)
                return side != 0;
        }
    }
    return true;  // all of it on the outer loop's walls
}

#define RT_WALLSPAN_MAX (RT_UVSPAN_MAX * 0.9)
#define RT_WALLPIECES_MAX 64

static int32_t RT_WallPiecesFor(int32_t sectnum, int32_t ax, int32_t ay, int32_t bx, int32_t by)
{
    if ((unsigned)sectnum >= (unsigned)numsectors)
        return 1;
    int32_t pieces = 1;
    for (int32_t ceiling = 0; ceiling < 2; ceiling++)
    {
        RTSurfaceUV uv;
        RT_SetupSurfaceUV(&uv, sectnum, ceiling);
        double ua, va, ub, vb;
        RT_SurfaceUVAt(uv, ax, ay, &ua, &va);
        RT_SurfaceUVAt(uv, bx, by, &ub, &vb);
        double const span = max(fabs(ub - ua), fabs(vb - va));
        pieces = max(pieces, int32_t(ceil(span / RT_WALLSPAN_MAX)));
    }
    return pieces;
}

// In how many pieces a wall is cut for the floor and ceiling triangles: so many that no piece's u or
// v span is too big for a triangle on the floor or ceiling of either sector the wall is between.
// Both sides of a red wall get the same count and the same points (RT_WallPiecePoint), so the two
// floors keep the same vertices along it, and RT_MeshSplitForUV never has to cut a wall (no cracks
// between neighbouring floors).
static int32_t RT_WallPieces(int32_t sectnum, int32_t w)
{
    walltype const &wa = wall[w], &wb = wall[wa.point2];
    int32_t const pieces = max(RT_WallPiecesFor(sectnum, wa.x, wa.y, wb.x, wb.y), RT_WallPiecesFor(wa.nextsector, wa.x, wa.y, wb.x, wb.y));
    return min(pieces, RT_WALLPIECES_MAX);
}

// Point j (0 < j < n) of a wall cut in n pieces, counted from its lower end point so the wall seen
// from the other side gives the very same points.
static vec2_t RT_WallPiecePoint(int32_t ax, int32_t ay, int32_t bx, int32_t by, int32_t j, int32_t n)
{
    if (ax > bx || (ax == bx && ay > by))
    {
        swap(&ax, &bx);
        swap(&ay, &by);
        j = n - j;
    }
    return { int32_t(ax + int64_t(bx - ax) * j / n), int32_t(ay + int64_t(by - ay) * j / n) };
}

static double RT_Orient(vec2_t const &a, vec2_t const &b, vec2_t const &c)
{
    return double(b.x - a.x) * (c.y - a.y) - double(b.y - a.y) * (c.x - a.x);
}

// Whether d is inside the circle through a, b, c (any winding).
static bool RT_InCircle(vec2_t const &a, vec2_t const &b, vec2_t const &c, vec2_t const &d)
{
    double const adx = a.x - d.x, ady = a.y - d.y, bdx = b.x - d.x, bdy = b.y - d.y, cdx = c.x - d.x, cdy = c.y - d.y;
    double const t1 = (adx * adx + ady * ady) * (bdx * cdy - cdx * bdy);
    double const t2 = (bdx * bdx + bdy * bdy) * (adx * cdy - cdx * ady);
    double const t3 = (cdx * cdx + cdy * cdy) * (adx * bdy - bdx * ady);
    double const det = t1 - t2 + t3;
    // (on the circle, give or take rounding: no; four corners of a rectangle mustn't flip forever)
    if (fabs(det) <= 1e-9 * (fabs(t1) + fabs(t2) + fabs(t3)))
        return false;
    return RT_Orient(a, b, c) > 0 ? det > 0 : det < 0;
}

// Delaunay edge flips. Earcut leaves fans of long thin triangles (a corner joined to every point of
// the opposite side, e.g. along a long wall cut in pieces); flipping turns them into strips of short
// triangles, which need far fewer splits for their u/v spans. Walls (edges of one triangle only)
// never change.
static void RT_MeshDelaunayFlip(RTMesh &m)
{
    for (int32_t pass = 0; pass < 32; pass++)
    {
        bool flipped = false;
        for (int32_t t = 0; t < m.numTris; t++)
        {
            for (int32_t k = 0; k < 3; k++)
            {
                int32_t *const tt = &m.tris[t * 3];
                int32_t const a = tt[k], b = tt[(k + 1) % 3], c = tt[(k + 2) % 3];
                if (RT_Orient(m.pts[a], m.pts[b], m.pts[c]) == 0)
                    break;

                // the triangle on the other side of a-b (same winding: it has b-a)
                int32_t s = -1, d = -1;
                for (int32_t u = 0; u < m.numTris && s < 0; u++)
                {
                    if (u == t)
                        continue;
                    int32_t const *const tu = &m.tris[u * 3];
                    for (int32_t j = 0; j < 3; j++)
                        if (tu[j] == b && tu[(j + 1) % 3] == a)
                        {
                            s = u;
                            d = tu[(j + 2) % 3];
                            break;
                        }
                }
                if (s < 0 || !RT_InCircle(m.pts[a], m.pts[b], m.pts[c], m.pts[d]))
                    continue;
                // only in a convex quad: a and b on either side of c-d
                double const oa = RT_Orient(m.pts[c], m.pts[d], m.pts[a]), ob = RT_Orient(m.pts[c], m.pts[d], m.pts[b]);
                if (!((oa > 0 && ob < 0) || (oa < 0 && ob > 0)))
                    continue;

                tt[0] = a, tt[1] = d, tt[2] = c;
                int32_t *const ts = &m.tris[s * 3];
                ts[0] = d, ts[1] = b, ts[2] = c;
                flipped = true;
                break;  // this triangle changed: on to the next one
            }
        }
        if (!flipped)
            break;
    }
}

// Triangulates one sector (all its loops). Returns false if the walls make no sense.
static bool RT_TriangulateSector(int32_t sectnum, RTMesh &m)
{
    sectortype const &sec = sector[sectnum];
    int32_t const startwall = sec.wallptr, numw = sec.wallnum;
    if (numw < 3 || startwall < 0 || startwall + numw > numwalls)
        return false;
    int32_t const endwall = startwall + numw;

    // The sector's loops, each one's walls in point2 order: loopWalls[loopStart[l] .. loopStart[l + 1] - 1].
    int32_t *loopWalls = (int32_t *)Xmalloc(sizeof(int32_t) * numw);
    int32_t *loopStart = (int32_t *)Xmalloc(sizeof(int32_t) * (numw + 1));
    double *loopArea = (double *)Xmalloc(sizeof(double) * numw);
    uint8_t *seen = (uint8_t *)Xcalloc(numw, 1);
    int32_t numLoops = 0, numLoopWalls = 0;
    bool loopsOk = true;
    for (int32_t first = startwall; first < endwall && loopsOk; first++)
    {
        if (seen[first - startwall])
            continue;
        loopStart[numLoops] = numLoopWalls;
        double area = 0;
        int32_t w = first;
        do
        {
            int32_t const next = wall[w].point2;
            if (next < startwall || next >= endwall || seen[w - startwall])
            {
                loopsOk = false;  // a point2 out of the sector, or a chain that doesn't close
                break;
            }
            seen[w - startwall] = 1;
            loopWalls[numLoopWalls++] = w;
            area += double(wall[w].x) * wall[next].y - double(wall[next].x) * wall[w].y;
            w = next;
        } while (w != first);
        loopArea[numLoops++] = area * 0.5;
    }
    loopStart[numLoops] = numLoopWalls;
    Xfree(seen);
    if (!loopsOk)
    {
        Xfree(loopWalls);
        Xfree(loopStart);
        Xfree(loopArea);
        return false;
    }

    // Outer loops go clockwise on the Build map (positive area here), holes the other way (as in
    // every sector of the ROM boards).
    int32_t numOuter = 0;
    int32_t biggest = 0;
    for (int32_t l = 0; l < numLoops; l++)
    {
        if (loopArea[l] > 0)
            numOuter++;
        if (fabs(loopArea[l]) > fabs(loopArea[biggest]))
            biggest = l;
    }

    bool *isOuter = (bool *)Xcalloc(numLoops, sizeof(bool));
    for (int32_t l = 0; l < numLoops; l++)
        isOuter[l] = numOuter ? loopArea[l] > 0 : l == biggest;

    // long walls cut in pieces (the same on both sides of a wall)
    int32_t *wallPieces = (int32_t *)Xmalloc(sizeof(int32_t) * numw);
    int32_t maxPts = 0;
    for (int32_t w = startwall; w < endwall; w++)
        maxPts += (wallPieces[w - startwall] = RT_WallPieces(sectnum, w));

    double *pts = (double *)Xmalloc(sizeof(double) * 2 * maxPts);
    int32_t *ptMesh = (int32_t *)Xmalloc(sizeof(int32_t) * maxPts);
    int32_t *holeStart = (int32_t *)Xmalloc(sizeof(int32_t) * (numLoops + 1));

    ECState st = {};
    st.poolSize = maxPts * 4 + 64;
    st.pool = (ECNode *)Xmalloc(sizeof(ECNode) * st.poolSize);
    st.trisSize = (maxPts * 2 + 16) * 3;
    st.tris = (int32_t *)Xmalloc(sizeof(int32_t) * st.trisSize);

    int32_t numPts = 0;
    auto addLoop = [&](int32_t l) {
        for (int32_t i = loopStart[l]; i < loopStart[l + 1]; i++)
        {
            walltype const &wa = wall[loopWalls[i]], &wb = wall[wa.point2];
            int32_t const n = wallPieces[loopWalls[i] - startwall];
            for (int32_t j = 0; j < n; j++)
            {
                vec2_t const pt = j ? RT_WallPiecePoint(wa.x, wa.y, wb.x, wb.y, j, n) : vec2_t{ wa.x, wa.y };
                pts[numPts * 2] = pt.x;
                pts[numPts * 2 + 1] = pt.y;
                numPts++;
            }
        }
    };

    bool ok = true;

    for (int32_t o = 0; o < numLoops; o++)
    {
        if (!isOuter[o])
            continue;

        // the outer loop, then every hole inside it (and in no smaller outer loop)
        numPts = 0;
        int32_t numHoles = 0;
        addLoop(o);

        for (int32_t h = 0; h < numLoops; h++)
        {
            if (isOuter[h])
                continue;

            int32_t owner = -1;
            for (int32_t c = 0; c < numLoops; c++)
            {
                if (isOuter[c] && (owner < 0 || loopArea[c] < loopArea[owner])
                    && RT_HoleInsideLoop(loopWalls, loopStart[h], loopStart[h + 1], loopStart[c], loopStart[c + 1]))
                    owner = c;
            }
            if (owner < 0 && numOuter <= 1)
                owner = o;  // a sloppy map: give the hole to the only outer loop
            if (owner != o)
                continue;

            holeStart[numHoles++] = numPts;
            addLoop(h);
        }

        st.poolUsed = 0;
        st.trisUsed = 0;
        st.failed = false;
        EC_Earcut(st, pts, numPts, holeStart, numHoles);
        if (st.failed)
            ok = false;

        for (int32_t k = 0; k < numPts; k++)
            ptMesh[k] = -1;
        for (int32_t t = 0; t + 2 < st.trisUsed; t += 3)
        {
            int32_t idx[3];
            for (int32_t k = 0; k < 3; k++)
            {
                int32_t const pi = st.tris[t + k];
                if (ptMesh[pi] < 0)
                    ptMesh[pi] = RT_MeshAddPoint(m, int32_t(pts[pi * 2]) / 2, int32_t(pts[pi * 2 + 1]) / 2);
                idx[k] = ptMesh[pi];
            }
            RT_MeshAddTri(m, idx[0], idx[1], idx[2]);
        }
    }

    RT_MeshDelaunayFlip(m);

    Xfree(st.pool);
    Xfree(st.tris);
    Xfree(holeStart);
    Xfree(ptMesh);
    Xfree(pts);
    Xfree(wallPieces);
    Xfree(isOuter);
    Xfree(loopArea);
    Xfree(loopStart);
    Xfree(loopWalls);
    return ok;
}

static rt_vertex_t *rt_buildvtx;
static int32_t rt_buildvtxnum, rt_buildvtxmax;

// Appends the mesh as triangles for one surface. Returns the number of triangles written.
static int32_t RT_EmitSurface(RTMesh const &mesh, int32_t sectnum, int32_t ceiling)
{
    RTMesh m = mesh;
    m.pts = (vec2_t *)Xmalloc(sizeof(vec2_t) * (m.maxPts = max(mesh.numPts, 1)));
    m.tris = (int32_t *)Xmalloc(sizeof(int32_t) * 3 * (m.maxTris = max(mesh.numTris, 1)));
    Bmemcpy(m.pts, mesh.pts, sizeof(vec2_t) * mesh.numPts);
    Bmemcpy(m.tris, mesh.tris, sizeof(int32_t) * 3 * mesh.numTris);

    RTSurfaceUV uv;
    RT_SetupSurfaceUV(&uv, sectnum, ceiling);
    RT_MeshSplitForUV(m, uv);

    int32_t const z = -((ceiling ? sector[sectnum].ceilingz : sector[sectnum].floorz) >> 5);
    int32_t written = 0;

    for (int32_t t = 0; t < m.numTris; t++)
    {
        vec2_t p[3] = { m.pts[m.tris[t * 3]], m.pts[m.tris[t * 3 + 1]], m.pts[m.tris[t * 3 + 2]] };
        int64_t const cross = int64_t(p[1].x - p[0].x) * (p[2].y - p[0].y) - int64_t(p[2].x - p[0].x) * (p[1].y - p[0].y);
        if (cross == 0)
            continue;
        // The ROM boards' floor triangles have a negative cross product here, ceilings a positive one.
        if ((cross > 0) != (ceiling != 0))
        {
            vec2_t const t = p[1];
            p[1] = p[2];
            p[2] = t;
        }

        if (written >= RT_SURFACE_MAXTRIS)
        {
            OSD_Printf(OSD_ERROR "Map: sector %d's %s needs more than %d triangles; split it into smaller sectors.\n",
                       sectnum, ceiling ? "ceiling" : "floor", RT_SURFACE_MAXTRIS);
            break;
        }

        double u[3], v[3];
        for (int32_t k = 0; k < 3; k++)
            RT_SurfaceUVAt(uv, p[k].x * 2.0, p[k].y * 2.0, &u[k], &v[k]);

        double const cu = (min(u[0], min(u[1], u[2])) + max(u[0], max(u[1], u[2]))) * 0.5;
        double const cv = (min(v[0], min(v[1], v[2])) + max(v[0], max(v[1], v[2]))) * 0.5;
        double const shiftU = floor(cu / uv.periodU + 0.5) * uv.periodU;
        double const shiftV = floor(cv / uv.periodV + 0.5) * uv.periodV;

        if (rt_buildvtxnum + 3 > rt_buildvtxmax)
        {
            rt_buildvtxmax = rt_buildvtxmax * 2 + 1024;
            rt_buildvtx = (rt_vertex_t *)Xrealloc(rt_buildvtx, sizeof(rt_vertex_t) * rt_buildvtxmax);
        }

        for (int32_t k = 0; k < 3; k++)
        {
            rt_vertex_t &vtx = rt_buildvtx[rt_buildvtxnum++];
            vtx.x = (int16_t)p[k].x;
            vtx.y = (int16_t)p[k].y;
            vtx.z = (int16_t)clamp(z, INT16_MIN, INT16_MAX);
            vtx.u = (int16_t)clamp(Blrintf(float(u[k] - shiftU)), INT16_MIN, INT16_MAX);
            vtx.v = (int16_t)clamp(Blrintf(float(v[k] - shiftV)), INT16_MIN, INT16_MAX);
        }
        written++;
    }

    Xfree(m.pts);
    Xfree(m.tris);
    return written;
}

// Builds rt_sector, rt_wall and rt_sectvtx for the sectors and walls in memory.
static bool RT_BuildN64Board(void)
{
    if (rt_sector)
        Xfree(rt_sector);
    if (rt_wall)
        Xfree(rt_wall);
    if (rt_sectvtx)
        Xfree(rt_sectvtx);

    rt_sector = (rt_sectortype *)Xcalloc(max<int>(numsectors, 1), sizeof(rt_sectortype));
    rt_wall = (rt_walltype *)Xcalloc(max<int>(numwalls, 1), sizeof(rt_walltype));
    rt_sectvtx = nullptr;
    rt_vtxnum = 0;

    rt_buildvtx = nullptr;
    rt_buildvtxnum = rt_buildvtxmax = 0;

    // On failure: no floors or ceilings at all (nothing to draw from half-built data).
    auto fail = [&](void) -> bool {
        for (int32_t s = 0; s < numsectors; s++)
            rt_sector[s].floorvertexnum = rt_sector[s].ceilingvertexnum = 0;
        Xfree(rt_buildvtx);
        rt_buildvtx = nullptr;
        rt_vtxnum = 0;
        rt_sectvtx = (rt_vertex_t *)Xcalloc(1, sizeof(rt_vertex_t));
        return false;
    };

    // The N64 vertices hold x and y / 2 in 16 bits.
    for (int32_t w = 0; w < numwalls; w++)
    {
        if (wall[w].x < -65536 || wall[w].x > 65535 || wall[w].y < -65536 || wall[w].y > 65535)
        {
            OSD_Printf(OSD_ERROR "Map: wall %d at (%d, %d) is outside the area a DN64 level can use (x and y from -65536 to 65535).\n",
                       w, wall[w].x, wall[w].y);
            return fail();
        }
    }

    int32_t badSectors = 0;
    RTMesh mesh = {};

    for (int32_t s = 0; s < numsectors; s++)
    {
        sectortype const &sec = sector[s];
        rt_sectortype &rs = rt_sector[s];

        rs.ceilingz = sec.ceilingz;
        rs.floorz = sec.floorz;
        rs.wallptr = sec.wallptr;
        rs.wallnum = sec.wallnum;
        rs.ceilingstat = sec.ceilingstat;
        rs.floorstat = sec.floorstat;
        rs.ceilingpicnum = sec.ceilingpicnum;
        rs.ceilingheinum = sec.ceilingheinum;
        rs.floorpicnum = sec.floorpicnum;
        rs.floorheinum = sec.floorheinum;
        rs.lotag = sec.lotag;
        rs.hitag = sec.hitag;
        rs.extra = sec.extra;
        rs.ceilingshade = sec.ceilingshade;
        rs.ceilingpal = sec.ceilingpal;
        rs.ceilingxpanning = sec.ceilingxpanning;
        rs.ceilingypanning = sec.ceilingypanning;
        rs.floorshade = sec.floorshade;
        rs.floorpal = sec.floorpal;
        rs.floorxpanning = sec.floorxpanning;
        rs.floorypanning = sec.floorypanning;
        rs.visibility = sec.visibility;

        for (int32_t w = sec.wallptr; w < sec.wallptr + sec.wallnum && w < numwalls; w++)
            rt_wall[w].sectnum = s;

        mesh.numPts = mesh.numTris = 0;
        if (!RT_TriangulateSector(s, mesh))
            badSectors++;

        // Floor first, then ceiling, one after the other: RT_MS_* (moving sectors) relies on it.
        rs.floorvertexptr = (uint16_t)rt_buildvtxnum;
        rs.floorvertexnum = ((sec.floorstat & 1) || !mesh.numTris) ? 0 : (uint8_t)RT_EmitSurface(mesh, s, 0);
        rs.ceilingvertexptr = (uint16_t)rt_buildvtxnum;
        rs.ceilingvertexnum = ((sec.ceilingstat & 1) || !mesh.numTris) ? 0 : (uint8_t)RT_EmitSurface(mesh, s, 1);

        if (rt_buildvtxnum > UINT16_MAX)
        {
            OSD_Printf(OSD_ERROR "Map: too many floor and ceiling triangles (more than %d vertices).\n", UINT16_MAX);
            Xfree(mesh.pts);
            Xfree(mesh.tris);
            return fail();
        }
    }

    Xfree(mesh.pts);
    Xfree(mesh.tris);

    for (int32_t w = 0; w < numwalls; w++)
    {
        walltype const &wal = wall[w];
        rt_walltype &rw = rt_wall[w];
        rw.x = wal.x;
        rw.y = wal.y;
        rw.point2 = wal.point2;
        rw.nextwall = wal.nextwall;
        rw.nextsector = wal.nextsector;
        rw.cstat = wal.cstat;
        rw.picnum = wal.picnum;
        rw.overpicnum = wal.overpicnum;
        rw.lotag = wal.lotag;
        rw.hitag = wal.hitag;
        rw.extra = wal.extra;
        rw.shade = wal.shade;
        rw.pal = wal.pal;
        rw.xrepeat = wal.xrepeat;
        rw.yrepeat = wal.yrepeat;
        rw.xpanning = wal.xpanning;
        rw.ypanning = wal.ypanning;
    }

    rt_vtxnum = rt_buildvtxnum;
    rt_sectvtx = (rt_vertex_t *)Xmalloc(sizeof(rt_vertex_t) * max(rt_vtxnum, 1));
    if (rt_vtxnum)
        Bmemcpy(rt_sectvtx, rt_buildvtx, sizeof(rt_vertex_t) * rt_vtxnum);
    Xfree(rt_buildvtx);
    rt_buildvtx = nullptr;

    if (badSectors)
        OSD_Printf(OSD_ERROR "Map: %d sector(s) have broken wall loops; their floors and ceilings may be missing.\n", badSectors);

    return true;
}

//////////////////////////////////////////////////////////////////////////////////////////////////////

// The sky colours when the map doesn't set them (those of Hollywood Holocaust).
static vec3f_t const rt_defaultSkyColor[2] = { { 178.f, 211.f, 255.f }, { 51.f, 0.f, 0.f } };

// Map kit rules: maps made with tools/dn64maps say so with a map info sprite. Then a silent SE 7 pair
// (pal not 0, on the floor of a lotag 0 sector) is a walk-through link: the player comes out on the same
// spot of the other strip, same direction, same height above the floor (RT_KitWalkLink), and enemies
// keep their direction. Other maps (ROM boards, user maps) keep the game's teleporters.
static bool rt_mapKitRules;
static int32_t rt_kitRulesOverride = -1;  // dn64kitrules (test aid): -1 = as the map says

bool RT_MapKitRules(void)
{
    if (!RT_IsCustomLevel(rt_levelnum))
        return false;
    return rt_kitRulesOverride >= 0 ? rt_kitRulesOverride != 0 : rt_mapKitRules;
}

// A silent SE 7 on the floor took player playerNum: under the map kit rules, moves them by the offset
// between the two SE sprites (and the floors' height difference) and returns true. False: not a map kit
// map, or that spot of the other strip is outside it (then the game's own teleport snaps them to the SE).
bool RT_KitWalkLink(int const seSprite, int const playerNum)
{
    if (!RT_MapKitRules())
        return false;

    int const dest = sprite[seSprite].owner;
    if ((unsigned)dest >= MAXSPRITES || dest == seSprite)
        return false;

    DukePlayer_t *const pPlayer = g_player[playerNum].ps;
    int const destSect = sprite[dest].sectnum;
    int const srcSect = sprite[seSprite].sectnum;
    int32_t const nx = pPlayer->pos.x + sprite[dest].x - sprite[seSprite].x;
    int32_t const ny = pPlayer->pos.y + sprite[dest].y - sprite[seSprite].y;
    if ((unsigned)destSect >= (unsigned)numsectors || inside(nx, ny, destSect) != 1)
        return false;

    vec3_t const d = { nx - pPlayer->pos.x, ny - pPlayer->pos.y,
                       getflorzofslope(destSect, nx, ny) - getflorzofslope(srcSect, pPlayer->pos.x, pPlayer->pos.y) };

    pPlayer->pos.x += d.x, pPlayer->pos.y += d.y, pPlayer->pos.z += d.z;
    pPlayer->opos.x += d.x, pPlayer->opos.y += d.y, pPlayer->opos.z += d.z;
    pPlayer->bobpos.x += d.x, pPlayer->bobpos.y += d.y;
    pPlayer->truefz += d.z, pPlayer->truecz += d.z;

    int const playerSprite = pPlayer->i;
    sprite[playerSprite].x += d.x, sprite[playerSprite].y += d.y, sprite[playerSprite].z += d.z;
    actor[playerSprite].bpos.x += d.x, actor[playerSprite].bpos.y += d.y, actor[playerSprite].bpos.z += d.z;
    actor[playerSprite].floorz += d.z, actor[playerSprite].ceilingz += d.z;
    changespritesect(playerSprite, destSect);
    pPlayer->cursectnum = destSect;

    // as the game's teleport: off the strip before it can take them back
    if (sprite[dest].owner != dest)
    {
        actor[seSprite].t_data[0] = 13;
        actor[dest].t_data[0] = 13;
        pPlayer->transporter_hold = 13;
    }
    return true;
}

// What the map asks the renderer for (map info lotag 4-6), and the dn64look test overrides.
static rt_maplook_t const rt_mapLookOff = { -1, 0, 1, 90, -90, 0, { 0, 0, 0 }, 0, 0, 0, 0 };
static rt_maplook_t rt_mapLookMap = rt_mapLookOff;   // as the map says
static rt_maplook_t rt_mapLookUsed = rt_mapLookOff;  // without what dn64look turned off
static bool rt_lookOff[4];  // dn64look: sky picture, fog, voxels, sloped sprites turned off (test aid)

rt_maplook_t const *RT_MapLook(void)
{
    return RT_IsCustomLevel(rt_levelnum) ? &rt_mapLookUsed : &rt_mapLookOff;
}

static void RT_UpdateMapLook(void)
{
    rt_mapLookUsed = rt_mapLookMap;
    if (rt_lookOff[0])
        rt_mapLookUsed.skyTile = -1;
    if (rt_lookOff[1])
        rt_mapLookUsed.fog = 0;
    if (rt_lookOff[2])
        rt_mapLookUsed.voxels = 0;
    if (rt_lookOff[3])
        rt_mapLookUsed.slopedSprites = 0;
}

// One map info sprite (from the board, or from the map file after loading a saved game).
template <typename T> static void RT_ApplyMapInfoSprite(T const &spr, int const index)
{
    vec3f_t const color = { float(clamp<int>(spr.xvel, 0, 255)), float(clamp<int>(spr.yvel, 0, 255)),
                            float(clamp<int>(spr.zvel, 0, 255)) };
    switch (spr.lotag)
    {
        case 1: rt_sky_color[0] = color; break;
        case 2: rt_sky_color[1] = color; break;
        case 3: rt_mapKitRules = (spr.xvel & 1) != 0; break;
        case 4:
        {
            if (spr.hitag <= 0 || spr.hitag >= MAXTILES)
            {
                OSD_Printf("Map: map info sprite %d: sky picture tile %d is not a tile\n", index, spr.hitag);
                break;
            }
            int top = spr.yvel, bottom = spr.zvel;
            if (top == 0 && bottom == 0)
                top = 90, bottom = -90;
            top = clamp(top, -90, 90);
            bottom = clamp(bottom, -90, 90);
            if (top <= bottom)
                top = 90, bottom = -90;
            rt_mapLookMap.skyTile = spr.hitag;
            rt_mapLookMap.skyAng = spr.ang & 2047;
            rt_mapLookMap.skyRepeat = clamp<int>(spr.xvel, 1, 16);
            rt_mapLookMap.skyTop = top;
            rt_mapLookMap.skyBottom = bottom;
            break;
        }
        case 5:
            rt_mapLookMap.fogColor[0] = (uint8_t)color.x;
            rt_mapLookMap.fogColor[1] = (uint8_t)color.y;
            rt_mapLookMap.fogColor[2] = (uint8_t)color.z;
            rt_mapLookMap.fogStart = max<int>(spr.extra, 0) * 16;
            rt_mapLookMap.fogEnd = spr.hitag * 16;
            rt_mapLookMap.fog = rt_mapLookMap.fogEnd > rt_mapLookMap.fogStart;
            if (!rt_mapLookMap.fog)
                OSD_Printf("Map: map info sprite %d: fog ends (%d) before it starts (%d)\n", index, rt_mapLookMap.fogEnd, rt_mapLookMap.fogStart);
            break;
        case 6:
            rt_mapLookMap.voxels = (spr.xvel & 1) != 0;
            rt_mapLookMap.slopedSprites = (spr.xvel & 2) != 0;
            break;
        default: OSD_Printf("Map: map info sprite %d has an unknown lotag %d\n", index, spr.lotag); break;
    }
}

static void RT_ReadMapInfoSprites(void)
{
    rt_sky_color[0] = rt_defaultSkyColor[0];
    rt_sky_color[1] = rt_defaultSkyColor[1];
    rt_mapKitRules = false;
    rt_mapLookMap = rt_mapLookOff;

    for (int32_t i = 0; i < MAXSPRITES; i++)
    {
        spritetype const &spr = sprite[i];
        if (spr.statnum == MAXSTATUS || spr.picnum != RT_MAPINFO_TILE)
            continue;
        RT_ApplyMapInfoSprite(spr, i);
        deletesprite(i);
    }
    RT_UpdateMapLook();
}

// A saved game holds the board without its map info sprites (removed at load time): read them again
// from the level's map file (map versions 7 and 8 have the same records).
void RT_ReloadMapInfo(void)
{
    rt_mapKitRules = false;
    rt_mapLookMap = rt_mapLookOff;

    char const *const fn = RT_IsCustomLevel(rt_levelnum) ? g_mapInfo[rt_levelnum].filename : nullptr;
    buildvfs_kfd const fil = (fn && fn[0]) ? kopen4load(fn, 0) : buildvfs_kfd_invalid;
    if (fil != buildvfs_kfd_invalid)
    {
        int32_t version = 0;
        uint16_t count = 0;
        if (kread(fil, &version, 4) == 4 && (B_LITTLE32(version) == 7 || B_LITTLE32(version) == 8))
        {
            klseek(fil, 4 + 3 * 4 + 2 + 2, SEEK_SET);  // version, start position, angle, sector
            kread(fil, &count, 2);
            klseek(fil, B_LITTLE16(count) * (int32_t)sizeof(sectortypev7), SEEK_CUR);
            kread(fil, &count, 2);
            klseek(fil, B_LITTLE16(count) * (int32_t)sizeof(walltypev7), SEEK_CUR);
            count = 0;
            kread(fil, &count, 2);
            count = B_LITTLE16(count);
            for (int i = 0; i < count; i++)
            {
                spritetypev7 spr;
                if (kread(fil, &spr, sizeof(spr)) != (int32_t)sizeof(spr))
                    break;
                if (B_LITTLE16(spr.picnum) != RT_MAPINFO_TILE)
                    continue;
                spr.lotag = B_LITTLE16(spr.lotag), spr.hitag = B_LITTLE16(spr.hitag), spr.extra = B_LITTLE16(spr.extra);
                spr.xvel = B_LITTLE16(spr.xvel), spr.yvel = B_LITTLE16(spr.yvel), spr.zvel = B_LITTLE16(spr.zvel);
                spr.ang = B_LITTLE16(spr.ang);
                RT_ApplyMapInfoSprite(spr, i);
            }
        }
        kclose(fil);
    }
    RT_UpdateMapLook();
}

int RT_LoadMapFile(const char *filename)
{
    vec3_t pos = {};
    int16_t ang = 0, cursectnum = 0;

    // flags 8: no per-map .cfg or map ART
    int32_t const status = engineLoadBoard(filename, 8, &pos, &ang, &cursectnum);
    if (status < 0)
    {
        OSD_Printf(OSD_ERROR "Map \"%s\" not found or invalid map version (%d)!\n", filename, status);
        return status;
    }

    rt_boardnum = -1;

    RT_MS_Reset();
    RT_ReadMapInfoSprites();

    if (!RT_BuildN64Board())
        return -4;

    if (g_survivalMode)
        RT_LoadBOSS2MDL();  // (Survival: the Cycloid Emperor comes on any map)

    DukePlayer_t *const pPlayer = g_player[0].ps;
    pPlayer->pos = pos;
    pPlayer->cursectnum = cursectnum;
    pPlayer->over_shoulder_on = 0;
    pPlayer->q16ang = fix16_from_int(ang & 2047);
    updatesector(pPlayer->pos.x, pPlayer->pos.y, &pPlayer->cursectnum);

    calc_sector_reachability();

    memset(explosions, 0, sizeof(explosions));
    memset(smoke, 0, sizeof(smoke));

    ud.statusbarflags |= STATUSBAR_NOFULL | STATUSBAR_NOOVERLAY | STATUSBAR_NOFRAGBAR;
    if (ud.screen_size > 4)
        ud.screen_size = 4;

    OSD_Printf("Map \"%s\": %d sectors, %d walls, %d floor/ceiling triangles.\n", filename, numsectors, numwalls, rt_vtxnum / 3);
    return 0;
}

//////////////////////////////////////////////////////////////////////////////////////////////////////
// levels

char rt_newEpisodeName[64] = "NEW EPISODE";
int rt_newEpisodeLevelCount;

static void RT_SetLevel(int levelNum, const char *filename, const char *name, const char *music)
{
    map_t &mi = g_mapInfo[levelNum];  // volume 0
    Xfree(mi.filename);
    mi.filename = Xstrdup(filename);
    Xfree(mi.name);
    mi.name = Xstrdup(name);
    if (music && music[0])
        C_DefineMusic(0, levelNum, music);
}

// dn64newepisode.txt (in dn64newepisode.pk3, or loose):
//   episode "NEW EPISODE"
//   level "newep1.map" "LEVEL NAME" "stalker.mid"
//   ...
// Up to RT_CUSTOMLEVEL_MAX levels, numbered 34 onwards in the order given. A level whose map is
// missing is skipped by the New Game menu and at the end of the level before it.
void RT_SetupCustomLevels(void)
{
    rt_newEpisodeLevelCount = 0;

    if (scriptfile *sf = scriptfile_fromfile(RT_NEWEPISODE_INFO))
    {
        while (!scriptfile_eof(sf))
        {
            char const *token = scriptfile_gettoken(sf);
            if (!token)
                break;

            if (!Bstrcasecmp(token, "episode"))
            {
                char *name;
                if (!scriptfile_getstring(sf, &name))
                    Bstrncpyz(rt_newEpisodeName, name, sizeof(rt_newEpisodeName));
            }
            else if (!Bstrcasecmp(token, "level"))
            {
                char *file, *name, *music;
                if (scriptfile_getstring(sf, &file) || scriptfile_getstring(sf, &name) || scriptfile_getstring(sf, &music))
                {
                    initprintf("%s: \"level\" needs a map file, a name and a music file\n", RT_NEWEPISODE_INFO);
                    break;
                }
                if (rt_newEpisodeLevelCount >= RT_CUSTOMLEVEL_MAX)
                {
                    initprintf("%s: more than %d levels; the rest are left out\n", RT_NEWEPISODE_INFO, RT_CUSTOMLEVEL_MAX);
                    break;
                }
                RT_SetLevel(RT_CUSTOMLEVEL_FIRST + rt_newEpisodeLevelCount++, file, name, music);
            }
            else
                initprintf("%s: unknown \"%s\"\n", RT_NEWEPISODE_INFO, token);
        }
        scriptfile_close(sf);
    }

    RT_SetLevel(RT_USERMAP_LEVEL, "", "USER MAP", "stalker.mid");
}

bool RT_CustomLevelExists(int levelNum)
{
    if (!RT_IsCustomLevel(levelNum))
        return false;
    char const *const fn = g_mapInfo[levelNum].filename;
    return fn && fn[0] && testkopen(fn, 0);
}

int RT_NewEpisodeFirstLevel(void)
{
    for (int i = 0; i < rt_newEpisodeLevelCount; i++)
        if (RT_CustomLevelExists(RT_CUSTOMLEVEL_FIRST + i))
            return RT_CUSTOMLEVEL_FIRST + i;
    return -1;
}

int RT_NextCustomLevel(int levelNum)
{
    if (levelNum >= RT_CUSTOMLEVEL_FIRST && levelNum < RT_CUSTOMLEVEL_FIRST + rt_newEpisodeLevelCount)
    {
        for (int i = levelNum + 1; i < RT_CUSTOMLEVEL_FIRST + rt_newEpisodeLevelCount; i++)
            if (RT_CustomLevelExists(i))
                return i;
    }
    return levelNum;  // the last one: the game ends
}

bool RT_IsLastLevel(void)
{
    if (RT_IsCustomLevel(rt_levelnum))
        return RT_NextCustomLevel(rt_levelnum) == rt_levelnum;
    return rt_levelnum == 27;
}

const char *RT_LevelName(int levelNum)
{
    if ((unsigned)levelNum < RT_BOARDNUM)
        return rt_level_names[levelNum];
    if (RT_IsCustomLevel(levelNum) && g_mapInfo[levelNum].name)
        return g_mapInfo[levelNum].name;
    return "";
}

int RT_SetUserMapLevel(const char *filename)
{
    char name[64];
    char const *base = filename;
    for (char const *p = filename; *p; p++)
        if (*p == '/' || *p == '\\')
            base = p + 1;
    Bstrncpyz(name, base, sizeof(name));
    if (char *dot = Bstrrchr(name, '.'))
        *dot = '\0';
    for (char *p = name; *p; p++)
        *p = Btoupper(*p);

    map_t &mi = g_mapInfo[RT_USERMAP_LEVEL];
    Xfree(mi.filename);
    mi.filename = Xstrdup(filename);
    Xfree(mi.name);
    mi.name = Xstrdup(name[0] ? name : "USER MAP");
    return RT_USERMAP_LEVEL;
}

//////////////////////////////////////////////////////////////////////////////////////////////////////
// console commands for map makers

struct RTDebugCam
{
    int active;
    vec3_t pos;
    fix16_t ang, horiz;
    int16_t sectnum;
};
static RTDebugCam rt_debugCam[MAXPLAYERS];  // one per split-screen view

void RT_DebugCamera(int viewer, vec3_t *pos, fix16_t *ang, fix16_t *horiz, int16_t *sectnum)
{
    if ((unsigned)viewer >= MAXPLAYERS || !rt_debugCam[viewer].active)
        return;

    RTDebugCam const &cam = rt_debugCam[viewer];
    *pos = cam.pos;
    *ang = cam.ang;
    *horiz = cam.horiz;
    int16_t s = cam.sectnum;
    updatesectorz(pos->x, pos->y, pos->z, &s);
    if (s < 0)
        updatesector(pos->x, pos->y, &s);
    if (s >= 0)
        *sectnum = s;
}

// dn64cam x y z ang [horiz [player]] | dn64cam off
static int osdcmd_dn64cam(osdcmdptr_t parm)
{
    if (parm->numparms >= 1 && !Bstrcasecmp(parm->parms[0], "off"))
    {
        int const viewer = parm->numparms > 1 ? Batol(parm->parms[1]) - 1 : -1;
        for (int i = 0; i < MAXPLAYERS; i++)
            if (viewer < 0 || i == viewer)
                rt_debugCam[i].active = 0;
        return OSDCMD_OK;
    }
    if (parm->numparms < 4)
        return OSDCMD_SHOWHELP;

    RTDebugCam cam;
    cam.pos.x = Batol(parm->parms[0]);
    cam.pos.y = Batol(parm->parms[1]);
    cam.pos.z = Batol(parm->parms[2]);
    cam.ang = fix16_from_int(Batol(parm->parms[3]) & 2047);
    cam.horiz = fix16_from_int(parm->numparms > 4 ? Batol(parm->parms[4]) : 100);
    int const viewer = parm->numparms > 5 ? Batol(parm->parms[5]) - 1 : -1;  // 1-based player, default all
    cam.sectnum = 0;
    updatesectorz(cam.pos.x, cam.pos.y, cam.pos.z, &cam.sectnum);
    if (cam.sectnum < 0)
        updatesector(cam.pos.x, cam.pos.y, &cam.sectnum);
    cam.active = 1;
    for (int i = 0; i < MAXPLAYERS; i++)
        if (viewer < 0 || i == viewer)
            rt_debugCam[i] = cam;
    OSD_Printf("dn64cam: %d %d %d ang %d horiz %d, sector %d\n", cam.pos.x, cam.pos.y, cam.pos.z,
               fix16_to_int(cam.ang), fix16_to_int(cam.horiz), cam.sectnum);
    return OSDCMD_OK;
}

// dn64warp x y z [ang]: moves player 1 there
static int osdcmd_dn64warp(osdcmdptr_t parm)
{
    if (parm->numparms < 3)
        return OSDCMD_SHOWHELP;
    int const playerNum = parm->numparms > 5 ? Batol(parm->parms[5]) - 1 : myconnectindex;
    if ((unsigned)playerNum >= (unsigned)ud.multimode)
        return OSDCMD_SHOWHELP;
    DukePlayer_t *const ps = g_player[playerNum].ps;
    if (ps->i < 0 || !(ps->gm & MODE_GAME))
        return OSDCMD_OK;

    vec3_t const pos = { Batol(parm->parms[0]), Batol(parm->parms[1]), Batol(parm->parms[2]) };
    int16_t sectnum = ps->cursectnum;
    updatesectorz(pos.x, pos.y, pos.z, &sectnum);
    if (sectnum < 0)
        updatesector(pos.x, pos.y, &sectnum);
    if (sectnum < 0)
    {
        OSD_Printf("dn64warp: %d %d is in no sector\n", pos.x, pos.y);
        return OSDCMD_OK;
    }

    ps->pos = ps->opos = pos;
    ps->bobpos.x = pos.x;
    ps->bobpos.y = pos.y;
    ps->vel.x = ps->vel.y = ps->vel.z = 0;
    ps->cursectnum = sectnum;
    if (parm->numparms > 3)
        ps->q16ang = ps->oq16ang = fix16_from_int(Batol(parm->parms[3]) & 2047);
    if (parm->numparms > 4)
    {
        ps->q16horiz = ps->oq16horiz = fix16_from_int(Batol(parm->parms[4]));
        ps->q16horizoff = ps->oq16horizoff = 0;
    }
    sprite[ps->i].x = pos.x;
    sprite[ps->i].y = pos.y;
    sprite[ps->i].z = pos.z + PHEIGHT;
    actor[ps->i].bpos = { sprite[ps->i].x, sprite[ps->i].y, sprite[ps->i].z };
    changespritesect(ps->i, sectnum);
    return OSDCMD_OK;
}

// dn64where [player]: where player 1 (or that player) is (to give dn64cam/dn64warp)
static int osdcmd_dn64where(osdcmdptr_t parm)
{
    int const playerNum = parm->numparms > 0 ? Batol(parm->parms[0]) - 1 : myconnectindex;
    if ((unsigned)playerNum >= (unsigned)ud.multimode)
        return OSDCMD_SHOWHELP;
    DukePlayer_t const *const ps = g_player[playerNum].ps;
    OSD_Printf("player %d: %d %d %d %d %d (sector %d, floor %d)\n", playerNum + 1, ps->pos.x, ps->pos.y, ps->pos.z,
               fix16_to_int(ps->q16ang) & 2047, fix16_to_int(ps->q16horiz), ps->cursectnum,
               ps->cursectnum >= 0 ? sector[ps->cursectnum].floorz : 0);
    return OSDCMD_OK;
}

// dn64actors: every enemy and player sprite: number, tile, sector, x y z, health (test aid)
static int osdcmd_dn64actors(osdcmdptr_t parm)
{
    UNREFERENCED_CONST_PARAMETER(parm);
    for (int32_t stat : { STAT_ACTOR, STAT_ZOMBIEACTOR, STAT_PLAYER })
        for (int32_t i = headspritestat[stat]; i >= 0; i = nextspritestat[i])
            OSD_Printf("actor %d: tile %d sector %d at %d %d %d health %d%s\n", i, (int32_t)sprite[i].picnum,
                       (int32_t)sprite[i].sectnum, (int32_t)sprite[i].x, (int32_t)sprite[i].y, (int32_t)sprite[i].z,
                       (int32_t)sprite[i].extra, stat == STAT_ZOMBIEACTOR ? " (asleep)" : "");
    return OSDCMD_OK;
}

// dn64walk <player> <tics> [forward [sideways]]: that player walks for that many tics (test aid)
static int32_t rt_walkTics[MAXPLAYERS];
static int16_t rt_walkFvel[MAXPLAYERS], rt_walkSvel[MAXPLAYERS];

static int osdcmd_dn64walk(osdcmdptr_t parm)
{
    if (parm->numparms < 2)
        return OSDCMD_SHOWHELP;
    int const playerNum = Batol(parm->parms[0]) - 1;
    if ((unsigned)playerNum >= (unsigned)ud.multimode)
        return OSDCMD_SHOWHELP;
    rt_walkTics[playerNum] = Batol(parm->parms[1]);
    rt_walkFvel[playerNum] = parm->numparms > 2 ? Batol(parm->parms[2]) : 40;
    rt_walkSvel[playerNum] = parm->numparms > 3 ? Batol(parm->parms[3]) : 0;
    return OSDCMD_OK;
}

void RT_TestInput(int playerNum, input_t *input)
{
    if ((unsigned)playerNum >= MAXPLAYERS || rt_walkTics[playerNum] <= 0)
        return;
    rt_walkTics[playerNum]--;
    // (as P_GetInput: the input's velocities are already turned to the map's x and y)
    int const ang = fix16_to_int(g_player[playerNum].ps->q16ang);
    int const f = rt_walkFvel[playerNum], s = rt_walkSvel[playerNum];
    input->fvel = mulscale9(f, sintable[(ang + 2560) & 2047]) + mulscale9(s, sintable[(ang + 2048) & 2047]);
    input->svel = mulscale9(f, sintable[(ang + 2048) & 2047]) + mulscale9(s, sintable[(ang + 1536) & 2047]);
}

// dn64fire <spark|rpg> [player]: that player fires a pistol shot or a rocket where they look (test aid)
static int osdcmd_dn64fire(osdcmdptr_t parm)
{
    if (parm->numparms < 1)
        return OSDCMD_SHOWHELP;
    int const playerNum = parm->numparms > 1 ? Batol(parm->parms[1]) - 1 : myconnectindex;
    if ((unsigned)playerNum >= (unsigned)ud.multimode || g_player[playerNum].ps->i < 0)
        return OSDCMD_SHOWHELP;
    A_Shoot(g_player[playerNum].ps->i, !Bstrcasecmp(parm->parms[0], "rpg") ? RPG : SHOTSPARK1);
    return OSDCMD_OK;
}

// dn64look [sky|fog|vox|slope|all 0|map]: prints what the map asks the renderer for; a part can be
// turned off and back to what the map says (test aid: frame rate with and without it)
static int osdcmd_dn64look(osdcmdptr_t parm)
{
    static char const *const names[4] = { "sky", "fog", "vox", "slope" };
    if (parm->numparms >= 2)
    {
        bool const off = Bstrcasecmp(parm->parms[1], "map") != 0 && Batol(parm->parms[1]) == 0;
        bool found = false;
        for (int i = 0; i < 4; i++)
            if (!Bstrcasecmp(parm->parms[0], names[i]) || !Bstrcasecmp(parm->parms[0], "all"))
                rt_lookOff[i] = off, found = true;
        if (!found)
            return OSDCMD_SHOWHELP;
        RT_UpdateMapLook();
    }
    rt_maplook_t const &m = rt_mapLookMap;
    rt_maplook_t const *const u = RT_MapLook();
    OSD_Printf("dn64look: sky picture %s (map: tile %d, ang %d, x%d, %d..%d degrees)\n", u->skyTile >= 0 ? "on" : "off",
               m.skyTile, m.skyAng, m.skyRepeat, m.skyBottom, m.skyTop);
    OSD_Printf("dn64look: fog %s (map: %s, colour %d %d %d, %d..%d)\n", u->fog ? "on" : "off", m.fog ? "on" : "off",
               m.fogColor[0], m.fogColor[1], m.fogColor[2], m.fogStart, m.fogEnd);
    OSD_Printf("dn64look: voxels %s (map: %s), sloped sprites %s (map: %s)\n", u->voxels ? "on" : "off", m.voxels ? "on" : "off",
               u->slopedSprites ? "on" : "off", m.slopedSprites ? "on" : "off");
    return OSDCMD_OK;
}

// dn64fps <seconds>: the frame rate over that many seconds, in the log (test aid)
static int osdcmd_dn64fps(osdcmdptr_t parm)
{
    RT_FpsMeasure(parm->numparms > 0 ? Batol(parm->parms[0]) : 5);
    return OSDCMD_OK;
}

// dn64kitrules [0|1|map]: the map kit rules off, on, or as the map says (test aid)
static int osdcmd_dn64kitrules(osdcmdptr_t parm)
{
    if (parm->numparms > 0)
        rt_kitRulesOverride = !Bstrcasecmp(parm->parms[0], "map") ? -1 : (Batol(parm->parms[0]) != 0);
    OSD_Printf("map kit rules: %s (map says %s)\n", RT_MapKitRules() ? "on" : "off", rt_mapKitRules ? "on" : "off");
    return OSDCMD_OK;
}

void RT_RegisterMapCommands(void)
{
    OSD_RegisterFunction("dn64cam", "dn64cam <x> <y> <z> <ang> [horiz [player]]: a fixed camera for screenshots, for every view or one player's (dn64cam off [player])", osdcmd_dn64cam);
    OSD_RegisterFunction("dn64warp", "dn64warp <x> <y> <z> [ang [horiz [player]]]: moves the player (1, or that one) there", osdcmd_dn64warp);
    OSD_RegisterFunction("dn64where", "dn64where [player]: prints the player's position, angle and horizon", osdcmd_dn64where);
    OSD_RegisterFunction("dn64actors", "dn64actors: prints every enemy and player: sector, position, health (test aid)", osdcmd_dn64actors);
    OSD_RegisterFunction("dn64walk", "dn64walk <player> <tics> [forward [sideways]]: that player walks (test aid)", osdcmd_dn64walk);
    OSD_RegisterFunction("dn64fire", "dn64fire <spark|rpg> [player]: a pistol shot or a rocket where the player looks (test aid)", osdcmd_dn64fire);
    OSD_RegisterFunction("dn64kitrules", "dn64kitrules [0|1|map]: the map kit rules off, on or as the map says (test aid)", osdcmd_dn64kitrules);
    OSD_RegisterFunction("dn64look", "dn64look [sky|fog|vox|slope|all 0|map]: what the map asks the renderer for; turns a part off or back as the map says (test aid)", osdcmd_dn64look);
    OSD_RegisterFunction("dn64fps", "dn64fps [seconds]: prints the frame rate measured over that time (test aid)", osdcmd_dn64fps);
}
