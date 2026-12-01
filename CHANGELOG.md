# Changelog

## Unreleased

* Duke Match can now be played by one player against Duke Bots: the player count starts at 1 Player, and up to 11 Duke Bots can join.
* Rewrites the Duke Bots: they find their way around the map (doors, lifts, stairs, jumps, water and transporters), pick up weapons, ammo, health and armor, only shoot at players they can see, after a reaction time set by the bot skill, keep a safe distance with rockets, stomp shrunk players and run away when shrunk.
* Duke Match types now work: Time Limit (5 to 30 minutes), Kill Count (10 to 100 frags) and Survivor (1 to 10 lives), set in the Duke Match options. The HUD shows frags, place and time or lives left; the end of a match shows the winner and the scores, then the next map starts.
* Fixes the game freezing when a Duke Match with more than 8 players (humans and bots) started on Stadium or Shaft.
* Fixes the game quitting with "Too many sprites spawned" in long Duke Matches with many Duke Bots: spent shell casings were never removed. Only the newest 256 now stay on the floor.
* Fixes the burst of gunfire at the start of a match with Duke Bots: bots fired at the nearest player through walls, and their item pickup sounds played at full volume for every player instead of from where the bot was.
* Fixes shrunk Duke Bots not being stompable.
* Fixes the Duke Bots stopping when a player disconnected. Players can join or leave a match with bots, and the bots keep their scores.
* Fixes the Duke Match HUD text in the one-player view (missing spaces, wrong size and position).
* Saving is not available while Duke Bots play, as it turned the bots into players; loading a saved game ends the match.
* Adds Duke Match testing options for the command line and console (`-dukematch`, `-dmlog`, `dm_status`, `dm_humans`, and more), described in `source/rr/src/dukematch.cpp`.

## v0.10

* Adds an Xbox Series X|S version, a homebrew app for consoles in Developer Mode: 1080p, up to 4 controllers with rumble, and controller 1 is player 1. The ROM can be on a USB drive (in a `DN64SplitScreen` folder, in the usual N64 ROM folders or at the top of the drive) or uploaded with the Xbox Device Portal.
* Adds optional level music: Duke Nukem 3D's tracks are copied out of your own `DUKE3D.GRP` (any version; the shareware one has some of them) into a `music` folder. MIDI or OGG files placed in that folder also work.
* Adds a Friendly fire option to Game Setup, saved in the config. It also covers players who joined a game in progress, and loading a saved game no longer changes it.
* When a weapon runs out of one ammo type, its other ammo type is used before switching to a lower weapon.
* Picking up ammo for a weapon you own while using the boot switches back to that weapon.
* Allows looking further down (about 68 degrees instead of 59).
* In split-screen, player 1's START now opens the same simplified menu as the other players, so player 1 can change their own settings without pausing the game. Its Pause Menu entry opens the full menu; the keyboard's Escape still opens it directly.
* Adds Auto run to Player Setup for player 1, in the options menu and in the simplified menu.
* Fixes the player colors in Player Setup: as in Duke Nukem 3D, the chosen color now changes the color of Duke's trousers (most colors did nothing before).
* Fixes Europe ROMs in `.v64` format not being found.
* Fixes a player who is dead in a split-screen saved game being unable to respawn for several minutes after loading it, if they had died earlier in the session.
* Fixes newly picked up weapons sometimes not being selected for a while after a new level or a loaded game.
* Fixes the Levels menu showing old or empty (0 of 0) secrets, babes and time for a finished level.
* Fixes Disconnect Player: the controller of the player who left took over the last player, who was left without control.
* Fixes an old frame flashing between the startup logos and the main menu.
* Fixes the title music loading its instrument samples from the audio thread, which could cause glitches.
* Simplifies the loading screen to the level name, without the texture counter.
* Windows: "Check updates" in Game Setup now also finds a newer build of the same version. Game Setup shows the build number, for example "Version 0.10 build 8".

## v0.9

* Adds an experimental local Duke Match mode for Duke Nukem 64, including the original Duke Match map list, local player setup, and basic Duke Bot support.
* Improves the in-game Levels menu with self-contained arrow icons, better mouse hitboxes, and layout tuning.
* Fixes Duke Match level flow so campaign exit buttons and end-level triggers do not end a match.
* Improves Duke Match shrinker/stomp behavior, respawns, underwater audio, and option menu positioning.
* Improves split-screen loading, spawn, and local multiplayer initialization safety around Duke Match and fallback player spawns.
* Includes additional input, HUD, weapon, pause/menu, and 2, 3, and 4 player split-screen tuning since v0.8.
* Note: 3 and 4 player split-screen modes, and Duke Match bots, are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.8

