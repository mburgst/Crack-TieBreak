# Tie Break Ultimate (C64 crack, onefile v07)

A from-scratch crack of **Adidas Championship Tie Break** (Starbyte/Ocean, 1990) for the
Commodore 64, rebuilt from the PAL Ocean original. The whole game with its title, music,
courts and an eight-page guide is one program: after the first load nothing else is
loaded. No other group's crack, patch or trainer code was used; scene trainer labels
were only references for our own implementation.

![Trainer menu](docs/trainer-menu.png)

## Features

- **One file** (`TIE BREAK`), on any drive number from 8 to 30.
- **Trainer menu**: never lose a point, win every set (each for team 1 or 2), sets to win.
- **Trainer keys during play**: switch "never lose a point", or win the current point at once.
- **PAL, NTSC and old NTSC** are detected; the game runs at the right speed on each.
- **Rankings and tournaments are saved** as ordinary files on the selected drive, with
  drive error messages. They are save games, so they stay saveable with trainers.
- **Eight-page guide** in the menu: starting, game modes, strokes, tactics, scoring,
  saving, trainer menu, trainer keys.

## Disks

| File in `release/onefile-v07/` | Content |
|------|---------|
| `TieBreak-OurVersion-v07-onefile.prg` | The game as one program |
| `TieBreak-OurVersion-v07-onefile.d64` | The same program on a D64 |
| `SHA256SUMS.txt` | Checksums |

`LOAD"*",8,1` and `RUN`. Keep the disk writable for rankings and tournaments.

## Keys

| Start menu | |
|---|---|
| T | trainers on/off; off is the original game without trainer keys |
| 1, 2 | never lose a point, win every set: off, team 1, team 2 |
| 3 | sets to win: default, 1, 2 or 3 |
| V | drive for saving and loading, 8 to 30 |
| D | guide: SPACE, cursor keys or stick turn the page; RETURN, D, M, RUN/STOP, ← or fire go back |
| F1 | play (RETURN from any line too) |

| During a rally or serve (trainers on) | |
|---|---|
| F1 | never lose a point: off, team 1, team 2 (border red, green, cyan) |
| F3 | win this point at once for the team chosen with F1, otherwise team 1 (border white) |

F3 before the serve waits for the serve. The point then ends through the game's own
code, so games, sets and serve changes count as usual. Team 1 is the first player or pair.

![The game's own menu](docs/game-menu.png)

## Compared with other releases

Only release pages on CSDb were compared; no foreign code was read.

| | This version | Alpha Flight / Paramount +3D 1990 | FEA / Napalm / Paramount +F 1990 |
|---|---|---|---|
| Trainers | 3 options + 2 keys during play | 3 | none |
| PAL and NTSC | detected, both run at the right speed | not documented | NTSC fix |
| One file, no loading during play | yes | no | not documented |
| Saves on any drive number | 8-30 | not documented | not documented |
| Guide | 8 pages in the menu | docs | no |

![The guide](docs/guide.png)

## Tests

Hidden VICE 3.10 on PAL, NTSC and old NTSC: menu values, hotkeys, joystick, the master
switch, every guide page with wrap-around and every way back, game start with the chosen
options, unpacked game byte-exact, no disk access during play, game speed per system.
A CPU test runs the in-game keys with every joystick position on both ports and with the
master switch off. Earlier versions also checked natural rallies with the keys, ranking
and tournament saves and device 9. `tests/match_v07.py` plays a whole singles match
against the computer on PAL and NTSC: with F3 team 1 wins all 48 points (6:0, 6:0) and the
game returns to its menu. The program also loads and starts from VICE's bus-level file
system device, an SD2IEC stand-in. Not tested: real hardware, matches between human players.

A checklist for tests on real hardware (in German): [HARDWARE-TESTS.md](HARDWARE-TESTS.md).

## Building

```powershell
python tools/build_onefile.py        # v02 base, once
python tools/build_onefile_v07.py
python tests/qualify_onefile_v07.py
python tests/ingame_v07_cpu.py
```

Needs Python 3 with py65, Java with KickAssembler 5 (`KICKASS`), VICE 3.10 and
[TrainerMenuKit](https://github.com/mburgst/TrainerMenuKit) next to this folder. v07 is
built from the published v02 program in `release/onefile-v02/`; its build is described in
[src/onefile/README.md](src/onefile/README.md). Krill's loader is rebuilt with
`tools/build_loader.py` ([loader notes](src/loader/README.md)).

**The original disk images are not part of this repository.** To rebuild v02 from
scratch, supply your own PAL Ocean G64 (SHA-256
`164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26`) in
`original_candidates/pal_ocean_c64games/unmodified/`. How this original was chosen:
[research/BASE_SELECTION_20261025.md](research/BASE_SELECTION_20261025.md).

## Repository layout

| Path | Contents |
|------|----------|
| `release/` | Current program and the v02 base |
| `src/onefile/` | One-file engine, startup, menu, guide, trainer keys (`*_v07.asm`) |
| `src/release/` | Scoring trainer hooks |
| `src/loader/` | Loader configuration and startup API |
| `tools/` | Build, extraction, packaging and qualification tools; `tools/vendor/` pinned Krill r194 and nibtools |
| `tests/` | VICE and CPU tests |
| `analysis/`, `research/` | Scoring, protection, timing and trainer research |
| `original_candidates/` | Provenance of the original candidates (images not included) |
| `docs/` | Pictures |
| `CHANGELOG.md` | All versions |

## Credits and license

- Original game: Starbyte / Ocean, 1990.
- Loader by Krill (r194).
- Packer: Dali by Tobias Bindhammer (Bitbreaker), based on Salvador by Emmanuel Marty and ZX0 by Einar Saukas.

Third-party notices are kept in `release/onefile-v02/licenses/`. Our own code (crack, loader glue, trainers, menu, guide, fixes, build and test tools) is under the MIT license, see [LICENSE](LICENSE). It does not cover the original game, its graphics, music and data, or the third-party tools, which keep their own rights. This is a preservation and hobby project.
