# Tie Break - Our Version v02 onefile

This edition is one self-contained PRG of about 38 KB for a stock 64 KB C64. The original title picture and music, complete resident game, three trainer options, automatic PAL/NTSC selection and a seven-page instructions reader are inside it. After the initial PRG load, the title and game unpack from RAM. There are no program, level or court loads.

## Start

Load `TieBreak-OurVersion-v02-onefile.prg` using your normal device or emulator. The optional D64 contains exactly that same program as `TIE BREAK`:

```basic
LOAD"*",8,1
RUN
```

Use your actual drive number in place of 8. At startup:

- **P**, RETURN or SPACE: play. The original title appears; press a key to continue.
- **D**: read the instructions.
- **1**: never lose a point, OFF / player or team 1 / player or team 2.
- **2**: win every completed set, OFF / player or team 1 / player or team 2.
- **3**: sets required to win, original default / first to 1 / first to 2 / first to 3.
- **V**: cycle the save/load device from 8 to 30. The initial choice is the loading device, or 8 when none was supplied.

In the reader, **N**, SPACE or cursor right advances; **P** or cursor left goes back; **M** returns to startup; **RETURN** continues to the title and game without reloading. The original game menus use joystick port 1. The guide follows the original Ocean C64 manual's release-to-centre shot controls and adds this edition's controls; it is newly written, not a verbatim booklet transcription.

## Rankings and tournaments

The game starts with its original resident ranking defaults. The program does not need pre-existing `W`, `A`, `B` or `C` files. Previous players' saves extracted from the acquired disk are retained unchanged in the preservation/project material and are not imposed as a new player's starting state.

To keep progress across resets, mount a writable DOS save disk on the device selected with V before starting. The onefile D64 has room for these files, or use another writable save disk after startup. World-ranking operations use `W`; tournament slots use `A`, `B` and `C`. Original menu choices and save points remain available. This game has no separate generic snapshot-save feature; its rankings and tournament state are its persistence features.

All six original disk-device paths use the selected device. Loads read into a bounded staging buffer, check the PRG address, exact size and key state fields, then commit. Missing, truncated, oversized, wrongly addressed or structurally invalid files leave current state intact. A failed tournament resume returns to the menu. A red border signals an I/O error. SAVE checks both KERNAL status and the drive's DOS error channel, then returns to the game. Use writable storage and allow an active save to finish; interrupted writes and failing media are not made atomic.

## Implementation and evidence

One shared PAL game/title payload is packed with the Dali v0.3 codec matched to the existing source work. A 291-byte memory decoder replaces the startup disk loader. NTSC differences are applied in RAM, retaining PAL-rate logical updates and adjusted base SID note tables. Title, reader and game memory is reused in stages; no REU or cartridge RAM is required.

The final temporary launcher runs between $0700 and $08a7, with the resident drive-status helper above it through at most $08ff. Keeping $0200-$03ff intact is required because the game's entry uses the existing KERNAL vectors before resetting them. Resident trainer/timing/save helpers occupy $0900 through at most $0aef. Tournament/ranking loads use a 257-byte buffer at $07a7-$08a7 after the launcher has finished.

See `qualification.json` for the exact PRG hash and native VICE receipts. Tests cover reader navigation and continuation, full PAL/NTSC decompression, no startup disk API calls after the initial load, selected devices, ordinary save/load round trips and bounded failure cases. Native emulator evidence is not physical-hardware certification or a complete tournament playthrough. The earlier NTSC sound-modulation/SFX and PAL-N limits remain.

The unchanged source G64 SHA256 is `164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26`. The user authorized this unqualified PAL Ocean candidate. Its intact RADWAR protection was not authenticated; this edition does not claim an independent crack of a verified protected retail capture. No scene group's game, trainer or patch implementation is included.

## Build

From the extracted project on Windows with Python 3.9+:

```powershell
python tools/build_onefile.py
python tests/audit_onefile.py
```

The project includes the matching packer, ca65/ld65, unchanged selected input and extracted files, sources and notices. The optional D64 builder expects VICE `c1541.exe` at the path in `tools/build_release.py`. Decoder and handoff unit checks additionally use py65. Native tests use VICE 3.10 and the owned-process helpers in `tests/`.

Dali is by Tobias Bindhammer / Bitbreaker, based on Salvador by Emmanuel Marty and ZX0 by Einar Saukas. The decoder is adapted from the source bundled with Krill v194, including its corrected 256-byte repeat-match branch. Original game credits and third-party notices are preserved. Manual provenance is in `research/manual/README.md`.
