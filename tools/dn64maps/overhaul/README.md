Tools for the mall's graphics overhaul (newepisode-shared/newep-mall-overhaul-brief.md). All of them print
numbers only and write to `out/`: no ROM pixel is ever read into an output file.

| script | what it does |
| --- | --- |
| `texmetrics.py` | texture metrics for the mall's textures and the DN64 tiles (CSV files, numbers only) |
| `make_grp.py` | gives every mall texture a `grp` (surf / sign / sprite) in `assets/newepisode/mall/textures.json` |
| `gates.py` | the texture gates: pass rates per group, set medians, and which textures fail |
| `inventory.py` | the sector / wall / sprite budget per mall area, and every prop sprite over 256 units (`--diff OLD.txt`) |
| `recipes_check.py` | each `mapkit.recipes` construction: cost of one copy, 20 copies outdoors and indoors through the validator |
| `stress_map.py` | the stress map: 14 sector cars, a block taller than the sky, 6 buildings, 40 closed towers (`out/stress.map`) |

Order after changing textures: `make_grp.py` (new textures only), `texmetrics.py`, `gates.py`.

`out/` holds the round 0 baseline (gates, inventory, recipe costs) so later rounds can diff against it.
`out/` is gitignored (tools/dn64maps/.gitignore): the baseline files are force-added (`git add -f`).
The stress map is not packed: copy `out/stress.map` next to the game and start it with `-map stress.map`.
Its camera spots (`dn64cam x y z ang horiz`) are printed at the end of `stress_map.py`.
