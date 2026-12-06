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
  make_kit_look.py       draws the kit's sky picture, glass, panel and 3D props (tiles 21010-21023)
assets/newepisode/
  dn64newepisode.txt     episode name + levels (map, name, music)
  maps/<name>.map        written by build_all.py (committed: the pk3 is made from them)
  <kit|mall|jungle>/textures/<tile>_<name>.png    new tiles (kit 21000-21999, mall 22000-22999, jungle 23000-23999)
  <group>/textures.json  optional per-tile options (scale, offsets, animation), see pack.py;
                         animation: {"23030": {"anim": {"to": 23033, "speed": 6, "type": "fwd"}}} = frames
                         23030-23033, each 2^speed/120 s (speed 6 = 0.53 s); walls, floors and sprites
  <group>/voxels/<tile>_<name>.kvx   3D model (voxels) of that tile, see "Sky picture, colour fog, 3D props"
  <group>/voxels.json    optional voxel options: {"*": {"scale": 1}, "22100": {"scale": 0.5}}
```

`python tools/dn64maps/build_all.py [level ...]` rebuilds the maps and `dn64newepisode.pk3` (repo root,
committed; if two branches both change it, just rebuild it after merging). The pk3 is the release one: only
the maps named in `dn64newepisode.txt` and the textures and voxel models they use (the kit's test maps and
textures stay out; every PNG in the pk3 is decoded at every start). `--all` packs everything, for map kit tests. Previews land in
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
  `dn64newepisode.txt` (20334 = first `level` line), from any texture group (optional);
* maps saved by this kit carry a "map info" sprite (tile 21999, lotag 3) saying they follow the
  **map kit rules**: a silent SE 7 pair is a walk-through link (see "Several floors"). ROM boards and
  other user maps keep the game's own teleporters.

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
  sector on the middle of another's wall). Sectors must not overlap otherwise, unless they are on
  different layers: `layer=n` (default 0), see "Several floors".

**Wall style** `W(picnum, overpicnum=, shade=, pal=, cstat=, xpanning=, ypanning=, lotag=, hitag=,
extra=, xrepeat=, yrepeat=, scale=, units=, cstat_add=, cstat_remove=, restart=)`: only what you give
overrides (map default < sector < edge < facing/between rules). `units=512` (or `(across, up)`): one
texture repeat covers that many xy units, whatever the tile size (mixes ROM and new tiles evenly).
cstat flags: `W_BLOCK, W_SWAPBOTTOM, W_ALIGNBOTTOM, W_XFLIP, W_MASKED, W_ONEWAY, W_HITSCAN, W_TRANS,
W_YFLIP, W_TRANS2`. `m.style_between(a, b, W(...))`: the walls of sector a facing sector b.

**Sprites.** `m.sprite(x, y, picnum, z=None, **fields)`: z=None puts it on the floor (`z_offset=`
adds). Fields: `cstat, shade, pal, clipdist, xrepeat, yrepeat, xoffset, yoffset, ang, lotag, hitag,
extra, xvel, yvel, zvel, statnum`. cstat: `S_BLOCK, S_TRANS, S_XFLIP, S_YFLIP, S_WALL, S_FLOOR,
S_ONESIDED, S_CENTER, S_HITSCAN, S_TRANS2, S_INVISIBLE`. Sector found from the position; where
layers overlap give `layer=n` (or `z=`), else it goes into the lowest layer (validate warns).
`enemy(m, x, y, T.LIZTROOP, ang)`, `item(m, x, y, T.SHOTGUNSPRITE)` use the ROM maps' sizes.

**Starts.** `m.start(x, y, ang)` player 1; `m.coop_start(x, y, ang)` (APLAYER lotag 1),
`m.dm_start(x, y, ang)` (APLAYER lotag 0, Duke Match spawns). All take `layer=` (and `z=`) where layers
overlap.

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
| `bridge(m, p0, p1, width, z, picnum=T.METAL_PLATE, tile_units=512, hitscan=True)` | walkable gallery / catwalk / bridge of floor sprites over open space |
| `walk_link(m, outline, offset, floor_z, ceil_z, dest_floor_z=, dest_ceil_z=)` | walk-through link to a floor elsewhere in the plan (silent SE 7 pair) |
| `secret(sector)` | secret place (lotag 32767) |
| `new_channel()` | a free lotag/hitag channel |

**Output.** `m.validate()` (errors: overlaps, crossing walls, unlinked shared edges within a layer,
holes touching outlines, floor above ceiling, limits, sprites outside sectors, unknown tiles),
`m.preview('x.png', layer=None)` (top-down: floors by height, white = solid walls, red = two-sided,
cyan = masked, orange = opening to another layer; dots: red enemies, green items, yellow markers, cyan
starts; `layer=n`: that layer only; build_all also writes `<name>_layer<n>.png` when there are
several), `m.save('x.map')`. `read_map(path)` reads a v7 map back. `mapkit.API_VERSION` is 3 (2: layers,
`bridge`, `walk_link`; 3: `sky_picture`, `fog`, `render_features`, `sloped_sprite`, `ramp_sprite`,
`Voxels`); scripts written for 1 and 2 work unchanged.

## Several floors (rooms above rooms)

Build v7 has no real room over room, but sectors may overlap in the plan: the game follows sectors
through their walls, so two rooms in the same place work as long as each is reached through its own
walls. Checked in game with `levels/layertest.py` (layertest.map): an atrium with a ground-floor shop,
an upper shop above it and above the ground-floor back room, a gallery of floor sprites, walk links.

* **`layer=n`** on a sector (default 0) lets it overlap sectors of other layers. validate() checks
  overlaps, crossing walls and unlinked shared edges within each layer only.
* **Links between layers.** Shared edges link within a layer; between layers they link where the two
  sectors' floor-to-ceiling spans overlap at that edge (the top step of a stair to the upper floor, an
  upper shop's front opening onto a tall atrium). **A Build wall opens into one sector only**: where
  it could open into two (one per layer), its own layer wins and the other side stays solid (an
  "info" line says so). So two floors' rooms can't open onto the same tall space through the same
  piece of wall: stagger the openings (upper shop fronts above solid wall, ground shop fronts below
  solid wall), or stop the other floor's room 128 units short of that wall. layertest does both.
* **Rendering.** The DN64 renderer draws with a depth buffer: both floors may be seen at once
  (from the atrium: the ground shop and the upper shop over it in one view, checked). Nothing of one
  floor shows through the other. (The Build software renderer would break there, but new-episode
  levels are always drawn by the DN64 renderer.)
* **Staying on one's floor.** Walking, falling, floor/ceiling heights, hitscan, enemy sight and
  explosions go from sector to sector through walls, so they keep to the right floor. Checked: pistol
  shots and a rocket fired down at the upper shop's floor neither hurt nor wake the enemy straight
  below (who is hit when shot from its own floor); enemies leave the upper shop by its front, walk the
  gallery, climb the stairs; 4-player split-screen with player 3 in the upper shop and player 4
  straight below in the ground room.
* **The rule.** Give rooms that overlap floor-to-ceiling spans that don't overlap at the same place
  (layertest: ground 0..-14336, upper -16384..-30720), and reach each through its own walls. Sector
  lookups that know the height use it; the others start from the current sector and its neighbours,
  so they find the right floor unless something jumps across several sectors in one tic (only a
  whole-map search, which takes the highest-numbered sector there, could then pick the wrong floor).
* Cosmetic: the automap draws both floors on top of each other; the split-screen teammate labels
  (P2, P3...) show through floors as they do through walls.

**Sprite bridges** (`bridge()`): floor-aligned, blocking, two-sided sprites, one per 512x512
(tile_units), over open space; the sector below keeps its own floor. Checked: players stand and walk on
it, fall off its sides, walk from it into a room whose floor is at its height, are stopped by walls
above a lower opening; enemies walk on it and climb stairs onto it; items rest on it; drawn from above
and below. Under it, its height is the ceiling. Budget: 60 sprites for a 2048x7680 gallery (4096
sprites per map). The game's own `METAL_PLATE` (216) or any 64x64 tile; no railing is added.

**Walk links** (`walk_link()`): two strip sectors of the same shape, one here and one moved by
`offset` (another place of the plan, any floor height), with a silent SE 7 pair on their floors. Under
the map kit rules you come out on the same spot of the other strip, facing the same way, at the same
height above the floor, and walk on; you must step off the strip before it can take you back (so it
works both ways). Checked both ways. Enemies go through when no player stands on either strip, shots
fly through. The view into a strip shows this side's rooms, so put the strips where the view beyond
them looks the same on both sides (round a corner, in a doorway). Without the map kit rules (ROM
boards, other maps), or if that spot is outside the other strip, a silent SE 7 snaps you to the
other SE sprite and turns you to its angle (checked: in a corridor you end up facing the wall).
A classic SE 7 *not* on the floor (sprite near eye height, as the ROM uses between stacked rooms)
also moves you to the same spot, but one way only, and its far sprite must sit at least 6144+1024
above the eye height there (floor - 9984), or it throws you straight back and can push you out of the
map: prefer `walk_link`.

## Sky picture, colour fog, 3D props, sloped sprites

New-episode maps can ask the DN64 renderer for four looks the ROM levels never had. Each is off unless
the map asks for it (a map info sprite, written by the calls below), and the renderer only looks for
them in new-episode levels and user maps: the ROM levels draw exactly as before.

| call | what the map gets |
|---|---|
| `sky_picture(m, tile, ang=0, repeat=1, top=90, bottom=-90)` | the open sky (sectors with `sky()`) is a true-colour picture on a sphere round the eye, turning with the view (yaw and pitch), instead of the two-colour gradient. `tile`: a tile with a texture in `<group>/textures/` (kit: 21010). 90/-90: an equirectangular picture (width = 2 x height, 360 x 180 degrees); other `top`/`bottom`: a strip of skyline (its top and bottom rows repeat above and below). `ang`: the Build angle the picture's left edge faces; `repeat`: times round the horizon |
| `fog(m, (r, g, b), end, start=0)` | everything fades toward that colour from `start` to `end` (Build units from the eye, in 3D) instead of the fade to black: walls, floors, ceilings, sprites, 3D props. Shade -1 or less (lit signs, lamps) stays full bright and unfogged. The sky is not fogged: use the sky's horizon colour |
| `render_features(m, voxels=True, sloped_sprites=True)` | `voxels`: sprites whose tile has a voxel model are drawn as that model; `sloped_sprites`: sprites with cstat 48 are drawn sloped |
| `sloped_sprite(m, x, y, z, picnum, slope, ang=0, cstat=0, ...)` | a floor sprite tilted by `slope` (heinum: 4096 = 45 degrees, `heinum(degrees)` converts; > 0 rises toward `ang`); `z`: its height at (x, y), its middle |
| `ramp_sprite(m, (x0, y0, z0), (x1, y1, z1), width, picnum, cstat=0, ...)` | a sloped sprite from the edge through p0 to the edge through p1: a leaning glass pane, a fallen panel, a plank ramp (repeats fitted to the tile) |

Other editors: the map info sprites are tile 21999 sprites anywhere in the map (removed at load, read
again from the .map when a saved game is loaded). Lotag 4 sky picture: hitag tile, ang, xvel repeat,
yvel top and zvel bottom degrees (both 0: 90/-90). Lotag 5 fog: xvel/yvel/zvel colour, extra start/16,
hitag end/16. Lotag 6 features: xvel bit 1 voxels, bit 2 sloped sprites. (Lotags 1-2: sky colours,
3: kit rules.)

**Sloped sprites.** Build's own: cstat 48, the heinum in xoffset (low byte) and yoffset (high byte).
The picture lies on the slope: its width across `ang`, its height along `ang`, each texel xrepeat/4
(yrepeat/4) units measured flat, seen from above (a steep pane stretches its picture upwards).
`S_BLOCK`: players and enemies stand and walk on it (checked: up a plank ramp onto a platform);
`S_ONESIDED`: seen from above only (from below with `S_YFLIP`). Without
`render_features(sloped_sprites=True)` cstat 48 sprites are drawn as the old renderer did (wrong).

**3D props (voxels).** `mapkit.Voxels` builds a model and writes it as a KVX file:

```python
v = Voxels(32, 32, 32)                      # sizes in voxels: x, y, z
v.box(0, 0, 0, 32, 32, 32, (164, 122, 70))  # end-exclusive; colour: (r, g, b), f(x, y, z) -> colour, or None (empty)
v.cylinder(16, 16, 8.5, 0, 24, colour); v.sphere(16, 16, 20, 6, colour); v.set(x, y, z, colour)
v.save('assets/newepisode/kit/voxels/21022_kit_crate.kvx', png='assets/newepisode/kit/textures/21022_kit_crate.png')
```

* Axes (checked in game): x points where the sprite faces (its `ang`), y to its right (angle + 512),
  z up (0 = bottom, which sits on the sprite's z). Pivot: the middle of the model's footprint.
* Size: one voxel = repeat/4 units (xrepeat across, yrepeat up) times the `scale` from voxels.json:
  32 voxels at repeat 48 are 384 units (6144 z units). A player's eye is about 9984 z units up.
* Up to 256 colours per model. `save(..., png=...)` also writes the model's front view, which must be
  the tile's picture in `textures/` (pack.py refuses the model without it): the game takes the prop's
  size from it, and draws it where voxels are off.
* Shading: the sprite's shade (or its sector's), the fog, and fixed face brightness (tops bright).
  Translucent with `S_TRANS`; `S_YFLIP` upside down. Models are made into meshes once at start-up.

Kit test tiles: 21010 sky picture, 21011 glass, 21012 broken panel, 21020 bench, 21021 planter,
21022 crate, 21023 litter bin (`make_kit_look.py`); test map `levels/looktest.py`.

## Parallax skies and closed sectors (two rules from the mall)

**A block's sky at or above the highest eye that sees it.** A parallax ceiling (`sky()`) that is lower
than the eye looking at it is drawn as sky over its own sector and over everything behind it: the
sector and the scene beyond it vanish behind a flat patch of sky. Outdoors every block (a building, a
roof volume, a truck box) has its own parallax ceiling, so a block that can be seen from somewhere high
(a roof, a gallery, a stair landing) needs its sky at the height of the highest eye that sees it, or
above. In STARLIGHT MALL, from the laundromat's roof (eye at z -44360) every block whose sky sat 1024
over its own roof painted sky over the street behind it; `bldg()` now gives a block its sky at
`min(-h - 1024, SKYZ)` (the map's sky height unless the block itself is taller), and the yards seen from
the roof take `SKYZ`. Check from the highest places a player can stand, not just from the street.

**Closed separators: only when taller than every eye, with nothing taller behind them.** A closed
sector (one whose floor meets its ceiling with equal slopes, or a hole loop (`holes=[...]`, walls
with no sector behind them); a raised `blk()` is open and is scanned) ends the renderer's scan in plan view:
nothing behind it is drawn. That can cut what an expensive view draws, but only if the sector is
higher than every eye that sees it **and** nothing behind it is higher than it; otherwise it leaves
holes, and if its sky is below an eye, that eye sees sky drawn over it and over everything behind it
(the rule above). Round 4 of the mall put a closed sector between the two flights of an outdoor fire
stair to save frames; its sky was at its floor (z -36864), about 7500 below the eyes on the roof and
the landing, and those views showed holes. The stair is now one straight run, seen end-on from the
roof, with no closed sector.

**One open area, one sector: no portal ladders.** The portal scan (`RT_ScanSector`) marks a wall done
only when the wall lies wholly inside the clip window, and it enters a sector again through every
portal that opens a new window onto it. So an open area split into adjacent open sectors (steps side by
side, a row of skylight holes, bands of light, strips of floor) is a ladder of portals whose paths are
scanned again and again, from every view that sees across it. Never split one open area into adjacent
open strips: use one sector per opening (a sloped ramp for a run of steps, one sector for a gap in a
skylight however many panes it spans), and if the shading must vary, vary it with the texture or with
sprites. Each sector also costs on its own, whatever its size: in the mall's atrium a skylight gap cost
about 0.15 ms a view (its 4 walls and the 4 it cuts in the cell round it). Measured in STARLIGHT MALL:
round 4 put two flights of a fire stair side by side (now one sloped run); round 5 cut the atrium
skylight's broken panes as 14 strips 512 wide, open to each other, and the four-player atrium view went
from 88 to 64 fps (80 with no gaps at all, 72 with one sector a gap); round 5b merged the gaps into four
bigger ones (DESIGN.md, round 5b, has the numbers).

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
* `dn64warp x y z [ang [horiz [player]]]`: moves player 1 or that one (z = eye height, about
  floor - 9984; horiz 100 = level, lower = looking down).
* `dn64where [player]`: prints the player's position, angle, horizon and sector.
* `dn64actors`: every enemy and player: sprite number, tile, sector, position, health ("asleep" =
  not woken yet).
* `dn64walk player tics [forward [sideways]]`: that player walks (40 = walking speed; sideways > 0 =
  left).
* `dn64fire spark|rpg [player]`: a pistol shot or a rocket where the player looks.
* `dn64kitrules [0|1|map]`: the map kit rules off, on, or as the map says.
* `dn64look [sky|fog|vox|slope|all 0|map]`: turns a look the map asked for off (0) or back to what the
  map says (map); without arguments prints the map's sky picture, fog and features.
* `dn64fps [seconds]`: frame rate over that time (5 s) in the log. Use `r_vsync 0` and `r_maxfps -2`
  first (`r_maxfps 0` caps at 1000).
* `gamefunc_Open`, `gamefunc_Crouch`: press a button once (the very first press after start is
  lost: do a dummy one first).
* `screenshot`, `god`, `give weapons`. `-q4 -c2` = 4-player split-screen co-op.

The kit's own test: `levels/testmap.py` (kittest.map): stairs and a lift between two heights, a door,
a switch door, a glass window, deep and shallow water, a ramp, a pillar, a fenced cage, custom wall,
floor, face, translucent, wall and floor sprites, an animated wall and sprite (21006-21009), enemies,
items, a secret, an exit, an open sky. `levels/looktest.py` (looktest.map): sky picture, colour fog,
3D props, a glass balustrade, a plank ramp and fallen panels (sloped sprites), a long hall with a full
bright and a normal sign at its end (fog).

## Known limits

* Split-screen co-op players all start at player 1's start (as on the ROM maps).
* Switch logic is tied to the ROM switch tiles (DIPSWITCH, HANDSWITCH, ...): new tiles can't be switches.
* Room over room: only as overlapping layers (see "Several floors"); no wall can open into both.
* One floor/ceiling triangle can cover about 900 texels across (15000 units with 16 units per texel,
  half that with `SMOOSH`): bigger floors get extra triangles, and long walls extra corners, at load
  time (the same on both sides of a wall, so no cracks). The 255-triangle limit counts those too; the
  game log says which sector goes over it ("needs more than 255 triangles"): split that sector.
* x and y must stay within -65536..65535 (`validate()` checks it; the game refuses the map otherwise).
* Rotating sectors (SE 0) and swinging doors (SE 11) with RELATIVE floors/ceilings can hold 1024
  floor+ceiling vertices in all (3 per triangle): one that doesn't fit stays still (the log says so).
* A user map (level 63) saved and loaded in a later session can't be restarted after dying (episode
  levels can).
* Sky picture: not fogged; sides powers of two; drawn as a 32 x 16 sphere (fine for skies, too coarse
  for a picture with straight lines close to the poles).
* Fog on face sprites (enemies, items) is one amount per sprite (from its middle), not per pixel.
* Voxel props: no collision shape of their own (blocking uses the tile picture's size, like any face
  sprite); no back-face culling (models are small: a few hundred faces each).
