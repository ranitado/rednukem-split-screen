# dn64maps: new Duke Nukem 64 levels from Python

Build levels for the DN64 (REALITY) mode of Rednukem as standard **Build v7 `.map`** files, described in
Python (3.8+, Pillow only), packed with their textures into **`dn64newepisode.pk3`**, which the game loads
at start-up on Windows and UWP/Xbox.

```
tools/dn64maps/
  mapkit/            the library (from mapkit import *)
  levels/            one script per level: build() -> Map   (testmap.py = the kit's test level)
  build_all.py       builds levels/*.py (validate, save, preview) and packs the pk3
  pack.py            assets/newepisode/ -> dn64newepisode.pk3
  make_kit_textures.py   draws the kit's own test textures (tiles 21000-21009)
assets/newepisode/
  dn64newepisode.txt     episode name + levels (map, name, music)
  maps/<name>.map        written by build_all.py (committed: the pk3 is made from them)
  <kit|mall|jungle>/textures/<tile>_<name>.png    new tiles (kit 21000-21999, mall 22000-22999, jungle 23000-23999)
  <group>/textures.json  optional per-tile options (scale, offsets, animation), see pack.py;
                         animation: {"23030": {"anim": {"to": 23033, "speed": 6, "type": "fwd"}}} = frames
                         23030-23033, each 2^speed/120 s (speed 6 = 0.53 s); walls, floors and sprites
```

`python tools/dn64maps/build_all.py [level ...]` rebuilds the maps and `dn64newepisode.pk3` (repo root,
committed; if two branches both change it, just rebuild it after merging). Previews land in
`tools/dn64maps/out/` (not committed).

API version 1. From now on the API only grows: names and meanings stay.

## What the game does with a .map (engine side)

`source/rr/src/n64/reality_usermap.cpp`. In DN64 mode a level can be a `.map` instead of a ROM board:
the loader reads it with the normal Build loader and builds the N64 data the DN64 renderer needs:
floor/ceiling triangles for every sector (any shape, holes, several loops), texture coordinates that
match the ROM maps' floor mapping (calibrated on all 34 boards: panning, swap, flips, relative
alignment, double density, slopes), the sky colours and the player starts. Level-number tables
(names, music, per-level fixes, Survival/Duke Match patches, best times) are never read for these
levels. Savegames hold the whole level, so they work as for ROM levels.

* episode levels are game levels 34-41 (from `dn64newepisode.txt`), a user map is level 63;
* `-map file.map` on the command line, or `map file.map` in the console, plays any map (from the game
  folder or a pk3); split-screen players stay in the game;
* the level end (nuke button) goes to the next episode level; after the last one the episode ends
  and the game goes back to the main menu (also in split-screen co-op);
* New Game: once at least one map of `dn64newepisode.txt` is in the pk3, Single Player and the co-op
  player count go on to "Select An Episode" (Duke Nukem 64 / the episode name) before the skill;
  without any of its maps New Game is as before. Levels whose map is missing are skipped;
* the in-game Levels screen of the new episode lists its levels reached so far (episode name, Level 1,
  2...; secrets, babes, best time); its picture is tile 20334 + the level's place in
  `dn64newepisode.txt` (20334 = first `level` line), from any texture group (optional).

## Units and conventions (Build)

* x grows east, **y grows south**; 1 xy unit = 16 z units; **z grows downwards** (`floor=0, ceil=-16384`
  is a room 1024 xy units high). Angles: 0..2047, 0 = east, 512 = south, 1024 = west, 1536 = north.
* Player: eye about 10240 (40<<8) above the floor; walks up steps of up to 5120 (20<<8) z (1024 in
  water); needs about 11264 of headroom. ROM rooms: 8192-16384 high, stairs 1024-2048 per step.
* Walls: texture repeats are computed from the wall length (square texels, 16 xy units per texel at
  `scale=1`, a 64-wide tile repeats every 1024 units) and continue along each loop.
  Floors/ceilings: 16 xy units per texel (8 with `SMOOSH`).
