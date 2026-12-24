# Tie Break – Our Version (C64 crack)

A from-scratch crack of **Adidas Championship Tie Break** (Starbyte/Ocean, 1990) for the
Commodore 64. The PAL Ocean original is rebuilt with Krill's loader and Dali, an
independently written trainer menu, PAL/NTSC handling, an embedded game guide and
working ranking/tournament saves on any drive number. The v02 release is a single PRG.

![Trainer menu of the Tie Break crack with some options set](docs/trainer-menu.png)

The v02 successor is a single PRG containing the original title/music, complete game, trainers, automatic PAL/NTSC handling and an embedded seven-page guide. Startup offers **P** to play and **D** to read; RETURN in the reader continues into the game without reloading. Rankings and tournament saves use ordinary files on the selected device, with bounded loads and drive-error reporting.

- [Onefile PRG](release/onefile-v02/TieBreak-OurVersion-v02-onefile.prg)
- [One-program D64](release/onefile-v02/TieBreak-OurVersion-v02-onefile.d64)
- [Onefile release ZIP](release/onefile-v02/TieBreak-OurVersion-v02-onefile.zip)
- [Onefile source/build project](release/onefile-v02/TieBreak-OurVersion-v02-onefile-project.zip)
- [Onefile instructions and build notes](src/onefile/README.md)
- [Onefile qualification](build/onefile-v02/qualification.json)

Build with `python tools/build_onefile.py`, then `python tests/audit_onefile.py`. No program, title, court or level loads occur after the initial PRG load. Persistent ranking/tournament operations remain available on writable storage; V at startup selects device 8-30.

## Onefile v06 (current version: guide reader as in the other cracks)

v06 is v05 with a new guide reader that works like the readers of the other cracks. SPACE,
cursor right/down or joystick port 2 right/down turn to the next page, cursor left/up or
joystick left/up go back, both ends wrap around. RETURN, D, M, RUN/STOP, left arrow or fire
go back to the menu with all choices kept; P in the menu starts the game. Up to v05 RETURN in
the reader started the game and the pages stopped at both ends. The first guide page
describes the new keys. Game, trainers and saving are unchanged.

- [Onefile PRG](release/onefile-v06/TieBreak-OurVersion-v06-onefile.prg)
- [One-program D64](release/onefile-v06/TieBreak-OurVersion-v06-onefile.d64)
- [Checksums](release/onefile-v06/SHA256SUMS.txt)

Build with `python tools/build_onefile_v06.py`, test with `python tests/qualify_onefile_v06.py`
(menu, all guide pages, wrap-around, cursor keys, joystick, fire and RETURN back to the menu,
game start). Passed in hidden VICE on PAL, NTSC and old NTSC. Not tested: real hardware.

Release folders v01 and v03 to v05 were removed from the repository on 2026-12-24; they are
in the Git history. `release/onefile-v02` stays, every later onefile is built from it.

## Onefile v05 (updated guide)

v05 is v04 with an updated playing guide. Menu key **D** opens eight pages: starting, game modes,
strokes, tactics, scoring, saving, the trainer menu and the trainer keys. **M** returns to the menu
with all choices kept, RETURN starts the game.

- [Onefile PRG](release/onefile-v05/TieBreak-OurVersion-v05-onefile.prg)
- [One-program D64](release/onefile-v05/TieBreak-OurVersion-v05-onefile.d64)
- [Checksums](release/onefile-v05/SHA256SUMS.txt)

Startup, menu glue, guide, launcher and trainer code are now KickAssembler sources
(`src/onefile/*_v05.asm`, `ingame_switches.asm`, `docs_reader.asm`, `docs_pages.asm`,
`src/release/trainer_hooks.asm`); before the text changes they gave exactly the v04 files.
Build with `python tools/build_onefile_v05.py` (needs the v02 build, Java and KickAssembler 5;
set `KICKASS` to the path of `KickAss.jar` if needed). Tests: `tests/qualify_onefile_v05.py`
(menu, all guide pages, start), `tests/ingame_v05_cpu.py` (all stick positions on both ports) and
`tests/ingame_v05.py pal|ntsc [singles]` (keys in natural rallies of computer players).
Passed in hidden VICE on PAL (doubles and singles) and NTSC (doubles). Not tested: real
hardware, a complete match with the keys, tournament mode, matches with human players.

## Onefile v04 (trainer keys during play)

v04 is v03 plus two keys that work while a rally or serve is running:

| Key | Effect |
|-----|--------|
| F1 | Never lose a point: off, team 1, team 2, off ... (the menu option, switched live) |
| F3 | Win the current point at once, for the team chosen with F1, otherwise team 1 |

The border flashes green for team 1, cyan for team 2, red for off and white for F3.
F3 pressed before the serve waits until the serve is struck. The point then ends
through the game's own rally-end code, so games, sets and serve changes are counted as usual.

- [Onefile PRG](release/onefile-v04/TieBreak-OurVersion-v04-onefile.prg)
- [One-program D64](release/onefile-v04/TieBreak-OurVersion-v04-onefile.d64)
- [Checksums](release/onefile-v04/SHA256SUMS.txt)

The key code occupies `$2902-$29A4`, unused padding in the game, and is called from the
referee's Q-key poll at `$AFFA`. The build script of v04 is in the Git history.

## Onefile v03 (new trainer menu)

v03 is v02 with only the startup menu exchanged for the shared [TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit) menu: the screen is built once and afterwards only changed lines are redrawn, with a gliding selection bar, keyboard hotkeys and joystick control in port 1 or 2. Options, guide (D), play (P) and the save device (V, 8-30) are unchanged; the detected video system is shown as a read-only line. The game, title, guide and staging bytes are byte-identical to v02 (checked by the build).

