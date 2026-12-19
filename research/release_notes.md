# Tie Break: release and loader references

Research checked 24 October 2026. Game code, assets, patches and trainer implementations from cracked releases have not been downloaded or reused. The separately downloaded Krill tool is an authorized replacement loader source distribution.

## Existing cracks: evidence, not source material

| CSDb entry | Verified metadata | Implication |
| --- | --- | --- |
| [Alpha Flight / Paramount +3D](https://csdb.dk/release/?id=175357) | 1990; Sting credited for crack, trainer and docs. | Three trainer options are advertised, but their individual functions are not documented in the inspected metadata. Do not invent the functions or reuse the implementation. |
| [Alpha Flight / Crash Cracker Group / Paramount +3D](https://csdb.dk/release/?id=31291) | Marked recrack; same Sting trainer/docs credits; user comments describe it as an import of entry 175357. | No evidence of an independent gameplay repair. |
| [FEA / Napalm / Paramount +F](https://csdb.dk/release/?id=250384) | NTSC fixed; imported and NTSC fixed by Extremist. | NTSC compatibility is a concrete regression-test target. This metadata does not identify the changed addresses or behavior. |
| [Action](https://csdb.dk/release/?id=203248) | Proper release 100%; AKA Tie Break 200%. | These labels alone do not prove a gameplay bug was repaired. |
| [RonSoft / Fantasy / Paramount](https://csdb.dk/release/?id=113478) | Proper release 100%; import. | Same caution about percentage labels. |
| [Vision](https://csdb.dk/release/?id=264163) | 1990 crack; download link added 4 September 2026. | A newly added archive entry is not evidence of a newly made fix. |
| [Tiebreak V2 / Genesis Project](https://csdb.dk/release/?id=175488) | 1990; proper release 100%; Snacky credited for crack and bug fix; no download, known from Another Sending. | The announcement says Snacky was hired to make a repaired version, suggesting a commissioned revision. Individual repaired bugs are not described. |

The later search under the unspaced spelling Tiebreak found a bug-fix credit for Genesis Project V2. The specific repaired behavior remains undocumented in inspected metadata/comments. This is a research limit, not proof that the game has no bugs. Trainer presence is independently acknowledged by [C64-Wiki](https://www.c64-wiki.de/wiki/adidas_Championship_Tie_Break#Cheats), without describing its functions. Trainer choices must be derived and tested against the actual original game.

The primary [Another Sending announcement](https://csdb.dk/release/?id=175487) was inspected separately as a historical text reference. It contains one 11,945-byte program, not a copy of Tie Break. After unpacking that note with the installed unp64, screen text around $627A states that Starbyte's game had bugs and that Snacky had been commissioned to make a corrected V2. This gives a reason to distinguish retail revisions if multiple PAL originals are recovered. It does not identify specific fixes or establish that any currently available image is V2.

Announcement reference SHA-256: `D449B6BA461C2E777A5817D00B300C0304F369DB39BC90116631E778F6184CA7`. Local research-only files are in `research/references`; no announcement code or assets are used in the replacement loader or game build.

## Original protection research

In the [original Recollection interview with Snacky](https://www.atlantis-prophecy.org/recollection/?id_interview=161&load=interviews), he identifies TIEBREAK as his first TIMEX crack. He recalls roughly a week spent understanding it, describes raster timing and IRQ-driven memory decoding, and tentatively identifies that early implementation as version 2. His recollection is strong historical evidence; it cannot establish the exact protection revision of a candidate dump without inspecting its bytes.

## Replacement loader recommendation

[Krill's Loader repository version 194](https://csdb.dk/release/?id=226124&show=notes), with the author's two 2024 drive fixes, is the strongest documented match for this request. It keeps files in normal CBM DOS chains, supports Dali/ZX0 streams, can permit PAL and NTSC, and has a KERNAL fallback for devices without its native protocol. The active drive is selected before installation; multiple drives may stay connected, but v194 loads from the selected primary drive only. A standard DOS disk plus fallback gives useful compatibility with SD2IEC, IDE64 and drive replacements, subject to memory and IRQ integration testing.

The source remains v194 in the [author's December 2025 and February 2026 discussion](https://csdb.dk/forums/?roomid=11&topicid=174465); a newer version was described as pending. Do not call v194 the newest 2026 build without checking again when integrating. Default prebuilt binaries disable NTSC; rebuild with the required options. Keep KERNAL fallback enabled for broad compatibility. Resident code placement and zero-page use must be checked against Tie Break's actual memory layout. In particular, all writes to $DD00 after installation must restrict the value to 0..3, as documented by the loader.

Multi-drive support requires the other devices to cooperate with the ATN responder. The [SD2IEC implementation](https://github.com/thierer/sd2iec) is an unofficial firmware branch with native Krill protocol support. Do not assume every stock or older SD2IEC firmware implements that protocol; KERNAL fallback remains necessary. Printers and unusual IEC devices require separate testing. The [loader author's August 2026 response](https://www.lemon64.com/forum/viewtopic.php?t=90029) distinguishes compatible other drives from printers.

## Dali

[Dali v0.3.5 on CSDb](https://csdb.dk/release/?id=247483&show=summary) was released 5 November 2024; its [upstream source is part of Bitfire](https://github.com/bboxy/bitfire/tree/master/packer/dali). It wraps Salvador and changes the ZX0 encoding for C64 efficiency. Thus, generic ZX0 output and Dali output are not interchangeable by assumption. Use the matching Dali decoder supplied with Krill's supported format or verify the selected external Dali release against that decoder with exact decompressed-byte checks before use. Dali is a packer, independent of the choice to retain normal DOS file chains.

## Vendor artifact and author fixes

Downloaded from the official CSDb tool release link:

- URL: https://csdb.dk/getinternalfile.php/238373/loader-v194.zip
- Local archive: `tools/vendor/krill-v194/loader-v194.zip`
- SHA-256: `C273980BB81EB5B16E6163869CEC147FC76E27BDBA6D03E8A3438B8251AA00F1`
- Pristine extracted source: `tools/vendor/krill-v194/upstream/loader` and sibling `shared`.
- Author fix source: https://csdb.dk/release/?id=226124&show=goof
- Patch stored beside archive: `author-fixes-2024.patch`.

The author published these corrections after v194:

1. 5 August 2024: change `TEMP = LINKSECTOR41` to `TEMP = .lobyte(checksum + 1)` in `loader/src/drives/drivecode1541.s`. It fixes drive-side block caching that can return invalid data.
2. 13 November 2024: change the adjacent-track branch `beq nostepwait` to `beq initlinktb` in the same file. It fixes head stepping onto an unintended half-track, causing delays or lockups.
3. 26 December 2022: optional Makefile portability correction replaces PCRE grep version extraction with awk. This is a host build issue, separate from both drive correctness fixes.

Keep upstream pristine and apply the two drive fixes to a working copy. Rebuild, retain the loader license and attribution (at least “Loader by Krill” in the shipped documentation), and validate data integrity, multiple drive setups, disk errors, save slots if used, PAL/NTSC, KERNAL fallback, and reset behavior before calling the game release complete.