* Reworks local split-screen death and respawn handling to follow the original single-player behavior more closely, fixing repeated instant deaths, dead-player state mixups, and player-vs-player stomp/squish issues in 3 and 4 player sessions.
* Improves 3 and 4 player pause behavior, including player 1 pause priority, extra-player simplified menus, multi-menu handling, and short input suppression when opening the main pause menu.
* Improves input assignment and persistence so disconnected or unassigned controllers/keyboards no longer overwrite configured player inputs automatically.
* Improves startup/menu input handling, including intro skipping, mouse cursor visibility, accidental click/fire suppression, and Escape-to-quit from the main menu.
* Restores more Duke Nukem 64 presentation in split-screen, including startup animations, babes, level menu navigation, and saved level progress details.
* Adds more 2, 3, and 4 player HUD/weapon/menu tuning, including quarter-screen inventory, access card, weapon, kick, and level-result layout fixes.
* Note: 3 and 4 player split-screen modes are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.7

* Improves 4 player quarter-screen HUD consistency, including health, armor, ammo, access cards, inventory item icons, item text, and square-aspect protection.
* Improves 4 player weapon presentation, including per-weapon quarter-screen offsets, muzzle flashes, tripmine hands, missile launcher parts, and weapon wheel icon scaling/centering.
* Improves 2 player HUD and weapon tuning for inventory item icons, ammo icons, missile launcher pieces, tripmine placement, and several weapon flashes.
* Improves player setup and input persistence, including default names `Player 1` through `Player 4` and saved player input assignments.
* Fixes player input disconnect/rejoin behavior so disconnecting a player no longer clears its configured input, and automatic assignment no longer duplicates keyboard/mouse unless configured manually.
* Reorganizes Control Setup with a Mouse / Keyboard submenu and fixes mouse reset defaults so camera movement sensitivity is restored correctly.
* Improves quarter-screen kick and idle animation placement, and allows weapon switching while quick kicking.
* Fixes split-screen quote/obituary placement in quarter viewports and keeps normal top notifications centered where appropriate.
* Note: 3 and 4 player split-screen modes are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.6

* Improves 3 and 4 player split-screen presentation, especially quarter-screen HUD alignment, text spacing, weapon placement, flashes, and top notifications.
* Adds separate HUD and weapon debug presets for wide 1/2 and small 1/4 viewports, while keeping debug panels disabled in Release builds.
* Improves player input setup for players 3 and 4 and adds clearer disconnect handling for multiple joined players.
* Fixes and tunes Duke Nukem 64 HUD details including inventory item display, access cards, simplified pause menu styling, and debug overlay readability.
* Fixes additional local co-op gameplay issues around final exit button activation, access card transfer on disconnect/rejoin, respawn safety, look limits, and sleep/pause sound buildup.
* Note: 3 and 4 player split-screen modes are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.5

* Adds the in-game Levels menu with level thumbnails, per-save progress, best times, and secret tracking.
* Improves split-screen save/load metadata and save previews.
* Improves Duke Nukem 64 split-screen pause and simplified extra-player menu behavior.
* Improves split-screen notifications, obituaries, camera effects, palette effects, access card HUD icons, and level-end results.
* Fixes several local co-op issues around new game flow, player join/disconnect, pickup/audio routing, weapon switching, final exit buttons, and player-specific input.
* Removes HUD/weapon debug tuning panels from Release builds.
* Note: 3 and 4 player split-screen modes are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.4

* Improves split-screen save/load flow, including clearer prompts, larger save entries, refreshed save lists, and split-screen screenshots.
* Improves Duke Nukem 64 split-screen HUD details, including access card icons, ammo/armor/health placement, and end-level player comparison stats.
* Improves split-screen weapon positioning and effects for multiple Duke Nukem 64 weapons, including kick, muzzle flash, alien glow, tripmine, and missile launcher tuning.
* Fixes several local co-op gameplay issues, including player-specific pickup/audio behavior, jetpack/charge sounds, spawn overlap handling, player camera shake routing, and final exit button activation tolerance.
* Improves input behavior for inventory, jetpack, quick kick, save/load prompts, gamepad assignment, and local player restoration when loading saves.
* Improves updater behavior and removes menu options that are not useful for this split-screen build.
* Note: 3 and 4 player split-screen modes are still experimental and need more optimization; that work is planned for upcoming versions.

## v0.3

* Improves split-screen weapon/HUD tuning, including per-weapon offsets and scale controls.
* Fixes death/respawn stability issues in local split-screen.
* Improves pickup and player-specific audio handling.
* Adds more debug controls for Duke Nukem 64 weapon sprites and effects.
* Fixes several split-screen gameplay, rendering, updater, and input issues.

## v0.2

* Improves split-screen input, pause, and extra-player menu behavior.
* Improves split-screen HUD, weapon placement, and notification rendering.
* Improves pickup, jetpack, and local player sound handling.
* Fixes several window, weapon switching, and gameplay stability issues.

## v0.1

* Initial experimental Rednukem Split-Screen release.
* Adds local split-screen co-op support for Duke Nukem 64.
* Adds basic player input assignment and extra-player in-game setup menus.
* Adds split-screen HUD, weapon, audio, and input work in progress.
* Adds in-game update checking from GitHub releases.
