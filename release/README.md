# Tie Break — Our Version v01

Copyable C64 disk build of the user-selected PAL Ocean/Adidas Championship Tie-Break image. Game by Starbyte/Ocean, 1990. Original title, graphics, music and resident game are retained; the startup, loader, trainer hooks and compatibility patches are rebuilt here.

## Play

Mount `TieBreak-OurVersion-v01.d64`, then enter:

```basic
LOAD"*",8,1
RUN
```

Use the actual device number in place of 8 when booting from another drive. Press a key at the original title. On the new menu, keys 1–3 cycle trainer choices; RETURN, SPACE or a joystick fire button starts the game. The original game menus use joystick port 1.

All trainers default to OFF/default:

- **Never lose a point:** OFF / player or team 1 / player or team 2.
- **Win every set:** OFF / player or team 1 / player or team 2. At a completed-set boundary, the finished set's game totals are exchanged if necessary so the chosen side wins; the visible result and match result agree.
- **Sets to win:** original default / first to 1 / first to 2 / first to 3. First to 3 permits up to five played sets, the largest match the original score table safely stores. The historical trainer's ambiguous 1–6 selector is not copied.

The two winner options are independent. If assigned to different sides, the completed-set option decides the set result.

## Changes

- Normal 35-track, 174,848-byte DOS D64 with ordinary file chains and room for saves. No special raw-track data is required by this build.
- Krill v194 startup loader with the author's two 2024 drive fixes, native PAL/NTSC support, multiple connected drive support, and KERNAL fallback. A separately identified C64 fallback EOF-status error is corrected.
- Matching **Dali v0.3** packing, built from the packer bundled with this loader. Dali 0.3.5 streams are not substituted: their encoding differs from this decoder.
- All six ranking/tournament LOAD, scratch and SAVE paths use the selected device instead of forcing drive 8. The loader is uninstalled before the game begins normal KERNAL disk I/O.
- Automatic PAL, normal NTSC and old NTSC detection. Separate packed game/title variants retain PAL-rate logical updates on NTSC while both gameplay sprite/raster phases remain active. Base SID note tables are adjusted for the NTSC clock.
- Three independently written trainer hooks, based on the original scoring routines and historical trainer option descriptions. No scene group's game or patch implementation is used.

There are no separate level overlays in this game: the complete resident game is packed as one payload for each video-system variant. `A`, `B`, `C` and `W` remain ordinary writable game save files. All eight unchanged files extracted from the selected input are retained in `extracted-original-files/` in the project/build material.

## Evidence and limits

The selected G64 SHA256 is `164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26`. The user explicitly authorized this previously unqualified PAL candidate. Its intact retail protection was not authenticated; this release does **not** demonstrate removal of RADWAR from the separately catalogued protected capture. The acquired G64 is unchanged. NTSC and scene releases are not used as the game base.

The included qualification report records exact build hashes and test receipts. Checks cover normal DOS structure, all file payloads, byte-exact loader/depacker output, PAL/NTSC/old-NTSC boot and selection, native device 9 with another drive connected, and ranking/tournament save/load fixtures. Trainer scoring is tested in 1,796 original-routine cases plus 15 native VICE routine cases. Loader-only tests cover eight PAL/NTSC, device 8/9, multiple-drive and fallback combinations.

An actual computer-doubles rally reached a natural point and awarded it to the chosen trainer team. A subsequent two-second sample showed both raster phases, changed ball state and four moving players. This is bounded gameplay evidence, not a full-match claim.

Physical C64/drive hardware, every storage device, every court/mode, and a complete tournament have not been certified. NTSC relative SID modulation and gameplay SFX pitch are not claimed identical to PAL; PAL-N is not separately corrected. The advertised historical V2 bug fixes have no concrete defect list in the inspected sources, so no claim is made to reproduce unknown V2 repairs.

## Rebuild

The project archive contains the selected input, its unchanged extracted files, our assembly/Python sources, pristine loader sources, exact matching Windows build tools, and notices. From the extracted project root on Windows, with Python 3.9+:

```powershell
python tools/build_release.py
python tests/audit_release_disk.py
```

The disk builder uses the existing VICE `c1541.exe` at `C:\C64\Tools\GTK3VICE-3.10-win64\bin\c1541.exe`. This path is at the top of `tools/build_release.py` if a different installation is used. The included assembler, linker and matching Dali executable are sufficient for the normal rebuild. Recompiling the loader/packer from pristine upstream sources additionally needs the Windows Clang toolchain used by `tools/build_loader.py`.

## Credits and references

Loader by **Krill / Gunnar Ruthenberg**. Dali by **Tobias Bindhammer / Bitbreaker**, based on Salvador by **Emmanuel Marty** and ZX0 by **Einar Saukas**. Original game credits remain in the game. Third-party notices are retained in `licenses/` and the pristine source distribution.

- [Historical +3 trainer reference](https://csdb.dk/release/?id=31291).
- [Documented NTSC-fixed import](https://csdb.dk/release/?id=250384).
- [V2 credit, without a specific bug list](https://csdb.dk/release/?id=175488).
- [Krill v194](https://csdb.dk/release/?id=226124).
- [Selected c64games source entry](https://www.c64games.de/phpseiten/spieledetail.php?filnummer=430).
