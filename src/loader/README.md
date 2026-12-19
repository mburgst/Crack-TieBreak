# Krill/Dali normal-DOS startup loader

Build with `python tools/build_loader.py`; run `python tools/probe_loader.py --skip-build`. The current native proof is `build/loader/probe-native/result.json`, bound to installer, resident and packer hashes. It contains synthetic bytes only, and does not certify the game or physical hardware. Old failure receipts remain in `build/loader/probe` and `build/loader/debug-20261025`.

The previous failure had two causes: installed Dali 0.3.5 emits a different header/control-bit format from Krill v194's bundled decoder; and `$01=$37` hid packed data beneath BASIC ROM. The fix uses the exact bundled **Dali v0.3** built as `build/loader/dali-krill-v194.exe` and switches to `$01=$35` after installation/relocation. No decoder guess or header-only conversion is applied. A separate two-byte C64 fallback correction restores saved EOF status after CLOSE/CLALL/CLRCH, as upstream already did for C16; this prevents a false error after the last byte on VICE virtual drives.

## Memory and API

| Artifact/call | Range/address | Meaning |
|---|---|---|
| Installer payload | `$1000-$2B8F`, 7056 bytes | Disposable after installation |
| Resident payload | `$0400-$0774`, 885 bytes | Startup loader/decompressor |
| `install` | `$1000` | Use selected KERNAL device in `$BA` |
| `loadraw` | `$0400` | X/Y = low/high pointer to zero-terminated PETSCII filename |
| `loadcompd` | `$0414` | Same filename API; matching Dali load + decompress |
| `uninstall` | `$0658` | Release selected and silenced secondary drives |
| Loader zero page | `$E0-$F2` | Reserved during calls |

Generated `build/loader/loadersymbols.inc` is authoritative if configuration changes. Both PRGs have a two-byte load address: strip it when embedding their payloads. The installer and resident source copy may be overwritten after installation returns and the resident is relocated.

Save boot device before installation. Disable display and every VIC/CIA IRQ source: KERNAL may CLI, so SEI alone is insufficient. Install with `$01=$37`, executing from visible low RAM such as `$0800-$0AFF`. Enabling KERNAL while executing an `$E000` RAM bootstrap would hide that bootstrap; use a low-RAM trampoline if needed. Check carry after install. Copy resident to `$0400` afterwards, then set `$01=$35` before loading the `$0B00-$CFEF` core. Fallback temporarily maps ROM for its calls and restores the caller's memory configuration.

`startup_api.inc` supplies ca65 convenience macros and uses `$FB-$FE` while copying. Keep live bootstrap, filenames and resident outside destination and packed-source ranges. For raw or Dali calls, set X/Y to the zero-terminated filename pointer and JSR the appropriate address. Carry set means error, A is loader status. Nonzero A after install with carry clear can indicate successful KERNAL fallback. On completion, call uninstall, restore the saved `$BA`, then restore game state/IRQ/vectors and enter it. Uninstall before ordinary KERNAL LOAD/SAVE.

## Packing and disk files

Use `build/loader/dali-krill-v194.exe -o core.dali core.prg`. Input is a PRG with its load address. Preserve all emitted header bytes: packed load LE16, destination BE16, then Dali stream. Use default forward/in-place mode. Do not use Dali 0.3.5, generic ZX0, SFX, binfile, relocation or prefix dictionaries with this decoder. `loadraw` instead expects an ordinary uncompressed PRG with its LE16 load address.

Use normal CBM DOS chains and block counts, no IFFL/custom sectors. Have at least two directory entries and final directory-block link `$00,$FF`. Filenames must exactly match directory PETSCII bytes, at most 16 followed by zero. Explicit uppercase strings work with the fixture's c1541 CLI names. Check filename hash collisions for final chosen names.

The fixture checks every byte of a 50416-byte raw pattern, then loads/decompresses a different 50416-byte Dali pattern into the same `$0B00-$CFEF` region and checks every byte. It cold-boots with actual KERNAL LOAD from device 8/9. PAL/NTSC, additional-drive and virtual-device fallback cases are recorded separately. Every case owns a private image/process with graceful-quit evidence. Virtual-device fallback is not physical SD2IEC, IDE64 or Ultimate hardware qualification.

## Build and licenses

Pristine Krill v194 source is copied into build/loader/work. The author-published 2024 TEMP/checksum and adjacent-track corrections and the marked local C64 EOF correction apply there. Bundled Dali/Salvador is compiled with local Clang, with ACME-generated SFX headers. A generated Windows tempfile shim supplies mkstemp/fdopen and changes no codec. Source/compiler/output hashes are recorded. Vendored sources remain unchanged.

Loader by Krill (Gunnar Ruthenberg). Dali by Tobias Bindhammer/Bitbreaker, based on Salvador by Emmanuel Marty and ZX0 by Einar Saukas. Retain full notices/licenses and loader credit in a release archive. Loader license is tools/vendor/krill-v194/upstream/loader/README; Dali/Salvador notices remain in bundled source.
