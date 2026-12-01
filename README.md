# Rednukem Split-Screen

Rednukem Split-Screen is a source fork of Rednukem/NBlood adding experimental local split-screen support for Duke Nukem 64, on PC and on Xbox Series X|S (Developer Mode).

Current release: `v0.10`

## Features

* Single player and local split-screen co-op modes.
* Experimental 2, 3, and 4 player split-screen rendering.
* Gamepad player assignment and basic join/disconnect support.
* Per-player simplified in-game setup menus for extra players.
* Split-screen HUD, weapon positioning, and audio/input work in progress.
* Optional level music, taken from your own Duke Nukem 3D data (see [Music](#music-optional)).
* Runs on Xbox Series X|S in Developer Mode, with up to 4 controllers.
* In-game update check in `Game Setup` (Windows).

## Installing on Windows

1. Extract `rednukem-split-screen-v0.10-windows-x64.zip` to a new folder.
2. Copy your legally owned Duke Nukem 64 ROM (`.z64`, `.n64`, or `.v64`) into the same folder.
3. Run `rednukem-split-screen.exe`.

## Installing on Xbox Series X|S (Developer Mode)

You need an Xbox in Developer Mode (Dev Home) and a PC on the same network.

1. Download `rednukem-split-screen-v0.10-xbox.zip` and extract it on the PC. It holds the app
   (`rednukem-split-screen-v0.10.msix`) and the C++ runtime it needs (`Microsoft.VCLibs.x64.14.00.appx`).
2. On the Xbox, open **Dev Home**, turn on **Remote Access** (Device Portal) and note the address
   it shows, for example `https://192.168.1.20:11443`.
3. Open that address in a browser on the PC (accept the certificate warning). Under
   **My games & apps** choose **Add**, pick the `.msix`, choose **Next**, add
   `Microsoft.VCLibs.x64.14.00.appx` as a dependency and choose **Start**.
4. In Dev Home, select **Duke Nukem 64 Split-Screen**, open **View details** and set
   **App type** to **Game** (it then gets the console's full graphics power).
5. Give it your ROM, in either of these ways:
   * **USB drive:** copy the ROM (USA or Europe, any file name) to a USB drive, into a folder
     named `DN64SplitScreen`, into the folder where you keep your N64 ROMs (`roms\n64`,
     `roms\Nintendo 64`, ...) or at the top of the drive. Plug the drive into the Xbox and start
     the game: it copies the ROM into its own storage the first time, so the drive isn't needed
     afterwards.
   * **Device Portal:** start the game once (it will say the ROM is missing), then in the Device
     Portal open **File explorer** → **LocalAppData** → `Ranitado.RednukemSplitScreen_...` →
     **LocalState** and upload the ROM there.

To update, install the new `.msix` the same way. Settings, saves and the ROM are kept.

### Music (optional)

Duke Nukem 64 has no level music, so the mod plays Duke Nukem 3D's music tracks instead. They
come from your own copy of Duke Nukem 3D: when the game finds a `DUKE3D.GRP` (any version; the
free shareware one only has some of the tracks), it copies the tracks it needs into a `music`
folder. Put `DUKE3D.GRP`:

* on Windows, in the game folder;
* on Xbox, in the `DN64SplitScreen` folder of a USB drive, in the `DukeSplitScreen` folder used by
  [EDuke32 Split-Screen](https://github.com/ranitado/eduke32-split-screen) for Xbox, or in
  `LocalState` with the Device Portal.

Music can be switched on and off in **Options → Sound Setup**, where the MIDI driver can also be
changed. OGG files with the same names (`stalker.ogg`, ...) in the `music` folder are used instead
of the MIDI tracks.

Do not redistribute the Duke Nukem 64 ROM or any commercial game data with this port.

## Notes

This is an early experimental release. Split-screen support is actively changing and may still have visual, input, audio, or gameplay bugs.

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

