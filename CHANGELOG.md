# Changelog

Newest first. The release folders of v01 and v03 to v06 are in the Git history;
`release/onefile-v02` stays because every later onefile is built from it.

## Tests (2026-12-26, program unchanged)

New `tests/match_v07.py`: a whole v07 singles match against the computer in hidden VICE.
With "never lose a point" for team 1 and F3 on every rally, team 1 wins all 48 points
(6:0, 6:0) and the game goes back to its menu. Passed on PAL and NTSC. The program also
loads and starts from VICE's bus-level file system device (an SD2IEC stand-in).

## Onefile v07 (2026-12-25): one key scheme for all cracks

- New master switch **T** (TRAINERS) at the top of the menu. Off, the default, is the
  original game: the three options are greyed and F1/F3 do nothing during play. On, they
  work as in v06. The switch is handed to the game in `$0AF9`.
- **F1** starts the game (was P), RETURN still starts from any line. Title line
  "ULTIMATE V07 - TRAINER MENU".
- The guide's first and last pages describe T.
- Build fix: v06 assembled its launcher and engine from the *v05* build folder. v07 has its
  own `launch_v07.asm` and `engine_v07.asm`, so the in-game key code is really the new one.
- Build `python tools/build_onefile_v07.py`; tests `python tests/qualify_onefile_v07.py`
  (PAL, NTSC, old NTSC) and `python tests/ingame_v07_cpu.py`.

## Onefile v06 (2026-12-24)

v06 is v05 with a new guide reader that works like the readers of the other cracks. SPACE,
cursor right/down or joystick port 2 right/down turn to the next page, cursor left/up or
joystick left/up go back, both ends wrap around. RETURN, D, M, RUN/STOP, left arrow or fire
go back to the menu with all choices kept; P in the menu starts the game. Up to v05 RETURN in
the reader started the game and the pages stopped at both ends. The first guide page
describes the new keys. Game, trainers and saving are unchanged.


Build with `python tools/build_onefile_v06.py`, test with `python tests/qualify_onefile_v06.py`
(menu, all guide pages, wrap-around, cursor keys, joystick, fire and RETURN back to the menu,
game start). Passed in hidden VICE on PAL, NTSC and old NTSC. Not tested: real hardware.

Release folders v01 and v03 to v05 were removed from the repository on 2026-12-24; they are
in the Git history. `release/onefile-v02` stays, every later onefile is built from it.

## Onefile v05: updated guide

v05 is v04 with an updated playing guide. Menu key **D** opens eight pages: starting, game modes,
strokes, tactics, scoring, saving, the trainer menu and the trainer keys. **M** returns to the menu
with all choices kept, RETURN starts the game.


Startup, menu glue, guide, launcher and trainer code are now KickAssembler sources
(`src/onefile/*_v05.asm`, `ingame_switches.asm`, `docs_reader.asm`, `docs_pages.asm`,
`src/release/trainer_hooks.asm`); before the text changes they gave exactly the v04 files.
Build with `python tools/build_onefile_v05.py` (needs the v02 build, Java and KickAssembler 5;
set `KICKASS` to the path of `KickAss.jar` if needed). Tests: `tests/qualify_onefile_v05.py`
(menu, all guide pages, start), `tests/ingame_v05_cpu.py` (all stick positions on both ports) and
`tests/ingame_v05.py pal|ntsc [singles]` (keys in natural rallies of computer players).
Passed in hidden VICE on PAL (doubles and singles) and NTSC (doubles). Not tested: real
hardware, a complete match with the keys, tournament mode, matches with human players.

## Onefile v04: trainer keys during play

v04 is v03 plus two keys that work while a rally or serve is running:

| Key | Effect |
|-----|--------|
| F1 | Never lose a point: off, team 1, team 2, off ... (the menu option, switched live) |
| F3 | Win the current point at once, for the team chosen with F1, otherwise team 1 |

The border flashes green for team 1, cyan for team 2, red for off and white for F3.
F3 pressed before the serve waits until the serve is struck. The point then ends
through the game's own rally-end code, so games, sets and serve changes are counted as usual.


The key code occupies `$2902-$29A4`, unused padding in the game, and is called from the
referee's Q-key poll at `$AFFA`. The build script of v04 is in the Git history.

## Onefile v03: new trainer menu

v03 is v02 with only the startup menu exchanged for the shared [TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit) menu: the screen is built once and afterwards only changed lines are redrawn, with a gliding selection bar, keyboard hotkeys and joystick control in port 1 or 2. Options, guide (D), play (P) and the save device (V, 8-30) are unchanged; the detected video system is shown as a read-only line. The game, title, guide and staging bytes are byte-identical to v02 (checked by the build).


Build with `python tools/build_onefile_v03.py`, then `python tests/qualify_onefile_v03.py` (headless VICE on PAL, NTSC and old NTSC: menu values, hotkeys, joystick navigation, device 9, guide and back, game start with the chosen options). Booting the D64 with `LOAD"*",8,1` and from device 9 was also checked.

## Onefile v02: single PRG

The v02 successor is a single PRG containing the original title/music, complete game, trainers, automatic PAL/NTSC handling and an embedded seven-page guide. Startup offers **P** to play and **D** to read; RETURN in the reader continues into the game without reloading. Rankings and tournament saves use ordinary files on the selected device, with bounded loads and drive-error reporting.

- [Onefile PRG](release/onefile-v02/TieBreak-OurVersion-v02-onefile.prg)
- [One-program D64](release/onefile-v02/TieBreak-OurVersion-v02-onefile.d64)
- [Onefile release ZIP](release/onefile-v02/TieBreak-OurVersion-v02-onefile.zip)
- [Onefile instructions and build notes](src/onefile/README.md)
- [Onefile qualification](build/onefile-v02/qualification.json)

Build with `python tools/build_onefile.py`, then `python tests/audit_onefile.py`. No program, title, court or level loads occur after the initial PRG load. Persistent ranking/tournament operations remain available on writable storage; V at startup selects device 8-30.

## v01: disk release

A copyable normal-DOS version is built in [release](release/README.md).


The release preserves the selected PAL game's title/art/music and adds an independently written trainer menu, Krill/Dali startup loading, selected-drive ranking/tournament I/O and PAL/NTSC startup selection. The original eight extracted files remain unchanged in `analysis/disk/pal-ocean/extracted` and `build/release-v01/extracted-original-files`.

The three trainer options are never lose a point (player/team 1 or 2), win every set (player/team 1 or 2), and first to 1–3 sets. Default options retain the original scoring behavior. The historical 1–6 match selector was restricted to the original five-set table's safe range.