* ROM tiles by number only (`mapkit.tiles`, catalogue: `..\newepisode-shared\tiles\`, private).
  New tiles are true colour (packed as hightile `texture`), alpha = transparent. A 64x64 PNG with
  `"scale": 2` in textures.json becomes a 128x128 Build tile, like the ROM walls stored at 64x64.
* DN64 renderer limit: **255 triangles per floor/ceiling** (about 250 walls per sector); `validate()`
  checks it. Max 1024 sectors, 8192 walls, 4096 sprites (v7).

## The API in brief

```python
from mapkit import *          # Map, W, Surface, rect, constructs, tiles as T, flag constants

m = Map('newep1', wall=W(T.BRICK), floor_tex=T.GREY_FLOOR, ceil_tex=T.CONCRETE)   # defaults
```

**Sectors.** `m.sector(outline, floor, ceil, **kw) -> Sector`
* `outline`: list of `(x, y)` (any orientation; integers). `rect(x1, y1, x2, y2)`, `regular_polygon(...)`.
* `floor` / `ceil`: a z, or `Surface(z, picnum, shade, pal, xpan, ypan, stat, heinum)`.
  `stat` flags: `PARALLAX, SWAPXY, SMOOSH, XFLIP, YFLIP, RELATIVE` (SLOPED is set for you).
  Slopes: `Surface(z).slope_to((x, y), z2)` (z along the sector's first wall, z2 at the point), or `heinum`.
* `wall=W(...)`: the sector's walls. `walls={edge_index: W(...)}`: per edge (edge i = point i -> i+1).
  `sec.set_wall(a, b, W(...))` styles the edge between points a and b.
* `holes=[outline, ...]`: solid pillars. **A sector drawn inside another is cut out of it by itself**
  (pool, platform, cage, stairs against a wall...): a hole, or a notch where it touches the outline.
  Under an open sky it gets the sky too when its ceiling is at the same height and has no texture given.
* `first_wall=i`: which edge is the first wall (slope hinge, RELATIVE alignment).
* `lotag, hitag, extra, visibility, name`; `facing=W(...)` styles the walls of other sectors that face
  this one (door pictures).
* Shared edges are linked into two-sided walls automatically, also at T-junctions (a corner of one
  sector on the middle of another's wall). Sectors must not overlap otherwise.

**Wall style** `W(picnum, overpicnum=, shade=, pal=, cstat=, xpanning=, ypanning=, lotag=, hitag=,
extra=, xrepeat=, yrepeat=, scale=, units=, cstat_add=, cstat_remove=, restart=)`: only what you give
overrides (map default < sector < edge < facing/between rules). `units=512` (or `(across, up)`): one
texture repeat covers that many xy units, whatever the tile size (mixes ROM and new tiles evenly).
cstat flags: `W_BLOCK, W_SWAPBOTTOM, W_ALIGNBOTTOM, W_XFLIP, W_MASKED, W_ONEWAY, W_HITSCAN, W_TRANS,
W_YFLIP, W_TRANS2`. `m.style_between(a, b, W(...))`: the walls of sector a facing sector b.

**Sprites.** `m.sprite(x, y, picnum, z=None, **fields)`: z=None puts it on the floor (`z_offset=`
adds). Fields: `cstat, shade, pal, clipdist, xrepeat, yrepeat, xoffset, yoffset, ang, lotag, hitag,
extra, xvel, yvel, zvel, statnum`. cstat: `S_BLOCK, S_TRANS, S_XFLIP, S_YFLIP, S_WALL, S_FLOOR,
S_ONESIDED, S_CENTER, S_HITSCAN, S_TRANS2, S_INVISIBLE`. Sector found from the position.
`enemy(m, x, y, T.LIZTROOP, ang)`, `item(m, x, y, T.SHOTGUNSPRITE)` use the ROM maps' sizes.

**Starts.** `m.start(x, y, ang)` player 1; `m.coop_start(x, y, ang)` (APLAYER lotag 1),
`m.dm_start(x, y, ang)` (APLAYER lotag 0, Duke Match spawns).

**Sky.** `sky(sector)` opens the ceiling (parallax): DN64 draws its gradient there.
`m.sky_colors((r, g, b), (r, g, b))`: first colour at the top of the sky, second towards the horizon
(default: Hollywood Holocaust's). Saved as two invisible "map info" sprites (tile 21999) that the
loader reads and removes. Every sector under the sky needs a parallax ceiling (inner sectors get it
when their ceiling is at the sky's height and has no texture given; else call `sky()` on them).

**Constructs** (all return what they made; DN64 ROM conventions):

| helper | what |
|---|---|
| `door(m, outline, floor_z, tex=, track=, speed=176, autoclose=128, sound=129, channel=None)` | ceiling door (lotag 20) between two rooms: use key, or a switch on `channel` |
| `lift(m, outline, low_z, high_z, ceil_z, tex=, start_high=False, side=, channel=None)` | platform (lotag 17) between a low and a high neighbour |
| `elevator(m, outline, floor_z, ceil_z, ...)` | cabin (lotag 18): floor and ceiling move together |
| `stairs(m, p0, p1, width, z0, z1, steps, ceil, riser=W(...))` | a straight flight of step sectors from p0 to p1 |
| `ramp(m, outline, edge, z_low, z_high, ceil, ceil_slope=None)` | sloped floor (and ceiling) rising away from `edge` |
| `window(m, outline, sill_z, top_z, glass=True)` | window sector; breakable glass on one pane (`'both'`, `False`) |
| `masked(m, a, b, picnum, block=True, translucent=False)` | see-through wall (fence, railing, grille) between two sectors |
| `shallow_water(m, outline, floor_z, ceil_z)` | wading water (lotag 1) |
| `deep_water(m, outline, surface_z, ceil_z, bottom_z, under_offset)` | divable water: surface + underwater copy at an empty place, SE 7 pair |
| `wall_sprite(m, a, b, picnum, z, t=0.5)` | flat sprite on wall a-b, facing into the sector |
| `switch(m, a, b, channel, z, picnum=T.DIPSWITCH)` | wall switch (sprite) operating `channel` |
| `exit_button(m, a, b, z, secret_level=None)` | nuke button: level end |
| `secret(sector)` | secret place (lotag 32767) |
| `new_channel()` | a free lotag/hitag channel |

**Output.** `m.validate()` (errors: overlaps, crossing walls, unlinked shared edges, holes touching
outlines, floor above ceiling, limits, sprites outside sectors, unknown tiles), `m.preview('x.png')`
(top-down: floors by height, white = solid walls, red = two-sided, cyan = masked; dots: red enemies,
green items, yellow markers, cyan starts), `m.save('x.map')`. `read_map(path)` reads a v7 map back.

## Example

```python
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from mapkit import *

def build():
    m = Map('mylevel', wall=W(T.TECH_WALL), floor_tex=T.GREY_FLOOR, ceil_tex=T.CONCRETE)
    hall = m.sector(rect(0, 0, 4096, 4096), floor=0, ceil=-16384, holes=[rect(1792, 1792, 2304, 2304)])
    yard = m.sector(rect(4224, 0, 8192, 4096), floor=-2048, ceil=-24576)
    sky(yard)
    door(m, rect(4096, 1536, 4224, 2560), floor_z=0, tex=T.DOORTILE5)   # links hall and yard
    # stairs along the yard's south wall up to a ledge in its corner: drawn inside the yard, they are
    # cut out of it automatically, and get its sky (same ceiling height, no ceiling texture given)
    stairs(m, (5000, 3712), (6024, 3712), 768, -3072, -6144, 4, ceil=-24576)
    m.sector(rect(6024, 3328, 8192, 4096), floor=-6144, ceil=-24576)
    shallow_water(m, rect(6000, 1500, 7500, 2800), floor_z=-1536, ceil_z=-24576)
    exit_button(m, (8192, 1024), (8192, 3072), z=-2048 - (20 << 8))
    enemy(m, 6000, 1000, T.PIGCOP, ang=1024)
    item(m, 1000, 1000, T.SHOTGUNSPRITE)
    m.start(512, 512, ang=0)
    m.sky_colors((90, 120, 255), (255, 200, 120))
    return m
```

Put it in `tools/dn64maps/levels/mylevel.py`, run `python tools/dn64maps/build_all.py mylevel`, then
play it with `rednukem.exe -map mylevel.map` (pk3 next to the exe). For an episode level, name the map
as in `assets/newepisode/dn64newepisode.txt`.

## Testing in game

Console commands (also `-svcmd "@seconds,command"` on the command line):
* `dn64cam x y z ang [horiz [player]]`: fixed camera for screenshots (horiz 100 = level, lower =
  looking down); per split-screen player with the 6th argument; `dn64cam off [player]`.
* `dn64warp x y z [ang]`: moves player 1 (z = eye height, about floor - 9728).
* `dn64where`: prints player 1's position, angle, horizon and sector.
* `gamefunc_Open`, `gamefunc_Crouch`: press a button once (the very first press after start is
  lost: do a dummy one first).
* `screenshot`, `god`, `give weapons`. `-q4 -c2` = 4-player split-screen co-op.

The kit's own test: `levels/testmap.py` (kittest.map): stairs and a lift between two heights, a door,
a switch door, a glass window, deep and shallow water, a ramp, a pillar, a fenced cage, custom wall,
floor, face, translucent, wall and floor sprites, an animated wall and sprite (21006-21009), enemies,
items, a secret, an exit, an open sky.

## Known limits

* Split-screen co-op players all start at player 1's start (as on the ROM maps).
* Switch logic is tied to the ROM switch tiles (DIPSWITCH, HANDSWITCH, ...): new tiles can't be switches.
* Sector-over-sector (room over room in one place) is not possible (Build v7).
* One floor/ceiling triangle can cover about 900 texels across (15000 units with 16 units per texel,
  half that with `SMOOSH`): bigger floors get extra triangles, and long walls extra corners, at load
  time (the same on both sides of a wall, so no cracks). The 255-triangle limit counts those too; the
  game log says which sector goes over it ("needs more than 255 triangles"): split that sector.
* x and y must stay within -65536..65535 (`validate()` checks it; the game refuses the map otherwise).
* Rotating sectors (SE 0) and swinging doors (SE 11) with RELATIVE floors/ceilings can hold 1024
  floor+ceiling vertices in all (3 per triangle): one that doesn't fit stays still (the log says so).
* A user map (level 63) saved and loaded in a later session can't be restarted after dying (episode
  levels can).
