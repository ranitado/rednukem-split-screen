# In-game feedback (development builds only)

Testers press **N** in a game (or **L3+R3** on a pad), write what they saw, draw red marks on the
frozen frame and save. Each report is a folder with the picture, the marked picture and a text file
that says where everyone was, so the problem can be found again.

The code is `source/rr/src/devfeedback.cpp`. It is only compiled with `REDNUKEM_DEVFEEDBACK`, which
only the dev build commands below define. Release builds (GitHub/ModDB zips, Xbox release packages)
have none of it: no key, no console commands, no files.

## Building

Windows (x64), next to the release build: `rednukem-dev.exe` in the repository root, with objects of
its own (`platform/Windows/x64/Build/rednukem-dev/`), so it never replaces `rednukem.exe`:

```
"C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe" platform/Windows/eduke32.sln "-t:Game\rednukem" -p:Configuration=Release -p:Platform=x64 -p:RednukemDevFeedback=true -m -v:minimal -nologo
```

Xbox / UWP (needs the signing `.pfx` in `platform/UWP`, see `platform/UWP/README.md`):

```
"C:\Program Files\Microsoft Visual Studio\2022\Community\MSBuild\Current\Bin\MSBuild.exe" platform/UWP/rednukem-uwp.vcxproj -p:Configuration=Release -p:Platform=x64 -p:GenerateAppxPackageOnBuild=true -p:RednukemDevFeedback=true -m -v:minimal -nologo
```

The package goes to `platform/UWP/AppPackages/dev/`. It has its own identity,
`Ranitado.RednukemSplitScreen.Dev`, shown as "Duke Nukem 64 Split-Screen (dev)": it installs next to
the release app, with a LocalState of its own (copy the ROM there too), and never replaces it. Its
version is the release manifest's (`Package.appxmanifest`), read at build time.

## Using it

N works in every game mode (campaign, co-op, Duke Match, Survival, split-screen or not), but not in
menus, with the console open, or during demos. N right after D (within half a second) is still the
start of a cheat code (DN...). Before this tool N had no default binding (Night Vision has no
default key); it is also "No" in yes/no prompts, which are menus, so those are unchanged.

The game stops at the frame being drawn (no game time passes, sounds pause) and shows it with a text
box:

| Keyboard and mouse | Pad (any pad; on Xbox the only way) |
| --- | --- |
| type the message (Spanish characters work) | Y: the on-screen keyboard (Xbox; it also opens by itself when a pad opened the editor) |
| Shift+Enter: new line | |
| left drag: red mark; right click: take the last mark back | left stick: cursor (right stick: slower), A held: red mark |
| Ctrl+Z: take the last mark back; Ctrl+X: take all marks back | X: take the last mark back; LB: take all marks back |
| Tab: text box to the top / bottom | View: text box to the top / bottom |
| Enter: save | Menu: save |
| Esc: cancel | B: cancel |

The report is written as `<folder>.partial` and renamed when complete, then the game goes on from
the same tic. The player who opened it is the one with the keyboard (N) or the one on that pad
(L3+R3).

## Reports

One folder per report, named by the local time (`2026-12-06_17-59-55`):

- `shot.png`: the frame as it was, without the editor (and without the console or a damage tint)
- `marked.png`: the same with the marks (only when there are marks)
- `report.txt` (UTF-8): the message; build (version, build number, platform, package version on
  Xbox); map file, level name, episode and level; mode; players and who opened it; every player's
  x y z ang horiz sector (and health, input); a `dn64cam x y z ang horiz player` line for the view of
  the player who opened it; level time and clocks; local time

Where they go: `feedback\` in the game's folder on Windows, `LocalState\feedback\` on Xbox. Elsewhere
with `-feedbackdir <path>` on the command line or the `feedback_dir` console variable; see
`preview-feedback-example.bat`.

From the Xbox, `pull_feedback.py` copies new reports into the inbox through the Device Portal
(read only; quiet when the console is off):

```
python extras/devfeedback/pull_feedback.py --host https://<console address>:11443
python extras/devfeedback/pull_feedback.py --host https://<console address>:11443 --watch 30
```

## Console test aids (dev builds only)

- `feedback`: opens the editor, as N does
- `feedback_save [@player] "text"`: a report of the next frame, no editor
- `feedback_mark x1 y1 x2 y2 [...]` / `feedback_mark clear`: a mark for the next report (thousandths of the screen)
- `feedback_test [@player] "text"`: the editor with this text and those marks, saved by itself after
  `feedback_testsave` ms (1500 if 0), with `ui.png` (the editor as shown) in the report
- `feedback_type "keys"`: typed into the next editor through SDL's event queue, the same path as real
  typing: text as is, `~` Backspace, a `\n` Shift+Enter, `|` Enter (ui.png is taken just before), `^` Esc,
  `{` Ctrl+Z, `}` Ctrl+X, `>` Tab, `<` right click, `[x1 y1 x2 y2 ...]` a mouse drag (thousandths)
- `feedback_testsave <ms>`: every editor saves itself after this long (with `sv_key 49` it tests the real N key)

For example, with the test runner's `-svcmd`:
`-svcmd '@5,feedback_save "text"'` or `-svcmd '@8,exec type.cfg'` where `type.cfg` holds
`feedback_type "Hola ñandú[200 200 800 600]|"` and `feedback`.
