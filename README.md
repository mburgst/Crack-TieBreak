# Tie Break – Our Version (C64 crack)

A from-scratch crack of **Adidas Championship Tie Break** (Starbyte/Ocean, 1990) for the
Commodore 64. The PAL Ocean original is rebuilt with Krill's loader and Dali, an
independently written trainer menu, PAL/NTSC handling, an embedded game guide and
working ranking/tournament saves on any drive number. The v02 release is a single PRG.

The v02 successor is a single PRG containing the original title/music, complete game, trainers, automatic PAL/NTSC handling and an embedded seven-page guide. Startup offers **P** to play and **D** to read; RETURN in the reader continues into the game without reloading. Rankings and tournament saves use ordinary files on the selected device, with bounded loads and drive-error reporting.

- [Onefile PRG](release/onefile-v02/TieBreak-OurVersion-v02-onefile.prg)
- [One-program D64](release/onefile-v02/TieBreak-OurVersion-v02-onefile.d64)
- [Onefile release ZIP](release/onefile-v02/TieBreak-OurVersion-v02-onefile.zip)
- [Onefile source/build project](release/onefile-v02/TieBreak-OurVersion-v02-onefile-project.zip)
- [Onefile instructions and build notes](src/onefile/README.md)
- [Onefile qualification](build/onefile-v02/qualification.json)

Build with `python tools/build_onefile.py`, then `python tests/audit_onefile.py`. No program, title, court or level loads occur after the initial PRG load. Persistent ranking/tournament operations remain available on writable storage; V at startup selects device 8-30.

## Fast-boot disk (v02 onefile, Krill)

Loading the 150-block onefile with the stock KERNAL takes about 96 seconds on a real 1541. The fast-boot disk keeps the identical onefile PRG and puts a small 17-block boot file in front: it installs Krill's loader (r194 with the author's drive fixes, 1541/1570/1571 native, NTSC-safe), loads the onefile raw, uninstalls the loader so the drive is back in ROM, and jumps to the game. Drives the loader cannot handle (1581, SD2IEC, virtual devices) fall back to the KERNAL automatically. All later ranking/tournament I/O is unchanged.

- [Fast-boot D64](release/fastboot-v02/TieBreak-OurVersion-v02-fastboot.d64) (`LOAD"*",8` and `RUN`, any device 8-30)
- [Checksums](release/fastboot-v02/SHA256SUMS.txt), [qualification](release/fastboot-v02/qualification.jsonl), [build manifest](release/fastboot-v02/build-manifest.json)

Build with `python tools/build_fastboot.py` (needs cc65 and cc1541 3.0), check with `python tests/qualify_fastboot.py` (headless VICE). Measured in VICE true-drive emulation: game entry after about 25 seconds instead of 95.6 on PAL 1541, NTSC 1541, 1571 and device 9 with a second drive attached. C64 RAM at game entry is byte-identical to the stock-loaded onefile and the drive CPU is back in ROM. The virtual-device fallback reaches the game in 4.4 seconds. These are emulator checks, not physical-hardware certification.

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
