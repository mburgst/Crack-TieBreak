# Protected PAL Adidas Championship Tie-Break source search

Checked 25 October 2026. **No qualifying public original PAL disk or flux image was acquired in this pass.** No game payload was downloaded, no excluded image was adopted, and no protection patch was made. The four retained game inputs passed the existing integrity audit unchanged.

The target is the Starbyte-developed C64 game, including the Ocean/Adidas PAL retail issue, with RADWAR and any other original protection retained. NTSC remains comparison-only. A source labelled original still needs a byte-level protection audit before adoption.

## Newly checked routes

| Route | Evidence and result |
| --- | --- |
| [SFODB original database entry 730](https://sfodb.com/index.php?page=detail&program=730) | Published by C64-Wiki, but the live hostname failed DNS resolution. Historical references establish a box-content/scan catalogue; 21 scoped queries did not establish a replacement host or target raw capture. Entry contents remain unavailable. [Evidence](sfodb/FINDINGS.md). |
| Ready64 and Stadium64 | Followed the published Adidas and Tie Break entry links. Ready64 returned 403; Stadium64 timed out. Indexed metadata and a manual link supplied no original disk download. These are incomplete portal checks, not proof of absent holdings. [Evidence](sports-portals/FINDINGS.md). |
| GB64 public forum and collector-specific references | Guest search of the three public boards found only a 2007 missing-pictures request. The Collection board is registered-users-only and was not entered. Two subsequent distinct searches were throttled, so remain incomplete. Quader references led to the known 2005 announcement, without a distinct protected image. [Evidence](collector-forums/FINDINGS.md). |
| Datassette and regional portal discovery | Published software/category pages yielded no target capture. Datassette Classic presented browser verification and remains unsearched. REG-Vault supplies fused metadata/manual/ROM access without capture, PAL or protection provenance; no ROM was requested. [Evidence](other-portals/FINDINGS.md). |
| Historical c64games download | Wayback has a 12 August 2022 capture whose published ZIP payload digest equals the existing unqualified ZIP's SHA1. It does not establish a different historical image. No duplicate payload was fetched. Arquivo's exact query returned none; its wildcard response contained unrelated homepages and is inconclusive. [Evidence](c64games-history/FINDINGS.md). |

## Internet Archive alias and file-hash checks

Seven bounded metadata search responses and seven selected item file-metadata responses were saved under [archive-aliases](archive-aliases/search-ledger.json). The Adidas-title query returned 62 records, the broad Tie Break alias query 143, and the refined Adidas plus C64 query 22. These are item metadata results, not complete archive-member searches. A broad combined RADWAR/c64_archive/ModifiedDrive query returned 104,072 records and was capped at 200; it was overbroad and was not used to claim target absence. The refined RADWAR plus raw-format query returned one collector item already in the earlier research.

The apparently new [Adidas upload from May 2022](https://archive.org/details/adidas-championship-tie-break_202205) contains only a 174,848-byte D64 as its game input. Its published SHA1 `6966ba7683d87a7878b2c12feda4fad692128f0c` equals the D64 in an older named Adidas item. Neither item lists a raw-track companion. No D64 bytes were requested. Another ambiguous Tie Break ZIP identifies DOSBox and `TIEBREAK.EXE`, so was rejected as DOS using metadata alone. The UTA Adidas item contains a TAP, not the requested disk capture. Fresh metadata for two collector lots was cross-referenced with their existing local research; those were not newly discovered collections.

The newly eligible protected Ocean G64 and flux ZIP hashes were also checked against **166 saved public IA metadata documents representing 164 items and 163,532 unique item/name/SHA1 records**. Of these, 57,833 records have raw-disk or archive filename extensions. **Neither target hash matched.** The selected records include mixed-platform flux collections as well as C64 collector lots; these counts must not be presented as 164 exclusively C64 original collections.

This offline comparison checks actual published per-file SHA1 fields, unlike searching for hash strings in item descriptions. It still does not hash unlisted nested archive members, every IA object, or the Internet. [Per-document hashes, counts and result](cached-ia-ocean-hash-check.json); repeat with `python research/pal-radwar-search-20261025/scan_cached_ia_hashes.py`.

## DiscMaster archive-member index

Nine bounded public filename-search requests and the site's search help were read; response bodies and SHA256 receipts are in [discmaster](discmaster/receipts.json). A `README.TXT` control returned a real result, confirming the search endpoint responds. The basic Adidas and Tiebreak searches each reached the 100-result cap and are incomplete. Inspected C64-related entries were music, demos, the already excluded MHI crack, or unrelated football material; no payload was followed.

Using the documented separate-word/Boolean syntax, `adidas championship tie break` returned one CPC advertisement JPEG. `tiebreak AND (g64 OR nib OR nbz OR p64)` and `(tie break) AND (g64 OR nib OR nbz OR p64)` returned empty arrays. Earlier compound wildcard probes also returned empty arrays, but their internal-wildcard interpretation was not validated and is not used as an independent absence claim. DiscMaster indexes selected IA content and supports BLAKE3 lookup; available SHA1 targets cannot directly perform that lookup. [Refined receipts](discmaster/refined-receipts.json), [control receipt](discmaster/control-receipt.json), [capped aliases](discmaster/simple-alias-receipts.json).

## Required capture remains outstanding

The strongest documented protected target remains [Preservation64's Ocean UK PAL retail capture by stefan_h, verified by enigma and catalogued RADWAR](https://preservation64.de/index.php?title=Adidas_Championship_Tie_Break):

| Capture | Bytes | Published SHA1 |
| --- | ---: | --- |
| `Adidas_Championship_Tie-Break_stefan_h_s0.g64` | 279,582 | `e927810017dea5980eba11ea57bf9a8128a80b93` |
| `Streams_Adidas_Championship_Tie-Break_(Ocean)_stefan_h.zip` | 15,471,315 | `822804301c9bb66776ce3dd7962db578afd375d8` |

Its restricted download URLs and earlier same-day access receipts remain in [the restricted-source list](../adidas-pal-20261025/RESTRICTED_DOWNLOADS.md). Those denied binaries were not retried in this pass. Matching a future download to these hashes identifies the catalogued capture; intact protection must then be inspected and demonstrated before the independent removal work begins.

No cracked, protection-removed, unqualified NIB or NTSC image became the base. The source acquisition dependency remains unresolved. Public index omissions, DNS failures, 403s, timeouts and throttles do not establish that no other public copy exists.
