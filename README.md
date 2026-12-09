# Rednukem Split-Screen

Rednukem Split-Screen is a source fork of Rednukem/NBlood adding local split-screen support for Duke Nukem 64, on PC and on Xbox Series X|S (Developer Mode).

Current release: `v0.12`

## Features

* Single player and local split-screen co-op modes.
* 2, 3, and 4 player split-screen rendering.
* Gamepad player assignment and basic join/disconnect support.
* Per-player simplified in-game setup menus for extra players.
* Local Duke Match for 1 to 4 players with up to 10 Duke Bots, and Time Limit, Kill Count and Survivor matches.
* Experimental Survival mode: 1 to 4 players fight 10 waves of enemies on a Duke Match map, with shared lives.
* Duke Match and Survival maps include cut-down versions of Hollywood Holocaust and Gun Crazy.
* Duke Match and Survival also offer STARLIGHT MALL, an early alpha of a new map made for this mod (an abandoned shopping mall).
* Optional side-by-side split for 2 players (Display Setup, 2P Split).
* Each player's settings (name, color, auto run, sensitivity, ...) are remembered by player number.
* Split-screen HUD, weapon positioning, and audio/input work in progress.
* Optional level music, taken from your own Duke Nukem 3D data (see [Music](#music-optional)).
* Runs on Xbox Series X|S in Developer Mode, with up to 4 controllers (tested on Xbox Series S).
* In-game update check in `Game Setup` (Windows).

## The ROM you need

The mod needs your own Duke Nukem 64 ROM (a dump of the Nintendo 64 cartridge). It is not included.

* **Region:** USA or Europe. The French version is not supported.
* **Format:** `.z64`, `.v64` or `.n64`, exactly 8 MB (8,388,608 bytes). If it is inside a `.zip` or
  `.7z`, extract it first.
* **Name:** any. Usual names are `Duke Nukem 64 (USA).z64`, `Duke Nukem 64 (Europe).z64`,
  `Duke Nukem 64 (U) [!].z64` and `Duke Nukem 64 (E) [!].z64`.

## Installing on Windows

1. Extract `rednukem-split-screen-v0.12-windows-x64.zip` to a new folder.
2. Copy your ROM into that folder.
3. Run `rednukem-split-screen.exe`.

## Installing on Xbox Series X|S (Developer Mode)

You need an Xbox in Developer Mode and a PC on the same network. The same steps are in
`INSTALL-XBOX.txt` inside the Xbox ZIP.

1. Download `rednukem-split-screen-v0.12-xbox.zip` and extract it on the PC. It has the game
   (`rednukem-split-screen-v0.12.msix`), a runtime the game needs (`Microsoft.VCLibs.x64.14.00.appx`)
   and these steps (`INSTALL-XBOX.txt`).
2. On the Xbox, open **Dev Home** → **Remote Access Settings** and tick **Enable Xbox Device
   Portal**. Dev Home shows its address, for example `https://192.168.1.20:11443`.
3. On the PC, open that address in a browser. At the certificate warning choose **Advanced** →
   **Continue** (the console uses its own certificate).
4. In **My games & apps** choose **Add**. Pick the `.msix` and choose **Next**. Pick
   `Microsoft.VCLibs.x64.14.00.appx` and choose **Start**. Wait until it finishes.
5. On the Xbox, in Dev Home, highlight **Duke Nukem 64 Split-Screen**, press the **View** button
   (the two squares), choose **View details** and set **App type** to **Game**. Without this the
   game gets only part of the console's power.
6. Start the game once from Dev Home. It says the ROM is missing and closes: that creates the
   folder where the ROM goes.
7. On the PC, in the Device Portal, open **File explorer** → **LocalAppData** → **Duke Nukem 64
   Split-Screen** → **LocalState**. Under **Upload a file to this directory** pick your ROM and
   choose **Upload**.
8. Start the game.

**With a USB drive instead of steps 6 and 7:** copy the ROM into a folder named `DN64SplitScreen`
at the top of the drive (`E:\DN64SplitScreen\`), plug the drive into the Xbox and start the game.
It copies the ROM the first time; after that the drive is not needed. The ROM is also found at
the top of the drive and in the usual emulator folders (`roms\n64`, `roms\Nintendo 64`,
`RetroArch\roms\n64`).

**Updating:** do steps 3 and 4 with the new `.msix`. The ROM, settings and saves are kept. Don't
uninstall first: uninstalling deletes them.

### Music (optional)

Duke Nukem 64 has no level music, so the mod can play Duke Nukem 3D's. It takes the tracks from
your own `DUKE3D.GRP` (any version of Duke Nukem 3D; the free shareware one only has some of them)
and copies them into a `music` folder. Put `DUKE3D.GRP`:

* **Windows:** in the game folder.
* **Xbox:** upload it to the same **LocalState** folder as the ROM (step 7), or put it in
  `DN64SplitScreen` on the USB drive. A `DUKE3D.GRP` in the `DukeSplitScreen` folder used by
  [EDuke32 Split-Screen](https://github.com/ranitado/eduke32-split-screen) for Xbox is found too.

Turn music on or off in **Options → Sound Setup** (the MIDI driver is in its **Device
configuration**). OGG
files with the same names (`stalker.ogg`, ...) in the `music` folder are used instead of the MIDI
tracks.

Do not redistribute the Duke Nukem 64 ROM or any commercial game data with this port.

## Notes

Split-screen support is still being developed and may have visual, input, audio, or gameplay bugs. The Survival mode is still experimental.

The Xbox version is a homebrew build for consoles in Developer Mode, not a Microsoft Store app.
How it is built is described in [platform/UWP/README.md](platform/UWP/README.md).

The original Rednukem/NBlood project lives at [NBlood/NBlood](https://github.com/NBlood/NBlood).

---

# NBlood / Rednukem / PCExhumed
Reverse-engineered ports of Build games using EDuke32 engine technology and development principles

## NBlood
Blood port based on EDuke32.

### Installing
If you have a digital copy of Blood installed, such as from Steam or GOG, no installation is necessary! Otherwise:

1. Extract NBlood to a new directory
2. Copy the following files from Blood 1.21 to NBlood folder:
   * BLOOD.INI
   * BLOOD.RFF
   * BLOOD000.DEM, ..., BLOOD003.DEM (optional)
   * CP01.MAP, ..., CP09.MAP (optional, Cryptic Passage)
   * CPART07.AR_ (optional, Cryptic Passage)
   * CPART15.AR_ (optional, Cryptic Passage)
   * CPBB01.MAP, ..., CPBB04.MAP (optional, Cryptic Passage)
   * CPSL.MAP (optional, Cryptic Passage)
   * CRYPTIC.INI (optional, Cryptic Passage)
   * CRYPTIC.SMK (optional, Cryptic Passage)
   * CRYPTIC.WAV (optional, Cryptic Passage)
   * GUI.RFF
   * SOUNDS.RFF
   * SURFACE.DAT
   * TILES000.ART, ..., TILES017.ART
   * VOXEL.DAT

3. Optionally, if you want to use CD audio tracks instead of MIDI, provide FLAC/OGG recordings in following format: bloodXX.flac/ogg, where XX is track number. Make sure to enable Redbook audio option in sound menu.
4. Optionally, if you want cutscenes and you have the original CD, copy the `movie` folder into NBlood's folder (the folder itself too).
If you have the GOG version of the game, do the following:
   * make a copy of `game.ins` (or `game.inst`) named `game.cue`
   * mount the `.cue` as a virtual CD (for example with `WinCDEmu`)
   * copy the `movie` folder from the mounted CD into NBlood's folder
5. Launch NBlood (on Linux, to play Cryptic Passage, launch with the `-ini CRYPTIC.INI` parameter)

### Notes
NBlood now uses nblood_cvars.cfg instead of settings.cfg. Please rename your settings.cfg if you need to retain settings from a previous version.

## PCExhumed
A port of the PC version of Exhumed based on EDuke32.

### Installing
If you have a digital copy of PowerSlave (DOS Classic Edition) installed, such as from Steam or GOG, no installation is necessary! Otherwise:

1. Extract PCExhumed to a new directory.
2. Copy the following files from the PC retail version of Exhumed or Powerslave (Exhumed preferred), or the Powerslave demo available at http://www.jonof.id.au/build.games/ps. Beta, pre-release or other demo versions not supported.

   * STUFF.DAT
   * DEMO.VCR
   * BOOK.MOV

3. Recommended (but optional) - Add the games CD audio tracks as OGG files in the format exhumedXX.ogg or trackXX.ogg (where XX is the track number) to the same folder as
   pcexhumed.exe. The game includes tracks 02 to 19.
   These will provide the game with its music soundtrack and add storyline narration by the King Ramses NPC.

4. Launch PCExhumed.

### Notes
Demo playback is not yet working.

### Adjusting settings
We are currently working on fancy new menus for the game. In the meantime, you can edit the settings.cfg file in the game directory that's created on first run.

To invert the mouse, add the line 'in_mouseflip 0' to settings.cfg.
To change the FOV, add a new line to settings.cfg, e.g. 'fov "120"' where 120 is the desired FOV value between 60 and 140.

## Rednukem
A port of several BUILD Engine games derived from the Duke Nukem 3D codebase, based on EDuke32.

### Supported games

* Duke Nukem 3D: Atomic Edition
* Redneck Rampage
* Redneck Rampage: Rides Again
* Duke Nukem 64
* NAM/NAPALM
* World War II GI

### Installing
1. Extract Rednukem to a new directory.
2. Copy game data files:
    * Duke Nukem 3D: DUKE3D.GRP, DUKE.RTS
    * Redneck Rampage: REDNECK.GRP, REDNECK.RTS, optionally CD audio tracks as OGG file in the format trackXX.ogg (where XX is the track number)
    * Duke Nukem 64: Duke 64 cartridge ROM dump, optionally MIDI tracks extracted from DUKE3D.GRP
    * NAM: NAM.GRP, NAM.RTS, CON files
    * World War II GI: WW2GI.GRP, WW2GI.RTS, CON files
3. Launch Rednukem

## Building from source
See: https://wiki.eduke32.com/wiki/Main_Page

## Acknowledgments
  See AUTHORS.md

