"""Player traps: places a player can walk into and the game then kills him without a reason he can see.

STARLIGHT MALL round 6b, play-test report 14 ("if I cross to this side in front it kills me"): the cinema roof's
parapet blocked from its own side only; the roof's walls into it did not.  Its west side was 192 units wide, so a
player stepping up onto it got his centre in, and there both its walls block within his box: the game's pushmove
cannot free him and P_QuickKill kills him as squished (source/rr/src/player.cpp, the squishPlayer test).

How the game moves a player (build/src/clip.cpp, the player's calls in player.cpp):
  clipmove   walldist 164, step up at most autostep (20 << 8).  It tests the walls of the player's sector and the
             sectors reached through walls that do not block, and only those whose front faces the player at the
             start of the move: a sector's own walls back to the one he comes from are not tested on the way in.
  pushmove   right after, walldist 164: every wall of those sectors whose front side meets the player's box (half
             size 164 - 4 = 160, clipinsideboxline() == 1) and that blocks pushes him off it; if he cannot be
             freed (32 pushes) the game kills him.
  A wall blocks if it is one-sided, has cstat & 1, or (cliptestsector) the next sector's floor is above the eye
  minus 4 << 8 or its ceiling below the eye plus 4 << 8 (the eye: PLAYER_HEIGHT over the floor).

player_traps(m) finds every sector S with an entry: a neighbour N whose wall into S does not block, S's floor at
most autostep over N's, while S's wall back to N blocks (else nothing new holds the player in S).  For those it
looks for a point of S where the player's box meets no blocking wall (pushmove's set); if there is none but there
is a point clipmove lets his centre reach from N (164 clear of the same walls, S's walls back to N left out), S is a
trap.  Points: a 16-unit grid (random points in big sectors, where a free one turns up at once).  Slopes are read
at the sector's reference height.  validate() reports every trap as an error."""
import random

from .builder import PLAYER_HEIGHT

WALLDIST = 164                 # clipmove's and pushmove's walldist for the player
BOX = WALLDIST - 4             # pushmove's box (clipinsidebox(walldist - 4))
AUTOSTEP = 20 << 8             # the player's step up
ZDIST = 4 << 8                 # clipmove / pushmove floor and ceiling distance
GRID = 16
MAX_GRID = 6000                # grid points per sector before random points are used


def _boxline(x, y, x1, y1, x2, y2, wd):
    """build's clipinsideboxline: 1 if the box of half size wd round (x, y) meets the segment with its centre in
    front of it, 2 behind, 0 not at all"""
    r = wd << 1
    x1 += wd - x
    x2 += wd - x
    if (x1 < 0 and x2 < 0) or (x1 >= r and x2 >= r):
        return 0
    y1 += wd - y
    y2 += wd - y
    if (y1 < 0 and y2 < 0) or (y1 >= r and y2 >= r):
        return 0
    x2 -= x1
    y2 -= y1
    if x2 * (wd - y1) >= y2 * (wd - x1):
        a = x2 * ((0 - y1) if x2 > 0 else (r - y1))
        b = y2 * ((r - x1) if y2 > 0 else (0 - x1))
        return 1 if a < b else 0
    a = x2 * ((r - y1) if x2 > 0 else (0 - y1))
    b = y2 * ((0 - x1) if y2 > 0 else (r - x1))
    return 2 if a >= b else 0


class _Map(object):
    def __init__(self, b):
        self.secs, self.walls = b['sectors'], b['walls']

    def own(self, k):
        s = self.secs[k]
        return range(s['wallptr'], s['wallptr'] + s['wallnum'])

    def seg(self, w):
        a = self.walls[w]
        q = self.walls[a['point2']]
        return (a['x'], a['y'], q['x'], q['y'])

    def blocks(self, w, eyez):
        a = self.walls[w]
        n = a['nextsector']
        if n < 0 or a['cstat'] & 1:
            return True
        return self.secs[n]['floorz'] < eyez + ZDIST or self.secs[n]['ceilingz'] > eyez - ZDIST

    def inside(self, k, x, y):
        c = 0
        for w in self.own(k):
            x1, y1, x2, y2 = self.seg(w)
            if (y1 > y) != (y2 > y) and x1 + (y - y1) * (x2 - x1) / float(y2 - y1) > x:
                c ^= 1
        return c == 1

    def points(self, k):
        segs = [self.seg(w) for w in self.own(k)]
        x0, x1 = min(s[0] for s in segs), max(s[0] for s in segs)
        y0, y1 = min(s[1] for s in segs), max(s[1] for s in segs)
        rng = random.Random(k)
        if ((x1 - x0) // GRID) * ((y1 - y0) // GRID) <= MAX_GRID:
            pts = [(x, y) for x in range(x0 + GRID // 2, x1, GRID) for y in range(y0 + GRID // 2, y1, GRID)]
            rng.shuffle(pts)
        else:
            pts = [(rng.randint(x0, x1), rng.randint(y0, y1)) for _ in range(MAX_GRID)]
        return [p for p in pts if self.inside(k, p[0], p[1])]


def player_traps(m):
    """[(sector index, sector name, (x, y) a point the player reaches, entry sector index)] for every sector a
    player can step into and not stand in (see the module's text)."""
    b = m.build()
    M = _Map(b)
    secs, walls = M.secs, M.walls
    out = []
    for k, s in enumerate(secs):
        fz, cz = s['floorz'], s['ceilingz']
        if fz - cz < (16 << 8):
            continue
        eyez = fz - PLAYER_HEIGHT
        entries = []
        for w in M.own(k):
            n, nw = walls[w]['nextsector'], walls[w]['nextwall']
            if n < 0 or nw < 0 or walls[nw]['cstat'] & 1:
                continue
            if secs[n]['floorz'] - fz > AUTOSTEP or secs[n]['floorz'] - secs[n]['ceilingz'] < PLAYER_HEIGHT:
                continue
            if M.blocks(w, eyez) and n not in entries:
                entries.append(n)
        if not entries:
            continue
        cand = list(M.own(k))
        for w in M.own(k):
            if not M.blocks(w, eyez):
                cand += list(M.own(walls[w]['nextsector']))
        blocking = [(w, M.seg(w)) for w in cand if M.blocks(w, eyez)]
        pts = M.points(k)
        segs = [sg for (_, sg) in blocking]
        if any(not any(_boxline(x, y, *sg, wd=BOX) == 1 for sg in segs) for (x, y) in pts):
            continue
        own = set(M.own(k))
        for n in entries:
            segs_n = [sg for (w, sg) in blocking if not (w in own and walls[w]['nextsector'] == n)]
            hit = next(((x, y) for (x, y) in pts if not any(_boxline(x, y, *sg, wd=WALLDIST) == 1 for sg in segs_n)),
                       None)
            if hit is not None:
                out.append((k, m.sectors[k].name, hit, n))
                break
    return out