- [Onefile PRG](release/onefile-v03/TieBreak-OurVersion-v03-onefile.prg)
- [One-program D64](release/onefile-v03/TieBreak-OurVersion-v03-onefile.d64)
- [Checksums](release/onefile-v03/SHA256SUMS.txt)

Build with `python tools/build_onefile_v03.py`, then `python tests/qualify_onefile_v03.py` (headless VICE on PAL, NTSC and old NTSC: menu values, hotkeys, joystick navigation, device 9, guide and back, game start with the chosen options). Booting the D64 with `LOAD"*",8,1` and from device 9 was also checked.

## Earlier v01 disk release

A copyable normal-DOS version is built in [release](release/README.md).

- [D64](release/TieBreak-OurVersion-v01.d64)
- [Disk and notes ZIP](release/TieBreak-OurVersion-v01.zip)
- [Source/build project ZIP](release/TieBreak-OurVersion-v01-project.zip)
- [Qualification](build/release-v01/qualification.json)

The release preserves the selected PAL game's title/art/music and adds an independently written trainer menu, Krill/Dali startup loading, selected-drive ranking/tournament I/O and PAL/NTSC startup selection. The original eight extracted files remain unchanged in `analysis/disk/pal-ocean/extracted` and `build/release-v01/extracted-original-files`.

The three trainer options are never lose a point (player/team 1 or 2), win every set (player/team 1 or 2), and first to 1–3 sets. Default options retain the original scoring behavior. The historical 1–6 match selector was restricted to the original five-set table's safe range.

## Selected source

On 25 October 2026 the user explicitly authorized the previously unqualified PAL Ocean candidate as the working base. [Selection and exact hash](research/BASE_SELECTION_20261025.md).

The acquired G64 is immutable, SHA256 `164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26`. Its physical-retail provenance and intact protection remain unqualified. This release does not claim an independent RADWAR crack from the separately preserved protected Ocean capture. The NTSC original is comparison-only; no SceneBase NIB or scene game/patch implementation is used as the base.

## Build and checks

```powershell
python tools/build_release.py
python tests/audit_release_disk.py
```

`tools/build_release.py` assembles our startup and scoring hooks, verifies every original/patch precondition, packs game/title PAL and NTSC variants with the matching bundled Dali, and creates a standard 174,848-byte DOS image. Krill's loader is uninstalled before normal game save/load. All six game I/O device constants use the selected KERNAL device.

`python tools/build_loader.py` recompiles the loader from pristine vendor sources with the author's two drive corrections and our C64 KERNAL fallback EOF-status fix. The included Dali v0.3 matches this decoder; installed Dali 0.3.5 does not use the same stream encoding. [Loader API and qualification](src/loader/README.md).

Native VICE checks cover five final-disk boot/input cases, byte-exact decompression, device 9 with a second drive connected, real ranking/tournament save/load round trips, PAL/NTSC/old-NTSC selection and the KERNAL fallback path. Loader-only checks cover eight configurations. Scoring hooks pass 1,796 original-routine cases and 15 native scoring fixtures. A naturally reached doubles point and a subsequent moving four-player court sample were exercised. These are bounded emulator checks, not a complete match/tournament or physical-hardware certification.

NTSC logical updates and base SID note tables are corrected. Relative SID modulation/gameplay SFX pitch and PAL-N are not fully normalized. Historical V2 credits name no specific defect list; unknown repairs are not claimed. See the release notes for exact scope.

## Detailed evidence

- [Historical trainer labels and fix research](research/fixes-trainers-20261025/FINDINGS.md)
- [Independent scoring implementation and tests](analysis/gameplay/FINDINGS.md)
- [Patch ledger](analysis/gameplay/patches.json)
- [Release manifest](build/release-v01/manifest.json)
- [Disk audit](build/release-v01/disk-audit.json)
- [Original input integrity audit](analysis/source-audit.json)
- [Earlier original-source search](research/pal-radwar-search-20261025/REPORT.md)
- [Restricted protected-original leads](research/adidas-pal-20261025/RESTRICTED_DOWNLOADS.md)

Loader by Krill. Dali by Tobias Bindhammer, based on Salvador by Emmanuel Marty and ZX0 by Einar Saukas. Original game by Starbyte/Ocean. Notices are retained with the release; scene trainer labels were references for our own implementation.

## Repository layout

| Path | Contents |
|------|----------|
| `src/onefile/` | v02 one-file engine, startup, runtime, save hooks, docs reader |
| `src/release/` | v01 disk release startup and trainer/scoring hooks |
| `src/loader/` | Loader configuration, startup API and probe |
| `tools/` | Python build, extraction, packaging and qualification tools |
| `tools/vendor/` | Pinned Krill r194 and nibtools (the cc65 snapshot is not included, see `tools/vendor/cc65-snapshot-20261024/PROVENANCE.md`) |
| `tests/` | VICE-driven qualification and audit scripts |
| `analysis/` | Gameplay/scoring, protection, timing and release-disk audits |
| `research/` | Trainer/fix research and source-selection reports |
| `build/release-v01/`, `build/onefile-v02/` | Build manifests and qualification records |
| `release/` | Release images, ZIPs, notes and license notices |
| `original_candidates/` | Provenance metadata of the original candidates |

## Not included in this repository

The original disk images (G64/NIB), the files extracted from them and the
source/build project ZIPs that bundle them are not published here. To rebuild, supply
your own copy of the PAL Ocean G64 with the SHA256 given above in
`original_candidates/pal_ocean_c64games/unmodified/`. Bulk VICE captures and search
mirrors from the research phase are kept locally only.

This repository contains no license grant for the original game. It is a
preservation and hobby project.
